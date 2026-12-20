"""E7 / rung B — the correction as pairwise local force-constant terms, learned and projected (pre-registered 23 September 2026,
PreRegistration_2026-09-23_E7_Couplings_in_Local_Coordinates.md, section "Rung B").

Target per molecule: the minimum-norm internal correction ΔF = B⁺ᵀ ΔH B⁺ (redundant geomeTRIC primitives, deterministic construction) on the
pattern that post-hoc (ix) showed carries three quarters of ΔH: the diagonal, pairs of primitives sharing an atom, and bond–bond pairs inside
one ring (ortho / meta / para interaction constants). Every element is rotation-invariant and sign-consistent; a molecule contributes thousands
of labelled pairs.

Features: per primitive — class (bond/angle/dihedral/oop/linear), element counts, ring flag, value, F_low,kk, the 12 environment classes of
its atoms, ring counts; per pair — symmetric combination (sum and |difference| of the two primitive vectors), shared atoms, same-ring flag,
ring-path distance for bond pairs (one-hot 1/2/3), F_low,ij, F_low,ii·F_low,jj, diagonal flag.

Models: B1 = MLP (2 × 128, GELU; targets standardised per pair class; AdamW; 3 seeds); B2 = HistGradientBoosting (non-neural check).
Prediction: ΔF_pred on the pattern → ΔH_pred = Bᵀ ΔF_pred B → K_pred in the B3LYP mode basis; E6 read-outs (diagonal per family, ring
coupling RMS and ratio to the zero rule, ring block vs median rule) on hold-outs (a) and (b), plus corrected-frequency RMS, Duschinsky
overlap and the Cartesian ΔH residual ratio. Sizes 45, 100, full pool.

Usage: python e7_rungB_pairs.py <corpus/molecules dir> <out prefix> [--threads 16] [--sizes 45,100,all] [--epochs 60] [--smoke]
"""
import argparse
import json
import sys
import time
from dataclasses import dataclass, replace
from datetime import datetime
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn

sys.path.insert(0, str(Path(__file__).resolve().parent))
import e6_learning_curve as E6  # noqa: E402
import e7_t2_posthoc as PH  # noqa: E402
import e7_t2_sqm as T2  # noqa: E402
import internal_coords as IC
from learning_curve_layerA import FAMILIES  # noqa: E402
from learning_curve_layerA_v2_descriptors import C_CLASSES, H_CLASSES, X_CLASSES, atom_classes, bond_graph, rings  # noqa: E402
from rungC_targets import LAM_REL, cached_pattern_ls_target  # noqa: E402

RING = "ring-ip"
CLASSES = H_CLASSES + C_CLASSES + X_CLASSES
PRIM_CLASSES = ["Distance", "Angle", "Dihedral", "OutOfPlane", "LinearAngle", "other"]
PAIR_CLASS = ["diag_bond", "diag_angle", "diag_dihedral", "diag_other", "off_bondbond", "off_other", "off_twobond", "off_dist2", "off_dist3"]   # classes 0–8 (6–8: patterns d/e/f, 1 Oct 2026)


# ------------------------------------------------------------------------------------------------------------- geometry side
def primitive_width(settings: IC.PrimitiveSettings) -> int:
    """The length of a primitive's vector: class, the recipe's element slots, ring flag, value, F_low,kk, atom classes, ring
    count, and under `cossin` a sine slot."""
    return len(PRIM_CLASSES) + len(settings.feature_elements) + 3 + len(CLASSES) + 1 + (settings.dihedral_encoding == "cossin")


def ring_cycles(adj, R):
    """Ordered atom cycles for the ring sets of rings()."""
    cycles = []
    for r in R:
        r = set(r); start = min(r); order = [start]; prev = None; cur = start
        while True:
            nxt = [w for w in adj[cur] if w in r and w != prev and w not in order]
            if not nxt:
                break
            prev, cur = cur, nxt[0]; order.append(cur)
        cycles.append(order if len(order) == len(r) else sorted(r))
    return cycles


PATTERN_REACH = {"c": 0, "d": 1, "e": 2, "f": 3}      # largest bond-graph distance between disjoint atom sets that a pattern admits (1 Oct 2026)
DIST_CLASS = {1: 6, 2: 7, 3: 8}                          # pair class of a disjoint, not-same-ring pair by that distance


def graph_distances(adj: dict, n: int) -> np.ndarray:
    """All-pairs shortest path lengths on the bond graph (breadth-first), n × n, -1 when disconnected."""
    D = -np.ones((n, n), dtype=int)
    for s in range(n):
        D[s, s] = 0
        queue = [s]
        for u in queue:
            for v in adj[u]:
                if D[s, v] < 0:
                    D[s, v] = D[s, u] + 1
                    queue.append(v)
    return D


@dataclass(frozen=True)
class _Topology:
    """What the pair builder reads of the bond graph: capitalised symbols, atom classes, ring count per atom, every ring bond with its
    position in each ring cycle it belongs to, the cycles, and the all-pairs graph distances (patterns d/e/f only)."""

    symbols: list[str]
    cls: list
    nring_atom: np.ndarray
    ring_bonds: dict
    cycles: list
    dist: np.ndarray | None


@dataclass(frozen=True)
class _Primitives:
    """Per primitive, in the B matrix's order: its atom set, its feature vector, its class (PRIM_CLASSES index) and, for a bond, its edge."""

    atoms: list[set[int]]
    feats: np.ndarray
    pclass: list[int]
    bond_edge: list[frozenset | None]


def _topology(symbols: list[str], coords: np.ndarray, pattern: str) -> _Topology:
    adj = bond_graph(symbols, coords)
    R = rings(adj)
    cycles = ring_cycles(adj, R)
    dist = graph_distances(adj, len(symbols)) if PATTERN_REACH[pattern] > 0 else None   # patterns d/e/f: set distances
    cls, _ = atom_classes(symbols, coords)
    nring_atom = np.zeros(len(symbols), int)
    for r in R:
        for a_ in r:
            nring_atom[a_] += 1
    ring_bonds: dict = {}
    for ri, cyc in enumerate(cycles):
        L = len(cyc)
        for k in range(L):
            ring_bonds.setdefault(frozenset((cyc[k], cyc[(k + 1) % L])), {})[ri] = k
    return _Topology(symbols, cls, nring_atom, ring_bonds, cycles, dist)


