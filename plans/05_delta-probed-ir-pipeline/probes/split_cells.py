"""The cells of the definitive split's read and their rule, on plain arrays (TASKS 448, 455, 472; the registration is
GoalGathering/notes/PreRegistration_2026-12-20_Definitive_Split.md, with its amendment 2 of 24 December 2026).

A band of the spectrum counts in the range when its ωB97X partner lies in it: 0 cm⁻¹ belongs to the range, 4000 cm⁻¹ does not.
A judged cell is one kind of vibration on one test set inside the range; the bands a kind is made of are judged one by one
beside it and do not enter the set's verdict. Errors are rounded to two decimals and the rule is read on the rounded numbers.
The resampling interval is the caller's function (aromir's own), handed the errors per resampling unit: a whole ring system,
or a whole molecule where a set is resampled by molecule. Each test set gets its own verdict; none is folded into another.

Kept beside, not judged: the kind 'other' inside the range and every kind outside it; the three cells of the registration
as it stood on 20 December (the families inside 500–3400 cm⁻¹); the families over the whole spectrum (aromir's own measurement
is compared on them); the share of bands within the line; the number of bands near one half out of plane; the error against
molecule size; and, for the new-ring test, the rows per kind of ring atoms.
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np
from numpy.typing import NDArray

RANGE_CM = (0.0, 4000.0)
RANGE_OF_20_DECEMBER_CM = (500.0, 3400.0)
LINE_CM = 2.00
DECIMALS = 2
# aromir.bands.KINDS as amendment 2 registers it; the read refuses an aromir whose kinds are not these
KINDS: dict[str, tuple[str, ...]] = {
    "H-stretch": ("CH-sp2-stretch", "CH-sp3-stretch", "CH-sp-stretch", "NH-OH-stretch", "SH-PH-stretch"),
    "stretch-bend": ("triple-bond-stretch", "CO-stretch", "CH-sp3-deformation", "CC-stretch", "CC-stretch-CH-bend"),
    "out-of-plane": ("CH-oop", "oop-deformation"),
    "skeleton": ("ring-deformation", "skeleton-bend", "hydrogen-torsion", "far-infrared"),
    "other": ("other",),
}
REST = "other"
JUDGED = tuple(kind for kind in KINDS if kind != REST)
BANDS = tuple(band for bands in KINDS.values() for band in bands)
KIND_OF = {band: kind for kind, bands in KINDS.items() for band in bands}
FAMILIES = ("ring-ip", "CH-stretch", "CH-oop", "other")
JUDGED_ON_20_DECEMBER = ("CH-stretch", "ring-ip", "CH-oop")
FAMILY, KIND, BAND = "family", "kind", "band"
INSIDE, OUTSIDE, EVERYWHERE, INSIDE_OF_20_DECEMBER = "inside", "outside", "everywhere", "inside 500-3400"
MIN_MOLECULES = 30
MIN_SYSTEMS_OF_A_KIND = 5
MIN_UNITS_FOR_AN_INTERVAL = 2
SIZE_STEP = 5
MIN_MOLECULES_OF_A_SIZE = 5
REACHED = "REACHED"
NOT_SHOWN = "REACHED, NOT YET SHOWN AT 95 %"
NOT_REACHED = "NOT REACHED"
NOT_TESTED = "NOT TESTED"
BY_SYSTEM, BY_MOLECULE = "ring system", "molecule"
CARBON = "carbon rings"
FAMILIES_EVERYWHERE = "families, whole spectrum"
OXYGEN_OR_SULFUR = "ring O or ring S"

Interval = Callable[[list[NDArray[np.float64]], float], tuple[float, float, float]]


@dataclass(frozen=True, eq=False)
class MoleculeBands:
    """One molecule's bands — the error, the partner's ωB97X position, the family and the band of each, and whether its
    out-of-plane share lies near one half — with its fused ring systems and its number of heavy atoms."""

    name: str
    error_cm: NDArray[np.float64]
    reference_cm: NDArray[np.float64]
    family: tuple[str, ...]
    band: tuple[str, ...]
    near_half: NDArray[np.bool_]
    systems: tuple[str, ...]
    n_heavy: int

    def __post_init__(self) -> None:
        n = len(self.error_cm)
        if not (self.error_cm.ndim == 1 and self.error_cm.shape == self.reference_cm.shape == self.near_half.shape
                and len(self.family) == len(self.band) == n):
            raise ValueError(f"{self.name}: errors, positions, kinds and marks do not have one length")
        if not (np.isfinite(self.error_cm).all() and np.isfinite(self.reference_cm).all()):
            raise ValueError(f"{self.name}: a band's error or position is not finite")
        unknown = sorted(set(self.family) - set(FAMILIES)) + sorted(set(self.band) - set(BANDS))
        if unknown:
            raise ValueError(f"{self.name}: unknown kind of vibration {unknown}")
        if not self.systems or not all(self.systems) or len(set(self.systems)) != len(self.systems):
            raise ValueError(f"{self.name}: its ring systems are {self.systems}; every molecule of the split has at least one, each once")
        if self.n_heavy < 1:
            raise ValueError(f"{self.name}: {self.n_heavy} heavy atoms")

    def labels(self, level: str) -> tuple[str, ...]:
        """The name of each band at one level: its family, its band, or the kind its band belongs to."""
        if level == KIND:
            return tuple(KIND_OF[band] for band in self.band)
        if level not in (FAMILY, BAND):
            raise ValueError(f"level {level!r}: {FAMILY!r}, {KIND!r} or {BAND!r}")
        return self.family if level == FAMILY else self.band


@dataclass(frozen=True)
class Group:
    """The bands a cell holds: one name at one level, in one part of the spectrum."""

    level: str
    name: str
    where: str = INSIDE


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


def _place(molecule: MoleculeBands, where: str) -> NDArray[np.bool_]:
    """Which of a molecule's bands lie in one part of the spectrum, by their ωB97X partner."""
    low, high = RANGE_OF_20_DECEMBER_CM if where == INSIDE_OF_20_DECEMBER else RANGE_CM
    inside = (molecule.reference_cm >= low) & (molecule.reference_cm < high)
    if where in (INSIDE, INSIDE_OF_20_DECEMBER):
        return inside
    if where == OUTSIDE:
        return ~inside
    if where != EVERYWHERE:
        raise ValueError(f"part of the spectrum {where!r}")
    return np.ones_like(inside)


