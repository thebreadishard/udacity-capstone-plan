"""The open-shell CCSD(T) point: its refusals on scripted stand-ins (no pyscf needed), and on water⁺ with pyscf (slow, run in WSL on a
pyscf build that has the blocked open-shell (T) code): the gradient against finite differences of its own energy, the blocked route
against the whole-array route, and the diagnostics."""
from __future__ import annotations

import sys
import types
from pathlib import Path
from typing import Any, ClassVar

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "probes"))
import open_shell_anchor_gate as G
import open_shell_cc as C

TOL = C.Tolerances(scf=1e-11, cc=1e-9, cc_normt=1e-7, t_lambda=1e-8)
TIGHT = C.Tolerances(scf=1e-12, cc=1e-10, cc_normt=1e-8, t_lambda=1e-8)   # a derivative test needs energies below its own line
LINE = G.REGISTERED.s2_excess


class ScriptedUHF:
    """A UHF stand-in whose stability answers and convergence follow a script, one entry per check."""

    script: ClassVar[list[bool]] = []
    converges: ClassVar[bool] = True

    def __init__(self, mol: Any) -> None:
        self.mol, self.conv_tol, self.converged, self.mo_occ, self.kernels = mol, None, False, "occ", []
        self.checks = iter(type(self).script)
        self.scf_summary: dict[str, dict[str, np.ndarray]] = {}

    def kernel(self, dm0: Any = None) -> float:
        self.kernels.append(dm0)
        self.converged = type(self).converges
        return -1.0

    def stability(self, return_status: bool = False) -> tuple[str, None, bool, None]:
        if not return_status:
            raise AssertionError("the status must be asked for")
        stable = next(self.checks)
        self.scf_summary["stability_eigenvalue"] = {"internal": np.array([0.031 if stable else -0.2, 0.5])}
        return "rotated", None, stable, None

    def make_rdm1(self, orbitals: str, occupations: str) -> tuple[str, str]:
        return orbitals, occupations


@pytest.fixture
def scripted(monkeypatch: pytest.MonkeyPatch) -> type[ScriptedUHF]:
    fake = types.ModuleType("pyscf")
    fake.scf = types.SimpleNamespace(UHF=ScriptedUHF)
    fake.__version__ = "0.0-test"
    monkeypatch.setitem(sys.modules, "pyscf", fake)
    monkeypatch.setattr(ScriptedUHF, "converges", True)
    return ScriptedUHF


@pytest.mark.parametrize(("script", "restarts"), [([True], 0), ([False, True], 1), ([False, False, False, True], 3)])
def test_a_uhf_is_restarted_along_its_instability_until_stable(scripted: type[ScriptedUHF], script: list[bool], restarts: int) -> None:
    scripted.script = script
    mf, took, lowest = C.stable_uhf("mol", TOL)
    assert took == restarts
    assert lowest == pytest.approx(0.031)
    assert mf.conv_tol == TOL.scf
    assert mf.kernels == [None] + [("rotated", "occ")] * restarts


def test_the_last_restart_is_checked_before_the_refusal(scripted: type[ScriptedUHF]) -> None:
    scripted.script = [False] * (TOL.stability_rounds + 1)
    with pytest.raises(C.OpenShellRefusal, match="still internally unstable after 3"):
        C.stable_uhf("mol", TOL)


def test_an_unconverged_uhf_is_refused_before_its_stability_is_asked(scripted: type[ScriptedUHF], monkeypatch: pytest.MonkeyPatch) -> None:
    scripted.script = []
    monkeypatch.setattr(scripted, "converges", False)
    with pytest.raises(C.OpenShellRefusal, match="UHF not converged"):
        C.stable_uhf("mol", TOL)


class Spin:
    def __init__(self, s2: float) -> None:
        self.s2 = s2

    def spin_square(self) -> tuple[float, float]:
        return self.s2, 2.0


