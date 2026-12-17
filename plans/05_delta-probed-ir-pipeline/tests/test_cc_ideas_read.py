"""probes/cc_ideas_read.py on synthetic records: the registered lines' edges, the refusals, the carrying of a residual, and the
out-of-plane modes of a planar toy molecule. Controls on held data: the read's block route returns a Hessian's own modes and
moves only the out-of-plane ones; a molecule's own residual carried onto itself returns its truth."""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pytest

PLAN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLAN / "probes"))
import cc_composite_full_check as C  # noqa: E402  (probes is not a package)
import cc_ideas_read as R  # noqa: E402
import geometry_term_check as GT  # noqa: E402

A = R.A
INPUTS = A.Inputs()
PLANEFRAME = PLAN / "probes" / "results_m1" / "anchor_oop_checks_2026-11-05" / "benzene_planeframe.json"
HELD_BENZENE = all(p.exists() for p in (PLANEFRAME, INPUTS.force_field / "qff_report.npz", INPUTS.corpus / "geometry.json", INPUTS.cc_dz,
                                        INPUTS.cc_tz, INPUTS.mp2_dz_conventional, INPUTS.mp2_tz_conventional))
HELD_PYRIDINE = R.PYRIDINE_TRUTH.exists() and (C.corpus_dir(R.PYRIDINE) / "geometry.json").exists()
needs_benzene = pytest.mark.skipif(not HELD_BENZENE, reason="benzene's held Hessians and plane frame (git-ignored data) are not in this checkout")
needs_pyridine = pytest.mark.skipif(not HELD_PYRIDINE, reason="pyridine's held Hessians (git-ignored data) are not in this checkout")


# ---- test A

def changes(w4: float, w5: float, w17: float) -> dict[str, float]:
    return {"ω4": w4, "ω5": w5, "ω17": w17, "ω10": 99.0, "ω11": -99.0, "ω16": 99.0}


@pytest.mark.parametrize(("judged", "said"), [
    ((1.99, -1.99, 0.0), "SPLIT HOLDS"),
    ((2.0, 0.0, 0.0), "BETWEEN"),
    ((0.0, -4.99, 0.0), "BETWEEN"),
    ((0.0, 0.0, 5.0), "(T) CARRIES IT"),
    ((1.0, -5.0, 1.0), "(T) CARRIES IT"),
])
def test_split_lines_at_their_edges_and_only_on_the_judged_modes(judged, said):
    assert R.split_outcome(changes(*judged)) == said


def test_a_change_that_is_not_a_number_is_refused():
    with pytest.raises(ValueError, match="not a number"):
        R.split_outcome(changes(0.0, math.nan, 0.0))


def test_the_change_is_the_larger_basis_minus_the_smaller():
    parts = {"dz": {"ω4": {"t_part": -3.0}}, "tz": {"ω4": {"t_part": -1.0}}}
    assert R.changes_between(parts) == {"ω4": 2.0}


def block(spread: float = 1e-6, gap: float = 1e-5, asymmetry: float = 1e-6) -> R.CcsdBlock:
    return R.CcsdBlock(np.zeros((9, 9)), spread, gap, asymmetry)


def test_a_failed_check_is_named_with_its_basis():
    assert R.check_problem({"dz": block(), "tz": block()}) is None
    assert "cc-pvtz: the rows' symmetry spread" in R.check_problem({"dz": block(), "tz": block(spread=2e-4)})
    assert "cc-pvdz: the energy route" in R.check_problem({"dz": block(gap=2e-4), "tz": block()})
    assert "cc-pvtz: one element from two rows" in R.check_problem({"dz": block(), "tz": block(asymmetry=2e-4)})
    assert "cc-pvdz: the energy route" in R.check_problem({"dz": block(gap=math.nan), "tz": block()})
    assert R.check_problem({"dz": block(spread=1e-4, gap=1e-4, asymmetry=1e-4), "tz": block()}) is None       # on the lines: passes


def toy_frame() -> C.PlaneFrame:
    coords = np.array([[0.0, 0.0, 0.0], [2.0, 0.0, 0.0], [-1.0, 1.7, 0.0]])
    return C.PlaneFrame(["C", "H", "H"], coords, np.array([12.0, 1.0, 1.0]), np.eye(3), np.zeros(3))


