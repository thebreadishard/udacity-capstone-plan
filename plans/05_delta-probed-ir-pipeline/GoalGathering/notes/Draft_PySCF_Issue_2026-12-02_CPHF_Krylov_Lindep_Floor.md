# Draft: pyscf issue and pull request — `lib.krylov`'s restart does nothing for a small residual, so `cphf.solve` ends above its default tolerance

*Draft of 2 December 2026 (TASKS 341). Nothing is posted; the fix's branch `cphf-krylov-lindep-floor` is local (WSL
worktree `~/pyscf-wt-krylovfloor`, one commit `b7c92062f` on master `307b0c86b`), pushed to the fork 02 Dec, 10:29 on his
'Ja, push' (https://github.com/thebreadishard/pyscf/pull/new/cphf-krylov-lindep-floor). The user posts and answers
himself, under pyscf's AI policy; he decided on 2 Dec to build the fix first and to post the three subjects (this one, the
DF-MP2 gradient, the QM/MM `density_fit`) together after his word. Records:
`probes/results_m1/pyscf_dfmp2_pr_checks_2026-12-02/` — `zvector_lindep_water.*`, `krylov_floor_cases.py.txt`,
`krylov_floor_synthetic.py.txt`, and the three reviewers' scripts and sweep outputs in `review_krylov/`, `review_krylov2/`,
`review_krylov3/`. Searched in pyscf's issues on 27 Nov and 2 Dec: none names the warning.*

---

## The issue

**Title:** `cphf.solve` ends above its default tolerance: `lib.krylov`'s restart is stopped by `lindep` when the residual is small

**Describe the bug**

Since #3384 `lib.krylov` checks the true residual after the iteration and warns when it is above the tolerance. With the
default tolerance of `cphf.solve` (1e-9) the warning appears on every MP2 gradient we run, from water to naphthalene:

```
WARN: Krylov solver reached subspace convergence but true residual |aop(x)+x-b| = 1.293e-08 exceeds requested tolerance 1.0e-09. The solution may be inaccurate.
```

Two things combine:

1. `pyscf/scf/cphf.py` and `ucphf.py` pass `lindep = max(tol**2, numpy.finfo(dtype).eps)` to `lib.krylov`, and
   `lib.krylov` ends its iteration when the squared norm of the next trial vector is below `lindep`
   (`if max_innerprod < lindep: ... break`). With machine epsilon that is a vector norm of 1.5e-8, above any tolerance
   smaller than that.
2. The restart of #3384 is meant for exactly this ("when the subspace becomes linearly dependent before the residual
   reaches `tol`, the solve is restarted from the current residual"), but the restarted solve starts from a right-hand
   side of norm about 1e-8 and meets the same absolute thresholds at once: it ends after one or two applications of the
   operator and changes nothing. On a 12-dimensional symmetric test problem a single right-hand side ends at an error of
   5.45e-9 with `restart=0` and with `restart=1` alike, for `tol` 1e-9, 1e-10 and 1e-12.

Lowering the floor in `cphf` is not the fix: with `eps**2` the solver reaches the tolerance on these cases, but vectors
of rounding noise enter the subspace when the Krylov space has closed, and multi-right-hand-side solves that return on
master then raise (we tried it; 102 of 1344 synthetic cases at `tol=1e-9`).

**To reproduce**

The z-vector solve of the MP2 gradient of water (`pyscf/grad/mp2.py::_response_dm1` calls `cphf.solve(fvind, mo_energy,
mo_occ, Xvo, max_cycle=30)`), SCF converged to `conv_tol=1e-12`, `conv_tol_grad=1e-9`; the residual is measured outside
the solver as `|aop(x) + x - b|`:

| case (water) | residual on master | with the pull request |
|---|---|---|
| RHF MP2 gradient, cc-pVDZ | 1.2e-8 | 4.7e-10 |
| UHF MP2 gradient of the cation, cc-pVDZ | 7.5e-9 | 1.1e-9 |
| RHF polarizability, 3 right-hand sides, cc-pVDZ | 6.3e-9 (53 applications) | 6.6e-10 (31 applications) |
| RHF and UHF Hessian (they ask for 3e-8) | 1.6e-8, 2.7e-8 | unchanged |
| RHF MP2 gradient, naphthalene, 6-31G* (156 functions) | 8.2e-9 (12 applications) | 8.6e-10 (14) |
| RHF MP2 gradient, benzene, aug-cc-pVDZ (192 functions) | 5.9e-9 (9 applications) | 1.8e-10 (11) |

The gradient itself moves little (1e-9 to 5e-9 Eh/bohr on water and naphthalene), so this is about the solver keeping
its contract and about a warning on correct default runs. The script is attached below.

**Environment**

pyscf master `307b0c86b` (2.15.0); Linux (WSL 2), Python 3.12.

---

## The pull request

**Title:** lib.krylov: a restart from a small residual is no longer stopped by lindep

