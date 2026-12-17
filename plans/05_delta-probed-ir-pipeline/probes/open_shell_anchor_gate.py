"""The read rule of GoalGathering/notes/PreRegistration_2026-12-01_Open_Shell_Anchor_Recipe.md: is an open-shell anchor's record acceptable?

An open-shell CCSD(T) anchor (a radical cation on a UHF reference) can go wrong in ways a closed shell cannot: the UHF solution is spin
contaminated or sits near an orbital instability, a displaced geometry converges onto another electronic state, the orbital-response
solve stops short, or the spin contamination itself bends the force constants. This script reads the record of one anchor (a JSON file
built from the run folder) and prints, per rule of the registration, PASS, REFUSE or UNCHECKED with the number and its line.

A record holds only points the runner computed to the end: a point whose SCF, amplitudes or lambda did not converge, or whose UHF
stayed unstable, stopped the run there (`open_shell_cc.OpenShellRefusal`). So the record states how many displaced pairs the run
planned, and a rule over the displaced points is UNCHECKED until all of them are there. Nothing here computes chemistry; the lines
live in `Lines` and nowhere else. A record with a missing, mistyped, duplicated or unknown entry raises instead of being judged.

Usage: python probes/open_shell_anchor_gate.py <record.json> [<record.json> ...]     (exit code 0: every record accepted; 1: otherwise)
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from dataclasses import dataclass, fields
from pathlib import Path
from typing import Any

PASS, REFUSE, UNCHECKED = "PASS", "REFUSE", "UNCHECKED"
VALID = "VALID"
HESSIAN_STATUSES = frozenset({VALID, "INVALID", "IMAGINARY"})      # e8_hessian_checks' verdicts on the assembled Hessian
S2_BELOW_EXACT = 0.01         # a UHF <S²> cannot lie below S(S+1); further below than this is a wrong record, not a good one
RECORD_KEYS = frozenset({"two_s", "expected_pairs", "reference", "displacements", "energy_route", "hessian_status", "rohf_modes"})
POINT_KEYS = ("s2", "orbital_hessian_lowest", "cphf_residual")
MODE_KEYS = frozenset({"mode", "omega_uhf", "omega_rohf"})
REFERENCE_LABEL = "reference"
SIGNS = ("p", "m")
POINT_LABEL = re.compile(r"\d{2,}_[pm]")
# what a point's diagnostics line holds beside the three numbers the rules read (open_shell_cc.Diagnostics)
EXTRA_POINT_KEYS = frozenset({"stability_rounds", "e_hf", "e_ccsd", "e_t", "seconds_lambda", "seconds_gradient"})


@dataclass(frozen=True)
class Lines:
    """The registration's lines; a number changes only by an amendment of the registration."""

    s2_excess: float = 0.10            # UHF <S²> above S(S+1) at the reference geometry
    s2_drift: float = 0.01             # |<S²>(displaced) − <S²>(reference)|: a jump means another UHF solution
    orbital_hessian_lowest: float | None = None   # Eh: smallest allowed lowest eigenvalue of the UHF orbital Hessian over all points;
    #                                               no line is registered yet (an amendment after the pilot), so the rule is UNCHECKED
    cphf_residual: float = 1e-6        # the orbital-response (Z-vector) solve's true residual in the gradient, over all points
    energy_gradient: float = 2e-5      # Eh/bohr: the runner's energy route, max |g0_k − (E(+h) − E(−h))/2h| (its ENERGY_GRAD_LIMIT)
    rohf_shift: float = 2.0            # cm⁻¹: a mode's frequency from ROHF-CCSD(T) energies against the same from UHF-CCSD(T) energies
    rohf_modes_min: int = 6            # fewer checked modes than this is UNCHECKED, not PASS

    def __post_init__(self) -> None:
        for field in fields(self):
            value = getattr(self, field.name)
            if value is None and field.name == "orbital_hessian_lowest":
                continue
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
                raise ValueError(f"line '{field.name}' must be a positive finite number, not {value!r}")
        if not isinstance(self.rohf_modes_min, int):
            raise ValueError(f"line 'rohf_modes_min' must be a whole number, not {self.rohf_modes_min!r}")


REGISTERED = Lines()


@dataclass(frozen=True)
class Finding:
    rule: str
    verdict: str
    detail: str


