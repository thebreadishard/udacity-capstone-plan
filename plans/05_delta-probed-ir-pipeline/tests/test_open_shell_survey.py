"""Tests of probes/open_shell_survey.py: the cation geometry lookup, the resumable record, and one real UHF survey point."""
import importlib.util
import io
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "probes"))
import open_shell_survey as oss

WATER_CATION = oss.Geometry("water+", "TEST_water", oss.VERTICAL, "test", ["O", "H", "H"],
                            [[0.0, 0.0, 0.0], [0.0, -1.43, 1.11], [0.0, 1.43, 1.11]])


def write_geometry(folder: Path, charge: int, multiplicity: int) -> None:
    folder.mkdir(parents=True)
    folder.joinpath("geometry.json").write_text(json.dumps(
        {"symbols": ["H", "H"], "coords_bohr": [[0, 0, 0], [0, 0, 1.4]], "charge": charge, "multiplicity": multiplicity}))


def test_cation_geometry_found_in_molecules_and_in_a_shard(tmp_path):
    write_geometry(tmp_path / "molecules" / "P3c_a", 1, 2)
    write_geometry(tmp_path / "shards_pool3" / "s1" / "P3c_b", 1, 2)
    assert oss.cation_geometry("P3c_a", tmp_path)[0] == ["H", "H"]
    assert oss.cation_geometry("P3c_b", tmp_path)[2].endswith("geometry.json")
    assert oss.cation_geometry("P3c_missing", tmp_path) is None


def test_cation_geometry_refuses_a_neutral_stored_under_a_cation_id(tmp_path):
    write_geometry(tmp_path / "molecules" / "P3c_a", 0, 1)
    with pytest.raises(ValueError, match="not a doublet cation"):
        oss.cation_geometry("P3c_a", tmp_path)


def test_run_resumes_and_does_the_smallest_first(tmp_path, monkeypatch):
    big = oss.Geometry("big", "B", oss.VERTICAL, "test", ["C"] * 5, [[float(i), 0.0, 0.0] for i in range(5)])
    small = oss.Geometry("small", "S", oss.VERTICAL, "test", ["C"], [[0.0, 0.0, 0.0]])
    small_own = oss.Geometry("small", "S", oss.ADIABATIC, "test", ["C"], [[0.0, 0.0, 0.0]])
    geometries = tmp_path / "geometries.json"
    geometries.write_text(json.dumps([vars(big), vars(small), vars(small_own)]))
    record = tmp_path / "record.jsonl"
    seen = []

    def fake(geometry, log):
        seen.append((geometry.source, geometry.kind))
        return oss.Outcome(geometry.name, geometry.source, geometry.kind, len(geometry.symbols), 1, 0.76, 0.01, 0.1, 0, -1.0, 0.0,
                           None, "test", 50, 0.0)

    monkeypatch.setattr(oss, "survey_one", fake)
    record.write_text(json.dumps({"source": "S", "kind": oss.ADIABATIC}) + "\n")
    assert oss.run(geometries, record) == 0
    assert seen == [("S", oss.VERTICAL), ("B", oss.VERTICAL)]
    assert len(record.read_text().splitlines()) == 3
    seen.clear()
    oss.run(geometries, record)
    assert seen == []


def test_a_broken_record_line_stops_the_resume_with_its_number(tmp_path):
    record = tmp_path / "record.jsonl"
    record.write_text(json.dumps({"source": "S", "kind": oss.VERTICAL}) + "\n" + '{"source": "B", "ki')
    with pytest.raises(SystemExit, match="line 2 is not a JSON record"):
        oss.surveyed(record)


