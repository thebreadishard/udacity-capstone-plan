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


# the seed's noise per family: the same sign on every one, or opposite signs that cancel in the composite (its SE then small)
SIGNS = {"same": dict.fromkeys(BASE, 1.0), "cancelling": dict(zip(BASE, (1.0, -1.0, 1.0, -1.0), strict=True))}


def record(seed: int, shift: dict[str, float], kind: str | None = None, noise: str = "same",
           molecules: tuple[str, ...] = ("m1", "m2")) -> dict:
    """One seed's evaluator record: every family's rms and the ratio on both hold-outs, the seed's noise and a shift per read-out;
    the molecules beside the family rms, where `rungC_eval_saved.py` writes them."""
    def holdout() -> dict:
        rms = {f: v + SIGNS[noise][f] * NOISE[seed] + shift.get(f, 0.0) for f, v in BASE.items()}
        return {"diag_rms": rms, "per_molecule": dict.fromkeys(molecules, 1.0), P.RATIO: 0.5 + NOISE[seed] / 100 + shift.get(P.RATIO, 0.0)}
    rec = {"holdout_b_file": f"corpus/{P.FROZEN_B}", "a8": holdout(), "b": holdout()}
    if kind is not None:
        rec["network_kind"] = kind
    return rec


def write(root: Path, new_shift: dict[str, float], *, skip: str | None = None, kind: str | None = None, noise: str = "same",
          new_molecules: tuple[str, ...] = ("m1", "m2")) -> None:
    for pattern, shift in ((R.NEW, new_shift), (R.OLD, {})):
        new = pattern == R.NEW
        for s in R.SEEDS:
            path = root / pattern.format(s)
            if path.name == skip:
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            rec = record(s, shift, kind if new else None, noise, new_molecules if new else ("m1", "m2"))
            path.write_text(json.dumps(rec), encoding="utf-8")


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


def test_the_composite_alone_beyond_two_se_is_worse(tmp_path: Path) -> None:
    """Every family 0.05 cm⁻¹ worse, inside each read-out's two SE, while the noise cancels in the composite: worse by the composite."""
    write(tmp_path, dict.fromkeys(BASE, 0.05), noise="cancelling")
    decision = R.main(tmp_path, tmp_path / "read.json")["decision"]
    assert not decision["worse_beyond_two_se"]
    assert decision["not_worse"] is False


def test_the_line_itself_counts_as_not_worse() -> None:
    assert R.CS.registered_rule(0.2, 0.1, ())
    assert not R.CS.registered_rule(0.2 + 1e-9, 0.1, ())


def test_records_on_different_molecules_are_refused(tmp_path: Path) -> None:
    write(tmp_path, {}, new_molecules=("m1", "m3"))
    with pytest.raises(SystemExit, match="different sets of molecules"):
        R.main(tmp_path, tmp_path / "read.json")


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


def test_the_molecule_guard_reads_the_evaluators_shape(tmp_path: Path) -> None:
    """A hold-out block as the evaluator writes it (v1.6's eval of 10 Dec): diag_rms holds the four families only."""
    block = {"diag_rms": dict(BASE), "per_molecule": {"m1": 1.0, "m2": 2.0}, "dropped": []}
    paths = []
    for i, molecules in enumerate((("m1", "m2"), ("m1", "m2"), ("m1", "m3"))):
        rec = {h: {**block, "per_molecule": dict.fromkeys(molecules, 1.0)} for h in R.HOLDOUTS}
        paths.append(tmp_path / f"r{i}.json")
        paths[-1].write_text(json.dumps(rec), encoding="utf-8")
    R.same_molecules(paths[:2])
    with pytest.raises(SystemExit, match="different sets of molecules"):
        R.same_molecules(paths)
