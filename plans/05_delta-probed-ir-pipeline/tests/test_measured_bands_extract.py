"""probes/measured_bands_extract.py on made-up table rows, without the PDFs: a word is attributed to the column it starts
at, the tables' 'no value' dots (also where the text layer gives the letter L) are no value, a row without a frequency is no
band, the '(*)' mark goes to the note, a cell that is not what its column holds is refused, the footnote ends the table, and
the second laser's name is used only where a paper has one."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "probes"))
E = pytest.importorskip("measured_bands_extract")

ONE_LASER = E.Paper("a.pdf", "Source A", "10.0/a", "dye laser")
TWO_LASERS = E.Paper("b.pdf", "Source B", "10.0/b", "FELIX", "OPO")
BLOCK = E.Block(ONE_LASER, "naphthalene", 3, 100, 200, exp_x=42, intensity_x=115, symmetry_x=179, calc_x=240)


def test_a_row_becomes_a_band_with_its_columns() -> None:
    record = E.band(BLOCK, [(42.0, "3014.0"), (117.0, "0.3"), (179.0, "b2u"), (237.0, "3013.7"), (298.0, "2992.5")])
    assert record is not None
    assert (record["exp_cm1"], record["rel_intensity"], record["symmetry"], record["paper_calc_cm1"]) == ("3014.0", "0.3", "b2u", "3013.7")
    assert (record["molecule"], record["doi"], record["page"], record["instrument"], record["note"]) == ("naphthalene", "10.0/a", "3", "dye laser", "")


@pytest.mark.parametrize("dots", [[(181.0, "L")], [(179.0, ".")], [(179.0, "."), (183.0, "."), (187.0, ".")], [(179.0, "…")]])
def test_the_dots_are_no_value(dots: list[tuple[float, str]]) -> None:
    record = E.band(BLOCK, [(42.0, "2963.8"), (117.0, "0.2"), *dots])
    assert record is not None
    assert record["symmetry"] == ""


def test_a_row_without_a_frequency_is_no_band() -> None:
    assert E.band(BLOCK, [(51.0, "L"), (117.0, "0.2"), (298.0, "2992.5")]) is None
    assert E.band(BLOCK, [(42.0, "Freq."), (109.0, "Rel.")]) is None


def test_the_mark_goes_to_the_note() -> None:
    record = E.band(BLOCK, [(42.0, "3042.3(*)"), (115.0, "0.29"), (179.0, "b1u")])
    assert record is not None
    assert record["exp_cm1"] == "3042.3"
    assert record["note"].startswith("marked (*)")


@pytest.mark.parametrize(("row", "message"), [
    ([(42.0, "3014.0"), (117.0, "strong")], "intensity column"),
    ([(42.0, "3014.0"), (117.0, "0.3"), (179.0, "ag")], "symmetry column"),
    ([(42.0, "3014.0"), (117.0, "0.3"), (240.0, "n/a")], "calculated column"),
    ([(42.0, "3014.0"), (44.0, "3015.0")], "two words"),
])
def test_a_cell_that_is_not_its_columns_kind_is_refused(row: list[tuple[float, str]], message: str) -> None:
    with pytest.raises(SystemExit, match=message):
        E.band(BLOCK, row)


def test_the_height_range_and_the_footnote_bound_the_table() -> None:
    rows = (
        (90.0, [(42.0, "16.67")]),
        (120.0, [(42.0, "3014.0"), (117.0, "0.3")]),
        (130.0, [(42.0, "3029.0"), (115.0, "0.31")]),
        (150.0, [(42.0, "Note."), (243.0, "(cm-1)")]),
        (160.0, [(42.0, "23"), (55.0, "experimental")]),
    )
    assert [b["exp_cm1"] for b in E.block_bands(BLOCK, rows)] == ["3014.0", "3029.0"]


def test_the_second_laser_is_named_only_where_a_paper_has_one() -> None:
    high = [(42.0, "3024.88"), (115.0, "0.14")]
    low = [(42.0, "549.2"), (115.0, "0.61")]
    two = E.Block(TWO_LASERS, "coronene", 9, 100, 200, exp_x=42, intensity_x=115)
    assert E.band(two, high)["instrument"] == "OPO"
    assert E.band(two, low)["instrument"] == "FELIX"
    assert E.band(BLOCK, high)["instrument"] == "dye laser"


def test_every_block_has_a_pinned_count() -> None:
    assert {(b.paper.doi, b.molecule) for b in E.BLOCKS} == set(E.EXPECTED)
