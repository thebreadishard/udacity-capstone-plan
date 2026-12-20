"""The element slots of a primitive's feature vector (TASKS 457): the carried recipe's seven elements give the inputs they gave
before phosphorus could be asked for (pinned on three molecules of the pin corpus), and the phosphorus recipe adds one slot."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

from pin_tools import M05, PIN_CORPUS

sys.path.insert(0, str(M05))
import e7_rungB_pairs as RB
import e7_t2_sqm as T2
import internal_coords as IC
import learning_curve_layerA_v2_descriptors as LD
import rungC_equivariant as RC
import rungC_train as RT
from rungC_config import TrainConfig, config_from_argv

PIN = Path(__file__).resolve().parent / "data" / "feature_elements_pin.json"
# dibenzothiophene+CHO (S, O), acridine+Cl (N, Cl), naphthalene+NH2+CHO (N, O)
PINNED = ("A2_6868787d3d", "A2_233ec9a78f", "B_83267b6b89")
WITH_P = IC.PrimitiveSettings(phosphorus=True)
# the recipes whose inputs are pinned: the carried construction and v1.8's
RECIPES = {"carried": IC.CARRIED,
           "v1.8": IC.PrimitiveSettings(angle_choice="canonical_spatial", dihedral_encoding="cos", linear_reference="molecule",
                                        sign_free=True)}


def pair_features(mol_id: str, settings: IC.PrimitiveSettings) -> tuple[np.ndarray, np.ndarray]:
    """The pair classes and the pair feature array of a pin-corpus molecule under the given settings."""
    folder = PIN_CORPUS / "molecules" / mol_id
    geometry = json.loads((folder / "geometry.json").read_text(encoding="utf-8"))
    symbols, coords = geometry["symbols"], np.array(geometry["coords_bohr"], float)
    with np.load(folder / "hessian_b3lyp.npz") as z:
        H = np.array(z["H_projected"], float)
    B, _types = T2.internals(symbols, coords, settings)
    F_low, _ = T2.to_internal(H, B)
    _pairs, pair_feat, pair_class, _B = RB.molecule_pairs(symbols, coords, F_low, settings=settings)
    return np.asarray(pair_class), np.asarray(pair_feat)


def summary(array: np.ndarray) -> dict:
    """An array as its pin: the shape and every column's sum."""
    return {"shape": list(array.shape), "column_sums": np.asarray(array, float).sum(axis=0).tolist()}


@pytest.mark.parametrize("recipe", RECIPES)
@pytest.mark.parametrize("mol_id", PINNED)
def test_a_recipe_without_phosphorus_builds_the_inputs_it_built_before(mol_id: str, recipe: str) -> None:
    pinned = json.loads(PIN.read_text(encoding="utf-8"))[recipe][mol_id]
    for name, array in zip(("pair_classes", "pairs"), pair_features(mol_id, RECIPES[recipe]), strict=True):
        found = summary(array)
        assert found["shape"] == pinned[name]["shape"]
        np.testing.assert_allclose(found["column_sums"], pinned[name]["column_sums"], rtol=1e-9, atol=1e-9)


def methylphosphine() -> tuple[list[str], np.ndarray]:
    """CH3-PH2 in the corpus's upper-case symbols: a P-C bond of 1.86 A, longer than a fallback radius would bond."""
    angstrom = np.array([[0.0, 0.0, 0.0], [1.86, 0.0, 0.0], [-0.35, 1.37, 0.0], [-0.35, -0.45, 1.29],
                         [2.25, 1.02, 0.0], [2.25, -0.51, 0.88], [2.25, -0.51, -0.88]])
    return ["P", "C", "H", "H", "H", "H", "H"], angstrom / T2.BOHR2ANG


def phosphorus_pairs(settings: IC.PrimitiveSettings) -> np.ndarray:
    """Methylphosphine's pair features with a unit F_low."""
    symbols, coords = methylphosphine()
    B, _types = T2.internals(symbols, coords, settings)
    return np.asarray(RB.molecule_pairs(symbols, coords, np.eye(B.shape[0]), settings=settings)[1])


