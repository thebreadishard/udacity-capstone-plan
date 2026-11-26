"""The reads of the first tests of ideas 2 and 3 for cheaper coupled-cluster quality (TASKS 319;
GoalGathering/notes/PreRegistration_2026-11-26_CC_Ideas_Split_and_Transfer.md).

  split     test A: the (T) part of benzene's out-of-plane modes in cc-pVDZ and in cc-pVTZ, from the held CCSD(T) Hessians and the
            CCSD rows of `ccsd_oop_rows.py`; the change between the two sets against the registered lines.
  transfer  test B: benzene's residual R = CCSD(T)/cc-pVTZ − composite, cut to pairs within d bonds and carried onto pyridine by the
            E9 construction, against pyridine's CCSD(T)/cc-pVTZ out-of-plane block (10 Nov); its eight out-of-plane modes.

    python probes/cc_ideas_read.py split <ccsd rows cc-pVDZ.npz> <ccsd rows cc-pVTZ.npz> <benzene planeframe.json> <out prefix>
    python probes/cc_ideas_read.py transfer <out prefix>
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from scipy.optimize import minimize_scalar

PLAN = Path(__file__).resolve().parents[1]
M05 = PLAN / "modules" / "05_support_predictor"
sys.path.insert(0, str(PLAN / "probes"))
sys.path.insert(0, str(M05 / "m05"))
import ano_step_read as A  # noqa: E402
import cc_composite_full_check as C  # noqa: E402
import e8_symmetry as SYM  # noqa: E402
import geometry_term_check as GT  # noqa: E402
from qc_common import write_atomic  # noqa: E402

# ---- test A
SPLIT_MODES = ("ω4", "ω5", "ω17")     # the modes of the 25 Nov diagnostic
HOLDS_LINE_CM = 2.0                   # SPLIT HOLDS: |change| under this on each
CARRIES_LINE_CM = 5.0                 # (T) CARRIES IT: |change| at or over this on any
SPREAD_LINE = 1e-4                    # a.u.: the rows' symmetry spread
ENERGY_ROUTE_LINE = 1e-4              # a.u.: H_kk from the energies against the gradient route (amendment 2: 1e-3 guarded nothing)
ASYMMETRY_LINE = 1e-4                 # a.u.: H[k, k'] from the row of k against the row of k' (amendment 2)
BASES = {"dz": "cc-pvdz", "tz": "cc-pvtz"}
# ---- test B
PYRIDINE = "A_6e858b26e5"
PYRIDINE_TRUTH = PLAN / "probes" / "results_m1" / "anchor_oop_checks_2026-11-05" / "read_pyridine" / "pyridine_cc_tz_oop_truth.npz"
TRANSFER_LINE_CM = 2.0                # TRANSFERS: rms at or under this
GAIN_LINE_CM = 1.0                    # NO TRANSFER: not at least this much under the composite's own rms
JUDGED_BONDS = 2
BOND_CUTS: tuple[int | None, ...] = (0, 1, 2, 3, None)
OOP_SHARE = 0.5                       # a mode is out of plane with more than this share of its amplitude along the normal
MAP_LINE_BOHR = 0.5                   # an atom of the core may lie this far from its partner after the rigid alignment
SCALE_BOUNDS = (0.9, 1.2)             # the one-parameter control's search range for the out-of-plane block's scale


# ---------------------------------------------------------------- test A: the (T) part between two basis sets

@dataclass(frozen=True)
class CcsdBlock:
    """The CCSD out-of-plane block in the plane frame with its three checks (a.u.)."""
    block_r: np.ndarray
    spread: float
    route_gap: float
    asymmetry: float


def ccsd_block(rows: Path, pf: C.PlaneFrame, basis: str, held: Path) -> CcsdBlock:
    """The symmetrised block of a `ccsd_oop_rows.py` file; refuses a file of another method, basis or geometry, and one whose
    step or frozen core differs from the held CCSD(T) Hessian it is compared with."""
    n = len(pf.symbols)
    with np.load(held, allow_pickle=True) as h:
        level = ("ccsd", basis, float(h["step"]), int(h["frozen"]))
    with np.load(rows) as z:
        said = (str(z["method"]), str(z["basis"]), float(z["step"]), int(z["frozen"]))
        if said != level:
            raise SystemExit(f"{rows}: {said}, not {level} (method, basis, step and frozen core of {held.parent.name})")
        if np.abs(np.asarray(z["coords_bohr"], float) - pf.coords).max() > C.FRAME_TOL_BOHR:
            raise SystemExit(f"{rows}: not at the plane-frame geometry")
        ks = [int(k) for k in z["ks"]]
        row = {k: np.asarray(z[f"row_{k:02d}"], float) for k in ks}
        route_gap = max(abs(row[k][k] - float(z[f"energy_route_{k:02d}"])) for k in ks)
    asymmetry = max((abs(row[a][b] - row[b][a]) for a in ks for b in ks if a < b), default=0.0)
    ops = SYM.point_group_ops(pf.symbols, pf.coords)
    _, reps = SYM.unique_displacements(ops, n)
    block_r, spread = C.assemble(rows, ops, reps, n, C.OUT_OF_PLANE)
    return CcsdBlock(block_r, float(spread), float(route_gap), float(asymmetry))


def check_problem(blocks: dict[str, CcsdBlock]) -> str | None:
    """Why the split has no outcome, or None."""
    for name, block in blocks.items():
        for value, line, what in ((block.spread, SPREAD_LINE, "the rows' symmetry spread"),
                                  (block.route_gap, ENERGY_ROUTE_LINE, "the energy route against the gradient route"),
                                  (block.asymmetry, ASYMMETRY_LINE, "one element from two rows")):
            if not value <= line:
                return f"{BASES[name]}: {what}, {value:.1e} a.u., is over {line:.0e}"
    return None


def triples_parts(frame: A.Frame, H_ccsd_t: np.ndarray, V: np.ndarray, block_r: np.ndarray) -> dict[str, dict[str, float]]:
    """Per out-of-plane mode: ω of the CCSD(T) Hessian, ω with the out-of-plane block from CCSD, and their difference."""
    full = A.named(A.own_modes(frame, H_ccsd_t)[0], frame.keys)
    ccsd = A.named(A.own_modes(frame, C.oop_block_replaced(H_ccsd_t, V, block_r))[0], frame.keys)
    return {m: {"ccsd_t": full[m], "ccsd": ccsd[m], "t_part": full[m] - ccsd[m]} for m in A.GROUPS["out of plane"]}


def changes_between(parts: dict[str, dict[str, dict[str, float]]]) -> dict[str, float]:
    """Per mode: the (T) part in cc-pVTZ minus the (T) part in cc-pVDZ."""
    return {m: parts["tz"][m]["t_part"] - parts["dz"][m]["t_part"] for m in parts["dz"]}


def split_outcome(changes: dict[str, float]) -> str:
    """The registered lines on the judged modes."""
    sizes = [abs(changes[m]) for m in SPLIT_MODES]
    if any(math.isnan(size) for size in sizes):
        raise ValueError(f"a judged change is not a number: {changes}")
    if max(sizes) >= CARRIES_LINE_CM:
        return "(T) CARRIES IT"
    if max(sizes) < HOLDS_LINE_CM:
        return "SPLIT HOLDS"
    return "BETWEEN"


def read_split(rows_dz: Path, rows_tz: Path, planeframe: Path) -> dict:
    inputs = A.Inputs()
    frame, sym, x0 = A.load_frame(inputs)
    pf = C.load_planeframe(planeframe)
    pf.check(x0)
    cc, _ = A.conventional_parts(inputs, sym, x0)
    blocks = {"dz": ccsd_block(rows_dz, pf, BASES["dz"], inputs.cc_dz), "tz": ccsd_block(rows_tz, pf, BASES["tz"], inputs.cc_tz)}
    record: dict = {"checks": {n: {"symmetry_spread": b.spread, "energy_route_gap": b.route_gap, "row_asymmetry": b.asymmetry}
                               for n, b in blocks.items()}}
    problem = check_problem(blocks)
    if problem is not None:
        return record | {"outcome": "NO OUTCOME", "reason": problem}
    parts = {}
    for name, block in blocks.items():
        try:
            parts[name] = triples_parts(frame, cc[name], pf.V, block.block_r)
        except A.Unreadable as stop:
            return record | {"outcome": "NO OUTCOME", "reason": f"{BASES[name]}: {stop}"}
    changes = changes_between(parts)
    return record | {"parts": parts, "change": changes, "outcome": split_outcome(changes)}


def report_split(r: dict) -> list[str]:
    md = ["# Test A: the (T) part of benzene's out-of-plane modes, cc-pVDZ against cc-pVTZ", "",
          "Checks (a.u.): " + "; ".join(f"{BASES[n]} symmetry spread {c['symmetry_spread']:.1e}, energy route {c['energy_route_gap']:.1e}, "
                                        f"one element from two rows {c['row_asymmetry']:.1e}" for n, c in r["checks"].items()), ""]
    if "parts" in r:
        md += ["| mode | CCSD(T)/DZ | CCSD/DZ | (T) part DZ | CCSD(T)/TZ | CCSD/TZ | (T) part TZ | change | judged |", "|---|" + "---|" * 8]
        for m, change in r["change"].items():
            dz, tz = r["parts"]["dz"][m], r["parts"]["tz"][m]
            md.append(f"| {m} | {dz['ccsd_t']:.1f} | {dz['ccsd']:.1f} | {dz['t_part']:+.2f} | {tz['ccsd_t']:.1f} | {tz['ccsd']:.1f} | "
                      f"{tz['t_part']:+.2f} | {change:+.2f} | {'yes' if m in SPLIT_MODES else ''} |")
        md.append("")
    md.append(f"**Outcome (registered lines, {', '.join(SPLIT_MODES)}): {r['outcome']}**" + (f" — {r['reason']}" if "reason" in r else ""))
    return md


# ---------------------------------------------------------------- test B: benzene's residual carried to pyridine

class WrongModeCount(Exception):
    """A planar molecule's Hessian whose out-of-plane modes are not N − 3."""


