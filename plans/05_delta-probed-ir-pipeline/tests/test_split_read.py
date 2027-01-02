"""The frozen split's read on a made-up split folder with a stand-in for aromir (TASKS 455): which molecules it takes, what it
refuses before a network is run, that a test set is read once, and that nothing is printed before the record is written. The
cells themselves are in test_split_cells.py; the registered folder's table is checked against its id files."""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

PLAN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLAN / "probes"))
import split_cells as SC  # noqa: E402
import split_read as SR  # noqa: E402

REGISTERED = PLAN / "modules" / "05_support_predictor" / "corpus" / "split_2026-12-20"
NEW, KNOWN, SIZE = "split_test_new_ring_2026-01-01", "split_test_known_ring_2026-01-01", "split_test_size_2026-01-01"
SETS = {"training": ("split_training_2026-01-01", ["T_1", "T_2"], "C1CCCCC1"),
        "validation": ("split_validation_2026-01-01", ["V_1", "V_2"], "C1CCNCC1"),
        "test_new_ring": (NEW, ["N_1", "N_2", "N_3"], "C1CCOC1"),
        "test_known_ring": (KNOWN, ["K_1", "K_2"], "C1CCCCC1"),
        "test_size": (SIZE, ["S_1", "S_2"], "C1CCC2CCCCC2C1")}
FOLDERS = {"tests": {NEW: "test_new_ring", KNOWN: "test_known_ring", SIZE: "test_size"}, "validation": {"validation": "validation"}}


def interval(parts, line):
    rms = [float(np.sqrt(np.mean(p**2))) for p in parts]
    return min(rms), max(rms), float(np.mean([r <= line for r in rms]))


def fake_read(path: Path) -> SimpleNamespace:
    """A molecule file of the stand-in: its content says what aromir would find wrong with it."""
    fault = path.read_bytes().decode()
    if fault == "unreadable":
        raise FakeAromirError("no hessian in the file")
    geometry = SimpleNamespace(symbols=("C", "Si") if fault == "silicon" else ("C", "H"), coords_bohr=np.full((2, 3), float(fault == "moved")))
    return SimpleNamespace(path=path, geometry=geometry, hessian=fault, reference_hessian=fault)


class FakeAromirError(Exception):
    """The stand-in's aromir.errors.AromirError."""


class FakeSymmetryError(FakeAromirError):
    """The stand-in's aromir.errors.SymmetryError."""


def fake_as_printed(reference, _release):
    if reference.hessian == "asymmetric":
        raise FakeSymmetryError("no symmetry map")
    return "averaged", reference.hessian, None


def fake_modes(hessian, geometry) -> SimpleNamespace:
    """Imaginary as computed, or only on the averaged geometry."""
    return SimpleNamespace(n_imaginary=int(hessian == "imaginary" or (hessian == "imaginary when averaged" and geometry == "averaged")))


def fake_build(geometry, hessian, settings) -> None:
    """The inputs are built for the molecule as computed, with the recipe's settings."""
    assert geometry != "averaged" and settings == "the recipe's inputs"
    if hessian == "odd":
        raise ValueError("no such primitive")
    if hessian == "linear":
        raise FakeAromirError("a linear centre without internal coordinates")


def fake_classify(geometry, _modes) -> tuple[str, ...]:
    """The band rule is asked on the averaged geometry, as the read asks it."""
    assert geometry == "averaged"
    return ()


def fake_aromir(calls: list[str]) -> SimpleNamespace:
    """A stand-in with aromir's entry points: `measure` gives the whole-range numbers this read must agree with, against the
    registration's line."""
    def measure(_networks, folder, line_cm):
        assert line_cm == SC.LINE_CM
        calls.append("measure")
        out = {}
        for sub in sorted(p for p in Path(folder).iterdir() if p.is_dir()):
            off = [off_by(path.read_bytes().decode()) for path in sub.glob("*.npz")]
            n, rms = len(off), round(float(np.sqrt(np.mean(np.square(off)))), 2) if off else None
            cell = {"rms_cm": rms, "n_modes": n, "n_molecules": n, "interval_cm": [rms, rms]}
            empty = {"rms_cm": None, "n_modes": 0, "n_molecules": 0}
            out[sub.name] = {"band_error_seed_mean": {f: cell if f in SC.JUDGED_ON_20_DECEMBER else empty for f in SC.FAMILIES}}
        return out

    return SimpleNamespace(release=SimpleNamespace(load_unmeasured=lambda _folder: SimpleNamespace(
        network_version="9.9", recipes=[SimpleNamespace(inputs="the recipe's inputs")])),
                           commit="abc123", uncommitted_changes=False,
                           families=SimpleNamespace(classify=lambda _geometry, _modes: ()),
                           bands=SimpleNamespace(classify=fake_classify, out_of_plane=lambda _geometry, _modes: ()),
                           errors=SimpleNamespace(AromirError=FakeAromirError), network_inputs=SimpleNamespace(build=fake_build),
                           vibrations=SimpleNamespace(vibrational_modes=fake_modes),
                           evaluation=SimpleNamespace(measure=measure, interval=interval, read=fake_read, as_printed=fake_as_printed,
                                                      ADMITTED_ELEMENTS=frozenset({"C", "H", "N", "O", "S", "P"})))


