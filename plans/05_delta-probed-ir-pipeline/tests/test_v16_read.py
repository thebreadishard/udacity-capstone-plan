"""The registered read of v1.6 (`probes/v16_read.py`) on synthetic evaluator records, before the registration is committed: equal arms,
a shift inside two standard errors, a shift beyond them on the composite and on one read-out only, a missing seed, a release record."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

PLAN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLAN / "probes"))
import promotion_read as P  # noqa: E402  the path line above must run first
import v16_read as R  # noqa: E402  the path line above must run first

BASE = {"ring-ip": 2.0, "CH-stretch": 4.0, "CH-oop": 3.0, "other": 3.5}
NOISE = (-0.1, 0.0, 0.1)               # per seed, the same on every read-out: one standard error is 0.1 / sqrt(3) over a line of 3


def record(seed: int, shift: dict[str, float], kind: str | None = None) -> dict:
    """One seed's evaluator record: every family's rms and the ratio on both hold-outs, the seed's noise and a shift per read-out."""
    def holdout() -> dict:
        rms = {f: v + NOISE[seed] + shift.get(f, 0.0) for f, v in BASE.items()}
        return {"diag_rms": rms, P.RATIO: 0.5 + NOISE[seed] / 10 + shift.get(P.RATIO, 0.0)}
    rec = {"holdout_b_file": f"corpus/{P.FROZEN_B}", "a8": holdout(), "b": holdout()}
    if kind is not None:
        rec["network_kind"] = kind
    return rec


def write(root: Path, new_shift: dict[str, float], *, skip: str | None = None, kind: str | None = None) -> None:
    for pattern, shift in ((R.NEW, new_shift), (R.OLD, {})):
        for s in R.SEEDS:
            path = root / pattern.format(s)
            if path.name == skip:
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(record(s, shift, kind if pattern == R.NEW else None)), encoding="utf-8")


@pytest.mark.parametrize(("shift", "not_worse"), [
    ({}, True),                                                    # the same networks' error
    (dict.fromkeys(BASE, 0.05), True),                             # every family 0.05 cm⁻¹ worse: inside two SE
    (dict.fromkeys(BASE, -0.5), True),                             # better is not worse
    (dict.fromkeys(BASE, 0.5), False),                             # every family 0.5 worse: the composite beyond two SE
    ({"other": 0.3}, False),                                       # one read-out worse beyond two SE, the composite within
])
def test_the_rule_on_synthetic_records(tmp_path: Path, shift: dict[str, float], not_worse: bool) -> None:
    write(tmp_path, shift)
    out = R.main(tmp_path, tmp_path / "read.json")
    assert out["decision"]["not_worse"] is not_worse
    assert json.loads((tmp_path / "read.json").read_text(encoding="utf-8"))["decision"]["not_worse"] is not_worse


def test_one_read_out_alone_names_itself(tmp_path: Path) -> None:
    write(tmp_path, {"other": 0.3})
    worse = R.main(tmp_path, tmp_path / "read.json")["decision"]["worse_beyond_two_se"]
    assert worse and all("other" in w for w in worse)


def test_a_missing_seed_is_refused(tmp_path: Path) -> None:
    write(tmp_path, {}, skip="eval_v16_seed2.json")
    with pytest.raises(SystemExit, match=r"eval_v16_seed2.json"):
        R.main(tmp_path, tmp_path / "read.json")


def test_a_release_network_s_record_is_refused(tmp_path: Path) -> None:
    write(tmp_path, {}, kind="release")
    with pytest.raises(ValueError, match="release"):
        R.main(tmp_path, tmp_path / "read.json")
