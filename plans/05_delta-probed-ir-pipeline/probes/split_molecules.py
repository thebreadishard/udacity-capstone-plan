"""The sets of a frozen split in the layout `probes/split_read.py` and aromir's `evaluation.measure` read (TASKS 448, 455).

    python split_molecules.py tests|validation <aromir src> <split folder> <corpus molecules> <out folder> [<drop-outs.tsv>]
                                               [--measured <patch folder>]

Per set of the mode a folder under `<out folder>` (a test set's is named as its id file, the validation set's `validation`),
per molecule one `NNN_<id>.npz` with `symbols`, `coords_bohr`, `hessian` (the B3LYP analytic Hessian, projected) and
`reference_hessian` (the ωB97X analytic one), the atoms in the order aromir gives the molecule when it reads it as an xyz
file. NNN is the molecule's place in the id file, so the files' order is the id file's.

A molecule that ends without usable labels drops out of its set (the registration: a failed optimisation, an imaginary
low-level mode, no analytic labels): `<drop-outs.tsv>` (columns id, reason) names each one, and they are written to
`<out folder>/dropped_out.tsv` for the read, with whether the corpus has labels for them. A listed molecule that has neither
labels in the corpus nor a row there is refused — it may still be computing — and so is a row without a reason, a second
row for a molecule, and a row for a molecule no set of the mode lists. A molecule with a row is not written. One that has
labels all the same must have an imaginary mode in its low-level Hessian, computed or averaged over its symmetries, which
is checked here: no words in a file take a
molecule with usable labels out of a test set.

`--measured <patch folder>` (the tests only; the registration, amendment 6) takes both Hessians of a molecule from the
folder a `probes/low_mode_patch_run.py` run wrote with its threshold at TEST_LABELS_BELOW_CM
(`<patch folder>/<id>/hessian_<xc>_analytic_grfpatch.npz`: the label with its modes below the threshold measured again by
grid-response gradients), where the molecule has them. A molecule without them keeps its labels as made, and
`<out folder>/labels_measured.tsv` says of every molecule which it is (`split_read.MEASURED_WORDS`): measured, nothing to
measure, or a mode below the threshold and no measurement. Refused: a patch folder made with another threshold, and a
molecule with one measured Hessian of the two. Without the option the labels are the corpus's, as made.

Read-only on the corpus and the split folder; no quantum chemistry. The out folder must not exist and appears whole or not at
all.
"""

from __future__ import annotations

import csv
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import low_mode_patch
import numpy as np
import split_read as sr
from vibrations import STEP_BOHR  # the runner's step; low_mode_patch has put the corpus code on the path

LABELS = ("geometry.json", "hessian_b3lyp_analytic.npz", "hessian_wb97x_analytic.npz")
AMEND = ("the registration lets a molecule drop out for a failed optimisation, an imaginary low-level mode or missing "
         "analytic labels; any other reason needs an amendment of the registration")
MOST_MOLECULES = 1000          # NNN has three digits, and the files' order is the id file's
TEST_LABELS_BELOW_CM = 100.0   # the registration, amendment 6: the test labels' modes below this are measured again
MEASURED = tuple(f"hessian_{tag}_analytic_grfpatch.npz" for tag in low_mode_patch.LABEL_TAGS)
MEASURED_FLAG = "--measured"


def reasons(path: Path | None, listed: dict[str, tuple[str, ...]]) -> dict[str, str]:
    """The reason of every molecule that dropped out, by id. Refused: a row of a molecule no set of this mode lists, a row
    without a reason, a second row of one molecule."""
    out: dict[str, str] = {}
    if path is None:
        return out
    known = {i for ids in listed.values() for i in ids}
    with path.open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle, delimiter="\t"):
            mol_id, reason = row.get("id"), (row.get("reason") or "").strip()
            if mol_id not in known or not reason or mol_id in out:
                raise SystemExit(f"{path}: the row {dict(row)} names no molecule of this mode's sets with a reason, or names one a "
                                 "second time")
            out[mol_id] = reason
    return out


def has_labels(folder: Path) -> bool:
    """Whether a corpus molecule has its geometry and both analytic Hessians."""
    return all((folder / part).is_file() for part in LABELS)


