"""Restart jobs for the molecules of a finished batch whose optimised geometry is a saddle point (23 Dec 2026, TASKS 342).

Five of the 67 list molecules of `list_new_dft_2026-12-19` ended with one imaginary mode at B3LYP: phosphine side groups, whose
optimisation stayed on the saddle of the PH2 torsion. For each named molecule this takes the optimised geometry and the analytic
B3LYP Hessian of its folder, finds the imaginary mode with `corpus/saddle_restarts.imaginary_mode` (the corpus's own route, 24 Sep
2026) and writes the batch runner's job again with the geometry displaced along that mode — the largest Cartesian component of the
displacement is `--amplitude` Angstrom — so that the optimiser leaves the saddle. The new batch has the layout `probes/labels_batch_ccx53.sh` takes:
molecules/<id>/job.json and ids.txt. The finished batch is read only; a molecule without an imaginary mode is refused, as is an
output folder that exists. A molecule without a mirror plane through the twisted group (3-tolylphosphine) can reach another
conformer on each side of the saddle: build a second batch with the negative amplitude for it and keep the lower energy.
The restart optimises and nothing else ("optimise": true, "hessians": false): the batch runner computes the analytic labels,
whatever the finished job asked of psi4. `--tight` is for a mode so soft that the default criteria stop on it (methyl and
vinyl rotors of a few cm-1); it joins the finished job's own optimiser options — the Cartesian coordinates of a molecule with
a triple bond stay — and never lowers their step limit. `--threads` and `--memory-gb` replace the deck's when the restart runs
on another host than the finished job did (a server's 16 threads and 24 GB do not fit the laptop): psi4 takes the deck's
threads, not the runner's THREADS, so give the run spec's.

    python probes/saddle_restart_jobs.py --batch probes/results_m1/list_new_dft_2026-12-19/laptop \
        --out probes/results_m1/list_new_dft_restart_2026-12-23/laptop \
        --server-root /mnt/c/.../probes/results_m1/list_new_dft_restart_2026-12-23/laptop/molecules --ids L_a9b398199d L_cfb67f0da9
From Git Bash set MSYS_NO_PATHCONV=1: it rewrites an argument that starts with a slash.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "modules" / "05_support_predictor" / "corpus"))
from saddle_restarts import BOHR, imaginary_mode  # noqa: E402  (corpus scripts are not a package)

HESSIAN = "hessian_b3lyp_analytic.npz"      # the deck optimises at B3LYP, so that surface's saddle is the one to leave
# The projected Hessian: its six translations and rotations are zero, so a soft imaginary mode is not confused with a rotation's
# residual (up to 13 cm-1 in the raw Hessians of this batch, against saddle modes from -37 cm-1).
HESSIAN_KEY = "H_projected"
AMPLITUDE_ANGSTROM = 0.25                   # saddle_restarts.py's step; the bonded distances of the five phosphines change by < 0.05 A
LARGEST_AMPLITUDE_ANGSTROM = 1.0            # past this the displaced geometry is no longer the molecule's saddle region
TIGHT_OPTIONS = {"g_convergence": "gau_tight", "geom_maxiter": 150}     # psi4's names; the worker passes them to set_options
HOST_RESOURCES = ("threads", "memory_gb")   # the deck's keys the worker gives to psi4


def _folder_file(folder: Path, name: str) -> Path:
    path = folder / name
    if not path.is_file():
        raise SystemExit(f"{folder.name}: no {name} in {folder.as_posix()}")
    return path


@dataclass(frozen=True)
class Restart:
    """How a saddle is left: the step along the mode, the optimiser's criteria, and the host's resources where they differ."""

    amplitude: float = AMPLITUDE_ANGSTROM   # largest Cartesian component of the step, Angstrom; negative: the saddle's other side
    tight: bool = False                     # TIGHT_OPTIONS joined to the finished job's optimiser options
    threads: int | None = None              # None: the finished job's deck
    memory_gb: int | None = None

    def __post_init__(self) -> None:
        if not math.isfinite(self.amplitude) or self.amplitude == 0 or abs(self.amplitude) > LARGEST_AMPLITUDE_ANGSTROM:
            raise ValueError(f"amplitude must be a step off the saddle of at most {LARGEST_AMPLITUDE_ANGSTROM} Angstrom, "
                             f"not {self.amplitude}")
        for name in HOST_RESOURCES:
            value = getattr(self, name)
            if value is not None and (not isinstance(value, int) or value < 1):
                raise ValueError(f"{name} must be a whole number of at least 1, not {value}")

    def deck(self, finished: dict) -> dict:
        """The finished job's deck with this host's threads and memory where they are given."""
        mine = {name: getattr(self, name) for name in HOST_RESOURCES if getattr(self, name) is not None}
        return dict(finished, **mine)

    def optimiser_options(self, finished: dict) -> dict:
        """The finished job's optimiser options; when tight, with TIGHT_OPTIONS over them and the larger of the step limits."""
        if not self.tight:
            return dict(finished)
        steps = max(TIGHT_OPTIONS["geom_maxiter"], int(finished.get("geom_maxiter", 0)))
        return {**finished, **TIGHT_OPTIONS, "geom_maxiter": steps}


