"""probes/upstream_dfmp2_grad/pyscf_rows.py without pyscf: which options combine, and what is taken as the orbital basis."""
from __future__ import annotations

import argparse
import sys
import types
from pathlib import Path

import numpy as np
import pytest

PROBES = Path(__file__).resolve().parents[1] / "probes"
sys.path.insert(0, str(PROBES))
sys.path.insert(0, str(PROBES / "upstream_dfmp2_grad"))
R = pytest.importorskip("pyscf_rows")
import draft_env as E  # noqa: E402  after the skip of a machine without the probes' imports
from dfmp2_rows import Fitting, RowsPlan  # noqa: E402

GOOD_LIKE = {"like": "rows.npz", "symbols_from": "geometry.json"}
GOOD_GEOMETRY = {"geometry": "geometry.json", "basis": "ano-pvqz"}


def arguments(**given: str | int | None) -> argparse.Namespace:
    names = ("like", "symbols_from", "geometry", "basis", "basis_file", "df_basis_scf", "df_basis_mp2")
    return argparse.Namespace(**{name: given.get(name) for name in names},
                              pyscf_log_level=given.get("pyscf_log_level", R.HEARTBEAT_LEVEL))


def test_a_plan_from_a_row_file_or_from_a_geometry_is_accepted(tmp_path: Path) -> None:
    basis = tmp_path / "ano.nwchem.txt"
    basis.write_text("BASIS", encoding="utf-8")
    R.refuse_bad_arguments(arguments(**GOOD_LIKE))
    R.refuse_bad_arguments(arguments(**GOOD_GEOMETRY))
    R.refuse_bad_arguments(arguments(**GOOD_GEOMETRY, basis_file=str(basis), df_basis_scf="cc-pvqz-jkfit", df_basis_mp2="cc-pvqz-ri"))
    R.refuse_bad_arguments(arguments(**GOOD_LIKE, basis_file=str(basis), df_basis_scf="cc-pvqz-jkfit", df_basis_mp2="cc-pvqz-ri"))


@pytest.mark.parametrize(("given", "said"), [
    ({}, "give the plan once"),
    ({**GOOD_LIKE, **GOOD_GEOMETRY}, "give the plan once"),
    ({"like": "rows.npz"}, "--like takes --symbols-from"),
    ({**GOOD_LIKE, "basis": "cc-pvtz"}, "--basis belongs to --geometry"),
    ({"geometry": "geometry.json"}, "--geometry takes --basis"),
    ({**GOOD_GEOMETRY, "symbols_from": "geometry.json"}, "--symbols-from belongs to --like"),
    ({**GOOD_LIKE, "df_basis_scf": "cc-pvqz-jkfit"}, "both fitting sets"),
    ({**GOOD_GEOMETRY, "df_basis_mp2": "cc-pvqz-ri"}, "both fitting sets"),
    ({**GOOD_GEOMETRY, "basis_file": "no/such/file.txt", "df_basis_scf": "a-jkfit", "df_basis_mp2": "a-ri"}, "no basis file"),
    ({**GOOD_GEOMETRY, "basis_file": __file__}, "no fitting sets of its name"),
    ({**GOOD_GEOMETRY, "pyscf_log_level": 4}, "--pyscf-log-level takes 5 to 9, not 4"),
    ({**GOOD_GEOMETRY, "pyscf_log_level": 10}, "--pyscf-log-level takes 5 to 9, not 10"),
])
def test_options_that_do_not_combine_are_refused(given: dict[str, str | int], said: str) -> None:
    with pytest.raises(SystemExit, match=said):
        R.refuse_bad_arguments(arguments(**given))


def test_the_log_level_is_the_heartbeat_unless_asked_and_is_accepted_up_to_the_highest() -> None:
    line = ["--geometry", "geometry.json", "--basis", "ano-pvqz", "--out", "rows.npz"]
    assert R.parser().parse_args(line).pyscf_log_level == R.HEARTBEAT_LEVEL
    assert R.parser().parse_args([*line, "--pyscf-log-level", "6"]).pyscf_log_level == 6
    R.refuse_bad_arguments(arguments(**GOOD_GEOMETRY, pyscf_log_level=6))
    R.refuse_bad_arguments(arguments(**GOOD_GEOMETRY, pyscf_log_level=R.MAX_LEVEL))


