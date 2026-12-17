"""Count what the session hook did, per call, from its log.

The log (`probes/watch_state/hooks.log`, written by `tools/hooks/guard.py`) has one JSON line per rule that fired. One
call can fire several rules, so the lines are grouped into calls by time, tool and excerpt. Only lines the hook acted on
are counted: it ran in log-only mode for some rules at first.

    python probes/hook_log_counts.py [--until 2026-12-16T07:17:54] [LOG]

Module 07's report quotes the counts up to the stamp above: 492 calls refused, 22 more put to the user as a question.
The log is not tracked by git, so those counts can be recomputed only where the log is.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

DEFAULT_LOG = Path(__file__).resolve().parent / "watch_state" / "hooks.log"
Call = tuple[str, str, str]


def acted_calls(log: Path, until: str | None) -> dict[Call, list[dict]]:
    """Return the log's acted lines grouped per call, up to and including the time stamp `until`."""
    if until is not None:
        try:
            datetime.fromisoformat(until)
        except ValueError as error:
            raise SystemExit(f"--until {until!r} is not a time stamp like 2026-12-16T07:17:54") from error
        if len(until) != len("2026-12-16T07:17:54"):
            raise SystemExit(f"--until {until!r} must be written to the second and without a time zone, like the log's stamps")
    calls: dict[Call, list[dict]] = defaultdict(list)
    with log.open(encoding="utf-8") as lines:
        for number, line in enumerate(lines, start=1):
            try:
                record = json.loads(line)
                key = (record["time"], record["tool"], record["excerpt"])
                counted = record["acted"] and (until is None or record["time"] <= until)
                rule = record["rule"]
            except (json.JSONDecodeError, KeyError, TypeError) as error:
                raise SystemExit(f"{log}:{number}: not a hook record ({error!r})") from error
            if not counted:
                continue
            if any(row["rule"] == rule for row in calls[key]):
                raise SystemExit(f"{log}:{number}: rule {rule} fired twice for one time, tool and excerpt; two calls would count as one")
            calls[key].append(record)
    if not calls:
        raise SystemExit(f"no acted line in {log}" + (f" up to {until}" if until else ""))
    return calls


def summarise(calls: dict[Call, list[dict]]) -> dict:
    """Count the refused calls by rule, and the calls put as a question that were not also refused."""
    refused = [rows for rows in calls.values() if any(row["decision"] == "deny" for row in rows)]
    asked = [rows for rows in calls.values() if any(row["decision"] == "ask" for row in rows) and rows not in refused]
    return {
        "first": min(time for time, _, _ in calls),
        "last": max(time for time, _, _ in calls),
        "refused_calls": len(refused),
        "refusals_by_rule": Counter(row["rule"] for rows in refused for row in rows if row["decision"] == "deny"),
        "calls_refused_by_two_rules": sum(sum(row["decision"] == "deny" for row in rows) > 1 for rows in refused),
        "asked_calls": len(asked),
        "questions_by_rule": Counter(row["rule"] for rows in asked for row in rows if row["decision"] == "ask"),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("log", nargs="?", type=Path, default=DEFAULT_LOG)
    parser.add_argument("--until", help="count lines up to and including this time stamp (as written in the log)")
    args = parser.parse_args()
    summary = summarise(acted_calls(args.log, args.until))
    print(f"acted lines from {summary['first']} to {summary['last']}")
    print(f"calls refused: {summary['refused_calls']} ({summary['calls_refused_by_two_rules']} by more than one rule)")
    for rule, count in summary["refusals_by_rule"].most_common():
        print(f"  {count:4d}  {rule}")
    print(f"calls put as a question and not refused: {summary['asked_calls']}")
    for rule, count in summary["questions_by_rule"].most_common():
        print(f"  {count:4d}  {rule}")
    print(f"together: {summary['refused_calls'] + summary['asked_calls']}")


if __name__ == "__main__":
    main()