def members(listed: dict[str, tuple[str, ...]], corpus: Path, gone: dict[str, str]) -> dict[str, list[tuple[int, str]]]:
    """Per set the molecules to write, each with its place in the id file. Refused: a set too long for the files' numbering,
    a molecule without labels in the corpus and without a reason (all of them named), and a set that would be empty."""
    too_long = [name for name, ids in listed.items() if len(ids) > MOST_MOLECULES]
    if too_long:
        raise SystemExit(f"{too_long}: more than {MOST_MOLECULES} molecules; the files' numbers have three digits")
    wanted = {name: [(n, i) for n, i in enumerate(ids) if i not in gone] for name, ids in listed.items()}
    unlabelled = {name: [i for _, i in rows if not has_labels(corpus / i)] for name, rows in wanted.items()}
    if any(unlabelled.values()):
        raise SystemExit("molecules with neither labels in the corpus nor a reason among the drop-outs (still computing?): "
                         + "; ".join(f"{name} {len(ids)}: {ids}" for name, ids in unlabelled.items() if ids))
    empty = [name for name, rows in wanted.items() if not rows]
    if empty:
        raise SystemExit(f"no molecule left in {empty}")
    return wanted


def check_measured(measured: Path | None, mode: str) -> None:
    """Refuse measured labels for another mode than the tests, a missing patch folder, and one whose run settings do not
    say the threshold of the registration."""
    if measured is None:
        return
    if mode != "tests":
        raise SystemExit(f"{MEASURED_FLAG} is for the tests: the validation labels stay as made (the registration, amendment 6)")
    settings = measured / low_mode_patch.RUN_SETTINGS_NAME
    if not settings.is_file():
        raise SystemExit(f"{settings}: no such file; the folder is not one a low_mode_patch_run.py run wrote, or its threshold is unknown")
    below = json.loads(settings.read_text(encoding="utf-8")).get("below_cm")
    if below != TEST_LABELS_BELOW_CM:
        raise SystemExit(f"{settings}: made with a threshold of {below} cm-1, the registration's is {TEST_LABELS_BELOW_CM}")


def check_measurement(path: Path) -> None:
    """ValueError for a measured Hessian made with another threshold or step than the registration's (amendment 6): the
    patch folder holds the measurements of several machines, and each file says how it was made."""
    with np.load(path) as z:
        below, step = float(z["below_cm"]), float(z["step_bohr"])
    if (below, step) != (TEST_LABELS_BELOW_CM, STEP_BOHR):
        raise ValueError(f"{path.parent.name}/{path.name} was measured below {below} cm-1 with a step of {step} bohr; the "
                         f"registration's are {TEST_LABELS_BELOW_CM} and {STEP_BOHR}")


def modes_below(folder: Path) -> int:
    """How many directions the labels of a corpus molecule have below the threshold, in either functional."""
    return int(low_mode_patch.label_directions(folder, TEST_LABELS_BELOW_CM).shape[1])


def label_source(aromir: SimpleNamespace, folder: Path, measured: Path | None) -> tuple[Path, tuple[str, str], str | None]:
    """Where a molecule's two Hessians are read, their file names, and the word for `labels_measured.tsv` (None when no
    measured labels are asked for). A measurement whose low-level Hessian has an imaginary mode, computed or averaged, is
    not taken: the read refuses such a molecule, and its labels as made are the ones the split admitted. ValueError: one
    measured Hessian of the two (a measurement that has not ended, or a fetch that is not whole), and one made with other
    settings."""
    if measured is None:
        return folder, LABELS[1:], None
    there = [(measured / folder.name / name).is_file() for name in MEASURED]
    if not any(there):
        return folder, LABELS[1:], sr.MEASURED_WORDS[2 if modes_below(folder) else 1]
    if not all(there):
        raise ValueError(f"one measured Hessian of the two in {measured / folder.name}: the measurement has not ended or was not "
                         "fetched whole")
    for name in MEASURED:
        check_measurement(measured / folder.name / name)
    if imaginary_mode(aromir, folder, measured / folder.name, MEASURED):
        return folder, LABELS[1:], sr.MEASURED_WORDS[3]
    return measured / folder.name, MEASURED, sr.MEASURED_WORDS[0]


