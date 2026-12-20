"""Rung C hybrid head (30 Sep 2026, rank 3 of the external reviews): ΔH = Bᵀ ΔF B is symmetric, translation- and rotation-annihilated, and rotates
with the frame when B is rebuilt for the rotated geometry; the pooling matrix averages the right atoms; the SQM α term adds α_c F_low,pq; input
scales come from the given ids. Water through geomeTRIC (skipped where it is missing)."""
import sys
from pathlib import Path

import numpy as np
import pytest

torch = pytest.importorskip("torch")
M05 = Path(__file__).resolve().parents[1] / "modules" / "05_support_predictor" / "m05"
sys.path.insert(0, str(M05))
import internal_coords as IC  # noqa: E402
import rungC_equivariant as RC  # noqa: E402
import rungC_hybrid as RH  # noqa: E402

torch.set_num_threads(1)


def _hybrid_tensors(m, R=None, settings=None):
    """Tensors (water, or any small stand-in) with the pattern from e7_rungB_pairs on the (optionally rotated)
    geometry; F_int = B⁺ᵀ H_low B⁺, as the loader builds it. With `settings` the pair features are built under them from that F_int
    (without: the carried construction on an identity F_low, as these tests always did)."""
    geometric = pytest.importorskip("geometric")  # noqa: F841
    import e7_rungB_pairs as RB
    pos = m["pos"] if R is None else m["pos"] @ R.T
    H = m["H_low"] if R is None else RC.transform_hessian(m["H_low"], R)
    symbols = m["symbols"]
    K0 = RB.T2.internals(symbols, pos)[0].shape[0]                     # was np.eye(3): right for water only (13 Oct 2026)
    if settings is None:
        pairs, feat, pcls, B, atoms = RB.molecule_pairs(symbols, pos, np.eye(K0), return_atoms=True)
    else:
        B_s = RB.T2.internals(symbols, pos, settings)[0]
        F_s = np.linalg.pinv(B_s).T @ H @ np.linalg.pinv(B_s)
        pairs, feat, pcls, B, atoms = RB.molecule_pairs(symbols, pos, F_s, return_atoms=True, settings=settings)
    Bp = np.linalg.pinv(B)
    F_int = Bp.T @ H @ Bp                                               # 13 Oct 2026: the loader's F_low (was a fixed synthetic matrix, which
                                                                        # does not transform with the frame and broke the α term's reflection)
    t = RC.to_torch(dict(m, pos=pos, H_low=H), torch.float64)
    t.update(pairs=torch.as_tensor(pairs, dtype=torch.long), pcls=torch.as_tensor(pcls, dtype=torch.long), pfeat=torch.as_tensor(feat, dtype=torch.float64),
             prim_pool=RH.primitive_pool_matrix(atoms, len(symbols), torch.float64), F_int=torch.as_tensor(F_int), B=torch.as_tensor(B))
    podd, psin = RH.primitive_parity(symbols, pos)
    t.update(podd=torch.as_tensor(podd), psin=torch.as_tensor(psin))
    return t


@pytest.mark.parametrize("tensor_input", [False, True])
def test_hybrid_output_is_symmetric_rigid_body_free_and_equivariant(tensor_input):
    m = RC.water()
    torch.manual_seed(0)
    model = RH.HybridDeltaFModel(aggregation="mean", tensor_input=tensor_input, class_scale=torch.tensor([1e-2] * RH.N_PAIR_CLASSES)).double()
    t0 = _hybrid_tensors(m)
    with torch.no_grad():
        dH = model(t0["Z"], t0["pos"], t0["H_low"], t0).numpy()
    n = len(m["Z"])
    scale = np.abs(dH).max() + 1e-30
    assert np.abs(dH - dH.T).max() / scale < 1e-12
    assert np.abs(dH.reshape(n, 3, n, 3).sum(2)).max() / scale < 1e-10                 # translations
    x = m["pos"] - m["pos"].mean(0)
    for k in range(3):                                                                  # infinitesimal rotations about the three axes
        e = np.zeros(3)
        e[k] = 1.0
        rot = np.cross(np.tile(e, (n, 1)), x).reshape(-1)
        assert np.abs(dH @ rot).max() / scale < 1e-8
    R = RC.rotation(3, reflect=True)
    t1 = _hybrid_tensors(m, R)
    with torch.no_grad():
        dH1 = model(t1["Z"], t1["pos"], t1["H_low"], t1).numpy()
    assert np.abs(dH1 - RC.transform_hessian(dH, R)).max() / scale < 1e-6


