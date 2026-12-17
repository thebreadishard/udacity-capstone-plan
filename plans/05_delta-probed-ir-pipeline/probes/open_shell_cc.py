"""One open-shell CCSD(T) point for an anchor: a stable UHF, UCCSD(T), the explicit (T) lambda, the analytic gradient and the relaxed
dipole — or a refusal.

A radical cation's point can fail where a closed shell's cannot: the UHF lands on a saddle, the spin contamination is large, an
amplitude or lambda solve stops short, or the orbital-response solve inside the gradient does. On the closed-shell path such things
were warnings in a log; here each is a refusal, because a Hessian differenced from a point on another solution is wrong without
looking wrong. The lines are the registration's (GoalGathering/notes/PreRegistration_2026-12-01_Open_Shell_Anchor_Recipe.md), held in
`open_shell_anchor_gate.REGISTERED`.

pyscf must carry the blocked open-shell (T) code (`pyscf.cc.uccsd_t_blocked`, pull request 3548, on master since 19 Nov 2026): without it
the (T) lambda and densities are whole o³v³ arrays and nothing beyond benzene⁺ runs. Upstream calls made here, as in pyscf's
grad/test/test_uccsd_t.py::test_uccsd_t_grad_frozen: `uccsd_t_lambda.kernel(mycc, eris, t1, t2)` and then
`uccsd_t.Gradients(mycc).kernel(t1, t2, l1, l2, eris=eris)`; the stability loop is examples/scf/17-stability.py's.

Not guarded here: each point starts its UHF from pyscf's own guess, not from the reference's density, so that two displaced points
can in principle converge onto different solutions — the read rule's spin-drift and energy-route checks are what sees that.
"""
from __future__ import annotations

import importlib.util
import time
from collections.abc import Iterator
from contextlib import contextmanager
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
        thresholds = (self.scf, self.cc, self.cc_normt, self.t_lambda)
        if not all(isinstance(t, float) and 0 < t < 1 for t in thresholds):      # a NaN fails the comparison too
            raise ValueError(f"thresholds must be numbers between 0 and 1: {self}")
        if isinstance(self.stability_rounds, bool) or not isinstance(self.stability_rounds, int) or self.stability_rounds < 1:
            raise ValueError(f"thresholds come with a whole number of stability rounds, at least one: {self}")


@dataclass(frozen=True)
class Diagnostics:
    """What the read rule needs from one point, beside its energy and gradient."""

    s2: float
    orbital_hessian_lowest: float
    cphf_residual: float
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
    dipole: np.ndarray
    diagnostics: Diagnostics


def blocked_open_shell_t_missing() -> str | None:
    """Why the installed pyscf cannot run this path's (T) gradient, or None when it carries the blocked open-shell (T) code.

    Only #3548 is probed: `stable_uhf` also reads #3601's `scf_summary["stability_eigenvalue"]`, merged on master before it, so a
    release cut from master carries both."""
    if importlib.util.find_spec(BLOCKED_MODULE) is not None:
        return None
    import pyscf

    return (f"pyscf {pyscf.__version__} has no {BLOCKED_MODULE} (pull request 3548): the open-shell (T) gradient would "
            "build whole o³v³ arrays; run on a build of master at or after 705cbdc45")


def require_open_shell(mol: Any) -> None:
    """Refuse, before any integral, what this path must not be given: a closed shell, point-group symmetry, an old pyscf."""
    if mol.spin < 1:
        raise OpenShellRefusal(f"2S = {mol.spin}: the open-shell path computes open shells only")
    if mol.symmetry:
        # with symmetry on, pyscf's stability analysis leaves out the rotations that break it — the instability a cation's UHF may have
        raise OpenShellRefusal("the molecule was built with point-group symmetry: the UHF stability analysis would not see a "
                               "symmetry-breaking instability; build it with symmetry=False")
    missing = blocked_open_shell_t_missing()
    if missing is not None:
        raise OpenShellRefusal(missing)