def _selected(molecule: MoleculeBands, group: Group) -> NDArray[np.float64]:
    """A molecule's errors of one group."""
    named = np.array(molecule.labels(group.level), dtype=object) == group.name
    return molecule.error_cm[named & _place(molecule, group.where)]


@dataclass(frozen=True)
class Resampling:
    """How a set is resampled: every molecule's unit, and the interval function."""

    units: Mapping[str, str]
    interval: Interval


def cell(molecules: Sequence[MoleculeBands], group: Group, resampling: Resampling) -> dict[str, Any]:
    """One group of bands on one set: the rms, the counts and the resampling interval over whole units, rounded.

    The interval resamples every unit of the molecules handed in, in the order of their first molecule — a unit without such a
    band included, as aromir's own interval counts a molecule without one (a draw of it adds nothing). The order matters in the
    second decimal, so the caller hands the molecules in one fixed order. With fewer than two units there is nothing to
    resample and the cell has no interval; so too when a single unit holds every such band."""
    parts = [_selected(m, group) for m in molecules]
    per_unit: dict[str, list[NDArray[np.float64]]] = {}
    for molecule, part in zip(molecules, parts, strict=True):
        per_unit.setdefault(resampling.units[molecule.name], []).append(part)
    values = np.concatenate(parts) if parts else np.empty(0)
    n_molecules = sum(1 for p in parts if p.size)
    with_a_band = sum(1 for unit in per_unit.values() if any(p.size for p in unit))
    out: dict[str, Any] = {"rms_cm": None, "n_modes": int(values.size), "n_molecules": n_molecules,
                           "enough_molecules": n_molecules >= MIN_MOLECULES, "n_units_with_a_band": with_a_band,
                           "n_units_resampled": len(per_unit), "interval_cm": None}
    if values.size:
        out["rms_cm"] = round(float(np.sqrt(np.mean(values**2))), DECIMALS)
    if with_a_band >= MIN_UNITS_FOR_AN_INTERVAL:
        low, high, share = resampling.interval([np.concatenate(unit) for unit in per_unit.values()], LINE_CM)
        out |= {"interval_cm": [round(low, DECIMALS), round(high, DECIMALS)], "share_of_resamples_within_line": round(share, DECIMALS)}
    return out


