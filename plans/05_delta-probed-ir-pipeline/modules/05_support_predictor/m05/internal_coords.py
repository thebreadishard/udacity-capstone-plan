"""How the redundant primitive internal coordinates are built and encoded, independent of how the molecule was written (TASKS 149).

geomeTRIC's `PrimitiveInternalCoordinates` keeps, at a planar centre with three neighbours, two of the three angles and an out-of-plane
coordinate, and which angle it drops follows the atom numbers (the first planar permutation of the neighbours in index order). Two
writings of one molecule therefore get different primitive sets: on phenanthrene 2–3 angles (30 Oct 2026). The `canonical` angle choice
builds the primitives on the atoms in a canonical order and maps the result back to the input order, so that every writing gets the same
set. Separately, a dihedral's value (geomeTRIC's arctan2, in (−π, π]) jumps by 2π where a planar molecule's dihedral sits at ±π (half
of phenanthrene's 64); the `cos` encoding gives a dihedral cos φ instead of φ, and `cossin` adds sin φ in a slot of its own. sin φ, like
φ itself, changes sign under a reflection (TASKS 52: the head predicts from invariants), so `cos` alone keeps the features
reflection-even; for a planar molecule cos φ = ±1 says everything and sin φ is noise around zero. Out-of-plane values keep their raw
value: they sit near 0 (none within 0.1 rad of ±π on benzene or phenanthrene, 1 Nov 2026), where the raw value is smooth and cos would
flatten its first-order change.

The two belong together. For a molecule with symmetry-equivalent atoms (benzene, phenanthrene) the canonical ranks tie and the
tie-break follows the input order, so another order can give a symmetry image of the primitive set: other labels, the same features
as a set. A raw dihedral at ±π changes sign between mirror images (phenanthrene: 4π in a sum feature, 1 Nov 2026); under `cos` the
image's features equal the original's (`tests/test_internal_coords.py`, `probes/v15_feature_order_check.py`).

A linear centre a–b–c gets two `LinearAngle` bends, whose axes geomeTRIC builds from a reference vector: the lab axis least
parallel to a–c. Their B rows, and every F_low entry with them, therefore turn with the molecule's orientation (TASKS 287:
diphenylacetylene's bands moved 11.20 cm⁻¹ under rotation). The `molecule` linear reference takes the vector from the atoms around
the centre instead (`linear_reference`); a molecule without a linear centre is built exactly as before.

The defaults (`geometric`, `raw`, `lab`) are the carried recipe (v1.3); `canonical` with `cos` is v1.5's candidate.
"""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
from learning_curve_layerA_v2_descriptors import bond_graph

ANGLE_CHOICES: tuple[str, ...] = ("geometric", "canonical")
DIHEDRAL_ENCODINGS: tuple[str, ...] = ("raw", "cos", "cossin")
LINEAR_REFERENCES: tuple[str, ...] = ("lab", "molecule")
# a distortion turns the axis by about its size over the gap: below 1e-2 (an allene's 4e-4) the axis would jump between near-identical
# geometries, so such a centre is refused; the corpus's smallest relative gap is 0.43 (06 Dec 2026)
AXIS_GAP = 1e-2
# above rotation rounding (1e-15); the corpus's smallest relative third moment, 9e-7, is a near-symmetry's optimiser noise: there the
# sign follows the noise and a new optimisation can turn both bends' rows, a sign gauge the head must be covariant under (TASKS 349 step 2)
SIGN_TIE = 1e-9
# B's singular values, as a share of the largest (TASKS 236; aromir `network.primitives`, the same three limits): value 3N - 6 must lie
# above SMALLEST_REAL (9.4e-3 at the least over the 1,362 corpus molecules, pin of 8 Dec 2026; residue is 1e-15); value 3N - 5 at or
# below LARGEST_NULL (corpus below 4e-15 but
# diphenylacetylene's 3.5e-8, a rotation that a bent linear angle's rows let in) and at or below LARGEST_NULL_OF_REAL of value 3N - 6
# (the error of dropping that rotation follows the ratio: 0.064 at most up to 60 atoms, 1,2-bis(phenylethynyl)benzene in aromir's scan)
SMALLEST_REAL = 1e-6
LARGEST_NULL = 1e-3
LARGEST_NULL_OF_REAL = 0.1
N_RIGID_MOTIONS = 6


