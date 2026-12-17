"""Validation 2 of GoalGathering/notes/Design_2026-11-26_pyscf_DFMP2_Gradient.md (TASKS 321): the draft's DF-MP2 gradient against
a second route through upstream's CCSD gradient code — 'route A', the four-index assembly.

Route A hands the MP2 densities to upstream's CCSD gradient code, which takes one- and two-particle densities as arguments
(`grad_elec(..., d1=, d2=)`):
  d1  `cc.ccsd_rdm._gamma1_intermediates` with t1 = l1 = 0 and l2 = t2 (the MP2 Lagrangian's multipliers are the amplitudes);
  d2  only its occupied-virtual-occupied-virtual block, dovov[i,a,j,b] = 2 t2[i,j,a,b] - t2[j,i,a,b], the part of CCSD's
      two-particle density that is linear in the amplitudes; every other block zero.

What the two routes do with different code: the two-particle density (the draft builds the three-index one in the MO basis from
the amplitudes; route A makes the four-index AO density and fits it), its contraction with the integral derivatives, the
separable term, and the one-particle density. What they share, so an error there cancels and is NOT tested here: the
one-particle assembly and the frozen-orbital blocks (the draft's follow `pyscf/df/grad/ccsd.py` line by line), the helpers
`_auxmol` and `_pair_weights`, the integrals, and the z-vector solve `cphf.solve` (TASKS 332). Those rest on validation 1
(finite differences of the energy) and validation 3 (psi4).

Steps, each printed and each a refusal when it fails:
  1. calibration on upstream code alone: with a conventional reference, route A through `pyscf.grad.ccsd.grad_elec` against
     `mp.MP2(mf).nuc_grad_method()` — the densities are MP2's; and with dovov scaled by SENSITIVITY it must miss the line.
  2. density-fitted reference, the correlation part in the reference's fitting set: route A through `pyscf.df.grad.ccsd`
     (pull request 3426) against the draft's `DFMP2(mf).nuc_grad_method()`.
  3. the same with a separate RI set on `with_df` of both (the configuration our rows use), and the difference between the two
     fitting choices, which shows step 3 is not step 2 again.
  4. the draft with max_memory 0, where each of its block loops takes one auxiliary shell or one occupied orbital at a time,
     against the draft in one block.
Line: 1e-8 Eh/bohr.

    python route_a_check.py water|<corpus geometry.json> <frozen> <out.json>

Runs in WSL with the draft's worktree first on PYTHONPATH. Upstream calls of the same kind: pyscf/grad/test/test_ccsd.py and
pyscf/df/test/test_df_ccsd_grad.py call these gradient classes' kernel; passing d1 and d2 is how pyscf/grad/ccsd_t.py uses
`grad_elec`.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from dfmp2_rows import WATER, Fitting
from draft_env import SCF_TOL, require_draft

LINE = 1e-8          # Eh/bohr, the design note's validation 2
SENSITIVITY = 1.001  # a two-particle density wrong by 0.1 % must miss the line, or the comparison would prove nothing
BASIS = "cc-pvdz"
ONE_BLOCK_MB = 3000  # every block loop of the draft runs once for the molecules this check is meant for
SMALL_BLOCKS_MB = 0  # the draft's block sizes then fall to their floor of 1


def atoms_of(source: str) -> list[tuple[str, tuple[float, float, float]]]:
    """Return the stretched water of probes/dfmp2_rows.py, or a corpus geometry's atoms; coordinates in bohr."""
    if source == "water":
        return [(s, tuple(xyz)) for s, xyz in WATER]
    record = json.loads(Path(source).read_text(encoding="utf-8"))
    coords = np.asarray(record["coords_bohr"], float).reshape(-1, 3)
    return [(s.capitalize(), tuple(xyz)) for s, xyz in zip(record["symbols"], coords, strict=True)]


def mp2_densities(mycc: Any, t2: np.ndarray, scale: float) -> tuple[tuple, tuple]:
    """Return the MP2 densities in the layout the CCSD gradient code takes, the two-particle one times `scale`."""
    from pyscf.cc import ccsd_rdm

    nocc, nvir = t2.shape[1], t2.shape[2]
    zero = np.zeros((nocc, nvir))
    d1 = ccsd_rdm._gamma1_intermediates(mycc, zero, t2, zero, t2)
    nvir_pair = nvir * (nvir + 1) // 2
    dovov = scale * (2 * t2.transpose(0, 2, 1, 3) - t2.transpose(1, 2, 0, 3))
    d2 = (dovov, np.zeros((nvir_pair, nvir_pair)), np.zeros((nocc,) * 4), np.zeros((nocc, nocc, nvir, nvir)),
          np.zeros((nocc, nvir, nvir, nocc)), None, np.zeros((nocc, nvir, nvir, nvir)), np.zeros((nocc, nocc, nocc, nvir)))
    return d1, d2