def test_pool_matrix_and_input_scales():
    M = RH.primitive_pool_matrix([{0, 1}, {2}, {0, 1, 2}], 3)
    assert torch.allclose(M.sum(1), torch.ones(3)) and M[0, 0] == 0.5 and M[1, 2] == 1.0 and abs(float(M[2, 0]) - 1 / 3) < 1e-6   # float32 third
    t = dict(F_int=torch.tensor([[2., 1.], [1., 4.]]), pairs=torch.tensor([[0, 0], [0, 1], [1, 1]]))
    x = RH.hybrid_inputs(t)
    assert torch.equal(x, torch.tensor([[2., 2., 2.], [1., 2., 4.], [4., 4., 4.]]))
    s = RH.input_scales({"a": t}, ["a"])
    assert torch.allclose(s, torch.sqrt(torch.tensor([(4. + 1. + 16.) / 3, (4. + 4. + 16.) / 3, (4. + 16. + 16.) / 3])))


def test_sqm_alpha_adds_a_per_class_scale_of_f_low():
    m = RC.water()
    t = _hybrid_tensors(m)
    torch.manual_seed(1)
    base = RH.HybridDeltaFModel(aggregation="mean", sqm_scale=False).double()
    sqm = RH.HybridDeltaFModel(aggregation="mean", sqm_scale=True).double()
    sqm.load_state_dict(base.state_dict(), strict=False)
    with torch.no_grad():
        r0 = base.delta_f(t["Z"], t["pos"], t["H_low"], t)
        sqm.alpha.fill_(0.0)
        r1 = sqm.delta_f(t["Z"], t["pos"], t["H_low"], t)
        sqm.alpha.fill_(0.5)
        r2 = sqm.delta_f(t["Z"], t["pos"], t["H_low"], t)
    p, q = t["pairs"][:, 0], t["pairs"][:, 1]
    assert torch.allclose(r0, r1)
    assert torch.allclose(r2 - r1, 0.5 * t["F_int"][p, q])


def test_pair_features_path_is_invariant_and_off_by_default():
    """With rung B's pair vector in the head the output stays equivariant (the features are invariants of the geometry), the stats come from the given
    ids, and n_pair_features=0 keeps the 00:4x model (no pfeat tensor needed)."""
    m = RC.water()
    t0 = _hybrid_tensors(m)
    mu, sd = RH.pair_feature_stats({"w": t0}, ["w"])
    assert mu.shape == (t0["pfeat"].shape[1],) and (sd > 0).all()
    torch.manual_seed(2)
    model = RH.HybridDeltaFModel(aggregation="mean", n_pair_features=int(t0["pfeat"].shape[1])).double()
    model.set_pair_feature_stats(mu, sd)
    with torch.no_grad():
        dH = model(t0["Z"], t0["pos"], t0["H_low"], t0).numpy()
        R = RC.rotation(7)
        t1 = _hybrid_tensors(m, R)
        dH1 = model(t1["Z"], t1["pos"], t1["H_low"], t1).numpy()
    assert np.abs(dH1 - RC.transform_hessian(dH, R)).max() / (np.abs(dH).max() + 1e-30) < 1e-6
    plain = RH.HybridDeltaFModel(aggregation="mean").double()
    assert plain.pfeat_in is None
    t_no = {k: v for k, v in t0.items() if k != "pfeat"}
    with torch.no_grad():
        plain(t_no["Z"], t_no["pos"], t_no["H_low"], t_no)                          # runs without a pfeat tensor


def test_hybrid_hidden_width_changes_the_head_only():
    small = RH.HybridDeltaFModel(aggregation="mean", hidden=128)
    wide = RH.HybridDeltaFModel(aggregation="mean", hidden=256)
    n_body = sum(p.numel() for p in small.body.parameters())
    assert sum(p.numel() for p in wide.body.parameters()) == n_body
    assert sum(p.numel() for p in wide.parameters()) > sum(p.numel() for p in small.parameters())


