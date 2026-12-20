"""The definitive split's read on made-up bands with the regime's edge cases (TASKS 455): the range's two ends, the line on
the rounded number, a cell with too few molecules, resampling by ring system against by molecule, the rows per kind of ring
atoms. The interval function here is a stand-in that shows what it was handed."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

PLAN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLAN / "probes"))
import split_cells as SC  # noqa: E402

BENZENE, PYRIDINE, FURAN, THIOPHENE, OXAZOLE = "C1CCCCC1", "C1CCNCC1", "C1CCOC1", "C1CCSC1", "C1COCN1"


def shown(parts, line):
    """A stand-in interval: the smallest and the largest unit's rms, and the number of units in place of the share."""
    rms = [float(np.sqrt(np.mean(p**2))) for p in parts]
    return min(rms), max(rms), float(len(parts))


def molecule(name: str, errors, positions=None, family="ring-ip", systems=(BENZENE,)) -> SC.MoleculeBands:
    errors = np.asarray(errors, dtype=float)
    positions = np.full(errors.shape, 1000.0) if positions is None else np.asarray(positions, dtype=float)
    kinds = (family,) * len(errors) if isinstance(family, str) else tuple(family)
    return SC.MoleculeBands(name, errors, positions, kinds, tuple(systems))


def full_set(n: int, error: float = 1.0, systems=(BENZENE,)) -> list[SC.MoleculeBands]:
    """n molecules with one band of each judged kind inside the range."""
    return [molecule(f"m{i}", [error] * 3, [3000.0, 1500.0, 800.0], SC.JUDGED, systems) for i in range(n)]


def resampling(molecules, unit=SC.BY_SYSTEM) -> SC.Resampling:
    return SC.Resampling(SC.resampling_units(molecules, unit), shown)


def test_a_band_at_500_is_inside_and_one_at_3400_is_outside():
    mols = [molecule("m", [1.0, 2.0, 3.0, 4.0], [499.99, 500.0, 3399.99, 3400.0])]
    r = resampling(mols)
    assert SC.cell(mols, "ring-ip", "inside", r)["n_modes"] == 2
    assert SC.cell(mols, "ring-ip", "outside", r)["n_modes"] == 2
    assert SC.cell(mols, "ring-ip", "inside", r)["rms_cm"] == round(float(np.sqrt((4 + 9) / 2)), 2)
    assert SC.cell(mols, "ring-ip", "everywhere", r)["n_modes"] == 4


def test_a_cell_without_a_band_has_counts_and_no_number():
    mols = [molecule("m", [1.0])]
    assert SC.cell(mols, "CH-oop", "inside", resampling(mols)) == {"rms_cm": None, "n_modes": 0, "n_molecules": 0, "n_units": 0}


def test_a_molecule_with_two_systems_goes_with_the_one_fewer_molecules_hold():
    mols = [molecule("a", [1.0], systems=(BENZENE, PYRIDINE)), molecule("b", [1.0]), molecule("c", [1.0]),
            molecule("d", [1.0], systems=(PYRIDINE, FURAN))]
    assert SC.resampling_units(mols, SC.BY_SYSTEM) == {"a": PYRIDINE, "b": BENZENE, "c": BENZENE, "d": FURAN}
    tie = [molecule("a", [1.0], systems=(PYRIDINE, BENZENE))]
    assert SC.resampling_units(tie, SC.BY_SYSTEM) == {"a": BENZENE}          # equally many: the first by name
    assert SC.resampling_units(mols, SC.BY_MOLECULE) == {n: n for n in "abcd"}


def test_the_units_refuse_a_molecule_twice_and_an_unknown_unit():
    with pytest.raises(ValueError, match=r"in the set twice: \['a'\]"):
        SC.resampling_units([molecule("a", [1.0]), molecule("a", [2.0])], SC.BY_SYSTEM)
    with pytest.raises(ValueError, match="resampling unit 'scaffold'"):
        SC.resampling_units([molecule("a", [1.0])], "scaffold")


