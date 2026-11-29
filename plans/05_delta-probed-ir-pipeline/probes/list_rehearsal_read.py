"""The read of the list rehearsal (TASKS 343; the draft registration of 29 Nov 2026): from one record per arm, copy,
molecule and kind of vibration, the error per kind against the line, the holes per cell, the list against the random arm,
and the count at which a falling curve meets the line.

The records are JSON lines, written by the step that evaluates the trained copies (not this script):

    {"arm": "L600", "copy": 0, "draw": 0, "set": "test", "molecule": "A_…", "cell": "", "kind": "CH-oop",
     "sq_sum": 12.5, "n_modes": 4}

`arm` is L100, L200, L300, L600 or R; `draw` numbers the random arm's draws (0 for the list's arms); `set` is "test" (the
licence's test molecules) or "cells" (finished corpus molecules outside the list, with their `cell`); `sq_sum` is the sum
of squared frequency errors in cm⁻² over the molecule's `n_modes` modes of that kind.

What the read fixes beyond the registration's sentences, each named in its section 4: the random arm's standard error is
taken over its draws (the copies of one draw share a training set); a cell's error is its worst kind; a forecast is given
only for a curve that falls at every step, by a power law, within ten times the largest count and above that count.

    python probes/list_rehearsal_read.py <records.jsonl> --sizes L100=100 L200=200 L300=300 L600=533 [--out read.json]
"""
from __future__ import annotations

import argparse
import itertools
import json
import math
import os
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

KINDS = ("CH-stretch", "ring-ip", "CH-oop", "other")
LIST_ARMS = ("L100", "L200", "L300", "L600")
RANDOM_ARM = "R"
SETS = ("test", "cells")
FIELDS = ("arm", "copy", "draw", "set", "molecule", "cell", "kind", "sq_sum", "n_modes")
Group = tuple[int, int]             # (draw, copy): one trained copy
MODES_LIMIT = 10 ** 6               # no molecule has a million modes of one kind; a larger count is a broken record


@dataclass(frozen=True)
class Lines:
    """The registration's lines; the defaults are the draft's."""
    kind_cm: float = 2.0            # error per kind of vibration
    hole_cm: float = 4.0            # a cell whose worst kind is above this …
    hole_molecules: int = 10        # … on at least this many molecules is a hole
    standard_errors: float = 2.0    # a difference between arms counts beyond this many
    forecast_reach: float = 10.0    # no forecast beyond this many times the largest trained count

    def __post_init__(self) -> None:
        if min(self.kind_cm, self.hole_cm, self.hole_molecules, self.standard_errors) <= 0 or self.forecast_reach <= 1:
            raise ValueError(f"lines must be positive and the reach above 1: {self}")


def whole(value: object) -> bool:
    """Whether the value is a non-negative integer and not a boolean."""
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def fault(record: object) -> str | None:
    """The first rule of the schema the record breaks, or None."""
    if not isinstance(record, dict) or sorted(record) != sorted(FIELDS):
        return f"not an object with exactly the fields {sorted(FIELDS)}"
    amount = record["sq_sum"]
    rules = (
        ("arm", record["arm"] in (*LIST_ARMS, RANDOM_ARM)),
        ("set", record["set"] in SETS),
        ("kind", record["kind"] in KINDS),
        ("copy: a whole number", whole(record["copy"])),
        ("draw: a whole number, 0 for a list arm", whole(record["draw"]) and (record["arm"] == RANDOM_ARM or record["draw"] == 0)),
        ("molecule: a name", isinstance(record["molecule"], str) and bool(record["molecule"])),
        ("cell: a name for the set 'cells', empty for 'test'",
         isinstance(record["cell"], str) and bool(record["cell"]) == (record["set"] == "cells")),
        ("n_modes: a whole number below a million", whole(record["n_modes"]) and record["n_modes"] < MODES_LIMIT),
        ("sq_sum: a finite number, not negative", isinstance(amount, (int, float)) and not isinstance(amount, bool)
         and abs(amount) < 1e300 and math.isfinite(amount) and amount >= 0),
        ("sq_sum: 0 where there are no modes", record["n_modes"] != 0 or amount == 0),
    )
    return next((name for name, kept in rules if not kept), None)


