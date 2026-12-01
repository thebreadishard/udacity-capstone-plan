"""The anchor runner's open-shell path around the chemistry (1 Dec 2026): the point records, the anchor record written beside the
Hessian, and the ways a run stops — a refused point, symmetry asked with an open shell, a record that cannot be built. Driven through
the runner's main with a stand-in for the UHF-CCSD(T) point (three springs between water's atoms: a surface with an exact gradient and
a sound Hessian), so no quantum chemistry runs; the runner imports pyscf, so this runs where pyscf is installed (WSL), like its
neighbour test_e8_two_route_separate.py."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pytest

pytest.importorskip("pyscf")
PLAN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLAN / "probes"))
import e8_cc_hessian_fd as E  # noqa: E402  the probe is found through the path set above, after the pyscf check

WATER = {"symbols": ["O", "H", "H"], "coords_bohr": [[0.0, 0.0, 0.2217], [0.0, 1.4309, -0.8867], [0.0, -1.4309, -0.8867]],
         "masses_amu": [15.995, 1.008, 1.008]}
X0 = np.array(WATER["coords_bohr"])
PAIRS = ((0, 1, 0.55), (0, 2, 0.55), (1, 2, 0.12))        # (atom, atom, spring constant in Eh/bohr²)
CHARGES = np.array([-0.4, 0.7, 0.7])                      # point charges for the stand-in's dipole; they sum to the cation's +1


def springs(x: np.ndarray) -> tuple[float, np.ndarray]:
    """Energy and gradient of harmonic springs whose rest lengths are water's own distances: zero force at the reference."""
    energy, gradient = -76.0, np.zeros_like(x)
    for i, j, k in PAIRS:
        d, d0 = x[i] - x[j], np.linalg.norm(X0[i] - X0[j])
        r = np.linalg.norm(d)
        energy += 0.5 * k * (r - d0) ** 2
        gradient[i] += k * (r - d0) * d / r
        gradient[j] -= k * (r - d0) * d / r
    return energy, gradient


def fake_point(spin_at: dict[str, float] | None = None, refuse_at: int | None = None) -> Any:
    """A stand-in for open_shell_cc.uccsd_t_point; `calls` counts the points asked for."""
    calls = []

    def point(mol: Any, frozen: int, tolerances: Any, is_reference: bool) -> E.OS.Point:
        calls.append(is_reference)
        if refuse_at == len(calls):
            raise E.OS.OpenShellRefusal("UCCSD not converged to 1e-09 in 50 cycles")
        energy, gradient = springs(mol.atom_coords())
        diagnostics = E.OS.Diagnostics(s2=0.76, orbital_hessian_lowest=0.15, cphf_residual=1e-8, stability_rounds=0, e_hf=energy,
                                       e_ccsd=0.0, e_t=0.0, seconds_lambda=0.0, seconds_gradient=0.0)
        return E.OS.Point(energy, gradient, CHARGES @ mol.atom_coords(), diagnostics)

    point.calls = calls
    return point


def run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, point: Any, *args: str) -> Any:
    geometry = tmp_path / "geometry.json"
    geometry.write_text(json.dumps(WATER))
    monkeypatch.setattr(E.OS, "uccsd_t_point", point)
    monkeypatch.setattr(E, "gate1_problem", lambda *a, **k: None)
    monkeypatch.setattr(sys, "argv", ["e8", str(geometry), str(tmp_path / "out"), "--threads", "1", "--charge", "1", "--spin", "1", *args])
    return E.main()


def log_of(tmp_path: Path) -> str:
    return (tmp_path / "out" / "e8_fd.log").read_text(encoding="utf-8")