def verdict(cells: Mapping[str, Mapping[str, Any]]) -> dict[str, Any]:
    """The registration's rule on a set's judged cells.

    A cell with fewer than MIN_MOLECULES molecules that have such a band is not tested. The rule is read on the tested cells
    (`verdict_on_tested_cells`; NOT TESTED with none), and the verdict names every untested cell in its own words, so that
    a set with one is never the bare word REACHED. A tested cell without an interval (one resampling unit) is not shown at 95 %."""
    over_rms, over_interval, not_tested = [], [], []
    for name, one in cells.items():
        if not one["enough_molecules"]:
            not_tested.append(name)
        elif one["rms_cm"] > LINE_CM:
            over_rms.append(f"{name}: rms {one['rms_cm']:.2f}")
        elif one["interval_cm"] is None:
            over_interval.append(f"{name}: no interval, {one['n_units_with_a_band']} resampling unit with such a band")
        elif one["interval_cm"][1] > LINE_CM:
            over_interval.append(f"{name}: interval ends at {one['interval_cm'][1]:.2f}")
    if len(not_tested) == len(cells):
        word, deciding = NOT_TESTED, []
    elif over_rms:
        word, deciding = NOT_REACHED, over_rms
    elif over_interval:
        word, deciding = NOT_SHOWN, over_interval
    else:
        word, deciding = REACHED, []
    whole = word if word == NOT_TESTED or not not_tested else f"{word}; {NOT_TESTED}: {', '.join(not_tested)}"
    return {"verdict": whole, "verdict_on_tested_cells": word, "deciding_cells": deciding,
            "not_tested_cells": [f"{name}: {cells[name]['n_molecules']} molecules with such a band, {MIN_MOLECULES} needed"
                                 for name in not_tested]}


def with_word(name: str, one: dict[str, Any]) -> dict[str, Any]:
    """A cell with the rule's word on it alone."""
    return {**one, "word": verdict({name: one})["verdict_on_tested_cells"]}


def band_cells(molecules: Sequence[MoleculeBands], resampling: Resampling) -> dict[str, Any]:
    """Beside the set's verdict: every band of a judged kind inside the range, with the rule's word on it alone."""
    return {band: {"kind": kind, **with_word(band, cell(molecules, Group(BAND, band), resampling))}
            for kind in JUDGED for band in KINDS[kind]}


