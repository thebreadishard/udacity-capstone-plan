"""Which cations could carry a CCSD(T) anchor, and at what price (TASKS 354) — a proposal table, nothing computed.

The pool is every cation with DFT rows or on the approved list of cations: the manifest's cation layer (status done) and the rows of
`cation_list.csv` (`probes/cation_list_by_kind.py`). Per kind of the list of 600 the cheapest `per_kind` cations are proposed, where
- a cation whose neutral's computed geometry has a symmetry operation of order three or more (a threefold or higher axis, proper or
  improper) or is linear is left out: such a point group has degenerate orbitals, the cation of a degenerate highest orbital is a
  Jahn–Teller case, and a harmonic Hessian at one minimum is not a reference there (the registration of 1 Dec 2026, TASKS 357). The
  rule errs to the safe side — a group with degenerate species does not make the highest orbital one of them — and it reads the
  neutral's geometry as computed, so a molecule only nearly symmetric is kept;
- the price of one anchor is 6·N UHF-CCSD(T)/cc-pVDZ gradients (an open-shell anchor is differenced over every coordinate), each
  scaled from the one measured gradient — benzene⁺, 114 functions, 7,017 s on the laptop in the blocked Python code (26 Oct 2026) —
  with the seventh power of the function count. One point and a power law: an estimate within a factor of a few, good for ranking
  and for an order of magnitude, not for a budget line. A second column divides by the factor the same step gained in C for closed
  shells (14, pyscf pull request 3470), which the open-shell kernels of TASKS 359 have yet to show.

Writes cation_anchor_selection.csv and .md into --out-dir and never over an existing file.
"""
from __future__ import annotations

import argparse
import csv
import dataclasses
import io
import json
import math
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

import anchor_ideal_list as ail
import cation_list_by_kind as clk
import compute_prices as cp
import numpy as np
from e8_symmetry import point_group_ops
from rdkit import Chem

LIST_NAME, REPORT_NAME = "cation_anchor_selection.csv", "cation_anchor_selection.md"
FUNCTIONS_CCPVDZ = {"H": 5, "C": 14, "N": 14, "O": 14, "P": 18, "S": 18}
COLUMNS = ("kind", "name", "neutral_smiles", "source", "n_atoms", "functions_ccpvdz", "gradients", "hours_python", "hours_c")
TWICE, OUT_OF_SCOPE, NO_GEOMETRY = "the same molecule twice", "outside the list of 600's scope", "no geometry of the neutral on this machine"
DEGENERATE = "a threefold or higher axis in the neutral's geometry, or linear (degenerate orbitals: a Jahn–Teller case)"
REASONS = (TWICE, OUT_OF_SCOPE, NO_GEOMETRY, DEGENERATE)


@dataclass(frozen=True)
class Rule:
    """The selection's settings; the defaults are the proposal of TASKS 354."""

    per_kind: int = 3
    reference_functions: int = 114        # benzene⁺ in cc-pVDZ
    reference_seconds: float = 7017.0     # one blocked-Python UHF-CCSD(T) gradient of it on the laptop
    exponent: float = 7.0                 # o³v⁴
    c_factor: float = 14.0                # the closed-shell (T) kernels' gain in C; unmeasured for open shells

    def __post_init__(self) -> None:
        if isinstance(self.per_kind, bool) or not isinstance(self.per_kind, int) or self.per_kind < 1:
            raise ValueError(f"a selection rule takes a whole number of cations per kind, at least one: {self}")
        if not all(value > 0 for value in (self.reference_functions, self.reference_seconds, self.exponent, self.c_factor)):   # a NaN fails
            raise ValueError(f"a selection rule needs positive price settings: {self}")


@dataclass(frozen=True)
class Entry:
    """One cation of the pool before it is judged: where it comes from and its neutral's SMILES and geometry (None: not here)."""

    source: str
    name: str
    smiles: str
    geometry: tuple[list[str], np.ndarray] | None


@dataclass(frozen=True)
class Cation:
    kind: str
    name: str
    neutral_smiles: str
    source: str
    n_atoms: int
    functions_ccpvdz: int

    def priced(self, rule: Rule) -> dict[str, str | int]:
        gradients = 6 * self.n_atoms
        hours = gradients * rule.reference_seconds * (self.functions_ccpvdz / rule.reference_functions) ** rule.exponent / 3600
        return {**dataclasses.asdict(self), "gradients": gradients, "hours_python": round(hours), "hours_c": round(hours / rule.c_factor)}


