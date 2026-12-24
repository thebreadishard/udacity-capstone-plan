"""The definitive split's read on made-up bands with the regime's edge cases (TASKS 455, 472): the range's two ends and
those of the range of 20 December, the line on the rounded number, a cell with too few molecules, a unit without a band, a
single unit, resampling by ring system against by molecule, a kind against its bands, the rows per kind of ring atoms and per
step of size. The interval function here is a stand-in that shows what it was handed."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

PLAN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLAN / "probes"))
import split_cells as SC  # noqa: E402

BENZENE, PYRIDINE, FURAN, THIOPHENE, OXAZOLE = "C1CCCCC1", "C1CCNCC1", "C1CCOC1", "C1CCSC1", "C1COCN1"
FOUR_POSITIONS = [3000.0, 1500.0, 800.0, 600.0]
FOUR_BANDS = ("CH-sp2-stretch", "CC-stretch", "CH-oop", "skeleton-bend")          # one band of each judged kind
FOUR_FAMILIES = ("CH-stretch", "ring-ip", "CH-oop", "other")
A_BAND_OF = {"ring-ip": "CC-stretch-CH-bend", "CH-stretch": "CH-sp2-stretch", "CH-oop": "CH-oop", "other": "other"}
RING_IP = SC.Group(SC.FAMILY, "ring-ip", SC.INSIDE_OF_20_DECEMBER)


def shown(parts, line):
    """A stand-in interval: the smallest and the largest rms of the units that have a band, and the number of units handed in
    in place of the share."""
    rms = [float(np.sqrt(np.mean(p**2))) for p in parts if p.size]
    return min(rms), max(rms), float(len(parts))


def molecule(name: str, errors, positions=None, family="ring-ip", systems=(BENZENE,), band=None) -> SC.MoleculeBands:
    """A molecule whose bands are of one family, or of the families given; each band's name follows its family unless given."""
    errors = np.asarray(errors, dtype=float)
    positions = np.full(errors.shape, 1000.0) if positions is None else np.asarray(positions, dtype=float)
    families = (family,) * len(errors) if isinstance(family, str) else tuple(family)
    bands = tuple(A_BAND_OF[f] for f in families) if band is None else ((band,) * len(errors) if isinstance(band, str) else tuple(band))
    return SC.MoleculeBands(name, errors, positions, families, bands, np.zeros(errors.shape, dtype=bool), tuple(systems), 6)


def full_set(n: int, error: float = 1.0, systems=(BENZENE,)) -> list[SC.MoleculeBands]:
    """n molecules with one band of each judged kind, which is also one of each family."""
    return [molecule(f"m{i}", [error] * 4, FOUR_POSITIONS, FOUR_FAMILIES, systems, FOUR_BANDS) for i in range(n)]


def resampling(molecules, unit=SC.BY_SYSTEM) -> SC.Resampling:
    return SC.Resampling(SC.resampling_units(molecules, unit), shown)


def fixed(top: float) -> SC.Interval:
    return lambda _parts, _line: (0.5, top, 1.0)


def test_the_registered_kinds_hold_every_band_once_and_judge_all_but_the_rest():
    assert SC.JUDGED == ("H-stretch", "stretch-bend", "out-of-plane", "skeleton")
    assert len(SC.BANDS) == len(set(SC.BANDS)) == 17 and SC.KIND_OF["other"] == "other"


def test_a_band_at_0_is_inside_and_one_at_4000_is_outside():
    mols = [molecule("m", [1.0, 2.0, 3.0, 4.0], [-0.01, 0.0, 3999.99, 4000.0], band="far-infrared")]
    r = resampling(mols)
    skeleton = SC.Group(SC.KIND, "skeleton")
    assert SC.cell(mols, skeleton, r)["n_modes"] == 2
    assert SC.cell(mols, skeleton, r)["rms_cm"] == round(float(np.sqrt((4 + 9) / 2)), 2)
    assert SC.cell(mols, SC.Group(SC.KIND, "skeleton", SC.OUTSIDE), r)["n_modes"] == 2
    assert SC.cell(mols, SC.Group(SC.KIND, "skeleton", SC.EVERYWHERE), r)["n_modes"] == 4
    with pytest.raises(ValueError, match="part of the spectrum 'nearby'"):
        SC.cell(mols, SC.Group(SC.KIND, "skeleton", "nearby"), r)


