"""The read of amendment 8 (probes/low_mode_label_shift.py) on made-up records: stand-in aromir, two-atom molecules whose
Hessian's diagonal is their six wavenumbers."""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "probes"))
import low_mode_label_shift as LS

SM = LS.sm
HIGH = (300.0, 800.0, 1500.0, 3000.0)                    # four modes no measurement moves, unless a test says so


@dataclass(frozen=True)
class Geometry:
    symbols: tuple[str, ...]
    coords_bohr: np.ndarray


def fake_aromir() -> SimpleNamespace:
    """A Hessian's diagonal is its wavenumbers, in the order stored; a mode below 200 cm-1 is far-infrared, one above 2500
    a CH stretch, the others CC stretches."""
    def classify(_geometry, modes) -> tuple[str, ...]:
        return tuple("far-infrared" if w < 200 else "CH-sp2-stretch" if w > 2500 else "CC-stretch" for w in modes.wavenumbers)

    return SimpleNamespace(molecule=SimpleNamespace(Geometry=Geometry), commit="abc123", uncommitted_changes=False,
                           vibrations=SimpleNamespace(vibrational_modes=lambda H, _geometry: SimpleNamespace(wavenumbers=np.diag(H))),
                           bands=SimpleNamespace(classify=classify))


def hessian(folder: Path, name: str, wavenumbers: tuple[float, ...], **fields: float) -> None:
    np.savez(folder / name, H_projected=np.diag(wavenumbers), **fields)


def molecule(world, mol_id: str, made: dict[str, tuple[float, float]], measured: dict[str, tuple[float, float]] | None,
             high: tuple[float, ...] = HIGH, high_measured: tuple[float, ...] = HIGH) -> None:
    """A molecule with two soft modes per functional, as made and (unless None) as measured."""
    folder = world.corpus / mol_id
    folder.mkdir()
    (folder / SM.LABELS[0]).write_text(json.dumps({"symbols": ["C", "H"], "coords_bohr": [[0, 0, 0], [0, 0, 2]]}), encoding="utf-8")
    for tag, name in zip(LS.TAGS, SM.LABELS[1:], strict=True):
        hessian(folder, name, (*high, *made[tag]))            # stored unsorted: the read sorts
    if measured is not None:
        (world.patch / mol_id).mkdir()
        for tag, name in zip(LS.TAGS, SM.MEASURED, strict=True):
            hessian(world.patch / mol_id, name, (*high_measured, *measured[tag]), below_cm=100.0, step_bohr=SM.STEP_BOHR)


@pytest.fixture
def world(tmp_path, monkeypatch):
    corpus, patch = tmp_path / "corpus", tmp_path / "patch"
    corpus.mkdir()
    patch.mkdir()
    (patch / SM.low_mode_patch.RUN_SETTINGS_NAME).write_text(json.dumps({"below_cm": 100.0, "step_bohr": 0.01}), encoding="utf-8")
    monkeypatch.setattr(LS.sr, "load_aromir", lambda _src: fake_aromir())
    here = SimpleNamespace(root=tmp_path, corpus=corpus, patch=patch, ids=tmp_path / "ids.txt", out=tmp_path / "shift.json")

    def request(*ids: str, **changes) -> LS.Request:
        here.ids.write_text("# the list\n" + "\n".join(ids) + "\n", encoding="utf-8")
        return LS.Request(**({"aromir_src": tmp_path, "corpus": corpus, "patch": patch, "ids_file": here.ids, "out": here.out}
                             | changes))

    here.request = request
    return here


def test_noise_without_a_direction_and_under_the_floor_says_train_as_made(world, capsys):
    molecule(world, "A", {"b3lyp": (40.0, 80.0), "wb97x": (50.0, 90.0)}, {"b3lyp": (41.0, 80.0), "wb97x": (50.5, 90.5)})
    molecule(world, "B", {"b3lyp": (40.0, 80.0), "wb97x": (50.0, 90.0)}, {"b3lyp": (39.0, 80.0), "wb97x": (49.5, 89.5)})
    record = LS.run(world.request("A", "B"))
    soft = record["soft_mode_shift"]
    assert soft["b3lyp"] == {"n_molecules": 2, "mean_cm": 0.0, "standard_error_cm": pytest.approx(0.5), "differs_from_zero": False}
    assert soft[LS.DIFFERENCE]["mean_cm"] == 0.0 and soft[LS.DIFFERENCE]["standard_error_cm"] == pytest.approx(0.0)
    skeleton = record["floor_per_kind"]["skeleton"]                    # four far-infrared modes, each moved 0.5 in ωB97X
    assert skeleton == {"n_modes": 4, "rms_shift_cm": pytest.approx(0.5), "judged": True, "above_the_floor": False}
    assert record["floor_per_kind"]["stretch-bend"]["n_modes"] == 6 and record["floor_per_kind"]["H-stretch"]["rms_shift_cm"] == 0.0
    assert record["rule"]["word"] == LS.AS_MADE and record["rule"]["reasons"] == []
    assert json.loads(world.out.read_text(encoding="utf-8")) == record and "train on the labels as made" in capsys.readouterr().out