def test_a_whole_open_shell_run_leaves_its_points_its_record_and_a_hessian_that_states_its_charge(tmp_path, monkeypatch):
    point = fake_point()
    assert run(tmp_path, monkeypatch, point) is None
    out = tmp_path / "out"
    assert point.calls == [True] + [False] * 18, "the reference with the spin line, then the 18 displaced points without it"
    lines = [json.loads(line) for line in (out / E.OPEN_SHELL_POINTS_FILE).read_text(encoding="utf-8").splitlines()]
    assert [line["point"] for line in lines] == ["reference"] + [E.GATE.point_label(k, sign) for k in range(9) for sign in ("p", "m")]
    record = json.loads((out / E.OPEN_SHELL_RECORD_FILE).read_text(encoding="utf-8"))
    assert record["expected_pairs"] == 9 and len(record["displacements"]) == 9 and record["energy_route"]["n_coordinates"] == 9
    assert record["hessian_status"] == "VALID" and record["two_s"] == 1
    assert {f.rule[:2]: f.verdict for f in E.GATE.read(record)} == {"R2": "PASS", "D1": "PASS", "R3": "UNCHECKED", "R4": "PASS", "D2": "PASS",
                                                                     "H1": "PASS", "S1": "UNCHECKED"}
    assert f"{E.OPEN_SHELL_RECORD_FILE}: INCOMPLETE" in log_of(tmp_path)
    with np.load(out / "hessian_ccsd_t.npz") as hessian:
        assert (int(hessian["charge"]), int(hessian["spin"])) == (1, 1)
    with np.load(out / "reference.npz") as reference:
        assert reference["dipole"] == pytest.approx(CHARGES @ X0)
    with np.load(out / "apt_ccsd_t.npz") as apt:                              # the polar tensor of the stand-in's charges
        assert float(apt["sum_rule_max"]) < 1e-9, "Σ_A P_A = q·1 for the cation"
        assert apt["apt"].shape == (3, 9)


def test_a_refused_point_stops_the_run_with_its_own_exit_code_and_a_line_in_the_log(tmp_path, monkeypatch):
    with pytest.raises(SystemExit) as stopped:
        run(tmp_path, monkeypatch, fake_point(refuse_at=3))
    assert stopped.value.code == E.OPEN_SHELL_REFUSAL_EXIT
    assert f"OPEN-SHELL REFUSAL at point {E.GATE.point_label(0, 'm')}: UCCSD not converged" in log_of(tmp_path)
    assert not (tmp_path / "out" / "grad_00_m.npy").exists()
    assert not list((tmp_path / "out").glob("hessian_ccsd_t*"))


def test_an_anchor_the_read_rule_refuses_stops_the_run_after_its_hessian_is_written(tmp_path, monkeypatch):
    spins = iter([0.76] + [0.76, 0.80] + [0.76] * 16)                           # one displaced point on another solution: <S²> jumps

    def point(mol: Any, frozen: int, tolerances: Any, is_reference: bool) -> E.OS.Point:
        energy, gradient = springs(mol.atom_coords())
        diagnostics = E.OS.Diagnostics(s2=next(spins), orbital_hessian_lowest=0.15, cphf_residual=1e-8, stability_rounds=0, e_hf=energy,
                                       e_ccsd=0.0, e_t=0.0, seconds_lambda=0.0, seconds_gradient=0.0)
        return E.OS.Point(energy, gradient, CHARGES @ mol.atom_coords(), diagnostics)

    with pytest.raises(SystemExit) as stopped:
        run(tmp_path, monkeypatch, point)
    assert stopped.value.code == E.OPEN_SHELL_RECORD_EXIT
    out = tmp_path / "out"
    assert (out / E.REFUSED_HESSIAN_FILE).exists() and not (out / E.VALID_HESSIAN_FILE).exists(), "no file that says 'an anchor'"
    assert (out / E.OPEN_SHELL_RECORD_FILE).exists()
    with np.load(out / "apt_ccsd_t.npz") as apt:
        assert str(apt["hessian_status"]) == E.REFUSED_STATUS
    assert "OPEN-SHELL ANCHOR REFUSED by the read rule (D1 spin drift): not an anchor" in log_of(tmp_path)


def test_a_sound_run_removes_the_refused_file_an_earlier_attempt_left(tmp_path, monkeypatch):
    run(tmp_path, monkeypatch, fake_point())
    out = tmp_path / "out"
    (out / E.VALID_HESSIAN_FILE).rename(out / E.REFUSED_HESSIAN_FILE)
    assert run(tmp_path, monkeypatch, fake_point()) is None
    assert (out / E.VALID_HESSIAN_FILE).exists() and not (out / E.REFUSED_HESSIAN_FILE).exists()
    assert f"removed {E.REFUSED_HESSIAN_FILE} of an earlier attempt" in log_of(tmp_path)
    with np.load(out / "apt_ccsd_t.npz") as apt:
        assert str(apt["hessian_status"]) == E.VALID_STATUS