THREE_BANDS = ("CH-sp2-stretch", "CC-stretch", "CH-oop")       # one band in each of the three families of 20 December


def three_bands(name: str, error: float, systems) -> SC.MoleculeBands:
    return SC.MoleculeBands(name=name, error_cm=np.full(3, error), reference_cm=np.array([3000.0, 1500.0, 800.0]),
                            family=SC.JUDGED_ON_20_DECEMBER, band=THREE_BANDS, near_half=np.array([False, False, True]),
                            systems=systems, n_heavy=6)


def off_by(content: str) -> float:
    """The stand-in's error of a molecule file: 3 cm-1 with the labels as made, 1 cm-1 otherwise."""
    return 3.0 if content == "as made" else 1.0


def fake_bands(_aromir, reference, _release, systems):
    """Three bands per molecule file, off by what its content says."""
    return three_bands(reference.path.stem.partition("_")[2], off_by(reference.hessian), systems)


def write_provenance(network_folder: Path, *records: Path) -> None:
    """The provenance of a network folder: its networks in name order, each with one of the records."""
    networks = sorted(network_folder.glob(SR.NETWORKS))
    (network_folder / SR.PROVENANCE).write_text(json.dumps({network.name: {
        "network_sha256": SR.sha256_of(network), "training_record_sha256": SR.sha256_of(record)}
        for network, record in zip(networks, records, strict=True)}), encoding="utf-8")


def other_network_folder(world, name: str, provenance: bool = True) -> Path:
    """A second network folder with the world's one network, with or without a provenance."""
    folder = world.root / name
    folder.mkdir()
    (folder / "seed-0.safetensors").write_bytes(b"weights")
    if provenance:
        write_provenance(folder, world.record)
    return folder


def write_label_list(root: Path, words: dict[str, str] | None = None) -> None:
    """The list of which molecule of the judged folders has measured labels: every file 'measured' but for `words`, whose
    files get the content of the labels as made."""
    for folder in (p for p in root.iterdir() if p.is_dir()):
        for path in folder.glob("*.npz"):
            if path.stem.partition("_")[2] in (words or {}):
                path.write_bytes(b"as made")
    rows = [f"{folder.name}\t{path.stem.partition('_')[2]}\t{(words or {}).get(path.stem.partition('_')[2], SR.MEASURED_WORDS[0])}"
            for folder in sorted(p for p in root.iterdir() if p.is_dir()) for path in sorted(folder.glob("*.npz"))]
    (root / SR.LABELS_MEASURED).write_text("\n".join(["set\tid\tlabels", *rows]) + "\n", encoding="utf-8")


@pytest.fixture
def world(tmp_path, monkeypatch):
    """A split folder, the molecule folders of both modes (the tests' twice: measured labels and labels as made), a network
    folder with one network and its training record."""
    split = tmp_path / "split"
    split.mkdir()
    rows = ["id\tset\tstate\theavy\tsystems\tsmiles"]
    for table_name, (stem, ids, system) in SETS.items():
        (split / f"{stem}.txt").write_text("\n".join(ids) + "\n", encoding="utf-8")
        rows += [f"{i}\t{table_name}\tusable\t6\t{system}\tc1ccccc1" for i in ids]
    (split / "split_2026-01-01.tsv").write_text("\n".join(rows) + "\n", encoding="utf-8")
    for mode, folders in FOLDERS.items():
        for folder, table_name in folders.items():
            (tmp_path / mode / folder).mkdir(parents=True)
            for n, i in enumerate(SETS[table_name][1]):
                (tmp_path / mode / folder / f"{n:03d}_{i}.npz").write_bytes(b"")
    shutil.copytree(tmp_path / "tests", tmp_path / "as_made")
    for path in (tmp_path / "as_made").rglob("*.npz"):
        path.write_bytes(b"as made")
    write_label_list(tmp_path / "tests")
    (tmp_path / "release").mkdir()
    (tmp_path / "release" / "seed-0.safetensors").write_bytes(b"weights")
    record = tmp_path / "seed0.json"
    record.write_text(json.dumps({"frozen_split": {"sha256": SR.FS.load(split).sha256, "validation_ids": ["V_1", "V_2"]}}), encoding="utf-8")
    write_provenance(tmp_path / "release", record)
    calls: list[str] = []
    monkeypatch.setattr(SR, "load_aromir", lambda _src: fake_aromir(calls))
    monkeypatch.setattr(SR, "molecule_bands", fake_bands)
    return SimpleNamespace(root=tmp_path, split=split, record=record, calls=calls, out=tmp_path / "release" / "split_read_tests.json",
                           claim=split / SR.CLAIM,
                           request=lambda mode="tests", **k: SR.Request(**({"mode": mode, "aromir_src": tmp_path, "split_dir": split,
                                                                           "molecules": tmp_path / mode, "network_folder": tmp_path / "release",
                                                                           "records": (record,),
                                                                           "as_made": tmp_path / "as_made" if mode == "tests" else None}
                                                                          | k)))