def test_the_phosphorus_recipe_adds_one_slot_and_leaves_the_others_where_they_were() -> None:
    assert WITH_P.feature_elements == (*IC.FEATURE_ELEMENTS, "P") and IC.CARRIED.feature_elements == IC.FEATURE_ELEMENTS
    width = RB.primitive_width(WITH_P)
    assert width == RB.primitive_width(IC.CARRIED) + 1
    assert RB.primitive_width(IC.PrimitiveSettings(dihedral_encoding="cossin", phosphorus=True)) == width + 1
    carried_classes, carried = pair_features(PINNED[0], IC.CARRIED)
    classes, with_slot = pair_features(PINNED[0], WITH_P)
    slot = len(RB.PRIM_CLASSES) + len(IC.FEATURE_ELEMENTS)
    assert np.array_equal(classes, carried_classes) and with_slot.shape[1] == carried.shape[1] + 2
    assert not with_slot[:, [slot, width + slot]].any()            # a molecule without phosphorus leaves both halves' slot empty
    assert np.array_equal(np.delete(with_slot, [slot, width + slot], axis=1), carried)


def test_a_phosphorus_atom_fills_its_slot_and_is_bonded_at_its_own_radius() -> None:
    symbols, coords = methylphosphine()
    assert LD.bond_graph(symbols, coords)[0] == {1, 2, 3}
    slot = len(RB.PRIM_CLASSES) + len(IC.FEATURE_ELEMENTS)
    assert phosphorus_pairs(WITH_P)[:, slot].sum() > 0


def test_the_carried_recipe_refuses_a_phosphorus_atom_and_names_the_switch() -> None:
    with pytest.raises(ValueError, match=r"an atom of element P: .* H, C, N, O, S, F, Cl \(--phosphorus"):
        phosphorus_pairs(IC.CARRIED)


def test_no_recipe_takes_an_element_it_has_no_slot_for() -> None:
    symbols, coords = methylphosphine()
    symbols[0] = "Si"
    B, _types = T2.internals(symbols, coords, WITH_P)
    with pytest.raises(ValueError, match="an atom of element Si"):
        RB.molecule_pairs(symbols, coords, np.eye(B.shape[0]), settings=WITH_P)


def test_the_command_line_sets_the_phosphorus_slot_and_needs_pair_features() -> None:
    hybrid = ["m", "o", "--head", "hybrid", "--aux", "pattern", "--pair-features"]
    assert config_from_argv([*hybrid, "--phosphorus"]).primitives == WITH_P
    assert config_from_argv(hybrid).primitives == IC.CARRIED
    with pytest.raises(ValueError, match="--phosphorus adds an element slot"):
        TrainConfig(molecules="m", out_prefix="o", phosphorus=True)


def test_a_record_carries_the_phosphorus_slot_and_an_older_record_has_none() -> None:
    record = RT.primitive_record(WITH_P)
    assert record == {"angle_choice": "geometric", "dihedral_encoding": "raw", "linear_reference": "lab", "sign_free": False,
                      "phosphorus": True}
    assert RT.record_primitives(record) == WITH_P
    older = {k: v for k, v in record.items() if k != "phosphorus"}
    assert RT.record_primitives(older) == IC.CARRIED and RT.record_primitives({}) == IC.CARRIED
    with pytest.raises(ValueError, match="without the other"):
        RT.record_primitives({"phosphorus": True})


def test_the_loader_and_the_entry_classes_know_phosphorus_and_refuse_what_they_do_not_know() -> None:
    symbols, coords = methylphosphine()
    assert RC.Z_OF["P"] == 15 and abs(RC.MASSES_AMU["P"] - 30.973762) < 1e-6
    assert RC.bond_graph(symbols, coords)[0] == {1, 2, 3}
    assert len(RC.hinge_classes(symbols, coords)) == len(symbols)
    diphosphane = {"Z": np.array([15, 15]), "pos": np.array([[0.0, 0.0, 0.0], [2.21 / T2.BOHR2ANG, 0.0, 0.0]])}
    assert RT.entry_classes(diphosphane).tolist() == [[0, 1], [1, 0]]          # a P-P bond of 2.21 A is a bonded pair
    with pytest.raises(ValueError, match="atomic number 14"):
        RT.entry_classes({"Z": np.array([14, 6]), "pos": np.zeros((2, 3))})
