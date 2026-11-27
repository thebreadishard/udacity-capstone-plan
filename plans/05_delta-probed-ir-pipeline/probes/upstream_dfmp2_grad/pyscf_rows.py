"""MP2 Hessian rows by central differences of the DF-MP2 gradient we drafted for pyscf (TASKS 321, validation 4 of
GoalGathering/notes/Design_2026-11-26_pyscf_DFMP2_Gradient.md), on the plan of an existing row file.

Runs in WSL with the draft's pyscf worktree first on PYTHONPATH (another pyscf, or uncommitted changes, are refused; pyscf's own
log goes to pyscf.log beside the row file). The plan — geometry, displacements,
step, basis, frozen count — is copied from a row file of probes/dfmp2_rows.py (psi4's route), and the file written has the same
keys, so probes/dfmp2_swap_check.py reads the two routes' files side by side. The level is psi4's: a density-fitted RHF in
<basis>-jkfit, the correlation part fitted in <basis>-ri. Resumable: the file is rewritten after every row.

The SCF is converged on its orbital gradient too (ROWS_SCF). On the energy alone (1e-12, which leaves pyscf's conv_tol_grad
at 1e-6) the MP2 gradient of naphthalene at one displaced geometry was 1.9e-7 Eh/bohr off, 2e-5 Eh/bohr² in a row
(scf_tightness_gradient.py, 27 Nov 2026). With ROWS_SCF naphthalene's full Hessians came from 0.10 to 0.03 cm⁻¹ of psi4's
(cc-pVDZ; cc-pVTZ 0.11 to 0.03); the rows' symmetry spread stayed at 1.2e-5 Eh/bohr², so that has another source.

    python pyscf_rows.py --like <psi4 row file.npz> --symbols-from <corpus geometry.json> --out <rows.npz> [--only-row k]…

The gradient call is the draft's own (`DFMP2(mf).nuc_grad_method().kernel()`), made the same way in the draft's
pyscf/df/test/test_df_mp2_grad.py and in upstream's pyscf/df/test/test_df_ccsd_grad.py for CCSD.
"""
from __future__ import annotations

import argparse
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, TextIO

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from dfmp2_rows import Fitting, RowsPlan, central_row, method_parts, plan_from_like, rows_to_run, save_rows, stored_rows
from draft_env import Draft, require_draft
from library_log import PYSCF_LOG_NAME, pyscf_mole


@dataclass(frozen=True)
class ScfTolerance:
    """When the reference counts as converged: the energy change, and the orbital gradient's norm (None: pyscf's own rule,
    the square root of the energy's)."""
    energy: float
    orbital_gradient: float | None

    def __post_init__(self) -> None:
        if self.energy <= 0 or (self.orbital_gradient is not None and self.orbital_gradient <= 0):
            raise ValueError(f"a convergence threshold must be positive: {self}")

    def text(self) -> str:
        return f"SCF {self.energy:g}/{'default' if self.orbital_gradient is None else format(self.orbital_gradient, 'g')}"


ROWS_SCF = ScfTolerance(1e-10, 1e-8)   # within 3.5e-10 Eh/bohr of the gradient at 1e-9, in 19 SCF cycles against 12
ACCEPTED_FACTOR = 3.0   # pyscf accepts the extra cycle after convergence up to three times conv_tol_grad (scf/hf.py, kernel)


@dataclass(frozen=True)
class Machine:
    """This run's share of the machine, and where pyscf's own log goes."""
    max_memory_mb: float
    log: TextIO


def method_text(draft: Draft, plan: RowsPlan, fitting: Fitting, tolerance: ScfTolerance) -> str:
    """Return what made the rows, as the file keeps it; the draft's commit and the SCF's thresholds are part of it, so rows of
    two commits or two convergence settings never share a file."""
    return (f"DF-MP2 pyscf {draft.version} draft {draft.commit} ({fitting.scf} / {fitting.mp2}, frozen {plan.frozen}, "
            f"{tolerance.text()})")


def refuse_loose_orbitals(mf: Any, tolerance: ScfTolerance) -> None:
    """Refuse an SCF whose delivered orbital gradient is above what the row file's method text states. pyscf's extra cycle
    after convergence is accepted on the energy or on the gradient, so `converged` alone does not say it; the norm is taken as
    pyscf's own kernel takes it (scf/hf.py: numpy.linalg.norm(mf.get_grad(mo_coeff, mo_occ, fock)))."""
    if tolerance.orbital_gradient is None:
        return
    norm = float(np.linalg.norm(mf.get_grad(mf.mo_coeff, mf.mo_occ)))
    if norm > ACCEPTED_FACTOR * tolerance.orbital_gradient:
        raise SystemExit(f"the SCF ended with an orbital gradient of {norm:.1e}, above {ACCEPTED_FACTOR:g} x "
                         f"{tolerance.orbital_gradient:g} ({tolerance.text()})")


