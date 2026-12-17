"""rungC_targets (1 Oct 2026, lever 4): the ridge-anchored pattern target from the normal equations equals the same problem solved as an augmented
dense least squares; on corpus benzene it reconstructs far better than the projected target while staying at its scale; the plain least squares
(λ = 0) is the explosive case the ridge removes; the cache round-trips and invalidates on a changed λ; the trainer carries the switch."""
import sys
from pathlib import Path

import numpy as np
import pytest
import scipy.linalg

PLAN = Path(__file__).resolve().parents[1]
M05 = PLAN / "modules" / "05_support_predictor" / "m05"
CORPUS = PLAN / "modules" / "05_support_predictor" / "corpus" / "molecules"
sys.path.insert(0, str(M05))
import rungC_targets as RT  # noqa: E402


def _augmented_fit(dH, B, masses, mask, lam_rel):
    """The same objective as a dense least squares: rows = upper triangle of the weighted Cartesian residual (√2 off-diagonal), plus √λ (x − x_proj)."""
    d = 1.0 / np.sqrt(np.repeat(masses * RT.AMU2AU, 3))
    n = B.shape[1]
    rows = np.triu_indices(n)
    W = np.outer(d, d) * np.where(np.eye(n, dtype=bool), 1.0, np.sqrt(2.0))
    I, J = np.where(np.triu(mask))
    cols = []
    for i, j in zip(I, J, strict=True):
        E = np.outer(B[i], B[j])
        if i != j:
            E = E + E.T
        cols.append((E * W)[rows])
    A = np.stack(cols, 1)
    h = (dH * W)[rows]
    x0 = RT.projected_target(dH, B)[I, J]
    # the module's λ is relative to the mean diagonal of the normal matrix AᵀA, which equals the mean squared column norm of A
    lam = lam_rel * float((A * A).sum()) / A.shape[1]
    Aa = np.vstack([A, np.sqrt(lam) * np.eye(len(I))])
    ha = np.concatenate([h, np.sqrt(lam) * x0])
    x = scipy.linalg.lstsq(Aa, ha, lapack_driver="gelsd")[0]
    X = np.zeros((B.shape[0], B.shape[0]))
    X[I, J] = x
    X[J, I] = x
    return X


def _rigid_free(rng, n_atoms):
    """The projector onto the 3N − 6 Cartesian directions that are no translation or rotation of random positions: an internal
    coordinate does not change under the rigid motions, so a Wilson B is zero on them (`IC.pseudo_inverse` counts on it)."""
    pos = rng.normal(size=(n_atoms, 3))
    axes = np.eye(3)
    motions = [np.tile(e, n_atoms) for e in axes] + [np.cross(pos, e).ravel() for e in axes]
    Q, _ = np.linalg.qr(np.stack(motions, axis=1))
    return np.eye(3 * n_atoms) - Q @ Q.T


def _random_system(seed=0, n_atoms=6, K=14):
    rng = np.random.default_rng(seed)
    B = rng.normal(size=(K, 3 * n_atoms)) @ _rigid_free(rng, n_atoms)
    B[-1] = B[0] + 0.3 * B[1]                                       # one redundant internal, as real internal sets have
    masses = rng.uniform(1.0, 16.0, size=n_atoms)
    S = rng.normal(size=(3 * n_atoms, 3 * n_atoms))
    mask = np.zeros((K, K), bool)
    for i in range(K):
        mask[i, i] = True
        for j in range(i + 1, K):
            mask[i, j] = mask[j, i] = rng.random() < 0.5
    return B, masses, S + S.T, mask


def test_normal_equations_equal_the_augmented_least_squares():
    B, masses, dH, mask = _random_system()
    for lam in (1e-2, 1e-4):
        X = RT.pattern_ls_target(dH, B, masses, mask, lam_rel=lam)
        X_ref = _augmented_fit(dH, B, masses, mask, lam)
        assert np.allclose(X, X_ref, rtol=1e-6, atol=1e-9 * np.abs(X_ref).max())
        assert np.all(X[~mask] == 0.0)
    with pytest.raises(ValueError, match="symmetric"):
        RT.pattern_ls_target(dH, B, masses, np.triu(mask))
    with pytest.raises(ValueError, match="lam_rel"):
        RT.pattern_ls_target(dH, B, masses, mask, lam_rel=-1.0)


