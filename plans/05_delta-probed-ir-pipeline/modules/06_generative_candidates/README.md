# Module 06 — can a small Transformer write new aromatic molecules? (Udacity "Generative AI Applications")

**In one line:** a character-level Transformer with 3.2 million parameters, trained on 160,972 public
molecules written as text, writes valid molecules in 92 % of its samples and new ones in
91 % of the distinct ones, returns a training molecule in 9.1 % of its
samples, and follows a request for a kind of molecule in 71 % of its samples.

## The capstone this module belongs to

This repository is one of seven modules (02–08) of my Udacity AI Mastery capstone. The capstone builds a system that
predicts a molecule's infrared spectrum — the frequencies of infrared light it absorbs and emits — for flat carbon-ring
molecules (polycyclic aromatic hydrocarbons, PAHs), the family whose infrared glow astronomers see throughout space:
a neural network corrects a cheap quantum-chemical calculation, and the system states how well each number is known.
Module 02 mapped the predictions that already exist, Module 03 collected the laboratory measurements they are compared
with, Module 04 tested classical models on the existing predictions' errors and Module 05 trained the capstone's first
neural network. Module 06, this repository, is the generative one: a model that proposes molecules of the family, as
candidates for a later calculation. The later modules add an agent that watches the long calculations (07) and join
everything into one pipeline (08). All seven are planned and developed in the capstone's planning repository,
[udacity-capstone-plan](https://github.com/thebreadishard/udacity-capstone-plan).

## Project description

**Transformer-based sequence generation (PyTorch).** A molecule can be written as a line of text, a SMILES string:
`c1ccccc1` is benzene, a ring of six carbon atoms. The model reads such lines token by token and learns to predict the next
token; sampled token by token, it writes new lines. The generative task is to write new fused-aromatic molecules —
molecules with flat rings of atoms that share an edge — as valid SMILES strings that are not copies of the training data. A generated
string is a proposal for a calculation, never a claim about a molecule.

The model is a decoder-only Transformer, defined and trained in the notebook's own cells in plain PyTorch. The Hugging Face
Transformers library is not used: its pretrained models and tokenizers are for natural language, and this task has an
alphabet of 30 chemical symbols and no pretrained model to start from.

**Result** (mean of three models that differ in their random seed, 10,000 samples each at sampling temperature
1.0; each threshold was written down before the first full training):

| measure | measured | threshold | verdict |
|---|---|---|---|
| valid molecules among the samples | 92.5 % | at least 85 % | met |
| distinct among the valid | 99.2 % | at least 95 % | met |
| not in the training part, among the distinct | 90.7 % | at least 50 % | met |
| with a ring skeleton the training part does not hold | 53.8 % | at least 30 % | met |
| training molecules among the samples | 9.1 % | at most 10 % | met |
| of the dataset's kind, among the new molecules | 94.5 % | 30 % to 60 % | not met |
| spread of validity over the three seeds | 0.3 % | at most 3 % | met |
| samples that give what is asked for (conditioned model) | 71.1 % | at least 80 % | not met |

Of the 8 thresholds that were written down before training, 6 were met; not met: project fit (0.945, predicted between 0.3 and 0.6); obedience (0.711, predicted at least 0.8). The project fit lies above its range: the prediction assumed that many new molecules would leave the dataset's kind, and 94 % stay within it. The prediction was wrong. Part of the reason is the model's alphabet, which has no sign for a charge and no element outside the dataset's: of the ways to leave the kind (a charged atom, another element, too many atoms, no fused rings) the samples of seed 0 show only: more than 30 heavy atoms and no fused aromatic rings. The high value also says that the model stays close to the kind of molecule it was shown. Obedience was written down as a share of all samples, the strings that
are no molecule included; among the valid samples it is 86.1 %.

- **The notation is learned.** A control that only counts which token follows the previous four writes valid molecules in
  3 % of its samples; the Transformer in 92 %.
- **It fails in three measurable ways.** Of 10,000 samples of one model, 761 are no molecule;
  9.1 % of the samples are training molecules; and of 8,309 new molecules,
  454 are not of the dataset's kind.
- **Careful means repetitive.** At temperature 0.7 validity rises to 98 % and the share of copies to
  18.4 %.
- **Steering works in part.** Two tokens that name the number of rings and which of nitrogen, oxygen and sulfur the
  molecule holds are obeyed in 71 % of all samples over twelve requests, and in
  86 % of the valid ones; among the valid ones least for two rings with sulfur
  (69 %).

**What I built:** a notebook that loads and inspects the data, defines the tokenizer, the model and the training function,
trains a demonstration model, loads the four fully trained models, generates samples and evaluates them
(`notebook/generative_model.ipynb`), and the Generative AI Analysis and Ethics Report (`module_summary.pdf`).

**Dataset:** 160,972 fused-aromatic molecules from [PubChem](https://pubchem.ncbi.nlm.nih.gov), the public database
of molecules that chemists have deposited (public domain), retrieved through its programming interface on 24 September 2026
and filtered to neutral molecules of C, H, N, O, S, F and Cl with at most 30 heavy atoms and at least two fused aromatic
rings. `data/README.md` gives the query, the count after every filter and the checksums of the two files. The records are real and
human-made, not synthetic and not AI-generated, and no earlier project of my capstone uses them. The split is by ring
skeleton (125,065 training, 15,434 validation, 20,473 test molecules), so
that no ring skeleton of the test part occurs in the training part.

## How to run the project

```bash
pip install -r requirements.txt
jupyter nbconvert --to notebook --execute --inplace notebook/generative_model.ipynb
```

The pinned versions need Python 3.14. The notebook was made and tested with Python 3.14.6 on Windows 11, on the CPU. It
downloads nothing. The stored run, of 14 December 2026, took about 42 minutes on a laptop with four CPU threads (the
environment variable `M06_THREADS` sets the number).

**What runs and what is loaded.** Training one full model takes 10 to 17
hours on a CPU, 50 hours for the four, so the notebook does not repeat those trainings. It trains a
demonstration model live with the same training function, on 4,000 molecules for 3 epochs,
and loads the four full models from `notebook/weights/` (`seed0`, `seed1`, `seed2`, `conditioned`: the weights as `.pt`,
the per-epoch record of each training as `.json`). Every sample is generated and every measure computed when the notebook
runs. The demonstration model writes valid molecules in 2 % of its samples, the full models in
92 %.

The command runs every cell top to bottom and stores the outputs in the notebook file; it also writes
`notebook/results.json` and the figures in `notebook/figures/` again. Sections 6 and 8 of the notebook are text
written from the stored run's numbers; they do not change when the notebook is run again.

For a check of the pipeline in a few minutes, run a shorter demonstration with fewer samples into a copy, which leaves the
stored notebook, its results and its figures untouched (the copy's results go to `results_quick.json`, its figures to
`figures_quick/`; its closing cells still show the stored run's text):

```bash
M06_QUICK=1 jupyter nbconvert --to notebook --execute --output generative_model.quick.ipynb notebook/generative_model.ipynb
```

On Windows PowerShell, set the variable first with `$env:M06_QUICK = "1"`. To step through the cells in a browser instead,
install the notebook interface as well (`pip install notebook`; it is not in `requirements.txt`) and open the file with
`jupyter notebook notebook/generative_model.ipynb`.

The notebook needs only the files in this repository; before submission it was executed in full in a fresh clone, with
nothing else present. `requirements.txt` was created with `pip freeze > requirements.txt` in a new virtual environment
that holds only what the notebook needs: PyTorch (the CPU build that `pip` installs on Windows), RDKit, NumPy, pandas,
Matplotlib, seaborn and Pillow, nbconvert and ipykernel to execute it, and what those install. The stored outputs of the
notebook come from a run in that environment.

### Where the rest is

The script that retrieved and filtered the PubChem records, the training script the four full models were trained with,
`notebook/make_notebook.py` (writes and executes the notebook), `make_summary.py` (builds the report) and the note in which
the thresholds were fixed before training (`PRE_REGISTRATION.md`) stay in the capstone's planning repository, in the
module's folder [`modules/06_generative_candidates`](https://github.com/thebreadishard/udacity-capstone-plan/tree/master/plans/05_delta-probed-ir-pipeline/modules/06_generative_candidates).

## Use of AI assistance

All code and text of this module — the notebook, the scripts that made its data and its models, this README and the written
report — were written with Claude (Anthropic), an AI assistant, under my direction. What is mine: the question, the choice
of the data, the decisions along the way, and the review of the code, the outputs and the text.

## Files

- `notebook/generative_model.ipynb` — the project: Setup · Load and inspect · Model · Training · Sampling and evaluation ·
  Conditioning · What the outputs show · Ethics · Summary.
- `notebook/weights/` — the four fully trained models and their per-epoch training records.
- `data/` — the dataset in two gzip parts, and its description.
- `notebook/results.json` — the measures the report and the notebook's closing cells are built from.
- `notebook/figures/` — the three figures the notebook writes.
- `module_summary.pdf` — the Generative AI Analysis and Ethics Report in the Udacity APA 7 template.
- `requirements.txt` — the pinned environment.
- `SUBMISSION.txt` — the list of files this repository holds.

## Repository

Submitted as the public repository `udacity-generative-ai-applications`, on its one branch `main`. Its commit history is
this module's own, carried over from the capstone's planning repository [udacity-capstone-plan](https://github.com/thebreadishard/udacity-capstone-plan), where the module
lives as `plans/05_delta-probed-ir-pipeline/modules/06_generative_candidates/`. The last commit on `main` keeps only the
files listed in `SUBMISSION.txt`.
