"""UHF/cc-pVDZ survey of the proposed cation anchors (TASKS 357's pilot, part 1): per cation the spin contamination and how near
its UHF solution is to an internal instability — the table the open-shell registration lacks and that sets rule R3's line by
amendment. Nothing computed here is an anchor or a label.

Two steps on two interpreters:
  prepare  (Windows, rdkit): the geometries of the selection's cations into one JSON file — always the neutral parent's computed
           geometry (a vertical cation), and the cation's own DFT minimum where the corpus already holds one (an adiabatic cation);
  run      (WSL, pyscf master with `cc/uccsd_t_blocked.py`): per geometry a stable UHF, <S²> and the lowest eigenvalue of the
           UHF orbital Hessian, appended as one JSON line, so that a stopped run resumes where it stopped; pyscf's own log
           goes to `pyscf.log` beside the record;
  retry    (WSL): the geometries a record holds as not converged, again, with a higher SCF cycle limit and a level shift,
           into a new record in a folder of its own.

The registration asks for the cation's own geometry. Most cations of the selection have none yet: computing them is DFT of the
list, which waits for the supervisor. The vertical numbers are therefore the survey's main column, and the cations that have both
show how far the geometry moves the two diagnostics.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import time
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import TextIO

VERTICAL, ADIABATIC = "neutral geometry", "cation geometry"
SCF_TOL = 1e-11            # the anchor runner's (e8_cc_hessian_fd.SCF_TOL)
STABILITY_ROUNDS = 3
NOT_CONVERGED = "UHF not converged"   # the start of open_shell_cc.stable_uhf's refusal for an SCF that ran out of cycles


@dataclass(frozen=True)
class Geometry:
    """One geometry to survey: which cation, which kind of geometry, and where the coordinates come from."""

    name: str
    source: str
    kind: str
    origin: str
    symbols: list[str]
    coords_bohr: list[list[float]]


@dataclass(frozen=True)
class Outcome:
    """What the survey records for one geometry; `refused` names the reason when no stable UHF was found.

    `orbital_hessian_lowest` is in Eh on pyscf's scale (`scf/stability.py::uhf_internal` doubles the orbital Hessian), from a
    Davidson solve converged to about 1e-4; pyscf calls a solution stable down to -1e-5, so a slightly negative value can be
    recorded for a stable UHF.
    """

    name: str
    source: str
    kind: str
    n_atoms: int
    nao: int
    s2: float | None
    s2_excess: float | None
    orbital_hessian_lowest: float | None
    stability_restarts: int | None
    e_uhf: float | None
    seconds: float
    refused: str | None
    pyscf: str
    max_cycle: int
    level_shift: float


def cation_geometry(source: str, corpus: Path) -> tuple[list[str], list[list[float]], str] | None:
    """The cation's own computed geometry (charge +1, doublet) from the corpus or a fetched shard, else None."""
    candidates = [corpus / "molecules" / source / "geometry.json", *sorted(corpus.glob(f"shards_*/**/{source}/geometry.json"))]
    for path in candidates:
        if path.exists():
            stored = json.loads(path.read_text(encoding="utf-8"))
            if (stored.get("charge"), stored.get("multiplicity")) != (1, 2):
                raise ValueError(f"{path} is not a doublet cation: charge {stored.get('charge')}, multiplicity {stored.get('multiplicity')}")
            return stored["symbols"], stored["coords_bohr"], str(path)
    return None


def prepare(selection_csv: Path, list_csv: Path, out: Path) -> int:
    """Write the geometries of every cation of the selection: the neutral's always, the cation's own where it exists."""
    if out.exists():
        raise SystemExit(f"{out} exists — a survey's input is a record; name another file")
    # rdkit: the Windows interpreter only, so imported here and not at the top
    import cation_anchor_selection as cas
    import compute_prices as cp

    sources = cp.Sources()
    manifest = cp.read_manifest(sources.manifest)
    neutral_of = {entry.source: entry for entry in [*cas.done_cations(manifest, sources.corpus),
                                                     *cas.listed_cations(list_csv, sources.corpus)]}
    geometries = []
    with selection_csv.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    for row in rows:
        entry = neutral_of.get(row["source"])
        if entry is None or entry.geometry is None:
            raise SystemExit(f"{row['name']} ({row['source']}): no neutral geometry, though the selection had one")
        symbols, coords = entry.geometry
        geometries.append(Geometry(row["name"], row["source"], VERTICAL, "neutral parent", list(symbols), coords.tolist()))
        own = cation_geometry(row["source"], sources.corpus)
        if own is not None:
            geometries.append(Geometry(row["name"], row["source"], ADIABATIC, own[2], own[0], own[1]))
    out.write_text(json.dumps([asdict(g) for g in geometries], indent=1), encoding="utf-8")
    print(f"written {out}: {len(rows)} cations, {len(geometries)} geometries "
          f"({sum(g.kind == ADIABATIC for g in geometries)} with the cation's own geometry)")
    return 0


