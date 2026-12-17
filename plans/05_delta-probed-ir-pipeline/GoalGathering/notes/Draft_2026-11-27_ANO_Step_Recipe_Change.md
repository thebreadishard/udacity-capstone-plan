# Draft registration: the ano-pVQZ MP2 step in the reference recipe

DRAFT, written 27 Nov 2026, 07:32, for the user's read (TASKS 320; the user, 27 Nov: 'Ja, bereid voor'). Nothing here is launched,
downloaded or paid. It becomes a registration when the user has chosen among the options under 'Decisions' and the acceptance
read below has run on synthetic records.

## The change

Every composite anchor's Hessian, at the corpus geometry:

    now:  H = CCSD(T)/cc-pVDZ + (MP2/cc-pVTZ  − MP2/cc-pVDZ)
    new:  H = CCSD(T)/cc-pVDZ + (MP2/ano-pVQZ − MP2/cc-pVDZ)

The coupled-cluster part and the MP2/cc-pVDZ rows are the ones we hold. New per anchor: its symmetry-unique DF-MP2 rows in
ano-pVQZ (Neese & Valeev 2011, doi 10.1021/ct100396y; cc-pVQZ fitting sets, step 0.005 bohr, psi4 through
`probes/dfmp2_rows.py`, the lane of the naphthalene run). It changes a label: the anchors' Hessians, then the composite registry
(decision 62), the network's training targets and the certificate's wording.

## Evidence held

- Benzene against CCSD(T)/ano-pV5Z (Semidalas & Martin 2023, doi 10.1080/00268976.2023.2263593): out of plane 30.2 → 7.1 cm⁻¹
  rms, C–H stretch 7.6 → 3.5, other in plane 8.9 → 8.9 (`PreRegistration_2026-11-25_ANO_Step_Benzene.md`, outcome USEFUL).
- Naphthalene against measured fundamentals (Martin, El-Yazal & François 1996, doi 10.1021/jp960598q): B2g 770 from −32.6 to
  +20.0 (rise +52.6, line 20.0); all 13 judged out-of-plane modes above their fundamentals, lowest +4.6
  (`probes/results_m1/ano_step_naphthalene_2026-11-26/read.md`, outcome TRANSFERS).
- What the step does not repair: 7–10 cm⁻¹ on benzene's C–H wags, which sit in the coupled-cluster part. Ideas 1 and 2 of
  TASKS 319 did not remove them (26 Nov: NO GAIN, (T) CARRIES IT).

## Step 0 — two open points, before any anchor's rows

1. **Fitting sets on an out-of-plane row.** On naphthalene the repeated row with cc-pV5Z fitting sets (an in-plane row) changed
   by up to 1.5e-4 E_h/bohr², five times the rows' symmetry spread (3.2e-5); benzene's was 2.2e-5. Test: naphthalene's two
   out-of-plane rows that carry B2g 770 once more with cc-pV5Z fitting sets (about 1.6 h each on a CCX33), and the composite's
   out-of-plane frequencies with those rows swapped in. Lines: no judged mode moves by more than 1.0 cm⁻¹ → cc-pVQZ fitting sets
   stay; more than 1.0 → the recipe uses cc-pV5Z fitting sets (16 % more time per row on naphthalene) and the bill below rises
   by that.
