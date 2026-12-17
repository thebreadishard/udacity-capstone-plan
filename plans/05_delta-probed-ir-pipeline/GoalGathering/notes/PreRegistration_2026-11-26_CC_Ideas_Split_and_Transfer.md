# Pre-registration: the first tests of ideas 2 and 3 for cheaper coupled-cluster quality

Written 26 Nov 2026, 14:05, before any number of either test exists. TASKS 319; the ideas are in
`Ideas_2026-11-26_Faster_CC.md`. The user, 26 Nov: 'Doe de eerste test bij 2. En probeer 3 uit. We gaan ze gewoon allemaal met
cijfers onderbouwen, en rekenen zodra dat kan zonder een run te schaden.' Both tests run on the laptop, which carries no other
run; no server is used.

## Test A (idea 2) — does the (T) part of benzene's out-of-plane modes change with the basis?

**Question.** Idea 2 keeps the triples in the small basis and moves only CCSD to the larger one. That works for the out-of-plane
modes if the (T) contribution to them is the same in cc-pVDZ and cc-pVTZ.

**What is computed.** CCSD (no triples) analytic gradients of benzene, frozen core (6), at ± 0.005 bohr on the two symmetry-unique
out-of-plane coordinates of the plane-frame geometry of 5 November (`probes/results_m1/anchor_oop_checks_2026-11-05/`,
`benzene_planeframe.json`, coordinates 2 and 20), in cc-pVDZ and in cc-pVTZ: four gradients per basis, and one reference energy
per basis for the second route. Runner `probes/ccsd_oop_rows.py`; the call is pyscf's own
(`pyscf/grad/test/test_ccsd.py`: `l1, l2 = mycc.solve_lambda(eris=eris)`, `ccsd_grad.Gradients(mycc).kernel(t1, t2, l1, l2)`,
with frozen orbitals in `test_ccsd_frozen`), with the convergence settings of the held CCSD(T) runs (`e8_cc_hessian_fd.py`).
The rows are assembled into the out-of-plane block by symmetry with `cc_composite_full_check.assemble`, the route of the 5
November check.

**What is read.** For each basis X the held CCSD(T)/X Hessian (`e8_benzene_ccpvdz_dip_2026-10-03`,
`e8_benzene_ccpvtz_oop_2026-10-03`) and the same Hessian with its out-of-plane block replaced by the CCSD/X block. A planar
molecule's out-of-plane and in-plane blocks do not couple, so the out-of-plane modes of the second are pure CCSD. The (T) part of
a mode is ω[CCSD(T)/X] − ω[CCSD/X], frequencies as computed at the corpus geometry, modes named through the force field's frame
(`ano_step_read.own_modes`). The **change** of a mode is its (T) part in cc-pVTZ minus its (T) part in cc-pVDZ. Read script
`probes/cc_ideas_read.py split`.

**Lines**, on ω4, ω5 and ω17 (the three modes of the 25 November diagnostic, where [CCSD(T) − MP2] changed by −1.6, +7.1 and
+8.1 cm⁻¹):
- **SPLIT HOLDS**: |change| under 2.0 cm⁻¹ on each of the three.
- **(T) CARRIES IT**: |change| of 5.0 cm⁻¹ or more on any of the three.
- **BETWEEN**: anything else, reported as measured.
The other out-of-plane modes (ω10, ω11, ω16) are reported and not judged.

**NO OUTCOME** when a check fails: the rows' symmetry spread above 1e-4 a.u.; the second route — the diagonal element from the
CCSD energies, (E₊ + E₋ − 2E₀)/δ², against the gradient route's — apart by more than 1e-3 a.u. on either coordinate (the held
CCSD(T) runs: 5.2e-5 and 4.7e-4); a Hessian with an imaginary mode or modes that do not pair inside their species.
Before the launch the runner's `--smoke` compares the analytic CCSD gradient of water (cc-pVDZ, frozen core) with the central
difference of its energy; the run is not launched above 1e-6 a.u.

**Reported beside it, no line:** the wall time of one CCSD gradient in cc-pVTZ against the held run's CCSD(T) gradient at the
same geometry kind (its log: (T) lambda 3,082–6,304 s and gradient 284–563 s per displacement on 8 threads) — the share of the
price that the split would move.

**Limits.** One molecule, out-of-plane modes only, the step cc-pVDZ → cc-pVTZ. SPLIT HOLDS says the triples can stay in cc-pVDZ
for these modes on benzene; it does not say what CCSD in a larger basis costs with a density-fitted gradient, which is the next
measurement.

## Test B (idea 3) — does benzene's missing piece carry over to pyridine?

**Question.** R = CCSD(T)/cc-pVTZ − [CCSD(T)/cc-pVDZ + MP2/cc-pVTZ − MP2/cc-pVDZ] is what the composite misses. On benzene its
blocks within two bonds restore the full Hessian to 0.61 cm⁻¹ (25 November, inside one molecule). The idea needs more: that a
block computed on one molecule can be used on another.

