"""The cation list by the kinds of the anchor list (TASKS 121; the rule the user approved on 1 Dec 2026).

    python probes/cation_list_by_kind.py --out-dir <a folder that holds no list yet> [--per-kind 30 …]

Which radical cations (charge +1, doublet) the corpus should gain. A candidate is the cation of a neutral molecule that the corpus
holds computed and that the anchor list would take: the elements C, H, N, O, P, S, no formal charge in its notation (so no nitro
group and no N-oxide), one of the kinds of the list of 600, rings of five or six atoms only and no mobile hydrogen in its minor
form (`anchor_ideal_list`: `in_scope`, `classify`, `eligible_structure`); and, for cations only (the user, 1 Dec 2026), no hydroxy
or mercapto group on a five-membered aromatic ring and no enol, forms that exist mainly as their keto tautomer (an ene-thiol
stays: it is less disfavoured; an enol that is the major form, as of a β-diketone, would be left out too). The yardstick's
rings, which the anchor list keeps out, are possible parents here. Each kind is filled up to `per_kind` cations — those the
manifest marks done counted in — and within a kind the candidates are taken at even steps through their order by size, so that
a kind is not filled with its smallest molecules only. A cation must fit a size cap and a memory cap; the pure aromatic hydrocarbons get wider caps,
because few of them are small.

Times and peak memory are the power-law fit of `compute_prices.py` on the laptop's finished cation runs (6 threads). The memory
cap is held against the fit times the largest ratio by which a measured peak exceeded it; the hours are the fit as it is, and
the report says how far measured times lie from it. A run whose time lies more than three times from the fit of all runs (a
resumed run, a stalled one) is set aside and named. A cation with more basis functions than the largest measured run is marked
as an extrapolation, and one that is also above nine tenths of its memory cap as near the cap: it stays on the list (the
large cations are the scarce ones) and wants more memory than the cap when it is run.

A molecule that the manifest holds under two neutral ids is one molecule here. It replaces the selection of
`compute_prices.py cations`, whose domain (decision 52's cells) allowed only C and N in a ring. Writes `cation_list.csv` and
`cation_list.md` into --out-dir and never over an existing file: an approved list is a record.
"""
from __future__ import annotations

import argparse
import csv
import dataclasses
import io
import math
import os
import re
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
CATION_STATUSES = frozenset({"done", "pending"})
PURE_PAH = "aromatic hydrocarbon"
LAPTOP_THREADS = 6            # the thread count of the runs behind the fit: laptop hours × 6 = core-hours
NOTED_PARENT = re.compile(r"parent (\S+?);")
COLUMNS = ("order", "id", "parent_id", "name", "parent_smiles", "kind", "charge", "multiplicity", "n_atoms", "functions_631gs",
           "laptop_hours", "peak_gb_fit", "peak_gb_with_margin", "extrapolated", "near_cap", "in_manifest")
LIST_NAME, REPORT_NAME = "cation_list.csv", "cation_list.md"
OUTLIER_FACTOR = 3.0          # a run this far from the fit of all runs did not measure the time of one calculation
NEAR_CAP = 0.9                # an extrapolated cation above this share of its memory cap is marked
MINOR_FORMS = [Chem.MolFromSmarts(s) for s in ("[OX2H,SX2H][c;r5]", "[OX2H][CX3]=[CX3]")]
OTHER_ELEMENT = "an element outside C, H, N, O, P, S"
CHARGED_NOTATION = "a formal charge in the notation (nitro, N-oxide), a radical, or more than one fragment"
NO_KIND = "no kind of the list of 600"
STRUCTURE = "a ring that is not five- or six-membered, or a mobile hydrogen in its minor form"
MINOR_FORM = "a hydroxy or mercapto group on a five-membered aromatic ring, or an enol"
REASONS = (OTHER_ELEMENT, CHARGED_NOTATION, NO_KIND, STRUCTURE, MINOR_FORM)


@dataclass(frozen=True)
class Rule:
    """The approved rule; the defaults are the list of 1 Dec 2026."""
    per_kind: int = 30
    max_atoms: int = 30
    cap_gb: float = 16.0
    pah_max_atoms: int = 45
    pah_cap_gb: float = 32.0

    def __post_init__(self) -> None:
        values = dataclasses.astuple(self)
        if not all(isinstance(v, int) for v in (self.per_kind, self.max_atoms, self.pah_max_atoms)):
            raise ValueError("the rule's counts are whole numbers")
        if not all(math.isfinite(v) and v > 0 for v in values) or min(self.per_kind, self.max_atoms, self.pah_max_atoms) < 1:
            raise ValueError("the rule's counts and caps must be positive, finite numbers")
        if self.pah_max_atoms < self.max_atoms or self.pah_cap_gb < self.cap_gb:
            raise ValueError("the pure aromatic hydrocarbons' caps are wider than the general ones, not narrower")

    def caps(self, kind: str) -> tuple[int, float]:
        """(most atoms, most GB) for a kind."""
        return (self.pah_max_atoms, self.pah_cap_gb) if kind == PURE_PAH else (self.max_atoms, self.cap_gb)


