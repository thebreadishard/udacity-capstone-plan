"""The read of a frozen split (TASKS 448, 455, 472): aromir's measurement of a set of networks, cell by cell, on the split's own sets.

    python split_read.py tests      <aromir src> <split folder> <molecule folders> <network folder> <training record> [...]
    python split_read.py validation <aromir src> <split folder> <molecule folders> <network folder> <training record> [...]

`<network folder>` is the one `probes/split_networks.py` writes: the seeds and what they trained on, and no record of an
error, which exists only after this read (`aromir.release.load_unmeasured`; a folder with such a record, or with release
networks, is refused by aromir).

`tests` is the registered read: all test sets of the split in one call. When the network folder and every molecule file
have been found readable and free of what aromir refuses without a network, and before a network is run, it claims the
split (`tests_read_claim.json` in the split folder, never overwritten), so in this checkout a test set is read once
whatever the network folder; a claim without a record is a read that stopped, and what happens then is a decision, not a
retry. `validation`
reads the molecules of the validation file, which every training record must name as the ones its seeds stopped on, for the
learning curve and the choice between recipes; its numbers are no test of anything. The record is
`<network folder>/split_read_<mode>.json`, never overwritten, and nothing of a read is printed before it is written.

The molecules are taken from the split folder's id files and from nowhere else: `<molecule folders>` holds one folder per set
(a test set's folder is named as its id file, the validation set's `validation`), with the molecules in aromir's layout
(`NNN_<id>.npz`). A file of a molecule the set does not list is refused. A listed molecule without a file is refused too,
unless `<molecule folders>/dropped_out.tsv` (columns set, id, reason, labels) names it: a molecule that is still being computed has
not dropped out. One training record per network of the network folder, each naming this split folder's checksums.

aromir's `measure` is run first, against the registration's line: it refuses a molecule outside the scope or with an element
the networks have no slot for. Then every molecule is read
once more as `evaluation.molecule_errors` reads it, keeping the ωB97X position of each band's partner and naming each band
by `aromir.bands` on the low-level mode it comes from, and the cells of split_cells.py are filled: the kinds are judged, the
bands stand beside them (amendment 2 of the registration). The two reads must agree per family on the whole range to the
record's decimals, or nothing is written.
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime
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
CLAIM = "tests_read_claim.json"
DROPPED_OUT = "dropped_out.tsv"
# what the corpus has of a dropped-out molecule: no labels, or labels with an imaginary low-level mode
LABELS = ("absent", "present, imaginary as computed", "present, imaginary when averaged")
NETWORKS = "seed-*.safetensors"
TEST_FILE_STEM = re.compile(r"split_(?P<set>.+)_\d{4}-\d{2}-\d{2}")
VALIDATION_NOTE = "validation molecules: every seed stopped on them, so these numbers are no test"
# a low-level mode in aromir's out-of-plane window whose out-of-plane share lies strictly between these is near one half
OUT_OF_PLANE_WINDOW_CM = (600.0, 1050.0)
NEAR_HALF = (0.3, 0.7)


@dataclass(frozen=True)
class Request:
    """One call: what is read, with what, and where the record goes. Refused as it is made: an unknown mode, a missing
    folder, no training record, a record that exists, and for the tests a split that has been claimed."""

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
        for path in (self.aromir_src, self.split_dir, self.molecules, self.release):
            if not path.is_dir():
                raise SystemExit(f"{path}: no such folder")
        if self.out.exists():
            raise SystemExit(f"{self.out} exists: a read is never overwritten")
        if self.mode == "tests" and self.claim.exists():
            raise SystemExit(f"{self.claim} exists: the test sets of this split have been read, or a read of them stopped; a test set "
                             "is read once")

    @property
    def out(self) -> Path:
        """The record of this read."""
        return self.release / f"split_read_{self.mode}.json"

    @property
    def claim(self) -> Path:
        """The file that says the split's test sets have been taken for a read."""
        return self.split_dir / CLAIM


def _same_set(file_name: str, table_name: str) -> bool:
    """An id file's set (`training`, `validation`, or a test file's stem `split_test_<name>_<date>`) is the table's."""
    stem = TEST_FILE_STEM.fullmatch(file_name)
    return (stem.group("set") if stem else file_name) == table_name


