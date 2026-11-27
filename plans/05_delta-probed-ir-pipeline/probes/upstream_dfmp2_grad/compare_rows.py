"""Two row files of one plan made by two programs, compared absolutely: row by row in Eh/bohr², and — with the corpus geometry —
the frequencies of the two full Hessians in cm⁻¹. A check with lines, not a printout: it fails when a line is missed.

The swap test of probes/dfmp2_swap_check.py compares a basis step, so an error one program makes in both basis sets largely
cancels there. This comparison is the one that would see it.

    python compare_rows.py <rows a.npz> <rows b.npz> --out <record.json> [--geometry <corpus geometry.json>]

Without --geometry only the rows are compared (the files may then be unfinished), and the record says so.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import e8_symmetry as SYM
from cc_composite_full_check import assemble, frequencies_cm, load_geometry
from dfmp2_swap_check import LINE_ADOPT, check_same_molecule

ROW_LINE = 1e-4    # Eh/bohr²: three times the larger symmetry spread of finite-difference rows of this kind (3.4e-5, psi4, 19 Oct);
                   # set after naphthalene's files were seen (largest 2.8e-5), not a registered line
SAME_PLAN = ("basis", "frozen", "step", "cart", "ks", "reps")


def row_differences(path_a: Path, path_b: Path) -> dict[str, float]:
    """Return max |difference| of every row the two files share; files of another plan, or one file twice, are refused."""
    if path_a.resolve() == path_b.resolve():
        raise SystemExit("the same file was given twice")
    with np.load(path_a) as a, np.load(path_b) as b:
        if "method" not in a.files or "method" not in b.files:
            raise SystemExit("a file names no method: not a row file of dfmp2_rows.py or pyscf_rows.py")
        if str(a["method"]) == str(b["method"]):
            raise SystemExit(f"both files were made by '{a['method']}': this compares two programs")
        if a["coords_bohr"].shape != b["coords_bohr"].shape or not np.array_equal(a["coords_bohr"], b["coords_bohr"]):
            raise SystemExit("the two files are at different geometries")
        for key in SAME_PLAN:
            if np.asarray(a[key]).tolist() != np.asarray(b[key]).tolist():
                raise SystemExit(f"the two files differ in {key}: {a[key]} against {b[key]}")
        shared = sorted({k for k in a.files if k.startswith("row_")} & set(b.files))
        if not shared:
            raise SystemExit("the two files share no row")
        return {k: float(np.abs(a[k] - b[k]).max()) for k in shared}


def frequency_differences(path_a: Path, path_b: Path, geometry: Path) -> np.ndarray:
    """Return ω(a) − ω(b) of the two files' full symmetrised Hessians, in cm⁻¹."""
    symbols, x_corpus, masses = load_geometry(geometry)
    with np.load(path_a) as a:
        x0 = np.asarray(a["coords_bohr"], float)
    check_same_molecule(x0, x_corpus)
    ops = SYM.point_group_ops(symbols, x0)
    _, reps = SYM.unique_displacements(ops, len(symbols))
    omega = [frequencies_cm(assemble(p, ops, reps, len(symbols))[0], masses, x0) for p in (path_a, path_b)]
    return omega[0] - omega[1]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("rows_a")
    ap.add_argument("rows_b")
    ap.add_argument("--out", required=True, help="the record, a JSON file")
    ap.add_argument("--geometry", help="the molecule's corpus geometry.json; gives the frequency comparison of the full Hessians")
    a = ap.parse_args(argv)
    path_a, path_b, out = Path(a.rows_a), Path(a.rows_b), Path(a.out)
    rows = row_differences(path_a, path_b)
    record = {"rows_a": str(path_a), "rows_b": str(path_b), "row_line": ROW_LINE, "max_abs_row_difference": rows,
              "largest_row_difference": max(rows.values()), "frequencies": "not compared: no --geometry"}
    ok = record["largest_row_difference"] <= ROW_LINE
    print(f"{len(rows)} shared rows: max |difference| {min(rows.values()):.2e} to {max(rows.values()):.2e} Eh/bohr² (line {ROW_LINE:.0e})")
    if a.geometry:
        shift = frequency_differences(path_a, path_b, Path(a.geometry))
        record["frequencies"] = {"line_cm": LINE_ADOPT, "max_abs_cm": float(np.abs(shift).max()),
                                 "rms_cm": float(np.sqrt(np.mean(shift ** 2))), "modes": len(shift)}
        ok = ok and record["frequencies"]["max_abs_cm"] <= LINE_ADOPT
        print(f"full Hessians: max |Δω| {record['frequencies']['max_abs_cm']:.3f} cm⁻¹, rms {record['frequencies']['rms_cm']:.3f} "
              f"over {len(shift)} modes (line {LINE_ADOPT})")
    else:
        print("frequencies not compared: no --geometry")
    record["verdict"] = "PASS" if ok else "FAIL"
    tmp = out.with_name(out.name + ".tmp")
    tmp.write_text(json.dumps(record, indent=1), encoding="utf-8")
    os.replace(tmp, out)
    print(f"=== COMPARE ROWS {record['verdict']}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
