"""Rung C — the E(3)-equivariant Δ-Hessian model of the pre-registration of 25 September 2026 (PaiNN-type body, rank-2 tensor head), built as
weekend-plan lever 4 (25/26 September 2026): loader, model, loss and a smoke test, unit-tested for equivariance; **no training on the pool** before
the Sunday decision (the pre-registration allows building; the test run waits).

Inputs (registered): atomic numbers, Cartesian coordinates of the B3LYP minimum, and the B3LYP Hessian as pair scalars only — per atom pair the
three invariants of its 3×3 block (trace, r̂ᵀ B r̂, ‖B‖_F); per atom the trace and norm of its diagonal block. Nothing else.
Body: three PaiNN-type interaction blocks, 64 scalar + 64 vector channels, 20 Gaussians, cosine cutoff 5 Å; neighbour messages pooled by their
mean (dated amendment 28 Sep 2026; `aggregation="sum"` is the body registered on 25 Sep, kept for the records made with it).
No cross products, so the network is
O(3)-equivariant (rotations and reflections) and permutation-equivariant by construction; no augmentation.
Source of the body: K. T. Schütt, O. T. Unke and M. Gastegger, 'Equivariant message passing for the prediction of tensorial properties and
molecular spectra', Proceedings of the 38th International Conference on Machine Learning, PMLR 139, 9377–9388 (2021),
https://proceedings.mlr.press/v139/schutt21a.html (arXiv:2102.03150) — PaiNN. Taken from it: scalar and vector features per atom, and the two
halves of an interaction (`Interaction`): the message from the neighbours' scalars and vectors through a filter, and the update that mixes
the vectors and feeds their norms and scalar products back into the scalars. The main differences: the filter reads the low-level
Hessian's pair invariants beside the radial basis of the distance (Gaussians here), and an atom starts from its element plus the invariants of
its own Hessian block; and the read-out is not the paper's per-atom one: the head below gives a correction to the Hessian per atom pair, and
`m05/rungC_hybrid.py`'s head on this body, the carried recipe's, one number per pair of internal coordinates (ΔF, with ΔH = Bᵀ ΔF B).
Pooling the messages by their mean is this file's default; a recipe with `aggregation="sum"` pools as the paper does.
Output: per atom pair within the cutoff ΔH_ij = a_ij I + b_ij r̂_ij r̂_ijᵀ + Σ_k c_ij^k (u_i^k u_j^kᵀ + u_j^k u_i^kᵀ), a, b, c invariant read-outs of the
symmetric pair features (s_i + s_j, s_i ⊙ s_j, the radial basis of d_ij), u a linear projection of the vector channels to 16 tensor channels; the
diagonal block ΔH_ii = −Σ_j ΔH_ij (translational invariance). Registered restriction: each off-diagonal block is itself symmetric.
Loss: mass-weighted MSE on the Cartesian ΔH (scaled by LOSS_SCALE to keep it O(1)) + 0.1 × MSE on the minimum-norm internal ΔF (B⁺ᵀ ΔH B⁺) so the
read-out's quantity is trained directly too.

    python m05/rungC_equivariant.py --smoke                # water (synthetic bond force field) and benzene (corpus A_8448043181): forward,
                                                           # rotation/reflection/permutation/translation errors, parameter count — seconds, 1 thread
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn

# one definition of each, beside the label route that writes the Hessians (TASKS 221, 14 Nov 2026)
from units import AMU2AU
BOHR2ANG = 0.529177210903
CUTOFF_BOHR = 5.0 / BOHR2ANG
N_RBF, N_S, N_V, N_BLOCKS, N_TENSOR = 20, 64, 64, 3, 16
AGGREGATIONS = ("sum", "mean")
AGGREGATION = "mean"       # 28 Sep 2026: a sum-pooled body pretrained on QM9 (≈ 11 neighbours per atom) blew up to 1e18 on 23-atom fused rings
                           # (15–21 neighbours); the mean makes the block's scale independent of the neighbour count
LOSS_SCALE = 1.0e4          # mass-weighted Hessian corrections are ~1e-5 au; the loss is reported in (1e-4 au)² units
AUX_WEIGHT = 0.1
MASSES_AMU = {"H": 1.00782503, "C": 12.0, "N": 14.003074, "O": 15.99491462, "F": 18.99840316, "P": 30.97376200, "S": 31.97207117,
              "CL": 34.96885268}
Z_OF = {"H": 1, "C": 6, "N": 7, "O": 8, "F": 9, "P": 15, "S": 16, "CL": 17}
CHARGE_STATES = {(0, 1): 0, (1, 2): 1, (-1, 2): 2, (0, 3): 3}     # (charge, multiplicity) → embedding row; 0 = closed-shell neutral (pool 3, 3 Oct 2026)


def charge_index(g: dict) -> int:
    """The charge-state row of a corpus geometry.json (`charge`, `multiplicity`; absent = neutral singlet, every row before pool 3). An unknown
    state is refused, not mapped to neutral."""
    key = (int(g.get("charge", 0)), int(g.get("multiplicity", 1)))
    if key not in CHARGE_STATES:
        raise ValueError(f"charge state {key} (charge, multiplicity) has no embedding row; known: {sorted(CHARGE_STATES)}")
    return CHARGE_STATES[key]


# TASKS 23 / chain 36 (7 Oct 2026): the hinge class of each atom, from the bond graph — what the five worst low-mode molecules share (a single bond
# between rings, a four- or five-ring, a linear group). Priority order: the first class that applies.
HINGE_CLASSES = ("none", "rotor", "ring5", "ring4", "linear", "sp3")
COV_RADIUS_ANG = {"H": 0.31, "C": 0.76, "N": 0.71, "O": 0.66, "F": 0.57, "P": 1.07, "S": 1.05, "CL": 1.02}


def bond_graph(symbols, pos_bohr, scale: float = 1.25) -> list[set]:
    """Neighbour sets from covalent radii × scale (Å)."""
    x = np.asarray(pos_bohr, float) * BOHR2ANG
    sym = [s.upper() for s in symbols]
    n = len(sym)
    adj = [set() for _ in range(n)]
    d = np.linalg.norm(x[:, None, :] - x[None, :, :], axis=-1)
    for i in range(n):
        for j in range(i + 1, n):
            if d[i, j] <= scale * (COV_RADIUS_ANG[sym[i]] + COV_RADIUS_ANG[sym[j]]):
                adj[i].add(j)
                adj[j].add(i)
    return adj


def _path_len(adj, a, b, skip_node=None, skip_edge=None, limit=8):
    """Length (edges) of the shortest path a → b avoiding a node or an edge; None beyond `limit`."""
    seen, frontier, dist = {a}, [a], 0
    while frontier and dist < limit:
        dist += 1
        nxt = []
        for u in frontier:
            for w in adj[u]:
                if w == skip_node or w in seen or (skip_edge and {u, w} == set(skip_edge)):
                    continue
                if w == b:
                    return dist
                seen.add(w)
                nxt.append(w)
        frontier = nxt
    return None


def hinge_classes(symbols, pos_bohr) -> np.ndarray:
    """One index into HINGE_CLASSES per atom (see the design note of 7 Oct 2026)."""
    sym = [s.upper() for s in symbols]
    x = np.asarray(pos_bohr, float) * BOHR2ANG
    adj = bond_graph(sym, pos_bohr)
    heavy = [s != "H" for s in sym]
    hdeg = [sum(heavy[w] for w in adj[a]) for a in range(len(sym))]
    out = np.zeros(len(sym), dtype=np.int64)
    for a in range(len(sym)):
        nb = sorted(adj[a])
        ring = min((L + 2 for u in nb for v in nb if u < v for L in [_path_len(adj, u, v, skip_node=a)] if L is not None), default=0)
        linear = False
        if heavy[a] and len(nb) == 2:
            u, v = (x[nb[0]] - x[a]), (x[nb[1]] - x[a])
            linear = float(np.degrees(np.arccos(np.clip(u @ v / np.linalg.norm(u) / np.linalg.norm(v), -1, 1)))) > 170.0
        if heavy[a] and len(nb) == 1 and heavy[nb[0]] and np.linalg.norm(x[nb[0]] - x[a]) < 1.25:
            linear = True                                                          # the terminal atom of a triple bond (C≡N, C≡C)
        rotor = heavy[a] and hdeg[a] >= 2 and any(heavy[b] and hdeg[b] >= 2 and _path_len(adj, a, b, skip_edge=(a, b)) is None for b in nb)
        if ring == 4:
            out[a] = HINGE_CLASSES.index("ring4")
        elif ring == 5:
            out[a] = HINGE_CLASSES.index("ring5")
        elif linear:
            out[a] = HINGE_CLASSES.index("linear")
        elif rotor:
            out[a] = HINGE_CLASSES.index("rotor")
        elif sym[a] == "C" and len(nb) == 4:
            out[a] = HINGE_CLASSES.index("sp3")
    return out


def load_state_compat(model: nn.Module, state: dict) -> list[str]:
    """`load_state_dict` that tolerates exactly one kind of missing key: the charge-state embedding of a checkpoint saved before 3 Oct 2026 — its
    zero rows are kept, so the prediction is unchanged to the bit. Any other missing key, and any unexpected key, is refused. Returns the keys
    left at zero."""
    missing, unexpected = model.load_state_dict(state, strict=False)
    allowed = [k for k in missing if k.endswith(("q_emb.weight", "h_emb.weight"))]   # h_emb: the hinge input of 7 Oct 2026, zero rows likewise
    if unexpected or len(allowed) != len(missing):
        raise RuntimeError(f"state dict mismatch: missing {sorted(set(missing) - set(allowed))}, unexpected {sorted(unexpected)}")
    return allowed


def console_utf8_safe() -> None:
    """Let print() survive a console or pipe that cannot encode Δ, ω, ≤ (Windows cp1252): unencodable characters become '?' instead of a
    UnicodeEncodeError that kills --help (found by the code-quality review of 28 Sep 2026). Files are written with an explicit encoding."""
    for stream in (sys.stdout, sys.stderr):
        if not hasattr(stream, "reconfigure"):
            continue
        if stream.isatty():
            stream.reconfigure(errors="replace")                      # a terminal keeps its own code page; unencodable characters become '?'
        else:
            stream.reconfigure(encoding="utf-8", errors="replace")    # a pipe or file gets UTF-8, whatever the caller's locale


# ------------------------------------------------------------------------------------------------------------------ data
def pair_invariants(H: torch.Tensor, pos: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
    """Registered pair scalars of a Cartesian Hessian: (N, N, 3) with trace, r̂ᵀ B r̂ and ‖B‖_F per block (the middle one is 0 on the diagonal),
    and (N, 2) per atom: trace and norm of its diagonal block."""
    n = pos.shape[0]
    B = H.reshape(n, 3, n, 3).permute(0, 2, 1, 3)                              # (N, N, 3, 3)
    r = pos[None, :, :] - pos[:, None, :]                                       # r_ij = x_j − x_i
    d = torch.linalg.norm(r, dim=-1)
    rhat = r / torch.where(d > 0, d, torch.ones_like(d))[..., None]
    tr = B.diagonal(dim1=-2, dim2=-1).sum(-1)
    proj = torch.einsum("ija,ijab,ijb->ij", rhat, B, rhat)
    nrm = torch.linalg.norm(B.reshape(n, n, 9), dim=-1)
    node = torch.stack([tr.diagonal(), nrm.diagonal()], -1)
    return torch.stack([tr, proj, nrm], -1), node


def pair_tensor(H: torch.Tensor, pos: torch.Tensor) -> torch.Tensor:
    """Rank-2 pair input (30 Sep 2026, rank 1 of the external reviews): the symmetrised 3 × 3 block of the low-level Hessian for every atom pair,
    (N, N, 3, 3), divided by the molecule's RMS Frobenius norm over the off-diagonal blocks (an O(3) invariant, so the scaling keeps equivariance).
    Under x → R x the blocks transform as R S Rᵀ; `pos` only fixes the block layout's atom count."""
    n = pos.shape[0]
    B = H.reshape(n, 3, n, 3).permute(0, 2, 1, 3)                              # (N, N, 3, 3)
    S = 0.5 * (B + B.transpose(-1, -2))
    off = ~torch.eye(n, dtype=torch.bool, device=H.device)
    scale = torch.sqrt((S[off] ** 2).sum((-1, -2)).mean()) if n > 1 else torch.ones((), dtype=H.dtype, device=H.device)
    return S / (scale + 1e-30)


