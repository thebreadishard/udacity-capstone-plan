"""The invariance gate's own logic on synthetic tensors (no network, no corpus): the frame and listing maps, the primitive matching, the
declared gauge — B, F_int and psin may change sign per primitive, a head input may not — the orientation of the head's low-level
triple, the atom tensors and the tie swaps."""
from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "probes"))
import invariance_gate as G
from network_invariance_check import random_rotation, transformed
from rungC_hybrid import head_low_inputs

N_ATOMS, N_PRIM = 4, 5
SIGNS = np.array([1.0, -1.0, 1.0, -1.0, -1.0])


def symmetric(rng: np.random.Generator, n: int) -> np.ndarray:
    a = rng.normal(size=(n, n))
    return a + a.T


@pytest.mark.parametrize("mirror", [False, True])
def test_back_to_stored_inverts_the_presentation(mirror: bool) -> None:
    rng = np.random.default_rng(1)
    M = random_rotation(rng) @ (G.MIRROR if mirror else np.eye(3))
    pres = G.Presentation("x", rng.permutation(N_ATOMS), M)
    H = symmetric(rng, 3 * N_ATOMS)
    presented_H, _ = transformed(H, rng.normal(size=(N_ATOMS, 3)), pres.perm, pres.M)
    np.testing.assert_allclose(G.back_to_stored(presented_H, pres), H, atol=1e-12)


def low_triple(F: np.ndarray, pairs: np.ndarray, unsigned: bool) -> np.ndarray:
    """The head's (F_pq, F_pp, F_qq) per pair; `unsigned` stands in for a head that reads |F_pq|."""
    p, q = pairs[:, 0], pairs[:, 1]
    x = np.stack([F[p, q], F[p, p], F[q, q]], -1)
    if unsigned:
        x[:, 0] = np.abs(x[:, 0])
    return x


def synthetic(rng: np.random.Generator, unsigned: bool) -> dict:
    """A stored molecule's tensors: odd primitives with distinct B rows, one pair per primitive pair (i ≤ j), symmetric pair features."""
    pairs = np.array([(i, j) for i in range(N_PRIM) for j in range(i, N_PRIM)])
    F = symmetric(rng, N_PRIM)
    return {"B": rng.normal(size=(N_PRIM, 3 * N_ATOMS)), "F_int": F, "podd": np.ones(N_PRIM), "carried": np.ones(N_PRIM),
            "sign_carrier": False,
            "psin": rng.normal(size=N_PRIM), "pat_cls": rng.integers(0, 4, (N_PRIM, N_PRIM)).astype(float),
            "prim_pool": rng.random((N_PRIM, N_ATOMS)), "pairs": pairs.astype(float), "pcls": rng.integers(0, 3, len(pairs)).astype(float),
            "pfeat": rng.normal(size=(len(pairs), 3)), "x_low": low_triple(F, pairs, unsigned)}


def presented(ref: dict, pres: G.Presentation, order: np.ndarray, signs: np.ndarray, unsigned: bool) -> dict:
    """The same molecule as the builder gives it under `pres`: primitives in `order`, B rows and psin signed, F_int in the gauge, each
    pair listed (i ≤ j) in the presented numbering with its symmetric features, the triple read from the presented F_int."""
    inv = np.argsort(order)
    F = (np.outer(signs, signs) * ref["F_int"])[np.ix_(order, order)]
    pairs = np.array([sorted((inv[i], inv[j])) for i, j in ref["pairs"].astype(int)])
    return {"B": (signs[:, None] * G.stored_columns(ref["B"], pres))[order], "F_int": F, "podd": ref["podd"][order],
            "carried": ref["carried"][order], "sign_carrier": ref["sign_carrier"],
            "psin": (signs * ref["psin"])[order], "pat_cls": ref["pat_cls"][np.ix_(order, order)],
            "prim_pool": ref["prim_pool"][order][:, pres.perm], "pairs": pairs.astype(float), "pcls": ref["pcls"].copy(),
            "pfeat": ref["pfeat"].copy(), "x_low": low_triple(F, pairs, unsigned)}


def presentation(rng: np.random.Generator) -> G.Presentation:
    return G.Presentation("x", rng.permutation(N_ATOMS), random_rotation(rng) @ G.MIRROR)


def test_match_primitives_finds_order_and_sign() -> None:
    rng = np.random.default_rng(7)
    ref, pres, order = synthetic(rng, True), presentation(rng), rng.permutation(N_PRIM)
    cur = presented(ref, pres, order, SIGNS, True)
    pi, s, shared = G.match_primitives(G.stored_columns(ref["B"], pres), cur["B"])
    np.testing.assert_array_equal(pi, np.argsort(order))
    np.testing.assert_array_equal(s, SIGNS)
    assert shared == 0