def held_file(path: Path) -> Path:
    return C.save_npz(path, step=0.005, frozen=1, H_raw=np.zeros((9, 9)))


def rows_file(path: Path, **changed: object) -> Path:
    content = {"ks": np.array([2]), "step": 0.005, "basis": "cc-pvdz", "method": "ccsd", "frozen": 1, "coords_bohr": toy_frame().coords,
               "row_02": np.full(9, 0.1), "energy_route_02": np.array(0.1)}
    return C.save_npz(path, **(content | changed))


@pytest.mark.parametrize(("changed", "said"), [
    ({"method": "ccsd(t)"}, "not \\('ccsd'"),
    ({"basis": "cc-pvtz"}, "not \\('ccsd'"),
    ({"step": 0.01}, "not \\('ccsd'"),
    ({"frozen": 0}, "not \\('ccsd'"),
    ({"coords_bohr": toy_frame().coords + 1e-4}, "not at the plane-frame geometry"),
])
def test_rows_of_another_method_basis_step_core_or_geometry_are_refused(tmp_path, changed, said):
    with pytest.raises(SystemExit, match=said):
        R.ccsd_block(rows_file(tmp_path / "rows", **changed), toy_frame(), "cc-pvdz", held_file(tmp_path / "held"))


@pytest.fixture(scope="module")
def benzene() -> dict:
    frame, sym, x0 = A.load_frame(INPUTS)
    pf = C.load_planeframe(PLANEFRAME)
    H = A.conventional_parts(INPUTS, sym, x0)[0]["dz"]
    T = C.plane_rotation(pf.V, len(sym))
    return {"frame": frame, "pf": pf, "H": H, "H_r": T.T @ H @ T}


def own_rows(path: Path, b: dict, scale: float = 1.0, route_shift: float = 0.0, element_shift: float = 0.0) -> Path:
    """Rows cut from the held CCSD(T)/cc-pVDZ Hessian itself, optionally scaled or made inconsistent."""
    row_02 = scale * b["H_r"][2].copy()
    row_02[20] += element_shift
    return C.save_npz(path, ks=np.array([2, 20]), step=0.005, basis="cc-pvdz", method="ccsd", frozen=6, coords_bohr=b["pf"].coords,
                      row_02=row_02, row_20=scale * b["H_r"][20], energy_route_02=scale * b["H_r"][2, 2] + route_shift,
                      energy_route_20=scale * b["H_r"][20, 20])


@needs_benzene
def test_the_block_route_returns_a_hessians_own_out_of_plane_modes(tmp_path, benzene):
    made = R.ccsd_block(own_rows(tmp_path / "rows", benzene), benzene["pf"], "cc-pvdz", INPUTS.cc_dz)
    parts = R.triples_parts(benzene["frame"], benzene["H"], benzene["pf"].V, made.block_r)
    assert made.route_gap == 0.0 and made.asymmetry < 1e-8 and made.spread < R.SPREAD_LINE
    assert max(abs(p["t_part"]) for p in parts.values()) < 0.05          # cm⁻¹: the held Hessian's own symmetry spread


@needs_benzene
def test_a_stiffer_block_raises_every_out_of_plane_mode_and_no_other(tmp_path, benzene):
    made = R.ccsd_block(own_rows(tmp_path / "rows", benzene, scale=1.02), benzene["pf"], "cc-pvdz", INPUTS.cc_dz)
    parts = R.triples_parts(benzene["frame"], benzene["H"], benzene["pf"].V, made.block_r)
    full = A.named(A.own_modes(benzene["frame"], benzene["H"])[0], benzene["frame"].keys)
    changed = A.named(A.own_modes(benzene["frame"], C.oop_block_replaced(benzene["H"], benzene["pf"].V, made.block_r))[0], benzene["frame"].keys)
    for mode, part in parts.items():                                     # ω ∝ √k: a block 2 % stiffer raises each by about 1 %
        assert part["t_part"] == pytest.approx(-0.01 * full[mode], rel=0.1)
    in_plane = [m for m in A.MODES if m not in parts]
    assert max(abs(changed[m] - full[m]) for m in in_plane) < 1e-6


