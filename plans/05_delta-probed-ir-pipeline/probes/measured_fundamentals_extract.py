"""Assigned fundamentals from the papers' own tables, into one CSV per paper (TASKS 337; section 3 of
`GoalGathering/notes/Draft_2026-11-28_Registration_Measured_Yardstick.md`).

First paper: Xu & Biczysko 2024 (Front. Chem. 12, 1439194, doi 10.3389/fchem.2024.1439194), Table 4 — benzonitrile's 33
fundamentals by symmetry species with two experimental columns and the paper's own anharmonic values. What the paper says of
the two columns, and no more is claimed here: both are 'experimental results recorded in the gas phase';
  'Rajasekhar 2022' — 'gas-phase IR spectra at a resolution of 0.5 cm-1' (J. Quant. Spectrosc. Radiat. Transf. 283, 108159);
  'Kwon 2003' — Kwon, Kim & Kim (J. Phys. Chem. A 107, 10969), by its title a threshold-ionisation (MATI) study, so the
      neutral molecule's values are probably quoted there from older work.
**No value carries a tier or an uncertainty yet.** The table is a secondary source for both columns, and the Rajasekhar
column cannot be vapour-infrared band centres throughout: it has values for the three A2 modes, which are infrared-forbidden,
and for four modes below the 500 cm-1 at which the paper says that spectrum begins. The registration's tier and uncertainty
are filled in when each original is opened. Three Rajasekhar values stand for two fundamentals each (1001, 758, 547); the note
column names the other mode, so that a scoreboard does not count one observed band twice. `paper_anharmonic_cm1` is the
paper's GVPT2 value on the row (theirs, not ours). The species labels are the paper's and follow the project's convention:
B1 holds the out-of-plane modes.

The words of the table pages are read with their positions (`measured_bands_extract.page_rows`); a species heading (A1, A2,
B1, B2 alone at the left) sets the symmetry of the rows under it. Pinned: the modes per species must be the group-theory
counts of a planar C2v molecule with five atoms on the axis and four pairs off it (12 A1, 3 A2, 7 B1, 11 B2), the two
columns' value counts, and the sha256 of the CSV.

    python probes/measured_fundamentals_extract.py <folder with the PDF> <out.csv>
"""
from __future__ import annotations

import csv
import hashlib
import io
import os
import re
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from measured_bands_extract import PLACEHOLDERS, Row, page_rows, word_at

PDF = "Xu_Biczysko_2024_FrontChem_12_1439194.pdf"
VIA = "Xu & Biczysko 2024, Front. Chem. 12, 1439194, Table 4 (doi 10.3389/fchem.2024.1439194)"
PAGES = ((8, 160.0, 750.0), (9, 160.0, 195.0))            # page, first and last height of the table's rows
SPECIES_X, MODE_X, ANHARMONIC_X = 53.0, 63.0, 392.0
WILSON_LEFT, WILSON_RIGHT = 90.0, 120.0                   # the Wilson column: one or two words between these positions
RAISED_WITHIN = 5.0                                       # points between a raised glyph's baseline and its row's
MODE = re.compile(r"^[\]υν](\d{1,2})$")          # the nu glyph (']' in this PDF's text layer) and the mode's number
NUMBER = re.compile(r"^(\d{1,3}(,\d{3})+|\d+)(\.\d+)?$")
# a Wilson label is a number with a letter (20a), or a motion and its bond; the motion's glyph is spelled out
MOTIONS = {"]": "nu", "υ": "nu", "ν": "nu", "γ": "gamma", "β": "beta"}
SPECIES = ("A1", "A2", "B1", "B2")
EXPECTED_MODES = {"A1": 12, "A2": 3, "B1": 7, "B2": 11}
FIELDS = ("molecule", "mode", "symmetry", "wilson", "exp_cm1", "uncertainty_cm1", "tier", "source", "doi", "method",
          "assigned_how", "via", "paper_anharmonic_cm1", "note")
PINNED_SHA256 = "088ac68f0940a974379c0fbc4793c76c7c9ebf1969963ce37a68069b46b75c18"


@dataclass(frozen=True)
class Source:
    """One experimental column of the table: where its values come from and how many the column must hold."""

    name: str
    x: float
    doi: str
    method: str
    values: int


SOURCES = (
    Source("Kwon 2003", 161.0, "10.1021/jp036391w",
           "the table's paper calls the values gas phase; the original is a threshold-ionisation (MATI) study; origin of the "
           "neutral molecule's values not read", 33),
    Source("Rajasekhar 2022", 243.0, "10.1016/j.jqsrt.2022.108159",
           "gas-phase IR at a resolution of 0.5 cm-1 by the table's paper; the column also holds infrared-forbidden A2 modes and "
           "values below that spectrum's 500 cm-1, so not every value is a vapour band centre; original not read", 31),
)


def wavenumber(text: str) -> str:
    """The cell as a plain number string ('3,080' is 3080); '' for an empty cell or a placeholder; anything else is refused."""
    if text in PLACEHOLDERS or not text:
        return ""
    if not NUMBER.fullmatch(text):
        raise SystemExit(f"a cell that should hold a wavenumber holds {text!r}")
    return text.replace(",", "")


