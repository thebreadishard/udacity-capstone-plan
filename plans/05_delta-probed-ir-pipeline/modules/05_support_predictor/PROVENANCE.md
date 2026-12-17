# Module 05 — provenance and status (project notes)

## What was verified on 2026-09-12 (no download made)

| item | record | verified via |
|---|---|---|
| Hessian QM9 paper | Williams, N. J., Kabalan, L., Stojanovic, L., Zolyomi, V., & Pyzer-Knapp, E. O. (2025). *Scientific Data*, DOI 10.1038/s41597-024-04361-2 (arXiv:2408.08006, 15 Aug 2024) | Crossref, arXiv |
| Hessian QM9 data | figshare, DOI 10.6084/m9.figshare.26363959 (v4, **6,294,531,943 bytes ≈ 6.29 GB**); 41,645 molecules, ωB97x/6-31G* Hessians in vacuum, water, THF, toluene | DataCite |
| Fixture | `probes/results_dryrun/benzene/stageA_hessians.npz` (B3LYP → BHHLYP, 6-31G*, M = 30; `D2_direct_Q`), sha256 `f6e4d4b3…`; `benzene_quick` is the same tensor | local |

## Download done (2026-09-12, user's permission given in chat)

Figshare file 49271011 `hessian_qm9_DatasetDict.zip`, 6,281,831,499 bytes, md5 `f3e36130e5cc47021ab403767a19ddf7`
(matches the figshare record), sha256 `ce595041d718b2df…`; fetched detached (`data/hessian_qm9/fetch_hessian_qm9.ps1`,
resumable curl). The archive holds four splits (vacuum, thf, toluene, water; 9.47 GB unpacked); **only `vacuum/`
is extracted** (2.37 GB, five Arrow stream shards, read with pyarrow). Inventory printed by
`m05/inspect_hessian_qm9.py` → `out/HESSIAN_QM9_SUMMARY.md/.json`: **41,645 molecules**; fields energy, positions,
atomic_numbers, forces, frequencies (n×2), normal_modes, hessian (N,3,N,3; symmetric), label (`dsgdb9nsd_…`, the QM9
index); heavy atoms 1–9 (36,027 molecules with nine); **aromatic-like composition proxy (n_C ≥ 6, n_H ≤ n_C): 2,120
molecules (5.1 %)**, labels saved — an upper bound for the recomputed B3LYP subset, not its size. Units and
conventions of the fields are to be taken from the paper before use (not yet read; owed). The record metadata is
kept in `out/figshare_record_26363959.json`; the archive and shards stay out of git.

*(Written 12 September.)* The corpus did not exist yet on that date; the list below is the 12 September list of what was owed, and the dated notes from 22 September onwards record what was delivered (the releases in `data/corpus_release/RELEASES.md`).

## Owed, and by whom

1. ~~The download~~ — done 2026-09-12 (above). **Paper read the same day** (arXiv 2408.08006 text, 7 pp.; methods,
   data records, Table 1): NWChem, ωB97X/6-31G*, geometries optimised in vacuum with NWChem defaults, **numerical
   Hessians by finite differences with 0.01 a.u. displacement** (their test: 0.005/0.01/0.02 a.u. changed
   frequencies by < 15 cm⁻¹ on average — the numerical noise floor of these Hessians, to be remembered when Δ₂
   labels are thresholded); SCF converged to 10⁻⁶ eV; only H, C, N, O (fluorine dropped); 41,645 of the 133,885 QM9
   molecules chosen by UMAP + farthest-point sampling. **Units (Table 1):** positions Å, energy eV, forces eV/Å,
   Hessian eV/Å², frequencies cm⁻¹, normal modes dimensionless (3N × 3N). The file's `frequencies` field is 3N × 2,
   not the paper's 3N × 1 — **checked 2026-09-12 by reconstruction**: mass-weighting the stored Hessian (eV/Å²,
   isotopic masses) and diagonalising reproduces column 0 to within 0.4 cm⁻¹ (e.g. 3563.6 vs 3563.3) and gives
   negative eigenvalues exactly where column 1 is non-zero (109.9, 80.0, 67.6 cm⁻¹ imaginary in the example), so
   **column 0 = real frequency, column 1 = magnitude of an imaginary frequency**. The translations and rotations are
   *not* projected out: the example's six lowest modes are three imaginary (68–110 cm⁻¹) and three small real
   (12–117 cm⁻¹), the signature of an unprojected numerical Hessian. Any Δ₂ built from these Hessians must project
   out translation and rotation first, and the ~15 cm⁻¹ displacement sensitivity the paper reports is the noise
   floor for its labels. Ring detection is done from geometry (`m05/ring_survey.py`, bonds from covalent radii, cycle
   basis of the bond graph, planarity 0.1 Å RMS), so no QM9-SMILES download is needed. **Result
   (`out/HESSIAN_QM9_RINGS.md`, 2026-09-12): 36,760 molecules (88 %) contain a ring, but only 66 (0.2 %) contain an
   all-carbon aromatic six-ring — benzene itself once — while 6,055 (14.5 %) contain a planar conjugated five- or
   six-ring of C/N/O (pyridine-, pyrrole-, furan-like included).** Ring sizes in the cycle basis: 3: 18,884; 4: 11,305;
   5: 17,388; 6: 8,900; 7: 4,222; 8: 2,137; 9: 556. **Consequence for the plan's "aromatic-heavy subset"
   (Capstone_Mapping §M05):** with at most nine heavy atoms and a UMAP/farthest-point selection, Hessian QM9 holds
   almost no benzene-ring chemistry; the realistic over-represented class is *conjugated and heteroaromatic rings*,
   and the PAH held-out set is even further off-distribution than the mapping assumed. This goes to the user as a
   decision input (subset definition: 66 all-carbon rings + the 6,055 conjugated rings, or the conjugated class alone);
   it changes no frozen text by itself.
