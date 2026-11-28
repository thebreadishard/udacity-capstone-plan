"""Band tables of four cold-jet papers, from the PDFs into one CSV (TASKS 303).

Lemmens et al. 2019 (A&A 628, A130), Lemmens, Rijs & Buma 2021 (ApJ 923, 238), Maltseva et al. 2015 (ApJ 814, 23) and
Maltseva et al. 2016 (ApJ 831, 58) tabulate measured band positions of jet-cooled PAHs. The words of each table page are read
with their positions (pymupdf); a block names the molecule, the page, the rows' height range and the x position of its columns.
A word belongs to a column when it starts within X_TOLERANCE points of it; a row is a band when its frequency column holds a
number. The band count per molecule and the sha256 of the whole CSV are pinned: a PDF that reads differently is refused rather
than written.

A row is a measured band, not necessarily a fundamental: Lemmens 2019's 1600-2000 cm-1 rows are combination bands and the
C-H-stretch lists are resonance polyads (naphthalene: 23 lines for four infrared-active fundamentals). `paper_calc_cm1` is the
calculated value the paper prints on the same row (Lemmens 2019 only; its text calls them the assigned transitions).

Readings of ours, not the papers':
- The continued page of Lemmens 2021's Table A1 is headed 'Coronene' but continues hexa-peri-benzocoronene: coronene is
  complete on the page before, the rows go on in ascending order, and the paper's text gives that molecule the strongest band
  at 770 cm-1.
- Maltseva 2015 marks two lines '(*)' (measured before as one line); the mark goes to the note column. Its plain '*' (a newly
  measured line) stands on its own baseline and is not kept.
Kept as printed, not errors of the reading: tetracene's 1123.8 before 1081.3 and naphthalene's '618.24' (Lemmens 2019),
anthracene's 1328.0 without an intensity (Lemmens 2019), peropyrene's intensity 1.16 (Lemmens 2021), phenanthrene's 3042.3 and
3042.4 (Maltseva 2016).

    python probes/measured_bands_extract.py <folder with the four PDFs> <out.csv>
"""
from __future__ import annotations

import csv
import hashlib
import io
import os
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from functools import cache
from pathlib import Path

import pymupdf

X_TOLERANCE = 9.0
ROW_HEIGHT = 2.5
OPO_ABOVE_CM1 = 2500.0
TABLE_END = "Note."  # the first word of a table's footnote: nothing below it is a band
# The tables' 'no value' dots: one or three words, and the letter L where the PDF's text layer encodes the glyph so.
PLACEHOLDERS = frozenset({".", "...", "…", "L"})
SYMMETRIES = frozenset({"", "b1u", "b2u"})
MARK = "(*)"
FIELDS = ("molecule", "source", "doi", "page", "instrument", "exp_cm1", "rel_intensity", "symmetry", "paper_calc_cm1", "note")
PINNED_SHA256 = "3df57ac5f979e214c4bb117bed398c8bb7368858fcfffd447d32dd4d86373e49"

Row = list[tuple[float, str]]


@dataclass(frozen=True)
class Paper:
    """One PDF and how its bands were measured; opo_instrument only where a second laser took the bands above 2500 cm-1."""

    file: str
    source: str
    doi: str
    instrument: str
    opo_instrument: str | None = None


@dataclass(frozen=True)
class Block:
    """One molecule's columns on one page: x positions in points, the rows between y_min and y_max."""

    paper: Paper
    molecule: str
    page: int
    y_min: float
    y_max: float
    exp_x: float
    intensity_x: float
    symmetry_x: float | None = None
    calc_x: float | None = None


L19 = Paper("Lemmens_2019_AA_628_A130.pdf", "Lemmens et al. 2019, A&A 628, A130, Tables A.1-A.2", "10.1051/0004-6361/201935631",
            "IR-UV ion dip, FELIX (bandwidth about 1 % of the frequency)")
L21 = Paper("Lemmens_2021_ApJ_923_238.pdf", "Lemmens, Rijs & Buma 2021, ApJ 923, 238, Table A1", "10.3847/1538-4357/ac2f9d",
            "IR-UV ion dip, FELIX (bandwidth 0.5-1 % of the frequency)", "IR-UV ion dip, OPO (bandwidth about 0.1 cm-1)")