def test_the_range_of_20_december_holds_500_and_not_3400():
    mols = [molecule("m", [1.0, 2.0, 3.0, 4.0], [499.99, 500.0, 3399.99, 3400.0])]
    r = resampling(mols)
    assert SC.cell(mols, RING_IP, r)["n_modes"] == 2
    assert SC.cell(mols, RING_IP, r)["rms_cm"] == round(float(np.sqrt((4 + 9) / 2)), 2)
    assert SC.cell(mols, SC.Group(SC.FAMILY, "ring-ip"), r)["n_modes"] == 4          # all four lie in today's range


def test_the_cells_of_20_december_are_read_on_their_own_range():
    low = molecule("low", [20.0, 20.0], [450.0, 3450.0], ("ring-ip", "CH-stretch"), band=("skeleton-bend", "NH-OH-stretch"))
    mols = [*full_set(30), low]
    block = SC.read_set(mols, SC.Resampling(SC.resampling_units(mols, SC.BY_MOLECULE), fixed(1.5)))
    old = block["beside"]["as registered on 20 December"]
    assert old["verdict"] == SC.REACHED and old["cells"]["ring-ip"]["n_modes"] == old["cells"]["CH-stretch"]["n_modes"] == 30
    assert block["judged"]["H-stretch"]["n_modes"] == block["judged"]["skeleton"]["n_modes"] == 31     # today's range holds them
    assert block["judged"]["H-stretch"]["word"] == SC.NOT_REACHED


def test_a_kind_holds_the_bands_it_is_made_of_and_a_band_only_its_own():
    mols = [molecule("m", [1.0, 3.0, 5.0], band=("CC-stretch", "CO-stretch", "CH-oop"))]
    r = resampling(mols)
    assert SC.cell(mols, SC.Group(SC.KIND, "stretch-bend"), r)["n_modes"] == 2
    assert SC.cell(mols, SC.Group(SC.BAND, "CO-stretch"), r)["rms_cm"] == 3.0
    assert SC.cell(mols, SC.Group(SC.KIND, "out-of-plane"), r)["rms_cm"] == 5.0
    assert SC.cell(mols, SC.Group(SC.FAMILY, "ring-ip"), r)["n_modes"] == 3          # the family is its own level
    with pytest.raises(ValueError, match="level 'sort'"):
        SC.cell(mols, SC.Group("sort", "CC-stretch"), r)


def test_a_cell_without_a_band_has_counts_and_no_number():
    mols = [molecule("m", [1.0]), molecule("n", [1.0], systems=(PYRIDINE,))]
    assert SC.cell(mols, SC.Group(SC.KIND, "out-of-plane"), resampling(mols)) == {
        "rms_cm": None, "n_modes": 0, "n_molecules": 0, "enough_molecules": False, "n_units_with_a_band": 0, "n_units_resampled": 2,
        "interval_cm": None}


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
    by_system = SC.cell(mols, RING_IP, resampling(mols))
    assert (by_system["n_units_resampled"], by_system["n_units_with_a_band"], by_system["n_molecules"]) == (2, 2, 3)
    assert by_system["interval_cm"] == [round(float(np.sqrt(5.0)), 2), 5.0]       # benzene's two molecules are one unit
    assert by_system["share_of_resamples_within_line"] == 2.0
    by_molecule = SC.cell(mols, RING_IP, resampling(mols, SC.BY_MOLECULE))
    assert by_molecule["n_units_resampled"] == 3 and by_molecule["interval_cm"] == [1.0, 5.0]
    assert by_molecule["rms_cm"] == by_system["rms_cm"]                           # the rms does not depend on the unit