# out-of-plane, linear bend, other: a value whose sign follows the atom order or the reference (a dihedral's is handled by its encoding)
SIGNED_VALUE_CLASSES = (3, 4, 5)
# dihedral and the three above: a row whose sign is a convention (the mirror turns a dihedral's), so a pair holding one turns with it
SIGN_ROW_CLASSES = (2, 3, 4, 5)


def _primitive_class(p: object, topo: _Topology) -> tuple[int, bool]:
    """(PRIM_CLASSES index, ring flag) of one geomeTRIC primitive."""
    from geometric.internal import Angle, Dihedral, Distance, LinearAngle, OutOfPlane

    if isinstance(p, Distance):
        return 0, frozenset((p.a, p.b)) in topo.ring_bonds
    if isinstance(p, Angle):
        return 1, frozenset((p.a, p.b)) in topo.ring_bonds and frozenset((p.b, p.c)) in topo.ring_bonds
    if isinstance(p, Dihedral):
        return 2, frozenset((p.b, p.c)) in topo.ring_bonds
    if isinstance(p, OutOfPlane):
        return 3, topo.nring_atom[p.a] > 0
    if isinstance(p, LinearAngle):
        return 4, False
    return 5, False


def _primitive_vector(p: object, k: int, topo: _Topology, F_low: np.ndarray, xyz: np.ndarray,
                      settings: IC.PrimitiveSettings) -> tuple[np.ndarray, int]:
    """(Primitive k's feature vector, its PRIM_CLASSES index). The vector: class, element counts, ring flag, value (a dihedral's under
    the settings' encoding; under `sign_free` the magnitude of a value whose sign is a convention), F_low,kk, atom classes, ring counts,
    and the sine slot under `cossin`."""
    encoding = settings.dihedral_encoding
    pc, ringflag = _primitive_class(p, topo)
    try:
        val = float(p.value(xyz))
    except Exception:  # noqa: BLE001
        val = 0.0
    sin_val = 0.0
    if pc == 2:
        val, sin_val = IC.torsion_values(val, encoding)
    elif settings.sign_free and pc in SIGNED_VALUE_CLASSES:
        val = abs(val)
    elements = settings.feature_elements
    ring_flag = len(PRIM_CLASSES) + len(elements)
    width = primitive_width(settings)
    ring_count = width - 1 - (encoding == "cossin")
    f = np.zeros(width, np.float32)
    if encoding == "cossin":
        f[width - 1] = sin_val
    f[pc] = 1.0
    for a_ in (getattr(p, key) for key in ("a", "b", "c", "d") if hasattr(p, key)):
        e = topo.symbols[a_]
        if e not in elements:
            raise ValueError(f"an atom of element {e}: this recipe's primitives have an element slot for {', '.join(elements)}"
                             + (" (--phosphorus is the recipe with a phosphorus slot)" if e == IC.PHOSPHORUS else ""))
        f[len(PRIM_CLASSES) + elements.index(e)] += 1.0
        if topo.cls[a_] in CLASSES:
            f[ring_flag + 3 + CLASSES.index(topo.cls[a_])] += 1.0
        f[ring_count] += topo.nring_atom[a_]
    f[ring_flag] = float(ringflag)
    f[ring_flag + 1] = val
    f[ring_flag + 2] = float(F_low[k, k])
    return f, pc


def _primitives(prims: list, topo: _Topology, F_low: np.ndarray, xyz: np.ndarray, settings: IC.PrimitiveSettings) -> _Primitives:
    atoms, feats, pclass, bond_edge = [], [], [], []
    for k, p in enumerate(prims):
        at = [getattr(p, key) for key in ("a", "b", "c", "d") if hasattr(p, key)]
        f, pc = _primitive_vector(p, k, topo, F_low, xyz, settings)
        atoms.append(set(at))
        feats.append(f)
        pclass.append(pc)
        bond_edge.append(frozenset(at) if pc == 0 else None)
    return _Primitives(atoms, np.stack(feats), pclass, bond_edge)


def _same_ring(prim: _Primitives, topo: _Topology, i: int, j: int) -> tuple[int, int]:
    """(same-ring flag, ring-path distance) of two distinct bonds; (0, 0) for anything else."""
    if not (prim.pclass[i] == 0 and prim.pclass[j] == 0 and i != j):
        return 0, 0
    ri_ = topo.ring_bonds.get(prim.bond_edge[i], {})
    rj_ = topo.ring_bonds.get(prim.bond_edge[j], {})
    common = set(ri_) & set(rj_)
    if not common:
        return 0, 0
    return 1, min(min(abs(ri_[r] - rj_[r]), len(topo.cycles[r]) - abs(ri_[r] - rj_[r])) for r in common)


def _pair_class(prim: _Primitives, topo: _Topology, pattern: str, i: int, j: int) -> tuple[int, int, int, int] | None:
    """(pair class, shared atoms, same-ring flag, ring-path distance) of a pair the pattern holds; None for a pair outside it."""
    shared = len(prim.atoms[i] & prim.atoms[j])
    same_ring, rdist = _same_ring(prim, topo, i, j)
    far_class = None
    if topo.dist is not None and i != j and shared == 0 and not same_ring:
        d_sets = min(topo.dist[a_, b] for a_ in prim.atoms[i] for b in prim.atoms[j])
        if 1 <= d_sets <= PATTERN_REACH[pattern]:
            far_class = DIST_CLASS[d_sets]
    if not (i == j or shared > 0 or same_ring or far_class is not None):
        return None
    if i == j:
        pc_pair = {0: 0, 1: 1, 2: 2}.get(prim.pclass[i], 3)
    elif far_class is not None:
        pc_pair = far_class
    else:
        pc_pair = 4 if (prim.pclass[i] == 0 and prim.pclass[j] == 0) else 5
    return pc_pair, shared, same_ring, rdist


