"""probes/ccsd_oop_rows.py without pyscf: the rows and the energy route on a quadratic surface, the resume, and the refusals."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "probes"))
import ccsd_oop_rows as R

X0 = np.array([[0.0, 0.0, 0.0], [2.0, 0.0, 0.0]])
RNG = np.random.default_rng(3)
HESSIAN = (lambda a: a + a.T)(RNG.normal(size=(6, 6)))
SLOPE = RNG.normal(size=6) * 1e-3


class Surface:
    """A quadratic energy surface in place of CCSD, counting its calls."""

    def __init__(self) -> None:
        self.calls = 0

    def energy(self, symbols: list[str], coords: np.ndarray, level: R.Level, lib_log: object) -> float:
        self.calls += 1
        d = (coords - X0).ravel()
        return float(-10.0 + SLOPE @ d + 0.5 * d @ HESSIAN @ d)

    def energy_gradient(self, symbols: list[str], coords: np.ndarray, level: R.Level, lib_log: object) -> tuple[float, np.ndarray]:
        d = (coords - X0).ravel()
        return self.energy(symbols, coords, level, lib_log), (SLOPE + HESSIAN @ d).reshape(-1, 3)


@pytest.fixture
def surface(monkeypatch: pytest.MonkeyPatch) -> Surface:
    made = Surface()
    monkeypatch.setattr(R, "ccsd_energy", made.energy)
    monkeypatch.setattr(R, "ccsd_energy_gradient", made.energy_gradient)
    return made


def plan(path: Path, oop_ks: tuple[int, ...] = (2, 5), coords: np.ndarray = X0) -> Path:
    path.write_text(json.dumps({"symbols": ["C", "H"], "coords_bohr": coords.tolist(), "oop_ks": list(oop_ks)}), encoding="utf-8")
    return path


def test_a_displacement_moves_one_coordinate_by_a_multiple_of_the_step():
    moved = R.displaced(X0, 5, -2.0)
    assert moved[1, 2] == pytest.approx(-2 * R.STEP_BOHR)
    assert np.count_nonzero(moved - X0) == 1 and np.all(X0[1] == [2.0, 0.0, 0.0])


def test_rows_and_the_energy_route_are_the_surfaces_second_derivatives(tmp_path, surface):
    out = tmp_path / "run"
    assert R.rows(plan(tmp_path / "plan.json"), "cc-pVDZ", out, 1000) == 0
    with np.load(out / "rows.npz") as z:
        assert [int(k) for k in z["ks"]] == [2, 5]
        assert (str(z["method"]), str(z["basis"]), float(z["step"]), int(z["frozen"])) == ("ccsd", "cc-pvdz", R.STEP_BOHR, 1)
        assert np.allclose(z["coords_bohr"], X0)
        for k in (2, 5):
            assert np.allclose(z[f"row_{k:02d}"], HESSIAN[k], atol=1e-9)
            assert float(z[f"energy_route_{k:02d}"]) == pytest.approx(HESSIAN[k, k], abs=1e-6)
    assert json.loads((out / R.LEVEL_FILE).read_text(encoding="utf-8"))["basis"] == "cc-pvdz"
    assert not list(out.glob("*.tmp"))


def test_a_second_start_computes_nothing_again(tmp_path, surface):
    out = tmp_path / "run"
    R.rows(plan(tmp_path / "plan.json"), "cc-pvdz", out, 1000)
    first = surface.calls
    (out / "rows.npz").unlink()
    R.rows(plan(tmp_path / "plan.json"), "cc-pvdz", out, 1000)
    assert first == 5 and surface.calls == first            # one reference energy and four gradients, then none
    assert (out / "rows.npz").exists()


@pytest.mark.parametrize(("basis", "coords"), [("cc-pvtz", X0), ("cc-pvdz", X0 + 1e-3)])
def test_points_of_another_basis_or_geometry_are_not_reused(tmp_path, surface, basis, coords):
    out = tmp_path / "run"
    R.rows(plan(tmp_path / "plan.json"), "cc-pvdz", out, 1000)
    with pytest.raises(SystemExit, match="its points were made at"):
        R.rows(plan(tmp_path / "other.json", coords=coords), basis, out, 1000)


def test_points_without_a_record_of_their_level_are_not_reused(tmp_path, surface):
    out = tmp_path / "run"
    out.mkdir()
    R.save_array(out / "grad_02_p.npy", np.zeros((2, 3)))
    with pytest.raises(SystemExit, match="their level is unknown"):
        R.rows(plan(tmp_path / "plan.json"), "cc-pvdz", out, 1000)


def test_a_plan_with_an_in_plane_coordinate_is_refused(tmp_path, surface):
    with pytest.raises(SystemExit, match="not a z coordinate"):
        R.rows(plan(tmp_path / "plan.json", oop_ks=(2, 4)), "cc-pvdz", tmp_path / "run", 1000)
    assert surface.calls == 0
