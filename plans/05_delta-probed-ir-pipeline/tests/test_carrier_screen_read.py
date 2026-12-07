"""The carrier screening's read on synthetic seed reads: the registered rule at its edges, the seeds and molecules it checks, and the
record a whole read writes."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "probes"))
import carrier_screen_read as R
import promotion_read as P
import v14_search as S


def _read(level: float, oop: float | None = None) -> dict:
    """Read-outs on the selection set: every family's diagonal rms at `level` cm⁻¹ (CH-oop at `oop` when given), coupling ratio 0.2."""
    diag = dict.fromkeys(P.FAMILIES, level)
    if oop is not None:
        diag["CH-oop"] = oop
    return {"diag_rms": diag, P.RATIO: 0.2}


def _arm(levels: list[float], oops: list[float] | None = None) -> P.Arm:
    return P.arm_from_seeds([{R.SELECTION: _read(x, None if oops is None else oops[k])} for k, x in enumerate(levels)], (R.SELECTION,))


def test_the_registered_line_is_two_standard_errors():
    assert R.SE_LINE == 2.0


def test_the_rule_at_its_boundary():
    assert R.registered_rule(0.2, 0.1, ())                                 # exactly two SE worse: not worse beyond two SE
    assert not R.registered_rule(0.2 + 1e-12, 0.1, ())
    assert R.registered_rule(-5.0, 0.1, ())                                # better is never refused
    assert not R.registered_rule(-5.0, 0.1, ("(sel) CH-oop",))            # a read-out worse beyond two SE refuses even then


def test_an_equal_carrier_is_not_worse():
    v = R.judged("carrier", _arm([2.0, 2.2]), "inputs", _arm([2.1, 2.0]))
    assert v.not_worse and not v.worse_beyond_two_se


def test_a_carrier_worse_in_the_composite_just_beyond_two_se_stays_out():
    """Composites (seed means of the five read-outs over their lines) 1.0 / 1.0 + spread for the inputs arm; the carrier's 3 SE worse."""
    old = _arm([2.0, 2.1])
    se_one_arm = P.composite(old).standard_error
    shift = 3.0 * se_one_arm * 2 ** 0.5 / (sum(1 / P.LINES[q] for q in P.FAMILIES) / len(P.QUANTITIES))
    v = R.judged("carrier", _arm([2.0 + shift, 2.1 + shift]), "inputs", old)
    assert R.SE_LINE * v.combined_se < v.difference < 1.6 * R.SE_LINE * v.combined_se
    assert not v.not_worse


def test_one_read_out_worse_beyond_two_se_keeps_the_carrier_out():
    """The composite within two SE, CH-oop alone worse beyond its own two SE."""
    v = R.judged("carrier", _arm([2.0, 2.4], oops=[3.0, 3.02]), "inputs", _arm([2.2, 2.6], oops=[2.0, 2.02]))
    assert v.difference <= R.SE_LINE * v.combined_se
    assert v.worse_beyond_two_se == ("(sel) CH-oop",) and not v.not_worse


def test_a_read_out_better_beyond_two_se_does_not_count_against_the_carrier():
    v = R.judged("carrier", _arm([2.0, 2.4], oops=[1.0, 1.02]), "inputs", _arm([2.0, 2.4], oops=[2.0, 2.02]))
    assert any(c.beyond_two_se and c.difference < 0 for c in v.comparisons)
    assert not v.worse_beyond_two_se and v.not_worse


def test_arms_without_any_spread_are_refused():
    with pytest.raises(SystemExit, match="no standard error"):
        R.judged("carrier", _arm([2.0, 2.0]), "inputs", _arm([2.0, 2.0]))


def _seed_read(level: float, oop: float | None = None) -> S.SeedRead:
    return S.SeedRead({}, {}, 290, 300, _read(level, oop))