@dataclass(frozen=True)
class PrimitiveSettings:
    """How the primitives are built and how a torsion's value enters the features; refused when unknown, before anything is built."""

    angle_choice: str = "geometric"
    dihedral_encoding: str = "raw"
    linear_reference: str = "lab"
    sign_free: bool = False   # rung B's pair features: signed values, and a sign pair's F_ij, as magnitudes (the sign carrier, TASKS 349)

    def __post_init__(self) -> None:
        if self.angle_choice not in ANGLE_CHOICES:
            raise ValueError(f"angle_choice must be one of {ANGLE_CHOICES}, got {self.angle_choice!r}")
        if self.dihedral_encoding not in DIHEDRAL_ENCODINGS:
            raise ValueError(f"dihedral_encoding must be one of {DIHEDRAL_ENCODINGS}, got {self.dihedral_encoding!r}")
        if self.linear_reference not in LINEAR_REFERENCES:
            raise ValueError(f"linear_reference must be one of {LINEAR_REFERENCES}, got {self.linear_reference!r}")
        if self.sign_free and self.dihedral_encoding != "cos":
            raise ValueError(f"sign_free needs dihedral_encoding 'cos' (the only sign-free one), got {self.dihedral_encoding!r}")


CARRIED = PrimitiveSettings()   # v1.3's construction and encoding


def pseudo_inverse(B: np.ndarray) -> np.ndarray:
    """B⁺ (3N, K) of a non-linear molecule's Wilson B (K, 3N) from exactly its 3N − 6 largest singular values.

    numpy's default cutoff (1e-15 of the largest value) lies inside the rounding residue of B's six null values: one LAPACK build returns
    9e-16 and drops it, another 7e-15 and keeps it, and B⁺ reaches 1e13 (TASKS 236). The count is known, so the count decides, and the
    values on either side of it are checked against where they belong. The arithmetic is numpy's own pinv with the cut placed by the
    count, so B⁺ is bit-identical to `np.linalg.pinv(B)` wherever that keeps 3N − 6 values; aromir's port agrees to rounding."""
    n_primitives, n_cartesian = B.shape
    n_internal = n_cartesian - N_RIGID_MOTIONS
    if n_internal < 1 or n_primitives < n_internal:
        raise ValueError(f"{n_primitives} primitives on {n_cartesian} Cartesian coordinates span fewer than 3N − 6 = {n_internal} directions")
    if not np.isfinite(B).all() or not B.any():
        raise ValueError("the Wilson B matrix is zero or not finite")
    left, values, right_t = np.linalg.svd(B, full_matrices=False)
    if values[n_internal - 1] <= SMALLEST_REAL * values[0]:
        raise ValueError(f"the primitives span fewer than 3N − 6 = {n_internal} directions: singular value {n_internal} of B is "
                         f"{values[n_internal - 1]:.1e}, the largest {values[0]:.1e}")
    if len(values) > n_internal:
        null = values[n_internal]
        if null > LARGEST_NULL * values[0]:
            raise ValueError(f"the primitives span more than 3N − 6 = {n_internal} directions: singular value {n_internal + 1} of B is "
                             f"{null:.1e}, the largest {values[0]:.1e}; a linear molecule, or a linear group bent by more than about 6°")
        if null > LARGEST_NULL_OF_REAL * values[n_internal - 1]:
            raise ValueError(f"singular values {n_internal} and {n_internal + 1} of B, {values[n_internal - 1]:.1e} and {null:.1e}, are "
                             "too close to tell the last internal direction from a rotation that bent linear groups let in")
    inverse = np.zeros_like(values)
    inverse[:n_internal] = 1.0 / values[:n_internal]
    return right_t.T @ (inverse[:, np.newaxis] * left.T)