def test_the_tests_are_read_from_the_id_files_and_written_once(world):
    record = SR.run(world.request())
    assert list(record["sets"]) == [KNOWN, NEW, SIZE] and record["read"] == "tests" and record["note"] is None
    assert [record["sets"][s]["n_molecules"] for s in (KNOWN, NEW, SIZE)] == [2, 3, 2]
    assert record["sets"][SIZE]["resampling_unit"] == SC.BY_MOLECULE and record["sets"][SIZE]["n_units"] == 2
    assert record["sets"][NEW]["resampling_unit"] == SC.BY_SYSTEM and record["sets"][NEW]["n_units"] == 1
    assert record["sets"][NEW]["verdict"] == SC.NOT_TESTED                     # three molecules: no cell has thirty
    assert list(record["sets"][NEW]["judged"]) == list(SC.JUDGED) == record["judged_kinds"]
    assert record["sets"][NEW]["judged"]["out-of-plane"]["word"] == SC.NOT_TESTED and "other" not in record["sets"][NEW]["bands"]
    assert record["sets"][NEW]["judged"]["skeleton"]["n_modes"] == 0 and record["sets"][NEW]["judged"]["out-of-plane"]["n_modes"] == 3
    assert record["sets"][NEW]["bands"]["CC-stretch"] | {"kind": "stretch-bend", "n_modes": 3, "word": SC.NOT_TESTED} == \
        record["sets"][NEW]["bands"]["CC-stretch"]
    assert record["sets"][NEW]["beside"]["bands with an out-of-plane share near one half"] == 3
    assert record["range_cm"] == [0.0, 4000.0] and record["kinds"]["out-of-plane"] == ["CH-oop", "oop-deformation"]
    assert record["sets"][NEW]["per_kind_of_ring_atoms"] == {"ring O or ring S": {"n_molecules": 3, "n_systems": 1, "tested": False,
                                                                                 "cells": None}}
    assert record["sets"][KNOWN]["per_kind_of_ring_atoms"] is None
    assert record["split_sha256"] == SR.FS.load(world.split).sha256 and record["training_records"] == ["seed0.json"]
    assert list(record["network_sha256"]) == ["seed-0.safetensors"] and record["aromir_commit"] == "abc123"
    assert json.loads(world.out.read_text(encoding="utf-8")) == record
    claim = json.loads(world.claim.read_text(encoding="utf-8"))
    assert claim["network_folder"] == record["network_folder"] and claim["network_sha256"] == record["network_sha256"]
    SR.FS.load(world.split)                                                     # the claim does not disturb the split folder


def test_a_claimed_split_is_not_read_again_from_another_network_folder(world):
    SR.run(world.request())
    other = world.root / "release2"
    other.mkdir()
    (other / "seed-0.safetensors").write_bytes(b"weights")
    world.calls.clear()
    with pytest.raises(SystemExit, match=r"tests_read_claim\.json exists: .* a test set is read once"):
        world.request(network_folder=other)
    with pytest.raises(SystemExit, match=r"split_read_tests\.json exists: a read is never overwritten"):
        world.request()
    assert world.calls == []
    SR.run(world.request("validation", network_folder=other))                 # the validation read is not the tests'


def test_a_read_that_stops_after_its_claim_stays_claimed(world, monkeypatch):
    def stop(*_args):
        raise RuntimeError("the network failed")

    monkeypatch.setattr(SR, "load_aromir", lambda _src: SimpleNamespace(**(vars(fake_aromir([])) | {"evaluation": SimpleNamespace(
        measure=stop, read=fake_read, as_printed=fake_as_printed, ADMITTED_ELEMENTS=frozenset({"C", "H"}))})))
    with pytest.raises(RuntimeError, match="the network failed"):
        SR.run(world.request())
    assert world.claim.is_file() and not world.out.exists()
    with pytest.raises(SystemExit, match="a read of them stopped"):
        world.request()


@pytest.mark.parametrize("fault", ["an unreadable molecule", "a folder aromir refuses to load as unmeasured networks"])
def test_a_read_that_cannot_start_does_not_claim_the_split(world, monkeypatch, fault):
    def refuse(*_args):
        raise SystemExit(f"aromir: {fault}")

    aromir = fake_aromir(world.calls)
    if fault == "an unreadable molecule":
        aromir.evaluation.read = refuse
    else:
        aromir.release.load_unmeasured = refuse
    monkeypatch.setattr(SR, "load_aromir", lambda _src: aromir)
    with pytest.raises(SystemExit, match=fault):
        SR.run(world.request())
    assert world.calls == [] and not world.claim.exists() and not world.out.exists()