2. **Au 581 at +48.6 above its fundamental** (from +17.5; benzene's out-of-plane harmonics lie 5 to 22 above theirs). Desk
   work, no run: the mode's character and its assignment in the measured list, the same difference at B3LYP and at the control,
   and whether the pairing by frequency order inside the species holds for it. The step is not adopted for fused rings while
   this stands unexplained; a wrong assignment in the measured list would close it.

## Step 1 — basis files for the other elements

The held file has H and C only. Needed from the Basis Set Exchange: N (11 anchors), O, S, F, Cl. Each is checked as the H/C file
was: the family check (its functions are members of the larger sets), and one small molecule's SCF and MP2 energies equal in
psi4 and pyscf to 1e-8 E_h. Whether ano-pVQZ exists there for S and Cl is not yet looked up. A download is on the user's word.

## Step 2 — pilot on three anchors

pyridine (the first with nitrogen, the cheapest), indole (48 rows, no symmetry beyond the plane) and anthracene (the largest:
1,070 functions; naphthalene's 790 peaked at 20.7 GB, so it needs the 64 GB machine). Their measured minutes per row replace the
estimate below before the rest is launched. One thing to measure in the pilot: naphthalene's rows used 2.2 of 8 cores (146 GB
written to disk per run), so the row is bound by disk or memory, not by cores; one pilot row with all integrals in memory on the
64 GB machine says whether the time per row falls.

## Acceptance per anchor (the read; to be run on synthetic records before this is a registration)

Built with `cc_composite_full_check.py build`, read against the anchor's current composite:
- the water check of the lane passes on the server (1e-6 a.u.);
- symmetry spread of the ano-pVQZ rows at or under 1e-4 a.u. (azulene's known exception is judged against its own cc-pVTZ spread);
- the composite is VALID (no imaginary mode), by the registry's own rule;
- where measured fundamentals are held: no out-of-plane harmonic above 300 cm⁻¹ more than 5.0 below its fundamental;
- reported, not judged: every mode's move from the current composite, by family.
An anchor that fails keeps its current composite and gets a row of its own; nothing is promoted by hand.

## Step 3 — into the product

New entries in the composite registry under a tier of their own (ANO), the cc-pVTZ entries kept. A measurement network on the
ANO labels against one on the current labels under decision 57's composite rule; release networks (decision 66) follow that
read. The certificate's wording names the recipe. For 20 January: only what this delivers, with these numbers.

## Bill (estimate)

Scaled from naphthalene's measured 82 min per row on a CCX33 (8 threads) with the third power of the number of basis functions;
benzene (24 min on the laptop) and naphthalene together give an exponent near 2.8. Low-symmetry anchors and second-row elements
are not measured: read every figure as right within a factor of two. S and Cl are taken as 59 functions (not checked). Rates:
CCX33 € 0.2219/h, CCX43 € 0.4423/h (Hetzner's price-adjustment table, excluding VAT; not confirmed on the live price page).

| anchor | corpus id | formula | rows | functions | hours | machine | € |
|---|---|---|---|---|---|---|---|
| pyridine | A_6e858b26e5 | C5H5N | 21 | 480 | 6 | CCX33 | 1 |
| benzonitrile | A_3100da3761 | C7H5N | 27 | 590 | 15 | CCX33 | 3 |
| anthracene | A_a1e6ec1862 | C14H10 | 21 | 1070 | 71 | CCX43 | 32 |
| quinoxaline | A_7aa232d4e9 | C8H6N2 | 24 | 730 | 26 | CCX33 | 6 |
| quinoline | A_ff98e1160d | C9H7N | 51 | 760 | 62 | CCX33 | 14 |
| isoquinoline | A_d09f8d1ef8 | C9H7N | 51 | 760 | 62 | CCX33 | 14 |
| azulene | A_d9139359ab | C10H8 | 33 | 790 | 45 | CCX33 | 10 |
| acenaphthylene | A_45187bb7c8 | C12H8 | 33 | 900 | 67 | CCX33 | 15 |
| indole | A_76e053ce6a | C8H7N | 48 | 705 | 47 | CCX33 | 10 |
| quinazoline | A_d295f2fa80 | C8H6N2 | 48 | 730 | 52 | CCX33 | 11 |
| indene | A_90df3e4aa9 | C9H8 | 48 | 735 | 53 | CCX33 | 12 |
| pyridine+OH | B_02d75f732a | C5H5NO | 36 | 535 | 15 | CCX33 | 3 |
| pyridine+SH | B_00e041576d | C5H5NS | 36 | 539 | 16 | CCX33 | 3 |
| fluorobenzene | B_8b12a55d3a | C6H5F | 24 | 535 | 10 | CCX33 | 2 |
| pyridine+F+F | B_0a7c8c539f | C5H3NF2 | 21 | 530 | 9 | CCX33 | 2 |
| pyridine+F+F | B_0d3f41fdd7 | C5H3NF2 | 33 | 530 | 14 | CCX33 | 3 |
| pyridine+F+Cl | B_119d605f16 | C5H3NFCl | 33 | 534 | 14 | CCX33 | 3 |
| benzene+Cl | B_1ed01fda1b | C6H5Cl | 24 | 539 | 10 | CCX33 | 2 |
| quinoxaline+F | A2_06067133dc | C8H5N2F | 48 | 755 | 57 | CCX33 | 13 |
| indole+F | B_172a24dc77 | C8H6NF | 48 | 730 | 52 | CCX33 | 11 |
| quinoxaline+Cl | A2_2f5e215666 | C8H5N2Cl | 48 | 759 | 58 | CCX33 | 13 |
| isoquinoline+F | B_0d3c79f4c4 | C9H6NF | 51 | 785 | 68 | CCX33 | 15 |

- All 22 composite anchors: about 829 machine-hours, about € 200.
- Without the nine anchors that carry F or Cl (out of the supervisor's range since 25 Nov): about 537 hours, about € 135.
- Step 0's two rows: about 3 hours, under € 1. The pilot (pyridine, indole, anthracene): about 124 hours, inside the totals.
- Rows are independent, so the wall time is the hours divided by the number of machines.
Benzene is a full CCSD(T)/cc-pVTZ anchor, not a composite; its ano-pVQZ rows are held (recipe 5). Naphthalene's are held.

## Decisions for the user

1. Step 0 now (one CCX33 for about 3 hours), or with the pilot.
2. The download of the N, O, S, F, Cl files.
3. Scope: all 22, or the 13 without F and Cl.
4. The anchors of the running waves (anc1–5): the ano-pVQZ rows from the start, or after this read.

## Step 0, point 1, registered (27 Nov 2026, 07:50, before its rows exist; the user: 'Ja, stap 0')

- **Rows:** displacements 11 (z of the fusion carbon) and 38 (z of a hydrogen of the second kind) of naphthalene's plan, with
  cc-pV5Z fitting sets, everything else as the run of 26 Nov. In the ano-pVQZ composite they carry 0.48 and 0.28 of the B2g 770
  mode's mass-weighted vector (the third carrier, displacement 2, 0.20). Run spec `probes/runspecs/ano_step0_fit5z_oop.json`.
- **Read 1, the elements:** the largest change of any element of each of the two rows against the same row with cc-pVQZ fitting
  sets, beside the in-plane row's 1.5e-4 E_h/bohr² and the rows' symmetry spread 3.2e-5.
- **Read 2, the frequencies:** the MP2/ano-pVQZ Hessian built once from the 15 rows as they are and once with these two rows
  replaced, each through the same symmetry build; the composite's 13 judged out-of-plane modes in both. A planar molecule's
  out-of-plane block is built from the out-of-plane rows alone, so with two of its five rows replaced the block is mixed: the
  read gives the modes these two orbits carry, and it is a lower bound on the fitting sets' effect for the others.
- **Lines** (as in the draft): no judged mode moves by more than 1.0 cm⁻¹ → HOLDS, cc-pVQZ fitting sets stay, said with the
  mixed block's limit; any judged mode by more than 1.0 → MOVES, the recipe takes cc-pV5Z fitting sets. NO OUTCOME: a replaced
  build with an imaginary mode, modes that do not sort into the species, or a row file of another level or geometry.
- Under HOLDS the other three out-of-plane rows (about 5 h more) make the block whole; that is the user's choice.

## Step 0, point 2 (Au 581): answered at the desk (27 Nov, 07:56)

Naphthalene's mode paired with the measured Au 581 lies 48 to 68 cm⁻¹ above 581 at every level that has no basis-set fault out of plane — B3LYP +52.5, ωB97X +68.2, MP2/ano-pVQZ +59.6, the ano-pVQZ composite +48.6 — while the other twelve judged modes lie +4 to +24 above their fundamentals at B3LYP and +5 to +28 with the ano-pVQZ composite. The ano-pVQZ mode vector and the B3LYP one are the same mode (overlap² 1.00 for all fifteen out-of-plane modes). So the outlier sits in the measured list's value, not in the step: four levels agree on about 630–650. Au modes are silent in D2h (neither infrared nor Raman active), so 581 cannot be a direct gas-phase band; one literature search did not find a paper that discusses this value, so that part stays unconfirmed (`probes/results_m1/ano_step_naphthalene_2026-11-26/au581_desk.{py,txt}`). Consequence for the recipe: Au 581 is no reason to hold the step back for fused rings;
for the read of 27 Nov it means the measured Au 581 is not a counterpart to judge by. The outcome TRANSFERS does not rest on it
(its lines are the rise of B2g 770 and no judged mode more than 5.0 below).

## Step 0, point 1 — amendment 1 (27 Nov 2026, 08:01, before the rows exist): what the independent review of the read changed

The review of `probes/ano_fit_check_read.py` and its tests gave 11 findings. The rows, the two reads and the line of 1.0 cm⁻¹
are unchanged; two sentences of the registration above were wrong and are replaced.

- **'A lower bound' is withdrawn.** The symmetry build averages H with its transpose, so an element that couples a replaced
  orbit to one that is not carries half the change. The reviewer's test with a known change of the whole block: truth 1.54
  (MOVES), all five rows 1.50, rows 11 and 38 alone 0.89 (HOLDS); per mode the two-row move was at times larger than the truth
  or of the other sign. So with two rows: **a MOVES shows that the fitting sets matter; a HOLDS is not a verdict** until the
  other three rows are replaced. The outcome sentence says so, and the record gives each mode's share on the replaced orbits.
- **'Built from the out-of-plane rows alone' is withdrawn.** The corpus frame is tilted: the plane's normal has cosine 0.988
  along z, so about 2 % of the out-of-plane block comes from the x and y rows, also when all five z rows are replaced, and a z
  row's element changes include in-plane elements. The read computes the normal, refuses a frame under cosine 0.95 and says the
  cosine with the outcome.
- **The rows read are the rows named.** The lane's file lists the whole plan and gains a row at a time; the read takes the rows
  that are there and refuses a file that does not hold exactly rows 11 and 38 (a file in the making would have read as a
  result). The first version would have stopped on the real file with a KeyError; its synthetic files had another layout than
  the lane's, and are rebuilt in the lane's.
- **NO OUTCOME** is written for a build that cannot be read, naming which build. A fit file of another level, geometry or row
  set, a damaged row and a row of another length are refused before any record: a wrong input, not an outcome of the test.
- Added to the record: psi4's version for both files, the overlap² of each mode's two vectors (a pair under 0.5 is named).
- Synthetic cases through the real path, lane layout: unchanged rows 0.00 HOLDS; noise of 1.4e-4 +3.04 MOVES (Au 841, share on
  the replaced orbits 0.61); a 2 % larger row +5.92 MOVES; an imaginary mode NO OUTCOME; refused: a non-finite row, the run's
  real in-plane fit file, a file with row 11 only, a row of 27 values.

## Scope: the 13 anchors without F or Cl (27 Nov, 15:41)

The user: 'We zouden bepaalde atomen, zoals F en Cl, toch niet meer doen?' — the supervisor's goals of 25 Nov set the elements to
C, H, N, O, P, S, with F and Cl out. So decision 2 of this draft is settled: the 13 anchors without F or Cl (about 540
machine-hours, about € 135, within a factor of two); the nine with F or Cl get no ano-pVQZ rows. Decision 1 narrows with it: basis
files for N, O and S (P when an anchor with phosphorus exists), none for F or Cl. Still the user's: the word for that download,
and whether the anchors of the running waves get ano-pVQZ rows from the start.

## Step 0, point 1: outcome HOLDS (27 Nov, 15:57)

All five rows along z of naphthalene's plan (2, 8, 11, 32, 38) in ano-pVQZ with cc-pV5Z fitting sets, read by the registered line: the rows change by up to 1.1e-4 to 2.2e-4 E_h/bohr² against the same rows with cc-pVQZ fitting sets, and the largest move of a judged out-of-plane mode is +0.10 cm⁻¹ (Au 970 and B2g 980; B2g 770 −0.07; line 1.0), every overlap² 1.00 — **HOLDS**: the recipe keeps cc-pVQZ fitting sets. Stated limit of the read: the corpus frame's axis has cosine 0.988 along the plane's normal, so about 2 % of the out-of-plane block comes from rows not replaced; the mixed build's symmetry spread is 4.0e-4 against 3.2e-5 (`probes/results_m1/ano_step_naphthalene_2026-11-26/step0_five_rows/read_five_rows.{md,json}`). Ano1 fetched whole again: `FETCHED ano1_naphthalene_step0 52 files 2514169 bytes sha256-checked 2026-11-27 15:56:41` (`…/server_full_step0/`); the server may be deleted by the user.

## Step 1: basis files for N, O and S (27 Nov, 15:57)

The user: 'Ja, download N, O en S' — ano-pVQZ for H, C, N, O, S from the Basis Set Exchange API (psi4 and NWChem format and the reference list, fetched 15:44:21, in `probes/results_m1/ano_step_recipe_2026-11-27/basis/`; psi4 file sha256 40be76c1…); its H and C blocks are byte-identical to the file of 25 Nov; psi4 1.10.2 builds 199 functions on HSNO from it, cc-pVQZ's count. The comparison of SCF and MP2 energies between psi4 and pyscf on that molecule (`basis_check.sh` beside the folder) was still running at this stamp.

## Step 2: pyridine launched (27 Nov, 16:34)

Run `ano_pilot_pyridine` on ano1 since 16:32 (the user: 'Ja, start de proef met pyridine op ano1'): pyridine's 21 DF-MP2 rows on the plan, geometry, step and frozen count of its carried composite's own row file (`--like composite_rows_2026-10-07/mp2_rows_pyridine_ccpvdz.npz`), at cc-pVDZ (the step's lower end), cc-pVTZ (the control against the conventional rows of 7 Oct) and ano-pVQZ with cc-pVQZ fitting sets, into `/root/ano2/rows_pyridine/`; end line '=== PILOT pyridine all rows done'; estimate 7 h (18 min per ano-pVQZ row, scaled from naphthalene, not measured). Before the launch: psi4 1.11 on the server builds 480 functions on pyridine from the new file, cc-pVQZ's count (`probes/results_m1/ano_step_recipe_2026-11-27/basis_count_check.py`, PASS); the cc-pVDZ rows ran at 5 s each in the first minute. Step 1's check — the file read by two programs: pyscf 2.14.0 builds cc-pVQZ's contraction for H, C, N, O and S from it and gives SCF −527.3963375992, MP2 −528.1809919061 E_h on HSNO; psi4's conventional run on one thread had not finished in 70 minutes (generally contracted integrals) and was stopped; relaunched on eight threads as run `ano_basis_check_hsno` (laptop, 16:34). The psi4 energy is owed; the pilot was launched before it, on the function count, the byte-identical H and C blocks and pyscf's contraction read — not on the 1e-8 comparison.

**Owed before pyridine's rows are read:** the acceptance read as a script (control: DF-MP2/cc-pVTZ composite against the conventional one within 0.5 cm⁻¹ per group; symmetry spread at or under 1e-4; composite VALID; moves by family), run on synthetic records, reviewed, and this draft committed as the registration.

## Step 2: the pilot's read, registered before pyridine's rows are read (27 Nov, 16:46)

`python probes/ano_anchor_read.py <mol_id> <run dir> <out prefix>`. (1) The reference composite rebuilt from the files the carried composite names repeats the carried frequencies within 0.01 cm⁻¹, or nothing is read. (2) The control — the cc-pVTZ step from the run's DF-MP2 rows — repeats the reference within 0.5 cm⁻¹ rms in every family (out of plane, X–H stretch above 2300 cm⁻¹, other in plane); otherwise NO OUTCOME and the ano-pVQZ composite is not judged. (3) ACCEPTED when the symmetry spread of the cc-pVDZ and of the ano-pVQZ rows is at or under 1e-4 a.u. and the composite has no imaginary mode; otherwise REFUSED and the anchor keeps its current composite. Reported, not judged: every mode's move from the reference, by family, with the overlap² of the paired mode vectors. Not judged by this read: the line on measured fundamentals (none are held for these anchors).

What the read refuses, found by the independent review's survey of the 23 carried composites: a molecule that is not planar (indene, by its CH2 hydrogens), a composite built in a plane frame (anthracene, whose CCSD(T)/cc-pVDZ source is also IMAGINARY) and a CCSD(T) Hessian that is not VALID (benzonitrile). For 18 of the 23 the composite's own rows are already DF-MP2, so there the control measures the run's repeatability, not the DF swap; the page says which. With the plane as the only symmetry operation (indole and most later anchors) the spread line is a weak check, and the page says so. Consequence for the pilot: pyridine and indole can be read; **anthracene cannot be read until the read takes a plane-frame composite on an IMAGINARY cc-pVDZ source** — to be built and registered before anthracene's rows are launched.

Run through its real path on eight synthetic run folders made from pyridine's rows of 7 Oct: unchanged rows → ACCEPTED, every move 0.00, pin passing; ano rows stiffer by 2 % → ACCEPTED with moves of 8–32 cm⁻¹ reported; cc-pVTZ rows off by 1 % → NO OUTCOME (4.2 / 15.9 / 6.3 rms); noisy ano rows → REFUSED on the spread (1.0e-2); strongly negative ano rows → REFUSED, imaginary; a NaN, a missing row and cc-pV5Z fitting sets → refused by name. Reviewed by a fresh agent before landing (14 findings, none a blocker for pyridine, all answered: planarity refusal, the X–H line lowered from 2800 to 2300 for S–H, missing-key refusals, basis and frozen-count checks across the composite's files, the cc-pVDZ spread judged too, the control's weak pairs reported, the page's wording; tests 25 → 54; the answers were not re-reviewed).

## Step 1: the basis file read by two programs — agrees (27 Nov, 18:15)

Run `ano_basis_check_hsno` (laptop, launched 17:03, ended 18:15, four threads, psi4 at 2 GB under a 12 GB cap) on HSNO, 199 functions, conventional integrals, all electrons correlated: psi4 1.10.2 SCF -527.3963375992, MP2 -528.1809919045; pyscf 2.14.0 SCF -527.3963375992, MP2 -528.1809919061 E_h. The SCF energies agree to the last printed digit (1e-10), the MP2 energies differ by 1.6e-9 E_h, inside the 1e-8 line; the contractions per element match cc-pVQZ's (H [4s3p2d1f], C/N/O [5s4p3d2f1g], S [6s5p3d2f1g]). The file with N, O and S is read the same way by both programs. The pyridine pilot was launched before this result (on the function count and the byte-identical H and C blocks); it stands. Cl and F are not in the file and not in scope.

The three earlier launches (16:34, 16:40, 16:51; eight threads, psi4 at 6 GB, cap 10 GB) were killed by the kernel's OOM
killer about a minute in (journal 16:53:02) — not by a WSL fault, as the ledger entry of 16:46 has it.

## Step 2: pyridine read (28 Nov, 02:32)

**ACCEPTED** on the lines registered above — run `ano_pilot_pyridine` ended on ano1 (exit 0, 27 Nov 16:32 – 28 Nov 02:31 laptop time), fetched with a FETCHED line (9 files, sha256-checked) into `probes/results_m1/ano_pilot_pyridine_2026-11-27/`, read by `probes/ano_anchor_read.py` on the registered lines (`read_pyridine.{md,json}` there). (1) The reference composite repeats the carried one within 0.0000 cm⁻¹. (2) Control, the cc-pVTZ step from DF-MP2 rows against the carried conventional-MP2 rows: rms 0.21 (out of plane), 0.04 (X–H stretch), 0.26 cm⁻¹ (other in plane), line 0.5. (3) Symmetry spread 9.0e-6 (cc-pVDZ) and 1.1e-5 a.u. (ano-pVQZ) over four operations, line 1e-4; no imaginary mode (lowest 381.9 cm⁻¹). Reported, not judged — the ano-pVQZ composite's move from the carried cc-pVTZ one: out of plane rms 5.29 (largest +11.31, at 1004 cm⁻¹; all eight modes up), X–H stretch rms 5.00 (all five down, −4.0 to −5.9), other in plane rms 5.84 (largest −13.09 at 1286, then −9.69 and −9.06 at 1633 and 1623 cm⁻¹); every mode paired with overlap² ≥ 0.99. The directions are benzene's and naphthalene's (out of plane up, C–H stretch down); whether the moves are improvements is not shown by this read, which holds no measured fundamentals. Price: 27.7 min per ano-pVQZ row (21 rows in 9.7 h, 1,619–1,679 s each) against the 18 min scaled from naphthalene — 1.5 times the estimate, inside the bill's factor of two; the cc-pVDZ and cc-pVTZ rows took 2 and 7 minutes together. The anchor's carried composite is unchanged: adoption is the registration's step after the pilot of three.
