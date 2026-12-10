"""v1.5's primitive switches (TASKS 149, `m05/internal_coords.py`): the canonical angle choice makes the primitives and the pair features
independent of the atom order, the cos encoding makes a dihedral's feature continuous across ±π, and the defaults are the carried recipe.

On the frozen corpus: B_0da4a5aea1 has no topological symmetry (every canonical rank distinct), so its canonical build is the same to the
last bit in every order. Phenanthrene (C2v; half of its 64 dihedrals at ±π) has symmetry-equivalent atoms, and the canonical tie-break can
pick a symmetry image: other primitive labels, the same features as a set — but only under `cos`, because a raw dihedral at ±π changes
sign between mirror images (1 Nov 2026: 12.6 = 4π in a sum feature)."""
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

ASYMMETRIC = PIN_CORPUS / "molecules" / "B_0da4a5aea1"
PHENANTHRENE = PIN_CORPUS / "molecules" / "A_541c53d1a5"
CANONICAL = IC.PrimitiveSettings(angle_choice="canonical")
CANONICAL_COS = IC.PrimitiveSettings(angle_choice="canonical", dihedral_encoding="cos")
NOISE_BOHR = 1e-4
ORDERS = 4


def load(folder: Path, hessian: str) -> tuple[list[str], np.ndarray, np.ndarray]:
    g = json.loads((folder / "geometry.json").read_text(encoding="utf-8"))
    with np.load(folder / hessian) as z:
        H = np.asarray(z["H_projected"], float)
    return list(g["symbols"]), np.asarray(g["coords_bohr"], float), H


@pytest.fixture(scope="module")
def asymmetric() -> tuple[list[str], np.ndarray, np.ndarray]:
    return load(ASYMMETRIC, "hessian_b3lyp.npz")


@pytest.fixture(scope="module")
def phenanthrene() -> tuple[list[str], np.ndarray, np.ndarray]:
    return load(PHENANTHRENE, "hessian_b3lyp_analytic.npz")


def pair_build(symbols: list[str], coords: np.ndarray, H: np.ndarray, settings: IC.PrimitiveSettings) -> tuple:
    B, _types = T2.internals(symbols, coords, settings)
    F_low, _ = T2.to_internal(H, B)
    return RB.molecule_pairs(symbols, coords, F_low, settings=settings)


def renumbered(symbols: list[str], coords: np.ndarray, H: np.ndarray, order: np.ndarray) -> tuple:
    cols = IC.cartesian_columns(order)
    return [symbols[k] for k in order], coords[order], H[np.ix_(cols, cols)]


def same(a: np.ndarray, b: np.ndarray) -> bool:
    return a.shape == b.shape and bool(np.allclose(a, b))


@pytest.mark.parametrize("field, value", [("angle_choice", "alphabetical"), ("dihedral_encoding", "sin")])
def test_an_unknown_setting_is_refused(field: str, value: str) -> None:
    with pytest.raises(ValueError, match=field):
        IC.PrimitiveSettings(**{field: value})


def test_the_defaults_are_the_carried_recipe() -> None:
    assert IC.PrimitiveSettings(angle_choice="geometric", dihedral_encoding="raw") == IC.CARRIED


@pytest.mark.parametrize("encoding, expected", [("raw", (3.0, 0.0)), ("cos", (np.cos(3.0), 0.0)), ("cossin", (np.cos(3.0), np.sin(3.0)))])
def test_torsion_values(encoding: str, expected: tuple[float, float]) -> None:
    assert IC.torsion_values(3.0, encoding) == pytest.approx(expected, abs=1e-15)


def test_without_symmetry_the_canonical_build_is_the_same_in_every_order(asymmetric) -> None:
    symbols, coords, H = asymmetric
    _pairs, feat, _cls, B = pair_build(symbols, coords, H, CANONICAL)
    carried = pair_build(symbols, coords, H, IC.CARRIED)[1]
    rng = np.random.default_rng(0)
    dx = rng.normal(size=coords.size)
    carried_differs = False
    for _ in range(ORDERS):
        order = rng.permutation(len(symbols))
        s2, c2, H2 = renumbered(symbols, coords, H, order)
        _p2, feat2, _c2, B2 = pair_build(s2, c2, H2, CANONICAL)
        np.testing.assert_allclose(feat2, feat, atol=1e-10)
        np.testing.assert_allclose(B2 @ dx[IC.cartesian_columns(order)], B @ dx, atol=1e-10)   # B's columns are in each input's order
        carried_differs |= not same(pair_build(s2, c2, H2, IC.CARRIED)[1], carried)
    assert carried_differs, "the carried construction should depend on the order here; the test would prove nothing"


