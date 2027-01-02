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

## Amendment 2 — kinds and bands over the whole infrared (24 December 2026, 13:30; TASKS 455, 472)

Made before any network was trained on this split's training file for the read and before any test molecule was read with a
network: `tests_read_claim.json` does not exist. What had been seen when it was written is listed under 'What a reader must be
told' below.

The user's claim for 20 January 2027, 24 December: the network is within 2 cm⁻¹ of the proxy on every kind of vibration, for
molecules up to the size it trained on; beside it, how the error grows with molecule size and at which size the line is
crossed. And: every vibration that is computed is used, also outside 500–3400 cm⁻¹ — the range is widened, not dropped.

What changes in 'What is read, and when' and 'The rule of the read'; everything not named here stands.

**The range** is 0–4000 cm⁻¹ by the ωB97X partner (0 inside, 4000 outside): the far infrared below 500 cm⁻¹ and the N–H and
O–H stretches above 3400 cm⁻¹ are judged with the rest.

**The cells.** Per test set four cells, the kinds of `aromir.bands` (aromir main `afb971f`, pull request 19): H-stretch,
stretch-bend, out-of-plane, skeleton. A band of the spectrum has the kind and the band of the low-level mode it is paired
with. The rule on a cell is unchanged — REACHED, REACHED NOT YET SHOWN AT 95 %, NOT REACHED on the rounded rms and the
interval's end against 2.00; NOT TESTED below 30 molecules that have such a band — and so are the intervals, the three sets
and their three verdicts. Each kind's cell also carries the rule's word on it alone. The kind 'other' (what no rule
takes; a molecule with an imaginary low-level mode is not read) stands beside, not judged, and gets no word.

**The bands.** Each of the sixteen bands the four kinds are made of gets the same rule's word on its own cell, beside the
set's verdict: a band with at least 30 molecules in a test set carries its own claim there (the user, 24 December: 'Minimum
30 moleculen is prima'); a thinner one is shown with its counts and the words NOT TESTED. A band's word does not enter the
set's verdict, which is on the kinds. The read refuses an aromir whose kinds and bands are not the ones written in
`probes/split_cells.py`, and the test read refuses an aromir whose tracked files differ from its commit; the record names
that commit. A molecule whose modes aromir cannot name is found before the split is claimed.

**The claim** '2 cm⁻¹ on the DFT proxy, harmonic, neutral' is made per kind on the known-ring and the new-ring test, whose
molecules have at most 24 heavy atoms as the training molecules do: for a kind where that kind's word is REACHED on the
set, and for a band where the band's word is REACHED — each on its own cell, so a kind can be claimed beside one that is
not reached or not tested, and a band inside a kind that is not reached. The set's verdict is REACHED only when all four
kinds are, and 'on every kind of vibration' is said of a set only with that verdict.

**The size test** keeps its own verdict, an extrapolation reported as one. Beside every set's verdict, not judged: the rms
of each kind per step of five heavy atoms (5–9, …, 40–44), a kind being given a number in a step with at least five
molecules of that step that have such a band, and per set and kind the smallest step whose rms lies above 2.00. The size at
which the line is crossed is read from the size test's steps (25 heavy atoms and up) and named with the step's count of
molecules; the steps of the other two sets show the sizes the network trained on, and a step above the line there is
reported as what it is. No interval is given for a step.

**Beside, not judged, as before or new:** the three cells of this registration as it stood (CH stretch, ring in-plane, CH
out-of-plane by `aromir.families`, inside 500–3400 cm⁻¹) with that rule's word, so that the read of 20 December can still be
read off; the families over the whole spectrum, on which the read is compared with aromir's own measurement; per kind of ring
atoms on the new-ring test the four kinds in place of the three families, under the same 30 molecules in 5 ring systems; and
the number of bands whose low-level mode lies between 600 and 1050 cm⁻¹ with an out-of-plane share strictly between 0.3 and
0.7 — the modes whose kind a small change of the molecule could turn.

