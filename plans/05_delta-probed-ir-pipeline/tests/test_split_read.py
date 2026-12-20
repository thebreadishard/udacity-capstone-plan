"""The frozen split's read on a made-up split folder with a stand-in for aromir (TASKS 455): which molecules it takes, what it
refuses before a molecule is read, and that a test set is read once. The cells themselves are in test_split_cells.py; the
registered folder's table is checked against its id files."""
from __future__ import annotations

import json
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


def interval(parts, line):
    rms = [float(np.sqrt(np.mean(p**2))) for p in parts]
    return min(rms), max(rms), float(np.mean([r <= line for r in rms]))


def fake_aromir(calls: list[str]) -> SimpleNamespace:
    """A stand-in with aromir's entry points: `evaluate` gives the whole-range numbers this read must agree with."""
    def evaluate(_release, folder):
        calls.append("evaluate")
        out = {}
        for sub in sorted(p for p in Path(folder).iterdir() if p.is_dir()):
            n = len(list(sub.glob("*.npz")))
            cell = {"rms_cm": 1.0, "n_modes": n, "n_molecules": n, "interval_cm": [1.0, 1.0]}
            empty = {"rms_cm": None, "n_modes": 0, "n_molecules": 0}
            out[sub.name] = {"band_error_seed_mean": {f: cell if f in SC.JUDGED else empty for f in SC.FAMILIES}}
        return out

    return SimpleNamespace(release=SimpleNamespace(load=lambda _folder: SimpleNamespace(network_version="9.9")),
                           evaluation=SimpleNamespace(evaluate=evaluate, interval=interval, read=lambda path: path))


def fake_bands(_aromir, path, _release, systems):
    """One band of each judged kind, 1 cm-1 off, per molecule file."""
    name = path.stem.partition("_")[2]
    return SC.MoleculeBands(name, np.ones(3), np.array([3000.0, 1500.0, 800.0]), SC.JUDGED, systems)


@pytest.fixture
def world(tmp_path, monkeypatch):
    """A split folder, the molecule folders of both modes, a release folder and one training record."""
    split = tmp_path / "split"
    split.mkdir()
    rows = ["id\tset\tstate\theavy\tsystems\tsmiles"]
    for table_name, (stem, ids, system) in SETS.items():
        (split / f"{stem}.txt").write_text("\n".join(ids) + "\n", encoding="utf-8")
        rows += [f"{i}\t{table_name}\tusable\t6\t{system}\tc1ccccc1" for i in ids]
    (split / "split_2026-01-01.tsv").write_text("\n".join(rows) + "\n", encoding="utf-8")
    for mode, stems in (("tests", (NEW, KNOWN, SIZE)), ("validation", ("validation",))):
        for stem in stems:
            (tmp_path / mode / stem).mkdir(parents=True)
            ids = next(v[1] for k, v in SETS.items() if stem in (k, v[0]))
            for n, i in enumerate(ids):
                (tmp_path / mode / stem / f"{n:03d}_{i}.npz").write_bytes(b"")
    (tmp_path / "release").mkdir()
    record = tmp_path / "seed0.json"
    record.write_text(json.dumps({"frozen_split": {"sha256": SR.FS.load(split).sha256}}), encoding="utf-8")
    calls: list[str] = []
    monkeypatch.setattr(SR, "load_aromir", lambda _src: fake_aromir(calls))
    monkeypatch.setattr(SR, "molecule_bands", fake_bands)
    return SimpleNamespace(root=tmp_path, split=split, record=record, calls=calls,
                           request=lambda mode="tests", **k: SR.Request(**({"mode": mode, "aromir_src": tmp_path, "split_dir": split,
                                                                           "molecules": tmp_path / mode, "release": tmp_path / "release",
                                                                           "records": (record,)} | k)))


def test_the_tests_are_read_from_the_id_files_and_written_once(world):
    record = SR.run(world.request())
    assert list(record["sets"]) == [KNOWN, NEW, SIZE] and record["read"] == "tests" and record["note"] is None
    assert [record["sets"][s]["n_molecules"] for s in (KNOWN, NEW, SIZE)] == [2, 3, 2]
    assert record["sets"][SIZE]["resampling_unit"] == SC.BY_MOLECULE and record["sets"][SIZE]["n_units"] == 2
    assert record["sets"][NEW]["resampling_unit"] == SC.BY_SYSTEM and record["sets"][NEW]["n_units"] == 1
    assert record["sets"][NEW]["verdict"] == SC.NOT_TESTED                     # three molecules: no cell has thirty
    assert record["sets"][NEW]["per_kind_of_ring_atoms"] == {"ring O or ring S": {"n_molecules": 3, "n_systems": 1, "tested": False,
                                                                                 "cells": None}}
    assert record["sets"][KNOWN]["per_kind_of_ring_atoms"] is None
    assert record["split_sha256"] == SR.FS.load(world.split).sha256 and record["training_records"] == ["seed0.json"]
    written = world.root / "release" / "split_read_tests.json"
    assert json.loads(written.read_text(encoding="utf-8")) == record
    world.calls.clear()
    with pytest.raises(SystemExit, match=r"split_read_tests\.json exists: a read is never overwritten, and a test set is read once"):
        world.request()
    assert world.calls == []


def test_the_validation_read_takes_the_validation_file_and_says_what_it_is(world):
    record = SR.run(world.request("validation"))
    assert list(record["sets"]) == ["validation"] and record["note"] == SR.VALIDATION_NOTE
    assert (world.root / "release" / "split_read_validation.json").is_file()
    assert not (world.root / "release" / "split_read_tests.json").exists()


