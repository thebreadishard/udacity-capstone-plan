"""The writer of a frozen split's sets on a made-up split folder and corpus with a stand-in for aromir (TASKS 455): which
molecules it writes under which names, that atoms and Hessians move together, what counts as dropped out, and that the read
accepts what it wrote."""
from __future__ import annotations

import json
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

PLAN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLAN / "probes"))
import split_molecules as SM  # noqa: E402
import split_read as SR  # noqa: E402

NEW, SIZE = "split_test_new_ring_2026-01-01", "split_test_size_2026-01-01"
SETS = {"split_training_2026-01-01": ["T_1"], "split_validation_2026-01-01": ["V_1", "V_2"], NEW: ["N_1", "N_2", "N_3"], SIZE: ["S_1"]}


@dataclass(frozen=True)
class Geometry:
    """The stand-in's aromir.molecule.Geometry."""

    symbols: tuple[str, ...]
    coords_bohr: np.ndarray

    @property
    def n_atoms(self) -> int:
        return len(self.symbols)

    def reordered(self, order: list[int]) -> Geometry:
        return Geometry(tuple(self.symbols[i] for i in order), self.coords_bohr[order])


@dataclass(frozen=True)
class Reference:
    """The stand-in's aromir.evaluation.Reference."""

    name: str
    geometry: Geometry
    hessian: np.ndarray
    reference_hessian: np.ndarray


def write(path: Path, reference: Reference) -> None:
    np.savez(path, name=reference.name, symbols=np.array(reference.geometry.symbols), coords_bohr=reference.geometry.coords_bohr,
             hessian=reference.hessian, reference_hessian=reference.reference_hessian)


class FakeAromirError(Exception):
    """The stand-in's aromir.errors.AromirError."""


def fake_aromir(xyz: list[str]) -> SimpleNamespace:
    """aromir's entry points the writer calls; its canonical order is the atoms reversed, an element X has no bonding
    pattern, and a low-level Hessian whose first element is 0.5 gets an imaginary mode when averaged."""
    def parse_xyz(path: Path) -> int:
        if "\nX " in path.read_text(encoding="utf-8"):
            raise FakeAromirError("no neutral bonding pattern")
        xyz.append(path.read_text(encoding="utf-8"))
        return int(xyz[-1].splitlines()[0])

    return SimpleNamespace(molecule=SimpleNamespace(Geometry=Geometry), constants=SimpleNamespace(ANGSTROM_PER_BOHR=0.5),
                           admission=SimpleNamespace(parse_xyz=parse_xyz), errors=SimpleNamespace(AromirError=FakeAromirError),
                           symmetry=SimpleNamespace(symmetrized_geometry=lambda geometry: (geometry, "maps"),
                                                    symmetrized_hessian=lambda low, _maps: -low if low[0, 0] == 0.5 else low),
                           vibrations=SimpleNamespace(vibrational_modes=lambda low, _geometry: SimpleNamespace(
                               n_imaginary=int(low[0, 0] < 0))),
                           geometry=SimpleNamespace(canonical_order=lambda n_atoms: list(range(n_atoms))[::-1]),
                           evaluation=SimpleNamespace(Reference=Reference, write=write))


def corpus_molecule(corpus: Path, mol_id: str, imaginary: str = "", symbols: tuple[str, str] = ("c", "H")) -> None:
    """Two atoms: the low-level Hessian counts its 36 elements, the reference one is its negative. The stand-in calls a
    low-level Hessian with a negative first element one with an imaginary mode."""
    folder = corpus / mol_id
    folder.mkdir(parents=True)
    (folder / "geometry.json").write_text(json.dumps({"symbols": list(symbols), "coords_bohr": [[0, 0, 0], [2, 4, 6]]}), encoding="utf-8")
    low = np.arange(36, dtype=float).reshape(6, 6) + {"": 0.0, "computed": -1.0, "averaged": 0.5}[imaginary]
    np.savez(folder / "hessian_b3lyp_analytic.npz", H_projected=low)
    np.savez(folder / "hessian_wb97x_analytic.npz", H_projected=-low)