@dataclass(frozen=True)
class Molecule:
    """A planar molecule as test B reads it: the Hessian that is corrected (its composite) and the one it is compared with."""
    mol_id: str
    sym: list[str]
    x: np.ndarray
    composite: np.ndarray
    truth: np.ndarray


def oop_modes(H: np.ndarray, mol: Molecule) -> tuple[np.ndarray, np.ndarray]:
    """(ω in cm⁻¹ ascending, mass-weighted modes as columns) of the modes with more than OOP_SHARE of their amplitude along the
    plane normal; a planar molecule of N atoms has N − 3."""
    w, q = GT.modes_at_target(H, mol.sym, mol.x, mol.mol_id)
    normal = np.linalg.svd(mol.x - mol.x.mean(0))[2][2]
    share = ((q.reshape(len(mol.sym), 3, -1) * normal[None, :, None]).sum(1) ** 2).sum(0)
    keep = np.flatnonzero(share > OOP_SHARE)
    if len(keep) != len(mol.sym) - 3:
        raise WrongModeCount(f"{len(keep)} out-of-plane modes, not {len(mol.sym) - 3}")
    keep = keep[np.argsort(w[keep])]
    return w[keep], q[:, keep]


def against_truth(H: np.ndarray, mol: Molecule) -> dict:
    """A Hessian's out-of-plane modes against the truth's, paired in order of frequency: the rms, the differences, and whether the
    pairing by overlap of the mode vectors is the same one. A Hessian without N − 3 such modes is recorded as unreadable."""
    truth_w, truth_q = oop_modes(mol.truth, mol)
    try:
        w, q = oop_modes(H, mol)
    except WrongModeCount as stop:
        return {"unreadable": str(stop)}
    order, overlap = GT.paired(truth_q, q)
    return {"rms": float(np.sqrt(np.mean((w - truth_w) ** 2))), "minus_truth": (w - truth_w).tolist(),
            "frequency_order_is_overlap_pairing": bool(np.array_equal(order, np.arange(len(w)))), "smallest_overlap2": overlap}


