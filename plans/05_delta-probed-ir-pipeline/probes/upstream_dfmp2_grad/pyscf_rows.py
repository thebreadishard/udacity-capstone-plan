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
    python pyscf_rows.py --geometry <geometry.json> --basis <name> --out <rows.npz> …     # no psi4 file: the plan is made here

A basis pyscf does not ship (ano-pVQZ) comes from a file in NWChem format (--basis-file), read per element as
pyscf_grad.py reads it, and then has no fitting sets of its own name: --df-basis-scf and --df-basis-mp2 name them, both
or neither (psi4's lane does the same: probes/dfmp2_lane.sh's FIT_SCF and FIT_MP2). With --geometry the rows are the
geometry's symmetry-unique displacements, planned by dfmp2_rows.plan_from_geometry — the same plan psi4's route makes.

The gradient call is the draft's own (`DFMP2(mf).nuc_grad_method().kernel()`), made the same way in the draft's
pyscf/df/test/test_df_mp2_grad.py and in upstream's pyscf/df/test/test_df_ccsd_grad.py for CCSD.
"""
from __future__ import annotations

import argparse
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import TextIO

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from dfmp2_rows import (
    Fitting,
    RowsPlan,
    central_row,
    method_parts,
    plan_from_geometry,
    plan_from_like,
    rows_to_run,
    save_rows,
    stored_rows,
)
from draft_env import ROWS_SCF, Draft, ScfTolerance, converge, file_basis, file_mark, require_draft
from library_log import HEARTBEAT_LEVEL, MAX_LEVEL, PYSCF_LOG_NAME, pyscf_mole


@dataclass(frozen=True)
class Machine:
    """This run's share of the machine, and where pyscf's own log goes and at which level."""
    max_memory_mb: float
    log: TextIO
    log_level: int = HEARTBEAT_LEVEL


def method_text(draft: Draft, plan: RowsPlan, fitting: Fitting, tolerance: ScfTolerance, basis_mark: str | None = None) -> str:
    """Return what made the rows, as the file keeps it; the draft's commit, the SCF's thresholds and the mark of a basis
    file are part of it, so rows of two commits, two convergence settings or two basis files never share a file."""
    file_part = "" if basis_mark is None else f", basis file {basis_mark}"
    return (f"DF-MP2 pyscf {draft.version} draft {draft.commit} ({fitting.scf} / {fitting.mp2}, frozen {plan.frozen}, "
            f"{tolerance.text()}{file_part})")


def refuse_other_level(like_path: str, fitting: Fitting) -> None:
    """Refuse a plan file whose rows are not of a neutral closed shell in the fitting sets this script uses."""
    with np.load(like_path) as z:
        state = (int(z["charge"]) if "charge" in z.files else 0, int(z["multiplicity"]) if "multiplicity" in z.files else 1)
        level = method_parts(str(z["method"]))[2] if "method" in z.files else ""
    if state != (0, 1):
        raise SystemExit(f"{like_path} is of charge {state[0]}, multiplicity {state[1]}; this script runs neutral closed shells only")
    if not level.startswith(f"({fitting.scf} / {fitting.mp2},"):
        raise SystemExit(f"{like_path} was made at '{level}'; this script fits in {fitting.scf} / {fitting.mp2}")


def gradient(plan: RowsPlan, fitting: Fitting, coords_bohr: np.ndarray, machine: Machine, tolerance: ScfTolerance,
             basis: dict[str, list] | None = None) -> np.ndarray:
    """Return the draft's analytic DF-MP2 gradient at these coordinates, flattened, in Eh/bohr; in `basis` (draft_env.file_basis)
    when given, else in the basis the plan names."""
    from pyscf import df, mp, scf

    mol = pyscf_mole(machine.log, machine.log_level, atom=list(zip(plan.symbols, coords_bohr.reshape(-1, 3), strict=True)),
                     basis=plan.basis if basis is None else basis,
                     unit="Bohr", cart=plan.cart, max_memory=machine.max_memory_mb)
    mf = scf.RHF(mol).density_fit(auxbasis=fitting.scf)
    converge(mf, tolerance)
    pt = mp.dfmp2.DFMP2(mf, frozen=plan.frozen)
    pt.with_df = df.DF(mol, auxbasis=fitting.mp2)
    pt.kernel()
    return np.asarray(pt.nuc_grad_method().kernel(), float).ravel()


def refuse_bad_arguments(a: argparse.Namespace) -> None:
    """Refuse options that do not combine, before pyscf is imported or a file is read."""
    if (a.like is None) == (a.geometry is None):
        raise SystemExit("give the plan once: --like with --symbols-from, or --geometry with --basis")
    if a.like is not None and (a.symbols_from is None or a.basis is not None):
        raise SystemExit("--like takes --symbols-from and its file's own basis; --basis belongs to --geometry")
    if a.geometry is not None and (a.basis is None or a.symbols_from is not None):
        raise SystemExit("--geometry takes --basis; --symbols-from belongs to --like")
    if (a.df_basis_scf is None) != (a.df_basis_mp2 is None):
        raise SystemExit("name both fitting sets (--df-basis-scf and --df-basis-mp2) or neither")
    if a.basis_file is not None and a.df_basis_scf is None:
        raise SystemExit("a basis from a file has no fitting sets of its name: give --df-basis-scf and --df-basis-mp2")
    if not HEARTBEAT_LEVEL <= a.pyscf_log_level <= MAX_LEVEL:
        # below the heartbeat level the stages after the SCF print nothing: a stuck run cannot be told from a slow one
        raise SystemExit(f"--pyscf-log-level takes {HEARTBEAT_LEVEL} to {MAX_LEVEL}, not {a.pyscf_log_level}")
    if a.basis_file is not None and not Path(a.basis_file).is_file():
        raise SystemExit(f"no basis file {a.basis_file}")


def run(a: argparse.Namespace) -> int:
    """Compute the plan's rows not yet in the file, saving after each."""
    refuse_bad_arguments(a)
    draft = require_draft()
    plan = plan_from_like(a.like, a.symbols_from) if a.like is not None else plan_from_geometry(a.geometry, a.basis)
    fitting = Fitting.named_after(plan.basis, a.df_basis_scf, a.df_basis_mp2)
    if a.like is not None:
        refuse_other_level(a.like, fitting)
    basis = file_basis(a.basis_file, plan.symbols) if a.basis_file is not None else None
    method = method_text(draft, plan, fitting, ROWS_SCF, file_mark(a.basis_file) if a.basis_file is not None else None)
    out = Path(a.out)
    # dfmp2_rows' own reader: with no ' psi4 ' in the text it compares the whole method text, commit included.
    rows = stored_rows(out, plan, method)
    todo = rows_to_run(plan.ks, a.only_row)
    print(f"[{time.strftime('%H:%M:%S')}] {len(todo)} rows of {plan.source} at {plan.basis} "
          f"({'its file ' + a.basis_file if a.basis_file else 'pyscf\'s own'}; {fitting.scf} / {fitting.mp2}), {len(rows)} already done; "
          f"pyscf {draft.version} at {draft.root}, commit {draft.commit}, log level {a.pyscf_log_level}", flush=True)
    with open(out.with_name(PYSCF_LOG_NAME), "a", encoding="utf-8") as log:
        machine = Machine(a.max_memory_mb, log, a.pyscf_log_level)
        for k in todo:
            if k in rows:
                continue
            t0 = time.time()
            g = []
            for sign in (+1, -1):
                x = plan.coords_bohr.ravel().copy()
                x[k] += sign * plan.step
                g.append(gradient(plan, fitting, x, machine, ROWS_SCF, basis))
            rows[k] = central_row(g[0], g[1], plan.step)
            save_rows(out, plan, rows, method)
            print(f"[{time.strftime('%H:%M:%S')}] df-mp2 pyscf {plan.basis} k={k}: H_kk {rows[k][k]:+.6f} ({time.time() - t0:.0f} s)",
                  flush=True)
    if set(plan.ks) - set(rows):
        print(f"=== PYSCF ROWS PARTIAL {out} ({len(rows)} of {len(plan.ks)} rows; --only-row)", flush=True)
    else:
        print(f"=== PYSCF ROWS DONE {out} ({len(rows)} rows)", flush=True)
    return 0


