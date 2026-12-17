# Compact PAHs screened for coverable strained out-of-plane modes on GFN2-xTB force fields — registered before the first run

**Written 20 November 2026, before any candidate's force field is computed.** TASKS 210. Nothing here buys a DFT label, changes
the corpus or touches a network; section 8 says what is the author's decision. Paths are relative to
`plans/05_delta-probed-ir-pipeline`.

> **Status (17 Dec 2026, 08:4x): superseded the day it was written, never run.** The xtb pre-screen registered here failed its own positive
> control on 20 November (`probes/results_m1/coverable_oop_screen_2026-11-20/RESULT.md`, in the data mirror): no candidate field
> was computed and the night's timetable below did not happen. The note is kept as written, as the record of that decision; the
> route TASKS 210 now names is the B3LYP mode-quartic scan of section 7, which is not registered here and needs its own note before
> it runs. Read the rest with three corrections: (1) since the five-ring merge of 17 Dec the corpus holds perylene (P3_018f8ce9da),
> benzo[a]pyrene (P3_a48efac7c7) and benzo[e]pyrene (P3_2b5a6c3201) with B3LYP minima, and triphenylene as a pending row
> (R4_fc33a5dc93) — `probes/coverable_oop_candidates.py` starts the first three from those minima; only anthanthrene and
> triphenylene start from RDKit; (2) section 6's prediction was written after the same day's control read had shown 0 of 186 modes
> reaching 0.08 at xtb, so it is not an independent prediction; (3) the read script `probes/anharmonic_coverage_screen.py` has no
> test on synthetic records with the regime's edge cases (a mode at exactly 0.08, at 2,000 cm⁻¹, a NOISY field): the scan's
> registration owes one before its first run.

## 1. The question

The pipeline's anharmonic step cannot state the fundamental of a strongly anharmonic out-of-plane mode, and the corpus holds no
mode of the useful kind to learn from. Useful means **coverable**: strained by the mode's own quartic constant, as coronene's
modes 24 and 36 are, and not by a near-cancellation against an X–H stretch. The question of this screen: **which compact PAHs
show, in a GFN2-xTB quartic force field, a mode below 2,000 cm⁻¹ with a strain of at least 0.08 that the screen calls
coverable?** Such a molecule would be worth a DFT label; the screen itself is not one.

## 2. What is known, and the finding that limits this screen

- **The criteria** (`probes/anharmonic_coverage_screen.py`, unchanged here). Strain is |ν − ω| / ω of the GVPT2 label. A mode is
  coverable when what a block of the mode and its strongest partner leaves outside, shift − (φ_iiii/8 + ½·φ_iijj/4), is at most
  0.10 × ω (`src/dpir/vpt2_domain.py`, `STRAIN_MAX`). The report lists modes with a strain of at least 0.08.
- **The screen of 13 November** (`probes/results_m1/coverage_screen_2026-11-13/coverage_screen.md`): 3,129 modes in 57 force
  fields, 8 reach 0.08, all in four substituted molecules, none coverable. On the two targets
  (`…/targets/coverage_screen.md`, strain at least 0.05): coronene's B3LYP field has mode 36 (807.1 cm⁻¹, strain 0.222,
  φ_iiii/8 +88.9) and mode 24 (642.9 cm⁻¹, 0.103, +16.2), both coverable; tetracene has none.
- **Coronene's own GFN2-xTB field does not show them.** In `…/targets/coverage_screen.json` the largest strain of coronene's
  xtb side below 2,000 cm⁻¹ is 0.021 (mode 3), and its largest φ_iiii/8 among the modes above 300 cm⁻¹ is +13.1 (mode 37,
  813.7 cm⁻¹, shift −12.4) against B3LYP's +88.9. The registered read of this note, run today on the stored xtb fields of
  coronene and tetracene in the layout the candidates will have, prints: 186 modes in 2 force fields, 0 reach a strain of 0.08
  (`probes/results_m1/coverable_oop_screen_2026-11-20/controls/read/coverage_screen.md`). B3LYP's constant is not in doubt: two
  routes agree on φ_iiii(36) = 711 against 697 cm⁻¹ (ledger, 13 Nov 15:3x).