def test_the_interval_is_handed_whole_ring_systems_or_whole_molecules():
    mols = [molecule("a", [1.0, 1.0]), molecule("b", [3.0, 3.0]), molecule("c", [5.0], systems=(PYRIDINE,))]
    by_system = SC.cell(mols, "ring-ip", "inside", resampling(mols))
    assert by_system["n_units"] == 2 and by_system["n_molecules"] == 3
    assert by_system["interval_cm"] == [round(float(np.sqrt(5.0)), 2), 5.0]       # benzene's two molecules are one unit
    assert by_system["share_of_resamples_within_line"] == 2.0
    by_molecule = SC.cell(mols, "ring-ip", "inside", resampling(mols, SC.BY_MOLECULE))
    assert by_molecule["n_units"] == 3 and by_molecule["interval_cm"] == [1.0, 5.0]
    assert by_molecule["rms_cm"] == by_system["rms_cm"]                           # the rms does not depend on the unit


def test_the_order_of_the_molecules_does_not_change_a_cell():
    mols = [molecule("a", [1.0]), molecule("b", [3.0], systems=(PYRIDINE,)), molecule("c", [5.0], systems=(FURAN,))]
    seen = []

    def recording(parts, line):
        seen.append([float(p[0]) for p in parts])
        return shown(parts, line)

    for order in (mols, mols[::-1]):
        SC.cell(order, "ring-ip", "inside", SC.Resampling(SC.resampling_units(order, SC.BY_SYSTEM), recording))
    assert seen[0] == seen[1]


@pytest.mark.parametrize(("error", "top", "word", "deciding"), [
    (1.0, 1.5, SC.REACHED, []),
    (2.004, 2.004, SC.REACHED, []),                                    # 2.00 on two decimals is at the line, not above it
    (1.0, 2.006, SC.NOT_SHOWN, [f"{f}: interval ends at 2.01" for f in SC.JUDGED]),
    (2.006, 2.5, SC.NOT_REACHED, [f"{f}: rms 2.01" for f in SC.JUDGED]),
])
def test_the_rule_is_read_on_the_rounded_numbers(error, top, word, deciding):
    mols = full_set(30, error)
    block = SC.read_set(mols, SC.Resampling(SC.resampling_units(mols, SC.BY_MOLECULE), lambda _parts, _line: (0.5, top, 1.0)))
    assert SC.verdict(block) == {"verdict": word, "deciding_cells": deciding, "not_tested_cells": []}


def test_a_cell_above_the_line_decides_whatever_the_intervals_of_the_others():
    mols = [*full_set(30), molecule("bad", [9.0] * 40, [800.0] * 40, "CH-oop")]
    block = SC.read_set(mols, SC.Resampling(SC.resampling_units(mols, SC.BY_MOLECULE), lambda _parts, _line: (0.5, 2.5, 0.2)))
    out = SC.verdict(block)
    assert out["verdict"] == SC.NOT_REACHED and len(out["deciding_cells"]) == 1 and out["deciding_cells"][0].startswith("CH-oop: rms ")


def test_a_cell_with_fewer_than_thirty_molecules_is_not_tested_and_said_so():
    mols = [*full_set(29), molecule("x", [1.0, 1.0], [3000.0, 1500.0], ("CH-stretch", "ring-ip"))]
    out = SC.verdict(SC.read_set(mols, resampling(mols)))
    assert out == {"verdict": SC.REACHED, "deciding_cells": [], "not_tested_cells": ["CH-oop: 29 molecules with such a band, 30 needed"]}
    none = full_set(29)
    out = SC.verdict(SC.read_set(none, resampling(none)))
    assert out["verdict"] == SC.NOT_TESTED and len(out["not_tested_cells"]) == 3 and out["deciding_cells"] == []


def test_an_untested_cell_above_the_line_does_not_decide():
    mols = [molecule("bad", [9.0], [800.0], "CH-oop"),
            *(molecule(f"m{i}", [1.0, 1.0], [3000.0, 1500.0], ("CH-stretch", "ring-ip")) for i in range(30))]
    out = SC.verdict(SC.read_set(mols, resampling(mols)))
    assert out["verdict"] == SC.REACHED and out["not_tested_cells"] == ["CH-oop: 1 molecules with such a band, 30 needed"]


