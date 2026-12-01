"""The second route of the open-shell recipe (rule S1): which modes, the step, the frequency from three energies — on a model
surface whose answer is known — the record it leaves, and (slow, with pyscf) UHF against ROHF energies on water⁺."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "probes"))
import open_shell_anchor_gate as G
import open_shell_second_route as R
from qc_common import HARTREE2CM

WATER = {"symbols": ["O", "H", "H"], "coords_bohr": [[0.0, 0.0, 0.2217], [0.0, 1.4309, -0.8867], [0.0, -1.4309, -0.8867]],
         "masses_amu": [15.995, 1.008, 1.008]}
X0, MASSES = np.array(WATER["coords_bohr"]), np.array(WATER["masses_amu"])
PAIRS = ((0, 1, 0.55), (0, 2, 0.55), (1, 2, 0.12))


def springs(x: np.ndarray, stiffness: float = 1.0) -> float:
    """Harmonic springs between water's atoms, at rest in the reference geometry."""
    return sum(0.5 * stiffness * k * (np.linalg.norm(x[i] - x[j]) - np.linalg.norm(X0[i] - X0[j])) ** 2 for i, j, k in PAIRS)


def spring_hessian(step: float = 1e-4) -> np.ndarray:
    """The springs' Cartesian Hessian by central differences of the energy."""
    n = X0.size
    hessian = np.zeros((n, n))
    for a in range(n):
        for b in range(n):
            def moved(da: float, db: float, a: int = a, b: int = b) -> float:
                x = X0.copy().ravel()
                x[a] += da
                x[b] += db
                return springs(x.reshape(-1, 3))
            hessian[a, b] = (moved(step, step) - moved(step, -step) - moved(-step, step) + moved(-step, -step)) / (4 * step ** 2)
    return 0.5 * (hessian + hessian.T)


MOLECULE = R.Molecule(WATER["symbols"], X0, MASSES, 1, 1, "cc-pvdz", 1)


@pytest.mark.parametrize(("n_vibrations", "n_modes", "expected"), [
    (30, 6, [0, 6, 12, 17, 23, 29]), (6, 6, [0, 1, 2, 3, 4, 5]), (3, 6, [0, 1, 2]), (48, 1, [0]), (7, 6, [0, 1, 2, 4, 5, 6]),
])
def test_the_modes_are_evenly_spaced_with_the_ends_or_all_of_them(n_vibrations: int, n_modes: int, expected: list[int]) -> None:
    assert R.chosen_modes(n_vibrations, n_modes) == expected


def test_the_vibrations_of_the_springs_are_three_and_real() -> None:
    omegas, modes = R.vibrations(spring_hessian(), MASSES, X0)
    assert omegas.shape == (3,) and modes.shape == (9, 3)
    assert np.all(np.diff(omegas) > 0) and omegas[0] > 500
    assert np.allclose(modes.T @ modes, np.eye(3), atol=1e-8)


def test_an_imaginary_or_missing_vibration_is_refused() -> None:
    hessian = spring_hessian()
    with pytest.raises(ValueError, match="imaginary frequency"):
        R.vibrations(-hessian, MASSES, X0)
    with pytest.raises(ValueError, match="vibrations above"):
        R.vibrations(np.zeros_like(hessian), MASSES, X0)


def test_the_step_holds_the_asked_energy_and_the_three_energies_give_the_frequency_back() -> None:
    omegas, modes = R.vibrations(spring_hessian(), MASSES, X0)
    for index in range(3):
        delta = R.step(omegas[index], 3e-5)
        plus, minus = R.displaced(X0, MASSES, modes[:, index], delta)
        assert springs(plus) == pytest.approx(3e-5, rel=2e-2), "½ω²δ², up to the springs' anharmonicity"
        assert np.allclose(plus + minus, 2 * X0)
        # the springs are harmonic in the distances, not in Cartesian steps: 1e-4 of anharmonicity is the model's own
        assert R.frequency(0.0, springs(plus), springs(minus), delta) == pytest.approx(omegas[index], rel=5e-4)


def test_a_curvature_that_is_not_positive_is_refused() -> None:
    with pytest.raises(ValueError, match="not a minimum on this surface"):
        R.frequency(0.0, -1e-6, -1e-6, 0.1)
    with pytest.raises(ValueError, match="not a minimum on this surface"):
        R.frequency(0.0, float("nan"), 1e-6, 0.1)


