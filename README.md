# Udacity AI Mastery — Capstone Project Plan

This repository is the working record of one research project: a pipeline that turns an individual aromatic molecule into
an infrared spectrum, with a learned correction that carries a cheap quantum-chemical calculation towards coupled-cluster
quality, scored against held-out molecules, against laboratory data and against the best existing predictions. It is built
across the course modules of the Udacity AI Master capstone sequence (Modules 02–09), so that every module both advances the
science and satisfies the school's rubric. Plan, probes, corpus, networks, run records and decisions are all here, each number
traceable to the script and log that produced it. A public, lay-level lab notebook in English lives at
<https://thebreadishard.github.io/> (separate repository, same evidence rules).

## Use of artificial intelligence

This repository — the plan, the probes, the corpus pipeline, the networks, the course modules, the analyses and the drafts of our papers — was written with Claude Code (Anthropic) between September and December 2026: Claude Fable 5.1 and 5.2, then Claude Opus 5 and 5.5 (earlier sessions used earlier Claude models), under the direction of the author, who specified every experiment, took every design decision (numbered in the plan README), pre-registered the read-outs before the runs and reviewed every change. Every commit names the model that wrote it as co-author in its trailer (`Co-Authored-By: Claude … <noreply@anthropic.com>`), so the share of the work is visible in `git log`. Since 14 November 2026 code and tests are also read by an independent reviewer before they join the main branch (`plans/05_delta-probed-ir-pipeline/tools/review_gate.py`). Every number in a document comes from a file in the repository, and the authors remain responsible for every claim.

## Where things stand (9 December 2026)