def _pattern_pairs(prim: _Primitives, topo: _Topology, F_low: np.ndarray, pattern: str,
                   sign_free: bool = False) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The pattern's pairs (i ≤ j), their feature vectors and classes; under `sign_free` the F_low,ij of a pair holding a `SIGN_ROW_CLASSES`
    row as its magnitude (it turns with that row's sign convention; a bond or angle row's sign is physical)."""
    feats = prim.feats
    pairs, pfeat, pcls = [], [], []
    for i in range(len(prim.atoms)):
        for j in range(i, len(prim.atoms)):
            held = _pair_class(prim, topo, pattern, i, j)
            if held is None:
                continue
            pc_pair, shared, same_ring, rdist = held
            sign_pair = i != j and (prim.pclass[i] in SIGN_ROW_CLASSES or prim.pclass[j] in SIGN_ROW_CLASSES)
            f_ij = abs(F_low[i, j]) if sign_free and sign_pair else F_low[i, j]
            extra = np.array([shared, same_ring, float(rdist == 1), float(rdist == 2), float(rdist >= 3), f_ij, F_low[i, i] * F_low[j, j],
                              float(i == j)], np.float32)
            pairs.append((i, j))
            pfeat.append(np.concatenate([feats[i] + feats[j], np.abs(feats[i] - feats[j]), extra]))
            pcls.append(pc_pair)
    return np.array(pairs), np.stack(pfeat).astype(np.float32), np.array(pcls)


def molecule_pairs(symbols_raw, coords_bohr, F_low, return_atoms=False, pattern="c", settings: IC.PrimitiveSettings = IC.CARRIED):
    """Primitive feature vectors, the pattern pairs with pair features, and metadata. With return_atoms=True (30 Sep 2026, the hybrid head of
    rung C) a fifth value: the atom set of every primitive, in the primitive order of the B matrix. pattern (1 Oct 2026, lever 1): "c" = the
    registered pattern (diagonal, shared-atom pairs, same-ring bond–bond pairs); "d" = (c) plus pairs whose atom sets are disjoint but joined by one
    bond (the between-branch's 'two bonds apart'), pair class 6; "e" / "f" (12:1x) = (d) plus disjoint pairs whose atom sets are two / up to three bonds
    apart (classes 7 / 8). PATTERN_REACH holds the rule. `settings` (TASKS 149; the default is the carried recipe) as in `internal_coords`:
    an order-based angle choice (`internal_coords.build_order`) builds everything on the atoms in that order and returns B's
    columns and the atom sets in the input order; a `cos` or `cossin` encoding changes a dihedral's value slot, `cossin` adding a
    sine slot at the end; the `molecule` linear reference turns a linear centre's two bends with the molecule; `sign_free` gives
    every value whose sign is a convention as its magnitude."""
    if pattern not in PATTERN_REACH:
        raise ValueError(f"pattern must be one of {sorted(PATTERN_REACH)}, got {pattern!r}")
    order = IC.build_order(symbols_raw, coords_bohr, settings)
    if order is not None:
        geometric = replace(settings, angle_choice="geometric")
        pairs, pfeat, pcls, B, atoms = molecule_pairs([symbols_raw[k] for k in order], np.asarray(coords_bohr, float)[order], F_low,
                                                      return_atoms=True, pattern=pattern, settings=geometric)
        B = IC.to_input_order_B(np.asarray(B), order)
        return (pairs, pfeat, pcls, B, IC.to_input_order_atoms(atoms, order)) if return_atoms else (pairs, pfeat, pcls, B)
    from geometric.internal import PrimitiveInternalCoordinates
    from geometric.molecule import Molecule
    symbols = [s.capitalize() for s in symbols_raw]
    coords = np.asarray(coords_bohr, float)
    M = Molecule()
    M.elem = list(symbols)
    M.xyzs = [coords * T2.BOHR2ANG]
    ic = PrimitiveInternalCoordinates(M, build=True, connect=True, addcart=False)
    IC.set_linear_references(ic.Internals, coords, settings)
    xyz = coords.flatten()
    topo = _topology(symbols, coords, pattern)
    prim = _primitives(ic.Internals, topo, F_low, xyz, settings)
    pairs, pfeat, pcls = _pattern_pairs(prim, topo, F_low, pattern, settings.sign_free)
    if return_atoms:
        return pairs, pfeat, pcls, ic.wilsonB(xyz), prim.atoms
    return pairs, pfeat, pcls, ic.wilsonB(xyz)


# ------------------------------------------------------------------------------------------------------------------ models
class MLP(nn.Module):
    def __init__(self, d_in, d=128):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(d_in, d), nn.GELU(), nn.Linear(d, d), nn.GELU(), nn.Linear(d, 1))

    def forward(self, x):
        return self.net(x).squeeze(-1)


def train_mlp(X, y, c, seed, epochs, mu, sd, tscale, bs=4096, lr=1e-3, width=128, val=None, patience=None, loss_name="mse", opt_name="adamw"):
    """Fixed recipe (E7, 23 Sep 2026): lr 1e-3, width 128, cosine over `epochs`. 25 Sep 2026 (--tune): with `val` = (Xv, yv, cv) and `patience`, early stopping on the
    inner validation MSE (checked every epoch; the best state is kept; the cosine horizon is `epochs`, the maximum); returns (model, epochs_run)."""
    torch.manual_seed(seed); rng = np.random.default_rng(seed)
    Xt = torch.tensor((X - mu) / sd); yt = torch.tensor(y / tscale[c])
    m = MLP(X.shape[1], d=width)
    opt = torch.optim.AdamW(m.parameters(), lr=lr, weight_decay=1e-4) if opt_name == "adamw" else torch.optim.SGD(m.parameters(), lr=10 * lr, momentum=0.9, nesterov=True, weight_decay=1e-4)   # stage 2 (25 Sep)
    lossf = (lambda p, t: ((p - t) ** 2).mean()) if loss_name == "mse" else (lambda p, t: torch.nn.functional.huber_loss(p, t.to(p.dtype), delta=1.0))   # targets are float64, the model float32; MSE promotes, Huber does not (smoke of 25 Sep)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
    if val is not None: Xv = torch.tensor((val[0] - mu) / sd); yv = torch.tensor(val[1] / tscale[val[2]])
    best, best_state, bad, ran = float("inf"), None, 0, 0
    for ep in range(epochs):
        m.train(); order = rng.permutation(len(y))
        for s in range(0, len(y), bs):
            b = torch.tensor(order[s:s + bs]); loss = lossf(m(Xt[b]), yt[b])
            opt.zero_grad(); loss.backward(); opt.step()
        sched.step(); ran = ep + 1
        if val is not None:
            m.eval()
            with torch.no_grad(): vm = float(((m(Xv) - yv) ** 2).mean())
            if vm < best - 1e-6: best, bad, best_state = vm, 0, {k: v.detach().clone() for k, v in m.state_dict().items()}
            else:
                bad += 1
                if patience is not None and bad >= patience: break
    if best_state is not None: m.load_state_dict(best_state)
    m.eval(); return (m, ran, best) if val is not None else m


TUNE_GRID = [(lr, w) for lr in (3e-4, 1e-3, 3e-3) for w in (128, 256)]   # 25 Sep 2026 pre-registered grid; not enlarged after a reading


STAGE2_GRID = [("mse", "sgd"), ("huber", "adamw"), ("huber", "sgd")]   # 25 Sep 2026 stage 2, at stage 1's lr/width; (mse, adamw) is stage 1's own cell


STAGE3_LAMBDAS = (0.1, 1.0)   # 25 Sep 2026 stage 3: weight of the projected-block term; registered before the run


def _mol_tensors(m, mu, sd, tscale):
    """Per-molecule tensors for the read-out-aligned loss: features, scaled targets, pair indices, the linear map ΔF -> K (kmap of e7_t2_posthoc) and the true K."""
    import e7_t2_posthoc as PH
    C, scale = PH.kmap(m)
    return dict(X=torch.tensor((m["X"] - mu) / sd), y=torch.tensor(m["y"] / tscale[m["pc"]], dtype=torch.float32), pairs=torch.tensor(np.asarray(m["pairs"]), dtype=torch.long),
                ts=torch.tensor(tscale[m["pc"]], dtype=torch.float32), C=torch.tensor(C, dtype=torch.float32), scale=torch.tensor(scale, dtype=torch.float32),
                Ktrue=torch.tensor(np.asarray(m["K"]), dtype=torch.float32), n=int(m["B"].shape[0]))


def _k_pred(model, t):
    """K_pred (M × M, cm⁻¹) from the model's per-pair predictions of one molecule — the same linear map the read-out applies to the assembled ΔF."""
    v = model(t["X"]) * t["ts"]
    dF = torch.zeros(t["n"], t["n"], dtype=v.dtype).index_put((t["pairs"][:, 0], t["pairs"][:, 1]), v)
    d = torch.diagonal(dF); dF = dF + dF.T - torch.diag_embed(d)
    return (t["C"] @ dF @ t["C"].T) * t["scale"]


def train_stage3(tr_mols, seed, lr, width, lam, epochs, loss_name="mse", opt_name="adamw", val_mols=None, patience=None, kscale=1.0, mols_per_step=2):
    """Stage 3: loss = pair loss (as stage 2) + λ · mean((K_pred − K_true)²) / kscale², molecules in batches of `mols_per_step`; early stopping on the inner
    per-pair MSE (the same statistic as stages 1 and 2). Returns (model, epochs_run, best_inner_mse)."""
    torch.manual_seed(seed); rng = np.random.default_rng(seed)
    d_in = tr_mols[0]["X"].shape[1]; m = MLP(d_in, d=width)
    opt = torch.optim.AdamW(m.parameters(), lr=lr, weight_decay=1e-4) if opt_name == "adamw" else torch.optim.SGD(m.parameters(), lr=10 * lr, momentum=0.9, nesterov=True, weight_decay=1e-4)
    lossf = (lambda p, t: ((p - t) ** 2).mean()) if loss_name == "mse" else (lambda p, t: torch.nn.functional.huber_loss(p, t.to(p.dtype), delta=1.0))
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
    best, best_state, bad, ran = float("inf"), None, 0, 0
    for ep in range(epochs):
        m.train(); order = rng.permutation(len(tr_mols))
        for s in range(0, len(order), mols_per_step):
            loss = 0.0
            for k in order[s:s + mols_per_step]:
                t = tr_mols[k]; loss = loss + lossf(m(t["X"]), t["y"]) + lam * ((_k_pred(m, t) - t["Ktrue"]) ** 2).mean() / (kscale ** 2)
            opt.zero_grad(); (loss / max(1, len(order[s:s + mols_per_step]))).backward(); opt.step()
        sched.step(); ran = ep + 1
        if val_mols is not None:
            m.eval()
            with torch.no_grad(): vm = float(np.mean([float(((m(t["X"]) - t["y"]) ** 2).mean()) for t in val_mols]))
            if vm < best - 1e-6: best, bad, best_state = vm, 0, {k_: v_.detach().clone() for k_, v_ in m.state_dict().items()}
            else:
                bad += 1
                if patience is not None and bad >= patience: break
    if best_state is not None: m.load_state_dict(best_state)
    m.eval(); return m, ran, best


def train_stage3_tuned(mols, tr, seed, mu, sd, tscale, chosen, log=print):
    """Stage 3 at stage 2's chosen setting (`chosen`: lr, width, loss, opt, epochs, inner_val_mse): λ ∈ STAGE3_LAMBDAS on the same inner split; the best cell — including
    stage 2's own (λ = 0, pair-batched) — is retrained on all training molecules. Returns (model, record)."""
    k = max(1, int(round(0.2 * len(tr)))); inner_val, inner_tr = tr[-k:], tr[:-k]
    T = {i: _mol_tensors(mols[i], mu, sd, tscale) for i in tr}
    kscale = float(np.sqrt(np.mean([float((T[i]["Ktrue"] ** 2).mean()) for i in inner_tr])))
    trials = [dict(chosen, lam=0.0, source="stage 2")]
    for lam in STAGE3_LAMBDAS:
        _, ran, vm = train_stage3([T[i] for i in inner_tr], seed, chosen["lr"], chosen["width"], lam, 200, chosen.get("loss", "mse"), chosen.get("opt", "adamw"),
                                  val_mols=[T[i] for i in inner_val], patience=10, kscale=kscale)
        trials.append(dict(lr=chosen["lr"], width=chosen["width"], loss=chosen.get("loss", "mse"), opt=chosen.get("opt", "adamw"), lam=lam, epochs=ran, inner_val_mse=vm, source="stage 3"))
        log(f"  tune3 n={len(tr)} seed {seed}: λ {lam:g} → inner val MSE {vm:.4f} after {ran} epochs (stage 2 cell {chosen['inner_val_mse']:.4f})")
    bestt = min(trials, key=lambda t: t["inner_val_mse"])
    if bestt["lam"] == 0.0:
        X = np.concatenate([mols[i]["X"] for i in tr]); y = np.concatenate([mols[i]["y"] for i in tr]); c = np.concatenate([mols[i]["pc"] for i in tr])
        m = train_mlp(X, y, c, seed, max(bestt["epochs"], 1), mu, sd, tscale, lr=bestt["lr"], width=bestt["width"], loss_name=bestt.get("loss", "mse"), opt_name=bestt.get("opt", "adamw"))
    else:
        m, _, _ = train_stage3([T[i] for i in tr], seed, bestt["lr"], bestt["width"], bestt["lam"], max(bestt["epochs"], 1), bestt.get("loss", "mse"), bestt.get("opt", "adamw"), kscale=kscale)
    return m, dict(chosen=bestt, trials=trials, inner_val_molecules=len(inner_val), kscale_cm=kscale, stage3=True)


def train_tuned(mols, tr, seed, mu, sd, tscale, log=print, stage2=False):
    """25 Sep 2026 (--tune): inner 20 % validation split by molecule (hash order), six settings with early stopping (patience 10, max 200 epochs), selection on the
    inner MSE, retrain on all training molecules with the epochs early stopping chose. Returns (model, record)."""
    k = max(1, int(round(0.2 * len(tr)))); inner_val, inner_tr = tr[-k:], tr[:-k]
    Xa = np.concatenate([mols[i]["X"] for i in inner_tr]); ya = np.concatenate([mols[i]["y"] for i in inner_tr]); ca = np.concatenate([mols[i]["pc"] for i in inner_tr])
    Xv = np.concatenate([mols[i]["X"] for i in inner_val]); yv = np.concatenate([mols[i]["y"] for i in inner_val]); cv = np.concatenate([mols[i]["pc"] for i in inner_val])
    trials = []
    for lr, w in TUNE_GRID:
        _, ran, vm = train_mlp(Xa, ya, ca, seed, 200, mu, sd, tscale, lr=lr, width=w, val=(Xv, yv, cv), patience=10)
        trials.append(dict(lr=lr, width=w, epochs=ran, inner_val_mse=vm)); log(f"  tune n={len(tr)} seed {seed}: lr {lr:g} width {w} → inner val MSE {vm:.4f} after {ran} epochs")
    bestt = dict(min(trials, key=lambda t: t["inner_val_mse"]), loss="mse", opt="adamw")
    if stage2:
        for ln, on in STAGE2_GRID:
            _, ran, vm = train_mlp(Xa, ya, ca, seed, 200, mu, sd, tscale, lr=bestt["lr"], width=bestt["width"], val=(Xv, yv, cv), patience=10, loss_name=ln, opt_name=on)
            trials.append(dict(lr=bestt["lr"], width=bestt["width"], loss=ln, opt=on, epochs=ran, inner_val_mse=vm)); log(f"  tune2 n={len(tr)} seed {seed}: {ln} + {on} → inner val MSE {vm:.4f} after {ran} epochs")
        bestt = min((t for t in trials), key=lambda t: t["inner_val_mse"]); bestt = dict(bestt, loss=bestt.get("loss", "mse"), opt=bestt.get("opt", "adamw"))
    X = np.concatenate([mols[i]["X"] for i in tr]); y = np.concatenate([mols[i]["y"] for i in tr]); c = np.concatenate([mols[i]["pc"] for i in tr])
    m = train_mlp(X, y, c, seed, max(bestt["epochs"], 1), mu, sd, tscale, lr=bestt["lr"], width=bestt["width"], loss_name=bestt["loss"], opt_name=bestt["opt"])
    return m, dict(chosen=bestt, trials=trials, inner_val_molecules=len(inner_val), stage2=stage2)


def predict_mlp(m, X, c, mu, sd, tscale):
    with torch.no_grad():
        return m(torch.tensor((X - mu) / sd)).numpy() * tscale[c]


def assemble(m, pairs, vals):
    n = m["B"].shape[0]; dF = np.zeros((n, n))
    for (i, j), v in zip(pairs, vals, strict=True):
        dF[i, j] = v; dF[j, i] = v
    return dF


def readouts(mols, ids, tr, dF_of):
    P = {i: PH.k_of(mols[i], dF_of(i)) for i in ids}
    res = dict(E6.readout(P, mols, ids, tr), **T2.basis_free(P, mols, ids))
    res["dH_residual_ratio"] = float(np.sqrt(np.mean([np.mean((mols[i]["B"].T @ dF_of(i) @ mols[i]["B"] - mols[i]["dH_true"]) ** 2) for i in ids])
                                             / np.mean([np.mean(mols[i]["dH_true"] ** 2) for i in ids])))
    return res


# ---------------------------------------------------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("molecules"); ap.add_argument("out_prefix")
    ap.add_argument("--threads", type=int, default=16); ap.add_argument("--sizes", default="45,100,all"); ap.add_argument("--epochs", type=int, default=60)
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--orbit-average-targets", action="store_true", help="E11.8 (25 Sep 2026): average every per-pair target over its symmetry orbit (graph automorphisms, same-parity pairs) before training, for every molecule with a manifest SMILES; the frequency/coupling read-outs still compare against the original dH_true")
    ap.add_argument("--tune", action="store_true", help="25 Sep 2026: per size and seed, inner validation split + fixed grid + early stopping (train_tuned); the fixed recipe is the default")
    ap.add_argument("--tune-stage3", default=None, help="25 Sep 2026: path of the stage-2 result json; stage 3 (read-out-aligned loss, λ grid) at its chosen setting per size and seed")
    ap.add_argument("--tune-stage2", action="store_true", help="25 Sep 2026: with --tune, also loss {mse, huber} x optimiser {adamw, sgd-nesterov} at the stage-1 setting")
    ap.add_argument("--seeds", default="0,1,2", help="25 Sep 2026: seeds to train (the E11.2 orbit rerun uses 0); default unchanged")
    ap.add_argument("--shuffle-labels", action="store_true", help="E11.1 (25 Sep 2026): targets permuted within pair class across the pool — a control that must NOT learn")
    ap.add_argument("--dump", action="store_true", help="E11.2/3/6/7 (25 Sep 2026): per-molecule errors, pair-class breakdown, symmetry consistency, ring bond-bond terms of the seed-0 model at the full pool")
    ap.add_argument("--split", default="e6", help="e6 (default): E6 hold-outs (a) layer-A, (b) scaffolds. size:N (25 Sep 2026, size-extrapolation desk test): (a) := admitted molecules with more than N atoms, (b) := E6 scaffold hold-out with <= N atoms, pool := the rest with <= N atoms")
    ap.add_argument("--pool-layers", default=None, help="27 Sep 2026 (rung C comparison): with split e6, keep only these layers in the pool, e.g. A,A2; default unchanged (all admitted)")
    ap.add_argument("--pattern", default="c", choices=sorted(PATTERN_REACH), help="1 Oct 2026: the pair support (c = registered; d/e/f = disjoint pairs up to 1/2/3 bonds apart)")
    ap.add_argument("--target", default="projected", choices=["projected", "ls"],
                    help="1 Oct 2026 (H9): per-pair target — 'projected' = the registered minimum-norm internal ΔF; 'ls' = the ridge-anchored least-squares ΔF on this pattern")
    ap.add_argument("--ls-lam", type=float, default=LAM_REL, help="ridge of the LS target toward the projected truth (rungC_targets.LAM_REL)")
    ap.add_argument("--use-analytic", action="store_true",
                    help="23 Sep: for molecules with hessian_<tag>_analytic.npz (pyscf second route, corpus/analytic_hessians.py) use those Hessians instead of the psi4 "
                         "finite-difference ones (benzene's FD wB97X Hessian was a 133 cm-1 artefact)")
    a = ap.parse_args(); torch.set_num_threads(a.threads); t0 = time.time()
    mols = T2.load(a.molecules)
    test_a, test_b, cores, pool = E6.splits(mols)
    substituted = []
    if a.use_analytic:
        import e7_rungB_reread_analytic as RR
        for i, m in mols.items():
            d = Path(a.molecules) / i
            if (d / "hessian_b3lyp_analytic.npz").exists() and (d / "hessian_wb97x_analytic.npz").exists():
                RR.substitute(m, d); substituted.append(i)
        print(f"analytic second-route Hessians substituted for {len(substituted)} molecules: {substituted}", flush=True)
    mols = {i: m for i, m in mols.items() if not m["imaginary"]}
    test_a = [i for i in test_a if i in mols]; test_b = [i for i in test_b if i in mols]; pool = [i for i in pool if i in mols]
    if a.split.startswith("size:"):
        N = int(a.split.split(":")[1]); nat = {i: len(m["masses"]) for i, m in mols.items()}
        test_a = sorted(i for i in mols if nat[i] > N); test_b = [i for i in test_b if nat[i] <= N]
        pool = sorted((i for i in mols if nat[i] <= N and i not in set(test_b)), key=E6.sha)
        print(f"size split at {N} atoms: hold-out (a) = {len(test_a)} molecules > {N} atoms, (b) = {len(test_b)} scaffold molecules <= {N}, pool {len(pool)}", flush=True)
    nat = {i: len(m["masses"]) for i, m in mols.items()}
    if a.split == "e6" and a.pool_layers:
        keep = set(a.pool_layers.split(",")); pool = [i for i in pool if mols[i]["layer"] in keep]
        print(f"pool restricted to layers {sorted(keep)}: {len(pool)} molecules", flush=True)
    if a.split == "layerB":   # 25 Sep 2026, proof-of-learning pre-registration: pool = admitted layer-B molecules in hashed order; (a) all admitted layer A, (b) E6 scaffolds, (c) A2 larger than the training set (per size)
        pool = sorted((i for i, m in mols.items() if m["layer"] == "B"), key=E6.sha)
        test_a = sorted(i for i, m in mols.items() if m["layer"] == "A")
        print(f"layer-B split: pool {len(pool)} admitted layer-B molecules (hashed order), hold-out (a) {len(test_a)} layer-A parents, (b) {len(test_b)} scaffold molecules ({cores}); (c) per size", flush=True)
        assert pool, "no admitted layer-B molecules under the molecules directory"
    sizes = sorted({min(int(s) if s != "all" else len(pool), len(pool)) for s in a.sizes.split(",")})
    seeds = [int(s) for s in a.seeds.split(",")]
    if a.smoke:
        sizes, seeds, a.epochs = sizes[:1], [0], 2
    # pairs, features, targets (minimum-norm internal ΔF) per molecule
    for i, m in mols.items():
        g = json.load(open(Path(a.molecules) / i / "geometry.json"))
        pairs, X, c, B = molecule_pairs(g["symbols"], np.asarray(g["coords_bohr"]), m["F_low"], pattern=a.pattern)
        Bp = np.linalg.pinv(m["B"]); dFmn = Bp.T @ m["dH_true"] @ Bp
        if a.target == "ls":                                   # 1 Oct 2026: the ridge-anchored least-squares ΔF on this pattern (rungC_targets)
            mask = np.zeros(dFmn.shape, bool); mask[pairs[:, 0], pairs[:, 1]] = True; mask |= mask.T
            dFmn, _cached = cached_pattern_ls_target(Path(a.out_prefix).parent / "ls_targets", i, a.pattern, m["dH_true"], m["B"], m["masses"], mask,
                                                     lam_rel=a.ls_lam)
        m.update(pairs=pairs, X=X, pc=c, y=np.array([dFmn[i_, j_] for i_, j_ in pairs]), symbols=g["symbols"], coords=np.asarray(g["coords_bohr"]))
    if a.orbit_average_targets:
        import csv as _csv

        import e11_extras as E11
        man = {r["id"]: r for r in _csv.DictReader(open(Path(a.molecules).parent / "manifest.csv", newline="", encoding="utf-8"))}
        n_avg = 0; n_pairs_avg = 0; moved = []
        for i, m in mols.items():
            if i not in man: continue
            og = E11.orbit_groups(m, man[i]["smiles"])
            if not og: continue
            y0 = m["y"].copy()
            for g in og: m["y"][g] = m["y"][g].mean()
            n_avg += 1; n_pairs_avg += int(sum(len(g) for g in og)); moved.append(float(np.sqrt(np.mean((m["y"] - y0) ** 2)) / max(float(np.sqrt(np.mean(y0 ** 2))), 1e-12)))
        print(f"E11.8: targets averaged over symmetry orbits in {n_avg} molecules ({n_pairs_avg} pairs in orbits); RMS change of the targets, median {np.median(moved):.3f} of their RMS, max {max(moved):.3f}", flush=True)
    if a.shuffle_labels:
        import e11_extras as E11
        print(f"E11.1: targets shuffled within pair class across {E11.shuffle_targets(mols, pool, seed=0)} pool molecules — this run is a CONTROL", flush=True)
    npairs = np.array([len(m["pairs"]) for m in mols.values()])
    print(f"{len(mols)} molecules; pattern pairs per molecule {npairs.min()}–{npairs.max()} (features {mols[pool[0]]['X'].shape[1]}); hold-out (a) {len(test_a)}, (b) {len(test_b)} ({cores}); "
          f"pool {len(pool)}; sizes {sizes}; seeds {seeds}; epochs {a.epochs}", flush=True)
    tests = {"a": test_a, "b": test_b}
    res = {"date": datetime.now().strftime("%Y-%m-%d %H:%M"), "smoke": a.smoke, "n_molecules": len(mols), "holdout_a": test_a, "holdout_b": test_b, "scaffold_cores": cores,
           "pool": len(pool), "sizes": sizes, "seeds": seeds, "epochs": a.epochs, "n_features": int(mols[pool[0]]["X"].shape[1]), "substituted_analytic": substituted, "curve": {}}
    zero = {h: readouts(mols, ids, pool, lambda i: np.zeros_like(mols[i]["F_low"])) for h, ids in tests.items()}
    res["zero_rule"] = zero
    for n in sizes:
        tr = pool[:n]
        if a.split == "layerB":
            nmax = max(nat[i] for i in tr); tests["c"] = sorted(i for i, m in mols.items() if m["layer"] == "A2" and nat[i] > nmax and i not in set(test_b))
            res.setdefault("holdout_c", {})[str(n)] = dict(n_atoms_above=nmax, ids=tests["c"]); res.setdefault("zero_rule_c", {})[str(n)] = readouts(mols, tests["c"], tr, lambda i: np.zeros_like(mols[i]["F_low"])) if tests["c"] else None
        X = np.concatenate([mols[i]["X"] for i in tr]); y = np.concatenate([mols[i]["y"] for i in tr]); c = np.concatenate([mols[i]["pc"] for i in tr])
        mu = X.mean(0); sd = X.std(0) + 1e-6
        tscale = np.array([max(float(np.std(y[c == k])), 1e-6) if (c == k).any() else 1.0 for k in range(len(PAIR_CLASS))], np.float32)
        row = {"n": n, "n_pairs_train": int(len(y)), "target_scale_per_class": {PAIR_CLASS[k]: float(tscale[k]) for k in range(len(PAIR_CLASS))}, "B1_mlp": {"per_seed": []}, "B2_gbt": {}}
        t1 = time.time()
        for seed in seeds:
            if a.tune_stage3:
                S2 = json.load(open(a.tune_stage3))
                m_, tune_rec = train_stage3_tuned(mols, tr, seed, mu, sd, tscale, S2["curve"][str(n)]["tuning"][str(seed)]["chosen"], log=lambda s: print(s, flush=True)); row.setdefault("tuning", {})[str(seed)] = tune_rec
            elif a.tune:
                m_, tune_rec = train_tuned(mols, tr, seed, mu, sd, tscale, log=lambda s: print(s, flush=True), stage2=a.tune_stage2); row.setdefault("tuning", {})[str(seed)] = tune_rec
            else:
                m_ = train_mlp(X, y, c, seed, a.epochs, mu, sd, tscale)
            pred = {i: assemble(mols[i], mols[i]["pairs"], predict_mlp(m_, mols[i]["X"], mols[i]["pc"], mu, sd, tscale)) for i in sorted(set(sum(tests.values(), [])))}
            if a.dump and seed == seeds[0] and n == sizes[-1]:
                import e11_extras as E11
                vals0 = {i: predict_mlp(m_, mols[i]["X"], mols[i]["pc"], mu, sd, tscale) for i in sorted(set(sum(tests.values(), [])))}
                E11.dump(mols, tests, pred, vals0, a.out_prefix, a.molecules, PAIR_CLASS); print("E11 dump written", flush=True)
            row["B1_mlp"]["per_seed"].append({h: readouts(mols, ids, tr, lambda i, pred=pred: pred[i]) for h, ids in tests.items()})
        row["B1_mlp"]["mean"] = {h: E6.mean_records([p[h] for p in row["B1_mlp"]["per_seed"]]) for h in tests}; row["B1_mlp"]["seconds"] = round(time.time() - t1)
        t2 = time.time()
        from sklearn.ensemble import HistGradientBoostingRegressor
        gbt = HistGradientBoostingRegressor(max_iter=(20 if a.smoke else 400), learning_rate=0.08, max_leaf_nodes=63, random_state=0).fit(X, y)
        pred = {i: assemble(mols[i], mols[i]["pairs"], gbt.predict(mols[i]["X"])) for i in sorted(set(sum(tests.values(), [])))}
        row["B2_gbt"] = {h: readouts(mols, ids, tr, lambda i, pred=pred: pred[i]) for h, ids in tests.items()}; row["B2_gbt"]["seconds"] = round(time.time() - t2)
        for label, r_ in (("B1 MLP", row["B1_mlp"]["mean"]), ("B2 GBT", row["B2_gbt"])):
            for h in tests:
                x = r_[h]
                print(f"n={n:3d} ({h}) {label}: diag " + " ".join(f"{F} {x['diag_rms'][F]:6.2f} |" for F in FAMILIES)
                      + f" ring couplings {x['coupling_rms']:.2f} vs zero {x['coupling_zero_rms']:.2f} (ratio {x['coupling_ratio']:.2f}) | block {x['block_rms']:.2f} vs median {x['block_median_rule_rms']:.2f}"
                      + f" | corrected ω {x['corrected_freq_rms']:.2f} (zero {x['corrected_freq_rms_zero_rule']:.2f}) | overlap {x['duschinsky_overlap_median']:.3f} | ΔH residual {x['dH_residual_ratio']:.2f}", flush=True)
        res["curve"][str(n)] = row
        json.dump(res, open(a.out_prefix + ".json", "w"), indent=1)
    ln = np.log(sizes)
    ratios = {h: [res["curve"][str(n)]["B1_mlp"]["mean"][h]["coupling_ratio"] for n in sizes] for h in tests}
    slope = {h: (float(np.polyfit(ln, np.log(np.maximum(ratios[h], 1e-6)), 1)[0]) if len(sizes) > 1 else float("nan")) for h in tests}
    nf = str(sizes[-1]); ra = res["curve"][nf]["B1_mlp"]["mean"]["a"]["coupling_ratio"]; rb = res["curve"][nf]["B1_mlp"]["mean"]["b"]["coupling_ratio"]
    verdict = "WIN" if (ra <= 0.6 and rb <= 0.6 and slope["a"] < 0) else ("LOSE" if ra >= 0.9 else "between")
    res["readings"] = {"coupling_ratio_curve_mlp": ratios, "slope_mlp": slope, "verdict": verdict, "ratio_a_full": ra, "ratio_b_full": rb}; res["seconds"] = round(time.time() - t0)
    json.dump(res, open(a.out_prefix + ".json", "w"), indent=1)
    md = [f"# E7 / rung B — pairwise local force-constant terms, learned and projected ({res['date']}){' — SMOKE, NOT A RESULT' if a.smoke else ''}", "",
          f"{len(mols)} molecules; hold-out (a) {len(test_a)} layer-A molecules, (b) scaffold cores {cores} ({len(test_b)}); pool {len(pool)}; sizes {sizes}; seeds {seeds}; "
          f"{a.epochs} epochs; {res['n_features']} pair features; pattern pairs per molecule {npairs.min()}–{npairs.max()}. RMS in cm⁻¹; MLP mean over seeds.", "",
          "| n | hold-out | model | " + " | ".join(f"diag {F}" for F in FAMILIES) + " | ring coupling RMS / zero | ratio | ring block / median | corrected ω RMS (zero) | overlap | ΔH residual |",
          "|---|---|---|" + "---|" * (len(FAMILIES) + 6)]
    for n in sizes:
        for h in res["curve"][str(n)]["B1_mlp"]["mean"]:
            for label, x in (("zero rule", zero[h] if h in zero else res["zero_rule_c"][str(n)]), ("B1 MLP", res["curve"][str(n)]["B1_mlp"]["mean"][h]), ("B2 GBT", res["curve"][str(n)]["B2_gbt"][h])):
                md.append(f"| {n} | ({h}) | {label} | " + " | ".join(f"{x['diag_rms'][F]:.2f}" for F in FAMILIES)
                          + f" | {x['coupling_rms']:.2f} / {x['coupling_zero_rms']:.2f} | **{x['coupling_ratio']:.2f}** | {x['block_rms']:.2f} / {x['block_median_rule_rms']:.2f} | {x['corrected_freq_rms']:.2f} ({x['corrected_freq_rms_zero_rule']:.2f}) | {x['duschinsky_overlap_median']:.3f} | {x['dH_residual_ratio']:.2f} |")
    md += ["", "## Readings (pre-registered)", "",
           "- B1 MLP ring coupling ratio vs n: (a) " + ", ".join(f"{n}: {v:.2f}" for n, v in zip(sizes, ratios['a'], strict=True)) + f" (slope {slope['a']:+.2f}); (b) " + ", ".join(f"{n}: {v:.2f}" for n, v in zip(sizes, ratios['b'], strict=True)) + f" (slope {slope['b']:+.2f})",
           f"- Verdict at n = {nf}: ratio (a) {ra:.2f}, (b) {rb:.2f}, slope (a) {slope['a']:+.2f} → **{verdict}** (win: ≤ 0.6 on both and a negative slope; lose: ≥ 0.9 on (a))",
           "", f"Total {res['seconds']} s."]
    open(a.out_prefix + ".md", "w", encoding="utf-8").write("\n".join(md) + "\n")
    print("wrote", a.out_prefix + ".json/.md", f"in {res['seconds']} s", flush=True)


if __name__ == "__main__":
    main()
