"""The read of the carrier screening (TASKS 349 step 2; chain `probes/runs/carrier_screen31.json`, registered before any seed trained).

c07's recipe on split 31:0.15 with the repaired inputs (cos dihedrals, canonical angle choice, linear reference from the molecule), arm
`inputs` without and arm `carrier` with the sign carrier, seeds 0 and 1. Each seed is read on the selection set by v14_search's
`seed_reads` under RULE: the evaluator's record of the set, its score checked against the trainer's own read. The split: 29:0.15,
§15's, draws 405 molecules of 3 cores under today's trainer, which draws twin-linked cores together (TASKS 371); §15's rule (>= 15
cores, no biphenylene, <= 20 % of the pool), applied to the seeds after 29, gives 31 first: 199 molecules of 18 cores.

Decides: the carrier goes into the retrain when its composite (decision 57's: the five read-outs over their lines) is not worse than the
inputs arm's beyond two combined standard errors and no read-out is worse beyond two standard errors.

    python probes/carrier_screen_read.py            prints the verdict and writes out/v14/carrier_screen_read.json (module 05)
"""
from __future__ import annotations

import json
import math
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import promotion_read as P
import v14_search as S

# each training of the screening holds one seed: (prefix under module 05, its seed)
ARMS = {"inputs": (("out/v14/E7_rungC_v14cs31a_inputs", 0), ("out/v14/E7_rungC_v14cs31b_inputs", 1)),
        "carrier": (("out/v14/E7_rungC_v14cs31a_carrier", 0), ("out/v14/E7_rungC_v14cs31b_carrier", 1))}
RULE = S.SplitRule("31:0.15", 199, 0, "carrier31_", S.DEFAULT_TWINS_RECORDED)   # 18 cores, none of them biphenylene
SELECTION = "sel"                     # the one set the arms are read on, in promotion_read's hold-out slot
SE_LINE = 2.0                         # 'not worse beyond two standard errors', registered in the chain's _about
RECORD = "out/v14/carrier_screen_read.json"

Trainings = tuple[tuple[str, int], ...]


@dataclass(frozen=True)
class Verdict:
    """One arm against another on the selection set: per-seed composites, their means and difference (new minus old: above zero is
    worse), the combined standard error, every read-out's comparison, the read-outs worse beyond two standard errors, and the rule's
    answer."""
    new: str
    old: str
    composites_new: tuple[float, ...]
    composites_old: tuple[float, ...]
    difference: float
    combined_se: float
    comparisons: tuple[P.Comparison, ...]
    worse_beyond_two_se: tuple[str, ...]
    not_worse: bool


def registered_rule(difference: float, combined_se: float, worse: tuple[str, ...]) -> bool:
    """Not worse: the composite's difference at most SE_LINE combined standard errors above zero, and no read-out worse beyond two."""
    return difference <= SE_LINE * combined_se and not worse


def seed_reads(trainings: Trainings) -> list[S.SeedRead]:
    """The read of every named training's named seed, refused when a record lacks that seed or holds another."""
    reads, cache = [], {}
    for pre, seed in trainings:
        if pre not in cache:
            cache[pre] = S.seed_reads(pre, RULE)
        held = cache[pre]
        if seed not in held:
            raise SystemExit(f"{pre}.json holds no seed {seed} (it holds {sorted(held)})")
        reads.append(held[seed])
    for pre in cache:
        expected = {s for p, s in trainings if p == pre}
        if set(cache[pre]) != expected:
            raise SystemExit(f"{pre}.json holds seeds {sorted(cache[pre])}, the screening trained {sorted(expected)} there")
    return reads


def arm(trainings: Trainings) -> tuple[P.Arm, list[S.SeedRead]]:
    reads = seed_reads(trainings)
    return P.arm_from_seeds([{SELECTION: r.scored} for r in reads], (SELECTION,)), reads


def judged(new_name: str, new: P.Arm, old_name: str, old: P.Arm) -> Verdict:
    c_new, c_old = P.composite(new), P.composite(old)
    se = math.sqrt(c_new.standard_error ** 2 + c_old.standard_error ** 2)
    if se == 0:
        raise SystemExit(f"neither {new_name} nor {old_name} varies over its seeds: there is no standard error to judge by")
    comparisons = tuple(P.compare(new, old))
    worse = tuple(P.worse_beyond_two_se(list(comparisons)))
    difference = c_new.mean - c_old.mean
    return Verdict(new_name, old_name, c_new.per_seed, c_old.per_seed, difference, se, comparisons, worse,
                   registered_rule(difference, se, worse))


def trained_on(prefix: str) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """(training pool ids, selection set) of one trainer record: the molecules a comparison must share."""
    rec = S.trainer_record(prefix)
    missing = [k for k in ("pool_ids", "holdout_sel") if k not in rec]
    if missing:
        raise SystemExit(f"{prefix}.json records no {', '.join(missing)}: what it trained on cannot be checked")
    return tuple(sorted(rec["pool_ids"])), tuple(sorted(rec["holdout_sel"]))


def same_molecules(trainings: Trainings) -> bool:
    return len({trained_on(pre) for pre, _ in trainings}) == 1


def line(v: Verdict) -> str:
    worse = ", ".join(v.worse_beyond_two_se) or "none"
    return (f"{v.new} against {v.old}: composite {sum(v.composites_new) / len(v.composites_new):.4f} vs "
            f"{sum(v.composites_old) / len(v.composites_old):.4f}, difference {v.difference:+.4f} (two SE {SE_LINE * v.combined_se:.4f}); "
            f"read-outs worse beyond two SE: {worse} → {'NOT WORSE' if v.not_worse else 'WORSE'}")


def epochs(trainings: Trainings, reads: list[S.SeedRead]) -> list[dict]:
    """Decision 51's evidence per training: the best epoch and the cap (a cosine's best sits late by design)."""
    return [{"prefix": pre, "seed": seed, "best_epoch": r.best_epoch, "cap": r.cap} for (pre, seed), r in zip(trainings, reads, strict=True)]


def main(record_path: Path | None = None) -> dict:
    if not same_molecules(ARMS["inputs"] + ARMS["carrier"]):
        raise SystemExit("the two arms did not train on the same molecules and selection set: the screening compares nothing")
    (inputs, inputs_reads), (carrier, carrier_reads) = arm(ARMS["inputs"]), arm(ARMS["carrier"])
    decision = judged("carrier", carrier, "inputs", inputs)
    print(line(decision))
    print(f"decision: the sign carrier {'goes into' if decision.not_worse else 'stays out of'} the retrain (TASKS 349)")
    record = {"rule": f"carrier not worse than inputs: composite difference <= {SE_LINE:g} combined SE and no read-out worse beyond two SE",
              "split": RULE.selection, "decision": asdict(decision),
              "trainings": epochs(ARMS["inputs"] + ARMS["carrier"], inputs_reads + carrier_reads)}
    P.write_atomic(record_path or S.M05 / RECORD, json.dumps(record, indent=1, ensure_ascii=False) + "\n")
    return record


if __name__ == "__main__":
    main()
