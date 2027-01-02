# Design: analytic third and fourth geometric derivatives for pyscf

2 January 2027, 19:0x. TASKS 485; the user the same evening: build it, in stages, and submit nothing before the SCS-MP2
gradient we owe upstream (TASKS 373). First version: what is there, what is missing, the stages and how each is validated.
The formulas themselves are written out at stage (b), beside the code and its tests. The literature is in
`Literature_2027-01-02_Analytic_Cubic_Quartic.md`.

## What we need it for

1. aromir's anharmonic step: the cubic and semi-diagonal quartic force constants of B3LYP, today from analytic Hessians at
   two displaced geometries per normal mode.
2. Labels for the second network, `DeltaCubicNetwork` (the user's name, 2 Jan 2027; the first is `DeltaHessianNetwork`): the
   difference of two levels' anharmonic constants, a small difference of large numbers, where step and difference noise weigh
   most.

Our requirement, stated and not asked of the maintainers: closed-shell RHF and RKS with a global hybrid (B3LYP) and a
range-separated hybrid (ωB97X), on molecules of 20 to 60 atoms, so the two-electron terms are contracted shell block by
shell block with the density and never stored.

## What pyscf has (looked at in `~/pyscf-master`, origin/master of 2 Jan 2027, and the installed 2.15.1)

- `pyscf/hessian/rhf.py` (589 lines) and `rks.py` (2,124): the analytic Hessian. It solves the first-order coupled-perturbed
  equations for all 3N nuclear displacements (`solve_mo1`, `gen_vind`). By the 2n+1 rule (Pulay 1983; King & Komornicki
  1986) that first-order response is all a third derivative needs: **stage (b) and (c) add no new response equations.**
- The two-electron second-derivative integrals it contracts: `int2e_ipip1`, `int2e_ipvip1`, `int2e_ip1ip2`
  (`_partial_hess_ejk`, through `_get_jk` with a screening object per integral).
- Exchange–correlation derivatives to fifth order (pyscf PR 1930), and the first and second derivatives of the Becke weights
  (`grad/rks.py` `grids_response_cc`; `hessian/rks.py` `VXCbecke_weight_derivative`).
- No finite-difference driver for a third derivative; `pyscf/tools` has none by that name (the hardened driver of PR 3428 is
  the nearest).

## What is missing — the first real piece of work

**The third-derivative integrals do not exist in the libcint that pyscf ships** (`libcint.so.6.2.0`, 236 spherical
integrals exported, read with `nm -D`). Present at third order: only the nuclear-attraction ones (`int1e_ipipipnuc`,
`int1e_ipipnucip`, the `rinv` family). Absent:

- one-electron: the third derivatives of overlap and kinetic energy (`ipipipovlp`, `ipipovlpip`, `ipipipkin`, `ipipkinip`);
- two-electron: every third derivative (`ipipip1`, `ipipvip1`, `ipip1ip2`, `ipvip1ip2`, and the partners that put the third
  derivative on the second electron).

They are made by libcint's generator (`auto_intor.cl`, Common Lisp); pyscf keeps a generator of its own for the basis
functions on the grid (`pyscf/lib/gto/autocode`). PySCFAD's `pyscfadlib` carries a patch of libcint for exactly this
(`libcint.patch.6.1` in fishjojo/pyscfad; listed 2 Jan 2027, not read). No Lisp is installed in our WSL.

So an upstream contribution is **two changes in two repositories**: the integrals in sunqm/libcint (or as generated code in
pyscf's own library, the maintainers' habit decides), then the derivative code in pyscf. The order for us: generate the
integrals into a small library of our own first, prove the derivative with them, and only then shape the two PRs.

The grid: third derivatives of the basis functions on the grid need `deriv=3` and `4` of `eval_ao` (present to high order),
and **the third derivative of the Becke weights, which pyscf does not have** (it stops at the second).

## Stages, each with its number and counterpart before the next

- **(a) This note**, then its second version with the working equations.
- **(b) RHF cubic force constants.** The full Cartesian third-derivative tensor, and its contraction with three normal
  modes. Counterparts: (i) central differences of pyscf's analytic RHF Hessian on water and formaldehyde in a tight basis,
  at two steps, agreeing to the difference's own error; (ii) the published SCF cubic constants of H2O (Gaw, Yamaguchi,
  Schaefer & Handy 1986, doi:10.1063/1.451707), if the basis can be reproduced; (iii) a third derivative through automatic
  differentiation (PySCFAD, HF) as an independent second route; (iv) the invariances: zero under translation and rotation,
  symmetric under any permutation of the three indices. The upstream test that makes the same calls is cited in the launch
  note (the rule of 29 Sept 2026): `pyscf/hessian/test/test_rhf.py` for the response solver.
