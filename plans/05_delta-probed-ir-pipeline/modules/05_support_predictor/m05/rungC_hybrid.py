"""Rung C, hybrid head — rank 3 of the external reviews (30 September 2026): the equivariant encoder of `rungC_equivariant` supplies per-atom
features; the head predicts one scalar per pair of internal primitives on the pair model's pattern (diagonal, shared-atom pairs, same-ring bond–bond
pairs; `e7_rungB_pairs.molecule_pairs`), from the pooled features of the atoms of the two primitives, the pair class and the low-level force constants
F_low,pq, F_low,pp, F_low,qq — the object rung B is anchored on. The Cartesian correction is ΔH = Bᵀ ΔF B (exactly symmetric; translations and
rotations annihilated by the Wilson B matrix), so every read-out and loss of `rungC_train` applies unchanged.

Invariance: the head sees only O(3)-invariant quantities (scalar channels, the norms of the vector channels, F_low elements), ΔF is invariant, and
B transforms with the frame, so ΔH is **rotation**-equivariant by construction (tested in `tests/test_rungC_hybrid.py` with B rebuilt for the rotated
geometry). **Not reflection-equivariant (13 Oct 2026, TASKS 52):** a dihedral's (and an out-of-plane wag's) B row changes sign under a reflection,
so a pair of one such primitive with a bond or angle needs a parity-odd ΔF, and the head predicts it from invariants. Removing the mixed-parity
pairs restores the symmetry to 1e-15 (ethylene, H₂O₂); on a planar molecule the defect couples in-plane and out-of-plane modes (≤ 2.4 cm⁻¹ on
the six anchors), with no measurable effect on the T3 reads (heights and out-of-plane ω unchanged to 1e-3 under σ_h symmetrisation). The
reflection test above used water, which has no dihedral; the strict xfails in the test file mark the defect until the head is fixed (a
parity-odd factor, e.g. sin φ, on mixed pairs — the next model version).

Options: `parity_odd` (13 Oct 2026, TASKS 52: the fix of the reflection defect above — off by default, so saved models and their records are
unchanged), `sign_carrier` (TASKS 349 step 2: on every pair holding a sign-convention row — dihedral, out-of-plane, linear, other —
F_pq enters as |F_pq| and ΔF_pq = F_low,pq · h, covariant under every row-sign convention: the mirror, an out-of-plane coordinate's
atom order, the sign of a linear bend's reference from the molecule (the lab reference mixes the two bends under a rotation, which no
sign fixes); a bond or angle row's sign is physical, so their pairs stay signed and free; replaces `parity_odd`), `tensor_input`
(the rank-2 input of the encoder, rank 1), `sqm_scale` (Gemini's suggestion: ΔF_pq = α_c F_low,pq + residual, one α per pair class,
initialised at 0 so the default is the pure residual). Class scales (one per pair class, the RMS of the true internal ΔF over the fit
molecules) and input scales (RMS of the three F_low inputs over the fit molecules) are set by the trainer from the fit ids only.
"""
from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path

import torch
import torch.nn as nn

sys.path.insert(0, str(Path(__file__).resolve().parent))
import internal_coords as IC
from rungC_equivariant import AGGREGATION, N_BLOCKS, N_S, N_V, DeltaHessianModel  # noqa: E402

N_PAIR_CLASSES = 9          # e7_rungB_pairs: diag bond, diag angle, diag dihedral, diag other, off bond–bond, off other, off at set distance 1 / 2 / 3 (patterns d/e/f, 1 Oct 2026)
N_CLASS_EMB = 8
SIGN_ROW_DIAGONALS = (2, 3)  # e7_rungB_pairs: diag dihedral, diag other (out-of-plane, linear, other) — its SIGN_ROW_CLASSES on the diagonal
N_FLOW = 16
HIDDEN = 128


