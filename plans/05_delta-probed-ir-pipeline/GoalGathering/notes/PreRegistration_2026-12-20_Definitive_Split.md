# Pre-registration: the definitive split and the 2 cm⁻¹ read on it (TASKS 448)

Written 20 December 2026, before any network is trained on this split and before a label of the 270 molecules launched today is
read. It replaces `PreRegistration_2026-12-20_Proof_2cm_Neutral_Proxy.md` and its three arms, which were never trained.

## Why a new split

The user, 20 December: the test sets from before the first supervisor meeting (set a, 8 molecules; set b, 30 substituted fluorenes
and fluoranthenes) no longer bind us, because the scope has changed since: neutral molecules, no fluorine or chlorine, harmonic,
2 cm⁻¹. What is wanted is one training set (validation included) large enough for the training, and test sets large enough for the
claims, at numbers a paper's reviewer accepts. Two cold reviews of the old split the same day found: every carried version since
decision 57 was selected on sets a and b; 38 test molecules in 7 ring systems against 46 in the pool; one test molecule with a
ring heteroatom against 42 % of the pool; intervals from 5 to 30 molecules that cover less than their 95 %.

## The molecules

Every neutral closed-shell molecule without fluorine or chlorine that is computed or in a running batch on 20 December 2026:
1,656 molecules. 896 are in the symmetrized corpus with analytic labels and no imaginary low-level mode; 760 are coming (the 67 of
`list_new_dft_laptop`, the 340 of `list_pending_dft354`, the 22 of `list_quota_dft354`, the 270 of `split_dft_split1` and
`split_dft_split2`, and manifest rows computed since v1.8). The cation layer is out. Labels: ωB97X/6-31G\* over B3LYP/6-31G\* at
the B3LYP minimum, as for v1.8.

The 270 were added today to fill what a count of ring systems showed to be thin (oxygen rings in 5 systems, sulfur rings in 7, 67
ring systems of one to four molecules, a median of 13 heavy atoms). They were drawn by a salted hash from the manifest's pending
rows and from the corpus's own generator of substituted children (`probes/results_m1/split_design_2026-12-20/candidates.py`), not
picked.

## The rule of the split

`probes/results_m1/split_design_2026-12-20/split_rule.py`, salt `definitive-split-2026-12-20`, from the SMILES alone. A ring
system is a fused ring system as a plain graph with its elements; biphenyl holds the benzene system twice. In order:

1. **Size test**: every molecule of 25 heavy atoms or more.
2. **New-ring test**: among the others, the ring systems that at most 30 molecules hold are ordered by the salted hash within
   their kind of ring atoms (carbon, N, O, S, P, N+O, N+S). The first 30 % of each kind are drawn. Every molecule that holds a
   drawn system is in this test, so its parent and its substituted relatives leave the training together.
3. **Validation**: the next 20 % of that order, the same way.
4. **Known-ring test**: of the molecules left, the first 10 % in the hash order of their canonical SMILES.
5. **Training**: the others.

The shares were set once on the counts below, before any label of the new molecules existed and without a network's error in
sight. The ring systems that more than 30 molecules hold (naphthalene, benzene, pyridine and six more) are never drawn: a network
for aromatic molecules that has not seen benzene measures nothing we claim.

| set | molecules | computed now | ring systems | heavy atoms | carbon rings | ring N | ring O | ring S | ring P |
|---|---|---|---|---|---|---|---|---|---|
| training | 1,101 | 648 | 74 | 6–24 | 601 in 21 | 304 in 27 | 93 in 10 | 80 in 9 | 6 in 5 |
| validation | 150 | 77 | 26 | 6–24 | 74 in 8 | 40 in 10 | 15 in 3 | 9 in 3 | 14 in 2 |
| new-ring test | 232 | 82 | 38 | 5–24 | 53 in 12 | 122 in 15 | 22 in 4 | 27 in 4 | 9 in 3 |
| known-ring test | 122 | 82 | 37 | 6–24 | 66 in 8 | 34 in 14 | 11 in 6 | 8 in 6 | 1 in 1 |
| size test | 51 | 7 | 52 | 25–42 | 38 in 32 | 12 in 15 | 4 in 4 | 1 in 1 | 0 |