def test_a_listed_molecule_without_a_file_has_dropped_out_and_is_named(world):
    (world.root / "tests" / NEW / "001_N_2.npz").unlink()
    one = SR.run(world.request())["sets"][NEW]
    assert (one["n_listed"], one["n_molecules"], one["dropped_out"]) == (3, 2, ["N_2"])


@pytest.mark.parametrize(("change", "message"), [
    (lambda w: (w.root / "tests" / NEW / "009_V_1.npz").write_bytes(b""), r"1 molecules that split_test_new_ring_2026-01-01 does not list: \['V_1'\]"),
    (lambda w: (w.root / "tests" / NEW / "009_T_1.npz").write_bytes(b""), r"does not list: \['T_1'\]"),
    (lambda w: (w.root / "tests" / NEW / "009_N_1.npz").write_bytes(b""), "a molecule has two files"),
    (lambda w: (w.root / "tests" / "validation").mkdir(), "its folders are"),
    (lambda w: [p.unlink() for p in (w.root / "tests" / SIZE).iterdir()], "no molecule"),
    (lambda w: w.record.write_text(json.dumps({"frozen_split": {"sha256": {"training": "0"}}}), encoding="utf-8"),
     "seed0.json: its split has other checksums"),
    (lambda w: w.record.write_text(json.dumps({"holdout_a": {}}), encoding="utf-8"), "not the record of a training under a frozen split"),
    (lambda w: (w.split / "second.tsv").write_text("id\n", encoding="utf-8"), r"2 tables \(\*\.tsv\), expected one"),
], ids=["a validation molecule", "a training molecule", "a molecule twice", "a folder that is no test set", "an empty set",
        "another split's record", "an e6 record", "two tables"])
def test_the_read_refuses_before_aromir_is_loaded(world, change, message):
    change(world)
    with pytest.raises(SystemExit, match=message):
        SR.run(world.request())
    assert world.calls == [] and not (world.root / "release" / "split_read_tests.json").exists()


def test_a_test_set_cannot_be_left_out_or_read_alone(world):
    for path in (world.root / "tests" / SIZE).iterdir():
        path.unlink()
    (world.root / "tests" / SIZE).rmdir()
    with pytest.raises(SystemExit, match=r"its folders are .* this read's sets are"):
        SR.run(world.request())


def test_the_table_must_hold_every_molecule_in_the_set_its_id_file_says(world):
    table = world.split / "split_2026-01-01.tsv"
    text = table.read_text(encoding="utf-8")
    table.write_text(text.replace("N_1\ttest_new_ring", "N_1\ttest_known_ring"), encoding="utf-8")
    with pytest.raises(SystemExit, match=r"1 molecules of split_test_new_ring_2026-01-01 are in another set there: \['N_1'\]"):
        SR.run(world.request())
    table.write_text("\n".join(line for line in text.splitlines() if not line.startswith("K_2")) + "\n", encoding="utf-8")
    with pytest.raises(SystemExit, match=r"1 molecules of split_test_known_ring_2026-01-01 are not in it: \['K_2'\]"):
        SR.run(world.request())


def test_a_read_that_disagrees_with_aromirs_own_writes_nothing(world, monkeypatch):
    def off(_aromir, path, _release, systems):
        return SC.MoleculeBands(path.stem, np.full(3, 1.2), np.array([3000.0, 1500.0, 800.0]), SC.JUDGED, systems)

    monkeypatch.setattr(SR, "molecule_bands", off)
    with pytest.raises(SystemExit, match=r"this read gives .* aromir's evaluate"):
        SR.run(world.request())
    assert not (world.root / "release" / "split_read_tests.json").exists()


def test_the_interval_is_compared_with_aromirs_only_where_both_resample_molecules():
    ours = {"beside": {"whole range": {"ring-ip": {"rms_cm": 1.0, "n_modes": 4, "n_molecules": 2, "interval_cm": [0.5, 1.5]}}}}
    theirs = {"band_error_seed_mean": {"ring-ip": {"rms_cm": 1.0, "n_modes": 4, "n_molecules": 2, "interval_cm": [0.9, 1.1]}}}
    SR.agree("s", ours, theirs, SC.BY_SYSTEM)
    with pytest.raises(SystemExit, match="set s, ring-ip"):
        SR.agree("s", ours, theirs, SC.BY_MOLECULE)


@pytest.mark.parametrize(("change", "message"), [
    ({"mode": "all"}, "mode 'all'"), ({"records": ()}, "no training record"), ({"release": Path("nowhere")}, "nowhere: no such folder")])
def test_a_request_is_checked_as_it_is_made(world, change, message):
    with pytest.raises(SystemExit, match=message):
        world.request(**change)


def test_too_few_arguments_print_the_usage():
    with pytest.raises(SystemExit, match=r"python split_read\.py tests"):
        SR.main(["tests", "src"])


def test_the_registered_folders_table_holds_every_molecule_with_a_ring_system():
    split = SR.FS.load(REGISTERED)
    systems = SR.ring_systems(REGISTERED, split)
    listed = [i for ids in (split.training, split.validation, *split.tests.values()) for i in ids]
    assert len(listed) == 1656 and all(systems[i] for i in listed)
    assert sorted(SR.listed_sets(split, "tests")) == ["split_test_known_ring_2026-12-20", "split_test_new_ring_2026-12-20",
                                                      "split_test_size_2026-12-20"]
    assert {len(v) for v in SR.listed_sets(split, "validation").values()} == {150}