def ring_systems(split_dir: Path, split: FS.FrozenSplit) -> dict[str, tuple[str, ...]]:
    """Every molecule's fused ring systems, from the split folder's table. Refused: no or a second table, a molecule of an id
    file that the table lacks, gives to another set, or gives no ring system."""
    tables = sorted(split_dir.glob("*.tsv"))
    if len(tables) != 1:
        raise SystemExit(f"{split_dir}: {len(tables)} tables (*.tsv), expected one")
    with tables[0].open(encoding="utf-8-sig", newline="") as handle:
        rows = {row["id"]: row for row in csv.DictReader(handle, delimiter="\t")}
    systems = {i: tuple(s for s in row["systems"].split(SYSTEMS_SEPARATOR) if s) for i, row in rows.items()}
    for name, ids in ({"training": split.training, "validation": split.validation} | split.tests).items():
        for fault, wrong in (("are not in it", [i for i in ids if i not in rows]),
                             ("are in another set there", [i for i in ids if i in rows and not _same_set(name, rows[i]["set"])]),
                             ("have no ring system there", [i for i in ids if i in rows and not systems[i]])):
            if wrong:
                raise SystemExit(f"{tables[0].name}: {len(wrong)} molecules of {name} {fault}: {wrong[:5]}")
    return systems


def check_records(request: Request, split: FS.FrozenSplit) -> dict[str, Any]:
    """The training records against the split folder and the network folder: one record per network file, each made on this
    split as it is today (by its checksums), each naming molecules of the validation file as the ones its seeds stopped on.
    Returns what the read's record keeps of them: the records' names and the network files' checksums."""
    networks = sorted(request.release.glob(NETWORKS))
    if len({path.resolve() for path in request.records}) != len(request.records):
        raise SystemExit("a training record is named twice; one record per network")
    if len(networks) != len(request.records):
        raise SystemExit(f"{request.release}: {len(networks)} networks ({NETWORKS}), {len(request.records)} training records; one "
                         "record per network")
    for path in request.records:
        frozen = json.loads(path.read_text(encoding="utf-8")).get("frozen_split")
        if not isinstance(frozen, dict):
            raise SystemExit(f"{path.name}: not the record of a training under a frozen split")
        if frozen.get("sha256") != split.sha256:
            raise SystemExit(f"{path.name}: its split has other checksums than {split.folder} has today")
        stopped_on = frozen.get("validation_ids")
        if not stopped_on or not set(stopped_on) <= set(split.validation):
            raise SystemExit(f"{path.name}: the molecules its seeds stopped on are not molecules of the validation file")
    return {"training_records": [path.name for path in request.records],
            "network_sha256": {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in networks}}


def listed_sets(split: FS.FrozenSplit, mode: str) -> dict[str, tuple[str, ...]]:
    """The sets a mode reads, by the name of their folder, with the ids their file lists."""
    return dict(sorted(split.tests.items())) if mode == "tests" else {"validation": split.validation}


def dropped_out(root: Path, listed: dict[str, tuple[str, ...]]) -> dict[str, dict[str, dict[str, str]]]:
    """Per set the molecules that dropped out, each with its reason and whether the corpus has labels for it, from the
    folders' own list (no list: none). Refused: a row of a set this read does not have, of a molecule its set does not
    list, without a reason, without a known word for its labels, or a second row of one molecule."""
    out: dict[str, dict[str, dict[str, str]]] = {name: {} for name in listed}
    path = root / DROPPED_OUT
    if not path.is_file():
        return out
    with path.open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle, delimiter="\t"):
            name, mol_id, reason = row.get("set"), row.get("id"), (row.get("reason") or "").strip()
            if name not in listed or mol_id not in listed[name] or not reason or mol_id in out[name] or row.get("labels") not in LABELS:
                raise SystemExit(f"{path}: the row {dict(row)} names no molecule of a set of this read with a reason and its "
                                 f"labels ({' or '.join(LABELS)}), or names one a second time")
            out[name][mol_id] = {"reason": reason, "labels": row["labels"]}
    return out