M15 = Paper("Maltseva_2015_ApJ_814_23.pdf", "Maltseva et al. 2015, ApJ 814, 23, Table 1", "10.1088/0004-637X/814/1/23",
            "IR-UV ion dip, dye-laser based (line width 0.07 cm-1)")
M16 = Paper("Maltseva_2016_ApJ_831_58.pdf", "Maltseva et al. 2016, ApJ 831, 58, Tables 1-2", "10.3847/0004-637X/831/1/58",
            "IR-UV ion dip, dye-laser based (line width 0.07 cm-1)")

BLOCKS = (
    Block(L19, "naphthalene", 9, 140, 700, 112, 177, calc_x=205),
    Block(L19, "anthracene", 9, 140, 700, 303, 368, calc_x=397),
    Block(L19, "tetracene", 10, 140, 700, 112, 177, calc_x=205),
    Block(L19, "pentacene", 10, 140, 700, 303, 368, calc_x=397),
    Block(L21, "coronene", 9, 110, 315, 42, 145),
    Block(L21, "ovalene", 9, 325, 650, 42, 145),
    Block(L21, "hexa-peri-benzocoronene", 9, 670, 740, 42, 145),
    Block(L21, "hexa-peri-benzocoronene", 10, 105, 390, 42, 145),
    Block(L21, "peropyrene", 10, 405, 700, 42, 145),
    Block(M15, "naphthalene", 3, 118, 350, 42, 115, symmetry_x=179),
    Block(M15, "anthracene", 3, 118, 350, 298, 364),
    Block(M15, "tetracene", 3, 118, 350, 482, 548),
    Block(M16, "phenanthrene", 4, 128, 365, 42, 110),
    Block(M16, "pyrene", 4, 128, 365, 231, 300),
    Block(M16, "benz[a]anthracene", 4, 128, 365, 419, 489),
    Block(M16, "chrysene", 7, 128, 300, 42, 112),
    Block(M16, "triphenylene", 7, 128, 300, 231, 298),
    Block(M16, "perylene", 7, 128, 300, 419, 489),
)

# Counted on 28 Nov 2026 by the script and, with another row grouping, by the independent reviewer of this file; the papers'
# own sentences give naphthalene 23 (Maltseva 2015) and phenanthrene 23, pyrene 14, triphenylene 16, perylene 9 (Maltseva 2016).
EXPECTED = {
    (L19.doi, "naphthalene"): 21, (L19.doi, "anthracene"): 27, (L19.doi, "tetracene"): 34, (L19.doi, "pentacene"): 43,
    (L21.doi, "coronene"): 20, (L21.doi, "ovalene"): 32, (L21.doi, "hexa-peri-benzocoronene"): 33, (L21.doi, "peropyrene"): 28,
    (M15.doi, "naphthalene"): 23, (M15.doi, "anthracene"): 17, (M15.doi, "tetracene"): 19,
    (M16.doi, "phenanthrene"): 23, (M16.doi, "pyrene"): 14, (M16.doi, "benz[a]anthracene"): 6,
    (M16.doi, "chrysene"): 15, (M16.doi, "triphenylene"): 16, (M16.doi, "perylene"): 9,
}


@cache
def page_rows(pdf: Path, page: int) -> tuple[tuple[float, Row], ...]:
    """The page's words grouped into rows by height: (y, [(x, word), ...]) from top to bottom."""
    with pymupdf.open(pdf) as document:
        words = document[page - 1].get_text("words")
    rows: dict[int, Row] = defaultdict(list)
    for x0, y0, _x1, y1, text, *_ in words:
        rows[round((y0 + y1) / 2 / ROW_HEIGHT)].append((x0, text))
    return tuple((key * ROW_HEIGHT, sorted(rows[key])) for key in sorted(rows))


def word_at(row: Row, x: float | None) -> str:
    """The word that starts within X_TOLERANCE of x, or '' for none or a placeholder; two such words are refused."""
    if x is None:
        return ""
    found = [text for x0, text in row if abs(x0 - x) <= X_TOLERANCE and text not in PLACEHOLDERS]
    if len(found) > 1:
        raise SystemExit(f"two words at column {x}: {found}")
    return found[0] if found else ""