def test_a_unit_without_such_a_band_is_resampled_too_in_the_order_of_the_molecules():
    """aromir's interval is handed every molecule, one without a band of the kind included; so is this one, per unit."""
    mols = [molecule("c", [5.0], systems=(PYRIDINE,)), molecule("x", [9.0], [800.0], "CH-oop", (FURAN,)), molecule("a", [1.0])]
    handed = []

    def recording(parts, line):
        handed.append([p.tolist() for p in parts])
        return shown(parts, line)

    one = SC.cell(mols, SC.Group(SC.KIND, "stretch-bend"), SC.Resampling(SC.resampling_units(mols, SC.BY_SYSTEM), recording))
    assert handed == [[[5.0], [], [1.0]]]
    assert (one["n_units_resampled"], one["n_units_with_a_band"], one["n_molecules"]) == (3, 2, 2)


def test_a_single_unit_has_no_interval():
    mols = full_set(30)
    one = SC.cell(mols, SC.Group(SC.KIND, "stretch-bend"), resampling(mols))
    assert one["rms_cm"] == 1.0 and one["interval_cm"] is None and "share_of_resamples_within_line" not in one
    out = SC.verdict(SC.read_set(mols, resampling(mols))["judged"])
    assert out["verdict"] == SC.NOT_SHOWN
    assert out["deciding_cells"] == [f"{kind}: no interval, 1 resampling unit with such a band" for kind in SC.JUDGED]
    beside = [*mols, molecule("far", [1.0], [3600.0], "other", (PYRIDINE,))]              # a second unit without such a band
    one = SC.cell(beside, SC.Group(SC.KIND, "stretch-bend"), resampling(beside))
    assert (one["n_units_resampled"], one["n_units_with_a_band"], one["interval_cm"]) == (2, 1, None)


@pytest.mark.parametrize(("error", "top", "word", "deciding"), [
    (1.0, 1.5, SC.REACHED, []),
    (2.004, 2.004, SC.REACHED, []),                                    # 2.00 on two decimals is at the line, not above it
    (1.0, 2.006, SC.NOT_SHOWN, [f"{kind}: interval ends at 2.01" for kind in SC.JUDGED]),
    (2.006, 2.5, SC.NOT_REACHED, [f"{kind}: rms 2.01" for kind in SC.JUDGED]),
])
def test_the_rule_is_read_on_the_rounded_numbers(error, top, word, deciding):
    mols = full_set(30, error)
    block = SC.read_set(mols, SC.Resampling(SC.resampling_units(mols, SC.BY_MOLECULE), fixed(top)))
    assert SC.verdict(block["judged"]) == {"verdict": word, "verdict_on_tested_cells": word, "deciding_cells": deciding,
                                           "not_tested_cells": []}
    assert block["bands"]["CH-oop"]["word"] == word and block["bands"]["CH-oop"]["kind"] == "out-of-plane"
    assert block["bands"]["oop-deformation"]["word"] == SC.NOT_TESTED and block["bands"]["oop-deformation"]["n_modes"] == 0
    assert block["beside"]["as registered on 20 December"]["verdict"] == word          # three of the four bands: the old cells


def test_a_cell_above_the_line_decides_whatever_the_intervals_of_the_others():
    mols = [*full_set(30), molecule("bad", [9.0] * 40, [800.0] * 40, "CH-oop")]
    out = SC.verdict(SC.read_set(mols, SC.Resampling(SC.resampling_units(mols, SC.BY_MOLECULE), fixed(2.5)))["judged"])
    assert out["verdict"] == SC.NOT_REACHED and len(out["deciding_cells"]) == 1
    assert out["deciding_cells"][0].startswith("out-of-plane: rms ")