2. **The recomputed B3LYP subset** — laptop compute with the plan's psi4 deck; benzene took 388 s on the
   laptop (dry run 2026-09-05), QM9 molecules are smaller (≤ 9 heavy atoms), so the ~1,000-molecule
   figure in the memory notes is an order of magnitude, not a plan number. **The subset size is fixed by
   a dated note** after the naphthalene dry run prints its Hessian timing and the machine is decided (P13).
   Not while an anchor job runs.
3. ~~**The Zenodo release** of the corpus~~ — **dropped 18 Oct 2026 (the user)**: the releases are public in this repository and, since 27 September 2026, in the plan's public GitHub repository with their
   manifests, which meets the rubric's 'publicly available'; a DOI for these data comes with paper D's data release.
4. **Reading-2 fallback** — a second public Hessian source, to be searched and verified; none named.
5. **The label threshold θ** and the P3 effect size — pilot-note item 5 (RECIPE gives θ = 0.1 as candidate).
6. The notebook (`deep_learning.ipynb`), the report in the APA template with the nine prescribed sections,
   the three required sentences (Capstone_Mapping §M05), and the student's pass.

## What the smoke test showed (code path only, not a result)

Fixture benzene: 30 modes, 435 possible pairs, 10 positive pairs at θ = 0.1; baseline network
117,569 parameters; twenty steps on one molecule bring the weighted BCE from 1.36 to 0.58 in 0.3 s on
CPU; the implied pattern count at recall 0.9 is printed. None of this generalises; it proves that
tokens, labels, model, loss and the K-metric run end to end.

## Files

- `RECIPE.md`, `README.md`, `m05/build_corpus.py`, `m05/model.py`, `m05/smoke_test.py`, `requirements.txt`.
- `data/` is git-ignored (fixture corpus and smoke-test JSON are regenerated by the two commands in the README).

## Skeleton of the deliverables (2026-09-12, evening)

`notebook/make_notebook.py` writes `deep_learning.ipynb` in the rubric's order (load/preprocess · baseline Transformer · one
controlled comparison · training outputs · evaluation · example behaviour · summary). Cells marked FIXTURE run on the benzene
dry-run tensor (code path only); cells marked STUB raise until the corpus exists — the submitted notebook must not contain
them. `REPORT_OUTLINE.md` maps the nine required report sections to their number sources. Neither was executed or
filled: both wait for the corpus factory's timing test (after the anchor job) and the dated subset-size note.

## Dated status note, 2026-09-22 07:1x

