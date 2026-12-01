"""The cation-anchor proposal: sizes, the symmetry rule on constructed geometries, the price's scaling, the choice per kind, the
pool's exclusions and where a neutral's geometry is found."""
from __future__ import annotations

import csv
import io
import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "probes"))
import cation_anchor_selection as S

RULE = S.Rule()
Geometry = tuple[list[str], np.ndarray]


@pytest.mark.parametrize(("smiles", "atoms", "functions"), [("c1ccccc1", 12, 114), ("c1ccncc1", 11, 109), ("c1ccsc1", 9, 94), ("Cc1ccco1", 12, 114)])
def test_sizes_count_hydrogens_and_ccpvdz_functions(smiles: str, atoms: int, functions: int) -> None:
    assert S.sizes(smiles) == (atoms, functions)


def test_an_element_without_a_function_count_is_refused() -> None:
    with pytest.raises(ValueError, match="no cc-pVDZ function count"):
        S.sizes("Fc1ccccc1")


def test_an_unreadable_smiles_is_refused() -> None:
    with pytest.raises(ValueError, match="not a readable SMILES"):
        S.sizes("c1ccc")


# ---- geometries with a known point group, built from their symmetry

def ring(radius: float, n: int, phase: float = 0.0) -> np.ndarray:
    angles = phase + 2 * math.pi * np.arange(n) / n
    return np.column_stack([radius * np.cos(angles), radius * np.sin(angles), np.zeros(n)])


def benzene() -> Geometry:                                                    # D6h
    return ["C"] * 6 + ["H"] * 6, np.vstack([ring(2.64, 6), ring(4.69, 6)])


def mirrored(quadrant: list[tuple[str, float, float]]) -> Geometry:
    """A planar D2h molecule from the atoms of one quadrant (an atom on an axis is not doubled)."""
    atoms = {(s, sx * x, sy * y) for s, x, y in quadrant for sx in (1, -1) for sy in (1, -1)}
    ordered = sorted(atoms)
    return [a[0] for a in ordered], np.array([[a[1], a[2], 0.0] for a in ordered])


def naphthalene() -> Geometry:                                                # D2h
    return mirrored([("C", 0.0, 1.33), ("C", 2.34, 2.65), ("C", 4.59, 1.34), ("H", 2.34, 4.71), ("H", 6.37, 2.36)])


def biphenyl(twist_degrees: float = 40.0) -> Geometry:                        # D2 when twisted
    symbols, rows = [], []
    for side, twist in ((1, +twist_degrees / 2), (-1, -twist_degrees / 2)):
        c, s = math.cos(math.radians(twist)), math.sin(math.radians(twist))
        for k in range(6):
            angle = math.pi + 2 * math.pi * k / 6                             # atom 0 points at the other ring
            for symbol, radius in (("C", 2.64), ("H", 4.69)):
                if symbol == "H" and k == 0:
                    continue
                x, y = 4.05 + radius * math.cos(angle), radius * math.sin(angle)
                symbols.append(symbol)
                rows.append([side * x, y * c, side * y * s])
    return symbols, np.array(rows)


def allene() -> Geometry:                                                     # D2d: an S4 axis, no C3
    return ["C", "C", "C", "H", "H", "H", "H"], np.array([[0, 0, 0], [0, 0, 2.47], [0, 0, -2.47], [1.75, 0, 3.53], [-1.75, 0, 3.53],
                                                          [0, 1.75, -3.53], [0, -1.75, -3.53]], float)


def methane() -> Geometry:                                                    # Td
    return ["C", "H", "H", "H", "H"], np.array([[0, 0, 0], [1.19, 1.19, 1.19], [-1.19, -1.19, 1.19], [-1.19, 1.19, -1.19], [1.19, -1.19, -1.19]], float)


def acetylene() -> Geometry:                                                  # linear
    return ["C", "C", "H", "H"], np.array([[0, 0, 1.14], [0, 0, -1.14], [0, 0, 3.15], [0, 0, -3.15]], float)


def water() -> Geometry:                                                      # C2v
    return ["O", "H", "H"], np.array([[0.0, 0.0, 0.2217], [0.0, 1.4309, -0.8867], [0.0, -1.4309, -0.8867]])