@pytest.fixture
def world(tmp_path, monkeypatch):
    split = tmp_path / "split"
    split.mkdir()
    for stem, ids in SETS.items():
        (split / f"{stem}.txt").write_text("\n".join(ids) + "\n", encoding="utf-8")
    for ids in SETS.values():
        for mol_id in ids:
            corpus_molecule(tmp_path / "corpus", mol_id)
    xyz: list[str] = []
    monkeypatch.setattr(SR, "load_aromir", lambda _src: fake_aromir(xyz))
    drop = tmp_path / "drop_outs.tsv"
    return SimpleNamespace(root=tmp_path, split=split, corpus=tmp_path / "corpus", out=tmp_path / "out", drop=drop, xyz=xyz,
                           run=lambda mode="tests", drop_outs=None: SM.run(mode, tmp_path, split, tmp_path / "corpus", tmp_path / "out",
                                                                             drop_outs))


def names(folder: Path) -> list[str]:
    return sorted(p.name for p in folder.iterdir())


def test_the_test_sets_are_written_under_their_id_files_names_in_the_files_order(world):
    world.run()
    assert names(world.out) == [SR.DROPPED_OUT, NEW, SIZE]
    assert names(world.out / NEW) == ["000_N_1.npz", "001_N_2.npz", "002_N_3.npz"] and names(world.out / SIZE) == ["000_S_1.npz"]
    assert (world.out / SR.DROPPED_OUT).read_text(encoding="utf-8") == "set\tid\treason\tlabels\n"
    assert not [p for p in world.root.iterdir() if ".partial." in p.name]


def test_atoms_and_both_hessians_move_together_into_aromirs_order(world):
    world.run()
    with np.load(world.out / NEW / "000_N_1.npz") as z:
        assert z["symbols"].tolist() == ["H", "C"] and z["coords_bohr"].tolist() == [[2, 4, 6], [0, 0, 0]]
        low = np.arange(36, dtype=float).reshape(6, 6)
        moved = low[np.ix_([3, 4, 5, 0, 1, 2], [3, 4, 5, 0, 1, 2])]
        assert np.array_equal(z["hessian"], moved) and np.array_equal(z["reference_hessian"], -moved)
    assert world.xyz[0].splitlines() == ["2", "split_molecules", "C 0.0000000000 0.0000000000 0.0000000000",
                                         "H 1.0000000000 2.0000000000 3.0000000000"]


def test_the_validation_set_is_written_as_validation(world):
    world.run("validation")
    assert names(world.out) == [SR.DROPPED_OUT, "validation"] and names(world.out / "validation") == ["000_V_1.npz", "001_V_2.npz"]


def test_a_dropped_out_molecule_is_not_written_and_keeps_its_place_and_reason(world):
    shutil.rmtree(world.corpus / "N_2")
    shutil.rmtree(world.corpus / "N_1")
    corpus_molecule(world.corpus, "N_1", imaginary="averaged")
    corpus_molecule(world.corpus, "N_2", imaginary="computed")
    (world.corpus / "N_3" / "hessian_wb97x_analytic.npz").unlink()
    world.drop.write_text("id\treason\nN_2\timaginary low-level mode\nN_3\tno analytic labels\nN_1\timaginary low-level mode\n",
                          encoding="utf-8")
    (world.split / f"{NEW}.txt").write_text("N_1\nN_2\nN_3\nN_4\n", encoding="utf-8")
    corpus_molecule(world.corpus, "N_4")
    world.run(drop_outs=world.drop)
    assert names(world.out / NEW) == ["003_N_4.npz"]
    assert (world.out / SR.DROPPED_OUT).read_text(encoding="utf-8") == (
        f"set\tid\treason\tlabels\n{NEW}\tN_1\timaginary low-level mode\tpresent, imaginary when averaged\n"
        f"{NEW}\tN_2\timaginary low-level mode\tpresent, imaginary as computed\n{NEW}\tN_3\tno analytic labels\tabsent\n")