def _molecule(smiles: str) -> Chem.Mol:
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        raise ValueError(f"not a readable SMILES: {smiles!r}")
    return mol


def sizes(smiles: str) -> tuple[int, int]:
    """Return (atoms, cc-pVDZ functions) of the molecule with its hydrogens; an element without a count is refused."""
    symbols = [atom.GetSymbol() for atom in Chem.AddHs(_molecule(smiles)).GetAtoms()]
    unknown = sorted(set(symbols) - set(FUNCTIONS_CCPVDZ))
    if unknown:
        raise ValueError(f"{smiles}: no cc-pVDZ function count for {unknown}")
    return len(symbols), sum(FUNCTIONS_CCPVDZ[s] for s in symbols)


def _order(permutation: Sequence[int]) -> int:
    """The order of a permutation: the least common multiple of its cycle lengths."""
    seen, order = set(), 1
    for start in range(len(permutation)):
        length, at = 0, start
        while at not in seen:
            seen.add(at)
            at = permutation[at]
            length += 1
        if length:
            order = math.lcm(order, length)
    return order


def degenerate_symmetry(symbols: list[str], coords_bohr: np.ndarray) -> bool:
    """Whether the geometry's point group has degenerate species: it holds an operation whose atom permutation has order three or
    more (C3, C4, S4, C6 …), or the molecule is linear. D2h, C2v, D2 and the like have operations of order two only."""
    try:
        operations = point_group_ops(symbols, np.asarray(coords_bohr, float))
    except ValueError as linear:
        if "linear" not in str(linear):
            raise
        return True
    return any(_order(permutation) >= 3 for _, permutation in operations)


def geometry_of(neutral_ids: Iterable[str], corpus: Path) -> tuple[list[str], np.ndarray] | None:
    """The computed geometry of the first of the ids that has one in the corpus (merged, or in a fetched shard), else None."""
    for neutral_id in neutral_ids:
        candidates = [corpus / "molecules" / neutral_id / "geometry.json", *sorted(corpus.glob(f"shards_*/**/{neutral_id}/geometry.json"))]
        for path in candidates:
            if path.exists():
                with path.open(encoding="utf-8") as handle:
                    stored = json.load(handle)
                return stored["symbols"], np.array(stored["coords_bohr"], float)
    return None


def done_cations(manifest: Mapping[str, Mapping[str, str]], corpus: Path) -> list[Entry]:
    """Every cation the manifest marks done, with its neutral's SMILES and geometry (a molecule may have a neutral row in two layers)."""
    neutrals: dict[str, list[str]] = {}
    for neutral_id, row in sorted(manifest.items()):
        if row["layer"] != clk.CATION_LAYER and row["smiles"]:
            neutrals.setdefault(neutral_id.split("_", 1)[1], []).append(neutral_id)
    found = []
    for cation_id, row in sorted(manifest.items()):
        if row["layer"] != clk.CATION_LAYER or row["status"] != "done":
            continue
        ids = neutrals.get(cation_id.split("_", 1)[1])
        if not ids:
            raise ValueError(f"{cation_id} is done and has no neutral row of its molecule")
        first = manifest[ids[0]]
        found.append(Entry(cation_id, first.get("name") or cation_id, first["smiles"], geometry_of(ids, corpus)))
    return found


def listed_cations(list_csv: Path, corpus: Path) -> list[Entry]:
    """Every row of the approved cation list, with its neutral parent's SMILES and geometry."""
    with list_csv.open(encoding="utf-8", newline="") as handle:
        return [Entry(row["id"], row["name"], row["parent_smiles"], geometry_of([row["parent_id"]], corpus)) for row in csv.DictReader(handle)]


def left_out(entry: Entry, seen: set[str]) -> str | None:
    """Why a cation of the pool cannot be proposed, or None; the first reason that holds, a repeated molecule before any other."""
    canonical = Chem.MolToSmiles(_molecule(entry.smiles))
    if canonical in seen:
        return TWICE
    seen.add(canonical)
    if clk.left_out(entry.smiles):
        return OUT_OF_SCOPE
    if entry.geometry is None:
        return NO_GEOMETRY
    return DEGENERATE if degenerate_symmetry(*entry.geometry) else None


