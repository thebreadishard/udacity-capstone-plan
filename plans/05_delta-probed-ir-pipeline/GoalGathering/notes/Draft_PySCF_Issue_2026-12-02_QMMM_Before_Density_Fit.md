# Draft: pyscf issue and pull request — point charges added before `density_fit()` lose their gradient

*Draft of 2 December 2026 (TASKS 367). Nothing is posted; the fix's branch is on the fork since 02 Dec, 09:08 (the user: 'Push
maar'), after a second independent review of the final commit ('may be pushed as it stands'); the user posts and answers
himself, under pyscf's AI policy, and decided on 2 Dec: an issue with the pull request at the same time, posted together
with the DF-MP2 gradient's pull request and the Krylov issue after his word. Records (scripts as `.py.txt`, logs):
`probes/results_m1/pyscf_dfmp2_pr_checks_2026-12-02/` — `qmmm_before_density_fit_repro`, `…_methods`,
`qmmm_hessian_probe`, and the independent reviewer's scripts in `review_qmmm_df/`. Run on pyscf master `307b0c86b`; the
RHF case also on release 2.14.0, same numbers. Searched on 2 Dec in pyscf's issues and pull requests ("qmmm density_fit",
"qmmm gradient", "mm_charge density fitting", "qmmm hessian"): nothing names any of it.*

---

## The issue

**Title:** QM/MM point charges added before `density_fit()` are silently dropped from the nuclear gradient

**Describe the bug**

The two orders of wrapping an SCF object with point charges and with density fitting give the same energy, but only one
gives the right gradient:

```python
mf_a = qmmm.add_mm_charges(scf.RHF(mol).density_fit(), coords, charges)   # QMMMDFRHF: gradient correct
mf_b = qmmm.add_mm_charges(scf.RHF(mol), coords, charges).density_fit()   # DFQMMMRHF: gradient wrong, no warning
```

For `mf_b` the class is `(_DFHF, QMMMRHF)`, so `_DFHF.nuc_grad_method` (`pyscf/df/df_jk.py`) is found first and returns
the plain density-fitted gradient object. `QMMMSCF.nuc_grad_method` (`pyscf/qmmm/itrf.py`), which adds the point charges'
contributions to the one-electron and to the nuclear part, is never called.

**To reproduce** (water, 6-31G, one charge of −0.1 e at (0.5, 0.6, 0.1) Å; analytic gradient against central differences
of the energy, step 1e-3 Å; the cation as a doublet for the open-shell methods; B3LYP for Kohn–Sham):

| method | `density_fit()` then charges (Eh/bohr) | charges then `density_fit()` (Eh/bohr) |
|---|---|---|
| RHF | 5.3e-7 | 4.4e-2 |
| UHF | 5.3e-7 | 4.0e-2 |
| ROHF | 5.3e-7 | 4.0e-2 |
| RKS | 1.7e-6 | 4.5e-2 |
| UKS | 3.8e-6 | 4.1e-2 |

The energies of the two orders are equal to all printed digits (RHF: −76.0081762987). Post-SCF gradients built on `mf_b`
inherit the error, since they take the one-electron derivative and the nuclear part from `mf.nuc_grad_method()` (MP2:
4.6e-2). The script is attached below.

**Expected behaviour**

The same gradient in both orders. The pull request linked below does that for `mf.density_fit()` called on a QM/MM
object, in the way `QMMMSCF.to_gpu` already works: undo the QM/MM wrapper, apply the transformation, wrap again.

**Related, not fixed by the pull request**

1. Other routes that still put a class in front of the QM/MM one and lose the charges' gradient the same way (errors of
   8.5e-2 Eh/bohr on the same molecule with a charge of −0.5 e): `qmmm(mf).newton().density_fit()`,
   `pyscf.df.df_jk.density_fit(qmmm_mf)` called directly, and `sgx.sgx_fit(qmmm_mf)`. A guard in `_DFHF.nuc_grad_method`
   like the one for solvent models ("Solvent must be applied after density fitting method") would turn these into
   errors; I can add it if wanted.
2. The periodic class `pyscf/qmmm/pbc/itrf.py::QMMMSCF` is a separate class with the same behaviour
   (`add_mm_charges(RKS).density_fit()` returns `DFQMMMRKS` with the plain gradient).
