"""probes/measured_fundamentals_extract.py on made-up table rows: a cell is a number, nothing or refused; the Wilson label is
a number or a spelled-out motion with its bond, also when its glyph sits on the row above; a mode row takes the species it
stands under, across pages; a value is recorded per experimental column that holds one, without a tier; a value shared by two
modes is noted on both; tables that read differently are refused; the committed file has the pinned checksum."""
import dataclasses
import hashlib
import sys
from collections.abc import Callable
from pathlib import Path

import pytest

PLAN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLAN / "probes"))
import measured_fundamentals_extract as F  # noqa: E402  probes are scripts, found through the path set above

PAPERS = PLAN.parents[1] / "Papers" / "open_2026-11-28"
COMMITTED = PLAN / "probes" / "measured_spectra" / "fundamentals_benzonitrile_2026-11-28.csv"
NU = "]"            # the nu glyph as this PDF's text layer gives it
Rows = list[tuple[float, list[tuple[float, str]]]]


def mode_row(number: int, kwon: str = "3,080", rajasekhar: str | None = "3,106", wilson: tuple[str, ...] = ("20a",),
             anharmonic: str | None = "3,148") -> list[tuple[float, str]]:
    row = [(63.0, f"{NU}{number}"), *[(93.0 + 6 * i, w) for i, w in enumerate(wilson)], (125.0, NU), (131.0, "CH"), (160.0, kwon),
           (201.0, "3,207"), (283.0, "3,210"), (343.0, "2.40"), (426.0, "2.19")]
    row += [(242.0, rajasekhar)] if rajasekhar else []
    row += [(391.0, anharmonic)] if anharmonic else []
    return sorted(row)


def fake_pages(page8: Rows, page9: Rows | None = None) -> Callable[[Path, int], tuple]:
    """A stand-in for page_rows."""
    return lambda _pdf, page: tuple(page8 if page == 8 else page9 or [])


def patch(monkeypatch: pytest.MonkeyPatch, page8: Rows, pins: dict[str, int], values: tuple[int, int], page9: Rows | None = None) -> None:
    monkeypatch.setattr(F, "page_rows", fake_pages(page8, page9))
    monkeypatch.setattr(F, "EXPECTED_MODES", pins)
    monkeypatch.setattr(F, "SOURCES", tuple(dataclasses.replace(s, values=n) for s, n in zip(F.SOURCES, values, strict=True)))


@pytest.mark.parametrize(("cell", "number"), [("3,080", "3080"), ("769", "769"), ("2.40", "2.40"), ("L", ""), ("", ""), ("...", "")])
def test_a_cell_is_a_number_or_nothing(cell: str, number: str) -> None:
    assert F.wavenumber(cell) == number


@pytest.mark.parametrize("cell", ["3,08", "758sh", "3,08a", "-12", "CN"])
def test_a_cell_that_is_neither_is_refused(cell: str) -> None:
    with pytest.raises(SystemExit, match="should hold a wavenumber"):
        F.wavenumber(cell)


def test_the_wilson_label_is_a_number_or_a_spelled_out_motion() -> None:
    assert F.wilson(mode_row(1)) == "20a"
    assert F.wilson(mode_row(4, wilson=(NU, "CN"))) == "nu CN"
    assert F.wilson(mode_row(21, wilson=("γ", "CN"))) == "gamma CN"
    assert F.wilson(mode_row(32, wilson=("β", "CN"))) == "beta CN"
    for bad in ((), ("CN",), ("?", "CN"), ("20a", "b")):
        with pytest.raises(SystemExit, match="not a Wilson label"):
            F.wilson(mode_row(1, wilson=bad))


def test_rows_take_their_species_across_pages_and_each_column_gives_a_value(monkeypatch: pytest.MonkeyPatch) -> None:
    page8 = [(100.0, mode_row(9)), (170.0, [(53.0, "A1")]), (188.0, mode_row(1)), (200.0, mode_row(2, rajasekhar=None)),
             (250.0, [(53.0, "A1"), (60.0, "symmetry")]), (300.0, [(70.0, "B1")]), (310.0, [(53.0, "B2")])]
    page9 = [(170.0, mode_row(3, kwon="629", rajasekhar="L")), (300.0, mode_row(4))]
    patch(monkeypatch, page8, {"A1": 2, "B2": 1}, (3, 1), page9)
    found = F.records(Path("unused"))
    assert [(r["mode"], r["symmetry"], r["source"], r["exp_cm1"]) for r in found] == [
        ("1", "A1", "Kwon 2003", "3080"), ("1", "A1", "Rajasekhar 2022", "3106"), ("2", "A1", "Kwon 2003", "3080"),
        ("3", "B2", "Kwon 2003", "629")]
    assert {(r["tier"], r["uncertainty_cm1"], r["assigned_how"], r["via"], r["paper_anharmonic_cm1"], r["wilson"]) for r in found} == {
        ("", "", "not read", F.VIA, "3148", "20a")}
    assert {r["source"]: r["doi"] for r in found} == {"Kwon 2003": "10.1021/jp036391w", "Rajasekhar 2022": "10.1016/j.jqsrt.2022.108159"}
    assert [r["note"] for r in found] == ["the same value stands for mode 2 in this source", "",
                                          "the same value stands for mode 1 in this source", ""]