def test_no_words_in_a_file_take_a_molecule_with_usable_labels_out_of_a_set(world):
    world.drop.write_text("id\treason\nN_2\timaginary low-level mode\nN_3\tan outlier\n", encoding="utf-8")
    with pytest.raises(SystemExit) as refusal:
        world.run(drop_outs=world.drop)
    assert str(refusal.value).startswith("2 dropped-out molecules have labels in which no imaginary low-level mode is found")
    assert "needs an amendment of the registration" in str(refusal.value)
    assert "N_2 (imaginary low-level mode); N_3 (an outlier)" in str(refusal.value) and not world.out.exists()


def test_the_read_accepts_what_the_writer_wrote(world):
    shutil.rmtree(world.corpus / "N_2")
    world.drop.write_text("id\treason\nN_2\toptimisation failed\n", encoding="utf-8")
    world.run(drop_outs=world.drop)
    listed = SR.listed_sets(SR.FS.load(world.split), "tests")
    gone = SR.dropped_out(world.out, listed)
    files = SR.molecule_files(world.out, listed, gone)
    assert [i for i, _ in files[NEW]] == ["N_1", "N_3"] and gone[NEW] == {"N_2": {"reason": "optimisation failed", "labels": "absent"}} and gone[SIZE] == {}


@pytest.mark.parametrize("part", SM.LABELS)
def test_a_molecule_without_labels_and_without_a_reason_is_refused_and_nothing_is_written(world, part):
    (world.corpus / "N_2" / part).unlink()
    (world.corpus / "S_1" / part).unlink()
    with pytest.raises(SystemExit) as refusal:
        world.run()
    assert "neither labels in the corpus nor a reason" in str(refusal.value)
    assert f"{NEW} 1: ['N_2']" in str(refusal.value) and f"{SIZE} 1: ['S_1']" in str(refusal.value)
    assert not world.out.exists() and world.xyz == []


@pytest.mark.parametrize(("rows", "message"), [
    ("V_1\tfailed", "names no molecule of this mode's sets"), ("X_9\tfailed", "names no molecule of this mode's sets"),
    ("N_1\t ", "names no molecule of this mode's sets with a reason"), ("N_1\tfailed\nN_1\tfailed again", "a second time"),
    ("S_1\tfailed", r"no molecule left in \['split_test_size_2026-01-01'\]"),
    (None, r"drop_outs\.tsv: no such file"),
], ids=["a molecule of the other mode", "an unknown molecule", "no reason", "a molecule twice", "a set left empty", "no such file"])
def test_the_drop_outs_are_checked_before_anything_is_written(world, rows, message):
    if rows is not None:
        world.drop.write_text(f"id\treason\n{rows}\n", encoding="utf-8")
    with pytest.raises(SystemExit, match=message):
        world.run(drop_outs=world.drop)
    assert not world.out.exists() and world.xyz == []


def test_a_writer_that_fails_leaves_no_folder(world, monkeypatch):
    def fail(*_args):
        raise RuntimeError("the disk is full")

    monkeypatch.setattr(SM, "write_dropped_out", fail)
    with pytest.raises(RuntimeError, match="the disk is full"):
        world.run()
    assert not world.out.exists() and not [p for p in world.root.iterdir() if ".partial." in p.name]