- **So TASKS 210's reason for an xtb pre-screen does not cover the coverable kind.** 'GFN2-xTB found the same two molecules
  broken as B3LYP did' holds for B_78f8233b4c and B_410ac0fb2f, the substituted molecules whose strain is the uncoverable
  kind (both sides of each are in the 13 November table); the xtb mark catches 2 of the 6 B3LYP marks (ledger, 16 Nov 13:5x),
  and coronene's two are among the four it misses. For ordinary out-of-plane modes the two levels agree: pyrene's largest
  φ_iiii/8 is +22.8 at B3LYP and +23.4 at xtb, tetracene's +18.6 and +24.5 (`coverage_screen.json` of 13 November, both
  folders). The one known case of what we look for is exactly where they part.
- **Pyrene is already screened.** It is in the corpus (A_cce0ad25a5) with both fields, and neither has a strained mode: largest
  strain below 2,000 cm⁻¹ 0.023 at B3LYP and 0.023 at xtb. It needs no run.
- **In the corpus with B3LYP modes but without a quartic field:** benzo[ghi]perylene (D_210c3076e6), peropyrene
  (T_2f846bd4a9), ovalene (T_c874e3c6cf), hexa-peri-hexabenzocoronene (T_76dfc434db)
  (`modules/05_support_predictor/corpus/manifest.csv`). Perylene, anthanthrene, the benzopyrenes and triphenylene are not in it.
- **Measured cost of an xtb field** (`probes/results_m1/routea_2026-11-02/routea_xtb.log` and `routea_xtb.20261111-035114.log`):
  coronene, 36 atoms, 205 Hessians, 03:52:33 to 06:09:29 on 11 November, 137 min; tetracene, 30 atoms, 169 Hessians, 11:57:42
  to 13:48:59 on 2 November, 111 min; about 40 s a Hessian. Beside the training search the same field takes about 2.8 times as
  long (benzonitrile 1,831 s beside the search, `probes/results_m1/pipeline_benzonitrile_anharmonic_v3_2026-11-19/RESULT.md`
  line 17, against 656 s alone on 17 November, the estimate's basis in
  `probes/runspecs/benzonitrile_xtb_second_field_2026-11-20.json`).

## 3. The candidates and their order

`probes/coverable_oop_candidates.py table` (branch `t210-screen`) checks each SMILES against its formula, ring count and the
pattern of its rim hydrogens — how many CH groups stand alone, in twos, threes and fours — which tells the isomers apart.

| order | molecule | formula | atoms | modes | Hessians | rim CH (alone, twos, threes, fours) | start | why |
|---|---|---|---|---|---|---|---|---|
| 1 | benzo[ghi]perylene | C22H12 | 34 | 96 | 193 | 0, 3, 2, 0 | corpus D_210c3076e6, B3LYP minimum | coronene with one rim ring removed: the nearest shape to the one molecule that has such modes |
| 2 | anthanthrene | C22H12 | 34 | 96 | 193 | 2, 2, 2, 0 | RDKit | the other compact C22H12, with two lone CH groups, the 11.2 µm kind coronene lacks |
| 3 | perylene | C20H12 | 32 | 90 | 181 | 0, 0, 4, 0 | RDKit | peri-fused but its central ring is not aromatic: a contrast |
| 4 | benzo[e]pyrene | C20H12 | 32 | 90 | 181 | 0, 1, 2, 1 | RDKit | pyrene with a ring attached: a compact core against an attached ring |
| 5 | benzo[a]pyrene | C20H12 | 32 | 90 | 181 | 1, 2, 1, 1 | RDKit | its less symmetric isomer |
| 6 | triphenylene | C18H12 | 30 | 84 | 169 | 0, 0, 0, 3 | RDKit | threefold symmetric and compact without an interior carbon: symmetry against compactness |
| not tonight | peropyrene | C26H14 | 40 | 114 | 229 | 0, 4, 2, 0 | corpus T_2f846bd4a9 | next compact size above coronene |
| not tonight | ovalene | C32H14 | 46 | 132 | 265 | 2, 6, 0, 0 | corpus T_c874e3c6cf | coronene's larger sibling |

