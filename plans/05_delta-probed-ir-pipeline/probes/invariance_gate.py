"""The invariance gate before any training (TASKS 349, item 4 of `GoalGathering/notes/Design_2026-11-23_Presentation_Dependence_Repair.md`).

A fixed set of molecules is presented in other ways — rigid rotations, the mirror image, other atom listings (random and SMILES-like) and
explicit swaps of graph-equivalent atoms — by renumbering and turning the stored geometry and analytic B3LYP Hessian. For every
presentation the network's input tensors are built by the inference path (`rungC_infer.input_tensors_of`, the trainer's own functions)
and compared with the stored presentation's, and the carried networks' corrected band positions are compared mode for mode (sorted).

**The declared gauge.** Wilson's B and the internal force constants F_int may differ by the order of the primitives and by one sign per
primitive (B row p → s_p B_p, F_pq → s_p s_q F_pq): these only carry the projection and the network's output back to Cartesians. Every
tensor the head reads — the pair list and its features, the pair and pattern classes, the primitive parities, sines and pooling — must be
equal after the atom map and the primitive map, within INPUT_RTOL; the Cartesian inputs must transform with the frame. Every printed
band, per seed and for the seed mean, must stay within BAND_TOL_CM. A presentation passes only when all of this holds; the gate passes
only when every presentation of every molecule passes, and it exits 1 otherwise.

    python probes/invariance_gate.py [--molecules <id> ...] [--rotations 8] [--listings 12] [--ties 4] [--seed 0]
                                     [--kinds release measurement] --out <record.json> [--table <table.md>]
"""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np

PLAN = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(PLAN / "modules" / "08_industry_synthesis"), str(PLAN / "probes"), str(PLAN / "src")]
from m08 import pipeline as P  # noqa: E402
from network_invariance_check import random_rotation, smiles_like_order, transformed  # noqa: E402
from rungC_intensities import mode_intensities  # noqa: E402  (on the path through m08.pipeline)

from dpir.provenance import provenance  # noqa: E402

INPUT_RTOL = 1e-4      # float32 inputs built from a turned geometry agree to about 1e-6; a convention changes them by order one
BAND_TOL_CM = 0.01     # the printed precision (the design note's 'every printed number to 0.01 cm⁻¹')
ROW_MATCH = 1e-5       # |cos| of two B rows above 1 - ROW_MATCH: the same primitive
MIRROR = np.diag([1.0, 1.0, -1.0])
RIGID_MOTIONS = 6       # translations and rotations of a non-linear molecule

# The registered set (TASKS 349): a linear group, out-of-plane coordinates, symmetric molecules, ties, and one control without graph ties.
MOLECULES = {
    "A_3100da3761": "benzonitrile", "A_014f8519af": "diphenylacetylene", "A_78896cfe24": "9-methylanthracene",
    "A_5a75c6c39e": "diphenyl ether", "B_00d49961e3": "2-F-benzotrifluoride", "A_fdc27f1bd1": "biphenyl",
    "A2_19eaf39036": "nitrophenanthrene", "A_69789470db": "2-methylnaphthalene", "A_ea73419366": "1-methylnaphthalene",
    "A_8448043181": "benzene", "B_0774d4b03f": "thiazole-5-carbaldehyde (control, no graph ties)",
}
ATOM_KEYS = ("Z", "masses", "hidx")                       # one value per atom, frame-free
PRIMITIVE_VECTORS = ("podd", "psin")                      # one value per primitive, read by the head
PRIMITIVE_MATRICES = ("pat_cls",)                         # primitive × primitive, read by the head
PAIR_KEYS = ("pcls", "pfeat")                             # one row per entry of `pairs`, read by the head


@dataclass(frozen=True)
class Presentation:
    """Listed atom i is stored atom perm[i]; the listed coordinates are the stored ones turned by M (x' = M x, det M = ±1)."""

    kind: str
    perm: np.ndarray
    M: np.ndarray


@dataclass(frozen=True)
class PresentationCounts:
    rotations: int
    listings: int
    ties: int


