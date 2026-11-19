"""Count how often rung B's primitive-value fallback is taken (TASKS 229, second part). Run it after the v1.4 search has ended: it reads
every molecule of the corpus, one at a time.

`e7_rungB_pairs._primitive_vector` reads each geomeTRIC primitive's value inside `except Exception` and writes 0.0 when the call fails.
The row asks for that fallback to raise instead, once a count over the corpus shows it is never taken. This script is that count. It
builds each molecule's primitives through the trainer's own path (`molecule_pairs`, under every angle choice asked for), stops before
any feature is built, and calls `value(xyz)` on every primitive exactly as `_primitive_vector` does. It reads only geometry.json, so no
Hessian is loaded.

    python probes/primitive_value_fallback_count.py [--molecules DIR] [--angle-choice geometric canonical]

Prints one line per molecule with a failing primitive (the primitive and the exception) and a summary: molecules read, primitives
called, and failures per exception type and primitive kind. Exit status 0 when no call failed, 1 otherwise.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

PLAN = Path(__file__).resolve().parents[1]
M05 = PLAN / "modules" / "05_support_predictor"
sys.path.insert(0, str(M05 / "m05"))

import e7_rungB_pairs as E7  # noqa: E402
import internal_coords as IC  # noqa: E402

DEFAULT_MOLECULES = M05 / "corpus" / "molecules"


class _Collected(Exception):
    """Raised in place of building the features, carrying the primitives and coordinates the trainer's path built."""

    def __init__(self, prims: list, xyz: np.ndarray) -> None:
        super().__init__()
        self.prims, self.xyz = prims, xyz


def _collect(prims: list, topo: object, F_low: object, xyz: np.ndarray, encoding: str) -> None:  # noqa: ARG001  E7._primitives' signature
    raise _Collected(prims, xyz)


@dataclass
class Tally:
    """Running counts over the corpus."""

    molecules: int = 0
    calls: int = 0
    failing_molecules: list[str] = field(default_factory=list)
    by_exception: Counter = field(default_factory=Counter)
    by_kind: Counter = field(default_factory=Counter)


def primitive_failures(symbols: Sequence[str], coords_bohr: np.ndarray, angle_choice: str) -> tuple[int, list[tuple[str, str]]]:
    """(Primitives called, [(primitive, 'ExceptionType: message'), ...]) for one molecule under one angle choice."""
    settings = IC.PrimitiveSettings(angle_choice=angle_choice)
    original = E7._primitives
    E7._primitives = _collect
    try:
        E7.molecule_pairs(list(symbols), np.asarray(coords_bohr, float), None, settings=settings)
    except _Collected as got:
        prims, xyz = got.prims, got.xyz
    else:
        raise RuntimeError("molecule_pairs returned without building primitives; the trainer's path has changed")
    finally:
        E7._primitives = original
    failures = []
    for p in prims:
        try:
            float(p.value(xyz))
        except Exception as exc:  # noqa: BLE001  the count is of exactly what _primitive_vector catches
            failures.append((str(p), f"{type(exc).__name__}: {exc}"))
    return len(prims), failures


def count(molecule_dirs: list[Path], angle_choices: Sequence[str]) -> Tally:
    """Read each molecule folder's geometry.json in turn and tally the failing value calls."""
    tally = Tally()
    for d in molecule_dirs:
        with open(d / "geometry.json", encoding="utf-8") as f:
            g = json.load(f)
        tally.molecules += 1
        for choice in angle_choices:
            n, failures = primitive_failures(g["symbols"], g["coords_bohr"], choice)
            tally.calls += n
            if failures:
                tally.failing_molecules.append(f"{d.name} ({choice})")
            for prim, exc in failures:
                print(f"{d.name} [{choice}] {prim}: {exc}", flush=True)
                tally.by_exception[exc.split(":", 1)[0]] += 1
                tally.by_kind[prim.split()[0]] += 1
    return tally


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--molecules", type=Path, default=DEFAULT_MOLECULES, help="folder of molecule folders, each with geometry.json")
    ap.add_argument("--angle-choice", nargs="+", default=list(IC.ANGLE_CHOICES), choices=IC.ANGLE_CHOICES)
    a = ap.parse_args(argv)
    dirs = sorted(d for d in a.molecules.iterdir() if (d / "geometry.json").is_file())
    if not dirs:
        raise SystemExit(f"no molecule folder with geometry.json under {a.molecules}")
    tally = count(dirs, a.angle_choice)
    print(f"molecules {tally.molecules}; angle choices {', '.join(a.angle_choice)}; primitive value calls {tally.calls}; "
          f"failed {sum(tally.by_exception.values())} in {len(tally.failing_molecules)} molecule-choice pairs", flush=True)
    if tally.by_exception:
        print("by exception: " + ", ".join(f"{k} {v}" for k, v in tally.by_exception.most_common()), flush=True)
        print("by primitive: " + ", ".join(f"{k} {v}" for k, v in tally.by_kind.most_common()), flush=True)
    return 1 if tally.by_exception else 0


if __name__ == "__main__":
    sys.exit(main())