def molecule_files(root: Path, listed: dict[str, tuple[str, ...]], gone: dict[str, dict[str, Any]]) -> dict[str, list[tuple[str, Path]]]:
    """Per set every molecule that is there with its file, in the files' order (aromir's own). Refused: a set's folder missing,
    a folder that is no set of this mode (aromir's measure reads every folder), a file of a molecule the set does not list, a
    molecule twice, a listed molecule that has neither a file nor a row among the dropped-out ones (`gone`), one that has
    both, an empty set."""
    folders = {p.name for p in root.iterdir() if p.is_dir()}
    if folders != set(listed):
        raise SystemExit(f"{root}: its folders are {sorted(folders)}, this read's sets are {sorted(listed)}")
    found: dict[str, list[tuple[str, Path]]] = {}
    for name, ids in listed.items():
        files = [(path.stem.partition("_")[2], path) for path in sorted((root / name).glob("*.npz"))]
        present = {i for i, _ in files}
        for fault, wrong in (("a molecule has two files", len(present) != len(files)),
                             (f"molecules that {name} does not list", sorted(present - set(ids))),
                             (f"molecules without a file that {DROPPED_OUT} does not name", sorted(set(ids) - present - set(gone[name]))),
                             (f"molecules with a file that {DROPPED_OUT} names", sorted(present & set(gone[name]))),
                             ("no molecule (.npz) in it", not files)):
            if wrong:
                raise SystemExit(f"{root / name}: {fault}" + (f" ({len(wrong)}): {wrong[:5]}" if isinstance(wrong, list) else ""))
        found[name] = files
    return found


def load_aromir(src: Path) -> SimpleNamespace:
    """aromir's modules from a source folder, with the commit that folder is at and whether its tracked files are that
    commit's."""
    commit = subprocess.run(["git", "-C", str(src), "rev-parse", "HEAD"], capture_output=True, text=True, check=False)
    changed = subprocess.run(["git", "-C", str(src), "status", "--porcelain", "--untracked-files=no"], capture_output=True,
                             text=True, check=False)
    if commit.returncode != 0 or changed.returncode != 0:
        raise SystemExit(f"{src}: not in a git checkout, so the read cannot name the code it ran on")
    sys.path.insert(0, str(src))
    try:
        from aromir import admission, bands, constants, errors, evaluation, families, molecule, spectrum, symmetry, vibrations
        from aromir import geometry as geometry_module
        from aromir import release as release_module
        from aromir.network import convert as network_convert
        from aromir.network import inputs as network_inputs
    except ImportError as fault:
        raise SystemExit(f"{src}: not the aromir this chain needs ({fault}); `aromir.bands` is in aromir from afb971f on") from fault
    check_kinds(bands.KINDS, src)
    return SimpleNamespace(evaluation=evaluation, families=families, bands=bands, spectrum=spectrum, vibrations=vibrations,
                           release=release_module,
                           errors=errors, admission=admission, constants=constants, molecule=molecule, geometry=geometry_module,
                           network_inputs=network_inputs, network_convert=network_convert, symmetry=symmetry,
                           commit=commit.stdout.strip(), uncommitted_changes=bool(changed.stdout.strip()))


def check_kinds(kinds: Any, src: Path) -> None:
    """Refuse an aromir whose kinds and bands are not the registered ones."""
    if {kind: tuple(names) for kind, names in kinds.items()} != sc.KINDS:
        raise SystemExit(f"{src}: aromir's kinds and bands are not the registered ones (split_cells.KINDS); the read names its "
                         "bands by the registered rule or not at all")


def molecule_bands(aromir: SimpleNamespace, reference: Any, release: Any, systems: tuple[str, ...]) -> sc.MoleculeBands:
    """One molecule's bands as aromir's evaluation pairs them, with each partner's ωB97X position. The family, the band and
    the out-of-plane share of a band are those of the low-level mode it is paired with."""
    geometry, low_hessian, reference_hessian = aromir.evaluation.as_printed(reference, release)
    low = aromir.vibrations.vibrational_modes(low_hessian, geometry)
    target = aromir.vibrations.vibrational_modes(reference_hessian, geometry)
    corrections = release.corrections(reference.geometry, reference.hessian)
    corrected = aromir.vibrations.vibrational_modes(low_hessian + corrections.mean, geometry)
    to_target = aromir.spectrum.partners(corrected, target)
    to_low = aromir.spectrum.partners(corrected, low)
    family = aromir.families.classify(geometry, low)
    band = aromir.bands.classify(geometry, low)
    partner_cm = np.asarray(target.wavenumbers[to_target], dtype=float)
    return sc.MoleculeBands(
        name=reference.name, error_cm=np.asarray(corrected.wavenumbers, dtype=float) - partner_cm, reference_cm=partner_cm,
        family=tuple(family[index] for index in to_low), band=tuple(band[index] for index in to_low),
        near_half=near_half(np.asarray(low.wavenumbers, dtype=float), aromir.bands.out_of_plane(geometry, low))[to_low],
        systems=systems, n_heavy=sum(1 for symbol in geometry.symbols if symbol != "H"))


