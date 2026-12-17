"""The template's formatting on a module's written report (`modules/summary_format.py`, TASKS 395): every kind of paragraph the
builders write, the title's place, page breaks, and the refusals."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.shared import Inches, Pt

from pin_tools import PLAN

sys.path.insert(0, str(PLAN / "modules"))
import summary_format as SF

TEMPLATE = PLAN.parents[1] / "Rubrics" / "APA7_template.docx"
PICTURE = PLAN / "modules" / "02_opponent_atlas" / "notebook" / "figures" / "fig1_species_by_size_charge.png"


def _run(doc, text, *, bold=False, center=False, indent=None):
    p = doc.add_paragraph()
    if center:
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if indent is not None:
        p.paragraph_format.first_line_indent = indent
    p.add_run(text).bold = bold
    return p


@pytest.fixture
def report():
    """A report with one of everything, written the way the builders write it."""
    doc, fmt = SF.open_template(TEMPLATE)
    parts = {"blank": doc.add_paragraph()}
    parts["title"] = _run(doc, "A Title", bold=True, center=True, indent=Pt(0))
    parts["author"] = _run(doc, "An Author", center=True, indent=Pt(0))
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
    parts["heading"] = _run(doc, "Overview", bold=True, indent=Pt(0))
    parts["body"] = _run(doc, "Body text of the report.")
    first = len(doc.paragraphs)
    SF.add_figure(doc, PICTURE, SF.Caption(1, "A Picture With a Note", "What the picture shows."), width_inches=2.0)
    parts["figure_number"], parts["figure_title"], parts["picture"], parts["figure_note"] = doc.paragraphs[first:]
    first = len(doc.paragraphs)
    SF.add_table(doc, ["a", "b"], [[1, 2], [3, 4]], SF.Caption(1, "A Table Without a Note"))
    parts["table_number"], parts["table_title"], parts["after_table"] = doc.paragraphs[first:]
    parts["last_body"] = _run(doc, "The last body paragraph.")
    parts["last_body"].add_run().add_break(WD_BREAK.PAGE)
    parts["references"] = _run(doc, "References", bold=True, indent=Pt(0))
    parts["reference"] = _run(doc, "Author, A. (2026). A source.", indent=Inches(-0.5))
    return doc, fmt, parts


def test_template_values_are_read_before_the_placeholders_go():
    doc, fmt = SF.open_template(TEMPLATE)
    assert (fmt.line_spacing, fmt.body_indent, fmt.title_space_before) == (2.0, Inches(0.5), Pt(180))
    assert doc.paragraphs == []


def test_every_paragraph_kind_gets_its_formatting(report):
    doc, fmt, parts = report
    SF.apply_template_format(doc, fmt)
    spacing = {name: p.paragraph_format.line_spacing for name, p in parts.items() if name != "blank"}
    assert spacing == dict.fromkeys(spacing, 2.0)
    assert parts["body"].paragraph_format.first_line_indent == fmt.body_indent
    assert parts["last_body"].paragraph_format.first_line_indent == fmt.body_indent
    for name in ("title", "author", "heading", "figure_number", "figure_title", "picture", "figure_note", "table_title"):
        assert parts[name].paragraph_format.first_line_indent in (0, None), name
    assert parts["reference"].paragraph_format.first_line_indent == Inches(-0.5)
    assert parts["heading"].paragraph_format.keep_with_next
    for name in ("figure_number", "figure_title", "picture", "table_number", "table_title"):
        assert parts[name].paragraph_format.keep_with_next, name
    assert not parts["figure_note"].paragraph_format.keep_with_next
    assert not parts["body"].paragraph_format.keep_with_next


def test_title_stands_where_the_template_puts_it(report):
    doc, fmt, parts = report
    SF.apply_template_format(doc, fmt)
    assert doc.paragraphs[0].text == "A Title"
    assert doc.paragraphs[0].paragraph_format.space_before == fmt.title_space_before
    assert parts["author"].paragraph_format.space_before is None


def test_page_breaks_move_onto_the_paragraph_that_opens_the_page(report):
    doc, fmt, parts = report
    SF.apply_template_format(doc, fmt)
    assert not doc.element.body.xpath(".//w:br[@w:type='page']")
    assert [p.text for p in doc.paragraphs if p.paragraph_format.page_break_before] == ["Overview", "References"]
    blank = [p._element for p in doc.paragraphs if not p.text.strip() and not p._element.xpath(".//pic:pic")]
    assert blank == [parts["after_table"]._element]
    assert parts["last_body"].text == "The last body paragraph."


def test_a_table_moves_as_one_block(report):
    doc, fmt, _ = report
    SF.apply_template_format(doc, fmt)
    rows = list(doc.tables[0].rows)
    assert all(row._tr.xpath("./w:trPr/w:cantSplit") for row in rows)
    kept = [[bool(p.paragraph_format.keep_with_next) for cell in row.cells for p in cell.paragraphs] for row in rows]
    assert kept == [[True, True], [True, True], [False, False]]


def test_a_long_table_may_break_between_rows():
    doc, fmt = SF.open_template(TEMPLATE)
    _run(doc, "A Title", bold=True, center=True)
    body_rows = SF.WHOLE_TABLE_ROWS  # one more row than moves as a block, the header included
    SF.add_table(doc, ["a"], [[n] for n in range(body_rows)], SF.Caption(1, "A Long Table", "What it shows."))
    SF.add_table(doc, ["a"], [[n] for n in range(body_rows - 1)], SF.Caption(2, "A Table at the Limit"))
    _run(doc, "References", bold=True, indent=Pt(0))
    SF.apply_template_format(doc, fmt)
    long, at_limit = doc.tables
    kept = [bool(row.cells[0].paragraphs[0].paragraph_format.keep_with_next) for row in long.rows]
    last = SF.LAST_ROWS_TOGETHER
    assert kept == [True] + [False] * (body_rows - last) + [True] * last, "header with its first row; the last rows and the note"
    assert [bool(row._tr.xpath("./w:trPr/w:tblHeader")) for row in long.rows] == [True] + [False] * body_rows
    assert all(row._tr.xpath("./w:trPr/w:cantSplit") for row in long.rows)
    kept = [bool(row.cells[0].paragraphs[0].paragraph_format.keep_with_next) for row in at_limit.rows]
    assert kept == [True] * (body_rows - 1) + [False]
    assert not at_limit.rows[0]._tr.xpath("./w:trPr/w:tblHeader")


def test_a_figure_and_a_table_in_apa_form(report):
    doc, _, parts = report
    assert [(run.text, run.bold, run.italic) for run in parts["figure_number"].runs] == [("Figure 1", True, None)]
    assert [(run.text, run.bold, run.italic) for run in parts["figure_title"].runs] == [("A Picture With a Note", None, True)]
    assert [(run.text, run.italic) for run in parts["figure_note"].runs] == [("Note.", True), (" What the picture shows.", None)]
    assert parts["figure_number"].paragraph_format.space_before == SF.BLOCK_GAP
    assert parts["figure_note"].paragraph_format.space_after == SF.BLOCK_GAP
    assert all(run.font.size is None for name, p in parts.items() for run in p.runs), "the text's own size everywhere"
    table = doc.tables[0]
    assert [[cell.text for cell in row.cells] for row in table.rows] == [["a", "b"], ["1", "2"], ["3", "4"]]
    rules = [[sorted(edge.tag.split("}")[1] for edge in cell._tc.xpath("./w:tcPr/w:tcBorders/*")) for cell in row.cells] for row in table.rows]
    assert rules == [[["bottom", "top"]] * 2, [[]] * 2, [["bottom"]] * 2]
    centred = [[cell.paragraphs[0].alignment == WD_ALIGN_PARAGRAPH.CENTER for cell in row.cells] for row in table.rows]
    assert centred == [[True, True], [False, False], [False, False]]


def test_a_note_under_a_table_and_a_figure_without_one():
    doc, _ = SF.open_template(TEMPLATE)
    SF.add_table(doc, ["a"], [[1], [2]], SF.Caption(2, "A Table With a Note", "What the table shows."))
    table = doc.tables[0]
    assert doc.paragraphs[-1].text == "Note. What the table shows."
    assert table.rows[2].cells[0].paragraphs[0].paragraph_format.keep_with_next
    assert {run.font.size for row in table.rows for cell in row.cells for run in cell.paragraphs[0].runs} == {None}
    SF.add_figure(doc, PICTURE, SF.Caption(1, "A Picture Without a Note"))
    assert doc.paragraphs[-1]._element.xpath(".//pic:pic")
    assert doc.paragraphs[-1].paragraph_format.space_after == SF.BLOCK_GAP
    assert not doc.paragraphs[-1].paragraph_format.keep_with_next


@pytest.mark.parametrize(("number", "title", "note"), [(0, "A Title", ""), (1, "", ""), (1, "A sentence.", ""), (1, "A Title", "no full stop")])
def test_a_caption_that_is_not_a_title_and_a_note_is_refused(number: int, title: str, note: str):
    with pytest.raises(ValueError, match="caption"):
        SF.Caption(number, title, note)


def test_a_missing_picture_and_a_ragged_table_are_refused(tmp_path: Path):
    doc, _ = SF.open_template(TEMPLATE)
    with pytest.raises(FileNotFoundError):
        SF.add_figure(doc, tmp_path / "absent.png", SF.Caption(1, "A Title"))
    for header, rows, reason in ((["a", "b"], [], "no header or no rows"), ([], [[1]], "no header or no rows"),
                                 (["a", "b"], [[1]], "a row whose length")):
        with pytest.raises(ValueError, match=reason):
            SF.add_table(doc, header, rows, SF.Caption(1, "A Title"))
    assert doc.paragraphs == []


def test_references_open_a_page_without_a_break_in_the_builder():
    doc, fmt = SF.open_template(TEMPLATE)
    _run(doc, "A Title", bold=True, center=True)
    _run(doc, "References", bold=True, indent=Pt(0))
    SF.apply_template_format(doc, fmt)
    assert doc.paragraphs[1].paragraph_format.page_break_before


def test_applying_twice_changes_nothing(report):
    doc, fmt, _ = report
    SF.apply_template_format(doc, fmt)
    once = doc.element.body.xml
    SF.apply_template_format(doc, fmt)
    assert doc.element.body.xml == once


def test_refusals(tmp_path: Path):
    with pytest.raises(FileNotFoundError):
        SF.open_template(tmp_path / "absent.docx")
    bare = tmp_path / "bare.docx"
    Document().save(str(bare))
    with pytest.raises(ValueError, match="no paragraphs"):
        SF.open_template(bare)
    plain = Document()
    plain.add_paragraph("a paragraph without the template's spacing")
    plain.save(str(bare))
    with pytest.raises(ValueError, match="the template changed"):
        SF.open_template(bare)
    doc, fmt = SF.open_template(TEMPLATE)
    _run(doc, "A Title", bold=True, center=True)
    with pytest.raises(ValueError, match="References"):
        SF.apply_template_format(doc, fmt)
    doc, fmt = SF.open_template(TEMPLATE)
    with pytest.raises(ValueError, match="no text"):
        SF.apply_template_format(doc, fmt)
    doc, fmt = SF.open_template(TEMPLATE)
    _run(doc, "A Title", bold=True)
    for _ in range(2):
        _run(doc, "References", bold=True, indent=Pt(0))
    with pytest.raises(ValueError, match="2 headings"):
        SF.apply_template_format(doc, fmt)


@pytest.mark.parametrize("after_break", ["nothing", "table", "text"])
def test_a_page_break_that_cannot_move_is_refused(after_break: str):
    doc, fmt = SF.open_template(TEMPLATE)
    paragraph = _run(doc, "A Title", bold=True)
    paragraph.add_run().add_break(WD_BREAK.PAGE)
    if after_break == "table":
        doc.add_table(rows=1, cols=1)
    elif after_break == "text":
        paragraph.add_run("more text")
        _run(doc, "References", bold=True, indent=Pt(0))
    with pytest.raises(ValueError, match="text follows it" if after_break == "text" else "no paragraph that could open"):
        SF.apply_template_format(doc, fmt)
