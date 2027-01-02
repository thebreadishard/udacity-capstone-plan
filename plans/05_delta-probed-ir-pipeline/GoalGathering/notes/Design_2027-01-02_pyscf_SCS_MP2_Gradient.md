# How SCS is selected for the MP2 gradient in pyscf — proposal (2 January 2027, 19:2x)

TASKS 373. Written from the seat of a pyscf maintainer: which interface would I accept, given what the code base
already does. Reviewed cold by a fresh agent against pyscf origin/master `23c4e3a1` (2 Jan 2027); its fifteen findings
are answered at the end. Nothing here is posted or submitted.

## What is there

1. `mp2.MP2Base` stores the unscaled components `e_corr_ss`, `e_corr_os` and has two read-only properties, `emp2_scs`
   and `e_tot_scs`, with Grimme's factors hard-coded (`mp2.py:706-721`). `_finalize` prints E(MP2) and E(SCS-MP2) on
   every run. No attribute selects a scaling: `e_corr`, `e_tot`, the densities and the gradients are always plain MP2.
2. `mp/dfmp2_native.py` — not exported from `pyscf.mp`, but public through `examples/mp/10-dfmp2.py` to `12-` — already
   has the design proposed here: the factors sit on the base class `DFRMP2` (`self.ps = 1.0`, `self.pt = 1.0`, lines
   86–87), `e_corr`, `e_tot` and the relaxed density are those of the scaled method, and `SCSDFRMP2(mf, ps=6/5, pt=1/3)`
   only sets other defaults. It has no gradient. pyscf-forge's double hybrids translate to it
   (`dh.py`: `mp2.ps = mf.c_os; mp2.pt = mf.c_ss`).
3. `agf2/ragf2.py`: `os_factor`, `ss_factor`, default 1.0, with `__config__` keys.
4. pyscf-forge `pyscf/dh/rdfdh.py`: `c_os`, `c_ss`; energy `(c_os + c_ss) * E_bi1 - c_ss * E_bi2`; it has a gradient.
5. Upstream threads. Issue 1503 (closed): a user asked for the SCS-MP2 gradient and patched `mp.mp2` and `grad.mp2`
   locally. Issue 1225 (closed): fishjojo — `dfmp2` and `dfmp2_native` are to be merged in a future refactor. Issue 2537:
   the SCS line printed for GMP2, solved by GMP2 overriding `_finalize`. PR 3711, jeanwsr on 4 Dec 2026: "That will need
   `c_os c_ss` baked into grad, changing MP2base", with forge's DFDH gradient as the reference. He is one collaborator
   and left it to a future PR; the other maintainers have not spoken.
6. Gradients exist for RMP2 (`grad/mp2.py`), UMP2 (`grad/ump2.py`) and DF-RMP2 (`df/grad/mp2.py`). They are written
   differently: only the DF one forms `4t − 2tᵀ` on `t2` (line 86); the RMP2 one applies the factors to a
   half-transformed array (62–66); the UMP2 one antisymmetrises the same-spin blocks (60–72). All three start from
   `_gamma1_intermediates`, which is quadratic in `t2`.
7. Twenty-odd classes inherit `MP2Base`: the molecular R/U/RO/G classes and their DF forms, `gw/rpa.py RPA` and
   `gw/urpa.py URPA`, and the periodic ones. Of those, `KMP2` and `KsymAdaptedKMP2` store the spin components;
   `KUMP2`, `KMP2_stagger` and `GMP2` do not.
8. `density_fit()` builds a new object from `(_scf, frozen, mo_coeff, mo_occ)` (`mp2.py:843-851`): any other attribute
   of the MP2 object is lost today.

## The options

A. **Two attributes on `MP2Base`, `c_os = 1.0` and `c_ss = 1.0`.** When changed, `e_corr`, `e_tot`, the densities and
   the gradient are those of the scaled method: `mp.MP2(mf).set(c_os=6/5, c_ss=1/3).nuc_grad_method().kernel()`.
B. **Subclasses** (`SCSMP2`, `SCSUMP2`, `SCSDFMP2`, …) that carry the method.
C. **The object stays plain MP2 and the gradient gets a switch**, differentiating `e_tot_scs`.
D. **A, plus thin aliases** `SCSMP2(mf, c_os=6/5, c_ss=1/3)` that only set the defaults, as `dfmp2_native` has.