def test_hybrid_class_count_matches_the_trainer():
    import rungC_train as RT
    assert RH.N_PAIR_CLASSES == len(RT.PAIR_CLASS_NAMES) == 9 and RT.PAIR_CLASS_NAMES[6:] == ("off_twobond", "off_dist2", "off_dist3")


def test_body_size_switches_change_the_body_and_the_head_input():
    """Lever 2c (1 Oct 2026): blocks and width reach the body; the head's first layer follows the width; defaults keep the 171,554-parameter body."""
    default = RH.HybridDeltaFModel(aggregation="mean")
    deeper = RH.HybridDeltaFModel(aggregation="mean", n_blocks=5)
    wider = RH.HybridDeltaFModel(aggregation="mean", n_s=128, n_v=128)
    assert len(default.body.blocks) == 3 and len(deeper.body.blocks) == 5
    assert sum(p.numel() for p in default.body.parameters()) == 171_554 + 256 + 384    # + charge-state (3 Oct) and hinge (7 Oct) embeddings, zero rows
    assert sum(p.numel() for p in deeper.body.parameters()) > sum(p.numel() for p in default.body.parameters())
    assert wider.head[0].in_features > default.head[0].in_features and wider.body.blocks[0].n_s == 128


def _molecule(symbols, pos, bonds):
    """A stand-in like RC.water() for any small molecule: synthetic bond Hessian, masses, Z."""
    pos = np.asarray(pos, float)
    return dict(id="synthetic", symbols=symbols, Z=np.array([RC.Z_OF[s] for s in symbols]), pos=pos,
                masses=np.array([RC.MASSES_AMU[s] for s in symbols]), H_low=RC.synthetic_bond_hessian(pos, bonds), dH_true=np.zeros((3 * len(pos),) * 2))


H2O2 = (["O", "O", "H", "H"], [[0.0, 1.37, -0.06], [0.0, -1.37, -0.06], [1.48, 1.62, 0.48], [-0.42, -1.62, 1.55]], [(0, 1, 0.3), (0, 2, 0.5), (1, 3, 0.5)])
ETHYLENE = (["C", "C", "H", "H", "H", "H"], [[0.0, 1.26, 0.0], [0.0, -1.26, 0.0], [1.75, 2.33, 0.0], [-1.75, 2.33, 0.0], [1.75, -2.33, 0.0],
                                             [-1.75, -2.33, 0.0]], [(0, 1, 0.6), (0, 2, 0.35), (0, 3, 0.35), (1, 4, 0.35), (1, 5, 0.35)])
PARITY = ("TASKS 52 (13 Oct 2026): a dihedral's Wilson-B row is parity-odd (the angle changes sign under a reflection), while the head predicts ΔF "
          "of a mixed dihedral–other pair from invariants only; Bᵀ ΔF B is then SO(3)- but not O(3)-equivariant, and a planar molecule's "
          "prediction couples the plane to its normal. The water test above has no dihedral. strict: a fix turns these into passes and fails CI "
          "until the marks go.")


@pytest.mark.xfail(strict=True, raises=AssertionError, reason=PARITY)
def test_hybrid_is_reflection_equivariant_with_dihedrals():
    m = _molecule(*H2O2)
    torch.manual_seed(0)
    model = RH.HybridDeltaFModel(aggregation="mean", class_scale=torch.tensor([1e-2] * RH.N_PAIR_CLASSES)).double()
    with torch.no_grad():
        t0 = _hybrid_tensors(m)
        dH = model(t0["Z"], t0["pos"], t0["H_low"], t0).numpy()
        R = RC.rotation(3, reflect=True)
        t1 = _hybrid_tensors(m, R)
        dH1 = model(t1["Z"], t1["pos"], t1["H_low"], t1).numpy()
    assert np.abs(dH1 - RC.transform_hessian(dH, R)).max() / (np.abs(dH).max() + 1e-30) < 1e-6


