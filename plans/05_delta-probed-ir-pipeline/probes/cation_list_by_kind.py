"""The cation list by the kinds of the anchor list (TASKS 121; the rule the user approved on 1 Dec 2026).

    python probes/cation_list_by_kind.py --out-dir <a folder that holds no list yet> [--per-kind 30 …]

Which radical cations (charge +1, doublet) the corpus should gain. A candidate is the cation of a neutral molecule that the corpus
holds computed and that is in the scope of 25 Nov 2026 (C, H, N, O, P, S; `anchor_ideal_list.in_scope`). The candidates are grouped
by the kinds of the list of 600 (`anchor_ideal_list.classify`), each kind is filled up to `per_kind` cations — those the manifest
marks done counted in — and within a kind the cations are spread evenly over the sizes, so that a kind is not filled with its
smallest molecules only. A cation must fit a size and a memory cap; the pure aromatic hydrocarbons get wider caps, because few
of them are small. Times and peak memory are the power-law fit of `compute_prices.py` on the laptop's finished cation runs
(6 threads), an extrapolation above the largest of those runs.

It replaces the selection of `compute_prices.py cations`, whose domain (decision 52's cells) allowed only C and N in a ring.
Writes `cation_list.csv` and `cation_list.md` into --out-dir and refuses a folder that already holds either: an approved list is
a record.
"""
from __future__ import annotations

import argparse
import csv
import io
import os
import statistics
from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

import anchor_ideal_list as ail
import anchor_plan as ap
import compute_prices as cp
from rdkit import Chem

CATION_LAYER = "P3c"
PURE_PAH = "aromatic hydrocarbon"
LAPTOP_THREADS = 6            # the thread count of the runs behind the fit: laptop hours × 6 = core-hours
COLUMNS = ("order", "id", "parent_id", "name", "parent_smiles", "kind", "charge", "multiplicity", "n_atoms", "functions_631gs",
           "laptop_hours", "peak_gb", "in_manifest")
LIST_NAME, REPORT_NAME = "cation_list.csv", "cation_list.md"


@dataclass(frozen=True)
class Rule:
    """The approved rule; the defaults are the list of 1 Dec 2026."""
    per_kind: int = 30
    max_atoms: int = 30
    cap_gb: float = 16.0
    pah_max_atoms: int = 45
    pah_cap_gb: float = 32.0

    def __post_init__(self) -> None:
        if min(self.per_kind, self.max_atoms, self.pah_max_atoms) < 1 or min(self.cap_gb, self.pah_cap_gb) <= 0:
            raise ValueError("the rule's counts and caps must be positive")
        if self.pah_max_atoms < self.max_atoms or self.pah_cap_gb < self.cap_gb:
            raise ValueError("the pure aromatic hydrocarbons' caps are wider than the general ones, not narrower")

    def caps(self, kind: str) -> tuple[int, float]:
        """(most atoms, most GB) for a kind."""
        return (self.pah_max_atoms, self.pah_cap_gb) if kind == PURE_PAH else (self.max_atoms, self.cap_gb)


@dataclass(frozen=True)
class CostModels:
    """Power laws in the number of 6-31G* functions: (ln a, b) of seconds and of GB, as `anchor_plan.fit_power_law` returns them."""
    wall: tuple[float, float]
    peak: tuple[float, float]
    runs: int
    largest_functions: int


@dataclass(frozen=True)
class Candidate:
    cation_id: str
    parent_id: str
    name: str
    smiles: str
    kind: str
    n_atoms: int
    functions: int
    hours: float
    peak_gb: float
    in_manifest: bool         # a pending row of the cation layer already names it


@dataclass(frozen=True)
class Survey:
    """What the corpus holds, by kind: the neutrals computed, the cations done, the candidates, and the pending cation rows whose
    parent is outside the scope."""
    neutrals: Counter
    done: Counter
    candidates: dict[str, list[Candidate]]
    out_of_scope_pending: int


def kind_of(smiles: str) -> str | None:
    """The kind of the list of 600 a neutral molecule belongs to; None outside the scope or outside every kind."""
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        raise ValueError(f"unreadable SMILES {smiles!r}")
    return ail.classify(mol)


