"""Shared tools of the regression pins (TASKS 72, 16 Oct 2026): the frozen corpus and its record, the environment bit-identity depends on,
the comparison of JSON trees and the checkout masked out of recorded paths. The pins themselves are `test_rungC_train_regression.py`,
`test_rungC_cc_transfer_regression.py` and the other `test_*_regression.py` files that import from here."""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import sys
from pathlib import Path

import pytest

PLAN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLAN / "tools"))
from free_memory import free_commit_gb  # noqa: E402

HEAVY_PIN_GB = 6.0   # a pin that loads the corpus (and torch) peaks near 2 GB; 4 GB stay for the running jobs to grow into


def require_free_memory(gb: float = HEAVY_PIN_GB) -> None:
    """Skip, with the numbers, a pin that loads the corpus when less than `gb` can be committed: the suite also runs beside the laptop's jobs,
    and on 20 Oct 2026 (19:47) two such pins took the memory a running read and a WSL job needed — both failed."""
    free = free_commit_gb()
    if free is not None and free < gb:
        pytest.skip(f"not run beside the laptop's jobs: {free:.1f} GB can be committed, this pin needs about {gb:g} GB with room for them")
DATA = PLAN / "tests" / "data"
PIN_CORPUS = DATA / "rungC_pin_corpus"
SYMMETRIZED = "molecules_symmetrized"                                  # the copy a --symmetrize recipe reads (TASKS 438)
SYMMETRIZED_RECORD = PIN_CORPUS / "pin_corpus_symmetrized.json"       # written by tests/data/make_rungC_pin_symmetrized.py
M05 = PLAN / "modules" / "05_support_predictor" / "m05"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pin_record() -> dict:
    return json.loads((PIN_CORPUS / "pin_corpus.json").read_text(encoding="utf-8"))


def symmetrized_record() -> dict:
    """The record of the symmetrized copy, as tests/data/make_rungC_pin_symmetrized.py wrote it."""
    return json.loads(SYMMETRIZED_RECORD.read_text(encoding="utf-8"))


def corpus_changes(root: Path, record: dict, folder: str = "molecules") -> list[str]:
    """What differs between a frozen corpus folder on disk and its record: changed, missing or extra files, extra molecule folders."""
    listed = record["sha256"]
    on_disk = {f"{p.parent.name}/{p.name}": p for p in (root / folder).glob("*/*") if p.is_file()}
    changes = [f"{k}: {'missing' if k not in on_disk else 'changed'}" for k, h in listed.items() if k not in on_disk or sha256(on_disk[k]) != h]
    changes += [f"{k}: not in the record" for k in sorted(on_disk.keys() - listed.keys())]
    folders = {p.name for p in (root / folder).iterdir() if p.is_dir()}
    changes += [f"{d}/: not in the record" for d in sorted(folders - {m["id"] for m in record["molecules"]})]
    return changes


def environment() -> dict:
    """What bit-identity depends on beyond the code: CI's Linux torch gave other checkpoint bytes than this laptop's (16 Oct 2026)."""
    import platform

    import geometric
    import numpy
    import torch

    return {"system": platform.system(), "python": platform.python_version(), "torch": torch.__version__, "numpy": numpy.__version__,
            "geometric": geometric.__version__}


def environment_mismatch(pinned: dict, here: dict) -> str | None:
    """None where the pin was written; elsewhere the reason bit-identity cannot be expected, naming what differs."""
    differs = {k: (pinned.get(k), here.get(k)) for k in pinned.keys() | here.keys() if pinned.get(k) != here.get(k)}
    return f"bit-identity holds in the pinning environment only; differs: {dict(sorted(differs.items()))}" if differs else None


def require_pinning_environment(golden: dict) -> None:
    """Skip in CI, fail elsewhere, when this is not the environment the golden was written in — an upgrade cannot switch a pin off."""
    if message := environment_mismatch(golden["environment"], environment()):
        if os.environ.get("CI"):
            pytest.skip(message)
        pytest.fail(message + " — re-pin here with the code as it was before the change under test")


def symmetrized_copy_changes() -> list[str]:
    """What differs between the symmetrized copy and its record, and whether the copy was made from the frozen corpus as recorded now."""
    record = symmetrized_record()
    stale = [] if record["made_from_record_sha256"] == sha256(PIN_CORPUS / "pin_corpus.json") else ["made from another corpus record"]
    return stale + corpus_changes(PIN_CORPUS, record, SYMMETRIZED)