def test_the_declared_gauge_passes() -> None:
    """Rows reordered without reversing a pair (a monotone order), B rows and sines turned, a head that reads |F_pq|."""
    rng = np.random.default_rng(7)
    ref, pres = synthetic(rng, True), presentation(rng)
    gaps = G.primitive_gaps(ref, presented(ref, pres, np.arange(N_PRIM), SIGNS, True), pres)
    assert G.input_verdict(gaps), G.failing_inputs(gaps)
    assert gaps["B_rows_flipped"] == 3
    assert gaps["F_int_raw"] > G.INPUT_RTOL            # reported: the gauge changes the raw F_int, and that is allowed


def test_psin_that_ignores_the_turned_row_fails() -> None:
    rng = np.random.default_rng(7)
    ref, pres = synthetic(rng, True), presentation(rng)
    cur = presented(ref, pres, np.arange(N_PRIM), SIGNS, True)
    cur["psin"] = ref["psin"].copy()                    # the sine kept although B's row turned: the output's sign would be wrong
    assert "psin_gauge" in G.failing_inputs(G.primitive_gaps(ref, cur, pres))


def test_a_signed_f_pq_fails_when_a_row_turns() -> None:
    """A head that reads the signed F_pq: its output would need s_p s_q, which nothing puts back."""
    rng = np.random.default_rng(7)
    ref, pres = synthetic(rng, False), presentation(rng)
    gaps = G.primitive_gaps(ref, presented(ref, pres, np.arange(N_PRIM), SIGNS, False), pres)
    assert G.failing_inputs(gaps) == ["x_low"]


def test_a_reversed_pair_fails_on_the_triple_only() -> None:
    """Reordering primitives reverses some pairs: F_pp and F_qq swap in the head's input; pfeat (symmetric) cannot see it."""
    rng = np.random.default_rng(7)
    ref, pres = synthetic(rng, True), presentation(rng)
    gaps = G.primitive_gaps(ref, presented(ref, pres, np.arange(N_PRIM)[::-1], np.ones(N_PRIM), True), pres)
    assert gaps["pairs_reversed"] > 0
    assert G.failing_inputs(gaps) == ["x_low"]


def test_f_int_outside_the_gauge_fails() -> None:
    rng = np.random.default_rng(7)
    ref, pres, order = synthetic(rng, True), presentation(rng), rng.permutation(N_PRIM)
    cur = presented(ref, pres, order, SIGNS, True)
    cur["F_int"] = ref["F_int"][np.ix_(order, order)]   # the stored signs kept although B's rows turned
    assert "F_int_gauge" in G.failing_inputs(G.primitive_gaps(ref, cur, pres))


def test_an_unmatched_primitive_does_not_hide_the_others() -> None:
    rng = np.random.default_rng(7)
    ref, pres = synthetic(rng, True), presentation(rng)
    cur = presented(ref, pres, np.arange(N_PRIM), SIGNS, True)
    cur["B"][0] = np.random.default_rng(3).normal(size=cur["B"].shape[1])
    cur["pat_cls"][1, 2] += 1.0                          # a head input of two matched primitives differs as well
    gaps = G.primitive_gaps(ref, cur, pres)
    assert gaps["primitives_unmatched"] == 1
    assert set(G.failing_inputs(gaps)) == {"primitives_unmatched", "pat_cls"}   # its pairs are left out on both sides


def test_a_parallel_row_of_another_length_is_another_primitive() -> None:
    rng = np.random.default_rng(7)
    ref, pres = synthetic(rng, True), presentation(rng)
    cur = presented(ref, pres, np.arange(N_PRIM), SIGNS, True)
    cur["B"][2] *= 1.5                                  # same direction, other length: not the stored primitive
    gaps = G.primitive_gaps(ref, cur, pres)
    assert gaps["primitives_unmatched"] == 1
    assert gaps["B_gauge"] < 1e-12


def test_a_shared_row_is_recorded_not_raised() -> None:
    rng = np.random.default_rng(7)
    ref, pres = synthetic(rng, True), presentation(rng)
    ref["B"][1] = -ref["B"][0]                           # two stored primitives equal up to sign: both match one presented row
    cur = presented(ref, pres, np.arange(N_PRIM), np.ones(N_PRIM), True)
    gaps = G.primitive_gaps(ref, cur, pres)
    assert gaps["primitives_ambiguous"] >= 2
    assert "primitives_ambiguous" in G.failing_inputs(gaps)