@pytest.mark.parametrize(("excess", "refused"), [(LINE - 1e-9, False), (LINE + 1e-6, True), (-0.01, False)])
def test_the_reference_is_refused_above_the_registered_line_only(excess: float, refused: bool) -> None:
    if refused:
        with pytest.raises(C.OpenShellRefusal, match="beyond the registered line"):
            C.spin_contamination(Spin(0.75 + excess), 1, refuse_above_line=True)
    else:
        assert C.spin_contamination(Spin(0.75 + excess), 1, refuse_above_line=True) == pytest.approx(0.75 + excess)


def test_a_displaced_point_returns_its_spin_without_the_line() -> None:
    assert C.spin_contamination(Spin(0.75 + 2 * LINE), 1, refuse_above_line=False) == pytest.approx(0.75 + 2 * LINE)


def test_a_triplet_is_read_against_two() -> None:
    assert C.spin_contamination(Spin(2.0 + LINE / 2), 2, refuse_above_line=True) == pytest.approx(2.0 + LINE / 2)


@pytest.mark.parametrize("bad", [dict(scf=0.0), dict(cc=-1e-9), dict(t_lambda=0.0), dict(stability_rounds=0)])
def test_thresholds_are_checked_when_built(bad: dict[str, float]) -> None:
    with pytest.raises(ValueError, match="thresholds"):
        C.Tolerances(**{**dict(scf=1e-11, cc=1e-9, cc_normt=1e-7, t_lambda=1e-8), **bad})