def test_a_band_above_the_line_does_not_decide_the_set_when_its_kind_is_at_the_line():
    """The set's verdict is on the kinds; a band's word stands beside it."""
    good = [molecule(f"g{i}", [1.0] * 4 + [1.0] * 8, [*FOUR_POSITIONS, *[1200.0] * 8], (*FOUR_FAMILIES, *["ring-ip"] * 8),
                     band=(*FOUR_BANDS, *["CC-stretch-CH-bend"] * 8)) for i in range(30)]
    carbonyl = [molecule(f"k{i}", [3.0], [1700.0], "other", band="CO-stretch") for i in range(30)]
    mols = [*good, *carbonyl]
    block = SC.read_set(mols, SC.Resampling(SC.resampling_units(mols, SC.BY_MOLECULE), fixed(1.9)))
    assert block["bands"]["CO-stretch"]["rms_cm"] == 3.0 and block["bands"]["CO-stretch"]["word"] == SC.NOT_REACHED
    assert block["judged"]["stretch-bend"]["rms_cm"] == round(float(np.sqrt((270 * 1.0 + 30 * 9.0) / 300)), 2) == 1.34
    assert SC.verdict(block["judged"])["verdict"] == SC.REACHED


def test_a_set_with_an_untested_cell_is_never_the_bare_word_reached():
    mols = [*full_set(29), molecule("x", [1.0] * 3, [3000.0, 1500.0, 600.0], ("CH-stretch", "ring-ip", "other"),
                                    band=("CH-sp2-stretch", "CC-stretch", "skeleton-bend"))]
    out = SC.verdict(SC.read_set(mols, SC.Resampling(SC.resampling_units(mols, SC.BY_MOLECULE), fixed(1.5)))["judged"])
    assert out == {"verdict": "REACHED; NOT TESTED: out-of-plane", "verdict_on_tested_cells": SC.REACHED, "deciding_cells": [],
                   "not_tested_cells": ["out-of-plane: 29 molecules with such a band, 30 needed"]}
    assert out["verdict"] != SC.REACHED
    none = full_set(29)
    out = SC.verdict(SC.read_set(none, resampling(none, SC.BY_MOLECULE))["judged"])
    assert out["verdict"] == out["verdict_on_tested_cells"] == SC.NOT_TESTED and len(out["not_tested_cells"]) == 4


def test_an_untested_cell_above_the_line_does_not_decide_and_is_named():
    mols = [molecule("bad", [9.0], [800.0], "CH-oop"),
            *(molecule(f"m{i}", [1.0] * 3, [3000.0, 1500.0, 600.0], ("CH-stretch", "ring-ip", "other"),
                       band=("CH-sp2-stretch", "CC-stretch", "skeleton-bend")) for i in range(30))]
    out = SC.verdict(SC.read_set(mols, SC.Resampling(SC.resampling_units(mols, SC.BY_MOLECULE), fixed(1.5)))["judged"])
    assert out["verdict"] == "REACHED; NOT TESTED: out-of-plane"
    assert out["not_tested_cells"] == ["out-of-plane: 1 molecules with such a band, 30 needed"]


def test_a_set_reports_what_is_beside_the_rule():
    mols = [*full_set(30), molecule("o", [1.0, 5.0, 7.0], [1000.0, 1000.0, 400.0], "other"), molecule("far", [1.0], [4100.0], "other")]
    mols[0] = SC.MoleculeBands(**(vars(mols[0]) | {"near_half": np.array([False, False, True, True])}))
    block = SC.read_set(mols, resampling(mols))
    assert block["n_molecules"] == 32 and block["n_units"] == 1
    assert block["molecules_without_a_band_in_the_range"] == ["far"]
    assert block["beside"]["kind other inside the range"]["n_modes"] == 3
    assert block["beside"]["kinds outside the range"]["other"]["n_modes"] == 1
    assert block["beside"][SC.FAMILIES_EVERYWHERE]["other"]["n_modes"] == 34         # the family: 30 skeleton bends are 'other' in it
    assert "other" not in block["bands"] and len(block["bands"]) == 16
    assert block["judged"]["skeleton"]["word"] == SC.NOT_SHOWN                       # one ring system: no interval
    assert block["beside"]["as registered on 20 December"]["other inside that range"]["n_modes"] == 32
    assert block["beside"]["as registered on 20 December"]["range_cm"] == [500.0, 3400.0]
    assert block["beside"]["share of bands within the line, inside the range"] == round(121 / 123, 3)
    assert block["beside"]["bands with an out-of-plane share near one half"] == 2
    with pytest.raises(ValueError, match="a set without molecules"):
        SC.read_set([], resampling([]))


