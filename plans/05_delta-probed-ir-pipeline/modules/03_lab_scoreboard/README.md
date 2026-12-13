# Module 03 — the laboratory scoreboard (Udacity "Conduct a Statistical Analysis Using Python")

## The capstone this module belongs to

This repository is one of seven modules (02–08) of my Udacity AI Mastery capstone. The capstone builds a system that
predicts a molecule's infrared spectrum — the frequencies of infrared light it absorbs and emits — for flat carbon-ring
molecules (polycyclic aromatic hydrocarbons, PAHs), the family whose infrared glow astronomers see throughout space:
a neural network corrects a cheap quantum-chemical calculation, and the system states how well each number is known.
Module 02 mapped the predictions that already exist. Module 03, this repository, collects the laboratory measurements
that predictions are compared with and asks how far two kinds of measurement agree with each other. The later modules
build the strongest fair version of the existing approach (04), train the correcting network (05), generate candidate
molecules (06), add an agent that watches the long calculations (07) and join everything into one pipeline (08). All
seven are planned and developed in the capstone's planning repository,
[udacity-capstone-plan](https://github.com/thebreadishard/udacity-capstone-plan).

## Project description

A statistical analysis of laboratory infrared band positions of polycyclic aromatic hydrocarbons
(PAHs) measured in two ways: frozen in an argon matrix near 10 K (NASA's PAHdb experimental library)
and as a hot vapour (NIST Chemistry WebBook gas-phase records). The analytical question, fixed in
`PRE_REGISTRATION.md` before any matrix band was paired with a gas peak: **is the offset between a
band's matrix position and its gas-phase position zero, per band family?** The answer feeds the
capstone, whose own predictions will later be compared with laboratory measurements such as these.

*For readers without chemistry:* a molecule's infrared spectrum is the list of frequencies at which it absorbs infrared light (positions, in the unit
cm⁻¹) and how strongly (intensities). Laboratories measure these spectra in two ways: with the molecules frozen into solid argon at about −263 °C (a
*matrix*), which is precise but can shift the positions slightly, or as a hot vapour (*gas phase*), which is free of a surrounding solid but
blurrier. This module asks, for each kind of vibration (a *band family*), whether the two agree, because the capstone's own predictions will later be compared
with such measurements. The statistical test is a rank test (Wilcoxon) that asks whether the offsets are centred on zero without assuming a bell curve; the Holm
correction accounts for asking that question once for each of the six families that have enough pairs. **Result:** in those six families the frozen-argon position typically lies 3 to 6 cm⁻¹ above the hot-gas position (the range of the six family medians), less than 1 % of a band's position. A prediction can therefore not be checked more finely than that without saying which kind of measurement it is compared with. Checks added after the result (the notebook's last section, not pre-registered) leave the sign of the offset and its pooled size in place, find in one benzene record no sign of a wavenumber error of the gas records beyond about 1.4 cm⁻¹, and show that within the separate families the difference is firm in two of the six and likely in the other four, where too few bands or doubtful pairings leave it open. The data cannot say how much of the offset is due to the heat; the argon's part shows only for naphthalene, on three of four bands. One-line definitions of the terms are in the [glossary](https://github.com/thebreadishard/udacity-capstone-plan/blob/master/plans/05_delta-probed-ir-pipeline/modules/GLOSSARY.md).

**What I built:** a notebook with descriptive statistics, three visual models and one pre-registered
hypothesis test (`notebook/analysis.ipynb`), and the Statistical Analysis Report
(`Statistical_Analysis_Report.pdf`, also as `module_summary.pdf`). The tidy band table and the
matrix–gas pairs the notebook reads were made by a builder script that stays in the capstone's planning repository
(see *Where the data come from* below).