(Molecules and ring systems per kind of ring atoms; a molecule with two kinds counts in both. N+O and N+S are one ring system
each, oxazole and thiazole, and a single system is never drawn: 12 and 11 molecules, one of each in the known-ring test.) Every molecule of the new-ring test and of the validation
set holds a ring system that no training molecule holds; 47 of the 51 of the size test do.

Frozen in `modules/05_support_predictor/corpus/split_2026-12-20/` (sha256):

- `split_training_2026-12-20.txt` 6a72145e315ce32d2a69e19bb9a61267f4c30673f95cc048cd698b16e1a9b0f5
- `split_validation_2026-12-20.txt` f37c2b86ce583145fe8bb223501860c2b776aada7229dee65e463165b280e50e
- `split_test_new_ring_2026-12-20.txt` b06b26a3465fbbd8cd2a4b8b06c91aae995773f0e7955bc3f98f834b8f83cbbc
- `split_test_known_ring_2026-12-20.txt` b0ef0f8ec3fcbd537d147be629eaa92a8618a9ab6207661ac80ff4c0b5a635fb
- `split_test_size_2026-12-20.txt` d1f32ea3ca9d4a4195596cdf359d186d78d5ebe34f51ca5e07394d0911f3ddf7
- `split_2026-12-20.tsv` (every molecule with its set, ring systems and SMILES) 1bafc1cc5ae3eb3edc7309a978debd3852e409f7d974f25c1693570ed4d09d8e

A molecule that ends without usable labels (a failed optimisation, an imaginary low-level mode, no analytic labels) drops out of
its set. Nothing replaces it and no molecule changes set. A molecule computed after today joins no test set of this registration.

## The network

v1.8's recipe (`probes/runs/v18_retrain.json`, seeds 0, 1, 2) with three changes, all from the scope and the split: the cation
layer is out; molecules with fluorine or chlorine are out; the trainer reads the training and validation molecules from the frozen
files, and the validation set (whole ring systems) takes the place of the random 15 % for the choice of the epoch. No
hyperparameter search. Measurement networks (decision 66): no test molecule is trained on. The trainer's change is code and is
reviewed before it joins the trunk; its test shows that the molecules it trains on are the file's.

## What is read, and when

The read of `probes/results_m1/proof_2cm_2026-12-20/region_read.py` (checked on 13 synthetic cases and on v1.8, 20 December): the
seed-mean prediction as the product prints it, the error per band against the reference, per kind of vibration, inside
500–3400 cm⁻¹ (500 inside, 3400 outside), on two decimals.

Each test set is read once, after the training has ended and the epoch is chosen on validation. Before that read nothing is
computed on a test molecule with a network of this split. The interval is a 95 % bootstrap over whole ring systems (a molecule
with two systems goes with the one fewer molecules of its set hold), 4,000 draws, seed 20261116; for the size test over whole
molecules, where nearly every molecule is its own system.

## The rule of the read

Per test set, three cells: CH stretch, ring in-plane, CH out-of-plane.

- **REACHED**: every cell's rms is at most 2.00 cm⁻¹ and every cell's interval ends at or below 2.00.
- **REACHED, NOT YET SHOWN AT 95 %**: every cell's rms is at most 2.00 and at least one interval ends above it; the cell is named.
- **NOT REACHED**: a cell's rms is above 2.00; the cell and its number are named.
- A cell with fewer than 30 molecules that have such a band is **NOT TESTED** and the set's verdict says so.

The three sets answer three questions and get three verdicts, none folded into another:

- **known-ring test**: a new molecule of a ring system the network has trained on;
- **new-ring test**: a molecule with a ring system the network has never seen;
- **size test**: a molecule larger than any it has trained on (25 to 42 heavy atoms against at most 24). This is an extrapolation
  and is reported as one. It says nothing about 30 to 80 carbon atoms, which is TASKS 49.

The claim '2 cm⁻¹ on the DFT proxy, harmonic, neutral' is made for a question only where its verdict is REACHED.

Beside the verdicts, not judged: the kind 'other'; every kind outside the range; the share of bands within 2 cm⁻¹; and per kind
of ring atoms the three cells on the new-ring test. A kind of ring atoms is given a number only with at least 30 molecules in at
least 5 ring systems; by today's counts that is carbon and nitrogen, and oxygen with sulfur as one row (49 molecules in 8
systems). Phosphorus is NOT TESTED.