@dataclass(frozen=True)
class CostModels:
    """Power laws in the number of 6-31G* functions, (ln a, b) of seconds and of GB as `anchor_plan.fit_power_law` returns them,
    with how far the measured runs lie from them: the largest measured/fitted peak, and the range of measured/fitted times."""
    wall: tuple[float, float]
    peak: tuple[float, float]
    runs: int
    largest_functions: int
    peak_margin: float
    wall_ratio_range: tuple[float, float]
    set_aside: tuple[str, ...] = ()


@dataclass(frozen=True)
class Candidate:
    """The cation of one computed neutral, priced by the fit; `peak_gb` is the fit times the measured margin."""
    cation_id: str
    parent_id: str
    name: str
    smiles: str
    kind: str
    n_atoms: int
    functions: int
    hours: float
    peak_gb_fit: float
    peak_gb: float
    extrapolated: bool        # more functions than the largest measured run
    near_cap: bool            # extrapolated, and above NEAR_CAP of its kind's memory cap
    in_manifest: bool         # a pending row of the cation layer already names it


@dataclass(frozen=True)
class Survey:
    """What the corpus holds, by kind: the neutral molecules computed, the cations done, the candidates; and by reason the
    cations of the manifest whose parent the rule leaves out (pending, done)."""
    neutrals: Counter
    done: Counter
    candidates: dict[str, list[Candidate]]
    left_out_pending: Counter
    left_out_done: Counter


def left_out(smiles: str) -> str | None:
    """Why the rule leaves a neutral molecule out, or None when it is a possible parent."""
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        raise ValueError(f"unreadable SMILES {smiles!r}")
    if not {a.GetSymbol() for a in mol.GetAtoms()} <= ail.ALLOWED_ELEMENTS:
        return OTHER_ELEMENT
    if not ail.in_scope(mol):
        return CHARGED_NOTATION
    if ail.classify(mol) is None:
        return NO_KIND
    if not ail.eligible_structure(mol):
        return STRUCTURE
    return MINOR_FORM if any(mol.HasSubstructMatch(p) for p in MINOR_FORMS) else None


def kind_of(smiles: str) -> str | None:
    """The kind of the list of 600 a possible parent belongs to; None for a molecule the rule leaves out."""
    return None if left_out(smiles) else ail.classify(Chem.MolFromSmiles(smiles))


def cost_models(cation_log: Path, manifest: Mapping[str, Mapping[str, str]]) -> CostModels:
    """The fit on the laptop's finished cation runs; refused when the log holds fewer than three (a power law through two points
    says nothing of its own error) or names a run the manifest does not hold."""
    runs = cp.cation_runs(cation_log)
    if len(runs) < 3:
        raise ValueError(f"{cation_log} holds {len(runs)} finished cation runs; the fit needs at least three")
    unknown = sorted(set(runs) - set(manifest))
    if unknown:
        raise ValueError(f"{cation_log} names runs the manifest does not hold: {unknown[:3]}")
    functions = {i: ap.basis_functions(manifest[i]["smiles"], ap.BASIS_FUNCTIONS_631GS) for i in runs}
    first = ap.fit_power_law([(functions[i], seconds) for i, (_, seconds) in runs.items()])
    set_aside = tuple(sorted(i for i, (_, seconds) in runs.items()
                             if not 1 / OUTLIER_FACTOR <= seconds / cp.power(first, functions[i]) <= OUTLIER_FACTOR))
    kept = {i: run for i, run in runs.items() if i not in set_aside}
    if len(kept) < 3:
        raise ValueError(f"only {len(kept)} cation runs lie within {OUTLIER_FACTOR:g} times the fit of all {len(runs)}; no fit")
    wall = ap.fit_power_law([(functions[i], seconds) for i, (_, seconds) in kept.items()])
    peak = ap.fit_power_law([(functions[i], gb) for i, (gb, _) in kept.items()])
    wall_ratios = [seconds / cp.power(wall, functions[i]) for i, (_, seconds) in kept.items()]
    return CostModels(wall=wall, peak=peak, runs=len(kept), largest_functions=max(functions[i] for i in kept),
                      peak_margin=max(gb / cp.power(peak, functions[i]) for i, (gb, _) in kept.items()),
                      wall_ratio_range=(min(wall_ratios), max(wall_ratios)), set_aside=set_aside)