def test_molecules_that_cannot_be_written_are_all_named_and_nothing_is_written(world):
    for mol_id in ("N_2", "S_1"):
        shutil.rmtree(world.corpus / mol_id)
        corpus_molecule(world.corpus, mol_id, symbols=("X", "H"))
    np.savez(world.corpus / "N_3" / "hessian_b3lyp_analytic.npz", H=np.zeros((6, 6)))
    with pytest.raises(SystemExit) as refusal:
        world.run()
    text = str(refusal.value)
    assert text.startswith("3 molecules with labels that cannot be written in aromir's form; nothing is written.")
    assert "N_2: FakeAromirError: no neutral bonding pattern" in text and "S_1: FakeAromirError" in text and "N_3: KeyError" in text
    assert not world.out.exists() and not [p for p in world.root.iterdir() if ".partial." in p.name]


def test_a_set_longer_than_the_numbering_is_refused(world, monkeypatch):
    monkeypatch.setattr(SM, "MOST_MOLECULES", 2)
    with pytest.raises(SystemExit, match="more than 2 molecules"):
        world.run()


def test_the_out_folder_is_never_built_over_and_the_mode_is_checked(world):
    world.run()
    with pytest.raises(SystemExit, match="exists: remove it by hand"):
        world.run()
    with pytest.raises(SystemExit, match="mode 'all'"):
        world.run("all")
    with pytest.raises(SystemExit, match=r"python split_molecules\.py tests"):
        SM.main(["tests"])


def measured_folder(root: Path, ids: dict[str, tuple[str, ...]], below: float | None = SM.TEST_LABELS_BELOW_CM) -> Path:
    """A patch folder: per molecule the named measured Hessians (the low-level one all 7, the reference one all 9)."""
    patch = root / "patch"
    patch.mkdir()
    if below is not None:
        (patch / SM.low_mode_patch.RUN_SETTINGS_NAME).write_text(json.dumps({"below_cm": below, "step_bohr": 0.01}), encoding="utf-8")
    for mol_id, names in ids.items():
        (patch / mol_id).mkdir()
        for name in names:
            np.savez(patch / mol_id / name, H_projected=np.full((6, 6), 7.0 if "b3lyp" in name else 9.0), below_cm=100.0,
                     step_bohr=SM.STEP_BOHR)
    return patch


def test_measured_labels_are_taken_where_they_exist_and_every_molecule_gets_its_word(world, monkeypatch):
    monkeypatch.setattr(SM, "modes_below", lambda folder: 2 if folder.name == "N_3" else 0)
    patch = measured_folder(world.root, {"N_1": SM.MEASURED, "S_1": SM.MEASURED})
    SM.run("tests", world.root, world.split, world.corpus, world.out, None, patch)
    with np.load(world.out / NEW / "000_N_1.npz") as z:
        assert np.all(z["hessian"] == 7.0) and np.all(z["reference_hessian"] == 9.0) and z["symbols"].tolist() == ["H", "C"]
    with np.load(world.out / NEW / "001_N_2.npz") as z:
        assert z["hessian"][0, 0] == 21.0                               # the label as made, moved into aromir's order
    assert (world.out / SR.LABELS_MEASURED).read_text(encoding="utf-8").splitlines() == [
        "set\tid\tlabels", f"{NEW}\tN_1\tmeasured", f"{NEW}\tN_2\t{SR.MEASURED_WORDS[1]}", f"{NEW}\tN_3\t{SR.MEASURED_WORDS[2]}",
        f"{SIZE}\tS_1\tmeasured"]


def test_the_validation_set_takes_measured_labels_too(world, monkeypatch):
    monkeypatch.setattr(SM, "modes_below", lambda folder: 0)
    patch = measured_folder(world.root, {"V_1": SM.MEASURED})
    SM.run("validation", world.root, world.split, world.corpus, world.out, None, patch)
    assert (world.out / SR.LABELS_MEASURED).read_text(encoding="utf-8").splitlines() == [
        "set\tid\tlabels", "validation\tV_1\tmeasured", f"validation\tV_2\t{SR.MEASURED_WORDS[1]}"]
    with np.load(world.out / "validation" / "000_V_1.npz") as z:
        assert z["hessian"][0, 0] == 7.0 and z["reference_hessian"][0, 0] == 9.0