**What we hold.** Benzene's R in full. For pyridine the CCSD(T)/cc-pVTZ out-of-plane block (10 November,
`anchor_oop_checks_2026-11-05/read_pyridine/pyridine_cc_tz_oop_truth.npz`: the carried composite with its out-of-plane block
from CC/TZ). So pyridine's own R is known out of plane only, and only the eight out-of-plane modes are read.

**What is computed.** Nothing new at a quantum-chemical level. Benzene's R, cut to atom pairs within d bonds, is carried onto
pyridine atom by atom with the E9 construction (`e9_cc_readout.element_map`, `e9_core_transfer.rebuild`: best rigid alignment,
blocks rotated; the hydrogen that nitrogen lost has no partner) and added to pyridine's composite. Read script
`probes/cc_ideas_read.py transfer`.

**What is read.** Frequencies as computed at the corpus geometry (translations and rotations projected out) of pyridine's
composite, of composite + carried R, and of the truth. Out-of-plane modes are those with more than half of their mass-weighted
amplitude along the plane normal; there must be eight in each Hessian, paired in order of frequency. The number is the rms over
the eight of test − truth.

**The judged variant:** d = 2, and every pair that involves the nitrogen left out — benzene holds no nitrogen block.
- **TRANSFERS**: rms at or under 2.0 cm⁻¹ (the line of the ideas note).
- **NO TRANSFER**: the rms is not at least 1.0 cm⁻¹ under the composite's own.
- **BETWEEN**: anything else.
- **NO OUTCOME**: the composite's own rms in this read is already at or under 2.0 (nothing to gain), or a Hessian does not give
  eight out-of-plane modes.
Reported beside it, not judged: d = 0, 1, 3 and all pairs, and each of them with the nitrogen's blocks taken from the carbon it
replaces.

**Known beforehand.** The composite's CH-oop family stands 6.62 cm⁻¹ from this truth in the family read of 10 November
(corrected ω on the B3LYP modes) — another read; this read's number for the composite is not known. No number of the carried R
on pyridine is known.

**Limits.** One pair of molecules, the smallest change of building block there is (one CH → N), out of plane only, the residual
of the cc-pVDZ → cc-pVTZ step and not of a larger one. TRANSFERS is a reason to pay for a second full large-basis Hessian and
test all modes; it is not yet the method.

## Amendment 1 (26 Nov 14:07, before any registered number): the smoke's stencil

The first smoke on water compared the analytic gradient with the two-point central difference at 0.005 bohr and stood
1.6e-6 and 3.5e-6 a.u. apart on its two coordinates, over the line of 1e-6. That difference is the two-point formula's own
truncation (third derivative × δ²/6) and no fault of the gradient, so the smoke now takes the five-point difference at the
same step, whose truncation is of the order δ⁴. The line stays 1e-6 a.u. Nothing of test A or B had been computed.

## Amendment 2 (26 Nov 14:23): what the independent review changed

The review of the scripts (14 findings, none of a wrong result) came after test B's read and before any number of test A was
read; the cc-pVTZ rows of test A were still being computed.

**Test A, before its read.**
- The energy-route line goes from 1e-3 to **1e-4 a.u.** The reviewer put 1e-3 a.u. on the hydrogen coordinate's diagonal of the
  held Hessians through the read's own route: ω5 moves by 12–13 cm⁻¹ and ω17 by 10. A check that lets that through guards
  neither line. The route's own noise (three energies converged to 1e-9 over δ²) is of the order of 1e-4 a.u., about 1.3 cm⁻¹ on
  ω5, so this check cannot certify beyond that and the outcome is said with the measured gap.
- A third check: the element that both rows hold, H[2, 20], from the row of 2 against the row of 20, line **1e-4 a.u.**; the
  symmetrisation used to average the two without a word.
- The rows' step and frozen core are compared with the held CCSD(T) Hessian's own, not with a constant.

**Test B, after its read (6.24 → 1.28, TRANSFERS).** Nothing here changes that outcome; each point is said because it was fixed
late.
- The two sentences TRANSFERS and NO TRANSFER can both be true when the composite's own rms lies between 2.0 and 3.0. The code
  reads TRANSFERS first. The composite stood at 6.24, outside that window.
- A variant that is only reported and cannot be read no longer takes the judged outcome with it; it is shown as unreadable. An
  imaginary mode stops the read; it is not a NO OUTCOME.
- Recorded with every variant: whether pairing the modes by the overlap of their vectors gives the same pairing as the order of
  frequency. The mapping is refused when a mapped atom lies more than 0.5 bohr from its partner after the alignment.
- Two controls, not registered and not judged: the judged variant with R's sign turned, and one number fitted on benzene (the
  scale of its out-of-plane block) applied to pyridine — what a correction without atomic structure reaches.

## Both

The read script is run on synthetic records with the edge cases of each test (a change exactly on a line, a failed check, a
Hessian without eight out-of-plane modes, a composite already under the line) before this registration is committed
(`tests/test_cc_ideas_read.py`). The scripts and tests are reviewed by an independent reviewer before they join the trunk.