def edges_within(pos: torch.Tensor, cutoff: float = CUTOFF_BOHR) -> tuple[torch.Tensor, torch.Tensor]:
    """Directed edges i → j (i ≠ j) with d_ij < cutoff."""
    n = pos.shape[0]
    d = torch.cdist(pos, pos)
    mask = (d < cutoff) & ~torch.eye(n, dtype=torch.bool, device=pos.device)
    i, j = torch.nonzero(mask, as_tuple=True)
    return i, j


def synthetic_bond_hessian(pos: np.ndarray, bonds: list[tuple[int, int, float]]) -> np.ndarray:
    """A valence bond-stretch force field as a Cartesian Hessian (E_h/bohr²): translationally invariant, symmetric, exact — the smoke test's H_low."""
    n = pos.shape[0]
    H = np.zeros((3 * n, 3 * n))
    for a, b, k in bonds:
        u = pos[b] - pos[a]
        u = u / np.linalg.norm(u)
        blk = k * np.outer(u, u)
        for p, q, sgn in ((a, a, 1), (b, b, 1), (a, b, -1), (b, a, -1)):
            H[3 * p:3 * p + 3, 3 * q:3 * q + 3] += sgn * blk
    return H


def water() -> dict:
    """Water at a B3LYP-like geometry (bohr) with a synthetic H_low and a synthetic ΔH_true (5 % stiffer bonds, a weak H–H term): tests only."""
    pos = np.array([[0.0, 0.0, 0.2217], [0.0, 1.4309, -0.8867], [0.0, -1.4309, -0.8867]])
    bonds = [(0, 1, 0.55), (0, 2, 0.55)]
    H_low = synthetic_bond_hessian(pos, bonds)
    H_high = synthetic_bond_hessian(pos, [(a, b, 1.05 * k) for a, b, k in bonds]) + synthetic_bond_hessian(pos, [(1, 2, 0.02)])
    masses = np.array([MASSES_AMU["O"], MASSES_AMU["H"], MASSES_AMU["H"]])
    return dict(id="water_synthetic", symbols=["O", "H", "H"], Z=np.array([8, 1, 1]), pos=pos, masses=masses, H_low=H_low, dH_true=H_high - H_low)


