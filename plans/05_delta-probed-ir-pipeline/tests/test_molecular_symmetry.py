"""The symmetrized molecule (TASKS 388): the group it is averaged over, the conventions by which a Hessian and a polar tensor turn, the
folder it is written to, and the switch that makes the trainer, the inference path, the product's networks and the input check read it."""
from __future__ import annotations

import itertools
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

PLAN = Path(__file__).resolve().parents[1]
M05 = PLAN / "modules" / "05_support_predictor" / "m05"
sys.path[:0] = [str(PLAN / "probes"), str(M05)]
import input_invariance as II  # noqa: E402
import invariance_gate as G  # noqa: E402
import molecular_symmetry as MS  # noqa: E402
import rungC_infer as RI  # noqa: E402
import rungC_train as RT  # noqa: E402
import symmetrize_corpus as SC  # noqa: E402
from network_invariance_check import random_rotation  # noqa: E402
from rungC_config import TrainConfig, config_from_argv  # noqa: E402
from rungC_settings_added import setting_differences  # noqa: E402

from dpir import networks as N  # noqa: E402

BENZENE, DIPHENYL_ETHER = "A_8448043181", "A_5a75c6c39e"
V17_CHAIN = PLAN / "probes" / "runs" / "v17_retrain.json"


def stored(mol_id: str) -> Path:
    return II.ORDER_CORPUS / mol_id


def json_geometry(folder: Path) -> tuple[list[str], np.ndarray]:
    g = json.loads((folder / "geometry.json").read_text(encoding="utf-8"))
    return list(g["symbols"]), np.asarray(g["coords_bohr"], float)


def geometry(mol_id: str) -> tuple[list[str], np.ndarray]:
    return json_geometry(stored(mol_id))


def spring_hessian(x: np.ndarray, cutoff: float = 3.0) -> np.ndarray:
    """A pairwise-spring force field's Hessian: a function of the geometry alone, so symmetric exactly as the geometry is."""
    n = len(x)
    H = np.zeros((3 * n, 3 * n))
    for a in range(n):
        for b in range(a + 1, n):
            r = x[a] - x[b]
            if np.linalg.norm(r) < cutoff:
                block = -np.outer(r, r) / (r @ r)
                H[3 * a:3 * a + 3, 3 * b:3 * b + 3] = H[3 * b:3 * b + 3, 3 * a:3 * a + 3] = block
                H[3 * a:3 * a + 3, 3 * a:3 * a + 3] -= block
                H[3 * b:3 * b + 3, 3 * b:3 * b + 3] -= block
    return H


def bond_dipole_apt(symbols: list[str], x: np.ndarray) -> np.ndarray:
    """dμ/dx of μ = Σ_ab c_ab r_ab |r_ab|², c by the pair's elements: a polar tensor that turns with the molecule, not only shifts."""
    weight = {"C": 1.0, "H": -0.4}
    apt = np.zeros((3, 3 * len(x)))
    for a in range(len(x)):
        for b in range(len(x)):
            if a != b:
                r = x[a] - x[b]
                apt[:, 3 * a:3 * a + 3] += weight[symbols[a]] * weight[symbols[b]] * ((r @ r) * np.eye(3) + 2 * np.outer(r, r))
    return apt


def relative_change(new: np.ndarray, old: np.ndarray) -> float:
    return float(np.linalg.norm(new - old) / np.linalg.norm(old))


def test_benzene_is_averaged_over_its_24_maps_and_lands_exactly_symmetric() -> None:
    symbols, x = geometry(BENZENE)
    y, maps = MS.symmetrized_geometry(symbols, x)
    assert len(maps) == 24                                  # D6h: twelve permutations, each with its plane reflection
    for s, R in maps:
        c = y - y.mean(axis=0)
        assert np.abs(c @ R.T - c[s]).max() < MS.EXACT_BOHR
    assert 0 < np.abs(y - x).max() < 1e-3                   # the stored noise, not a new geometry
    np.testing.assert_allclose(y.mean(axis=0), x.mean(axis=0), atol=1e-12)


@pytest.mark.parametrize(("average", "build"), [(MS.symmetrized_hessian, lambda sym, y: spring_hessian(y)),
                                                (MS.symmetrized_polar, bond_dipole_apt)])
def test_a_quantity_of_the_symmetric_geometry_is_left_as_it_is(average, build) -> None:
    """The convention test: a Hessian or a polar tensor computed on the symmetric geometry is invariant under every map. Benzene's six-fold
    axis would catch a map applied the wrong way round (R² is no symmetry of a mirror-only molecule's test)."""
    symbols, x = geometry(BENZENE)
    y, maps = MS.symmetrized_geometry(symbols, x)
    A = build(symbols, y)
    for m in maps:
        assert relative_change(average(A, [m]), A) < 1e-12
    noisy = A + np.random.default_rng(3).normal(scale=1e-3 * np.abs(A).max(), size=A.shape)
    averaged = average(noisy, maps)
    assert relative_change(average(averaged, maps[1:2]), averaged) < 1e-12   # the average of noise is exactly invariant
    assert relative_change(averaged, A) < relative_change(noisy, A)


