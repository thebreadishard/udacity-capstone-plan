# aromir: the first issues (drafts, 17 Dec 2026)

Drafts for the user to read before they are opened on `thebreadishard/aromir`. Each one comes from a row of
the planning board; once it is opened, that row names its issue number. The proposed milestone for all four
is **0.1.0**.

---

## 1. Benzene's degenerate band pairs print split by up to 0.36 cm⁻¹

Labels: `accuracy`, `release-blocker` · Milestone: 0.1.0 · Board row 427

With release v1.8, `aromir spectrum "c1ccccc1"` prints each degenerate pair of benzene (the e₁ᵤ and e₂g
modes) as two bands up to 0.36 cm⁻¹ apart, and the certificate's own spread on benzene is 0.36 cm⁻¹.
A molecule with D₆ₕ symmetry has exactly degenerate pairs, so the split is the method's, not the molecule's.

**Cause.** aromir averages the molecule's geometry over its symmetry operations before the network reads it,
but the correction the network predicts, ΔH, is not itself averaged, and the network's output on a symmetric
molecule is not exactly symmetric.

**Proposed fix.** Average ΔH over the same operations, ΔH′ = (1/|G|) Σ P ΔH Pᵀ. This restores the degeneracy
exactly and needs no retraining. Before it goes in: the effect of ΔH′ on benzene and the eleven gate
molecules, measured against their measured errors.

**Done when:** degenerate modes print as one band (to the printed precision) on benzene and on every gate
molecule with a degenerate pair, and the change in their errors is stated.

---

## 2. The anharmonic step is not in aromir yet

Labels: `enhancement`, `release-blocker` · Milestone: 0.1.0 · Board row 429

aromir prints the corrected harmonic spectrum; the certificate says so ("harmonic positions: the anharmonic
shift is not included in this version"). The pipeline this package carries on, published with module 08 of
the capstone (`thebreadishard/udacity-industry-ai-synthesis`, tag `udacity-passed-2026-12-17`), has an
anharmonic step that was not ported.

**Decided:** the step is carried with its own registered error bars, which are not licensed (the CH-stretch
bar is 9.15 cm⁻¹), and the certificate says that up front, before any band.

**Done when:** `aromir spectrum` can print anharmonic positions, the certificate names them as such with their
bars, every switch has a test for each side, and the numbers on benzene and benzonitrile match the earlier
pipeline's runs to a stated precision. Work on this is under way.

---

## 3. The symmetry operations aromir averages over are not checked to form a group

Labels: `numerics` · Milestone: 0.1.0 · Board row 426

`aromir.symmetry` averages a molecule over the atom permutations it finds that keep every interatomic
distance to 0.003 bohr. Nothing checks that this set is closed under composition. An average over a set that
is not a group is not a projection onto the symmetric copy: averaging a second time can move the molecule
again, and two listings of the same molecule could then give the network different inputs. The training
code uses the same averaging, so a fix belongs in both.

**Done when:** a test over the symmetric molecules of the training set shows each found set is closed, or,
where one is not, the set is completed to the group it generates, in aromir and in the training code together.

---

## 4. The invariance record is measured on stored geometries, not on the averaged ones the pipeline reads

Labels: `accuracy`, `documentation` · Milestone: 0.1.0 · Board row 428

`scripts/measure_invariance.py` measured v1.8's spread under a change of atom order at 0.068 cm⁻¹ on
diphenylacetylene (`src/aromir/releases/v1.8/invariance.json`). It measured on the stored geometry, while
`aromir spectrum` reads the symmetry-averaged one, so the record is conservative but does not describe the
printed spectrum. `scripts/invariance_gate.py` judges the networks on the analytic Hessian only, where the
soft-mode repair can print a repaired one.

**Done when:** the spread is measured on the molecule as the pipeline reads it (averaged, and repaired where
the pipeline repairs), compared with the stored record, and the model card's numbers say what the printed
spectrum does.

---

Not proposed as issues: row 423 (the review guard on `main` is our own tooling; the ruleset set up today
covers the public part) and row 431 (the release itself is the 0.1.0 milestone).