def test_a_set_reports_what_is_beside_the_rule():
    mols = [*full_set(30), molecule("o", [1.0, 5.0, 7.0], [1000.0, 1000.0, 400.0], "other")]
    block = SC.read_set(mols, resampling(mols))
    assert block["n_molecules"] == 31 and block["n_units"] == 1
    assert block["beside"]["other inside the range"]["n_modes"] == 2
    assert block["beside"]["outside the range"]["other"]["n_modes"] == 1
    assert block["beside"]["whole range"]["other"]["n_modes"] == 3
    assert block["beside"]["share of bands within the line, inside the range"] == round(91 / 92, 3)
    with pytest.raises(ValueError, match="a set without molecules"):
        SC.read_set([], resampling([]))


def test_a_ring_systems_kind_is_its_ring_heteroatoms():
    assert [SC.system_kind(s) for s in (BENZENE, PYRIDINE, FURAN, THIOPHENE, OXAZOLE, "C1CCPCC1", "C1CC[Se]C1")] == [
        "carbon rings", "ring N", "ring O", "ring S", "ring NO", "ring P", "ring Se"]


def test_the_rows_per_kind_of_ring_atoms_need_thirty_molecules_in_five_systems():
    carbon = [molecule(f"c{i}", [1.0] * 3, [3000.0, 1500.0, 800.0], SC.JUDGED, (f"C1CCCCC1{'C' * (i % 5)}",)) for i in range(30)]
    few_systems = [molecule(f"n{i}", [1.0] * 3, [3000.0, 1500.0, 800.0], SC.JUDGED, (f"C1CCNCC1{'C' * (i % 4)}",)) for i in range(30)]
    chalcogen = ([molecule(f"o{i}", [2.0] * 3, [3000.0, 1500.0, 800.0], SC.JUDGED, (f"C1CCOC1{'C' * (i % 3)}",)) for i in range(15)]
                 + [molecule(f"s{i}", [2.0] * 3, [3000.0, 1500.0, 800.0], SC.JUDGED, (f"C1CCSC1{'C' * (i % 2)}", BENZENE)) for i in range(15)])
    mols = carbon + few_systems + chalcogen + [molecule("p", [1.0], systems=("C1CCPCC1",))]
    rows = SC.ring_kind_rows(mols, resampling(mols))
    assert list(rows) == ["carbon rings", "ring N", "ring O or ring S", "ring P"]
    assert (rows["carbon rings"]["n_molecules"], rows["carbon rings"]["n_systems"], rows["carbon rings"]["tested"]) == (45, 5, True)
    assert rows["ring N"] == {"n_molecules": 30, "n_systems": 4, "tested": False, "cells": None}
    assert (rows["ring O or ring S"]["n_molecules"], rows["ring O or ring S"]["n_systems"]) == (30, 5)
    assert rows["ring O or ring S"]["cells"]["ring-ip"]["rms_cm"] == 2.0
    assert rows["ring P"] == {"n_molecules": 1, "n_systems": 1, "tested": False, "cells": None}


@pytest.mark.parametrize(("change", "message"), [
    ({"family": ("ring-ip",)}, "do not have one length"),
    ({"error_cm": np.array([1.0, np.nan])}, "not finite"),
    ({"family": ("ring-ip", "wag")}, r"unknown kind of vibration \['wag'\]"),
    ({"systems": ()}, "its ring systems are"),
    ({"systems": (BENZENE, BENZENE)}, "its ring systems are"),
    ({"systems": ("",)}, "its ring systems are"),
])
def test_a_molecules_bands_are_checked_as_they_are_made(change, message):
    good = {"name": "m", "error_cm": np.array([1.0, 2.0]), "reference_cm": np.array([1000.0, 1100.0]),
            "family": ("ring-ip", "ring-ip"), "systems": (BENZENE,)}
    with pytest.raises(ValueError, match=message):
        SC.MoleculeBands(**(good | change))