def test_what_aromir_refuses_without_a_network_is_found_before_the_claim_all_at_once(world):
    faults = {NEW: ("000_N_1", "silicon"), KNOWN: ("000_K_1", "imaginary"), SIZE: ("001_S_2", "asymmetric")}
    for folder, (stem, fault) in faults.items():
        (world.root / "tests" / folder / f"{stem}.npz").write_bytes(fault.encode())
    (world.root / "tests" / NEW / "002_N_3.npz").write_bytes(b"imaginary when averaged")
    (world.root / "tests" / NEW / "001_N_2.npz").write_bytes(b"linear")
    (world.root / "tests" / KNOWN / "001_K_2.npz").write_bytes(b"unreadable")
    (world.root / "tests" / SIZE / "000_S_1.npz").write_bytes(b"odd")
    with pytest.raises(SystemExit) as refusal:
        SR.run(world.request())
    text = str(refusal.value)
    assert text.startswith("7 molecules that aromir cannot read or that its evaluation refuses without running a network. Nothing is "
                           "read and nothing is claimed.")
    assert "S_1: ValueError: no such primitive" in text and "needs an amendment of the registration" in text
    for expected in ("K_1: an imaginary mode in the computed low-level Hessian", "N_1: outside the scope aromir admits (Si)",
                     "N_3: an imaginary mode in the averaged low-level Hessian", "S_2: FakeSymmetryError: no symmetry map",
                     "N_2: FakeAromirError: a linear centre without internal coordinates",
                     "K_2: FakeAromirError: no hessian in the file", "an imaginary low-level mode or missing analytic labels;"):
        assert expected in text
    assert world.calls == [] and not world.claim.exists() and not world.out.exists()


def test_nothing_is_printed_before_the_record_is_written(world, monkeypatch, capsys):
    def no_write(path, _record):
        if path.name != SR.CLAIM:
            raise SystemExit("the disk is full")
        path.write_text("{}", encoding="utf-8")

    monkeypatch.setattr(SR, "write_new", no_write)
    with pytest.raises(SystemExit, match="the disk is full"):
        SR.run(world.request())
    assert capsys.readouterr().out == ""


def test_a_written_read_is_printed_per_set_with_its_verdict(world, capsys):
    SR.run(world.request("validation"))
    out = capsys.readouterr().out
    assert out.startswith("validation: 2 of 2 molecules in 1 resampling units (ring system), 0 dropped out; inside 0-4000 cm-1")
    assert "  out-of-plane rms 1.0  interval None  2 bands of 2 molecules\n" in out
    assert "    CH-oop               rms 1.0  interval None  2 bands of 2 molecules  NOT TESTED\n" in out
    assert "  NOT TESTED; H-stretch: 2 molecules with such a band, 30 needed" in out


def test_the_validation_read_takes_the_validation_file_and_says_what_it_is(world):
    record = SR.run(world.request("validation"))
    assert list(record["sets"]) == ["validation"] and record["note"] == SR.VALIDATION_NOTE
    assert (world.root / "release" / "split_read_validation.json").is_file()
    assert not world.out.exists() and not world.claim.exists()


def test_a_molecule_without_a_file_must_be_named_as_dropped_out_with_its_reason(world):
    (world.root / "tests" / NEW / "001_N_2.npz").unlink()
    with pytest.raises(SystemExit, match=r"molecules without a file that dropped_out\.tsv does not name \(1\): \['N_2'\]"):
        SR.run(world.request())
    assert world.calls == [] and not world.claim.exists()
    (world.root / "as_made" / NEW / "001_N_2.npz").unlink()
    for tree in ("tests", "as_made"):
        (world.root / tree / SR.DROPPED_OUT).write_text(f"set\tid\treason\tlabels\n{NEW}\tN_2\toptimisation failed\tabsent\n",
                                                        encoding="utf-8")
    write_label_list(world.root / "tests")
    one = SR.run(world.request())["sets"][NEW]
    assert (one["n_listed"], one["n_molecules"], one["dropped_out"]) == (3, 2, {"N_2": {"reason": "optimisation failed", "labels": "absent"}})


@pytest.mark.parametrize(("row", "message"), [
    (f"{NEW}\tN_1\tfailed\tabsent", r"molecules with a file that dropped_out\.tsv names \(1\): \['N_1'\]"),
    (f"{NEW}\tK_1\tfailed\tabsent", "names no molecule of a set of this read with a reason"),
    ("validation\tV_1\tfailed\tabsent", "names no molecule of a set of this read with a reason"),
    (f"{NEW}\tN_2\t \tabsent", "names no molecule of a set of this read with a reason"),
    (f"{NEW}\tN_2\tfailed\tabsent\n{NEW}\tN_2\timaginary mode\tpresent, imaginary as computed", "or names one a second time"),
    (f"{NEW}\tN_2\tfailed\tpresent", r"and its labels \(absent or present, imaginary as computed or "),
    (f"{NEW}\tN_2\tfailed", r"and its labels \(absent or present, imaginary as computed or "),
], ids=["a molecule that has a file", "a molecule of another set", "a set of the other mode", "no reason", "a molecule twice",
        "an unknown word for the labels", "no word for the labels"])
def test_the_list_of_dropped_out_molecules_is_checked(world, row, message):
    (world.root / "tests" / SR.DROPPED_OUT).write_text(f"set\tid\treason\tlabels\n{row}\n", encoding="utf-8")
    with pytest.raises(SystemExit, match=message):
        SR.run(world.request())
    assert world.calls == [] and not world.claim.exists()


