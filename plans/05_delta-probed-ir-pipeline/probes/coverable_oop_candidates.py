"""The candidates of the coverable out-of-plane screen (TASKS 210): each structure checked, each start geometry written.

    python probes/coverable_oop_candidates.py table
    python probes/coverable_oop_candidates.py start <candidate> --out <folder relative to the plan folder>

`table` checks every candidate's SMILES against what a chemist would state independently of it — formula, ring count and the
pattern of its hydrogens (how many CH groups stand alone, in twos, threes or fours along the rim) — and prints the list.
`start` writes what `probes/xtb_field_for_step.sh` needs to start a GFN2-xTB force field of one candidate:

    <out>/start/ref.json     symbols and geometry in bohr (the only two fields `xtb_hessians_for_qff.py opt` reads)
    <out>/start/start.json   where the geometry came from
    <out>/g_none/            an empty folder: the screen's sets file names a B3LYP side, and this candidate has none
    <out>/sets.json          the sets file `probes/anharmonic_coverage_screen.py` reads this candidate's field with

A candidate the corpus holds starts from its stored B3LYP minimum, once the manifest row of its corpus id is done and holds the
candidate's own molecule (canonical SMILES). Any other starts from an RDKit embedding relaxed with MMFF94,
which is a start and nothing more: the runner re-optimises it with the xtb binary (`--opt extreme`) before any Hessian. Such a
start is refused unless it is planar, because every candidate is a planar aromatic and a buckled start could end in another minimum.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from rdkit import Chem
from rdkit.Chem import AllChem
from rdkit.Chem.rdMolDescriptors import CalcMolFormula

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from s2_read import write_atomic  # noqa: E402

PLAN = HERE.parent
CORPUS = PLAN / "modules" / "05_support_predictor" / "corpus" / "molecules"
MANIFEST = PLAN / "modules" / "05_support_predictor" / "corpus" / "manifest.csv"
DONE = "done"
BOHR_PER_ANGSTROM = 1.0 / 0.529177210903
PLANAR_MAX_ANGSTROM = 0.02     # largest distance of an atom from the molecule's best plane in an RDKit start
EMBED_SEED = 20261120


@dataclass(frozen=True)
class Candidate:
    """One molecule of the screen and the facts its SMILES must reproduce."""

    key: str
    name: str
    smiles: str
    formula: str
    rings: int
    rim: tuple[int, int, int, int]   # CH groups along the rim standing alone, in twos, in threes, in fours
    corpus_id: str | None
    why: str


CANDIDATES = (
    Candidate("benzo_ghi_perylene", "benzo[ghi]perylene", "c1cc2ccc3ccc4ccc5cccc6c(c1)c2c3c4c56", "C22H12", 6, (0, 3, 2, 0),
              "D_210c3076e6", "coronene with one rim ring removed: the nearest shape to the one molecule that has such modes"),
    Candidate("anthanthrene", "anthanthrene", "C1=CC2=C3C(=C1)C=C4C=CC5=C6C4=C3C(=CC6=CC=C5)C=C2", "C22H12", 6, (2, 2, 2, 0),
              None, "the other compact C22H12, with two lone CH groups: the 11.2 µm kind of hydrogen coronene lacks"),
    Candidate("perylene", "perylene", "c1cc2cccc3c4cccc5cccc(c(c1)c23)c54", "C20H12", 5, (0, 0, 4, 0),
              "P3_018f8ce9da", "two naphthalenes joined at their peri positions; its central ring holds no Clar sextet: a contrast"),
    Candidate("benzo_e_pyrene", "benzo[e]pyrene", "c1ccc2c(c1)c1cccc3ccc4cccc2c4c31", "C20H12", 5, (0, 1, 2, 1),
              "P3_2b5a6c3201", "pyrene with a ring added on its side: a contrast between a compact core and an attached ring"),
    Candidate("benzo_a_pyrene", "benzo[a]pyrene", "c1ccc2c(c1)cc1ccc3cccc4ccc2c1c34", "C20H12", 5, (1, 2, 1, 1),
              "P3_a48efac7c7", "the less symmetric isomer of benzo[e]pyrene, with one lone CH group"),
    Candidate("triphenylene", "triphenylene", "c1ccc2c(c1)c1ccccc1c1ccccc21", "C18H12", 4, (0, 0, 0, 3),
              None, "threefold symmetric and compact, yet with no interior carbon: separates symmetry from compactness"),
    Candidate("peropyrene", "peropyrene", "c1cc2ccc3c4ccc5cccc6ccc(c7ccc(c1)c2c37)c4c56", "C26H14", 7, (0, 4, 2, 0),
              "T_2f846bd4a9", "the next compact size above coronene on the pyrene side"),
    Candidate("ovalene", "ovalene", "c1cc2ccc3cc4ccc5ccc6ccc7cc8ccc1c1c2c3c2c4c5c6c7c2c81", "C32H14", 10, (2, 6, 0, 0),
              "T_c874e3c6cf", "coronene's larger sibling, with two lone CH groups"),
)


def by_key(key: str) -> Candidate:
    """The candidate of that key."""
    found = [c for c in CANDIDATES if c.key == key]
    if not found:
        raise ValueError(f"no candidate '{key}'; one of {[c.key for c in CANDIDATES]}")
    return found[0]


def rim_pattern(mol: Chem.Mol) -> tuple[int, int, int, int]:
    """How many runs of 1, 2, 3 and 4 neighbouring CH carbons the molecule's rim has."""
    ch = {a.GetIdx() for a in mol.GetAtoms() if a.GetSymbol() == "C" and a.GetTotalNumHs() == 1}
    seen: set[int] = set()
    sizes = []
    for first in sorted(ch):
        if first in seen:
            continue
        run, todo = set(), [first]
        while todo:
            i = todo.pop()
            if i in run:
                continue
            run.add(i)
            todo.extend(n.GetIdx() for n in mol.GetAtomWithIdx(i).GetNeighbors() if n.GetIdx() in ch)
        seen |= run
        sizes.append(len(run))
    if any(s > 4 for s in sizes):
        raise ValueError(f"a run of {max(sizes)} neighbouring CH carbons: not a fused aromatic rim")
    return (sizes.count(1), sizes.count(2), sizes.count(3), sizes.count(4))


