"""The read of a frozen split (TASKS 448, 455): aromir's evaluation of a set of networks, cell by cell, on the split's own sets.

    python split_read.py tests      <aromir src> <split folder> <molecule folders> <release folder> <training record> [...]
    python split_read.py validation <aromir src> <split folder> <molecule folders> <release folder> <training record> [...]

`tests` is the registered read: all test sets of the split in one call, written to `<release folder>/split_read_tests.json`,
which is never overwritten — a test set is read once. `validation` reads the molecules every seed stopped on, for the
learning curve and the choice between recipes; its numbers are no test of anything.

The molecules are taken from the split folder's id files and from nowhere else: `<molecule folders>` holds one folder per set,
named as the set's id file, with the molecules in aromir's layout (`NNN_<id>.npz`), and a molecule the id file does not list is
refused. A listed molecule without a file has dropped out (no usable labels) and is named in the record. Every training
record must name this split folder's checksums.

aromir's `evaluate` is run first: it refuses a molecule outside the scope and release networks. Then every molecule is read
once more as `evaluation.molecule_errors` reads it, keeping the ωB97X position of each band's partner, and the cells of
split_cells.py are filled. The two reads must agree on the whole range to the record's decimals, or nothing is written.
"""

from __future__ import annotations

import csv
import json
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import numpy as np
import split_cells as sc

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "modules" / "05_support_predictor" / "m05"))
import frozen_split as FS

MODES = ("tests", "validation")
BY_MOLECULE_SETS = ("split_test_size",)        # nearly every molecule of the size test is its own ring system
RING_KIND_SETS = ("split_test_new_ring",)
SYSTEMS_SEPARATOR = " + "
VALIDATION_NOTE = "validation molecules: every seed stopped on them, so these numbers are no test"


@dataclass(frozen=True)
class Request:
    """One call: what is read, with what, and where the record goes."""

    mode: str
    aromir_src: Path
    split_dir: Path
    molecules: Path
    release: Path
    records: tuple[Path, ...]

    def __post_init__(self) -> None:
        if self.mode not in MODES:
            raise SystemExit(f"mode {self.mode!r}: one of {MODES}")
        if not self.records:
            raise SystemExit("no training record: the read checks the split's checksums against the record of every seed")
        for path in (self.split_dir, self.molecules, self.release):
            if not path.is_dir():
                raise SystemExit(f"{path}: no such folder")
        if self.out.exists():
            raise SystemExit(f"{self.out} exists: a read is never overwritten" + (", and a test set is read once" if self.mode == "tests" else ""))

    @property
    def out(self) -> Path:
        return self.release / f"split_read_{self.mode}.json"


def _same_set(file_name: str, table_name: str) -> bool:
    """An id file's set (`training`, `validation`, or a test file's stem `split_test_<name>_<date>`) is the table's."""
    return file_name == table_name or file_name.startswith(f"split_{table_name}_")


def ring_systems(split_dir: Path, split: FS.FrozenSplit) -> dict[str, tuple[str, ...]]:
    """Every molecule's fused ring systems, from the split folder's table. Refused: no or a second table, a molecule of an id
    file that the table lacks or gives to another set."""
    tables = sorted(split_dir.glob("*.tsv"))
    if len(tables) != 1:
        raise SystemExit(f"{split_dir}: {len(tables)} tables (*.tsv), expected one")
    with tables[0].open(encoding="utf-8-sig", newline="") as handle:
        rows = {row["id"]: row for row in csv.DictReader(handle, delimiter="\t")}
    sets = {"training": split.training, "validation": split.validation} | split.tests
    for name, ids in sets.items():
        absent = [i for i in ids if i not in rows]
        if absent:
            raise SystemExit(f"{tables[0].name}: {len(absent)} molecules of {name} are not in it: {absent[:5]}")
        elsewhere = [i for i in ids if not _same_set(name, rows[i]["set"])]
        if elsewhere:
            raise SystemExit(f"{tables[0].name}: {len(elsewhere)} molecules of {name} are in another set there: {elsewhere[:5]}")
    return {i: tuple(s for s in row["systems"].split(SYSTEMS_SEPARATOR) if s) for i, row in rows.items()}