@pytest.mark.parametrize(("change", "message"), [
    (lambda w: (w.root / "tests" / NEW / "009_V_1.npz").write_bytes(b""), r"molecules that split_test_new_ring_2026-01-01 does not list \(1\): \['V_1'\]"),
    (lambda w: (w.root / "tests" / NEW / "009_T_1.npz").write_bytes(b""), r"does not list \(1\): \['T_1'\]"),
    (lambda w: (w.root / "tests" / NEW / "009_N_1.npz").write_bytes(b""), "a molecule has two files"),
    (lambda w: (w.root / "tests" / "validation").mkdir(), "its folders are"),
    (lambda w: w.record.write_text(json.dumps({"frozen_split": {"sha256": {"training": "0"}}}), encoding="utf-8"),
     r"seed0\.json: its split has other checksums"),
    (lambda w: w.record.write_text(json.dumps({"holdout_a": {}}), encoding="utf-8"), "not the record of a training under a frozen split"),
    (lambda w: w.record.write_text(json.dumps({"frozen_split": {"sha256": SR.FS.load(w.split).sha256, "validation_ids": ["V_1", "N_1"]}}),
                                   encoding="utf-8"), "the molecules its seeds stopped on are not molecules of the validation file"),
    (lambda w: (w.root / "release" / "seed-1.safetensors").write_bytes(b"more"), "2 networks .*, 1 training records; one record per network"),
    (lambda w: (w.split / "second.tsv").write_text("id\n", encoding="utf-8"), r"2 tables \(\*\.tsv\), expected one"),
], ids=["a validation molecule", "a training molecule", "a molecule twice", "a folder that is no test set", "another split's record",
        "an e6 record", "a record that stopped on a test molecule", "a network without a record", "two tables"])
def test_the_read_refuses_before_aromir_is_loaded_and_before_the_claim(world, change, message):
    change(world)
    with pytest.raises(SystemExit, match=message):
        SR.run(world.request())
    assert world.calls == [] and not world.out.exists() and not world.claim.exists()


def test_a_test_set_cannot_be_left_out_or_read_alone(world):
    for path in (world.root / "tests" / SIZE).iterdir():
        path.unlink()
    (world.root / "tests" / SIZE).rmdir()
    with pytest.raises(SystemExit, match=r"its folders are .* this read's sets are"):
        SR.run(world.request())


def test_the_table_must_hold_every_molecule_in_its_set_with_a_ring_system(world):
    table = world.split / "split_2026-01-01.tsv"
    text = table.read_text(encoding="utf-8")
    table.write_text(text.replace("N_1\ttest_new_ring", "N_1\ttest_known_ring"), encoding="utf-8")
    with pytest.raises(SystemExit, match=r"1 molecules of split_test_new_ring_2026-01-01 are in another set there: \['N_1'\]"):
        SR.run(world.request())
    table.write_text("\n".join(line for line in text.splitlines() if not line.startswith("K_2")) + "\n", encoding="utf-8")
    with pytest.raises(SystemExit, match=r"1 molecules of split_test_known_ring_2026-01-01 are not in it: \['K_2'\]"):
        SR.run(world.request())
    table.write_text(text.replace("S_1\ttest_size\tusable\t6\tC1CCC2CCCCC2C1", "S_1\ttest_size\tusable\t6\t"), encoding="utf-8")
    with pytest.raises(SystemExit, match=r"1 molecules of split_test_size_2026-01-01 have no ring system there: \['S_1'\]"):
        SR.run(world.request())
    assert world.calls == []


@pytest.mark.parametrize(("file_name", "table_name", "same"), [
    ("training", "training", True), ("validation", "training", False), (NEW, "test_new_ring", True), (NEW, "test_new", False),
    (NEW, "test_known_ring", False), ("split_test_new_ring", "test_new_ring", False)])
def test_an_id_files_set_is_the_tables_by_its_whole_name(file_name, table_name, same):
    assert SR._same_set(file_name, table_name) is same


def test_a_read_that_disagrees_with_aromirs_own_writes_no_record(world, monkeypatch):
    def off(_aromir, reference, _release, systems):
        return three_bands(reference.path.stem, 1.2, systems)

    monkeypatch.setattr(SR, "molecule_bands", off)
    with pytest.raises(SystemExit, match=r"this read gives .* aromir's measure"):
        SR.run(world.request())
    assert not world.out.exists()


def test_the_interval_is_compared_with_aromirs_only_where_both_resample_molecules():
    ours = {"beside": {SC.FAMILIES_EVERYWHERE: {"ring-ip": {"rms_cm": 1.0, "n_modes": 4, "n_molecules": 2, "interval_cm": [0.5, 1.5]}}}}
    theirs = {"band_error_seed_mean": {"ring-ip": {"rms_cm": 1.0, "n_modes": 4, "n_molecules": 2, "interval_cm": [0.9, 1.1]}}}
    SR.agree("s", ours, theirs, SC.BY_SYSTEM)
    with pytest.raises(SystemExit, match="set s, ring-ip"):
        SR.agree("s", ours, theirs, SC.BY_MOLECULE)
    ours["beside"][SC.FAMILIES_EVERYWHERE]["ring-ip"]["interval_cm"] = None             # one molecule: this read has no interval
    SR.agree("s", ours, theirs, SC.BY_MOLECULE)


def test_a_training_record_named_twice_does_not_stand_for_two_networks(world):
    (world.root / "release" / "seed-1.safetensors").write_bytes(b"more")
    with pytest.raises(SystemExit, match="a training record is named twice"):
        SR.run(world.request(records=(world.record, world.record)))