@pytest.mark.parametrize(("geometry", "degenerate"), [
    (benzene(), True), (methane(), True), (allene(), True), (acetylene(), True),
    (naphthalene(), False), (biphenyl(), False), (biphenyl(0.0), False), (water(), False),
], ids=["benzene D6h", "methane Td", "allene D2d", "acetylene linear", "naphthalene D2h", "biphenyl D2", "planar biphenyl D2h", "water C2v"])
def test_degenerate_species_are_found_from_the_geometry(geometry: Geometry, degenerate: bool) -> None:
    assert S.degenerate_symmetry(*geometry) is degenerate


def test_a_benzene_distorted_beyond_the_tolerance_is_no_longer_degenerate() -> None:
    symbols, coords = benzene()
    coords[0, 0] += 0.2                                                       # one carbon pulled out by 0.2 bohr: C2v
    assert S.degenerate_symmetry(symbols, coords) is False


def test_an_error_that_is_not_linearity_is_not_swallowed(monkeypatch: pytest.MonkeyPatch) -> None:
    def broken(symbols: list[str], coords: np.ndarray) -> list:
        raise ValueError("something else")

    monkeypatch.setattr(S, "point_group_ops", broken)
    with pytest.raises(ValueError, match="something else"):
        S.degenerate_symmetry(*water())


@pytest.mark.parametrize(("permutation", "order"), [((0, 1, 2), 1), ((1, 0, 2), 2), ((1, 2, 0), 3), ((1, 0, 3, 4, 2), 6)])
def test_the_order_of_a_permutation(permutation: tuple[int, ...], order: int) -> None:
    assert S._order(permutation) == order


# ---- the price

def test_the_reference_molecule_costs_its_measured_gradient_times_its_count() -> None:
    row = S.Cation("k", "benzene", "c1ccccc1", "x", 12, 114).priced(RULE)
    assert row["gradients"] == 72
    assert row["hours_python"] == round(72 * 7017 / 3600)
    assert row["hours_c"] == round(72 * 7017 / 3600 / 14)


def test_the_price_follows_the_power_law() -> None:
    assert S.Cation("k", "n", "s", "x", 12, 228).priced(RULE)["hours_python"] == pytest.approx(2 ** 7 * 72 * 7017 / 3600, rel=1e-3)


@pytest.mark.parametrize("bad", [dict(per_kind=0), dict(per_kind=2.5), dict(per_kind=True), dict(reference_seconds=0.0), dict(exponent=-1.0),
                                 dict(c_factor=float("nan"))])
def test_a_rule_is_checked_when_built(bad: dict[str, float]) -> None:
    with pytest.raises(ValueError, match="selection rule"):
        S.Rule(**bad)


# ---- the choice and the pool

def cation(kind: str, name: str, functions: int, atoms: int = 10) -> S.Cation:
    return S.Cation(kind, name, name, "src", atoms, functions)


def test_the_cheapest_of_every_kind_are_chosen_and_ties_repeat() -> None:
    cations = [cation("a", "a3", 130), cation("a", "a1", 100), cation("a", "a2", 100, atoms=9), cation("b", "b1", 300), cation("a", "a4", 140)]
    chosen = S.choose(cations, S.Rule(per_kind=3))
    assert [c.name for c in chosen] == ["a2", "a1", "a3", "b1"]
    assert S.choose(list(reversed(cations)), S.Rule(per_kind=3)) == chosen


def test_the_pool_keeps_one_per_molecule_and_names_why_the_others_are_out() -> None:
    entries = [
        S.Entry("P3c_1", "naphthalene", "c1ccc2ccccc2c1", naphthalene()),
        S.Entry("L_2", "naphthalene again", "c1ccc2c(c1)cccc2", naphthalene()),
        S.Entry("L_3", "benzene", "c1ccccc1", benzene()),
        S.Entry("L_4", "benzene again", "C1=CC=CC=C1", benzene()),          # a repeat of a molecule that is out counts as a repeat
        S.Entry("L_5", "fluorobenzene", "Fc1ccccc1", water()),
        S.Entry("L_6", "biphenyl", "c1ccc(-c2ccccc2)cc1", biphenyl()),
        S.Entry("L_7", "pyridine", "c1ccncc1", None),
    ]
    kept, out = S.pool(entries)
    assert [(c.name, c.source, c.kind) for c in kept] == [("naphthalene", "P3c_1", "aromatic hydrocarbon"), ("biphenyl", "L_6", "aromatic hydrocarbon")]
    assert out == {S.TWICE: 2, S.OUT_OF_SCOPE: 1, S.NO_GEOMETRY: 1, S.DEGENERATE: 1}
    assert kept[0].neutral_smiles == "c1ccc2ccccc2c1"