def near_half(position_cm: np.ndarray, out_of_plane_share: np.ndarray) -> np.ndarray:
    """Which modes lie in the out-of-plane window with an out-of-plane share near one half: the modes whose kind a small
    change of the molecule could turn."""
    in_window = (position_cm >= OUT_OF_PLANE_WINDOW_CM[0]) & (position_cm < OUT_OF_PLANE_WINDOW_CM[1])
    return in_window & (out_of_plane_share > NEAR_HALF[0]) & (out_of_plane_share < NEAR_HALF[1])


def refused_without_a_network(aromir: SimpleNamespace, name: str, reference: Any, release: Any) -> str | None:
    """Why aromir's evaluation would refuse a molecule before any network is run, as `evaluation._references` and
    `evaluation.molecule_errors` do: an element outside the scope, an imaginary mode in the computed or in the averaged
    low-level Hessian, a molecule that cannot be symmetrized, or one the network's inputs cannot be built for (its internal
    coordinates) — and a molecule whose modes aromir cannot name by family and band. None for a molecule it reads."""
    outside = sorted(set(reference.geometry.symbols) - set(aromir.evaluation.ADMITTED_ELEMENTS))
    if outside:
        return f"{name}: outside the scope aromir admits ({', '.join(outside)})"
    try:
        if aromir.vibrations.vibrational_modes(reference.hessian, reference.geometry).n_imaginary:
            return f"{name}: an imaginary mode in the computed low-level Hessian"
        geometry, low_hessian, _ = aromir.evaluation.as_printed(reference, release)
        low = aromir.vibrations.vibrational_modes(low_hessian, geometry)
        if low.n_imaginary:
            return f"{name}: an imaginary mode in the averaged low-level Hessian"
        aromir.families.classify(geometry, low)
        aromir.bands.classify(geometry, low)
        aromir.bands.out_of_plane(geometry, low)
        aromir.network_inputs.build(reference.geometry, reference.hessian, release.recipes[0].inputs)
    except (aromir.errors.AromirError, ValueError) as fault:
        return f"{name}: {type(fault).__name__}: {fault}"
    return None


def ready_references(aromir: SimpleNamespace, files: dict[str, list[tuple[str, Path]]], release: Any) -> dict[str, list[tuple[str, Any]]]:
    """Every molecule file read, per set. Refused, all of them named at once: a file aromir cannot read and a molecule its
    evaluation would refuse without running a network — found here, it costs no read; found by `measure`, it would come
    after the claim."""
    references: dict[str, list[tuple[str, Any]]] = {}
    faults = []
    for name, members in files.items():
        references[name] = []
        for mol_id, path in members:
            try:
                reference = aromir.evaluation.read(path)
            except aromir.errors.AromirError as fault:
                faults.append(f"{mol_id}: {type(fault).__name__}: {fault}")
                continue
            fault = refused_without_a_network(aromir, mol_id, reference, release)
            if fault is None:
                references[name].append((mol_id, reference))
            else:
                faults.append(fault)
    if faults:
        raise SystemExit(f"{len(faults)} molecules that aromir cannot read or that its evaluation refuses without running a network. "
                         "Nothing is read and nothing is claimed. Each needs a decision before the read: the registration lets a "
                         "molecule drop out for a failed optimisation, an imaginary low-level mode or missing analytic labels; any "
                         "other reason needs an amendment of the registration: "
                         + "; ".join(faults))
    return references


def agree(set_name: str, block: dict[str, Any], record: dict[str, Any], unit: str) -> None:
    """Refuse a read whose whole-range numbers are not those of aromir's own measurement. aromir resamples whole molecules, so
    the interval is compared where this read does too and has one."""
    for family, theirs in record["band_error_seed_mean"].items():
        mine = block["beside"][sc.FAMILIES_EVERYWHERE][family]
        keys = ("rms_cm", "n_modes", "n_molecules") + (("interval_cm",) if unit == sc.BY_MOLECULE and mine["interval_cm"] else ())
        if any(mine.get(key) != theirs.get(key) for key in keys):
            raise SystemExit(f"set {set_name}, {family}: this read gives {mine}, aromir's measure {theirs}")


def read_one_set(name: str, molecules: list[sc.MoleculeBands], interval: sc.Interval) -> dict[str, Any]:
    """One set's cells, its verdict on the kinds and, for the new-ring test, the rows per kind of ring atoms."""
    unit = sc.BY_MOLECULE if name.startswith(BY_MOLECULE_SETS) else sc.BY_SYSTEM
    resampling = sc.Resampling(sc.resampling_units(molecules, unit), interval)
    block = sc.read_set(molecules, resampling)
    return {"resampling_unit": unit, **block, **sc.verdict(block["judged"]),
            "per_kind_of_ring_atoms": sc.ring_kind_rows(molecules, resampling) if name.startswith(RING_KIND_SETS) else None}


