"""probes/anharmonic_pooled_bar.py (TASKS 211, amendment 2): the pooled rms is the rms over every mode, the parts are each group's
and benzonitrile's, and the record is written by a temp file moved over its name."""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import pytest

PLAN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLAN / "probes"))
import anharmonic_pooled_bar as P  # noqa: E402


def test_the_pooled_rms_is_the_rms_over_every_mode():
    errors = [[1.0, -3.0], [2.0, 2.0, -2.0], [5.0]]
    parts = [P.Part(str(i), 1, len(e), math.sqrt(sum(x * x for x in e) / len(e))) for i, e in enumerate(errors)]
    every = [x for e in errors for x in e]
    assert P.pooled_rms(parts) == pytest.approx(math.sqrt(sum(x * x for x in every) / len(every)), abs=1e-12)


def test_no_modes_is_refused():
    with pytest.raises(ValueError, match="no modes"):
        P.pooled_rms([P.Part("empty", 0, 0, 0.0)])


def _family(n: int, rms: float) -> dict:
    return {"n": n, "rms_cm": rms}


PRIOR = {"bars_cm": dict.fromkeys(P.FAMILIES, 1.0),
         "molecules": {"a": {"families": {"CH-stretch": _family(3, 2.0), "other": _family(0, 0.0)}},
                       "b": {"families": {"CH-stretch": _family(2, 4.0)}}},
         "groups": {"substituted": {"molecules": 2, **{fa: {"modes": 5, "pooled_rms_cm": 3.0} for fa in P.FAMILIES}},
                    "unsubstituted": {"molecules": 4, **{fa: {"modes": 20, "pooled_rms_cm": 2.0} for fa in P.FAMILIES}}}}
READ = {"families": {fa: _family(1, 10.0) for fa in P.FAMILIES}}


def test_the_parts_are_each_group_and_benzonitrile():
    parts = P.parts_of(PRIOR, READ, "CH-stretch")
    assert [(p.molecules, p.modes, p.rms_cm) for p in parts] == [(2, 5, 3.0), (4, 20, 2.0), (1, 1, 10.0)]
    assert P.parts_of(PRIOR, READ, "other")[0].molecules == 0      # a substituted molecule without the family's modes is not counted


def test_the_record_holds_every_family(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    source = tmp_path / "plan"
    for rel, data in ((P.PRIOR, PRIOR), (P.READ, READ)):
        (source / rel).parent.mkdir(parents=True, exist_ok=True)
        (source / rel).write_text(json.dumps(data), encoding="utf-8")
    monkeypatch.setattr(P, "PLAN", source)
    monkeypatch.setattr(P.subprocess, "run", lambda *a, **k: type("Done", (), {"stdout": "c0ffee\n"})())
    record = P.write(tmp_path / "out")
    ch = record["families"]["CH-stretch"]
    assert ch["pooled_cm"] == pytest.approx(math.sqrt((5 * 9.0 + 20 * 4.0 + 100.0) / 26), abs=1e-12)
    assert (ch["molecules"], ch["modes"], ch["printed_until_now_cm"]) == (7, 26, 1.0) and set(record["families"]) == set(P.FAMILIES)
    assert json.loads((tmp_path / "out" / "pooled_bar.json").read_text(encoding="utf-8")) == record
    assert "| CH-stretch |" in (tmp_path / "out" / "RESULT.md").read_text(encoding="utf-8")
    assert not list((tmp_path / "out").glob("*.tmp"))
