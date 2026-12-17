"""Acceptance read of one anchor's ano-pVQZ composite (TASKS 320; `GoalGathering/notes/Draft_2026-11-27_ANO_Step_Recipe_Change.md`).

The anchor's carried composite is H = CCSD(T)/cc-pVDZ + (MP2/cc-pVTZ − MP2/cc-pVDZ), from the MP2 row files it names: conventional
MP2 for the anchors of 7 Oct, DF-MP2 for the later ones. The run gives DF-MP2 rows on the same plan at cc-pVDZ, cc-pVTZ and
ano-pVQZ. Three composites are built on the carried one's CCSD(T) Hessian:
  reference — rebuilt from the files the carried composite names; it must repeat the carried frequencies, or nothing is read;
  control   — the cc-pVTZ step from the run's rows; it must repeat the reference within the control line per family. Against
              conventional rows that is the DF swap, against DF-MP2 rows the repeatability of the run; the page says which;
  ano       — the ano-pVQZ step from the run's rows; judged: symmetry spread of the cc-pVDZ and ano-pVQZ rows, no imaginary mode.
Modes are paired between composites by the overlap of their vectors, and sorted into families by wavenumber (X–H stretch) and by
the share of the vector along the plane's normal. Reported, not judged: every mode's move from the reference composite.

What this read does not take, and refuses: a molecule that is not planar (indene: its CH2 hydrogens), a composite built in a
plane frame (anthracene), a CCSD(T) Hessian that is not VALID (benzonitrile). Measured fundamentals are not held here, so the
line on them is not judged (naphthalene has its own read). The symmetry spread sees only what the molecule's point group makes
redundant: with the plane as the only operation it is a weak check, and the page says so; with no operation it cannot be judged.
The 7 Oct composites name their files by absolute Windows paths, so the read runs on the laptop's Windows side.

    python probes/ano_anchor_read.py <mol_id> <run dir> <out prefix>

<run dir> holds rows_mp2_ccpvdz.npz, rows_mp2_ccpvtz.npz and rows_mp2_anopvqz.npz, each complete.
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from scipy.optimize import linear_sum_assignment

PLAN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLAN / "probes"))
import ano_step_read as A  # noqa: E402  (probes are scripts, not a package)
import cc_composite_full_check as CCF  # noqa: E402
import fundamentals_vs_experiment as F  # noqa: E402

ANCHORS_STATUS = PLAN / "modules" / "05_support_predictor" / "out" / "ANCHORS_STATUS.json"
PIN_LINE_CM = 0.01              # the rebuilt reference composite repeats the carried frequencies this well
CONTROL_LINE = A.CONTROL_LINE   # the control against the reference composite, rms per family (the DF swap of 20 Oct)
SPREAD_LINE = 1e-4              # symmetry spread of the cc-pVDZ and ano-pVQZ rows, a.u.
OVERLAP_LINE = 0.5              # a pair of modes whose vectors overlap² less is named: not the same mode
PLANAR_TOL_BOHR2 = 1e-4         # Σ (distance to the plane)²: the planar anchors hold about 1e-8, indene 5.5
# every carried composite has its highest non-stretch at or under 1690 cm⁻¹ and its lowest C–H or N–H stretch at or over 3000;
# S–H lies near 2670 and P–H near 2400, so the line sits under those
XH_STRETCH_ABOVE_CM = 2300.0
OUT_OF_PLANE, XH_STRETCH, IN_PLANE = "out of plane", "X–H stretch", "other in plane"
FAMILIES = (OUT_OF_PLANE, XH_STRETCH, IN_PLANE)
LABELS = {"dz": "mp2_ccpvdz", "tz": "mp2_ccpvtz", "ano": "mp2_anopvqz"}
BASIS = {"dz": "cc-pvdz", "tz": "cc-pvtz"}
COMPOSITE_KEYS = ("status", "source_anchor", "mp2_dz", "mp2_tz", "planeframe")


@dataclass(frozen=True)
class Held:
    """The anchor and the parts of its carried composite."""
    sym: list[str]
    x0: np.ndarray
    masses: np.ndarray
    cc_dz: np.ndarray
    reference: dict[str, np.ndarray]
    reference_kind: str
    carried_freq: np.ndarray
    frozen: int
    composite: str


def carried_entry(mol_id: str, status: Path = ANCHORS_STATUS) -> dict:
    """The one carried composite of this molecule in the anchor registry; none or several is refused."""
    entries = [e for e in json.loads(status.read_text(encoding="utf-8"))["anchors"]
               if e["mol_id"] == mol_id and e["kind"] == "composite" and e["status"] == "carried"]
    if len(entries) != 1:
        raise SystemExit(f"{mol_id}: {len(entries)} carried composites in {status.name}, expected one")
    return entries[0]


def stored_path(text: str) -> Path:
    """A path as a composite file names it: absolute, or relative to the plan folder."""
    path = Path(text)
    return path if path.is_absolute() else PLAN / path


def _told(z: np.lib.npyio.NpzFile, path: Path, keys: tuple[str, ...]) -> dict[str, str]:
    missing = [key for key in keys if key not in z.files]
    if missing:
        raise SystemExit(f"{path}: no {', '.join(missing)} in the file — not what this read takes")
    return {key: str(z[key]) for key in keys}


def composite_parts(path: Path) -> tuple[np.ndarray, np.ndarray, dict[str, str]]:
    """Coordinates, carried frequencies and the files a carried composite names; one that is not VALID or was built in a plane
    frame is refused."""
    with np.load(path) as z:
        named = _told(z, path, COMPOSITE_KEYS)
        x0, freq = np.asarray(z["coords_bohr"], float).reshape(-1, 3), np.asarray(z["freq_cm"], float)
    if named["status"] != "VALID":
        raise SystemExit(f"{path}: status {named['status']}; this read takes a VALID composite")
    if named["planeframe"]:
        raise SystemExit(f"{path}: built in the plane frame {named['planeframe']}; this read takes a composite in the corpus frame")
    return x0, freq, named


def cc_hessian(path: Path, x0: np.ndarray) -> tuple[np.ndarray, int]:
    """The CCSD(T)/cc-pVDZ Hessian and its frozen count; refused when not VALID, not cc-pVDZ or at other coordinates."""
    with np.load(path) as z:
        told = _told(z, path, ("status", "basis", "frozen"))
        H, at = np.asarray(z["H_raw"], float), np.asarray(z["coords_bohr"], float).reshape(-1, 3)
    if (told["status"], told["basis"].lower()) != ("VALID", "cc-pvdz"):
        raise SystemExit(f"{path}: status {told['status']} at {told['basis']}; this read takes a VALID cc-pvdz Hessian")
    if at.shape != x0.shape or np.abs(at - x0).max() > CCF.FRAME_TOL_BOHR:
        raise SystemExit(f"{path}: not at the composite's coordinates")
    return H, int(told["frozen"])


def reference_rows(named: dict[str, str], frozen: int) -> str:
    """Check the two MP2 row files the composite names (basis, frozen count) and say what kind of rows they are."""
    kinds = set()
    for basis, expected in BASIS.items():
        path = stored_path(named[f"mp2_{basis}"])
        with np.load(path) as z:
            told = _told(z, path, ("basis", "frozen"))
            kinds.add(str(z["method"]) if "method" in z.files else "conventional MP2")
        if (told["basis"].lower(), int(told["frozen"])) != (expected, frozen):
            raise SystemExit(f"{path}: {told['basis']} with {told['frozen']} frozen orbitals; expected {expected} with the "
                             f"CCSD(T) Hessian's {frozen}")
    return " and ".join(sorted(kinds))


def load_held(mol_id: str, entry: dict) -> Held:
    """The carried composite's own parts, each checked against the others; a corpus geometry elsewhere is refused."""
    x0, carried_freq, named = composite_parts(stored_path(entry["path"]))
    sym, at, masses = CCF.load_geometry(CCF.corpus_dir(mol_id) / "geometry.json")
    if at.shape != x0.shape or np.abs(at - x0).max() > CCF.FRAME_TOL_BOHR:
        raise SystemExit(f"{mol_id}: the corpus geometry is not at the composite's coordinates")
    cc, frozen = cc_hessian(stored_path(named["source_anchor"]), x0)
    kind = reference_rows(named, frozen)
    reference = {basis: CCF.rows_in_frame(str(stored_path(named[f"mp2_{basis}"])), None, sym, x0)[0] for basis in BASIS}
    return Held(sym, x0, masses, cc, reference, kind, carried_freq, frozen, entry["path"])