def parser() -> argparse.ArgumentParser:
    """Return the command line's parser."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--like", help="a row file of probes/dfmp2_rows.py whose plan is copied")
    ap.add_argument("--symbols-from", help="with --like: the molecule's corpus geometry.json")
    ap.add_argument("--geometry", help="instead of --like: a geometry.json whose symmetry-unique displacements are the plan")
    ap.add_argument("--basis", help="with --geometry: the orbital basis's name")
    ap.add_argument("--basis-file", help="the orbital basis in NWChem format, for a basis pyscf does not ship")
    ap.add_argument("--df-basis-scf", help="the SCF's fitting set instead of <basis>-jkfit")
    ap.add_argument("--df-basis-mp2", help="the MP2 fitting set instead of <basis>-ri")
    ap.add_argument("--out", required=True)
    ap.add_argument("--only-row", type=int, action="append", help="compute this displacement of the plan only; repeatable")
    ap.add_argument("--max-memory-mb", type=float, default=6000.0, help="pyscf's max_memory")
    ap.add_argument("--pyscf-log-level", type=int, default=HEARTBEAT_LEVEL,
                    help="pyscf's verbose for its own log; 6 adds the gradient's timer of every stage")
    return ap


def main(argv: list[str] | None = None) -> int:
    return run(parser().parse_args(argv))


if __name__ == "__main__":
    sys.exit(main())