The scaffold of 12 September is overtaken on four points, recorded here so that nobody reads the old status as current: the corpus
factory runs (layer A 39 molecules done; layer A2 = E6, 4 × 50 on Hetzner since 19 September, phase 1 ≈ 23 September); the E-series of
19 September moved the target from a per-mode support bit to the family block (diagonal plus couplings) after E4 showed the per-mode label
ill-posed and E1/E1b/E2/E5/E5b did not survive 45 molecules — the learning-curve rule (no verdict on tiny data) governs E6; the architecture
names the network the ΔH model (block head, pair head) and its PyTorch file supersedes `m05/model.py` when the module is written; the
anharmonic step of the spectrum pipeline is settled on analytic pyscf Hessians (decision 46). Still owed as listed above: the subset
decision on Hessian QM9 (66 all-carbon rings), the Zenodo release of the corpus (the user), the notebook and report in the rubric form.
Code that ships goes through the promotion gate of `QUALITY_POLICY.md` (decision 47).

## Dated note, 2026-09-22 11:4x — rubric-form deliverables prepared (no results)

The user asked for preparatory desk work on the next module. Built and run end to end on the layer-A corpus (42 of 45 local molecules; three
skipped for an imaginary frequency at one level): `m05/build_release.py` → `data/corpus_release/layerA_2026-09-22.npz` (492 KB) with a manifest
that lists every input Hessian's SHA-256, the token layout and the target definition (K_ij in the B3LYP mode basis, RECIPE amendment of 19 Sep);
`m05/deltah_model.py` = the architecture sheet `GoalGathering/architecture/51_deltaH_model_pytorch.py` verbatim, refreshed and asserted identical by
`m05/sync_model.py` (forward pass checked: d_in 23, 135,875 parameters at two layers); `notebook/make_notebook.py` rewritten in the rubric's
structure (task type declared, load/inspect with samples and quality checks, baseline with the architecture shown and the design reasoning,
training with loss curves, the pre-registered one change 2 → 4 layers, evaluation per family against the zero and family-median rules and the
pair head against the resonance-denominator rule, a summary the builder fills from `results.json`); executed in quick mode (3 epochs, one seed,
two threads, ≈ 1 min) — `notebook/results.json` and the figures carry the quick flag and are not results; `make_summary.py` with the nine sections,
every number read from the result file and the manifest, four verified references, and a banner + no PDF whenever the results are quick.
`RUBRIC_CHECKLIST_2026-09-22.md` records the status per rubric item and the order of work when E6 lands. Open, unchanged: the Zenodo release
(the user), the Hessian QM9 subset decision, the full run, requirements from the environment of that run, promotion of the model to `src/dpir`.

**Dataset decision (the user, 22 September 17:2x: "begin met eigen corpus, daarna waarschijnlijk PC"):** the first full run of module 05 trains on the project's own corpus alone (layers A and A2, ≈ 240 molecules, both levels of theory on identical geometries). Hessian QM9 is not in that dataset — with at most nine heavy atoms and 66 all-carbon aromatic rings among 41,645 molecules it is off the plan's chemistry, and its labels would need the second level recomputed and carry ≈ 15 cm⁻¹ of numerical noise. It stays available as a pre-training source if the learning curve asks for more data; the first answer to such a demand is a layer A3 of the own corpus (200 more A2 candidates ≈ 3 days on four rented servers, ≈ € 75; the user leans towards buying the desktop PC for that and the M2 build). The E6 learning curve (≈ 23 September) is the arbiter, per the rule of no verdict on tiny data.

## Dated note, 2026-09-23 09:5x — the first full run (CCX53, fresh environment)

Release `data/corpus_release/layerA2_2026-09-23.npz` (224 molecules: 42 of layer A and 182 of layer A2, the 20 with an imaginary mode
skipped; 14607 modes; split by molecule 186/18/20). Executed on the rented CCX53
(`ubuntu-128gb-hel1-2`, 32 threads) in a fresh conda environment built from `requirements.txt` as frozen (torch 2.14.0+cpu, numpy 2.5.1) — that
execution is the fresh-environment check; the notebook ran top to bottom twice (the second pass fills the summary cell from the first pass's
`results.json`; both passes wrote identical numbers). 30 epochs, seeds [0, 1, 2], early stopping on the validation loss
(best epochs baseline [26, 29, 29], 4 layers [27, 29, 29]); parameters 135,939 and 235,907.

Test RMS in cm⁻¹, diagonal (band shift) / couplings inside the family block:

| model | CH-stretch | CH-oop | ring-ip | other |
|---|---|---|---|---|
| zero | 43.8 / 0.47 | 24.1 / 3.21 | 20.3 / 4.02 | 19.2 / 2.42 |
| family-median | 2.7 / 0.47 | 8.1 / 3.21 | 15.6 / 4.02 | 14.5 / 2.42 |
| baseline | 3.0 / 0.47 | 4.2 / 3.23 | 5.3 / 4.02 | 8.4 / 2.38 |
| 4 layers | 2.9 / 0.47 | 4.3 / 3.22 | 5.4 / 4.02 | 8.3 / 2.39 |

Pair head average precision: baseline 0.286, 4 layers 0.287, resonance rule 0.062.

Reading: the band shifts are learned — the model beats the family-median rule by a factor 2–3 on CH-oop, ring-in-plane and "other";
on the C–H stretches (shift nearly constant across the corpus) the median rule is as good. The couplings are not learned at this corpus
size: every family's coupling RMS equals the zero rule to two decimals, for both depths. The one controlled change (2 → 4 layers) makes
no difference beyond seed scatter. Best epochs of 26–29 out of 30 say the models were still improving; the epoch budget is a limitation
to name in the report, not a result. `requirements.txt` is now the `pip freeze` of the CCX53 environment. The E6 learning curve
(`m05/e6_learning_curve.py`, pre-registration of 19 September) runs on the same machine and answers whether the couplings are
data-limited; its outcome goes into the pre-registration file, not into this module's report.

## Dated note, 2026-09-23 14:4x — follow-up cells (section 7) after the user's decision ("pas maar aan... in vervolg-cellen in plaats van in vervangende")

The notebook gained a section 7 and was executed a third time, top to bottom, on the CCX53 (same environment; 16 threads). Sections 1–6 are unchanged in
source; their numbers moved within seed/thread scatter against the first two executions (ring-in-plane baseline 5.46 against 5.32 before; C–H out-of-plane
4.05 against 4.20) — this third execution is the deliverable, and `results.json` is its record. Section 7 shows, in this order: (7.1) the second-route check
of benzene (pyscf analytic vs the corpus psi4 finite-difference ωB97X Hessian: max disagreement 132 cm⁻¹, |ΔH| 2.1e-02 a.u.) and the corpus-wide
screen (`data/second_route/corpus_screen_2026-09-23.json`: 244 molecules, median max shift 48 cm⁻¹, 1 above 100); (7.2) the baseline retrained with the identical
protocol on the corrected release `layerA2_2026-09-23b.npz` (built with `m05/build_release.py --prefer-analytic`, benzene's Hessians from `corpus/analytic_hessians.py`;
benzene is in the **train** split): ring-in-plane 5.58 against 20.3 for the zero rule, C–H out-of-plane 3.98 against 24.1, pair AP
0.285; (7.3) the pre-registered E6/E7 curves side by side (mode-basis couplings at the zero rule at every size; local pairwise target
0.43 / 0.47 at 175 molecules, corrected frequencies 4.7 / 5.1 cm⁻¹); (7.4) what was learned. `results_followup.json` is the record of section 7 and feeds the
report's addendum (`make_summary.py`). The model of sections 2–5 stays the module's pre-registered baseline; the pairwise local target is the design
of the next version. Files added: `data/second_route/*.json`, `data/corpus_release/layerA2_2026-09-23b.*`, `corpus/analytic_hessians.py`, the screen in
`corpus/check_results.py`.

## Dated note 2026-09-24 13:2x — section 8 follow-up cells added (not yet executed)

`notebook/make_notebook.py` gained section 8 (five markdown cells, four code cells) after section 7, leaving sections 1–7 as run: 8.1 the twenty
imaginary-mode molecules read along the analytic second route (`data/second_route/imaginary_second_route_2026-09-24.json`: 5 healed, 15 genuine);
8.2 the baseline retrained with the identical protocol on release `layerA2_2026-09-24` (229 molecules; env `M05_RELEASE_FOLLOWUP2`); 8.3 E8's
reading of benzene's CCSD(T)/cc-pVDZ correction with the E7 projections (`probes/results_m1/e8_benzene_ccpvdz/E8_locality_benzene.json`,
`E8_between_benzene.json`); 8.4 what was learned. `make_summary.py` writes "Addendum 2" from `notebook/results_followup2.json` when it exists. The
scratch build (`--no-execute`) validates: 39 cells, every new code cell compiles. **Execution pending** until a 32-core machine is free of E8
(the CCX53 runs naphthalene until ≈ 26–27 September); the committed `deep_learning.ipynb`, `results.json`, report and PDF are still the 23 September
third execution.