def survey_one(geometry: Geometry, log: TextIO) -> Outcome:
    """A stable UHF of the doublet cation at one geometry and its two diagnostics; a refusal of the SCF is recorded, not raised.

    The molecule's checks (open shell, no point-group symmetry, a pyscf with the blocked open-shell code) raise: they are about
    the run, not about the cation, and a record of them would be resumed as done."""
    import library_log
    import open_shell_cc as osc
    import pyscf
    from open_shell_anchor_gate import expected_s2

    mol = library_log.pyscf_mole(log, atom=list(zip(geometry.symbols, geometry.coords_bohr, strict=True)), unit="Bohr",
                                 basis="cc-pvdz", charge=1, spin=1, symmetry=False)
    osc.require_open_shell(mol)
    tolerances = osc.Tolerances(scf=SCF_TOL, cc=1e-8, cc_normt=1e-6, t_lambda=1e-8, stability_rounds=STABILITY_ROUNDS)
    start = time.perf_counter()
    try:
        mf, restarts, lowest = osc.stable_uhf(mol, tolerances)
    except osc.OpenShellRefusal as refusal:
        return Outcome(geometry.name, geometry.source, geometry.kind, mol.natm, mol.nao, None, None, None, None, None,
                       time.perf_counter() - start, str(refusal), pyscf.__version__, *scf_settings())
    s2 = osc.spin_contamination(mf, mol.spin, refuse_above_line=False)
    return Outcome(geometry.name, geometry.source, geometry.kind, mol.natm, mol.nao, s2, s2 - expected_s2(mol.spin), lowest,
                   restarts, float(mf.e_tot), time.perf_counter() - start, None, pyscf.__version__, *scf_settings())


def scf_settings() -> tuple[int, float]:
    """The SCF cycle limit and level shift the survey's UHFs are built with (pyscf's class defaults unless `scf_aids` set them)."""
    from pyscf.scf import hf

    return int(hf.SCF.max_cycle), float(hf.SCF.level_shift)


@contextmanager
def scf_aids(cycles: int, level_shift: float) -> Iterator[None]:
    """A higher cycle limit and a level shift for the UHFs built inside. `open_shell_cc.stable_uhf` builds them itself with the
    class defaults (50 cycles, no shift); some cations' DIIS hops between near-degenerate states at the survey's tolerance, which
    a level shift damps. The shift moves the virtual levels during the iterations only: the converged solution is the same."""
    from pyscf.scf import hf

    if cycles < 1 or level_shift < 0:
        raise ValueError(f"an SCF aid takes a positive cycle limit and a non-negative shift, not {cycles} and {level_shift}")
    old = hf.SCF.max_cycle, hf.SCF.level_shift
    hf.SCF.max_cycle, hf.SCF.level_shift = cycles, level_shift
    try:
        yield
    finally:
        hf.SCF.max_cycle, hf.SCF.level_shift = old


def records(record: Path) -> Iterator[dict]:
    """The outcomes of a record, one per line; a line that is not JSON stops the run with its number."""
    for number, line in enumerate(record.read_text(encoding="utf-8").splitlines(), 1):
        try:
            yield json.loads(line)
        except json.JSONDecodeError:
            raise SystemExit(f"{record} line {number} is not a JSON record (a run killed while writing?): "
                             "set the line aside before resuming") from None


def surveyed(record: Path) -> set[tuple[str, str]]:
    """The (source, kind) pairs already in the record."""
    return {(o["source"], o["kind"]) for o in records(record)} if record.exists() else set()


