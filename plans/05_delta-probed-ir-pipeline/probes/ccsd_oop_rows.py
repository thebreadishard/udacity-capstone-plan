"""CCSD (no triples) rows of a planar molecule's out-of-plane block, for the split of idea 2 (TASKS 319;
GoalGathering/notes/PreRegistration_2026-11-26_CC_Ideas_Split_and_Transfer.md, test A). Runs in WSL.

For every coordinate k of the plan (a plane-frame geometry and its symmetry-unique out-of-plane coordinates, as written by
`cc_composite_full_check.py planeframe`) the analytic CCSD gradient at ± the step, and the reference energy for the second
route. Each gradient and energy is kept as soon as it exists (grad_<k>_<p|m>.npy, ener_<k>_<p|m>.npy, ener_ref.npy), so a rerun
continues; level.json says what the folder's points were made at, and a rerun at another level or geometry is refused. The rows
(g₊ − g₋)/2δ go to rows.npz in `cc_composite_full_check.assemble`'s format, with the energy route's diagonal.

The gradient call is pyscf's own test's (pyscf/grad/test/test_ccsd.py: solve_lambda(eris=eris), then
ccsd_grad.Gradients(mycc).kernel(t1, t2, l1, l2); frozen orbitals in test_ccsd_frozen), with the convergence settings of the
CCSD(T) runs this is compared with (e8_cc_hessian_fd.py).

    python ccsd_oop_rows.py rows <planeframe.json> <basis> <out dir> [--threads 8] [--max-memory 8000]
    python ccsd_oop_rows.py smoke <out dir>      water, cc-pVDZ: the analytic gradient against the five-point difference of the energy
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, TextIO

import numpy as np
from qc_common import CORE_ORBITALS, write_atomic

STEP_BOHR = 0.005            # the anchors' step
SMOKE_LINE = 1e-6            # a.u.: analytic gradient against the five-point difference of the energy on water
WATER = (["O", "H", "H"], np.array([[0.0, 0.0, 0.2217], [0.0, 1.4309, -0.8867], [0.0, -1.4309, -0.8867]]))
SMOKE_COORDINATES = (2, 4)   # oxygen z and a hydrogen y: both carry a gradient at this bent geometry
LEVEL_FILE = "level.json"


@dataclass(frozen=True)
class Level:
    """How every CCSD gradient of a run is computed."""
    basis: str
    frozen: int
    max_memory: int

    def text(self) -> str:
        return f"CCSD/{self.basis.lower()}, frozen {self.frozen}"

    def claim(self, coords: np.ndarray) -> dict[str, Any]:
        """What a folder's kept points must have been made at."""
        return {"method": "ccsd", "basis": self.basis.lower(), "frozen": self.frozen, "step": STEP_BOHR,
                "coords_sha256": hashlib.sha256(np.ascontiguousarray(coords, float).tobytes()).hexdigest()}


def say(line: str) -> None:
    print(f"[{time.strftime('%F %T')}] {line}", flush=True)


def save_array(path: Path, array: np.ndarray) -> None:
    """np.save through a temporary file moved over the target: a file that exists is a finished one. (The runner's own saver sits
    in a module that imports pyscf; this one is used where pyscf is not installed, in the tests.)"""
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "wb") as fh:
        np.save(fh, array)
    os.replace(tmp, path)


def claim_folder(out: Path, claim: dict[str, Any]) -> None:
    """Refuses a folder whose kept points were made at another level or geometry, or at an unrecorded one."""
    out.mkdir(parents=True, exist_ok=True)
    record = out / LEVEL_FILE
    if record.exists():
        kept = json.loads(record.read_text(encoding="utf-8"))
        if kept != claim:
            raise SystemExit(f"{out}: its points were made at {kept}, this run is {claim}")
        return
    if any(out.glob("grad_*.npy")) or any(out.glob("ener_*.npy")):
        raise SystemExit(f"{out}: holds points without a {LEVEL_FILE} — their level is unknown, not reused")
    write_atomic(record, json.dumps(claim, indent=1))


