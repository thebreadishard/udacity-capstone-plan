# Draft: pyscf issue — `cphf.solve` cannot reach its default tolerance: the `lindep` it passes to `lib.krylov` ends the iteration at 1.5e-8

*Draft of 2 December 2026 (TASKS 341). Nothing is posted; the user posts and answers himself, under pyscf's AI policy; he
decided on 27 Nov to wait with this until the DF-MP2 gradient's pull request is open, and on 2 Dec to post the three
subjects together after his word. Records: `probes/results_m1/pyscf_dfmp2_pr_checks_2026-12-02/zvector_lindep_water.json`
and `.py.txt` (water, today), TASKS 341 (naphthalene and pyridine, 27–29 Nov). Searched in pyscf's issues on 27 Nov and
2 Dec: none names the warning.*

---

**Title:** `cphf.solve`: the `lindep` passed to `lib.krylov` stops the solver at a residual of about 1e-8, above the default `tol=1e-9`

**Describe the bug**

Since #3384 `lib.krylov` checks the true residual after the iteration and warns when it is above the tolerance. With the
default tolerance of `cphf.solve` this warning appears on every MP2 gradient we run, from water to naphthalene:

```
WARN: Krylov solver reached subspace convergence but true residual |aop(x)+x-b| = 1.293e-08 exceeds requested tolerance 1.0e-09. The solution may be inaccurate.
```

The cause is in `pyscf/scf/cphf.py` (`solve_nos1`, and the same line in `solve_withs1` and in `ucphf.py`):

```python
lindep = max(tol**2, numpy.finfo(mo1base.real.dtype).eps)
mo1 = lib.krylov(vind_vo, mo1base.reshape(-1, nvir*nocc),
                 tol=tol, max_cycle=max_cycle, lindep=lindep, ...)
```

`lib.krylov` ends its iteration when the squared norm of the next trial vector is below `lindep`
(`if max_innerprod < lindep: ... break`), before it tests `max_innerprod < tol**2`. With `tol = 1e-9`, `tol**2` is 1e-18,
so `lindep` is machine epsilon, 2.2e-16, and the iteration ends once a trial vector's norm is below 1.5e-8 — whatever
tolerance was asked. Any `tol` below 1.5e-8 is therefore out of reach, and raising `max_cycle` or the number of restarts
does not help (the restart ends after one vector for the same reason).

**To reproduce**

The MP2 gradient of water (`pyscf/grad/mp2.py::_response_dm1` calls `cphf.solve(fvind, mo_energy, mo_occ, Xvo,
max_cycle=30)`); SCF converged to `conv_tol=1e-12`, `conv_tol_grad=1e-9`. The residual is measured outside the solver as
`|aop(x) + x - b|`; "floor removed" is the same call with `lindep=1e-30` handed to `lib.krylov`:

| case | residual as is | operator applications | residual, floor removed | applications | gradient moves by (Eh/bohr) |
|---|---|---|---|---|---|
| MP2, 6-31G | 1.294e-8 | 8 | 1.508e-10 | 10 | 1.9e-9 |
| DF-MP2, 6-31G | 1.293e-8 | 8 | 1.508e-10 | 10 | 1.9e-9 |
| MP2, cc-pVTZ | 1.306e-8 | 10 | 5.803e-10 | 11 | 1.0e-9 |
| DF-MP2, cc-pVTZ | 1.300e-8 | 10 | 5.681e-10 | 11 | 1.0e-9 |

(The DF-MP2 rows use the gradient of the pull request "Analytic nuclear gradients for DF-MP2", which calls the same
`_response_dm1`.) On naphthalene in cc-pVDZ the conventional MP2 gradient gives 9.968e-9 as is and 5.1e-10 with the floor
removed, in 13 vectors; the gradient moves by 5.5e-9 Eh/bohr at most.

**Expected behaviour**

A solve that ends at the tolerance it was given, at the cost of one to three more applications of the operator; no
warning on a default run.

**Possible fixes** (I can open a pull request for whichever is preferred)

1. In `cphf.py`/`ucphf.py`: do not floor `lindep` at machine epsilon — pass `tol**2`, or leave `lindep` at
   `lib.krylov`'s default (1e-13 is larger still, so that alone would not do).
2. In `lib.krylov`: make the linear-dependence stop relative to the norm of the right-hand side, or test `tol**2` before
   `lindep`, so that a caller's tolerance below `sqrt(lindep)` is honoured.

The effect on results is small (gradients move by 1e-9 to 5e-9 Eh/bohr in the cases above), so this is about the solver
keeping its contract and about a warning that now appears on correct default runs. 22 places in pyscf outside its tests
call `cphf.solve` or `ucphf.solve`.

**Environment**

pyscf master `307b0c86b` (2.15.0); Linux (WSL 2), Python 3.12.

**Not checked**

`solve_withs1` and the unrestricted solver numerically (they carry the same `lindep` line); how the floor's effect grows
with molecule size beyond naphthalene; whether a smaller `lindep` can make the projected system ill-conditioned in
cases where trial vectors do become linearly dependent (the eigenvalue cut added in #3549 uses the same `lindep`).

---

## Before the user posts

1. Paste the script (`zvector_lindep_water.py.txt`, 70 lines) under "To reproduce", or a shortened form of it.
2. His own wording of the AI note.
3. Decide whether a pull request goes with it. A fix touches a solver that 22 call sites share, so it needs more than
   the two-line change: tests on `solve_nos1`, `solve_withs1` and `ucphf`, and a look at the last "Not checked" point.
   Not built yet (TASKS 341).
