"""The second route of the open-shell recipe (rule S1): which modes, the step and its cap, the frequency from three energies — on
a model surface whose answer is known — its ties to the anchor's Hessian, the energies kept between runs, the record it leaves,
and (slow, with pyscf) the ROHF-CCSD(T) energy against pyscf's own plain call and UHF against ROHF on water⁺."""
from __future__ import annotations

import json
import sys
import types
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "probes"))
import open_shell_anchor_gate as G
import open_shell_cc as C
import open_shell_second_route as R
from qc_common import AMU2AU, HARTREE2CM

WATER = {"symbols": ["O", "H", "H"], "coords_bohr": [[0.0, 0.0, 0.2217], [0.0, 1.4309, -0.8867], [0.0, -1.4309, -0.8867]],
         "masses_amu": [15.995, 1.008, 1.008]}
X0, MASSES = np.array(WATER["coords_bohr"]), np.array(WATER["masses_amu"])
PAIRS = ((0, 1, 0.55), (0, 2, 0.55), (1, 2, 0.12))
SETTINGS = R.Settings()
MOLECULE = R.Molecule(WATER["symbols"], X0, MASSES, 1, 1, "cc-pvdz", 1)


def springs(x: np.ndarray, stiffness: float = 1.0) -> float:
    """Harmonic springs between water's atoms, at rest in the reference geometry."""
    return sum(0.5 * stiffness * k * (np.linalg.norm(x[i] - x[j]) - np.linalg.norm(X0[i] - X0[j])) ** 2 for i, j, k in PAIRS)


def spring_hessian() -> np.ndarray:
    """The springs' Cartesian Hessian, analytic: at rest a spring gives k·u uᵀ along its bond direction u."""
    hessian = np.zeros((9, 9))
    for i, j, k in PAIRS:
        u = (X0[i] - X0[j]) / np.linalg.norm(X0[i] - X0[j])
        block = k * np.outer(u, u)
        for a, b, sign in ((i, i, 1), (j, j, 1), (i, j, -1), (j, i, -1)):
            hessian[3 * a:3 * a + 3, 3 * b:3 * b + 3] += sign * block
    return hessian


def independent_frequencies() -> np.ndarray:
    """The springs' three frequencies without the code under test: the mass-weighted Hessian's three largest eigenvalues."""
    root = np.sqrt(np.repeat(MASSES * AMU2AU, 3))
    return np.sqrt(np.linalg.eigvalsh(spring_hessian() / np.outer(root, root))[-3:]) * HARTREE2CM


@pytest.mark.parametrize(("n_vibrations", "n_modes", "expected"), [
    (30, 6, [0, 6, 12, 17, 23, 29]), (6, 6, [0, 1, 2, 3, 4, 5]), (3, 6, [0, 1, 2]), (48, 1, [0]), (7, 6, [0, 1, 2, 4, 5, 6]),
])
def test_the_modes_are_evenly_spaced_with_the_ends_or_all_of_them(n_vibrations: int, n_modes: int, expected: list[int]) -> None:
    assert R.chosen_modes(n_vibrations, n_modes) == expected


def test_the_vibrations_are_the_three_an_independent_diagonalisation_gives() -> None:
    omegas, modes = R.vibrations(spring_hessian(), MASSES, X0)
    assert omegas == pytest.approx(independent_frequencies(), rel=1e-9)
    assert np.allclose(modes.T @ modes, np.eye(3), atol=1e-10)


def test_a_soft_real_mode_is_kept_and_an_imaginary_or_missing_one_refused() -> None:
    soft_pairs = spring_hessian() * 1e-6                                       # every frequency a thousandth: 1 to 4 cm⁻¹
    assert R.vibrations(soft_pairs, MASSES, X0)[0].shape == (3,)
    with pytest.raises(ValueError, match="imaginary frequency"):
        R.vibrations(-spring_hessian(), MASSES, X0)
    with pytest.raises(ValueError, match="vibrations above"):
        R.vibrations(np.zeros((9, 9)), MASSES, X0)