def stable_uhf(mol: Any, tolerances: Tolerances) -> tuple[Any, int, float]:
    """Return a converged, internally stable UHF, the number of re-starts it took and the lowest eigenvalue of its orbital Hessian —
    how far the solution is from an internal instability — as pyscf's stability analysis leaves it in `scf_summary`. Refuse when
    there is no stable solution within the rounds.

    Limits of that number: pyscf's Davidson solve converges it to 1e-4 Eh and its convergence flag is not returned; only internal
    (UHF to UHF) stability is tested, not UHF to GHF or real to complex. The first review of this file (1 Dec 2026) compared it
    with a full diagonalisation on seven small radicals and reported agreement to 1e-5 Eh; that comparison is not kept as a test.
    """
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


def response_residual(fvind: Any, mo_energy: Any, mo_occ: Any, h1: Any, mo1: Any) -> float:
    """Return the largest-norm residual of the UHF orbital-response equations (1 + A/Δε) x = −h/Δε for the solution `mo1`, in the
    form pyscf's `ucphf.solve_nos1` solves them (one right-hand side, no level shift) — one more application of A."""
    gaps = np.hstack([(energy[occ == 0, None] - energy[occ > 0]).ravel() for energy, occ in zip(mo_energy, mo_occ, strict=True)])
    rhs = -np.hstack([np.asarray(part).ravel() for part in h1]) / gaps
    x = np.hstack([np.asarray(part).ravel() for part in mo1])
    return float(np.linalg.norm(rhs - x - np.asarray(fvind(x.reshape(1, -1))).ravel() / gaps))


@contextmanager
def response_residuals() -> Iterator[list[float]]:
    """Collect the true residual of every UHF orbital-response solve made inside the block. pyscf's UCCSD gradient takes the
    solution of `ucphf.solve` and drops whether it converged (grad/uccsd.py; the solver itself only warns), so the solver is wrapped
    for the length of one gradient and put back however the block ends."""
    from pyscf.scf import ucphf

    found: list[float] = []
    original = ucphf.solve

    def solve(fvind: Any, mo_energy: Any, mo_occ: Any, h1: Any, **options: Any) -> Any:
        if options.get("s1") is not None or options.get("level_shift"):
            raise NotImplementedError("the residual is written for the gradient's call: no first-order overlap, no level shift")
        mo1, e1 = original(fvind, mo_energy, mo_occ, h1, **options)
        found.append(response_residual(fvind, mo_energy, mo_occ, h1, mo1))
        return mo1, e1

    ucphf.solve = solve
    try:
        yield found
    finally:
        ucphf.solve = original


@contextmanager
def spin_densities_given_to_veff(mf: Any) -> Iterator[list[np.ndarray]]:
    """Collect every per-spin AO density, a (2, nao, nao) array, that is handed to `mf.get_veff` inside the block."""
    seen: list[np.ndarray] = []
    original, nao, was_set_on_the_object = mf.get_veff, mf.mol.nao, "get_veff" in vars(mf)

    def recording(mol: Any, dm: Any = None, *args: Any, **options: Any) -> Any:
        if dm is not None and np.shape(dm) == (2, nao, nao):
            seen.append(np.array(dm))
        return original(mol, dm, *args, **options)

    mf.get_veff = recording
    try:
        yield seen
    finally:
        if was_set_on_the_object:
            mf.get_veff = original
        else:
            del mf.get_veff      # the class's method again, not an attribute that a copy of mf would carry