@dataclass(frozen=True)
class Points:
    """The record's points as (label, values) with the reference first, and whether every planned displaced pair is there."""

    rows: list[tuple[str, dict[str, float]]]
    n_pairs: int
    expected_pairs: int

    @property
    def complete(self) -> bool:
        return self.n_pairs == self.expected_pairs

    @property
    def missing(self) -> str:
        return f"{self.n_pairs} of {self.expected_pairs} displaced pairs in the record"


class RecordError(ValueError):
    """The record is not one this rule can read; never a verdict."""


def _number(holder: dict[str, Any], key: str, where: str) -> float:
    if key not in holder:
        raise RecordError(f"{where}: '{key}' is missing")
    value = holder[key]
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise RecordError(f"{where}: '{key}' is not a finite number ({value!r})")
    return float(value)


def _count(holder: dict[str, Any], key: str, where: str) -> int:
    value = holder.get(key)
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise RecordError(f"{where}: '{key}' must be a whole number, zero or more ({value!r})")
    return value


def _object(value: Any, allowed: frozenset[str], where: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise RecordError(f"{where} is missing or not an object")
    unknown = sorted(set(value) - allowed)
    if unknown:
        raise RecordError(f"{where}: unknown entries {unknown}")
    return value


def _list(record: dict[str, Any], key: str) -> list[Any]:
    if not isinstance(record.get(key), list):
        raise RecordError(f"'{key}' is missing or not a list")
    return record[key]


def expected_s2(two_s: int) -> float:
    """Return S(S+1) for 2S unpaired electrons; a closed shell is not this rule's business."""
    if two_s < 1:
        raise RecordError(f"2S = {two_s}: the open-shell rule reads open shells only")
    return two_s / 2 * (two_s / 2 + 1)


def points(record: dict[str, Any]) -> Points:
    """Read the reference and the displaced pairs; labels must be distinct and no more pairs than planned may be there."""
    reference = _object(record.get("reference"), frozenset(POINT_KEYS), "reference")
    rows = [("the reference", {key: _number(reference, key, "reference") for key in POINT_KEYS})]
    expected = _count(record, "expected_pairs", "record")
    if expected < 1:
        raise RecordError("record: no displaced pair was planned — a Hessian has at least one")
    pairs = _list(record, "displacements")
    pair_keys = frozenset({"label", *(f"{key}_{sign}" for key in POINT_KEYS for sign in SIGNS)})
    labels = []
    for i, entry in enumerate(pairs):
        pair = _object(entry, pair_keys, f"displacement {i}")
        if not isinstance(pair.get("label"), str) or not pair["label"].strip():
            raise RecordError(f"displacement {i}: 'label' must be a name ({pair.get('label')!r})")
        labels.append(pair["label"])
        rows += [(f"{pair['label']} {sign}", {key: _number(pair, f"{key}_{sign}", f"displacement {pair['label']}") for key in POINT_KEYS})
                 for sign in SIGNS]
    if len(set(labels)) != len(labels):
        raise RecordError("two displacements share a label")
    if len(pairs) > expected:
        raise RecordError(f"{len(pairs)} displaced pairs in the record, {expected} planned")
    return Points(rows, len(pairs), expected)


def spin_findings(record: dict[str, Any], found: Points, lines: Lines) -> list[Finding]:
    """Rules R2 and D1: the reference's spin contamination, and no jump of <S²> at a displaced point."""
    s2_ref = found.rows[0][1]["s2"]
    excess = s2_ref - expected_s2(_count(record, "two_s", "record"))
    if excess < -S2_BELOW_EXACT:
        raise RecordError(f"reference: <S²> = {s2_ref} lies {-excess:.3f} below S(S+1), which no UHF gives")
    contamination = Finding("R2 spin contamination", REFUSE if excess > lines.s2_excess else PASS, f"<S²> excess {excess:+.4f} (line {lines.s2_excess})")
    if not found.complete:
        return [contamination, Finding("D1 spin drift", UNCHECKED, found.missing)]
    drift, at = max((abs(values["s2"] - s2_ref), label) for label, values in found.rows)
    return [contamination, Finding("D1 spin drift", REFUSE if drift > lines.s2_drift else PASS,
                                   f"largest |Δ<S²>| {drift:.4f} at {at} over {found.n_pairs} pairs (line {lines.s2_drift})")]


def response_findings(found: Points, lines: Lines) -> list[Finding]:
    """Rules R3 and R4 over every point: the distance from an orbital instability (Crawford et al. 1997: force constants go wrong near
    one) and the residual of the orbital-response solve inside the gradient."""
    lowest, low_at = min((values["orbital_hessian_lowest"], label) for label, values in found.rows)
    residual, res_at = max((values["cphf_residual"], label) for label, values in found.rows)
    if min(values["cphf_residual"] for _, values in found.rows) < 0:
        raise RecordError("a 'cphf_residual' is negative; it is a norm")
    low_detail = f"lowest orbital-Hessian eigenvalue {lowest:+.2e} Eh at {low_at}"
    res_detail = f"largest orbital-response residual {residual:.1e} at {res_at} (line {lines.cphf_residual:.0e})"
    if not found.complete:
        return [Finding("R3 orbital instability", UNCHECKED, f"{low_detail}; {found.missing}"),
                Finding("R4 orbital response", REFUSE if residual > lines.cphf_residual else UNCHECKED, f"{res_detail}; {found.missing}")]
    if lines.orbital_hessian_lowest is None:
        instability = Finding("R3 orbital instability", UNCHECKED, low_detail + " (no line registered)")
    else:
        instability = Finding("R3 orbital instability", REFUSE if lowest < lines.orbital_hessian_lowest else PASS,
                              f"{low_detail} (line {lines.orbital_hessian_lowest:.0e})")
    return [instability, Finding("R4 orbital response", REFUSE if residual > lines.cphf_residual else PASS, res_detail)]


def surface_findings(record: dict[str, Any], found: Points, lines: Lines) -> list[Finding]:
    """Rules D2 and H1: the displaced energies differentiate to the reference gradient over every planned coordinate (a point on
    another UHF solution breaks it), and the runner's own verdict on the assembled Hessian."""
    route = _object(record.get("energy_route"), frozenset({"max_grad_diff", "n_coordinates"}), "energy_route")
    gap, covered = _number(route, "max_grad_diff", "energy_route"), _count(route, "n_coordinates", "energy_route")
    if gap < 0:
        raise RecordError("energy_route: 'max_grad_diff' is an absolute difference and must not be negative")
    if covered > found.expected_pairs:
        raise RecordError(f"energy_route: {covered} coordinates, {found.expected_pairs} pairs planned")
    detail = f"energy route to the reference gradient off by {gap:.1e} Eh/bohr at most (line {lines.energy_gradient:.0e})"
    if gap > lines.energy_gradient:
        same_state = Finding("D2 same state", REFUSE, detail)
    elif covered < found.expected_pairs:
        same_state = Finding("D2 same state", UNCHECKED, f"{detail}; over {covered} of {found.expected_pairs} coordinates")
    else:
        same_state = Finding("D2 same state", PASS, detail)
    if "hessian_status" not in record:
        raise RecordError("'hessian_status' is missing (null says: no Hessian assembled yet)")
    status = record["hessian_status"]
    if status is None:
        return [same_state, Finding("H1 Hessian checks", UNCHECKED, "no assembled Hessian in the record")]
    if status not in HESSIAN_STATUSES:
        raise RecordError(f"'hessian_status' must be one of {sorted(HESSIAN_STATUSES)} or null ({status!r})")
    return [same_state, Finding("H1 Hessian checks", PASS if status == VALID else REFUSE, f"the runner's checks say {status}")]


def rohf_findings(record: dict[str, Any], lines: Lines) -> list[Finding]:
    """Rule S1: the second route — a frequency from ROHF-CCSD(T) energies along each chosen mode against the same from UHF-CCSD(T)
    energies at the same points (`open_shell_second_route.py`)."""
    shifts, seen = [], set()
    for i, entry in enumerate(_list(record, "rohf_modes")):
        mode = _object(entry, MODE_KEYS, f"rohf mode {i}")
        index = _count(mode, "mode", f"rohf mode {i}")
        uhf, rohf = _number(mode, "omega_uhf", f"rohf mode {i}"), _number(mode, "omega_rohf", f"rohf mode {i}")
        if index in seen or uhf <= 0 or rohf <= 0:
            raise RecordError(f"rohf mode {i}: mode {index} is there twice or a frequency is not positive ({uhf}, {rohf})")
        seen.add(index)
        shifts.append((abs(uhf - rohf), uhf))
    if len(shifts) < lines.rohf_modes_min:
        return [Finding("S1 ROHF route", UNCHECKED, f"{len(shifts)} modes checked, {lines.rohf_modes_min} required")]
    worst, at = max(shifts)
    return [Finding("S1 ROHF route", REFUSE if worst > lines.rohf_shift else PASS,
                    f"largest |ω(UHF) − ω(ROHF)| {worst:.2f} cm⁻¹ at {at:.0f} cm⁻¹ over {len(shifts)} modes (line {lines.rohf_shift})")]


def read(record: dict[str, Any], lines: Lines | None = None) -> list[Finding]:
    """Return every rule's finding for one anchor record against `lines` (the registered ones when None); raise RecordError for a
    record the rule cannot read."""
    lines = REGISTERED if lines is None else lines
    found = points(_object(record, RECORD_KEYS, "the record"))
    return [*spin_findings(record, found, lines), *response_findings(found, lines), *surface_findings(record, found, lines),
            *rohf_findings(record, lines)]


def pair_label(coordinate: int) -> str:
    """The label of a displaced coordinate's pair, as the runner numbers its files."""
    return f"{coordinate:02d}"


def point_label(coordinate: int, sign: str) -> str:
    """The label of one displaced point: its pair's label and 'p' or 'm'."""
    if sign not in SIGNS:
        raise ValueError(f"a displaced point is 'p' or 'm', not {sign!r}")
    return f"{pair_label(coordinate)}_{sign}"


def read_point_lines(path: Path) -> list[dict[str, Any]]:
    """The diagnostics lines of a run folder's points file; a missing file or a line that is not JSON (a run killed while writing)
    is a record that cannot be built, not a crash."""
    try:
        with path.open(encoding="utf-8") as handle:
            return [json.loads(line) for line in handle if line.strip()]
    except FileNotFoundError as problem:
        raise RecordError(f"no points file {path.name}: the folder was computed before the open-shell path kept one") from problem
    except json.JSONDecodeError as problem:
        raise RecordError(f"{path.name} holds a line that is not JSON ({problem})") from problem


def record_from_run(two_s: int, planned: list[str], point_lines: list[dict[str, Any]], energy_route: dict[str, Any],
                    hessian_status: str | None) -> dict[str, Any]:
    """Build an anchor's record from what its run folder holds: the diagnostics line of every computed point (label 'reference' or
    a `point_label`; a point computed twice counts by its last line), the planned pairs' labels, the runner's energy-route result
    and its verdict on the Hessian. The second route (S1) is added by its own run and starts empty. A line this cannot place —
    unreadable, or a displaced point of a coordinate that is not planned, which only another molecule's run in the same folder
    leaves — raises RecordError: a record is never built around a point it does not understand."""
    last: dict[str, dict[str, float]] = {}
    for line in point_lines:
        label = _object(line, frozenset({"point", *POINT_KEYS}) | EXTRA_POINT_KEYS, "a point line").get("point")
        if label != REFERENCE_LABEL and not (isinstance(label, str) and POINT_LABEL.fullmatch(label) and label[:-2] in planned):
            raise RecordError(f"a point line is labelled {label!r}: neither the reference nor a planned coordinate's displaced point")
        last[label] = {key: _number(line, key, f"point {label}") for key in POINT_KEYS}
    if REFERENCE_LABEL not in last:
        raise RecordError("the run folder has no diagnostics line of the reference point")
    pairs = [{"label": k, **{f"{key}_{sign}": last[f"{k}_{sign}"][key] for key in POINT_KEYS for sign in SIGNS}}
             for k in planned if all(f"{k}_{sign}" in last for sign in SIGNS)]
    return {
        "two_s": two_s,
        "expected_pairs": len(planned),
        "reference": last[REFERENCE_LABEL],
        "displacements": pairs,
        "energy_route": {"max_grad_diff": _number(energy_route, "max_grad_diff", "the energy route"),
                         "n_coordinates": _count(energy_route, "n_coordinates", "the energy route")},
        "hessian_status": hessian_status,
        "rohf_modes": [],
    }


def verdict(findings: list[Finding]) -> str:
    """REFUSED on any refusal, INCOMPLETE while a rule is unchecked, else ACCEPTED."""
    verdicts = {finding.verdict for finding in findings}
    if REFUSE in verdicts:
        return "REFUSED"
    return "INCOMPLETE" if UNCHECKED in verdicts else "ACCEPTED"


def report(name: str, findings: list[Finding]) -> str:
    rows = [f"  {finding.verdict:<9} {finding.rule:<24} {finding.detail}" for finding in findings]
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
