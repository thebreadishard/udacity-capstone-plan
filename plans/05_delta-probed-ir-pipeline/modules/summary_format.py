"""The APA 7 template's formatting for every module's written report.

Module 01 asks for the template's default formatting unchanged. The template sets its line spacing, the first-line indent
of body text and the space above the title on its placeholder paragraphs, not in a style, so a builder that removes the
placeholders loses all three. A builder opens the template with `open_template`, writes its paragraphs and calls
`apply_template_format` before it saves.

What a paragraph is, is read from how the builders write it: a heading or title (wholly bold), body text (left-aligned, no
indent set), anything else (title-page lines, references).

The template shows no figure and no table, so those follow APA 7 itself (apastyle.apa.org, 'Figure setup', 'Table setup',
'Line spacing'): the number in bold and the title in italics above, a note below, flush left, in the text's own font size;
a table has rules above and below its header row and below its last row, and its cells are single-spaced. `add_figure` and
`add_table` write them. A table of up to `WHOLE_TABLE_ROWS` rows stays whole on one page with its number and title; a
longer one may run over two pages, with its rows whole and its header row repeated.
"""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from docx import Document
from docx.document import Document as DocumentObject
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.oxml.xmlchemy import BaseOxmlElement
from docx.shared import Inches, Length, Pt
from docx.table import _Cell, _Row
from docx.text.paragraph import Paragraph
from docx.text.run import Run

# APA 7: one blank double-spaced line between a figure or table and the text around it.
BLOCK_GAP = Pt(24)
REFERENCES_HEADING = "References"
FIGURE_WIDTH_INCHES = 6.0
# A table held as one block leaves the page before it empty when it does not fit; from this many rows on (header included)
# that costs more than a break inside the table (module 07's table of 19 rows left 5.7 in).
WHOLE_TABLE_ROWS = 12
# Where a longer table breaks, this many rows at least go to the next page under the repeated header.
LAST_ROWS_TOGETHER = 3


@dataclass(frozen=True)
class TemplateFormat:
    """What the template sets per placeholder paragraph."""

    line_spacing: float
    body_indent: Length
    title_space_before: Length


@dataclass(frozen=True)
class Caption:
    """A figure's or table's number, its title in title case and an optional note that closes with a full stop."""

    number: int
    title: str
    note: str = ""

    def __post_init__(self) -> None:
        if self.number < 1:
            raise ValueError(f"caption number {self.number}: figures and tables are numbered from 1")
        if not self.title.strip() or self.title.rstrip().endswith("."):
            raise ValueError(f"caption title {self.title!r}: a title is a phrase without a closing full stop; a sentence goes in the note")
        if self.note and not self.note.rstrip().endswith("."):
            raise ValueError(f"caption note {self.note!r}: a note closes with a full stop")


def read_template_format(doc: DocumentObject, source: Path) -> TemplateFormat:
    """The template's per-paragraph formatting, read while its placeholder paragraphs are still there."""
    paragraphs = doc.paragraphs
    if not paragraphs:
        raise ValueError(f"{source}: no paragraphs; the template's formatting is read from its placeholders")
    title = paragraphs[0].paragraph_format
    body_indent = next((p.paragraph_format.first_line_indent for p in paragraphs if (p.paragraph_format.first_line_indent or 0) > 0), None)
    if title.line_spacing is None or title.space_before is None or body_indent is None:
        raise ValueError(f"{source}: no line spacing or space above the title on the first paragraph, or no indented body "
                         "paragraph; the template changed")
    return TemplateFormat(line_spacing=title.line_spacing, body_indent=body_indent, title_space_before=title.space_before)


def open_template(path: Path) -> tuple[DocumentObject, TemplateFormat]:
    """The template without its placeholder text (styles, section and page setup kept), and the formatting those carried."""
    if not path.is_file():
        raise FileNotFoundError(f"{path}: the APA 7 template is in the planning repository's Rubrics folder")
    doc = Document(str(path))
    template_format = read_template_format(doc, path)
    for paragraph in list(doc.paragraphs):
        paragraph._element.getparent().remove(paragraph._element)
    return doc, template_format