def tie_classes(symbols: list[str], coords: np.ndarray) -> list[list[int]]:
    """Groups of graph-equivalent atoms (RDKit's canonical ranks without tie-breaking, bonds from the geometry), each of two or more."""
    from rdkit import Chem
    from rdkit.Chem import rdDetermineBonds

    xyz = coords * P.RI.T2.BOHR2ANG
    block = f"{len(symbols)}\n\n" + "\n".join(f"{s.capitalize()} {x:.8f} {y:.8f} {z:.8f}" for s, (x, y, z) in zip(symbols, xyz, strict=True))
    mol = Chem.MolFromXYZBlock(block)
    if mol is None:
        raise ValueError("RDKit cannot read the geometry")
    rdDetermineBonds.DetermineConnectivity(mol)
    groups: dict[int, list[int]] = {}
    for atom, rank in enumerate(Chem.CanonicalRankAtoms(mol, breakTies=False)):
        groups.setdefault(int(rank), []).append(atom)
    return [g for g in groups.values() if len(g) > 1]


def tie_swaps(classes: list[list[int]], n_atoms: int, count: int, rng: np.random.Generator) -> list[np.ndarray]:
    """Up to `count` listings that each swap two graph-equivalent atoms and keep every other atom in place."""
    swaps = [(g[a], g[b]) for g in classes for a in range(len(g)) for b in range(a + 1, len(g))]
    picked = rng.permutation(len(swaps))[:count]
    out = []
    for k in picked:
        perm = np.arange(n_atoms)
        i, j = swaps[k]
        perm[[i, j]] = perm[[j, i]]
        out.append(perm)
    return out


def presentations(symbols: list[str], coords: np.ndarray, counts: PresentationCounts, rng: np.random.Generator) -> list[Presentation]:
    """The rotations, the mirror image (alone and turned), the listings (half random, half SMILES-like) and the tie swaps of one molecule."""
    n = len(symbols)
    identity, unit = np.arange(n), np.eye(3)
    out = [Presentation("rotation", identity, random_rotation(rng)) for _ in range(counts.rotations)]
    out += [Presentation("mirror", identity, MIRROR), Presentation("mirror", identity, random_rotation(rng) @ MIRROR)]
    half = counts.listings // 2
    out += [Presentation("listing", rng.permutation(n), unit) for _ in range(counts.listings - half)]
    out += [Presentation("listing", smiles_like_order(symbols, coords, rng), unit) for _ in range(half)]
    out += [Presentation("tie", p, unit) for p in tie_swaps(tie_classes(symbols, coords), n, counts.ties, rng)]
    return out


def write_presented(src: Path, dst: Path, pres: Presentation) -> None:
    """A folder with the molecule as presented: geometry.json (symbols, coordinates, masses listed) and the turned, renumbered Hessian."""
    g = json.loads((src / "geometry.json").read_text(encoding="utf-8"))
    with np.load(src / P.RI.LOW_HESSIAN) as z:
        H = np.asarray(z["H_projected"], float)
    H2, x2 = transformed(H, np.asarray(g["coords_bohr"], float), pres.perm, pres.M)
    listed = dict(g, symbols=[g["symbols"][i] for i in pres.perm], coords_bohr=x2.tolist(),
                  masses_amu=[g["masses_amu"][i] for i in pres.perm])
    dst.mkdir(parents=True)
    (dst / "geometry.json").write_text(json.dumps(listed), encoding="utf-8")
    np.savez(dst / P.RI.LOW_HESSIAN, H_projected=H2)


def back_to_stored(dH: np.ndarray, pres: Presentation) -> np.ndarray:
    """A Cartesian matrix of the presented molecule in the stored listing and frame (the inverse of `transformed`)."""
    n = len(pres.perm)
    big = np.kron(np.eye(n), pres.M)
    listed = big.T @ dH @ big
    idx = (3 * pres.perm[:, None] + np.arange(3)[None, :]).ravel()
    out = np.empty_like(listed)
    out[np.ix_(idx, idx)] = listed
    return out


def stored_columns(B: np.ndarray, pres: Presentation) -> np.ndarray:
    """Rows of a stored B as the presented molecule sees them: columns renumbered to the listing and turned by M."""
    k, n = B.shape[0], len(pres.perm)
    rows = B.reshape(k, n, 3)[:, pres.perm, :] @ pres.M.T
    return rows.reshape(k, 3 * n)