def relaxed_dipole(mf: Any, correlation: np.ndarray) -> np.ndarray:
    """Return the relaxed dipole, in atomic units about the coordinates' origin, from the UHF density and the gradient's relaxed
    correlation density as pyscf hands it to get_veff: D + Dᵀ per spin. For an ion the value depends on that origin; its
    derivatives along the nuclear coordinates, which the anchor needs, do not (their sum over atoms is the charge)."""
    mol = mf.mol
    density = 0.5 * (correlation[0] + correlation[1]) + sum(mf.make_rdm1())
    electrons = np.einsum("xij,ji->x", mol.intor("int1e_r", comp=3), density)
    return np.einsum("a,ax->x", mol.atom_charges(), mol.atom_coords()) - electrons


def gradient_with_response(mycc: Any, amplitudes: tuple, lambdas: tuple, eris: Any) -> tuple[np.ndarray, float, np.ndarray]:
    """Return the UCCSD(T) gradient, the residual of its one orbital-response solve and the relaxed dipole; a residual above the
    line is a refusal.

    pyscf's `grad/uccsd.py::grad_elec` builds the fully relaxed one-particle density and does not return it; its last call of
    `get_veff` with a per-spin density (the one before 'h1 and JK1' is timed) carries the correlation part, orbital response
    included, so that call's argument is kept — the closed-shell path's capture (`e8_cc_hessian_fd.gradient_with_dipole`), for two
    spins. Against the finite-field derivative of the UCCSD(T) energy: water⁺ 1.9e-8, triplet water 1.4e-8 a.u. (6-31G, 1 Dec 2026;
    tests/test_open_shell_cc.py keeps the comparison)."""
    from pyscf.grad import uccsd_t as uccsd_t_grad

    with response_residuals() as residuals, spin_densities_given_to_veff(mycc._scf) as densities:
        gradient = np.asarray(uccsd_t_grad.Gradients(mycc).kernel(*amplitudes, *lambdas, eris=eris))
    if not densities:
        raise OpenShellRefusal("the gradient gave no per-spin density to get_veff: pyscf's grad_elec changed, and the dipole's capture "
                               "needs validating again")
    if len(residuals) != 1:
        raise OpenShellRefusal(f"the gradient made {len(residuals)} orbital-response solves where one was expected: its residual is unknown")
    if not residuals[0] <= REGISTERED.cphf_residual:
        raise OpenShellRefusal(f"the gradient's orbital-response solve stopped at a residual of {residuals[0]:.1e}, "
                               f"above the registered line {REGISTERED.cphf_residual:.0e}")
    return gradient, residuals[0], relaxed_dipole(mycc._scf, densities[-1])


def uccsd_t_point(mol: Any, frozen: int, tolerances: Tolerances, is_reference: bool) -> Point:
    """Return the UHF-CCSD(T) energy, analytic gradient and relaxed dipole of `mol` with the point's diagnostics, or raise
    OpenShellRefusal.

    `is_reference` applies the spin-contamination line; displaced points are read against the reference's <S²> afterwards
    (rule D1 of the registration), since a displacement may move <S²> slightly across the line without changing the state.
    """
    require_open_shell(mol)
    from pyscf import cc
    from pyscf.cc import uccsd_t_lambda

    mf, restarts, lowest = stable_uhf(mol, tolerances)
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
    converged, l1, l2 = uccsd_t_lambda.kernel(mycc, eris, t1, t2, tol=tolerances.t_lambda, verbose=mycc.verbose)
    if not converged:
        raise OpenShellRefusal(f"UCCSD(T) lambda not converged to {tolerances.t_lambda:.0e}")
    solved = time.time()
    gradient, residual, dipole = gradient_with_response(mycc, (t1, t2), (l1, l2), eris)
    diagnostics = Diagnostics(s2=s2, orbital_hessian_lowest=lowest, cphf_residual=residual, stability_rounds=restarts,
                              e_hf=float(mf.e_tot), e_ccsd=float(e_corr), e_t=float(e_t),
                              seconds_lambda=solved - start, seconds_gradient=time.time() - solved)
    return Point(energy=float(mf.e_tot + e_corr + e_t), gradient=gradient, dipole=dipole, diagnostics=diagnostics)
