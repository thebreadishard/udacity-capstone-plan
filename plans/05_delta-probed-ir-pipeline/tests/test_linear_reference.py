"""The linear bend's reference from the molecule (TASKS 349, `m05/internal_coords.py`): under `molecule` a linear centre's two B rows,
and the pair features, turn with the molecule; a molecule without a linear centre is built exactly as under `lab`.

On the frozen corpus: pyridine+CH3+ethynyl B_17f1611949 (no symmetry; its sign comes from the third moment) and phenylacetylene
A_a848c04a21 (C2v about the linear axis; the third moment is the geometry's small asymmetry). Phenanthrene has no linear centre."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest
from scipy.spatial.transform import Rotation

from pin_tools import M05, PIN_CORPUS

sys.path.insert(0, str(M05))
import e7_rungB_pairs as RB
import e7_t2_sqm as T2
import internal_coords as IC
import rungC_hybrid as RH

ETHYNYL_PYRIDINE = PIN_CORPUS / "molecules" / "B_17f1611949"
PHENYLACETYLENE = PIN_CORPUS / "molecules" / "A_a848c04a21"
PHENANTHRENE = PIN_CORPUS / "molecules" / "A_541c53d1a5"
LAB = IC.PrimitiveSettings()
MOLECULE = IC.PrimitiveSettings(linear_reference="molecule")
CANONICAL_MOLECULE = IC.PrimitiveSettings(angle_choice="canonical", dihedral_encoding="cos", linear_reference="molecule")
ROTATIONS = 4


def load(folder: Path) -> tuple[list[str], np.ndarray, np.ndarray]:
    g = json.loads((folder / "geometry.json").read_text(encoding="utf-8"))
    hessian = "hessian_b3lyp_analytic.npz" if (folder / "hessian_b3lyp_analytic.npz").is_file() else "hessian_b3lyp.npz"
    with np.load(folder / hessian) as z:
        H = np.asarray(z["H_projected"], float)
    return list(g["symbols"]), np.asarray(g["coords_bohr"], float), H


def rotated(coords: np.ndarray, H: np.ndarray, R: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    big = np.kron(np.eye(len(coords)), R)
    return coords @ R.T, big @ H @ big.T


def turned_rows(B: np.ndarray, R: np.ndarray) -> np.ndarray:
    """B's rows as they read in a frame turned by R: each atom's three columns turn with it."""
    return (B.reshape(len(B), -1, 3) @ R.T).reshape(B.shape)


def linear_rows(symbols: list[str], coords: np.ndarray, settings: IC.PrimitiveSettings) -> np.ndarray:
    _B, types = T2.internals(symbols, coords, settings)
    return np.array([t[0] == "linear" for t in types])


def pair_build(symbols: list[str], coords: np.ndarray, H: np.ndarray, settings: IC.PrimitiveSettings) -> tuple:
    B, _types = T2.internals(symbols, coords, settings)
    return RB.molecule_pairs(symbols, coords, T2.to_internal(H, B)[0], settings=settings)


@pytest.mark.parametrize("folder", [ETHYNYL_PYRIDINE, PHENYLACETYLENE], ids=["ethynylpyridine", "phenylacetylene"])
@pytest.mark.parametrize("settings", [MOLECULE, CANONICAL_MOLECULE], ids=["geometric", "canonical"])
def test_the_molecule_reference_turns_the_inputs_with_the_molecule(folder: Path, settings: IC.PrimitiveSettings) -> None:
    symbols, coords, H = load(folder)
    B, _ = T2.internals(symbols, coords, settings)
    feat = pair_build(symbols, coords, H, settings)[1]
    for R in Rotation.random(ROTATIONS, random_state=7).as_matrix():
        coords_r, H_r = rotated(coords, H, R)
        np.testing.assert_allclose(T2.internals(symbols, coords_r, settings)[0], turned_rows(B, R), atol=1e-10)
        np.testing.assert_allclose(pair_build(symbols, coords_r, H_r, settings)[1], feat, atol=1e-8)


def test_the_lab_reference_does_not_turn_with_the_molecule() -> None:
    """The defect the switch repairs, so that the test above proves something."""
    symbols, coords, _H = load(ETHYNYL_PYRIDINE)
    B, _ = T2.internals(symbols, coords, LAB)
    linear = linear_rows(symbols, coords, LAB)
    R = Rotation.random(random_state=7).as_matrix()
    gap = np.abs(T2.internals(symbols, coords @ R.T, LAB)[0] - turned_rows(B, R)).max(axis=1)
    assert linear.any()
    assert gap[linear].min() > 1e-2
    assert gap[~linear].max() < 1e-10


@pytest.mark.parametrize("folder", [ETHYNYL_PYRIDINE, PHENYLACETYLENE], ids=["ethynylpyridine", "phenylacetylene"])
def test_only_the_linear_rows_change(folder: Path) -> None:
    symbols, coords, _H = load(folder)
    linear = linear_rows(symbols, coords, LAB)
    B_lab, B_mol = T2.internals(symbols, coords, LAB)[0], T2.internals(symbols, coords, MOLECULE)[0]
    np.testing.assert_array_equal(B_mol[~linear], B_lab[~linear])
    assert not np.allclose(B_mol[linear], B_lab[linear])


@pytest.mark.parametrize("settings", [MOLECULE, CANONICAL_MOLECULE], ids=["geometric", "canonical"])
def test_without_a_linear_centre_nothing_changes(settings: IC.PrimitiveSettings) -> None:
    symbols, coords, H = load(PHENANTHRENE)
    lab = IC.PrimitiveSettings(angle_choice=settings.angle_choice, dihedral_encoding=settings.dihedral_encoding)
    for got, expected in zip(pair_build(symbols, coords, H, settings), pair_build(symbols, coords, H, lab), strict=True):
        np.testing.assert_array_equal(got, expected)
    for got, expected in zip(RH.primitive_parity(symbols, coords, settings), RH.primitive_parity(symbols, coords, lab), strict=True):
        np.testing.assert_array_equal(got, expected)


def test_the_parities_are_classified_with_the_mirrored_reference() -> None:
    """A reference that stayed put under the reflection would make a bend row neither even nor odd, which is refused."""
    symbols, coords, _H = load(ETHYNYL_PYRIDINE)
    odd, s = RH.primitive_parity(symbols, coords, MOLECULE)
    linear = linear_rows(symbols, coords, MOLECULE)
    lab_odd, lab_s = RH.primitive_parity(symbols, coords, LAB)
    np.testing.assert_array_equal(odd[~linear], lab_odd[~linear])
    np.testing.assert_array_equal(s[~linear], lab_s[~linear])
    assert sorted(odd[linear].tolist()) == [False, False, True, True]     # per centre one bend in the plane, one out


def test_the_linear_bends_sines_are_the_unmirrored_geometry_s() -> None:
    """The odd bends' sin(value) at the molecule's own geometry, with its own reference, not the mirrored one."""
    from geometric.internal import LinearAngle, PrimitiveInternalCoordinates
    from geometric.molecule import Molecule

    symbols, coords, _H = load(ETHYNYL_PYRIDINE)
    odd, s = RH.primitive_parity(symbols, coords, MOLECULE)
    mol = Molecule()
    mol.elem = [x.capitalize() for x in symbols]
    mol.xyzs = [coords * 0.529177210903]
    ic = PrimitiveInternalCoordinates(mol, build=True, connect=True, addcart=False)
    IC.set_linear_references(ic.Internals, coords, MOLECULE)
    for k, p in enumerate(ic.Internals):
        if isinstance(p, LinearAngle) and odd[k]:
            assert s[k] == pytest.approx(np.sin(p.value(coords.reshape(-1))), abs=1e-12)


@pytest.mark.parametrize("settings", [MOLECULE, CANONICAL_MOLECULE], ids=["geometric", "canonical"])
def test_the_parities_do_not_turn_with_the_molecule(settings: IC.PrimitiveSettings) -> None:
    symbols, coords, _H = load(ETHYNYL_PYRIDINE)
    odd, s = RH.primitive_parity(symbols, coords, settings)
    for R in Rotation.random(ROTATIONS, random_state=11).as_matrix():
        odd_r, s_r = RH.primitive_parity(symbols, coords @ R.T, settings)
        np.testing.assert_array_equal(odd_r, odd)
        np.testing.assert_allclose(s_r, s, atol=1e-10)


def axis_with(*others: tuple[float, float, float]) -> np.ndarray:
    """A linear centre 0–1–2 along z with the atoms `others` around it (bohr)."""
    return np.array([(0.0, 0.0, -2.0), (0.0, 0.0, 0.0), (0.0, 0.0, 2.0), *others])


def test_the_third_moment_sets_the_sign_and_turns_with_a_reflection() -> None:
    coords = axis_with((1.0, 0.0, 3.0), (-0.5, 0.0, 3.0))
    np.testing.assert_allclose(IC.linear_reference(coords, 0, 1, 2), [1.0, 0.0, 0.0], atol=1e-12)
    np.testing.assert_allclose(IC.linear_reference(coords * [-1.0, 1.0, 1.0], 0, 1, 2), [-1.0, 0.0, 0.0], atol=1e-12)


def test_at_a_symmetry_the_first_listed_atom_sets_the_sign() -> None:
    coords = axis_with((1.0, 0.0, 3.0), (-1.0, 0.0, -3.0))     # inversion through the centre: no third moment
    np.testing.assert_allclose(IC.linear_reference(coords, 0, 1, 2), [1.0, 0.0, 0.0], atol=1e-12)
    np.testing.assert_allclose(IC.linear_reference(coords[[0, 1, 2, 4, 3]], 0, 1, 2), [-1.0, 0.0, 0.0], atol=1e-12)


def test_atoms_symmetric_about_the_axis_are_refused() -> None:
    ring = [(np.cos(t), np.sin(t), 3.0) for t in 2 * np.pi * np.arange(3) / 3]
    with pytest.raises(ValueError, match="symmetric about its axis"):
        IC.linear_reference(axis_with(*ring), 0, 1, 2)


def test_a_linear_molecule_is_refused() -> None:
    with pytest.raises(ValueError, match="symmetric about its axis"):
        IC.linear_reference(axis_with((0.0, 0.0, 4.0)), 0, 1, 2)


def test_an_unknown_linear_reference_is_refused() -> None:
    with pytest.raises(ValueError, match="linear_reference"):
        IC.PrimitiveSettings(linear_reference="principal")