def test_a_pair_on_one_side_fails() -> None:
    rng = np.random.default_rng(7)
    ref, pres = synthetic(rng, True), presentation(rng)
    cur = presented(ref, pres, np.arange(N_PRIM), SIGNS, True)
    for k in ("pairs", "pcls", "pfeat", "x_low"):
        cur[k] = cur[k][1:]
    gaps = G.primitive_gaps(ref, cur, pres)
    assert gaps["pairs_one_side"] == 1
    assert not G.input_verdict(gaps)


def atoms(rng: np.random.Generator) -> dict:
    n = N_ATOMS
    return {"Z": rng.integers(1, 9, n).astype(float), "masses": rng.random(n) * 10, "hidx": rng.integers(0, 3, n).astype(float),
            "cls": rng.integers(0, 4, (n, n)).astype(float), "pos": rng.normal(size=(n, 3)), "H_low": symmetric(rng, 3 * n)}


def test_atom_tensors_follow_the_presentation_and_a_wrong_one_fails() -> None:
    rng = np.random.default_rng(5)
    ref, pres = atoms(rng), presentation(rng)
    H, pos = transformed(ref["H_low"], ref["pos"], pres.perm, pres.M)
    p = pres.perm
    cur = {"Z": ref["Z"][p], "masses": ref["masses"][p], "hidx": ref["hidx"][p], "cls": ref["cls"][np.ix_(p, p)], "pos": pos, "H_low": H}
    assert max(G.atom_gaps(ref, cur, pres).values()) < 1e-12
    cur["masses"] = ref["masses"].copy()                 # masses left in the stored listing
    assert G.atom_gaps(ref, cur, pres)["masses"] > G.INPUT_RTOL


def test_bands_keeps_a_fixed_count() -> None:
    """3N - 6 values whatever their size: a soft mode below 20 cm⁻¹ stays in the comparison."""
    n = N_ATOMS
    H = np.zeros((3 * n, 3 * n))
    H[np.diag_indices(3 * n)] = np.linspace(0.0, 1e-3, 3 * n)
    assert len(G.bands(H, np.ones(n), np.zeros_like(H))) == 3 * n - G.RIGID_MOTIONS


def test_head_low_inputs_unsigns_only_mixed_pairs() -> None:
    F = torch.tensor([[1.0, -2.0, -3.0], [-2.0, 4.0, -5.0], [-3.0, -5.0, 6.0]])
    t = {"F_int": F, "pairs": torch.tensor([[0, 1], [0, 2], [1, 2]]), "podd": torch.tensor([True, False, False])}
    signed = head_low_inputs(t, parity_odd=False)
    unsigned = head_low_inputs(t, parity_odd=True)
    np.testing.assert_array_equal(signed[:, 0].numpy(), [-2.0, -3.0, -5.0])
    np.testing.assert_array_equal(unsigned[:, 0].numpy(), [2.0, 3.0, -5.0])   # (1, 2) is even-even: its F_pq keeps its sign
    np.testing.assert_array_equal(unsigned[:, 1:].numpy(), signed[:, 1:].numpy())


def test_a_turned_row_the_head_does_not_carry_fails() -> None:
    rng = np.random.default_rng(7)
    ref, pres = synthetic(rng, True), presentation(rng)
    ref["carried"] = np.array([1.0, 0.0, 1.0, 1.0, 1.0])  # the head does not carry primitive 1's sign, and SIGNS turns its row
    gaps = G.primitive_gaps(ref, presented(ref, pres, np.arange(N_PRIM), SIGNS, True), pres)
    assert gaps["uncarried_rows_flipped"] == 1
    assert G.failing_inputs(gaps) == ["uncarried_rows_flipped"]


def test_carried_rows_that_differ_between_presentations_fail() -> None:
    rng = np.random.default_rng(7)
    ref, pres = synthetic(rng, True), presentation(rng)
    cur = presented(ref, pres, np.arange(N_PRIM), np.ones(N_PRIM), True)
    cur["carried"] = np.array([1.0, 1.0, 0.0, 1.0, 1.0])
    assert G.failing_inputs(G.primitive_gaps(ref, cur, pres)) == ["carried"]


def _three_rows() -> dict:
    """Row 0 a dihedral (diagonal class 2), row 1 a bond (0), row 2 an out-of-plane (3); only row 1 odd."""
    return {"F_int": torch.eye(3), "pairs": torch.tensor([[0, 0], [1, 1], [2, 2], [0, 1]]), "pcls": torch.tensor([2, 0, 3, 5]),
            "podd": torch.tensor([False, True, False])}


@pytest.mark.parametrize(("parity_odd", "sign_carrier", "carried"),
                         [(False, True, [1.0, 0.0, 1.0]), (True, False, [0.0, 1.0, 0.0]), (False, False, [0.0, 1.0, 0.0])])