def low_level_inputs(d: Path, H_low: np.ndarray) -> dict:
    """One folder's geometry with its low-level Hessian `H_low` (Cartesian, projected) → id, symbols, Z, pos (bohr), masses (amu), H_low,
    charge, multiplicity and the charge and hinge indices: what the network reads of a molecule, without its truth."""
    g = json.loads((d / "geometry.json").read_text(encoding="utf-8"))
    sym = [s.upper() for s in g["symbols"]]
    pos = np.asarray(g["coords_bohr"], float)
    return dict(id=d.name, symbols=sym, Z=np.array([Z_OF[s] for s in sym]), pos=pos, masses=np.asarray(g["masses_amu"], float), H_low=H_low,
                charge=int(g.get("charge", 0)), multiplicity=int(g.get("multiplicity", 1)), qidx=charge_index(g), hidx=hinge_classes(sym, pos))


def load_molecule(d: Path, use_analytic: bool = False) -> dict:
    """One corpus folder → the network's inputs (`low_level_inputs`) and dH_true (Cartesian, projected Hessians; analytic second route when
    asked and present)."""
    tag = "_analytic" if use_analytic and (d / "hessian_b3lyp_analytic.npz").exists() and (d / "hessian_wb97x_analytic.npz").exists() else ""
    with np.load(d / f"hessian_b3lyp{tag}.npz") as z:
        lo = z["H_projected"]
    with np.load(d / f"hessian_wb97x{tag}.npz") as z:
        hi = z["H_projected"]
    return low_level_inputs(d, lo) | dict(dH_true=hi - lo, analytic=bool(tag))