def test_the_step_holds_the_asked_energy_and_the_three_energies_give_the_frequency_back() -> None:
    omegas, modes = R.vibrations(spring_hessian(), MASSES, X0)
    for index in range(3):
        delta = R.step(omegas[index], modes[:, index], MASSES, SETTINGS)
        plus, minus = R.displaced(X0, MASSES, modes[:, index], delta)
        assert springs(plus) == pytest.approx(SETTINGS.energy_change, rel=2e-2), "½ω²δ², up to the springs' anharmonicity"
        assert np.allclose(plus + minus, 2 * X0)
        # the springs are harmonic in the distances, not in Cartesian steps: a few 1e-4 of anharmonicity is the model's own
        assert R.frequency(0.0, springs(plus), springs(minus), delta) == pytest.approx(independent_frequencies()[index], rel=5e-4)


def test_a_soft_modes_step_is_capped_by_the_largest_shift_of_an_atom() -> None:
    omegas, modes = R.vibrations(spring_hessian(), MASSES, X0)
    delta = R.step(5.0, modes[:, 0], MASSES, SETTINGS)                          # as if the mode were at 5 cm⁻¹
    plus, _ = R.displaced(X0, MASSES, modes[:, 0], delta)
    assert np.linalg.norm(plus - X0, axis=1).max() == pytest.approx(SETTINGS.max_shift)
    free = R.step(omegas[0], modes[:, 0], MASSES, SETTINGS)
    assert np.linalg.norm(R.displaced(X0, MASSES, modes[:, 0], free)[0] - X0, axis=1).max() < SETTINGS.max_shift


def test_a_curvature_that_is_not_positive_is_refused() -> None:
    with pytest.raises(ValueError, match="not a minimum on this surface"):
        R.frequency(0.0, -1e-6, -1e-6, 0.1)
    with pytest.raises(ValueError, match="not a minimum on this surface"):
        R.frequency(0.0, float("nan"), 1e-6, 0.1)


def model_energies(coords: np.ndarray) -> dict[str, float]:
    return {"uhf": springs(coords), "rohf": springs(coords, stiffness=0.98)}


def test_the_route_reads_a_softer_second_surface_as_lower_frequencies_and_keeps_its_energies() -> None:
    labels = []

    def energy_at(label: str, coords: np.ndarray) -> dict[str, float]:
        labels.append(label)
        return model_energies(coords)

    rows = R.second_route(MOLECULE, spring_hessian(), SETTINGS, energy_at)
    assert labels == ["reference", "mode0_p", "mode0_m", "mode1_p", "mode1_m", "mode2_p", "mode2_m"]
    for row, omega in zip(rows, independent_frequencies(), strict=True):
        assert row["omega_hessian"] == pytest.approx(omega, rel=1e-9)
        assert row["omega_uhf"] == pytest.approx(omega, rel=5e-4)
        assert row["omega_rohf"] == pytest.approx(row["omega_uhf"] * np.sqrt(0.98), rel=1e-6)
        assert row["energies_uhf"][0] == 0.0 and len(row["energies_rohf"]) == 3


def test_a_route_off_the_anchors_surface_is_refused() -> None:
    rows = R.second_route(MOLECULE, spring_hessian(), SETTINGS, lambda label, coords: model_energies(coords))
    R.require_the_anchors_surface(rows, -76.0, -76.0 + 5e-8)
    with pytest.raises(ValueError, match="is not the Hessian file's"):
        R.require_the_anchors_surface(rows, -76.0, -76.0 + 5e-7)
    shifted = [{**rows[0], "omega_uhf": rows[0]["omega_hessian"] + G.REGISTERED.rohf_shift + 0.1}, *rows[1:]]
    with pytest.raises(ValueError, match=r"not the Hessian's for mode 0 \(\+2\.10"):
        R.require_the_anchors_surface(shifted, -76.0, -76.0)


def test_energies_are_kept_as_they_arrive_and_not_computed_again(tmp_path: Path) -> None:
    path, asked = tmp_path / R.ENERGIES_FILE, []

    def compute(coords: np.ndarray) -> dict[str, float]:
        asked.append(coords.copy())
        return model_energies(coords)

    first = R.kept(path, compute)
    assert first("reference", X0) == model_energies(X0)
    assert json.loads(path.read_text(encoding="utf-8"))["reference"]["uhf"] == 0.0, "on disk before the next point is asked"
    again = R.kept(path, compute)                                               # a later run of the script
    assert again("reference", X0) == model_energies(X0) and len(asked) == 1
    with pytest.raises(ValueError, match="at another geometry"):
        again("reference", X0 + 0.01)


