"""The open-shell CCSD(T) point: its refusals and its residual on scripted stand-ins (no pyscf needed), and with pyscf on water⁺, NO
and triplet water (slow; run in WSL on a pyscf build that has the blocked open-shell (T) code): the gradient against finite
differences of its own energy, the blocked route against the whole-array route, the diagnostics and the refusals of real solves."""
from __future__ import annotations

import dataclasses
import sys
import types
from pathlib import Path
from typing import Any

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "probes"))
import open_shell_anchor_gate as G
import open_shell_cc as C

TOL = C.Tolerances(scf=1e-11, cc=1e-9, cc_normt=1e-7, t_lambda=1e-8)
TIGHT = C.Tolerances(scf=1e-12, cc=1e-10, cc_normt=1e-8, t_lambda=1e-8)   # a derivative test needs energies below its own line
LINE = G.REGISTERED.s2_excess


class ScriptedUHF:
    """A UHF stand-in: `stable` answers the stability checks in turn, `converged_after` says whether each kernel call converges."""

    def __init__(self, stable: list[bool], converged_after: list[bool] | None = None) -> None:
        self.stable, self.converged_after = iter(stable), iter(converged_after or [True] * (len(stable) + 1))
        self.conv_tol, self.converged, self.mo_occ, self.kernels = None, False, "occ", []
        self.scf_summary: dict[str, dict[str, np.ndarray]] = {}

    def kernel(self, dm0: Any = None) -> float:
        self.kernels.append(dm0)
        self.converged = next(self.converged_after)
        return -1.0

    def stability(self, return_status: bool = False) -> tuple[str, None, bool, None]:
        if not return_status:
            raise AssertionError("the status must be asked for")
        stable = next(self.stable)
        self.scf_summary["stability_eigenvalue"] = {"internal": np.array([0.5, 0.031 if stable else -0.2, 0.7])}
        return "rotated", None, stable, None

    def make_rdm1(self, orbitals: str, occupations: str) -> tuple[str, str]:
        return orbitals, occupations


@pytest.fixture
def fake_pyscf(monkeypatch: pytest.MonkeyPatch) -> types.ModuleType:
    """A `pyscf` whose scf.UHF hands out the stand-in set as `fake.next_uhf`; gone again after the test."""
    fake = types.ModuleType("pyscf")
    fake.__version__ = "0.0-test"
    fake.scf = types.SimpleNamespace(UHF=lambda mol: fake.next_uhf)
    monkeypatch.setitem(sys.modules, "pyscf", fake)
    return fake


@pytest.mark.parametrize(("script", "restarts"), [([True], 0), ([False, True], 1), ([False, False, False, True], 3)])
def test_a_uhf_is_restarted_along_its_instability_until_stable(fake_pyscf: types.ModuleType, script: list[bool], restarts: int) -> None:
    fake_pyscf.next_uhf = ScriptedUHF(script)
    mf, took, lowest = C.stable_uhf("mol", TOL)
    assert took == restarts
    assert lowest == pytest.approx(0.031), "the smallest of the eigenvalues pyscf leaves, whatever their order"
    assert mf.conv_tol == TOL.scf
    assert mf.kernels == [None] + [("rotated", "occ")] * restarts


def test_the_last_restart_is_checked_before_the_refusal(fake_pyscf: types.ModuleType) -> None:
    fake_pyscf.next_uhf = ScriptedUHF([False] * (TOL.stability_rounds + 1))
    with pytest.raises(C.OpenShellRefusal, match="still internally unstable after 3"):
        C.stable_uhf("mol", TOL)
    assert len(fake_pyscf.next_uhf.kernels) == 1 + TOL.stability_rounds


def test_an_unconverged_uhf_is_refused_before_its_stability_is_asked(fake_pyscf: types.ModuleType) -> None:
    fake_pyscf.next_uhf = ScriptedUHF([], converged_after=[False])
    with pytest.raises(C.OpenShellRefusal, match=r"UHF not converged to 1e-11 \(after 0"):
        C.stable_uhf("mol", TOL)