@pytest.mark.parametrize(("change", "message"), [
    ({"mode": "all"}, "mode 'all'"), ({"records": ()}, "no training record"), ({"network_folder": Path("nowhere")}, "nowhere: no such folder")])
def test_a_request_is_checked_as_it_is_made(world, change, message):
    with pytest.raises(SystemExit, match=message):
        world.request(**change)


def test_the_registered_read_refuses_an_aromir_with_uncommitted_changes_before_the_claim(world, monkeypatch):
    changed = SimpleNamespace(**(vars(fake_aromir([])) | {"uncommitted_changes": True}))
    monkeypatch.setattr(SR, "load_aromir", lambda _src: changed)
    with pytest.raises(SystemExit, match="tracked files differ from commit abc123"):
        SR.run(world.request())
    assert not world.claim.exists()
    SR.run(world.request("validation"))                       # the validation read is no registered read and says so in its record
    assert json.loads((world.root / "release" / "split_read_validation.json").read_text(encoding="utf-8"))["aromir_uncommitted_changes"]


def test_an_aromir_with_other_kinds_or_bands_is_refused():
    SR.check_kinds({kind: list(names) for kind, names in SC.KINDS.items()}, Path("src"))
    renamed = {kind: tuple(names) for kind, names in SC.KINDS.items()} | {"out-of-plane": ("CH-oop", "ring-pucker")}
    with pytest.raises(SystemExit, match="not the registered ones"):
        SR.check_kinds(renamed, Path("src"))
    with pytest.raises(SystemExit, match="not the registered ones"):
        SR.check_kinds({kind: names for kind, names in SC.KINDS.items() if kind != "other"}, Path("src"))


def test_a_mode_is_near_one_half_inside_the_window_and_strictly_between_the_shares():
    position = np.array([599.9, 600.0, 800.0, 800.0, 800.0, 800.0, 1049.9, 1050.0])
    share = np.array([0.5, 0.5, 0.3, 0.31, 0.69, 0.7, 0.5, 0.5])
    assert SR.near_half(position, share).tolist() == [False, True, False, True, True, False, True, False]


def test_a_band_has_the_names_and_the_mark_of_the_low_level_mode_it_is_paired_with():
    """The corrected modes come in another order than the low-level ones: names and marks follow the pairing, not the index."""
    wavenumbers = {"low": [700.0, 800.0, 3000.0], "low+c": [3001.0, 702.0, 803.0], "target": [3010.0, 705.0, 810.0]}

    def nearest(modes, others):
        return np.array([int(np.argmin(np.abs(others.wavenumbers - w))) for w in modes.wavenumbers])

    geometry = SimpleNamespace(symbols=("C", "C", "H", "N"))
    aromir = SimpleNamespace(
        evaluation=SimpleNamespace(as_printed=lambda _reference, _release: (geometry, "low", "target")),
        vibrations=SimpleNamespace(vibrational_modes=lambda hessian, _geometry: SimpleNamespace(wavenumbers=np.array(wavenumbers[hessian]))),
        spectrum=SimpleNamespace(partners=nearest),
        families=SimpleNamespace(classify=lambda _geometry, _low: ("CH-oop", "CH-oop", "CH-stretch")),
        bands=SimpleNamespace(classify=lambda _geometry, _low: ("CH-oop", "oop-deformation", "CH-sp2-stretch"),
                              out_of_plane=lambda _geometry, _low: np.array([0.5, 0.9, 0.0])))
    release = SimpleNamespace(corrections=lambda _geometry, _hessian: SimpleNamespace(mean="+c"))
    reference = SimpleNamespace(name="m", geometry="as computed", hessian="as computed")
    one = SR.molecule_bands(aromir, reference, release, ("C1CCCCC1",))
    assert one.error_cm.tolist() == [-9.0, -3.0, -7.0] and one.reference_cm.tolist() == [3010.0, 705.0, 810.0]
    assert one.band == ("CH-sp2-stretch", "CH-oop", "oop-deformation") and one.family == ("CH-stretch", "CH-oop", "CH-oop")
    assert one.near_half.tolist() == [False, True, False] and one.n_heavy == 3


def test_too_few_arguments_print_the_usage():
    with pytest.raises(SystemExit, match=r"python split_read\.py tests"):
        SR.main(["tests", "src"])


def test_the_registered_folders_table_holds_every_molecule_with_a_ring_system():
    split = SR.FS.load(REGISTERED)
    systems = SR.ring_systems(REGISTERED, split)
    listed = [i for ids in (split.training, split.validation, *split.tests.values()) for i in ids]
    assert len(listed) == 1727 and all(systems[i] for i in listed)
    assert sorted(SR.listed_sets(split, "tests")) == ["split_test_known_ring_2026-12-20", "split_test_new_ring_2026-12-20",
                                                      "split_test_size_2026-12-20"]
    assert {len(v) for v in SR.listed_sets(split, "validation").values()} == {150}