def test_with_symmetry_canonical_and_cos_give_the_same_feature_set_in_every_order(phenanthrene) -> None:
    symbols, coords, H = phenanthrene
    feat = pair_build(symbols, coords, H, CANONICAL_COS)[1]
    rng = np.random.default_rng(0)
    for _ in range(ORDERS):
        feat2 = pair_build(*renumbered(symbols, coords, H, rng.permutation(len(symbols))), CANONICAL_COS)[1]
        assert feat2.shape == feat.shape
        np.testing.assert_allclose(np.sort(feat2, axis=0), np.sort(feat, axis=0), atol=1e-6)   # the geometry is C2v to ~1e-7 bohr


def twisted_diphenyl_ether() -> tuple[list[str], np.ndarray]:
    """Diphenyl ether embedded by RDKit without symmetry: each ring's two ortho carbons are equivalent in the graph, not in space."""
    from rdkit import Chem
    from rdkit.Chem import AllChem

    mol = Chem.AddHs(Chem.MolFromSmiles("c1ccc(Oc2ccccc2)cc1"))
    if AllChem.EmbedMolecule(mol, randomSeed=7) != 0:
        raise RuntimeError("RDKit could not embed diphenyl ether")
    coords = mol.GetConformer().GetPositions() / 0.529177210903
    return [a.GetSymbol().upper() for a in mol.GetAtoms()], coords


def test_the_spatial_order_lands_on_the_same_atoms_in_every_writing_where_the_canonical_one_does_not() -> None:
    symbols, coords = twisted_diphenyl_ether()
    spatial, canonical = IC.spatial_order(symbols, coords), IC.canonical_order(symbols, coords)
    rng = np.random.default_rng(0)
    canonical_moves = False
    for _ in range(3 * ORDERS):
        perm = rng.permutation(len(symbols))                   # written atom i is atom perm[i]
        s2, c2 = [symbols[k] for k in perm], coords[perm]
        np.testing.assert_array_equal(perm[IC.spatial_order(s2, c2)], spatial)
        canonical_moves |= not np.array_equal(perm[IC.canonical_order(s2, c2)], canonical)
    assert canonical_moves, "the canonical order should depend on the writing here; the test would prove nothing"


def test_the_spatial_choice_builds_the_same_b_in_every_writing() -> None:
    symbols, coords = twisted_diphenyl_ether()
    spatial = IC.PrimitiveSettings(angle_choice="canonical_spatial")
    B, _ = T2.internals(symbols, coords, spatial)
    dx = np.random.default_rng(1).normal(size=coords.size)
    for seed in range(ORDERS):
        order = np.random.default_rng(10 + seed).permutation(len(symbols))
        B2, _ = T2.internals([symbols[k] for k in order], coords[order], spatial)
        np.testing.assert_allclose(B2 @ dx[IC.cartesian_columns(order)], B @ dx, atol=1e-10)


def test_without_ties_the_spatial_order_is_the_canonical_one(asymmetric) -> None:
    symbols, coords, _H = asymmetric
    np.testing.assert_array_equal(IC.spatial_order(symbols, coords), IC.canonical_order(symbols, coords))


# master's canonical_order before the spatial choice existed (10 Dec 2026), pinned: v1.6 was trained on these orders
PINNED_CANONICAL = {"B_0da4a5aea1": [16, 13, 17, 18, 14, 19, 15, 0, 1, 8, 3, 9, 10, 4, 12, 6, 2, 7, 11, 5],
                    "A_fdc27f1bd1": [12, 17, 13, 21, 16, 18, 14, 20, 15, 19, 0, 7, 1, 11, 6, 8, 2, 10, 5, 9, 3, 4]}


@pytest.mark.parametrize("mol_id", sorted(PINNED_CANONICAL))
def test_the_canonical_order_is_the_pinned_one(mol_id: str) -> None:
    g = json.loads((PIN_CORPUS / "molecules" / mol_id / "geometry.json").read_text(encoding="utf-8"))
    coords = np.asarray(g["coords_bohr"], float)
    assert IC.canonical_order(g["symbols"], coords).tolist() == PINNED_CANONICAL[mol_id]
    assert IC.build_order(g["symbols"], coords, CANONICAL).tolist() == PINNED_CANONICAL[mol_id]
    assert IC.build_order(g["symbols"], coords, IC.CARRIED) is None