def load(path: Path) -> list[dict]:
    """The file's records; a line that is not a record of the schema, or that repeats one, is refused with its number."""
    records, seen = [], set()
    for number, line in enumerate(path.read_text(encoding="utf-8-sig").split("\n"), start=1):
        if not line.strip():
            continue
        try:
            record = json.loads(line)
        except (ValueError, RecursionError) as error:     # JSONDecodeError is a ValueError; so is an integer of 5,000 digits
            raise SystemExit(f"{path}:{number}: not JSON ({str(error)[:120]})") from None
        broken = fault(record)
        if broken:
            raise SystemExit(f"{path}:{number}: outside the schema — {broken}: {line.strip()[:200]}")
        key = tuple(record[f] for f in ("arm", "copy", "draw", "set", "molecule", "kind"))
        if key in seen:
            raise SystemExit(f"{path}:{number}: a second record for {key}; a file written twice is not read")
        seen.add(key)
        records.append(record)
    if not records:
        raise SystemExit(f"{path}: no records")
    return records


def refuse_mixed_molecules(records: list[dict]) -> None:
    """Refuse a molecule that is in both sets or in two cells: the cells' molecules lie outside the test set."""
    places: dict[str, set] = defaultdict(set)
    for r in records:
        places[r["molecule"]].add((r["set"], r["cell"]))
    mixed = sorted(m for m, where in places.items() if len(where) > 1)
    if mixed:
        raise SystemExit(f"{len(mixed)} molecules are in both sets or in two cells, the first: {mixed[0]} {sorted(places[mixed[0]])}")


def shape(rows: list[dict]) -> frozenset:
    """What a trained copy was evaluated on: every molecule's kinds with their mode counts."""
    return frozenset((r["molecule"], r["kind"], r["n_modes"]) for r in rows)


def trained_copies(records: list[dict], arm: str, which: str) -> dict[Group, list[dict]]:
    """The arm's records of one set by trained copy; no record, or copies that were not evaluated on the same molecules,
    kinds and mode counts, is refused: one missing record would move an error without a word."""
    groups: dict[Group, list[dict]] = defaultdict(list)
    for r in records:
        if r["arm"] == arm and r["set"] == which:
            groups[(r["draw"], r["copy"])].append(r)
    if not groups:
        raise SystemExit(f"arm {arm} has no records of the set '{which}'")
    shapes = {shape(rows) for rows in groups.values()}
    if len(shapes) != 1:
        raise SystemExit(f"arm {arm}, set '{which}': its trained copies are evaluated on different molecules, kinds or mode "
                         f"counts ({sorted(len(s) for s in shapes)} records a copy)")
    if arm != RANDOM_ARM and len(groups) != len({copy for _, copy in groups}):
        raise SystemExit(f"arm {arm} carries draws; only the random arm has them")
    return dict(groups)


def rms(records: list[dict]) -> float | None:
    """The rms error over the records' modes in cm⁻¹; None when they hold no mode."""
    modes = sum(r["n_modes"] for r in records)
    return math.sqrt(sum(r["sq_sum"] for r in records) / modes) if modes else None


def mean_and_error(values: list[float]) -> tuple[float, float | None]:
    """The mean and its standard error (the sample deviation over √n); one value has none."""
    mean = sum(values) / len(values)
    if len(values) < 2:
        return mean, None
    return mean, math.sqrt(sum((v - mean) ** 2 for v in values) / (len(values) - 1) / len(values))


def kind_errors(copies: dict[Group, list[dict]], arm: str) -> dict[str, dict]:
    """Per kind: the arm's error on the set, with its standard error. A list arm's values are its copies; the random arm's
    are its draws, each the mean of its copies, since the copies of one draw share a training set."""
    draws = sorted({draw for draw, _ in copies})
    per_draw = {draw: [rows for (d, _), rows in copies.items() if d == draw] for draw in draws}
    if len({len(v) for v in per_draw.values()}) != 1:
        raise SystemExit(f"arm {arm}: its draws hold different numbers of copies ({sorted(len(v) for v in per_draw.values())})")
    out = {}
    for kind in KINDS:
        values = [[rms([r for r in rows if r["kind"] == kind]) for rows in per_draw[draw]] for draw in draws]
        if any(v is None for per in values for v in per):
            raise SystemExit(f"arm {arm}: a trained copy holds no {kind} mode on the test set")
        units = [sum(per) / len(per) for per in values] if arm == RANDOM_ARM else values[0]
        mean, error = mean_and_error(units)
        out[kind] = {"cm": mean, "standard_error": error, "values": len(units)}
    return out


def cell_errors(copies: dict[Group, list[dict]], lines: Lines) -> dict[str, dict]:
    """Per cell: the error of each kind (mean over the copies), the worst of them as the cell's error, the molecules that
    carry modes of that kind, and whether it is a hole. The copies hold the same records (`trained_copies`), so a kind is
    in every copy or in none."""
    cells = sorted({r["cell"] for rows in copies.values() for r in rows})
    out = {}
    for cell in cells:
        per_kind = {}
        for kind in KINDS:
            values = [rms([r for r in rows if r["cell"] == cell and r["kind"] == kind]) for rows in copies.values()]
            if all(v is not None for v in values):
                per_kind[kind] = sum(values) / len(values)
        if not per_kind:
            raise SystemExit(f"cell {cell} holds no mode of any kind")
        worst = max(per_kind, key=per_kind.get)
        molecules = len({r["molecule"] for r in next(iter(copies.values()))
                         if r["cell"] == cell and r["kind"] == worst and r["n_modes"] > 0})
        out[cell] = {"kinds_cm": per_kind, "worst_kind": worst, "cm": per_kind[worst], "molecules": molecules,
                     "hole": per_kind[worst] > lines.hole_cm and molecules >= lines.hole_molecules}
    return out