def test_the_tests_are_judged_on_the_measured_labels_with_the_labels_as_made_beside(world, capsys):
    write_label_list(world.root / "tests", {"N_2": SR.MEASURED_WORDS[1], "N_3": SR.MEASURED_WORDS[2]})
    request = world.request()
    record = SR.run(request)
    beside = json.loads(request.out_as_made.read_text(encoding="utf-8"))
    assert list(beside["sets"]) == list(record["sets"]) == [KNOWN, NEW, SIZE] and beside["judged_record"] == world.out.name
    family = SC.JUDGED_ON_20_DECEMBER[0]
    rms = [one["sets"][SIZE]["beside"][SC.FAMILIES_EVERYWHERE][family]["rms_cm"] for one in (record, beside)]
    assert rms == [1.0, 3.0]                                   # the judged read is of the measured labels, the other one beside it
    assert record["labels"] == SR.LABELS_NOTE and record["labels_as_made_record"] == request.out_as_made.name
    assert record["labels_per_set"][NEW] == {"n_by_labels": dict(zip(SR.MEASURED_WORDS, (1, 1, 1, 0), strict=True)),
                                             "read_without_a_measurement": ["N_3"], "measured_imaginary": []}
    assert record["labels_per_set"][KNOWN]["n_by_labels"][SR.MEASURED_WORDS[0]] == 2
    assert world.calls.count("measure") == 2 and json.loads(world.out.read_text(encoding="utf-8")) == record
    assert capsys.readouterr().out.count("beside it, against the labels as made") == 3


def validation_as_made(world) -> Path:
    """The validation molecules a second time, with the labels as made; the first folder gets the list of measured ones."""
    as_made = world.root / "validation_as_made"
    shutil.copytree(world.root / "validation", as_made)
    for path in as_made.rglob("*.npz"):
        path.write_bytes(b"as made")
    write_label_list(world.root / "validation", {"V_2": SR.MEASURED_WORDS[1]})
    return as_made


def test_the_validation_read_is_judged_on_measured_labels_when_it_has_two_folders(world, capsys):
    request = world.request("validation", as_made=validation_as_made(world))
    record = SR.run(request)
    beside = json.loads(request.out_as_made.read_text(encoding="utf-8"))
    assert request.out_as_made.name == "split_read_validation_labels_as_made.json" and beside["judged_record"] == request.out.name
    assert record["read"] == beside["read"] == "validation" and record["note"] == SR.VALIDATION_NOTE
    assert record["labels"] == SR.LABELS_NOTE and record["labels_as_made_record"] == request.out_as_made.name
    assert record["labels_per_set"]["validation"]["n_by_labels"] == dict(zip(SR.MEASURED_WORDS, (1, 1, 0, 0), strict=True))
    assert not world.claim.exists()                            # a validation read claims no test set, with one folder or two
    assert world.calls.count("measure") == 2 and capsys.readouterr().out.count("beside it, against the labels as made") == 1


def test_a_validation_read_with_two_folders_needs_the_list_of_measured_labels(world):
    as_made = validation_as_made(world)
    (world.root / "validation" / SR.LABELS_MEASURED).unlink()
    with pytest.raises(SystemExit, match=r"labels_measured\.tsv: no such file; a read with --as-made is judged against the measured"):
        world.request("validation", as_made=as_made)


def test_a_validation_read_with_two_folders_waits_for_every_measurement(world):
    as_made = validation_as_made(world)
    write_label_list(world.root / "validation", {"V_2": SR.MEASURED_WORDS[2]})
    with pytest.raises(SystemExit, match=r"1 validation molecules with a mode below the threshold have no measurement.*: V_2$"):
        SR.run(world.request("validation", as_made=as_made))
    assert not list((world.root / "release").glob("split_read_*.json")) and world.calls.count("measure") == 0


def test_the_tests_are_read_with_an_unmeasured_molecule_as_before(world):
    write_label_list(world.root / "tests", {"N_3": SR.MEASURED_WORDS[2]})
    assert SR.run(world.request())["labels_per_set"][NEW]["read_without_a_measurement"] == ["N_3"]


def test_the_validation_read_has_one_folder_and_no_word_on_measured_labels(world):
    record = SR.run(world.request("validation"))
    assert not {"labels", "labels_per_set", "labels_as_made_record"} & set(record)
    assert not world.request("validation", network_folder=other_network_folder(world, "second")).out_as_made.exists()


@pytest.mark.parametrize(("mode", "change", "message"), [
    ("tests", {"as_made": None}, "the tests are read with --as-made"),
    ("tests", {"as_made": Path("nowhere")}, "nowhere: no such folder"),
], ids=["the tests without the labels as made", "a folder that is not there"])
def test_the_label_folders_are_checked_as_the_request_is_made(world, mode, change, message):
    with pytest.raises(SystemExit, match=message):
        world.request(mode, **change)


def test_a_folder_for_the_labels_as_made_does_not_hold_the_list_of_measured_ones(world):
    write_label_list(world.root / "as_made")
    with pytest.raises(SystemExit, match=r"holds labels_measured\.tsv: it is to hold the labels as made"):
        world.request()
    write_label_list(world.root / "validation")
    with pytest.raises(SystemExit, match=r"holds labels_measured\.tsv"):
        world.request("validation")