@pytest.mark.parametrize("mol_id", ["A_fdc27f1bd1", "B_410ac0fb2f"])
def test_another_writing_gives_a_symmetry_image_of_the_spatial_order(mol_id: str) -> None:
    """The atoms in spatial order sit at the same distances from each other in every writing (to the geometry's symmetry noise):
    the order is the stored one or its image under a symmetry. Breaking all ties at once fails here by 2–4 bohr (review, 10 Dec)."""
    g = json.loads((PIN_CORPUS / "molecules" / mol_id / "geometry.json").read_text(encoding="utf-8"))
    symbols, coords = list(g["symbols"]), np.asarray(g["coords_bohr"], float)
    D = np.linalg.norm(coords[:, None] - coords[None], axis=-1)
    ref = IC.spatial_order(symbols, coords)
    rng = np.random.default_rng(5)
    for _ in range(3 * ORDERS):
        perm = rng.permutation(len(symbols))
        o = perm[IC.spatial_order([symbols[k] for k in perm], coords[perm])]
        np.testing.assert_allclose(D[np.ix_(o, o)], D[np.ix_(ref, ref)], atol=1e-3)


@pytest.mark.parametrize("mol_id", ["A_fdc27f1bd1", "B_410ac0fb2f", "A_541c53d1a5"])
def test_a_rotation_and_a_reflection_leave_the_spatial_order_as_it_is(mol_id: str) -> None:
    g = json.loads((PIN_CORPUS / "molecules" / mol_id / "geometry.json").read_text(encoding="utf-8"))
    symbols, coords = list(g["symbols"]), np.asarray(g["coords_bohr"], float)
    ref = IC.spatial_order(symbols, coords)
    q, _r = np.linalg.qr(np.random.default_rng(2).normal(size=(3, 3)))
    for M in (q, q @ np.diag([1.0, 1.0, -1.0])):
        np.testing.assert_array_equal(IC.spatial_order(symbols, (coords - coords.mean(0)) @ M.T + 3.0), ref)


def exactly_d2_biphenyl() -> tuple[list[str], np.ndarray]:
    """The pin corpus's twisted biphenyl made exactly D2: centred on its principal axes, each atom averaged with its images under the
    three twofold axes (found by nearest atom), so that symmetric distances differ only by rounding."""
    g = json.loads((PIN_CORPUS / "molecules" / "A_fdc27f1bd1" / "geometry.json").read_text(encoding="utf-8"))
    symbols, x = list(g["symbols"]), np.asarray(g["coords_bohr"], float)
    x = x - x.mean(axis=0)
    _w, axes = np.linalg.eigh(x.T @ x)
    x = x @ axes
    ops = [np.diag(d) for d in ((1.0, 1.0, 1.0), (1.0, -1.0, -1.0), (-1.0, 1.0, -1.0), (-1.0, -1.0, 1.0))]
    images = [np.argmin(np.linalg.norm((x @ op)[:, None] - x[None], axis=-1), axis=1) for op in ops]
    if any(sorted(im.tolist()) != list(range(len(x))) for im in images):
        raise RuntimeError("biphenyl is not D2 to within an atom; the test geometry would not be symmetric")
    return symbols, np.mean([x[im] @ op for op, im in zip(ops, images, strict=True)], axis=0)


def test_an_exactly_symmetric_geometry_keeps_its_spatial_order_under_rotation_and_reflection() -> None:
    """Noise-free symmetry leaves distances of different parts equal but for rounding, which a rotation changes (review, 10 Dec)."""
    symbols, coords = exactly_d2_biphenyl()
    D = np.linalg.norm(coords[:, None] - coords[None], axis=-1)
    ref = IC.spatial_order(symbols, coords)
    rng = np.random.default_rng(4)
    for k in range(2 * ORDERS):
        q, _r = np.linalg.qr(rng.normal(size=(3, 3)))
        M = q if k % 2 else q @ np.diag([1.0, 1.0, -1.0])
        o = IC.spatial_order(symbols, coords @ M.T + 1.5)
        np.testing.assert_allclose(D[np.ix_(o, o)], D[np.ix_(ref, ref)], atol=1e-9)


def test_a_chain_of_near_equal_atoms_is_split_alike_in_every_writing() -> None:
    """Three atoms of one class at 1, 1 + 0.6 tol and 1 + 1.2 tol from a fourth: the ends differ by more than the tolerance, the
    neighbours by less. A tolerance compared pairwise splits them by the writing; the components keep them together in every one."""
    from itertools import permutations

    tol = IC.TIE_DISTANCE_BOHR
    D = np.full((4, 4), 5.0)
    np.fill_diagonal(D, 0.0)
    for i, d in enumerate((1.0, 1.0 + 0.6 * tol, 1.0 + 1.2 * tol)):
        D[i, 3] = D[3, i] = d
    for perm in permutations(range(4)):
        p = np.asarray(perm)
        labels = IC.refined_classes(np.array([0, 0, 0, 1])[p], D[np.ix_(p, p)])
        assert len({labels[k] for k in range(4) if p[k] < 3}) == 1


