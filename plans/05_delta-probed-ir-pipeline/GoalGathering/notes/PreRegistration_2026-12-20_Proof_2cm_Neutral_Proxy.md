# Pre-registration: 2 cm⁻¹ on the DFT proxy, harmonic, neutrals (TASKS 448)

**Registered 20 December 2026, 12:0x, before any training or read (the user: 'Akkoord').** It is the proof shown to the
supervisor on 20 January 2027 (TASKS 449). A later change is a dated amendment below, never an edit of the rule.

## The claim

A network trained on neutral molecules only, with B3LYP/6-31G* as the low level and ωB97X/6-31G* as the reference (the DFT
proxy), puts the harmonic band positions of molecules it has not seen within 2 cm⁻¹ of the reference, for CH stretch, ring
in-plane and CH out-of-plane vibrations, in the range of the aromatic infrared bands (decision 67).

The error meant is the one against our own reference. What ωB97X or coupled cluster misses of a measured band is not part of this
claim, and neither is the anharmonic step the product adds afterwards.

## The network

v1.8's recipe (`probes/runs/v18_retrain.json`: v1.7's recipe on the symmetrized corpus, `--symmetrize`, seeds 0, 1, 2), with one
change: the pool is `A,A2,B,P3` — the cation layer `P3c` is left out. Measurement networks (decision 66): the test molecules are
not trained on. Nothing else is changed, so a difference from v1.8's record has one cause.

Fluorine and chlorine molecules stay in this arm's training pool: they are out of the product's scope, not wrong data, and taking
them out is a second change, which gets its own arm below.

No hyperparameter search is part of this registration. The recipe is the carried one, found by the search of v1.4 (learning rate
and schedule among its knobs); an arm is three seeds of it, about 24 hours on the laptop (v1.8's three seeds took 8 hours each,
12–13 December). A search on the new pool would be its own registration.

## The test molecules

The two test sets as aromir's v1.8 record holds them, less what is out of scope (aromir's `evaluate` refuses a set that holds such
a molecule since PR #13):

- **set a**: the eight small molecules of the ten set aside on 19 September 2026, before any network was trained (all neutral,
  none with F or Cl);
- **set b**: of the 40 substituted fluorenes and fluoranthenes set aside on 8 October 2026 that have analytic labels, the 30
  without fluorine or chlorine.

## What is read

aromir's `evaluate`, in its reading since PRs #11–#13 (the molecule as printed), on the three seeds' mean correction: the corrected
band positions against the ωB97X ones, harmonic. Each band is counted in the region of its ωB97X partner
(`probes/results_m1/supervisor_chat_2026-11-25/error_by_region.py`, adapted to the new record and run first on synthetic records
with the edge cases: an empty cell, a band on a region's border, a molecule without CH bonds).

Read per kind of vibration and per set, inside 500–3400 cm⁻¹: the rms, the number of bands, and the 95 % interval from resampling
molecules (the record's own interval).

## The rule

Six cells: three kinds (CH stretch, ring in-plane, CH out-of-plane) on two sets, inside 500–3400 cm⁻¹.

- **REACHED**: every cell's rms is at most 2.00 cm⁻¹ and every cell's interval ends at or below 2.00.
- **REACHED, NOT YET SHOWN AT 95 %**: every cell's rms is at most 2.00, and at least one interval ends above 2.00. It is reported
  in these words, with the cell named.
- **NOT REACHED**: a cell's rms is above 2.00. It is reported with the cell and its number.

Reported beside it and not judged: the kind 'other' inside the range, every kind outside the range, the whole-range numbers as
v1.8's record gives them, and the share of bands within 2 cm⁻¹.

## The second arm

The same recipe with the list's new DFT rows added to the pool (the 67 of `list_new_dft_laptop` and the 340 of
`list_pending_dft354`, neutral, without F or Cl), read by the same rule on the same test molecules. It is trained when those rows
are in the corpus, whatever the first arm's outcome, and both outcomes are shown. A molecule that is a substituted relative of a
test molecule's ring is not added (the user, 20 December: 'niet op trainen').

## The third arm

The first arm's recipe and pool with every molecule that holds fluorine or chlorine taken out of the training pool (the user, 20
December: what is best for the product's quality is measured, not assumed). Read by the same rule on the same test molecules. Counted
on 20 December in the manifest's done rows of the layers A, A2, B and P3: 347 of 1,353 hold fluorine or chlorine (A2 89 of 398,
B 256 of 849, P3 2 of 60); the pool's own count, after the test molecules and their twins leave it, is printed by the trainer
and written here at launch. What speaks for it: no capacity spent on
C–F and C–Cl vibrations the product never prints. What speaks against it: fewer molecules that teach ring and CH vibrations.

