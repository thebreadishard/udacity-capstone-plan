"""Step 0 of the ano-pVQZ recipe change: do the fitting sets move naphthalene's out-of-plane modes? (TASKS 320;
`GoalGathering/notes/Draft_2026-11-27_ANO_Step_Recipe_Change.md`, 'Step 0, point 1, registered' and its amendment)

Some rows of the MP2/ano-pVQZ Hessian along the axis nearest the plane's normal were computed once more with cc-pV5Z fitting
sets. Read 1: each such row's largest change of any element against the same row with cc-pVQZ fitting sets. Read 2: the
composite's judged out-of-plane modes with the MP2/ano-pVQZ Hessian built from the 15 rows as they are, and built with those
rows replaced — both through the same symmetry build.

What a partial replacement is: the build symmetrises the Hessian, so an element that couples a replaced orbit to one that is not
replaced carries half the change, and the corpus frame is tilted (the axis is not exactly the normal), so a few per cent of the
out-of-plane block comes from the other two rows of each atom. The move of a mode is then neither the whole effect nor a bound
on it; the record gives every mode's share on the replaced orbits beside its move.

A fit file of another level, geometry or set of rows than the one named, a damaged row and a missing output folder are refused
before anything is written: that is a wrong input, not an outcome. NO OUTCOME is written for a build that cannot be read.

    python probes/ano_fit_check_read.py <rows dir> <fit rows .npz> <out prefix> [--rows 11 38]

<rows dir> holds rows_mp2_anopvqz.npz (the run of 26 Nov); <fit rows .npz> holds exactly the rows named by --rows.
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
sys.path.insert(0, str(PLAN / "probes"))
import ano_step_read as A  # noqa: E402  (probes are scripts, not a package)
import ano_step_read_naphthalene as N  # noqa: E402
import cc_composite_full_check as CCF  # noqa: E402
import fundamentals_vs_experiment as F  # noqa: E402

MOVE_LINE_CM = 1.0              # a judged mode that moves by more than this: the recipe takes cc-pV5Z fitting sets
REGISTERED_ROWS = (11, 38)      # the rows the registration names; another set is stated with --rows
NORMAL_COSINE_FLOOR = 0.95      # the frame axis must lie this close to the plane's normal for 'the rows along it' to mean anything
ORBIT_TOL_BOHR = 1e-3           # two atoms are of one orbit when their sorted distances to all atoms agree this well
Key = tuple[str, float]


@dataclass(frozen=True)
class RowChange:
    """One replaced row against the same row with cc-pVQZ fitting sets, E_h/bohr²."""
    k: int
    largest: float
    rms: float
    diagonal: float


def normal_axis(x0: np.ndarray) -> tuple[int, float]:
    """The frame axis nearest the molecular plane's normal and the normal's cosine along it; a frame tilted past the floor is
    refused."""
    centred = x0 - x0.mean(axis=0)
    normal = np.linalg.eigh(centred.T @ centred)[1][:, 0]
    axis = int(np.argmax(np.abs(normal)))
    cosine = float(abs(normal[axis]))
    if cosine < NORMAL_COSINE_FLOOR:
        raise SystemExit(f"the plane's normal has cosine {cosine:.3f} along its nearest frame axis (floor {NORMAL_COSINE_FLOOR}): "
                         "rows along a frame axis are not out-of-plane rows in this frame")
    return axis, cosine


def replaced_rows(own: Path, fit: Path, wanted: tuple[int, ...]) -> dict[int, np.ndarray]:
    """The rows the fit file holds, by displacement. dfmp2_rows.py lists the whole plan in `ks` and saves after every row, so
    the rows held are the `row_` keys present; a file that does not hold exactly the wanted rows (one in the making, another
    run's), a row of another length than the own file's and a row with a value that is not finite are refused."""
    with np.load(own) as a, np.load(fit) as b:
        held = sorted(int(k) for k in b["ks"] if f"row_{int(k):02d}" in b.files)
        if held != sorted(wanted):
            raise SystemExit(f"{fit}: holds rows {held}, the read is of rows {sorted(wanted)} (--rows names another set)")
        missing = [k for k in held if f"row_{k:02d}" not in a.files]
        if missing:
            raise SystemExit(f"{fit}: rows {missing} are not rows of {own.name}")
        rows = {k: np.asarray(b[f"row_{k:02d}"], float) for k in held}
        shapes = {k: (rows[k].shape, a[f"row_{k:02d}"].shape) for k in held}
    wrong = {k: s for k, s in shapes.items() if s[0] != s[1]}
    if wrong:
        raise SystemExit(f"{fit}: rows of another shape than {own.name}'s: {wrong}")
    damaged = sorted(k for k, row in rows.items() if not np.isfinite(row).all())
    if damaged:
        raise SystemExit(f"{fit}: rows {damaged} hold a value that is not finite: a damaged row file")
    return rows


def row_changes(own: Path, rows: dict[int, np.ndarray]) -> list[RowChange]:
    """Each replaced row's change against the own file's row."""
    out = []
    with np.load(own) as a:
        for k, new in sorted(rows.items()):
            d = new.ravel() - np.asarray(a[f"row_{k:02d}"], float).ravel()
            out.append(RowChange(k, float(np.abs(d).max()), float(np.sqrt((d ** 2).mean())), float(d[k])))
    return out


def write_replaced(own: Path, rows: dict[int, np.ndarray], target: Path) -> None:
    """A copy of the own row file with the given rows replaced, everything else as it is."""
    with np.load(own) as a:
        content = {name: a[name] for name in a.files}
    content.update({f"row_{k:02d}": new for k, new in rows.items()})
    CCF.save_npz(target, **content)


def orbit(atom: int, symbols: list[str], x0: np.ndarray) -> list[int]:
    """The atoms symmetry-equivalent to one atom: the same element and the same sorted distances to all atoms."""
    distances = np.sort(np.linalg.norm(x0[:, None, :] - x0[None, :, :], axis=2), axis=1)
    return [j for j in range(len(symbols)) if symbols[j] == symbols[atom] and np.abs(distances[j] - distances[atom]).max() < ORBIT_TOL_BOHR]


def judged(freq: dict[Key, float]) -> list[Key]:
    """The out-of-plane modes the registration judges: those above 300 cm⁻¹ by their measured fundamental, by wavenumber."""
    return sorted((key for key in freq if key[0] in N.OUT_OF_PLANE and key[1] > N.JUDGED_ABOVE_CM), key=lambda key: key[1])


def mode_rows(before: N.Named, after: N.Named, atoms: list[int]) -> list[dict]:
    """Every judged mode in the two builds: its move, the overlap² of its two vectors, its share on the replaced orbits."""
    out = []
    for key in judged(before.freq):
        vector = before.V[:, list(before.idx[key])].reshape(-1, 3, len(before.idx[key]))
        per_atom = (vector ** 2).sum(axis=(1, 2))
        out.append({"species": key[0], "measured": key[1], "own": before.freq[key], "replaced": after.freq[key],
                    "move": after.freq[key] - before.freq[key],
                    "overlap2": F.subspace_overlap(before.V, before.idx[key], after.V, after.idx[key]),
                    "share_on_replaced": float(per_atom[atoms].sum() / per_atom.sum())})
    return out


def outcome(modes: list[dict], n_replaced: int, n_axis_rows: int, cosine: float) -> tuple[str, str]:
    """HOLDS or MOVES by the largest move of a judged mode, with what a partial replacement and the tilted frame leave unsaid."""
    if not modes:
        raise SystemExit("no judged mode: the composite's modes were not named")
    top = max(modes, key=lambda m: abs(m["move"]))
    parts = [f"the largest move of a judged mode is {top['move']:+.2f} cm⁻¹ ({top['species']} {top['measured']:.0f}; line {MOVE_LINE_CM})"]
    swapped = [f"{m['species']} {m['measured']:.0f}" for m in modes if m["overlap2"] < N.OVERLAP_LINE]
    if swapped:
        parts.append(f"not the same mode in the two builds (overlap² under {N.OVERLAP_LINE}): {', '.join(swapped)}")
    if n_replaced < n_axis_rows:
        parts.append(f"{n_replaced} of the {n_axis_rows} rows along the axis are replaced: elements coupling a replaced orbit to one that "
                     "is not carry half the change, so the read is partial for every mode — a MOVES shows that the fitting sets "
                     "matter, a HOLDS is not a verdict before the other rows are replaced")
    parts.append(f"the frame axis has cosine {cosine:.3f} along the plane's normal, so about {100 * (1 - cosine ** 2):.0f} % of the "
                 "out-of-plane block comes from rows that are not replaced")
    return ("MOVES" if abs(top["move"]) > MOVE_LINE_CM else "HOLDS"), "; ".join(parts)


def named(held: N.Held, mp2: np.ndarray, which: str) -> N.Named | str:
    """A build's named modes, or the sentence that says which build cannot be read and why."""
    try:
        return N.harmonic(held, mp2)
    except A.Unreadable as why:
        return f"the composite {which} cannot be read: {why}"


def read(run: Path, fit: Path, wanted: tuple[int, ...]) -> dict:
    """The whole read as one record."""
    held = N.load_held(N.Inputs())
    own = A.row_path(run, N.ANO)
    psi4 = {own.name: A.check_row_file(own, N.ANO_LEVEL), fit.name: A.check_row_file(fit, N.ANO_LEVEL.five_zeta())}
    CCF.check_rows_coordinates((str(fit),), held.x0, "corpus")
    axis, cosine = normal_axis(held.x0)
    with np.load(own) as a:
        axis_rows = [int(k) for k in a["ks"] if int(k) % 3 == axis]
    other = sorted(set(wanted) - set(axis_rows))
    if other:
        raise SystemExit(f"rows {other} are not rows along the axis nearest the normal ({'xyz'[axis]}: {axis_rows}); this read is of "
                         "the out-of-plane block")
    rows = replaced_rows(own, fit, wanted)
    atoms = sorted({j for k in rows for j in orbit(k // 3, held.sym, held.x0)})
    record: dict = {"run": str(run), "fit": str(fit), "replaced": sorted(rows), "axis": "xyz"[axis], "axis_rows": axis_rows,
                    "normal_cosine": cosine, "replaced_orbit_atoms": atoms, "psi4": psi4,
                    "rows": [vars(c) for c in row_changes(own, rows)], "modes": []}
    M_own, _, spread_own = CCF.rows_in_frame(str(own), None, held.sym, held.x0)
    with tempfile.TemporaryDirectory() as tmp:
        merged = Path(tmp) / own.name
        write_replaced(own, rows, merged)
        M_new, _, spread_new = CCF.rows_in_frame(str(merged), None, held.sym, held.x0)
    record["symmetry_spread"] = {"own": float(spread_own), "replaced": float(spread_new)}
    before, after = named(held, M_own, "from the rows as they are"), named(held, M_new, "with the rows replaced")
    unread = [build for build in (before, after) if isinstance(build, str)]
    if unread:
        record.update(outcome="NO OUTCOME", sentence="; ".join(unread))
        return record
    record["modes"] = mode_rows(before, after, atoms)
    record["outcome"], record["sentence"] = outcome(record["modes"], len(rows), len(axis_rows), cosine)
    return record


def report(record: dict) -> str:
    """The record as markdown."""
    lines = ["# Step 0: the fitting sets on naphthalene's out-of-plane rows", "",
             f"Rows replaced (cc-pV5Z fitting sets): {record['replaced']} of the rows along {record['axis']} {record['axis_rows']}; "
             f"the plane's normal has cosine {record['normal_cosine']:.3f} along that axis. Atoms of the replaced orbits: "
             f"{record['replaced_orbit_atoms']}. psi4: " + ", ".join(f"{name} {v}" for name, v in record["psi4"].items()) + ".", "",
             "Change of each replaced row against the same row with cc-pVQZ fitting sets, E_h/bohr²:", "",
             "| row | largest change of an element | rms | diagonal |", "|---|---|---|---|"]
    lines += [f"| {r['k']} | {r['largest']:.1e} | {r['rms']:.1e} | {r['diagonal']:+.1e} |" for r in record["rows"]]
    lines += ["", f"Symmetry spread of the build: {record['symmetry_spread']['own']:.1e} with the rows as they are, "
              f"{record['symmetry_spread']['replaced']:.1e} with the rows replaced (a.u.).", ""]
    if record["modes"]:
        lines += ["| species | measured | harmonic, cc-pVQZ fitting | with the rows replaced | move | overlap² | share on the replaced orbits |",
                  "|---|---|---|---|---|---|---|"]
        lines += [f"| {m['species']} | {m['measured']:.0f} | {m['own']:.2f} | {m['replaced']:.2f} | {m['move']:+.2f} | {m['overlap2']:.2f} | "
                  f"{m['share_on_replaced']:.2f} |" for m in record["modes"]]
        lines.append("")
    lines.append(f"**Outcome: {record['outcome']}** — {record['sentence']}.")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("run", type=Path, help="folder with rows_mp2_anopvqz.npz")
    parser.add_argument("fit", type=Path, help="row file with the rows recomputed with cc-pV5Z fitting sets")
    parser.add_argument("out_prefix", help="writes <out_prefix>.md and .json")
    parser.add_argument("--rows", type=int, nargs="+", default=list(REGISTERED_ROWS), help="the rows the fit file must hold")
    a = parser.parse_args(argv)
    if not Path(a.out_prefix).parent.is_dir():
        raise SystemExit(f"{Path(a.out_prefix).parent}: no such folder for the outputs")
    record = read(a.run, a.fit, tuple(a.rows))
    text = report(record)
    CCF.write_text(Path(f"{a.out_prefix}.md"), text)
    CCF.write_text(Path(f"{a.out_prefix}.json"), json.dumps(record, indent=1, ensure_ascii=False))
    sys.stdout.buffer.write(text.encode("utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