def test_a_glyph_on_the_row_above_belongs_to_the_label(monkeypatch: pytest.MonkeyPatch) -> None:
    lone = sorted([*mode_row(1, wilson=()), (99.0, "CN")])        # the bond at its place, its glyph on the row above
    page8 = [(170.0, [(53.0, "B1")]), (186.0, [(93.0, "γ"), (456.0, "τ")]), (188.0, lone)]
    patch(monkeypatch, page8, {"B1": 1}, (1, 1))
    assert {r["wilson"] for r in F.records(Path("unused"))} == {"gamma CN"}
    far = [(170.0, [(53.0, "B1")]), (180.0, [(93.0, "γ")]), (188.0, lone)]
    patch(monkeypatch, far, {"B1": 1}, (1, 1))
    with pytest.raises(SystemExit, match="not a Wilson label"):
        F.records(Path("unused"))


@pytest.mark.parametrize(("rows", "pins", "says"), [
    ([(188.0, mode_row(1))], {"A1": 1}, "stands under no symmetry species"),
    ([(170.0, [(53.0, "A1")]), (188.0, mode_row(2))], {"A1": 1}, "not 1..n in order"),
    ([(170.0, [(53.0, "A1")]), (188.0, mode_row(1))], {"A1": 2}, "group theory gives"),
    ([(170.0, [(53.0, "A1")]), (188.0, mode_row(1))], {"A1": 1}, "values per experimental column differ"),
    ([(170.0, [(53.0, "A1")]), (188.0, mode_row(1, anharmonic=None))], {"A1": 1}, "anharmonic value is missing"),
    ([(170.0, [(53.0, "A1")]), (188.0, mode_row(1, kwon="758sh"))], {"A1": 1}, "should hold a wavenumber"),
])
def test_a_table_that_reads_differently_is_refused(monkeypatch: pytest.MonkeyPatch, rows: Rows, pins: dict, says: str) -> None:
    patch(monkeypatch, rows, pins, (33, 31))
    with pytest.raises(SystemExit, match=says):
        F.records(Path("unused"))


def test_the_pinned_species_counts_are_a_planar_c2v_molecules() -> None:
    on_axis, pairs = 5, 4          # N, C(N), C1, C4, H4 on the axis; four pairs off it
    by_formula = {"A1": on_axis + 2 * pairs - 1, "A2": pairs - 1, "B1": on_axis + pairs - 2, "B2": on_axis + 2 * pairs - 2}
    assert by_formula == F.EXPECTED_MODES
    assert sum(F.EXPECTED_MODES.values()) == 3 * (on_axis + 2 * pairs) - 6


def test_main_refuses_a_wrong_call_a_missing_pdf_and_another_reading(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    with pytest.raises(SystemExit, match=r"<out\.csv>"):
        F.main(["one"])
    with pytest.raises(SystemExit, match="not in"):
        F.main([str(tmp_path), str(tmp_path / "out.csv")])
    (tmp_path / F.PDF).write_bytes(b"%PDF-")
    patch(monkeypatch, [(170.0, [(53.0, "A1")]), (188.0, mode_row(1))], {"A1": 1}, (1, 1))
    with pytest.raises(SystemExit, match="nothing written"):
        F.main([str(tmp_path), str(tmp_path / "out.csv")])
    assert sorted(p.name for p in tmp_path.iterdir()) == [F.PDF]


def test_the_committed_file_has_the_pinned_checksum_and_its_known_shared_values() -> None:
    raw = COMMITTED.read_bytes().replace(b"\r\n", b"\n")
    assert hashlib.sha256(raw).hexdigest() == F.PINNED_SHA256
    lines = [line.split(",") for line in raw.decode("utf-8").splitlines()[1:]]
    shared = sorted({(line[4], line[1]) for line in lines if "the same value stands for" in line[-1]})
    assert shared == [("1001", "10"), ("1001", "16"), ("547", "20"), ("547", "32"), ("758", "11"), ("758", "18")]
    assert {line[5] for line in lines} == {""}       # no uncertainty, and
    assert {line[6] for line in lines} == {""}       # no tier, until the originals are read


@pytest.mark.skipif(not (PAPERS / F.PDF).is_file(), reason="the paper's PDF is not on this machine")
def test_the_real_table_gives_the_committed_file(tmp_path: Path) -> None:
    out = tmp_path / "benzonitrile.csv"
    assert F.main([str(PAPERS), str(out)]) == 0
    assert out.read_bytes() == COMMITTED.read_bytes().replace(b"\r\n", b"\n")
