"""One open-shell CCSD(T) point for an anchor: a stable UHF, UCCSD(T), the explicit (T) lambda and the analytic gradient — or a refusal.

A radical cation's point can fail where a closed shell's cannot: the UHF lands on a saddle, the spin contamination is large, or an
amplitude or lambda solve stops short. On the closed-shell path such things were warnings in a log; here each is a refusal, because a
Hessian differenced from a point on another solution is wrong without looking wrong. The lines are the registration's
(GoalGathering/notes/PreRegistration_2026-12-01_Open_Shell_Anchor_Recipe.md), held in `open_shell_anchor_gate.REGISTERED`.

pyscf must carry the blocked open-shell (T) code (`pyscf.cc.uccsd_t_blocked`, pull request 3548, on master since 19 Nov 2026): without it
the (T) lambda and densities are whole o³v³ arrays and nothing beyond benzene⁺ runs. Upstream calls made here, as in pyscf's
grad/test/test_uccsd_t.py::test_uccsd_t_grad_frozen: `uccsd_t_lambda.kernel(mycc, eris, t1, t2)` and then
`uccsd_t.Gradients(mycc).kernel(t1, t2, l1, l2, eris=eris)`; the stability loop is examples/scf/17-stability.py's.
"""
from __future__ import annotations

import importlib.util
import time
from dataclasses import asdict, dataclass
from typing import Any

import numpy as np
from open_shell_anchor_gate import REGISTERED, expected_s2

BLOCKED_MODULE = "pyscf.cc.uccsd_t_blocked"


class OpenShellRefusal(RuntimeError):
    """The point is not one an anchor may be built on; the message names the rule and the number."""


@dataclass(frozen=True)
class Tolerances:
    """The convergence thresholds of a run, given by the runner so that both paths share one set."""

    scf: float
    cc: float
    cc_normt: float
    t_lambda: float
    stability_rounds: int = 3

    def __post_init__(self) -> None:
        if min(self.scf, self.cc, self.cc_normt, self.t_lambda) <= 0 or self.stability_rounds < 1:
            raise ValueError(f"thresholds must be positive and at least one stability round allowed: {self}")


@dataclass(frozen=True)
class Diagnostics:
    """What the read rule needs from one point, beside its energy and gradient."""

    s2: float
    orbital_hessian: float
    stability_rounds: int
    e_hf: float
    e_ccsd: float
    e_t: float
    seconds_lambda: float
    seconds_gradient: float

    def as_record(self) -> dict[str, float | int]:
        return asdict(self)


@dataclass(frozen=True)
class Point:
    energy: float
    gradient: np.ndarray
    diagnostics: Diagnostics


def require_blocked_pyscf() -> None:
    """Refuse a pyscf without the blocked open-shell (T) code, before any integral is computed."""
    if importlib.util.find_spec(BLOCKED_MODULE) is None:
        import pyscf

        raise OpenShellRefusal(f"pyscf {pyscf.__version__} has no {BLOCKED_MODULE} (pull request 3548): the open-shell (T) gradient would "
                               "build whole o³v³ arrays; run on a build of master at or after 705cbdc45")


def stable_uhf(mol: Any, tolerances: Tolerances) -> tuple[Any, int, float]:
    """Return a converged, internally stable UHF, the number of re-starts it took and the lowest eigenvalue of its orbital Hessian
    (how far it is from an instability; pyscf's stability analysis leaves it in `scf_summary`); refuse when there is no stable
    solution within the rounds."""
    from pyscf import scf

    mf = scf.UHF(mol)
    mf.conv_tol = tolerances.scf
    mf.kernel()
    for restarts in range(tolerances.stability_rounds + 1):
        if not mf.converged:
            raise OpenShellRefusal(f"UHF not converged to {tolerances.scf:.0e} (after {restarts} stability re-starts)")
        orbitals, _, stable, _ = mf.stability(return_status=True)
        if stable:
            return mf, restarts, float(np.min(mf.scf_summary["stability_eigenvalue"]["internal"]))
        if restarts < tolerances.stability_rounds:
            mf.kernel(dm0=mf.make_rdm1(orbitals, mf.mo_occ))
    raise OpenShellRefusal(f"UHF still internally unstable after {tolerances.stability_rounds} re-starts along the instability")


def spin_contamination(mf: Any, two_s: int, refuse_above_line: bool) -> float:
    """Return the UHF <S²>; on the reference point an excess above the registered line is a refusal."""
    s2 = float(mf.spin_square()[0])
    excess = s2 - expected_s2(two_s)
    if refuse_above_line and excess > REGISTERED.s2_excess:
        raise OpenShellRefusal(f"UHF <S²> = {s2:.4f}, {excess:+.4f} above S(S+1): beyond the registered line {REGISTERED.s2_excess}")
    return s2


def uccsd_t_point(mol: Any, frozen: int, tolerances: Tolerances, is_reference: bool) -> Point:
    """Return the UHF-CCSD(T) energy and analytic gradient of `mol` with the point's diagnostics, or raise OpenShellRefusal.

    `is_reference` applies the spin-contamination line; displaced points are read against the reference's <S²> afterwards
    (rule D1 of the registration), since a displacement may move <S²> slightly across the line without changing the state.
    """
    from pyscf import cc
    from pyscf.cc import uccsd_t_lambda
    from pyscf.grad import uccsd_t as uccsd_t_grad

    require_blocked_pyscf()
    mf, restarts, orbital_hessian = stable_uhf(mol, tolerances)
    s2 = spin_contamination(mf, mol.spin, refuse_above_line=is_reference)
    mycc = cc.UCCSD(mf, frozen=frozen)
    mycc.conv_tol = tolerances.cc
    mycc.conv_tol_normt = tolerances.cc_normt
    eris = mycc.ao2mo()
    e_corr, t1, t2 = mycc.kernel(eris=eris)
    if not mycc.converged:
        raise OpenShellRefusal(f"UCCSD not converged to {tolerances.cc:.0e} in {mycc.max_cycle} cycles")
    e_t = mycc.ccsd_t(eris=eris)
    start = time.time()
    # The (T) lambda is solved explicitly: Gradients.kernel() without l1, l2 once fell back to the CCSD lambda (29 Sep 2026).
    converged, l1, l2 = uccsd_t_lambda.kernel(mycc, eris, t1, t2, tol=tolerances.t_lambda)
    if not converged:
        raise OpenShellRefusal(f"UCCSD(T) lambda not converged to {tolerances.t_lambda:.0e}")
    solved = time.time()
    gradient = np.asarray(uccsd_t_grad.Gradients(mycc).kernel(t1, t2, l1, l2, eris=eris))
    diagnostics = Diagnostics(s2=s2, orbital_hessian=orbital_hessian, stability_rounds=restarts, e_hf=float(mf.e_tot), e_ccsd=float(e_corr), e_t=float(e_t),
                              seconds_lambda=solved - start, seconds_gradient=time.time() - solved)
    return Point(energy=float(mf.e_tot + e_corr + e_t), gradient=gradient, diagnostics=diagnostics)
