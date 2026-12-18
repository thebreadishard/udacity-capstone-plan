"""The spectra the pages draw (`src/dpir/spectrum.py`): the anchor's series and its comparison with the cheap Hessian, the cheap Hessian
of both folder kinds, a failed APT left undrawn, no torch for a drawing, and the broadened curve; the first three on the live corpus.
Moved here from module 08's own tests (TASKS 422 step 4)."""
from __future__ import annotations

import subprocess
import sys

import numpy as np
import pytest

from dpir import spectrum as S
from pin_tools import PLAN

# the corpus these read is the live one, git-ignored: on a machine without it (CI) they skip, as tests/test_rungC_targets.py does
LIVE_IDS = ("A_8448043181", "A_3100da3761", "A_01f3186607", "D_210c3076e6", "T_94b3a9d13a")
live_corpus = pytest.mark.skipif(not all((S.CORPUS / m / "geometry.json").exists() for m in LIVE_IDS),
                                 reason="the live corpus is not on this machine")


@live_corpus
def test_anchor_series_and_comparison():
    """TASKS 45 (10 Oct 2026): anchored pages lead with the anchor spectrum. Benzene: the CCSD(T)/cc-pVTZ Hessian with its own CC APT; its
    comparison (the analytic B3LYP Hessian, the same APT) reproduces T3's zero-rule overlap (0.257, a second route). Benzonitrile: heights with the
    B3LYP APT, labelled. Naphthalene: positions only. A molecule without a carried anchor: None."""
    b = S.anchor_series("A_8448043181")
    assert b["kind"] == "positions and heights" and b["apt_level"].startswith("CCSD(T)") and b["apt_source"].endswith("apt_ccsd_t.npz")
    assert b["n_ir_active"] == 7 and len(b["sticks"]) == 30
    c = S.comparison("A_8448043181", b)
    assert c["cheap"]["hessian_source"].endswith("hessian_b3lyp_analytic.npz") and c["cheap"]["apt_source"] == b["apt_source"]
    assert abs(c["spectrum_overlap"] - 0.257) < 0.005 and 15 < c["freq_rms_cm"] < 30
    assert S.anchor_series("A_3100da3761")["apt_level"].startswith("B3LYP")
    n = S.anchor_series("A_01f3186607")
    assert n["kind"] == "positions only" and all(s["km_mol"] is None for s in n["sticks"])
    assert S.comparison("A_01f3186607", n)["spectrum_overlap"] is None
    assert S.anchor_series("A_07cadc7923") is None


@live_corpus
def test_spectral_shape_reads_the_listed_hessian_of_both_folder_kinds():
    """Review of the Atlas v1.4 branch (18 Nov 2026): a finite-difference folder keeps the deck's Hessian even beside an analytic
    second route (benzene: the same sticks as from hessian_b3lyp.npz itself); an analytic-only folder (TASKS 49) draws on its analytic
    Hessian; one whose APTs all failed their checks says so instead of 'not computed'."""
    b = S.shape("A_8448043181")
    assert b["hessian_source"].endswith("/hessian_b3lyp.npz")
    direct = S.series(S.CORPUS / "A_8448043181" / S.HESSIAN, np.asarray(S._geometry("A_8448043181")["masses_amu"], float),
                      S.cheap_apt(S.CORPUS / "A_8448043181"))
    assert b["sticks"] == direct["sticks"]
    d = S.shape("D_210c3076e6")
    assert d["kind"] == "positions and heights" and d["hessian_source"].endswith("/hessian_b3lyp_analytic.npz")
    t = S.shape("T_94b3a9d13a")
    assert t == dict(kind="positions only", reason=S.FAILED_APT) and S.failed_apt(S.CORPUS / "T_94b3a9d13a")
    assert S.shape("A_01f3186607")["reason"] == S.NO_APT                                   # naphthalene: no APT file at all


@live_corpus
def test_spectral_shape_imports_no_torch():
    """Review of 18 Nov 2026: the analytic-only rule comes from module 05's light corpus_labels, so drawing a spectrum loads no torch."""
    code = ("import sys; sys.path[:0] = [sys.argv[1]]; from dpir import spectrum as S; "
            "s = S.shape('D_210c3076e6'); print(s['kind'], 'torch' in sys.modules)")
    out = subprocess.run([sys.executable, "-c", code, str(PLAN / "src")], capture_output=True, text=True, check=True).stdout.split()
    assert out[-1] == "False" and "heights" in out


def test_a_failed_apt_is_not_drawn(tmp_path):
    """11 Oct 2026: the labels route keeps a failed APT on disk (passed=False); the spectrum module skips it and falls back to the next file."""
    np.savez(tmp_path / S.APT_FILES[0], apt=np.zeros((3, 9)), passed=False)
    assert S.cheap_apt(tmp_path) is None
    np.savez(tmp_path / S.APT_FILES[1], apt=np.zeros((3, 9)))                               # an FD file without the field counts as passed
    assert S.cheap_apt(tmp_path) == tmp_path / S.APT_FILES[1]
    np.savez(tmp_path / S.APT_FILES[0], apt=np.zeros((3, 9)), passed=True)
    assert S.cheap_apt(tmp_path) == tmp_path / S.APT_FILES[0]


def test_the_drawn_curve_peaks_at_its_sticks():
    grid, curve = S.broadened([{"omega_cm": 1000.0, "km_mol": 10.0}, {"omega_cm": 2000.0, "km_mol": 5.0}])
    assert grid[0] == S.GRID[0] and grid[-1] == S.GRID[1] - 1.0 and len(curve) == len(grid)
    for lo, hi, at in ((900, 1100, 1000.0), (1900, 2100, 2000.0)):
        window = (lo <= grid) & (grid < hi)
        assert grid[window][np.argmax(curve[window])] == at
    assert curve[grid == 1000.0][0] > curve[grid == 2000.0][0]