def test_the_error_against_size_names_the_first_step_above_the_line():
    def sized(n_heavy: int, error: float, count: int) -> list[SC.MoleculeBands]:
        six = [molecule(f"s{n_heavy}_{i}", [error, 1.0], [1500.0, 800.0], ("ring-ip", "CH-oop"), band=("CC-stretch", "CH-oop"))
               for i in range(count)]
        return [SC.MoleculeBands(**(vars(m) | {"n_heavy": n_heavy})) for m in six]

    outside = molecule("far", [50.0], [4100.0], "other", band="CC-stretch")               # beyond the range: in no step's number
    lone = molecule("lone", [50.0], [3000.0], "CH-stretch")                               # one molecule with a C-H stretch
    mols = [*sized(25, 1.0, 3), *sized(29, 1.5, 2), *sized(30, 9.0, 4), *sized(36, 2.5, 5), *sized(41, 3.0, 5),
            SC.MoleculeBands(**(vars(outside) | {"n_heavy": 26})), SC.MoleculeBands(**(vars(lone) | {"n_heavy": 27}))]
    out = SC.size_rows(mols)
    assert list(out["steps"]) == ["25-29 heavy atoms", "30-34 heavy atoms", "35-39 heavy atoms", "40-44 heavy atoms"]
    first = out["steps"]["25-29 heavy atoms"]
    assert first["n_molecules"] == 7
    assert first["kinds"]["stretch-bend"] == {"rms_cm": round(float(np.sqrt((3 + 4.5) / 5)), 2), "n_modes": 5, "n_molecules": 5}
    assert first["kinds"]["H-stretch"] == {"rms_cm": None, "n_modes": 1, "n_molecules": 1}      # one molecule: no number
    assert out["steps"]["30-34 heavy atoms"]["kinds"]["stretch-bend"] == {"rms_cm": None, "n_modes": 4, "n_molecules": 4}
    assert out["steps"]["35-39 heavy atoms"]["kinds"]["H-stretch"] == {"rms_cm": None, "n_modes": 0, "n_molecules": 0}
    assert out["first_step_above_the_line"] == {"H-stretch": None, "stretch-bend": "35-39 heavy atoms", "out-of-plane": None,
                                                "skeleton": None}


def test_a_ring_systems_kind_is_its_ring_heteroatoms():
    assert [SC.system_kind(s) for s in (BENZENE, PYRIDINE, FURAN, THIOPHENE, OXAZOLE, "C1CCPCC1", "C1CC[Se]C1")] == [
        "carbon rings", "ring N", "ring O", "ring S", "ring NO", "ring P", "ring Se"]


