# The reference's geometry and the network's label — three points worked out

20 December 2026, 13:3x. TASKS 310, 320, 301. The user's decisions of this morning: the recipe proposed on 20 January 2027 is
CCSD(T)/cc-pVDZ plus the DF-MP2 step to ano-pVQZ, and the reference Hessian is taken at the reference's own minimum, because every
coupled-cluster anchor is computed again in 2027 and no Hessian we hold binds the choice. Three points were left to work out. The
numbers below are read from records we already had; nothing was computed for this note except the read itself.

The evidence: the 18 molecules of the geometry-term check (31 October; 12–20 atoms; ωB97X/6-31G* Hessians at B3LYP's minimum and
at ωB97X's own minimum, the proxy's two levels), read by
`probes/results_m1/geometry_label_2026-12-20/label_at_own_minimum.py` (its table: `label_at_own_minimum.md`).

## 1. How the label is defined when the network reads the B3LYP geometry

**The label is the reference's Cartesian Hessian at its own minimum, turned onto the B3LYP geometry by the mass-weighted best
fit, minus the B3LYP Hessian there.** The network keeps its inputs (B3LYP geometry and Hessian) and its output (a correction to
that Hessian); only the target changes. The product then prints the reference's frequencies at the reference's minimum without
ever knowing that minimum.

- *Is that label exact?* The frequencies of the carried Hessian, with translations and rotations taken at the B3LYP geometry,
  differ from the reference's own by 0.0016 cm⁻¹ rms and 0.036 at most (822 modes). The two geometries differ by 0.008 to 0.037 Å
  in their largest atom displacement.
- *How much does the label change?* Against today's label (the higher Hessian at the B3LYP geometry) the frequencies move by
  10.6 cm⁻¹ rms, 43 at most (820 modes): +10.1 on average between 1000 and 1900 cm⁻¹ (13.1 rms), −3.0 in the X–H stretches
  (8.0 rms), 8.2 rms below 1000. The first-order geometry term recovers this to 2.4 cm⁻¹ rms (3.1 between 1000 and 1900; the read
  of 1 November) — more than the whole 2 cm⁻¹ budget. So a reference at the B3LYP geometry with a geometry term cannot be read to
  2 cm⁻¹; a reference at its own minimum can.
- *What is not shown.* That the network learns this larger target as well as today's. The proof registered today (TASKS 448)
  is on today's labels. The shift is systematic — the levels differ in bond lengths in the same way from molecule to molecule —
  which speaks for it, and is no measurement. It can be measured on the proxy: ωB97X at its own minimum for the training
  molecules is about four gradients and one more Hessian a molecule (TASKS 453).

## 2. Which minimum: CCSD(T)/cc-pVDZ's or the composite's

**The composite's.** A harmonic analysis is defined at a stationary point of the energy whose second derivatives it uses. The
composite energy is E(CC/DZ) + E(MP2/ano-pVQZ) − E(MP2/DZ); its gradient is the sum of the three gradients, each analytic, and its
Hessian is what the recipe builds. At CC/DZ's minimum the composite still has a gradient, and the geometry error this choice is
meant to remove comes back at the size of the basis-set step.

- *Price.* One optimisation step is one composite gradient, the unit the Hessian is built from. On the 18 molecules the
  minimum was reached in 3 to 9 Newton steps on a held Hessian (median 4; two molecules with a soft vinyl torsion needed the
  Hessian refreshed). A finite-difference Hessian of N atoms is up to 6N gradients, so four steps are a few per cent of an
  anchor. Not measured for coupled cluster, where the held Hessian is B3LYP's and not the level's own: one small molecule,
  when a machine is free (TASKS 310).
- *Check per anchor.* The gradient at the end (max |g| ≤ 1e-6 E_h/bohr, the proxy's bar), no imaginary mode, and the bond
  lengths against a published structure where one exists (benzene: one Newton step from the CC/TZ gradient gave C–H 1.0838 Å
  against 1.0831, Martin, Taylor & Lee's CCSD(T)/cc-pVTZ; TASKS 301).

## 3. What remains of the geometry term

**No pipeline step.** TASKS 301's open question — what supplies the shift to the better minimum for an unseen molecule — has
no answer that reaches 2 cm⁻¹ (the term leaves 2.4), and with the label of point 1 it needs none: the network's correction
carries the geometry effect.

What stays: (i) a check on every new anchor — the term must predict the measured move from the B3LYP geometry to about 2.4
cm⁻¹ rms, and an anchor far outside that is looked at; (ii) the anharmonic step is unchanged: the VPT2 shift ν − ω is computed at
B3LYP's level and geometry and added to the corrected ω, and the geometry is counted once, inside ω; (iii) the 35 anchors we hold
are at the B3LYP geometry and stay a set of their own: the two conventions are not mixed in one training.

## For 20 January

One page: the recipe, the minimum, the label, with three numbers — 10.6 (what a fixed geometry costs), 2.4 (what the first-order
repair leaves) and 0.002 cm⁻¹ (what the carried label loses) — and two prices still to measure: the optimisation at coupled-cluster
level on one small molecule, and the proxy's labels at their own minimum.