@pytest.mark.xfail(strict=True, raises=AssertionError, reason=PARITY)
def test_a_planar_molecule_s_prediction_keeps_its_mirror_plane():
    m = _molecule(*ETHYLENE)
    torch.manual_seed(0)
    model = RH.HybridDeltaFModel(aggregation="mean", class_scale=torch.tensor([1e-2] * RH.N_PAIR_CLASSES)).double()
    with torch.no_grad():
        t0 = _hybrid_tensors(m)
        dH = model(t0["Z"], t0["pos"], t0["H_low"], t0).numpy()
    S = np.diag([1.0, 1.0, -1.0])                                       # the molecular plane is z = 0
    assert np.abs(RC.transform_hessian(dH, S) - dH).max() / (np.abs(dH).max() + 1e-30) < 1e-6


@pytest.mark.parametrize("name", ["H2O2", "ETHYLENE"])
def test_parity_odd_head_is_reflection_equivariant(name):
    """TASKS 52's fix: with parity_odd the two checks the default head fails pass — a general reflection (H₂O₂) and a planar molecule's own
    mirror plane (ethylene) — and rotations still hold."""
    m = _molecule(*globals()[name])
    torch.manual_seed(0)
    model = RH.HybridDeltaFModel(aggregation="mean", class_scale=torch.tensor([1e-2] * RH.N_PAIR_CLASSES), parity_odd=True, sqm_scale=True).double()
    with torch.no_grad():
        model.alpha.copy_(torch.linspace(-0.2, 0.2, RH.N_PAIR_CLASSES, dtype=torch.float64))
        t0 = _hybrid_tensors(m)
        dH = model(t0["Z"], t0["pos"], t0["H_low"], t0).numpy()
        scale = np.abs(dH).max() + 1e-30
        for R in (RC.rotation(3, reflect=True), RC.rotation(5), np.diag([1.0, 1.0, -1.0])):
            t1 = _hybrid_tensors(m, R)
            dH1 = model(t1["Z"], t1["pos"], t1["H_low"], t1).numpy()
            assert np.abs(dH1 - RC.transform_hessian(dH, R)).max() / scale < 1e-6
    if name == "ETHYLENE":
        S = np.diag([1.0, 1.0, -1.0])
        assert np.abs(RC.transform_hessian(dH, S) - dH).max() / scale < 1e-10


def test_primitive_parity_finds_dihedrals_odd_and_bonds_even():
    pytest.importorskip("geometric")                                    # CI has no geomeTRIC (failed six runs on 13 Oct without this)
    import e7_rungB_pairs as RB
    symbols, pos, _ = ETHYLENE
    odd, s = RH.primitive_parity(symbols, np.asarray(pos, float))
    _, types = RB.T2.internals(symbols, np.asarray(pos, float))
    kinds = [ty[0] for ty in types]
    assert all(o == (k in ("dihedral", "oop")) for o, k in zip(odd, kinds, strict=True)) and np.allclose(s, 0.0, atol=1e-12)   # planar: sin = 0
    with pytest.raises(ValueError, match="pair features"):
        RH.HybridDeltaFModel(parity_odd=True, n_pair_features=3)


SIGN_FREE = IC.PrimitiveSettings(dihedral_encoding="cos", sign_free=True)
# formaldehyde with its carbon pushed out of plane: the wag's value is nonzero and a reflection turns its sign
PYRAMIDAL_H2CO = (["C", "O", "H", "H"], [[0.0, 0.0, 0.25], [0.0, 0.0, 2.53], [1.77, 0.0, -0.80], [-1.77, 0.3, -0.80]],
                  [(0, 1, 0.8), (0, 2, 0.4), (0, 3, 0.4)])


def _carrier_model(n_pair_features=0, stats=None):
    """A sign-carrier head with a nonzero α term (the carrier and α F_pq must both turn with the rows)."""
    torch.manual_seed(0)
    model = RH.HybridDeltaFModel(aggregation="mean", class_scale=torch.tensor([1e-2] * RH.N_PAIR_CLASSES), sign_carrier=True, sqm_scale=True,
                                 n_pair_features=n_pair_features).double()
    with torch.no_grad():
        model.alpha.copy_(torch.linspace(-0.2, 0.2, RH.N_PAIR_CLASSES, dtype=torch.float64))
    if stats is not None:
        model.set_pair_feature_stats(*stats)
    return model