def checked(c: Candidate) -> Chem.Mol:
    """The candidate's molecule, refused unless its SMILES gives the stated formula, ring count and rim pattern."""
    mol = Chem.MolFromSmiles(c.smiles)
    if mol is None:
        raise ValueError(f"{c.key}: RDKit cannot read '{c.smiles}'")
    found = (CalcMolFormula(mol), mol.GetRingInfo().NumRings(), rim_pattern(mol))
    if found != (c.formula, c.rings, c.rim):
        raise ValueError(f"{c.key}: the SMILES gives {found}, stated {(c.formula, c.rings, c.rim)}")
    if not all(a.GetIsAromatic() for a in mol.GetAtoms()):
        raise ValueError(f"{c.key}: not every carbon is aromatic")
    return mol


def distinct_structures() -> dict[str, str]:
    """Every candidate's canonical SMILES, refused when two candidates are the same molecule."""
    canonical = {c.key: Chem.MolToSmiles(checked(c)) for c in CANDIDATES}
    if len(set(canonical.values())) != len(canonical):
        raise ValueError(f"two candidates are one molecule: {canonical}")
    return canonical


def embedded(c: Candidate) -> tuple[list[str], np.ndarray]:
    """An RDKit start in bohr: one ETKDG embedding relaxed with MMFF94, refused unless it converged and is planar."""
    mol = Chem.AddHs(checked(c))
    if AllChem.EmbedMolecule(mol, randomSeed=EMBED_SEED) != 0:
        raise RuntimeError(f"{c.key}: RDKit's embedding failed")
    relaxed = AllChem.MMFFOptimizeMolecule(mol, maxIters=5000)
    if relaxed != 0:
        why = "MMFF94 has no parameters for it" if relaxed == -1 else "MMFF94 did not converge"
        raise RuntimeError(f"{c.key}: {why}")
    xyz = np.asarray(mol.GetConformer().GetPositions(), float)
    centred = xyz - xyz.mean(axis=0)
    normal = np.linalg.svd(centred)[2][-1]
    off_plane = float(np.abs(centred @ normal).max())
    if off_plane > PLANAR_MAX_ANGSTROM:
        raise RuntimeError(f"{c.key}: the RDKit start is {off_plane:.3f} Å off its plane (limit {PLANAR_MAX_ANGSTROM})")
    return [a.GetSymbol() for a in mol.GetAtoms()], xyz * BOHR_PER_ANGSTROM


def manifest_rows() -> dict[str, dict[str, str]]:
    """The corpus manifest's rows by id."""
    with MANIFEST.open(encoding="utf-8", newline="") as fh:
        return {row["id"]: row for row in csv.DictReader(fh)}