@pytest.mark.parametrize("mol_id", sorted(p.name for p in (PIN_CORPUS / "molecules").iterdir()))
def test_the_spatial_order_is_the_same_up_to_symmetry_on_every_pin_molecule(mol_id: str) -> None:
    g = json.loads((PIN_CORPUS / "molecules" / mol_id / "geometry.json").read_text(encoding="utf-8"))
    symbols, coords = list(g["symbols"]), np.asarray(g["coords_bohr"], float)
    D = np.linalg.norm(coords[:, None] - coords[None], axis=-1)
    ref = IC.spatial_order(symbols, coords)
    perm = np.random.default_rng(11).permutation(len(symbols))
    o = perm[IC.spatial_order([symbols[k] for k in perm], coords[perm])]
    np.testing.assert_allclose(D[np.ix_(o, o)], D[np.ix_(ref, ref)], atol=1e-2)


def test_with_symmetry_spatial_and_cos_give_the_same_feature_set_in_every_order(phenanthrene) -> None:
    """Phenanthrene is C2v: another writing may give the symmetry image of the primitive set, whose features are the same set."""
    symbols, coords, H = phenanthrene
    spatial_cos = IC.PrimitiveSettings(angle_choice="canonical_spatial", dihedral_encoding="cos")
    feat = pair_build(symbols, coords, H, spatial_cos)[1]
    rng = np.random.default_rng(3)
    for _ in range(ORDERS):
        feat2 = pair_build(*renumbered(symbols, coords, H, rng.permutation(len(symbols))), spatial_cos)[1]
        assert feat2.shape == feat.shape
        np.testing.assert_allclose(np.sort(feat2, axis=0), np.sort(feat, axis=0), atol=1e-6)


def test_ties_within_the_distance_tolerance_stay_tied() -> None:
    classes = np.array([0, 0, 1])
    distances = np.array([[0.0, 2.0, 1.0], [2.0, 0.0, 1.0 + IC.TIE_DISTANCE_BOHR / 2], [1.0, 1.0 + IC.TIE_DISTANCE_BOHR / 2, 0.0]])
    assert IC.split_by_distances(classes, distances).tolist() == [0, 0, 1]
    np.testing.assert_array_equal(IC.refined_classes(classes, distances), [0, 0, 1])
    distances[1, 2] = distances[2, 1] = 1.0 + 2 * IC.TIE_DISTANCE_BOHR
    np.testing.assert_array_equal(IC.refined_classes(classes, distances), [0, 1, 2])


@pytest.mark.parametrize("folder", [ASYMMETRIC, PHENANTHRENE], ids=["asymmetric", "phenanthrene"])
def test_the_loader_and_the_pair_builder_agree_under_the_canonical_choice(folder: Path) -> None:
    symbols, coords, H = load(folder, "hessian_b3lyp_analytic.npz" if folder == PHENANTHRENE else "hessian_b3lyp.npz")
    B_loader, _ = T2.internals(symbols, coords, CANONICAL)
    np.testing.assert_allclose(pair_build(symbols, coords, H, CANONICAL)[3], B_loader, atol=1e-8)   # the trainer's _checked_pairs bound


def test_cos_keeps_the_dihedral_features_continuous_across_the_wrap(phenanthrene) -> None:
    symbols, coords, H = phenanthrene
    noisy = coords + np.random.default_rng(1).normal(0.0, NOISE_BOHR, coords.shape)
    jumps = {}
    for encoding in ("raw", "cos"):
        settings = IC.PrimitiveSettings(dihedral_encoding=encoding)
        f0, f1 = pair_build(symbols, coords, H, settings)[1], pair_build(symbols, noisy, H, settings)[1]
        jumps[encoding] = float(np.max(np.abs(f1 - f0)))
    assert jumps["raw"] > 6.0, jumps     # a dihedral at ±π changed side: 2π in its sum and difference features
    assert jumps["cos"] < 1e-2, jumps


def test_cossin_adds_one_slot_to_each_primitive(phenanthrene) -> None:
    symbols, coords, H = phenanthrene
    widths = {e: pair_build(symbols, coords, H, IC.PrimitiveSettings(dihedral_encoding=e))[1].shape[1] for e in IC.DIHEDRAL_ENCODINGS}
    assert widths["cos"] == widths["raw"]
    assert widths["cossin"] == widths["raw"] + 2     # the sum and the difference of the two primitive vectors
