"""The SCF's convergence setting of the draft's checks (probes/upstream_dfmp2_grad/draft_env.py) and its place in the row
file's method text (pyscf_rows.py), without pyscf. A threshold must be positive, the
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
import draft_env as E  # noqa: E402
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
        E.ScfTolerance(energy, gradient)


def test_the_text_names_both_thresholds_or_the_default_rule() -> None:
    assert E.ScfTolerance(1e-10, 1e-8).text() == "SCF 1e-10/1e-08"
    assert E.ScfTolerance(1e-12, None).text() == "SCF 1e-12/default"


def test_the_method_text_carries_the_commit_and_the_setting() -> None:
    plan = RowsPlan("like.npz", ("H", "H"), np.zeros((2, 3)), (0,), (0,), 0.005, "cc-pvdz", 0, False)
    draft = Draft(Path("/worktree"), "abc1234", "2.15.0")
    fitting = Fitting.named_after("cc-pvdz")
    tight, loose = (R.method_text(draft, plan, fitting, t) for t in (E.ROWS_SCF, E.ScfTolerance(1e-12, None)))
    assert tight == "DF-MP2 pyscf 2.15.0 draft abc1234 (cc-pvdz-jkfit / cc-pvdz-ri, frozen 0, SCF 1e-10/1e-08)"
    assert tight != loose


def test_an_scf_looser_than_the_text_states_is_refused() -> None:
    tolerance = E.ScfTolerance(1e-10, 1e-8)
    E.refuse_loose_orbitals(StandInScf(E.ACCEPTED_FACTOR * 1e-8), tolerance)
    with pytest.raises(SystemExit, match=r"orbital gradient of 3\.1e-08"):
        E.refuse_loose_orbitals(StandInScf(3.1e-8), tolerance)


class StandInKernel(StandInScf):
    """An SCF object whose kernel only records that it ran, with pyscf's own thresholds until they are set."""

    conv_tol = 1e-9
    conv_tol_grad = None
    max_cycle = 50

    def __init__(self, norm: float, converged: bool) -> None:
        super().__init__(norm)
        self.will_converge = converged
        self.converged = False
        self.thresholds_at_kernel: tuple[float, float | None] | None = None

    def kernel(self) -> None:
        self.thresholds_at_kernel = (self.conv_tol, self.conv_tol_grad)
        self.converged = self.will_converge


def test_converge_sets_both_thresholds_before_the_scf_runs() -> None:
    mf = StandInKernel(1e-9, converged=True)
    E.converge(mf, E.ScfTolerance(1e-10, 1e-8))
    assert mf.thresholds_at_kernel == (1e-10, 1e-8)


def test_converge_leaves_pyscfs_rule_for_the_orbital_gradient_when_none_is_given() -> None:
    mf = StandInKernel(1.0, converged=True)
    E.converge(mf, E.ScfTolerance(1e-12, None))
    assert mf.thresholds_at_kernel == (1e-12, None)


def test_converge_refuses_an_scf_that_did_not_converge() -> None:
    with pytest.raises(SystemExit, match=r"did not converge to SCF 1e-10/1e-08 in 50 cycles"):
        E.converge(StandInKernel(1e-9, converged=False), E.ScfTolerance(1e-10, 1e-8))


def test_an_scf_that_did_not_converge_is_said_so_whatever_its_orbitals() -> None:
    with pytest.raises(SystemExit, match="did not converge"):
        E.converge(StandInKernel(1e-6, converged=False), E.ScfTolerance(1e-10, 1e-8))


def test_converge_refuses_a_converged_scf_with_loose_orbitals() -> None:
    with pytest.raises(SystemExit, match="orbital gradient"):
        E.converge(StandInKernel(1e-6, converged=True), E.ScfTolerance(1e-10, 1e-8))


def test_pyscfs_default_rule_is_not_judged() -> None:
    E.refuse_loose_orbitals(StandInScf(1.0), E.ScfTolerance(1e-12, None))
