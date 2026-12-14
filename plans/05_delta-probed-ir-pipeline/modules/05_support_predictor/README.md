# Module 05 — can a Transformer learn how a cheap calculation of a molecule's vibrations must be corrected? (Udacity "Deep Learning Systems")

**In one line:** a small Transformer, judged on 20 molecules it had not seen, learned how far the infrared bands of a cheap
quantum-chemical calculation shift under a second calculation (ring vibrations: 20.34 cm⁻¹ off without correction,
5.35 with it), did not learn the couplings between vibrations at all, and gained nothing consistent from twice the depth.

## The capstone this module belongs to

This repository is one of seven modules (02–08) of my Udacity AI Mastery capstone. The capstone builds a system that
predicts a molecule's infrared spectrum — the frequencies of infrared light it absorbs and emits — for flat carbon-ring
molecules (polycyclic aromatic hydrocarbons, PAHs), the family whose infrared glow astronomers see throughout space:
a neural network corrects a cheap quantum-chemical calculation, and the system states how well each number is known.
Module 02 mapped the predictions that already exist, and Module 03 collected the laboratory measurements they are compared with.
Module 04 asked whether the existing predictions can be improved cheaply by a model that learns their error against the
laboratory; three models could not (mean absolute error 6.49 cm⁻¹ without correction, 6.40 at best). Module 05, this
repository, takes the other route and is the capstone's first neural network: it learns the difference between two
calculations of the same molecule, a target that holds no measurement conditions and no wrongly paired bands. The later
modules generate candidate molecules (06), add an agent that watches the long calculations (07) and join everything
into one pipeline (08). All seven are planned and developed in the capstone's planning repository,
[udacity-capstone-plan](https://github.com/thebreadishard/udacity-capstone-plan).

## Project description

**Sequence modelling with a Transformer (PyTorch).** A molecule enters as a sequence of tokens, one per vibration of a cheap
calculation. For every pair of vibrations of the same kind the network predicts one element of a correction matrix towards a
second calculation: the diagonal is how far each band shifts, the off-diagonal elements are couplings between vibrations. Task,
split, seeds and the one controlled change were written down before the first run.

*For readers without chemistry:* the colours at which a molecule absorbs infrared light follow from a table of spring stiffnesses
between its atoms (the *Hessian*). A cheap calculation gives that table with systematic errors; an expensive one gets it right but
is affordable only for small molecules. The capstone trains a network to predict the difference between two such tables from the
cheap one, so that the expensive calculation is needed for a few molecules only. In this module both tables are cheap ones (two
variants of density-functional theory, B3LYP and ωB97X): such differences can be computed for hundreds of molecules, and they show
whether the difference can be learned at all before expensive data are spent on it. Each *band* (an absorption at one frequency,
given in the unit cm⁻¹) belongs to one vibration; vibrations are grouped into four *families* (C–H stretch, C–H out-of-plane
bend, ring in-plane, other). The network is judged on molecules it never saw, by the root-mean-square error of its predicted
shifts in cm⁻¹, against two rules that need no learning: the *zero rule* (no correction) and the *family-median rule* (every
vibration gets the typical shift of its family). One-line definitions are in the [glossary](https://github.com/thebreadishard/udacity-capstone-plan/blob/master/plans/05_delta-probed-ir-pipeline/modules/GLOSSARY.md).

**Result** (test molecules, root-mean-square error in cm⁻¹, mean over three seeds; the yardstick is the second calculation, not a
laboratory measurement):

| family | shifts: zero rule | family median | baseline (2 layers) | 4 layers | couplings: zero rule | baseline | 4 layers |
|---|---|---|---|---|---|---|---|
| ring in-plane | 20.34 | 15.64 | 5.35 | 5.60 | 4.02 | 4.02 | 4.02 |
| C–H out-of-plane | 24.08 | 8.12 | 4.04 | 4.54 | 3.21 | 3.23 | 3.22 |
| C–H stretch | 43.78 | 2.71 | 2.97 | 2.65 | 0.47 | 0.47 | 0.47 |
| other | 19.23 | 14.53 | 8.08 | 9.36 | 2.42 | 2.38 | 2.41 |

- **The band shifts are learned.** The baseline beats both rules in 3 of the four families; the ring in-plane error falls
  from 20.34 to 5.35 cm⁻¹. In the C–H stretch family the family-median rule
  (2.71) is better than the network (2.97): one constant
  already describes that shift.
- **The couplings are not learned.** Both networks stay within 0.04 cm⁻¹ of the zero rule in every family: they learned
  to predict almost no coupling.
- **Twice the depth brought no consistent gain.** Four layers are better in 1 and worse in 3 of
  the four families, by at most 1.28 cm⁻¹ (235,907 against 135,939
  parameters). An earlier execution of the same experiment with the same seeds (8 October 2026, `notebook/results_2026-10-08.json`)
  differs from this one by up to 0.84 cm⁻¹ in a cell of the table;
  the difference between two and four layers is larger than that in the 'other' family only.
- **The training budget was tight for the baseline.** The cap of 30 epochs, not early stopping, ended 4 of the
  6 training runs, all three of the baseline among them.

**What came next:** why the couplings were not learned, and what did learn them, is the subject of the follow-up experiments
of 23 September – 10 October 2026. They are kept as a dated record in `notebook/followups.ipynb`, outside the graded
experiment, and the report tells them in one section (*What Followed*).

**What I built:** a notebook that loads and inspects the data, defines and trains the baseline and the one changed
configuration, and evaluates both (`notebook/deep_learning.ipynb`); the design sheet of the model, whose code the notebook's model cell holds
(`m05/deltah_model.py`); and the Deep Learning Systems Analysis Report (`module_summary.pdf`).

**Dataset:** `data/corpus_release/layerA2_2026-09-23.npz` — my own corpus of computed molecular force fields: **14,607
samples (vibrations) in 224 molecules**, each molecule with its Hessian at two levels of density-functional theory
(B3LYP/6-31G* and ωB97X/6-31G*) on the same geometry. A sample is one vibration: a token of 23 numbers from the cheap
calculation, with its row of the correction matrix as the label. The split is by molecule (186 training,
18 validation, 20 test), because the vibrations of one molecule are strongly correlated. The data
are the output of the quantum-chemistry program psi4 for real molecules: computed reference data of the kind this field
publishes and trains on, not drawn from a generative model and not AI-generated. They are public in this repository and in the
planning repository ([data folder](https://github.com/thebreadishard/udacity-capstone-plan/tree/master/plans/05_delta-probed-ir-pipeline/modules/05_support_predictor/data/corpus_release)), under the Creative Commons Attribution 4.0 licence
([LICENSE-DATA.md](https://github.com/thebreadishard/udacity-capstone-plan/blob/master/LICENSE-DATA.md)), which allows academic use. They were not used in my earlier capstone
projects, which used NASA's PAH database and laboratory spectra from NIST. In the Transformer's sense a molecule is one sequence and
a vibration one labelled token, as a word is in the token-level labelling of a text.

## How to run the project

```bash
pip install -r requirements.txt
jupyter nbconvert --to notebook --execute --inplace notebook/deep_learning.ipynb
```

The pinned versions need Python 3.14. The notebook was made and tested with Python 3.14.6 on Windows 11, on the CPU. It downloads
nothing. The stored run, of 14 December 2026, took about 24 minutes on a laptop: it trains two configurations with three seeds each.
It used eight CPU threads, set with the environment variable `M05_THREADS`; without that variable the notebook uses two threads and
takes longer.

The command runs every cell top to bottom and stores the outputs in the notebook file; it also writes `notebook/results.json` and
the figures in `notebook/figures/` again. Repeated in the same environment, the stored run reproduced itself exactly. The execution of
8 October 2026, with the same recipe and seeds but in another Python environment, did not: it gave 5.37 cm⁻¹ for the ring
in-plane shifts where the stored run gives 5.35, the two differ by up to 0.84 cm⁻¹ elsewhere in
the table, and the best epochs of the four-layer runs moved from 30, 29, 28 to 18, 30, 17.
I did not establish what in the environment causes the difference, so a run on another machine can differ by as much. The two closing
text cells of the notebook (5.1 and 6) are text written from the stored run's numbers; they do not change when the notebook is run again.

For a check of the pipeline in a few minutes, run three epochs with one seed into a copy, which leaves the stored notebook, its
results and its figures untouched (the copy's results go to `results_quick.json`, its figures to `figures_quick/`; its closing cells
still show the stored run's text):

```bash
M05_QUICK=1 jupyter nbconvert --to notebook --execute --output deep_learning.quick.ipynb notebook/deep_learning.ipynb
```

On Windows PowerShell, set the variable first with `$env:M05_QUICK = "1"`. To step through the cells in a browser instead,
install the notebook interface as well (`pip install notebook`; it is not in `requirements.txt`) and open the file with
`jupyter notebook notebook/deep_learning.ipynb`.

The notebook needs only the files in this repository; before submission it was executed in full in a fresh clone, with nothing
else present. `requirements.txt` was created with `pip freeze > requirements.txt` in a new virtual environment that holds only
what the notebook needs: PyTorch (the CPU build that `pip` installs on Windows), NumPy, pandas and Matplotlib, nbconvert and
ipykernel to execute it, and what those install. The stored outputs of the notebook come from a run in that environment.

`notebook/followups.ipynb` is a record and does not run by itself: its cells were executed as the continuation of the main
notebook's run of 8 October 2026 and use that run's variables. Its first cell says how to read it.

### Where the data come from

The corpus release was built by `m05/build_release.py` from the Hessians my capstone computed for each molecule with psi4.
That builder, the scripts that ran the calculations, `notebook/make_notebook.py` (writes and executes the notebook),
`make_summary.py` (builds the report), the recipe that was fixed before the first run (`RECIPE.md`), the records and later
corpus releases the follow-up record names, and `PROVENANCE.md` (the dated history of every step) stay in the capstone's planning
repository, in the module's folder [`modules/05_support_predictor`](https://github.com/thebreadishard/udacity-capstone-plan/tree/master/plans/05_delta-probed-ir-pipeline/modules/05_support_predictor). Every input file of the release is listed with its
SHA-256 checksum in `data/corpus_release/layerA2_2026-09-23_manifest.json`.

## Use of AI assistance

All code and text of this module — the notebook, the model code, the scripts that made its data, this README and the written report — were written with Claude (Anthropic), an AI assistant, under my direction. I typed none of the code by hand. What is mine: the question, the choice of the data, the recipe and the decisions along the way, and the review of the code, the outputs and the text. Every number traces to a named script and commit, and the text was revised against the notebook's actual outputs. The data are quantum-chemical calculations my capstone ran itself, not AI-generated.

## Files

- `notebook/deep_learning.ipynb` — the graded experiment: Setup · Load and inspect · Baseline model · Training · Controlled
  comparison · Evaluation (with a reading of the comparison) · Summary.
- `m05/deltah_model.py` — the design sheet of the model; the notebook's model cell is a copy of its classes.
- `data/corpus_release/` — the dataset and its manifest of checksums.
- `notebook/results.json` — the metrics the report's table and text and the notebook's closing cells are built from.
- `notebook/figures/` — the four figures the notebook writes; the report shows three of them.
- `module_summary.pdf` — the Deep Learning Systems Analysis Report in the Udacity APA 7 template.
- `notebook/followups.ipynb` — the dated record of the follow-up experiments (sections 7–12.7), with its stored outputs;
  `notebook/results_2026-10-08.json` — the main run those follow-ups continued from.
- `requirements.txt` — the pinned environment.
- `SUBMISSION.txt` — the list of files this repository holds.

## Repository

Submitted as the public repository `udacity-deep-learning-systems`, on its one branch `main`. Its commit history is this
module's own, carried over from the capstone's planning repository [udacity-capstone-plan](https://github.com/thebreadishard/udacity-capstone-plan), where the module lives as
`plans/05_delta-probed-ir-pipeline/modules/05_support_predictor/`. The last commit on `main` keeps only the files listed in
`SUBMISSION.txt`.