def levels(frozen: int) -> dict[str, A.RowLevel]:
    """What each of the run's row files must hold."""
    return {"dz": A.RowLevel("cc-pvdz", "mp2", "cc-pvdz-jkfit", "cc-pvdz-ri", frozen=frozen),
            "tz": A.RowLevel("cc-pvtz", "mp2", "cc-pvtz-jkfit", "cc-pvtz-ri", frozen=frozen),
            "ano": A.RowLevel("ano-pvqz", "mp2", "cc-pvqz-jkfit", "cc-pvqz-ri", frozen=frozen)}


def complete(path: Path) -> None:
    """Refuse a row file that is missing, does not hold exactly the rows of its plan (an unfinished run) or holds a value that
    is not finite."""
    if not path.is_file():
        raise SystemExit(f"{path}: no such row file")
    with np.load(path) as z:
        rows = {key: np.asarray(z[key], float) for key in z.files if key.startswith("row_")}
        planned = {f"row_{int(k):02d}" for k in z["ks"]}
    if set(rows) != planned:
        raise SystemExit(f"{path}: holds {len(set(rows) & planned)} of the plan's {len(planned)} rows"
                         f"{' and rows of another plan' if set(rows) - planned else ''} — the run has not finished")
    if not all(np.isfinite(row).all() for row in rows.values()):
        raise SystemExit(f"{path}: a row holds a value that is not finite")