class _MoleculeAsked(Exception):
    """Raised by the stand-in molecule builder, so that no calculation starts."""


@pytest.mark.parametrize(("given", "level"), [((), 5), ((6,), 6)])
def test_the_gradient_builds_its_molecule_at_the_machines_log_level(
        monkeypatch: pytest.MonkeyPatch, tmp_path: Path, given: tuple[int, ...], level: int) -> None:
    asked: list[int] = []

    def stand_in(stream: object, level: int, **build: object) -> None:
        asked.append(level)
        raise _MoleculeAsked

    monkeypatch.setitem(sys.modules, "pyscf", types.SimpleNamespace(df=None, mp=None, scf=None))
    monkeypatch.setattr(R, "pyscf_mole", stand_in)
    plan = RowsPlan("like.npz", ("N", "H"), np.zeros((2, 3)), (0,), (0,), 0.005, "ano-pvqz", 1, False)
    fitting = Fitting.named_after("x", "cc-pvqz-jkfit", "cc-pvqz-ri")
    with open(tmp_path / "pyscf.log", "w", encoding="utf-8") as log, pytest.raises(_MoleculeAsked):
        R.gradient(plan, fitting, np.zeros(6), R.Machine(1000.0, log, *given), E.ROWS_SCF)
    assert asked == [level]


def test_the_method_text_names_the_basis_file_when_there_is_one() -> None:
    plan = RowsPlan("like.npz", ("N", "H"), np.zeros((2, 3)), (0,), (0,), 0.005, "ano-pvqz", 1, False)
    draft, fitting = E.Draft(Path("/worktree"), "abc1234", "2.15.0"), Fitting.named_after("x", "cc-pvqz-jkfit", "cc-pvqz-ri")
    plain = R.method_text(draft, plan, fitting, E.ROWS_SCF)
    marked = R.method_text(draft, plan, fitting, E.ROWS_SCF, "0123456789ab")
    assert plain == "DF-MP2 pyscf 2.15.0 draft abc1234 (cc-pvqz-jkfit / cc-pvqz-ri, frozen 1, SCF 1e-10/1e-08)"
    assert marked == "DF-MP2 pyscf 2.15.0 draft abc1234 (cc-pvqz-jkfit / cc-pvqz-ri, frozen 1, SCF 1e-10/1e-08, basis file 0123456789ab)"


def test_a_files_mark_is_twelve_digits_of_its_sha256(tmp_path: Path) -> None:
    first, second = tmp_path / "a.txt", tmp_path / "b.txt"
    first.write_text("BASIS one", encoding="utf-8")
    second.write_text("BASIS two", encoding="utf-8")
    assert len(E.file_mark(str(first))) == 12
    assert E.file_mark(str(first)) != E.file_mark(str(second))


def test_with_a_file_every_element_of_the_molecule_is_read_from_it_and_a_missing_one_is_refused(tmp_path: Path) -> None:
    pytest.importorskip("pyscf")
    basis = tmp_path / "tiny.nwchem.txt"
    basis.write_text("BASIS \"ao basis\" SPHERICAL PRINT\n#BASIS SET: (1s) -> [1s]\nH    S\n      1.0   1.0\n"
                     "#BASIS SET: (1s) -> [1s]\nN    S\n      2.0   1.0\nEND\n", encoding="utf-8")
    loaded = E.file_basis(str(basis), ("N", "H", "H"))
    assert sorted(loaded) == ["H", "N"]
    assert loaded["N"] == [[0, [2.0, 1.0]]]
    with pytest.raises(SystemExit, match="does not hold every element"):
        E.file_basis(str(basis), ("N", "S"))