# ---- where the entries come from

def store(corpus: Path, relative: str, geometry: Geometry) -> None:
    path = corpus / relative / "geometry.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"symbols": geometry[0], "coords_bohr": geometry[1].tolist()}), encoding="utf-8")


def test_a_geometry_is_found_merged_or_in_a_shard_and_missing_is_none(tmp_path: Path) -> None:
    store(tmp_path, "molecules/A_aa", water())
    store(tmp_path, "shards_x/run1/B_bb", benzene())
    assert S.geometry_of(["A_aa"], tmp_path)[0] == ["O", "H", "H"]
    assert S.geometry_of(["B_zz", "B_bb"], tmp_path)[1].shape == (12, 3)
    assert S.geometry_of(["B_zz"], tmp_path) is None


def test_done_cations_come_with_their_neutrals_smiles_and_geometry_and_an_orphan_is_refused(tmp_path: Path) -> None:
    store(tmp_path, "molecules/B_aa", water())
    manifest = {
        "A_aa": dict(layer="A", status="done", smiles="c1ccncc1", name="pyridine"),
        "B_aa": dict(layer="B", status="done", smiles="c1ccncc1", name="pyridine"),      # the same molecule in a second layer, with the geometry
        "P3c_aa": dict(layer="P3c", status="done", smiles="", name=""),
        "A_bb": dict(layer="A", status="done", smiles="c1ccoc1", name="furan"),
        "P3c_bb": dict(layer="P3c", status="pending", smiles="", name=""),
    }
    (entry,) = S.done_cations(manifest, tmp_path)
    assert (entry.source, entry.name, entry.smiles) == ("P3c_aa", "pyridine", "c1ccncc1")
    assert entry.geometry[0] == ["O", "H", "H"]
    manifest["P3c_cc"] = dict(layer="P3c", status="done", smiles="", name="")
    with pytest.raises(ValueError, match="P3c_cc is done and has no neutral row"):
        S.done_cations(manifest, tmp_path)


def test_the_list_file_and_the_written_table(tmp_path: Path) -> None:
    listed = tmp_path / "cation_list.csv"
    listed.write_text('id,parent_id,name,parent_smiles\nP3c_1,A_1,"dibenz[a,h]anthracene",c1ccc2c(c1)ccc1cc3c(ccc4ccccc43)cc12\n', encoding="utf-8")
    (entry,) = S.listed_cations(listed, tmp_path)
    assert (entry.source, entry.name, entry.geometry) == ("P3c_1", "dibenz[a,h]anthracene", None)
    chosen = [cation("a", "a, with a comma", 114, atoms=12)]
    rows = list(csv.DictReader(io.StringIO(S.csv_text(chosen, RULE))))
    assert tuple(rows[0]) == S.COLUMNS
    assert rows[0]["name"] == "a, with a comma"
    assert rows[0]["hours_python"] == "140"
    text = S.report(chosen, 5, {"a reason": 2}, RULE)
    assert "1 cations, the 3 with the fewest" in text
    assert "2 — a reason" in text
    assert "| a | a, with a comma | 12 | 114 | 72 | 140 | 10 |" in text


def test_an_existing_selection_is_never_overwritten(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (tmp_path / S.REPORT_NAME).write_text("kept", encoding="utf-8")
    with pytest.raises(SystemExit):
        S.main(["--list-csv", str(tmp_path / "none.csv"), "--out-dir", str(tmp_path)])
    assert "already holds a selection" in capsys.readouterr().err
    assert (tmp_path / S.REPORT_NAME).read_text(encoding="utf-8") == "kept"