def check_records(records: tuple[Path, ...], split: FS.FrozenSplit) -> list[str]:
    """Every training record was made on this split folder as it is today, by its checksums."""
    for path in records:
        record = json.loads(path.read_text(encoding="utf-8"))
        frozen = record.get("frozen_split")
        if not isinstance(frozen, dict):
            raise SystemExit(f"{path.name}: not the record of a training under a frozen split")
        if frozen.get("sha256") != split.sha256:
            raise SystemExit(f"{path.name}: its split has other checksums than {split.folder} has today")
    return [path.name for path in records]


def listed_sets(split: FS.FrozenSplit, mode: str) -> dict[str, tuple[str, ...]]:
    """The sets a mode reads, by the name of their id file, with the ids the file lists."""
    return dict(sorted(split.tests.items())) if mode == "tests" else {"validation": split.validation}


def molecule_files(root: Path, listed: dict[str, tuple[str, ...]]) -> dict[str, dict[str, Path]]:
    """Per set the file of every molecule that is there. Refused: a set's folder missing, a folder that is no set of this
    mode (aromir's evaluate reads every folder), a file of a molecule the set's id file does not list, a molecule twice, an
    empty set."""
    folders = {p.name for p in root.iterdir() if p.is_dir()}
    if folders != set(listed):
        raise SystemExit(f"{root}: its folders are {sorted(folders)}, this read's sets are {sorted(listed)}")
    found: dict[str, dict[str, Path]] = {}
    for name, ids in listed.items():
        files = sorted((root / name).glob("*.npz"))
        by_id = {path.stem.partition("_")[2]: path for path in files}
        if len(by_id) != len(files):
            raise SystemExit(f"{root / name}: a molecule has two files")
        foreign = sorted(set(by_id) - set(ids))
        if foreign:
            raise SystemExit(f"{root / name}: {len(foreign)} molecules that {name} does not list: {foreign[:5]}")
        if not by_id:
            raise SystemExit(f"{root / name}: no molecule (.npz) in it")
        found[name] = by_id
    return found


def load_aromir(src: Path) -> SimpleNamespace:
    """aromir's modules from a source folder (the registered read names the commit it ran on)."""
    sys.path.insert(0, str(src))
    from aromir import evaluation, families, spectrum, vibrations
    from aromir import release as release_module

    return SimpleNamespace(evaluation=evaluation, families=families, spectrum=spectrum, vibrations=vibrations, release=release_module)


def molecule_bands(aromir: SimpleNamespace, reference: Any, release: Any, systems: tuple[str, ...]) -> sc.MoleculeBands:
    """One molecule's bands as aromir's evaluation pairs them, with each partner's ωB97X position."""
    geometry, low_hessian, reference_hessian = aromir.evaluation.as_printed(reference, release)
    low = aromir.vibrations.vibrational_modes(low_hessian, geometry)
    target = aromir.vibrations.vibrational_modes(reference_hessian, geometry)
    corrections = release.corrections(reference.geometry, reference.hessian)
    corrected = aromir.vibrations.vibrational_modes(low_hessian + corrections.mean, geometry)
    to_target = aromir.spectrum.partners(corrected, target)
    family = aromir.families.classify(geometry, low)
    partner_cm = np.asarray(target.wavenumbers[to_target], dtype=float)
    return sc.MoleculeBands(reference.name, np.asarray(corrected.wavenumbers, dtype=float) - partner_cm, partner_cm,
                            tuple(family[index] for index in aromir.spectrum.partners(corrected, low)), systems)


