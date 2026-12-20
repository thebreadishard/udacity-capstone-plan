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

Canonical ranks see only the bond graph, and graph-equivalent atoms need not be equivalent in space: the two ortho carbons of a
twisted phenyl ring, one of them nearer the other ring. Under `canonical` the tie-break between them follows the input order, so
another writing builds other angles (TASKS 382, the invariance gate of 10 Dec 2026: diphenyl ether 2.4 cm⁻¹, diphenylacetylene 1.6).
`canonical_spatial` splits each graph class by its atoms' interatomic distances first (`spatial_order`); what still ties is
equivalent in space as well, and the tie-break then picks a symmetry image.

The defaults (`geometric`, `raw`, `lab`) are the carried recipe (v1.3); `canonical` with `cos` is v1.5's and v1.6's recipe.
"""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING

import numpy as np
from learning_curve_layerA_v2_descriptors import bond_graph

if TYPE_CHECKING:   # rdkit is imported where it is used
    from rdkit import Chem

ANGLE_CHOICES: tuple[str, ...] = ("geometric", "canonical", "canonical_spatial")
# graph-equivalent atoms whose distance signatures agree this closely, directly or through a chain of such atoms, count as
# equivalent in space. It absorbs only the rounding of a distance between presentations (a rotation changes one by ~1e-14 bohr):
# a geometry's symmetry noise (pin corpus, 10 Dec 2026: 1.8e-6 to 3.4e-3 bohr) is split by the geometry itself, the same numbers
# in every writing. A looser tolerance merges atoms that differ for real once one atom is set apart, and the tie-break then
# follows the writing again (1e-4 to 1e-2 failed the symmetry-image tests on biphenyl, A_a848c04a21 and B_410ac0fb2f)
TIE_DISTANCE_BOHR = 1e-8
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


FEATURE_ELEMENTS = ("H", "C", "N", "O", "S", "F", "Cl")   # the element slots of a primitive's vector, the carried recipe's
PHOSPHORUS = "P"                                           # the slot the `phosphorus` setting adds after them (TASKS 457)


@dataclass(frozen=True)
class PrimitiveSettings:
    """How the primitives are built and how a torsion's value enters the features; refused when unknown, before anything is built."""

    angle_choice: str = "geometric"
    dihedral_encoding: str = "raw"
    linear_reference: str = "lab"
    sign_free: bool = False   # rung B's pair features: signed values, and a sign pair's F_ij, as magnitudes (the sign carrier, TASKS 349)
    phosphorus: bool = False  # rung B's pair features: an element slot for phosphorus after the carried seven (TASKS 457)

    def __post_init__(self) -> None:
        if self.angle_choice not in ANGLE_CHOICES:
            raise ValueError(f"angle_choice must be one of {ANGLE_CHOICES}, got {self.angle_choice!r}")
        if self.dihedral_encoding not in DIHEDRAL_ENCODINGS:
            raise ValueError(f"dihedral_encoding must be one of {DIHEDRAL_ENCODINGS}, got {self.dihedral_encoding!r}")
        if self.linear_reference not in LINEAR_REFERENCES:
            raise ValueError(f"linear_reference must be one of {LINEAR_REFERENCES}, got {self.linear_reference!r}")
        if self.sign_free and self.dihedral_encoding != "cos":
            raise ValueError(f"sign_free needs dihedral_encoding 'cos' (the only sign-free one), got {self.dihedral_encoding!r}")

    @property
    def feature_elements(self) -> tuple[str, ...]:
        """The elements a primitive's vector has a slot for, in slot order; an atom of another element is refused."""
        return (*FEATURE_ELEMENTS, PHOSPHORUS) if self.phosphorus else FEATURE_ELEMENTS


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


def graph_molecule(symbols: Sequence[str], coords_bohr: np.ndarray) -> Chem.RWMol:
    """The element-labelled bond graph that the descriptors use, as an RDKit molecule (single bonds, rings found)."""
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
    return mol


def canonical_order(symbols: Sequence[str], coords_bohr: np.ndarray) -> np.ndarray:
    """The input's atom indices in canonical order: RDKit's canonical ranks on the bond graph, ties broken by RDKit, which follows the
    input order. Position q of the result holds the input index of the atom ranked q. Graph-equivalent atoms that differ in space
    therefore get an order that depends on the writing (module docstring; `spatial_order` does not)."""
    from rdkit import Chem

    ranks = list(Chem.CanonicalRankAtoms(graph_molecule(symbols, coords_bohr), breakTies=True))
    return np.argsort(ranks, kind="stable")