def test_a_pyscf_without_the_blocked_code_is_refused(scripted: type[ScriptedUHF], monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(C.importlib.util, "find_spec", lambda name: None)
    with pytest.raises(C.OpenShellRefusal, match=r"pyscf 0\.0-test has no pyscf\.cc\.uccsd_t_blocked"):
        C.require_blocked_pyscf()


# ---- with pyscf (slow): water⁺, doublet

WATER_BOHR = [("O", (0.0, 0.0, 0.2217)), ("H", (0.0, 1.4309, -0.8867)), ("H", (0.0, -1.4309, -0.8867))]


def water_cation(shift_o_z: float = 0.0, max_memory: int = 4000) -> Any:
    from pyscf import gto

    atoms = [(sym, (x, y, z + (shift_o_z if sym == "O" else 0.0))) for sym, (x, y, z) in WATER_BOHR]
    return gto.M(atom=atoms, unit="Bohr", basis="6-31g", charge=1, spin=1, verbose=0, max_memory=max_memory)


@pytest.mark.slow
def test_the_gradient_is_the_derivative_of_the_energy_on_water_cation() -> None:
    step = 2e-3
    point = C.uccsd_t_point(water_cation(), frozen=1, tolerances=TOL, is_reference=True)
    plus = C.uccsd_t_point(water_cation(+step), frozen=1, tolerances=TOL, is_reference=False)
    minus = C.uccsd_t_point(water_cation(-step), frozen=1, tolerances=TOL, is_reference=False)
    slope = (plus.energy - minus.energy) / (2 * step)
    print(f"water⁺: analytic {point.gradient[0, 2]:+.8f}, finite difference {slope:+.8f}, <S²> {point.diagnostics.s2:.4f}, "
          f"lowest orbital-Hessian eigenvalue {point.diagnostics.orbital_hessian:.4f}")
    assert point.gradient[0, 2] == pytest.approx(slope, abs=1e-6)
    assert abs(point.gradient.sum(axis=0)).max() < 1e-7                     # no net force
    assert point.diagnostics.s2 == pytest.approx(0.75, abs=0.02)
    assert point.diagnostics.orbital_hessian > 0.01                         # a well-behaved doublet, far from an instability
    assert abs(plus.diagnostics.s2 - point.diagnostics.s2) < G.REGISTERED.s2_drift
    assert point.energy == pytest.approx(point.diagnostics.e_hf + point.diagnostics.e_ccsd + point.diagnostics.e_t, abs=1e-12)


OTHER_OPEN_SHELLS = {
    "NO": dict(atoms=[("N", (0.0, 0.0, 0.0)), ("O", (0.0, 0.0, 2.1732))], charge=0, spin=1),       # 1.15 Å; 2.14.0's Krylov CPHF: 1.5e-5 off
    "triplet water": dict(atoms=WATER_BOHR, charge=0, spin=2),
}


@pytest.mark.slow
@pytest.mark.parametrize("name", list(OTHER_OPEN_SHELLS))
def test_the_gradient_is_the_derivative_of_the_energy_on_other_open_shells(name: str) -> None:
    from pyscf import gto

    spec, step = OTHER_OPEN_SHELLS[name], 1e-3
    slopes = {}

    def point(shift: float) -> C.Point:
        atoms = [(sym, (x, y, z + (shift if sym == "O" else 0.0))) for sym, (x, y, z) in spec["atoms"]]
        mol = gto.M(atom=atoms, unit="Bohr", basis="6-31g", charge=spec["charge"], spin=spec["spin"], verbose=0)
        # without the spin line: this test is about dE/dx, and NO's stable UHF sits above the line (the next test)
        return C.uccsd_t_point(mol, frozen=2 if name == "NO" else 1, tolerances=TIGHT, is_reference=False)

    reference = point(0.0)
    for h in (step, 2 * step):
        slopes[h] = (point(+h).energy - point(-h).energy) / (2 * h)
    slope = (4 * slopes[step] - slopes[2 * step]) / 3      # Richardson: NO's h² term alone is 1e-6 at 1e-3 bohr (measured 1 Dec 2026)
    oxygen = next(i for i, (sym, _) in enumerate(spec["atoms"]) if sym == "O")
    print(f"{name}: analytic {reference.gradient[oxygen, 2]:+.8f}, finite difference {slope:+.8f}, <S²> {reference.diagnostics.s2:.4f}, "
          f"lowest orbital-Hessian eigenvalue {reference.diagnostics.orbital_hessian:.4f}")
    assert reference.gradient[oxygen, 2] == pytest.approx(slope, abs=1e-6)


@pytest.mark.slow
def test_no_is_refused_as_a_reference_for_its_spin_contamination() -> None:
    from pyscf import gto

    spec = OTHER_OPEN_SHELLS["NO"]
    mol = gto.M(atom=spec["atoms"], unit="Bohr", basis="6-31g", charge=0, spin=1, verbose=0)
    with pytest.raises(C.OpenShellRefusal, match="beyond the registered line"):
        C.uccsd_t_point(mol, frozen=2, tolerances=TOL, is_reference=True)


@pytest.mark.slow
def test_the_blocked_route_gives_the_whole_array_gradient() -> None:
    from pyscf import cc, scf
    from pyscf.cc import uccsd_t_blocked

    def block_size(max_memory: int) -> int | None:
        mol = water_cation(max_memory=max_memory)
        mycc = cc.UCCSD(scf.UHF(mol).run(conv_tol=1e-11), frozen=1)
        mycc.kernel()
        return uccsd_t_blocked.block_size(mycc, mycc.t2[1])

    assert block_size(4000) is None, "water⁺ in 6-31G should fit whole at 4 GB"
    assert block_size(1) is not None, "at 1 MB the blocked route should be taken"
    whole = C.uccsd_t_point(water_cation(max_memory=4000), frozen=1, tolerances=TOL, is_reference=True)
    blocked = C.uccsd_t_point(water_cation(max_memory=1), frozen=1, tolerances=TOL, is_reference=True)
    print(f"water⁺: max |whole − blocked| = {np.abs(whole.gradient - blocked.gradient).max():.1e}")
    assert np.abs(whole.gradient - blocked.gradient).max() < 1e-9
    assert whole.energy == pytest.approx(blocked.energy, abs=1e-10)


@pytest.mark.slow
def test_an_unconverged_uccsd_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    from pyscf import cc

    monkeypatch.setattr(cc.uccsd.UCCSD, "max_cycle", 2)
    with pytest.raises(C.OpenShellRefusal, match="UCCSD not converged"):
        C.uccsd_t_point(water_cation(), frozen=1, tolerances=TOL, is_reference=True)
