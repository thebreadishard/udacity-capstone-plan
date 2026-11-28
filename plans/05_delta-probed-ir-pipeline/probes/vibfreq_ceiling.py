"""An upper bound on what a per-kind correction achieves, on published values only (TASKS 303, section 6 of the draft
registration; TASKS 318).

How close can a harmonic calculation plus a correction of one or two numbers per kind of vibration come to experimental
fundamentals? Read on VIBFREQ1295 (Zapata Trujillo & McKemmish 2022, doi 10.1021/acs.jpca.2c01438; CC0): for six aromatic
rings of C, H, N, O it gives a fundamental per mode — the dataset's experimental value; its phase and method per value are the
dataset's and were not checked here — with a CCSD(T)-F12c harmonic value for the same mode (the level, geometry and basis are
the paper's; not read here). No number of ours enters. Per kind, each correction is fitted by least squares on the other
molecules and applied to the one left out:

    none    nu = omega                      offset  nu = omega + c
    scale   nu = s * omega                  affine  nu = a + b * omega

Kinds: X-H stretch (experimental value above 2300 cm-1; the two N-H stretches share the kind with the C-H ones), out of plane,
other in plane. Out of plane is read from the dataset's symmetry labels by the rule per molecule in RINGS, and the count must
be N - 3, a planar molecule's number of out-of-plane vibrations.

What the bound is and is not. Supported: a per-kind correction of one or two numbers does not reach 2 cm-1 on this dataset.
Not separated: the residual mixes mode-specific anharmonicity (with Fermi resonance in the stretches), the harmonic values'
own error, and the dataset's pairing and labelling. Known faults of the labels, found by the independent review of this
script (28 Nov 2026): furan uses B1 for in-plane and for out-of-plane modes, so its rule takes A2 and the B1 modes below
1000 cm-1 — the labels as they stand, not a reassignment; in furan and in pyrrole one in-plane and one out-of-plane mode
appear to have exchanged labels, which the N - 3 count cannot see. A defensible reassignment moved the mean absolute errors
by at most 0.4 cm-1 in that review. Several experimental values are rounded (23 of pyrazine's 24 are whole numbers) and some
modes are silent in the infrared and Raman, so they cannot all be directly observed gas-phase band centres. Tetrazole is
left out: the dataset names one tautomer and encodes the other.

    python probes/vibfreq_ceiling.py <VIBFREQ1295_Data.tab> <out prefix>      # writes <prefix>.json and <prefix>.md
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import os
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np

STRETCH_ABOVE_CM1 = 2300.0
WITHIN_CM1 = 2.0
TRIMMED_SHARE = 0.05
KINDS = ("out of plane", "other in plane", "X-H stretch")
MODELS = ("none", "offset", "scale", "affine")


@dataclass(frozen=True)
class Ring:
    """One molecule of the dataset: its name there, its number of atoms, every symmetry label it may carry, the labels of
    its out-of-plane vibrations and, where the dataset uses a label for both kinds, the wavenumber below which that label is
    out of plane."""

    dataset_name: str
    name: str
    n_atoms: int
    labels: frozenset[str]
    out_of_plane: frozenset[str]
    mixed_label: str | None = None
    mixed_below_cm1: float | None = None

    def __post_init__(self) -> None:
        if (self.mixed_label is None) != (self.mixed_below_cm1 is None):
            raise ValueError(f"{self.name}: a mixed label and its wavenumber limit are given together or not at all")
        if not self.out_of_plane <= self.labels or (self.mixed_label is not None and self.mixed_label not in self.labels):
            raise ValueError(f"{self.name}: an out-of-plane or mixed label is not among the ring's labels")


C2V = frozenset({"A1", "A2", "B1", "B2"})
CS = frozenset({"A'", "A''"})
D2H = frozenset({"A_g", "B1_g", "B2_g", "B3_g", "A_u", "B1_u", "B2_u", "B3_u"})
RINGS = (
    Ring("c-C5H5N", "pyridine", 11, C2V, frozenset({"A2", "B1"})),
    Ring("c-C4H5N", "pyrrole", 10, C2V, frozenset({"A2", "B1"})),
    # the dataset's convention for pyrazine: x perpendicular to the plane, so these four are the irreps odd under sigma(yz)
    Ring("c-C4H4N2", "pyrazine", 10, D2H, frozenset({"A_u", "B3_u", "B2_g", "B1_g"})),
    Ring("c-C4H4O", "furan", 9, C2V, frozenset({"A2"}), mixed_label="B1", mixed_below_cm1=1000.0),
    Ring("c-C3H3NO", "1,3-oxazole", 8, CS, frozenset({"A''"})),
    Ring("c-C3H3NO_1", "1,2-oxazole", 8, CS, frozenset({"A''"})),
)


@dataclass(frozen=True)
class Mode:
    """One fundamental: the molecule, its kind, the experimental value and the dataset's harmonic value, in cm-1."""

    molecule: str
    kind: str
    measured: float
    harmonic: float