def carried_residual(R_core: np.ndarray, mapping: dict[int, int], rotation: np.ndarray, hops: np.ndarray, bonds: int | None,
                     left_out: set[int]) -> np.ndarray:
    """R of the core on the target's atoms: blocks rotated by E9's `rebuild`, pairs farther than `bonds` in the target's graph and
    every pair with an atom of `left_out` zero."""
    from e9_core_transfer import rebuild

    n = len(hops)
    carried = rebuild(np.zeros((3 * n, 3 * n)), R_core, mapping, rotation, left_out, True)
    if bonds is None:
        return carried
    return np.where(np.kron(hops <= bonds, np.ones((3, 3), dtype=bool)), carried, 0.0)


def alignment_error(x_core: np.ndarray, x_target: np.ndarray, mapping: dict[int, int], rotation: np.ndarray) -> float:
    """The largest distance (bohr) between a mapped core atom, rigidly placed with `rotation`, and its partner."""
    core, target = x_core[list(mapping)], x_target[list(mapping.values())]
    placed = (core - core.mean(0)) @ rotation.T + target.mean(0)
    return float(np.linalg.norm(placed - target, axis=1).max())


def oop_scaled(H: np.ndarray, x: np.ndarray, scale: float) -> np.ndarray:
    """H with its out-of-plane block multiplied by `scale` (the plane from the geometry's principal frame)."""
    T = C.plane_rotation(C.plane_frame(x)[0], len(x))
    H_r = T.T @ H @ T
    return T @ (H_r + (scale - 1.0) * C.oop_part(H_r)) @ T.T