def test_the_rows_per_kind_of_ring_atoms_need_thirty_molecules_in_five_systems():
    def four(name: str, error: float, systems) -> SC.MoleculeBands:
        return molecule(name, [error] * 4, FOUR_POSITIONS, FOUR_FAMILIES, systems, FOUR_BANDS)

    carbon = [four(f"c{i}", 1.0, (f"C1CCCCC1{'C' * (i % 5)}",)) for i in range(30)]
    few_systems = [four(f"n{i}", 1.0, (f"C1CCNCC1{'C' * (i % 4)}",)) for i in range(30)]
    chalcogen = ([four(f"o{i}", 2.0, (f"C1CCOC1{'C' * (i % 3)}",)) for i in range(15)]
                 + [four(f"s{i}", 2.0, (f"C1CCSC1{'C' * (i % 2)}", BENZENE)) for i in range(14)]
                 + [molecule("both", [2.0, 2.0], [3000.0, 1500.0], ("CH-stretch", "ring-ip"), (FURAN, THIOPHENE))])
    mols = [*carbon, *few_systems, *chalcogen, molecule("p", [1.0], systems=("C1CCPCC1",)), molecule("no", [1.0], systems=(OXAZOLE,))]
    rows = SC.ring_kind_rows(mols, resampling(mols))
    assert list(rows) == ["carbon rings", "ring N", "ring NO", "ring O or ring S", "ring P"]
    assert (rows["carbon rings"]["n_molecules"], rows["carbon rings"]["n_systems"], rows["carbon rings"]["tested"]) == (44, 5, True)
    assert rows["ring N"] == {"n_molecules": 30, "n_systems": 4, "tested": False, "cells": None}
    both = rows["ring O or ring S"]
    assert (both["n_molecules"], both["n_systems"], both["tested"]) == (30, 5, True)         # the molecule with both counts once
    assert list(both["cells"]) == list(SC.JUDGED)
    assert both["cells"]["stretch-bend"]["rms_cm"] == 2.0 and both["cells"]["stretch-bend"]["enough_molecules"]
    assert both["cells"]["out-of-plane"]["n_molecules"] == 29 and not both["cells"]["out-of-plane"]["enough_molecules"]
    assert rows["ring P"] == rows["ring NO"] == {"n_molecules": 1, "n_systems": 1, "tested": False, "cells": None}


def test_a_rows_cells_are_resampled_by_the_units_of_the_whole_set():
    """The units are the ones handed in, made on the whole set; a row does not work them out again on its own molecules."""
    mols = [molecule(f"c{i}", [1.0], systems=(f"C1CCCCC1{'C' * (i % 5)}",)) for i in range(40)]
    handed = SC.Resampling({m.name: f"unit {i % 7}" for i, m in enumerate(mols)}, shown)
    assert SC.ring_kind_rows(mols, handed)["carbon rings"]["cells"]["stretch-bend"]["n_units_resampled"] == 7
    assert SC.ring_kind_rows(mols, resampling(mols))["carbon rings"]["cells"]["stretch-bend"]["n_units_resampled"] == 5


@pytest.mark.parametrize(("change", "message"), [
    ({"family": ("ring-ip",)}, "do not have one length"),
    ({"band": ("CC-stretch",)}, "do not have one length"),
    ({"near_half": np.array([False])}, "do not have one length"),
    ({"error_cm": np.array([1.0, np.nan])}, "not finite"),
    ({"family": ("ring-ip", "wag")}, r"unknown kind of vibration \['wag'\]"),
    ({"band": ("CC-stretch", "ring-ip")}, r"unknown kind of vibration \['ring-ip'\]"),
    ({"systems": ()}, "its ring systems are"),
    ({"systems": (BENZENE, BENZENE)}, "its ring systems are"),
    ({"systems": ("",)}, "its ring systems are"),
    ({"n_heavy": 0}, "0 heavy atoms"),
])
def test_a_molecules_bands_are_checked_as_they_are_made(change, message):
    good = {"name": "m", "error_cm": np.array([1.0, 2.0]), "reference_cm": np.array([1000.0, 1100.0]),
            "family": ("ring-ip", "ring-ip"), "band": ("CC-stretch", "CC-stretch"), "near_half": np.array([False, True]),
            "systems": (BENZENE,), "n_heavy": 6}
    with pytest.raises(ValueError, match=message):
        SC.MoleculeBands(**(good | change))