def against_random(listed: dict[str, dict], drawn: dict[str, dict], lines: Lines) -> dict[str, dict]:
    """Per kind: the list arm minus the random arm, and whether the difference counts beyond the line's standard errors."""
    out = {}
    for kind in KINDS:
        difference = listed[kind]["cm"] - drawn[kind]["cm"]
        errors = (listed[kind]["standard_error"], drawn[kind]["standard_error"])
        if None in errors:
            out[kind] = {"difference_cm": difference, "standard_error": None, "verdict": "no verdict: an arm has one value"}
            continue
        error = math.hypot(*errors)
        if error == 0:
            verdict = "no verdict: no spread within either arm"
        elif abs(difference) > lines.standard_errors * error:
            verdict = "the list is better" if difference < 0 else "the random arm is better"
        else:
            verdict = "no difference"
        out[kind] = {"difference_cm": difference, "standard_error": error, "verdict": verdict}
    return out


def no_fit(errors: list[float], lines: Lines) -> str | None:
    """Why no power law is fitted through the curve, or None."""
    if not all(math.isfinite(e) for e in errors):
        return "an error is not a finite number"
    if errors[-1] <= lines.kind_cm:
        return "the line is met at the largest count"
    if any(b >= a for a, b in itertools.pairwise(errors)):
        return "the curve does not fall at every step"
    return None


def count_at_line(sizes: list[int], errors: list[float], lines: Lines) -> dict:
    """The count at which a power law through a falling curve meets the line. No forecast when the line is met, when the
    curve does not fall at every step, when the fit meets the line beyond the reach, or at or below the largest count."""
    unfit = no_fit(errors, lines)
    if unfit:
        return {"forecast": None, "why": unfit}
    xs, ys = [math.log(n) for n in sizes], [math.log(e) for e in errors]
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys, strict=True)) / sum((x - mx) ** 2 for x in xs)
    beyond = {"forecast": None, "why": f"beyond {lines.forecast_reach:g} times the largest count", "exponent": slope}
    if slope == 0:                  # a fall of one unit in the last place: the logarithms are equal
        return beyond
    log_count = mx + (math.log(lines.kind_cm) - my) / slope
    if log_count > math.log(lines.forecast_reach * sizes[-1]):
        return beyond
    count = round(math.exp(log_count))
    if count <= sizes[-1]:
        return {"forecast": None, "why": "the curve flattens: its power law meets the line at or below the largest count",
                "exponent": slope}
    return {"forecast": count, "exponent": slope}


def checked_arms(records: list[dict], sizes: dict[str, int]) -> list[str]:
    """The list arms to read, smallest first; sizes that do not fit the records' arms, or do not rise, are refused."""
    arms = [a for a in LIST_ARMS if a in sizes]
    present = {r["arm"] for r in records}
    if set(arms) != present - {RANDOM_ARM} or "L600" not in arms:
        raise SystemExit(f"--sizes names {arms}, the records hold {sorted(present)}; L600 is required")
    counts = [sizes[a] for a in arms]
    if any(b <= a for a, b in itertools.pairwise(counts)):
        raise SystemExit(f"the sizes must rise along {arms}: {sizes}")
    return arms