def test_the_modes_go_into_the_record_in_the_read_rules_form() -> None:
    rows = [{"mode": 4, "omega_hessian": 800.0, "delta": 1.0, "omega_uhf": 801.0, "omega_rohf": 799.5, "energies_uhf": [0.0, 1.0, 1.0]}]
    record = {"two_s": 1, "rohf_modes": [], "kept": "as it was"}
    updated = R.into_record(record, rows)
    assert updated == {"two_s": 1, "kept": "as it was", "rohf_modes": [{"mode": 4, "omega_uhf": 801.0, "omega_rohf": 799.5}]}
    assert record["rohf_modes"] == [], "the given record is not changed"
    assert set(updated["rohf_modes"][0]) == G.MODE_KEYS


@pytest.mark.parametrize("bad", [dict(n_modes=0), dict(n_modes=2.5), dict(n_modes=True), dict(energy_change=0.0), dict(energy_change=1e-2),
                                 dict(energy_change=float("nan")), dict(max_shift=0.0), dict(max_shift=0.5)])
def test_settings_are_checked_when_built(bad: dict[str, float]) -> None:
    with pytest.raises(ValueError, match=r"second route|energy change|largest shift"):
        R.Settings(**bad)


def test_the_fock_blocks_off_diagonal_is_found_in_either_spin_and_either_block() -> None:
    diagonal = np.diag([-1.0, -0.5, 0.3, 0.9])
    assert R.fock_off_diagonal(types.SimpleNamespace(focka=diagonal, fockb=diagonal), (2, 1)) == 0.0
    occupied_virtual = diagonal.copy()
    occupied_virtual[0, 3] = occupied_virtual[3, 0] = 0.2                       # between the blocks: canonical UHF has none, ROHF may
    assert R.fock_off_diagonal(types.SimpleNamespace(focka=occupied_virtual, fockb=diagonal), (2, 1)) == 0.0
    for spin, (row, column) in (("focka", (0, 1)), ("focka", (2, 3)), ("fockb", (1, 2)), ("fockb", (2, 3))):
        rotated = diagonal.copy()
        rotated[row, column] = rotated[column, row] = 0.22
        fock = {"focka": diagonal, "fockb": diagonal, spin: rotated}
        assert R.fock_off_diagonal(types.SimpleNamespace(**fock), (2, 1)) == pytest.approx(0.22), (spin, row, column)


def run_folder(tmp_path: Path, status: str = "VALID", spin: int = 1, coords: np.ndarray = X0) -> tuple[Path, Path]:
    geometry = tmp_path / "geometry.json"
    geometry.write_text(json.dumps(WATER), encoding="utf-8")
    out = tmp_path / "out"
    out.mkdir()
    np.savez(out / R.HESSIAN_FILE, H_raw=spring_hessian(), status=status, spin=spin, charge=1, coords_bohr=coords, basis="cc-pvdz", frozen=1,
             energy=-76.0)
    (out / R.RECORD_FILE).write_text(json.dumps({"two_s": 1, "rohf_modes": []}), encoding="utf-8")
    return geometry, out


def test_the_anchors_files_give_the_molecule_the_level_and_the_reference_energy(tmp_path: Path) -> None:
    molecule, hessian, energy, record = R.load(*run_folder(tmp_path))
    assert (molecule.charge, molecule.two_s, molecule.basis, molecule.frozen, energy) == (1, 1, "cc-pvdz", 1, -76.0)
    assert hessian.shape == (9, 9) and record == {"two_s": 1, "rohf_modes": []}


@pytest.mark.parametrize(("changes", "problem"), [
    (dict(status="IMAGINARY"), "not a VALID open-shell Hessian"),
    (dict(spin=0), "not a VALID open-shell Hessian"),
    (dict(coords=X0 + 0.01), "is not the geometry of"),
    (dict(coords=X0[:2]), "is not the geometry of"),
])
def test_a_folder_that_is_not_this_anchors_sound_hessian_is_refused(tmp_path: Path, changes: dict, problem: str) -> None:
    with pytest.raises(ValueError, match=problem):
        R.load(*run_folder(tmp_path, **changes))


def test_a_record_is_written_through_a_temporary_file(tmp_path: Path) -> None:
    target = tmp_path / "record.json"
    target.write_text("old", encoding="utf-8")
    R.write_atomic(target, {"a": 1})
    assert json.loads(target.read_text(encoding="utf-8")) == {"a": 1}
    assert [p.name for p in tmp_path.iterdir()] == ["record.json"], "no temporary file is left"


# ---- with pyscf (slow): water⁺, 6-31G

