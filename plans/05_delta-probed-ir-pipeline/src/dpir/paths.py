"""The plan's folders the pipeline's code reads, and the one place that puts module 05's and probes/' code on the import path.

Module 05's training and inference code (`modules/05_support_predictor/m05`), its corpus tools (`.../corpus`) and the plan's
`probes/` are folders of scripts, not packages: importing this module puts them at the front of `sys.path` (probes/ first, then the
corpus tools, then m05), so that every dpir module that runs them imports them by their bare names.
"""
from __future__ import annotations

import sys
from pathlib import Path

PLAN = Path(__file__).resolve().parents[2]
M05 = PLAN / "modules" / "05_support_predictor"
CORPUS_ROOT = M05 / "corpus"
CORPUS = CORPUS_ROOT / "molecules"
CODE_FOLDERS = (M05 / "m05", CORPUS_ROOT, PLAN / "probes")
"""Inserted at the front one after the other, so the last ends first: a name in probes/ wins over one in the corpus tools or m05."""


def _put_code_on_path() -> None:
    for folder in CODE_FOLDERS:
        sys.path.insert(0, str(folder))


_put_code_on_path()


def plan_file(relative: str | Path) -> Path:
    """The file of a plan-relative path, as the registries record them; an absolute path is refused, since it would name a file
    outside the plan whatever machine reads the record."""
    rel = Path(relative)
    if rel.is_absolute():
        raise ValueError(f"{rel} is absolute; plan_file takes a path relative to the plan folder")
    return PLAN / rel


def relative_to_plan(path: Path) -> str:
    """A path as a record quotes it: plan-relative when it lies under the plan, else the path itself (a pipeline run's own working
    directory belongs in the record as it stands)."""
    if path.is_relative_to(PLAN):
        return path.relative_to(PLAN).as_posix()
    return path.as_posix()