def restart_job(folder: Path, out_dir: str, how: Restart) -> dict:
    """The folder's job with its start geometry replaced by the optimised one, displaced along the imaginary B3LYP mode. It
    optimises and computes no Hessians, under the settings of `how`."""
    job = json.loads(_folder_file(folder, "job.json").read_text(encoding="utf-8"))
    deck = how.deck(job.get("deck", {}))
    without = [name for name in HOST_RESOURCES if name not in deck]
    if without:
        raise SystemExit(f"{folder.name}: the job's deck names no {' or '.join(without)} for psi4; give them for the restart's host")
    geometry = json.loads(_folder_file(folder, "geometry.json").read_text(encoding="utf-8"))
    if out_dir.rstrip("/") == str(job["out_dir"]).rstrip("/"):
        raise SystemExit(f"{folder.name}: the restart would write into the finished job's own folder {out_dir}")
    symbols = [atom[0] for atom in job["xyz_angstrom"]]
    if [s.upper() for s in symbols] != [s.upper() for s in geometry["symbols"]]:
        raise SystemExit(f"{folder.name}: the job's atoms {symbols} are not the optimised geometry's {geometry['symbols']}")
    with np.load(_folder_file(folder, HESSIAN)) as data:
        if HESSIAN_KEY not in data.files:
            raise SystemExit(f"{folder.name}: {HESSIAN} holds no {HESSIAN_KEY}")
        frequency, step = imaginary_mode(data[HESSIAN_KEY], np.array(geometry["masses_amu"], float))
    if frequency is None:
        raise SystemExit(f"{folder.name}: no imaginary mode in {HESSIAN} - nothing to restart")
    displaced = np.array(geometry["coords_bohr"], float) * BOHR + how.amplitude * step
    source = dict(job.get("source", {}), restart_from={"batch_folder": folder.resolve().as_posix(), "functional": "b3lyp",
                                                       "imaginary_cm": round(frequency, 1), "displacement_angstrom": how.amplitude})
    restart = dict(job, xyz_angstrom=[[s, *xyz] for s, xyz in zip(symbols, displaced.tolist(), strict=True)], out_dir=out_dir,
                   source=source, optimise=True, hessians=False, deck=deck)
    options = how.optimiser_options(job.get("opt_options", {}))
    return dict(restart, opt_options=options) if options else restart


def write_batch(batch: Path, ids: list[str], out: Path, server_root: str, how: Restart) -> list[dict]:
    """The restart batch beside its place, then moved there; returns the jobs in the order of `ids`."""
    staging = out.with_name(out.name + ".partial")
    if out.exists() or staging.exists():
        raise SystemExit(f"{out} or {staging} exists: a batch a host may be working on is not rewritten")
    if len(set(ids)) != len(ids):
        raise SystemExit("an id is named twice")
    odd = [mid for mid in ids if not re.fullmatch(r"[A-Za-z0-9_+-]+", mid)]
    if odd:
        raise SystemExit(f"not a molecule folder's plain name: {odd}")
    jobs = [restart_job(batch / "molecules" / mid, f"{server_root}/{mid}", how) for mid in ids]
    for mid, job in zip(ids, jobs, strict=True):
        (staging / "molecules" / mid).mkdir(parents=True)
        (staging / "molecules" / mid / "job.json").write_text(json.dumps(job, indent=1), encoding="utf-8", newline="\n")
    (staging / "ids.txt").write_text(f"# saddle restarts of {batch.resolve().as_posix()} (TASKS 342)\n" + "".join(mid + "\n" for mid in ids),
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
    parser.add_argument("--tight", action="store_true",
                        help=f"optimise under {TIGHT_OPTIONS}, joined to the finished job's own optimiser options")
    parser.add_argument("--threads", type=int,
                        help="psi4's threads on the host of the restart, as the runner's THREADS; default: the finished job's")
    parser.add_argument("--memory-gb", type=int, help="psi4's memory on the host of the restart; default: the finished job's")
    args = parser.parse_args(argv)
    if not args.server_root.startswith("/") or args.server_root.rstrip("/") == "":
        raise SystemExit(f"--server-root must be an absolute POSIX folder on the host, not {args.server_root!r} "
                         "(from Git Bash, set MSYS_NO_PATHCONV=1 so that the path is not rewritten)")
    if PurePosixPath(args.server_root).name != "molecules":
        raise SystemExit(f"--server-root must end in /molecules, where the batch runner looks, not {args.server_root!r}")
    try:
        how = Restart(amplitude=args.amplitude, tight=args.tight, threads=args.threads, memory_gb=args.memory_gb)
    except ValueError as fault:
        raise SystemExit(f"the restart's settings: {fault}") from fault
    for job in write_batch(args.batch, args.ids, args.out, args.server_root.rstrip("/"), how):
        was = job["source"]["restart_from"]
        name = job["source"].get("name")        # a job of the older decks names no molecule
        print(f"{Path(job['out_dir']).name}{f' {name}' if name else ''}: {was['imaginary_cm']} cm-1, "
              f"displaced {was['displacement_angstrom']} A")
    return 0


if __name__ == "__main__":
    sys.exit(main())
