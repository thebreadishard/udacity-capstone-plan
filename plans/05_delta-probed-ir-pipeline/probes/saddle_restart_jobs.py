"""Restart jobs for the molecules of a finished batch whose optimised geometry is a saddle point (23 Dec 2026, TASKS 342).

Five of the 67 list molecules of `list_new_dft_2026-12-19` ended with one imaginary mode at B3LYP: phosphine side groups, whose
optimisation stayed on the saddle of the PH2 torsion. For each named molecule this takes the optimised geometry and the analytic
B3LYP Hessian of its folder, finds the imaginary mode with `corpus/saddle_restarts.imaginary_mode` (the corpus's own route, 24 Sep
2026) and writes the batch runner's job again with the geometry displaced along that mode — the largest Cartesian component of the
displacement is `--amplitude` Angstrom — so that the optimiser leaves the saddle. The new batch has the layout `probes/labels_batch_ccx53.sh` takes:
molecules/<id>/job.json and ids.txt. The finished batch is read only; a molecule without an imaginary mode is refused, as is an
output folder that exists.

    python probes/saddle_restart_jobs.py --batch probes/results_m1/list_new_dft_2026-12-19/laptop \
        --out probes/results_m1/list_new_dft_restart_2026-12-23/laptop \
        --server-root /mnt/c/.../probes/results_m1/list_new_dft_restart_2026-12-23/laptop/molecules --ids L_a9b398199d L_cfb67f0da9
From Git Bash set MSYS_NO_PATHCONV=1: it rewrites an argument that starts with a slash.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "modules" / "05_support_predictor" / "corpus"))
from saddle_restarts import BOHR, imaginary_mode  # noqa: E402  (corpus scripts are not a package)

HESSIAN = "hessian_b3lyp_analytic.npz"      # the deck optimises at B3LYP, so that surface's saddle is the one to leave
AMPLITUDE_ANGSTROM = 0.25                   # saddle_restarts.py's step: far enough to leave a torsion's saddle, near enough to stay the molecule


def restart_job(folder: Path, out_dir: str, amplitude: float) -> dict:
    """The folder's job with its start geometry replaced by the optimised one, displaced along the imaginary B3LYP mode."""
    job = json.loads((folder / "job.json").read_text(encoding="utf-8"))
    geometry = json.loads((folder / "geometry.json").read_text(encoding="utf-8"))
    symbols = [atom[0] for atom in job["xyz_angstrom"]]
    if symbols != geometry["symbols"]:
        raise SystemExit(f"{folder.name}: the job's atoms {symbols} are not the optimised geometry's {geometry['symbols']}")
    with np.load(folder / HESSIAN) as data:
        if "H_raw" not in data.files:
            raise SystemExit(f"{folder.name}: {HESSIAN} holds no H_raw")
        frequency, step = imaginary_mode(data["H_raw"], np.array(geometry["masses_amu"], float))
    if frequency is None:
        raise SystemExit(f"{folder.name}: no imaginary mode in {HESSIAN} - nothing to restart")
    displaced = np.array(geometry["coords_bohr"], float) * BOHR + amplitude * step
    source = dict(job["source"], restart_from={"batch_folder": folder.as_posix(), "functional": "b3lyp",
                                                "imaginary_cm": round(frequency, 1), "displacement_angstrom": amplitude})
    return dict(job, xyz_angstrom=[[s, *xyz] for s, xyz in zip(symbols, displaced.tolist(), strict=True)], out_dir=out_dir, source=source)


def write_batch(batch: Path, ids: list[str], out: Path, server_root: str, amplitude: float) -> list[dict]:
    """The restart batch beside its place, then moved there; returns the jobs in the order of `ids`."""
    staging = out.with_name(out.name + ".partial")
    if out.exists() or staging.exists():
        raise SystemExit(f"{out} or {staging} exists: a batch a host may be working on is not rewritten")
    if len(set(ids)) != len(ids):
        raise SystemExit("an id is named twice")
    jobs = [restart_job(batch / "molecules" / mid, f"{server_root}/{mid}", amplitude) for mid in ids]
    for mid, job in zip(ids, jobs, strict=True):
        (staging / "molecules" / mid).mkdir(parents=True)
        (staging / "molecules" / mid / "job.json").write_text(json.dumps(job, indent=1), encoding="utf-8", newline="\n")
    (staging / "ids.txt").write_text(f"# saddle restarts of {batch.as_posix()} (TASKS 342)\n" + "".join(mid + "\n" for mid in ids),
                                     encoding="utf-8", newline="\n")
    staging.rename(out)
    return jobs


def main(argv: list[str] | None = None) -> int:
    """Check the arguments and write the batch."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--batch", required=True, type=Path, help="the finished batch: its molecules/<id>/ are read only")
    parser.add_argument("--out", required=True, type=Path, help="the restart batch's folder; must not exist")
    parser.add_argument("--server-root", required=True, help="absolute POSIX folder on the host that will hold <id>/")
    parser.add_argument("--ids", required=True, nargs="+")
    parser.add_argument("--amplitude", type=float, default=AMPLITUDE_ANGSTROM,
                        help="largest Cartesian component of the step along the mode, Angstrom; negative for the other side of the saddle")
    args = parser.parse_args(argv)
    if not args.server_root.startswith("/") or args.server_root.rstrip("/") == "":
        raise SystemExit(f"--server-root must be an absolute POSIX folder on the host, not {args.server_root!r} "
                         "(from Git Bash, set MSYS_NO_PATHCONV=1 so that the path is not rewritten)")
    if args.amplitude == 0:
        raise SystemExit("--amplitude 0 would restart on the saddle")
    for job in write_batch(args.batch, args.ids, args.out, args.server_root.rstrip("/"), args.amplitude):
        was = job["source"]["restart_from"]
        print(f"{Path(job['out_dir']).name} {job['source']['name']}: {was['imaginary_cm']} cm-1, displaced {was['displacement_angstrom']} A")
    return 0


if __name__ == "__main__":
    sys.exit(main())