def number(text: str) -> float | None:
    """The word as a number, or None for a label."""
    try:
        return float(text)
    except ValueError:
        return None


def band(block: Block, row: Row) -> dict[str, str] | None:
    """The row as a band record, or None when its frequency column holds no number; a cell that is not what its column
    holds is refused."""
    raw = word_at(row, block.exp_x)
    frequency = raw.removesuffix(MARK)
    value = number(frequency)
    if value is None:
        return None
    intensity, symmetry, calc = (word_at(row, x) for x in (block.intensity_x, block.symmetry_x, block.calc_x))
    if intensity and number(intensity) is None:
        raise SystemExit(f"{block.molecule} {frequency}: the intensity column holds {intensity!r}")
    if symmetry not in SYMMETRIES:
        raise SystemExit(f"{block.molecule} {frequency}: the symmetry column holds {symmetry!r}")
    if calc and number(calc) is None:
        raise SystemExit(f"{block.molecule} {frequency}: the calculated column holds {calc!r}")
    paper = block.paper
    by_opo = paper.opo_instrument is not None and value > OPO_ABOVE_CM1
    return {
        "molecule": block.molecule, "source": paper.source, "doi": paper.doi, "page": str(block.page),
        "instrument": paper.opo_instrument if by_opo else paper.instrument, "exp_cm1": frequency,
        "rel_intensity": intensity, "symmetry": symmetry, "paper_calc_cm1": calc,
        "note": "marked (*) in the paper: two lines measured before as one" if raw.endswith(MARK) else "",
    }


def block_bands(block: Block, rows: tuple[tuple[float, Row], ...]) -> list[dict[str, str]]:
    """The block's bands among the page's rows, from y_min to y_max or the table's footnote."""
    bands = []
    for y, row in rows:
        if row[0][1] == TABLE_END:
            break
        if block.y_min <= y <= block.y_max and (record := band(block, row)) is not None:
            bands.append(record)
    return bands


def refuse_other_counts(bands: list[dict[str, str]]) -> Counter[tuple[str, str]]:
    """The band count per (doi, molecule); a block without a pin and a count that differs from its pin are refused."""
    blocks = {(b.paper.doi, b.molecule) for b in BLOCKS}
    if blocks != set(EXPECTED):
        raise SystemExit(f"blocks and pinned counts name different sets: {sorted(blocks ^ set(EXPECTED))}")
    counts = Counter((b["doi"], b["molecule"]) for b in bands)
    wrong = {key: (counts.get(key, 0), want) for key, want in EXPECTED.items() if counts.get(key, 0) != want}
    if wrong:
        raise SystemExit(f"band counts differ from the pinned ones (found, pinned): {wrong}")
    return counts


def csv_text(bands: list[dict[str, str]]) -> str:
    """The records as the CSV's text."""
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(bands)
    return buffer.getvalue()


def main(argv: list[str]) -> int:
    """Read the four PDFs, refuse a reading that differs from the pinned one, write the CSV."""
    if len(argv) != 2:
        raise SystemExit("measured_bands_extract.py <folder with the four PDFs> <out.csv>")
    folder, out = Path(argv[0]), Path(argv[1])
    missing = sorted({b.paper.file for b in BLOCKS if not (folder / b.paper.file).is_file()})
    if missing:
        raise SystemExit(f"not in {folder}: {missing}")
    bands = [record for block in BLOCKS for record in block_bands(block, page_rows(folder / block.paper.file, block.page))]
    counts = refuse_other_counts(bands)
    text = csv_text(bands)
    found = hashlib.sha256(text.encode("utf-8")).hexdigest()
    if found != PINNED_SHA256:
        raise SystemExit(f"the CSV's sha256 is {found}, pinned {PINNED_SHA256}: the PDFs read differently, nothing written")
    tmp = out.with_name(out.name + ".tmp")
    with open(tmp, "w", encoding="utf-8", newline="") as handle:
        handle.write(text)
    os.replace(tmp, out)
    for (doi, molecule), n in sorted(counts.items()):
        print(f"{doi}  {molecule}: {n} bands", flush=True)
    print(f"{len(bands)} bands written to {out}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