## The choice: A, narrow

1. **One object describes one method.** With C the gradient belongs to SCS-MP2 while `e_tot`, `make_rdm1`,
   `make_rdm1_relaxed` and `dip_moment` of the same object belong to MP2. A scanner could be made to return
   `e_tot_scs`, but the densities cannot be repaired that way.
2. **The package already made this choice once.** `dfmp2_native` puts the factors on the base class and lets `e_corr`
   mean the scaled energy; the announced merge of `dfmp2` and `dfmp2_native` (issue 1225) has to end there anyway. A
   switch on the gradient or a class tree would be a second design to merge away later.
3. **Attributes configure a method; classes are a different reference or algorithm.** B multiplies every R/U/DF class
   by the scaling, and `mp.MP2(mf)` and `.density_fit()` would each have to know the twins.
4. **It is what the reviewing maintainer described**, with the names of forge's double hybrids, whose MP2 part and
   gradient are the same mathematics.
5. **SOS-MP2 and every other published scaling come with it**, with no further interface.
6. **Nothing changes for existing users**: defaults 1.0; `e_corr_ss`, `e_corr_os`, `emp2_scs`, `e_tot_scs` keep their
   meaning (unscaled components, Grimme's fixed factors).

The strongest argument against A: an attribute on `MP2Base` reaches twenty classes, and any of them that does not look
at it computes plain MP2 without saying so. That is why the choice is A *narrow*: **a class either honours the factors
or raises `NotImplementedError` when one differs from 1 — never a silent ignore** — and the PR carries a test of each
refusal.

D is offered to the maintainers, not built unasked: it costs a few lines and matches `dfmp2_native`, but it is a second
way to say the same thing.

**Names: `c_os`, `c_ss`.** They match `e_corr_os`, `e_corr_ss` on the same object, the maintainer used them, and forge's
double hybrids use them. Against: core has `ps`/`pt` (native) and `os_factor`/`ss_factor` (agf2), so this is a third
spelling in core. It is the one point where a maintainer may decide otherwise, and it is a rename — the PR text says so
in one sentence and does not ask.

## What it means in the code

- **Honoured:** RMP2, UMP2, DF-RMP2, DF-UMP2 (energy, densities; gradients where one exists: RMP2, UMP2, DF-RMP2) and
  ROMP2, DF-ROMP2 (energy only — they have no gradient; the singles stay unscaled, as `emp2_scs` already does).
- **Refused when a factor differs from 1:** GMP2 and DF-GMP2 (no spin components), RPA and URPA, and every periodic
  class in this PR; and the densities and gradient when `t1` is not None (non-canonical reference: the singles–doubles
  cross terms of a scaled method are not defined here).
- **Where the scaling enters:** once, in `MP2Base.kernel`, after the components are read
  (`e_corr = c_os·e_corr_os + c_ss·e_corr_ss + e_corr_singles`). `energy()` and `init_amps` keep returning the unscaled,
  tagged energy; `t2` stays the unscaled first-order amplitude.
- **Densities and gradients:** the closed-shell combination is `(c_os + c_ss) t_ijab − c_ss t_ijba` (twice that where
  the code now has `4t − 2tᵀ`); unrestricted: `c_ss` on the aa and bb blocks, `c_os` on ab. The three gradient files
  are written too differently for one shared helper; the factors go into `_gamma1_intermediates` (one side of the
  quadratic term) and into each file's own two-particle part.
- `density_fit()` carries the factors to the new object. `_finalize` prints the factors and drops the fixed-factor SCS
  line when they differ from 1. (`__config__` defaults were planned here and dropped in the build, see 'As built'.) `make_fno` then uses the
  scaled density; the docstring says so.
- `dfmp2_native` is not touched.
- An example in `examples/mp/`.

## Checks the PR carries

- Gradient against central finite differences of `e_tot` with the same factors: RMP2, UMP2, DF-RMP2, with and without
  frozen core, for SCS and SOS.
- Linearity: g(c_os, c_ss) = g_HF + c_os·g_os + c_ss·g_ss.
- RMP2 equals UMP2 on a closed shell with the same factors.
- Energy from the scaled `make_rdm1`/`make_rdm2` equals `e_tot`; dipole against a finite field.
- Energy and relaxed density against `dfmp2_native.SCSDFRMP2` with the same factors (an independent implementation in
  core; it has no gradient).
- One number from outside pyscf's core: forge's DFDH SCS-MP2 gradient.
- `density_fit()` and the scanner carry the factors; a refusal test for each refusing class.
- With factors 1.0 every existing MP2 test value is unchanged.

## Not verified

- *Looked up 2027-01-02 19:3x:* gpu4pyscf's MP2 does **not** take the factors over. Its `MP2Base` is a class of its own with its
  own kernel (`gpu4pyscf/mp/mp2.py`: `e_corr = e_corr_os + e_corr_ss`, the fixed-factor `emp2_scs` only) and `_keys`
  without the factors; pyscf's `lib.to_gpu` (`lib/misc.py`) drops every key the GPU class does not declare. A CPU
  object with `c_os = 1.2` would come back from `to_gpu()` as plain MP2, without a word. So `to_gpu()` raises
  `NotImplementedError` when a factor differs from 1; honouring it is a change in gpu4pyscf, a PR of its own.
- Whether the periodic `KMP2` energy should honour the factors in this PR (its kernel has both components) was left
  out to keep the PR small; a maintainer may ask for it.

## The cold review, answered

Fifteen findings; all checked in the source where they are facts.

| # | Finding | Answer |
|---|---------|--------|
| 1 | The three gradients do not all build `4t − 2tᵀ` | True; point 6 rewritten, the 'one helper' dropped. |
| 2 | ROMP2 is not iterative; no gradient; components tagged | True (`romp2.py:163-177, 267`); ROMP2 energy is honoured. |
| 3 | More classes inherit than the draft named | True; point 7, and the honour-or-refuse rule. |
| 4 | `density_fit()` drops attributes | True (`mp2.py:843-851`); it carries the factors. |
| 5 | `to_gpu()` unchecked | Open; on the refusal list until looked up. |
| 6 | `dfmp2_native` is the strongest precedent for A | True; now reason 2. |
| 7 | Issues 1503, 1225, 2537, 3022 uncited; one collaborator spoke | Read and cited; the PR text does not claim agreement. |
| 8 | The argument against C was weak | Replaced by the densities argument. |
| 9 | Where the scaling is applied decides the diff | Decided: in `MP2Base.kernel`. |
| 10 | Singles and non-canonical paths undefined | Densities and gradient refuse when `t1` is not None. |
| 11 | Logging would print two contradicting lines | Fixed-factor line dropped when factors are set. |
| 12 | Formula correct; `make_fno` uses the scaled density | Taken over. |
| 13 | A third naming convention in core | Kept, with the reason and as the one stated open point. |
| 14 | CCSD, the scanner and checkpoints unaffected | Noted. |
| 15 | Further checks | All taken over. |

## As built (2027-01-02 20:2x)

WSL worktree `~/pyscf-wt-scsgrad`, branch `scs-mp2-grad`, one commit `562ff7596` on upstream master `23c4e3a15`, pushed
to the fork; 27 files, +784/−40, most of it tests. Built by one agent from this note, reviewed cold by a second that did
not see the first one's report, findings applied by the first. The PR text is `PR_2027-01-02_pyscf_SCS_MP2_Gradient.md`.

**Where the build departs from this note, and why**

- **No `__config__` default** (this note asked for one). The code review measured what it does: with the default set to
  the SOS factors, CCSD's `mbpt2` path returned the SOS energy (−0.127447869 against −0.127993136 Eh on water/6-31G)
  and FNO-CCSD took its natural orbitals from the scaled method. The factors define the method; they are set on the
  object only.
- **Support is opt-in per class** (`_scs_supported`, False on `MP2Base`), and the refusal is one function,
  `_check_spin_scaling`, called by every kernel, by `_scs_factors` (so by every RMP2/UMP2-derived density and
  gradient) and by the density functions of GMP2 and the k-point classes.
- **A subclass whose energy carries no spin components raises** when scaled; before the review it returned 0.0.
- `GMP2.density_fit()` carries the factors too, so that DF-GMP2 refuses instead of returning plain MP2.
- DF-MP2 and the `*_slow` modules needed no code: they go through `MP2Base.kernel`.

**Not taken over from the code review:** keeping the factors that `kernel()` used and raising on a later mismatch. A
setting changed between `kernel()` and a later call is the user's responsibility everywhere in pyscf (`frozen` too).

**Measured**

| Check | Counterpart | Number |
|---|---|---|
| Gradient, water/6-31G, SCS and SOS, with and without frozen core | central differences of `e_tot`, step 5e-4 Bohr | RMP2 3.7e-8, UMP2 9.7e-8, DF-RMP2 3.6e-8 Eh/Bohr (plain MP2: the same) |
| Gradient, NH3 and NH2/cc-pVDZ, factors (0.7, 1.9), (1.3, 0), (1, 1) — the reviewer's own run | Richardson differences, h 2e-3 Bohr | RMP2 2.5e-10; frozen [0,1,27] 6.8e-9; DF-RMP2 6.9e-9; UMP2 1.4e-9 Eh/Bohr |
| Linearity of the gradient in the factors | — | 1.5e-10 |
| RMP2 against UMP2, closed shell | each other | energy 4e-17, gradient 2.5e-10 |
| Energy from `make_rdm1`/`make_rdm2` | `e_tot` | 4e-13 |
| DF-RMP2 energy and relaxed density | `dfmp2_native.SCSDFRMP2`, same auxiliary basis | 1e-16 and 1e-9 |
| Dipole from the relaxed density | finite field, step 1e-4 | 2.8e-8 a.u. (RMP2, DF-RMP2), 1.4e-9 (UMP2) |

A frozen list that takes one orbital of a near-degenerate pair (NH3, [0,2,27]) gave 5e-7 to 7e-7 in the reviewer's run
with scaling. Followed up: on a geometry with the pair 1e-3 Eh apart plain MP2 and SCS show the same residual at every
step (8.6e-5 against 8.7e-5 at step 5e-4; 3.4e-6 against 3.5e-6 at 1e-4), and it falls to 4e-9 when the pair is
separated further. It is the finite-difference reference breaking down for a frozen near-degenerate orbital, in plain
MP2 as well; the reviewer's exact geometry was not reproduced.

Existing test files of the touched modules pass, one file at a time (mp 8 files, grad 2, df 1, gw 2, pbc/mp 9); flake8
with the repo's configuration is clean on the changed sources.

**Not done:** a number from outside pyscf's core (forge's DFDH SCS gradient — forge is not installed here); anything
with gpu4pyscf (no GPU). The test tolerances need tighter SCF convergence than the default (`conv_tol_grad` 1e-9), for
plain MP2 as much as for the scaled method.