def cost_models(cation_log: Path, manifest: Mapping[str, Mapping[str, str]]) -> CostModels:
    """The fit on the laptop's finished cation runs; refused when the log holds fewer than three (a power law through two points
    says nothing of its own error)."""
    runs = cp.cation_runs(cation_log)
    if len(runs) < 3:
        raise ValueError(f"{cation_log} holds {len(runs)} finished cation runs; the fit needs at least three")
    functions = {i: ap.basis_functions(manifest[i]["smiles"], ap.BASIS_FUNCTIONS_631GS) for i in runs}
    return CostModels(wall=ap.fit_power_law([(functions[i], wall) for i, (_, wall) in runs.items()]),
                      peak=ap.fit_power_law([(functions[i], gb) for i, (gb, _) in runs.items()]),
                      runs=len(runs), largest_functions=max(functions.values()))


def survey(manifest: Mapping[str, Mapping[str, str]], computed: set[str], models: CostModels) -> Survey:
    """Sort every neutral row of the manifest: out of scope, not computed, its cation done, or a candidate."""
    status = {i.split("_", 1)[1]: row["status"] for i, row in manifest.items() if row["layer"] == CATION_LAYER}
    neutrals, done, out_of_scope_pending = Counter(), Counter(), 0
    candidates: dict[str, list[Candidate]] = {}
    for parent_id, row in manifest.items():
        if row["layer"] in ail.SKIPPED_LAYERS or not row["smiles"]:
            continue
        sha = parent_id.split("_", 1)[1]
        kind = kind_of(row["smiles"])
        if kind is None:
            out_of_scope_pending += status.get(sha) == "pending"
            continue
        if parent_id not in computed:
            continue
        neutrals[kind] += 1
        if status.get(sha) == "done":
            done[kind] += 1
            continue
        n = ap.basis_functions(row["smiles"], ap.BASIS_FUNCTIONS_631GS)
        candidates.setdefault(kind, []).append(Candidate(
            cation_id=f"{CATION_LAYER}_{sha}", parent_id=parent_id, name=row["name"], smiles=row["smiles"], kind=kind,
            n_atoms=int(row["n_atoms"]), functions=n, hours=cp.power(models.wall, n) / 3600, peak_gb=cp.power(models.peak, n),
            in_manifest=status.get(sha) == "pending"))
    return Survey(neutrals, done, candidates, out_of_scope_pending)


def spread(ordered: list[Candidate], want: int) -> list[Candidate]:
    """`want` of the size-ordered candidates, evenly spaced from the smallest to the largest; all of them when there are no more."""
    if want >= len(ordered):
        return list(ordered)
    if want < 1:
        return []
    if want == 1:
        return ordered[:1]
    picks = [round(k * (len(ordered) - 1) / (want - 1)) for k in range(want)]
    if len(set(picks)) != want:
        raise RuntimeError(f"the even spacing named a candidate twice ({want} of {len(ordered)})")
    return [ordered[k] for k in picks]


def choose(found: Survey, rule: Rule) -> list[Candidate]:
    """The list: per kind (in name order) the candidates within the kind's caps, spread over the sizes, up to the rule's count less
    the cations the kind already has."""
    chosen: list[Candidate] = []
    for kind in sorted(found.candidates):
        max_atoms, cap_gb = rule.caps(kind)
        fits = sorted((c for c in found.candidates[kind] if c.n_atoms <= max_atoms and c.peak_gb <= cap_gb),
                      key=lambda c: (c.hours, c.parent_id))
        chosen += spread(fits, rule.per_kind - found.done[kind])
    return chosen


def csv_text(chosen: list[Candidate]) -> str:
    """The list as CSV, one cation a row, in the order of `choose`."""
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=COLUMNS, lineterminator="\n")
    writer.writeheader()
    for order, c in enumerate(chosen, 1):
        writer.writerow({"order": order, "id": c.cation_id, "parent_id": c.parent_id, "name": c.name, "parent_smiles": c.smiles,
                         "kind": c.kind, "charge": 1, "multiplicity": 2, "n_atoms": c.n_atoms, "functions_631gs": c.functions,
                         "laptop_hours": round(c.hours, 1), "peak_gb": round(c.peak_gb, 1), "in_manifest": "pending" if c.in_manifest else "no"})
    return buf.getvalue()


