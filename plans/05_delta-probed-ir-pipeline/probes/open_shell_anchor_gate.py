"""The read rule of GoalGathering/notes/PreRegistration_2026-12-01_Open_Shell_Anchor_Recipe.md: is an open-shell anchor's record acceptable?

An open-shell CCSD(T) anchor (a radical cation on a UHF reference) can go wrong in ways a closed shell cannot: the UHF solution is spin
contaminated or sits on a saddle, a displaced geometry converges onto another electronic state, or the spin contamination itself bends the
force constants. This script reads the record a run writes (one JSON file per anchor) and prints, per rule of the registration, PASS,
REFUSE or UNCHECKED with the number and its line. Nothing here computes chemistry; the lines live in `Lines` and nowhere else.

Usage: python probes/open_shell_anchor_gate.py <record.json> [<record.json> ...]     (exit code 0: every record accepted; 1: otherwise)
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

PASS, REFUSE, UNCHECKED = "PASS", "REFUSE", "UNCHECKED"


@dataclass(frozen=True)
class Lines:
    """The registration's lines; a number changes only by an amendment of the registration."""

    s2_excess: float = 0.10            # UHF <S²> above S(S+1) at the reference geometry
    s2_drift: float = 0.01             # |<S²>(displaced) − <S²>(reference)|: a jump means another UHF solution
    curvature: float = 5e-4            # Eh/bohr²: energy second difference against the gradient's first difference, per displacement
    asymmetry: float = 1e-4            # Eh/bohr²: max |H − Hᵀ| of the assembled Hessian (the closed-shell rows' line)
    rohf_shift: float = 2.0            # cm⁻¹: a mode's frequency on the UHF Hessian against ROHF-CCSD(T) energies along that mode
    rohf_modes_min: int = 6            # fewer checked modes than this is UNCHECKED, not PASS


REGISTERED = Lines()


@dataclass(frozen=True)
class Finding:
    rule: str
    verdict: str
    detail: str


class RecordError(ValueError):
    """The record is not one this rule can read; never a verdict."""


def _number(holder: dict[str, Any], key: str, where: str) -> float:
    if key not in holder:
        raise RecordError(f"{where}: '{key}' is missing")
    value = holder[key]
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise RecordError(f"{where}: '{key}' is not a finite number ({value!r})")
    return float(value)


def _flag(holder: dict[str, Any], key: str, where: str) -> bool:
    if not isinstance(holder.get(key), bool):
        raise RecordError(f"{where}: '{key}' must be true or false ({holder.get(key)!r})")
    return holder[key]


def _section(record: dict[str, Any], key: str, kind: type) -> Any:
    if not isinstance(record.get(key), kind):
        raise RecordError(f"'{key}' is missing or not a {kind.__name__}")
    return record[key]


def expected_s2(two_s: int) -> float:
    """Return S(S+1) for 2S unpaired electrons; a closed shell is not this rule's business."""
    if two_s < 1:
        raise RecordError(f"2S = {two_s}: the open-shell rule reads open shells only")
    return two_s / 2 * (two_s / 2 + 1)


def reference_findings(record: dict[str, Any], lines: Lines) -> list[Finding]:
    """Rules R1–R2: the reference point's convergence, stability and spin contamination."""
    ref = _section(record, "reference", dict)
    flags = {name: _flag(ref, name, "reference") for name in ("scf_converged", "uhf_stable", "ccsd_converged", "lambda_converged")}
    failed = [name for name, ok in flags.items() if not ok]
    excess = _number(ref, "s2", "reference") - expected_s2(int(_number(record, "two_s", "record")))
    return [
        Finding("R1 converged", REFUSE if failed else PASS, ", ".join(failed) if failed else "SCF, UCCSD and (T) lambda converged, UHF stable"),
        Finding("R2 spin contamination", REFUSE if excess > lines.s2_excess else PASS, f"<S²> excess {excess:+.4f} (line {lines.s2_excess})"),
    ]


