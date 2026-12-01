# Draft: pull request text for the DF-MP2 analytic gradient (pyscf)

**Status on 1 December 2026, 19:5x — pushed to the fork, not posted.** Pull request 3687 was merged into pyscf's master (`2518da9aa`). The branch `df-mp2-grad-v2` was rebased onto master `307b0c86b` and now holds the gradient commit alone, `923285edc` (author and message as before; the eight files of the change are byte-for-byte those of `ffaec2595`, which is kept locally as branch `df-mp2-grad-v2-at-ffaec2595` because our row files name it). On the rebased commit, with the compiled libraries rebuilt: `pyscf/df/test/test_df_mp2_grad.py`, `pyscf/mp/test/test_dfmp2.py` and `pyscf/grad/test/test_mp2.py` — 33 passed; upstream's two ruff jobs (`--config .ruff.toml`, and `--select NPY --ignore NPY002`) pass on the changed files; flake8 was not rerun (it is installed in none of our environments). Pushed on the user's word of 1 Dec to `thebreadishard/pyscf`, branch `df-mp2-grad-v2`; GitHub's form: https://github.com/thebreadishard/pyscf/pull/new/df-mp2-grad-v2. **For the text below:** it is no longer stacked — the sentences that say it builds on or depends on #3687 go (the paragraph that opens the description, and step 5 of the list); the first **[check]** is resolved (12 tests in the new file, the list as written); the other two — the AI-policy wording and whether the Krylov warning is mentioned here or in an issue of its own (TASKS 341) — are the user's.


*Draft of 29 November 2026 (TASKS 340, 322). Nothing is pushed or posted: the branch `df-mp2-grad-v2` (WSL worktree
`~/pyscf-wt-dfmp2grad2`, commit ffaec2595648) goes to the fork only on the user's word "push", and the user opens the pull
request and answers its reviewers. The branch stands on pull request 3687 (approved 28 Nov, open): one commit behind
upstream's master of 29 Nov and it merges cleanly (`git merge-tree`, no conflict). Lines marked **[check]** hold a number or
a statement to confirm against a fresh run before posting.*

**Title:** Analytic nuclear gradients for DF-MP2

---

**Summary**
Analytic nuclear gradients for restricted DF-MP2, in `pyscf/df/grad/mp2.py`. `DFMP2.nuc_grad_method()` raised
`NotImplementedError`; with this PR it returns the new `Gradients` object, and `mp.MP2(mf.density_fit()).nuc_grad_method()`
does too. The implementation follows `pyscf/grad/mp2.py`, with the four-index ERI derivatives replaced by the derivatives
of the three-index integrals and of the fitting metric, as `pyscf/df/grad/ccsd.py` does for CCSD. The two-particle density
is kept in its three-index form and contracted one block of auxiliary functions at a time.

**Motivation and context**
No issue exists; this is a missing feature. We compute harmonic force fields by finite differences of MP2 gradients in
quadruple-zeta basis sets, where the conventional MP2 gradient is out of reach and DF-MP2 is the usual choice. This PR
builds on #3687 (the DF-MP2 scanner's stale `mo_energy`), which the gradient scanner needs; it should be merged after it.

What is covered: RHF reference, frozen orbitals, a fitting basis for the correlation energy that differs from the SCF's
(`pt.with_df`), a density-fitted or a conventional SCF reference, `only_dfj`, the auxiliary-basis response on or off, and
the scanner. Not covered: DF-UMP2 and DF-GMP2 (`nuc_grad_method` raises `NotImplementedError` there, with a test).

One change outside the new module: `pyscf/grad/mp2.py` now warns when it is called on a density-fitted reference, because it
contracts with the exact four-index derivatives and its result is then not the derivative of the density-fitted energy.

**How has this been tested?**
- Test files (new, changed, or exercised): new `pyscf/df/test/test_df_mp2_grad.py`, 12 tests. The gradient is compared with
  central differences of the energy (water without symmetry, 6-31G, step 1e-3 bohr) to 6 places for: the plain case, frozen
  core and virtual orbitals, a separate RI basis, a conventional SCF reference, `only_dfj`, small auxiliary blocks, and the
  auxiliary response switched off; plus the scanner at a second geometry, the J/K derivative against `get_jk`, and the
  refusals (non-canonical reference, DF-UMP2). **[check]** the count and the list against the file at the commit that is
  pushed; `pyscf/mp/test/test_dfmp2.py` and `pyscf/grad/test/test_mp2.py` rerun on that commit.
- Against another program: full Hessians by central differences of this gradient and of psi4 1.11's DF-MP2 gradient, same
  geometry, same orbital and fitting basis sets, frozen core. Largest difference of a harmonic frequency: pyridine
  0.023 cm⁻¹, thiazole 0.001 cm⁻¹, furan 0.005 cm⁻¹ (ano-pVQZ with cc-pVQZ-JKFIT / cc-pVQZ-RI) and furan 0.004 cm⁻¹
  (cc-pVTZ).
- Timing, stated for what it is: on the same 4 threads of one machine, furan's 15 Hessian rows in cc-pVTZ took 172 s with
  this code and 172 s with psi4 — the two are equally fast there. In the generally contracted ano-pVQZ basis a gradient took
  105 s against 412 s; that factor comes from libcint's handling of general contraction (Sun, J. Comput. Chem. 36, 1664
  (2015), table 5, shows the same for plain ERIs), not from this gradient's algorithm. Peak memory: 2.3 GB for thiazole
  (369 functions), 9.7 GB for indole (about 705 functions) with `max_memory` 14000.
- The stages are timed with `log.timer_debug1`, with the labels of `pyscf/grad/mp2.py`.

**Notes**
Per the [AI policy](https://github.com/pyscf/pyscf/blob/master/AI_POLICY.md): the implementation, its tests and this text
were drafted with an AI coding assistant (Claude Code), which also ran the tests and the comparisons with psi4. **[check]**
the user's own wording here, as in #3687.

Known and not addressed here: at tight convergence the z-vector solver (`cphf.solve` in `pyscf/grad/mp2.py::_response_dm1`,
shared with the conventional gradient) prints "Krylov solver reached subspace convergence but true residual … exceeds
requested tolerance" with residuals of 6e-9 to 1.6e-8; tightening the tolerance and raising the cycles on water left the
residual at 6.4e-9 and moved the gradient by 3e-15. **[check]** whether to mention this in the PR or open a separate issue.

**Checklist**
- [ ] I have read the CONTRIBUTING.md
- [ ] Changes and PR description checked against the PR review template
- [ ] CI and lint pass for the changed code

---

## Before the user says "push"

1. Rebase `df-mp2-grad-v2` on upstream's master (one commit behind; no conflict expected) — or, if #3687 is merged first,
   rebase so that the branch holds the gradient commit only.
2. Rerun on the rebased commit: `pyscf/df/test/test_df_mp2_grad.py`, `pyscf/mp/test/test_dfmp2.py`,
   `pyscf/grad/test/test_mp2.py`; flake8 as upstream's CI runs it.
3. Read the PR review template (`agent-recipes/skills/pyscf-pr-review.template.md`) against the diff once more.
4. Resolve the three **[check]** marks.
5. Stacked or after the merge: the PR can be opened now as depending on #3687 (its diff then shows both commits until
   #3687 lands) or after #3687 is merged. Opening now puts it in the reviewers' queue sooner.