def corpus_minimum(c: Candidate) -> tuple[list[str], np.ndarray]:
    """The corpus molecule's stored B3LYP minimum in bohr, refused unless the manifest row is done and holds the candidate's
    molecule (two C22H12 isomers share a formula), and unless the stored atoms are the candidate's formula."""
    if c.corpus_id is None:
        raise ValueError(f"{c.key}: no corpus id")
    row = manifest_rows().get(c.corpus_id)
    if row is None or row["status"] != DONE:
        raise ValueError(f"{c.key}: corpus {c.corpus_id} is not a done row of the manifest ({row and row['status']})")
    if Chem.MolToSmiles(Chem.MolFromSmiles(row["smiles"])) != Chem.MolToSmiles(checked(c)):
        raise ValueError(f"{c.key}: corpus {c.corpus_id} holds {row['smiles']}, another molecule")
    record = json.loads((CORPUS / c.corpus_id / "geometry.json").read_text(encoding="utf-8"))
    symbols = [s.capitalize() for s in record["symbols"]]
    formula = f"C{symbols.count('C')}H{symbols.count('H')}"
    if formula != c.formula or len(symbols) != symbols.count("C") + symbols.count("H"):
        raise ValueError(f"{c.key}: corpus {c.corpus_id} holds {formula} in {len(symbols)} atoms, stated {c.formula}")
    return symbols, np.asarray(record["coords_bohr"], float).reshape(-1, 3)


def write_start(c: Candidate, out: str) -> dict[str, str]:
    """Write the candidate's start record and sets file under PLAN/<out>; `out` is relative to the plan folder."""
    folder = PLAN / out
    target = folder / "start" / "ref.json"
    if target.exists():
        raise ValueError(f"{target} exists: a start record is never overwritten")
    if c.corpus_id is None:
        (symbols, coords), source = embedded(c), f"RDKit ETKDG (seed {EMBED_SEED}) + MMFF94 of '{c.smiles}': a start, re-optimised by xtb"
    else:
        (symbols, coords), source = corpus_minimum(c), f"the corpus B3LYP minimum of {c.corpus_id} (geometry.json)"
    (folder / "start").mkdir(parents=True, exist_ok=True)
    (folder / "g_none").mkdir(exist_ok=True)
    record = {"candidate": c.key, "name": c.name, "smiles": c.smiles, "formula": c.formula, "atoms": len(symbols), "source": source}
    write_atomic(str(target), json.dumps({"driver": "hessian", "molecule": {"symbols": symbols, "geometry": coords.ravel().tolist()},
                                          "start_of": "a GFN2-xTB force field; no Hessian is stored here", "source": source}))
    write_atomic(str(folder / "start" / "start.json"), json.dumps(record, indent=1))
    write_atomic(str(folder / "sets.json"), json.dumps([{
        "name": c.key, "root": f"{out}/g_none", "selection": f"{out}/field/selection.json", "gvpt2_dir": f"{out}/g_none",
        "xtb_root": f"{out}/field/xtb", "xtb_gvpt2_dir": f"{out}/field/gvpt2_x"}], indent=1))
    return record


def table_lines() -> list[str]:
    """The checked list: one line per candidate."""
    canonical = distinct_structures()
    lines = ["key\tname\tformula\tatoms\tmodes\thessians\trings\trim (1,2,3,4)\tcorpus\tcanonical SMILES"]
    for c in CANDIDATES:
        atoms = Chem.AddHs(checked(c)).GetNumAtoms()
        modes = 3 * atoms - 6
        lines.append(f"{c.key}\t{c.name}\t{c.formula}\t{atoms}\t{modes}\t{2 * modes + 1}\t{c.rings}\t{c.rim}\t"
                     f"{c.corpus_id or '-'}\t{canonical[c.key]}")
    return lines


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=str(__doc__).splitlines()[0])
    sub = ap.add_subparsers(dest="command", required=True)
    sub.add_parser("table", help="check every candidate and print the list")
    start = sub.add_parser("start", help="write one candidate's start record and sets file")
    start.add_argument("candidate")
    start.add_argument("--out", required=True, help="the candidate's folder, relative to the plan folder")
    a = ap.parse_args(argv)
    if a.command == "table":
        print("\n".join(table_lines()))
    else:
        print(json.dumps(write_start(by_key(a.candidate), a.out), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
