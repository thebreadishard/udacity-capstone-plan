"""Idea 1's first number (TASKS 328; GoalGathering/notes/PreRegistration_2026-11-26_CC_Idea1_ANO_Double_Zeta.md): benzene's
out-of-plane modes with [CCSD(T) − MP2] taken in ano-pVDZ instead of cc-pVDZ, against the published CCSD(T)/ano-pV5Z harmonics.

Recipe 5 of the benzene test (CCSD(T)/cc-pVDZ + DF-MP2/ano-pVQZ − DF-MP2/cc-pVDZ) is read as that test read it; then the same
Hessian with its out-of-plane block replaced by MP2/ano-pVQZ + CCSD(T)/ano-pVDZ − MP2/ano-pVDZ, from the rows of
`probes/cc_idea1_oop.sh`.

    python probes/cc_idea1_read.py <lane out dir> <benzene planeframe.json> <out prefix>
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np

PLAN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLAN / "probes"))
import ano_step_read as A  # noqa: E402
import cc_composite_full_check as C  # noqa: E402
import e8_hessian_checks as HC  # noqa: E402
from cc_ideas_read import ASYMMETRY_LINE, SPREAD_LINE  # noqa: E402
from qc_common import write_atomic  # noqa: E402

ANO_ROWS = PLAN / "probes" / "results_m1" / "ano_step_benzene_2026-11-25" / "rows"
BASIS_FILE = "ano-pvdz.nwchem.txt"
BASIS_SHA256 = "f69b04fcbe760bdaf0926d4d6c77b508b0329ff18f9d46edc36edf88881797bc"   # the download of 26 Nov (basis/SOURCE.md)
SHA_RECORD = "basis.sha256"           # written by the lane: the hash of the file its two pieces ran with
E8_HEADER = "E8 FD Hessian:"          # opens the line every start of the CCSD(T) runner writes to its log
OOP = "out of plane"
PASS_LINE_CM = 2.0                    # PASS: the out-of-plane rms at or under this
GAIN_LINE_CM = 1.0                    # GAIN: at least this much under recipe 5's
RECIPE5_PIN_CM, PIN_TOL_CM = 7.12, 0.01
DF_MARGIN_CM = 0.4                    # the 20 Oct swap test: what mixing density-fitted and conventional MP2 rows may add
CC_DIR, MP2_ROWS, CC_ROWS = "cc_anopvdz", "mp2_rows_anopvdz.npz", "cc_rows_anopvdz.npz"


class NoOutcome(Exception):
    """A reason the registration names for which the test has no outcome."""


@dataclass(frozen=True)
class Level:
    """What the new rows must share with the held CCSD(T)/cc-pVDZ Hessian."""
    step: float
    frozen: int


@dataclass(frozen=True)
class Block:
    """An out-of-plane block in the plane frame with its two checks (a.u.)."""
    block_r: np.ndarray
    spread: float
    asymmetry: float


def require_basis(lane_out: Path) -> None:
    """Refuses a lane folder that was not made with the registered basis file."""
    record = lane_out / SHA_RECORD
    if not record.is_file():
        raise SystemExit(f"{lane_out}: no {SHA_RECORD} — not a folder of cc_idea1_oop.sh")
    said = record.read_text(encoding="utf-8").split()[0]
    if said != BASIS_SHA256:
        raise SystemExit(f"{lane_out}: made with a basis file of sha256 {said[:16]}…, the registered one is {BASIS_SHA256[:16]}…")


def mp2_block(rows: Path, pf: C.PlaneFrame, level: Level) -> Block:
    """The out-of-plane block of the lane's MP2 rows; refuses rows of another step, frozen core, basis file or geometry, and
    Cartesian d functions."""
    if not rows.is_file():
        raise SystemExit(f"{rows}: missing — the lane's MP2 piece did not finish")
    with np.load(rows) as z:
        said = (float(z["step"]), int(z["frozen"]), bool(z["cart"]))
        if said != (level.step, level.frozen, False):
            raise SystemExit(f"{rows}: step, frozen core and Cartesian functions {said}, not {(level.step, level.frozen, False)}")
        if not str(z["basis"]).endswith(BASIS_FILE):
            raise SystemExit(f"{rows}: basis '{z['basis']}', not the file {BASIS_FILE}")
    return Block(*C.oop_block(rows, pf))


def write_cc_rows(run_dir: Path, ks: list[int], pf: C.PlaneFrame, level: Level, out: Path) -> Path:
    """The CCSD(T) rows (g₊ − g₋)/2δ of the lane's e8 run as a row file at `out`. Refuses a run at another geometry, or with a
    start in another basis file, step or frozen core in its log; no outcome when its (T) kernels have no passed two-route check."""
    needed = [run_dir / "reference.npz", run_dir / "e8_fd.log", *(run_dir / f"grad_{k:02d}_{sign}.npy" for k in ks for sign in ("p", "m"))]
    absent = [p.name for p in needed if not p.is_file()]
    if absent:
        raise SystemExit(f"{run_dir}: {', '.join(absent)} missing — the lane's CCSD(T) piece did not finish")
    with np.load(run_dir / "reference.npz") as z:
        if np.abs(np.asarray(z["coords_bohr"], float) - pf.coords).max() > C.FRAME_TOL_BOHR:
            raise SystemExit(f"{run_dir}: the run's geometry is not the plane-frame geometry")
    starts = [line for line in (run_dir / "e8_fd.log").read_text(encoding="utf-8").splitlines() if E8_HEADER in line]
    wanted = (BASIS_FILE + ",", f"frozen {level.frozen} ", f"step {level.step} bohr")
    odd = [line for line in starts if not all(text in line for text in wanted)]
    if not starts or odd:
        raise SystemExit(f"{run_dir}: {len(odd)} of the log's {len(starts)} starts are not in {BASIS_FILE} with frozen {level.frozen} and step "
                         f"{level.step} bohr" + (f": {odd[0][:200]}" if odd else ""))
    if not HC.kernels_cleared(run_dir):
        raise NoOutcome("the (T) kernels' two-route check has not passed")
    rows = {}
    for k in ks:
        g_p, g_m = (np.load(run_dir / f"grad_{k:02d}_{sign}.npy").ravel() for sign in ("p", "m"))
        rows[f"row_{k:02d}"] = (g_p - g_m) / (2 * level.step)
    return C.save_npz(out, ks=np.array(ks), step=level.step, basis=BASIS_FILE, frozen=level.frozen, coords_bohr=pf.coords, **rows)


def check_problem(blocks: dict[str, Block]) -> str | None:
    """Why the read has no outcome, or None."""
    for name, block in blocks.items():
        for value, line, what in ((block.spread, SPREAD_LINE, "symmetry spread"), (block.asymmetry, ASYMMETRY_LINE, "one element from two rows")):
            if not value <= line:
                return f"{name}: {what}, {value:.1e} a.u., is over {line:.0e}"
    return None


def with_ano_difference(H5: np.ndarray, V: np.ndarray, M_qz: np.ndarray, cc_r: np.ndarray, mp2_r: np.ndarray) -> np.ndarray:
    """Recipe 5's Hessian (corpus frame) with its out-of-plane block replaced by MP2/ano-pVQZ (corpus frame) + [CCSD(T) − MP2] of
    the two plane-frame blocks."""
    T = C.plane_rotation(V, len(H5) // 3)
    return C.oop_block_replaced(H5, V, T.T @ M_qz @ T + cc_r - mp2_r)


def outcome(rms: float, recipe5_rms: float) -> str:
    """The registered lines."""
    if rms <= PASS_LINE_CM:
        return "PASS"
    if rms <= recipe5_rms - GAIN_LINE_CM:
        return "GAIN"
    return "NO GAIN"


def near_a_line(rms: float, recipe5_rms: float) -> bool:
    """Whether the rms lies within the density-fitting margin of one of the two lines."""
    return min(abs(rms - PASS_LINE_CM), abs(rms - (recipe5_rms - GAIN_LINE_CM))) <= DF_MARGIN_CM


def recipe5(frame: A.Frame, sym: list[str], x0: np.ndarray, inputs: A.Inputs) -> tuple[np.ndarray, np.ndarray, A.Reading]:
    """(recipe 5's Hessian, the MP2/ano-pVQZ Hessian, recipe 5's reading); no outcome when the reading is not the benzene test's."""
    cc, _ = A.conventional_parts(inputs, sym, x0)
    M, _, _ = A.hessians(ANO_ROWS, ["mp2_anopvqz", A.STEP_FROM], sym, x0)
    H5 = cc["dz"] + M["mp2_anopvqz"] - M[A.STEP_FROM]
    try:
        read5 = A.reading(frame, H5)
    except A.Unreadable as stop:
        raise NoOutcome(f"recipe 5: {stop}") from stop
    rms5 = A.group_rms(read5.corrected)[OOP]
    if abs(rms5 - RECIPE5_PIN_CM) > PIN_TOL_CM:
        raise NoOutcome(f"recipe 5 reads {rms5:.2f} out of plane here, {RECIPE5_PIN_CM} on 26 November: the read itself is off")
    return H5, M["mp2_anopvqz"], read5


