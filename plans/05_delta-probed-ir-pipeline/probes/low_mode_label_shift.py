"""How far the labels of a set move when their modes below 100 cm-1 are measured again (TASKS 218; the registration of the
definitive split, amendment 8).

    python low_mode_label_shift.py <aromir src> <corpus molecules> <patch folder> <ids file> <out json>

`<ids file>` names the molecules that were to be measured (one per line, the id first, `#` comments), `<patch folder>` is
the out folder of `low_mode_patch_run.py`. Per molecule and functional the wavenumbers of the label as made and as measured are computed
by aromir from the stored Hessians and paired in ascending order. The record holds what amendment 8 reads:

(a) the signed shift (measured minus as made) of every mode that lay below the threshold as made, as the mean over
    molecules of each molecule's mean, with its standard error: per functional, and for the difference ωB97X minus B3LYP
    over the modes that lay below the threshold in either functional;
(b) the rms shift of the ωB97X wavenumbers per judged kind, over all modes of the molecules, the unmoved ones included.
    A mode's kind is the one aromir's band rule gives the B3LYP mode as made at the same place in the ascending order: the
    registered read files a band under the kind of its low-level mode, and so an ωB97X mode that is imaginary as made
    (the band rule's 'other') still counts where the read would count it. The imaginary modes as made are counted;
(c) the largest shift of a mode that lay above the threshold as made, per functional;

and the rule's word: measure the training labels when the mean of (a) for the difference lies more than two standard
errors from zero or when (b) exceeds 0.5 cm-1 in a judged kind, else train on the labels as made.

Refused before any Hessian is read: a missing folder or file, an out file that exists, a patch folder made with another
threshold, fewer than two molecules, a molecule named twice, a molecule of the list without its labels or without both
measured Hessians (all named), a measurement made with other settings, and an aromir whose tracked files differ from its
commit: the rule is read once, on the whole list, by code the record can name. Read-only on the corpus and the patch
folder.
"""

from __future__ import annotations

import json
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import numpy as np
import split_cells as sc
import split_molecules as sm
import split_read as sr

TAGS = ("b3lyp", "wb97x")                       # the order of split_molecules.LABELS[1:] and of split_molecules.MEASURED
DIFFERENCE = "wb97x minus b3lyp"
STANDARD_ERRORS = 2.0                           # amendment 8: a mean further from zero than this many standard errors
FLOOR_CM = 0.5                                  # amendment 8: the rms shift a judged kind may carry
MEASURE, AS_MADE = "measure the training and validation labels below the threshold", "train on the labels as made"
DIFFERENCE_SAYS = ("per molecule the mean, over the places in the ascending order where either functional's mode lay below the "
                   "threshold as made, of the ωB97X shift minus the B3LYP shift at that place")
KIND_SAYS = "the kind aromir's band rule gives the B3LYP mode as made at the same place in the ascending order"


@dataclass(frozen=True)
class Request:
    """One read: where aromir, the labels and the measurements are, which molecules, and where the record goes. Refused
    as it is made: see the module's first lines."""

    aromir_src: Path
    corpus: Path
    patch: Path
    ids_file: Path
    out: Path

    def __post_init__(self) -> None:
        for folder in (self.aromir_src, self.corpus, self.patch, self.out.parent):
            if not folder.is_dir():
                raise SystemExit(f"{folder}: no such folder")
        if not self.ids_file.is_file():
            raise SystemExit(f"{self.ids_file}: no such file")
        if self.out.exists():
            raise SystemExit(f"{self.out} exists: the rule is read once")
        sm.check_measured(self.patch, "tests")        # the helper's mode word: it refuses measured labels for a validation *read*

    @property
    def ids(self) -> tuple[str, ...]:
        """The molecules of the list, in its order."""
        lines = (line.split("#")[0].strip() for line in self.ids_file.read_text(encoding="utf-8").splitlines())
        return tuple(line.split()[0] for line in lines if line)


@dataclass(frozen=True)
class Shifts:
    """One molecule: per functional the wavenumbers as made and their shifts, ascending, and per place the kind of the
    B3LYP mode as made."""

    mol_id: str
    as_made: dict[str, np.ndarray]
    shift: dict[str, np.ndarray]
    kinds: tuple[str, ...]


