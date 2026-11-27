"""probes/upstream_dfmp2_grad/pyscf_rows.py without pyscf: the SCF's convergence setting. A threshold must be positive, the
setting's text names both thresholds (or pyscf's default rule), the row file's method text carries the setting and the draft's
commit, and an SCF that ends with an orbital gradient above what the text states is refused — with a stand-in SCF object."""
import sys
from pathlib import Path

import numpy as np
import pytest

PROBES = Path(__file__).resolve().parents[1] / "probes"
sys.path.insert(0, str(PROBES))
sys.path.insert(0, str(PROBES / "upstream_dfmp2_grad"))
R = pytest.importorskip("pyscf_rows")
from dfmp2_rows import Fitting, RowsPlan  # noqa: E402
from draft_env import Draft  # noqa: E402


class StandInScf:
    """An SCF object that reports a fixed orbital gradient."""

    mo_coeff = None
    mo_occ = None

    def __init__(self, norm: float) -> None:
        self.norm = norm

    def get_grad(self, mo_coeff: None, mo_occ: None) -> np.ndarray:
        return np.array([self.norm, 0.0])


@pytest.mark.parametrize(("energy", "gradient"), [(0.0, 1e-8), (-1e-10, 1e-8), (1e-10, 0.0), (1e-10, -1e-8)])
def test_a_threshold_must_be_positive(energy: float, gradient: float) -> None:
    with pytest.raises(ValueError, match="positive"):
        R.ScfTolerance(energy, gradient)


def test_the_text_names_both_thresholds_or_the_default_rule() -> None:
    assert R.ScfTolerance(1e-10, 1e-8).text() == "SCF 1e-10/1e-08"
    assert R.ScfTolerance(1e-12, None).text() == "SCF 1e-12/default"


def test_the_method_text_carries_the_commit_and_the_setting() -> None:
    plan = RowsPlan("like.npz", ("H", "H"), np.zeros((2, 3)), (0,), (0,), 0.005, "cc-pvdz", 0, False)
    draft = Draft(Path("/worktree"), "abc1234", "2.15.0")
    fitting = Fitting.named_after("cc-pvdz")
    tight, loose = (R.method_text(draft, plan, fitting, t) for t in (R.ROWS_SCF, R.ScfTolerance(1e-12, None)))
    assert tight == "DF-MP2 pyscf 2.15.0 draft abc1234 (cc-pvdz-jkfit / cc-pvdz-ri, frozen 0, SCF 1e-10/1e-08)"
    assert tight != loose


def test_an_scf_looser_than_the_text_states_is_refused() -> None:
    tolerance = R.ScfTolerance(1e-10, 1e-8)
    R.refuse_loose_orbitals(StandInScf(R.ACCEPTED_FACTOR * 1e-8), tolerance)
    with pytest.raises(SystemExit, match=r"orbital gradient of 3\.1e-08"):
        R.refuse_loose_orbitals(StandInScf(3.1e-8), tolerance)


def test_pyscfs_default_rule_is_not_judged() -> None:
    R.refuse_loose_orbitals(StandInScf(1.0), R.ScfTolerance(1e-12, None))