def _judged(record: dict, lane_out: Path, pf: C.PlaneFrame, level: Level) -> dict:
    """The record filled as far as the read gets; raises NoOutcome with the registered reason."""
    inputs = A.Inputs()
    frame, sym, x0 = A.load_frame(inputs)
    pf.check(x0)
    modes = A.GROUPS[OOP]
    H5, M_qz, read5 = recipe5(frame, sym, x0, inputs)
    record["recipe5"] = {"rms": A.group_rms(read5.corrected), "minus_ref": {m: read5.corrected[m] - A.REF[m][1] for m in modes}}
    mp2 = mp2_block(lane_out / MP2_ROWS, pf, level)
    with np.load(lane_out / MP2_ROWS) as z:
        ks = [int(k) for k in z["ks"]]
    cc = Block(*C.oop_block(write_cc_rows(lane_out / CC_DIR, ks, pf, level, lane_out / CC_ROWS), pf))
    blocks = {"CCSD(T)/ano-pVDZ": cc, "MP2/ano-pVDZ": mp2}
    record["checks"] = {n: {"symmetry_spread": b.spread, "row_asymmetry": b.asymmetry} for n, b in blocks.items()}
    problem = check_problem(blocks)
    if problem is not None:
        raise NoOutcome(problem)
    try:
        read1 = A.reading(frame, with_ano_difference(H5, pf.V, M_qz, cc.block_r, mp2.block_r))
    except A.Unreadable as stop:
        raise NoOutcome(f"the ano-pVDZ Hessian: {stop}") from stop
    rms1, rms5 = A.group_rms(read1.corrected), record["recipe5"]["rms"][OOP]
    record["ano_dz"] = {"rms": rms1, "minus_ref": {m: read1.corrected[m] - A.REF[m][1] for m in modes}, "step_bohr": read1.step_bohr}
    return record | {"outcome": outcome(rms1[OOP], rms5), "near_a_line": near_a_line(rms1[OOP], rms5)}


