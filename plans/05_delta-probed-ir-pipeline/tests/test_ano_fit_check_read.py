"""The step-0 read's own parts on synthetic row files: which rows count, what is refused, what a replaced file holds, where the
lines fall and what the sentence says."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

PLAN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLAN / "probes"))
import ano_fit_check_read as R  # noqa: E402

PLAN_KS = (0, 1, 2, 5)


def row_file(path: Path, rows: dict[int, np.ndarray], ks: tuple[int, ...] = PLAN_KS) -> Path:
    """A row file in dfmp2_rows.py's layout: the whole plan in `ks`, a `row_` key for each row computed so far."""
    np.savez(path, ks=np.array(ks), method="synthetic", **{f"row_{k:02d}": v for k, v in rows.items()})
    return path


@pytest.fixture
def own(tmp_path: Path) -> Path:
    rng = np.random.default_rng(0)
    return row_file(tmp_path / "own.npz", {k: rng.normal(size=9) for k in PLAN_KS})


def mode(species: str, measured: float, move: float, overlap2: float = 1.0) -> dict:
    return {"species": species, "measured": measured, "own": measured, "replaced": measured + move, "move": move,
            "overlap2": overlap2, "share_on_replaced": 0.5}


def test_replaced_rows_reads_the_rows_held_not_the_plan(own: Path, tmp_path: Path) -> None:
    fit = row_file(tmp_path / "fit.npz", {2: np.arange(9.0), 5: np.ones(9)})
    rows = R.replaced_rows(own, fit, (5, 2))
    assert sorted(rows) == [2, 5]
    assert np.array_equal(rows[2], np.arange(9.0))


@pytest.mark.parametrize(("held", "wanted"), [((2,), (2, 5)), ((2, 5), (2,)), ((), (2,)), ((0, 2), (2, 5))])
def test_replaced_rows_refuses_another_set_of_rows(own: Path, tmp_path: Path, held: tuple[int, ...], wanted: tuple[int, ...]) -> None:
    fit = row_file(tmp_path / "fit.npz", {k: np.ones(9) for k in held})
    with pytest.raises(SystemExit, match="holds rows"):
        R.replaced_rows(own, fit, wanted)


def test_replaced_rows_refuses_a_row_the_own_file_lacks(own: Path, tmp_path: Path) -> None:
    fit = row_file(tmp_path / "fit.npz", {8: np.ones(9)}, ks=(0, 8))
    with pytest.raises(SystemExit, match=r"not rows of own\.npz"):
        R.replaced_rows(own, fit, (8,))


@pytest.mark.parametrize("length", [1, 6])
def test_replaced_rows_refuses_a_row_of_another_shape(own: Path, tmp_path: Path, length: int) -> None:
    fit = row_file(tmp_path / "fit.npz", {2: np.ones(length)})
    with pytest.raises(SystemExit, match="another shape"):
        R.replaced_rows(own, fit, (2,))


def test_replaced_rows_refuses_a_damaged_row(own: Path, tmp_path: Path) -> None:
    row = np.ones(9)
    row[4] = np.nan
    fit = row_file(tmp_path / "fit.npz", {2: row})
    with pytest.raises(SystemExit, match="not finite"):
        R.replaced_rows(own, fit, (2,))


def test_row_changes_tells_largest_rms_and_diagonal_apart(own: Path) -> None:
    with np.load(own) as a:
        new = {5: a["row_05"].copy()}
    new[5][5] -= 2e-4
    new[5][3] += 3e-4
    (change,) = R.row_changes(own, new)
    assert change.k == 5
    assert change.largest == pytest.approx(3e-4)
    assert change.diagonal == pytest.approx(-2e-4)
    assert change.rms == pytest.approx(np.sqrt((4e-8 + 9e-8) / 9))


def test_write_replaced_changes_only_the_given_rows(own: Path, tmp_path: Path) -> None:
    target = tmp_path / "merged.npz"
    R.write_replaced(own, {2: np.full(9, 7.0)}, target)
    with np.load(own) as a, np.load(target) as b:
        assert sorted(a.files) == sorted(b.files)
        assert np.array_equal(b["row_02"], np.full(9, 7.0))
        for name in ("row_00", "row_01", "row_05", "ks"):
            assert np.array_equal(a[name], b[name])
        assert str(b["method"]) == "synthetic"