def test_retry_takes_only_the_not_converged_and_raises_the_cycle_limit(tmp_path, monkeypatch):
    pytest.importorskip("pyscf")
    from pyscf.scf import hf

    a = oss.Geometry("a", "A", oss.VERTICAL, "test", ["C"], [[0.0, 0.0, 0.0]])
    b = oss.Geometry("b", "B", oss.VERTICAL, "test", ["C"], [[0.0, 0.0, 0.0]])
    geometries = tmp_path / "geometries.json"
    geometries.write_text(json.dumps([vars(a), vars(b)]))
    first = tmp_path / "survey.jsonl"
    first.write_text(json.dumps({"source": "A", "kind": oss.VERTICAL, "refused": "UHF not converged to 1e-11"}) + "\n"
                     + json.dumps({"source": "B", "kind": oss.VERTICAL, "refused": None}) + "\n")
    default = (hf.SCF.max_cycle, hf.SCF.level_shift)
    seen = []

    def fake(geometry, log):
        seen.append((geometry.source, hf.SCF.max_cycle, hf.SCF.level_shift))
        return oss.Outcome(geometry.name, geometry.source, geometry.kind, 1, 1, 0.76, 0.01, 0.1, 0, -1.0, 0.0, None, "test",
                           *oss.scf_settings())

    monkeypatch.setattr(oss, "survey_one", fake)
    (tmp_path / "retry").mkdir()
    retry_record = tmp_path / "retry" / "retry.jsonl"
    assert oss.retry(geometries, first, retry_record, 200, 0.3) == 0
    assert seen == [("A", 200, 0.3)]
    assert (hf.SCF.max_cycle, hf.SCF.level_shift) == default
    assert json.loads(retry_record.read_text())["max_cycle"] == 200
    with pytest.raises(SystemExit, match="folder of its own"):
        oss.retry(geometries, first, tmp_path / "other.jsonl", 200, 0.3)
    first.write_text(json.dumps({"source": "Z", "kind": oss.VERTICAL, "refused": "UHF not converged"}) + "\n")
    with pytest.raises(SystemExit, match="wrong geometries file"):
        oss.retry(geometries, first, retry_record, 200, 0.3)


@pytest.mark.skipif(importlib.util.find_spec("pyscf") is None or importlib.util.find_spec("pyscf.cc.uccsd_t_blocked") is None,
                    reason="needs pyscf master with cc/uccsd_t_blocked.py (WSL qc215)")
def test_too_few_cycles_give_the_refusal_a_retry_picks_up(tmp_path):
    # the real path: the settings reach the UHF stable_uhf builds, and its refusal starts with NOT_CONVERGED
    with oss.scf_aids(2, 0.0):
        outcome = oss.survey_one(WATER_CATION, io.StringIO())
    assert outcome.refused.startswith(oss.NOT_CONVERGED)
    assert (outcome.max_cycle, outcome.level_shift) == (2, 0.0)
    record = tmp_path / "survey.jsonl"
    record.write_text(json.dumps(vars(outcome)) + "\n")
    assert oss.not_converged(record) == {("TEST_water", oss.VERTICAL)}


def test_prepare_refuses_to_overwrite(tmp_path):
    out = tmp_path / "geometries.json"
    out.write_text("[]")
    with pytest.raises(SystemExit, match="exists"):
        oss.prepare(tmp_path / "selection.csv", tmp_path / "list.csv", out)


@pytest.mark.skipif(importlib.util.find_spec("pyscf") is None or importlib.util.find_spec("pyscf.cc.uccsd_t_blocked") is None,
                    reason="needs pyscf master with cc/uccsd_t_blocked.py (WSL qc215)")
def test_survey_one_on_the_water_cation():
    log = io.StringIO()
    outcome = oss.survey_one(WATER_CATION, log)
    assert "converged SCF energy" in log.getvalue()      # pyscf's own log is on
    assert outcome.refused is None
    assert outcome.nao == 24
    assert 0.0 <= outcome.s2_excess < 0.05          # water⁺ is a mildly contaminated doublet
    assert outcome.orbital_hessian_lowest > 0.0      # stable: the analysis found no negative eigenvalue
    assert outcome.e_uhf < -75.0