**Summary**
`lib.krylov` restarts from the current residual when the first subspace build ends above `tol` (#3384). For a residual
whose squared norm is below `lindep` — the usual case in `cphf.solve`, which passes `lindep = max(tol**2, eps)` — the
restarted solve was stopped by `lindep` immediately and returned the same solution. This PR makes the restart act on the
residual scaled to unit norm, so that `lindep` keeps its meaning relative to the right-hand side of the restarted
problem. Three smaller changes in the per-root fallback (`_per_rhs_refine`) come with it, each needed once restarts and
fallbacks really run:

- the first trial direction of a root is tested for linear dependency relative to that root's residual;
- a singular projected system (`numpy.linalg.LinAlgError`) leaves the root to the fresh single-RHS solve at the end of
  the function instead of propagating;
- `innerprod` is cut to the number of trial vectors: after `max_cycle` was reached in the shared build it was longer
  than `xs` and the fallback raised `ValueError: operands could not be broadcast together`.

A private keyword `_scale` carries the scale of a restarted solve, so that its warnings report the residual and the
tolerance of the original problem. (Passing `lindep*r_norm**2` to an unscaled restart is equivalent for one restart and
needs no keyword; with nested restarts it multiplies the factors, which is why the scale is carried instead. I am happy
to change this if another form is preferred.)

**Motivation and context**
Fixes #… . Related: #3384 (the restart and the per-root fallback), #3549 (the overlap of the trial vectors in the
projected system).

**How has this been tested?**
- `pyscf/lib/test/test_linalg_helper.py`: new `test_krylov_restart_small_residual` (the 12-dimensional case above:
  error 5.45e-9 with `restart=0`, 4.2e-11 with one restart at `tol=1e-10`), `test_krylov_restart_with_x0` (4 right-hand
  sides with an initial guess; master ends at 6 × tol), `test_krylov_fallback_after_max_cycle` (ValueError on master),
  `test_krylov_fallback_dependent_trial_vectors` (LinAlgError on master with our BLAS; elsewhere the residual assertion
  still holds). `pyscf/scf/test/test_cphf.py`: `test_rhf_single_rhs_restart`, the same small problem through
  `cphf.solve`. All six new or changed tests fail on master and pass with the change, with the same values at 1 and
  4 threads.
- Changed: `test_krylov_restart_recovers` now uses `max_cycle=20` (was 12) and asserts the residual below `tol` (was
  below 1e-6). On master the last restart of that test is stopped by `lindep` at 2.5e-7 for any number of restarts,
  which is why the assertion had to be loose; with the scaled restart it converges (3.4e-9 against `tol=1e-8`).
  At the old setting (`max_cycle=12`, `restart=3`) the restarts now run out of cycles at 1.6e-8 and the solver
  raises, see 'Behaviour changes'.
- A synthetic sweep through `cphf.solve` and `ucphf.solve` (6720 cases: symmetric, non-symmetric, ill-conditioned and
  clustered operators; single, nearly dependent, duplicated, zero and differently scaled right-hand sides; n = 12, 60,
  180; `tol` 1e-8 to 1e-14): cases within tolerance 3222 → 5612; exceptions 512 (388 ValueError, 104 RuntimeError, 20
  LinAlgError) → 182, all of them `RuntimeError: Krylov solver failed to converge` on problems that are not converged;
  no case raises that returned on master.
- Small molecules scanned toward an RHF instability (stretched N2, twisted ethylene, H4, H6, C2, CO; STO-3G to 6-31G),
  solves above tolerance at `tol=1e-9`:

  | solves above tol | master | this PR | with `restart=2` | with `restart=3` |
  |---|---|---|---|---|
  | dipole, 3 right-hand sides (246) | 52 | 0 | | |
  | dipole, single right-hand side (210) | 119 | 42 | 8 | 5 |
  | RHF MP2-gradient z-vector (123) | 68 | 15 | 1 | 1 |
  | UHF MP2-gradient z-vector (10) | 10 | 10 | 1 | 0 |

- Passing with the change, each file run separately: `lib/test/test_linalg_helper.py`, `scf/test/test_cphf.py`,
  `pbc/scf/test/test_cphf.py`, `grad/test/test_mp2.py`, `test_ump2.py`, `test_ccsd.py`, `test_casci.py`,
  `test_tdrhf_grad.py`, `hessian/test/test_rhf.py`, `test_uhf.py`, `test_rks.py`, `mp/test/test_dfmp2_native.py`.
  Also `grad/test/test_uccsd_t.py`, `test_ucasci.py`, `test_tduhf_grad.py`, `hessian/test/test_uhf.py` and
  `solvent/test/test_ddcosmo_tdscf_grad.py`.
- The warning in pyscf's own tests (`pytest -s`): `grad/test/test_mp2.py` 13 → 3, `test_ump2.py` 3 → 0,
  `test_casci.py` 12 → 1, `test_ccsd.py` 9 → 1, `test_uccsd_t.py` 8 → 5, `pbc/scf/test/test_cphf.py` 4 → 0; the ones
  left are at 1.03 to 1.97 × tol (2.9 to 17 × tol on master). The "Falling back to per-root solve" lines of the
  Hessian tests are unchanged.