def run_hessians(run: Path, held: Held) -> tuple[dict[str, np.ndarray], dict[str, float], dict[str, str]]:
    """basis → Hessian from the run's DF-MP2 rows, basis → symmetry spread, basis → psi4 version."""
    M, spread, psi4 = {}, {}, {}
    for basis, level in levels(held.frozen).items():
        path = run / f"rows_{LABELS[basis]}.npz"
        complete(path)
        psi4[basis] = A.check_row_file(path, level)
        M[basis], _, spread[basis] = CCF.rows_in_frame(str(path), None, held.sym, held.x0)
    return M, spread, psi4


def modes(H: np.ndarray, held: Held) -> tuple[np.ndarray, np.ndarray]:
    """Harmonic wavenumbers (an imaginary one negative) and mass-weighted mode vectors of a composite Hessian; a value that is
    not finite is refused."""
    if not np.isfinite(H).all():
        raise SystemExit("a composite Hessian holds a value that is not finite: a damaged row file")
    _, freq, V, _ = F.normal_modes(CCF.project_tr(H, held.masses, held.x0)[0], held.masses)
    return np.asarray(freq, float), np.asarray(V, float)


def pair(Va: np.ndarray, Vb: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """For each mode of a, the mode of b it is (the assignment with the largest total overlap²) and that overlap²."""
    if Va.shape != Vb.shape:
        raise SystemExit("the two composites do not have the same number of modes")
    overlap2 = (Va.T @ Vb) ** 2
    rows, cols = linear_sum_assignment(-overlap2)
    return cols, overlap2[rows, cols]


def plane_normal(x0: np.ndarray) -> np.ndarray:
    """The normal of the molecular plane; a molecule that is not planar is refused."""
    centred = x0 - x0.mean(axis=0)
    values, vectors = np.linalg.eigh(centred.T @ centred)
    if values[0] > PLANAR_TOL_BOHR2:
        raise SystemExit(f"the molecule is not planar (Σ distance² to its best plane {values[0]:.2g} bohr², line "
                         f"{PLANAR_TOL_BOHR2}): this read's families need a plane")
    return vectors[:, 0]


def families(freq: np.ndarray, V: np.ndarray, x0: np.ndarray) -> list[str]:
    """Each mode's family: an X–H stretch by its wavenumber, else out of plane when most of its vector lies along the normal."""
    normal = plane_normal(x0)
    out = []
    for nu, vector in zip(freq, V.T, strict=True):
        per_atom = vector.reshape(-1, 3)
        share = float(((per_atom @ normal) ** 2).sum() / (per_atom ** 2).sum())
        out.append(XH_STRETCH if nu > XH_STRETCH_ABOVE_CM else OUT_OF_PLANE if share > 0.5 else IN_PLANE)
    return out


def by_family(moves: np.ndarray, kinds: list[str]) -> dict[str, dict[str, float]]:
    """Per family: number of modes, rms and largest move."""
    out = {}
    for family in FAMILIES:
        own = np.array([m for m, kind in zip(moves, kinds, strict=True) if kind == family])
        if len(own):
            out[family] = {"n": len(own), "rms": float(np.sqrt((own ** 2).mean())), "largest": float(own[np.argmax(np.abs(own))])}
    return out


@dataclass(frozen=True)
class Judged:
    """What the outcome is decided on."""
    control: dict[str, dict[str, float]]
    control_weak_pairs: int
    spread: dict[str, float]
    n_operations: int
    ano_lowest: float
    ano_weak_pairs: int


def _weak(n: int, which: str) -> str:
    return (f"{n} modes are not the same mode in the reference and the {which} composite (overlap² under {OVERLAP_LINE}): "
            "their moves compare different vibrations")


def _failures(j: Judged) -> list[str]:
    failed = []
    if j.n_operations < 2:
        failed.append("the molecule has no symmetry operation, so the symmetry spread of its rows cannot be judged")
    failed += [f"the symmetry spread of the {name} rows is {j.spread[key]:.1e} (line {SPREAD_LINE:.0e})"
               for key, name in (("dz", "cc-pVDZ"), ("ano", "ano-pVQZ")) if not j.spread[key] <= SPREAD_LINE]
    if not j.ano_lowest > 0.0:
        failed.append(f"the composite has an imaginary mode ({j.ano_lowest:.1f} cm⁻¹)")
    return failed


def outcome(j: Judged) -> tuple[str, str]:
    """NO OUTCOME when the control does not repeat the reference composite; else ACCEPTED or REFUSED by the registered lines."""
    missed = {family: v["rms"] for family, v in j.control.items() if not v["rms"] <= CONTROL_LINE}
    if missed:
        parts = [f"the control does not repeat the reference composite within {CONTROL_LINE} cm⁻¹ rms: "
                 + ", ".join(f"{f} {v:.2f}" for f, v in missed.items())]
        if j.control_weak_pairs:
            parts.append(_weak(j.control_weak_pairs, "control"))
        return "NO OUTCOME", "; ".join([*parts, "the ano-pVQZ composite is not judged"])
    notes = ["no measured fundamentals are held by this read: the line on them is not judged"]
    if j.n_operations == 2:
        notes.append("the molecule has one symmetry operation, so the spread line sees only the elements that operation forces "
                     "to zero: a weak check")
    if j.ano_weak_pairs:
        notes.append(_weak(j.ano_weak_pairs, "ano-pVQZ"))
    failed = _failures(j)
    if failed:
        return "REFUSED", "; ".join(failed + notes) + "; the anchor keeps its current composite"
    return "ACCEPTED", "; ".join([f"control within {CONTROL_LINE} cm⁻¹ rms in every family, symmetry spread {j.spread['dz']:.1e} "
                                  f"(cc-pVDZ) and {j.spread['ano']:.1e} (ano-pVQZ), no imaginary mode (lowest {j.ano_lowest:.1f} "
                                  "cm⁻¹)", *notes])


def read(mol_id: str, run: Path, status: Path = ANCHORS_STATUS) -> dict:
    """The whole read as one record."""
    entry = carried_entry(mol_id, status)
    held = load_held(mol_id, entry)
    M, spread, psi4 = run_hessians(run, held)
    f_ref, V_ref = modes(held.cc_dz + held.reference["tz"] - held.reference["dz"], held)
    pin = float(np.abs(f_ref - held.carried_freq).max()) if f_ref.shape == held.carried_freq.shape else float("inf")
    if not pin <= PIN_LINE_CM:
        raise SystemExit(f"{held.composite}: the reference composite rebuilt here differs from the carried frequencies by "
                         f"{pin:.3f} cm⁻¹ (line {PIN_LINE_CM}); this read does not build what is carried")
    kinds = families(f_ref, V_ref, held.x0)
    f_ctrl, V_ctrl = modes(held.cc_dz + M["tz"] - M["dz"], held)
    f_ano, V_ano = modes(held.cc_dz + M["ano"] - M["dz"], held)
    to_ctrl, overlap2_ctrl = pair(V_ref, V_ctrl)
    to_ano, overlap2 = pair(V_ref, V_ano)
    judged = Judged(by_family(f_ctrl[to_ctrl] - f_ref, kinds), int((overlap2_ctrl < OVERLAP_LINE).sum()), spread,
                    len(CCF.SYM.point_group_ops(held.sym, held.x0)), float(f_ano.min()), int((overlap2 < OVERLAP_LINE).sum()))
    word, sentence = outcome(judged)
    table = [{"family": kind, "reference": float(a), "control": float(b), "ano": float(c), "move": float(c - a),
              "overlap2_control": float(oc), "overlap2": float(o)}
             for kind, a, b, c, oc, o in zip(kinds, f_ref, f_ctrl[to_ctrl], f_ano[to_ano], overlap2_ctrl, overlap2, strict=True)]
    return {"mol_id": mol_id, "name": entry["name"], "composite": held.composite, "reference_rows": held.reference_kind,
            "run": str(run), "psi4": psi4, "frozen": held.frozen, "pin_cm": pin, "symmetry_operations": judged.n_operations,
            "symmetry_spread": spread, "control_by_family": judged.control,
            "moves_by_family": by_family(f_ano[to_ano] - f_ref, kinds), "modes": table, "outcome": word, "sentence": sentence}


def report(record: dict) -> str:
    """The record as a page."""
    swap = ("the control measures the DF swap" if "conventional" in record["reference_rows"]
            else "the control measures the repeatability of the run")
    lines = [f"# Acceptance read: {record['name']} ({record['mol_id']}), ano-pVQZ composite", "",
             f"Carried composite: `{record['composite']}` (rebuilt here as the reference within {record['pin_cm']:.4f} cm⁻¹); its "
             f"own MP2 rows are {record['reference_rows']}, so {swap}. Rows: `{record['run']}`, {record['frozen']} frozen orbitals, "
             "psi4 " + ", ".join(f"{k} {v}" for k, v in record["psi4"].items()) + f". {record['symmetry_operations']} symmetry "
             "operations; symmetry spread of the rows (a.u.): "
             + ", ".join(f"{k} {v:.1e}" for k, v in record["symmetry_spread"].items()) + ".", "",
             "| family | modes | control − reference, rms | ano-pVQZ − reference, rms | largest move |", "|---|---|---|---|---|"]
    for family, moved in record["moves_by_family"].items():
        lines.append(f"| {family} | {moved['n']} | {record['control_by_family'][family]['rms']:.2f} | {moved['rms']:.2f} | "
                     f"{moved['largest']:+.2f} |")
    lines += ["", "| family | reference | control | ano-pVQZ | move | overlap² (control) | overlap² (ano-pVQZ) |",
              "|---|---|---|---|---|---|---|"]
    lines += [f"| {m['family']} | {m['reference']:.2f} | {m['control']:.2f} | {m['ano']:.2f} | {m['move']:+.2f} | "
              f"{m['overlap2_control']:.2f} | {m['overlap2']:.2f} |" for m in record["modes"]]
    lines += ["", f"**Outcome: {record['outcome']}** — {record['sentence']}."]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("mol_id", help="the anchor's corpus id, as in ANCHORS_STATUS.json")
    parser.add_argument("run", type=Path, help="folder with the three DF-MP2 row files")
    parser.add_argument("out_prefix", help="writes <out_prefix>.md and .json")
    a = parser.parse_args(argv)
    if not Path(a.out_prefix).parent.is_dir():
        raise SystemExit(f"{Path(a.out_prefix).parent}: no such folder for the outputs")
    record = read(a.mol_id, a.run)
    text = report(record)
    CCF.write_text(Path(f"{a.out_prefix}.md"), text)
    CCF.write_text(Path(f"{a.out_prefix}.json"), json.dumps(record, indent=1, ensure_ascii=False))
    sys.stdout.buffer.write(text.encode("utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