## Is the training set large enough

A learning curve: the same recipe on the first quarter and the first half of the training file in hash order, one seed each, read
on validation only. If the whole set's validation error is no more than 5 % below the half's, the set is called large enough for
this recipe; otherwise the report says that more molecules would still help and by how much the curve fell.

## What a reader must be told

- The recipe (v1.4's search, carried to v1.8) was chosen while 232 + 122 + 51 of today's test molecules, where they existed, were
  in the training or selection pool of those versions. No choice is made on them from today. A recipe search on this split would
  be its own registration and may use the validation set only.
- The reference is our own ωB97X label, not experiment and not coupled cluster.
- Oxygen, sulfur and phosphorus rings are tested on few ring systems; the table says how few.
- The comparison with v1.8 on the old sets a and b lapses: their molecules are dealt over the new sets by the rule like any others.

## Which network the product takes

Not this read. The release networks (decision 66) train on every molecule, test sets included, after the read; the carried
version is decided by decision 57's rule as amended to this split's validation set, as a decision of its own.

## Amendment 1 — one id per molecule (21 December 2026, 18:40; TASKS 461)

Found on 21 December by the review of the chain that reads this split, before any network was trained on it and before a label of
a test molecule was read: four molecules stood in the split under two ids each, once from layer A and once from layer B. One pair
was in the known-ring test set (2-aminonaphthalene, `A_519351d19c` and `B_519351d19c`), whose bands the read would have counted
twice; three pairs were in training (2-naphthoic acid `A_`/`B_07cadc7923`, benzonitrile `A_`/`B_3100da3761`, 1-cyanonaphthalene
`A_`/`B_6aa211768a`). No molecule was in two sets.

The user's decision, 21 December: one id is struck, and the number of ids equals the number of molecules. The rule, set without
a label or an error in sight: of a pair the id of layer A stays and the id of layer B leaves the split. Nothing else changes: no
molecule moves between sets and the rule of the read stands.

| set | ids before | ids now | carbon rings before | carbon rings now |
|---|---|---|---|---|
| training | 1,101 | 1,098 | 601 in 21 | 598 in 21 |
| known-ring test | 122 | 121 | 66 in 8 | 65 in 8 |

Of 'computed now' the training set goes from 648 to 645 and the known-ring test set from 82 to 81: the four struck ids had
labels. Under 'The molecules' the split holds 1,652 molecules, not 1,656, of which 892, not 896, are in the symmetrized
corpus; the 760 that are coming stand. The numbers '232 + 122 + 51' under 'What a reader must be told' read 232 + 121 + 51.
The files that changed (sha256):

- `split_training_2026-12-20.txt` 911bbb0323c3299df33af33b33a31ffe793fbfea9ce69a4c6a3efe3485e803aa
- `split_test_known_ring_2026-12-20.txt` 49cf28cbb6018366a73ad05b21ad875c01e9be72da12bf674ed3a87b9726ff2a
- `split_2026-12-20.tsv` 45c6ff8077db7e203257263175bf005d125f5d715712f59a90d83b853fc54eca (the four rows are gone)

The validation, new-ring and size files are as registered. The frozen files now differ from what the generator wrote
(`probes/results_m1/split_design_2026-12-20/split_rule.txt`) by exactly these four ids: the generator keys a molecule by its
id, so a second run of it would write them back.

A molecule here is one structure: a tautomer is its own molecule, with its own computed geometry and spectrum. Five pairs of
tautomers stay under two ids each, every pair inside one set: four pairs of 4- and 5-substituted imidazoles in training
(`B_006cc9d756`/`B_056dec31a6`, `B_151c8ce719`/`B_57fb5d5aba`, `B_b5dfbeea43`/`B_c16f570ee1`, `B_f1cc282148`/`B_f4ac2db100`)
and the 1H and 2H forms of a pyrazoloquinoxaline in the new-ring test set (`G_0c93046f94`/`G_83ca1f930c`), which the read
counts as two molecules of one ring system. No structure stands twice: by canonical SMILES, with and without stereo, the
1,652 rows hold 1,652 structures. The user, 21 December, on the five pairs: 'Ja, laten staan'.