## Dated note 2026-09-24 14:4x — section 8 executed append-only (CCX53, m05 env, 4 threads, 12:15–12:27 UTC)

`notebook/execute_section8.py`: a fresh kernel ran the setup cells (2, 4, 8, 10) and the *definitions* of cells 12 and 17, then the four new code
cells (29, 32, 35, 38); the outputs of cells 0–26 are the ones saved on 23 September (code cells verified identical to the generator; markdown kept as
run). Method and cell indices are in the notebook metadata (`append_only_execution`). Environment as on 23 September: `M05_RELEASE=layerA2_2026-09-23`,
plus `M05_RELEASE_FOLLOWUP2=layerA2_2026-09-24` by default. Results: `notebook/results_followup2.json` — 229 molecules, the five healed molecules all fall
into the training split by the sha rule (test set unchanged: 20 molecules), test RMS of the band shifts (diagonal) ring-in-plane 5.39 cm⁻¹ against 20.34
for the zero rule (section 3: 5.32; 7.2 on 224: 5.46), C–H out-of-plane 3.95, C–H stretch 2.63, other 8.50; pair-head average precision 0.290 (v1 0.287,
224: 0.285). E8 table read from `probes/results_m1/e8_benzene_ccpvdz/`. Report rebuilt with Addendum 2 (`make_summary.py`, docx and PDF, Word on the
laptop as before). No error cells; 39 cells.

## Dated note 2026-09-25 07:2x — section 9 (E9, E10, size extrapolation) appended; a repair of the executed notebook

**Repair first.** The append-only executor of 24 September ran definition-only copies of the two heavy cells (12: training, 17: evaluation) so that the new cells could use their functions; nbclient stores the executed cell object at the cell's index, so the copies replaced the real cells in the saved notebook — sources truncated to the definitions, the 23 September training and evaluation outputs lost, execution counts reset. Noticed today when the executor's own check ("code cell changed") fired on cell 2 for a different reason. Cells 12 and 17 were restored byte-for-byte from commit 69d9eab (the executed run of 23 September: 40 and 50 source lines, 2 and 3 outputs, execution counts 7 and 10); the notebook metadata records the repair (`repair_2026_09_25`). Section 8's cells did not depend on those outputs (8.2 reads results.json), so nothing downstream changes. `execute_section8.py` now keeps the original cell objects around every temporary execution and regenerates the scratch notebook with the executed run's release name (`M05_RELEASE` parsed from cell 2), which was the cell-2 mismatch.

**Section 9.** Cells 39–50 added by `make_notebook.py` and executed append-only (`execute_section9_2026-09-25.log`; setup cells 2, 4, 8, 10 and the definitions of 12 and 17 rerun; new code cells 41, 44, 47, 50; no errors): 9.1 E9 core-transfer table and figure (`figures/e9_core_transfer.png`) from `data/e9/e9_core_transfer_2026-09-24.json` and the post-hoc energy-only variant; 9.2 E10 per-substituent table from the registered and torsion-matched runs; 9.3 the size-extrapolation curve (`out/E7_rungB_size26_2026-09-25.json`, `figures/size_extrapolation.png`); 9.4 what was learned; `results_followup3.json`. Report rebuilt with Addendum 3 (`make_summary.py`, docx + PDF). All numbers trace to the three pre-registrations of 24–25 September and their outcome sections.

## Dated note 2026-09-25 10:5x — section 10 (controls: shuffled labels, noise floor by two routes, the withdrawn symmetry reading, orbit-averaged labels, error per class, predictions on record) appended

**Section 10.** Cells 51–71 added by `make_notebook.py` and executed append-only (`notebook/execute_section10_2026-09-25.log`; setup cells 2, 4, 8, 10 and the
definitions of 12 and 17 rerun in a fresh kernel, sections 1–9 kept with their saved outputs; metadata `append_only_execution` updated). No training: every
cell reads result files of the pre-registered desk tests E11.1–E11.8 (`out/E11_*`, `out/E7_rungB_2026-09-23_analytic.json`) and the two per-pair dumps
(`out/E11_orbit_dump_…_pairs.npz`, `out/E11_orbit_avg_…_pairs.npz`, 2.5 MB each, not committed, regenerated in 30 s by the commands in the E11
pre-registration). Outputs: `notebook/results_followup4.json`, `figures/power_law_predictions.png`. Section 10.3 records a reading that was wrong for about
an hour on 25 September (symmetry spread 0.52 read without its target control) and its correction; it is kept in the notebook on purpose. The noise-floor
cell uses the *median* K-diagonal spread (2.09 cm⁻¹, plateau bound 6.3) as the pre-registration does; the JSON's pooled-based field (27.5) is benzene's
finite-difference artefact and is printed beside it. `make_summary.py` gained Addendum 4 from `results_followup4.json`; `module_summary.docx/.pdf`
regenerated 10:5x.