def cation_statuses(manifest: Mapping[str, Mapping[str, str]]) -> dict[str, tuple[str, str | None]]:
    """hash → (status, the parent its note names) of the cation layer's rows; a status this builder does not know is refused."""
    found = {}
    for cation_id, row in manifest.items():
        if row["layer"] != CATION_LAYER:
            continue
        if row["status"] not in CATION_STATUSES:
            raise ValueError(f"{cation_id} has status {row['status']!r}; the builder knows {sorted(CATION_STATUSES)}")
        noted = NOTED_PARENT.search(row.get("note") or "")
        found[cation_id.split("_", 1)[1]] = (row["status"], noted.group(1) if noted else None)
    return found


def parents(manifest: Mapping[str, Mapping[str, str]], computed: set[str], noted: Mapping[str, str | None]) -> dict[str, tuple[str, bool]]:
    """hash → (the one neutral row that stands for the molecule, whether it is computed). Some molecules have a row in two
    layers: the row a cation's note names stands for it if it is computed, else a computed row, else any; ties go to the smaller id."""
    rows: dict[str, list[str]] = {}
    for neutral_id, row in manifest.items():
        if row["layer"] not in ail.SKIPPED_LAYERS and row["smiles"] and row["status"] not in ail.UNUSABLE_STATUS:
            rows.setdefault(neutral_id.split("_", 1)[1], []).append(neutral_id)
    chosen: dict[str, tuple[str, bool]] = {}
    for sha, ids in rows.items():
        if len({manifest[i]["smiles"] for i in ids}) != 1:
            raise ValueError(f"the rows {sorted(ids)} share a hash and not a SMILES")
        have = sorted(i for i in ids if i in computed)
        if noted.get(sha) in have:
            chosen[sha] = (noted[sha], True)
        else:
            chosen[sha] = (have[0], True) if have else (min(ids), False)
    return chosen


def priced(parent_id: str, row: Mapping[str, str], kind: str, models: CostModels, pending: bool) -> Candidate:
    """The cation of one parent row with its fitted time and peak; `near_cap` is set by `choose`, which knows the rule."""
    n = ap.basis_functions(row["smiles"], ap.BASIS_FUNCTIONS_631GS)
    fit = cp.power(models.peak, n)
    return Candidate(cation_id=f"{CATION_LAYER}_{parent_id.split('_', 1)[1]}", parent_id=parent_id, name=row["name"], smiles=row["smiles"],
                     kind=kind, n_atoms=int(row["n_atoms"]), functions=n, hours=cp.power(models.wall, n) / 3600, peak_gb_fit=fit,
                     peak_gb=fit * models.peak_margin, extrapolated=n > models.largest_functions, near_cap=False, in_manifest=pending)


def survey(manifest: Mapping[str, Mapping[str, str]], computed: set[str], models: CostModels) -> Survey:
    """Sort every molecule of the manifest's neutral rows: left out by the rule, not computed, its cation done, or a candidate."""
    status = cation_statuses(manifest)
    stand_in = parents(manifest, computed, {sha: noted for sha, (_, noted) in status.items()})
    neutrals, done, pending_out, done_out = Counter(), Counter(), Counter(), Counter()
    candidates: dict[str, list[Candidate]] = {}
    for sha, (parent_id, is_computed) in sorted(stand_in.items()):
        state = status.get(sha, (None, None))[0]
        smiles = manifest[parent_id]["smiles"]
        reason = left_out(smiles)
        if reason:
            pending_out[reason] += state == "pending"
            done_out[reason] += state == "done"
            continue
        kind = ail.classify(Chem.MolFromSmiles(smiles))
        done[kind] += state == "done"
        if not is_computed:
            continue
        neutrals[kind] += 1
        if state != "done":
            candidates.setdefault(kind, []).append(priced(parent_id, manifest[parent_id], kind, models, state == "pending"))
    orphans = sorted(set(status) - set(stand_in))
    if orphans:
        raise ValueError(f"{len(orphans)} cation rows have no usable neutral row of their molecule, e.g. {CATION_LAYER}_{orphans[0]}")
    return Survey(neutrals, +done, candidates, pending_out, done_out)