def _flush_left(doc: DocumentObject) -> Paragraph:
    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.first_line_indent = Pt(0)
    return paragraph


def _number_and_title(doc: DocumentObject, label: str, caption: Caption) -> None:
    number = _flush_left(doc)
    number.add_run(f"{label} {caption.number}").bold = True
    number.paragraph_format.space_before = BLOCK_GAP
    number.paragraph_format.keep_with_next = True
    title = _flush_left(doc)
    title.add_run(caption.title).italic = True
    title.paragraph_format.keep_with_next = True


def _note(doc: DocumentObject, text: str) -> None:
    note = _flush_left(doc)
    note.add_run("Note.").italic = True
    note.add_run(" " + text)
    note.paragraph_format.space_after = BLOCK_GAP


def add_figure(doc: DocumentObject, picture: Path, caption: Caption, width_inches: float = FIGURE_WIDTH_INCHES) -> None:
    """A figure in APA 7 form: number, title, the picture, the note."""
    if not picture.is_file():
        raise FileNotFoundError(f"{picture}: the notebook writes the report's figures; execute it first")
    _number_and_title(doc, "Figure", caption)
    holder = _flush_left(doc)
    holder.add_run().add_picture(str(picture), width=Inches(width_inches))
    if caption.note:
        holder.paragraph_format.keep_with_next = True  # the picture stays on the page of its note
        _note(doc, caption.note)
    else:
        holder.paragraph_format.space_after = BLOCK_GAP


def _rule(cell: _Cell, edge: str) -> None:
    """A horizontal rule on one edge of a cell ('top' or 'bottom'); APA tables have no vertical rules."""
    properties = cell._tc.get_or_add_tcPr()
    borders = properties.find(qn("w:tcBorders"))
    if borders is None:
        borders = OxmlElement("w:tcBorders")
        properties.append(borders)
    line = OxmlElement(f"w:{edge}")
    for key, value in (("val", "single"), ("sz", "6"), ("space", "0"), ("color", "000000")):
        line.set(qn(f"w:{key}"), value)
    borders.append(line)


def add_table(doc: DocumentObject, header: Sequence[str], rows: Sequence[Sequence[object]], caption: Caption) -> None:
    """A table in APA 7 form: number, title, the table with its three rules, the note."""
    if not header or not rows:
        raise ValueError(f"table {caption.number}: no header or no rows")
    if any(len(row) != len(header) for row in rows):
        raise ValueError(f"table {caption.number}: a row whose length is not the header's {len(header)}")
    _number_and_title(doc, "Table", caption)
    table = doc.add_table(rows=1 + len(rows), cols=len(header))
    for row_index, values in enumerate([header, *rows]):
        for cell, value in zip(table.rows[row_index].cells, values, strict=True):
            paragraph = cell.paragraphs[0]
            paragraph.add_run(str(value))
            if row_index == 0:
                paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
                _rule(cell, "top")
            if row_index in (0, len(rows)):
                _rule(cell, "bottom")
            if row_index == len(rows) and caption.note:
                paragraph.paragraph_format.keep_with_next = True  # the last row stays on the page of the note
    if caption.note:
        _note(doc, caption.note)
    else:
        doc.add_paragraph()  # a table carries no space after; the blank line stands for it


def _has_picture(paragraph: Paragraph) -> bool:
    return bool(paragraph._element.xpath(".//pic:pic"))


def _text_runs(paragraph: Paragraph) -> list[Run]:
    return [run for run in paragraph.runs if run.text.strip()]


def _is_heading(paragraph: Paragraph) -> bool:
    runs = _text_runs(paragraph)
    return bool(runs) and all(run.bold for run in runs)


def _is_body_text(paragraph: Paragraph) -> bool:
    return (bool(paragraph.text.strip()) and paragraph.paragraph_format.first_line_indent is None
            and paragraph.alignment != WD_ALIGN_PARAGRAPH.CENTER)


def _next_paragraph(paragraph: Paragraph, what: str) -> Paragraph:
    following = paragraph._element.getnext()
    if following is None or following.tag != qn("w:p"):
        raise ValueError(f"{what}: followed by no paragraph that could open the new page")
    return Paragraph(following, paragraph._parent)


