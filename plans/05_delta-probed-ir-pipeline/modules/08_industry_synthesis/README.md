# Module 08 — Industry-Integrated AI Systems Synthesis: a spectrum with a stated accuracy and price, or a refusal that names the missing step

**Author:** Frederic Petrignani

*For readers without chemistry:* a molecule absorbs infrared light at its own set of frequencies, and astronomers recognise molecules in space by that pattern. Computing the pattern accurately is expensive; computing it cheaply gives the wrong answer in a systematic way. This module is the system that sits on top of the capstone's earlier work: it turns a request — a molecule, how accurate the answer must be, a budget — into either a computed infrared spectrum with a stated accuracy and price, or a refusal that names the missing step. Terms are defined in the [glossary](https://github.com/thebreadishard/udacity-capstone-plan/blob/master/plans/05_delta-probed-ir-pipeline/modules/GLOSSARY.md).

## What it is

The module has two parts.

The first is a **request service**. A **request officer** (`m08/officer.py`) answers a request (molecule, target rung, budget, free text) with one of three outputs: a **certificate**; a **refusal that names the gate or the cap, the price of each missing step and the rung the budget does reach**; or a **run order**, which can start nothing until a deterministic gate has approved it. The officer's list of molecules is the catalogue of the project's public Spectrum Atlas; beside it, it reads module 03's tolerances, the licence from module 05's evaluation records, the price table and the rule table. A ladder is on every output — listed · cheap level done · correction predicted · spectrum predicted · anchored · validated — and a rung not reached shows "—" and why. The worker behind a run order replays recorded run logs, so the officer spends no money and touches no machine; no live worker exists or is promised.

The second is the **pipeline** the service points to (`m08/pipeline.py`, version 0.15): one molecule in, as a SMILES or an xyz file, and its corrected infrared spectrum out with a certificate, computed on a laptop. The two predicted rungs are empty in the catalogue because a catalogue record is the cheap level: the corrected spectrum is not stored per molecule, it is computed by the pipeline for the molecule asked for.

Both parts are fixed programs. **No large language model is called anywhere in this system**: the officer follows a decision list, the gate checks a rule table, and the pipeline runs six steps in order. The one generative model the module touches is module 06's small SMILES model, which in the plan's repository draws the candidate of scenario S3.

The notebook `notebook/integrated_system.ipynb` runs the scenarios' evidence end to end, draws the architecture and shows one stored pipeline run; `module_summary.pdf` is the reflective synthesis paper.

## What is proven, and at which level