def corpus_molecule(aromir: SimpleNamespace, folder: Path, hessians_in: Path | None = None,
                    names: tuple[str, str] = LABELS[1:]) -> tuple[Any, np.ndarray, np.ndarray]:
    """The stored geometry of one corpus molecule and its two Hessians: the analytic labels, or the files `names` in
    `hessians_in`."""
    stored = json.loads((folder / LABELS[0]).read_text(encoding="utf-8"))
    symbols = tuple(s[0].upper() + s[1:].lower() for s in stored["symbols"])
    hessians = []
    for name in names:
        with np.load((hessians_in or folder) / name) as z:
            hessians.append(np.array(z["H_projected"], float))
        if hessians[-1].shape != (3 * len(symbols), 3 * len(symbols)):
            raise ValueError(f"{name}: a Hessian of shape {hessians[-1].shape} for {len(symbols)} atoms")
    return aromir.molecule.Geometry(symbols, np.array(stored["coords_bohr"], float)), hessians[0], hessians[1]


def imaginary_mode(aromir: SimpleNamespace, folder: Path, hessians_in: Path | None = None,
                   names: tuple[str, str] = LABELS[1:]) -> str | None:
    """Which low-level Hessian of a labelled corpus molecule has an imaginary mode, in `split_read.LABELS`' words: the
    computed one, else the one averaged over the molecule's symmetries (a spectrum is printed from that one under networks
    that read symmetrized molecules, and the read refuses on either). None: neither, or the labels cannot be read or
    averaged. The labels as made, or the files `names` in `hessians_in`."""
    try:
        geometry, low, _ = corpus_molecule(aromir, folder, hessians_in, names)
        if aromir.vibrations.vibrational_modes(low, geometry).n_imaginary:
            return sr.LABELS[1]
        averaged, maps = aromir.symmetry.symmetrized_geometry(geometry)
        if aromir.vibrations.vibrational_modes(aromir.symmetry.symmetrized_hessian(low, maps), averaged).n_imaginary:
            return sr.LABELS[2]
    except (aromir.errors.AromirError, ValueError, KeyError):
        return None
    return None


def labels_of_the_dropped_out(aromir: SimpleNamespace, corpus: Path, gone: dict[str, str]) -> dict[str, str]:
    """For every dropped-out molecule what the corpus has of it (`split_read.LABELS`). Refused, all named: one that has its
    labels and in them no imaginary low-level mode, computed or averaged."""
    labels: dict[str, str] = {}
    usable = []
    for mol_id, reason in gone.items():
        found = imaginary_mode(aromir, corpus / mol_id) if has_labels(corpus / mol_id) else sr.LABELS[0]
        if found is None:
            usable.append(f"{mol_id} ({reason})")
        else:
            labels[mol_id] = found
    if usable:
        raise SystemExit(f"{len(usable)} dropped-out molecules have labels in which no imaginary low-level mode is found, computed or "
                         f"averaged; {AMEND}: " + "; ".join(usable))
    return labels


def aromir_order(aromir: SimpleNamespace, geometry: Any, scratch: Path) -> list[int]:
    """The atom order aromir gives a molecule read from an xyz file in the corpus order."""
    lines = [str(geometry.n_atoms), "split_molecules"]
    for symbol, row in zip(geometry.symbols, geometry.coords_bohr * aromir.constants.ANGSTROM_PER_BOHR, strict=True):
        lines.append(f"{symbol} {row[0]:.10f} {row[1]:.10f} {row[2]:.10f}")
    path = scratch / "molecule.xyz"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return list(aromir.geometry.canonical_order(aromir.admission.parse_xyz(path)))


def write_molecule(aromir: SimpleNamespace, source: Path, target: Path, scratch: Path, measured: Path | None = None) -> str | None:
    """One corpus molecule as an aromir reference, its atoms and both Hessians in aromir's order; the word for its labels
    (`label_source`)."""
    hessians_in, names, word = label_source(aromir, source, measured)
    geometry, low, reference = corpus_molecule(aromir, source, hessians_in, names)
    order = aromir_order(aromir, geometry, scratch)
    index = (3 * np.array(order)[:, None] + np.arange(3)).ravel()
    aromir.evaluation.write(target, aromir.evaluation.Reference(source.name, geometry.reordered(order), low[np.ix_(index, index)],
                                                                reference[np.ix_(index, index)]))
    return word


