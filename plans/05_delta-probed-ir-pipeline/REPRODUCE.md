# Reproducing the numbers of the 25 September 2026 package

*Extended 27 September 09:5x with the weekend's rows (anchor noise floor, naphthalene⁺ price, the standout pattern proposer, module 06's full run).*

*Written 25 September 2026, evening (weekend plan, lever 3: "the asset's infrastructure"). One line per number that the reading copy, the cover note,
the two-horizon note and the Uitleg quote; each line gives the command that regenerates it from the committed inputs and the file it writes. Desk
commands run in seconds to minutes on a laptop; the machine runs that produced the raw inputs are named but not repeated (their logs are committed).
Paths are relative to `plans/05_delta-probed-ir-pipeline/`. Python: the system interpreter (3.14; torch 2.14 CPU, rdkit) for modules 05 and 06, the repository `.venv` (3.13; LangGraph) for module 07;
the WSL `qc05` or a rented machine's `m05` environment for anything that imports psi4/pyscf with the corpus.*

## Learning curves and their controls (module 05)

| number | command | writes |
|---|---|---|
| E7 rung B, fixed recipe: ratio 0.47 → 0.45 → 0.43 (a), 0.51 → 0.50 → 0.47 (b); corrected ω 5.9 → 4.7 / 6.0 → 5.1 cm⁻¹ | `python m05/e7_rungB_pairs.py corpus/molecules out/E7_rungB_2026-09-23_analytic --use-analytic --sizes 45,100,all` (in `modules/05_support_predictor/`) | `out/E7_rungB_2026-09-23_analytic.{json,md,log}` |
| tuned curve, stage 1: 0.43 / 0.45 / 0.41 (a), 0.47 / 0.54 / 0.44 (b); slope 1.06× | same with `--tune`, out prefix `out/E7_rungB_tuned_2026-09-25` | `out/E7_rungB_tuned_2026-09-25.{json,md}` |
| tuned curve, stage 2 (loss × optimiser): 100-point 0.42 / 0.52; 175 unchanged | same with `--tune --tune-stage2`, out prefix `out/E7_rungB_tuned2_2026-09-25` | `out/E7_rungB_tuned2_2026-09-25.{json,md}` |
| tuned curve, stage 3 (read-out-aligned loss) | `--tune-stage3 out/E7_rungB_tuned2_2026-09-25.json`, out prefix `out/E7_rungB_tuned3_2026-09-25` | `out/E7_rungB_tuned3_2026-09-25.{json,md}` |
| size extrapolation: 0.66 → 0.62 → 0.59 on > 26 atoms | `python m05/e7_rungB_pairs.py corpus/molecules out/E7_rungB_size26_2026-09-25 --use-analytic --split size:26` | `out/E7_rungB_size26_2026-09-25.{json,md}` |
| E11.1 shuffled labels: 1.12 / 1.09; frequency floor 13.6 / 12.4 | `… out/E11_shuffled_2026-09-25 --use-analytic --shuffle-labels --sizes all` | `out/E11_shuffled_2026-09-25.{json,md}` |
| E11.2 symmetry: coarse 0.52 (model) vs 0.575 (target); orbits 0.066 vs 0.103 | `… out/E11_orbit_dump_2026-09-25 --use-analytic --dump --sizes all --seeds 0` and `python probes/route… ` — target-only files: `out/E11_target_symmetry_2026-09-25.json` (scratch script of 25 Sep 09:3x, coarse key) and `out/E11_target_orbit_symmetry_2026-09-25.json` (orbit key; `e11_extras.orbit_groups`) | `out/E11_orbit_dump_2026-09-25_dump.{json,md}` (+ `_pairs.npz`, local) |
| E11.4 noise floor: median K spread 2.09, plateau bound 6.3 | `python m05/e11_noise_floor.py corpus/molecules out/E11_noise_floor_2026-09-25` | `out/E11_noise_floor_2026-09-25.{json,md}` |
| E11.5 power-law predictions: 1.14× / 1.15× / 1.22× per decade; 0.39 at 1,200 | `python m05/e11_power_law.py out/E7_rungB_2026-09-23_analytic.json out/E7_rungB_size26_2026-09-25.json out/E11_power_law_2026-09-25b_analytic` (the rung-B and size-split JSONs are its inputs) | `out/E11_power_law_2026-09-25b_analytic.{json,md}` |
| E11.8 orbit-averaged labels: −1.6 % (fail) | `… out/E11_orbit_avg_2026-09-25 --use-analytic --orbit-average-targets --dump --sizes 45,100,all` | `out/E11_orbit_avg_2026-09-25.{json,md}` |
| E9 core transfer: 1.72 cm⁻¹ at r = 2, 25 % of columns | `python m05/e9_core_transfer.py` (+ `e9_posthoc_block.py`) | `data/e9/e9_core_transfer_2026-09-24.json` |
| E10 environment once: 3.75 registered, 3.36 torsion-matched | `python m05/e10_environment_once.py --donor smallest` and `--donor nearest-torsion` | `data/e9/e10_environment_once_2026-09-24*.json` |
| module 05 graded notebook and report (the follow-up notebook `notebook/followups.ipynb` is a stored record and is not rebuilt) | `python notebook/make_notebook.py` then `python make_summary.py` (in `modules/05_support_predictor/`) | `notebook/deep_learning.ipynb`, `notebook/results.json`, `notebook/figures/`, `module_summary.{docx,pdf}` |
| layer-B interim release, 25 Sep (60 molecules of the 64 local layer-B folders; 4 skipped with an imaginary mode, as `e7_rungB_pairs.py` skips them) | `python m05/build_release.py corpus/molecules data/corpus_release/layerB_interim_2026-09-25 --layer B --prefer-analytic` (in `modules/05_support_predictor/`; the archive stays out of git) | `data/corpus_release/layerB_interim_2026-09-25_manifest.json` |
| rung C model smoke (equivariance 1.5e-15 relative on water and benzene; 171,554 parameters) | `python m05/rungC_equivariant.py --smoke` (in `modules/05_support_predictor/`); tests: `python -m pytest tests/test_rungC_equivariance.py -q` (plan directory) | stdout |
| corpus release index (one row per manifest: molecules per layer, deck hashes, skips, archive SHA-256, git status) | `python m05/release_index.py` (`--check` exits 1 when the index is stale) | `data/corpus_release/RELEASES.md` |