def require_frozen_corpus() -> None:
    assert corpus_changes(PIN_CORPUS, pin_record()) == [], "the frozen corpus changed: rebuild it and re-pin with the code before the change"


def require_frozen_symmetrized_copy() -> None:
    """For a pin that reads the symmetrized copy: the copy as recorded, made from the frozen corpus as it is recorded now."""
    if not SYMMETRIZED_RECORD.exists():
        pytest.fail(f"no record {SYMMETRIZED_RECORD}: build the copy with tests/data/make_rungC_pin_symmetrized.py")
    assert (changes := symmetrized_copy_changes()) == [], f"the symmetrized copy changed ({changes[:3]}): build it again and re-pin"


def single_thread_env() -> dict:
    """Two runs with two torch threads differed by up to 1.4e-6 relative; the BLAS counts must be set before numpy is imported."""
    return os.environ | {v: "1" for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS")} | {"PYTHONUTF8": "1"}


def stable(record, volatile: frozenset[str]):
    """The record without the given fields (wall clock, provenance, temporary paths), at any depth."""
    if isinstance(record, dict):
        return {k: stable(v, volatile) for k, v in record.items() if k not in volatile}
    if isinstance(record, list):
        return [stable(v, volatile) for v in record]
    return record


# A separator is a run of slashes or backslashes: a recorded path appears with one, two or four backslashes per separator, as it sits in
# one or two levels of JSON strings. The drive letter stands alone and the span holds no space, quote or second colon, so an earlier
# 'http:/' or 'line:\n' on the same line cannot stretch the match over real text up to a later plan path.
PLAN_IN_A_PATH = re.compile(r"(?<![A-Za-z0-9])[A-Za-z]:[\\/]+[^\s\"':]*?05_delta-probed-ir-pipeline[\\/]+")


def without_checkout(text: str) -> str:
    """Return the text with every absolute path into a checkout of this plan starting at `<plan>/` instead.

    A pin that records absolute paths passes only in the checkout it was written in, while CLAUDE.md asks for a refactor to be done in a
    worktree (TASKS 222, 277). Both sides of a comparison pass through here.
    """
    return PLAN_IN_A_PATH.sub("<plan>/", text)


def first_difference(a, b, path: str = "$", rel_tol: float = 0.0) -> str | None:
    """The path of the first entry where two JSON trees differ (NaN equals NaN, as in the serialised record).

    `rel_tol` 0 compares to the bit: right for a pin that holds only in the environment it was written in. A pin that must hold on
    every machine gives the relative tolerance within which two floats count as equal (also their absolute tolerance near zero):
    linear algebra differs in the last digits between CPUs and BLAS builds."""
    if isinstance(a, dict) and isinstance(b, dict):
        if a.keys() != b.keys():
            return f"{path}: keys {sorted(a.keys() ^ b.keys())}"
        return next((d for k in a if (d := first_difference(a[k], b[k], f"{path}.{k}", rel_tol))), None)
    if isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            return f"{path}: length {len(a)} vs {len(b)}"
        return next((d for i, (x, y) in enumerate(zip(a, b, strict=True)) if (d := first_difference(x, y, f"{path}[{i}]", rel_tol))),
                    None)
    within = bool(rel_tol) and isinstance(a, float) and isinstance(b, float) and math.isclose(a, b, rel_tol=rel_tol, abs_tol=rel_tol)
    return None if within or json.dumps(a) == json.dumps(b) else f"{path}: {a!r} vs {b!r}"


def digest(array) -> str:
    """sha256 of an array's bytes (a torch tensor or anything numpy can hold)."""
    import numpy as np

    if hasattr(array, "detach"):
        array = array.detach().cpu().contiguous().numpy()
    return hashlib.sha256(np.ascontiguousarray(array).tobytes()).hexdigest()


def event_scalars(run_dir: Path) -> dict[str, list[tuple[int, float]]]:
    """Every scalar series of a TensorBoard run folder as (step, value) pairs, read back with TensorBoard's own reader."""
    from tensorboard.backend.event_processing.event_accumulator import EventAccumulator

    events = EventAccumulator(str(run_dir), size_guidance={"scalars": 0})        # 0 = keep every point
    events.Reload()
    return {tag: [(e.step, e.value) for e in events.Scalars(tag)] for tag in events.Tags()["scalars"]}


# A frequency list a readiness check passes: six near-zero entries (translations and rotations), then four vibrations.
SOUND_FREQ = [0.01, -0.02, 0.03, 0.0, -0.01, 0.02, 150.0, 410.0, 900.0, 3100.0]