def test_without_the_option_the_labels_are_as_made_and_no_list_is_written(world):
    world.run()
    assert not (world.out / SR.LABELS_MEASURED).exists()


@pytest.mark.parametrize(("mode", "below", "ids", "message"), [
    ("tests", None, {}, r"run_settings\.json: no such file"),
    ("tests", 20.0, {}, r"made with a threshold of 20\.0 cm-1, the registration's is 100\.0"),
    ("tests", SM.TEST_LABELS_BELOW_CM, {"N_2": SM.MEASURED[:1]}, "one measured Hessian of the two"),
], ids=["a folder without run settings", "another threshold", "one Hessian of the two"])
def test_measured_labels_are_refused_and_nothing_is_written(world, mode, below, ids, message):
    patch = measured_folder(world.root, ids, below)
    with pytest.raises(SystemExit, match=message):
        SM.run(mode, world.root, world.split, world.corpus, world.out, None, patch)
    assert not world.out.exists()


def test_the_command_line_takes_the_patch_folder(world, monkeypatch):
    seen = []
    monkeypatch.setattr(SM, "run", lambda *args: seen.append(args))
    SM.main(["tests", "src", "split", "corpus", "--measured", "patch", "out"])
    assert seen == [("tests", Path("src"), Path("split"), Path("corpus"), Path("out"), None, Path("patch"))]
    with pytest.raises(SystemExit, match="--measured needs a folder"):
        SM.main(["tests", "src", "split", "corpus", "out", "--measured"])


def test_a_measurement_with_an_imaginary_low_level_mode_is_not_taken(world, monkeypatch):
    monkeypatch.setattr(SM, "modes_below", lambda _folder: 1)
    patch = measured_folder(world.root, {"N_1": SM.MEASURED})
    np.savez(patch / "N_1" / SM.MEASURED[0], H_projected=np.full((6, 6), -7.0), below_cm=100.0, step_bohr=SM.STEP_BOHR)
    SM.run("tests", world.root, world.split, world.corpus, world.out, None, patch)
    with np.load(world.out / NEW / "000_N_1.npz") as z:
        assert z["hessian"][0, 0] == 21.0                               # the label as made
    assert f"{NEW}\tN_1\t{SR.MEASURED_WORDS[3]}" in (world.out / SR.LABELS_MEASURED).read_text(encoding="utf-8")


@pytest.mark.parametrize(("fields", "message"), [
    ({"below_cm": 20.0, "step_bohr": 0.01}, r"measured below 20\.0 cm-1 with a step of 0\.01 bohr"),
    ({"below_cm": 100.0, "step_bohr": 0.02}, r"with a step of 0\.02 bohr"),
    ({"below_cm": 100.0, "step_bohr": 0.01, "atoms": 3}, r"a Hessian of shape \(9, 9\) for 2 atoms"),
], ids=["another threshold", "another step", "another molecule's size"])
def test_a_measured_hessian_made_otherwise_or_of_another_size_is_refused(world, monkeypatch, fields, message):
    monkeypatch.setattr(SM, "modes_below", lambda _folder: 1)
    patch = measured_folder(world.root, {"N_1": SM.MEASURED})
    side = 3 * fields.pop("atoms", 2)
    np.savez(patch / "N_1" / SM.MEASURED[1], H_projected=np.full((side, side), 9.0), **fields)
    with pytest.raises(SystemExit, match=message):
        SM.run("tests", world.root, world.split, world.corpus, world.out, None, patch)
    assert not world.out.exists()


def test_the_threshold_counts_the_directions_of_the_labels_below_it(monkeypatch, tmp_path):
    seen = []
    monkeypatch.setattr(SM.low_mode_patch, "label_directions", lambda folder, below: seen.append((folder, below)) or np.zeros((6, 2)))
    assert SM.modes_below(tmp_path) == 2 and seen == [(tmp_path, 100.0)]