## Which network the product takes

Not this read. A new version is carried by decision 57's rule (the composite against the carried version's, three seeds) on the
arms that pass here; the arms are compared with each other by the same rule.

## What is not decided by this read

The licence line in the code (decision 65, 3 cm⁻¹) and the certificate's wording change as a reviewed change after the read. The
size test on large pure PAHs is TASKS 49 and has its own read.

## Amendment 1 — fluorine and chlorine leave the research (20 December 2026, 13:4x)

Written before any arm is trained or read. The user: 'Zonder F en Cl sowieso, die atomen doen we niet meer', and then: 'F en Cl uit ons verder onderzoek laten'.

- No arm trains on a molecule that holds fluorine or chlorine. The first arm is what was the third: v1.8's recipe on the
  pool `A,A2,B,P3` without those molecules (347 of the 1,353 done rows of those layers, counted 20 December; the pool's own
  count is printed by the trainer and written here at launch).
- The second arm is that pool with the list's new DFT rows, as before.
- The arm with fluorine and chlorine in training is not trained. Whether those molecules help the ring and CH vibrations
  is therefore not measured; it is a choice of scope, not a finding.
- The test molecules, the three kinds, the six cells, the range and the rule of 2.00 cm⁻¹ are unchanged: the test sets held no
  fluorine or chlorine molecule already.

## Note at the chain's writing (20 December 2026, 16:0x; no rule changes)

The first arm trains on the symmetrized corpus as v1.8 left it. Counted there, in the layers A, A2, B and P3: 340 of 1,291 molecules hold fluorine or chlorine (A2 82 of 336, B 256 of 849, P3 2 of 60). The 347 of 1,353 above were the manifest's done rows, which already hold 62 of the list's new molecules; those belong to the second arm. Test set b as the chain reads it: of the 41 frozen ids, the 39 with a minimum at the low level, less the 9 with fluorine or chlorine — 30 (`modules/05_support_predictor/corpus/holdout_b_no_fluorine_chlorine_2026-12-20.txt`). The chain is `probes/runs/proof_neutral_arm1.json`.

## Note at the read's writing (20 December 2026, 16:2x; before any arm is trained)

Two points the rule left open, fixed in the read script before it met a network of an arm: a band whose ωB97X partner lies at exactly 500 cm⁻¹ is inside the range and one at exactly 3400 cm⁻¹ is outside; and the rule is read on the numbers as aromir's records hold them, rounded to two decimals, as the licence is. A judged cell without a band stops the read. The script (`probes/results_m1/proof_2cm_2026-12-20/region_read.py`) was run on synthetic records with these cases and, as a check, on v1.8's measurement networks.

## Replaced (20 December 2026, 17:3x)

No arm of this registration was trained. The user, the same afternoon: the test sets from before the first supervisor meeting no longer bind us; one definitive split is wanted. `PreRegistration_2026-12-20_Definitive_Split.md` replaces this file. The chain `probes/runs/proof_neutral_arm1.json` and its run spec are not launched. The read (`region_read.py`) is kept.