def whole_list(request: Request) -> tuple[str, ...]:
    """The list's molecules, refused when fewer than two or when one lacks a measured Hessian or its settings differ."""
    ids = request.ids
    if len(set(ids)) != len(ids) or len(ids) < 2:
        raise SystemExit(f"{request.ids_file}: {len(ids)} molecules, {len(ids) - len(set(ids))} named twice; a mean with its "
                         "standard error needs two molecules, each once")
    bare = [i for i in ids if not all((request.corpus / i / name).is_file() for name in sm.LABELS)]
    if bare:
        raise SystemExit(f"{len(bare)} of {len(ids)} molecules without their labels in {request.corpus}: {bare[:10]}")
    missing = [i for i in ids if not all((request.patch / i / name).is_file() for name in sm.MEASURED)]
    if missing:
        raise SystemExit(f"{len(missing)} of {len(ids)} molecules without both measured Hessians in {request.patch}; the rule is "
                         f"read on the whole list: {missing[:10]}")
    for mol_id in ids:
        for name in sm.MEASURED:
            try:
                sm.check_measurement(request.patch / mol_id / name)
            except ValueError as fault:
                raise SystemExit(str(fault)) from fault
    return ids


def ascending(aromir: SimpleNamespace, hessian: np.ndarray, geometry: Any) -> tuple[np.ndarray, Any]:
    """The wavenumbers of a Hessian in ascending order, and aromir's modes they came from."""
    modes = aromir.vibrations.vibrational_modes(hessian, geometry)
    return np.sort(np.asarray(modes.wavenumbers, dtype=float)), modes


def molecule_shifts(aromir: SimpleNamespace, request: Request, mol_id: str) -> Shifts:
    """One molecule's shifts, per functional, and per place in the ascending order the kind of the B3LYP mode as made."""
    folder = request.corpus / mol_id
    geometry, *made = sm.corpus_molecule(aromir, folder)
    _, *measured = sm.corpus_molecule(aromir, folder, request.patch / mol_id, sm.MEASURED)
    as_made, shift, modes = {}, {}, {}
    for tag, before, after in zip(TAGS, made, measured, strict=True):
        as_made[tag], modes[tag] = ascending(aromir, before, geometry)
        shift[tag] = ascending(aromir, after, geometry)[0] - as_made[tag]
    low = modes[TAGS[0]]
    bands = aromir.bands.classify(geometry, low)
    order = np.argsort(np.asarray(low.wavenumbers, dtype=float))
    return Shifts(mol_id, as_made, shift, tuple(sc.KIND_OF[bands[index]] for index in order))


def mean_with_error(per_molecule: list[float]) -> dict[str, Any]:
    """The mean over molecules, its standard error, and whether it lies further from zero than the rule allows."""
    values = np.asarray(per_molecule, dtype=float)
    if len(values) < 2:
        return {"n_molecules": len(values), "mean_cm": None, "standard_error_cm": None, "differs_from_zero": None}
    mean, error = float(values.mean()), float(values.std(ddof=1) / np.sqrt(len(values)))
    return {"n_molecules": len(values), "mean_cm": mean, "standard_error_cm": error,
            "differs_from_zero": bool(abs(mean) > STANDARD_ERRORS * error)}


def soft_mode_shifts(molecules: list[Shifts], below_cm: float) -> dict[str, Any]:
    """(a): per functional and for their difference the mean shift of the modes below the threshold as made."""
    per_molecule: dict[str, list[float]] = {tag: [] for tag in (*TAGS, DIFFERENCE)}
    for one in molecules:
        soft = {tag: one.as_made[tag] < below_cm for tag in TAGS}
        for tag in TAGS:
            if soft[tag].any():
                per_molecule[tag].append(float(one.shift[tag][soft[tag]].mean()))
        either = soft[TAGS[0]] | soft[TAGS[1]]
        if either.any():
            per_molecule[DIFFERENCE].append(float((one.shift[TAGS[1]] - one.shift[TAGS[0]])[either].mean()))
    return {tag: mean_with_error(values) for tag, values in per_molecule.items()}


def floor_per_kind(molecules: list[Shifts]) -> dict[str, Any]:
    """(b): the rms shift of the ωB97X wavenumbers per kind, over all modes."""
    shifts = np.concatenate([one.shift[TAGS[1]] for one in molecules])
    kinds = np.array([kind for one in molecules for kind in one.kinds])
    cells = {}
    for kind in sc.KINDS:
        mine = shifts[kinds == kind]
        rms = float(np.sqrt(np.mean(mine**2))) if len(mine) else None
        cells[kind] = {"n_modes": len(mine), "rms_shift_cm": rms, "judged": kind in sc.JUDGED,
                       "above_the_floor": bool(kind in sc.JUDGED and rms is not None and rms > FLOOR_CM)}
    return cells


