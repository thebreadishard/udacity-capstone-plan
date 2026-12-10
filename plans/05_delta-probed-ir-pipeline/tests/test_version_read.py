"""The registered retrain read (`probes/version_read.py`) for every read it registers, on synthetic evaluator records before a chain
that runs it is launched: the rule's two outcomes, and the record written where the read names it."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

from test_v16_read import BASE, record

PLAN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLAN / "probes"))
import version_read as V  # noqa: E402  the path line above must run first


def write(root: Path, spec: V.VersionRead, new_shift: dict[str, float]) -> None:
    for pattern, shift in ((spec.new_records, new_shift), (spec.old_records, {})):
        for s in V.SEEDS:
            path = root / pattern.format(s)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(record(s, shift)), encoding="utf-8")


@pytest.mark.parametrize("name", sorted(V.READS))
@pytest.mark.parametrize(("shift", "not_worse"), [({}, True), (dict.fromkeys(BASE, 0.5), False)])
def test_every_registered_read_judges_and_writes_its_record(tmp_path: Path, name: str, shift: dict, not_worse: bool) -> None:
    spec = V.READS[name]
    write(tmp_path, spec, shift)
    out = V.read(spec, tmp_path)
    assert out["decision"]["not_worse"] is not_worse
    assert spec.new in out["rule"] and spec.old in out["rule"]
    written = json.loads((tmp_path / spec.record).read_text(encoding="utf-8"))
    assert written["rule"] == out["rule"] and written["decision"]["not_worse"] is not_worse


def test_the_command_line_refuses_an_unregistered_read() -> None:
    with pytest.raises(SystemExit):
        V.main(["v99"])