@pytest.mark.skipif(not (CORPUS / "A_8448043181" / "geometry.json").exists(), reason="corpus benzene not on this machine")
def test_benzene_ridge_target_reconstructs_well_at_the_projected_scale_and_plain_ls_explodes():
    pytest.importorskip("geometric")
    import json

    import e7_rungB_pairs as RB
    import e7_t2_sqm as T2
    d = CORPUS / "A_8448043181"
    g = json.loads((d / "geometry.json").read_text(encoding="utf-8"))
    masses, coords = np.asarray(g["masses_amu"]), np.asarray(g["coords_bohr"], float)
    lo = np.load(d / "hessian_b3lyp.npz")["H_projected"]
    dH = np.load(d / "hessian_wb97x.npz")["H_projected"] - lo
    B0, _types = T2.internals(g["symbols"], coords)
    F_low, _rec = T2.to_internal(lo, B0)
    pairs, _f, _c, B, _atoms = RB.molecule_pairs(g["symbols"], coords, F_low, return_atoms=True, pattern="d")
    K = B.shape[0]
    mask = np.zeros((K, K), bool)
    mask[pairs[:, 0], pairs[:, 1]] = True
    mask |= mask.T
    proj = np.where(mask, RT.projected_target(dH, B), 0.0)
    X = RT.pattern_ls_target(dH, B, masses, mask)
    res_x, res_proj = RT.weighted_residual(dH, B, masses, X), RT.weighted_residual(dH, B, masses, proj)
    assert res_x < 0.7 * res_proj                                                   # clearly closer to ΔH than the projected target
    assert np.abs(X).max() < 20 * np.abs(proj).max()                               # and at its physical scale
    assert np.allclose(X, _augmented_fit(dH, B, masses, mask, RT.LAM_REL), rtol=1e-5, atol=1e-8 * np.abs(X).max())


def test_cache_round_trip_and_invalidation_on_lambda(tmp_path):
    B, masses, dH, mask = _random_system(seed=1, n_atoms=4, K=8)
    X1, cached1 = RT.cached_pattern_ls_target(tmp_path, "mol", "d", dH, B, masses, mask)
    X2, cached2 = RT.cached_pattern_ls_target(tmp_path, "mol", "d", dH, B, masses, mask)
    assert (cached1, cached2) == (False, True) and np.array_equal(X1, X2)
    X3, cached3 = RT.cached_pattern_ls_target(tmp_path, "mol", "d", dH, B, masses, mask, lam_rel=1e-2)
    assert cached3 is False and not np.allclose(X3, X1)
    assert (tmp_path / f"d_lam{RT.LAM_REL:g}" / "mol.npz").exists() and (tmp_path / "d_lam0.01" / "mol.npz").exists()


def test_trainer_switch_present_with_the_registered_default():
    pytest.importorskip("torch")
    from rungC_config import parse_config
    cfg = parse_config(["mol", "out"])
    assert (cfg.aux_target, cfg.ls_lam) == ("projected", RT.LAM_REL)
    assert parse_config(["mol", "out", "--aux", "both", "--aux-target", "kfit"]).aux_target == "kfit"


def test_prior_cutoff_and_store_guard(tmp_path, monkeypatch):
    """12:2x: an exactly redundant internal set gives the same prior whatever the machine's tiny singular value does (explicit cutoff), and a target that
    would exceed SCALE_LIMIT × the prior is refused by the cache rather than stored."""
    B, masses, dH, mask = _random_system(seed=2, n_atoms=5, K=12)
    B[-1] = B[0]                                                    # an exactly redundant row
    p1 = RT.projected_target(dH, B)
    B2 = B.copy()
    B2[-1] = B[0] * (1 + 1e-14)                                     # the same redundancy up to rounding
    assert np.allclose(RT.projected_target(dH, B2), p1, rtol=1e-6, atol=1e-9 * np.abs(p1).max())
    monkeypatch.setattr(RT, "SCALE_LIMIT", 1e-6)                    # make any target "too large"
    with pytest.raises(RuntimeError, match="not stored"):
        RT.cached_pattern_ls_target(tmp_path, "mol", "d", dH, B, masses, mask)
    assert not (tmp_path / f"d_lam{RT.LAM_REL:g}" / "mol.npz").exists()



# ---------------------------------------------------------------- the read-out target (TASKS 68, 15 Oct 2026)

def _modes(B, masses, seed=3):
    """A random positive low-level Hessian on the system's coordinates: its vibrational eigenvalues and mass-weighted eigenvectors."""
    rng = np.random.default_rng(seed)
    n = B.shape[1]
    A = rng.normal(size=(n, n))
    m = np.repeat(masses * RT.AMU2AU, 3)
    Hm = (A @ A.T + n * np.eye(n)) * 1e-3 / np.sqrt(np.outer(m, m))
    w, V = np.linalg.eigh(Hm)
    return w[3:], V[:, 3:]                                         # three "rigid" directions dropped, as normal_modes drops six