def symmetry_label(cell: str) -> str:
    """The dataset's symmetry label. In the A'' rows the dataset's quoting is damaged: the csv module returns the cell as
    A, backslash, quote, tab and the next column's text, and shifts every later column by one. This script reads only columns
    before the symmetry, so only this cell needs the repair."""
    return "A''" if cell.startswith('A\\"') else cell.strip()


def kind_of(ring: Ring, label: str, measured: float) -> str:
    """The kind of one vibration by the rule in the module's text; a label the ring cannot carry is refused."""
    if label not in ring.labels:
        raise SystemExit(f"{ring.name}: symmetry label {label!r} is not one of {sorted(ring.labels)}")
    if measured > STRETCH_ABOVE_CM1:
        return "X-H stretch"
    mixed = ring.mixed_label is not None and label == ring.mixed_label and measured < ring.mixed_below_cm1
    return "out of plane" if label in ring.out_of_plane or mixed else "other in plane"


def wavenumber(ring: Ring, row: dict[str, str], column: str) -> float:
    """A finite wavenumber from the row, or a refusal that names the molecule and the mode."""
    try:
        value = float(row[column])
    except ValueError:
        value = math.nan
    if not math.isfinite(value):
        raise SystemExit(f"{ring.name} mode {row['Mode']}: {column} is {row[column]!r}, not a number")
    return value


def read_modes(path: Path, rings: tuple[Ring, ...] = RINGS) -> list[Mode]:
    """The rings' fundamentals. Refused: a ring without 3N - 6 distinct modes, or without N - 3 out of plane."""
    by_name = {r.dataset_name: r for r in rings}
    with open(path, encoding="latin-1", newline="") as handle:
        rows = [row for row in csv.DictReader(handle, delimiter="\t") if row["Molecule"] in by_name]
    modes = []
    for ring in rings:
        mine = [row for row in rows if row["Molecule"] == ring.dataset_name]
        if len(mine) != 3 * ring.n_atoms - 6 or len({row["Mode"] for row in mine}) != len(mine):
            raise SystemExit(f"{ring.name}: {len(mine)} rows, 3N - 6 is {3 * ring.n_atoms - 6}, or a mode is listed twice")
        found = []
        for row in mine:
            measured = wavenumber(ring, row, "ExpFreq_New")
            found.append(Mode(ring.name, kind_of(ring, symmetry_label(row["Symmetry"]), measured), measured,
                              wavenumber(ring, row, "CCSD(T)-F12c_Freqs")))
        out_of_plane = sum(m.kind == "out of plane" for m in found)
        if out_of_plane != ring.n_atoms - 3:
            raise SystemExit(f"{ring.name}: {out_of_plane} out-of-plane modes by the labels, a planar molecule has {ring.n_atoms - 3}")
        modes += found
    return modes


def predict(model: str, train: list[Mode], harmonic: np.ndarray) -> np.ndarray:
    """Fundamentals from harmonic values, with the model fitted on the training modes."""
    x = np.array([m.harmonic for m in train])
    y = np.array([m.measured for m in train])
    if model == "none":
        return harmonic
    if model == "offset":
        return harmonic + float(np.mean(y - x))
    if model == "scale":
        return harmonic * float(x @ y / (x @ x))
    if model == "affine":
        slope, intercept = np.polyfit(x, y, 1)
        return intercept + slope * harmonic
    raise ValueError(f"unknown model {model!r}")


def errors_by_molecule(modes: list[Mode], kind: str, model: str, *, leave_out: bool) -> dict[str, np.ndarray]:
    """Per molecule: predicted minus experimental for its modes of the kind. With leave_out the model is fitted on the other
    molecules; without it on all of them, the optimistic bound."""
    mine = [m for m in modes if m.kind == kind]
    molecules = sorted({m.molecule for m in mine})
    if len(molecules) < 2:
        raise SystemExit(f"{kind}: {len(molecules)} molecule(s) — leaving one out needs two")
    errors = {}
    for molecule in molecules:
        test = [m for m in mine if m.molecule == molecule]
        train = [m for m in mine if m.molecule != molecule] if leave_out else mine
        predicted = predict(model, train, np.array([m.harmonic for m in test]))
        errors[molecule] = predicted - np.array([m.measured for m in test])
    return errors


