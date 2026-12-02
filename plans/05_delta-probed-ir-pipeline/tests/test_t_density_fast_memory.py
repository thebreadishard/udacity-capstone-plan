"""TASKS 346: t_density_fast keeps no whole o·v³ array beyond the C pass, and the gradients it gives are unchanged.

The pin (tests/data/t_density_fast_gradient_pin.json, made by tests/data/make_t_density_fast_pin.py from the code before the change)
holds the frozen-core CCSD(T)/cc-pVDZ gradients of water and formaldehyde through the installed fast density and lambda. WSL with
the qc05 environment and the built library; skipped elsewhere."""
import json
import os
import sys

import numpy as np
import pytest

PLAN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PLAN, "probes", "t_density_kernel"))
sys.path.insert(0, os.path.join(PLAN, "tests", "data"))
import t_density_fast as F  # noqa: E402

pyscf = pytest.importorskip("pyscf")
pytestmark = pytest.mark.skipif(not F.available(), reason="ccsd_t_rdm_kernel.so not built (bash probes/t_density_kernel/build.sh)")
PIN = os.path.join(PLAN, "tests", "data", "t_density_fast_gradient_pin.json")


@pytest.mark.parametrize("name", ["water", "formaldehyde"])
def test_gradient_equals_the_pin_from_before_the_change(name):
    import make_t_density_fast_pin as pin_maker
    with open(PIN, encoding="utf-8") as handle:
        pinned = np.array(json.load(handle)["gradients"][name])
    assert np.max(np.abs(np.array(pin_maker.gradient(pin_maker.MOLECULES[name])) - pinned)) < 1e-10


def _water_ccsd():
    from pyscf import cc, gto, scf
    mol = gto.M(atom="O 0 0 0.1173; H 0 0.7572 -0.4692; H 0 -0.7572 -0.4692", basis="cc-pvdz", verbose=0)
    mycc = cc.CCSD(scf.RHF(mol).run(conv_tol=1e-12), frozen=1)
    mycc.conv_tol, mycc.conv_tol_normt = 1e-11, 1e-9
    eris = mycc.ao2mo()
    mycc.kernel(eris=eris)
    return mycc, eris


def test_vvop_built_per_occupied_orbital_equals_the_whole_unpack():
    mycc, eris = _water_ccsd()
    nocc = mycc.t1.shape[0]
    whole = np.asarray(eris.get_ovvv()).transpose(1, 3, 0, 2)
    assert np.array_equal(F.prepare(mycc.t1, mycc.t2, eris)["vvop"][:, :, :, nocc:], whole)


def test_the_cache_holds_dovvv_on_disk_not_in_memory():
    import h5py
    mycc, eris = _water_ccsd()
    F.lambda_kernel(mycc.t1, mycc.t2, eris)
    for increments in (F._cache["value"], F._cached(mycc.t1, mycc.t2, eris), F.kernel(mycc.t1, mycc.t2, eris)):
        assert isinstance(increments["dovvv"], h5py.Dataset)
        assert np.max(np.abs(np.asarray(increments["dovvv"]))) > 1e-8
        assert all(isinstance(increments[k], np.ndarray) for k in ("goo", "gvv", "dvo", "dovov", "dooov"))


@pytest.mark.parametrize("block", [1, 2, 5, 1000])
def test_add_in_blocks_on_arrays_and_on_h5(block, tmp_path):
    import h5py
    rng = np.random.default_rng(0)
    base, increment = rng.random((3, 5, 4, 4)), rng.random((3, 5, 4, 4))
    with h5py.File(tmp_path / "t.h5", "w") as handle:
        target = handle.create_dataset("d", data=base)
        F._add_in_blocks(target, handle.create_dataset("i", data=increment), block)
        assert np.allclose(target[()], base + increment, rtol=0, atol=1e-15)
    array = base.copy()
    F._add_in_blocks(array, increment, block)
    assert np.allclose(array, base + increment, rtol=0, atol=1e-15)
    with pytest.raises(ValueError, match="at least one orbital"):
        F._add_in_blocks(array, increment, 0)


def test_the_temp_file_goes_when_the_cache_moves_on():
    import gc

    from pyscf import cc, gto, scf
    F._cache.update(key=None, value=None, **{"lambda": None})
    paths = []
    for bond in (0.7572, 0.7600, 0.7650):      # three geometries, as in a run of displaced gradients
        mol = gto.M(atom=f"O 0 0 0.1173; H 0 {bond} -0.4692; H 0 -{bond} -0.4692", basis="6-31g", verbose=0)
        mycc = cc.CCSD(scf.RHF(mol).run(conv_tol=1e-10), frozen=1).run()
        paths.append(F._cached(mycc.t1, mycc.t2, mycc.ao2mo())["file"].filename)
        gc.collect()
        assert os.path.exists(paths[-1]) and not any(os.path.exists(p) for p in paths[:-1])
    F._cache.update(key=None, value=None, **{"lambda": None})
    gc.collect()
    assert not os.path.exists(paths[-1])


@pytest.mark.parametrize("block", [1, 4, 7, None])
def test_gamma2_outcore_returns_dovvv_as_the_h5_dataset(block, monkeypatch):
    import h5py
    from pyscf import lib
    from pyscf.cc import ccsd_t_lambda
    mycc, eris = _water_ccsd()
    conv, l1, l2 = ccsd_t_lambda.kernel(mycc, eris, mycc.t1, mycc.t2, max_cycle=200, tol=1e-10)
    assert conv
    if block is not None:      # several blocks into pyscf's chunked dataset (water fits one block by default)
        monkeypatch.setattr(F, "_block_of_virtuals", lambda mycc, shape: block)
    handle = lib.H5TmpFile()
    d2 = F._gamma2_outcore(mycc, mycc.t1, mycc.t2, l1, l2, eris, handle, True)
    assert isinstance(d2[6], h5py.Dataset) and d2[5] is None
    in_core = F._gamma2_intermediates(mycc, mycc.t1, mycc.t2, l1, l2, eris)
    assert np.max(np.abs(np.asarray(d2[6]) - in_core[6])) < 1e-12


def test_block_of_virtuals_is_whole_chunk_rows_and_never_zero():
    class Settings:
        max_memory = 0
    assert F._block_of_virtuals(Settings, (4, 19)) == 4          # no free memory: one chunk row
    Settings.max_memory = 10 ** 6
    assert F._block_of_virtuals(Settings, (4, 19)) == 19         # plenty: the whole index
    Settings.max_memory = 0
    assert F._block_of_virtuals(Settings, (30, 19)) == 19        # a chunk row wider than nvir
