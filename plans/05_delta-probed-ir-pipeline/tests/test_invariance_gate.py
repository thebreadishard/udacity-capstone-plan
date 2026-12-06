"""The invariance gate's own logic on synthetic tensors (no network, no corpus): the frame and listing maps, the primitive matching, the
declared gauge — B and F_int may change sign per primitive, a head input may not — and the tie swaps."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "probes"))
import invariance_gate as G
from network_invariance_check import random_rotation, transformed

N_ATOMS, N_PRIM = 4, 5


def symmetric(rng: np.random.Generator, n: int) -> np.ndarray:
    a = rng.normal(size=(n, n))
    return a + a.T


@pytest.mark.parametrize("mirror", [False, True])
def test_back_to_stored_inverts_the_presentation(mirror: bool) -> None:
    rng = np.random.default_rng(1)
    M = random_rotation(rng) @ (G.MIRROR if mirror else np.eye(3))
    pres = G.Presentation("x", rng.permutation(N_ATOMS), M)
    H = symmetric(rng, 3 * N_ATOMS)
    presented, _ = transformed(H, rng.normal(size=(N_ATOMS, 3)), pres.perm, pres.M)
    np.testing.assert_allclose(G.back_to_stored(presented, pres), H, atol=1e-12)


def synthetic(rng: np.random.Generator) -> dict:
    """A stored molecule's tensors: primitives with distinct B rows, one pair per primitive pair."""
    pairs = np.array([(i, j) for i in range(N_PRIM) for j in range(i, N_PRIM)])
    return {"B": rng.normal(size=(N_PRIM, 3 * N_ATOMS)), "F_int": symmetric(rng, N_PRIM), "podd": rng.integers(0, 2, N_PRIM).astype(float),
            "psin": rng.normal(size=N_PRIM), "pat_cls": rng.integers(0, 4, (N_PRIM, N_PRIM)).astype(float),
            "prim_pool": rng.random((N_PRIM, N_ATOMS)), "pairs": pairs.astype(float), "pcls": rng.integers(0, 3, len(pairs)).astype(float),
            "pfeat": rng.normal(size=(len(pairs), 3))}


def presented(ref: dict, pres: G.Presentation, order: np.ndarray, signs: np.ndarray) -> dict:
    """The same molecule as a correct builder gives it under `pres`: primitives in `order`, B rows signed, F_int in the gauge, head inputs
    carried unchanged."""
    inv = np.argsort(order)
    B = (signs[:, None] * G.stored_columns(ref["B"], pres))[order]
    pairs = np.array([sorted((inv[i], inv[j])) for i, j in ref["pairs"].astype(int)])
    return {"B": B, "F_int": (np.outer(signs, signs) * ref["F_int"])[np.ix_(order, order)], "podd": ref["podd"][order],
            "psin": ref["psin"][order], "pat_cls": ref["pat_cls"][np.ix_(order, order)], "prim_pool": ref["prim_pool"][order][:, pres.perm],
            "pairs": pairs.astype(float), "pcls": ref["pcls"].copy(), "pfeat": ref["pfeat"].copy()}


@pytest.fixture
def case() -> tuple[dict, G.Presentation, np.ndarray, np.ndarray]:
    rng = np.random.default_rng(7)
    ref = synthetic(rng)
    pres = G.Presentation("x", rng.permutation(N_ATOMS), random_rotation(rng) @ G.MIRROR)
    return ref, pres, rng.permutation(N_PRIM), np.array([1.0, -1.0, 1.0, -1.0, -1.0])


def test_match_primitives_finds_order_and_sign(case) -> None:
    ref, pres, order, signs = case
    cur = presented(ref, pres, order, signs)
    pi, s = G.match_primitives(G.stored_columns(ref["B"], pres), cur["B"])
    np.testing.assert_array_equal(pi, np.argsort(order))
    np.testing.assert_array_equal(s, signs)


def test_a_missing_primitive_is_unmatched(case) -> None:
    ref, pres, order, signs = case
    cur = presented(ref, pres, order, signs)
    cur["B"][0] = np.random.default_rng(3).normal(size=cur["B"].shape[1])
    pi, _ = G.match_primitives(G.stored_columns(ref["B"], pres), cur["B"])
    assert (pi < 0).sum() == 1


def test_the_declared_gauge_passes(case) -> None:
    ref, pres, order, signs = case
    gaps = G.primitive_gaps(ref, presented(ref, pres, order, signs), pres)
    assert G.input_verdict(gaps), G.failing_inputs(gaps)
    assert gaps["B_rows_flipped"] == 3
    assert gaps["F_int_raw"] > G.INPUT_RTOL            # reported: the gauge changes the raw F_int, and that is allowed


def test_a_signed_head_input_fails(case) -> None:
    ref, pres, order, signs = case
    cur = presented(ref, pres, order, signs)
    cur["psin"] = signs[order] * cur["psin"]            # a head input that follows the B-row sign: the defect the gate exists for
    gaps = G.primitive_gaps(ref, cur, pres)
    assert not G.input_verdict(gaps)
    assert "psin" in G.failing_inputs(gaps)


def test_f_int_outside_the_gauge_fails(case) -> None:
    ref, pres, order, signs = case
    cur = presented(ref, pres, order, signs)
    cur["F_int"] = ref["F_int"][np.ix_(order, order)]   # the stored signs kept although B's rows turned
    assert "F_int_gauge" in G.failing_inputs(G.primitive_gaps(ref, cur, pres))


def test_a_pair_on_one_side_fails(case) -> None:
    ref, pres, order, signs = case
    cur = presented(ref, pres, order, signs)
    for k in ("pairs", "pcls", "pfeat"):
        cur[k] = cur[k][1:]
    gaps = G.primitive_gaps(ref, cur, pres)
    assert gaps["pairs_one_side"] == 1
    assert not G.input_verdict(gaps)


def test_tie_swaps_swap_two_equivalent_atoms() -> None:
    classes = [[0, 3], [1, 4, 5]]
    swaps = G.tie_swaps(classes, 6, 10, np.random.default_rng(0))
    assert len(swaps) == 4                                 # one swap in the first class, three in the second
    for perm in swaps:
        moved = np.flatnonzero(perm != np.arange(6))
        assert len(moved) == 2
        assert any(set(moved) <= set(g) for g in classes)