def spatial_order(symbols: Sequence[str], coords_bohr: np.ndarray) -> np.ndarray:
    """The input's atom indices in canonical order with graph ties broken in space: RDKit's graph classes, split by the atoms' distances
    to every class until no class splits further (`refined_classes`). A class that still ties is taken as equivalent in space; its
    atom first in RDKit's order is set apart and the classes are refined again, until every atom stands alone. Rotation, reflection
    and the writing leave every distance as it is, so the order they give differs at most by a symmetry of the molecule — one atom set
    apart at a time, so that the later choices follow the first (breaking all ties at once can pair an ortho atom with the other meta
    atom). This rests on the refined classes being the molecule's symmetry orbits; distance refinement can in principle leave two
    inequivalent atoms tied, which none of the pin corpus's 27 molecules does (`tests/test_internal_coords.py`)."""
    from rdkit import Chem

    mol = graph_molecule(symbols, coords_bohr)
    classes = np.asarray(list(Chem.CanonicalRankAtoms(mol, breakTies=False)))
    tie_break = np.asarray(list(Chem.CanonicalRankAtoms(mol, breakTies=True)))
    x = np.asarray(coords_bohr, float)
    distances = np.linalg.norm(x[:, None, :] - x[None, :, :], axis=-1)
    classes = refined_classes(classes, distances)
    while len(np.unique(classes)) < len(classes):
        labels, counts = np.unique(classes, return_counts=True)
        tied = np.flatnonzero(classes == labels[np.argmax(counts > 1)])
        first = tied[np.argmin(tie_break[tied])]
        apart = 2 * classes + 1
        apart[first] -= 1
        classes = refined_classes(np.unique(apart, return_inverse=True)[1], distances)
    return np.argsort(classes, kind="stable")


def refined_classes(classes: np.ndarray, distances: np.ndarray) -> np.ndarray:
    """Dense class labels, each a part of one input class, refined until stable (`split_by_distances`). A split keeps the input
    classes' order."""
    n_classes = 0
    while len(np.unique(classes)) != n_classes:
        n_classes = len(np.unique(classes))
        classes = split_by_distances(classes, distances)
    return classes


def distance_signatures(classes: np.ndarray, distances: np.ndarray) -> np.ndarray:
    """(n, n − 1) each atom's distances to the other atoms, by class and sorted within the class: atoms of one class get aligned
    blocks of equal length."""
    rows = []
    for i in range(len(classes)):
        by_class = np.lexsort((distances[i], classes))
        rows.append(distances[i][by_class[by_class != i]])
    return np.asarray(rows)


def split_by_distances(classes: np.ndarray, distances: np.ndarray) -> np.ndarray:
    """One refinement step: each class split into the connected components of 'signatures agree to `TIE_DISTANCE_BOHR`', a relation
    made transitive so that no writing can decide where a chain of near-equal atoms breaks; the parts of a class are ordered by their
    smallest signature on a grid of a tenth of the tolerance: two parts differ beyond the tolerance in some entry, so the grid keeps
    them apart, and an exactly symmetric geometry's entries, equal but for the rounding a rotation changes, fall on one grid point."""
    from scipy.sparse.csgraph import connected_components

    signatures = distance_signatures(classes, distances)
    gridded = np.rint(signatures / (TIE_DISTANCE_BOHR / 10)).astype(np.int64)
    parts = []
    for c in np.unique(classes):
        members = np.flatnonzero(classes == c)
        sig = signatures[members]
        close = np.max(np.abs(sig[:, None, :] - sig[None, :, :]), axis=-1) <= TIE_DISTANCE_BOHR
        _n, component = connected_components(close, directed=False)
        for k in np.unique(component):
            atoms = members[component == k]
            parts.append((int(c), min(tuple(gridded[a]) for a in atoms), atoms))
    out = np.empty(len(classes), dtype=int)
    for label, (_c, _key, atoms) in enumerate(sorted(parts, key=lambda part: part[:2])):
        out[atoms] = label
    return out


def build_order(symbols: Sequence[str], coords_bohr: np.ndarray, settings: PrimitiveSettings) -> np.ndarray | None:
    """The atom order the primitives are built in under `settings.angle_choice`; None for geomeTRIC's own, the input order."""
    if settings.angle_choice == "canonical":
        return canonical_order(symbols, coords_bohr)
    if settings.angle_choice == "canonical_spatial":
        return spatial_order(symbols, coords_bohr)
    return None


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