def size_rows(molecules: Sequence[MoleculeBands]) -> dict[str, Any]:
    """Beside the verdict, not judged: the judged kinds' rms inside the range per step of SIZE_STEP heavy atoms, and per kind
    the smallest step whose rms lies above the line. A kind gets a number in a step only with at least
    MIN_MOLECULES_OF_A_SIZE molecules of that step that have such a band."""
    rows: dict[str, Any] = {}
    first_above: dict[str, str | None] = dict.fromkeys(JUDGED)
    for step in sorted({m.n_heavy // SIZE_STEP for m in molecules}):
        members = [m for m in molecules if m.n_heavy // SIZE_STEP == step]
        label = f"{step * SIZE_STEP}-{step * SIZE_STEP + SIZE_STEP - 1} heavy atoms"
        rows[label] = {"n_molecules": len(members), "kinds": {}}
        for kind in JUDGED:
            parts = [_selected(m, Group(KIND, kind)) for m in members]
            values = np.concatenate(parts)
            with_a_band = sum(1 for part in parts if part.size)
            shown = with_a_band >= MIN_MOLECULES_OF_A_SIZE
            rms = round(float(np.sqrt(np.mean(values**2))), DECIMALS) if shown else None
            rows[label]["kinds"][kind] = {"rms_cm": rms, "n_modes": int(values.size), "n_molecules": with_a_band}
            if rms is not None and rms > LINE_CM and first_above[kind] is None:
                first_above[kind] = label
    return {"steps": rows, "first_step_above_the_line": first_above}


def as_registered_on_20_december(molecules: Sequence[MoleculeBands], resampling: Resampling) -> dict[str, Any]:
    """Beside the verdict, not judged: the three cells of the registration before amendment 2 and that rule's word on them."""
    cells = {f: cell(molecules, Group(FAMILY, f, INSIDE_OF_20_DECEMBER), resampling) for f in JUDGED_ON_20_DECEMBER}
    return {"range_cm": list(RANGE_OF_20_DECEMBER_CM), "cells": cells, **verdict(cells),
            "other inside that range": cell(molecules, Group(FAMILY, REST, INSIDE_OF_20_DECEMBER), resampling)}


def read_set(molecules: Sequence[MoleculeBands], resampling: Resampling) -> dict[str, Any]:
    """A set's judged cells, and what is reported beside them and not judged."""
    if not molecules:
        raise ValueError("a set without molecules")
    in_range = np.concatenate([m.error_cm[_place(m, INSIDE)] for m in molecules])
    return {
        "n_molecules": len(molecules),
        "n_units": len({resampling.units[m.name] for m in molecules}),
        "molecules_without_a_band_in_the_range": sorted(m.name for m in molecules if not _place(m, INSIDE).any()),
        "judged": {kind: with_word(kind, cell(molecules, Group(KIND, kind), resampling)) for kind in JUDGED},
        "bands": band_cells(molecules, resampling),
        "beside": {
            "kind other inside the range": cell(molecules, Group(KIND, REST), resampling),
            "kinds outside the range": {kind: cell(molecules, Group(KIND, kind, OUTSIDE), resampling) for kind in KINDS},
            FAMILIES_EVERYWHERE: {f: cell(molecules, Group(FAMILY, f, EVERYWHERE), resampling) for f in FAMILIES},
            "as registered on 20 December": as_registered_on_20_december(molecules, resampling),
            "share of bands within the line, inside the range":
                round(float(np.mean(np.abs(in_range) <= LINE_CM)), 3) if in_range.size else None,
            "bands with an out-of-plane share near one half": int(sum(int(m.near_half.sum()) for m in molecules)),
            "error against size": size_rows(molecules),
        },
    }


def _row_of(kind: str) -> str:
    """The row a kind of ring system is reported in: oxygen and sulfur share one."""
    return OXYGEN_OR_SULFUR if kind in ("ring O", "ring S") else kind


def ring_kind_rows(molecules: Sequence[MoleculeBands], resampling: Resampling) -> dict[str, Any]:
    """Beside the verdict, not judged: the judged cells per kind of ring atoms. A molecule counts in every kind one of its ring
    systems has; oxygen and sulfur are one row. A row gets numbers only with at least MIN_MOLECULES molecules that were read
    in at least MIN_SYSTEMS_OF_A_KIND ring systems of the kind; each of its cells says whether it has enough molecules
    itself. The resampling units are the whole set's."""
    rows: dict[str, Any] = {}
    for row in sorted({_row_of(system_kind(s)) for m in molecules for s in m.systems}):
        members = [m for m in molecules if any(_row_of(system_kind(s)) == row for s in m.systems)]
        systems = {s for m in members for s in m.systems if _row_of(system_kind(s)) == row}
        tested = len(members) >= MIN_MOLECULES and len(systems) >= MIN_SYSTEMS_OF_A_KIND
        rows[row] = {"n_molecules": len(members), "n_systems": len(systems), "tested": tested,
                     "cells": {kind: cell(members, Group(KIND, kind), resampling) for kind in JUDGED} if tested else None}
    return rows