def canonical_order(symbols: Sequence[str], coords_bohr: np.ndarray) -> np.ndarray:
    """The input's atom indices in canonical order: RDKit's canonical ranks, ties broken, on the element-labelled bond graph that the
    descriptors use. Position q of the result holds the input index of the atom ranked q. Atoms that the ranks cannot tell apart are
    symmetry-equivalent, so a different tie-break changes the primitive set only by a symmetry of the molecule (its features are the
    same under the `cos` encoding)."""
    from rdkit import Chem

    adj = bond_graph(symbols, coords_bohr)
    mol = Chem.RWMol()
    for s in symbols:
        mol.AddAtom(Chem.Atom(s.capitalize()))
    for i, nbrs in enumerate(adj):
        for j in nbrs:
            if i < j:
                mol.AddBond(i, j, Chem.BondType.SINGLE)
    mol.UpdatePropertyCache(strict=False)
    Chem.FastFindRings(mol)
    ranks = list(Chem.CanonicalRankAtoms(mol, breakTies=True))
    return np.argsort(ranks, kind="stable")


def cartesian_columns(order: np.ndarray) -> np.ndarray:
    """The Cartesian columns (3 per atom) of the input atoms `order` names, in canonical position order."""
    return (3 * np.asarray(order)[:, None] + np.arange(3)).ravel()


def to_input_order_B(B_canonical: np.ndarray, order: np.ndarray) -> np.ndarray:
    """A Wilson B built on the canonically ordered atoms, with its columns in the input's atom order."""
    B = np.empty_like(B_canonical)
    B[:, cartesian_columns(order)] = B_canonical
    return B


def to_input_order_atoms(atoms: list[set[int]], order: np.ndarray) -> list[set[int]]:
    """Primitive atom sets in canonical positions, as input atom indices."""
    return [{int(order[k]) for k in s} for s in atoms]


def torsion_values(value: float, encoding: str) -> tuple[float, float]:
    """(value slot, sine slot) of a dihedral: (φ, 0) raw, (cos φ, 0) under `cos`, (cos φ, sin φ) under
    `cossin`."""
    if encoding == "cossin":
        return float(np.cos(value)), float(np.sin(value))
    if encoding == "cos":
        return float(np.cos(value)), 0.0
    return value, 0.0


def linear_reference(coords_bohr: np.ndarray, a: int, b: int, c: int) -> np.ndarray:
    """The reference direction of the linear centre a–b–c, taken from the atoms around it (TASKS 349).

    The principal axis of the other atoms' second moment perpendicular to a–c about b, each atom weighted 1/r² so that the near ones
    decide. Its sign makes the weighted third moment along it positive; where that vanishes by symmetry (at most SIGN_TIE of its scale),
    the first atom in the listing that lies off the plane through the axis puts itself on the positive side. Refused where the second
    moment is the same in every perpendicular direction to within AXIS_GAP: no direction of the molecule is singled out there and
    rounding would pick one."""
    x = np.asarray(coords_bohr, float).reshape(-1, 3)
    axis = x[c] - x[a]
    axis = axis / np.linalg.norm(axis)
    offsets = np.delete(x, b, axis=0) - x[b]
    across = offsets - np.outer(offsets @ axis, axis)
    weights = 1.0 / np.einsum("ij,ij->i", offsets, offsets)
    values, vectors = np.linalg.eigh((weights[:, None] * across).T @ across)
    if values[2] - values[1] <= AXIS_GAP * values[2]:
        raise ValueError(f"linear centre {a}-{b}-{c}: the atoms around it are symmetric about its axis (perpendicular second moments "
                         f"{values[1]:.3e} and {values[2]:.3e}), so no direction of the molecule fixes the bend's reference")
    reference = vectors[:, 2]
    along = across @ reference
    third = float(weights @ along**3)
    if abs(third) > SIGN_TIE * float(weights @ np.abs(along) ** 3):
        return reference if third > 0 else -reference
    first = int(np.flatnonzero(np.abs(along) > SIGN_TIE * np.abs(along).max())[0])
    return reference if along[first] > 0 else -reference


def set_linear_references(internals: Sequence, coords_bohr: np.ndarray, settings: PrimitiveSettings) -> None:
    """Give every LinearAngle among geomeTRIC's `internals` the reference `settings.linear_reference` names, at `coords_bohr`: the
    molecule's (`linear_reference`), or under `lab` geomeTRIC's own, which it sets at its first evaluation and keeps."""
    if settings.linear_reference == "lab":
        return
    from geometric.internal import LinearAngle

    for primitive in internals:
        if isinstance(primitive, LinearAngle):
            primitive.e0 = linear_reference(coords_bohr, primitive.a, primitive.b, primitive.c)
            primitive.stored_dot2 = 0.0