def agree(set_name: str, block: dict[str, Any], record: dict[str, Any], unit: str) -> None:
    """Refuse a read whose whole-range numbers are not those of aromir's own evaluation. aromir resamples whole molecules, so
    the interval is compared where this read does too."""
    keys = ("rms_cm", "n_modes", "n_molecules") + (("interval_cm",) if unit == sc.BY_MOLECULE else ())
    for family, theirs in record["band_error_seed_mean"].items():
        mine = block["beside"]["whole range"][family]
        if any(mine.get(key) != theirs.get(key) for key in keys):
            raise SystemExit(f"set {set_name}, {family}: this read gives {mine}, aromir's evaluate {theirs}")


def read_one_set(name: str, molecules: list[sc.MoleculeBands], interval: sc.Interval) -> dict[str, Any]:
    """One set's cells, its verdict and, for the new-ring test, the rows per kind of ring atoms."""
    unit = sc.BY_MOLECULE if name.startswith(BY_MOLECULE_SETS) else sc.BY_SYSTEM
    resampling = sc.Resampling(sc.resampling_units(molecules, unit), interval)
    block = sc.read_set(molecules, resampling)
    return {"resampling_unit": unit, **block, **sc.verdict(block),
            "per_kind_of_ring_atoms": sc.ring_kind_rows(molecules, resampling) if name.startswith(RING_KIND_SETS) else None}


def write_json(path: Path, record: dict[str, Any]) -> None:
    if path.exists():
        raise SystemExit(f"{path} exists: a read is never overwritten")
    temp = path.with_suffix(".json.tmp")
    temp.write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    os.replace(temp, path)


def print_set(name: str, block: dict[str, Any], dropped: list[str]) -> None:
    print(f"{name}: {block['n_molecules']} molecules in {block['n_units']} resampling units ({block['resampling_unit']}), "
          f"{len(dropped)} dropped out; inside {sc.RANGE_CM[0]:.0f}-{sc.RANGE_CM[1]:.0f} cm-1")
    for family, one in block["judged"].items():
        print(f"  {family:11s} rms {one['rms_cm']}  interval {one.get('interval_cm')}  {one['n_modes']} bands of {one['n_molecules']} molecules")
    print(f"  {block['verdict']}" + "".join(f"; {c}" for c in block["deciding_cells"])
          + "".join(f"; not tested: {c}" for c in block["not_tested_cells"]), flush=True)


def run(request: Request) -> dict[str, Any]:
    """The read of one request; the record it writes."""
    split = FS.load(request.split_dir)
    systems = ring_systems(request.split_dir, split)
    records = check_records(request.records, split)
    listed = listed_sets(split, request.mode)
    files = molecule_files(request.molecules, listed)
    aromir = load_aromir(request.aromir_src)
    release = aromir.release.load(request.release)
    evaluated = aromir.evaluation.evaluate(release, request.molecules)
    sets: dict[str, Any] = {}
    for name, by_id in files.items():
        molecules = [molecule_bands(aromir, aromir.evaluation.read(path), release, systems[i]) for i, path in sorted(by_id.items())]
        block = read_one_set(name, molecules, aromir.evaluation.interval)
        agree(name, block, evaluated[name], block["resampling_unit"])
        dropped = sorted(set(listed[name]) - set(by_id))
        sets[name] = {"n_listed": len(listed[name]), "dropped_out": dropped, **block}
        print_set(name, sets[name], dropped)
    record = {"read": request.mode, "note": VALIDATION_NOTE if request.mode == "validation" else None,
              "split_dir": split.folder, "split_sha256": split.sha256, "training_records": records,
              "release": str(request.release), "network_version": release.network_version, "against": "ωB97X/6-31G*, harmonic",
              "range_cm": list(sc.RANGE_CM), "line_cm": sc.LINE_CM, "min_molecules_per_cell": sc.MIN_MOLECULES,
              "sets": sets, "aromir_evaluate": evaluated}
    write_json(request.out, record)
    return record


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) < 6:
        raise SystemExit(__doc__)
    run(Request(args[0], *(Path(a) for a in args[1:5]), tuple(Path(a) for a in args[5:])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