def test_a_run_folder_is_not_resumed_as_another_job(tmp_path, monkeypatch):
    run(tmp_path, monkeypatch, fake_point())
    before = (tmp_path / "out" / "hessian_ccsd_t.npz").read_bytes()
    geometry = tmp_path / "geometry.json"
    monkeypatch.setattr(sys, "argv", ["e8", str(geometry), str(tmp_path / "out"), "--threads", "1"])       # the same folder as a neutral
    with pytest.raises(SystemExit, match=r"is the reference of another job \(charge, spin differ"):
        E.main()
    assert (tmp_path / "out" / "hessian_ccsd_t.npz").read_bytes() == before
    moved = {**WATER, "coords_bohr": [[0.0, 0.0, 0.2317], *WATER["coords_bohr"][1:]]}
    geometry.write_text(json.dumps(moved))
    monkeypatch.setattr(sys, "argv", ["e8", str(geometry), str(tmp_path / "out"), "--threads", "1", "--charge", "1", "--spin", "1"])
    with pytest.raises(SystemExit, match="coords_bohr differ"):
        E.main()
    other = {"symbols": ["O", "H"], "coords_bohr": [[0.0, 0.0, 0.0], [0.0, 0.0, 1.83]], "masses_amu": [15.995, 1.008]}
    geometry.write_text(json.dumps(other))                                   # another molecule: a refusal in words, not a broadcast error
    with pytest.raises(SystemExit, match="coords_bohr differ"):
        E.main()


def test_symmetry_with_an_open_shell_is_refused_before_anything_is_computed(tmp_path, monkeypatch):
    point = fake_point()
    with pytest.raises(SystemExit, match="--symmetry with --spin > 0 is refused"):
        run(tmp_path, monkeypatch, point, "--symmetry")
    assert point.calls == []


def test_a_resumed_run_computes_nothing_again_and_builds_the_same_record(tmp_path, monkeypatch):
    run(tmp_path, monkeypatch, fake_point())
    first = (tmp_path / "out" / E.OPEN_SHELL_RECORD_FILE).read_text(encoding="utf-8")
    again = fake_point()
    assert run(tmp_path, monkeypatch, again) is None
    assert again.calls == []
    assert (tmp_path / "out" / E.OPEN_SHELL_RECORD_FILE).read_text(encoding="utf-8") == first


@pytest.mark.parametrize(("damage", "problem"), [
    (lambda path: path.unlink(), "no points file"),
    (lambda path: path.write_text("".join(path.read_text(encoding="utf-8").splitlines(keepends=True)[1:]), encoding="utf-8"),
     "no diagnostics line of the reference"),
    (lambda path: path.write_text(path.read_text(encoding="utf-8") + '{"point": "03_p", "s2": 0.7', encoding="utf-8"), "not JSON"),
])
def test_a_record_that_cannot_be_built_is_said_after_the_hessian_is_written(tmp_path, monkeypatch, damage, problem):
    run(tmp_path, monkeypatch, fake_point())
    out = tmp_path / "out"
    (out / E.OPEN_SHELL_RECORD_FILE).unlink()
    (out / "hessian_ccsd_t.npz").unlink()
    damage(out / E.OPEN_SHELL_POINTS_FILE)
    with pytest.raises(SystemExit) as stopped:
        run(tmp_path, monkeypatch, fake_point())
    assert stopped.value.code == E.OPEN_SHELL_RECORD_EXIT
    assert (out / E.REFUSED_HESSIAN_FILE).exists() and not (out / E.VALID_HESSIAN_FILE).exists(), "kept, not under an anchor's name"
    with np.load(out / "apt_ccsd_t.npz") as apt:
        assert str(apt["hessian_status"]) == E.REFUSED_STATUS
    assert not (out / E.OPEN_SHELL_RECORD_FILE).exists()
    assert "OPEN-SHELL RECORD NOT BUILT" in log_of(tmp_path) and problem in log_of(tmp_path)