def test_a_shift_with_a_direction_says_measure(world):
    for mol_id, up in (("A", 2.0), ("B", 2.2), ("C", 1.8)):
        molecule(world, mol_id, {"b3lyp": (40.0, 80.0), "wb97x": (50.0, 90.0)}, {"b3lyp": (40.0, 80.0), "wb97x": (50.0 + up, 90.0 + up)})
    record = LS.run(world.request("A", "B", "C"))
    assert record["soft_mode_shift"][LS.DIFFERENCE]["mean_cm"] == pytest.approx(2.0)
    assert record["soft_mode_shift"][LS.DIFFERENCE]["differs_from_zero"] and record["rule"]["word"] == LS.MEASURE
    assert any("standard errors" in reason for reason in record["rule"]["reasons"])
    assert any(reason.startswith("skeleton: an rms shift of 2.0") for reason in record["rule"]["reasons"])


def test_noise_above_the_floor_in_a_judged_kind_says_measure_without_a_direction(world):
    molecule(world, "A", {"b3lyp": (40.0, 80.0), "wb97x": (50.0, 90.0)}, {"b3lyp": (40.0, 80.0), "wb97x": (51.0, 91.0)})
    molecule(world, "B", {"b3lyp": (40.0, 80.0), "wb97x": (50.0, 90.0)}, {"b3lyp": (40.0, 80.0), "wb97x": (49.0, 89.0)})
    record = LS.run(world.request("A", "B"))
    assert not record["soft_mode_shift"][LS.DIFFERENCE]["differs_from_zero"]
    assert record["rule"]["word"] == LS.MEASURE and record["rule"]["reasons"] == ["skeleton: an rms shift of 1.00 cm-1, above 0.5"]


def test_the_difference_counts_a_mode_soft_in_either_functional_and_pairs_in_ascending_order(world):
    # ωB97X's partner of the 80 cm-1 mode lies at 115: soft in B3LYP only, and it moves down in ωB97X
    molecule(world, "A", {"b3lyp": (80.0, 250.0), "wb97x": (115.0, 250.0)}, {"b3lyp": (81.0, 250.0), "wb97x": (114.0, 250.0)})
    molecule(world, "B", {"b3lyp": (80.0, 250.0), "wb97x": (115.0, 250.0)}, {"b3lyp": (81.0, 250.0), "wb97x": (114.5, 250.0)})
    record = LS.run(world.request("A", "B"))
    assert record["soft_mode_shift"]["wb97x"]["n_molecules"] == 0 and record["soft_mode_shift"]["wb97x"]["mean_cm"] is None
    assert record["soft_mode_shift"]["b3lyp"]["mean_cm"] == pytest.approx(1.0)
    assert record["soft_mode_shift"][LS.DIFFERENCE]["mean_cm"] == pytest.approx(-1.75)
    assert record["largest_shift_above"]["wb97x"] == {"shift_cm": 1.0, "id": "A"}
    assert record["per_molecule"]["A"]["b3lyp"] == {"lowest_as_made_cm": 80.0, "largest_shift_cm": 1.0}


def test_the_largest_shift_above_the_threshold_names_its_molecule(world):
    molecule(world, "A", {"b3lyp": (40.0, 80.0), "wb97x": (50.0, 90.0)}, {"b3lyp": (40.0, 80.0), "wb97x": (50.0, 90.0)})
    molecule(world, "B", {"b3lyp": (40.0, 80.0), "wb97x": (50.0, 90.0)}, {"b3lyp": (40.0, 80.0), "wb97x": (50.0, 90.0)},
             high_measured=(300.0, 800.6, 1500.0, 3000.0))
    record = LS.run(world.request("A", "B"))
    assert record["largest_shift_above"]["b3lyp"] == {"shift_cm": pytest.approx(0.6), "id": "B"}
    assert record["floor_per_kind"]["stretch-bend"]["rms_shift_cm"] == pytest.approx(0.6 / np.sqrt(6))


@pytest.mark.parametrize(("ids", "message"), [
    (("A",), "1 molecules, 0 named twice"),
    (("A", "A"), "2 molecules, 1 named twice"),
    (("A", "B", "N"), r"1 of 3 molecules without both measured Hessians .*\['N'\]"),
], ids=["one molecule", "a molecule twice", "a molecule not measured"])
def test_the_rule_is_read_on_the_whole_list_or_not_at_all(world, ids, message):
    for mol_id in ("A", "B"):
        molecule(world, mol_id, {"b3lyp": (40.0, 80.0), "wb97x": (50.0, 90.0)}, {"b3lyp": (41.0, 80.0), "wb97x": (50.0, 90.0)})
    molecule(world, "N", {"b3lyp": (40.0, 80.0), "wb97x": (50.0, 90.0)}, None)
    with pytest.raises(SystemExit, match=message):
        LS.run(world.request(*ids))
    assert not world.out.exists()


