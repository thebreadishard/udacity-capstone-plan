"""The registered read of a retrain against the version it would replace: NOT WORSE or WORSE on the hold-outs (the rule registered for
v1.6 on 8 Dec 2026, TASKS 349; kept for every later retrain whose purpose is not a lower error).

Decides: the new version's hold-out error is NOT WORSE when its composite (decision 57's: the five read-outs over their lines, on the
clean hold-out (a) and the frozen hold-out (b)) lies at most two combined standard errors above the old version's and no read-out is
worse beyond two standard errors. Both versions' measurement networks are read in the same chain by the same evaluator, so the two arms
differ only in the networks. Decision 57's promotion (better beyond the Student-t line) is printed beside it, for information.

    python probes/version_read.py <read>       e.g. v17; prints the verdict and writes the read's record (module 05)
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import carrier_screen_read as CS
import promotion_read as P

M05 = Path(__file__).resolve().parents[1] / "modules" / "05_support_predictor"
SEEDS = (0, 1, 2)
HOLDOUTS = ("a8", "b")                 # the clean hold-out (a) without its two trained twins, and the frozen hold-out (b)


@dataclass(frozen=True)
class VersionRead:
    """One registered read: the two versions' names, their evaluator records (a pattern over the seed, under module 05), the record
    the read writes and the task it answers."""

    new: str
    old: str
    new_records: str
    old_records: str
    record: str
    task: str


READS = {
    "v16": VersionRead("v1.6", "v1.5", "out/v16/eval_v16_seed{}.json", "out/v16/eval_v15_seed{}.json", "out/v16/v16_read.json", "TASKS 349"),
    "v17": VersionRead("v1.7", "v1.6", "out/v17/eval_v17_seed{}.json", "out/v17/eval_v16_seed{}.json", "out/v17/v17_read.json", "TASKS 382"),
    "v18": VersionRead("v1.8", "v1.7", "out/v18/eval_v18_seed{}.json", "out/v17/eval_v17_seed{}.json", "out/v18/v18_read.json", "TASKS 388"),
}


def evals(pattern: str, root: Path) -> list[Path]:
    """The evaluator's record of every seed, refused when one is missing."""
    paths = [root / pattern.format(s) for s in SEEDS]
    missing = [p.name for p in paths if not p.is_file()]
    if missing:
        raise SystemExit(f"no evaluator record {', '.join(missing)}: the read needs all {len(SEEDS)} seeds of both versions")
    return paths


def same_molecules(paths: list[Path]) -> None:
    """Refuse records that read a hold-out on different molecules: the arms would compare different sets."""
    sets = set()
    for p in paths:
        rec = json.loads(p.read_text(encoding="utf-8"))
        sets.add(tuple(tuple(sorted(rec[h]["per_molecule"])) for h in HOLDOUTS))
    if len(sets) != 1:
        raise SystemExit(f"the {len(paths)} records read {', '.join(HOLDOUTS)} on {len(sets)} different sets of molecules")


def read(spec: VersionRead, root: Path = M05, record_path: Path | None = None) -> dict:
    """Judge `spec.new` against `spec.old`, print the verdict and write the record."""
    paths = {p: evals(p, root) for p in (spec.new_records, spec.old_records)}
    same_molecules(paths[spec.new_records] + paths[spec.old_records])
    new, old = (P.load_eval_arm(paths[p], holdouts=HOLDOUTS) for p in (spec.new_records, spec.old_records))
    verdict = CS.judged(spec.new, new, spec.old, old)
    promotion = P.amended_promotion(new, old)
    print(CS.line(verdict))
    print("for information, decision 57's promotion: " + "; ".join(P.amended_lines(promotion)))
    print(f"decision: {spec.new}'s hold-out error is {'NOT WORSE' if verdict.not_worse else 'WORSE'} than {spec.old}'s ({spec.task})")
    record = {"rule": f"{spec.new} not worse than {spec.old}: composite difference <= {CS.SE_LINE:g} combined SE and no read-out worse "
                      f"beyond two SE, on hold-outs {', '.join(HOLDOUTS)}",
              "decision": asdict(verdict), "promotion_for_information": asdict(promotion),
              "table": P.comparison_table(new, old, list(verdict.comparisons), spec.new, spec.old)}
    P.write_atomic(record_path or root / spec.record, json.dumps(record, indent=1, ensure_ascii=False) + "\n")
    return record


def main(argv: list[str] | None = None) -> int:
    """Run the registered read named on the command line."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("read", choices=sorted(READS), help="the registered read")
    read(READS[ap.parse_args(argv).read])
    return 0


if __name__ == "__main__":
    sys.exit(main())