def spread(ordered: list[Candidate], want: int) -> list[Candidate]:
    """`want` of the size-ordered candidates, evenly spaced from the smallest to the largest; all of them when there are no more.
    The spacing is above one whenever fewer are wanted than there are, so no candidate is named twice."""
    if want >= len(ordered):
        return list(ordered)
    if want < 1:
        return []
    if want == 1:
        return ordered[:1]
    return [ordered[round(k * (len(ordered) - 1) / (want - 1))] for k in range(want)]


def choose(found: Survey, rule: Rule) -> list[Candidate]:
    """The list: per kind (in name order) the candidates within the kind's caps — the memory cap against the peak with its
    margin — spread over the sizes, up to the rule's count less the cations the kind already has."""
    chosen: list[Candidate] = []
    for kind in sorted(found.candidates):
        max_atoms, cap_gb = rule.caps(kind)
        fits = sorted((c for c in found.candidates[kind] if c.n_atoms <= max_atoms and c.peak_gb <= cap_gb),
                      key=lambda c: (c.hours, c.parent_id))
        chosen += [dataclasses.replace(c, near_cap=c.extrapolated and c.peak_gb > NEAR_CAP * cap_gb)
                   for c in spread(fits, rule.per_kind - found.done[kind])]
    for what, names in (("cation", [c.cation_id for c in chosen]), ("molecule", [Chem.CanonSmiles(c.smiles) for c in chosen])):
        twice = [name for name, n in Counter(names).items() if n > 1]
        if twice:
            raise RuntimeError(f"the list names a {what} twice: {twice[:3]}")
    return chosen


def csv_text(chosen: list[Candidate]) -> str:
    """The list as CSV, one cation a row, in the order of `choose`."""
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=COLUMNS, lineterminator="\n")
    writer.writeheader()
    for order, c in enumerate(chosen, 1):
        writer.writerow({"order": order, "id": c.cation_id, "parent_id": c.parent_id, "name": c.name, "parent_smiles": c.smiles,
                         "kind": c.kind, "charge": 1, "multiplicity": 2, "n_atoms": c.n_atoms, "functions_631gs": c.functions,
                         "laptop_hours": f"{c.hours:.1f}", "peak_gb_fit": f"{c.peak_gb_fit:.1f}", "peak_gb_with_margin": f"{c.peak_gb:.1f}",
                         "extrapolated": "yes" if c.extrapolated else "no", "near_cap": "yes" if c.near_cap else "no",
                         "in_manifest": "pending" if c.in_manifest else "no"})
    return buf.getvalue()


def _totals(chosen: list[Candidate], models: CostModels) -> str:
    if not chosen:
        return "**0 cations**."
    hours = [c.hours for c in chosen]
    core = LAPTOP_THREADS * sum(hours)
    low, high = models.wall_ratio_range
    return (f"**{len(chosen)} cations**, {min(c.n_atoms for c in chosen)}–{max(c.n_atoms for c in chosen)} atoms (median "
            f"{statistics.median(c.n_atoms for c in chosen):g}); about {round(sum(hours), -1):,.0f} laptop hours at {LAPTOP_THREADS} "
            f"threads = about {round(core, -2):,.0f} core-hours by the fit, and {round(core * low, -2):,.0f} to "
            f"{round(core * high, -2):,.0f} if every cation ran as far from the fit as the fastest or the slowest measured run "
            f"({min(hours):.1f}–{max(hours):.1f} h a cation, median {statistics.median(hours):.1f}); largest peak with the margin "
            f"{max(c.peak_gb for c in chosen):.1f} GB; {sum(c.in_manifest for c in chosen)} are pending rows of the manifest already.")