**What a reader must be told, added:**

- The band rule was written on 24 December with the analytic B3LYP modes of the 959 split molecules that had labels then in
  sight, 181 of them test molecules of the known-ring and new-ring sets and 7 of the size test: their low-level modes and
  the counts per band, and the count of each functional group from the SMILES. No error of a network on a test molecule
  was computed or seen. One validation read of two six-epoch smoke networks was printed per kind and band while the read's
  code was checked (93 validation molecules; its numbers are no result).
- The rule's borders are windows and shares of one half; where it is soft is written in `aromir.bands` (an out-of-plane
  share near one half; an atom at the limit of planar or bent; methyl rocks out of the ring plane). The sources of the
  bands are the astronomical assignments cited in TASKS 455, with the DOIs as looked up on 24 December 2026 (the arXiv
  page's 'Related DOI', or Crossref where the page has none):
  - Hony et al. 2001, the CH out-of-plane bending modes of PAHs — arXiv astro-ph/0103035,
    https://doi.org/10.1051/0004-6361:20010242
  - Peeters 2011, the PAH hypothesis after 25 years — arXiv 1111.3680, https://doi.org/10.1017/S174392131102494X
  - Misselt et al. 2025, JWST observations of photo-dissociation regions II, A&A 700, A158 — arXiv 2506.20468,
    https://doi.org/10.1051/0004-6361/202554851
  - Yang et al. 2025, deuterated PAHs in the Orion Bar with JWST, ApJ 983, 136 — arXiv 2503.02204,
    https://doi.org/10.3847/1538-4357/adbd11 (from Crossref, by title)
  - Shannon et al. 2015, the 15–20 μm emission bands — arXiv 1508.04766, https://doi.org/10.1088/0004-637X/811/2/153
  - Peeters et al. 2005, the 15–21 μm PAH plateau — arXiv astro-ph/0507008; no journal DOI on the arXiv page and none
    found in Crossref by title, so the arXiv one: https://doi.org/10.48550/arXiv.astro-ph/0507008
  - Wiersma et al. 2021, gas-phase spectroscopy of PAH ions from the mid to the far infrared — arXiv 2111.08592,
    https://doi.org/10.1093/mnras/stac2627
- Thin places by the counts of 24 December, named as limits and not closed before 20 January: phosphorus (25 training
  molecules, TASKS 469), the size test almost only hydrocarbons (TASKS 470), the S–H/P–H and sp C–H stretches (TASKS 471).
- Two training molecules have an imaginary low-level mode and are not trained on (TASKS 455).

## Amendment 3 — a supplementary set for bands under the minimum (25 December 2026, 00:40; TASKS 475)

Written before any network of the split exists and before the labels of the supplement were read.

- **Why.** Counted from the SMILES of the frozen files
  (`probes/results_m1/vibration_kinds_2026-12-24/count_group_molecules.py`), five cells of the two judged test sets stay
  under the minimum of 30 molecules: known ring S–H/P–H 15, sp C–H 16, sp³ C–H 22; new ring S–H/P–H 22, sp C–H 15.
  They would read NOT TESTED.
- **What.** A supplementary set beside the frozen files. The frozen files, their sets and their verdicts do not change.
  A supplementary molecule is never trained on and never used for stopping, in the measurement networks.
- **First part, chosen 25 December: eight known-ring molecules with an sp³ C–H.** The rule
  (`probes/results_m1/supplement_bands_2026-12-25/choose_sp3_known_ring.py`, list `sp3_known_ring.tsv`): a parent is a
  training molecule's ring skeleton when it is one fused ring system with no atom outside a ring, of C, N, O and S, of
  at most ten heavy atoms; parents go by the number of training molecules that have them; each gives its first single
  C-ethyl derivative, in canonical SMILES order, that is no corpus row and no split molecule and whose ring systems are
  all training ring systems; the first eight parents that give one make the list. Ethyl and not methyl because every
  methyl derivative of these parents is a corpus row already (`diagnose_free_candidates.py`). The eight:
  2-ethylbenzofuran, 3-ethylindole, 2-ethylbenzothiophene, 4-ethylpyrimidine, 4-ethylimidazole, 3-ethylpyrrole,
  5-ethyloxazole, 5-ethylthiazole. Labels by the corpus's own step, the same recipe as every other label.
- **How it is read.** The frozen known-ring set is read first and alone, as registered. Beside it the read gives each
  band that the supplement was made for one more cell, 'known ring with its supplement', with the same line, minimum
  and words; that cell is named as supplemented wherever it is quoted. A supplementary molecule with an imaginary
  low-level mode drops out as any other. The set verdict and the kinds' words come from the frozen set only.
- **A weakness, named.** All eight carry the same group, an ethyl on an aromatic ring; the cell then says more about
  ethyl and methyl groups on rings than about sp³ C–H in general.
- Further parts (S–H/P–H and sp C–H, both sets) are added here, by their own rule, before their labels are read.
- **Second part, chosen 25 December 09:31, before its run was launched: fifteen known-ring molecules with an S–H or
  a P–H** (the frozen set has 15 such molecules). The rule
  (`probes/results_m1/supplement_bands_2026-12-25/choose_shph_known_ring.py`, list `shph_known_ring.tsv`): the parents
  of the first part that are a single ring, by the number of training molecules that have them; each gives one S–H
  molecule and one P–H molecule on a ring C–H, in canonical SMILES order, that is no corpus row and no split molecule
  and whose ring systems are all training ring systems: its first thiol (–SH), or else its first mercaptomethyl
  (–CH₂SH); its first phosphine (–PH₂), or else its first phosphinomethyl (–CH₂PH₂). The parents are gone over again
  until the list holds fifteen. Single rings only because the laptop had one day (the user, 25 December). The CH₂
  homologue because every thiol of these parents is a corpus row already, as is phenylphosphine
  (`diagnose_shph.py`). The fifteen: the 2- and 3-phosphines of pyridine; the 4-phosphines of pyrimidine and
  imidazole; the 3-phosphine of pyrrole; the 5-phosphines of oxazole and thiazole; the phosphine of pyrazine; the
  mercaptomethyl derivatives of pyrimidine (4- and 5-), imidazole (4-), pyrrole (3-), oxazole (5-), thiazole (5-)
  and pyrazine. Seven carry an S–H, eight a P–H.
- **Its weakness, named.** No S–H sits on a ring here, all seven are on a CH₂; all eight P–H are primary
  phosphines; no molecule has more than one ring. The supplemented cell says that much and no more.

## Amendment 4 — the supplement joins the known-ring test set (25 December 2026, 09:36; TASKS 475)

Written before any network of the whole split exists. The two six-epoch smoke networks of 24 December (676 training
molecules, one validation read, Amendment 2) read no test molecule. Of the 23 molecules below, the labels of the eight of Amendment 3's
first part exist and were looked at for one thing only, whether each is a minimum (all eight are, at both functionals);
the fifteen of its second part were being computed.

- **Why (the user, 25 December: before the training has begun the training set and the test set are not really frozen
  yet).** No network of the whole split has been trained, and no prediction exists for any test molecule or for any of
  the 23, so adding test molecules by a rule written down beforehand tells a network nothing. One set is simpler to read and to report than a
  set with a supplement beside it.
- **What changes.** The 23 molecules of Amendment 3 (eight with an sp³ C–H, fifteen with an S–H or a P–H) are molecules
  of the known-ring test set: 121 becomes 144, the table 1,652 becomes 1,675 rows. They are read as every other
  known-ring molecule, in every kind, band and verdict of that set. Amendment 3's extra cell 'known ring with its
  supplement' is dropped; its rule for choosing the molecules stands. The other four files do not change.
- **What it does to the set, named.** The 23 were chosen to fill two bands, not drawn like the 121: all are small (6 to
  11 heavy atoms), eight carry an ethyl group, seven a CH₂SH, eight a PH₂. The set's verdict and every kind's word now
  rest on 144 molecules of which these are 16 %. Wherever the known-ring result is quoted, the 23 are named.
- A molecule of the 23 that ends without usable labels drops out of the set as any other.
- A further addition to a test set (sp C–H in both sets, S–H/P–H in the new-ring set) needs its own amendment, written
  before its labels are read and before the first network of the split is trained. After that first training the files
  are closed.

The files that changed (sha256), by `probes/results_m1/supplement_bands_2026-12-25/join_known_ring.py`:

- `split_test_known_ring_2026-12-20.txt` b6e8ecbdf94b61d456ee62b52eeae27ee55cad874c1826739b375e9c9a037255
- `split_2026-12-20.tsv` 1a8ecf4dce3e19ba609ed18811728e684958e44b5bf061aea2813e17f4fbf005 (23 rows more, state coming)

## Amendment 5 — the three cells still under the minimum (25 December 2026, 10:49; TASKS 475)

Written before any network of the whole split exists and before any of the 52 molecules below was computed.

- **Why (the user, 25 December: 'Vul de drie dunne banden aan vóór de training').** After Amendment 4 three cells of
  the two judged sets stay under 30 molecules by the count from the SMILES: known ring with an sp C–H (16), new ring
  with an sp C–H (15), new ring with an S–H or a P–H (22).
- **What changes.** 23 molecules join the known-ring test set (144 becomes 167) and 29 the new-ring test set (232
  becomes 261); the table has 1,727 rows. They are read as every other molecule of their set.
- **The rule** (`probes/results_m1/supplement_bands_2026-12-25/choose_thin_cells.py`; lists `sp_known_ring.tsv`,
  `sp_new_ring.tsv`, `shph_new_ring.tsv`; written into the files by `join_test_set.py`): a parent is the ring skeleton
  of a molecule of the part's own set — a training molecule for the known ring, a new-ring test molecule for the new
  ring — that is one fused ring system with no atom outside a ring, of C, N, O and S, of at most 6 heavy atoms (known
  ring) or 10 (new ring); parents go by the number of that set's molecules that have them; each gives per kind of group
  its first derivative on a ring C–H, in canonical SMILES order, that is no corpus row, no split molecule and no
  molecule chosen before, has fewer than 25 heavy atoms, and whose ring systems fit the set: all training ring systems
  for the known ring; for the new ring all ring systems of new-ring test molecules and none of a training or
  validation molecule. The groups: for an sp C–H an ethynyl (–C≡CH), or else a propargyl (–CH₂–C≡CH); for S–H and P–H
  as in Amendment 3's second part. The parents are gone over in rounds until the part is full.
- **What the rule gave.** Known ring, sp C–H: fourteen propargyl derivatives of six single rings (pyrimidine,
  imidazole, pyrrole, oxazole, thiazole, pyrazine) — every ethynyl derivative of these parents is a corpus row
  already. New ring, sp C–H: thirteen propargyl derivatives of quinoline, isoquinoline, quinoxaline, furan and
  thiophene and two ethynylindenes. New ring, S–H/P–H: a mercaptomethyl and a phosphine each of quinoline,
  isoquinoline, quinoxaline and furan.
- **The margin.** With the molecules above the four cells for an sp C–H and for an S–H or a P–H stand at exactly 30 by
  the count from the SMILES, so one molecule that drops out would leave such a cell NOT TESTED. The same rule goes on (`--margin`, lists
  `margin_known_ring.tsv` and `margin_new_ring.tsv`) and gives three molecules more for each of the five cells of
  Amendments 3 to 5: for the known ring three ethyl, three S–H/P–H and three propargyl derivatives (the last on
  benzofuran, indole and benzothiophene: the single rings give one more only), for the new ring three with an sp C–H and
  three with an S–H or a P–H. Those four cells then count 33; the known ring's sp³ C–H cell counts 58, because the CH₂ of
  a propargyl and of a mercaptomethyl group is an sp³ C–H too.
- **Tautomers, named.** Two pairs of the known-ring set are the 4- and the 5-substituted form of one NH-imidazole:
  `C#CCc1c[nH]cn1` with `C#CCc1cnc[nH]1` (both of this amendment), and `CCc1cnc[nH]1` (the margin) with `CCc1c[nH]cn1`
  (Amendment 3). Each is computed as its own minimum, but as compounds the sp C–H cell holds 32 and the ethyl margin adds
  two, not three. None of the 52 is a tautomer of a training, validation or corpus molecule (RDKit's canonical tautomer).
- **What it does to the sets, named.** The 75 supplementary molecules of Amendments 4 and 5 were chosen to fill bands,
  not drawn like the rest: 46 of the known-ring set's 167 (28 %) and 29 of the new-ring set's 261 (11 %). The sp C–H of
  the supplement is, but for three ethynylindenes, the C–H of a propargyl group, not of an ethynyl group on the ring. The
  new-ring supplement stands on six ring systems of that set and adds none. Wherever a set's result is quoted, its
  supplementary molecules are named.
- A molecule of the 52 that ends without usable labels drops out of its set as any other; nothing replaces it.
- With this the files are closed: no further molecule joins a set of this split.

The files that changed (sha256):

- `split_test_known_ring_2026-12-20.txt` 6fe00834902c19c8bf485c39c09da7570f9a8eab1bc358ec18e38ae92cefd289
- `split_test_new_ring_2026-12-20.txt` a820807fc212e84b94c824e709b3e65df12d8dedee5d71f85223cefe937511fe
- `split_2026-12-20.tsv` 732d50291f7da3bafbdd28043849b404f52de71b5e25e7cf83d729e459be48c1 (52 rows more, state coming)

## Amendment 6 — the test labels below 100 cm⁻¹ are measured again, and those count (2026-12-25 11:0x; TASKS 218)

Written before any network of the whole split exists and before any of the measurements below was made.

- **Why (the user, 25 December: 'De opnieuw gemeten labels tellen voor het oordeel').** The analytic DFT Hessian behind
  the labels leaves out the derivative of the quadrature weights. Two cold reads of 23 December put that error at
  roughly 100–250 cm⁻² in ν²: about 1 cm⁻¹ near 80–100 cm⁻¹, more below, under 0.2 cm⁻¹ in the 3–20 µm bands. Since
  Amendment 2 the bands below 500 cm⁻¹ are read, so the error sits in what is judged.
- **What is measured.** Per test molecule: the label modes below 100 cm⁻¹ in either functional give one set of
  directions, the same for both functionals (`probes/low_mode_patch.py`, `label_directions`). Along each direction the
  Hessian's column comes from central differences of grid-response gradients at ± 0.01 bohr, per functional
  (`probes/low_mode_patch_run.py`, the route of the corpus repair below 20 cm⁻¹). The measured columns replace the
  label's rows and columns along those directions; everything outside them stays the analytic label. Geometry,
  functionals, basis and grid are the labels' own.
- **What counts.** The judged read of the known-ring and the new-ring test set, and the size test's read, are against
  these measured labels for every test molecule that has them. The read against the labels as made is printed beside
  it, per kind and band, so the measurement's effect can be seen.
- **Training and validation labels stay as made** (repaired below 20 cm⁻¹ only, as the corpus is). The networks learn
  from them, so a difference between the two label kinds lands in the judged error; it is not corrected for.
- **A test molecule without a measurement** (no mode below 100 cm⁻¹: nothing to measure; a failed or missing
  measurement: named) is read against its labels as made. The number of test molecules with a mode below 100 cm⁻¹ that
  were read without a measurement is printed per set with the result.
- **Named limits.** The step of 0.01 bohr carries a bias of about +0.2 cm⁻¹ at 20 cm⁻¹ and +0.4 at 10 (the registered
  read of 20 November); modes that are torsions or methyl rotors are large-amplitude motions for which a harmonic number
  is a convention either way.
- The files of the split do not change.
- Added on 2026-12-25 12:4x, with the read's code and before any training: (a) a measurement whose low-level Hessian has
  an imaginary mode, as computed or averaged over the molecule's symmetries, is not taken: the read refuses such a
  molecule, and its labels as made are the ones the split admitted. The molecule is read as made, named and counted,
  like one without a measurement. (b) A measurement counts only when both Hessians are there and each file says it was
  made below 100 cm⁻¹ with the step of 0.01 bohr; one Hessian of the two stops the writing until the measurement is
  whole. (c) The judged read is written to its record first; the read against the labels as made goes into a record of
  its own after that, so nothing that fails there can cost the judged read.

## Amendment 7 — the three pure PAHs above the size test (2026-12-25 11:3x; TASKS 49)

Written before any network of the whole split exists and before the three molecules are computed (their run,
`size49_dft354`, has not been launched).

- **Why.** The size test of this split ends at 42 heavy atoms; the question of 20 January is up to which size the error
  stays within the line. Three pure PAHs carry it further (the user, 21 December: 'De drie tot C54'): circumpyrene
  C42H16 (`T_b50b43b8bd`), dicoronylene C48H20 (`T_7440ff317f`) and circumcoronene C54H18 (`T_778c02dcc6`). None is a
  molecule of this split and none was ever trained on.
- **How they are read.** Once, with the networks of the registered read and after it, each molecule by itself: per judged
  kind the rms of its bands inside 0–4000 cm⁻¹ and the number of bands, by the steps of the read (`aromir.bands` on the
  low-level mode, the ωB97X partner's position). No interval and no word: one molecule is no sample. They are printed
  under the size test's steps as three rows more, named by formula.
- **What is said from them.** The size at which the line is crossed stays the size test's (Amendment 2: the smallest step
  of five heavy atoms whose rms of a kind lies above 2.00, with the step's count of molecules). The three rows say whether
  a single compact PAH of 42, 48 and 54 carbon atoms lies under or above 2.00 per kind, and are named as that: three
  molecules of one shape family, hydrocarbon bands only, nothing about ring systems with other atoms (TASKS 470) and
  nothing about 55 to 80 carbon atoms.
- **Their labels** are as made. The measurement below 100 cm⁻¹ of Amendment 6 is not asked of them: a gradient point of
  such a molecule takes hours. If a server does measure one, it is read against the measured labels with the read
  against the labels as made beside it, as the test sets are; the row says which labels it has.
- **A molecule that is not there.** One whose computation has not ended when the three are read, or that ends with a
  failed optimisation, an imaginary low-level mode or missing labels, is named with that reason and not read; the others
  are read all the same. A molecule that ends later is read then, with the same networks, and its row says so.
- The files of the split do not change.

## Amendment 8 — the validation labels below 100 cm⁻¹ are measured, to decide on the training labels (2026-12-25 13:0x; TASKS 218)

Before any training and before any report of the measurement is read. Asked by the user ('Ja, eerst validatie') after three
cold referees were given the plan of amendment 6 and all three said: one definition of a label for training, validation,
tests and the product, decided on a measurement of the validation set.

- **What is measured.** The validation molecules whose labels are in the corpus on 25 Dec and that have a label mode below
  100 cm⁻¹ in either functional (76 of 93; 104 directions), by the route of amendment 6. No test molecule is involved.
- **What is read**, by a script that is written and run on made-up records before the reports are read: per molecule and
  per functional the wavenumbers as made and as measured, paired in ascending order. From them (a) the signed shift of
  every mode that lay below 100 cm⁻¹ as made, its mean over molecules (a molecule's mean counts once) with its standard
  error, per functional and for the difference ωB97X minus B3LYP; (b) the rms shift of the ωB97X wavenumbers per judged
  kind, over all modes of the 76 molecules, the unmoved ones included: the floor that labels as made put under a judged
  number; (c) the largest shift of a mode that lay above 100 cm⁻¹ as made.
- **The rule.** The training and validation labels are measured below 100 cm⁻¹ before the training if the mean of (a) for
  the difference differs from zero by more than two standard errors, or if (b) exceeds 0.5 cm⁻¹ in a judged kind.
  Otherwise the networks train on the labels as made. Either way the choice is the user's, made on these numbers; the rule
  says what the numbers recommend.
- **What stays.** The labels as made are never overwritten: measured Hessians live in a folder of their own, and a
  training on measured labels reads a corpus copy built for it. Which labels a network trained on and which a read judged
  against is said by a label version in `modules/05_support_predictor/corpus/DATA_VERSIONS.md` and in the records.
- **Limits said now.** The measurement has no converged reference yet, one step size, a cut at 100 cm⁻¹ and evidence at
  ≤ 25 atoms only; the checks are on TASKS 218 and none of them is a condition of this rule.
- **Two definitions made exact (2026-12-25 13:3x, with the read script `probes/low_mode_label_shift.py`, before any
  report is read).** The difference of (a) is, per molecule, the mean over the places in the ascending order where
  either functional's mode lay below 100 cm⁻¹ as made, of the ωB97X shift minus the B3LYP shift at that place. The kind
  of a mode in (b) is the kind aromir's band rule gives the B3LYP mode as made at the same place, as the registered read
  files a band under the kind of its low-level mode; the imaginary modes as made are counted in the record. The read is
  refused until every listed molecule is measured.

## Amendment 9 — the training labels are chosen in steps, on the validation set's skeleton kind (2027-01-02 17:5x; TASKS 218)

Written before any network of this split is trained and before any validation read of such a network. The user, 2 January
2027: 'Ja, getrapt' and 'Ja, 1,8'.

- **What was known.** Amendment 8's read gave the rule's word 'train on the labels as made'. The user did not take that
  as settled: a mean shift that is not told from zero does not say the error is unchanged (over the 104 modes below
  100 cm⁻¹ of the 76 validation molecules the label's shift has a mean absolute of 0.89 cm⁻¹). Counted on 2 January: 554
  of the 678 training molecules whose labels are in the corpus have a label mode below 100 cm⁻¹, four in five.
- **The steps.** (1) The networks train on the labels as made (L1 of `DATA_VERSIONS.md`). (2) The validation set is read
  twice with those networks: against its labels as made and against its labels with every mode below 100 cm⁻¹ measured
  again (L2). No test set is read, and the claim file of the tests is not written. (3) The decision is read from the
  skeleton kind against the measured labels, the only kind the choice moves (rms label shift 0.31 cm⁻¹ over the kind
  on the 76; 0.00 for the three other kinds).
- **The line.** If the skeleton kind's error on the validation set against the measured labels, as the mean of the three
  seeds, is at most 1.8 cm⁻¹, the training labels stay as made and the registered read follows with these networks.
  Above 1.8 cm⁻¹ the training labels are measured below 100 cm⁻¹, the networks are trained again on them with the same
  recipe and seeds, and the registered read is made with those networks. The line is 1.8 and not 2 because the two kinds
  of label differ by about 0.3 cm⁻¹ on this kind, and the choice is not to be what carries a result over the goal's line.
- **What does not change.** The registered read: once, on the test sets, judged on the measured labels (Amendment 6).
  The three other kinds take no part in this decision. A validation molecule without measured labels is measured before
  the second validation read; that read is refused until every listed validation molecule is measured.
- **What is reported.** Both validation reads, the skeleton number that decided and which way, and for a second training
  the first networks' validation numbers beside the second's.