def primitive_pool_matrix(prim_atoms: list[set[int]], n_atoms: int, dtype=torch.float32) -> torch.Tensor:
    """(K, N) mean-pooling matrix: row p averages the features of the atoms of primitive p."""
    M = torch.zeros(len(prim_atoms), n_atoms, dtype=dtype)
    for p, atoms in enumerate(prim_atoms):
        for a in atoms:
            M[p, a] = 1.0 / len(atoms)
    return M


def primitive_parity(symbols: list, coords_bohr, settings: IC.PrimitiveSettings = IC.CARRIED) -> tuple:
    """(odd (K,) bool, s (K,) float): which primitives are parity-odd, and sin(value) of each — in the pattern builder's primitive order under
    the same `settings` (an order-based choice, `internal_coords.build_order`, builds on the atoms in its order, so the parities follow
    its rows). Decided numerically,
    not by type: the B row at the geometry reflected through z = 0 is compared with the reflected B row (−1 → odd), so linear-angle
    components are classified too. s is the pseudo-scalar the odd member of a mixed pair carries (0 when planar)."""
    import numpy as np
    order = IC.build_order(symbols, coords_bohr, settings)
    if order is not None:
        return primitive_parity([symbols[k] for k in order], np.asarray(coords_bohr, float)[order], replace(settings, angle_choice="geometric"))
    from geometric.internal import PrimitiveInternalCoordinates
    from geometric.molecule import Molecule
    x = np.asarray(coords_bohr, float)
    mol = Molecule()
    mol.elem = [s.capitalize() for s in symbols]
    mol.xyzs = [x * 0.529177210903]
    ic = PrimitiveInternalCoordinates(mol, build=True, connect=True, addcart=False)
    S = np.diag([1.0, 1.0, -1.0])
    IC.set_linear_references(ic.Internals, x, settings)
    B0 = np.asarray(ic.wilsonB(x.reshape(-1)))
    IC.set_linear_references(ic.Internals, x @ S, settings)   # the molecule's reference is mirrored with it
    B1 = np.asarray(ic.wilsonB((x @ S).reshape(-1)))
    IC.set_linear_references(ic.Internals, x, settings)       # the values below are the unmirrored geometry's
    ref = (B0.reshape(len(B0), -1, 3) @ S).reshape(len(B0), -1)
    cos = (B1 * ref).sum(1) / (np.linalg.norm(B1, axis=1) * np.linalg.norm(ref, axis=1) + 1e-300)
    if np.abs(np.abs(cos) - 1.0).max() > 1e-6:
        raise ValueError(f"a primitive's B row is neither even nor odd under the reflection (|cos| off by {np.abs(np.abs(cos) - 1.0).max():.1e})")
    odd = cos < 0
    s = np.array([np.sin(float(p.value(x.reshape(-1)))) if o else 0.0 for p, o in zip(ic.Internals, odd, strict=True)])
    return odd, s


def hybrid_inputs(t: dict) -> torch.Tensor:
    """(P, 3) the three low-level force constants of every pattern pair: F_pq, F_pp, F_qq (internal coordinates, a.u.)."""
    F, pairs = t["F_int"], t["pairs"]
    p, q = pairs[:, 0], pairs[:, 1]
    return torch.stack([F[p, q], F[p, p], F[q, q]], -1)


def sign_rows(t: dict) -> torch.Tensor:
    """(K,) bool: the rows whose sign is a convention, read from the class of each row's diagonal pair."""
    p, q, cls = t["pairs"][:, 0], t["pairs"][:, 1], t["pcls"]
    diagonal = p == q
    K = t["F_int"].shape[0]
    if int(diagonal.sum()) != K or torch.unique(p[diagonal]).numel() != K:
        raise ValueError(f"the pattern must hold every row's diagonal once: {int(diagonal.sum())} diagonals for {K} rows")
    rows = torch.zeros(K, dtype=torch.bool, device=p.device)
    rows[p[diagonal]] = torch.isin(cls[diagonal], torch.tensor(SIGN_ROW_DIAGONALS, device=cls.device))
    return rows