def load_molecules(mdir: Path, ids=None, use_analytic: bool = False) -> dict:
    from learning_curve_layerA import is_analytic_only
    out = {}
    for d in sorted(p for p in Path(mdir).iterdir() if ((p / "hessian_b3lyp.npz").exists() and (p / "hessian_wb97x.npz").exists())
                    or (use_analytic and is_analytic_only(p))):   # analytic-only folders under use_analytic, as the trainer's loader (TASKS 49)
        if ids is None or d.name in ids:
            out[d.name] = load_molecule(d, use_analytic)
    return out


def to_torch(m: dict, dtype=torch.float32) -> dict:
    """The molecule's arrays as tensors, and the mass-weighting; dH_true only where the molecule carries its truth."""
    t = dict(m)
    for k in ("pos", "H_low", *(("dH_true",) if "dH_true" in m else ())):
        t[k] = torch.as_tensor(np.asarray(m[k]), dtype=dtype)
    t["Z"] = torch.as_tensor(np.asarray(m["Z"]), dtype=torch.long)
    mm = np.repeat(np.asarray(m["masses"]) * AMU2AU, 3)
    t["mw"] = torch.as_tensor(1.0 / np.sqrt(np.outer(mm, mm)), dtype=dtype)      # mass-weighting of a Cartesian Hessian
    return t