def test_normal_axis_of_a_tilted_plane() -> None:
    flat = np.array([[0.0, 0.0, 0.0], [2.0, 0.0, 0.0], [0.0, 3.0, 0.0], [2.0, 3.0, 0.0]])
    assert R.normal_axis(flat) == (2, pytest.approx(1.0))
    assert R.normal_axis(flat[:, [2, 0, 1]])[0] == 0
    angle = np.deg2rad(10.0)
    turn = np.array([[1.0, 0.0, 0.0], [0.0, np.cos(angle), -np.sin(angle)], [0.0, np.sin(angle), np.cos(angle)]])
    axis, cosine = R.normal_axis(flat @ turn.T)
    assert axis == 2
    assert cosine == pytest.approx(np.cos(angle))


def test_normal_axis_refuses_a_frame_tilted_past_the_floor() -> None:
    flat = np.array([[0.0, 0.0, 0.0], [2.0, 0.0, 0.0], [0.0, 3.0, 0.0], [2.0, 3.0, 0.0]])
    angle = np.deg2rad(30.0)
    turn = np.array([[1.0, 0.0, 0.0], [0.0, np.cos(angle), -np.sin(angle)], [0.0, np.sin(angle), np.cos(angle)]])
    with pytest.raises(SystemExit, match=r"cosine 0\.866"):
        R.normal_axis(flat @ turn.T)


def test_orbit_groups_equivalent_atoms_of_one_element() -> None:
    square = np.array([[1.0, 0.0, 0.0], [-1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, -1.0, 0.0], [0.0, 0.0, 0.0]])
    assert R.orbit(0, ["H", "H", "H", "H", "C"], square) == [0, 1, 2, 3]
    assert R.orbit(0, ["H", "H", "F", "F", "C"], square) == [0, 1]
    assert R.orbit(4, ["H", "H", "H", "H", "C"], square) == [4]


def test_judged_keeps_out_of_plane_modes_above_the_floor_in_order() -> None:
    freq = {("B2g", 770.0): 790.0, ("Au", 195.0): 186.0, ("Ag", 1380.0): 1400.0, ("B3u", 476.0): 482.0}
    assert R.judged(freq) == [("B3u", 476.0), ("B2g", 770.0)]


@pytest.mark.parametrize(("move", "word"), [(1.0, "HOLDS"), (-1.0, "HOLDS"), (1.01, "MOVES"), (-1.5, "MOVES"), (0.0, "HOLDS")])
def test_outcome_line_is_strictly_over_one(move: float, word: str) -> None:
    got, sentence = R.outcome([mode("B2g", 770.0, move), mode("Au", 581.0, 0.0)], 5, 5, 1.0)
    assert got == word
    assert "partial" not in sentence
    assert "about 0 %" in sentence


def test_outcome_names_the_largest_move_the_partial_read_and_the_tilt() -> None:
    word, sentence = R.outcome([mode("B2g", 770.0, 0.3), mode("Au", 581.0, -0.8)], 2, 5, 0.988)
    assert word == "HOLDS"
    assert "-0.80" in sentence and "Au 581" in sentence
    assert "2 of the 5" in sentence and "half the change" in sentence and "not a verdict" in sentence
    assert "lower bound" not in sentence
    assert "cosine 0.988" in sentence and "about 2 %" in sentence


def test_outcome_names_a_pair_that_is_not_the_same_mode() -> None:
    _, sentence = R.outcome([mode("B2g", 770.0, 0.3, overlap2=0.4), mode("Au", 581.0, 0.1)], 5, 5, 1.0)
    assert "not the same mode" in sentence and "B2g 770" in sentence and "Au 581" not in sentence.split("not the same mode")[1]


def test_outcome_refuses_an_empty_mode_list() -> None:
    with pytest.raises(SystemExit, match="no judged mode"):
        R.outcome([], 2, 5, 1.0)


def test_main_refuses_a_missing_output_folder(tmp_path: Path) -> None:
    with pytest.raises(SystemExit, match="no such folder"):
        R.main([str(tmp_path), str(tmp_path / "fit.npz"), str(tmp_path / "absent" / "read")])
