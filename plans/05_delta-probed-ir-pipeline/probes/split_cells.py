"""The cells of the definitive split's read and their rule, on plain arrays (TASKS 448, 455; the registration is
GoalGathering/notes/PreRegistration_2026-12-20_Definitive_Split.md).

A band counts in the range when its ωB97X partner lies in it: 500 cm⁻¹ belongs to the range, 3400 cm⁻¹ does not. A cell is one
kind of vibration on one test set inside the range. Errors are rounded to two decimals and the rule is read on the rounded
numbers. The resampling interval is the caller's function (aromir's own), handed the errors per resampling unit: a whole ring
system, or a whole molecule where a set is resampled by molecule. Each test set gets its own verdict; none is folded into
another.
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np
from numpy.typing import NDArray

RANGE_CM = (500.0, 3400.0)
LINE_CM = 2.00
DECIMALS = 2
JUDGED = ("CH-stretch", "ring-ip", "CH-oop")
FAMILIES = ("ring-ip", "CH-stretch", "CH-oop", "other")
MIN_MOLECULES = 30
MIN_SYSTEMS_OF_A_KIND = 5
REACHED = "REACHED"
NOT_SHOWN = "REACHED, NOT YET SHOWN AT 95 %"
NOT_REACHED = "NOT REACHED"
NOT_TESTED = "NOT TESTED"
BY_SYSTEM, BY_MOLECULE = "ring system", "molecule"
CARBON = "carbon rings"
OXYGEN_OR_SULFUR = "ring O or ring S"

Interval = Callable[[list[NDArray[np.float64]], float], tuple[float, float, float]]


@dataclass(frozen=True, eq=False)
class MoleculeBands:
    """One molecule's bands — the error, the partner's ωB97X position and the kind of each — and its fused ring systems."""

    name: str
    error_cm: NDArray[np.float64]
    reference_cm: NDArray[np.float64]
    family: tuple[str, ...]
    systems: tuple[str, ...]

    def __post_init__(self) -> None:
        if not (self.error_cm.ndim == 1 and self.error_cm.shape == self.reference_cm.shape and len(self.family) == len(self.error_cm)):
            raise ValueError(f"{self.name}: errors, positions and kinds do not have one length")
        if not (np.isfinite(self.error_cm).all() and np.isfinite(self.reference_cm).all()):
            raise ValueError(f"{self.name}: a band's error or position is not finite")
        unknown = sorted(set(self.family) - set(FAMILIES))
        if unknown:
            raise ValueError(f"{self.name}: unknown kind of vibration {unknown}")
        if not self.systems or not all(self.systems) or len(set(self.systems)) != len(self.systems):
            raise ValueError(f"{self.name}: its ring systems are {self.systems}; every molecule of the split has at least one, each once")


def system_kind(system: str) -> str:
    """A ring system's kind, as the rule of the split names it: its ring heteroatoms, or carbon."""
    hetero = sorted(set(re.findall(r"[A-Z][a-z]?", system)) - {"C"})
    return "ring " + "".join(hetero) if hetero else CARBON


def resampling_units(molecules: Sequence[MoleculeBands], unit: str) -> dict[str, str]:
    """Each molecule's resampling unit. By ring system, a molecule with several goes with the one that fewer molecules of the
    set hold (the first by name where they hold equally many); by molecule, with itself."""
    names = [m.name for m in molecules]
    if len(set(names)) != len(names):
        raise ValueError(f"a molecule is in the set twice: {sorted(n for n, k in Counter(names).items() if k > 1)[:5]}")
    if unit == BY_MOLECULE:
        return {name: name for name in names}
    if unit != BY_SYSTEM:
        raise ValueError(f"resampling unit {unit!r}: {BY_SYSTEM!r} or {BY_MOLECULE!r}")
    holders = Counter(system for m in molecules for system in m.systems)
    return {m.name: min(m.systems, key=lambda system: (holders[system], system)) for m in molecules}


def _selected(molecule: MoleculeBands, family: str, where: str) -> NDArray[np.float64]:
    """A molecule's errors of one kind, inside the range, outside it, or everywhere."""
    inside = (molecule.reference_cm >= RANGE_CM[0]) & (molecule.reference_cm < RANGE_CM[1])
    place = {"inside": inside, "outside": ~inside, "everywhere": np.ones_like(inside)}[where]
    return molecule.error_cm[(np.array(molecule.family, dtype=object) == family) & place]


@dataclass(frozen=True)
class Resampling:
    """How a set is resampled: every molecule's unit, and the interval function."""

    units: Mapping[str, str]
    interval: Interval