## Dated note 2026-09-27 15:1x — README rewritten as one current text

The README still opened with the 12 September scaffold status and the 22 September note ("not rewritten until the module starts"); the module has
run since (23 September) with four follow-up sections and a report of 25 September. Rewritten today as a single current text: status, the project
description as it reads (task, dataset release `layerA2_2026-09-23`, models, the result table copied from `notebook/results.json`, third execution),
what the project learned (sections 7–10, with the result files named), how to run (including rung B and the rung C smoke), files. The opening
sentence of "Owed, and by whom" above is dated so nobody reads it as current. Superseded texts live in git. Open, unchanged: the user's pass,
the Zenodo release, the submission copy, promotion to `src/dpir`; layer B computing and rung C waiting on the user's decision.

## Dated note 2026-09-28 18:4x — section 11 (decision-51 audit of the epoch cap) appended and executed append-only

**Why.** Decision 51 (27 Sep 2026): early stopping everywhere, best epoch recorded, a best epoch within 10 % of the cap = re-run. The main run of
23 September chose best epochs 25–29 under a cap of 30 (`results.json`, `best_epochs`), the first audit case of the rule.

**What.** Cells 72–75 added by `make_notebook.py` (section 11: both configurations, cap 100, patience 6, seeds 0–2, same release, splits and tokens)
and executed append-only on the laptop (`notebook/execute_section11_2026-09-28.log`; `execute_section8.py --from-cell 72 --setup 2,4,8,10 --defs
12,13,17 --refresh-new-markdown`, 6 threads, 16:22–16:43 UTC; training 1,276 s). The executor gained `--refresh-new-markdown`: after the run it rebuilds
the cell list once more with the new result file beside the generator and copies the section's markdown cells from that rebuild, so the reading cell
(built from `results_followup5.json`, the pattern of section 6) lands in the executed notebook. Outputs: `notebook/results_followup5.json`,
`figures/figure11a_baseline_cap100.png`, `figures/figure11b_4layers_cap100.png`. The notebook's metadata records this run and the previous
append-only run of 25 September. The execution counts of the code cells therefore restart per append-only run, by design (code-quality response of
28 Sep, notebook row); a top-to-bottom re-execution would replace the earlier runs' outputs, which the rule of 28 Sep (module artefacts show the
learning) forbids.

**Outcome.** Best epochs 39 / 25 / 45 (baseline) and 38 / 33 / 16 (four layers); ring-in-plane RMS 5.4 / 5.3 cm⁻¹ against 5.5 / 5.2 on 23 September;
pair-head average precision 0.31 / 0.29 against 0.29 / 0.29; largest movement of any test error 0.91 cm⁻¹ (the "other" family, baseline). The cap
was binding on the epoch count, not on the numbers; no best epoch within 10 % of the new cap; the rule is satisfied. `make_summary.py` gained
Addendum 5 from `results_followup5.json`; `module_summary.docx/.pdf` rebuilt 18:4x.

## Dated note 2026-11-03 19:1x — section 12.6 executed append-only; the October executions recorded

**What this note adds.** Between 28 September and today the notebook was executed top to bottom three times, without a dated note here: 4 October after the lay-reader pass (c609545d), 5 October with section 12.4 (7628d624, 83 cells) and 8 October with sections 12.4–12.5 (20e47b14, 85 cells, 0 error outputs, the results reproducing). Those executions replaced the stored outputs of the earlier runs, against the rule of 28 September above; the outputs of the first run of 23 September and of every append-only run are in the repository's history, the notebook's *sources* of sections 1–12.5 are unchanged by them. The stored outputs of cells 0–84 are now the run of 8 October (last cell 08:49 UTC).