def displacement_findings(record: dict[str, Any], lines: Lines) -> list[Finding]:
    """Rules D1–D2: every displaced pair stays on the reference's state (spin drift, and energy against gradient curvature)."""
    pairs = _section(record, "displacements", list)
    if not pairs:
        return [Finding("D1 spin drift", UNCHECKED, "no displacement in the record"), Finding("D2 same state", UNCHECKED, "no displacement in the record")]
    s2_ref = _number(_section(record, "reference", dict), "s2", "reference")
    worst_drift, worst_gap, drift_at, gap_at = 0.0, 0.0, "", ""
    for i, pair in enumerate(pairs):
        if not isinstance(pair, dict):
            raise RecordError(f"displacement {i} is not an object")
        label = str(pair.get("label", i))
        drift = max(abs(_number(pair, key, f"displacement {label}") - s2_ref) for key in ("s2_plus", "s2_minus"))
        gap = abs(_number(pair, "curvature_energy", f"displacement {label}") - _number(pair, "curvature_gradient", f"displacement {label}"))
        if drift >= worst_drift:
            worst_drift, drift_at = drift, label
        if gap >= worst_gap:
            worst_gap, gap_at = gap, label
    return [
        Finding("D1 spin drift", REFUSE if worst_drift > lines.s2_drift else PASS,
                f"largest |Δ<S²>| {worst_drift:.4f} at {drift_at} over {len(pairs)} pairs (line {lines.s2_drift})"),
        Finding("D2 same state", REFUSE if worst_gap > lines.curvature else PASS,
                f"largest curvature gap {worst_gap:.2e} Eh/bohr² at {gap_at} (line {lines.curvature:.0e})"),
    ]


def hessian_findings(record: dict[str, Any], lines: Lines) -> list[Finding]:
    """Rules H1–H2: the assembled Hessian is symmetric and a minimum."""
    hess = _section(record, "hessian", dict)
    asym = _number(hess, "asymmetry", "hessian")
    imaginary = int(_number(hess, "imaginary", "hessian"))
    if asym < 0 or imaginary < 0:
        raise RecordError("hessian: asymmetry and imaginary must not be negative")
    return [
        Finding("H1 symmetric", REFUSE if asym > lines.asymmetry else PASS, f"max |H − Hᵀ| {asym:.2e} Eh/bohr² (line {lines.asymmetry:.0e})"),
        Finding("H2 a minimum", REFUSE if imaginary else PASS, f"{imaginary} imaginary frequencies"),
    ]


def rohf_findings(record: dict[str, Any], lines: Lines) -> list[Finding]:
    """Rule S1: the second route — ROHF-CCSD(T) energies along chosen modes against the UHF Hessian's frequencies."""
    modes = _section(record, "rohf_modes", list)
    if len(modes) < lines.rohf_modes_min:
        return [Finding("S1 ROHF route", UNCHECKED, f"{len(modes)} modes checked, {lines.rohf_modes_min} required")]
    shifts = []
    for i, mode in enumerate(modes):
        if not isinstance(mode, dict):
            raise RecordError(f"rohf mode {i} is not an object")
        uhf, rohf = _number(mode, "omega_uhf", f"rohf mode {i}"), _number(mode, "omega_rohf", f"rohf mode {i}")
        if uhf <= 0 or rohf <= 0:
            raise RecordError(f"rohf mode {i}: a frequency is not positive ({uhf}, {rohf})")
        shifts.append((abs(uhf - rohf), uhf))
    worst, at = max(shifts)
    return [Finding("S1 ROHF route", REFUSE if worst > lines.rohf_shift else PASS,
                    f"largest |ω(UHF) − ω(ROHF)| {worst:.2f} cm⁻¹ at {at:.0f} cm⁻¹ over {len(modes)} modes (line {lines.rohf_shift})")]


def read(record: dict[str, Any], lines: Lines = REGISTERED) -> list[Finding]:
    """Return every rule's finding for one anchor record; raise RecordError for a record the rule cannot read."""
    if not isinstance(record, dict):
        raise RecordError("the record is not a JSON object")
    return [*reference_findings(record, lines), *displacement_findings(record, lines), *hessian_findings(record, lines), *rohf_findings(record, lines)]


def verdict(findings: list[Finding]) -> str:
    """REFUSED on any refusal, INCOMPLETE while a rule is unchecked, else ACCEPTED."""
    verdicts = {finding.verdict for finding in findings}
    if REFUSE in verdicts:
        return "REFUSED"
    return "INCOMPLETE" if UNCHECKED in verdicts else "ACCEPTED"


def report(name: str, findings: list[Finding]) -> str:
    rows = [f"  {finding.verdict:<9} {finding.rule:<22} {finding.detail}" for finding in findings]
    return "\n".join([f"{name}: {verdict(findings)}", *rows])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("records", nargs="+", type=Path, help="one JSON record per anchor")
    args = parser.parse_args(argv)
    accepted = True
    for path in args.records:
        with path.open(encoding="utf-8") as handle:
            findings = read(json.load(handle))
        print(report(path.name, findings))
        accepted = accepted and verdict(findings) == "ACCEPTED"
    return 0 if accepted else 1


if __name__ == "__main__":
    sys.exit(main())