def route_a(mf: Any, t2: np.ndarray, frozen: int, ri: str | None = None, scale: float = 1.0) -> np.ndarray:
    """Return the MP2 gradient assembled by upstream's CCSD gradient code from the MP2 densities; DF when `mf` is, the
    correlation part fitted in `ri` when given."""
    from pyscf import cc, df

    mycc = cc.CCSD(mf, frozen=frozen)
    mycc.verbose = 0
    if ri is not None:
        mycc.with_df = df.DF(mf.mol, auxbasis=ri)
    grad = mycc.nuc_grad_method()
    d1, d2 = mp2_densities(mycc, t2, scale)
    zero = np.zeros(t2.shape[1:3])
    return grad.grad_elec(zero, t2, zero, t2, d1=d1, d2=d2, verbose=0) + grad.grad_nuc()


def draft(mf: Any, frozen: int, ri: str | None = None, max_memory_mb: float = ONE_BLOCK_MB) -> tuple[np.ndarray, np.ndarray]:
    """Return the draft's DF-MP2 gradient and the amplitudes it was made from."""
    from pyscf import df, mp

    pt = mp.dfmp2.DFMP2(mf, frozen=frozen)
    if ri is not None:
        pt.with_df = df.DF(mf.mol, auxbasis=ri)
    pt.run()
    pt.max_memory = max_memory_mb
    return np.asarray(pt.nuc_grad_method().kernel()), pt.t2


def largest(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.abs(a - b).max())


def calibration(mol: Any, frozen: int) -> dict[str, float]:
    """Step 1: route A against upstream's conventional MP2 gradient, with the right and with a wrong two-particle density."""
    from pyscf import mp, scf

    mf = scf.RHF(mol).run(conv_tol=SCF_TOL)
    pt = mp.MP2(mf, frozen=frozen).run()
    upstream = pt.nuc_grad_method().kernel()
    return {"calibration": largest(route_a(mf, pt.t2, frozen), upstream),
            "calibration_wrong_density": largest(route_a(mf, pt.t2, frozen, scale=SENSITIVITY), upstream)}


def fitted(mol: Any, frozen: int) -> dict[str, float]:
    """Steps 2 to 4: the draft against route A in the reference's fitting set and in a separate RI set, and against itself in
    small blocks."""
    from pyscf import scf

    fitting = Fitting.named_after(BASIS)
    mf = scf.RHF(mol).density_fit(auxbasis=fitting.scf).run(conv_tol=SCF_TOL)
    ours, t2 = draft(mf, frozen)
    ours_ri, t2_ri = draft(mf, frozen, ri=fitting.mp2)
    small, _ = draft(mf, frozen, ri=fitting.mp2, max_memory_mb=SMALL_BLOCKS_MB)
    return {"reference_set": largest(ours, route_a(mf, t2, frozen)),
            "reference_set_wrong_density": largest(ours, route_a(mf, t2, frozen, scale=SENSITIVITY)),
            "separate_ri": largest(ours_ri, route_a(mf, t2_ri, frozen, ri=fitting.mp2)),
            "separate_ri_vs_reference_set": largest(ours_ri, ours),
            "small_blocks": largest(small, ours_ri)}


def passed(found: dict[str, float]) -> bool:
    """Every comparison within the line, and every deliberately wrong one outside it."""
    must_differ = ("calibration_wrong_density", "reference_set_wrong_density", "separate_ri_vs_reference_set")
    return all((v > LINE) if k in must_differ else (v <= LINE) for k, v in found.items())


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        raise SystemExit("route_a_check.py water|<corpus geometry.json> <frozen> <out.json>")
    from pyscf import gto

    source, frozen, out = argv[0], int(argv[1]), Path(argv[2])
    where = require_draft()
    mol = gto.M(atom=atoms_of(source), basis=BASIS, unit="Bohr", verbose=0, max_memory=ONE_BLOCK_MB)
    print(f"{source}: {mol.natm} atoms, {mol.nao} functions, frozen {frozen}; pyscf {where.version} at {where.root}, "
          f"commit {where.commit}", flush=True)
    found = calibration(mol, frozen)
    if found["calibration"] > LINE:
        raise SystemExit(f"route A misses upstream's conventional MP2 gradient by {found['calibration']:.2e}: the densities are not MP2's")
    found |= fitted(mol, frozen)
    for name, value in found.items():
        print(f"{name}: max |difference| {value:.2e} Eh/bohr", flush=True)
    verdict = "PASS" if passed(found) else "FAIL"
    record = {"source": source, "nao": int(mol.nao), "frozen": frozen, "basis": BASIS, "line": LINE, "sensitivity": SENSITIVITY,
              "pyscf": where.version, "draft_commit": where.commit, "max_abs_difference": found, "verdict": verdict}
    tmp = out.with_name(out.name + ".tmp")
    tmp.write_text(json.dumps(record, indent=1), encoding="utf-8")
    os.replace(tmp, out)
    print(f"=== ROUTE A {verdict} {source}", flush=True)
    return 0 if verdict == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