**Dataset:** `notebook/bands_lab.csv`, 4,218 rows × 31 columns — every band of the PAHdb
*experimental* library v3.10 (https://www.astrochemistry.org/pahdb/experimental/3.10, 84 entries,
3,896 bands) plus the peaks of eight gas-phase NIST Chemistry WebBook records
(https://webbook.nist.gov/chemistry/, six molecules: five PAHs and benzene) and four more benzene bands from NIST's quantitative infrared record of benzene (0.125 cm⁻¹ resolution; the rows with role `R0 scoreboard` in the table). The pairs used by the test are in `notebook/pairs_matrix_gas.csv` (74 rows).
These are laboratory measurements, publicly available before this capstone started, not synthetic, not
AI-generated, and not the Module 02 dataset (which was the *computed* PAHdb library).

## How to run the project

```bash
pip install -r requirements.txt
jupyter nbconvert --to notebook --execute --inplace notebook/analysis.ipynb
```

The notebook was made and tested with Python 3.14.6 on Windows 11. It downloads nothing and runs in about 20 seconds on a laptop.

The command runs every cell top to bottom and stores the outputs in the notebook file. To step through the cells in a
browser instead, install the notebook interface as well (`pip install notebook`; it is not in `requirements.txt`) and open
the file with `jupyter notebook notebook/analysis.ipynb`.

The notebook needs only the files in `notebook/`; before submission it was
executed in a fresh clone of this repository, with nothing else present. `requirements.txt` was created with
`pip freeze > requirements.txt` in a new virtual environment that holds only what the notebook needs: pandas, NumPy, SciPy and
Matplotlib for the analysis, nbconvert and ipykernel to execute it, and what those install. The stored outputs of the notebook come
from a run in that environment. The pinned versions need Python 3.12 or newer.

### Where the data come from

The dataset and the pairs were made by `build_lab_tables.py`, which reads the parsed PAHdb experimental tables
and the NIST WebBook cache; it stays in the capstone's planning repository, in the module's folder
[`modules/03_lab_scoreboard`](https://github.com/thebreadishard/udacity-capstone-plan/tree/master/plans/05_delta-probed-ir-pipeline/modules/03_lab_scoreboard), together with `notebook/make_notebook.py`
(writes and executes this notebook), `make_summary.py` (builds the report), the module's further band-list scripts
and `PROVENANCE.md` (sources, versions, checksums).

## Use of AI assistance

All code and text of this module — the notebook, the scripts that made its tables, this README and the written report — were written with Claude (Anthropic), an AI assistant, under my direction. I typed none of the code by hand. What is mine: the question, the choice of the data, the decisions along the way, and the review of the code, the outputs and the text. Every number traces to a named script and commit, and the text was revised against the notebook's actual outputs. The spectra and the matrix band positions are laboratory measurements from NASA's and NIST's public collections, not AI-generated; the gas-phase peak positions were read off the public spectra by the builder script, and the uncertainty columns of the table are derived from them and from published and computed auxiliary values.

## Files

- `PRE_REGISTRATION.md` — the frozen test form (committed alone, before the join was computed).
- `notebook/analysis.ipynb` — Load · Descriptive statistics · Visual models · Hypothesis test · Checks added after the result · Summary.
- `notebook/bands_lab.csv` — the dataset: one row per laboratory band (4,218 rows × 31 columns).
- `notebook/pairs_matrix_gas.csv` — the matrix–gas pairs formed under the pre-registered rule.
- `notebook/test_results.json` — the test output the report's table is built from.
- `notebook/sensitivity_results.json` — the output of the checks added after the result (13 December 2026).
- `notebook/figures/` — the three figures, as the notebook writes them.
- `Statistical_Analysis_Report.pdf` — the Statistical Analysis Report in the Udacity APA 7 template; `module_summary.pdf` is the same file
  under the name the rubric's overview uses.
- `SUBMISSION.txt` — the list of files this repository holds.

## Repository

Submitted as the public repository `udacity-statistical-analysis`, with two branches: `main` (the default branch the review reads) and the
development branch `module-03-lab-scoreboard`. Its commit history is this module's own, carried over from the capstone's planning repository
[udacity-capstone-plan](https://github.com/thebreadishard/udacity-capstone-plan), where the module lives as
`plans/05_delta-probed-ir-pipeline/modules/03_lab_scoreboard/`. The last commit on `main` keeps only the files listed in `SUBMISSION.txt`.