def match_primitives(B_ref: np.ndarray, B_cur: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(index of the presented primitive for each stored one or -1, its sign s_p): rows equal up to sign are the same primitive."""
    a = B_ref / np.linalg.norm(B_ref, axis=1, keepdims=True)
    b = B_cur / np.linalg.norm(B_cur, axis=1, keepdims=True)
    cos = a @ b.T
    best = np.argmax(np.abs(cos), axis=1)
    value = cos[np.arange(len(best)), best]
    found = np.abs(value) > 1 - ROW_MATCH
    if len(set(best[found].tolist())) != int(found.sum()):
        raise ValueError("two stored primitives match one presented primitive")
    return np.where(found, best, -1), np.where(found, np.sign(value), 0.0)


def relative_gap(a: np.ndarray, b: np.ndarray) -> float:
    """Largest |a - b| / max(1, |a|), 0 for empty arrays."""
    if a.size == 0:
        return 0.0
    return float(np.max(np.abs(a - b) / np.maximum(1.0, np.abs(a))))


def numpy_of(t: dict) -> dict:
    return {k: (v.numpy().astype(float) if hasattr(v, "numpy") else v) for k, v in t.items()}


def atom_gaps(ref: dict, cur: dict, pres: Presentation) -> dict:
    """The atom tensors: frame-free ones renumbered, the classes and the element-wise mass weight renumbered on both axes, positions
    and H_low turned too."""
    p = pres.perm
    gaps = {k: relative_gap(ref[k][p], cur[k]) for k in ATOM_KEYS}
    gaps["cls"] = relative_gap(ref["cls"][np.ix_(p, p)], cur["cls"])
    centred = ref["pos"] - ref["pos"].mean(axis=0)
    gaps["pos"] = relative_gap(centred[p] @ pres.M.T, cur["pos"] - cur["pos"].mean(axis=0))
    n = len(p)
    big = np.kron(np.eye(n), pres.M)
    idx = (3 * p[:, None] + np.arange(3)[None, :]).ravel()
    gaps["H_low"] = relative_gap(big @ ref["H_low"][np.ix_(idx, idx)] @ big.T, cur["H_low"])
    gaps["mw"] = relative_gap(ref["mw"][np.ix_(idx, idx)], cur["mw"])
    return gaps


def pair_rows(t: dict, to_ref: np.ndarray | None) -> dict:
    """Each pair's (pcls, pfeat) by its primitives, as an unordered key; `to_ref` renames presented primitives to stored ones."""
    rows = {}
    for r, (i, j) in enumerate(t["pairs"].astype(int)):
        a, b = (int(i), int(j)) if to_ref is None else (int(to_ref[i]), int(to_ref[j]))
        rows[(min(a, b), max(a, b))] = (t["pcls"][r], t["pfeat"][r])
    return rows


def primitive_gaps(ref: dict, cur: dict, pres: Presentation) -> dict:
    """The primitive tensors under the declared gauge: B and F_int up to order and sign, every head input up to order only."""
    pi, s = match_primitives(stored_columns(ref["B"], pres), cur["B"])
    gaps = {"primitives_stored": len(pi), "primitives_presented": len(cur["B"]), "primitives_unmatched": int((pi < 0).sum())}
    if gaps["primitives_unmatched"] or len(pi) != len(cur["B"]):
        return gaps
    gaps["B_gauge"] = relative_gap(s[:, None] * stored_columns(ref["B"], pres), cur["B"][pi])
    gaps["F_int_gauge"] = relative_gap(np.outer(s, s) * ref["F_int"], cur["F_int"][np.ix_(pi, pi)])
    gaps["F_int_raw"] = relative_gap(ref["F_int"], cur["F_int"][np.ix_(pi, pi)])
    gaps["B_rows_flipped"] = int((s < 0).sum())
    for k in PRIMITIVE_VECTORS:
        gaps[k] = relative_gap(ref[k], cur[k][pi])
    for k in PRIMITIVE_MATRICES:
        gaps[k] = relative_gap(ref[k], cur[k][np.ix_(pi, pi)])
    gaps["prim_pool"] = relative_gap(ref["prim_pool"][:, pres.perm], cur["prim_pool"][pi])
    gaps.update(pair_gaps(ref, cur, pi))
    return gaps


def pair_gaps(ref: dict, cur: dict, pi: np.ndarray) -> dict:
    """Pairs present on one side only, and the largest class and feature gaps of the pairs on both."""
    to_ref = np.empty(len(pi), dtype=int)
    to_ref[pi] = np.arange(len(pi))
    a, b = pair_rows(ref, None), pair_rows(cur, to_ref)
    common = sorted(a.keys() & b.keys())
    out = {"pairs_one_side": len(a.keys() ^ b.keys()), "pcls": 0.0, "pfeat": 0.0}
    if common:
        out["pcls"] = relative_gap(np.array([a[k][0] for k in common]), np.array([b[k][0] for k in common]))
        out["pfeat"] = relative_gap(np.stack([a[k][1] for k in common]), np.stack([b[k][1] for k in common]))
    return out


GAUGE_FREE = ("F_int_raw", "B_rows_flipped", "primitives_stored", "primitives_presented")   # reported, not judged


def input_verdict(gaps: dict) -> bool:
    """True when every judged input agrees: no primitive or pair on one side only, every gap within INPUT_RTOL."""
    if gaps.get("primitives_unmatched", 0) or gaps["primitives_stored"] != gaps["primitives_presented"] or gaps.get("pairs_one_side", 0):
        return False
    return all(v <= INPUT_RTOL for k, v in gaps.items() if k not in GAUGE_FREE and k not in ("primitives_unmatched", "pairs_one_side"))


def bands(H_low: np.ndarray, masses: np.ndarray, dH: np.ndarray) -> np.ndarray:
    """The 3N - 6 sorted signed wavenumbers (cm⁻¹) of the corrected Hessian left after the six of smallest size, the rigid motions
    (every molecule of the set is non-linear): a fixed count, so a soft mode crossing the printed 20 cm⁻¹ cut is a change of value,
    not of length, and the rigid modes' numerical noise is not read."""
    freq = mode_intensities(H_low + dH, masses, np.zeros((3, H_low.shape[0])), vib_min_cm=0.0)[0]
    return np.sort(freq[np.argsort(np.abs(freq))[RIGID_MOTIONS:]])


def band_gaps(ref_bands: dict, H_low: np.ndarray, masses: np.ndarray, dH_by_net: dict, pres: Presentation) -> dict:
    """Largest band change per network kind, per seed and for the seed mean (the printed number), in the stored listing and frame."""
    out = {}
    for kind, per_seed in dH_by_net.items():
        mapped = [back_to_stored(dH, pres) for dH in per_seed]
        seeds = [float(np.max(np.abs(bands(H_low, masses, m) - r))) for m, r in zip(mapped, ref_bands[kind]["seeds"], strict=True)]
        mean = float(np.max(np.abs(bands(H_low, masses, np.mean(mapped, axis=0)) - ref_bands[kind]["mean"])))
        out[kind] = {"seed_max_cm": max(seeds), "seed_mean_cm": mean}
    return out


class Networks:
    """The carried networks of each kind asked for, loaded once."""

    def __init__(self, kinds: tuple[str, ...]) -> None:
        self.by_kind = {k: P.load_networks(P.carried_models(k)) for k in kinds}
        self.names = {k: [p.name for p in P.carried_models(k)] for k in kinds}

    def corrections(self, d: Path) -> dict:
        return {k: P.seed_corrections(nets, d) for k, nets in self.by_kind.items()}

    def tensors(self, d: Path) -> dict:
        """One kind's first seed's input tensors (every carried seed of a version shares its tensor settings; checked at load)."""
        settings = {repr(cfg) for nets in self.by_kind.values() for _m, cfg in nets}
        if len(settings) != 1:
            raise ValueError(f"the carried networks build their inputs in {len(settings)} ways; the gate compares one")
        _model, cfg = next(iter(self.by_kind.values()))[0]
        return numpy_of(P.RI.input_tensors_of(d, cfg))


def check_molecule(mol_id: str, nets: Networks, counts: PresentationCounts, rng: np.random.Generator) -> dict:
    src = P.CORPUS / mol_id
    g = json.loads((src / "geometry.json").read_text(encoding="utf-8"))
    symbols, coords = list(g["symbols"]), np.asarray(g["coords_bohr"], float)
    masses = np.asarray(g["masses_amu"], float)
    with np.load(src / P.RI.LOW_HESSIAN) as z:
        H_low = np.asarray(z["H_projected"], float)
    ref_t = nets.tensors(src)
    ref_dH = nets.corrections(src)
    ref_bands = {k: {"seeds": [bands(H_low, masses, d) for d in v], "mean": bands(H_low, masses, np.mean(v, axis=0))} for k, v in ref_dH.items()}
    rows = []
    for pres in presentations(symbols, coords, counts, rng):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp) / "presented"
            write_presented(src, d, pres)
            inputs = {**atom_gaps(ref_t, cur := nets.tensors(d), pres), **primitive_gaps(ref_t, cur, pres)}
            out = band_gaps(ref_bands, H_low, masses, nets.corrections(d), pres)
        passed = input_verdict(inputs) and all(v["seed_max_cm"] <= BAND_TOL_CM and v["seed_mean_cm"] <= BAND_TOL_CM for v in out.values())
        rows.append({"kind": pres.kind, "perm": pres.perm.tolist(), "det": round(float(np.linalg.det(pres.M))), "inputs": inputs,
                     "bands": out, "passed": passed})
    return {"id": mol_id, "name": MOLECULES.get(mol_id, ""), "atoms": len(symbols), "passed": all(r["passed"] for r in rows),
            "presentations": rows}