# ------------------------------------------------------------------------------------------------------------------ model
class RadialBasis(nn.Module):
    def __init__(self, n=N_RBF, cutoff=CUTOFF_BOHR):
        super().__init__()
        self.register_buffer("centres", torch.linspace(0.0, cutoff, n))
        self.gamma = 0.5 / (cutoff / n) ** 2
        self.cutoff = cutoff

    def forward(self, d):
        env = 0.5 * (torch.cos(np.pi * d / self.cutoff) + 1.0) * (d < self.cutoff)   # cosine cutoff
        return torch.exp(-self.gamma * (d[:, None] - self.centres[None, :]) ** 2) * env[:, None]


def aggregate(messages: torch.Tensor, index: torch.Tensor, n: int, inv_degree: torch.Tensor | None = None) -> torch.Tensor:
    """Pool the per-edge messages onto their receiving atom: Σ_j m_ij (inv_degree None = sum aggregation) or that sum times 1/deg_i (mean)."""
    out = torch.zeros((n,) + tuple(messages.shape[1:]), dtype=messages.dtype, device=messages.device).index_add(0, index, messages)
    if inv_degree is not None:
        out = out * inv_degree.reshape((n,) + (1,) * (out.dim() - 1))
    return out


def require_equal_body_widths(n_s: int, n_v: int) -> None:
    """Refuse a body whose scalar and vector widths differ, when the body is built.

    The update adds the n_v-wide vector-vector product to the n_s-wide scalars. Unequal widths fail with a shape error at the first forward
    pass, or, when one width is 1, broadcast silently into a wrong body. The trainer's config carries one width for both, so a run
    cannot ask for unequal widths before its data loads; this guard is for every other builder.
    """
    if n_s != n_v:
        raise ValueError(f"the body needs equal scalar and vector widths (n_s == n_v): the update adds the n_v-wide vector-vector "
                         f"product to the n_s-wide scalars; got n_s={n_s}, n_v={n_v}")