def test_the_head_names_the_rows_it_carries(parity_odd: bool, sign_carrier: bool, carried: list[float]) -> None:
    """The carrier allows the sign rows to turn; without it the odd rows (a signed head's odd turn is judged in its signed inputs)."""
    np.testing.assert_array_equal(G.Head(parity_odd, sign_carrier).carried_rows(_three_rows()), carried)


def test_a_carrier_head_reports_the_sines_without_judging_them() -> None:
    rng = np.random.default_rng(7)
    ref, pres = synthetic(rng, True), presentation(rng)
    cur = presented(ref, pres, np.arange(N_PRIM), SIGNS, True)
    cur["psin"] = -cur["psin"]                               # sines that ignore the turned rows: read by parity_odd only
    assert "psin_gauge" in G.failing_inputs(G.primitive_gaps(ref, cur, pres))
    ref["sign_carrier"] = cur["sign_carrier"] = True
    gaps = G.primitive_gaps(ref, cur, pres)
    assert gaps["psin_gauge_unread"] > G.INPUT_RTOL and G.failing_inputs(gaps) == []


def test_the_networks_build_the_carrier_head_s_inputs(monkeypatch) -> None:
    """`Networks.tensors` reads the triple as the carrier head does and names the rows it carries."""
    t = _three_rows() | {"F_int": torch.tensor([[1.0, -2.0, 0.0], [-2.0, 3.0, 0.0], [0.0, 0.0, 4.0]])}
    monkeypatch.setattr(G.P.RI, "input_tensors_of", lambda d, cfg: t)
    nets = G.Networks.__new__(G.Networks)
    nets.by_kind, nets.head = {"release": [(SimpleNamespace(), "cfg")]}, G.Head(False, True)
    out = nets.tensors(Path("unused"))
    np.testing.assert_array_equal(out["x_low"][:, 0], [1.0, 3.0, 4.0, 2.0])   # the dihedral–bond pair read as |F_pq|
    np.testing.assert_array_equal(out["carried"], [1.0, 0.0, 1.0])
    assert out["sign_carrier"] is True


def test_without_named_models_the_carried_ones_are_judged(monkeypatch) -> None:
    monkeypatch.setattr(G.P, "carried_models", lambda kind: (Path(f"carried_{kind}.pt"),))
    assert G.checked_models(G.P.NK.MEASUREMENT, ()) == (Path("carried_measurement.pt"),)


def test_named_models_are_judged_when_they_are_of_the_kind_named(tmp_path, monkeypatch) -> None:
    named = (tmp_path / "v16_seed0.pt", tmp_path / "v16_seed1.pt")
    for p in named:
        p.write_bytes(b"")
    monkeypatch.setattr(G.P.RT, "load_hybrid_model", lambda p: (None, {"args": {"network_kind": G.P.NK.RELEASE}}))
    assert G.checked_models(G.P.NK.RELEASE, named) == named
    with pytest.raises(SystemExit, match="trained as a release network, named as measurement"):
        G.checked_models(G.P.NK.MEASUREMENT, named)
    with pytest.raises(SystemExit, match="no checkpoint"):
        G.checked_models(G.P.NK.RELEASE, (tmp_path / "absent.pt",))


@pytest.mark.parametrize("kinds", [["measurement"], ["measurement", "release"]])
def test_named_models_must_cover_exactly_the_kinds_judged(tmp_path, kinds) -> None:
    """Release models named while measurement is judged; measurement named while release falls back to the carried version."""
    named = ["--release-models"] if kinds == ["measurement"] else ["--measurement-models"]
    with pytest.raises(SystemExit):
        G.parse_args(["--kinds", *kinds, *named, str(tmp_path / "r.pt"), "--out", str(tmp_path / "g.json")])


def test_networks_whose_heads_differ_are_refused() -> None:
    carrier, signed = SimpleNamespace(parity_odd=False, sign_carrier=True), SimpleNamespace(parity_odd=False, sign_carrier=False)
    assert G.shared_head([carrier, carrier]) == G.Head(False, True)
    with pytest.raises(ValueError, match="2 ways"):
        G.shared_head([carrier, signed])


def test_tie_swaps_swap_two_equivalent_atoms() -> None:
    classes = [[0, 3], [1, 4, 5]]
    swaps = G.tie_swaps(classes, 6, 10, np.random.default_rng(0))
    assert len(swaps) == 4                                 # one swap in the first class, three in the second
    for perm in swaps:
        moved = np.flatnonzero(perm != np.arange(6))
        assert len(moved) == 2
        assert any(set(moved) <= set(g) for g in classes)