- **The pipeline runs end to end.** One molecule goes in as a SMILES string or an xyz file; out comes its infrared spectrum
  with a certificate that states how well each band is known (`plans/05_delta-probed-ir-pipeline/modules/08_industry_synthesis/`,
  versions in [`modules/PIPELINE.md`](plans/05_delta-probed-ir-pipeline/modules/PIPELINE.md)). The same networks are published
  as an installable package, [aromir](https://github.com/thebreadishard/aromir) (it bundles version 1.5; 1.8 follows once aromir builds its repaired inputs).
- **The network.** The ΔH-network (an equivariant network that predicts the correction to a DFT Hessian in local coordinates) is
  at version 1.8, carried since 14 December 2026: three seeds, trained on 1,196 molecules, with inputs that no longer depend on
  how the molecule is turned, mirrored or written down (the bands of eleven test molecules move by 0.000 cm⁻¹ when their atoms are
  listed in another order). On the two held-out sets its corrected band positions are within 3 cm⁻¹ of the target
  in all four mode families (ring in-plane, C–H stretch, C–H out-of-plane, other; largest error 2.35 cm⁻¹), the licence rule of
  decision 65. That target is the DFT proxy task; a licence against coupled cluster is
  not claimed yet. Versions and their records: [`modules/MODELS.md`](plans/05_delta-probed-ir-pipeline/modules/MODELS.md).
- **The data.** A corpus of 1,368 molecules with B3LYP and ωB97X Hessians (module 05's factory, run on rented servers and the
  laptop), and coupled-cluster anchors for 32 molecules — CCSD(T)/cc-pVDZ Hessians with an MP2 basis-set step to triple zeta,
  each with its checks ([`modules/ANCHORS.md`](plans/05_delta-probed-ir-pipeline/modules/ANCHORS.md)). Measured gas-phase
  fundamentals of the reference molecules are in `probes/data/`, each value with its source and status.
- **Course modules 02–08** are in rubric form in `plans/05_delta-probed-ir-pipeline/modules/`: the opponent atlas, the laboratory
  scoreboard, the calibrated-harmonic baseline, the support predictor (the ΔH-network), generative candidates, an agentic run
  steward and the industry synthesis (the pipeline).
- **Upstream.** Fixes found along the way went back to the libraries we use; PySCF merged pull requests 3469, 3470 and 3477 (coupled-cluster
  gradients and dipoles).
- **Public face.** The [Spectrum Atlas](https://thebreadishard.github.io/spectrum-atlas) is live (a status ladder per molecule with
  provenance on every number; source in `website/`), beside the lay-level blog.
- **Plan and decisions.** Plan 05 is the current plan; its text is frozen and changes only through dated notes that name a
  measurement or a decision (69 numbered decisions so far, in the plan README). Decision 68: the results go into one method paper,
  its data deposited with a DOI of its own. Decision 69: graduation (the Udacity modules) and the coupled-cluster anchors run side
  by side; the submission target is June 2027.
- **How the work is kept.** Open work is on one task board ([`TASKS.md`](plans/05_delta-probed-ir-pipeline/TASKS.md)), outcomes
  in the obstacle ledger (`GoalGathering/notes/`). Every run is launched through a run spec that names the log lines proving
  progress (`tools/runspec.py`); a watch flags a run that goes quiet. CI runs the fast test suite (about 3,900 tests) on every
  push; pre-commit hooks check the touched lines with ruff.

What is not claimed: coupled-cluster accuracy for molecules beyond the anchors, JWST species identification, and any rung of the
plan that has not run and been scored.

## Plan versions

The project was planned five times before the current plan settled; all folders are in the tree, the earlier
ones as read-only records. Plan 02's raw frequency arrays (ten `.npz` Hessians, about ten hours of psi4) live
in git history only: `git show 57a7910:<path>` retrieves one.

| | Plan | Status |
|---|---|---|
| **01** | [Voxel-Field-PES](plans/01_voxel-field-pes/) | Superseded 2026-08-23; read-only record. |
| **02** | [Coupled-Cluster-Anharmonic-IR](plans/02_coupled-cluster-anharmonic-ir/) | Superseded 2026-08-29; read-only record. |
| **03** | [Presence-Update-Rule](plans/03_presence-update-rule/) | Superseded by 04 (2026-09-02); read-only record. Draft; never complete as a plan; never executed. |
| **04** | [CC-Anchored-IR-Pipeline](plans/04_cc-anchored-ir-pipeline/) | Superseded by 05 (2026-09-03); read-only record. Round-6 reviews run and addressed; never executed. |
| **05** | [Δ-Probed-IR-Pipeline](plans/05_delta-probed-ir-pipeline/) | **Current.** Created 2026-09-03; review rounds 7–10 addressed; text frozen 2026-09-04, changed since by dated notes; decisions 1–69; the pipeline, the ΔH-network v1.8, a 1,368-molecule corpus, 32 coupled-cluster anchors, modules 02–08 — as listed above. |
| **06** | [Equivalent-Faster-Mathematics](plans/06_equivalent-faster-mathematics/) | **Idea plan beside 05** (opened 2026-09-12): experiments X1–X22 on plan 05's sealed data, theorems T1a–T1c in Lean; no rungs, no modules; feeds plan 05 by dated notes only. |

[`plans/README.md`](plans/README.md) explains why the earlier plans were dropped and what plan 05 inherits.

## The objective

A **per-molecule infrared pipeline**: equilibrium geometry, a DFT Hessian, and a coupled-cluster correction
to the harmonic force constants, **probed** rather than computed in full — recovered from a measured number
of local coupled-cluster energies with frozen correlation spaces, the count printed beside every spectrum as a
cost record ([plan 05 Goal](plans/05_delta-probed-ir-pipeline/GoalGathering/Overarching_Goal.md)). The
success criterion is relative, measured and gated: agree with known truth on the small molecules; beat the
best prediction available anywhere for that molecule (PAHdb v4.00 scaled-harmonic DFT, the anharmonic
small-molecule front, a 2025 machine-learned line, and this project's own calibrated baseline) per band
against laboratory data **where the data can decide it**; and earn, rung by rung, the trust needed for the
sizes where nothing can check anyone. Opponents are named and versioned in
[Frozen_Lines_to_Beat.md](plans/05_delta-probed-ir-pipeline/GoalGathering/Frozen_Lines_to_Beat.md); the
rungs, tolerances and gates in [Frozen_Ladder_and_Tolerances.md](plans/05_delta-probed-ir-pipeline/GoalGathering/Frozen_Ladder_and_Tolerances.md).

Size must scale to the 101–386-carbon PAHdb bin, where the only existing predictions are scaled harmonic
B3LYP/4-31G. Compute starts on a laptop (the benzene rung) and moves to a cluster when a rung demands it;
the measured cost per naphthalene energy is what the cluster request will be sized on. Emission after UV
heating (the astronomical use case) is a declared post-processing tier, not a co-owned solver. The module
sequence ends at Module 09; a network trained on the pipeline's own output is named as follow-up work outside
the sequence, gated by measured conditions (decision 32).

## Repository layout

```
CapstonePlan/
├── plans/
│   ├── README.md                            why 01–04 were dropped; 05 current; 06 the idea plan
│   ├── 01_voxel-field-pes/                  superseded, read-only
│   ├── 02_coupled-cluster-anharmonic-ir/    superseded, read-only
│   ├── 03_presence-update-rule/             superseded, read-only
│   ├── 04_cc-anchored-ir-pipeline/          superseded, read-only (its NIST gas-coverage probe is evidence still used)
│   ├── 05_delta-probed-ir-pipeline/         CURRENT — created 2026-09-03, text frozen 2026-09-04, dated notes since
│   │   ├── README.md                        status, reading order, review record, decisions 1–69, dated notes
│   │   ├── TASKS.md  TASKS_closed.md        the task board: every open task with its reason and next check; closed rows
│   │   ├── QUALITY_POLICY.md                two-tier code policy with its mechanical gate (decision 47)
│   │   ├── REPRODUCE.md                     how to rebuild the results from the repository
│   │   ├── GoalGathering/                   goal, ladder, budget, gates, bibliography, the supervisor proposal;
│   │   │   ├── notes/                       research notes, literature notes, pre-registrations, the obstacle ledger
│   │   │   ├── architecture/                the architecture sheets (mermaid) and ARCHITECTURE.md
│   │   │   └── reviews/                     review rounds 7–10, cold reads, seam checks
│   │   ├── modules/                         the course modules in rubric form, and the registries
│   │   │   ├── MODELS.md ANCHORS.md PIPELINE.md GLOSSARY.md   generated overviews: networks, CC anchors, pipeline versions, terms
│   │   │   ├── 02_opponent_atlas/           PAHdb as served: the opponents
│   │   │   ├── 03_lab_scoreboard/           laboratory bands with their uncertainties
│   │   │   ├── 04_calibrated_harmonic/      the calibrated baseline
│   │   │   ├── 05_support_predictor/        the corpus factory, the ΔH-network (m05/), its records (out/)
│   │   │   ├── 06_generative_candidates/    a SMILES transformer that proposes candidate molecules
│   │   │   ├── 07_agentic_workflows/        the run steward: a bounded LangGraph agent over the incident rule table
│   │   │   ├── 08_industry_synthesis/       the pipeline (m08/): molecule in, spectrum and certificate out
│   │   │   └── standout_pattern_proposer/   a parked idea module, kept with its checkpoints
│   │   ├── probes/                          the lab notebook: probe scripts, launchers and their results
│   │   │   ├── runspecs/ runs/              one run spec per launched run; the chains of steps
│   │   │   ├── data/                        measured reference values, each with its source
│   │   │   └── results_*/                   raw evidence per probe family (run records stay where they were written)
│   │   ├── src/dpir/                        own software (QFF, VPT2, provenance) — promoted code only
│   │   ├── tests/                           the test suites CI runs
│   │   ├── tools/                           run specs, the watch, the review gate, the task board, the ruff gate, git hooks
│   │   └── Uitleg/                          Dutch lay explanation of plan 05 (not binding)
│   └── 06_equivalent-faster-mathematics/    IDEA PLAN beside 05 (opened 2026-09-12)
│       ├── GoalGathering/                   orientation, ledger of directions, reading and result notes
│       ├── experiments/                     X1–X5 on plan 05's sealed data (scripts and printed tables)
│       ├── lean/                            Lean 4 + Mathlib project: the recovery theorems (no `sorry`)
│       └── Uitleg/                          Dutch lay explanation of plan 06, 7 chapters
│
├── website/                                 the public Spectrum Atlas: source of the live site
├── Rubrics/                                 Udacity module rubrics 01–09 and the APA template, treated as fixed
├── docs/                                    repository-level records (the PDF inventory and history rewrite of 6 September)
├── Papers/                                  local only, git-ignored: the working copies of the literature
├── AI_Chats/                                planning conversations (primary sources, not a plan)
├── scraper/                                 tooling, and the raw scrapes it produced
├── requirements.txt
└── README.md                                this file
```

Literature PDFs are not in the repository (37 were removed from the history on 6 September 2026 — record in
[`docs/Papers_Inventory_2026-09-06.md`](docs/Papers_Inventory_2026-09-06.md); the plan bibliographies hold the references,
`Papers/` is a local working copy). The planning conversations predate the
plan folders and belong to none of them. Plan 03's review record, whose architectural verdict (one scope, one
clock) binds plans 04 and 05, is in the plan-03 folder.

## Conventions this repository tries to keep

These outlived every pivot and are the most portable thing here:

- **Measured, not asserted.** Every number in a plan document is printed by a script in `probes/` or
  `experiments/`, or its arithmetic is shown in place. Missing inputs print `NOT_RUN`.
- **Never cite from recall.** Every reference is fetched and verified (Crossref, DataCite, or the full text).
  Several bibliography entries turned out wrong under this rule, and one of them triggered a pivot.
- **Pre-register comparisons.** Recipes and tests are committed before the data they judge exist; frozen
  splits, several seeds, tuning parity, a declared effect size, and "inconclusive" pre-authorised as an outcome.
- **Frozen text, dated notes.** A frozen plan changes only by a dated note that names the measurement or
  decision behind the change; corrections are appended, never rewritten.
- **Stopping is a result.** A ladder that halts at a measured limit is reported as that limit, not quietly
  extended; long runs log their progress hourly and can be resumed.

## Licence

Code (Python, shell, web sources, tests): MIT, see `LICENSE`. Documents, notes, plans, figures and computed data (geometries, Hessians,
frequencies, run records, release sets): CC BY 4.0, see `LICENSE-DATA.md`. Decided 27 September 2026.
