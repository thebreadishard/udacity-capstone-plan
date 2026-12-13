"""Read-outs of the follow-up records in `out/` that the report's section 'What Followed' quotes.

`make_summary.py` writes the report's numbers from these calls. A reader returns None when its record is absent; the report requires
every record (`make_summary.required`).
"""
import json
from pathlib import Path
from typing import Any

import numpy as np

OUT = Path(__file__).resolve().parents[1] / "out"


def record(file_name: str) -> Any:
    """A record of `out/` by its file name, or None when it is absent."""
    path = OUT / file_name
    if not path.exists():
        return None
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def seed_mean(name: str, size: int, hold: str = "a", key: str = "coupling_ratio") -> float | None:
    """Seed mean of a rung-C record's read-out at one training size."""
    rec = record(f"{name}.json")
    if rec is None:
        return None
    return float(np.mean([s[hold][key] for s in rec["curve"][str(size)]["per_seed"]]))