def cell(molecules: Sequence[MoleculeBands], family: str, where: str, resampling: Resampling) -> dict[str, Any]:
    """One kind of vibration on one set: the rms, the counts and the resampling interval over whole units, rounded."""
    parts = [_selected(m, family, where) for m in molecules]
    per_unit: dict[str, list[NDArray[np.float64]]] = {}
    for molecule, part in zip(molecules, parts, strict=True):
        if part.size:
            per_unit.setdefault(resampling.units[molecule.name], []).append(part)
    values = np.concatenate(parts) if parts else np.empty(0)
    out: dict[str, Any] = {"rms_cm": None, "n_modes": int(values.size), "n_molecules": sum(1 for p in parts if p.size),
                           "n_units": len(per_unit)}
    if values.size:
        low, high, share = resampling.interval([np.concatenate(per_unit[unit]) for unit in sorted(per_unit)], LINE_CM)
        out |= {"rms_cm": round(float(np.sqrt(np.mean(values**2))), DECIMALS),
                "interval_cm": [round(low, DECIMALS), round(high, DECIMALS)],
                "share_of_resamples_within_line": round(share, DECIMALS)}
    return out


def read_set(molecules: Sequence[MoleculeBands], resampling: Resampling) -> dict[str, Any]:
    """A set's judged cells, and what is reported beside them and not judged."""
    if not molecules:
        raise ValueError("a set without molecules")
    in_range = np.concatenate([np.concatenate([_selected(m, f, "inside") for f in FAMILIES]) for m in molecules])
    return {
        "n_molecules": len(molecules),
        "n_units": len({resampling.units[m.name] for m in molecules}),
        "judged": {f: cell(molecules, f, "inside", resampling) for f in JUDGED},
        "beside": {
            "other inside the range": cell(molecules, "other", "inside", resampling),
            "outside the range": {f: cell(molecules, f, "outside", resampling) for f in FAMILIES},
            "whole range": {f: cell(molecules, f, "everywhere", resampling) for f in FAMILIES},
            "share of bands within the line, inside the range":
                round(float(np.mean(np.abs(in_range) <= LINE_CM)), 3) if in_range.size else None,
        },
    }


def verdict(block: Mapping[str, Any]) -> dict[str, Any]:
    """The registration's rule on one set's judged cells: the word, the cells that decide it, and the cells that are not
    tested (fewer than MIN_MOLECULES molecules with such a band). The word is read on the tested cells; with none, the set is
    NOT TESTED."""
    over_rms, over_interval, not_tested = [], [], []
    for family, one in block["judged"].items():
        if one["n_molecules"] < MIN_MOLECULES:
            not_tested.append(f"{family}: {one['n_molecules']} molecules with such a band, {MIN_MOLECULES} needed")
        elif one["rms_cm"] > LINE_CM:
            over_rms.append(f"{family}: rms {one['rms_cm']:.2f}")
        elif one["interval_cm"][1] > LINE_CM:
            over_interval.append(f"{family}: interval ends at {one['interval_cm'][1]:.2f}")
    if len(not_tested) == len(block["judged"]):
        word, deciding = NOT_TESTED, []
    elif over_rms:
        word, deciding = NOT_REACHED, over_rms
    elif over_interval:
        word, deciding = NOT_SHOWN, over_interval
    else:
        word, deciding = REACHED, []
    return {"verdict": word, "deciding_cells": deciding, "not_tested_cells": not_tested}


def _row_of(kind: str) -> str:
    return OXYGEN_OR_SULFUR if kind in ("ring O", "ring S") else kind


def ring_kind_rows(molecules: Sequence[MoleculeBands], resampling: Resampling) -> dict[str, Any]:
    """Beside the verdict, not judged: the three cells per kind of ring atoms. A molecule counts in every kind one of its ring
    systems has; oxygen and sulfur are one row. A row gets numbers only with at least MIN_MOLECULES molecules in at least
    MIN_SYSTEMS_OF_A_KIND ring systems of the kind."""
    rows: dict[str, Any] = {}
    for row in sorted({_row_of(system_kind(s)) for m in molecules for s in m.systems}):
        members = [m for m in molecules if any(_row_of(system_kind(s)) == row for s in m.systems)]
        systems = {s for m in members for s in m.systems if _row_of(system_kind(s)) == row}
        tested = len(members) >= MIN_MOLECULES and len(systems) >= MIN_SYSTEMS_OF_A_KIND
        rows[row] = {"n_molecules": len(members), "n_systems": len(systems), "tested": tested,
                     "cells": {f: cell(members, f, "inside", resampling) for f in JUDGED} if tested else None}
    return rows