- The periodic solver `pyscf/pbc/scf/cphf.py` (it passes no `lindep`, so the default 1e-13 ends its first build at
  about 3e-7), on the four synthetic problems of its test file: residual above `tol` in all eight solves on master
  (7e-9 to 2.4e-7 at `tol` 1e-9 and 1e-12), within `tol` in all eight with this PR, with 0 to 3 more applications.
- flake8 with the repository's configuration passes on `pyscf/lib/linalg_helper.py`.

**Behaviour changes, intended**
- The restart now does work: about 10 % more applications of the operator on the molecular single-RHS solves (1468 →
  1622 dipole, 670 → 739 z-vector), 34 % on the synthetic sweep (which includes cases that crashed before).
- This PR reduces the residual; it does not guarantee `tol`. With the default `restart=1` the restarted solve stops on
  the norm of its trial vector, which can underestimate the true residual by up to about a factor of two: the 15 RHF
  z-vector solves still above tolerance are at 1.06 to 4.15 × tol (median 1.15), the UHF ones at 1.1 to 28 × tol (6 to
  101 × tol on master), and the warning is still printed for them. `restart=2` as the default would close most of the
  rest at a few per cent more applications (table above); I left the default alone because a restart can also make the
  residual larger on ill-conditioned problems (146 sweep cases, all on an operator with one eigenvalue of 1e-4, most at
  `tol=1e-12`; the error against the direct solution is worse in 4 of them), so it deserves its own decision.
- A warning can become an exception: a restarted solve that master ended above `tol` with a warning (stopped by
  `lindep` after one cycle) can now run to `max_cycle` and raise `RuntimeError: Krylov solver failed to converge`, as an
  unrestarted solve already does. On slowly converging synthetic operators (spectral radius 0.5 to 0.995) this happens
  in 588 of 9216 cases, 61 of them at `max_cycle` 30 or 50 with `tol` 1e-9 or 1e-10; in all 588 the solution is above
  `tol`. None in 763 molecular solves.
- `ValueError` and `LinAlgError` from the per-root fallback become a result or the `RuntimeError` above.
- Warnings of a restarted solve report the residual and tolerance of the original problem.

**Not covered**
The relative test of the first fallback direction has no test of its own. It matters when the right-hand sides are
small: on the problem of `test_krylov_near_dependent_roots` with `b` scaled by 1e-7 and `tol` by the same factor it
halves the applications and keeps the residual within `tol` where the absolute test ends at 11 × tol; on molecules
it turns 15 of 246 three-RHS solves at `max_cycle=20` from above to below tolerance. A test at such a small scale
seemed artificial; I can add it if wanted. Warnings are not gone everywhere, see above.

**Notes**
[The user's own wording of the AI note, as in #3687.]

**Checklist**
- [ ] I have read the CONTRIBUTING.md
- [ ] Changes and PR description checked against the PR review template
- [ ] CI and lint pass for the changed code

---

## How it was built and reviewed here (2 Dec)

Three versions, three independent reviews. (1) Lowering `cphf`'s floor to `eps**2`: rejected — it raised on multi-RHS
problems where master returned, and the reviewer traced the real cause to the restart. (2) The scaled restart and the
relative first direction: two must-fix points — new `LinAlgError`s from the per-root solve, and warnings in scaled
numbers. (3) This version: every listed test passes, the sweep's numbers were reproduced record for record by the
reviewer, 'safe to commit and push'; its must-fix for the pull request — a test that really reaches the guarded solve —
is applied (the test's problem now has clusters of 5, 5 and 2 eigenvalues; LinAlgError on master, caught once here,
residual 0.002 × tol), as are the test with `x0` and the statements under 'Behaviour changes'. (4) A fourth reviewer
read the pushed commit (02 Dec): 'ready for a human to open a pull request from', no must-fix; each hunk reverted
in memory fails exactly its own test, except the relative first direction (no test, see 'Not covered'); sixteen
downstream test files pass; the two larger molecules and the periodic solver above are its measurements. Its remarks
a maintainer may repeat: the underscore keyword `_scale` on a public function has no precedent in `pyscf/lib` or
`pyscf/scf` (a private helper would be the alternative); the guarded branch is reached through an exact zero pivot,
so on another BLAS that test may pass without entering it; two of the new tests assert `< tol` where the
neighbours use `10 * tol` (worst 0.95 and 0.997 × tol over 200 seeds, none failing).

## Before the user posts

1. Read both texts; his own wording of the AI note in both.
2. (done 2 Dec) `cphf-krylov-lindep-floor` is on the fork.
3. Paste `krylov_floor_cases.py.txt` (or a shortened form) under "To reproduce".
4. Open the issue first, then the pull request with the issue's number.
5. (decided 02 Dec, 10:42) The offer of `restart=2` stays in the text.
6. The order he agreed to for the three subjects: this issue, then this pull request; the QM/MM issue, then its pull
   request; last the DF-MP2 gradient's pull request, with this issue's and this pull request's numbers in its
   sentence on the Krylov warning. He reads all three texts before posting.