def sign_pairs(t: dict) -> torch.Tensor:
    """(P,) bool: the off-diagonal pairs holding a `sign_rows` row."""
    p, q = t["pairs"][:, 0], t["pairs"][:, 1]
    rows = sign_rows(t)
    return (p != q) & (rows[p] | rows[q])


def head_low_inputs(t: dict, parity_odd: bool, sign_carrier: bool = False) -> torch.Tensor:
    """(P, 3) the low-level triple the head reads per pair: `hybrid_inputs`, with F_pq as |F_pq| for a mixed pair under `parity_odd`
    (TASKS 52: a mixed pair's F_pq is odd) and for a `sign_pairs` pair under `sign_carrier` (its sign is the rows' convention)."""
    x_low = hybrid_inputs(t)
    p, q = t["pairs"][:, 0], t["pairs"][:, 1]
    if sign_carrier:
        unsigned = sign_pairs(t)
    elif parity_odd:
        unsigned = t["podd"][p] ^ t["podd"][q]
    else:
        return x_low
    return torch.cat([torch.where(unsigned, x_low[:, 0].abs(), x_low[:, 0])[:, None], x_low[:, 1:]], -1)


def pair_feature_stats(tensors: dict, ids: list) -> tuple[torch.Tensor, torch.Tensor]:
    """Mean and standard deviation of rung B's pair features over the pattern pairs of the fit molecules (never the hold-outs); zero spread → 1."""
    X = torch.cat([tensors[i]["pfeat"].double() for i in ids], 0)
    mu, sd = X.mean(0), X.std(0, unbiased=False)
    sd[sd < 1e-12] = 1.0
    return mu.float(), sd.float()


def input_scales(tensors: dict, ids: list) -> torch.Tensor:
    """RMS of the three F_low inputs over the pattern pairs of the fit molecules (never the hold-outs); a zero RMS becomes 1."""
    sq = torch.zeros(3, dtype=torch.float64)
    cnt = 0
    for i in ids:
        x = hybrid_inputs(tensors[i]).double()
        sq += (x ** 2).sum(0)
        cnt += x.shape[0]
    s = torch.sqrt(sq / max(cnt, 1))
    s[s == 0] = 1.0
    return s.float()