## After two reviews of the writing (2027-01-02 20:5x)

On the user's word: two further fresh reviewers, on the writing only. The first laid every added line beside its
neighbours in the same file, every finding with an upstream line as evidence; the second read pyscf's written rules
(`agent-recipes/`, `AI_POLICY.md`, the PR template) and about a thousand review comments of the maintainers, and marked
where those apply. A count by script beside them: our added source lines carried 22 to 100 comment lines per 100 code
lines where the files around them carry 6 to 14.

The commit was reworked and replaces the one described under 'As built': **`52db63e84`**, 20 files, +317/−34 (116
source lines, 145 test lines, a 56-line example; before: 27 files, +784/−40).

- **The flag is gone.** `_scs_supported` and the check spread over twelve files were a mechanism pyscf does not have
  (one private class flag on all of master; sunqm on other PRs: 'Is this flag necessary?'). Now: one predicate,
  `_is_scs`; `MP2Base.kernel` raises when the factors are set and the energy carries no spin components — that is what
  makes GMP2 and DF-GMP2 refuse, with no code of their own; the four classes with a kernel of their own (RPA, and the
  three k-point classes) raise in two lines each.
- **Gamma-point `pbc.mp` RMP2/UMP2 now apply the factors** instead of refusing: they run the molecular kernel, and the
  refusal was code without a reason. This departs from 'every periodic class refuses' above; the k-point classes still
  refuse. Tested on the existing periodic fixture (`e_corr = 6/5·e_os + 1/3·e_ss` to 9 places).
