"""TASKS 346: t_density_fast keeps no whole o·v³ array beyond the C pass, and the gradients it gives are unchanged.

The pins (tests/data/t_density_fast_gradient_pin_<pyscf version>.json, made by tests/data/make_t_density_fast_pin.py from the code of
the commit before the change, which each names) hold the frozen-core CCSD(T)/cc-pVDZ gradients of water and formaldehyde through the
fast density and lambda, one per pyscf version. WSL with a built library; skipped elsewhere, and the pin test is skipped under a pyscf
version that has no pin."""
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


@pytest.mark.parametrize("name", ["water", "formaldehyde"])
def test_gradient_equals_the_pin_from_before_the_change(name):
    import make_t_density_fast_pin as pin_maker
    pin = pin_maker.pin_path(PLAN, pyscf.__version__)
    if not os.path.exists(pin):
        pytest.skip(f"no pin for pyscf {pyscf.__version__} (tests/data/make_t_density_fast_pin.py makes one)")
    with open(pin, encoding="utf-8") as handle:
        record = json.load(handle)
    if record["pyscf"] != pyscf.__version__:
        raise ValueError(f"{pin} was made under pyscf {record['pyscf']}")
    pinned = np.array(record["gradients"][name])
    assert np.max(np.abs(np.array(pin_maker.gradient(pin_maker.MOLECULES[name], F)) - pinned)) < 1e-10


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


def _peak(fn):
    """The largest memory numpy and Python held at once while fn ran (tracemalloc sees numpy's arrays), and fn's result."""
    import tracemalloc
    tracemalloc.start()
    try:
        result = fn()
        return tracemalloc.get_traced_memory()[1], result
    finally:
        tracemalloc.stop()


def test_prepare_holds_vvop_and_no_second_whole_ovvv():
    """vvop is about 1.2 o·v³ on water; the whole unpacked ovvv beside it, as before the change, would add another o·v³ (measured on
    formaldehyde 17 Dec 2026: 2.45 o·v³ before, 1.45 after)."""
    mycc, eris = _water_ccsd()
    nocc, nvir = mycc.t1.shape
    peak, _ = _peak(lambda: F.prepare(mycc.t1, mycc.t2, eris))
    assert peak < 1.8 * nocc * nvir**3 * 8


def test_gamma2_outcore_adds_dovvv_without_a_whole_copy(monkeypatch):
    """Only this function's own work is measured: pyscf's CCSD part is computed beforehand and handed back, and the (T) increments are
    cached. Reading the increment whole would add o·v³ (water, 17 Dec 2026: 0.90 o·v³ now, 1.68 with the increment read whole
    before the blockwise add, 3.00 before the change)."""
    from pyscf import lib
    from pyscf.cc import ccsd_rdm, ccsd_t_lambda
    mycc, eris = _water_ccsd()
    nocc, nvir = mycc.t1.shape
    conv, l1, l2 = ccsd_t_lambda.kernel(mycc, eris, mycc.t1, mycc.t2, max_cycle=200, tol=1e-10)
    assert conv
    handle = lib.H5TmpFile()
    ccsd_part = ccsd_rdm._gamma2_outcore(mycc, mycc.t1, mycc.t2, l1, l2, handle, True)
    monkeypatch.setattr(ccsd_rdm, "_gamma2_outcore", lambda *args: ccsd_part)
    F._cached(mycc.t1, mycc.t2, eris)
    peak, _ = _peak(lambda: F._gamma2_outcore(mycc, mycc.t1, mycc.t2, l1, l2, eris, handle, True))
    assert peak < 1.3 * nocc * nvir**3 * 8


def test_the_scratch_filesystem_is_the_longest_mount_prefix(tmp_path):
    sys.path.insert(0, os.path.join(PLAN, "probes", "t_density_kernel"))
    import memory_probe
    mounts = tmp_path / "mounts"
    mounts.write_text("/dev/sdc / ext4 rw 0 0\nnone /tmp tmpfs rw 0 0\nnone /tmpx ext4 rw 0 0\nnone /my\\040disk xfs rw 0 0\n",
                      encoding="utf-8")
    assert memory_probe.filesystem_of("/tmp/a", str(mounts)) == "tmpfs"
    assert memory_probe.filesystem_of("/tmpx/a", str(mounts)) == "ext4"
    assert memory_probe.filesystem_of("/home", str(mounts)) == "ext4"
    assert memory_probe.filesystem_of("/my disk/a", str(mounts)) == "xfs"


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
        monkeypatch.setattr(F, "_block_of_virtuals", lambda shape: block)
    handle = lib.H5TmpFile()
    d2 = F._gamma2_outcore(mycc, mycc.t1, mycc.t2, l1, l2, eris, handle, True)
    assert isinstance(d2[6], h5py.Dataset) and d2[5] is None
    in_core = F._gamma2_intermediates(mycc, mycc.t1, mycc.t2, l1, l2, eris)
    assert np.max(np.abs(np.asarray(d2[6]) - in_core[6])) < 1e-12


def test_block_of_virtuals_is_one_chunk_row():
    assert F._block_of_virtuals((4, 19)) == 4
    assert F._block_of_virtuals((30, 19)) == 19        # a chunk row wider than nvir