def test_another_writing_symmetrizes_to_the_image_of_the_same_molecule() -> None:
    symbols, x = geometry(DIPHENYL_ETHER)
    rng = np.random.default_rng(7)
    perm, M = rng.permutation(len(x)), random_rotation(rng)
    y, _maps = MS.symmetrized_geometry(symbols, x)
    y2, _maps2 = MS.symmetrized_geometry([symbols[i] for i in perm], x[perm] @ M.T)
    np.testing.assert_allclose(y2, y[perm] @ M.T, atol=1e-10)


def test_other_decimals_symmetrize_to_nearly_the_same_and_exactly_symmetric_molecule() -> None:
    symbols, x = geometry(BENZENE)
    y, _maps = MS.symmetrized_geometry(symbols, x)
    angstrom = 0.529177210903
    y4, maps4 = MS.symmetrized_geometry(symbols, np.round(x * angstrom, 4) / angstrom)
    assert np.abs(y4 - y).max() < 2e-4
    c = y4 - y4.mean(axis=0)
    assert max(float(np.abs(c @ R.T - c[s]).max()) for s, R in maps4) < MS.EXACT_BOHR


def test_a_linear_molecule_is_refused() -> None:
    with pytest.raises(ValueError, match="linear"):
        MS.symmetrized_geometry(["O", "C", "O"], np.array([[0.0, 0.0, -2.2], [0.0, 0.0, 0.0], [0.0, 0.0, 2.2]]))