def read(lane_out: Path, planeframe: Path) -> dict:
    """The test's record: recipe 5, the ano-pVDZ variant and the outcome by the registered lines, or NO OUTCOME with its reason.
    Writes the CCSD(T) rows it cuts from the run's gradients to <lane out>/cc_rows_anopvdz.npz."""
    require_basis(lane_out)
    with np.load(A.Inputs().cc_dz, allow_pickle=True) as held:
        level = Level(float(held["step"]), int(held["frozen"]))
    record: dict = {}
    try:
        return _judged(record, lane_out, C.load_planeframe(planeframe), level)
    except NoOutcome as stop:
        return record | {"outcome": "NO OUTCOME", "reason": str(stop)}


def report(r: dict) -> list[str]:
    md = ["# Idea 1: [CCSD(T) − MP2] in ano-pVDZ on benzene's out-of-plane block", ""]
    if "checks" in r:
        md += ["Checks (a.u.): " + "; ".join(f"{n} symmetry spread {c['symmetry_spread']:.1e}, one element from two rows {c['row_asymmetry']:.1e}"
                                             for n, c in r["checks"].items()), ""]
    if "recipe5" in r:
        five = r["recipe5"]
        md += ["Corrected ω minus CCSD(T)/ano-pV5Z, cm⁻¹:", "", "| | " + " | ".join(five["minus_ref"]) + " | rms out of plane |",
               "|---|" + "---|" * (len(five["minus_ref"]) + 1),
               "| recipe 5 (difference in cc-pVDZ) | " + " | ".join(f"{v:+.1f}" for v in five["minus_ref"].values()) + f" | {five['rms'][OOP]:.2f} |"]
    if "ano_dz" in r:
        one = r["ano_dz"]
        md.append("| difference in ano-pVDZ | " + " | ".join(f"{v:+.1f}" for v in one["minus_ref"].values()) + f" | {one['rms'][OOP]:.2f} |")
    md += ["", f"**Outcome (registered lines): {r['outcome']}**" + (f" — {r['reason']}" if "reason" in r else "")]
    if r.get("near_a_line"):
        md.append(f"The rms lies within {DF_MARGIN_CM} cm⁻¹ of a line: the margin of mixing density-fitted and conventional MP2 rows.")
    return md


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("lane_out", type=Path)
    parser.add_argument("planeframe", type=Path)
    parser.add_argument("out_prefix")
    a = parser.parse_args(argv)
    record = read(a.lane_out, a.planeframe)
    md = report(record)
    write_atomic(Path(a.out_prefix + ".json"), json.dumps(record, indent=1, ensure_ascii=False))
    write_atomic(Path(a.out_prefix + ".md"), "\n".join(md) + "\n")
    print("\n".join(md))
    return 0


if __name__ == "__main__":
    sys.exit(main())