def test_a_restart_that_does_not_converge_is_refused(fake_pyscf: types.ModuleType) -> None:
    fake_pyscf.next_uhf = ScriptedUHF([False, True], converged_after=[True, False])
    with pytest.raises(C.OpenShellRefusal, match=r"UHF not converged to 1e-11 \(after 1"):
        C.stable_uhf("mol", TOL)


class Spin:
    def __init__(self, s2: float) -> None:
        self.s2 = s2

    def spin_square(self) -> tuple[float, float]:
        return self.s2, 2.0


@pytest.mark.parametrize(("excess", "refused"), [(LINE - 1e-9, False), (LINE + 1e-6, True), (-0.005, False)])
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


GOOD_THRESHOLDS = dict(scf=1e-11, cc=1e-9, cc_normt=1e-7, t_lambda=1e-8)


@pytest.mark.parametrize("bad", [dict(scf=0.0), dict(cc=-1e-9), dict(t_lambda=float("nan")), dict(cc_normt=2.0), dict(scf=1),
                                 dict(stability_rounds=0), dict(stability_rounds=2.5), dict(stability_rounds=True)])
def test_thresholds_are_checked_when_built(bad: dict[str, Any]) -> None:
    with pytest.raises(ValueError, match="thresholds"):
        C.Tolerances(**{**GOOD_THRESHOLDS, **bad})


def stub_mol(spin: int = 1, symmetry: bool = False) -> types.SimpleNamespace:
    return types.SimpleNamespace(spin=spin, symmetry=symmetry)


def test_a_closed_shell_is_refused_before_anything_is_computed(fake_pyscf: types.ModuleType) -> None:
    with pytest.raises(C.OpenShellRefusal, match="2S = 0"):
        C.uccsd_t_point(stub_mol(spin=0), frozen=1, tolerances=TOL, is_reference=True)


def test_point_group_symmetry_is_refused(fake_pyscf: types.ModuleType) -> None:
    with pytest.raises(C.OpenShellRefusal, match="symmetry=False"):
        C.require_open_shell(stub_mol(symmetry=True))


def test_a_pyscf_without_the_blocked_code_is_refused(fake_pyscf: types.ModuleType, monkeypatch: pytest.MonkeyPatch) -> None:
    import importlib.util

    monkeypatch.setattr(importlib.util, "find_spec", lambda name: None)
    with pytest.raises(C.OpenShellRefusal, match=r"pyscf 0\.0-test has no pyscf\.cc\.uccsd_t_blocked"):
        C.require_open_shell(stub_mol())


# ---- the orbital-response residual

RESPONSE = dict(mo_energy=(np.array([-1.0, 0.5, 1.5]), np.array([-0.8, 0.9])), mo_occ=(np.array([1, 0, 0]), np.array([1, 0])))
COUPLING = np.array([[0.20, 0.05, 0.01], [0.05, 0.30, 0.02], [0.01, 0.02, 0.10]])
H1 = (np.array([[0.3], [-0.2]]), np.array([[0.4]]))                  # (virtual, occupied) per spin: 2 + 1 unknowns


def fvind(x: np.ndarray) -> np.ndarray:
    return (COUPLING @ x.reshape(-1)).reshape(1, -1)


def exact_response() -> np.ndarray:
    gaps = np.array([1.5, 2.5, 1.7])
    return np.linalg.solve(np.eye(3) + COUPLING / gaps[:, None], -np.array([0.3, -0.2, 0.4]) / gaps)