def _sign_rows(t):
    """(K,) bool: the rows whose sign is a convention (their diagonal's class), the rows the carrier may see turned."""
    p, q = t["pairs"][:, 0].numpy(), t["pairs"][:, 1].numpy()
    rows = np.zeros(t["B"].shape[0], bool)
    diag = p == q
    rows[p[diag]] = np.isin(t["pcls"].numpy()[diag], RH.SIGN_ROW_DIAGONALS)
    return rows


def _row_signs_turned(t, sigma):
    """The same tensors under another sign convention of the rows: B → σB, so B⁺ → B⁺σ and F_int → σ F_int σ."""
    s = torch.as_tensor(sigma, dtype=torch.float64)
    return {**t, "B": s[:, None] * t["B"], "F_int": s[:, None] * t["F_int"] * s[None, :]}


@pytest.mark.parametrize("name", ["H2O2", "ETHYLENE", "PYRAMIDAL_H2CO"])
def test_the_sign_carrier_head_follows_every_row_sign_convention(name):
    """TASKS 349 step 2: a sign pair's ΔF turns with σ_p σ_q, so the Cartesian ΔH is the same whatever sign each sign-convention
    row was given (the mirror, the linear reference and an out-of-plane coordinate's atom order are such conventions); the default head
    is not."""
    m = _molecule(*globals()[name])
    A = np.random.default_rng(5).normal(size=m["H_low"].shape)          # the stand-in's bond-only Hessian couples a dihedral to nothing
    m = dict(m, H_low=m["H_low"] + 0.02 * (A + A.T))
    t0 = _hybrid_tensors(m)
    sign_rows = _sign_rows(t0)
    assert sign_rows.any() and not sign_rows.all()
    draw = np.random.default_rng(3).choice([-1.0, 1.0], size=t0["B"].shape[0])
    draw[np.flatnonzero(sign_rows)[0]] = -1.0                                        # at least one row turned
    sigma = np.where(sign_rows, draw, 1.0)
    t1 = _row_signs_turned(t0, sigma)
    p, q = t0["pairs"][:, 0].numpy(), t0["pairs"][:, 1].numpy()
    carrier = _carrier_model()
    torch.manual_seed(0)
    default = RH.HybridDeltaFModel(aggregation="mean", class_scale=torch.tensor([1e-2] * RH.N_PAIR_CLASSES)).double()
    with torch.no_grad():
        dF0, dF1 = (carrier.delta_f(t["Z"], t["pos"], t["H_low"], t).numpy() for t in (t0, t1))
        dH0, dH1 = (carrier(t["Z"], t["pos"], t["H_low"], t).numpy() for t in (t0, t1))
        plain0, plain1 = (default(t["Z"], t["pos"], t["H_low"], t).numpy() for t in (t0, t1))
    np.testing.assert_allclose(dF1, sigma[p] * sigma[q] * dF0, rtol=1e-12, atol=1e-18)
    assert np.abs(dH1 - dH0).max() / (np.abs(dH0).max() + 1e-30) < 1e-12
    assert np.abs(plain1 - plain0).max() / (np.abs(plain0).max() + 1e-30) > 1e-6


@pytest.mark.parametrize("pair_features", [False, True])
@pytest.mark.parametrize("name", ["H2O2", "ETHYLENE", "PYRAMIDAL_H2CO"])
def test_the_sign_carrier_head_is_reflection_equivariant(name, pair_features):
    """The checks the default head fails (the strict xfails above) pass with the carrier, with rung B's pair features too when they are
    sign-free; rotations still hold, and ethylene's prediction keeps its mirror plane."""
    m = _molecule(*globals()[name])
    # couplings of every pair (the stand-in's bond-only Hessian couples a dihedral or wag to nothing), symmetric under z → −z so
    # ethylene keeps its mirror plane
    A = np.random.default_rng(5).normal(size=m["H_low"].shape)
    A = A + A.T
    A = A + RC.transform_hessian(A, np.diag([1.0, 1.0, -1.0]))
    m = dict(m, H_low=m["H_low"] + 0.02 * A)
    settings = SIGN_FREE if pair_features else None
    t0 = _hybrid_tensors(m, settings=settings)
    stats = RH.pair_feature_stats({"m": t0}, ["m"]) if pair_features else None
    model = _carrier_model(int(t0["pfeat"].shape[1]) if pair_features else 0, stats)
    with torch.no_grad():
        dH = model(t0["Z"], t0["pos"], t0["H_low"], t0).numpy()
        scale = np.abs(dH).max() + 1e-30
        for R in (RC.rotation(3, reflect=True), RC.rotation(5), np.diag([1.0, 1.0, -1.0])):
            t1 = _hybrid_tensors(m, R, settings=settings)
            dH1 = model(t1["Z"], t1["pos"], t1["H_low"], t1).numpy()
            assert np.abs(dH1 - RC.transform_hessian(dH, R)).max() / scale < 1e-6
    if name == "ETHYLENE":
        S = np.diag([1.0, 1.0, -1.0])
        assert np.abs(RC.transform_hessian(dH, S) - dH).max() / scale < 1e-10