**Section 12.6** (the height read-out paired bands in the wrong order; corrected numbers, added to the builder on 10 October, f6005f08) executed append-only today on the laptop: `notebook/execute_section8.py --from-cell 85 --setup 3,5,9,11 --defs 13,18` (`probes/runspecs/m05_append_12_6.json`, 4 threads, 18:13 UTC, ≈ 20 s, no training; log `notebook/m05_append_12_6.log`). The setup and definition indices moved by one since the lay-reader pass added the opening cell. Cells 0–84 are unchanged, sources and outputs, against the committed notebook; no error outputs; the notebook's metadata records the run (`append_only_execution`, with `kept_outputs_last_executed_utc`). Cell 86's table (seed means over chain 34's three models, 10 molecules of hold-out (a) with an APT): spectrum overlap 0.972 against 0.270 without correction; height error 0.152 against 0.589 with sorted pairing, 0.127 against 0.296 with matched pairing — the numbers the reading cell 87 quotes. A top-to-bottom run started first at 19:02 local was stopped at cell 14 on the user's word for this route.

**The executor repaired.** Since section 12 the builder reads the module's result files when it builds, so the executor's scratch copy of the builder could no longer build: the builder gained `--draft-to PATH` (the unexecuted notebook to PATH, nothing else) and `--check-only` (every code cell compiles, nothing written), and prints one `[m05nb]` line per cell while executing; the executor builds with `--draft-to` in the module folder, refuses with a reason instead of `assert`, and writes the notebook through a temporary file (`tests/test_m05_execute_append_only.py`, `tests/test_m05_make_notebook.py`). The report (`make_summary.py`) has no addendum for sections 12–12.6 yet; that is writing-phase work (TASKS 20).

## Dated note 2026-11-03 19:3x — the report's Addendum 6 (sections 12–12.6); README brought up to date

`make_summary.py` gained Addendum 6: the floor was the target (the target bound per pair support), the rung-C network meeting the first target at 750 molecules and its transfer to coupled-cluster anchors, coverage per scaffold family (decision 52), targets per family (decision 53), clean analytic labels, the composite anchors (decision 62), the hinge test that failed, and section 12.6's corrected pairing. Every number is read from the records in `out/` through `m05/followup_reads.py`, the readers the notebook's builder now imports too (moved out of `make_notebook.py`; the unexecuted draft is identical cell by cell before and after; `tests/test_m05_followup_reads.py`); the report requires every record and stops naming the missing one. Report rebuilt (docx, PDF, `module_summary.pdf`). Found while writing it: section 12.4's text says chain 24 met the line in 'two families' of four, while its own numbers put three under 3 cm⁻¹ (C–H out-of-plane 2.88, inside that family's label noise of 3.35); the addendum counts the families from the numbers. The notebook's markdown cell stays as run until the user decides how an erratum is shown (TASKS 20). README: the status rewritten as one current text (v1.3 carried, its clean hold-out numbers from `out/holdout_a_clean_read_2026-10-30.md`, the licence of decision 65), the version line to v1.3, and 'What the project learned' extended to section 12.6.

## Dated note 2026-11-03 20:2x — section 12.7, the correction of section 12.4's count, appended

On the user's word ('Ja, een gedateerde notitiecel append-only') the error found while writing Addendum 6 is corrected in the notebook by a dated markdown note, section 12.7 (cell 88), its numbers built from the records the 12.4 table reads (`m05/followup_reads.py`): three of the four families at or under 3 cm⁻¹ for chain 24, not two; C–H out-of-plane inside its label noise. Executed append-only (`probes/runspecs/m05_append_12_7.json`, `execute_section8.py --from-cell 88 --setup '' --defs ''`, no code cell run); cells 0–87 unchanged against the committed notebook, no error outputs. Section 12.4 stays as written and run.

## Dated note 2026-11-20 — text fixes after a re-read against the rubric; nothing was executed