class Interaction(nn.Module):
    """One PaiNN interaction: message (scalars and vectors from neighbours, filtered by the radial basis and the pair invariants) + update
    (vector–vector products into scalars, gated vector rescaling)."""

    def __init__(self, n_s=N_S, n_v=N_V, n_filter_in=N_RBF + 16, tensor_input=False):
        require_equal_body_widths(n_s, n_v)
        super().__init__()
        n_msg = n_s + (4 if tensor_input else 2) * n_v
        self.phi = nn.Sequential(nn.Linear(n_s, n_s), nn.SiLU(), nn.Linear(n_s, n_msg))
        self.W = nn.Linear(n_filter_in, n_msg)
        self.U = nn.Linear(n_v, n_v, bias=False)
        self.V = nn.Linear(n_v, n_v, bias=False)
        self.a = nn.Sequential(nn.Linear(n_s + n_v, n_s), nn.SiLU(), nn.Linear(n_s, n_s + 2 * n_v))
        self.n_s, self.n_v, self.tensor_input = n_s, n_v, tensor_input

    def forward(self, s, v, i, j, filt, rhat, inv_degree=None, S_e=None):
        x = self.phi(s)[j] * self.W(filt)                                          # (E, n_s + 2 n_v) or (E, n_s + 4 n_v)
        if self.tensor_input:
            ds, dvv, dvs, dvt, dvr = torch.split(x, [self.n_s] + [self.n_v] * 4, dim=-1)
            # rank-2 input (30 Sep 2026): S_ij v_j and S_ij r̂_ij are vectors under O(3); gated like the other messages
            dv = (v[j] * dvv[:, None, :] + rhat[:, :, None] * dvs[:, None, :]
                  + torch.einsum("eab,ebk->eak", S_e, v[j]) * dvt[:, None, :]
                  + torch.einsum("eab,eb->ea", S_e, rhat)[:, :, None] * dvr[:, None, :])
        else:
            ds, dvv, dvs = torch.split(x, [self.n_s, self.n_v, self.n_v], dim=-1)
            dv = v[j] * dvv[:, None, :] + rhat[:, :, None] * dvs[:, None, :]      # (E, 3, n_v)
        s = s + aggregate(ds, i, s.shape[0], inv_degree)
        v = v + aggregate(dv, i, v.shape[0], inv_degree)
        Uv, Vv = self.U(v), self.V(v)                                              # (N, 3, n_v)
        vnorm = torch.sqrt((Vv ** 2).sum(1) + 1e-8)
        a = self.a(torch.cat([s, vnorm], -1))
        avv, asv, ass = torch.split(a, [self.n_v, self.n_v, self.n_s], dim=-1)
        v = v + avv[:, None, :] * Uv
        s = s + ass + asv * (Uv * Vv).sum(1)
        return s, v