def fitted_scale(core: Molecule) -> float:
    """The control's one parameter: the scale of the core's out-of-plane block that brings its composite closest to its truth."""
    best = minimize_scalar(lambda s: against_truth(oop_scaled(core.composite, core.x, s), core)["rms"], bounds=SCALE_BOUNDS,
                           method="bounded", options={"xatol": 1e-6})
    return float(best.x)


def transfer_outcome(judged_rms: float, composite_rms: float) -> str:
    """The registered lines; TRANSFERS is read before NO TRANSFER (amendment 2: the two meet only with the composite between the
    line and the line plus the gain)."""
    if composite_rms <= TRANSFER_LINE_CM:
        return "NO OUTCOME"
    if judged_rms <= TRANSFER_LINE_CM:
        return "TRANSFERS"
    if judged_rms > composite_rms - GAIN_LINE_CM:
        return "NO TRANSFER"
    return "BETWEEN"


def smiles_of(mol_id: str) -> str:
    with open(C.corpus_dir(mol_id).parent.parent / "manifest.csv", newline="", encoding="utf-8") as fh:
        found = [row["smiles"] for row in csv.DictReader(fh) if row["id"] == mol_id]
    if len(found) != 1:
        raise SystemExit(f"{mol_id}: {len(found)} rows in the corpus manifest")
    return found[0]


def load_pyridine() -> Molecule:
    sym, x, _ = C.load_geometry(C.corpus_dir(PYRIDINE) / "geometry.json")
    with np.load(PYRIDINE_TRUTH) as z:
        truth, at, source = np.asarray(z["H_raw"], float), np.asarray(z["coords_bohr"], float).reshape(-1, 3), Path(str(z["source_composite"]))
    if np.abs(at - x).max() > C.FRAME_TOL_BOHR:
        raise SystemExit(f"{PYRIDINE_TRUTH}: not at the corpus geometry")
    with np.load(source) as z:
        composite = np.asarray(z["H_raw"], float)
    return Molecule(PYRIDINE, sym, x, composite, truth)


def load_benzene() -> Molecule:
    """Benzene with the 7 October composite and its full CCSD(T)/cc-pVTZ Hessian; their difference is the residual R."""
    inputs = A.Inputs()
    _, sym, x = A.load_frame(inputs)
    cc, mp2 = A.conventional_parts(inputs, sym, x)
    return Molecule(inputs.corpus.name, sym, x, cc["dz"] + mp2["tz"] - mp2["dz"], cc["tz"])


def variants(core: Molecule, target: Molecule, mapping: dict[int, int], rotation: np.ndarray, hops: np.ndarray) -> list[dict]:
    """Every cut and both treatments of the nitrogen, each against the truth; one of them is the judged variant."""
    R = core.truth - core.composite
    nitrogen = {i for i, s in enumerate(target.sym) if s.upper() == "N"}
    found = []
    for bonds in BOND_CUTS:
        for label, left_out in (("nitrogen left out", nitrogen), ("nitrogen from the carbon it replaces", set())):
            carried = carried_residual(R, mapping, rotation, hops, bonds, left_out)
            found.append({"bonds": bonds, "nitrogen": label, "judged": bonds == JUDGED_BONDS and bool(left_out)}
                         | against_truth(target.composite + carried, target))
    return found


def controls(core: Molecule, target: Molecule, mapping: dict[int, int], rotation: np.ndarray, hops: np.ndarray) -> dict:
    """Not registered, added after the read at the reviewer's word: the judged variant with R's sign turned, and one number fitted on
    the core (the scale of its out-of-plane block) applied to the target — what a correction without atomic structure reaches."""
    nitrogen = {i for i, s in enumerate(target.sym) if s.upper() == "N"}
    minus = carried_residual(core.composite - core.truth, mapping, rotation, hops, JUDGED_BONDS, nitrogen)
    scale = fitted_scale(core)
    return {"judged_with_minus_R": against_truth(target.composite + minus, target), "scale_fitted_on_core": scale,
            "core_rms_before_and_after_scaling": [against_truth(core.composite, core)["rms"],
                                                  against_truth(oop_scaled(core.composite, core.x, scale), core)["rms"]],
            "target_with_core_scale": against_truth(oop_scaled(target.composite, target.x, scale), target)}


