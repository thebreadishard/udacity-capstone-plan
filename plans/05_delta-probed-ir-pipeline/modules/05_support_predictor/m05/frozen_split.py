"""A split frozen in id files: which molecules a run trains on, which it stops on, and which it must never see.

A split folder holds exactly one `split_training_*.txt`, one `split_validation_*.txt` and at least one `split_test_*.txt`, one
id per line ('#' lines and blank lines are comments). The folder is the split: the trainer takes its training and validation
molecules from it and reads no test molecule. An id in two files is refused, so a test molecule cannot be trained on. Whether
two ids are one molecule is the business of the rule that wrote the files, which has the SMILES; this module has only ids.

A reader written for the e6 split's hold-outs refuses a network of a frozen split (`refuse_checkpoint`).
"""

from __future__ import annotations

import hashlib
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

TRAINING, VALIDATION, TEST = "split_training_*.txt", "split_validation_*.txt", "split_test_*.txt"


@dataclass(frozen=True)
class FrozenSplit:
    """The ids of one split folder, in file order, and the sha256 of every file's ids (`ids_sha256`)."""

    folder: str
    training: tuple[str, ...]
    validation: tuple[str, ...]
    tests: dict[str, tuple[str, ...]]
    sha256: dict[str, str]


def read_ids(path: Path) -> tuple[str, ...]:
    """The ids of one file, in order. Refused: an empty file, an id listed twice, and a line that is more than an id (a
    comment behind it, two ids): it would not be found in the corpus and would drop out without a word. A byte-order mark
    is not part of the first id."""
    lines = (line.strip() for line in path.read_text(encoding="utf-8-sig").splitlines())
    ids = tuple(line for line in lines if line and not line.startswith("#"))
    if not ids:
        raise ValueError(f"{path}: no ids")
    more = [i for i in ids if len(i.split()) != 1 or "#" in i]
    if more:
        raise ValueError(f"{path}: lines that are more than one id: {more[:5]}")
    repeated = sorted({i for i in ids if ids.count(i) > 1})
    if repeated:
        raise ValueError(f"{path}: ids listed twice: {repeated[:5]}")
    return ids


def ids_sha256(ids: tuple[str, ...]) -> str:
    """The sha256 of the ids, one per line with a line feed: the checksum of an id file without comments as it was
    written, whatever line endings a checkout gave it."""
    return hashlib.sha256("".join(f"{mol_id}\n" for mol_id in ids).encode()).hexdigest()


def _one(folder: Path, pattern: str) -> Path:
    found = sorted(folder.glob(pattern))
    if len(found) != 1:
        raise ValueError(f"{folder}: {len(found)} files match {pattern}, expected one")
    return found[0]


def load(folder: str | Path) -> FrozenSplit:
    """Read a split folder. Refused: a missing folder, a missing or second training or validation file, no test file, an id in
    two files."""
    folder = Path(folder)
    if not folder.is_dir():
        raise ValueError(f"{folder}: no such split folder")
    test_files = sorted(folder.glob(TEST))
    if not test_files:
        raise ValueError(f"{folder}: no file matches {TEST}; a split without a test set is not one")
    files = {"training": _one(folder, TRAINING), "validation": _one(folder, VALIDATION)} | {p.stem: p for p in test_files}
    ids = {name: read_ids(path) for name, path in files.items()}
    seen: dict[str, str] = {}
    for name, members in ids.items():
        for mol_id in members:
            if mol_id in seen:
                raise ValueError(f"{folder}: {mol_id} is in {seen[mol_id]} and in {name}")
            seen[mol_id] = name
    return FrozenSplit(folder=str(folder), training=ids["training"], validation=ids["validation"],
                       tests={name: members for name, members in ids.items() if name not in ("training", "validation")},
                       sha256={path.name: ids_sha256(ids[name]) for name, path in files.items()})


class FrozenSplitNetworkError(ValueError):
    """A network of a frozen split was handed to a reader of the e6 split's hold-outs."""


def refuse_checkpoint(ck: Mapping, source: str, reading: str) -> None:
    """Raise when the checkpoint's own saved arguments say it was trained under a frozen split: `reading` (what was about to be
    read, as a noun phrase) takes its molecules from the e6 split's hold-outs or from ids named by hand, and a frozen split's
    test molecules are read once, by its registered read. A checkpoint without training arguments, or from before the frozen
    split existed, was not trained under one; what is no checkpoint at all is a fault of the caller."""
    if not isinstance(ck, Mapping):
        raise TypeError(f"{source}: a checkpoint is a mapping, not {type(ck).__name__}")
    args = ck.get("args")
    if isinstance(args, Mapping) and args.get("split") == "frozen":
        raise FrozenSplitNetworkError(
            f"{source} was trained under the frozen split {args.get('split_dir')}: {reading} is refused, because this reader takes "
            "its molecules from the e6 split's hold-outs or from ids named by hand, and that split's test molecules are read once, "
            "by its registered read")