def write_new(path: Path, record: dict[str, Any]) -> None:
    """Write a record that must not exist yet; the file is created exclusively, so a second writer is refused."""
    try:
        with path.open("x", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(record, indent=1, ensure_ascii=False) + "\n")
    except FileExistsError:
        raise SystemExit(f"{path} exists: it is never overwritten") from None


def print_set(name: str, block: dict[str, Any]) -> None:
    """One set of a written record, for the log."""
    print(f"{name}: {block['n_molecules']} of {block['n_listed']} molecules in {block['n_units']} resampling units "
          f"({block['resampling_unit']}), {len(block['dropped_out'])} dropped out; inside {sc.RANGE_CM[0]:.0f}-{sc.RANGE_CM[1]:.0f} cm-1")
    for kind, one in block["judged"].items():
        print(f"  {kind:12s} rms {one['rms_cm']}  interval {one['interval_cm']}  {one['n_modes']} bands of {one['n_molecules']} molecules")
        for band, cell in block["bands"].items():
            if cell["kind"] == kind:
                print(f"    {band:20s} rms {cell['rms_cm']}  interval {cell['interval_cm']}  {cell['n_modes']} bands of "
                      f"{cell['n_molecules']} molecules  {cell['word']}")
    print(f"  {block['verdict']}" + "".join(f"; {c}" for c in block["deciding_cells"] + block["not_tested_cells"]), flush=True)


def run(request: Request) -> dict[str, Any]:
    """The read of one request; the record it has written."""
    split = FS.load(request.split_dir)
    systems = ring_systems(request.split_dir, split)
    networks = check_records(request, split)
    listed = listed_sets(split, request.mode)
    gone = dropped_out(request.molecules, listed)
    files = molecule_files(request.molecules, listed, gone)
    aromir = load_aromir(request.aromir_src)
    if request.mode == "tests" and aromir.uncommitted_changes:
        raise SystemExit(f"{request.aromir_src}: tracked files differ from commit {aromir.commit}; the registered read runs on a "
                         "commit, so that its record names the code")
    head = {"read": request.mode, "note": VALIDATION_NOTE if request.mode == "validation" else None,
            "started": datetime.now().isoformat(timespec="seconds"), "split_dir": split.folder, "split_sha256": split.sha256,
            **networks, "release": str(request.release), "aromir_src": str(request.aromir_src), "aromir_commit": aromir.commit,
            "aromir_uncommitted_changes": aromir.uncommitted_changes}
    release = aromir.release.load_unmeasured(request.release)
    references = ready_references(aromir, files, release)
    if request.mode == "tests":
        write_new(request.claim, head)                 # from here on the test sets count as read, whatever happens next
    measured = aromir.evaluation.measure(release, request.molecules, sc.LINE_CM)
    sets: dict[str, Any] = {}
    for name, members in references.items():
        molecules = [molecule_bands(aromir, reference, release, systems[i]) for i, reference in members]
        block = read_one_set(name, molecules, aromir.evaluation.interval)
        agree(name, block, measured[name], block["resampling_unit"])
        sets[name] = {"n_listed": len(listed[name]), "dropped_out": gone[name], **block}
    record = {**head, "network_version": release.network_version, "against": "ωB97X/6-31G*, harmonic",
              "range_cm": list(sc.RANGE_CM), "line_cm": sc.LINE_CM, "min_molecules_per_cell": sc.MIN_MOLECULES,
              "kinds": {kind: list(names) for kind, names in sc.KINDS.items()}, "judged_kinds": list(sc.JUDGED),
              "near_half": {"window_cm": list(OUT_OF_PLANE_WINDOW_CM), "share_between": list(NEAR_HALF)},
              "sets": sets, "aromir_measure": measured}
    write_new(request.out, record)
    for name, block in sets.items():
        print_set(name, block)
    return record


def main(argv: list[str] | None = None) -> int:
    """Read the command line (see the module's first lines) and run the read."""
    args = sys.argv[1:] if argv is None else argv
    if len(args) < 6:
        raise SystemExit(__doc__)
    run(Request(args[0], *(Path(a) for a in args[1:5]), tuple(Path(a) for a in args[5:])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