def summary_rows(record: dict) -> list[str]:
    """One table line per molecule and kind of presentation: passed/total, the largest printed band change and the first failing input."""
    lines = ["| molecule | presentation | passed | printed band, release seed mean (cm⁻¹) | largest per seed, any kind | inputs that differ |",
             "|---|---|---|---|---|---|"]
    for m in record["molecules"]:
        for kind in ("rotation", "mirror", "listing", "tie"):
            rows = [r for r in m["presentations"] if r["kind"] == kind]
            if not rows:
                continue
            mean = max(r["bands"].get(P.NK.RELEASE, {}).get("seed_mean_cm", float("nan")) for r in rows)
            seed = max(v["seed_max_cm"] for r in rows for v in r["bands"].values())
            bad = sorted({k for r in rows for k in failing_inputs(r["inputs"])})
            lines.append(f"| {m['name']} ({m['id']}) | {kind} | {sum(r['passed'] for r in rows)}/{len(rows)} | {mean:.3f} | {seed:.3f} | "
                         f"{', '.join(bad) or '—'} |")
    return lines


def failing_inputs(gaps: dict) -> list[str]:
    """The judged inputs of one presentation that break the gauge."""
    bad = [k for k in ("primitives_unmatched", "pairs_one_side") if gaps.get(k, 0)]
    if gaps["primitives_stored"] != gaps["primitives_presented"]:
        bad.append("primitive_count")
    return bad + [k for k, v in gaps.items() if k not in GAUGE_FREE and k not in ("primitives_unmatched", "pairs_one_side") and v > INPUT_RTOL]


