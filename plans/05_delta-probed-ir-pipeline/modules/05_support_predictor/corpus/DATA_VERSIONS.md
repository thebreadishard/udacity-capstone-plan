# Data versions of the definitive split

Which molecules a set holds (the split version) and how their labels were made (the label version) are two things. A network's
record and a read's record name both. A version is never changed: a change is a new version with a new row here.
Kept by hand; the split version's checksums are the ones `tests/test_frozen_split.py` pins.

## Split versions (which molecules)

| Version | Date | Training | Validation | Test known ring | Test new ring | Test size | What changed |
|---|---|---|---|---|---|---|---|
| S1 | 2026-12-20 | 1,101 | 150 | 122 | 232 | 51 | the definitive split as frozen (commit 61ac0caf) |
| S2 | 2026-12-21 | 1,098 | 150 | 121 | 232 | 51 | one id per molecule (TASKS 461; commit b930d406) |
| S3 | 2026-12-25 | 1,098 | 150 | 144 | 232 | 51 | 23 supplementary known-ring test molecules (amendment 4; commit ed50413c) |
| S4 | 2026-12-25 | 1,098 | 150 | 167 | 261 | 51 | 52 more supplementary test molecules (amendment 5; commit 4f471951); the files are closed |

S4's table: sha256 `732d50291f7da3bafbdd28043849b404f52de71b5e25e7cf83d729e459be48c1`. No network has been trained under S1 to S3; amendments 1, 2, 6 and 7 changed the read, not the files.

## Label versions (how the labels were made)

| Version | What a label is | State |
|---|---|---|
| L1 | ωB97X/6-31G* and B3LYP/6-31G* analytic Hessians as computed, grid (99,590), psi4 geometry; nothing measured again | in the corpus; the fallback, never overwritten |
| L2 | L1 with every mode below 100 cm⁻¹ (either functional) measured again by grid-response gradients, step 0.01 bohr (amendment 6) | being measured: tests on the laptop and the servers, validation on the laptop; in folders of their own |

## Which set uses which, per use

| Use | Split | Training | Validation | Tests, judged | Tests, beside | Size test |
|---|---|---|---|---|---|---|
| The registered read as planned on 25 Dec | S4 | L1 | L1 | L2 (L1 where no measurement exists, counted) | L1 | L1 |
| If amendment 8's rule says so and the user chooses it | S4 | L2 | L2 | L2 | L1 | L1 |

The corpus repair of November (modes below 20 cm⁻¹, 57 molecules) is not in L1: the trainer of the split reads the Hessians as
computed (`probes/split_networks.py`, `SOFT_MODE_REPAIR = False`).
