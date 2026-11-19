"""Count how often rung B's primitive-value fallback is taken (TASKS 229, second part). Run it after the v1.4 search has ended: it reads
every molecule of the corpus, one at a time.

`e7_rungB_pairs._primitive_vector` reads each geomeTRIC primitive's value inside `except Exception` and writes 0.0 when the call fails;
a value that comes back NaN or infinite enters the features unchecked. Both are counted, as separate categories.
The row asks for that fallback to raise instead, once a count over the corpus shows it is never taken. This script is that count. It
builds each molecule's primitives through the trainer's own path (`molecule_pairs`, under every angle choice asked for), stops before
any feature is built, and calls `value(xyz)` on every primitive exactly as `_primitive_vector` does. It reads only geometry.json, so no
Hessian is loaded. It reads every folder that holds a geometry.json, which is more than the trainer loads (a folder without labels,
or one the trainer's pool leaves out, is read too): a failure names its folder, so check whether the trainer reads that one.

    python probes/primitive_value_fallback_count.py [--molecules DIR] [--angle-choice geometric canonical]

Prints one line per failing primitive (the primitive and the exception, or the non-finite value; under `canonical` the primitive is
printed in canonical atom numbering, followed by its atoms in the folder's own numbering) and a summary: molecules read, primitives
called, exceptions and non-finite values, and failures per category and primitive kind. Exit status 0 when every call returned a
finite value, 1 otherwise.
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
    by_category: Counter = field(default_factory=Counter)
    by_kind: Counter = field(default_factory=Counter)


def _label(p: object, order: np.ndarray | None) -> str:
    """The primitive as geomeTRIC prints it; under the canonical order also its atoms (0-based) in the folder's own numbering."""
    if order is None:
        return str(p)
    atoms = [int(order[getattr(p, key)]) for key in ("a", "b", "c", "d") if hasattr(p, key)]
    return f"{p} (canonical numbering; input atoms, 0-based: {atoms})"


def primitive_failures(symbols: Sequence[str], coords_bohr: np.ndarray, angle_choice: str) -> tuple[int, list[tuple[str, str, str]]]:
    """(Primitives called, [(primitive, category, detail), ...]) for one molecule under one angle choice; the category is
    'exception <type>' or 'non-finite'."""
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
    order = IC.canonical_order(symbols, np.asarray(coords_bohr, float)) if angle_choice == "canonical" else None
    failures = []
    for p in prims:
        try:
            val = float(p.value(xyz))
        except Exception as exc:  # noqa: BLE001  the count is of exactly what _primitive_vector catches
            failures.append((_label(p, order), f"exception {type(exc).__name__}", str(exc)))
            continue
        if not np.isfinite(val):
            failures.append((_label(p, order), "non-finite", repr(val)))
    return len(prims), failures


def count(molecule_dirs: list[Path], angle_choices: Sequence[str]) -> Tally:
    """Read each molecule folder's geometry.json in turn and tally the value calls that raise or return a non-finite value."""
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
            for prim, category, detail in failures:
                print(f"{d.name} [{choice}] {prim}: {category}: {detail}", flush=True)
                tally.by_category[category] += 1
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
    n_exceptions = sum(v for k, v in tally.by_category.items() if k.startswith("exception"))
    print(f"molecules {tally.molecules}; angle choices {', '.join(a.angle_choice)}; primitive value calls {tally.calls}; "
          f"exceptions {n_exceptions}; non-finite values {tally.by_category['non-finite']}; "
          f"in {len(tally.failing_molecules)} molecule-choice pairs", flush=True)
    if tally.by_category:
        print("by category: " + ", ".join(f"{k} {v}" for k, v in tally.by_category.most_common()), flush=True)
        print("by primitive: " + ", ".join(f"{k} {v}" for k, v in tally.by_kind.most_common()), flush=True)
    return 1 if tally.by_category else 0


if __name__ == "__main__":
    sys.exit(main())