def test_a_measurement_made_with_another_step_is_refused(world):
    for mol_id in ("A", "B"):
        molecule(world, mol_id, {"b3lyp": (40.0, 80.0), "wb97x": (50.0, 90.0)}, {"b3lyp": (41.0, 80.0), "wb97x": (50.0, 90.0)})
    hessian(world.patch / "B", SM.MEASURED[0], (*HIGH, 41.0, 80.0), below_cm=100.0, step_bohr=0.02)
    with pytest.raises(SystemExit, match=r"with a step of 0\.02 bohr"):
        LS.run(world.request("A", "B"))


def test_no_molecule_with_a_soft_mode_gives_no_word(world):
    for mol_id in ("A", "B"):
        molecule(world, mol_id, {"b3lyp": (150.0, 180.0), "wb97x": (150.0, 190.0)}, {"b3lyp": (150.0, 180.0), "wb97x": (150.0, 190.0)})
    with pytest.raises(SystemExit, match="fewer than two molecules with a mode below the threshold"):
        LS.run(world.request("A", "B"))
    assert not world.out.exists()


@pytest.mark.parametrize(("change", "message"), [
    ({"corpus": Path("nowhere")}, "nowhere: no such folder"),
    ({"ids_file": Path("nowhere.txt")}, r"nowhere\.txt: no such file"),
    ({"patch": "bare"}, r"run_settings\.json: no such file"),
    ({"out": "taken"}, "exists: the rule is read once"),
], ids=["no corpus", "no list", "a patch folder without settings", "a record that exists"])
def test_a_request_is_checked_as_it_is_made(world, change, message):
    (world.root / "bare").mkdir()
    (world.root / "taken").write_text("{}", encoding="utf-8")
    change = {key: world.root / value if isinstance(value, str) else value for key, value in change.items()}
    with pytest.raises(SystemExit, match=message):
        world.request("A", "B", **change)


def test_the_command_line_takes_five_paths(world, monkeypatch):
    seen = []
    monkeypatch.setattr(LS, "run", seen.append)
    request = world.request("A", "B")
    assert LS.main([str(p) for p in (request.aromir_src, request.corpus, request.patch, request.ids_file, request.out)]) == 0
    assert seen == [request]
    with pytest.raises(SystemExit, match=r"low_mode_label_shift\.py <aromir src>"):
        LS.main(["one"])


def test_the_list_may_carry_the_count_of_directions_after_an_id(world):
    for mol_id in ("A", "B"):
        molecule(world, mol_id, {"b3lyp": (40.0, 80.0), "wb97x": (50.0, 90.0)}, {"b3lyp": (41.0, 80.0), "wb97x": (50.0, 90.0)})
    assert world.request("A 2", "B 1  # a remark").ids == ("A", "B")


def test_a_mode_is_filed_under_the_kind_of_the_low_level_mode_and_the_imaginary_ones_are_counted(world):
    # the lowest ωB97X mode is imaginary as made (aromir would call it 'other'); its B3LYP partner is a real skeleton mode
    for mol_id in ("A", "B"):
        molecule(world, mol_id, {"b3lyp": (40.0, 80.0), "wb97x": (-30.0, 90.0)}, {"b3lyp": (40.0, 80.0), "wb97x": (20.0, 90.0)})
    record = LS.run(world.request("A", "B"))
    assert record["floor_per_kind"]["skeleton"]["rms_shift_cm"] == pytest.approx(50.0 / np.sqrt(2))
    assert record["imaginary_as_made"] == {"b3lyp": 0, "wb97x": 2} and "kind_of_a_mode" in record and "difference" in record


def test_a_listed_molecule_without_labels_or_on_changed_code_is_refused(world, monkeypatch):
    for mol_id in ("A", "B"):
        molecule(world, mol_id, {"b3lyp": (40.0, 80.0), "wb97x": (50.0, 90.0)}, {"b3lyp": (41.0, 80.0), "wb97x": (50.0, 90.0)})
    monkeypatch.setattr(LS.sr, "load_aromir", lambda _src: SimpleNamespace(**(vars(fake_aromir()) | {"uncommitted_changes": True})))
    with pytest.raises(SystemExit, match="tracked files differ from commit abc123"):
        LS.run(world.request("A", "B"))
    (world.corpus / "B" / SM.LABELS[1]).unlink()
    with pytest.raises(SystemExit, match=r"1 of 2 molecules without their labels in .*\['B'\]"):
        LS.run(world.request("A", "B"))
    assert not world.out.exists()