@pytest.mark.parametrize("name", ["H2O2", "PYRAMIDAL_H2CO"])
def test_sign_free_pair_features_are_the_same_for_a_mirror_image(name):
    """Under `sign_free` (with cos dihedrals) a mirror image has the same pair features; signed, a dihedral's F_pq or a wag's value turns.
    A general symmetric Hessian: the stand-in's bond-only one has no coupling of a dihedral to anything (F_pq ≈ 1e-17)."""
    m = _molecule(*globals()[name])
    A = np.random.default_rng(5).normal(size=m["H_low"].shape)
    m = dict(m, H_low=m["H_low"] + 0.05 * (A + A.T))
    R = RC.rotation(3, reflect=True)
    cos_only = IC.PrimitiveSettings(dihedral_encoding="cos")
    for settings, same in ((SIGN_FREE, True), (cos_only, False)):
        f0, f1 = (_hybrid_tensors(m, rot, settings=settings)["pfeat"].numpy() for rot in (None, R))
        assert np.allclose(f0, f1, atol=1e-5) == same


def test_the_wag_s_value_enters_as_its_magnitude():
    pytest.importorskip("geometric")
    import e7_rungB_pairs as RB
    symbols, pos, _ = PYRAMIDAL_H2CO
    pos = np.asarray(pos, float) * np.array([1.0, 1.0, -1.0])               # the mirror image: there the wag's value is negative
    _, types = RB.T2.internals(symbols, pos)
    wags = [k for k, ty in enumerate(types) if ty[0] == "oop"]
    assert wags, "the stand-in must hold an out-of-plane coordinate"
    K = len(types)
    value_slot = len(RB.PRIM_CLASSES) + len(IC.FEATURE_ELEMENTS) + 1
    signed = RB.molecule_pairs(symbols, pos, np.eye(K), pattern="c", settings=IC.PrimitiveSettings(dihedral_encoding="cos"))
    unsigned = RB.molecule_pairs(symbols, pos, np.eye(K), pattern="c", settings=SIGN_FREE)
    diag = [n for n, (i, j) in enumerate(signed[0]) if i == j and i in wags]
    v_signed = signed[1][diag, value_slot] / 2                                         # the pair vector holds feats[i] + feats[j]
    v_unsigned = unsigned[1][diag, value_slot] / 2
    assert v_signed.max() < -1e-3
    np.testing.assert_allclose(v_unsigned, np.abs(v_signed), rtol=1e-6)


# acetonitrile slightly off its axis: two linear bends (the reviewer's probe, 7 Dec)
BENT_CH3CN = (["C", "C", "N", "H", "H", "H"],
              [[0, 0, 0], [0, 0, 1.46], [0.01, 0.0, 2.62], [1.03, 0, -0.36], [-0.5, 0.89, -0.37], [-0.52, -0.88, -0.35]])
SIGN_FREE_MOLECULE = IC.PrimitiveSettings(dihedral_encoding="cos", linear_reference="molecule", sign_free=True)


@pytest.mark.parametrize(("name", "settings", "kind"), [("H2O2", SIGN_FREE, "dihedral"),
                                                       ("BENT_CH3CN", SIGN_FREE_MOLECULE, "linear")])