@pytest.mark.parametrize(("text", "message"), [
    (None, r"labels_measured\.tsv: no such file"),
    (f"set\tid\tlabels\n{NEW}\tN_1\tguessed\n", "rows of no set of this read, or without one of"),
    ("set\tid\tlabels\nvalidation\tV_1\tmeasured\n", "rows of no set of this read"),
    (f"set\tid\tlabels\n{NEW}\tN_1\tmeasured\n", "are not the set's molecule files, each once"),
], ids=["no list", "an unknown word", "a set of the other mode", "not every molecule"])
def test_the_list_of_measured_labels_is_checked_before_the_claim(world, text, message):
    path = world.root / "tests" / SR.LABELS_MEASURED
    path.unlink() if text is None else path.write_text(text, encoding="utf-8")
    with pytest.raises(SystemExit, match=message):
        SR.run(world.request())
    assert world.calls == [] and not world.claim.exists()


def test_the_two_label_folders_hold_the_same_molecules_and_drop_outs(world):
    (world.root / "as_made" / NEW / "001_N_2.npz").unlink()
    (world.root / "as_made" / SR.DROPPED_OUT).write_text(f"set\tid\treason\tlabels\n{NEW}\tN_2\tfailed\tabsent\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="do not hold the same molecule files and drop-outs"):
        SR.run(world.request())
    assert world.calls == [] and not world.claim.exists()


def test_the_command_line_takes_the_folder_of_the_labels_as_made_anywhere(world, monkeypatch):
    seen = []
    monkeypatch.setattr(SR, "run", seen.append)
    args = ["tests", str(world.root), str(world.split), str(world.root / "tests"), str(world.root / "release"), str(world.record)]
    SR.main([*args[:3], "--as-made", str(world.root / "as_made"), *args[3:]])
    assert seen[0].as_made == world.root / "as_made" and seen[0].records == (world.record,)
    with pytest.raises(SystemExit, match="--as-made needs a folder"):
        SR.main([*args, "--as-made"])


def test_the_networks_are_tied_to_their_records_by_the_folders_provenance(world):
    path = world.root / "release" / SR.PROVENANCE
    assert SR.run(world.request("validation"))["provenance"] == json.loads(path.read_text(encoding="utf-8"))
    path.unlink()
    assert SR.run(world.request("validation", network_folder=other_network_folder(world, "old", provenance=False)))["provenance"] is None
    with pytest.raises(SystemExit, match=r"provenance\.json: no such file; the registered read"):
        SR.run(world.request(network_folder=other_network_folder(world, "bare", provenance=False)))
    assert world.calls.count("measure") == 2 and not world.claim.exists()


@pytest.mark.parametrize(("change", "message"), [
    ({"network_sha256": "0" * 64}, r"seed-0\.safetensors is not the network its provenance names"),
    ({"training_record_sha256": "0" * 64}, "the training records given are not the ones the networks' provenance names"),
], ids=["another network file", "another training record"])
def test_a_network_or_record_that_the_provenance_does_not_name_is_refused_before_the_claim(world, change, message):
    path = world.root / "release" / SR.PROVENANCE
    held = json.loads(path.read_text(encoding="utf-8"))
    held["seed-0.safetensors"] |= change
    path.write_text(json.dumps(held), encoding="utf-8")
    with pytest.raises(SystemExit, match=message):
        SR.run(world.request())
    assert world.calls == [] and not world.claim.exists()


def test_a_network_without_a_row_in_the_provenance_is_refused(world):
    (world.root / "release" / SR.PROVENANCE).write_text("{}", encoding="utf-8")
    with pytest.raises(SystemExit, match="does not name exactly the folder's networks"):
        SR.run(world.request())


@pytest.mark.parametrize(("judged", "as_made", "words", "message"), [
    (b"as made", b"as made", {}, "N_1: said to be 'measured', and its two files hold the same Hessians"),
    (b"", b"as made", {"N_1": SR.MEASURED_WORDS[2]}, "N_1: said to be 'as made: no measurement', and its two files hold other Hessians"),
    (b"moved", b"as made", {}, "N_1: another geometry or atom order"),
], ids=["measured, and the same files", "as made, and other files", "another geometry"])
def test_the_two_files_of_a_molecule_fit_its_word_before_the_claim(world, judged, as_made, words, message):
    write_label_list(world.root / "tests", words)
    (world.root / "tests" / NEW / "000_N_1.npz").write_bytes(judged)
    (world.root / "as_made" / NEW / "000_N_1.npz").write_bytes(as_made)
    with pytest.raises(SystemExit, match=message):
        SR.run(world.request())
    assert world.calls == [] and not world.claim.exists()


def test_a_fault_in_the_read_beside_costs_nothing_of_the_judged_read(world, monkeypatch):
    def bands(aromir, reference, release, systems):
        if reference.hessian == "as made":
            raise RuntimeError("the read beside failed")
        return fake_bands(aromir, reference, release, systems)

    monkeypatch.setattr(SR, "molecule_bands", bands)
    request = world.request()
    with pytest.raises(RuntimeError, match="the read beside failed"):
        SR.run(request)
    assert json.loads(world.out.read_text(encoding="utf-8"))["sets"][SIZE]["n_molecules"] == 2 and not request.out_as_made.exists()


def test_a_record_of_the_read_beside_is_never_overwritten(world):
    world.request().out_as_made.write_text("{}", encoding="utf-8")
    with pytest.raises(SystemExit, match=r"split_read_tests_labels_as_made\.json exists: a read is never overwritten"):
        world.request()
