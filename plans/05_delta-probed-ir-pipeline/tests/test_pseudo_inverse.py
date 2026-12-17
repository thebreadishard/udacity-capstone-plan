"""B⁺ from exactly 3N − 6 singular values (TASKS 236, `internal_coords.pseudo_inverse`): numpy's default cutoff kept a rounding residue
on Linux (B⁺ 1e13) and a rotation that diphenylacetylene's linear angles let in on every build. The count decides, the values beside it
are checked, and wherever numpy's cutoff kept the right count the result is numpy's to the bit."""
from __future__ import annotations

import json
import sys

import numpy as np
import pytest

from pin_tools import M05, PIN_CORPUS

sys.path.insert(0, str(M05))
import e7_t2_sqm as T2
import internal_coords as IC

N_ATOMS, N_PRIMITIVES = 6, 20
N_INTERNAL = 3 * N_ATOMS - 6


def wilson_b(values: list[float], seed: int = 0) -> np.ndarray:
    """A (K, 3N) matrix with these singular values in descending order (the rest of the 3N zero)."""
    rng = np.random.default_rng(seed)
    left, _ = np.linalg.qr(rng.normal(size=(N_PRIMITIVES, 3 * N_ATOMS)))
    right, _ = np.linalg.qr(rng.normal(size=(3 * N_ATOMS, 3 * N_ATOMS)))
    s = np.zeros(3 * N_ATOMS)
    s[: len(values)] = values
    return (left * s) @ right.T


def real_values() -> list[float]:
    return list(np.linspace(1.0, 0.05, N_INTERNAL))


@pytest.mark.parametrize("folder", ["B_0da4a5aea1", "A_541c53d1a5"])
def test_a_corpus_b_is_numpy_s_pinv_to_the_bit(folder: str) -> None:
    g = json.loads((PIN_CORPUS / "molecules" / folder / "geometry.json").read_text(encoding="utf-8"))
    B, _ = T2.internals(g["symbols"], np.asarray(g["coords_bohr"]))
    np.testing.assert_array_equal(IC.pseudo_inverse(B), np.linalg.pinv(B))


@pytest.mark.parametrize("null", [7e-15, 3.5e-8])
def test_a_residue_or_a_small_rotation_is_dropped(null: float) -> None:
    """7e-15: Linux's residue, which numpy's default kept; 3.5e-8: diphenylacetylene's rotation, which every cutoff below it kept."""
    B = wilson_b([*real_values(), null])
    assert np.abs(np.linalg.pinv(B)).max() > 1e6                       # what the default cutoff gave
    np.testing.assert_array_equal(IC.pseudo_inverse(B), np.linalg.pinv(B, rcond=1e-6))
    assert np.abs(IC.pseudo_inverse(B)).max() < 1e2


@pytest.mark.parametrize(("values", "reason"), [
    ([*real_values()[:-1], 1e-7], "fewer than 3N − 6"),                 # the last real direction is residue
    ([*real_values(), 2e-3], "more than 3N − 6"),                       # a linear molecule, or a group bent by more than 6°
    ([*real_values()[:-1], 1e-3, 5e-4], "too close to tell"),           # the last real value and a rotation half its size
])
def test_values_beside_the_count_out_of_place_are_refused(values: list[float], reason: str) -> None:
    with pytest.raises(ValueError, match=reason):
        IC.pseudo_inverse(wilson_b(values))


@pytest.mark.parametrize("B", [np.zeros((N_PRIMITIVES, 3 * N_ATOMS)), np.full((N_PRIMITIVES, 3 * N_ATOMS), np.nan)])
def test_a_zero_or_non_finite_b_is_refused(B: np.ndarray) -> None:
    with pytest.raises(ValueError, match="zero or not finite"):
        IC.pseudo_inverse(B)


def test_fewer_primitives_than_internal_directions_are_refused() -> None:
    with pytest.raises(ValueError, match="span fewer"):
        IC.pseudo_inverse(np.ones((N_INTERNAL - 1, 3 * N_ATOMS)))
