"""How far the DF-MP2 gradient moves with the SCF's convergence, at one displaced geometry of a row plan (TASKS 324).

The gradient of pyscf_rows.py at a ladder of SCF thresholds, each against the tightest one, in Eh/bohr. It is the measurement
behind pyscf_rows.ROWS_SCF (27 Nov 2026). The reference is the tightest rung, not an independent truth: on naphthalene the
rungs at 1e-8 and 3e-9 both sit about 3e-10 from it, a floor from something else. The first rung differs from the others in
both thresholds (energy 1e-12 with pyscf's default gradient rule; then energy 1e-10 with an explicit gradient threshold).
An existing record is refused.

    python scf_tightness_gradient.py <row file.npz> <corpus geometry.json> <displacement k> <out.json>

Runs in WSL with the draft's worktree first on PYTHONPATH; pyscf's log goes to pyscf.log beside the record.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from dfmp2_rows import Fitting, plan_from_like
from draft_env import require_draft
from library_log import PYSCF_LOG_NAME
from pyscf_rows import ROWS_SCF, Machine, ScfTolerance, gradient, refuse_other_level

# From the setting the rows had until 27 Nov (energy alone) to the tightest; the last one is the reference.
LADDER = (ScfTolerance(1e-12, None), ROWS_SCF, ScfTolerance(1e-10, 3e-9), ScfTolerance(1e-10, 1e-9))
MAX_MEMORY_MB = 6000.0


def main(argv: list[str]) -> int:
    if len(argv) != 4:
        raise SystemExit("scf_tightness_gradient.py <row file.npz> <corpus geometry.json> <displacement k> <out.json>")
    draft = require_draft()
    plan, k, out = plan_from_like(argv[0], argv[1]), int(argv[2]), Path(argv[3])
    if out.exists():
        raise SystemExit(f"{out} exists: a record is not overwritten, give another name")
    if len({t.text() for t in LADDER}) != len(LADDER):
        raise SystemExit("two rungs of the ladder are the same setting")
    if not 0 <= k < plan.coords_bohr.size:
        raise SystemExit(f"displacement {k}: the molecule has {plan.coords_bohr.size} coordinates")
    x = plan.coords_bohr.ravel().copy()
    x[k] += plan.step
    fitting = Fitting.named_after(plan.basis)
    refuse_other_level(argv[0], fitting)
    with open(out.with_name(PYSCF_LOG_NAME), "a", encoding="utf-8") as log:
        found = {t.text(): gradient(plan, fitting, x, Machine(MAX_MEMORY_MB, log), t) for t in LADDER}
    reference = LADDER[-1].text()
    difference = {name: float(np.abs(g - found[reference]).max()) for name, g in found.items()}
    for name, value in difference.items():
        print(f"{name} against {reference}: max |difference| {value:.2e} Eh/bohr", flush=True)
    record = {"like": argv[0], "geometry": argv[1], "fitting": [fitting.scf, fitting.mp2], "frozen": plan.frozen,
              "basis": plan.basis, "displacement": k, "step_bohr": plan.step, "pyscf": draft.version,
              "draft_commit": draft.commit, "reference": reference, "max_abs_difference_eh_per_bohr": difference}
    tmp = out.with_name(out.name + ".tmp")
    tmp.write_text(json.dumps(record, indent=1), encoding="utf-8")
    os.replace(tmp, out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