def summary(errors: dict[str, np.ndarray], in_sample: dict[str, np.ndarray]) -> dict[str, object]:
    """The statistics of one kind and model over all left-out modes, the spread of the molecules' mean errors, and the mean
    absolute error of the fit on all molecules."""
    everything = np.concatenate(list(errors.values()))
    absolute = np.sort(np.abs(everything))
    kept = absolute[: absolute.size - math.ceil(TRIMMED_SHARE * absolute.size)]
    means = np.array([e.mean() for e in errors.values()])
    return {
        "modes": int(everything.size), "molecules": len(errors),
        "mae": float(absolute.mean()), "median_abs": float(np.median(absolute)), "mae_trimmed": float(kept.mean()),
        "mae_in_sample": float(np.abs(np.concatenate(list(in_sample.values()))).mean()),
        "rmse": float(np.sqrt((everything**2).mean())), "bias": float(everything.mean()),
        "q95_abs": float(np.quantile(absolute, 0.95)), "within": int((absolute <= WITHIN_CM1).sum()),
        "molecule_bias_sd": float(means.std(ddof=1)),
        "per_molecule": {name: {"modes": int(e.size), "bias": float(e.mean()), "mae": float(np.abs(e).mean())} for name, e in errors.items()},
    }


def ceiling(modes: list[Mode]) -> dict[str, dict[str, dict[str, object]]]:
    """Every kind and model."""
    return {kind: {model: summary(errors_by_molecule(modes, kind, model, leave_out=True),
                                  errors_by_molecule(modes, kind, model, leave_out=False)) for model in MODELS} for kind in KINDS}


def table(title: str, result: dict[str, dict[str, dict[str, object]]]) -> list[str]:
    """One markdown table of a ceiling."""
    lines = [f"## {title}", "",
             "| kind | modes | model | MAE | median | MAE without the worst 5 % | MAE fitted on all | bias | 95th pct | within 2 cm⁻¹ "
             "| sd of the molecules' bias |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for kind in KINDS:
        for model in MODELS:
            s = result[kind][model]
            lines.append(f"| {kind} | {s['modes']} | {model} | {s['mae']:.1f} | {s['median_abs']:.1f} | {s['mae_trimmed']:.1f} | "
                         f"{s['mae_in_sample']:.1f} | {s['bias']:+.1f} | {s['q95_abs']:.1f} | {s['within']} of {s['modes']} | "
                         f"{s['molecule_bias_sd']:.1f} |")
    return [*lines, ""]


def page(source: Path, modes: list[Mode], record: dict[str, object]) -> str:
    """The markdown page of the record."""
    mixed = ", ".join(record["mixed_label_rings"])
    return "\n".join([
        "# An upper bound on what a per-kind correction achieves, on VIBFREQ1295", "",
        f"`probes/vibfreq_ceiling.py` on `{source.name}` (sha256 {record['source_sha256'][:16]}…): the dataset's {len(modes)} "
        f"experimental fundamentals of {len(RINGS)} rings ({', '.join(r.name for r in RINGS)}) against its CCSD(T)-F12c harmonic "
        "value per mode, each correction fitted leaving one molecule out. Errors are predicted minus experimental, in cm⁻¹. "
        f"{record['whole_number_values']} of the experimental values are whole numbers. The residual mixes mode-specific "
        "anharmonicity, the harmonic values' own error and the dataset's pairing and labels; a defensible reassignment of the "
        "furan and pyrrole labels moved the mean absolute errors by at most 0.4 cm⁻¹ (the review of the script).", "",
        *table("All six rings", record["all"]),
        *table(f"Without {mixed} (one label used for both kinds; pyrrole's suspected exchange of two labels remains)",
               record["without_mixed_label_rings"])])


def write(path: Path, text: str) -> None:
    """Write through a temp file moved over the name."""
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8", newline="\n")
    os.replace(tmp, path)


def main(argv: list[str]) -> int:
    """Read the dataset, compute both ceilings (all rings; without the mixed-label ring), write the record and the page."""
    if len(argv) != 2:
        raise SystemExit("vibfreq_ceiling.py <VIBFREQ1295_Data.tab> <out prefix>")
    source, prefix = Path(argv[0]), Path(argv[1])
    modes = read_modes(source)
    mixed = [r.name for r in RINGS if r.mixed_label]
    record = {
        "source": source.name, "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "stretch_above_cm1": STRETCH_ABOVE_CM1, "within_cm1": WITHIN_CM1, "trimmed_share": TRIMMED_SHARE,
        "rings": [r.name for r in RINGS], "mixed_label_rings": mixed,
        "modes_per_kind": {kind: sum(m.kind == kind for m in modes) for kind in KINDS},
        "whole_number_values": sum(m.measured.is_integer() for m in modes),
        "all": ceiling(modes), "without_mixed_label_rings": ceiling([m for m in modes if m.molecule not in mixed]),
    }
    text = page(source, modes, record)
    write(prefix.with_name(prefix.name + ".json"), json.dumps(record, indent=1))
    write(prefix.with_name(prefix.name + ".md"), text)
    print(text, flush=True)
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
