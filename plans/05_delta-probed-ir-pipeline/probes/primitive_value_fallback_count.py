"""Count how often rung B's primitive-value fallback is taken under a saved model's recipe (TASKS 351 (b)): it reads every molecule of
the corpus that recipe trains on, one at a time.

`e7_rungB_pairs._primitive_vector` reads each geomeTRIC primitive's value inside `except Exception` and writes 0.0 when the call fails;
a value that comes back NaN or infinite enters the features unchecked. Both are counted, as separate categories.
TASKS 351 (b) asks for that fallback to raise instead, once a count shows it is never taken. This script is that count. It takes the
primitive settings (angle choice, dihedral encoding, linear reference, sign-free) and the corpus from a model record
(`rungC_train.record_primitives`, `record_symmetrize`): a recipe that symmetrizes is counted on the symmetrized corpus, because its
linear bends get their references (`set_linear_references`) on that geometry. It builds each molecule's primitives through the
trainer's own path (`molecule_pairs`), stops before any feature is built, and calls `value(xyz)` on every primitive exactly as
`_primitive_vector` does. It reads only geometry.json, so no Hessian is loaded. It reads every folder that holds a geometry.json, which
is more than the trainer loads (a folder without labels, or one the trainer's pool leaves out, is read too): a failure names its folder,
so check whether the trainer reads that one. A linear centre that `linear_reference` refuses raises inside `molecule_pairs`, before any
value is called, and ends the count there: loud, as in training.

    python probes/primitive_value_fallback_count.py [--recipe RECORD.json] [--molecules DIR]

Prints one line per failing primitive (the primitive and the exception, or the non-finite value; under an angle choice that reorders
the atoms the primitive is printed in that order, followed by its atoms in the folder's own numbering) and a summary naming the record,
the settings and the corpus counted: molecules read, primitives called, exceptions and non-finite values, and failures per category and
primitive kind. Exit status 0 when every call returned a finite value, 1 otherwise.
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
from rungC_train import check_corpus_kind, record_primitives, record_symmetrize  # noqa: E402

CARRIED_RECORD = M05 / "out" / "v18" / "E7_rungC_v18_c07_release.json"   # the v1.8 release networks' record (carried 15 Dec 2026)
CORPUS = M05 / "corpus" / "molecules"
SYMMETRIZED_CORPUS = M05 / "corpus" / "molecules_symmetrized"


class _Collected(Exception):
    """Raised in place of building the features, carrying the primitives and coordinates the trainer's path built."""

    def __init__(self, prims: list, xyz: np.ndarray) -> None:
        super().__init__()
        self.prims, self.xyz = prims, xyz


def _collect(prims: list, topo: object, F_low: object, xyz: np.ndarray, settings: IC.PrimitiveSettings) -> None:  # noqa: ARG001  E7._primitives' signature
    raise _Collected(prims, xyz)


@dataclass
class Tally:
    """Running counts over the corpus."""

    molecules: int = 0
    calls: int = 0
    failing_molecules: list[str] = field(default_factory=list)
    by_category: Counter = field(default_factory=Counter)
    by_kind: Counter = field(default_factory=Counter)


def recipe(record_path: Path, molecules: Path | None) -> tuple[IC.PrimitiveSettings, Path]:
    """The primitive settings a model record was trained with, and the corpus folder its molecules are read from: `molecules` when
    given, refused unless it is of the kind the record reads (symmetrized or as stored)."""
    record = json.loads(record_path.read_text(encoding="utf-8"))
    symmetrized = record_symmetrize(record)
    if molecules is None:
        return record_primitives(record), (SYMMETRIZED_CORPUS if symmetrized else CORPUS)
    check_corpus_kind(molecules, symmetrized)
    return record_primitives(record), molecules


def _label(p: object, order: np.ndarray | None) -> str:
    """The primitive as geomeTRIC prints it; when the build order is not the input order, also its atoms (0-based) in the folder's own
    numbering."""
    if order is None:
        return str(p)
    atoms = [int(order[getattr(p, key)]) for key in ("a", "b", "c", "d") if hasattr(p, key)]
    return f"{p} (build order; input atoms, 0-based: {atoms})"


def primitive_failures(symbols: Sequence[str], coords_bohr: np.ndarray,
                       settings: IC.PrimitiveSettings) -> tuple[int, list[tuple[str, str, str]]]:
    """(Primitives called, [(primitive, category, detail), ...]) for one molecule under these settings; the category is
    'exception <type>' or 'non-finite'."""
    coords = np.asarray(coords_bohr, float)
    original = E7._primitives
    E7._primitives = _collect
    try:
        E7.molecule_pairs(list(symbols), coords, None, settings=settings)
    except _Collected as got:
        prims, xyz = got.prims, got.xyz
    else:
        raise RuntimeError("molecule_pairs returned without building primitives; the trainer's path has changed")
    finally:
        E7._primitives = original
    order = IC.build_order(symbols, coords, settings)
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


def count(molecule_dirs: list[Path], settings: IC.PrimitiveSettings) -> Tally:
    """Read each molecule folder's geometry.json in turn and tally the value calls that raise or return a non-finite value."""
    tally = Tally()
    for d in molecule_dirs:
        with open(d / "geometry.json", encoding="utf-8") as f:
            g = json.load(f)
        tally.molecules += 1
        n, failures = primitive_failures(g["symbols"], g["coords_bohr"], settings)
        tally.calls += n
        if failures:
            tally.failing_molecules.append(d.name)
        for prim, category, detail in failures:
            print(f"{d.name} {prim}: {category}: {detail}", flush=True)
            tally.by_category[category] += 1
            tally.by_kind[prim.split()[0]] += 1
    return tally


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--recipe", type=Path, default=CARRIED_RECORD, help="a model record (rungC_train's result json) to take the settings from")
    ap.add_argument("--molecules", type=Path, default=None, help="folder of molecule folders, each with geometry.json (default: the recipe's)")
    a = ap.parse_args(argv)
    settings, folder = recipe(a.recipe, a.molecules)
    dirs = sorted(d for d in folder.iterdir() if (d / "geometry.json").is_file())
    if not dirs:
        raise SystemExit(f"no molecule folder with geometry.json under {folder}")
    tally = count(dirs, settings)
    n_exceptions = sum(v for k, v in tally.by_category.items() if k.startswith("exception"))
    print(f"recipe {a.recipe.name}: {settings}; corpus {folder}", flush=True)
    print(f"molecules {tally.molecules}; primitive value calls {tally.calls}; exceptions {n_exceptions}; "
          f"non-finite values {tally.by_category['non-finite']}; in {len(tally.failing_molecules)} molecules", flush=True)
    if tally.by_category:
        print("by category: " + ", ".join(f"{k} {v}" for k, v in tally.by_category.most_common()), flush=True)
        print("by primitive: " + ", ".join(f"{k} {v}" for k, v in tally.by_kind.most_common()), flush=True)
    return 1 if tally.by_category else 0


if __name__ == "__main__":
    sys.exit(main())