Expected time of a field of 32 to 34 atoms: about 2 h alone, up to 6 h beside the search. The night ends at 07:00 UTC on
21 November, so two fields fit, perhaps three; the first run's measured time decides, and no field is started that cannot end
by then. Ovalene (265 Hessians of 46 atoms, by the cube of the size about 6 h alone) and peropyrene do not fit tonight.

**The start geometry.** `probes/xtb_hessians_for_qff.py opt` reads two things from `ref.json`: the symbols and the geometry.
It then optimises with the xtb binary (`--opt extreme`), so the start decides only which minimum is found. A corpus molecule
starts from its stored B3LYP minimum. The others start from one RDKit embedding relaxed with MMFF94, refused unless planar
within 0.02 Å; the record says so (`start/start.json`) and names no B3LYP level it does not have.

## 4. The route

One run per molecule through `tools/runspec.py launch`, one at a time, 2 × 2 threads, under the 1,536 MB cap of
`probes/wsl_capped.sh`: `probes/anharmonic_substituted.sh second-field <id> <start> <out>`, which runs
`probes/xtb_field_for_step.sh` — `probes/xtb_anharmonic.sh` (xtb minimum, dxtb Hessians at ±0.10 along every mode, `dpir.qff`
with its noise guard) and `probes/gvpt2_labels.py --setting X`. These are the scripts of `probes/runspecs/s2_xtb.json` and
`benzonitrile_xtb_second_field_2026-11-20.json`; no new library call is made. A field the noise guard marks NOISY is not read.
No DFT runs.

## 5. The read

`probes/anharmonic_coverage_screen.py <molecule>/sets.json <molecule>/read`, unchanged, default `--strain-min 0.08`, after each
field. Per molecule the result states: atoms, modes, wall time, every mode with a strain of at least 0.08 with its frequency,
and whether the screen calls it coverable. Beside it, as description and not as a criterion: the largest strain below
2,000 cm⁻¹ and the largest φ_iiii/8 above 300 cm⁻¹, next to coronene's and tetracene's xtb values from section 2.

## 6. What the screen can and cannot say

- **A molecule with a coverable strained mode below 2,000 cm⁻¹ is selected** for the list of section 8. xtb understates
  coronene's constant sevenfold, so a mode that passes at xtb is a strong candidate.
- **A molecule without one is not cleared.** Coronene itself reads so. A null tonight says that xtb sees nothing, which is what
  it says of the molecule we know to have such modes. It is not evidence that B3LYP would find none.
- The agreement of the two levels on which molecules break rests on two molecules of the other kind.
- **Prediction, written before the run:** no candidate reaches 0.08 below 2,000 cm⁻¹ (four in five). If that holds, the
  screen has selected nothing and has measured only that GFN2-xTB cannot do this pre-screen.

## 7. What would do the pre-screen at the level that shows the effect (not run here)

The strain of coronene's modes is their own quartic constant, and `probes/mode_quartic_scan.py` measures φ_iiii of a chosen mode
from B3LYP energies along it: for coronene's two modes 17 single-point energies gave 697 and 130 cm⁻¹ against the full field's
711 and 130 (ledger, 13 Nov 15:3x). The corpus already holds B3LYP modes of benzo[ghi]perylene, peropyrene, ovalene and
hexa-peri-hexabenzocoronene. Their out-of-plane modes could be scanned that way for a few single-point energies each, with no
force field. That is DFT, so it is not for tonight's laptop, and it is not registered here; it is named because section 2 makes
it the screen this task needs.

## 8. What follows, and whose decision it is

A list for the author: each selected molecule with the price of its B3LYP quartic force field. The price basis is route A's:
coronene's 205 Hessians were forecast at about 9,000 s each on 8 threads, 129 hours on the four-lane CCX53 (ledger, 2 Nov
16:3x), at €0.855 an hour (`probes/price_large_labels.py`, line 16) about €110; a field of 34 atoms has 193 Hessians. Paid
compute stopped on 15 November (decision 63). **Nothing is bought by this registration; buying a label is the author's decision.**
