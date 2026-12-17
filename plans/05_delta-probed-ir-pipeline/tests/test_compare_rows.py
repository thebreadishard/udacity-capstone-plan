"""probes/upstream_dfmp2_grad/compare_rows.py on stand-in row files: what it refuses, its two questions (two programs; one
program on two machines) with their lines, and the record it writes. The frequency comparison needs a real molecule's files
and is each comparison run's own."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "probes" / "upstream_dfmp2_grad"))
import compare_rows as C  # a plain import: a skip here would hide a broken tool (CI installs what it needs)

PSI4 = "DF-MP2 psi4 1.11 (a-jkfit / a-ri, frozen 1)"
PYSCF = "DF-MP2 pyscf 2.15.0 draft abc1234 (a-jkfit / a-ri, frozen 1, SCF 1e-10/1e-08)"
ROWS = {"row_00": np.array([0.5, -0.1, 0.0]), "row_03": np.array([0.0, 0.2, 0.3])}


def write(path: Path, method: str, shift: float = 0.0, **changes: object) -> Path:
    fields = {"ks": np.array([0, 3]), "reps": np.array([0]), "step": 0.005, "basis": "tiny", "frozen": 1, "cart": False,
              "coords_bohr": np.zeros((1, 3)), "method": method, **{k: v + shift for k, v in ROWS.items()}, **changes}
    np.savez(path, **fields)
    return path


def run(tmp_path: Path, a: Path, b: Path, *options: str) -> tuple[int, dict]:
    out = tmp_path / "record.json"
    code = C.main([str(a), str(b), "--out", str(out), *options])
    return code, json.loads(out.read_text(encoding="utf-8"))


def test_two_programs_pass_within_the_line_and_the_record_says_which_question(tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    code, record = run(tmp_path, write(tmp_path / "a.npz", PSI4), write(tmp_path / "b.npz", PYSCF, shift=2e-6))
    assert code == 0 and record["verdict"] == "PASS" and record["comparison"] == "two programs"
    assert record["row_line"] == C.ROW_LINE and record["largest_row_difference"] == pytest.approx(2e-6)
    assert record["frequencies"] == "not compared: no --geometry" and not list(tmp_path.glob("*.tmp"))
    assert "2 shared rows" in capsys.readouterr().out


def test_two_programs_fail_above_the_line(tmp_path: Path) -> None:
    code, record = run(tmp_path, write(tmp_path / "a.npz", PSI4), write(tmp_path / "b.npz", PYSCF, shift=2 * C.ROW_LINE))
    assert code == 1 and record["verdict"] == "FAIL"


def test_one_program_on_two_machines_has_the_tight_line(tmp_path: Path) -> None:
    here, near, far = (write(tmp_path / f"{n}.npz", PYSCF, shift=s) for n, s in (("a", 0.0), ("b", 1e-10), ("c", 2e-6)))
    code, record = run(tmp_path, here, near, "--one-program")
    assert code == 0 and record["comparison"] == "one program on two machines" and record["row_line"] == C.ONE_PROGRAM_LINE
    code, record = run(tmp_path, here, far, "--one-program")              # passes the two-program line, not this one
    assert code == 1 and record["verdict"] == "FAIL" and C.ONE_PROGRAM_LINE < 2e-6 < C.ROW_LINE


def test_one_program_with_a_geometry_is_refused_before_any_file_is_read(tmp_path: Path) -> None:
    with pytest.raises(SystemExit, match="--one-program compares rows"):
        C.main(["no_a.npz", "no_b.npz", "--out", str(tmp_path / "r.json"), "--one-program", "--geometry", "g.json"])


@pytest.mark.parametrize("line", [C.ROW_LINE, C.ONE_PROGRAM_LINE])
def test_a_difference_exactly_at_the_line_passes(tmp_path: Path, line: float) -> None:
    one = line == C.ONE_PROGRAM_LINE
    flat = {"row_00": np.zeros(3), "row_03": np.zeros(3)}
    a = write(tmp_path / "a.npz", PYSCF if one else PSI4, **flat)
    b = write(tmp_path / "b.npz", PYSCF, **{k: v + line for k, v in flat.items()})
    code, record = run(tmp_path, a, b, *(["--one-program"] if one else []))
    assert code == 0 and record["largest_row_difference"] == line


def test_each_question_refuses_the_others_files(tmp_path: Path) -> None:
    psi4, pyscf, twin = write(tmp_path / "a.npz", PSI4), write(tmp_path / "b.npz", PYSCF), write(tmp_path / "c.npz", PYSCF)
    with pytest.raises(SystemExit, match="this compares two programs"):
        C.row_differences(pyscf, twin)
    with pytest.raises(SystemExit, match="--one-program, but the files were made by"):
        C.row_differences(psi4, pyscf, one_program=True)


@pytest.mark.parametrize(("changes", "said"), [
    ({"step": 0.01}, "differ in step"),
    ({"ks": np.array([0, 4])}, "differ in ks"),
    ({"basis": "other"}, "differ in basis"),
    ({"frozen": 2}, "differ in frozen"),
    ({"cart": True}, "differ in cart"),
    ({"reps": np.array([1])}, "differ in reps"),
    ({"coords_bohr": np.ones((1, 3))}, "different geometries"),
    ({"coords_bohr": np.zeros((2, 3))}, "different geometries"),
])
def test_files_of_another_plan_or_geometry_are_refused(tmp_path: Path, changes: dict, said: str) -> None:
    with pytest.raises(SystemExit, match=said):
        C.row_differences(write(tmp_path / "a.npz", PSI4), write(tmp_path / "b.npz", PYSCF, **changes))


def test_one_file_twice_no_method_and_no_shared_row_are_refused(tmp_path: Path) -> None:
    a = write(tmp_path / "a.npz", PSI4)
    with pytest.raises(SystemExit, match="given twice"):
        C.row_differences(a, a)
    bare = tmp_path / "bare.npz"
    np.savez(bare, row_00=ROWS["row_00"])
    with pytest.raises(SystemExit, match="names no method"):
        C.row_differences(a, bare)
    other = tmp_path / "other.npz"
    np.savez(other, ks=np.array([0, 3]), reps=np.array([0]), step=0.005, basis="tiny", frozen=1, cart=False,
             coords_bohr=np.zeros((1, 3)), method=PYSCF, row_07=ROWS["row_00"])
    with pytest.raises(SystemExit, match="share no row"):
        C.row_differences(a, other)