def test_the_route_reads_a_softer_second_surface_as_lower_frequencies() -> None:
    calls = []

    def energy_at(coords: np.ndarray) -> dict[str, float]:
        calls.append(coords.copy())
        return {"uhf": springs(coords), "rohf": springs(coords, stiffness=0.98)}

    rows = R.second_route(MOLECULE, spring_hessian(), R.Settings(), energy_at)
    assert [row["mode"] for row in rows] == [0, 1, 2]
    assert len(calls) == 1 + 2 * 3 and np.array_equal(calls[0], X0), "the reference once, each mode twice"
    for row in rows:
        assert row["omega_uhf"] == pytest.approx(row["omega_hessian"], rel=5e-4)
        assert row["omega_rohf"] == pytest.approx(row["omega_uhf"] * np.sqrt(0.98), rel=1e-6)


def test_the_modes_go_into_the_record_in_the_read_rules_form() -> None:
    rows = [{"mode": 4, "omega_hessian": 800.0, "delta": 1.0, "omega_uhf": 801.0, "omega_rohf": 799.5}]
    record = {"two_s": 1, "rohf_modes": [], "kept": "as it was"}
    updated = R.into_record(record, rows)
    assert updated == {"two_s": 1, "kept": "as it was", "rohf_modes": [{"mode": 4, "omega_uhf": 801.0, "omega_rohf": 799.5}]}
    assert record["rohf_modes"] == [], "the given record is not changed"
    assert set(updated["rohf_modes"][0]) == G.MODE_KEYS


@pytest.mark.parametrize("bad", [dict(n_modes=0), dict(n_modes=2.5), dict(n_modes=True), dict(energy_change=0.0), dict(energy_change=1e-2),
                                 dict(energy_change=float("nan"))])
def test_settings_are_checked_when_built(bad: dict[str, float]) -> None:
    with pytest.raises(ValueError, match=r"second route|energy change"):
        R.Settings(**bad)


def run_folder(tmp_path: Path, status: str = "VALID", spin: int = 1, coords: np.ndarray = X0) -> tuple[Path, Path]:
    geometry = tmp_path / "geometry.json"
    geometry.write_text(json.dumps(WATER), encoding="utf-8")
    out = tmp_path / "out"
    out.mkdir()
    np.savez(out / R.HESSIAN_FILE, H_raw=spring_hessian(), status=status, spin=spin, charge=1, coords_bohr=coords, basis="cc-pvdz", frozen=1)
    (out / R.RECORD_FILE).write_text(json.dumps({"two_s": 1, "rohf_modes": []}), encoding="utf-8")
    return geometry, out


def test_the_anchors_files_give_the_molecule_and_the_level(tmp_path: Path) -> None:
    molecule, hessian, record = R.load(*run_folder(tmp_path))
    assert (molecule.charge, molecule.two_s, molecule.basis, molecule.frozen) == (1, 1, "cc-pvdz", 1)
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


@pytest.mark.slow
def test_uhf_and_rohf_energies_give_water_cations_frequencies_within_the_rules_line() -> None:
    """Water⁺ in 6-31G with the springs' modes replaced by the real ones is a run; here the energies alone: the two references at
    the reference geometry differ (two methods), and along the symmetric stretch both give a frequency near each other."""
    molecule = R.Molecule(WATER["symbols"], X0, MASSES, 1, 1, "6-31g", 1)
    settings = R.Settings()
    zero = R.energies(molecule, X0, settings, 2000)
    assert abs(zero["uhf"] - zero["rohf"]) < 1e-3 and zero["uhf"] != zero["rohf"]
    direction = np.zeros(9)
    direction[[4, 7]] = [1.0, -1.0]                                             # the two hydrogens apart along y, mass-weighted unit vector
    direction /= np.linalg.norm(direction)
    delta = R.step(3800.0, settings.energy_change)
    plus, minus = (R.energies(molecule, x, settings, 2000) for x in R.displaced(X0, MASSES, direction, delta))
    uhf, rohf = (R.frequency(zero[name], plus[name], minus[name], delta) for name in ("uhf", "rohf"))
    print(f"water⁺ along the H–H direction: UHF {uhf:.2f}, ROHF {rohf:.2f} cm⁻¹ (HARTREE2CM {HARTREE2CM:.1f})")
    assert 1000 < uhf < 6000
    assert abs(uhf - rohf) < G.REGISTERED.rohf_shift