## Route 2 (naphthalene at Mackie's level) and the laboratory comparison

| number | command | writes |
|---|---|---|
| two-route disagreement median 0.0 / p90 0.2 / max 3.6 cm⁻¹; VPT2 fundamentals | `PYTHONPATH=src python -m dpir.qff probes/results_m1/route2/naph_hessians_d010 --disp 0.10 --out probes/results_m1/route2/qff_naphthalene_d010` | `probes/results_m1/route2/qff_naphthalene_d010{,.npz}` |
| noise structure (Spearman, per-band spread) | `python probes/route_noise_structure.py probes/results_m1/route2/qff_naphthalene_d010.npz` | stdout (quoted in the ledger, 25 Sep 17:1x) |
| ν48 −0.7, ν47 +1.9, ν46 +0.2; RMS 1.2 cm⁻¹ | `PYTHONPATH=src python probes/route2_vs_lab.py probes/results_m1/route2/qff_naphthalene_d010.npz modules/03_lab_scoreboard/out/origin_columns_naphthalene.csv modules/03_lab_scoreboard/out/naphthalene_dft_modes.md probes/results_m1/route2/ROUTE2_NAPHTHALENE_VS_LAB_2026-09-25.md` | `probes/results_m1/route2/ROUTE2_NAPHTHALENE_VS_LAB_2026-09-25.md` |
| the 97 Hessians themselves (46 min each, hel1-14) | `probes/route2_naphthalene.sh` (pyscf B97-1 / CADPAC-TZ2P analytic Hessians; log committed) | `probes/results_m1/route2/naph_hessians_d010/*.json` |

## The anchor, E8 and the cations (machine runs; read-out scripts)