def _converged_ccsd(symbols: list[str], coords: np.ndarray, level: Level, lib_log: TextIO) -> tuple[Any, Any]:
    """(the converged CCSD object, its integrals) at one geometry (bohr)."""
    from e8_cc_hessian_fd import CC_TOL, CC_TOL_NORMT, SCF_TOL
    from library_log import pyscf_mole
    from pyscf import cc, scf

    mol = pyscf_mole(lib_log, atom=[(s, tuple(c)) for s, c in zip(symbols, coords, strict=True)], unit="Bohr", basis=level.basis,
                     symmetry=False, max_memory=level.max_memory)
    mf = scf.RHF(mol)
    mf.conv_tol = SCF_TOL
    mf.kernel()
    if not mf.converged:
        raise RuntimeError("the SCF did not converge")
    mycc = cc.CCSD(mf, frozen=level.frozen)
    mycc.conv_tol = CC_TOL
    mycc.conv_tol_normt = CC_TOL_NORMT
    eris = mycc.ao2mo()
    mycc.kernel(eris=eris)
    if not mycc.converged:
        raise RuntimeError("CCSD did not converge")
    return mycc, eris


def ccsd_energy(symbols: list[str], coords: np.ndarray, level: Level, lib_log: TextIO) -> float:
    """The RHF-CCSD energy at one geometry (bohr), converged as the gradient runs are."""
    return float(_converged_ccsd(symbols, coords, level, lib_log)[0].e_tot)


def ccsd_energy_gradient(symbols: list[str], coords: np.ndarray, level: Level, lib_log: TextIO) -> tuple[float, np.ndarray]:
    """The RHF-CCSD energy and its analytic gradient at one geometry (bohr)."""
    from pyscf.grad import ccsd as ccsd_grad

    t0 = time.time()
    mycc, eris = _converged_ccsd(symbols, coords, level, lib_log)
    t1 = time.time()
    l1, l2 = mycc.solve_lambda(eris=eris)
    if not mycc.converged_lambda:
        raise RuntimeError("the CCSD lambda equations did not converge")
    t2 = time.time()
    gradient = ccsd_grad.Gradients(mycc).kernel(mycc.t1, mycc.t2, l1, l2, eris=eris)
    say(f"SCF and CCSD {t1 - t0:.0f} s, lambda {t2 - t1:.0f} s, gradient {time.time() - t2:.0f} s")
    return float(mycc.e_tot), np.asarray(gradient)