def refuse_other_level(like_path: str, fitting: Fitting) -> None:
    """Refuse a plan file whose rows are not of a neutral closed shell in the fitting sets this script uses."""
    with np.load(like_path) as z:
        state = (int(z["charge"]) if "charge" in z.files else 0, int(z["multiplicity"]) if "multiplicity" in z.files else 1)
        level = method_parts(str(z["method"]))[2] if "method" in z.files else ""
    if state != (0, 1):
        raise SystemExit(f"{like_path} is of charge {state[0]}, multiplicity {state[1]}; this script runs neutral closed shells only")
    if not level.startswith(f"({fitting.scf} / {fitting.mp2},"):
        raise SystemExit(f"{like_path} was made at '{level}'; this script fits in {fitting.scf} / {fitting.mp2}")


def gradient(plan: RowsPlan, fitting: Fitting, coords_bohr: np.ndarray, machine: Machine, tolerance: ScfTolerance) -> np.ndarray:
    """Return the draft's analytic DF-MP2 gradient at these coordinates, flattened, in Eh/bohr."""
    from pyscf import df, mp, scf

    mol = pyscf_mole(machine.log, atom=list(zip(plan.symbols, coords_bohr.reshape(-1, 3), strict=True)), basis=plan.basis,
                     unit="Bohr", cart=plan.cart, max_memory=machine.max_memory_mb)
    mf = scf.RHF(mol).density_fit(auxbasis=fitting.scf)
    mf.conv_tol = tolerance.energy
    if tolerance.orbital_gradient is not None:
        mf.conv_tol_grad = tolerance.orbital_gradient
    mf.kernel()
    if not mf.converged:
        raise SystemExit(f"the SCF did not converge to {tolerance.text()} in {mf.max_cycle} cycles")
    refuse_loose_orbitals(mf, tolerance)
    pt = mp.dfmp2.DFMP2(mf, frozen=plan.frozen)
    pt.with_df = df.DF(mol, auxbasis=fitting.mp2)
    pt.kernel()
    return np.asarray(pt.nuc_grad_method().kernel(), float).ravel()


def run(a: argparse.Namespace) -> int:
    """Compute the plan's rows not yet in the file, saving after each."""
    draft = require_draft()
    plan = plan_from_like(a.like, a.symbols_from)
    fitting = Fitting.named_after(plan.basis)
    refuse_other_level(a.like, fitting)
    method = method_text(draft, plan, fitting, ROWS_SCF)
    out = Path(a.out)
    # dfmp2_rows' own reader: with no ' psi4 ' in the text it compares the whole method text, commit included.
    rows = stored_rows(out, plan, method)
    todo = rows_to_run(plan.ks, a.only_row)
    print(f"[{time.strftime('%H:%M:%S')}] {len(todo)} rows of {plan.source} at {plan.basis}, {len(rows)} already done; "
          f"pyscf {draft.version} at {draft.root}, commit {draft.commit}", flush=True)
    with open(out.with_name(PYSCF_LOG_NAME), "a", encoding="utf-8") as log:
        machine = Machine(a.max_memory_mb, log)
        for k in todo:
            if k in rows:
                continue
            t0 = time.time()
            g = []
            for sign in (+1, -1):
                x = plan.coords_bohr.ravel().copy()
                x[k] += sign * plan.step
                g.append(gradient(plan, fitting, x, machine, ROWS_SCF))
            rows[k] = central_row(g[0], g[1], plan.step)
            save_rows(out, plan, rows, method)
            print(f"[{time.strftime('%H:%M:%S')}] df-mp2 pyscf {plan.basis} k={k}: H_kk {rows[k][k]:+.6f} ({time.time() - t0:.0f} s)",
                  flush=True)
    if set(plan.ks) - set(rows):
        print(f"=== PYSCF ROWS PARTIAL {out} ({len(rows)} of {len(plan.ks)} rows; --only-row)", flush=True)
    else:
        print(f"=== PYSCF ROWS DONE {out} ({len(rows)} rows)", flush=True)
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--like", required=True, help="a row file of probes/dfmp2_rows.py whose plan is copied")
    ap.add_argument("--symbols-from", required=True, help="the molecule's corpus geometry.json")
    ap.add_argument("--out", required=True)
    ap.add_argument("--only-row", type=int, action="append", help="compute this displacement of the plan only; repeatable")
    ap.add_argument("--max-memory-mb", type=float, default=6000.0, help="pyscf's max_memory")
    return run(ap.parse_args(argv))


if __name__ == "__main__":
    sys.exit(main())