def largest_above(molecules: list[Shifts], below_cm: float) -> dict[str, Any]:
    """(c): per functional the largest shift of a mode that lay above the threshold as made, and its molecule."""
    out = {}
    for tag in TAGS:
        found = [(float(np.abs(one.shift[tag][one.as_made[tag] >= below_cm]).max()), one.mol_id) for one in molecules
                 if (one.as_made[tag] >= below_cm).any()]
        out[tag] = None if not found else dict(zip(("shift_cm", "id"), max(found), strict=True))
    return out


def rule_word(soft: dict[str, Any], floor: dict[str, Any]) -> tuple[str, list[str]]:
    """Amendment 8's word on the numbers, and the reasons that carry it."""
    reasons = []
    if soft[DIFFERENCE]["differs_from_zero"]:
        reasons.append(f"the mean shift of the difference, {soft[DIFFERENCE]['mean_cm']:.2f} cm-1, lies more than "
                       f"{STANDARD_ERRORS:g} standard errors ({soft[DIFFERENCE]['standard_error_cm']:.2f}) from zero")
    reasons += [f"{kind}: an rms shift of {cell['rms_shift_cm']:.2f} cm-1, above {FLOOR_CM}" for kind, cell in floor.items()
                if cell["above_the_floor"]]
    return (MEASURE if reasons else AS_MADE), reasons


def write_new(path: Path, record: dict[str, Any]) -> None:
    """The record beside its target, then moved into place."""
    partial = path.with_name(path.name + ".partial")
    partial.write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(partial, path)


def run(request: Request) -> dict[str, Any]:
    """The read of one request; the record it has written."""
    ids = whole_list(request)
    aromir = sr.load_aromir(request.aromir_src)
    if aromir.uncommitted_changes:
        raise SystemExit(f"{request.aromir_src}: tracked files differ from commit {aromir.commit}; the rule is read on a commit, so "
                         "that its record names the code")
    molecules = [molecule_shifts(aromir, request, mol_id) for mol_id in ids]
    soft = soft_mode_shifts(molecules, sm.TEST_LABELS_BELOW_CM)
    if soft[DIFFERENCE]["mean_cm"] is None:
        raise SystemExit("fewer than two molecules with a mode below the threshold: the rule cannot be read")
    floor = floor_per_kind(molecules)
    word, reasons = rule_word(soft, floor)
    record = {"read": "amendment 8 of the definitive split's registration", "below_cm": sm.TEST_LABELS_BELOW_CM,
              "step_bohr": sm.STEP_BOHR, "ids_file": request.ids_file.name, "n_molecules": len(ids),
              "aromir_commit": aromir.commit, "pairing": "ascending order, per functional", "difference": DIFFERENCE_SAYS,
              "kind_of_a_mode": KIND_SAYS,
              "imaginary_as_made": {tag: int(sum((one.as_made[tag] < 0).sum() for one in molecules)) for tag in TAGS},
              "soft_mode_shift": soft, "floor_per_kind": floor, "largest_shift_above": largest_above(molecules, sm.TEST_LABELS_BELOW_CM),
              "rule": {"standard_errors": STANDARD_ERRORS, "floor_cm": FLOOR_CM, "word": word, "reasons": reasons},
              "per_molecule": {one.mol_id: {tag: {"lowest_as_made_cm": float(one.as_made[tag][0]),
                                                  "largest_shift_cm": float(np.abs(one.shift[tag]).max())} for tag in TAGS}
                               for one in molecules}}
    write_new(request.out, record)
    for tag, cell in soft.items():
        said = "no mean" if cell["mean_cm"] is None else f"mean shift {cell['mean_cm']:+.2f} ± {cell['standard_error_cm']:.2f} cm-1"
        print(f"(a) {tag}: {said} over {cell['n_molecules']} molecules with a mode below the threshold", flush=True)
    for kind, cell in floor.items():
        if cell["n_modes"]:
            print(f"(b) {kind}: rms shift {cell['rms_shift_cm']:.2f} cm-1 over {cell['n_modes']} modes", flush=True)
    print(f"imaginary modes as made: {record['imaginary_as_made']}", flush=True)
    print(f"the rule's word: {word}" + "".join(f"\n  because {reason}" for reason in reasons), flush=True)
    return record


def main(argv: list[str] | None = None) -> int:
    """Read the command line (see the module's first lines) and run the read."""
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 5:
        raise SystemExit(__doc__)
    run(Request(*(Path(a) for a in args)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