def test_a_training_must_hold_its_seed_and_no_other(monkeypatch):
    pre0, pre1 = R.ARMS["inputs"][0][0], R.ARMS["inputs"][1][0]
    monkeypatch.setattr(S, "seed_reads", lambda pre, rule: {0: _seed_read(1.0)} if pre == pre0 else {1: _seed_read(1.1), 2: _seed_read(1.2)})
    with pytest.raises(SystemExit, match="seeds \\[1, 2\\]"):
        R.seed_reads(R.ARMS["inputs"])
    monkeypatch.setattr(S, "seed_reads", lambda pre, rule: {5: _seed_read(1.0)})
    with pytest.raises(SystemExit, match="no seed 0"):
        R.seed_reads(R.ARMS["inputs"])
    assert pre0 != pre1


def test_the_reference_gives_only_the_named_seeds(monkeypatch):
    monkeypatch.setattr(S, "seed_reads", lambda pre, rule: {0: _seed_read(1.0), 1: _seed_read(1.1), 2: _seed_read(9.0)})
    reads = R.seed_reads(R.REFERENCE)
    assert [r.scored["diag_rms"]["ring-ip"] for r in reads] == [1.0, 1.1]


def _records(pool_of: dict[str, list[str]]) -> dict[str, dict]:
    return {pre: {"pool_ids": ids, "holdout_sel": ["s1", "s2"]} for pre, ids in pool_of.items()}


def test_the_molecule_check_compares_the_training_ids(monkeypatch):
    records = _records({"a": ["m1", "m2"], "b": ["m2", "m1"], "c": ["m1", "m3"]})
    records["d"] = {"pool_ids": ["m1", "m2"], "holdout_sel": ["s1", "s3"]}
    records["e"] = {"holdout_sel": ["s1", "s2"]}
    monkeypatch.setattr(S, "trainer_record", records.__getitem__)
    assert R.same_molecules((("a", 0), ("b", 1)))
    assert not R.same_molecules((("a", 0), ("c", 1)))                      # same size and selection set, other molecules
    assert not R.same_molecules((("a", 0), ("d", 1)))
    with pytest.raises(SystemExit, match="records no pool_ids"):
        R.same_molecules((("a", 0), ("e", 1)))


def _whole_read(monkeypatch, reference_ids: list[str]) -> dict:
    screening = [pre for name in R.ARMS for pre, _ in R.ARMS[name]]
    pools = {pre: ["m1", "m2"] for pre in screening} | {R.REFERENCE[0][0]: reference_ids}
    monkeypatch.setattr(S, "trainer_record", _records(pools).__getitem__)
    levels = {R.ARMS["inputs"][0][0]: {0: 2.0}, R.ARMS["inputs"][1][0]: {1: 2.2},
              R.ARMS["carrier"][0][0]: {0: 2.1}, R.ARMS["carrier"][1][0]: {1: 2.1},
              R.REFERENCE[0][0]: {0: 2.4, 1: 2.6, 2: 2.5}}
    monkeypatch.setattr(S, "seed_reads", lambda pre, rule: {s: _seed_read(x) for s, x in levels[pre].items()})
    return levels


def test_a_whole_read_decides_and_records_its_evidence(monkeypatch, tmp_path):
    _whole_read(monkeypatch, ["m1", "m2"])
    path = tmp_path / "read.json"
    R.main(path)
    rec = json.loads(path.read_text(encoding="utf-8"))
    assert rec["decision"]["not_worse"] is True
    assert len(rec["decision"]["comparisons"]) == len(P.QUANTITIES)
    assert rec["reference"]["old"] == "s3proj29_c07" and len(rec["reference"]["composites_old"]) == 2
    assert [t["seed"] for t in rec["trainings"]] == [0, 1, 0, 1, 0, 1]
    assert rec["reference_note"] is None


def test_a_reference_on_other_molecules_is_not_read(monkeypatch, tmp_path):
    _whole_read(monkeypatch, ["m1", "m9"])
    rec = R.main(tmp_path / "read.json")
    assert rec["reference"] is None and "other molecules" in rec["reference_note"]


def test_a_whole_read_refuses_arms_on_different_molecules(monkeypatch, tmp_path):
    monkeypatch.setattr(R, "same_molecules", lambda trainings: False)
    with pytest.raises(SystemExit, match="same molecules"):
        R.main(tmp_path / "read.json")
