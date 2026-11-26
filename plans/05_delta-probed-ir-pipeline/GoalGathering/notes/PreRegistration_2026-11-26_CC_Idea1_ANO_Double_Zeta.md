# Pre-registration: idea 1's first number — [CCSD(T) − MP2] in ano-pVDZ on benzene's out-of-plane block

Written 26 Nov 2026, 14:26, before any CCSD(T) or MP2 number in ano-pVDZ exists for benzene. TASKS 328 (from 319, idea 1 of
`Ideas_2026-11-26_Faster_CC.md`). The user, 26 Nov: 'We gaan ze gewoon allemaal met cijfers onderbouwen', and on the basis file:
'Ja, gebruik het'. Laptop only, after the run of test A (`ccsd_oop_rows_benzene`) has ended.

## The question

The benzene test of 25–26 November moved the MP2 step to ano-pVQZ and brought the out-of-plane group from 30.2 to 7.1 cm⁻¹ of the
published CCSD(T)/ano-pV5Z harmonics (recipe 5). Its diagnostic said that part of what is left sits in the coupled-cluster part:
[CCSD(T) − MP2] changes by +7.1 and +8.1 cm⁻¹ on ω5 and ω17 between cc-pVDZ and cc-pVTZ. Idea 1: that change is an imbalance of
the cc-pVDZ set on planar rings, and the double-zeta member of the ANO family — the same 114 functions on benzene, so the same
coupled-cluster price — gives a difference that is closer to the converged one.

**Does H = MP2/ano-pVQZ + [CCSD(T) − MP2]/ano-pVDZ stand closer to the published out-of-plane harmonics than recipe 5,
H = MP2/ano-pVQZ + [CCSD(T) − MP2]/cc-pVDZ?**

## What is computed

On the plane-frame geometry of 5 November (`probes/results_m1/anchor_oop_checks_2026-11-05/benzene_planeframe.json`), at ± 0.005
bohr on its two symmetry-unique out-of-plane coordinates (2 and 20), frozen core (6):
- CCSD(T) gradients in ano-pVDZ with the anchors' runner, `e8_cc_hessian_fd.py --symmetry --ks 2,5` (positions of those
  coordinates in its list), explicit (T) lambda, both (T) kernels with their two-route check inline — the route of the held
  cc-pVDZ Hessian (3 Oct) and of pyridine's cc-pVTZ block (5–10 Nov);
- conventional MP2 gradients in ano-pVDZ with `cc_composite_full_check.py compute --ks 2,20`, the route of the 4 October rows.
Lane `probes/cc_idea1_oop.sh`. The basis is the Basis Set Exchange's ano-pVDZ file (`probes/results_m1/cc_ideas_2026-11-26/basis/`,
sha256 in its `SOURCE.md`), given by its path. What is known of the file: its functions are literal members of the ano-pVQZ and
ano-pV5Z sets (`basis_family_check.py`); pyscf and psi4 give the same energies with it (HCN, frozen-core CCSD(T), 2e-10 E_h). It has
not been compared with the paper's supporting information.

## What is read

Recipe 5's Hessian as the benzene test read it (CCSD(T)/cc-pVDZ + DF-MP2/ano-pVQZ − DF-MP2/cc-pVDZ, the rows of
`ano_step_benzene_2026-11-25`), and the same Hessian with its out-of-plane block replaced by
MP2/ano-pVQZ + CCSD(T)/ano-pVDZ − MP2/ano-pVDZ on that block. Both through `ano_step_read.reading`: frequencies with the first-order
geometry term, against CCSD(T)/ano-pV5Z (Semidalas & Martin 2023, Table 5), rms over the six out-of-plane modes. The in-plane
blocks are the same in both, so the other two groups do not move and are not judged. Read script `probes/cc_idea1_read.py`.

## Lines

- **PASS**: the out-of-plane rms at or under 2.0 cm⁻¹.
- **GAIN**: not PASS, and at least 1.0 cm⁻¹ under recipe 5's rms in the same read.
- **NO GAIN**: anything else. This is what kills the idea in its cheap form: the double-zeta ANO difference is as far off as the
  cc-pVDZ one, and the artefact needs more than a better-balanced small set.
- **NO OUTCOME**: recipe 5 does not read 7.12 ± 0.01 here (the read is off); a symmetry spread of the new rows above 1e-4 a.u.;
  the element both MP2 rows hold, and the one both CCSD(T) rows hold, apart by more than 1e-4 a.u.; the (T) kernels' two-route
  check not passed; a Hessian that cannot be read (an imaginary mode, modes that do not pair inside their species, a Newton step
  beyond 0.05 bohr).

Reported per mode, not judged: ω4, ω5, ω10, ω11, ω16, ω17 of both Hessians against the published values.

## Known beforehand, and limits

Recipe 5 per mode against ano-pV5Z: ω4 −1.3, ω5 −9.5, ω10 −8.6, ω11 −7.1, ω16 −1.1, ω17 −9.3 (26 Nov 03:06). No ano-pVDZ number
of benzene is known. The published reference is itself of the ANO family, so a gain here is not on neutral ground. One molecule,
the out-of-plane block only: the MP2 difference in ano-pVDZ is conventional while the ano-pVQZ rows are density-fitted (the 20
October swap test put that difference at 0.4 cm⁻¹). GAIN or PASS is a reason to compute the full ano-pVDZ Hessian and a second
molecule; it does not yet change a label.

The read script is run on synthetic records with its edge cases before this registration is committed
(`tests/test_cc_idea1_read.py`), and the scripts are reviewed by an independent reviewer before they join the trunk.

## Amendment 1 (26 Nov 14:53, before any number): what the independent review changed

The review of the lane, the read and the tests (12 findings, none of a wrong result) came before the run was launched. The
question, the recipe and the lines PASS, GAIN and NO GAIN are unchanged.

- **The basis file is known by its content.** The lane refuses a file whose sha256 is not the one its folder's `SOURCE.md` records
  and writes that hash into its out folder; the read refuses a folder whose hash is not the registered file's (f69b04fc…). A name
  proved nothing: the Exchange's file named ano-pVTZ holds the same functions.
- **Every start of the coupled-cluster runner in the folder's log** must be in that file, with frozen core 6 and the step 0.005
  bohr, not only the first; the MP2 rows must say frozen core 6, spherical functions and that step.
- **The lane checks the positions** against the plane frame's list before it computes anything.
- **NO OUTCOME is a record.** A recipe 5 that does not read 7.12 ± 0.01, kernels without a passed two-route check, and a Hessian
  that cannot be read (recipe 5's or the new one) all write the record with their reason, as the registration words them. A run of
  another file, level or geometry, or an unfinished one, is refused outright: that is no outcome of the test but a wrong input.
- **Said with the outcome:** whether the rms lies within 0.4 cm⁻¹ of a line, the margin of mixing density-fitted and
  conventional MP2 rows.
- One implementation of a row file's out-of-plane block (`cc_composite_full_check.oop_block`), used by this read and by test A's.
