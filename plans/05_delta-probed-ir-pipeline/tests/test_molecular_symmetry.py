"""The symmetrized molecule (TASKS 388): the group it is averaged over, the conventions by which a Hessian and a polar tensor turn, the
folder it is written to, and the switch that makes the trainer, the inference path, the m08 pipeline and the input check read it."""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import numpy as np
import pytest

PLAN = Path(__file__).resolve().parents[1]
M05 = PLAN / "modules" / "05_support_predictor" / "m05"
sys.path[:0] = [str(PLAN / "probes"), str(M05), str(PLAN / "modules" / "08_industry_synthesis")]
import input_invariance as II  # noqa: E402
import molecular_symmetry as MS  # noqa: E402
import rungC_infer as RI  # noqa: E402
import rungC_train as RT  # noqa: E402
from m08 import pipeline as PIPE  # noqa: E402
from network_invariance_check import random_rotation  # noqa: E402
from rungC_config import TrainConfig, config_from_argv  # noqa: E402

BENZENE, DIPHENYL_ETHER = "A_8448043181", "A_5a75c6c39e"
V17_CHAIN = PLAN / "probes" / "runs" / "v17_retrain.json"


def stored(mol_id: str) -> Path:
    return II.ORDER_CORPUS / mol_id


def geometry(mol_id: str) -> tuple[list[str], np.ndarray]:
    g = json.loads((stored(mol_id) / "geometry.json").read_text(encoding="utf-8"))
    return list(g["symbols"]), np.asarray(g["coords_bohr"], float)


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
    before = (d / "geometry.json").read_bytes()
    MS.symmetrize_in_place(d)
    assert MS.is_symmetrized(d) and (d / MS.AS_COMPUTED / "geometry.json").read_bytes() == before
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
    assert RT.record_symmetrize({}) is False and RT.record_symmetrize({"symmetrize": True}) is True
    with pytest.raises(ValueError, match="only True"):
        RT.record_symmetrize({"symmetrize": False})


def test_the_trainer_refuses_a_corpus_of_the_other_kind(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    shutil.copytree(stored(BENZENE), tmp_path / "plain")
    MS.symmetrized_folder(stored(BENZENE), tmp_path / "sym")
    monkeypatch.setattr(RT.T2, "load", lambda *_a, **_k: {"plain": {}, "sym": {}})
    for symmetrized, kind in ((True, "not symmetrized"), (False, "symmetrized")):
        with pytest.raises(ValueError, match=f"1 of 2 folders .* are {kind}"):
            RT.load_corpus(str(tmp_path), True, log=lambda *_: None, symmetrized=symmetrized)


def test_the_pipeline_symmetrizes_only_under_networks_that_read_symmetrized_molecules(tmp_path: Path,
                                                                                     monkeypatch: pytest.MonkeyPatch) -> None:
    records = {"plain": {}, "sym": {"symmetrize": True}}
    monkeypatch.setattr(PIPE.RT, "load_hybrid_model", lambda p: (None, records[Path(p).name]))
    d = tmp_path / "run"
    shutil.copytree(stored(BENZENE), d)
    assert PIPE.symmetrized_input((Path("plain"),), d) is None and not MS.is_symmetrized(d)
    with pytest.raises(ValueError, match="two ways"):
        PIPE.symmetrized_input((Path("plain"), Path("sym")), d)
    assert PIPE.symmetrized_input((Path("sym"),), d)["maps"] == 24 and MS.is_symmetrized(d)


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