def test_the_hessians_own_verdict_is_not_masked_by_a_record_problem(tmp_path, monkeypatch):
    run(tmp_path, monkeypatch, fake_point())
    out = tmp_path / "out"
    (out / "hessian_ccsd_t.npz").unlink()
    (out / E.OPEN_SHELL_POINTS_FILE).unlink()
    monkeypatch.setattr(E.HC, "classify_hessian", lambda *a, **k: {**CLASSIFIED, "status": "IMAGINARY", "reasons": ["a test's verdict"]})
    with pytest.raises(SystemExit) as stopped:
        run(tmp_path, monkeypatch, fake_point())
    assert stopped.value.code == 4, "IMAGINARY's exit code, not the record's"
    assert (out / "hessian_ccsd_t_IMAGINARY.npz").exists() and not (out / E.REFUSED_HESSIAN_FILE).exists(), "its own name stays"
    with np.load(out / "apt_ccsd_t.npz") as apt:
        assert str(apt["hessian_status"]) == "IMAGINARY", "the Hessian's own word, not the record's"
    assert "OPEN-SHELL RECORD NOT BUILT" in log_of(tmp_path)


CLASSIFIED = {"H_projected": np.eye(9), "freq_cm": np.arange(9.0), "vib_cm": np.arange(3.0), "trans_sum_rule": 0.0, "tr_max_cm": 0.0,
              "energy_diag_max": 0.0, "energy_diag_n": 9}


def test_displaced_energies_of_coordinate_100_and_up_are_read(tmp_path):
    g0 = np.zeros(102)
    g0[100] = 0.2
    for k, slope in ((7, 0.0), (100, 0.2)):
        for sign, direction in (("p", +1), ("m", -1)):
            np.save(tmp_path / f"ener_{k:02d}_{sign}.npy", np.array(direction * slope * 0.005))
    result = E.energy_route_gradient_check(str(tmp_path), g0, 0.005)
    assert result["n_coordinates"] == 2 and set(result["per_coordinate"]) == {"7", "100"}
    assert result["max_grad_diff"] < 1e-12


@pytest.mark.slow
def test_water_cation_through_the_whole_runner_with_real_chemistry(tmp_path, monkeypatch):
    """The one kept run of the open-shell route end to end (about 15 s, 18 gradients, cc-pVDZ); needs a pyscf with the blocked (T)
    code — on an older one the runner refuses, which the regression pin holds."""
    pytest.importorskip("pyscf.cc.uccsd_t_blocked")
    geometry = tmp_path / "geometry.json"
    geometry.write_text(json.dumps(WATER))
    monkeypatch.setattr(E, "gate1_problem", lambda *a, **k: None)
    monkeypatch.setattr(sys, "argv", ["e8", str(geometry), str(tmp_path / "out"), "--threads", "4", "--max-memory", "4000",
                                      "--charge", "1", "--spin", "1"])
    assert E.main() is None
    record = json.loads((tmp_path / "out" / E.OPEN_SHELL_RECORD_FILE).read_text(encoding="utf-8"))
    verdicts = {f.rule[:2]: f.verdict for f in E.GATE.read(record)}
    assert verdicts == {"R2": "PASS", "D1": "PASS", "R3": "UNCHECKED", "R4": "PASS", "D2": "PASS", "H1": "PASS", "S1": "UNCHECKED"}
    assert record["energy_route"]["max_grad_diff"] < 1e-5
    with np.load(tmp_path / "out" / "hessian_ccsd_t.npz") as hessian:
        assert str(hessian["status"]) == "VALID"
        assert np.allclose(hessian["vib_cm"], [1416, 4030, 4082], atol=3)       # the run of 1 Dec 2026, 21:37
    with np.load(tmp_path / "out" / "apt_ccsd_t.npz") as apt:
        print(f"water⁺ polar tensor: max |Σ_A P_A − q·1| = {float(apt['sum_rule_max']):.1e} e")
        assert float(apt["sum_rule_max"]) < 1e-4, "the dipole derivatives of an ion sum to its charge"