- **What is no longer guarded:** the densities of a refusing class when the factors are set after `kernel()` — the
  kernel has refused before that, and a setting changed afterwards is the user's, as everywhere in pyscf — and a
  third-party subclass with a kernel of its own that tags spin components but ignores the factors.
- `T1_THRESHOLD` removed; the three upstream lines it had touched are upstream again.
- Comments and docstrings cut to the neighbours' length: now 0 to 6 comment lines per 100 code lines in `mp/`, one
  short line each in the two gradient files.
- Tests cut from 34 to those that catch a real error (sunqm on an earlier PR of ours: 'Regression tests should catch
  meaningful errors/bugs rather than simply satisfy code coverage'): one finite-difference gradient per gradient class
  (3.4e-8, 6.1e-8, 1.4e-7 Eh/Bohr at the tests' own plain central step), linearity, RMP2 against UMP2, energy from the
  densities, `dfmp2_native`, one dipole, the carrying of the factors, and one refusal per kind.
- The PR's Notes sentence now names the tool and what it did, as `AI_POLICY.md` asks and as PR 3711's accepted text
  did. The policy also says not to let an AI speak in the discussion: replies under the PR are the user's own words.

The numbers of 'As built' were measured on the earlier commit; the formulas in energy, densities and gradients are
unchanged by the rework, the kept tests and every test file naming a changed module were run again on the reworked
tree and pass. The reviewer's NH3/NH2 runs were not repeated on it.

## A cold review of the mathematics and the numbers (2027-01-02 21:2x)

On the user's word, a fresh reviewer who had seen none of the earlier reviews, on the reworked commit `52db63e84`. He
derived the scaled Hylleraas functional and its densities himself before reading the code, followed the unchanged
gradient code for a place where an amplitude should carry a factor and does not, and compared with references of his
own. **He found no error**, and no amplitude site that is unscaled and should not be.

The reason the change is small: the functional is stationary at the unscaled amplitude for any factors, the densities
carry the factors on exactly one of their two amplitudes, and everything downstream — the Lagrangian, the frozen–active
terms, the Z-vector, the separable terms — is linear in those densities.

Factor pairs in every row: (1, 1) as the control, (0.7, 1.9), (1.3, 0), (0, 1), (−0.5, 2), (6/5, 1/3). Numbers are the
largest difference over all pairs; the plain-MP2 residual of the same case is in brackets.

| Quantity | Counterpart | Systems | Largest difference |
|---|---|---|---|
| Gradient, all components, RMP2 | Richardson central differences of (E_hf, E_os, E_ss), h 0.004/0.008 Bohr | H2O cc-pVDZ; frozen none, 1, [0,20] | 5.1e-9 Eh/Bohr (4.1e-10) |
| Gradient, DF-RMP2 | the same | H2O; conventional and density-fitted SCF; three auxiliary bases; frozen lists | 5.4e-9 (5.6e-10) |
| Gradient, UMP2 | the same | H2O+ doublet, CH2 triplet, NH triplet; different frozen lists for the two spins | 2.8e-8 (1.8e-8) |
| Gradient with symmetry on, linear molecules, cartesian d, degenerate occupied orbitals | the same | NH3, HCN, NH | 3.6e-9 (3.5e-9) |
| Energy | his own evaluation from AO integrals, and his own three-index fit | RMP2, UMP2, ROMP2 with its singles, the DF forms | 3e-16; DF 9e-14 |
| Unrelaxed density, oo and vv blocks | derivative of his own energy with respect to a Fock perturbation | RMP2, UMP2, DF-RMP2, DF-UMP2 | 2.3e-11 |
| Relaxed dipole | Richardson finite field on `e_tot` | RMP2, DF-RMP2; UMP2 | 1.4e-9 a.u.; 2.1e-8 (1.9e-8) |
| Gamma-point periodic RMP2, UMP2 (energy, density) | his formulas; each other | He2 cell, gth-dzvp | 3e-17; 1e-11 |

The factors move the gradient by 4e-4 to 9e-2 Eh/Bohr and the dipole by 1e-3 to 4e-2 a.u., so these agreements could
not come about with the factors ignored. The three cases with a frozen virtual sit at 5e-9 against 4e-10 for plain MP2;
the reviewer did not mark it, and it is below what the comparison resolves elsewhere.

**A number from outside pyscf: psi4 1.11** (already installed, environment `qc`), H2O cc-pVDZ, frozen core.
psi4 has no analytic SCS-MP2 gradient: its DF-MP2 gradient does not change with the scaling options, and
`gradient('scs-mp2')` is done by finite differences in its OCC module. Against that: the SCS total energy agrees to
1.6e-12 Eh and our analytic gradient to 1.8e-10 Eh/Bohr of psi4's finite-difference one (plain MP2 control 1.7e-10; the
SCS and MP2 gradients differ by 1.1e-3). With density fitting the two components and psi4's custom-scaled energies for
(0.7, 1.9) and (1.3, 0) agree to 1.3e-12. The psi4 option names were read from its output, not from its manual.

**What he notes, none of it an error:** factors changed after `kernel()` leave `e_tot` at the old method while the
densities and the gradient follow the new one; GMP2, DF-GMP2 and KMP2 give the plain density when the factors are set
after a plain kernel; `dfmp2_native` is not an `MP2Base` and ignores the attributes; `make_fno` follows the scaled
density. The first two were weighed in the previous section and left to the user, as for every other setting. The
commit's tests are neither vacuous nor wrong; not tested in the commit, and correct in his runs: scaled DF-UMP2, ROMP2
and DF-ROMP2 energies, UMP2 with frozen orbitals, periodic UMP2.

**Not checked:** the k-symmetry and staggered k-point refusals were read, not run; nothing above four atoms; no
external *analytic* SCS gradient exists to compare with (the forge comparison is still owed).

## Benzene, and the block loops (2027-01-02 22:0x)

The reviews stopped at four atoms, where every block loop of the gradient code runs a single block; the change in
`df/grad/mp2.py` sits inside such a loop. So, on the user's word, one larger molecule and the loops forced open.
Benzene with every atom moved by up to 0.03 Å (fixed seed, so no gradient component vanishes by symmetry), cc-pVDZ,
six frozen core orbitals, commit `52db63e84`, 142 s and 1.0 GB beside the laptop run
(scratch `scs_benzene.py`).

| | (1, 1) plain | (6/5, 1/3) | (1.3, 0) | (0.7, 1.9) |
|---|---|---|---|---|
| RMP2: analytic against Richardson differences (h 0.004/0.008 Bohr), four components on C and H | 1.9e-8 | 1.6e-8 | 1.5e-8 | 2.3e-8 |
| DF-RMP2 on the conventional SCF: the same | 1.9e-8 | 1.6e-8 | 1.5e-8 | 2.3e-8 |
| RMP2: whole gradient with `max_memory = 0` (one shell per block) against the normal one | 3.0e-14 | 3.2e-14 | | |
| DF-RMP2: whole gradient with `max_memory = 0` (one occupied orbital and one auxiliary shell per block) against the normal one | 7.1e-15 | 3.4e-14 | | |

In Eh/Bohr. The scaled residuals are those of plain MP2 (set by the SCF's `conv_tol_grad` of 1e-8); the SCS and MP2
gradients differ by 7.8e-4, the largest gradient component is 6.3e-2. Not run: UMP2 on an aromatic cation.

## Error handling, and the PR text against the code (2027-01-02 22:2x)

Two more fresh reviewers on the user's word; his question for the first: does the commit bring a way of handling
errors that pyscf does not have?

**Error handling: no new mechanism; one refusal was in an unusual place, and moved.** Each error path was laid beside
precedents on master:
- `NotImplementedError` for 'class Y does not support option X' is pyscf's main form (about 810 raises); refusing at
  the entry of `kernel` is a house way (`gw/rpa.py:193` refuses complex orbitals two lines above ours), and so is the
  wording (`mp/dfromp2.py:72`).
- The singles refusal uses the `1e-8` that `mp2.py`, `ump2.py` and `gmp2.py` already use on the same quantity.
- A `to_gpu` that raises on a condition exists in `solvent/grad/pcm.py:459`.
- pyscf validates no user-set numeric attribute (`dfmp2_native.SCSDFRMP2` stores `ps`/`pt` unchecked): checking the
  factors for sign or type would have been the new thing, and is not done. No class-level support flag exists anywhere
  on master, so removing `_scs_supported` stands.
- **Changed:** GMP2 refused through the check in `MP2Base.kernel` on a missing `e_corr_os` tag — after the amplitudes
  had been computed, leaving the plain `e_corr` and `t2` on an object with the factors set (reproduced: `e_tot` then
  returned plain GMP2). Now `GMP2.kernel` refuses at its entry, in the form of `ROMP2.kernel`, and the tag check is
  gone (sunqm on another PR: no check that cannot fire). GMP2, DF-GMP2 and the periodic GMP2 raise with `e_corr` and
  `t2` still None; the twelve test files of the touched modules pass. Commit **`a07008f2d`** (20 files, +319/−34)
  replaces `52db63e84`; the formulas of energy, densities and gradients are untouched, so the numbers above stand.
  What this gives up: a class outside pyscf that inherits `MP2Base`, tags no spin components and has no refusal of
  its own would get an `e_corr` without its pair energy.

**PR text against the code: nothing false; six statements were imprecise and are reworded.** The reader ran every
class named in the text. Reworded or added: where each refusal happens; that `to_gpu()` refuses on the MP2 object (a
gradient object's own `to_gpu` is unchanged); that the log of a scaled run prints the factors in place of the
`E(SCS-…)` line; that `energy()` and `init_amps()` stay unscaled; that factors changed after `kernel()` leave `e_corr`
behind; the example file; bases and steps in the table of checks. The text now follows the headings of
`.github/PULL_REQUEST_TEMPLATE.md`, with the checklist left for the user to tick. Confirmed true by runs: the quote
and both numbers in the motivation, both usage lines, `density_fit()` on twelve class variants, and that old and new
sources agree to 1e-13 with the default factors, the log included. The staggered k-point refusal, which the reader could only read, was run afterwards on the H2 cell and 2x2x2 mesh of pyscf's own `test_kpoint_stagger.py`: the plain object runs (e_corr -0.016705 Eh), the scaled one raises 'KMP2_stagger does not support c_os and c_ss' with `e_corr` still None.

## Against pyscf-forge's analytic gradient (2027-01-02 22:3x)

The one other analytic SCS-MP2 gradient in the pyscf family: forge's density-fitted double hybrid, run as Hartree-Fock
plus scaled MP2 (`DFDH(ks, ['HF', 'HF', 1, c_os, c_ss])` on a `dft.RKS(mol, xc='HF')` with density fitting). Measured
beside the laptop run, which was not interrupted, and without an install: forge `5eb2e8c` (14 Dec 2026) as source in
`~/forge-src-scs` through `PYSCF_EXT_PATH`; its import of `pyscf.dispersion`, used only for D3/D4 functionals, is met
by a stand-in that raises on use (`~/forge-stub-scs`). NH3 of forge's own `test_dfdh_grad.py`, cc-pVDZ, cc-pvdz-jkfit
for the SCF and cc-pvdz-ri for MP2 on both sides, no frozen orbitals, SCF converged to 1e-12 (gradient 1e-9) on both
sides; ours is commit `a07008f2d`, `mp.MP2(mf).density_fit(auxbasis=...)` on the density-fitted RHF
(scratch `scs_forge_ks.py`).

| (c_os, c_ss) | energy | gradient, largest component | SCS gradient minus plain MP2 |
|---|---|---|---|
| (1, 1) plain | 7.8e-14 Eh | 9.6e-10 Eh/Bohr | 0 |
| (6/5, 1/3) | 7.8e-14 | 8.2e-10 | 1.9e-3 |
| (1.3, 0) | 8.5e-14 | 9.2e-10 | 2.8e-3 |
| (0.7, 1.9) | 7.8e-14 | 1.7e-10 | 2.9e-3 |

With forge's default SCF convergence instead (it builds its own SCF from the molecule) the same comparison gives
1.0e-7 Eh/Bohr and 4e-9 Eh, for plain MP2 as for the scaled pairs: that level is forge's default convergence, not a
difference of method. Not compared: frozen orbitals (forge's default MP2 backend refuses them) and the unrestricted
form.