def test_the_symmetry_search_is_refused_past_its_bound(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(MS, "MAX_IMAGES", 4)
    with pytest.raises(ValueError, match="image search is refused"):
        MS.symmetry_images(*geometry(BENZENE))


def test_a_symmetrized_folder_carries_what_it_averages_and_names_what_it_drops(tmp_path: Path) -> None:
    src = tmp_path / "stored"
    shutil.copytree(stored(BENZENE), src)
    (src / "worker.log").write_text("x", encoding="utf-8")
    rec = MS.symmetrized_folder(src, tmp_path / "sym")
    out = tmp_path / "sym"
    assert MS.is_symmetrized(out) and not MS.is_symmetrized(src)
    assert rec["averaged"] == {RI.LOW_HESSIAN: ["H_raw", "H_projected"]} and rec["not_carried"] == ["worker.log"]
    assert (out / "result.json").read_bytes() == (src / "result.json").read_bytes()
    with np.load(out / RI.LOW_HESSIAN) as z, np.load(src / RI.LOW_HESSIAN) as s:
        assert np.array_equal(z["freq_cm"], s["freq_cm"])          # the computation's own, as the record says
        assert 0 < relative_change(z["H_projected"], s["H_projected"]) < 1e-3
    with pytest.raises(FileExistsError):
        MS.symmetrized_folder(src, out)
    with pytest.raises(ValueError, match="symmetrized already"):
        MS.symmetrized_folder(out, tmp_path / "again")


def test_in_place_symmetrization_keeps_the_computed_files_and_runs_once(tmp_path: Path) -> None:
    d = tmp_path / "run"
    shutil.copytree(stored(BENZENE), d)
    before = {f: (d / f).read_bytes() for f in ("geometry.json", RI.LOW_HESSIAN)}
    record = MS.symmetrize_in_place(d)
    assert MS.is_symmetrized(d) and list(record["averaged"]) == [RI.LOW_HESSIAN]
    for f, stored_bytes in before.items():
        assert (d / MS.AS_COMPUTED / f).read_bytes() == stored_bytes and (d / f).read_bytes() != stored_bytes
    with np.load(d / RI.LOW_HESSIAN) as z:
        _y, maps = MS.symmetrized_geometry(*json_geometry(d))
        assert relative_change(MS.symmetrized_hessian(z["H_projected"], maps[1:2]), z["H_projected"]) < 1e-12
    assert not list(tmp_path.glob(".*"))                       # the staging folder is gone
    with pytest.raises(FileExistsError):
        MS.symmetrize_in_place(d)


def test_the_inference_path_reads_the_folder_the_model_was_trained_on(tmp_path: Path) -> None:
    src = stored(BENZENE)
    with RI.molecule_as_read(src, symmetrize=False) as d:
        assert d == src
    with RI.molecule_as_read(src, symmetrize=True) as d:
        assert d != src and MS.is_symmetrized(d)
    MS.symmetrized_folder(src, tmp_path / "sym")
    with RI.molecule_as_read(tmp_path / "sym", symmetrize=True) as d:
        assert d == tmp_path / "sym"
    with pytest.raises(ValueError, match="symmetrized"), RI.molecule_as_read(tmp_path / "sym", symmetrize=False):
        pass


def test_the_switch_on_the_command_line_the_record_and_the_target_cache() -> None:
    assert not TrainConfig(molecules="m", out_prefix="o").symmetrize
    cfg = config_from_argv(["m", "o", "--head", "hybrid", "--aux", "both", "--symmetrize"])
    assert cfg.symmetrize and RT.cache_pattern(cfg).endswith("-symmetrized")
    assert not RT.cache_pattern(config_from_argv(["m", "o", "--head", "hybrid", "--aux", "both"])).endswith("-symmetrized")
    assert RT.record_symmetrize({}) is False and RT.record_symmetrize(RT.symmetrize_record(True)) is True
    with pytest.raises(ValueError, match="only True"):
        RT.record_symmetrize({"symmetrize": False})


def test_the_trainer_refuses_a_corpus_of_the_other_kind_before_it_loads_it(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    shutil.copytree(stored(BENZENE), tmp_path / "plain")
    MS.symmetrized_folder(stored(BENZENE), tmp_path / "sym")
    (tmp_path / "unreadable").mkdir()                       # no geometry.json: skipped, as the loader skips it

    def loaded(*_a: object, **_k: object) -> dict:
        raise AssertionError("the corpus was loaded before its kind was checked")

    monkeypatch.setattr(RT.T2, "load", loaded)
    for symmetrized, kind in ((True, "not symmetrized"), (False, "symmetrized")):
        with pytest.raises(ValueError, match=f"1 of 2 folders .* are {kind}"):
            RT.load_corpus(str(tmp_path), True, log=lambda *_: None, symmetrized=symmetrized)


def test_the_input_check_presents_other_decimals_to_a_symmetrizing_recipe_and_it_passes() -> None:
    cfg = II.chain_recipes(V17_CHAIN)[0].model_copy(update={"symmetrize": True})
    record = II.check_recipe(cfg, II.order_corpus([BENZENE]))
    rows = record["molecules"][0]["presentations"]
    assert record["passed"], II.failures(record)
    assert sum(r["kind"] == "decimals" for r in rows) == len(II.DECIMALS_ANGSTROM) + II.NOISE_DRAWS


def test_other_decimals_would_fail_the_recipe_that_does_not_symmetrize() -> None:
    """The decimals rows' power: v1.7's recipe as it is builds another primitive set for benzene written at other decimals."""
    cfg = II.chain_recipes(V17_CHAIN)[0]
    head = II.head_of(cfg)
    src = stored(BENZENE)
    ref = II.G.head_inputs(src, cfg, head)
    images = II.G.symmetry_images(*geometry(BENZENE))
    rows = [II.written_row(src, cfg, head, ref, images, x) for x in II.other_writings(src, np.random.default_rng(0))]
    assert any(r["verdict"] == "differs" and "primitives_unmatched" in r["failing"] for r in rows)


def test_the_gate_script_starts_on_its_own() -> None:
    """Run as a script nothing has put module 05 on the path before the gate's own imports (the tests' imports hide that)."""
    done = subprocess.run([sys.executable, str(PLAN / "probes" / "invariance_gate.py"), "--help"], capture_output=True, text=True, check=False)
    assert done.returncode == 0, done.stderr[-400:]


def test_a_checkpoint_from_before_the_switch_has_the_settings_of_one_trained_without_it() -> None:
    new = TrainConfig(molecules="m", out_prefix="o").model_dump()
    old = {k: v for k, v in new.items() if k != "symmetrize"}
    assert setting_differences(old, new)[0] == {}
    assert setting_differences(old, new | {"symmetrize": True})[0] == {"symmetrize": (False, True)}


def corpus_of(tmp_path: Path) -> tuple[Path, Path]:
    src = tmp_path / "molecules"
    shutil.copytree(stored(BENZENE), src / BENZENE)
    (src / "no_geometry").mkdir()
    return src, tmp_path / "molecules_symmetrized"


def test_the_corpus_tool_writes_resumes_and_skips_a_folder_without_geometry(tmp_path: Path) -> None:
    src, dst = corpus_of(tmp_path)
    dst.mkdir()
    (dst / f".{BENZENE}.abcd1234").mkdir()                            # a killed run's staging folder
    assert SC.main([str(src), str(dst)]) == 0
    record = json.loads(SC.record_path(dst).read_text(encoding="utf-8"))
    assert (record["written"], record["skipped_no_geometry"], record["refused"], record["staging_folders_removed"]) == (1, ["no_geometry"], {}, 1)
    assert MS.is_symmetrized(dst / BENZENE) and not (dst / f".{BENZENE}.abcd1234").exists()
    assert SC.main([str(src), str(dst)]) == 0
    assert json.loads(SC.record_path(dst).read_text(encoding="utf-8"))["kept_from_before"] == 1


def test_the_corpus_tool_refuses_a_stale_copy(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    src, dst = corpus_of(tmp_path)
    assert SC.main([str(src), str(dst)]) == 0
    shutil.copy2(src / BENZENE / RI.LOW_HESSIAN, src / BENZENE / "hessian_wb97x_analytic.npz")   # the source gains a label
    with pytest.raises(ValueError, match="its source has gained"):
        SC.main([str(src), str(dst)])
    (src / BENZENE / "hessian_wb97x_analytic.npz").unlink()
    monkeypatch.setattr(MS, "SYMMETRIZE_TOL_BOHR", 1e-3)
    with pytest.raises(ValueError, match="today's tolerance"):
        SC.main([str(src), str(dst)])


def test_the_corpus_tool_fails_on_a_molecule_it_cannot_symmetrize_and_must_sit_beside_its_source(tmp_path: Path) -> None:
    src, dst = corpus_of(tmp_path)
    g = json.loads((src / BENZENE / "geometry.json").read_text(encoding="utf-8"))
    g["masses_amu"][-1] = 2.014                                 # one deuterium among benzene's hydrogens
    (src / BENZENE / "geometry.json").write_text(json.dumps(g), encoding="utf-8")
    assert SC.main([str(src), str(dst)]) == 1
    record = json.loads(SC.record_path(dst).read_text(encoding="utf-8"))
    assert "different mass" in record["refused"][BENZENE] and not (dst / BENZENE).exists()
    with pytest.raises(SystemExit):
        SC.main([str(src), str(tmp_path / "elsewhere" / "out")])


def test_the_training_record_and_the_checkpoint_name_the_switch_one_way() -> None:
    assert RT.symmetrize_record(False) == {} and RT.symmetrize_record(True)["symmetrize"] is True
    assert RT.record_symmetrize(RT.symmetrize_record(True)) and not RT.record_symmetrize(RT.symmetrize_record(False))
    plain, symmetric = {"lr": 1.0}, {"lr": 1.0} | RT.symmetrize_record(True)
    assert setting_differences(plain, symmetric)[0] == {"symmetrize": (False, True), "symmetrize_tol_bohr": (None, MS.SYMMETRIZE_TOL_BOHR)}


def test_a_geometry_file_that_is_no_object_is_not_symmetrized(tmp_path: Path) -> None:
    for text in ("null", "3", "true", '"symmetrized"', "[]"):
        (tmp_path / "geometry.json").write_text(text, encoding="utf-8")
        assert not MS.is_symmetrized(tmp_path)


def test_the_mark_is_the_last_file_the_in_place_step_replaces(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    d = tmp_path / "run"
    shutil.copytree(stored(BENZENE), d)
    replaced, replace = [], os.replace

    def recording(src: str | Path, dst: str | Path) -> None:
        replaced.append(Path(dst).name)
        replace(src, dst)

    monkeypatch.setattr(MS.os, "replace", recording)
    MS.symmetrize_in_place(d)
    assert replaced[-1] == "geometry.json" and RI.LOW_HESSIAN in replaced[:-1]


def test_a_killed_in_place_steps_staging_folder_does_not_stand_in_the_way(tmp_path: Path) -> None:
    d = tmp_path / "run"
    shutil.copytree(stored(BENZENE), d)
    (tmp_path / ".run.symmetrized.abcd1234").mkdir()           # what a killed step leaves beside the folder
    assert MS.symmetrize_in_place(d)["maps"] == 24
    assert [p.name for p in tmp_path.glob(".*")] == [".run.symmetrized.abcd1234"]


def test_the_corpus_tool_refuses_its_source_as_output_and_leaves_foreign_dot_folders(tmp_path: Path) -> None:
    src, dst = corpus_of(tmp_path)
    (src / ".keep").mkdir()
    with pytest.raises(SystemExit):
        SC.main([str(src), str(src)])
    assert (src / ".keep").is_dir()
    dst.mkdir()
    (dst / ".notes").mkdir()                                   # not a staging folder of a source molecule
    (dst / f".{BENZENE}.abcd1234").mkdir()
    assert SC.main([str(src), str(dst)]) == 0
    assert (dst / ".notes").is_dir() and not (dst / f".{BENZENE}.abcd1234").exists()


def test_no_networks_named_is_said_so() -> None:
    with pytest.raises(ValueError, match="no networks named"):
        N.reads_symmetrized(())


def test_the_symmetrization_has_its_own_tolerance_and_the_image_search_keeps_the_gates() -> None:
    """3e-3 bohr averages what the stored precision explains; a near-symmetry between 3e-3 and 1e-2 is still a candidate image for the
    gate, but the molecule is not averaged over it."""
    assert (MS.SYMMETRIZE_TOL_BOHR, MS.IMAGE_TOL_BOHR) == (3e-3, 1e-2)
    symbols, x = ["O", "H", "H"], np.array([[0.0, 0.0, 0.0], [1.8, 0.0, 0.0], [-0.45, 1.745, 0.0]])
    x[2] *= 1 + 0.006 / np.linalg.norm(x[2])                   # one O-H bond 6e-3 bohr longer than the other
    assert len(MS.distance_symmetries(symbols, x)) == 2 and len(MS.distance_symmetries(symbols, x, MS.SYMMETRIZE_TOL_BOHR)) == 1
    y, maps = MS.symmetrized_geometry(symbols, x)
    assert len(maps) == 2 and np.abs(y - x).max() < 1e-12      # the identity and the plane's reflection: the bonds stay unequal
    assert len(MS.symmetrized_geometry(symbols, x, MS.IMAGE_TOL_BOHR)[1]) == 4


def test_the_computed_files_are_set_aside_whole_or_not_at_all(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    d = tmp_path / "run"
    shutil.copytree(stored(BENZENE), d)
    before = (d / RI.LOW_HESSIAN).read_bytes()
    copy2, aside = shutil.copy2, []

    def stopping(src: str | Path, dst: str | Path) -> None:
        if Path(dst).parent.name == MS.AS_COMPUTED:
            aside.append(dst)
            if len(aside) == 2:
                raise OSError("stopped while setting the computed files aside")
        copy2(src, dst)

    monkeypatch.setattr(MS.shutil, "copy2", stopping)
    with pytest.raises(OSError, match="stopped while"):
        MS.symmetrize_in_place(d)
    assert not (d / MS.AS_COMPUTED).exists() and not MS.is_symmetrized(d) and (d / RI.LOW_HESSIAN).read_bytes() == before
    assert not list(tmp_path.glob(".*"))
    monkeypatch.setattr(MS.shutil, "copy2", copy2)
    MS.symmetrize_in_place(d)
    assert (d / MS.AS_COMPUTED / RI.LOW_HESSIAN).read_bytes() == before
    with pytest.raises(FileExistsError, match=r"symmetrized before, or a symmetrization stopped.*copy its files back"):
        MS.symmetrize_in_place(d)


def test_only_a_staging_folder_of_a_source_molecule_is_a_leftover(tmp_path: Path) -> None:
    src, dst = corpus_of(tmp_path)
    shutil.copytree(src / BENZENE, src / ".hidden")            # a molecule folder whose own name starts with a dot
    assert SC.main([str(src), str(dst)]) == 0
    for name in (f".{BENZENE}.notes", ".other.abcd1234", f".{BENZENE}.abcd1234", "..hidden.abcd1234"):
        (dst / name).mkdir()
    assert SC.main([str(src), str(dst)]) == 0
    assert sorted(p.name for p in dst.iterdir()) == sorted([".hidden", BENZENE, f".{BENZENE}.notes", ".other.abcd1234"])
    assert json.loads(SC.record_path(dst).read_text(encoding="utf-8"))["kept_from_before"] == 2


def at_another_tolerance(folder: Path) -> None:
    g = json.loads((folder / "geometry.json").read_text(encoding="utf-8"))
    g[MS.MARK]["tol_bohr"] = 1e-2
    (folder / "geometry.json").write_text(json.dumps(g), encoding="utf-8")


def test_a_folder_symmetrized_at_another_tolerance_is_refused_by_the_trainer_and_the_reader(tmp_path: Path) -> None:
    rec = MS.symmetrized_folder(stored(BENZENE), tmp_path / "sym")
    assert rec["tol_bohr"] == MS.SYMMETRIZE_TOL_BOHR and MS.tolerance_fault(tmp_path / "sym") is None
    assert MS.tolerance_fault(stored(BENZENE)) is None         # a folder as computed has no tolerance to be wrong
    RT.check_corpus_kind(tmp_path, True)
    with RI.molecule_as_read(tmp_path / "sym", True) as folder:
        assert folder == tmp_path / "sym"
    at_another_tolerance(tmp_path / "sym")
    with pytest.raises(ValueError, match=r"1 of 1 folders .* another tolerance \(first sym: made at 0.01 bohr"):
        RT.check_corpus_kind(tmp_path, True)
    with pytest.raises(ValueError, match="sym was symmetrized at another tolerance"), RI.molecule_as_read(tmp_path / "sym", True):
        pass


def test_the_tolerance_used_is_the_tolerance_recorded(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """2-methylnaphthalene's mirror needs a tolerance just over 1.5e-3 bohr, the widest of the gate's molecules: found at 3e-3, lost
    at 1e-3."""
    src = stored("A_69789470db")
    assert [len(MS.symmetrized_geometry(*json_geometry(src), tol)[1]) for tol in (1.5e-3, 2e-3)] == [1, 2]
    assert MS.symmetrized_folder(src, tmp_path / "wide")["maps"] == 2
    monkeypatch.setattr(MS, "SYMMETRIZE_TOL_BOHR", 1e-3)
    narrow = MS.symmetrized_folder(src, tmp_path / "narrow")
    assert (narrow["maps"], narrow["tol_bohr"]) == (1, 1e-3)


def test_the_gate_names_the_tolerance_its_images_came_from() -> None:
    assert (G.image_tolerance(False), G.image_tolerance(True)) == (MS.IMAGE_TOL_BOHR, MS.SYMMETRIZE_TOL_BOHR)
    symbols, x = ["O", "H", "H"], np.array([[0.0, 0.0, 0.0], [1.8, 0.0, 0.0], [-0.45, 1.745, 0.0]])
    x[2] *= 1 + 0.006 / np.linalg.norm(x[2])                   # a near-symmetry between the two tolerances
    assert len(G.judging_images(symbols, x, False)) == 1       # the gate's candidate for a recipe that reads molecules as stored
    assert len(G.judging_images(symbols, x, True)) == 1        # a symmetrized one: only the plane's reflection, the bonds not exchanged
    assert not np.array_equal(G.judging_images(symbols, x, False)[0][0], np.arange(3))
    assert np.array_equal(G.judging_images(symbols, x, True)[0][0], np.arange(3))


def test_the_training_record_holds_the_switch_only_when_it_is_on() -> None:
    corpus = RT.Corpus(mols={}, pool=[], tests={"a": [], "b": []}, cores=[], sizes=[], seeds=[], n_atoms={})
    plain = RT.new_record(TrainConfig(molecules="m", out_prefix="o"), corpus, {})
    symmetric = RT.new_record(TrainConfig(molecules="m", out_prefix="o", symmetrize=True), corpus, {})
    assert "symmetrize" not in plain and symmetric["symmetrize"] is True
    assert symmetric["symmetrize_tol_bohr"] == MS.SYMMETRIZE_TOL_BOHR
    assert [k for k in symmetric if not k.startswith("symmetrize")] == list(plain)


def test_a_model_trained_at_another_tolerance_is_refused_when_it_is_loaded(monkeypatch: pytest.MonkeyPatch) -> None:
    record = RT.symmetrize_record(True)
    assert record == {"symmetrize": True, "symmetrize_tol_bohr": MS.SYMMETRIZE_TOL_BOHR} and RT.record_symmetrize(record)
    monkeypatch.setattr(MS, "SYMMETRIZE_TOL_BOHR", 1e-3)
    with pytest.raises(ValueError, match=r"trained on molecules symmetrized at 0.003 bohr, today's tolerance is 0.001"):
        RT.record_symmetrize(record)
    with pytest.raises(ValueError, match="trained on molecules symmetrized at None bohr"):
        RT.record_symmetrize({"symmetrize": True})
    assert not RT.record_symmetrize({})


@pytest.mark.parametrize("held", ["geometry.json", RI.LOW_HESSIAN])     # the last file replaced, and the first
def test_a_replace_that_fails_puts_the_computed_files_back(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, held: str) -> None:
    """A reader holds one file open, so nothing can be moved or written onto it: the files already replaced go back by rename."""
    d = tmp_path / "run"
    shutil.copytree(stored(BENZENE), d)
    before = {p.name: p.read_bytes() for p in d.iterdir()}
    replace, copy2 = os.replace, shutil.copy2

    def no_move_onto_held(src: str | Path, dst: str | Path) -> None:
        if Path(dst) == d / held:
            raise PermissionError("a reader holds the file open")
        replace(src, dst)

    def no_write_onto_held(src: str | Path, dst: str | Path) -> None:
        if Path(dst) == d / held:
            raise PermissionError("a reader holds the file open")
        copy2(src, dst)

    monkeypatch.setattr(MS.os, "replace", no_move_onto_held)
    monkeypatch.setattr(MS.shutil, "copy2", no_write_onto_held)
    with pytest.raises(PermissionError, match="a reader holds the file open"):
        MS.symmetrize_in_place(d)
    assert {p.name: p.read_bytes() for p in d.iterdir()} == before and not list(tmp_path.glob(".*"))
    monkeypatch.setattr(MS.os, "replace", replace)
    assert MS.symmetrize_in_place(d)["maps"] == 24


def three_hessians(tmp_path: Path) -> tuple[Path, dict[str, bytes]]:
    """Benzene with its Hessian under three names, so a replacement has a first, a middle and a last file before the geometry."""
    d = tmp_path / "run"
    shutil.copytree(stored(BENZENE), d)
    for name in sorted(set(MS.HESSIAN_FILES) - {RI.LOW_HESSIAN})[:2]:
        shutil.copy2(d / RI.LOW_HESSIAN, d / name)
    return d, {p.name: p.read_bytes() for p in d.iterdir()}


@pytest.mark.skipif(sys.platform != "win32", reason="only Windows refuses a rename onto a file another handle holds open")
@pytest.mark.parametrize("position", [0, 1, 2, 3])
def test_a_file_held_by_a_real_handle_leaves_the_folder_as_computed(tmp_path: Path, position: int) -> None:
    d, before = three_hessians(tmp_path)
    held = [*sorted(n for n in before if n in MS.HESSIAN_FILES), "geometry.json"][position]
    with open(d / held, "rb"), pytest.raises(PermissionError):
        MS.symmetrize_in_place(d)
    assert {p.name: p.read_bytes() for p in d.iterdir()} == before and not list(tmp_path.glob(".*"))
    assert MS.symmetrize_in_place(d)["maps"] == 24


@pytest.mark.parametrize("position", [0, 2])
def test_an_interrupt_right_after_a_rename_is_undone_too(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, position: int) -> None:
    """The rename has happened and nothing has noted it: the way back finds the replaced file by its content."""
    d, before = three_hessians(tmp_path)
    interrupt_after(monkeypatch, d, sorted(n for n in before if n in MS.HESSIAN_FILES)[position])
    with pytest.raises(KeyboardInterrupt):
        MS.symmetrize_in_place(d)
    assert {p.name: p.read_bytes() for p in d.iterdir()} == before and not list(tmp_path.glob(".*"))


def interrupt_after(monkeypatch: pytest.MonkeyPatch, d: Path, hit: str) -> None:
    """`os.replace` of the averaged `hit` into `d` happens, then a KeyboardInterrupt arrives."""
    replace = os.replace

    def interrupted_after(src: str | Path, dst: str | Path) -> None:
        replace(src, dst)
        if Path(dst) == d / hit and Path(src).parent.name == "copy":
            raise KeyboardInterrupt

    monkeypatch.setattr(MS.os, "replace", interrupted_after)


@pytest.mark.parametrize("readable", [True, False])
def test_an_interrupt_after_the_last_rename_leaves_the_folder_symmetrized(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                                                          readable: bool) -> None:
    """The mark is in, so every file is the averaged one: nothing goes back, and the computed files stay set aside — also when
    another process holds the new geometry without sharing, so that it cannot be read at that moment."""
    d, before = three_hessians(tmp_path)
    interrupt_after(monkeypatch, d, "geometry.json")
    has_mark = MS._has_mark

    def held_once_replaced(folder: Path) -> bool:
        if (d / MS.AS_COMPUTED).exists():
            raise PermissionError("held without sharing")
        return has_mark(folder)

    if not readable:
        monkeypatch.setattr(MS, "_has_mark", held_once_replaced)
    with pytest.raises(KeyboardInterrupt):
        MS.symmetrize_in_place(d)
    monkeypatch.setattr(MS, "_has_mark", has_mark)
    assert MS.is_symmetrized(d) and MS.tolerance_fault(d) is None and not list(tmp_path.glob(".*"))
    replaced = [*sorted(n for n in before if n in MS.HESSIAN_FILES), "geometry.json"]
    assert {p.name: p.read_bytes() for p in (d / MS.AS_COMPUTED).iterdir()} == {n: before[n] for n in replaced}
    assert all((d / n).read_bytes() != before[n] for n in replaced)


def test_a_second_interrupt_on_the_way_back_leaves_a_folder_every_reader_refuses(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Two Hessians replaced, the way back stopped after its first: computed and averaged files mixed, unmarked, set aside."""
    d, before = three_hessians(tmp_path)
    hessians = sorted(n for n in before if n in MS.HESSIAN_FILES)
    replace = os.replace

    def interrupted_twice(src: str | Path, dst: str | Path) -> None:
        replace(src, dst)
        if Path(dst) == d / hessians[1] or Path(src).parent.name == MS.AS_COMPUTED:
            raise KeyboardInterrupt

    monkeypatch.setattr(MS.os, "replace", interrupted_twice)
    with pytest.raises(KeyboardInterrupt):
        MS.symmetrize_in_place(d)
    monkeypatch.setattr(MS.os, "replace", replace)
    now = {p.name: p.read_bytes() for p in d.iterdir() if p.is_file()}
    assert [n for n in before if now[n] != before[n]] == [hessians[1]]
    with pytest.raises(MS.HalfSymmetrized):
        MS.is_symmetrized(d)
    for symmetrized in (False, True):
        with pytest.raises(MS.HalfSymmetrized, match="stopped half-way"):
            RT.check_corpus_kind(tmp_path, symmetrized)
    with pytest.raises(MS.HalfSymmetrized):
        MS.symmetrized_folder(d, tmp_path / "copy")


@pytest.mark.parametrize("fault", [PermissionError, KeyboardInterrupt])
def test_set_aside_files_that_cannot_be_removed_are_named(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                                           fault: type[BaseException]) -> None:
    """Every file is back and the set-aside folder is held: an error says so, an interrupt stays an interrupt and carries the note."""
    d, before = three_hessians(tmp_path)
    replace, rmtree = os.replace, shutil.rmtree

    def stopped_at_the_geometry(src: str | Path, dst: str | Path) -> None:
        if Path(dst) == d / "geometry.json":
            raise fault("stopped")
        replace(src, dst)

    def held(path: str | Path, **kw: bool) -> None:
        if Path(path) == d / MS.AS_COMPUTED:
            raise PermissionError("a reader holds a file in it")
        rmtree(path, **kw)

    monkeypatch.setattr(MS.os, "replace", stopped_at_the_geometry)
    monkeypatch.setattr(MS.shutil, "rmtree", held)
    expected = RuntimeError if fault is PermissionError else KeyboardInterrupt
    with pytest.raises(expected) as caught:
        MS.symmetrize_in_place(d)
    said = str(caught.value) if fault is PermissionError else "".join(caught.value.__notes__)
    assert f"['{MS.AS_COMPUTED}'] could not be put back or removed" in said
    assert {p.name: p.read_bytes() for p in d.iterdir() if p.is_file()} == before
    with pytest.raises(MS.HalfSymmetrized):
        MS.is_symmetrized(d)


def test_a_way_back_that_fails_says_so_and_the_folder_is_refused_until_repaired(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The geometry cannot be replaced and one replaced Hessian cannot be moved back: the other files do go back, the computed
    files stay set aside, the error names both faults, and no reader takes the folder for a computed or a symmetrized one."""
    d, before = three_hessians(tmp_path)
    stuck = sorted(n for n in before if n in MS.HESSIAN_FILES)[0]
    replace = os.replace

    def held(src: str | Path, dst: str | Path) -> None:
        back = Path(src).parent.name == MS.AS_COMPUTED
        if Path(dst) == d / "geometry.json" or (back and Path(dst) == d / stuck):
            raise PermissionError("a reader holds the file open")
        replace(src, dst)

    monkeypatch.setattr(MS.os, "replace", held)
    with pytest.raises(RuntimeError, match=rf"stopped \(PermissionError.*\['{stuck}'\] could not be put back or removed") as caught:
        MS.symmetrize_in_place(d)
    assert isinstance(caught.value.__cause__, PermissionError)
    now = {p.name: p.read_bytes() for p in d.iterdir() if p.is_file()}
    assert [n for n in before if now[n] != before[n]] == [stuck] and not list(tmp_path.glob(".*"))
    assert {p.name: p.read_bytes() for p in (d / MS.AS_COMPUTED).iterdir()}[stuck] == before[stuck]
    monkeypatch.setattr(MS.os, "replace", replace)
    with pytest.raises(ValueError, match="stopped half-way"):
        MS.is_symmetrized(d)
    for symmetrize in (False, True):
        with pytest.raises(ValueError, match="stopped half-way"), RI.molecule_as_read(d, symmetrize):
            pass
    with pytest.raises(FileExistsError, match="copy its files back"):
        MS.symmetrize_in_place(d)


def test_a_closed_set_of_permutations_is_its_own_group() -> None:
    perms = [np.arange(3), np.array([1, 2, 0]), np.array([2, 0, 1])]
    assert [p.tolist() for p in MS.generated_group(perms)] == [p.tolist() for p in perms]


def test_a_set_that_misses_a_composition_is_completed_to_its_group() -> None:
    assert sorted(p.tolist() for p in MS.generated_group([np.arange(3), np.array([1, 2, 0])])) == [[0, 1, 2], [1, 2, 0], [2, 0, 1]]
    assert len(MS.generated_group([np.arange(3), np.array([1, 0, 2]), np.array([0, 2, 1])])) == 6


def test_a_group_past_the_image_limit_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(MS, "MAX_IMAGES", 2)
    with pytest.raises(ValueError, match="more than 2 permutations"):
        MS.generated_group([np.arange(3), np.array([1, 2, 0])])


def test_an_open_set_of_symmetries_is_averaged_over_its_whole_group(monkeypatch: pytest.MonkeyPatch) -> None:
    symbols, x = geometry(BENZENE)
    y = x - x.mean(axis=0)
    found = MS.distance_symmetries(symbols, y, MS.SYMMETRIZE_TOL_BOHR)
    generators = next([found[0], a, b] for a, b in itertools.combinations(found[1:], 2)
                      if len(MS.generated_group([found[0], a, b])) == len(found))
    monkeypatch.setattr(MS, "distance_symmetries", lambda *_args: generators)
    _averaged, maps = MS.symmetrized_geometry(symbols, x)
    assert len(maps) == 2 * len(found) == 24
    noise = np.random.default_rng(426).normal(size=(3 * len(x), 3 * len(x)))
    once = MS.symmetrized_hessian(noise + noise.T, maps)
    np.testing.assert_allclose(MS.symmetrized_hessian(once, maps), once, atol=1e-12 * np.abs(once).max())


def test_more_permutations_than_the_image_limit_are_refused_at_once(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(MS, "MAX_IMAGES", 2)
    with pytest.raises(ValueError, match="3 symmetries given"):
        MS.generated_group([np.arange(3), np.array([1, 2, 0]), np.array([2, 0, 1])])


def test_permutations_of_another_integer_type_are_one_group() -> None:
    assert len(MS.generated_group([np.arange(3), np.array([1, 2, 0], dtype=np.int32)])) == 3
