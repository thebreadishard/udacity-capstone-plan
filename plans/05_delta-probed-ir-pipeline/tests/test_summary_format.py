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


def _run(doc, text, *, bold=False, caption=False, center=False, indent=None):
    p = doc.add_paragraph()
    if center:
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if indent is not None:
        p.paragraph_format.first_line_indent = indent
    run = p.add_run(text)
    run.bold, run.italic = bold, caption
    if caption:
        run.font.size = SF.CAPTION_SIZE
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
    parts["picture"] = doc.add_paragraph()
    parts["picture"].add_run().add_picture(str(PICTURE), width=Inches(2.0))
    parts["figure_caption"] = _run(doc, "Figure 1. A picture.", caption=True, indent=Pt(0))
    parts["table_caption"] = _run(doc, "Table 1. A table.", caption=True, indent=Pt(0))
    doc.add_table(rows=3, cols=2).rows[0].cells[0].text = "cell"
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
    assert spacing == {name: (1.0 if name.endswith("caption") else 2.0) for name in spacing}
    assert parts["body"].paragraph_format.first_line_indent == fmt.body_indent
    assert parts["last_body"].paragraph_format.first_line_indent == fmt.body_indent
    for name in ("title", "author", "heading", "figure_caption"):
        assert parts[name].paragraph_format.first_line_indent in (0, None), name
    assert parts["reference"].paragraph_format.first_line_indent == Inches(-0.5)
    assert parts["heading"].paragraph_format.keep_with_next
    assert parts["picture"].paragraph_format.keep_with_next
    assert parts["table_caption"].paragraph_format.keep_with_next
    assert not parts["figure_caption"].paragraph_format.keep_with_next
    assert parts["figure_caption"].paragraph_format.space_after == SF.CAPTION_SPACE_AFTER
    assert parts["table_caption"].paragraph_format.space_after == SF.CAPTION_SPACE_ABOVE_TABLE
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
    assert all(p.text.strip() or p._element.xpath(".//pic:pic") for p in doc.paragraphs)
    assert parts["last_body"].text == "The last body paragraph."


def test_a_table_moves_as_one_block(report):
    doc, fmt, _ = report
    SF.apply_template_format(doc, fmt)
    rows = list(doc.tables[0].rows)
    assert all(row._tr.xpath("./w:trPr/w:cantSplit") for row in rows)
    kept = [[bool(p.paragraph_format.keep_with_next) for cell in row.cells for p in cell.paragraphs] for row in rows]
    assert kept == [[True, True], [True, True], [False, False]]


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
