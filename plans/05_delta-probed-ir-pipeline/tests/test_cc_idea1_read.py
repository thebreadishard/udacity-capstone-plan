"""probes/cc_idea1_read.py on synthetic records: the registered lines' edges, the refusals of rows, runs and basis files, the
shared out-of-plane block, the replaced block in a tilted frame. On held data: with cc-pVDZ's own difference the construction
returns recipe 5, and the whole read on a lane folder made from that difference gives recipe 5's number and NO GAIN."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

PLAN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLAN / "probes"))
import cc_composite_full_check as C  # noqa: E402  (probes is not a package)
import cc_idea1_read as R  # noqa: E402
import e8_symmetry as SYM  # noqa: E402

A = R.A
INPUTS = A.Inputs()
PLANEFRAME = PLAN / "probes" / "results_m1" / "anchor_oop_checks_2026-11-05" / "benzene_planeframe.json"
HELD = all(p.exists() for p in (PLANEFRAME, INPUTS.force_field / "qff_report.npz", INPUTS.corpus / "geometry.json", INPUTS.cc_dz, INPUTS.cc_tz,
                                INPUTS.mp2_dz_conventional, INPUTS.mp2_tz_conventional, A.row_path(R.ANO_ROWS, "mp2_anopvqz"),
                                A.row_path(R.ANO_ROWS, A.STEP_FROM)))
needs_held = pytest.mark.skipif(not HELD, reason="benzene's held Hessians and the ANO test's rows (git-ignored data) are not in this checkout")
LEVEL = R.Level(0.005, 2)
BASIS_PATH = "/mnt/c/somewhere/basis/" + R.BASIS_FILE
# the first line the runner wrote in the lane's smoke on ethylene (26 Nov), with its path shortened
E8_LINE = ("[2026-11-26 14:29:12] E8 FD Hessian: 6 atoms, {basis}, frozen {frozen} (derived from the elements: {frozen}), step {step} bohr, "
           "36 displacements, 2 threads, max_memory 2000 MB, explicit (T) lambda, fast (T) density kernel, fast (T) lambda kernel")


# ---- the lines

@pytest.mark.parametrize(("rms", "recipe5", "said"), [
    (2.0, 7.12, "PASS"),
    (1.5, 2.2, "PASS"),
    (2.01, 7.12, "GAIN"),
    (6.12, 7.12, "GAIN"),
    (6.13, 7.12, "NO GAIN"),
    (7.5, 7.12, "NO GAIN"),
])
def test_lines_at_their_edges(rms, recipe5, said):
    assert R.outcome(rms, recipe5) == said


def test_an_rms_within_the_density_fitting_margin_of_a_line_is_flagged():
    assert R.near_a_line(2.3, 7.12) and R.near_a_line(6.5, 7.12) and R.near_a_line(1.7, 7.12)
    assert not R.near_a_line(4.0, 7.12) and not R.near_a_line(7.0, 7.12)


def test_a_failed_check_is_named_with_its_rows():
    fine = R.Block(np.zeros((9, 9)), 1e-4, 1e-4)
    assert R.check_problem({"CCSD(T)/ano-pVDZ": fine, "MP2/ano-pVDZ": fine}) is None
    assert "MP2/ano-pVDZ: symmetry spread" in R.check_problem({"CCSD(T)/ano-pVDZ": fine, "MP2/ano-pVDZ": R.Block(np.zeros((9, 9)), 2e-4, 0.0)})
    assert "CCSD(T)/ano-pVDZ: one element" in R.check_problem({"CCSD(T)/ano-pVDZ": R.Block(np.zeros((9, 9)), 0.0, float("nan"))})


# ---- a planar toy with symmetry: ethylene, its out-of-plane block a function of distance and elements

def ethylene() -> C.PlaneFrame:
    coords = np.array([[1.2652, 0.0, 0.0], [-1.2652, 0.0, 0.0], [2.332, 1.741, 0.0], [2.332, -1.741, 0.0], [-2.332, 1.741, 0.0],
                       [-2.332, -1.741, 0.0]])
    return C.PlaneFrame(["C", "C", "H", "H", "H", "H"], coords, np.array([12.0, 12.0, 1.0, 1.0, 1.0, 1.0]), np.eye(3), np.zeros(3))


def model_block(pf: C.PlaneFrame) -> np.ndarray:
    """A z×z block that every symmetry operation of the molecule leaves alone."""
    weight = {("C", "C"): 1.3, ("C", "H"): 1.0, ("H", "C"): 1.0, ("H", "H"): 0.7}
    n = len(pf.symbols)
    return np.array([[weight[pf.symbols[i], pf.symbols[j]] * np.exp(-0.3 * np.linalg.norm(pf.coords[i] - pf.coords[j])) for j in range(n)]
                     for i in range(n)])


def unique_ks(pf: C.PlaneFrame) -> list[int]:
    _, reps = SYM.unique_displacements(SYM.point_group_ops(pf.symbols, pf.coords), len(pf.symbols))
    return [3 * i + 2 for i in reps]


def model_rows(path: Path, pf: C.PlaneFrame, **changed: object) -> Path:
    block, ks, rows = model_block(pf), unique_ks(pf), {}
    for k in ks:
        row = np.zeros(3 * len(pf.symbols))
        row[2::3] = block[k // 3]
        rows[f"row_{k:02d}"] = row
    content = {"ks": np.array(ks), "step": LEVEL.step, "basis": BASIS_PATH, "frozen": LEVEL.frozen, "cart": False, "coords_bohr": pf.coords}
    return C.save_npz(path, **(content | rows | changed))


def test_the_shared_block_is_the_rows_block_with_its_spread_and_the_element_two_rows_hold(tmp_path):
    pf = ethylene()
    ks = unique_ks(pf)
    block_r, spread, asymmetry = C.oop_block(model_rows(tmp_path / "rows", pf), pf)
    assert len(ks) == 2
    assert np.allclose(block_r[2::3, 2::3], model_block(pf)) and np.all(block_r[0::3] == 0.0) and np.all(block_r[1::3] == 0.0)
    assert spread < 1e-12 and asymmetry < 1e-12
    skewed = np.zeros(18)
    skewed[2::3] = model_block(pf)[ks[0] // 3]
    skewed[ks[1]] += 5e-4
    assert C.oop_block(model_rows(tmp_path / "skewed", pf, **{f"row_{ks[0]:02d}": skewed}), pf)[2] == pytest.approx(5e-4)
    with pytest.raises(SystemExit, match="not at the plane-frame geometry"):
        C.oop_block(model_rows(tmp_path / "moved", pf, coords_bohr=pf.coords + 1e-4), pf)


@pytest.mark.parametrize(("changed", "said"), [
    ({"step": 0.01}, "step, frozen core and Cartesian functions"),
    ({"frozen": 0}, "step, frozen core and Cartesian functions"),
    ({"cart": True}, "step, frozen core and Cartesian functions"),
    ({"basis": "cc-pvdz"}, "not the file"),
])
def test_mp2_rows_of_another_step_core_function_kind_or_basis_are_refused(tmp_path, changed, said):
    with pytest.raises(SystemExit, match=said):
        R.mp2_block(model_rows(tmp_path / "rows", ethylene(), **changed), ethylene(), LEVEL)


def test_mp2_rows_are_read_and_missing_ones_named(tmp_path):
    assert R.mp2_block(model_rows(tmp_path / "rows", ethylene()), ethylene(), LEVEL).spread < 1e-12
    with pytest.raises(SystemExit, match="the lane's MP2 piece did not finish"):
        R.mp2_block(tmp_path / "absent.npz", ethylene(), LEVEL)


# ---- the runner's folder and the basis file's record

def e8_run(folder: Path, pf: C.PlaneFrame, checked: bool = True, starts: tuple[tuple[str, int, float], ...] = ((BASIS_PATH, 2, 0.005),),
           shift: float = 0.0, leave_out: str = "") -> Path:
    """A folder as e8_cc_hessian_fd.py leaves it for the toy's unique out-of-plane coordinates, the gradients from the model block."""
    folder.mkdir()
    C.save_npz(folder / "reference.npz", coords_bohr=pf.coords + shift, two_route_checked=checked)
    (folder / "e8_fd.log").write_text("\n".join(E8_LINE.format(basis=b, frozen=f, step=s) for b, f, s in starts) + "\n", encoding="utf-8")
    for k in unique_ks(pf):
        row = np.zeros(3 * len(pf.symbols))
        row[2::3] = model_block(pf)[k // 3]
        for sign, name in ((1.0, "p"), (-1.0, "m")):
            if f"{k:02d}_{name}" != leave_out:
                np.save(folder / f"grad_{k:02d}_{name}.npy", (sign * LEVEL.step * row).reshape(-1, 3))
    return folder


def test_cc_rows_are_the_central_difference_of_the_runs_gradients(tmp_path):
    pf = ethylene()
    rows = R.write_cc_rows(e8_run(tmp_path / "run", pf), unique_ks(pf), pf, LEVEL, tmp_path / "cc_rows")
    with np.load(rows) as z:
        assert (str(z["basis"]), float(z["step"]), int(z["frozen"])) == (R.BASIS_FILE, LEVEL.step, LEVEL.frozen)
    assert np.allclose(C.oop_block(rows, pf)[0][2::3, 2::3], model_block(pf))


@pytest.mark.parametrize(("made", "said"), [
    ({"shift": 1e-4}, "not the plane-frame geometry"),
    ({"starts": (("cc-pvdz", 2, 0.005),)}, "1 of the log's 1 starts are not in"),
    ({"starts": ((BASIS_PATH, 2, 0.005), ("cc-pvdz", 2, 0.005))}, "1 of the log's 2 starts are not in"),
    ({"starts": ((BASIS_PATH, 2, 0.01),)}, "1 of the log's 1 starts are not in"),
    ({"starts": ((BASIS_PATH, 0, 0.005),)}, "1 of the log's 1 starts are not in"),
    ({"starts": (("/b/aug-" + R.BASIS_FILE.replace(".nwchem", "x.nwchem"), 2, 0.005),)}, "starts are not in"),
    ({"starts": ()}, "0 of the log's 0 starts"),
    ({"leave_out": "02_m"}, r"grad_02_m\.npy missing — the lane's CCSD\(T\) piece did not finish"),
])
def test_a_run_at_another_geometry_basis_step_or_core_or_an_unfinished_one_is_refused(tmp_path, made, said):
    pf = ethylene()
    with pytest.raises(SystemExit, match=said):
        R.write_cc_rows(e8_run(tmp_path / "run", pf, **made), unique_ks(pf), pf, LEVEL, tmp_path / "cc_rows")


def test_unchecked_kernels_are_the_registered_no_outcome(tmp_path):
    pf = ethylene()
    with pytest.raises(R.NoOutcome, match="two-route check has not passed"):
        R.write_cc_rows(e8_run(tmp_path / "run", pf, checked=False), unique_ks(pf), pf, LEVEL, tmp_path / "cc_rows")


def test_a_lane_folder_of_another_basis_file_or_of_none_is_refused(tmp_path):
    with pytest.raises(SystemExit, match=r"not a folder of cc_idea1_oop\.sh"):
        R.require_basis(tmp_path)
    (tmp_path / R.SHA_RECORD).write_text("0" * 64 + "  ano-pvdz.nwchem.txt\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="the registered one is"):
        R.require_basis(tmp_path)
    (tmp_path / R.SHA_RECORD).write_text(R.BASIS_SHA256 + "  ano-pvdz.nwchem.txt\n", encoding="utf-8")
    R.require_basis(tmp_path)


# ---- the construction

def test_only_the_out_of_plane_block_of_a_tilted_frame_is_replaced_and_by_the_sum_of_the_three_parts():
    rng = np.random.default_rng(4)
    V = np.linalg.qr(rng.normal(size=(3, 3)))[0]
    T = C.plane_rotation(V, 3)
    H5, M_qz, cc_r, mp2_r = ((lambda a: a + a.T)(rng.normal(size=(9, 9))) for _ in range(4))
    made_r = T.T @ R.with_ano_difference(H5, V, M_qz, cc_r, mp2_r) @ T
    z = np.arange(2, 9, 3)
    ip = np.array([k for k in range(9) if k % 3 != 2])
    assert np.allclose(made_r[np.ix_(z, z)], (T.T @ M_qz @ T + cc_r - mp2_r)[np.ix_(z, z)])
    assert not np.allclose(made_r[np.ix_(z, z)], (T @ M_qz @ T.T + cc_r - mp2_r)[np.ix_(z, z)])
    assert np.allclose(made_r[np.ix_(ip, ip)], (T.T @ H5 @ T)[np.ix_(ip, ip)]) and np.allclose(made_r[np.ix_(z, ip)], (T.T @ H5 @ T)[np.ix_(z, ip)])


@pytest.fixture(scope="module")
def benzene() -> dict:
    frame, sym, x0 = A.load_frame(INPUTS)
    pf = C.load_planeframe(PLANEFRAME)
    T = C.plane_rotation(pf.V, len(sym))
    cc_dz = A.conventional_parts(INPUTS, sym, x0)[0]["dz"]
    mp2_dz = A.hessians(R.ANO_ROWS, [A.STEP_FROM], sym, x0)[0][A.STEP_FROM]
    return {"frame": frame, "sym": sym, "x0": x0, "pf": pf, "cc_r": T.T @ cc_dz @ T, "mp2_r": T.T @ mp2_dz @ T}


@needs_held
def test_with_the_cc_pvdz_difference_the_construction_is_recipe_5_which_reads_as_on_26_november(benzene):
    H5, M_qz, read5 = R.recipe5(benzene["frame"], benzene["sym"], benzene["x0"], INPUTS)
    same = R.with_ano_difference(H5, benzene["pf"].V, M_qz, benzene["cc_r"], benzene["mp2_r"])
    assert np.abs(same - H5).max() < 1e-12
    assert A.group_rms(read5.corrected)[R.OOP] == pytest.approx(R.RECIPE5_PIN_CM, abs=R.PIN_TOL_CM)


def lane_folder(folder: Path, b: dict, element_shift: float = 0.0, checked: bool = True) -> Path:
    """A lane folder whose rows are cut from the held cc-pVDZ Hessians: the read of it must return recipe 5."""
    pf, step = b["pf"], 0.005
    (folder / R.CC_DIR).mkdir(parents=True)
    (folder / R.SHA_RECORD).write_text(R.BASIS_SHA256 + "  " + R.BASIS_FILE + "\n", encoding="utf-8")
    C.save_npz(folder / R.CC_DIR / "reference.npz", coords_bohr=pf.coords, two_route_checked=checked)
    (folder / R.CC_DIR / "e8_fd.log").write_text(E8_LINE.format(basis=BASIS_PATH, frozen=6, step=step) + "\n", encoding="utf-8")
    mp2 = {}
    for k in (2, 20):
        for sign, name in ((1.0, "p"), (-1.0, "m")):
            np.save(folder / R.CC_DIR / f"grad_{k:02d}_{name}.npy", (sign * step * b["cc_r"][k]).reshape(-1, 3))
        mp2[f"row_{k:02d}"] = b["mp2_r"][k].copy()
    mp2["row_02"][20] += element_shift
    C.save_npz(folder / R.MP2_ROWS, ks=np.array([2, 20]), step=step, basis=BASIS_PATH, frozen=6, cart=False, coords_bohr=pf.coords, **mp2)
    return folder


@needs_held
def test_the_whole_read_on_the_cc_pvdz_difference_gives_recipe_5s_number_and_no_gain(tmp_path, benzene):
    record = R.read(lane_folder(tmp_path / "lane", benzene), PLANEFRAME)
    assert record["outcome"] == "NO GAIN" and not record["near_a_line"]
    assert record["ano_dz"]["rms"][R.OOP] == pytest.approx(record["recipe5"]["rms"][R.OOP], abs=1e-3)       # rows cut and symmetrised again
    assert (tmp_path / "lane" / R.CC_ROWS).exists()
    assert "**Outcome (registered lines): NO GAIN**" in R.report(record)


@needs_held
@pytest.mark.parametrize(("made", "reason"), [
    ({"element_shift": 5e-4}, "MP2/ano-pVDZ: one element from two rows"),
    ({"checked": False}, "two-route check has not passed"),
])
def test_a_failed_check_is_a_no_outcome_record_that_keeps_recipe_5(tmp_path, benzene, made, reason):
    record = R.read(lane_folder(tmp_path / "lane", benzene, **made), PLANEFRAME)
    assert record["outcome"] == "NO OUTCOME" and reason in record["reason"] and "ano_dz" not in record
    assert record["recipe5"]["rms"][R.OOP] == pytest.approx(R.RECIPE5_PIN_CM, abs=R.PIN_TOL_CM)
    assert reason in R.report(record)[-1]


@needs_held
def test_a_recipe_5_that_does_not_read_as_registered_is_a_no_outcome(tmp_path, benzene, monkeypatch):
    monkeypatch.setattr(R, "RECIPE5_PIN_CM", 9.0)
    record = R.read(lane_folder(tmp_path / "lane", benzene), PLANEFRAME)
    assert record["outcome"] == "NO OUTCOME" and "the read itself is off" in record["reason"]
