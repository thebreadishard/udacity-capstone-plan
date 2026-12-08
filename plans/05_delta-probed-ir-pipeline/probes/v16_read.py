"""The registered read of v1.6, the retrain with every presentation repair and the sign carrier (TASKS 349; chain `probes/runs/v16_retrain.json`,
registered before any seed trains).

v1.6 is c07's recipe (v1.5's) on the whole pool without any hold-out twin of any charge, with the repaired inputs (canonical angle choice,
cos dihedrals, linear reference from the molecule), the sign carrier and B⁺ from exactly 3N − 6 singular values (TASKS 236), seeds 0, 1
and 2. Its purpose is one answer per molecule however the molecule is presented — the invariance gates judge that — not a lower error, so
its hold-out error is judged by the carrier screening's rule: not worse than v1.5's.

Decides: v1.6's hold-out error is NOT WORSE when its composite (decision 57's: the five read-outs over their lines, on the clean hold-out
(a) and the frozen hold-out (b)) lies at most two combined standard errors above v1.5's and no read-out is worse beyond two standard
errors. v1.5's three measurement networks are read again in the same chain by the same evaluator, so the two arms differ only in the
networks. Decision 57's promotion (better beyond the Student-t line) is printed beside it, for information.

    python probes/v16_read.py            prints the verdict and writes out/v16/v16_read.json (module 05)
"""
from __future__ import annotations

import json
import sys
from dataclasses import asdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import carrier_screen_read as CS
import promotion_read as P

M05 = Path(__file__).resolve().parents[1] / "modules" / "05_support_predictor"
SEEDS = (0, 1, 2)
HOLDOUTS = ("a8", "b")                 # the clean hold-out (a) without its two trained twins, and the frozen hold-out (b)
NEW = "out/v16/eval_v16_seed{}.json"
OLD = "out/v16/eval_v15_seed{}.json"
RECORD = "out/v16/v16_read.json"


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
        sets.add(tuple(tuple(sorted(rec[h]["diag_rms"]["per_molecule"])) for h in HOLDOUTS))
    if len(sets) != 1:
        raise SystemExit(f"the {len(paths)} records read {', '.join(HOLDOUTS)} on {len(sets)} different sets of molecules")


def main(root: Path = M05, record_path: Path | None = None) -> dict:
    paths = {p: evals(p, root) for p in (NEW, OLD)}
    same_molecules(paths[NEW] + paths[OLD])
    new, old = (P.load_eval_arm(paths[p], holdouts=HOLDOUTS) for p in (NEW, OLD))
    verdict = CS.judged("v1.6", new, "v1.5", old)
    promotion = P.amended_promotion(new, old)
    print(CS.line(verdict))
    print("for information, decision 57's promotion: " + "; ".join(P.amended_lines(promotion)))
    print(f"decision: v1.6's hold-out error is {'NOT WORSE' if verdict.not_worse else 'WORSE'} than v1.5's (TASKS 349)")
    record = {"rule": f"v1.6 not worse than v1.5: composite difference <= {CS.SE_LINE:g} combined SE and no read-out worse beyond two SE, "
                      f"on hold-outs {', '.join(HOLDOUTS)}",
              "decision": asdict(verdict), "promotion_for_information": asdict(promotion),
              "table": P.comparison_table(new, old, list(verdict.comparisons), "v1.6", "v1.5")}
    P.write_atomic(record_path or root / RECORD, json.dumps(record, indent=1, ensure_ascii=False) + "\n")
    return record


if __name__ == "__main__":
    main()