def write_sets(aromir: SimpleNamespace, wanted: dict[str, list[tuple[int, str]]], corpus: Path, root: Path,
               measured: Path | None = None) -> None:
    """Every set's molecules under `root`, and with measured labels the list of which molecule has them. Refused, all named:
    a molecule whose labels cannot be read or whose atoms aromir cannot order."""
    faults = []
    words = [("set", "id", "labels")]
    with tempfile.TemporaryDirectory() as scratch:
        for name, rows in wanted.items():
            (root / name).mkdir()
            for number, mol_id in rows:
                try:
                    word = write_molecule(aromir, corpus / mol_id, root / name / f"{number:03d}_{mol_id}.npz", Path(scratch), measured)
                    if word is not None:
                        words.append((name, mol_id, word))
                except (aromir.errors.AromirError, ValueError, KeyError) as fault:
                    faults.append(f"{mol_id}: {type(fault).__name__}: {fault}")
    if faults:
        raise SystemExit(f"{len(faults)} molecules with labels that cannot be written in aromir's form; nothing is written. Each needs a "
                         f"decision: {AMEND}: " + "; ".join(faults))
    if measured is not None:
        (root / sr.LABELS_MEASURED).write_text("".join("\t".join(row) + "\n" for row in words), encoding="utf-8", newline="")


def write_dropped_out(root: Path, listed: dict[str, tuple[str, ...]], gone: dict[str, str], labels: dict[str, str]) -> None:
    """The drop-outs per set, as the read wants them."""
    with (root / sr.DROPPED_OUT).open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, delimiter="\t", lineterminator="\n")
        writer.writerow(["set", "id", "reason", "labels"])
        for name, ids in listed.items():
            writer.writerows([name, i, gone[i], labels[i]] for i in ids if i in gone)


def run(mode: str, aromir_src: Path, split_dir: Path, corpus: Path, out: Path, drop_outs: Path | None,  # noqa: PLR0913  the command line's six
        measured: Path | None = None) -> None:
    """Write the sets of one mode; the out folder appears when all of it is written."""
    if mode not in sr.MODES:
        raise SystemExit(f"mode {mode!r}: one of {sr.MODES}")
    check_measured(measured, mode)
    if out.exists():
        raise SystemExit(f"{out} exists: remove it by hand to build it again")
    for path in (aromir_src, split_dir, corpus, out.parent):
        if not path.is_dir():
            raise SystemExit(f"{path}: no such folder")
    if drop_outs is not None and not drop_outs.is_file():
        raise SystemExit(f"{drop_outs}: no such file")
    listed = sr.listed_sets(sr.FS.load(split_dir), mode)
    gone = reasons(drop_outs, listed)
    wanted = members(listed, corpus, gone)
    aromir = sr.load_aromir(aromir_src)
    labels = labels_of_the_dropped_out(aromir, corpus, gone)
    partial = Path(tempfile.mkdtemp(prefix=f"{out.name}.partial.", dir=out.parent))
    try:
        write_sets(aromir, wanted, corpus, partial, measured)
        write_dropped_out(partial, listed, gone, labels)
        os.replace(partial, out)
    finally:
        shutil.rmtree(partial, ignore_errors=True)
    print(f"{out}: {sum(len(rows) for rows in wanted.values())} molecules written, {len(gone)} dropped out", flush=True)


def main(argv: list[str] | None = None) -> int:
    """Read the command line (see the module's first lines) and write the sets."""
    args = list(sys.argv[1:] if argv is None else argv)
    measured = None
    if MEASURED_FLAG in args:
        place = args.index(MEASURED_FLAG)
        if place + 1 == len(args):
            raise SystemExit(f"{MEASURED_FLAG} needs a folder")
        measured = Path(args[place + 1])
        del args[place:place + 2]
    if len(args) not in (5, 6):
        raise SystemExit(__doc__)
    run(args[0], *(Path(a) for a in args[1:5]), Path(args[5]) if len(args) == 6 else None, measured)
    return 0


if __name__ == "__main__":
    sys.exit(main())