def report(found: Survey, chosen: list[Candidate], rule: Rule, models: CostModels, corpus_note: str = "") -> str:
    """The list's summary: the totals, how far the fit may be off, what the rule leaves out, and per kind what the corpus has
    and gains."""
    per_kind = Counter(c.kind for c in chosen)
    low, high = models.wall_ratio_range
    lines = [
        "# The cation list by kind", "",
        f"Rule: {rule.per_kind} cations per kind with those done counted in; at most {rule.max_atoms} atoms and {rule.cap_gb:g} GB, "
        f"for the pure aromatic hydrocarbons {rule.pah_max_atoms} atoms and {rule.pah_cap_gb:g} GB; spread over the sizes within a kind.",
        "", _totals(chosen, models), "",
        f"Times and peaks: a power-law fit on {models.runs} finished cation runs of at most {models.largest_functions} 6-31G* "
        f"functions; {sum(c.extrapolated for c in chosen)} cations of the list are larger — an extrapolation, marked in the list. "
        f"Measured peaks lie up to {models.peak_margin:.2f} times above the fit, and the memory caps are held against the fit times "
        f"that margin. Measured times lie between {low:.2f} and {high:.2f} times the fit. "
        + (f"Set aside as no measurement of one calculation's time (more than {OUTLIER_FACTOR:g} times from the fit of all runs): "
           f"{', '.join(models.set_aside)}. " if models.set_aside else "")
        + f"**{sum(c.near_cap for c in chosen)} cations are extrapolations above {NEAR_CAP:.0%} of their memory cap** (marked "
        "`near_cap`): they stay on the list and want more memory than the cap when they are run.",
        *([corpus_note] if corpus_note else []), "",
        "Cations in the manifest whose parent the rule leaves out (pending / done):"]
    lines += [f"- {reason}: {found.left_out_pending[reason]} / {found.left_out_done[reason]}" for reason in REASONS]
    lines += ["", "| kind | neutral molecules computed | cations done | candidates | chosen | laptop hours |", "|---|---|---|---|---|---|"]
    lines += [f"| {kind} | {found.neutrals[kind]} | {found.done[kind]} | {len(found.candidates.get(kind, []))} | {per_kind[kind]} | "
              f"{sum(c.hours for c in chosen if c.kind == kind):.0f} |"
              for kind in sorted(set(ail.QUOTAS) | set(found.neutrals) | set(found.done), key=lambda k: (-found.neutrals[k], k))]
    return "\n".join(lines) + "\n"


def publish(texts: Mapping[Path, str]) -> None:
    """Write files that must not exist yet: every text to a temp file first, then each linked onto its name, which fails where
    the name is taken — nothing is ever written over a list."""
    taken = [str(path) for path in texts if path.exists()]
    if taken:
        raise FileExistsError(f"{taken} exist — a list is a record; name another folder")
    temps = {path: path.with_name(path.name + ".tmp") for path in texts}
    linked: list[Path] = []
    try:
        for path, text in texts.items():
            temps[path].write_text(text, encoding="utf-8", newline="\n")
        for path in texts:
            os.link(temps[path], path)
            linked.append(path)
    except OSError:
        for path in linked:   # all or nothing: a list without its report would close the folder for good
            path.unlink()
        raise
    finally:
        for temp in temps.values():
            temp.unlink(missing_ok=True)


def computed_neutrals(manifest: Mapping[str, Mapping[str, str]], corpus: Path) -> tuple[set[str], str]:
    """`anchor_plan.computed_ids` and a sentence for the report with its two counts. Refused where the corpus folder holds no
    shard Hessian: a checkout without the corpus data (a worktree before `tools/worktree_data.py link`) would otherwise give a
    shorter list without a word; the counts let two drawings be compared."""
    if not any(corpus.glob("shards_*/**/hessian_wb97x.npz")):
        raise FileNotFoundError(f"{corpus} holds no shard Hessian — the corpus data is not here; a list drawn without it is short")
    computed = ap.computed_ids(list(manifest.values()), corpus)
    marked = {i for i, row in manifest.items() if row["status"] == "done" and row["layer"] != CATION_LAYER}
    return computed, (f"Computed neutral molecules: {len(marked)} rows the manifest marks done and "
                      f"{len({i for i in computed - marked if i not in manifest or manifest[i]['layer'] != CATION_LAYER})} more with a "
                      "Hessian in a fetched shard.")


def main(argv: list[str] | None = None) -> int:
    """Survey the corpus, choose by the rule, write the list and its report into a folder that holds neither."""
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0], allow_abbrev=False)
    p.add_argument("--out-dir", type=Path, required=True, help="where cation_list.csv and cation_list.md go; neither may exist")
    for field in dataclasses.fields(Rule):
        p.add_argument("--" + field.name.replace("_", "-"), type=type(field.default), default=field.default)
    a = p.parse_args(argv)
    try:
        rule = Rule(**{field.name: getattr(a, field.name) for field in dataclasses.fields(Rule)})
    except ValueError as error:
        p.error(str(error))
    targets = [a.out_dir / LIST_NAME, a.out_dir / REPORT_NAME]
    if any(t.exists() for t in targets):
        p.error(f"{a.out_dir} already holds a cation list — a list is a record; name another folder")
    src = cp.Sources()
    manifest = cp.read_manifest(src.manifest)
    models = cost_models(src.cation_log, manifest)
    computed, corpus_note = computed_neutrals(manifest, src.corpus)
    found = survey(manifest, computed, models)
    chosen = choose(found, rule)
    text = report(found, chosen, rule, models, corpus_note)
    a.out_dir.mkdir(parents=True, exist_ok=True)
    publish({targets[0]: csv_text(chosen), targets[1]: text})
    print(f"written {targets[0]} and {targets[1]}: {len(chosen)} cations")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