def test_sign_free_pair_features_unsign_only_the_sign_pairs_coupling(name, settings, kind):
    """The builder's unsigned couplings are exactly the head's `sign_pairs`, read from the diagonal classes; with a linear bend too."""
    pytest.importorskip("geometric")
    import e7_rungB_pairs as RB
    symbols, pos = globals()[name][:2]
    pos = np.asarray(pos, float)
    _, types = RB.T2.internals(symbols, pos, settings)
    K = len(types)
    rows = [k for k, ty in enumerate(types) if ty[0] == kind]
    assert rows, f"the stand-in must hold a {kind} row"
    F = -np.ones((K, K)) + 2.0 * K * np.eye(K)                                        # every coupling negative
    pairs, feat, pcls, _ = RB.molecule_pairs(symbols, pos, F, pattern="c", settings=settings)
    coupling = feat[:, -3]                                                             # the pair's F_ij among the extras
    t = {"F_int": torch.as_tensor(F), "pairs": torch.as_tensor(pairs), "pcls": torch.as_tensor(pcls)}
    signs = RH.sign_pairs(t).numpy()
    off = pairs[:, 0] != pairs[:, 1]
    assert signs.any() and (off & ~signs).any()
    assert signs[off & (np.isin(pairs[:, 0], rows) | np.isin(pairs[:, 1], rows))].all()
    np.testing.assert_array_equal(coupling[signs], 1.0)
    np.testing.assert_array_equal(coupling[off & ~signs], -1.0)                        # a bond or angle pair keeps its physical sign


def test_head_low_inputs_unsigns_only_the_sign_pairs_under_the_carrier():
    F = torch.tensor([[-1.0, -2.0, -3.0], [-2.0, 4.0, -5.0], [-3.0, -5.0, 6.0]])
    pairs = torch.tensor([[0, 0], [1, 1], [2, 2], [0, 1], [1, 2]])
    t = {"F_int": F, "pairs": pairs, "pcls": torch.tensor([2, 0, 0, 5, 4]), "podd": torch.tensor([True, False, False])}
    x = RH.head_low_inputs(t, parity_odd=False, sign_carrier=True)
    # row 0 is a dihedral, rows 1 and 2 bonds: the diagonal keeps its sign, the dihedral–bond pair loses it, the bond–bond pair keeps it
    np.testing.assert_array_equal(x[:, 0].numpy(), [-1.0, 4.0, 6.0, 2.0, -5.0])


def test_sign_rows_are_read_from_the_diagonal_classes():
    t = {"F_int": torch.eye(4), "pairs": torch.tensor([[0, 0], [1, 1], [2, 2], [3, 3], [0, 1]]), "pcls": torch.tensor([0, 1, 2, 3, 5])}
    np.testing.assert_array_equal(RH.sign_rows(t).numpy(), [False, False, True, True])   # bond, angle, dihedral, other


def test_sign_pairs_refuses_a_pattern_without_every_diagonal():
    t = {"F_int": torch.eye(3), "pairs": torch.tensor([[0, 0], [1, 1], [0, 2]]), "pcls": torch.tensor([2, 0, 5])}
    with pytest.raises(ValueError, match="every row's diagonal"):
        RH.sign_pairs(t)


def test_the_carrier_leaves_a_bond_pair_free_where_f_low_is_zero():
    """A bond–bond pair's ΔF is not tied to F_low,pq: with that coupling zero the head can still correct it (a sign pair's cannot)."""
    m = _molecule(*H2O2)
    t = _hybrid_tensors(m)
    p, q = t["pairs"][:, 0], t["pairs"][:, 1]
    signs = RH.sign_pairs(t).numpy()
    bond_bond = (t["pcls"] == 4).numpy()
    assert bond_bond.any() and signs.any() and not (signs & bond_bond).any()
    F = t["F_int"].clone()
    F[p, q] = 0.0
    F[q, p] = 0.0
    F = F + torch.diag(torch.diagonal(t["F_int"]))
    zeroed = {**t, "F_int": F}
    model = _carrier_model()
    with torch.no_grad():
        model.alpha.zero_()
        dF = model.delta_f(zeroed["Z"], zeroed["pos"], zeroed["H_low"], zeroed).numpy()
    assert np.abs(dF[bond_bond]).min() > 0
    np.testing.assert_array_equal(dF[signs], 0.0)


def test_the_carrier_and_the_sine_factor_are_not_combined():
    with pytest.raises(ValueError, match="sign_carrier"):
        RH.HybridDeltaFModel(parity_odd=True, sign_carrier=True)