class DeltaHessianModel(nn.Module):
    def __init__(self, n_s=N_S, n_v=N_V, n_blocks=N_BLOCKS, n_tensor=N_TENSOR, cutoff=CUTOFF_BOHR, aggregation=AGGREGATION, tensor_input=False):
        super().__init__()
        if aggregation not in AGGREGATIONS:
            raise ValueError(f"aggregation must be one of {AGGREGATIONS}, got {aggregation!r}")
        self.aggregation, self.tensor_input = aggregation, bool(tensor_input)
        self.emb = nn.Embedding(20, n_s)
        self.node_in = nn.Linear(2, n_s)
        self.q_emb = nn.Embedding(len(CHARGE_STATES), n_s)                 # pool 3 (3 Oct 2026): charge state; zero rows = neutral behaviour kept
        nn.init.zeros_(self.q_emb.weight)
        self.rbf = RadialBasis(N_RBF, cutoff)
        self.inv = nn.Sequential(nn.Linear(3, 16), nn.SiLU(), nn.Linear(16, 16))
        self.blocks = nn.ModuleList(Interaction(n_s, n_v, N_RBF + 16, tensor_input=self.tensor_input) for _ in range(n_blocks))
        self.head = nn.Sequential(nn.Linear(2 * n_s + N_RBF, n_s), nn.SiLU(), nn.Linear(n_s, 2 + n_tensor))
        self.proj = nn.Linear(n_v, n_tensor, bias=False)
        self.cutoff, self.n_v = cutoff, n_v
        # TASKS 23 (7 Oct 2026): the hinge class embedding — zero, built without a random draw and created last, so every other parameter is
        # initialised exactly as before; frozen by the trainer unless --hinge-feature
        self.h_emb = nn.Embedding.from_pretrained(torch.zeros(len(HINGE_CLASSES), n_s), freeze=False)

    def encode(self, Z, pos, H_low, qidx=None, hidx=None):
        """The body alone: per-atom scalar features s (N, n_s) and vector features v (N, 3, n_v), plus the edge set and its radial basis. Used by the
        Δ-Hessian head below and, unchanged, by the standout pattern proposer's learned-embedding scorer (26 Sep 2026)."""
        n = pos.shape[0]
        inv_pair, inv_node = pair_invariants(H_low, pos)
        i, j = edges_within(pos, self.cutoff)
        r = pos[j] - pos[i]
        d = torch.linalg.norm(r, dim=-1)
        rhat = r / d[:, None]
        rbf = self.rbf(d)
        filt = torch.cat([rbf, self.inv(inv_pair[i, j])], -1)
        s = self.emb(Z) + self.node_in(inv_node)
        if qidx is not None:                                                        # charge state (pool 3): one row added to every atom's scalars
            s = s + self.q_emb(torch.as_tensor(qidx, device=s.device).reshape(()))[None, :]
        if hidx is not None:                                                        # the hinge class of each atom (zero unless trained)
            s = s + self.h_emb(torch.as_tensor(hidx, device=s.device))
        v = torch.zeros(n, 3, self.n_v, dtype=pos.dtype, device=pos.device)
        inv_degree = None if self.aggregation == "sum" else 1.0 / torch.bincount(i, minlength=n).clamp_min(1).to(pos.dtype)
        S_e = pair_tensor(H_low, pos)[i, j] if self.tensor_input else None       # (E, 3, 3) rank-2 input, or the registered scalars only
        for blk in self.blocks:
            s, v = blk(s, v, i, j, filt, rhat, inv_degree, S_e)
        return s, v, i, j, rbf, rhat

    def forward(self, Z, pos, H_low, qidx=None, hidx=None):
        n = pos.shape[0]
        s, v, i, j, rbf, rhat = self.encode(Z, pos, H_low, qidx, hidx)
        u = self.proj(v)                                                           # (N, 3, n_tensor)
        p = self.head(torch.cat([s[i] + s[j], s[i] * s[j], rbf], -1))              # symmetric in i ↔ j
        a, b, c = p[:, 0], p[:, 1], p[:, 2:]
        eye = torch.eye(3, dtype=pos.dtype, device=pos.device)
        outer = torch.einsum("eak,ebk->ekab", u[i], u[j])
        blocks = (a[:, None, None] * eye + b[:, None, None] * torch.einsum("ea,eb->eab", rhat, rhat)
                  + torch.einsum("ek,ekab->eab", c, outer + outer.transpose(-1, -2)))
        dH = torch.zeros(n, n, 3, 3, dtype=pos.dtype, device=pos.device)
        dH = dH.index_put((i, j), blocks)
        diag = -dH.sum(1)                                                          # translational invariance: ΔH_ii = −Σ_j ΔH_ij
        dH = dH + torch.diag_embed(diag.permute(1, 2, 0)).permute(2, 3, 0, 1)
        return dH.permute(0, 2, 1, 3).reshape(3 * n, 3 * n)


def loss_terms(model, t, Bp=None):
    """Registered loss: mass-weighted MSE on ΔH (× LOSS_SCALE²) and, when the pseudo-inverse B⁺ is given, the internal-coordinate auxiliary term."""
    pred = model(t["Z"], t["pos"], t["H_low"])
    main = ((pred - t["dH_true"]) * t["mw"] * LOSS_SCALE).pow(2).mean()
    aux = torch.zeros((), dtype=pred.dtype)
    if Bp is not None:
        dF_p = Bp.T @ pred @ Bp
        dF_t = Bp.T @ t["dH_true"] @ Bp
        aux = (dF_p - dF_t).pow(2).mean() * LOSS_SCALE ** 2
    return main, aux, pred


def rotation(seed: int, reflect: bool = False) -> np.ndarray:
    q, _ = np.linalg.qr(np.random.default_rng(seed).normal(size=(3, 3)))
    if np.linalg.det(q) < 0:
        q[:, 0] = -q[:, 0]
    if reflect:
        q[:, 0] = -q[:, 0]
    return q