def _text_follows(page_break: BaseOxmlElement, paragraph: Paragraph) -> bool:
    """Whether the paragraph holds text after this break: such a break cannot move to the next paragraph."""
    seen = False
    for element in paragraph._element.iter():
        if element is page_break:
            seen = True
        elif seen and element.tag == qn("w:t") and (element.text or "").strip():
            return True
    return False


def move_page_breaks(doc: DocumentObject) -> None:
    """A page break becomes 'page break before' on the paragraph that opens the page.

    An empty paragraph holding a break can slip onto a page of its own and leave it blank.
    """
    for paragraph in list(doc.paragraphs):
        breaks = paragraph._element.xpath(".//w:br[@w:type='page']")
        if not breaks:
            continue
        if any(_text_follows(page_break, paragraph) for page_break in breaks):
            raise ValueError(f"page break inside {paragraph.text[:40]!r}: text follows it; end the paragraph at the break")
        opener = _next_paragraph(paragraph, f"page break after {paragraph.text[:40]!r}")
        for page_break in breaks:
            run = page_break.getparent()
            run.remove(page_break)
            if not run.xpath("./w:t | ./w:drawing | ./w:br | ./w:tab"):
                run.getparent().remove(run)
        if not paragraph.text.strip() and not _has_picture(paragraph):
            paragraph._element.getparent().remove(paragraph._element)
        opener.paragraph_format.page_break_before = True


def place_title(doc: DocumentObject, template_format: TemplateFormat) -> None:
    """The title stands where the template puts it: no blank lines above it, the template's space before."""
    for paragraph in list(doc.paragraphs):
        if paragraph.text.strip() or _has_picture(paragraph):
            paragraph.paragraph_format.space_before = template_format.title_space_before
            return
        paragraph._element.getparent().remove(paragraph._element)
    raise ValueError("the document holds no text: nothing to place as its title")


def start_references_on_new_page(doc: DocumentObject) -> None:
    """The template: 'Include your references starting on a new page'."""
    found = [p for p in doc.paragraphs if p.text.strip() == REFERENCES_HEADING and _is_heading(p)]
    if len(found) != 1:
        raise ValueError(f"{len(found)} headings {REFERENCES_HEADING!r}; a report has exactly one")
    found[0].paragraph_format.page_break_before = True


def _format_paragraph(paragraph: Paragraph, template_format: TemplateFormat) -> None:
    fmt = paragraph.paragraph_format
    if _is_heading(paragraph):
        fmt.keep_with_next = True  # a heading never stands alone at the foot of a page
    elif _is_body_text(paragraph):
        fmt.first_line_indent = template_format.body_indent
    if fmt.line_spacing is None:
        fmt.line_spacing = template_format.line_spacing


def _row_flag(row: _Row, flag: str) -> None:
    properties = row._tr.get_or_add_trPr()
    if properties.find(qn(f"w:{flag}")) is None:
        properties.append(OxmlElement(f"w:{flag}"))


def keep_tables_whole(doc: DocumentObject) -> None:
    """No row splits over two pages. A table of up to WHOLE_TABLE_ROWS rows moves as one block; in a longer one the header
    row stays with the first row below it and is repeated at the top of the next page, and the last rows stay together."""
    for table in doc.tables:
        rows = list(table.rows)
        whole = len(rows) <= WHOLE_TABLE_ROWS
        if not whole:
            _row_flag(rows[0], "tblHeader")
        for index, row in enumerate(rows):
            _row_flag(row, "cantSplit")
            if index < len(rows) - 1 and (whole or index == 0 or index >= len(rows) - LAST_ROWS_TOGETHER):
                for cell in row.cells:
                    for paragraph in cell.paragraphs:
                        paragraph.paragraph_format.keep_with_next = True


def apply_template_format(doc: DocumentObject, template_format: TemplateFormat) -> None:
    """Give a finished report the template's formatting; called once, before the document is saved."""
    move_page_breaks(doc)
    place_title(doc, template_format)
    start_references_on_new_page(doc)
    for paragraph in doc.paragraphs:
        _format_paragraph(paragraph, template_format)
    keep_tables_whole(doc)