- **(c) RKS.** LDA, then GGA with the weight derivatives, then B3LYP, then ωB97X (the long-range integrals `int2e` with
  `omega` at third order are generated with the rest). Counterpart: differences of the analytic RKS Hessian at a grid fine
  enough that the difference noise is below the comparison (measured, per Boese, Klopper & Martin 2005). **An analytic
  derivative keeps its dependence on the grid**: the number is reported at two grids.
- **(d) The quartic part.** The second-order response for pairs of displacements; first the semi-diagonal constants VPT2
  needs, contracted with modes so that the number of second-order solves is the number of mode pairs needed, not (3N)²/2.
  Until (d) exists, the quartic constants come from differences of the analytic cubics along each mode, which is already one
  order of differencing less than today.
- **(e) Timing and memory** against the displaced-Hessian route on benzene, naphthalene and one 30-atom molecule, and the
  VPT2 fundamentals from both routes. Nobody has published this comparison (the literature note, section 2).

## Where it is built

A branch of the pyscf clone in its own worktree (`~/pyscf-wt-cubic`, branch `cubic-force-constants`), pushed to the remote
`fork` only. pyscf's conventions, not ours: `agent-recipes/skills/pyscf-coding-style.template.md`, the neighbours
`hessian/rhf.py` and `hessian/rks.py`, PEP 257 docstrings, the AI policy's `Notes` section. An independent reviewer per
stage with the style brief. **Nothing is submitted before TASKS 373's SCS-MP2 gradient is in** (the user, 2 Jan 2027), and
then only on the user's word.

## Open before stage (b) can start

1. A Common Lisp in WSL for libcint's generator (`clisp` or `sbcl`): an install, so not beside a run, and `apt` asks for the
   user's password.
2. Reading `pyscfadlib`'s patch: which integrals it adds and under what licence (pyscf and libcint are Apache-2.0 and BSD);
   reusing its integral list is the short road, and the PR says so.
3. The upstream search the rule asks for before any post: open and closed issues and PRs of pyscf/pyscf and sunqm/libcint for
   these integrals. pyscf's were searched on 2 Jan 2027 (none); libcint's not yet.

## After reading Ringholm et al. 2014 in full (2 January 2027, 19:1x)

Three things change in this design (the literature note's section 6 has the reading):

1. **The grid weights.** The one existing analytic DFT implementation left the grid-weight derivatives out and used a very
   large fixed grid, checked against numerical derivatives. Stage (c) is therefore split: (c1) the cubic constants without
   weight derivatives, at a grid where the missing term is shown to be below the comparison — the published state of the
   art; (c2) the third derivative of the Becke weights, which would go beyond it. Our labels carry the grid response at
   second order, so (c2) is wanted; (c1) is not thrown away, it is (c2)'s check at the fine-grid limit.
2. **A published counterpart for stage (e):** their B3LYP/cc-pVDZ GVPT2 fundamentals of benzene and aniline, with the
   rotational and Coriolis terms left out and Bloino & Barone's Fermi thresholds.
3. **The second-order solves of stage (d)** are one per pair of perturbations in their formulation too; contracting with
   normal modes first, as planned here, is our own choice and has no published precedent that we found.

Range-separated hybrids are outside their scope, so ωB97X at third order has no published counterpart: its check is
differences of pyscf's own analytic ωB97X Hessian.