def read_transfer() -> dict:
    from e9_cc_readout import element_map

    core, target = load_benzene(), load_pyridine()
    found = element_map(smiles_of(core.mol_id), smiles_of(target.mol_id), core.x, target.x, [s.upper() for s in core.sym],
                        [s.upper() for s in target.sym])
    if found is None:
        raise SystemExit("the atoms of benzene and pyridine could not be mapped (atom order or graph match)")
    mapping, rotation, _, hops = found
    apart = alignment_error(core.x, target.x, mapping, rotation)
    if apart > MAP_LINE_BOHR:
        raise SystemExit(f"a mapped atom lies {apart:.2f} bohr from its partner after the alignment (line {MAP_LINE_BOHR}): not this mapping")
    record: dict = {"mapped_atoms": len(mapping), "unmapped_core_atoms": [a for a in range(len(core.sym)) if a not in mapping],
                    "largest_aligned_distance_bohr": apart}
    try:
        record["truth_cm"] = oop_modes(target.truth, target)[0].tolist()
    except WrongModeCount as stop:
        return record | {"outcome": "NO OUTCOME", "reason": f"the truth: {stop}"}
    record |= {"composite": against_truth(target.composite, target), "variants": variants(core, target, mapping, rotation, hops),
               "controls": controls(core, target, mapping, rotation, hops)}
    judged = next(v for v in record["variants"] if v["judged"])
    for name, read in (("the composite", record["composite"]), ("the judged variant", judged)):
        if "unreadable" in read:
            return record | {"outcome": "NO OUTCOME", "reason": f"{name}: {read['unreadable']}"}
    outcome = transfer_outcome(judged["rms"], record["composite"]["rms"])
    reason = {"reason": f"the composite is already at {record['composite']['rms']:.2f} cm⁻¹, nothing to gain"} if outcome == "NO OUTCOME" else {}
    return record | {"outcome": outcome} | reason


def _row(label: str, nitrogen: str, read: dict, judged: bool = False) -> str:
    if "unreadable" in read:
        return f"| {label} | {nitrogen} | unreadable: {read['unreadable']} | | | |"
    return (f"| {label} | {nitrogen} | {read['rms']:.2f} | {' '.join(f'{d:+.1f}' for d in read['minus_truth'])} | "
            f"{'yes' if read['frequency_order_is_overlap_pairing'] else 'NO'} ({read['smallest_overlap2']:.2f}) | {'yes' if judged else ''} |")


def report_transfer(r: dict) -> list[str]:
    md = ["# Test B: benzene's residual carried to pyridine, out of plane", "",
          f"Mapped atoms {r['mapped_atoms']}; benzene atoms without a partner {r['unmapped_core_atoms']}; largest distance of a mapped "
          f"atom from its partner after the alignment {r['largest_aligned_distance_bohr']:.2f} bohr.", ""]
    if "variants" in r:
        c = r["controls"]
        md += ["Out-of-plane modes of the truth (cm⁻¹): " + ", ".join(f"{w:.1f}" for w in r["truth_cm"]), "",
               "| pairs of R kept (bonds) | nitrogen | rms over the 8 (cm⁻¹) | per mode, test − truth | order = overlap pairing (smallest "
               "overlap²) | judged |", "|---|---|---|---|---|---|", _row("none (the composite)", "", r["composite"])]
        md += [_row("all" if v["bonds"] is None else str(v["bonds"]), v["nitrogen"], v, v["judged"]) for v in r["variants"]]
        md += ["", "Controls, not registered (added after the read, at the reviewer's word):", "",
               "| control | nitrogen | rms over the 8 (cm⁻¹) | per mode, test − truth | order = overlap pairing | |", "|---|---|---|---|---|---|",
               _row("the judged variant with −R", "left out", c["judged_with_minus_R"]),
               _row(f"out-of-plane block × {c['scale_fitted_on_core']:.4f} (fitted on benzene: "
                    f"{c['core_rms_before_and_after_scaling'][0]:.2f} → {c['core_rms_before_and_after_scaling'][1]:.2f})", "",
                    c["target_with_core_scale"]), ""]
    md.append(f"**Outcome (registered lines): {r['outcome']}**" + (f" — {r['reason']}" if "reason" in r else ""))
    return md


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="what", required=True)
    split = sub.add_parser("split")
    for name in ("rows_dz", "rows_tz", "planeframe"):
        split.add_argument(name, type=Path)
    split.add_argument("out_prefix")
    sub.add_parser("transfer").add_argument("out_prefix")
    a = parser.parse_args(argv)
    record = read_split(a.rows_dz, a.rows_tz, a.planeframe) if a.what == "split" else read_transfer()
    md = report_split(record) if a.what == "split" else report_transfer(record)
    write_atomic(Path(a.out_prefix + ".json"), json.dumps(record, indent=1, ensure_ascii=False))
    write_atomic(Path(a.out_prefix + ".md"), "\n".join(md) + "\n")
    print("\n".join(md))
    return 0


if __name__ == "__main__":
    sys.exit(main())
