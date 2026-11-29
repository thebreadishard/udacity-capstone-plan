# Draft registration — the yardstick against measured spectra (28 Nov 2026)

TASKS 303 (the product against measured gas-phase spectra), 318 (measurements as a signal), 336 (the rings the corpus lacks).
The user, 28 Nov: 'Ja, schrijf uit', after an independent scientific referee read the first design and returned fourteen
findings and a revised protocol of twelve lines (ledger, 28 Nov 10:24). This note works that protocol out.

**Status: a draft, not yet the registration.** It becomes the registration when (a) the read script exists and has run on
synthetic records with this regime's edge cases (CLAUDE.md, 'Evidence'), (b) the open points of section 12 are filled in, and
(c) the user agrees. Until then **no number of ours is laid beside a measured value of a test molecule.** Written before any
such comparison: at this date the only numbers seen are measured values and other people's calculations.

## 1. What is asked and what is not

The supervisor's goal is 2 cm⁻¹ on three kinds of vibration, without a comparator named. This protocol does not test 'is it
2'. It **estimates**, with an interval, how far each link of the chain is from the next, and fixes in advance which sentence
each outcome permits (section 11). Three statements stay apart, each with its own measure:

1. the network against its reference labels — testable at every size, to 80 C;
2. the reference against a higher level of theory — small molecules;
3. the chain against measured fundamentals — small molecules, and a bounded ladder towards size.

## 2. The unit and the roles

The unit of inference is the **molecule**, never the band. Four roles, fixed here:

| role | meaning | molecules |
|---|---|---|
| test | locked; read once per measurement network (one with the rings' substituted relatives in training, one without; section 12, item 5) — the release network's own read is reported apart, as that of a network that has seen the rings' computed anchors; used to choose nothing | furan, pyrrole, thiophene, pyrazine, pyrimidine, s-triazine, 1,3-oxazole, 1,2-oxazole, thiazole, pyrazole |
| choose | may tune the one correction of section 9 and help choose between recipes; leave-one-molecule-out | pyridazine, imidazole; isotopologues of any molecule not on the test side (C₆D₆, pyridine-d₅) |
| trained | in the corpus, not a CC anchor; only network-bypassed quantities are used | benzofuran, benzothiophene |
| anchor | a CC anchor of the corpus; only network-bypassed quantities are used | benzene, pyridine, naphthalene, indole, indene, benzonitrile (its CC Hessian is not VALID: reference terms not read on it) |

Excluded until its source is opened and the species identified by rotational constants or band type: **1H- and 2H-tetrazole**
(the dataset names one tautomer and encodes the other; its shifts ν − ω are −60 to −146 cm⁻¹ where the other rings have
−20 to −28). General rule: a molecule with tautomers or conformers within about 10 kJ/mol enters only when the source
identifies the species; imidazole and pyrazole get that check before their bands are admitted.

**Why this split, and not a hash.** With fourteen rings in six strata a hash decides whether sulfur is tested at all. The test
side takes the rings whose measured sets are, by the list of 28 Nov, complete or nearly so in the gas phase, and it holds
both sulfur rings, three oxygen rings and three azines. The choose side takes the two rings whose sets are thin (pyridazine:
four states; imidazole: not counted). A ring never changes sides: if the audit of section 3 leaves a test ring with few
admitted bands, it is reported with what it has. The reasons use only what is measured, not any calculation of ours.

The fourteen rings have no manifest row (`probes/measured_rings_candidates.py`); a test ring enters no training pool, no
release and no anchor selection, also after this read. Whether choose rings may train later is a separate decision.

## 3. The measured values: re-read, tiered, audited

No value is taken from a compilation as it stands (VIBFREQ1295's furan labels do not fit C2v; 46 of its 132 values for the six
clean rings are whole numbers; 1,2-oxazole was reassigned with B3LYP). For every band, from its original paper:

- value and stated uncertainty; **at least 1 cm⁻¹ when the band is not rotationally resolved**;
- tier **A** rotationally resolved band origin; **B** vapour band centre; **C** inferred from combination or hot bands,
  estimated, or guided by condensed-phase data;
- how it was assigned: by rotational band type or contour (independent of any calculation), or with the help of a
  calculation, and at which level;
- one axis convention for all molecules (planar molecule in the yz plane, z the principal axis; so B1 is out of plane in C2v).

A molecule is admitted when its count of fundamentals per irreducible representation equals the group-theory count. The
table of admitted bands is committed, with its source per band, before any calculation of ours is paired with it.

## 4. Pairing

Within an irreducible representation, measured and computed fundamentals are paired by optimal assignment on the frequency
difference, the infrared intensity rank breaking ties. A pair is **ambiguous** when exchanging it with its neighbour changes
the summed difference by less than 3 cm⁻¹; ambiguous pairs are scored both ways and counted. Never by nearest frequency alone.

## 5. Flags and exclusions, fixed now

- **Resonance-affected**: our calculation gives a Fermi or Darling–Dennison partner with a variational mixing weight above
  10 %, or the experimental paper says so. Scored on its own line against the variational prediction; never dropped.
- **Tier C**: reported apart, not in the headline.
- **Reassigned** between two sources after 1990: both scored; the headline uses the source named in the band table.
- **Calculation-aided assignments**: the headline is also given on the subset assigned without a calculation.
- **No removal after the read.** A removal is a deviation, reported with the number before and after.

## 6. Before any number of ours (on measured and published values only)

1. The **ceiling of a per-kind correction**: on VIBFREQ1295's rings, a one- and a two-parameter correction per kind applied
   to the published CCSD(T)-F12c harmonic values, leave-one-molecule-out, against the measured fundamentals. The referee's
   run gave MAE 5.1–5.8 (out of plane), 5.2–6.8 (other in plane), 10.9–11.3 cm⁻¹ (X–H stretch) on 132 values; it is
   reproduced by a committed script before it is built on. **Reproduced 28 Nov, 11:17:** `probes/vibfreq_ceiling.py` (35 tests; reviewed, every table cell recomputed independently) on the dataset's 132 experimental fundamentals of six rings, record `probes/results_m1/vibfreq_ceiling_2026-11-28/ceiling.{md,json}`. Leaving one molecule out, the best of offset, scale and affine per kind leaves a mean absolute error of **4.6 cm⁻¹ out of plane** (38 modes; median 2.8; 16 within 2 cm⁻¹), **5.2 other in plane** (70; median 3.6; 19 within 2) and **10.9 X–H stretch** (24; median 8.4; at most 3 within 2); without any correction 9.2, 26.3 and 137.3. Fitted on all six molecules at once the errors are 4.4, 5.1 and 9.5: the bound is not an artefact of leaving one out. The referee's X–H and in-plane numbers are reproduced to the digit; his out-of-plane 5.1–5.8 counted two of furan's in-plane modes as out of plane (40 against 38). What it supports: a correction of one or two numbers per kind does not reach 2 cm⁻¹ on this dataset. What it does not separate: mode-specific anharmonicity (with resonances in the stretches), the harmonic values' own error, and the dataset's pairing and labels — furan and pyrrole each seem to have two labels exchanged, several values are rounded, six rows look mis-paired; with those reassigned and removed the reviewer still finds 3.8–4.0, 4.6 and 10.9.
2. The **group-theory audit** of section 3 for every admitted molecule.

## 7. Five differences per mode

On every ring, CC being affordable there:

| | difference | what it measures |
|---|---|---|
| a | network harmonic − our reference harmonic | the network (test side: unseen rings) |
| b | our reference harmonic − higher-level harmonic | the reference; the higher level carries a stated floor of its own |
| c | our anharmonic shift (ν − ω) − a higher-level shift | the anharmonic step, level against level |
| d | deperturbed − variational | the resonance treatment |
| e | prediction − measurement, less a to d | **unexplained** — not 'anharmonic error' |

The terms must add up to the total within 0.1 cm⁻¹ per mode (a bookkeeping check). Higher-level harmonic: the published
CCSD(T)-F12c values where they exist (pyridine, pyrrole, pyrazine, furan, both oxazoles), their geometry and basis read from
the paper first; for the other rings our own at a level fixed in section 12 after two or three published values are
reproduced. Higher-level shift: a published quartic force field where one exists (furan, pyrrole, thiophene:
[Burcl, Handy & Carter 2003](https://doi.org/10.1016/S1386-1425(02)00421-3); the azines and benzene:
[Boese & Martin 2004](https://doi.org/10.1021/jp0369589), [Barone 2004](https://doi.org/10.1021/jp0497662);
furan and pyrrole: [Barone 2004b](https://doi.org/10.1016/j.cplett.2003.11.066)).

## 8. Statistics

Per kind (out of plane; X–H stretch above 2300 cm⁻¹; other in plane — the product's own family rule) and per statement:

- the **per-molecule table** is the primary display: signed mean and mean absolute error per molecule and kind;
- over the molecules: signed bias, MAE, RMSE, the 95th percentile of the absolute error, the share within 2 cm⁻¹;
- the **interval**: a 95 % t-interval on the per-molecule mean absolute errors, n − 1 degrees of freedom (ten molecules: nine);
  a bootstrap over molecules only as a second figure, with the remark that it covers too little at this n;
- '**at most 2 cm⁻¹**' is written only when the interval's upper bound is below 2. Otherwise the estimate with its interval
  is the result.

The product's number is the seed mean of the release recipe; the spread over seeds is reported beside it.

## 9. The correction (the third way), bounded

On the choose, trained and anchor molecules only, and only on **network-bypassed** predictions (reference harmonic plus
anharmonic step): the network's error is near zero there by construction and a correction fitted through it would not carry.
At most **one parameter per kind**, each with a named physical reason (for instance an offset for out-of-plane modes while the
anharmonic step is off for them). The uncorrected chain is always printed beside the corrected one. If section 6's ceiling
stands, this correction is not expected to reach 2 cm⁻¹; it is kept as a measured statement of what a correction of this kind
can do, not as the route.

## 10. The registered null, and the ladder towards size

**Null.** Scaled B3LYP with the same number of parameters, fitted on the same molecules as section 9. The chain must beat it
on the test side beyond the molecule-level interval, or the claim of an advantage over scaling is withdrawn. (A scale factor
is a baseline here, never a product.)

**Ladder**, a third scoreboard, each rung with its own uncertainty; most rungs are anchors, so they test reference plus
anharmonic step with the network bypassed, and the page says so:

1. rotationally resolved origins of two-ring systems — quinoline, isoquinoline, quinoxaline, quinazoline, azulene,
   naphthalene, indole, biphenyl, and pyrene's ν68: a list of signed errors, no mean;
2. naphthalene's 20 infrared-active gas-phase fundamentals;
3. the cold-jet FELIX band centres (`probes/measured_spectra/cold_jet_bands_2026-11-28.csv`, 550–2000 cm⁻¹) with a registered
   centre uncertainty u = max(2 cm⁻¹, a quarter of 1 % of the frequency): the share of bands within u, and z = error / u;
4. the signed error against the number of carbon atoms across the rungs: a trend or its absence is the only bridge to
   30–80 C that the measurements allow.

The C–H-stretch lists of the cold-jet papers are resonance polyads (naphthalene: 23 lines for four infrared-active
fundamentals) and are no rung of the 2 cm⁻¹ ladder; the whole-spectrum comparison is reported there.

## 11. The sentences, fixed now

With the blanks filled by the read:

- 'The network reproduces its reference to __ cm⁻¹ [__, __] on held-out molecules up to __ carbon atoms.'
- 'The reference chain, with the network bypassed, reproduces __ assigned gas-phase fundamentals of __ aromatic rings of at
  most 11 heavy atoms to __ cm⁻¹ mean absolute error [__, __], 95th percentile __; of this, __ is attributed to the harmonic
  reference, __ to the anharmonic step and __ is unexplained.'
- 'On __ rings no network of ours had seen, the product reproduces the measured fundamentals to __ cm⁻¹ [__, __] per kind.'
- 'For 30–80 carbon atoms no measurement tests below 5–17 cm⁻¹ outside the C–H stretch; on the available bands the
  predictions lie within the experimental uncertainty for __ of __.'

Not written, whatever the numbers: '2 cm⁻¹ accuracy' or 'spectroscopic accuracy' without the comparator; any sentence that
places the network-against-reference number beside the word 'experiment'. To the supervisor it goes as a choice of comparator
with our numbers beside each, not as a verdict on her goal.

## 12. Open before this is the registration

1. The band table of section 3 for the ten test rings, the two choose rings and the anchors — needs the seven papers asked
   for on 28 Nov (Klots 1994, 1995 ×3, 1998; Chawananon 2022, 2025) and the originals behind VIBFREQ1295's rows.
2. Whether thiophene, pyrimidine, s-triazine, thiazole and pyrazole have the tier A/B sets the list assumes (counts there are
   marked unverified).
3. The higher level for difference b on the rings without published values, and the reproduction of two or three published
   ones first: 'within what, against what'.
4. The anharmonic step's level for the rings, and whether it runs for out-of-plane modes by then (TASKS 53, 211).
5. Which network is 'the release network' at the read (after the retrain on repaired inputs, TASKS 287).
   **Decided 28 Nov, 22:29 (the user: 'Ja, leg vast'), with decision 66 (measurement networks measure, the release network
   ships):** the test side is read on two measurement networks and the numbers are reported side by side —
   (a) *relatives in*: the bare test rings held out of training, their substituted relatives (a test ring as the
   molecule's whole scaffold; 102 of the ideal list of 600, TASKS 339) trained on — the error on a molecule whose family
   the network knows, the product's ordinary case; (b) *relatives out*: those relatives held out as well — the error on a
   ring type it never saw, the strict lower bound. The release network then trains on all anchors, the test rings' own
   computed Hessians included; no network ever trains on a measured value of a test molecule. Every number in a report
   names the network that made it. Section 2's table says so since 29 Nov 2026 (it read 'read once, on the release network'): read once per measurement
   network; the release network's read of the test side is reported as that of a network that has seen the rings'
   computed anchors. Why two: a split with close
   relatives in training reads lower than a split by scaffold or by time (Sheridan 2013, doi:10.1021/ci400084k; Wu et al.
   2018, doi:10.1039/C7SC02664A; Yang et al. 2019, doi:10.1021/acs.jcim.9b00237; Meredig et al. 2018,
   doi:10.1039/C8ME00012C), and a claim must name the split that matches it (Kapoor & Narayanan 2023,
   doi:10.1016/j.patter.2023.100804) — DOIs checked at Crossref on 28 Nov.
6. The read script and its run on synthetic records: a molecule with a wrong count per representation, an ambiguous pair, a
   resonance-flagged mode, a tier C band, a molecule with one admitted band, two molecules only (the interval's edge).
7. ~~The ceiling reproduced by a committed script (section 6).~~ Done 28 Nov, 11:17.
8. The learning curve of the CC correction along the anchor count: it exists up to ten training anchors (21 Oct: CH-oop 7.24 → 6.25 cm⁻¹ held out, still falling) and continues as the registered read of TASKS 291 (milestones 20 to 120 on 122 training and 49 test anchors); statement 1 of section 1 is read there, not here.

## 13. What may be done before the registration stands

Everything that touches no test-side comparison: computing the rings (running: `anc2_dft_rings`), the band table, the ceiling,
the group-theory audit, the reference-against-higher-theory differences on anchors, the ladder's rungs 1 and 2 on anchors
(network bypassed), and the choose-side fits. The test side's read waits for sections 12.1 to 12.6.

## 14. What the literature says about these numbers (28 Nov, 11:17; the user: 'Is een netwerk überhaupt in staat om van zo weinig data te leren?')

A web search by an independent reader, every DOI confirmed on Crossref; 'full' means the text was read, 'abstract' only the abstract.

- **Many cheap and few expensive labels (our 1,400 and 20).** The ratios that work run from 10 : 1 ([Smith et al. 2019](https://doi.org/10.1038/s41467-019-10827-4), full: 5.2 million DFT and 500,000 CC points, part of the network frozen against overfitting) to several hundred to one ([Qu et al. 2021](https://doi.org/10.1021/acs.jpclett.1c01142), full: 250,884 MP2 and 430 CC energies, for one molecule). Ours, 70 : 1, is inside that range. The absolute numbers are not: every success used hundreds of high-level points or tens of structures of one narrow system ([Nandi et al. 2021](https://doi.org/10.1063/5.0038301), abstract: 200 CC energies for CH₄, 4,696 for twelve atoms; [Kaur et al. 2025](https://arxiv.org/abs/2405.20217), abstract). No source was found in which a correction that holds across molecules is learned from about twenty molecules. For vibrational frequencies: [Käser et al. 2021](https://doi.org/10.1021/acs.jctc.1c00249), abstract — on CC-level surfaces more than 60 % of the fundamentals of eight small molecules within 10 cm⁻¹ of experiment.
- **Learning from a handful of measurements.** A few observables shift a pre-trained model; they do not train a network ([Thaler & Zavadlav 2021](https://doi.org/10.1038/s41467-021-27241-4), full: many potentials reproduce the targets and differ on what was held out; [Röcken & Zavadlav 2024](https://doi.org/10.1038/s41524-024-01251-4), full: about 24 measured numbers beside 5,704 calculations; refining on the measurements alone took the energy error from 6 to 385 meV per atom).
- **How many test systems.** A 95th percentile is not to be trusted below about 100 points and rankings are often not significant at 200 ([Pernot & Savin 2018](https://doi.org/10.1063/1.5016248), full). Scale factors from 358 molecules still have two significant digits, because the errors are systematic ([Irikura et al. 2005](https://doi.org/10.1021/jp052793n), abstract). A two-parameter calibration on 44 compounds depends on which compounds are in it ([Proppe & Reiher 2017](https://doi.org/10.1021/acs.jctc.7b00235), abstract).
- **The molecule is the unit.** With intra-cluster correlation ρ the design effect is 1 + (m − 1)ρ ([Killip et al. 2004](https://doi.org/10.1370/afm.141), full): 200 bands of 10 molecules count as about 10 to 70 observations; with few clusters ordinary intervals are too narrow ([Cameron, Gelbach & Miller 2008](https://doi.org/10.1162/rest.90.3.414), abstract).

What follows for this protocol (the searcher's arithmetic for the second point, not a source's): (a) twenty anchors can calibrate a mostly frozen network, not teach it — the evidence to produce is a **leave-one-anchor-out learning curve** (measured to ten anchors on 21 Oct, continued by TASKS 291's registered read; row 338 was merged there); (b) one to three global parameters on about ten measured molecules have precedent, with an interval from resampling molecules; (c) ten locked test molecules give a mean absolute error known to about ± 50 % (a measured 2.0 is compatible with 0.9 to 3.1) and no tail statistic — which is why section 8 reports an estimate with its interval and claims '≤ 2' only on the interval's upper bound.