3. `mf.Hessian()` of a QM/MM SCF object returns the plain SCF Hessian in either order, with or without density
   fitting; it does not contain the charges (RHF, three columns against central differences of the QM/MM gradient:
   1.3e-1 Eh/bohr² with the charge, 1.7e-6 without). A refusal there is not as simple as it looks:
   `pyscf/grad/ukscasci.py` takes `make_h1` from `mc._scf.Hessian()`, and that gradient is correct with point charges.

**Environment**

pyscf master `307b0c86b` (2.15.0) and release 2.14.0; Linux (WSL 2), Python 3.12.

---

## The pull request

Branch `qmmm-density-fit-order` (WSL worktree `~/pyscf-wt-qmmmdf`, one commit `2957eef66` on master `307b0c86b`; on
`thebreadishard/pyscf`; GitHub's form: https://github.com/thebreadishard/pyscf/pull/new/qmmm-density-fit-order). 45 lines: `QMMMSCF.density_fit` in `pyscf/qmmm/itrf.py` (7 lines) and two tests in
`pyscf/qmmm/test/test_itrf.py`.

**Title:** qmmm: `density_fit()` on a QM/MM object keeps the MM charges in the nuclear gradients

**Summary**
`qmmm.add_mm_charges(mf, ...).density_fit()` returned a class with the density-fitting mixin in front of the QM/MM one, so
`nuc_grad_method()` gave the plain density-fitted gradient without the contributions of the MM charges (issue #…).
`QMMMSCF.density_fit` now applies density fitting to the underlying SCF method and wraps the result again, as
`QMMMSCF.to_gpu` does, so both orders give the same object.

**Motivation and context**
Fixes #… . The energy was right in both orders and nothing warned, so the wrong gradient was easy to miss: 4e-2 Eh/bohr
on water with one charge of −0.1 e, for RHF, UHF, ROHF, RKS and UKS alike.

**How has this been tested?**
- `pyscf/qmmm/test/test_itrf.py`: `test_density_fit` (energy and gradient equal in both orders, and one gradient
  component against central differences of the energy; without the fix the gradients differ and the component is off by
  0.84 Eh/bohr; this is the regression test) and `test_density_fit_kwargs` (`auxbasis`, `only_dfj` and the MM charges
  reach the new object; the object without density fitting is unchanged). The 12 tests of `pyscf/qmmm/test` pass.
- By hand, analytic gradient against central differences after the fix, charges then `density_fit()`: RHF 5.3e-7, UHF
  5.3e-7, ROHF 5.3e-7, RKS 1.7e-6, UKS 3.8e-6 Eh/bohr — the numbers of the other order. Also right after the fix:
  `.density_fit().newton()` and `.as_scanner().density_fit()`, which were wrong before.
- flake8 with the repository's configuration passes on `pyscf/qmmm/itrf.py`.

**Notes**
Not covered, see the issue: `newton().density_fit()`, `df_jk.density_fit(mf)` called directly, `sgx_fit`, the periodic
QM/MM class, and the Hessian. [The user's own wording of the AI note, as in #3687.]

**Checklist**
- [ ] I have read the CONTRIBUTING.md
- [ ] Changes and PR description checked against the PR review template
- [ ] CI and lint pass for the changed code

---

## How it was reviewed here

One independent review of the first version (2 Dec): it found that a refusal of `QMMMSCF.Hessian`, which that version
also had, breaks UKS-reference UCASCI gradients with MM charges (correct on master to 1.5e-7) — the refusal was taken
out and the Hessian is reported in the issue instead; it measured that the two orders are bit-identical after the fix,
that the original object is left intact, and which routes stay wrong. Its points on the tests (no assertion on a class
name; one behaviour per test) are applied. A second independent reviewer read the final commit: no must-fix; the
tests' margins hold at one and two threads; a wrong-order object built the old way is repaired by calling
`.density_fit()` on it; `test_density_fit_kwargs` passes without the fix too, so only `test_density_fit` is called
the regression test above.

## Before the user posts

1. Read the issue and the pull request text; his own wording of the AI note in both.
2. (done 2 Dec) `qmmm-density-fit-order` is on the fork.
3. Paste `qmmm_before_density_fit_methods.py.txt` (or the shorter RHF-only `…_repro.py.txt`) under "To reproduce".
4. Open the issue first, then the pull request with the issue's number in the two `#…` places.

## Found on the way, not in this issue (each wants its own look before anything is said upstream)

- `add_mm_charges(mf.newton())`: the SCF ignores the charges (the energy is the vacuum energy) while the gradient
  contains them.
- `qmmm_mf.to_ks()` and `.to_hf()` return plain objects without the charges; `.to_ghf()` then `kernel()` raises a
  `ValueError`.