def pool(entries: Iterable[Entry]) -> tuple[list[Cation], dict[str, int]]:
    """The cations that may carry an anchor, one per molecule, and a count per reason of those left out."""
    kept: list[Cation] = []
    out = dict.fromkeys(REASONS, 0)
    seen: set[str] = set()
    for entry in entries:
        reason = left_out(entry, seen)
        if reason:
            out[reason] += 1
        else:
            mol = _molecule(entry.smiles)
            kept.append(Cation(ail.classify(mol), entry.name, Chem.MolToSmiles(mol), entry.source, *sizes(entry.smiles)))
    return kept, out


def choose(cations: list[Cation], rule: Rule) -> list[Cation]:
    """The `per_kind` cations with the fewest functions of every kind; ties by atoms, then by SMILES, so that a drawing repeats."""
    chosen: list[Cation] = []
    for kind in sorted({c.kind for c in cations}):
        ranked = sorted((c for c in cations if c.kind == kind), key=lambda c: (c.functions_ccpvdz, c.n_atoms, c.neutral_smiles))
        chosen += ranked[: rule.per_kind]
    return chosen


def csv_text(chosen: list[Cation], rule: Rule) -> str:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=COLUMNS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(c.priced(rule) for c in chosen)
    return buffer.getvalue()


def report(chosen: list[Cation], n_pool: int, out: Mapping[str, int], rule: Rule) -> str:
    rows = [c.priced(rule) for c in chosen]
    python_hours, c_hours = sum(r["hours_python"] for r in rows), sum(r["hours_c"] for r in rows)
    lines = [
        "# Cation anchors: a proposal (TASKS 354)", "",
        f"{len(chosen)} cations, the {rule.per_kind} with the fewest cc-pVDZ functions of every kind, from a pool of {n_pool}. Left out: "
        + "; ".join(f"{n} — {reason}" for reason, n in out.items()) + ".", "",
        f"Price of all: about {python_hours:,} laptop hours on the blocked Python code, about {c_hours:,} if the open-shell kernels gain "
        f"the closed-shell factor {rule.c_factor:g} in C. One measured gradient (benzene⁺, {rule.reference_seconds:,.0f} s) and a power "
        f"law of {rule.exponent:g}: an order of magnitude, not a budget line. The MP2 basis step is not in it.", "",
        "| kind | cation of | atoms | functions | gradients | h (Python) | h (C) |", "|---|---|---|---|---|---|---|",
        *(f"| {r['kind']} | {r['name']} | {r['n_atoms']} | {r['functions_ccpvdz']} | {r['gradients']} | {r['hours_python']:,} | {r['hours_c']:,} |"
          for r in rows), "",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    """Draw the proposal from the manifest and the approved list, and write it into a folder that holds neither file."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0], allow_abbrev=False)
    parser.add_argument("--list-csv", type=Path, required=True, help="the approved cation list (cation_list.csv)")
    parser.add_argument("--out-dir", type=Path, required=True, help=f"where {LIST_NAME} and {REPORT_NAME} go; neither may exist")
    for field in dataclasses.fields(Rule):
        parser.add_argument("--" + field.name.replace("_", "-"), type=type(field.default), default=field.default)
    args = parser.parse_args(argv)
    try:
        rule = Rule(**{field.name: getattr(args, field.name) for field in dataclasses.fields(Rule)})
    except ValueError as error:
        parser.error(str(error))
    targets = [args.out_dir / LIST_NAME, args.out_dir / REPORT_NAME]
    if any(target.exists() for target in targets):
        parser.error(f"{args.out_dir} already holds a selection — a proposal is a record; name another folder")
    sources = cp.Sources()
    manifest = cp.read_manifest(sources.manifest)
    cations, out = pool([*done_cations(manifest, sources.corpus), *listed_cations(args.list_csv, sources.corpus)])
    chosen = choose(cations, rule)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    clk.publish({targets[0]: csv_text(chosen, rule), targets[1]: report(chosen, len(cations), out, rule)})
    print(f"written {targets[0]} and {targets[1]}: {len(chosen)} cations")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
