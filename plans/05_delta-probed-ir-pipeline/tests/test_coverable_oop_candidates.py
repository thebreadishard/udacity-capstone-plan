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


def _corpus(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, rows: list[tuple[str, str, str]]) -> None:
    manifest = tmp_path / "manifest.csv"
    manifest.write_text("id,smiles,status\n" + "".join(f"{i},{s},{st}\n" for i, s, st in rows), encoding="utf-8")
    monkeypatch.setattr(COC, "MANIFEST", manifest)
    monkeypatch.setattr(COC, "CORPUS", tmp_path)


def test_a_corpus_minimum_of_another_formula_is_refused(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _corpus(tmp_path, monkeypatch, [("X_1", COC.by_key("perylene").smiles, "done")])
    (tmp_path / "X_1").mkdir()
    (tmp_path / "X_1" / "geometry.json").write_text(json.dumps({"symbols": ["C", "H"], "coords_bohr": [[0, 0, 0], [0, 0, 2]]}), encoding="utf-8")
    with pytest.raises(ValueError, match="stated C20H12"):
        COC.corpus_minimum(dataclasses.replace(COC.by_key("perylene"), corpus_id="X_1"))


def test_a_corpus_row_of_another_molecule_or_not_done_is_refused(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Review of 17 Dec, finding 7: the two C22H12 isomers share a formula, so the manifest's SMILES decides."""
    _corpus(tmp_path, monkeypatch, [("X_1", COC.by_key("benzo_ghi_perylene").smiles, "done"),
                                    ("X_2", COC.by_key("anthanthrene").smiles, "pending")])
    anthanthrene = COC.by_key("anthanthrene")
    with pytest.raises(ValueError, match="another molecule"):
        COC.corpus_minimum(dataclasses.replace(anthanthrene, corpus_id="X_1"))
    with pytest.raises(ValueError, match="not a done row"):
        COC.corpus_minimum(dataclasses.replace(anthanthrene, corpus_id="X_2"))
    with pytest.raises(ValueError, match="not a done row"):
        COC.corpus_minimum(dataclasses.replace(anthanthrene, corpus_id="X_3"))


def test_a_corpus_minimum_with_another_element_is_refused(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _corpus(tmp_path, monkeypatch, [("X_1", COC.by_key("perylene").smiles, "done")])
    (tmp_path / "X_1").mkdir()
    symbols = ["C"] * 20 + ["H"] * 12 + ["N"]
    (tmp_path / "X_1" / "geometry.json").write_text(json.dumps({"symbols": symbols, "coords_bohr": [[0, 0, i] for i in range(33)]}),
                                                encoding="utf-8")
    with pytest.raises(ValueError, match="in 33 atoms"):
        COC.corpus_minimum(dataclasses.replace(COC.by_key("perylene"), corpus_id="X_1"))


def test_a_start_from_the_corpus_is_its_stored_minimum(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    perylene = COC.by_key("perylene")
    _corpus(tmp_path, monkeypatch, [(perylene.corpus_id, perylene.smiles, "done")])
    (tmp_path / perylene.corpus_id).mkdir()
    coords = [[0.0, 0.0, float(i)] for i in range(32)]
    (tmp_path / perylene.corpus_id / "geometry.json").write_text(
        json.dumps({"symbols": ["c"] * 20 + ["h"] * 12, "coords_bohr": coords}), encoding="utf-8")
    monkeypatch.setattr(COC, "PLAN", tmp_path)
    record = COC.write_start(perylene, "screen/perylene")
    molecule = json.loads((tmp_path / "screen" / "perylene" / "start" / "ref.json").read_text(encoding="utf-8"))["molecule"]
    assert record["source"].startswith("the corpus B3LYP minimum of P3_018f8ce9da") and molecule["geometry"] == [x for xyz in coords for x in xyz]
    assert molecule["symbols"][:2] == ["C", "C"]


def test_every_candidate_the_corpus_holds_done_starts_from_it() -> None:
    """Review of 17 Dec, finding 2: a candidate whose molecule is a done row of the manifest names that row."""
    done = {}
    for row in COC.manifest_rows().values():
        mol = COC.Chem.MolFromSmiles(row["smiles"]) if row["status"] == COC.DONE else None
        if mol is not None:
            done.setdefault(COC.Chem.MolToSmiles(mol), set()).add(row["id"])
    for key, smiles in COC.distinct_structures().items():
        c = COC.by_key(key)
        assert (c.corpus_id in done[smiles]) if smiles in done else c.corpus_id is None, key


def _rings(c: COC.Candidate) -> COC.Candidate:
    return dataclasses.replace(c, rings=c.rings + 1)


@pytest.mark.parametrize(("candidate", "match"), [
    (lambda: _rings(COC.by_key("perylene")), "the SMILES gives"),
    (lambda: COC.Candidate("ring", "cyclohexane", "C1CCCCC1", "C6H12", 1, (0, 0, 0, 0), None, ""), "not every carbon is aromatic"),
    (lambda: COC.Candidate("chain", "octatetraene", "C=CC=CC=CC=C", "C8H10", 0, (0, 0, 0, 0), None, ""), "a run of 6")])
def test_a_structure_that_is_not_its_statement_is_refused(candidate, match: str) -> None:
    with pytest.raises(ValueError, match=match):
        COC.checked(candidate())


def test_two_candidates_of_one_molecule_are_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    perylene = COC.by_key("perylene")
    monkeypatch.setattr(COC, "CANDIDATES", (perylene, dataclasses.replace(perylene, key="perylene_again")))
    with pytest.raises(ValueError, match="two candidates are one molecule"):
        COC.distinct_structures()