def write_atomic(path: Path, text: str) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(path)


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--molecules", nargs="+", default=list(MOLECULES))
    ap.add_argument("--rotations", type=int, default=8)
    ap.add_argument("--listings", type=int, default=12)
    ap.add_argument("--ties", type=int, default=4)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--kinds", nargs="+", choices=(P.NK.RELEASE, P.NK.MEASUREMENT), default=[P.NK.RELEASE, P.NK.MEASUREMENT])
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--table", type=Path)
    a = ap.parse_args(argv)
    if a.rotations < 1 or a.listings < 2 or a.ties < 0:
        ap.error("--rotations ≥ 1, --listings ≥ 2 (one random and one SMILES-like), --ties ≥ 0")
    unknown = [m for m in a.molecules if not (P.CORPUS / m / P.RI.LOW_HESSIAN).exists()]
    if unknown:
        ap.error(f"no {P.RI.LOW_HESSIAN} in the corpus for {unknown}")
    return a


def main(argv: list[str] | None = None) -> int:
    a = parse_args(argv)
    nets = Networks(tuple(a.kinds))
    counts = PresentationCounts(a.rotations, a.listings, a.ties)
    rng = np.random.default_rng(a.seed)
    molecules = []
    for mol_id in a.molecules:
        molecules.append(check_molecule(mol_id, nets, counts, rng))
        print(f"{mol_id} {MOLECULES.get(mol_id, '')}: {'PASS' if molecules[-1]['passed'] else 'FAIL'}", flush=True)
    record = {"passed": all(m["passed"] for m in molecules), "input_rtol": INPUT_RTOL, "band_tol_cm": BAND_TOL_CM,
              "counts": vars(counts), "seed": a.seed, "networks": nets.names, "molecules": molecules, "provenance": provenance()}
    write_atomic(a.out, json.dumps(record, indent=1, default=str))
    table = "\n".join(summary_rows(record)) + "\n"
    if a.table:
        write_atomic(a.table, table)
    print(table + f"gate: {'PASS' if record['passed'] else 'FAIL'}", flush=True)
    return 0 if record["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