def as_mo1(x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    return x[:2].reshape(2, 1), x[2:].reshape(1, 1)


def test_the_residual_is_zero_for_the_solution_and_the_error_norm_otherwise() -> None:
    x = exact_response()
    assert C.response_residual(fvind, RESPONSE["mo_energy"], RESPONSE["mo_occ"], H1, as_mo1(x)) < 1e-15
    shift = np.array([1e-3, 0.0, 0.0])
    expected = np.linalg.norm(shift + (COUPLING @ shift) / np.array([1.5, 2.5, 1.7]))
    assert C.response_residual(fvind, RESPONSE["mo_energy"], RESPONSE["mo_occ"], H1, as_mo1(x + shift)) == pytest.approx(expected, rel=1e-10)


@pytest.fixture
def fake_ucphf(fake_pyscf: types.ModuleType, monkeypatch: pytest.MonkeyPatch) -> types.ModuleType:
    module = types.ModuleType("pyscf.scf.ucphf")
    module.solve = lambda fvind, mo_energy, mo_occ, h1, **options: (as_mo1(exact_response() + options.get("error", 0.0)), None)
    package = types.ModuleType("pyscf.scf")
    package.ucphf = module
    monkeypatch.setitem(sys.modules, "pyscf.scf", package)
    monkeypatch.setitem(sys.modules, "pyscf.scf.ucphf", module)
    fake_pyscf.scf = package
    return module


def test_every_solve_inside_the_block_is_measured_and_the_solver_put_back(fake_ucphf: types.ModuleType) -> None:
    original = fake_ucphf.solve
    with C.response_residuals() as found:
        assert fake_ucphf.solve is not original
        mo1, e1 = fake_ucphf.solve(fvind, RESPONSE["mo_energy"], RESPONSE["mo_occ"], H1, max_cycle=30)
        fake_ucphf.solve(fvind, RESPONSE["mo_energy"], RESPONSE["mo_occ"], H1, error=1e-4)
    assert fake_ucphf.solve is original
    assert e1 is None
    assert np.allclose(np.hstack([part.ravel() for part in mo1]), exact_response())
    assert found[0] < 1e-15
    assert found[1] > 5e-5


def test_the_solver_is_put_back_when_the_block_fails(fake_ucphf: types.ModuleType) -> None:
    original = fake_ucphf.solve
    with pytest.raises(RuntimeError, match="boom"), C.response_residuals():
        raise RuntimeError("boom")
    assert fake_ucphf.solve is original


@pytest.mark.parametrize("options", [dict(s1=np.zeros(3)), dict(level_shift=0.1)])
def test_a_call_the_residual_is_not_written_for_is_refused(fake_ucphf: types.ModuleType, options: dict[str, Any]) -> None:
    with C.response_residuals(), pytest.raises(NotImplementedError, match="no first-order overlap, no level shift"):
        fake_ucphf.solve(fvind, RESPONSE["mo_energy"], RESPONSE["mo_occ"], H1, **options)


# ---- the relaxed dipole's capture

class RecordedUHF:
    """A stand-in with a two-function basis: one charge at the origin, two electrons; get_veff gives back what it got."""

    def __init__(self) -> None:
        self.mol = types.SimpleNamespace(nao=2, intor=lambda name, comp: np.array([np.diag([0.5, 1.5]), np.zeros((2, 2)), np.eye(2)]),
                                         atom_charges=lambda: np.array([2.0]), atom_coords=lambda: np.array([[1.0, 0.0, 0.0]]))

    def get_veff(self, mol: Any, dm: Any = None) -> Any:
        return ("veff of", dm)

    def make_rdm1(self) -> tuple[np.ndarray, np.ndarray]:
        return np.diag([1.0, 0.0]), np.diag([1.0, 0.0])


def test_only_per_spin_densities_are_kept_and_get_veff_is_put_back() -> None:
    mf = RecordedUHF()
    stacked = np.arange(8.0).reshape(2, 2, 2)
    with C.spin_densities_given_to_veff(mf) as seen:
        assert mf.get_veff(mf.mol, stacked)[1] is stacked
        mf.get_veff(mf.mol, np.eye(2))                                        # one density, not a pair: not the gradient's call
        mf.get_veff(mf.mol)
        mf.get_veff(mf.mol, 2 * stacked)
    assert [float(d.sum()) for d in seen] == [28.0, 56.0]
    assert "get_veff" not in vars(mf), "the object is as it was: no attribute left over its method"
    with pytest.raises(RuntimeError, match="boom"), C.spin_densities_given_to_veff(mf):
        raise RuntimeError("boom")
    assert "get_veff" not in vars(mf)
    mf.get_veff = own = lambda mol, dm=None: None                           # an object that had its own: that one comes back
    with C.spin_densities_given_to_veff(mf):
        assert mf.get_veff is not own
    assert mf.get_veff is own


def test_the_dipole_is_nuclei_minus_electrons_with_half_the_symmetrised_correlation() -> None:
    correlation = np.array([np.diag([-0.2, 0.2]), np.diag([-0.4, 0.4])])      # D + Dᵀ per spin: 0.3 electron moved to the second function
    dipole = C.relaxed_dipole(RecordedUHF(), correlation)
    assert dipole == pytest.approx([2.0 * 1.0 - (1.7 * 0.5 + 0.3 * 1.5), 0.0, -2.0])


# ---- with pyscf (slow)

@pytest.fixture
def needs_pull_request_3548() -> None:
    """The tests on real pyscf that run the open-shell (T) need pyscf's blocked code, in no release yet (TASKS 233)."""
    missing = C.blocked_open_shell_t_missing()
    if missing is not None:
        pytest.skip(f"{missing} (TASKS 233)")


WATER_BOHR = [("O", (0.0, 0.0, 0.2217)), ("H", (0.0, 1.4309, -0.8867)), ("H", (0.0, -1.4309, -0.8867))]
OPEN_SHELLS = {
    "water⁺": dict(atoms=WATER_BOHR, charge=1, spin=1, frozen=1),
    "NO": dict(atoms=[("N", (0.0, 0.0, 0.0)), ("O", (0.0, 0.0, 2.1732))], charge=0, spin=1, frozen=2),   # 1.15 Å; pyscf 2.14.0: 1.5e-5 off
    "triplet water": dict(atoms=WATER_BOHR, charge=0, spin=2, frozen=1),
}


def molecule(name: str, shift_o_z: float = 0.0, max_memory: int = 4000) -> Any:
    from pyscf import gto

    spec = OPEN_SHELLS[name]
    atoms = [(sym, (x, y, z + (shift_o_z if sym == "O" else 0.0))) for sym, (x, y, z) in spec["atoms"]]
    return gto.M(atom=atoms, unit="Bohr", basis="6-31g", charge=spec["charge"], spin=spec["spin"], verbose=0, max_memory=max_memory)


@pytest.mark.slow
@pytest.mark.usefixtures("needs_pull_request_3548")
@pytest.mark.parametrize("name", list(OPEN_SHELLS))
def test_the_gradient_is_the_derivative_of_the_energy(name: str) -> None:
    """Central differences at 1e-3 and 2e-3 bohr, extrapolated (Richardson): at 1e-3 alone NO's h² term leaves 1.1e-6, which is above
    this test's own line; the two steps' errors stand as 4.3 to 1, so it is truncation. Without the spin line: NO is above it."""
    frozen, step = OPEN_SHELLS[name]["frozen"], 1e-3

    def energy(shift: float) -> float:
        return C.uccsd_t_point(molecule(name, shift), frozen, TIGHT, is_reference=False).energy

    reference = C.uccsd_t_point(molecule(name), frozen, TIGHT, is_reference=False)
    slopes = {h: (energy(+h) - energy(-h)) / (2 * h) for h in (step, 2 * step)}
    slope = (4 * slopes[step] - slopes[2 * step]) / 3
    oxygen = next(i for i, (sym, _) in enumerate(OPEN_SHELLS[name]["atoms"]) if sym == "O")
    d = reference.diagnostics
    print(f"{name}: analytic {reference.gradient[oxygen, 2]:+.8f}, finite difference {slope:+.8f}, <S²> {d.s2:.4f}, "
          f"lowest orbital-Hessian eigenvalue {d.orbital_hessian_lowest:.4f}, orbital-response residual {d.cphf_residual:.1e}")
    assert reference.gradient[oxygen, 2] == pytest.approx(slope, abs=1e-6)
    assert abs(reference.gradient.sum(axis=0)).max() < 1e-6                 # no net force
    assert reference.energy == pytest.approx(d.e_hf + d.e_ccsd + d.e_t, abs=1e-12)
    assert 0 <= d.cphf_residual <= G.REGISTERED.cphf_residual


@pytest.mark.slow
@pytest.mark.usefixtures("needs_pull_request_3548")
def test_the_diagnostics_of_a_well_behaved_doublet_and_of_no() -> None:
    water = C.uccsd_t_point(molecule("water⁺"), 1, TOL, is_reference=True).diagnostics
    assert water.s2 == pytest.approx(0.7553, abs=2e-4)
    assert water.orbital_hessian_lowest == pytest.approx(0.1473, abs=2e-4)   # far from an instability
    assert set(water.as_record()) == {"s2", "orbital_hessian_lowest", "cphf_residual", "stability_rounds", "e_hf", "e_ccsd", "e_t",
                                      "seconds_lambda", "seconds_gradient"}
    with pytest.raises(C.OpenShellRefusal, match="beyond the registered line"):
        C.uccsd_t_point(molecule("NO"), 2, TOL, is_reference=True)
    no = C.uccsd_t_point(molecule("NO"), 2, TOL, is_reference=False).diagnostics
    assert abs(no.orbital_hessian_lowest) < 1e-3, "NO's degenerate Π state: a rotation between its components costs nothing"


@pytest.mark.slow
@pytest.mark.usefixtures("needs_pull_request_3548")
def test_the_blocked_route_gives_the_whole_array_gradient() -> None:
    from pyscf import cc, scf
    from pyscf.cc import uccsd_t_blocked

    def block_size(max_memory: int) -> int | None:
        mycc = cc.UCCSD(scf.UHF(molecule("water⁺", max_memory=max_memory)).run(conv_tol=1e-11), frozen=1)
        mycc.kernel()
        return uccsd_t_blocked.block_size(mycc, mycc.t2[1])

    assert block_size(4000) is None, "water⁺ in 6-31G should fit whole at 4 GB"
    assert block_size(1) is not None, "at 1 MB the blocked route should be taken"
    whole = C.uccsd_t_point(molecule("water⁺", max_memory=4000), 1, TOL, is_reference=True)
    blocked = C.uccsd_t_point(molecule("water⁺", max_memory=1), 1, TOL, is_reference=True)
    print(f"water⁺: max |whole − blocked| = {np.abs(whole.gradient - blocked.gradient).max():.1e}")
    assert np.abs(whole.gradient - blocked.gradient).max() < 1e-9
    assert whole.energy == pytest.approx(blocked.energy, abs=1e-10)


@pytest.mark.slow
@pytest.mark.usefixtures("needs_pull_request_3548")
def test_an_unconverged_uccsd_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    from pyscf import cc

    monkeypatch.setattr(cc.uccsd.UCCSD, "max_cycle", 2)
    with pytest.raises(C.OpenShellRefusal, match="UCCSD not converged"):
        C.uccsd_t_point(molecule("water⁺"), 1, TOL, is_reference=True)


@pytest.mark.slow
@pytest.mark.usefixtures("needs_pull_request_3548")
def test_an_unconverged_t_lambda_is_refused_and_its_threshold_is_the_runs(monkeypatch: pytest.MonkeyPatch) -> None:
    from pyscf.cc import uccsd_t_lambda

    asked = {}

    def stalled(mycc: Any, eris: Any, t1: Any, t2: Any, **options: Any) -> tuple[bool, Any, Any]:
        asked.update(options)
        return False, t1, t2

    monkeypatch.setattr(uccsd_t_lambda, "kernel", stalled)
    with pytest.raises(C.OpenShellRefusal, match=r"UCCSD\(T\) lambda not converged to 1e-08"):
        C.uccsd_t_point(molecule("water⁺"), 1, TOL, is_reference=True)
    assert asked["tol"] == TOL.t_lambda


@pytest.mark.slow
@pytest.mark.usefixtures("needs_pull_request_3548")
def test_a_response_residual_above_its_line_is_refused_and_the_solver_put_back(monkeypatch: pytest.MonkeyPatch) -> None:
    """water⁺'s solve ends at 5e-9 (pyscf warns: 1e-9 was asked); with the line below that, the point is refused. pyscf itself
    raises when the solver runs out of cycles, so only this quiet case needs our refusal."""
    from pyscf.scf import ucphf

    solve = ucphf.solve
    monkeypatch.setattr(C, "REGISTERED", dataclasses.replace(G.REGISTERED, cphf_residual=1e-12))
    with pytest.raises(C.OpenShellRefusal, match=r"orbital-response solve stopped at a residual of [45]\."):
        C.uccsd_t_point(molecule("water⁺"), 1, TOL, is_reference=True)
    assert ucphf.solve is solve


def ccsd_t_energy_in_field(name: str, field: np.ndarray) -> float:
    """The UCCSD(T) energy with H' = −μ·F on electrons and nuclei, by pyscf alone: the dipole's independent route."""
    from pyscf import cc, scf

    mol = molecule(name)
    mf = scf.UHF(mol)
    mf.conv_tol = 1e-12
    core = scf.hf.get_hcore(mol) + np.einsum("x,xij->ij", field, mol.intor("int1e_r", comp=3))
    mf.get_hcore = lambda *args, **options: core
    mf.kernel()
    mycc = cc.UCCSD(mf, frozen=OPEN_SHELLS[name]["frozen"])
    mycc.conv_tol, mycc.conv_tol_normt, mycc.max_cycle = 1e-11, 1e-9, 200
    eris = mycc.ao2mo()
    correlation = mycc.kernel(eris=eris)[0]
    return float(mf.e_tot + correlation + mycc.ccsd_t(eris=eris) - np.einsum("a,ax,x->", mol.atom_charges(), mol.atom_coords(), field))


@pytest.mark.slow
@pytest.mark.usefixtures("needs_pull_request_3548")
@pytest.mark.parametrize("name", ["water⁺", "triplet water"])
def test_the_dipole_is_the_field_derivative_of_the_energy(name: str) -> None:
    dipole = C.uccsd_t_point(molecule(name), OPEN_SHELLS[name]["frozen"], TIGHT, is_reference=False).dipole
    z = np.array([0.0, 0.0, 1.0])
    slopes = {f: (ccsd_t_energy_in_field(name, f * z) - ccsd_t_energy_in_field(name, -f * z)) / (2 * f) for f in (1e-4, 2e-4)}
    numeric = -(4 * slopes[1e-4] - slopes[2e-4]) / 3
    print(f"{name}: dipole along z from the gradient's density {dipole[2]:+.8f}, from the field derivative {numeric:+.8f}")
    assert dipole[2] == pytest.approx(numeric, abs=1e-6)
    assert abs(dipole[0]) < 1e-8 and abs(dipole[1]) < 1e-8                  # the molecule lies in the yz plane, symmetric in y
    assert abs(dipole[2]) > 0.05, "a dipole of zero would make the comparison empty"


@pytest.mark.slow
@pytest.mark.usefixtures("needs_pull_request_3548")
def test_every_component_of_the_dipole_on_a_molecule_without_symmetry() -> None:
    """Water⁺ with one hydrogen pulled out of the plane and stretched (C1): three non-zero components, all against the field."""
    from pyscf import cc, gto, scf

    atoms = [("O", (0.0, 0.0, 0.2217)), ("H", (0.35, 1.5309, -0.8867)), ("H", (0.0, -1.4309, -0.8867))]
    mol = gto.M(atom=atoms, unit="Bohr", basis="6-31g", charge=1, spin=1, verbose=0)
    dipole = C.uccsd_t_point(mol, 1, TIGHT, is_reference=False).dipole

    def energy(field: np.ndarray) -> float:
        mf = scf.UHF(mol)
        mf.conv_tol = 1e-12
        core = scf.hf.get_hcore(mol) + np.einsum("x,xij->ij", field, mol.intor("int1e_r", comp=3))
        mf.get_hcore = lambda *args, **options: core
        mf.kernel()
        mycc = cc.UCCSD(mf, frozen=1)
        mycc.conv_tol, mycc.conv_tol_normt, mycc.max_cycle = 1e-11, 1e-9, 200
        eris = mycc.ao2mo()
        return float(mf.e_tot + mycc.kernel(eris=eris)[0] + mycc.ccsd_t(eris=eris)
                     - np.einsum("a,ax,x->", mol.atom_charges(), mol.atom_coords(), field))

    numeric = np.zeros(3)
    for axis in range(3):
        unit = np.eye(3)[axis]
        slopes = {f: (energy(f * unit) - energy(-f * unit)) / (2 * f) for f in (1e-4, 2e-4)}
        numeric[axis] = -(4 * slopes[1e-4] - slopes[2e-4]) / 3
    print(f"C1 water⁺: dipole from the gradient's density {np.round(dipole, 7)}, from the field derivative {np.round(numeric, 7)}")
    assert np.abs(numeric).min() > 0.01, "every component is to be a real comparison"
    assert dipole == pytest.approx(numeric, abs=1e-6)