def wilson(row: Row) -> str:
    """The row's Wilson label, e.g. '20a' or 'nu CN'; an empty column or a motion glyph that is not known is refused."""
    words = [text for x, text in row if WILSON_LEFT <= x < WILSON_RIGHT]
    if len(words) == 1 and re.fullmatch(r"[0-9]+[ab]?", words[0]):
        return words[0]
    if len(words) == 2 and words[0] in MOTIONS and re.fullmatch(r"[A-Z]+", words[1]):
        return f"{MOTIONS[words[0]]} {words[1]}"
    raise SystemExit(f"not a Wilson label: {words}")


def table_rows(folder: Path) -> list[tuple[str, Row]]:
    """The table's mode rows with the symmetry species each stands under."""
    found, species = [], ""
    for page, y_min, y_max in PAGES:
        above: tuple[float, Row] = (-RAISED_WITHIN, [])
        for y, row in page_rows(folder / PDF, page):
            if not y_min <= y <= y_max:
                continue
            first_x, first = row[0]
            if first in SPECIES and abs(first_x - SPECIES_X) <= 5 and len(row) == 1:
                species = first
            elif MODE.match(word_at(row, MODE_X)):
                if not species:
                    raise SystemExit(f"page {page}: a mode row at height {y} stands under no symmetry species")
                # a Greek glyph can sit on its own baseline just above its row: the Wilson column's words of that row belong here
                raised = [(x, text) for x, text in above[1] if WILSON_LEFT <= x < WILSON_RIGHT] if y - above[0] <= RAISED_WITHIN else []
                found.append((species, sorted([*raised, *row])))
            above = (y, row)
    return found


def shared_notes(records: list[dict[str, str]]) -> None:
    """Write into each record's note the other modes that carry the same value in the same source."""
    by_value: dict[tuple[str, str], list[str]] = {}
    for r in records:
        by_value.setdefault((r["source"], r["exp_cm1"]), []).append(r["mode"])
    for r in records:
        others = [m for m in by_value[(r["source"], r["exp_cm1"])] if m != r["mode"]]
        r["note"] = f"the same value stands for mode {', '.join(others)} in this source" if others else ""


def records(folder: Path) -> list[dict[str, str]]:
    """One record per mode and experimental column that holds a value; a table that reads otherwise than pinned is refused."""
    rows = table_rows(folder)
    numbers = [int(MODE.match(word_at(row, MODE_X)).group(1)) for _species, row in rows]
    if numbers != list(range(1, len(numbers) + 1)):
        raise SystemExit(f"the mode numbers are not 1..n in order: {numbers}")
    per_species = Counter(species for species, _row in rows)
    if dict(per_species) != EXPECTED_MODES:
        raise SystemExit(f"modes per species {dict(per_species)}, group theory gives {EXPECTED_MODES}")
    out = []
    for (species, row), number in zip(rows, numbers, strict=True):
        anharmonic = wavenumber(word_at(row, ANHARMONIC_X))
        if not anharmonic:
            raise SystemExit(f"mode {number}: the paper's anharmonic value is missing")
        for source in SOURCES:
            value = wavenumber(word_at(row, source.x))
            if value:
                out.append({"molecule": "benzonitrile", "mode": str(number), "symmetry": species, "wilson": wilson(row),
                            "exp_cm1": value, "uncertainty_cm1": "", "tier": "", "source": source.name, "doi": source.doi,
                            "method": source.method, "assigned_how": "not read", "via": VIA, "paper_anharmonic_cm1": anharmonic})
    counts = Counter(r["source"] for r in out)
    wrong = {s.name: (counts.get(s.name, 0), s.values) for s in SOURCES if counts.get(s.name, 0) != s.values}
    if wrong:
        raise SystemExit(f"values per experimental column differ from the pinned ones (found, pinned): {wrong}")
    shared_notes(out)
    return out


def csv_text(rows: list[dict[str, str]]) -> str:
    """The records as the CSV's text."""
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue()


def main(argv: list[str]) -> int:
    """Read the table, refuse a reading that differs from the pinned one, write the CSV."""
    if len(argv) != 2:
        raise SystemExit("measured_fundamentals_extract.py <folder with the PDF> <out.csv>")
    folder, out = Path(argv[0]), Path(argv[1])
    if not (folder / PDF).is_file():
        raise SystemExit(f"not in {folder}: {PDF}")
    rows = records(folder)
    text = csv_text(rows)
    found = hashlib.sha256(text.encode("utf-8")).hexdigest()
    if found != PINNED_SHA256:
        raise SystemExit(f"the CSV's sha256 is {found}, pinned {PINNED_SHA256}: the PDF reads differently, nothing written")
    tmp = out.with_name(out.name + ".tmp")
    with open(tmp, "w", encoding="utf-8", newline="") as handle:
        handle.write(text)
    os.replace(tmp, out)
    print(f"{len(rows)} values of {len({r['mode'] for r in rows})} modes written to {out}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