def displaced(coords: np.ndarray, k: int, steps: float) -> np.ndarray:
    """The geometry with Cartesian coordinate k moved by `steps` × the step."""
    x = coords.copy()
    x[k // 3, k % 3] += steps * STEP_BOHR
    return x


def kept_or_computed(out: Path, name: str, symbols: list[str], coords: np.ndarray, level: Level, lib_log: TextIO) -> tuple[float, np.ndarray]:
    """One displaced point's energy and gradient, from the files of an earlier start when both exist."""
    grad_file, ener_file = out / f"grad_{name}.npy", out / f"ener_{name}.npy"
    if grad_file.exists() and ener_file.exists():
        say(f"{name}: kept from an earlier start")
        return float(np.load(ener_file)), np.load(grad_file)
    t0 = time.time()
    energy, gradient = ccsd_energy_gradient(symbols, coords, level, lib_log)
    save_array(grad_file, gradient)
    save_array(ener_file, np.array(energy))
    say(f"{name}: E = {energy:.10f}, largest |g| {np.abs(gradient).max():.2e}, {time.time() - t0:.0f} s")
    return energy, gradient


def reference_energy(out: Path, symbols: list[str], coords: np.ndarray, level: Level, lib_log: TextIO) -> float:
    ref_file = out / "ener_ref.npy"
    if not ref_file.exists():
        t0 = time.time()
        save_array(ref_file, np.array(ccsd_energy(symbols, coords, level, lib_log)))
        say(f"reference energy in {time.time() - t0:.0f} s")
    return float(np.load(ref_file))


def rows(planeframe: Path, basis: str, out: Path, max_memory: int) -> int:
    """The registered run: the reference energy and the ± gradients on the plan's out-of-plane coordinates."""
    from cc_composite_full_check import save_npz

    plan = json.loads(planeframe.read_text(encoding="utf-8"))
    symbols = [s.capitalize() for s in plan["symbols"]]
    coords = np.asarray(plan["coords_bohr"], float)
    ks = [int(k) for k in plan["oop_ks"]]
    if any(k % 3 != 2 for k in ks):
        raise SystemExit(f"{planeframe}: an out-of-plane coordinate of the plan is not a z coordinate: {ks}")
    level = Level(basis, sum(CORE_ORBITALS[s] for s in symbols), max_memory)
    claim_folder(out, level.claim(coords))
    say(f"=== (CCSDROWS) start: {level.text()}, {len(symbols)} atoms, coordinates {ks}, step {STEP_BOHR} bohr, "
        f"max_memory {max_memory} MB")
    found: dict[str, np.ndarray] = {}
    with open(out / "pyscf.log", "a", encoding="utf-8") as lib_log:
        e_ref = reference_energy(out, symbols, coords, level, lib_log)
        for k in ks:
            (e_p, g_p), (e_m, g_m) = (kept_or_computed(out, f"{k:02d}_{tag}", symbols, displaced(coords, k, sign), level, lib_log)
                                      for tag, sign in (("p", 1.0), ("m", -1.0)))
            found[f"row_{k:02d}"] = (g_p - g_m).ravel() / (2 * STEP_BOHR)
            found[f"energy_route_{k:02d}"] = np.array((e_p + e_m - 2 * e_ref) / STEP_BOHR ** 2)
            say(f"coordinate {k}: H_kk gradient route {found[f'row_{k:02d}'][k]:.6f}, energy route {float(found[f'energy_route_{k:02d}']):.6f} a.u.")
    save_npz(out / "rows.npz", ks=np.array(ks), step=STEP_BOHR, basis=basis.lower(), method="ccsd", frozen=level.frozen,
             coords_bohr=coords, energy_ref=e_ref, **found)
    say("=== (CCSDROWS) all done")
    return 0


def smoke(out: Path) -> int:
    """Water: the analytic CCSD gradient against the five-point difference of the CCSD energy, on two coordinates."""
    symbols, coords = WATER
    level = Level("cc-pvdz", 1, 2000)
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "pyscf.log", "a", encoding="utf-8") as lib_log:
        _, gradient = ccsd_energy_gradient(symbols, coords, level, lib_log)
        worst = 0.0
        for k in SMOKE_COORDINATES:
            e = {steps: ccsd_energy(symbols, displaced(coords, k, steps), level, lib_log) for steps in (-2.0, -1.0, 1.0, 2.0)}
            # five points: the two-point difference at this step is off by its own truncation, 2–4e-6 a.u. on water
            numeric = (e[-2.0] - 8 * e[-1.0] + 8 * e[1.0] - e[2.0]) / (12 * STEP_BOHR)
            worst = max(worst, abs(gradient.ravel()[k] - numeric))
            say(f"water, coordinate {k}: analytic {gradient.ravel()[k]:+.8f}, five-point difference {numeric:+.8f}")
    passed = worst <= SMOKE_LINE
    say(f"=== (CCSDROWS) smoke {'passed' if passed else 'FAILED'}: largest difference {worst:.1e} a.u. (line {SMOKE_LINE:.0e})")
    return 0 if passed else 1


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="what", required=True)
    run = sub.add_parser("rows")
    run.add_argument("planeframe", type=Path)
    run.add_argument("basis")
    run.add_argument("out", type=Path)
    run.add_argument("--threads", type=int, default=8)
    run.add_argument("--max-memory", type=int, default=8000)
    check = sub.add_parser("smoke")
    check.add_argument("out", type=Path)
    check.add_argument("--threads", type=int, default=4)
    a = parser.parse_args(argv)
    from pyscf import lib

    lib.num_threads(a.threads)
    return smoke(a.out) if a.what == "smoke" else rows(a.planeframe, a.basis, a.out, a.max_memory)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