def run(geometries_json: Path, record: Path) -> int:
    """Survey every geometry not yet in the record, smallest first, one JSON line each."""
    geometries = [Geometry(**g) for g in json.loads(geometries_json.read_text(encoding="utf-8"))]
    done = surveyed(record)
    todo = sorted((g for g in geometries if (g.source, g.kind) not in done), key=lambda g: len(g.symbols))
    print(f"=== (SURVEY) start: {len(todo)} of {len(geometries)} geometries to do", flush=True)
    with record.with_name("pyscf.log").open("a", encoding="utf-8") as log:
        for number, geometry in enumerate(todo, 1):
            outcome = survey_one(geometry, log)
            write_and_report(record, outcome, number, len(todo))
    print("=== (SURVEY) all done", flush=True)
    return 0


def not_converged(record: Path) -> set[tuple[str, str]]:
    """The (source, kind) pairs a record holds as refused because the UHF ran out of SCF cycles."""
    return {(o["source"], o["kind"]) for o in records(record) if (o.get("refused") or "").startswith(NOT_CONVERGED)}


def retry(geometries_json: Path, refused_in: Path, record: Path, cycles: int, level_shift: float) -> int:
    """Survey again, into `record` in a folder of its own, the geometries `refused_in` holds as not converged, with SCF aids."""
    if record.parent.resolve() == refused_in.parent.resolve():
        raise SystemExit("a retry writes into a folder of its own (its pyscf.log would mix with the first run's): "
                         "give --record in another folder than --refused-in")
    again = not_converged(refused_in)
    geometries = [g for g in json.loads(geometries_json.read_text(encoding="utf-8")) if (g["source"], g["kind"]) in again]
    if not again or len(geometries) != len(again) or {(g["source"], g["kind"]) for g in geometries} != again:
        raise SystemExit(f"{len(again)} not-converged lines in {refused_in}, {len(geometries)} of them in {geometries_json}: "
                         "nothing to retry, or the wrong geometries file")
    subset = record.with_name(record.stem + "_geometries.json")
    tmp = subset.with_name(subset.name + ".tmp")
    tmp.write_text(json.dumps(geometries, indent=1), encoding="utf-8")
    os.replace(tmp, subset)
    print(f"=== (SURVEY) retry of {len(geometries)} geometries with {cycles} SCF cycles and a level shift of {level_shift} Eh",
          flush=True)
    with scf_aids(cycles, level_shift):
        return run(subset, record)


def write_and_report(record: Path, outcome: Outcome, number: int, total: int) -> None:
    """Append one outcome to the record and print its progress line."""
    with record.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(asdict(outcome)) + "\n")
    verdict = outcome.refused or (f"<S2> excess {outcome.s2_excess:.4f}, lowest orbital-Hessian eigenvalue "
                                  f"{outcome.orbital_hessian_lowest:.4f}, {outcome.stability_restarts} re-starts")
    print(f"  S_{number}/{total} {outcome.name} ({outcome.kind}, {outcome.nao} functions, {outcome.seconds:.0f} s): {verdict}",
          flush=True)


def main(argv: list[str] | None = None) -> int:
    """Run one of the three steps from the command line."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0], allow_abbrev=False)
    steps = parser.add_subparsers(dest="step", required=True)
    first = steps.add_parser("prepare", help="write the geometries (Windows python, rdkit)")
    first.add_argument("--selection-csv", type=Path, required=True)
    first.add_argument("--list-csv", type=Path, required=True, help="the approved cation list (cation_list.csv)")
    first.add_argument("--out", type=Path, required=True)
    second = steps.add_parser("run", help="survey the geometries (WSL, pyscf master)")
    second.add_argument("--geometries", type=Path, required=True)
    second.add_argument("--record", type=Path, required=True, help="JSON lines, appended; an existing file is resumed")
    third = steps.add_parser("retry", help="survey the not-converged geometries again with SCF aids (WSL)")
    third.add_argument("--geometries", type=Path, required=True)
    third.add_argument("--refused-in", type=Path, required=True, help="the record whose not-converged lines to retry")
    third.add_argument("--record", type=Path, required=True, help="a new record for the retry (resumed if it exists)")
    third.add_argument("--max-cycle", type=int, required=True)
    third.add_argument("--level-shift", type=float, required=True, help="Eh; damps DIIS hopping, not the result")
    args = parser.parse_args(argv)
    if args.step == "prepare":
        return prepare(args.selection_csv, args.list_csv, args.out)
    if args.step == "retry":
        return retry(args.geometries, args.refused_in, args.record, args.max_cycle, args.level_shift)
    return run(args.geometries, args.record)


if __name__ == "__main__":
    sys.exit(main())
