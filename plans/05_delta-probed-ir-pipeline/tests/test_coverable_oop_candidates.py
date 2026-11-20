"""probes/coverable_oop_candidates.py: a wrong structure is refused, and a start record is written once and read by the screen."""
from __future__ import annotations

import dataclasses
import json
import sys
from pathlib import Path

import numpy as np
import pytest

PROBES = Path(__file__).resolve().parents[1] / "probes"
sys.path.insert(0, str(PROBES))
import coverable_oop_candidates as COC  # noqa: E402


def test_every_candidate_passes_its_own_check_and_all_differ() -> None:
    canonical = COC.distinct_structures()
    assert set(canonical) == {c.key for c in COC.CANDIDATES}
    assert len(COC.table_lines()) == len(COC.CANDIDATES) + 1


def test_the_rim_pattern_tells_the_two_c22h12_isomers_apart() -> None:
    wrong = dataclasses.replace(COC.by_key("anthanthrene"), smiles=COC.by_key("benzo_ghi_perylene").smiles)
    with pytest.raises(ValueError, match="the SMILES gives"):
        COC.checked(wrong)


def test_a_wrong_formula_and_an_unknown_key_are_refused() -> None:
    with pytest.raises(ValueError, match="the SMILES gives"):
        COC.checked(dataclasses.replace(COC.by_key("perylene"), formula="C20H14"))
    with pytest.raises(ValueError, match="no candidate"):
        COC.by_key("coronene_typo")


def test_an_rdkit_start_is_planar_and_complete() -> None:
    symbols, coords = COC.embedded(COC.by_key("triphenylene"))
    assert (symbols.count("C"), symbols.count("H"), coords.shape) == (18, 12, (30, 3))
    centred = coords - coords.mean(axis=0)
    assert np.abs(centred @ np.linalg.svd(centred)[2][-1]).max() <= COC.PLANAR_MAX_ANGSTROM * COC.BOHR_PER_ANGSTROM


def test_a_buckled_start_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(COC, "PLANAR_MAX_ANGSTROM", 0.0)
    with pytest.raises(RuntimeError, match="off its plane"):
        COC.embedded(COC.by_key("triphenylene"))


def test_start_writes_once_what_the_runner_and_the_screen_read(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(COC, "PLAN", tmp_path)
    record = COC.write_start(COC.by_key("triphenylene"), "screen/triphenylene")
    folder = tmp_path / "screen" / "triphenylene"
    molecule = json.loads((folder / "start" / "ref.json").read_text(encoding="utf-8"))["molecule"]
    assert record["atoms"] == len(molecule["symbols"]) == len(molecule["geometry"]) // 3 == 30
    assert (folder / "g_none").is_dir() and not list((folder / "g_none").iterdir())
    (entry,) = json.loads((folder / "sets.json").read_text(encoding="utf-8"))
    assert entry["xtb_root"] == "screen/triphenylene/field/xtb" and entry["gvpt2_dir"] == "screen/triphenylene/g_none"
    with pytest.raises(ValueError, match="never overwritten"):
        COC.write_start(COC.by_key("triphenylene"), "screen/triphenylene")


def test_a_corpus_minimum_of_another_formula_is_refused(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / "X_1").mkdir()
    (tmp_path / "X_1" / "geometry.json").write_text(json.dumps({"symbols": ["C", "H"], "coords_bohr": [[0, 0, 0], [0, 0, 2]]}), encoding="utf-8")
    monkeypatch.setattr(COC, "CORPUS", tmp_path)
    with pytest.raises(ValueError, match="stated C20H12"):
        COC.corpus_minimum(dataclasses.replace(COC.by_key("perylene"), corpus_id="X_1"))