def transform_hessian(H: np.ndarray, R: np.ndarray, perm=None) -> np.ndarray:
    """H under x → R x (blocks R B Rᵀ) and an atom permutation."""
    n = H.shape[0] // 3
    B = H.reshape(n, 3, n, 3)
    B = np.einsum("ab,ibjc,dc->iajd", R, B, R)
    if perm is not None:
        B = B[perm][:, :, perm]
    return B.reshape(3 * n, 3 * n)


def equivariance_errors(model, m: dict, seed: int = 0) -> dict:
    """Max |Δ| between the transformed prediction and the prediction on the transformed input (rotation, reflection, translation, permutation),
    relative to the prediction's max |entry|. Float64. The pass line of the weekend plan: 1e-6."""
    with torch.no_grad():
        t = to_torch(m, torch.float64)
        ref = model(t["Z"], t["pos"], t["H_low"]).numpy()
        scale = np.abs(ref).max() + 1e-30
        out = {}
        rng = np.random.default_rng(seed)
        for name, R in (("rotation", rotation(seed)), ("reflection", rotation(seed, reflect=True))):
            mt = dict(m, pos=m["pos"] @ R.T + rng.normal(size=3), H_low=transform_hessian(m["H_low"], R))
            tt = to_torch(mt, torch.float64)
            out[name] = float(np.abs(model(tt["Z"], tt["pos"], tt["H_low"]).numpy() - transform_hessian(ref, R)).max() / scale)
        perm = rng.permutation(len(m["Z"]))
        mp = dict(m, Z=m["Z"][perm], pos=m["pos"][perm], H_low=transform_hessian(m["H_low"], np.eye(3), perm))
        tp = to_torch(mp, torch.float64)
        out["permutation"] = float(np.abs(model(tp["Z"], tp["pos"], tp["H_low"]).numpy() - transform_hessian(ref, np.eye(3), perm)).max() / scale)
        n = len(m["Z"])
        out["translation_sum_rule"] = float(np.abs(ref.reshape(n, 3, n, 3).sum(2)).max() / scale)   # Σ_j ΔH_ij = 0 for every i
        out["symmetry"] = float(np.abs(ref - ref.T).max() / scale)
    return out


def smoke(mdir: Path | None) -> int:
    torch.set_num_threads(1)
    torch.manual_seed(0)
    model = DeltaHessianModel().double()
    n_par = sum(p.numel() for p in model.parameters())
    print(f"DeltaHessianModel: {n_par} parameters; {N_BLOCKS} blocks × ({N_S} s + {N_V} v), {N_TENSOR} tensor channels, "
          f"cutoff {CUTOFF_BOHR * BOHR2ANG:.1f} Å, {model.aggregation} aggregation")
    mols = [water()]
    if mdir is not None and (Path(mdir) / "A_8448043181").exists():
        mols.append(load_molecule(Path(mdir) / "A_8448043181"))
    worst = 0.0
    for m in mols:
        t0 = time.time()
        err = equivariance_errors(model, m)
        t = to_torch(m, torch.float64)
        main, aux, pred = loss_terms(model, t)
        worst = max(worst, err["rotation"], err["reflection"], err["permutation"], err["translation_sum_rule"], err["symmetry"])
        print(f"  {m['id']}: {len(m['Z'])} atoms, {edges_within(t['pos'])[0].numel()} directed edges; loss {main.item():.3e} (untrained); "
              + "; ".join(f"{k} {v:.1e}" for k, v in err.items()) + f"; {time.time() - t0:.1f} s")
    ok = worst < 1e-6
    print(f"equivariance {'PASS' if ok else 'FAIL'}: worst relative error {worst:.1e} (pass line 1e-6)")
    return 0 if ok else 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--molecules", default=str(Path(__file__).resolve().parents[1] / "corpus" / "molecules"))
    a = ap.parse_args()
    if a.smoke:
        sys.exit(smoke(Path(a.molecules)))
    print("training is not wired to the command line: the rung-C test run waits for the decision of Sunday 27 September 2026 (pre-registration).")