def _augmented_kfit(dH, B, masses, w, V, mask, lam_rel):   # noqa: PLR0913  the arguments of kfit_target, which it checks
    """The read-out objective as a dense least squares: rows = every entry of K (both triangles), plus √λ (x − x_proj)."""
    U, K = RT.readout_basis(dH, B, masses, w, V)
    I, J = np.where(np.triu(mask))
    cols = []
    for i, j in zip(I, J, strict=True):
        E = np.outer(U[:, i], U[:, j])
        cols.append((E + E.T if i != j else E).ravel())
    A = np.stack(cols, 1)
    lam = lam_rel * float((A * A).sum()) / A.shape[1]
    x0 = RT.projected_target(dH, B)[I, J]
    Aa = np.vstack([A, np.sqrt(lam) * np.eye(len(I))])
    x = scipy.linalg.lstsq(Aa, np.concatenate([K.ravel(), np.sqrt(lam) * x0]), lapack_driver="gelsd")[0]
    X = np.zeros((B.shape[0], B.shape[0]))
    X[I, J] = x
    X[J, I] = x
    return X


def test_kfit_normal_equations_equal_the_augmented_least_squares():
    B, masses, dH, mask = _random_system(seed=4)
    w, V = _modes(B, masses)
    for lam in (1e-2, 1e-4):
        X = RT.kfit_target(dH, B, masses, w, V, mask, lam_rel=lam)
        X_ref = _augmented_kfit(dH, B, masses, w, V, mask, lam)
        assert np.allclose(X, X_ref, rtol=1e-6, atol=1e-9 * np.abs(X_ref).max())
        assert np.all(X[~mask] == 0.0)


def test_kfit_is_exact_inside_the_form_and_beats_the_ls_target_in_its_own_metric():
    B, masses, _, mask = _random_system(seed=5)
    w, V = _modes(B, masses)
    rng = np.random.default_rng(6)
    inside = np.where(mask, rng.normal(size=mask.shape), 0.0)
    inside = 0.5 * (inside + inside.T)
    dH = B.T @ inside @ B                                          # a correction the pattern can write exactly
    assert RT.readout_residual(dH, B, masses, w, V, RT.kfit_target(dH, B, masses, w, V, mask, lam_rel=1e-10)) < 1e-6
    B, masses, dH, mask = _random_system(seed=7)
    w, V = _modes(B, masses)
    kfit = RT.readout_residual(dH, B, masses, w, V, RT.kfit_target(dH, B, masses, w, V, mask, lam_rel=1e-6))
    ls = RT.readout_residual(dH, B, masses, w, V, RT.pattern_ls_target(dH, B, masses, mask, lam_rel=1e-6))
    assert kfit <= ls * (1 + 1e-9)


def test_the_readout_basis_is_k_of_s():
    """U ΔF Uᵀ equals e7_t2_posthoc.k_of's K for the same molecule fields (the trainer's read-out)."""
    PH = pytest.importorskip("e7_t2_posthoc", reason="module 05's posthoc module imports torch through its loaders")
    B, masses, dH, mask = _random_system(seed=8)
    w, V = _modes(B, masses)
    X = np.where(mask, np.random.default_rng(9).normal(size=mask.shape), 0.0)
    X = 0.5 * (X + X.T)
    U, _ = RT.readout_basis(dH, B, masses, w, V)
    m = {"masses": masses, "w": w, "V": V, "B": B}
    assert np.allclose(U @ X @ U.T, PH.k_of(m, X), rtol=1e-9, atol=1e-12)
    assert RT.HARTREE2CM == pytest.importorskip("learning_curve_layerA").HARTREE2CM


def test_the_cache_keeps_the_ls_folder_and_separates_kfit(tmp_path):
    B, masses, dH, mask = _random_system(seed=1, n_atoms=4, K=8)
    w, V = _modes(B, masses)
    X_ls, _ = RT.cached_pattern_target(tmp_path, "mol", "d", dH, B, masses, mask)
    X_kf, c1 = RT.cached_pattern_target(tmp_path, "mol", "d", dH, B, masses, mask, kind="kfit", w=w, V=V)
    _, c2 = RT.cached_pattern_target(tmp_path, "mol", "d", dH, B, masses, mask, kind="kfit", w=w, V=V)
    _, c3 = RT.cached_pattern_target(tmp_path, "mol", "d", dH, B, masses, mask, kind="kfit", w=w * 1.01, V=V)
    assert (c1, c2, c3) == (False, True, False) and not np.allclose(X_ls, X_kf)
    assert (tmp_path / f"d_lam{RT.LAM_REL:g}" / "mol.npz").exists() and (tmp_path / f"d_kfit_lam{RT.LAM_REL:g}" / "mol.npz").exists()
    with pytest.raises(ValueError, match="needs the low level"):
        RT.cached_pattern_target(tmp_path, "mol2", "d", dH, B, masses, mask, kind="kfit")
