"""The anchor acceptance read's own parts on synthetic files and numbers: which registry entry counts, which composite, CCSD(T)
Hessian and row file is refused, how modes are paired and sorted into families, where the lines fall and what the sentence says.
The whole path on real files is run by hand on synthetic run folders before a registration (the ledger, 27 Nov 2026)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

PLAN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLAN / "probes"))
import ano_anchor_read as R  # noqa: E402

GOOD = {R.OUT_OF_PLANE: {"n": 2, "rms": 0.1, "largest": 0.2}, R.IN_PLANE: {"n": 3, "rms": 0.5, "largest": -0.6}}
X0 = np.array([[1.0, 0.0, 0.0], [-1.0, 0.5, 0.0], [0.0, -1.0, 0.0], [0.5, 1.0, 0.0]])
TILT = np.array([[1.0, 0.0, 0.0], [0.0, np.cos(0.2), -np.sin(0.2)], [0.0, np.sin(0.2), np.cos(0.2)]])


def judged(**changes: object) -> R.Judged:
    values = {"control": GOOD, "control_weak_pairs": 0, "spread": {"dz": 1e-5, "tz": 1e-5, "ano": R.SPREAD_LINE},
              "n_operations": 4, "ano_lowest": 12.0, "ano_weak_pairs": 0}
    return R.Judged(**{**values, **changes})


def status_file(path: Path, entries: list[dict]) -> Path:
    path.write_text(json.dumps({"anchors": entries}), encoding="utf-8")
    return path


def entry(mol_id: str = "A_x", kind: str = "composite", status: str = "carried") -> dict:
    return {"mol_id": mol_id, "kind": kind, "status": status, "name": "x", "path": "p.npz"}


def row_file(path: Path, held: tuple[int, ...], planned: tuple[int, ...] = (0, 1, 5), bad: float | None = None) -> Path:
    rows = {f"row_{k:02d}": np.full(6, float(k)) for k in held}
    if bad is not None:
        rows[f"row_{held[0]:02d}"][2] = bad
    np.savez(path, ks=np.array(planned), **rows)
    return path


def composite_file(path: Path, **changes: object) -> Path:
    keys = {"coords_bohr": X0, "freq_cm": np.arange(6.0), "status": "VALID", "source_anchor": "cc.npz", "mp2_dz": "dz.npz",
            "mp2_tz": "tz.npz", "planeframe": "", **changes}
    np.savez(path, **{k: v for k, v in keys.items() if v is not None})
    return path


def cc_file(path: Path, **changes: object) -> Path:
    keys = {"H_raw": np.eye(12), "coords_bohr": X0, "status": "VALID", "basis": "cc-pVDZ", "frozen": 3, **changes}
    np.savez(path, **{k: v for k, v in keys.items() if v is not None})
    return path


# ---- the registry and the stored paths

def test_carried_entry_takes_the_one_carried_composite(tmp_path: Path) -> None:
    status = status_file(tmp_path / "s.json", [entry(kind="full"), entry(status="superseded"), entry(), entry("A_y")])
    assert R.carried_entry("A_x", status)["status"] == "carried"


@pytest.mark.parametrize("entries", [[], [entry(kind="full")], [entry(), entry()]])
def test_carried_entry_refuses_none_or_several(tmp_path: Path, entries: list[dict]) -> None:
    with pytest.raises(SystemExit, match="carried composites"):
        R.carried_entry("A_x", status_file(tmp_path / "s.json", entries))


def test_stored_path_keeps_an_absolute_path_and_roots_a_relative_one(tmp_path: Path) -> None:
    assert R.stored_path(str(tmp_path / "a.npz")) == tmp_path / "a.npz"
    assert R.stored_path("probes/a.npz") == R.PLAN / "probes" / "a.npz"


# ---- the carried composite's parts

def test_composite_parts_reads_a_valid_corpus_frame_composite(tmp_path: Path) -> None:
    x0, freq, named = R.composite_parts(composite_file(tmp_path / "c.npz"))
    assert x0.shape == (4, 3) and len(freq) == 6 and named["mp2_tz"] == "tz.npz"


@pytest.mark.parametrize(("changes", "said"), [({"status": "IMAGINARY"}, "status IMAGINARY"), ({"planeframe": "frame.json"}, "plane frame"),
                                              ({"planeframe": None}, "no planeframe")])
def test_composite_parts_refuses(tmp_path: Path, changes: dict, said: str) -> None:
    with pytest.raises(SystemExit, match=said):
        R.composite_parts(composite_file(tmp_path / "c.npz", **changes))


def test_cc_hessian_gives_the_matrix_and_the_frozen_count(tmp_path: Path) -> None:
    H, frozen = R.cc_hessian(cc_file(tmp_path / "cc.npz"), X0)
    assert H.shape == (12, 12) and frozen == 3


@pytest.mark.parametrize(("changes", "said"), [({"status": None}, "no status"), ({"status": "IMAGINARY"}, "status IMAGINARY"),
                                              ({"basis": "cc-pVTZ"}, "at cc-pVTZ"), ({"coords_bohr": X0 + 1e-4}, "coordinates"),
                                              ({"coords_bohr": X0[:3]}, "coordinates")])
def test_cc_hessian_refuses(tmp_path: Path, changes: dict, said: str) -> None:
    with pytest.raises(SystemExit, match=said):
        R.cc_hessian(cc_file(tmp_path / "cc.npz", **changes), X0)


def reference_files(tmp_path: Path, tz_basis: str = "cc-pvtz", tz_frozen: int = 3, method: str | None = None) -> dict[str, str]:
    extra = {} if method is None else {"method": method}
    np.savez(tmp_path / "dz.npz", basis="cc-pvdz", frozen=3, **extra)
    np.savez(tmp_path / "tz.npz", basis=tz_basis, frozen=tz_frozen, **extra)
    return {"mp2_dz": str(tmp_path / "dz.npz"), "mp2_tz": str(tmp_path / "tz.npz")}


def test_reference_rows_names_conventional_rows(tmp_path: Path) -> None:
    assert R.reference_rows(reference_files(tmp_path), 3) == "conventional MP2"


def test_reference_rows_names_df_rows_by_their_method(tmp_path: Path) -> None:
    assert R.reference_rows(reference_files(tmp_path, method="DF-MP2 psi4 1.11 (a / b, frozen 3)"), 3).startswith("DF-MP2 psi4 1.11")


@pytest.mark.parametrize(("options", "frozen"), [({"tz_basis": "cc-pvqz"}, 3), ({"tz_frozen": 4}, 3), ({}, 5)])
def test_reference_rows_refuses_another_basis_or_frozen_count(tmp_path: Path, options: dict, frozen: int) -> None:
    with pytest.raises(SystemExit, match="frozen orbitals; expected"):
        R.reference_rows(reference_files(tmp_path, **options), frozen)


def test_load_held_refuses_a_corpus_geometry_elsewhere(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    composite_file(tmp_path / "c.npz")
    (tmp_path / "geometry.json").write_text(json.dumps({"symbols": ["C"] * 4, "coords_bohr": (X0 + 0.01).tolist(),
                                                        "masses_amu": [12.0] * 4}), encoding="utf-8")
    monkeypatch.setattr(R.CCF, "corpus_dir", lambda mol_id: tmp_path)
    with pytest.raises(SystemExit, match="corpus geometry is not at the composite"):
        R.load_held("A_x", {"path": str(tmp_path / "c.npz")})


# ---- the run's row files

def test_complete_passes_a_whole_file(tmp_path: Path) -> None:
    R.complete(row_file(tmp_path / "r.npz", (0, 1, 5)))


def test_complete_refuses_a_missing_file(tmp_path: Path) -> None:
    with pytest.raises(SystemExit, match="no such row file"):
        R.complete(tmp_path / "absent.npz")


def test_complete_refuses_an_unfinished_file(tmp_path: Path) -> None:
    with pytest.raises(SystemExit, match="2 of the plan's 3 rows — the run"):
        R.complete(row_file(tmp_path / "r.npz", (0, 1)))


def test_complete_refuses_rows_of_another_plan(tmp_path: Path) -> None:
    with pytest.raises(SystemExit, match="2 of the plan's 3 rows and rows of another plan"):
        R.complete(row_file(tmp_path / "r.npz", (0, 1, 2)))


@pytest.mark.parametrize("bad", [np.nan, np.inf])
def test_complete_refuses_a_value_that_is_not_finite(tmp_path: Path, bad: float) -> None:
    with pytest.raises(SystemExit, match="not finite"):
        R.complete(row_file(tmp_path / "r.npz", (0, 1, 5), bad=bad))


def test_levels_carry_the_frozen_count_and_the_registered_fitting_sets() -> None:
    levels = R.levels(9)
    assert {level.frozen for level in levels.values()} == {9}
    assert (levels["ano"].basis, levels["ano"].scf_fit, levels["ano"].mp2_fit) == ("ano-pvqz", "cc-pvqz-jkfit", "cc-pvqz-ri")


def test_run_hessians_refuses_before_reading_when_a_file_is_missing(tmp_path: Path) -> None:
    held = R.Held(["C"] * 4, X0, np.full(4, 12.0), np.eye(12), {}, "conventional MP2", np.arange(6.0), 3, "p.npz")
    with pytest.raises(SystemExit, match=r"rows_mp2_ccpvdz\.npz: no such row file"):
        R.run_hessians(tmp_path, held)


# ---- modes, pairs and families

def test_modes_refuses_a_hessian_that_is_not_finite() -> None:
    held = R.Held(["C"] * 4, X0, np.full(4, 12.0), np.eye(12), {}, "conventional MP2", np.arange(6.0), 3, "p.npz")
    H = np.eye(12)
    H[0, 1] = np.nan
    with pytest.raises(SystemExit, match="not finite"):
        R.modes(H, held)


def test_pair_finds_a_permutation_and_its_overlaps() -> None:
    V = np.eye(4)[:, :3]
    cols, overlap2 = R.pair(V, V[:, [2, 0, 1]])
    assert cols.tolist() == [1, 2, 0]
    assert np.allclose(overlap2, 1.0)


def test_pair_reports_a_mixed_mode() -> None:
    V = np.eye(3)[:, :2]
    c = np.sqrt(0.5)
    mixed = np.array([[c, -c], [c, c], [0.0, 0.0]])
    assert np.allclose(R.pair(V, mixed)[1], 0.5)


@pytest.mark.parametrize(("a", "b"), [(3, 2), (2, 3)])
def test_pair_refuses_another_number_of_modes(a: int, b: int) -> None:
    with pytest.raises(SystemExit, match="same number of modes"):
        R.pair(np.eye(4)[:, :a], np.eye(4)[:, :b])


def test_plane_normal_follows_a_tilted_plane() -> None:
    assert abs(R.plane_normal(X0 @ TILT.T) @ (TILT @ np.array([0.0, 0.0, 1.0]))) == pytest.approx(1.0)


def test_plane_normal_refuses_a_molecule_that_is_not_planar() -> None:
    lifted = X0.copy()
    lifted[3, 2] = 0.5
    with pytest.raises(SystemExit, match="not planar"):
        R.plane_normal(lifted)


def test_families_by_wavenumber_first_then_by_the_share_along_the_normal() -> None:
    normal, in_plane = TILT @ np.array([0.0, 0.0, 1.0]), TILT @ np.array([1.0, 0.0, 0.0])
    mostly_out = 0.8 * normal + 0.6 * in_plane              # share 0.64
    mostly_in = 0.6 * normal + 0.8 * in_plane               # share 0.36
    V = np.stack([np.tile(v, 4) for v in (mostly_out, mostly_in, in_plane, normal)], axis=1)
    kinds = R.families(np.array([700.0, 1200.0, 2500.0, 3100.0]), V, X0 @ TILT.T)
    assert kinds == [R.OUT_OF_PLANE, R.IN_PLANE, R.XH_STRETCH, R.XH_STRETCH]


def test_by_family_gives_rms_and_signed_largest_and_leaves_out_an_empty_family() -> None:
    out = R.by_family(np.array([3.0, -4.0, 1.0]), [R.OUT_OF_PLANE, R.OUT_OF_PLANE, R.IN_PLANE])
    assert set(out) == {R.OUT_OF_PLANE, R.IN_PLANE}
    assert out[R.OUT_OF_PLANE] == {"n": 2, "rms": pytest.approx(np.sqrt(12.5)), "largest": -4.0}


# ---- the outcome

def test_outcome_accepts_on_the_lines() -> None:
    word, sentence = R.outcome(judged())
    assert word == "ACCEPTED"
    assert "not judged" in sentence and "weak check" not in sentence


def test_outcome_without_a_control_judges_nothing() -> None:
    control = {**GOOD, R.IN_PLANE: {"n": 3, "rms": 0.51, "largest": 0.9}}
    word, sentence = R.outcome(judged(control=control, ano_lowest=-50.0, spread={"dz": 1.0, "ano": 1.0}))
    assert word == "NO OUTCOME"
    assert "other in plane 0.51" in sentence and "imaginary" not in sentence


def test_outcome_names_the_control_s_weak_pairs_when_the_control_misses() -> None:
    control = {R.IN_PLANE: {"n": 3, "rms": 0.9, "largest": 0.9}}
    assert "3 modes are not the same mode in the reference and the control" in R.outcome(judged(control=control, control_weak_pairs=3))[1]


def test_outcome_treats_a_control_that_is_not_a_number_as_missed() -> None:
    control = {R.OUT_OF_PLANE: {"n": 2, "rms": float("nan"), "largest": 0.0}}
    assert R.outcome(judged(control=control))[0] == "NO OUTCOME"


@pytest.mark.parametrize(("changes", "said"), [
    ({"spread": {"dz": 1e-5, "ano": 1.1e-4}}, "spread of the ano-pVQZ rows"),
    ({"spread": {"dz": 1.1e-4, "ano": 1e-5}}, "spread of the cc-pVDZ rows"),
    ({"spread": {"dz": 1e-5, "ano": float("nan")}}, "spread of the ano-pVQZ rows"),
    ({"ano_lowest": -3.0}, "imaginary mode"), ({"ano_lowest": 0.0}, "imaginary mode"),
    ({"n_operations": 1, "spread": {"dz": 0.0, "ano": 0.0}}, "no symmetry operation")])
def test_outcome_refuses_past_a_line(changes: dict, said: str) -> None:
    word, sentence = R.outcome(judged(**changes))
    assert word == "REFUSED"
    assert said in sentence and "keeps its current composite" in sentence


def test_outcome_says_that_one_operation_is_a_weak_check() -> None:
    word, sentence = R.outcome(judged(n_operations=2))
    assert word == "ACCEPTED" and "a weak check" in sentence


def test_outcome_names_modes_that_are_not_the_same() -> None:
    assert "2 modes are not the same mode in the reference and the ano-pVQZ" in R.outcome(judged(ano_weak_pairs=2))[1]


# ---- the pin, the page, the command line

def fake_read(monkeypatch: pytest.MonkeyPatch, carried: np.ndarray) -> None:
    held = R.Held(["C"] * 4, X0, np.full(4, 12.0), np.zeros((12, 12)), {"dz": np.zeros((12, 12)), "tz": np.zeros((12, 12))},
                  "conventional MP2", carried, 3, "p.npz")
    monkeypatch.setattr(R, "carried_entry", lambda mol_id, status: {"name": "x", "path": "p.npz"})
    monkeypatch.setattr(R, "load_held", lambda mol_id, entry: held)
    monkeypatch.setattr(R, "run_hessians", lambda run, held: ({}, {}, {}))
    monkeypatch.setattr(R, "modes", lambda H, held: (np.array([100.0, 200.0]), np.eye(12)[:, :2]))


@pytest.mark.parametrize("carried", [np.array([100.0, 200.02]), np.array([100.0, 200.0, 300.0])])
def test_read_refuses_when_the_rebuilt_reference_is_not_the_carried_composite(monkeypatch: pytest.MonkeyPatch, carried: np.ndarray) -> None:
    fake_read(monkeypatch, carried)
    with pytest.raises(SystemExit, match="does not build what is carried"):
        R.read("A_x", Path("run"))


def test_report_holds_the_tables_and_the_outcome_and_says_what_the_control_measures() -> None:
    record = {"mol_id": "A_x", "name": "x", "composite": "p.npz", "reference_rows": "conventional MP2", "run": "run",
              "psi4": {"dz": "1.11"}, "frozen": 6, "pin_cm": 0.0, "symmetry_operations": 4, "symmetry_spread": {"ano": 1e-5},
              "control_by_family": GOOD, "moves_by_family": GOOD,
              "modes": [{"family": R.OUT_OF_PLANE, "reference": 700.0, "control": 700.1, "ano": 720.0, "move": 20.0,
                         "overlap2_control": 1.0, "overlap2": 0.99}],
              "outcome": "ACCEPTED", "sentence": "s"}
    text = R.report(record)
    assert "| out of plane | 2 | 0.10 | 0.10 | +0.20 |" in text
    assert "| out of plane | 700.00 | 700.10 | 720.00 | +20.00 | 1.00 | 0.99 |" in text
    assert "the control measures the DF swap" in text
    assert "repeatability of the run" in R.report({**record, "reference_rows": "DF-MP2 psi4 1.11 (a / b, frozen 6)"})
    assert text.rstrip().endswith("**Outcome: ACCEPTED** — s.")


def test_main_refuses_an_output_folder_that_is_not_there(tmp_path: Path) -> None:
    with pytest.raises(SystemExit, match="no such folder"):
        R.main(["A_x", str(tmp_path), str(tmp_path / "absent" / "read")])