@needs_benzene
def test_rows_that_disagree_with_their_second_route_or_with_each_other_are_seen(tmp_path, benzene):
    gap = R.ccsd_block(own_rows(tmp_path / "a", benzene, route_shift=3e-4), benzene["pf"], "cc-pvdz", INPUTS.cc_dz)
    skew = R.ccsd_block(own_rows(tmp_path / "b", benzene, element_shift=5e-4), benzene["pf"], "cc-pvdz", INPUTS.cc_dz)
    assert gap.route_gap == pytest.approx(3e-4) and "energy route" in R.check_problem({"dz": gap})
    assert skew.asymmetry == pytest.approx(5e-4, rel=1e-3) and "one element from two rows" in R.check_problem({"dz": skew})


# ---- test B

@pytest.mark.parametrize(("judged", "composite", "said"), [
    (0.5, 2.0, "NO OUTCOME"),
    (2.0, 6.0, "TRANSFERS"),
    (1.9, 2.5, "TRANSFERS"),
    (5.0, 6.0, "BETWEEN"),
    (5.01, 6.0, "NO TRANSFER"),
    (7.0, 6.0, "NO TRANSFER"),
    (2.01, 6.0, "BETWEEN"),
])
def test_transfer_lines_at_their_edges(judged, composite, said):
    assert R.transfer_outcome(judged, composite) == said


def test_a_residual_is_carried_block_by_block_rotated_cut_and_without_the_left_out_atoms():
    rng = np.random.default_rng(0)
    core = rng.normal(size=(9, 9))
    core = core + core.T
    turn = np.array([[0.0, -1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, 1.0]])
    mapping = {0: 1, 1: 0, 2: 2}
    hops = np.array([[0, 1, 2], [1, 0, 1], [2, 1, 0]])
    everything = R.carried_residual(core, mapping, turn, hops, None, set())
    assert np.allclose(everything[3:6, 0:3], turn @ core[0:3, 3:6] @ turn.T)
    assert np.allclose(everything[6:9, 6:9], turn @ core[6:9, 6:9] @ turn.T)
    near = R.carried_residual(core, mapping, turn, hops, 1, set())
    assert np.all(near[0:3, 6:9] == 0.0) and np.allclose(near[0:3, 3:6], everything[0:3, 3:6])
    without = R.carried_residual(core, mapping, turn, hops, None, {2})
    assert np.all(without[6:9] == 0.0) and np.all(without[:, 6:9] == 0.0) and np.allclose(without[:6, :6], everything[:6, :6])


def test_the_alignment_error_is_the_largest_distance_to_a_partner():
    x = np.array([[0.0, 0.0, 0.0], [2.0, 0.0, 0.0], [0.0, 3.0, 0.0]])
    turn = np.array([[0.0, -1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, 1.0]])
    placed = x @ turn.T + np.array([1.0, 2.0, 3.0])
    assert R.alignment_error(x, placed, {0: 0, 1: 1, 2: 2}, turn) == pytest.approx(0.0, abs=1e-12)
    assert R.alignment_error(x, placed, {0: 1, 1: 0, 2: 2}, turn) > 1.0


def planar_toy(in_plane_scale: float = 1.0, turn: np.ndarray | None = None, oop_scale: float = 1.0) -> R.Molecule:
    """A planar four-atom molecule (one out-of-plane mode) in a frame turned by `turn`; its truth is its own Hessian."""
    turn = np.eye(3) if turn is None else turn
    sym = ["C", "H", "H", "N"]
    x = np.array([[0.0, 0.0, 0.0], [2.0, 0.0, 0.0], [-1.0, 1.732, 0.0], [-1.0, -1.732, 0.0]])
    m = GT.atomic_masses_me(sym)
    rng = np.random.default_rng(1)
    z = np.arange(2, 12, 3)
    ip = np.array([k for k in range(12) if k % 3 != 2])
    B = np.zeros((12, 12))
    a, b = rng.normal(size=(4, 4)), rng.normal(size=(8, 8))
    B[np.ix_(z, z)] = (a @ a.T + np.eye(4)) * 1e-7 * oop_scale
    B[np.ix_(ip, ip)] = (b @ b.T + np.eye(8)) * 1e-7 * in_plane_scale
    P = GT.translation_rotation_projector(x, m)
    root = np.repeat(np.sqrt(m), 3)
    T = np.kron(np.eye(4), turn)
    H = T @ (root[:, None] * (P @ B @ P) * root[None, :]) @ T.T
    return R.Molecule("toy", sym, x @ turn.T, H, H)