| number | command | writes |
|---|---|---|
| anchor family readings (mode 12 lose, 22 win, 31 between) | `python probes/m3_family_reading.py 31 -6.0` on `probes/results_m1/naphthalene_cc-pvtz_tight_m3/` | `probes/results_m1/M3_TZ_MODE31_READING_2026-09-24.md` |
| E8 benzene locality one bond further | `probes/e8_*` read-outs on `probes/results_m1/e8_benzene_ccpvdz/` | `E8_locality_benzene*` (see the E8 pre-registration's outcome section) |
| cation rows (benzene⁺ 683 s, naphthalene⁺ 2,443 s) and prices (benzene⁺ reference 3,564 s) | `corpus/cation_rows.py` with `decks/deck_v1_cation.json`; `probes/l3_ulno_price.py rows/<m> price/<m> --threads 16 --max-memory 24000` (hel1-14); read-out: `python probes/cation_price_readout.py probes/results_m1/cations/benzene/l3_price.json` | `/root/cations/rows/*`, `probes/results_m1/cations/*/l3_price.json` (fetched; benzene⁺ complete 25 Sep 20:55 UTC) |
| decision 45 noise floor: mode 12 odd part σ 0.003 µE_h, even part 0.55 (two-term) / 0.03 (with q⁶) µE_h; SCF 0.06, LNO-CCSD(T) 0.03, MP2 0.50 | `python probes/m1_noise_option_b.py probes/results_m1/naphthalene_cc-pvtz_tight_m3 probes/results_m1/NOISE_OPTION_B_2026-09-27.md` (sealed energies of the anchor + densification; differences only) | `probes/results_m1/NOISE_OPTION_B_2026-09-27.md` |
| naphthalene⁺ price: 34,411 s per energy (3 points, 47 fragments, ⟨S²⟩ 0.88, RSS 12.2 GB), curvature 0.878, c ≈ 8.2 vs the neutral's 4,201 s | `python probes/cation_price_readout.py probes/results_m1/cations/naphthalene/l3_price.json --neutral-s 4201` | stdout; inputs `probes/results_m1/cations/naphthalene/{l3_price.json,l3.log}` (the price itself: `probes/l3_ulno_price.py` on the rented CPX62, 26–27 Sep) |

## Modules 06 and 07

| number | command | writes |
|---|---|---|
| module 06 baseline: validity 0.030, uniqueness 0.855, novelty 0.996 | `python m06/baseline_ngram.py data/pubchem_aromatics_2026-09-24.csv out/baseline_ngram_2026-09-25.json` | `out/baseline_ngram_2026-09-25.json` |
| module 06 full run (26 Sep: validity 0.92, novelty 0.91, memorisation 0.10, project fit 0.945, obedience 0.87; 6 of 7 read-outs) / quick check | `M06_QUICK=1 python notebook/make_notebook.py` (check) or `M06_REUSE=1 python notebook/make_notebook.py` (full, weights from `m06/train.py` runs) | `notebook/generative_model.ipynb`, `notebook/results.json` |
| module 07: 17 scenarios, three repeats each; 144 tests | `python -m pytest ../../tests/test_m07_make_notebook.py -q`; `python notebook/make_notebook.py --check-only`; `python make_summary.py` (the stored notebook is a live run of the language model: executing the builder without --check-only replays the stored proposals when no model key is set, and calls the model anew, with other counts, when one is) | `notebook/agentic_system.ipynb`, `notebook/results.json`, `module_summary.pdf` |

## Standout pattern proposer (26–27 September; the module directory is `modules/standout_pattern_proposer`)

| number | command | writes |
|---|---|---|
| exports of the corpus Δ₂ response records (289 molecules) | `python run_export.py ../05_support_predictor/corpus/molecules out/exports` (in `modules/standout_pattern_proposer`; ≈ 1 h on the laptop; exports are local, not committed) | `out/exports/index.json` |
| in-band share of off-diagonal coupling power ≈ 0.45 (A 0.43, A2 0.47, B 0.42) | written by the export step (in `modules/standout_pattern_proposer`) | `out/inband_share_2026-09-26.json` |
| P1 fits (three seeds) and P2 fits (stage 0; stage 1 grid; stage 2 losses; stage 3 capacity) | `python -m pp.scorer fit out/exports out/p1 --seed 0`; `python -m pp.embed_scorer fit out/exports out/p2s1_lr1e-3_w128 --seed 0 --lr 1e-3 --n-embed 128 --patience 20 --epochs 300` etc. (in `modules/standout_pattern_proposer`; 10–20 min per P2 fit on one thread; weights local) | `out/p1_seed*.json`, `out/p2*_seed*.json` |
| stage 2 read: Spearman MSE 0.636, Huber 0.638, ranking 0.640 (P1 0.582) | `python stage_readout.py out/exports out/stage2_readout_2026-09-26.md p2 p2s1_lr1e-3_w128 p2s2_huber p2s2_rank --threads 1` (in `modules/standout_pattern_proposer`; needs the local weights) | `out/stage2_readout_2026-09-26.{md,json}` |
| stage 3 read: 5 blocks 0.643, +‖v‖ 0.642, both 0.648 (incumbent 0.636) | `python stage_readout.py out/exports out/stage3_readout_2026-09-26.md p2s1_lr1e-3_w128 p2s3_b5 p2s3_b3v p2s3_b5v --threads 1` (in `modules/standout_pattern_proposer`) | `out/stage3_readout_2026-09-26.{md,json}` |
| pools E1 (band), E1 all orderings, E2 (all pairs), adaptive band; the wide pool with p2s1 and its adaptive variants (running) | `TAG=_p2 /root/pp/run_pool.sh band --embed-prefix out/p2` etc. on hel1-23 (8 shards × 2 threads; `run_pool_n.sh`, `run_band_adaptive.sh` for other shard counts); merged JSONs local (4–12 MB) | `out/sim/*_merged.json` (local) |
| E1 read-out: n_half ratio P1 0.17–0.20, oracle 0.06–0.07 | `python readout.py out/sim/band_p2_merged.json out/sim/band_p2_readout.md` (in `modules/standout_pattern_proposer`) | `out/sim/band_p2_readout.{md,json}` |
| E2 read-out: K_off(0.3) ratio P12 0.70 / 0.76, oracle 0.25 / 0.38; P0 reaches 0.3 on 38/41 and 43/56 | `python readout.py out/sim/all_p2_merged.json out/sim/all_p2_readout.md` (in `modules/standout_pattern_proposer`) | `out/sim/all_p2_readout.{md,json}` |
| adaptive band read-out (P0+A 0.82 / 0.79 vs P0; P1+A whole-curve only) | `python readout.py out/sim/band_p2s1A_merged.json out/sim/band_p2s1A_readout.md` (in `modules/standout_pattern_proposer`); paired statistics in the notebook | `out/sim/band_p2s1A_readout.{md,json}`, `out/sim/band_p2s1A_paired.json` |
| deck cost: band deck 1,360 / 1,686 energies, ends at ρ_off 0.53 / 0.47; all pairs 0.08 / 0.14; to 0.3: P12 1,831 / 2,560 (1.35 / 1.52× the band deck), oracle 608 / 1,120 | `python deck_cost_readout.py out/sim/band_p2_merged.json out/sim/all_p2_merged.json out/sim/deck_cost_2026-09-27.md` (in `modules/standout_pattern_proposer`) | `out/sim/deck_cost_2026-09-27.{md,json}` |
| standout notebook and report | `python notebook/make_notebook.py` then `python make_summary.py` (in `modules/standout_pattern_proposer`; ≈ 3 min; reads the committed read-outs, one live molecule) | `notebook/pattern_proposer.ipynb`, `notebook/results.json`, `notebook/figures/*.png`, `Pattern_Proposer_Report.{docx,pdf}` |
| planted-block tests (7) | `python -m pytest tests/test_pp_planted.py -q` | stdout |
## Audits

| check | command |
|---|---|
| every number of the proposal traces to a source | `python probes/check_reading_copy_numbers.py GoalGathering/Projectvoorstel_2026-09-30.md README.md QUALITY_POLICY.md GoalGathering/*.md GoalGathering/notes/*.md modules/05_support_predictor/out/*.md modules/05_support_predictor/*.md probes/results_m1/*.md probes/results_m1/*/REPORT.md` (25 Sep: 488 tokens, 1 benign miss) |
| the state of the machines | `bash probes/state.sh` |

## Rebuild and diff

`python tools/rebuild_check.py` audits this file: every output named above must exist, be tracked by git and be clean (25 Sep 22:5x: two open items,
the cation folder and the module 06 results, both awaiting their runs). `python tools/rebuild_check.py --run <text>` re-runs the desk rows whose first
column contains the text (`all` for every desk row; machine rows are skipped) with the matching interpreter (module 07 rows in the repository `.venv`, the rest in the interpreter running the script), compares each output with HEAD (JSON numbers to
1 %, text byte-for-byte, time stamps and run times ignored) and restores equivalent rebuilds so the working copy stays clean. First use, 25 Sep 22:5x: the
E11.5 row rebuilt to the same numbers. The machine runs are reproduced only from their committed logs and raw inputs.