The correction is a neural network (module 05's ΔH network, version 1.8). It is trained on the difference between two DFT functionals, B3LYP and ωB97X, and tested on whether it reproduces the second from the first on molecules it never saw. That is a proxy proof. Nothing is claimed at the coupled-cluster level; the coupled-cluster reference calculations that would lift the proof to that level are a separate line of work beside this capstone.

A family of vibrations is **licensed** when the error of the corrected *harmonic* band positions ω, measured against ωB97X, is within 3 cm⁻¹ on both test sets — test set (a), unseen molecules, and test set (b), molecules of held-out scaffolds. The licence is about that harmonic position against the proxy and nothing else: no anharmonic position ν is claimed to 3 cm⁻¹ (the anharmonic section below).

For version 1.8 all four families are licensed:

| family | test set (a), cm⁻¹ | test set (b), cm⁻¹ |
|---|---|---|
| ring-ip | 0.76 | 0.91 |
| CH-stretch | 0.85 | 1.66 |
| CH-oop | 1.21 | 0.85 |
| other | 2.35 | 1.85 |

One of them rests on few molecules, and the licence says so: 'other' on test set (a) rests on 8 molecules, and the 95 % interval of a bootstrap over molecules is 1.21–3.46 cm⁻¹, which crosses the line (87 % of the resamples lie under it).

The error is measured on *measurement networks*, which never saw the test sets; the printed spectrum is made by *release networks* of the same recipe, trained on all data. The code and the records call the test sets "hold-out (a)" and "hold-out (b)"; the words mean the same.

The certificate also carries the **spectral shape** as astronomers read it: band positions *and* heights (double-harmonic intensities from the molecule's dipole derivatives, `m08/spectrum.py`), Lorentzian-broadened. For version 1.8 the correction lifts the spectrum overlap from 0.277 to 0.981 on test set (a) (8 molecules) and from 0.366 to 0.979 on test set (b) (the 31 molecules with dipole derivatives), and lowers the height error from 0.226 to 0.078 and from 0.508 to 0.177. These are comparisons against ωB97X, the proxy. The pipeline computes every molecule's dipole derivatives, so its certificate always carries heights; a catalogue certificate carries them where the corpus holds the molecule's dipole derivatives, and otherwise shows positions only and says why (notebook §3.6).

## What the earlier modules contribute

Four earlier modules are used in the code.

- **Module 03, data analysis.** The laboratory tolerance u_band per family is the certificate's error budget; the family rule is copied from module 03's script so that the two agree.
- **Module 05, deep learning.** The ΔH network that the pipeline's step 4 runs, and its evaluation records, from which `m08/accuracy.py` reads the measured error and `m08/licence.py` the licence.
- **Module 06, generative AI.** The candidate of scenario S3. In the plan's repository it is drawn from the trained SMILES model at a fixed seed; the submitted repository carries no weights, and S3 runs on a fixed candidate with `--no-candidate`. The candidate in the stored results is `CC(OC(=O)C(F)(F)F)c1ccc(O)c2ncccc12`, a quinoline; source: module 06 `modules/06_generative_candidates/notebook/out/seed0/model_seed0.pt` (run of 25–26 Sep 2026), generate(n=200, T=1.0, seed=0); first valid fused-aromatic string not in the corpus.
- **Module 07, agentic AI.** The rule table (`rules/rules.json`, 41 rules) and the gate that reads it (`m08/run_gate.py`). A run order is a proposal, and the gate decides whether it may start; without a dry run it forces the dry run first. Module 07 also built a language-model agent that proposes the next action for a long computation. That agent is not here. In practice it was never used — a coding assistant with a human in the loop did that job — and what this system needs from module 07 is the deterministic check, not the model.

Modules 02 (the library of existing predictions) and 04 (the calibrated-harmonic reading) are part of the story the paper tells, but no code here reads their output.

## The pipeline

Six steps, each named in the record:

1. the start geometry from the canonical SMILES (RDKit ETKDG + MMFF) or the xyz given, in one atom order;
2. the B3LYP/6-31G* optimisation in psi4, after which the bonds are checked: an optimised geometry that is no longer the molecule admitted is refused before the next step;
3. pyscf's analytic B3LYP Hessian and dipole derivatives;
4. the ΔH network's correction: the mean of the release networks' seeds, with each seed kept;
5. the double-harmonic spectrum, Lorentzian-broadened, with the B3LYP spectrum scaled by PAHdb's 6-31G* factors beside it as the baseline only, and then the molecule's **own spread**: the networks correct the same molecule again turned, mirrored and with its atoms listed in other orders, and each band's spread is the furthest it lay from the printed position;
6. the anharmonic step, off unless asked for (next section).

The certificate (`m08/live_certificate.py`) marks every band. A band's harmonic position is licensed only if its family is licensed *and* its own spread is within 3 cm⁻¹ in every presentation tried — a sample, not a bound. The corrected positions are printed either way. The certificate also says whether the networks have seen the molecule (`m08/seen.py`).

Steps 2–3 come from the corpus where it holds the molecule as these steps compute it (`m08/reuse.py`); the run time is estimated before a run (`m08/runtime.py`). The pipeline takes one neutral, closed-shell molecule with an aromatic ring, made of the elements the networks trained on; anything else is refused before any computation, with the reason. A molecule outside the sizes the networks trained on, or with a kind of charged atom or a size of aromatic ring no training molecule has, is computed and printed, and no band of it is licensed. Positions are harmonic unless step 6 ran.

The run the notebook shows is benzene on the release networks of version 1.8. Benzene is in those networks' training data, so the run shows what a certificate looks like and is not an out-of-sample test.

## The anharmonic step: what we tried, what we learned, and what the certificate may say

*For readers without chemistry:* the usual way to compute a spectrum treats every chemical bond as an ideal spring, which is called the **harmonic** picture. Real bonds are not ideal springs — they soften as they stretch — so a real band sits a little below the harmonic one. That difference is the **anharmonic shift**, a few to a few tens of wavenumbers (cm⁻¹) for most bands and more than a hundred for the C–H stretches, and the certificate is only as good as its handling of it.

The pipeline's spectrum is ν = ω (from the network's corrected stiffness) + Δ_anh (the anharmonic shift). The network is module 05's; this section is the story of the second term, because the path to it is a better lesson than the result. In the pipeline it is step 6: off unless a run asks for it with `--anharmonic-minutes`.

**Step one: how cheaply can the shift be computed?** The shift needs a second, more expensive kind of calculation. We registered two candidate levels before measuring, one cheap (G) and one cheaper still (B), and asked how far each lands from a trusted reference. G came within **0.19 cm⁻¹ (root mean square) and 0.34 at worst**; B missed by **3.16 and 7.51**, which was predicted and is why the prediction was written first. G it is. The saving against the trusted route was real but smaller than hoped: the five molecules of the shape test cost about **€2,715** at the trusted level and **€1,300** at G, a factor 2.1.

**Step two: does a bigger basis set change the answer?** Not enough to pay for itself, and G was kept.

**Step three: can the shift be learned instead of computed?** For 30 to 60-atom molecules even G is expensive, so we asked whether a small model can predict the shift from cheap features. The reads are per **family** of vibrations — the ring breathing in the plane, the hydrogens flapping out of the plane, the rest — because the families behave differently. The learning curves said: **CH-oop 5.06 and flat** (more data will not help), **ring-ip 3.02 and still learning** (about 36 more scaffolds would reach the line), **'other' 3.25** but needing some 1,607 scaffolds, which nobody will pay for.

**Step four: the diagnosis.** One family's error was absurd — 41.18 cm⁻¹ — and the cause was not the model. The reference method itself, second-order perturbation theory, is out of its domain for a handful of strongly anharmonic out-of-plane modes; its arithmetic divides by a difference that goes to zero. We registered a measure of that breakdown before re-reading, marked the modes it catches (8 of 2,028 in the labels we have), and read again: **'other' fell from 41.18 to 3.84**, and a control that keeps the marked modes reproduced the first read exactly. So the model was never the problem there; the labels were.

**Step five: the verdict, and what a certificate may say.** A rule registered before either read said which route each family may use, with a line at 3 cm⁻¹. It licensed **no anharmonic step in any family**: the best model lands at 3.37 (ring-ip), 3.84 ('other') and 8.38 (CH-oop), and coronene carries nearly every failure where tetracene alone would pass two. The C–H stretches lay above that read's window and were measured afterwards: **6.21 cm⁻¹**. The consequence is in the certificate: **no anharmonic position ν is claimed to 3 cm⁻¹, in any family**. That is a different statement from the licence above. The licence is about the network's *harmonic* position ω against the second DFT functional, and it holds for all four families; nothing here extends it to ν.

But refusing the step is not the same as printing the harmonic position, and the harmonic position is worse: over the same modes it is wrong by **26.23 cm⁻¹ in ring-ip, 8.20 in 'other', 12.48 in CH-oop and 134.24 in the C–H stretches**. A later registration separates the two questions. What the certificate **prints** is the best estimate we have — the anharmonic step with the family's measured error beside it (3.37, 3.84, 8.38 and 6.21 cm⁻¹) — and what it **licenses** for ν stays what the route rule says, which is nothing. A mode the domain measure marks gets no step at all and says so.

**What those error bars rest on.** Two molecules, coronene and tetracene, both hydrocarbons: 56, 23, 22 and 20 modes in ring-ip, 'other', CH-oop and the C–H stretches. Coronene carries the larger error in every family (4.25 against tetracene's 2.35, 5.69 against 1.09, 11.91 against 4.55 and 6.92 against 5.67 cm⁻¹). They are the best numbers we have and they are thin.

**What has run.** The step has run on benzene and on benzonitrile. Benzene, on the release networks of version 1.8 (the run the notebook shows): 28 of 30 bands got the step, and the force field took 491.7 s on the laptop. In an earlier run of benzene, on version 1.4, the four registered checks passed against a stored reference force field; the closest call was the C–H stretch pair, which differs by 1.7 cm⁻¹ against a tolerance of 1.96. Benzonitrile, on version 1.4: 27 of 33 bands got the step. The six without one are the five lowest bands and the C≡N stretch; they are printed harmonic, because no error was measured for that kind of mode. The check against an independent force field could not be read for benzonitrile, because no such field exists for a substituted molecule; its force field took 1,830.9 s.

**What is not done.** Nothing measured here shows that the step is right for a substituted molecule: its error bars come from two unsubstituted hydrocarbons, and it serves only molecules made of C, H, N and O. A hindered methyl group's policy is designed and not built. Whether more training scaffolds are bought for the in-plane ring family is a decision, not a measurement. And the corpus holds no molecule shaped like coronene, which is precisely the shape that fails here.

The notes behind this section are in the plan's repository: `GoalGathering/notes/Design_2026-10-13_Spectral_Shape_Anharmonic_Step.md`, `PreRegistration_2026-10-14_S2_Anharmonic_Shift.md`, `PreRegistration_2026-11-04_Anharmonic_Route_Rule.md`, `Design_2026-11-13_VPT2_Domain_Marks.md`, `PreRegistration_2026-11-14_Printed_Band_Position.md` with its amendment, and the reads they name.

## The scenarios

The officer is tested on requests whose pass lines were frozen before the build (`PRE_REGISTRATION.md`; `scenarios/scenarios.json` carries the dated amendments): five pre-registered requests (S1, S2, S3, S4a, S8) and three cases added to them (S2b, S4b, S4c). Three mechanical checks stand beside them: S5, the catalogue's own consistency check; S6, the accessibility of the public site; S7, that every cost line traces to a run log, the price table or the anchor registry.

In the run the notebook reads (`out/scenario_results_submitted.json`), all eight requests produced the registered kind of output, S7 traced 6 of 6 cost lines, and S5 found no problems in a catalogue of 14,258 molecules. S8 is the failure case: on benzene the coupled-cluster composite deviates from CCSD(T) by more than the laboratory tolerance in some families, and the certificate marks those families as not decidable at that rung.

## How to run

Since 18 Dec 2026 the module runs only inside the plan's repository: its snapshot mode is retired and `m08/make_snapshot.py` is removed (TASKS 422; `m08/__init__.py` refuses a snapshot). The submitted module, with its snapshot, is the repository `udacity-industry-ai-synthesis`, tag `udacity-passed-2026-12-17`; the instructions below are as submitted.

In the submitted repository. It reads its frozen `snapshot/`; no other folder is needed, and nothing touches a machine:

```bash
pip install -r requirements.txt
jupyter nbconvert --to notebook --execute notebook/integrated_system.ipynb --output executed.ipynb   # the notebook, from stored records
python run_scenarios.py --no-candidate     # the scenarios again: S1–S4 and S8, and the cost check S7; S3 on a fixed candidate
```

`--no-candidate` is needed there because the fresh candidate of S3 is drawn from module 06's trained model, whose weights are not in this repository. S5 (`--with-catalog`) rebuilds the website export and S6 needs the built site and a browser; both belong to the plan's repository, and S6's status is read from the record of its run (`out/s6_accessibility_2026-10-11.json`). The pipeline itself needs psi4, pyscf and the release networks' weights, which are in the plan's repository; in a submitted copy `python -m m08.pipeline` says so and stops, and the notebook shows a stored run of it. The tests in `tests/` check the module against the plan's own folders and run in the plan's repository.

In the plan's repository (from `plans/05_delta-probed-ir-pipeline`):

```bash
python modules/08_industry_synthesis/run_scenarios.py --with-catalog --submitted   # S1–S4, S8 end to end; S7; S5 (the export builder, ≈ a minute);
                                                                          # --submitted also writes out/scenario_results_submitted.json
python -m pytest modules/08_industry_synthesis/tests tests/test_m08_*.py -q   # the module's and the pipeline's tests, no machine
cd modules/08_industry_synthesis && python -m m08.pipeline --name benzene --smiles c1ccccc1 --out <folder> --threads 6
                                                                          # the pipeline; CORPUS_QC_PYTHON names the psi4 env
python modules/08_industry_synthesis/notebook/make_notebook.py            # writes and executes integrated_system.ipynb (needs a run of run_scenarios.py first)
python modules/08_industry_synthesis/make_summary.py                      # the paper from notebook/results.json; refuses outside 1,500–2,000 words
cd modules/08_industry_synthesis && python -m m08.make_snapshot           # freezes what the scenarios and the notebook read into snapshot/
```

Environment: Python 3.14. `requirements.txt` is the `pip freeze` of a fresh virtual environment in which the notebook and the scenarios ran from a copy of the submitted files in an empty folder. The pipeline is built on RDKit, Psi4 (Smith et al., 2020), PySCF (Sun et al., 2020) and PyTorch (Paszke et al., 2019); the paper's references give them in full.

In the submitted repository everything the scenarios and the notebook read or import from outside the module's folder lies under `snapshot/`, at the path it has in the plan's repository — data, records, the three measurement networks whose files the certificate names by hash, and the code of module 05 and of the plan's `probes/` that the module imports; `snapshot/MANIFEST.json` lists every file with its size, its sha256 and the plan commit it was frozen from.

## Files

- `notebook/integrated_system.ipynb` — the problem, the system with its architecture diagram, the scenarios run end to end, the failure case, a stored pipeline run, the evaluation.
- `notebook/results.json`, `notebook/figures/` — the notebook's numbers and figures; the paper is built from them.
- `module_summary.pdf` — the reflective synthesis paper in the Udacity APA 7 template.
- `m08/` — the code. The service: `officer.py` (the decision), `run_gate.py` (the gate a run order must pass), `certify.py` (the catalogue certificate), `licence.py` and `accuracy.py` (the licence and the measured error, read from the network's records), `prices.py` (the measured price table), `catalog.py`, `replay.py`, `candidates.py`, `spectrum.py`, `stored_run.py`. The pipeline: `pipeline.py`, `live_certificate.py`, `own_spread.py`, `domain.py`, `molecule.py`, `seen.py` and the modules they import.
- `rules/rules.json` — the rule table the gate reads (module 07's, 41 rules).
- `scenarios/` — the pre-registered scenarios with their dated amendments; `run_scenarios.py` — the runner; `out/` — its records: the results, the certificates, the request ledger and the record of S6.
- `tests/` — the module's tests (they run in the plan's repository).
- `snapshot/` — the frozen files the module reads from the rest of the project, with `MANIFEST.json`.
- `PRE_REGISTRATION.md` (the frozen scenarios and pass lines with their outcome) · `PROVENANCE.md` (the dated record of how the module was built). The first design and the dated build notes were removed on 16 December 2026; they are in this repository's history.
- `requirements.txt` · `SUBMISSION.txt` (what this repository holds).

The scripts that build the notebook and the paper, the pipeline's own tests and the records of the pipeline's runs stay in the plan's repository, in the module's folder
[`modules/08_industry_synthesis`](https://github.com/thebreadishard/udacity-capstone-plan/tree/master/plans/05_delta-probed-ir-pipeline/modules/08_industry_synthesis).

## Repository

Submitted as the public repository `udacity-industry-ai-synthesis` (its default branch `main` is the one the review reads). Its commit history
is this module's own, carried over from the plan's repository [udacity-capstone-plan](https://github.com/thebreadishard/udacity-capstone-plan),
where the module lives as `plans/05_delta-probed-ir-pipeline/modules/08_industry_synthesis/`. The last commit on `main` keeps only the files
listed in `SUBMISSION.txt`.

The pipeline continues in the public repository [aromir](https://github.com/thebreadishard/aromir), which takes over this module's pipeline; at the time of writing it still builds the inputs of an earlier network version.