def test_out_of_plane_modes_are_found_by_their_amplitude_along_the_normal_in_any_frame():
    tilt = np.linalg.qr(np.random.default_rng(2).normal(size=(3, 3)))[0]
    flat = planar_toy()
    w, q = R.oop_modes(flat.truth, flat)
    assert len(w) == 1 and q.shape == (12, 1)
    stiff_in_plane, tilted = planar_toy(in_plane_scale=3.0), planar_toy(turn=tilt)
    assert R.oop_modes(stiff_in_plane.truth, stiff_in_plane)[0] == pytest.approx(w)        # in-plane changes do not reach it
    assert R.oop_modes(tilted.truth, tilted)[0] == pytest.approx(w)


def test_a_hessian_without_the_planar_count_of_out_of_plane_modes_is_unreadable_not_fatal():
    flat = planar_toy()
    w, q = GT.modes_at_target(flat.truth, flat.sym, flat.x, "toy")
    out = int(np.argmax((q.reshape(4, 3, -1)[:, 2, :] ** 2).sum(0)))
    trio = [out, *[k for k in range(len(w)) if k != out][:2]]
    thirds = np.array([[1, 1, 1], [1, -1, 0], [1, 1, -2]]).T / np.sqrt([3.0, 2.0, 6.0])      # each new mode holds 1/3 of the old one
    modes = q.copy()
    modes[:, trio] = q[:, trio] @ thirds.T
    root = np.repeat(np.sqrt(GT.atomic_masses_me(flat.sym)), 3)
    spread = root[:, None] * (modes @ np.diag((w / GT.HARTREE_CM) ** 2) @ modes.T) * root[None, :]
    with pytest.raises(R.WrongModeCount, match="0 out-of-plane modes, not 1"):
        R.oop_modes(spread, flat)
    assert "unreadable" in R.against_truth(spread, flat)
    stiff = planar_toy(oop_scale=1.21)
    read = R.against_truth(stiff.truth, flat)
    assert read["minus_truth"][0] == pytest.approx(0.1 * R.oop_modes(flat.truth, flat)[0][0], rel=1e-6)     # √1.21 = 1.1
    assert read["frequency_order_is_overlap_pairing"] and read["smallest_overlap2"] == pytest.approx(1.0)


def test_scaling_the_out_of_plane_block_scales_only_its_mode():
    flat = planar_toy()
    scaled = R.oop_scaled(flat.truth, flat.x, 1.21)
    assert R.oop_modes(scaled, flat)[0] == pytest.approx(1.1 * R.oop_modes(flat.truth, flat)[0])
    assert np.allclose(R.oop_scaled(flat.truth, flat.x, 1.0), flat.truth)
    softer = R.Molecule("toy", flat.sym, flat.x, R.oop_scaled(flat.truth, flat.x, 1 / 1.1), flat.truth)
    assert R.fitted_scale(softer) == pytest.approx(1.1, abs=1e-4)


def test_exactly_one_variant_is_judged_two_bonds_with_the_nitrogen_left_out():
    toy = planar_toy()
    hops = np.array([[0, 1, 1, 1], [1, 0, 2, 2], [1, 2, 0, 2], [1, 2, 2, 0]])
    found = R.variants(toy, toy, {i: i for i in range(4)}, np.eye(3), hops)
    judged = [v for v in found if v["judged"]]
    assert len(found) == 2 * len(R.BOND_CUTS) and len(judged) == 1
    assert (judged[0]["bonds"], judged[0]["nitrogen"]) == (R.JUDGED_BONDS, "nitrogen left out")
    assert all(v["rms"] == pytest.approx(0.0, abs=1e-9) for v in found)            # the toy's residual is zero


@needs_pyridine
def test_a_molecules_own_residual_carried_onto_itself_returns_its_truth():
    pyridine = R.load_pyridine()
    n = len(pyridine.sym)
    own = pyridine.truth - pyridine.composite
    identity = {i: i for i in range(n)}
    carried = R.carried_residual(own, identity, np.eye(3), np.zeros((n, n), int), None, set())
    base = R.against_truth(pyridine.composite, pyridine)["rms"]
    assert R.against_truth(pyridine.composite + carried, pyridine)["rms"] < 1e-6
    assert R.against_truth(pyridine.composite - carried, pyridine)["rms"] > 1.5 * base
    assert len(R.oop_modes(pyridine.truth, pyridine)[0]) == n - 3 == 8
