"""Shared fixtures: paths to the committed probe results used as ijk sets, and a model molecule for synthetic tests."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import pytest

PLAN = Path(__file__).resolve().parents[1]
PROBES = PLAN / "probes"
RESULTS_VPT2 = PROBES / "results_vpt2"

WATER_CACHE = RESULTS_VPT2 / "cache_water_testA"  # 7 psi4 B3LYP/6-31G* FD Hessians, step 0.05 (16 Sep 2026)
WATER_PYVPT2_JSON = RESULTS_VPT2 / "water_b3lyp_631gs_vpt2.json"  # pyVPT2 0.1.2 on the same Hessians
BENZENE_T2_DIR = RESULTS_VPT2 / "pyscf_hessians_d005_grid99_590"  # 61 analytic pyscf Hessians, step 0.05 (21 Sep 2026)
BENZENE_T2_NPZ = RESULTS_VPT2 / "qff_benzene_pyscf_analytic_2026-09-21.npz"  # the probe's arrays for that set (aligned analysis)

# a hang guard for tests that run shell scripts: the suite also runs beside compute jobs, where a Git Bash process start costs 0.4 s
# instead of ~0.03 s (20 Oct 2026: 8 tests failed on 60-120 s guards, one fake fetch took 61 s); it catches a hang, it times nothing
SHELL_HANG_GUARD_S = 900


def _need(path: Path) -> Path:
    """Data tests skip on a machine without the committed results — except where DPIR_REQUIRE_DATA is set (CI), where a
    missing set is a failure, so that the suite can never be green vacuously (second-reader review, 21 Sep 2026)."""
    if not path.exists():
        if os.environ.get("DPIR_REQUIRE_DATA"):
            pytest.fail(f"required data set missing: {path}")
        pytest.skip(f"data not present: {path}")
    return path


@pytest.fixture
def water_cache() -> Path:
    return _need(WATER_CACHE)


@pytest.fixture
def water_pyvpt2() -> dict:
    import json

    with open(_need(WATER_PYVPT2_JSON), encoding="utf-8") as fh:
        return json.load(fh)


@pytest.fixture
def benzene_t2_dir() -> Path:
    return _need(BENZENE_T2_DIR)


@pytest.fixture
def benzene_t2_npz() -> dict:
    return dict(np.load(_need(BENZENE_T2_NPZ)))


@pytest.fixture
def model_molecule():
    """Four atoms, non-planar, fixed seed: symbols, geometry (bohr, flat) and masses in m_e."""
    from dpir.qff import atomic_masses_me

    rng = np.random.default_rng(7)
    symbols = ["C", "H", "H", "O"]
    geom = rng.normal(scale=1.5, size=(4, 3)).ravel()
    return symbols, geom, atomic_masses_me(symbols), rng


@pytest.fixture(autouse=True)
def plain_console_env(monkeypatch):
    """Subprocesses started by a test see the plain console environment: no PYTHONUTF8 / PYTHONIOENCODING inherited from the caller's shell.
    28 Sep 2026: three CLI tests passed only under PYTHONUTF8=1 and failed on a cp1252 pipe (UnicodeEncodeError on Δ in --help); the scripts
    now make their own console safe, and this fixture keeps the tests honest about it."""
    monkeypatch.delenv("PYTHONUTF8", raising=False)
    monkeypatch.delenv("PYTHONIOENCODING", raising=False)


# ---- pyscf pieces on master and in no release yet (TASKS 233): the open-shell tests on real pyscf skip without them

@pytest.fixture
def needs_pull_request_3548() -> None:
    """The open-shell (T) path needs pyscf's blocked code (and, from the same master, #3601's stability summary)."""
    pytest.importorskip("pyscf")                              # pyscf runs in WSL; on Windows these tests skip
    if str(PROBES) not in sys.path:
        sys.path.insert(0, str(PROBES))
    import open_shell_cc

    missing = open_shell_cc.blocked_open_shell_t_missing()
    if missing is not None:
        pytest.skip(f"{missing} (TASKS 233)")


@pytest.fixture
def needs_pull_request_3651() -> None:
    """The ROHF route's (T) needs pyscf to rotate ROHF orbitals to semicanonical ones in `UCCSD.kernel()`."""
    cc = pytest.importorskip("pyscf.cc")

    if not hasattr(cc.uccsd.UCCSD, "semicanonical"):
        pytest.skip("this pyscf does not rotate ROHF orbitals to semicanonical ones in UCCSD.kernel(): pull request 3651 (TASKS 233)")