def report(found: Survey, chosen: list[Candidate], rule: Rule, models: CostModels) -> str:
    """The list's summary: the totals, the limits of the fit, and per kind what the corpus has and gains."""
    hours = [c.hours for c in chosen]
    per_kind = Counter(c.kind for c in chosen)
    lines = [
        "# The cation list by kind", "",
        f"Rule: {rule.per_kind} cations per kind with those done counted in; at most {rule.max_atoms} atoms and {rule.cap_gb:g} GB, "
        f"for the pure aromatic hydrocarbons {rule.pah_max_atoms} atoms and {rule.pah_cap_gb:g} GB; spread over the sizes within a kind.", "",
        f"**{len(chosen)} cations**" + (
            f", {min(c.n_atoms for c in chosen)}–{max(c.n_atoms for c in chosen)} atoms (median "
            f"{statistics.median(c.n_atoms for c in chosen):g}); {sum(hours):,.0f} laptop hours at {LAPTOP_THREADS} threads = "
            f"{LAPTOP_THREADS * sum(hours):,.0f} core-hours ({min(hours):.1f}–{max(hours):.1f} h a cation, median "
            f"{statistics.median(hours):.1f}); largest peak {max(c.peak_gb for c in chosen):.1f} GB; "
            f"{sum(c.in_manifest for c in chosen)} are pending rows of the manifest already." if chosen else "."),
        "",
        f"Times and peaks: a power-law fit on {models.runs} finished cation runs of at most {models.largest_functions} 6-31G* "
        f"functions; {sum(c.functions > models.largest_functions for c in chosen)} cations of the list are larger — an extrapolation.",
        f"Pending cation rows of the manifest whose parent is outside the scope: {found.out_of_scope_pending}.", "",
        "| kind | neutrals computed | cations done | candidates | chosen | laptop hours |", "|---|---|---|---|---|---|"]
    lines += [f"| {kind} | {found.neutrals[kind]} | {found.done[kind]} | {len(found.candidates.get(kind, []))} | {per_kind[kind]} | "
              f"{sum(c.hours for c in chosen if c.kind == kind):.0f} |" for kind in sorted(found.neutrals, key=lambda k: (-found.neutrals[k], k))]
    return "\n".join(lines) + "\n"


def write_new(path: Path, text: str) -> None:
    """Write a file that must not exist yet, through a temp file moved over the name."""
    if path.exists():
        raise FileExistsError(f"{path} exists — a list is a record; name another folder")
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8", newline="\n")
    os.replace(tmp, path)


def main(argv: list[str] | None = None) -> int:
    """Survey the corpus, choose by the rule, write the list and its report into a folder that holds neither."""
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0], allow_abbrev=False)
    p.add_argument("--out-dir", type=Path, required=True, help="where cation_list.csv and cation_list.md go; neither may exist")
    for name, default in (("per-kind", 30), ("max-atoms", 30), ("pah-max-atoms", 45)):
        p.add_argument(f"--{name}", type=int, default=default)
    for name, default in (("cap-gb", 16.0), ("pah-cap-gb", 32.0)):
        p.add_argument(f"--{name}", type=float, default=default)
    a = p.parse_args(argv)
    try:
        rule = Rule(a.per_kind, a.max_atoms, a.cap_gb, a.pah_max_atoms, a.pah_cap_gb)
    except ValueError as error:
        p.error(str(error))
    targets = [a.out_dir / LIST_NAME, a.out_dir / REPORT_NAME]
    if any(t.exists() for t in targets):
        p.error(f"{a.out_dir} already holds a cation list — a list is a record; name another folder")
    src = cp.Sources()
    manifest = cp.read_manifest(src.manifest)
    models = cost_models(src.cation_log, manifest)
    found = survey(manifest, ap.computed_ids(list(manifest.values()), src.corpus), models)
    chosen = choose(found, rule)
    a.out_dir.mkdir(parents=True, exist_ok=True)
    text = report(found, chosen, rule, models)
    write_new(targets[0], csv_text(chosen))
    write_new(targets[1], text)
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