def read(records: list[dict], sizes: dict[str, int], lines: Lines) -> dict:
    """The whole read: errors per kind and arm, the curve's forecast, the cells of the largest list arm, the list against R."""
    arms = checked_arms(records, sizes)
    refuse_mixed_molecules(records)
    with_random = [*arms, RANDOM_ARM] if any(r["arm"] == RANDOM_ARM for r in records) else arms
    tested = {arm: trained_copies(records, arm, "test") for arm in with_random}
    shapes = {arm: shape(next(iter(copies.values()))) for arm, copies in tested.items()}
    if len(set(shapes.values())) != 1:
        raise SystemExit(f"the arms are not tested on the same molecules, kinds and mode counts: "
                         f"{ {a: len(s) for a, s in shapes.items()} } records a copy")
    stray = sorted({r["arm"] for r in records if r["set"] == "cells" and r["arm"] != "L600"})
    if stray:
        raise SystemExit(f"cells records of {stray}: the cells are read for L600 only")
    cells = trained_copies(records, "L600", "cells")
    if set(cells) != set(tested["L600"]):
        raise SystemExit("arm L600: the cells are not read from the same trained copies as the test set")
    per_arm = {arm: kind_errors(tested[arm], arm) for arm in arms}
    out = {"sizes": sizes, "test_molecules": len({molecule for molecule, _, _ in shapes["L600"]}), "kinds": per_arm,
           "within_line": {kind: per_arm["L600"][kind]["cm"] <= lines.kind_cm for kind in KINDS},
           "forecast": {kind: count_at_line([sizes[a] for a in arms], [per_arm[a][kind]["cm"] for a in arms], lines)
                        for kind in KINDS} if len(arms) > 1 else {},
           "cells": cell_errors(cells, lines)}
    out["holes"] = sorted(cell for cell, v in out["cells"].items() if v["hole"])
    if RANDOM_ARM in tested:
        out["against_random"] = against_random(per_arm["L600"], kind_errors(tested[RANDOM_ARM], RANDOM_ARM), lines)
    return out


def kind_line(kind: str, result: dict, lines: Lines) -> str:
    """One kind's line of the report: the curve, the largest arm's standard error, the verdict and the forecast."""
    curve = ", ".join(f"{arm} {v[kind]['cm']:.2f}" for arm, v in result["kinds"].items())
    last = result["kinds"]["L600"][kind]
    spread = "one copy" if last["standard_error"] is None else f"± {last['standard_error']:.2f} over {last['values']} copies"
    if result["within_line"][kind]:
        return f"{kind:<11} {curve} cm⁻¹ ({spread}) — within the line of {lines.kind_cm:g}"
    forecast = result["forecast"].get(kind)
    if forecast is None:
        tail = "no forecast: one arm"
    elif forecast["forecast"] is None:
        tail = f"no forecast: {forecast['why']}"
    else:
        tail = f"a power law meets the line at about {forecast['forecast']} molecules"
    return f"{kind:<11} {curve} cm⁻¹ ({spread}) — above the line of {lines.kind_cm:g}; {tail}"


def report(result: dict, lines: Lines) -> list[str]:
    """The read as lines of text."""
    text = [f"test molecules: {result['test_molecules']}", *(kind_line(kind, result, lines) for kind in KINDS)]
    holes = result["holes"]
    named = "".join(f"\n  {cell}: {result['cells'][cell]['worst_kind']} {result['cells'][cell]['cm']:.2f} cm⁻¹ on "
                    f"{result['cells'][cell]['molecules']} molecules" for cell in holes)
    text.append(f"cells: {len(result['cells'])} read, holes (worst kind above {lines.hole_cm:g} cm⁻¹ on at least "
                f"{lines.hole_molecules} molecules): {len(holes)}{named}")
    for kind, v in result.get("against_random", {}).items():
        spread = "" if v["standard_error"] is None else f" ± {v['standard_error']:.2f}"
        text.append(f"L600 − R, {kind:<11} {v['difference_cm']:+.2f}{spread} cm⁻¹: {v['verdict']}")
    return text


def sizes_of(pairs: list[str]) -> dict[str, int]:
    """--sizes as {arm: count}; a pair that is not ARM=COUNT of a list arm is refused."""
    sizes = {}
    for pair in pairs:
        arm, _, count = pair.partition("=")
        if arm not in LIST_ARMS or not (count.isascii() and count.isdigit()) or int(count) < 1 or arm in sizes:
            raise SystemExit(f"--sizes takes ARM=COUNT once per list arm ({', '.join(LIST_ARMS)}), not {pair!r}")
        sizes[arm] = int(count)
    return sizes


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("records", type=Path)
    parser.add_argument("--sizes", nargs="+", required=True, help="the trained count per list arm, e.g. L100=100 L600=533")
    parser.add_argument("--out", type=Path, help="the read as JSON")
    args = parser.parse_args(argv)
    sizes, lines = sizes_of(args.sizes), Lines()
    if not args.records.is_file():
        raise SystemExit(f"no records file {args.records}")
    if args.out and (not args.out.resolve().parent.is_dir() or args.out.resolve() == args.records.resolve()):
        raise SystemExit(f"--out {args.out}: its folder does not exist, or it is the records file itself")
    result = read(load(args.records), sizes, lines)
    if args.out:
        tmp = args.out.with_name(args.out.name + ".tmp")
        tmp.write_text(json.dumps(result, indent=1, allow_nan=False), encoding="utf-8")
        os.replace(tmp, args.out)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")       # the report holds cm⁻¹; a Windows pipe is cp1252 otherwise
    print("\n".join(report(result, lines)), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