- **A warning removed from a stored output, without re-execution.** Cell 13 of `notebook/deep_learning.ipynb` (the baseline's training)
  stored a three-line `UserWarning` on its error stream ("Converting a tensor with requires_grad=True to a scalar …"), whose first line
  held the path of the kernel's temporary file on my laptop. That stream output was removed from the stored notebook today by a patch of
  the file; the cell was not run again, and its other output (the line with the best epochs and the run time) and every other cell's
  outputs and execution counts are as they were. The stored source of cell 13 still reads `tl.append(float(loss))`, the line that ran.
- **The builder's line that caused the warning.** In `notebook/make_notebook.py` that line is now `tl.append(loss.item())`: the same
  value, without the warning. The stored notebook will carry it from its next full execution on; until then builder and stored notebook
  differ in this one line of cell 13.
- **"3 seed(s)" in the summary** (section 6, cell 20) reads "3 seeds" in the builder and in the stored cell's source.
- **`SUBMISSION.txt` no longer ships the whole of `out/`** (1,858 tracked files). It lists 82 files under `out/`: the records the
  notebook's code cells open, the records the builder and `m05/followup_reads.py` name, and the records the README cites. The list was
  derived by a script from those sources (literal names, the reader module's name rules, and name patterns with a seed number); the only
  name it could not resolve as a pattern is `{name}.json` in the notebook's and the reader's `fam_read`/`record` functions, whose callers
  pass literal names that the script did resolve. With it the submission's tracked files go from 1,913 to 137. One record the README
  cites, `out/v14/E7_rungC_v14s3clean_c00_control_product_error.json`, is left out because it stores a local path of the machine that
  wrote it; the README names it as a record of this repository.
- **README**: status and "Model versions" brought to v1.4 (carried since 17 November 2026; v1.3 superseded), with the licence read on
  the measurement networks' product error; the run line uses `jupyter nbconvert`, which `requirements.txt` provides; files that are not
  part of the submission are named as the plan repository's.
- **`RECIPE.md`**: a dated pointer says that no Zenodo DOI has been minted yet.

Owed after this note: the report still lists Williams et al. (2025) without citing it in the text, and cites no source for AdamW, early
stopping, dropout, layer normalisation or average precision. That needs new sentences and verified references and then a rebuild of the
report, so it was not done in this text pass. Also owed: the fresh-clone check with the new `SUBMISSION.txt` (pipeline check,
`M05_QUICK=1`), and a new `pip freeze` — the header comment of `requirements.txt` holds the local path of the Python that wrote it.


## 13 December 2026 — the notebook split into the graded experiment and a record of the follow-ups (the user: 'Splitsen')

Reason: the stored notebook ran 75 minutes (cell timestamps of 8 October) and mixed the rubric's one controlled comparison with six
later experiments; an independent rubric read of that day listed thirteen points.

- **`notebook/deep_learning.ipynb`** is the graded experiment alone, sections 1–6 (24 cells), written and executed by
  `notebook/make_notebook.py` in a clean virtual environment (Python 3.14.6, torch 2.14.0 from PyPI) with eight threads, three times
  that evening (20:41, 21:47, 22:27; about 20 minutes each). The second and third executions gave identical `results.json` (every key,
  the per-epoch loss curves included). The closing cells 5.1 and 6 are text written from `results.json` by `m05/comparison_read.py`,
  the one implementation the report uses too.
- **`notebook/followups.ipynb`** holds the former sections 7–12.7 with their stored outputs (cells executed 23 September – 10 October
  as continuations of the main run; the last on 3 November). It is a record and does not run by itself. `notebook/results_2026-10-08.json`
  is the main run those cells continued from: the `results.json` of commit 3bb67565 (2 October), which the re-execution of 8 October
  reproduced.
- **The numbers moved.** Against the 8 October record the 13 December execution differs by up to 0.84 cm⁻¹ in a cell of the table
  ('other', four layers: 8.52 → 9.36), and the four-layer best epochs moved from 30, 29, 28 to 18, 30, 17 (counted from 1). Same
  recipe and seeds; another Python environment (the system Python in October). The cause was not established. The report states this
  and uses 0.84 as the yardstick for the difference between two and four layers.
- **The report** is `module_summary.docx/.pdf` and nothing else (`Deep_Learning_Systems_Analysis_Report.*` removed): nine rubric
  sections, the six addenda replaced by one section 'What Followed', sixteen references looked up that day.
- **Removed:** `notebook/execute_section8.py` and its test (the append-only executor belonged to the unsplit notebook; the dated notes
  above that name it stay as written), the unused readers of `m05/followup_reads.py`, and the coupling of `requirements.txt` to
  `tools/freeze_environments.py` — the file is now the `pip freeze` of the clean environment.
- **Corrected against the records:** this release was computed with psi4 1.11 alone (an earlier draft of the day said psi4 and pyscf);
  the screen of 23 September covered the 244 molecules computed by then, of which the release holds the 224 without an imaginary
  frequency.
- **Reviews:** three independent reads of the first state (code, rubric and lay reading, numbers against records), a fix round, a final
  read (twelve findings), a second fix round and a second final read; the record is in `.git/review-gate/records.jsonl`.