class HybridDeltaFModel(nn.Module):
    def __init__(self, aggregation: str = AGGREGATION, tensor_input: bool = False, sqm_scale: bool = False,  # noqa: PLR0913  saved records rebuild from these keywords
                 class_scale: torch.Tensor | None = None, n_s: int = N_S, hidden: int = HIDDEN, n_pair_features: int = 0,
                 n_v: int = N_V, n_blocks: int = N_BLOCKS, parity_odd: bool = False, sign_carrier: bool = False):
        super().__init__()
        if parity_odd and n_pair_features:
            raise ValueError("parity_odd with rung B's pair features: those carry signed primitive values (parity-odd); not combined")
        if parity_odd and sign_carrier:
            raise ValueError("parity_odd with sign_carrier: the carrier already makes every pair covariant; not combined")
        self.parity_odd, self.sign_carrier = bool(parity_odd), bool(sign_carrier)
        self.body = DeltaHessianModel(n_s=n_s, n_v=n_v, n_blocks=n_blocks, aggregation=aggregation, tensor_input=tensor_input)   # encode() only

        self.cls_emb = nn.Embedding(N_PAIR_CLASSES, N_CLASS_EMB)
        self.flow_in = nn.Linear(3, N_FLOW)
        self.n_pair_features = int(n_pair_features)                                            # 1 Oct 2026: rung B's pair vector, 0 = off
        self.pfeat_in = nn.Linear(self.n_pair_features, 32) if self.n_pair_features else None
        self.register_buffer("pfeat_mu", torch.zeros(max(self.n_pair_features, 1)))
        self.register_buffer("pfeat_sd", torch.ones(max(self.n_pair_features, 1)))
        n_in = 2 * n_s + self.body.n_v + N_CLASS_EMB + N_FLOW + (32 if self.n_pair_features else 0)
        self.head = nn.Sequential(nn.Linear(n_in, hidden), nn.SiLU(), nn.Linear(hidden, hidden), nn.SiLU(), nn.Linear(hidden, 1))
        self.alpha = nn.Parameter(torch.zeros(N_PAIR_CLASSES)) if sqm_scale else None
        self.register_buffer("class_scale", torch.ones(N_PAIR_CLASSES) if class_scale is None else torch.as_tensor(class_scale, dtype=torch.float32))
        self.register_buffer("flow_scale", torch.ones(3))
        self.tensor_input, self.sqm_scale = bool(tensor_input), bool(sqm_scale)

    def set_input_scales(self, s: torch.Tensor) -> None:
        self.flow_scale.copy_(s.to(self.flow_scale.dtype))

    def set_pair_feature_stats(self, mu: torch.Tensor, sd: torch.Tensor) -> None:
        self.pfeat_mu.copy_(mu.to(self.pfeat_mu.dtype))
        self.pfeat_sd.copy_(sd.to(self.pfeat_sd.dtype))

    def delta_f(self, Z, pos, H_low, t: dict) -> torch.Tensor:
        """(P,) the predicted internal correction on the pattern pairs, in a.u."""
        s, v, *_ = self.body.encode(Z, pos, H_low, t.get("qidx"), t.get("hidx"))
        vnorm = torch.sqrt((v ** 2).sum(1) + 1e-8)                                     # (N, n_v) invariant
        M = t["prim_pool"].to(s.dtype)
        hs, hv = M @ s, M @ vnorm                                                     # (K, n_s), (K, n_v)
        p, q = t["pairs"][:, 0], t["pairs"][:, 1]
        x_low = head_low_inputs(t, self.parity_odd, self.sign_carrier).to(s.dtype) / self.flow_scale.to(s.dtype)
        parts = [hs[p] + hs[q], hs[p] * hs[q], hv[p] + hv[q], self.cls_emb(t["pcls"]).to(s.dtype), self.flow_in(x_low)]
        if self.pfeat_in is not None:
            z = (t["pfeat"].to(s.dtype) - self.pfeat_mu.to(s.dtype)) / self.pfeat_sd.to(s.dtype)
            parts.append(self.pfeat_in(z))
        x = torch.cat(parts, -1)
        r = self.head(x).squeeze(-1) * self.class_scale.to(s.dtype)[t["pcls"]]
        if self.parity_odd:                                                             # ... and its ΔF carries the odd member's sin(value)
            sodd = torch.where(t["podd"][p], t["psin"][p], t["psin"][q]).to(s.dtype)
            r = torch.where(t["podd"][p] ^ t["podd"][q], r * sodd, r)
        if self.sign_carrier:                                                           # a sign pair's ΔF turns with F_low,pq's row signs
            carrier = t["F_int"][p, q].to(s.dtype) / self.flow_scale.to(s.dtype)[0]
            r = torch.where(sign_pairs(t), r * carrier, r)
        if self.alpha is not None:                                                      # α F_pq is equivariant as it is (F_pq transforms with B)
            r = r + self.alpha.to(s.dtype)[t["pcls"]] * t["F_int"][p, q].to(s.dtype)
        return r

    def forward(self, Z, pos, H_low, t: dict) -> torch.Tensor:
        """Cartesian ΔH = Bᵀ ΔF B with ΔF symmetric on the pattern and zero elsewhere."""
        r = self.delta_f(Z, pos, H_low, t)
        K = t["B"].shape[0]
        dF = torch.zeros(K, K, dtype=r.dtype, device=r.device)
        p, q = t["pairs"][:, 0], t["pairs"][:, 1]
        dF = dF.index_put((p, q), r).index_put((q, p), r)                               # symmetric; the diagonal is written twice with the same value
        B = t["B"].to(r.dtype)
        return B.T @ dF @ B