def water_rohf() -> object:
    from pyscf import gto, scf

    mol = gto.M(atom=list(zip(WATER["symbols"], WATER["coords_bohr"], strict=True)), unit="Bohr", basis="6-31g", charge=1, spin=1, verbose=0)
    return scf.ROHF(mol).run(conv_tol=1e-12)


@pytest.fixture
def needs_pull_request_3651() -> None:
    """The ROHF route's (T) needs pyscf to rotate ROHF orbitals to semicanonical ones in `UCCSD.kernel()`, in no release yet (TASKS 233)."""
    from pyscf import cc

    if not hasattr(cc.uccsd.UCCSD, "semicanonical"):
        pytest.skip("this pyscf does not rotate ROHF orbitals to semicanonical ones in UCCSD.kernel(): pull request 3651 (TASKS 233)")


@pytest.mark.slow
@pytest.mark.usefixtures("needs_pull_request_3651")
def test_the_rohf_energy_is_pyscfs_own_semicanonical_one_and_not_the_unrotated_one() -> None:
    """The fault this pins (found by an independent review, 1 Dec 2026): integrals built before `kernel()` and handed to it keep
    pyscf from rotating the ROHF orbitals, and the (T) is then 6e-7 Eh off on this molecule."""
    from pyscf import cc

    plain = cc.UCCSD(water_rohf(), frozen=1)
    plain.conv_tol, plain.conv_tol_normt = R.ENERGY_TOLERANCES.cc, R.ENERGY_TOLERANCES.cc_normt
    plain.kernel()
    expected = plain._scf.e_tot + plain.e_corr + plain.ccsd_t()                 # as pyscf's test_rohf_semicanonical calls it
    ours = R.ccsd_t_energy(water_rohf(), 1, R.ENERGY_TOLERANCES, "ROHF")
    unrotated = cc.UCCSD(water_rohf(), frozen=1)
    unrotated.conv_tol, unrotated.conv_tol_normt = R.ENERGY_TOLERANCES.cc, R.ENERGY_TOLERANCES.cc_normt
    eris = unrotated.ao2mo()
    unrotated.kernel(eris=eris)
    wrong = unrotated._scf.e_tot + unrotated.e_corr + unrotated.ccsd_t(eris=eris)
    print(f"water⁺ ROHF-CCSD(T): ours − pyscf's plain call {ours - expected:+.1e} Eh; the unrotated one − plain {wrong - expected:+.1e} Eh")
    assert ours == pytest.approx(expected, abs=1e-9)
    assert abs(wrong - expected) > 1e-7, "the two differ on this molecule, so the comparison above means something"


@pytest.mark.slow
@pytest.mark.usefixtures("needs_pull_request_3651")
def test_orbitals_that_are_not_semicanonical_are_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    from pyscf import cc

    monkeypatch.setattr(cc.uccsd.UCCSD, "semicanonical", False)                 # as a pyscf without the rotation behaves
    with pytest.raises(C.OpenShellRefusal, match="ROHF orbitals are not semicanonical"):
        R.ccsd_t_energy(water_rohf(), 1, R.ENERGY_TOLERANCES, "ROHF")


@pytest.mark.slow
@pytest.mark.usefixtures("needs_pull_request_3651")
def test_uhf_and_rohf_energies_give_water_cations_stretch_within_the_rules_line() -> None:
    molecule = R.Molecule(WATER["symbols"], X0, MASSES, 1, 1, "6-31g", 1)
    zero = R.energies(molecule, X0, SETTINGS, 2000)
    assert abs(zero["uhf"] - zero["rohf"]) < 1e-3 and zero["uhf"] != zero["rohf"], "two methods, close"
    direction = np.zeros(9)
    direction[[4, 7]] = [1.0, -1.0]                                             # the two hydrogens apart along y: a mass-weighted unit vector
    direction /= np.linalg.norm(direction)
    delta = R.step(3400.0, direction, MASSES, SETTINGS)
    plus, minus = (R.energies(molecule, x, SETTINGS, 2000) for x in R.displaced(X0, MASSES, direction, delta))
    uhf, rohf = (R.frequency(zero[name], plus[name], minus[name], delta) for name in ("uhf", "rohf"))
    print(f"water⁺ along the H–H direction: UHF {uhf:.2f}, ROHF {rohf:.2f} cm⁻¹")
    assert 1000 < uhf < 6000
    assert abs(uhf - rohf) < G.REGISTERED.rohf_shift
