# Module 04 — can a model learn the error of computed infrared bands? (Udacity "Applied Machine Learning")

**In one line:** three machine-learning models, judged on molecules they had not seen, could not predict the error of NASA's computed
infrared band positions (mean absolute error 6.40 cm⁻¹ at best, against 6.49 cm⁻¹ with no correction), so the published library itself is
the line my capstone's own method has to beat.

## The capstone this module belongs to

This repository is one of seven modules (02–08) of my Udacity AI Mastery capstone. The capstone builds a system that
predicts a molecule's infrared spectrum — the frequencies of infrared light it absorbs and emits — for flat carbon-ring
molecules (polycyclic aromatic hydrocarbons, PAHs), the family whose infrared glow astronomers see throughout space:
a neural network corrects a cheap quantum-chemical calculation, and the system states how well each number is known.
Module 02 mapped the predictions that already exist. Module 03 collected the laboratory measurements that predictions
are compared with. Module 04, this repository, asks whether the existing predictions can be improved cheaply, by a
machine-learning model that learns their error; the improved version would be the fairest thing to compare the
capstone's own network with. The later modules train the correcting network (05), generate candidate molecules (06),
add an agent that watches the long calculations (07) and join everything into one pipeline (08). All seven are planned
and developed in the capstone's planning repository,
[udacity-capstone-plan](https://github.com/thebreadishard/udacity-capstone-plan).

## Project description

**Supervised regression.** Can a machine-learning model learn the error that NASA's library of computed PAH infrared
spectra makes against laboratory band positions, from descriptors of the band and the molecule alone? Because the
answer decides what my own method is compared with, the whole recipe — target, pairing rule, features, four models,
the way molecules are held out, the metrics, no tuning, random seed 0 — was fixed in `RECIPE.md` and committed before
the first training run.

*For readers without chemistry:* a molecule absorbs infrared light at particular frequencies; each is called a *band*, and its *position* is given
in the unit cm⁻¹. NASA's library computes these positions and multiplies them by a fixed number slightly below one (a *scale factor*) to bring them
closer to measurements. The question here is whether a machine-learning model can predict the error that remains, band by band, from simple facts
about the band and its molecule, so that the library could be corrected without new physics. Each model is judged on molecules it never saw
(*leave-one-molecule-out*), by how far its corrected positions still lie from the laboratory ones (the mean absolute error, in cm⁻¹). The *zero
model* makes no correction: it is the library as published. One-line definitions are in the
[glossary](https://github.com/thebreadishard/udacity-capstone-plan/blob/master/plans/05_delta-probed-ir-pipeline/modules/GLOSSARY.md).

**Result:** no model learned the error. The best one under the fixed recipe, a ridge regression, lowers the mean absolute error from 6.49 to
6.40 cm⁻¹; a per-family constant and gradient-boosted trees do no better (the trees reach 6.34 once early stopping is added, a later follow-up). The error varies from band to band within a molecule far more than from molecule to molecule, and
the descriptors do not tell the bands apart. For the capstone this fixes the line its own method has to beat: the library as published, about
6.5 cm⁻¹, which is less than 1 % of a typical band's position.

**What came next:** this negative result supports the route the rest of the capstone takes. The models here, fed simple descriptors,
could not learn the mismatch between a calculation and the laboratory, a mismatch that mixes the error of the theory with measurement
conditions and wrongly paired bands. Module 05 learns something cleaner: the difference between two quantum-chemical calculations of the
same molecule. In its main run of 23 September 2026 both calculations were inexpensive ones, standing in for the cheap-against-accurate
difference the capstone is after, and the part of their difference that shifts the bands was learned (the couplings between vibrations
were not, in that run). On 20 molecules the network had not seen, for example, the unpredicted part of the ring vibrations' shift fell from
about 20 to about 5 cm⁻¹ (the yardstick there is another calculation, not the laboratory, so these numbers are not to be set beside the
ones above).

**What I built:** a notebook that prepares the features, trains and evaluates the models (`notebook/modeling.ipynb`), and the Machine Learning
Analysis Report (`module_summary.pdf`). The training table was made by a builder script that joins the computed and the laboratory bands; it stays
in the capstone's planning repository (see *Where the data come from* below).

**Dataset:** `notebook/training_table.csv`, 2,477 rows × 28 columns — one row per matched pair of a
laboratory band (PAHdb experimental library v3.10, argon matrix,
https://www.astrochemistry.org/pahdb/experimental/3.10) and a computed band (PAHdb theoretical library
v4.00, https://www.astrochemistry.org/pahdb/theoretical/4.00) of the same database entry. An entry is one molecule in one
charge state; at least 25 of the molecules occur in more than one (most often neutral and as a positive ion).
Target: `y_cm` = laboratory position − the library's position. It is a derived table of public
measured and computed science data, not synthetic and not AI-generated.

**Not the dataset of Project 1 or Project 2.** The three tables differ in what a row is and in what they hold:

| project | table | a row is | holds |
|---|---|---|---|
| Project 1 (my Module 02) | `species_pahdb_theoretical_4.00.csv`, 10,749 × 27 | an entry of the computed library (a molecule in one charge state) | nothing from the laboratory |
| Project 2 (my Module 03) | `bands_lab.csv`, 4,218 × 31 | a laboratory band | no computed counterpart of any band |
| this project | `training_table.csv`, 2,477 × 28 | a matched pair of a computed and a laboratory band | both, and their difference |

The laboratory positions are the same published measurements Project 2 used: all 2,477 are among its 3,896 argon-matrix rows. What
is new here is the matching of a computed band to each of them, which neither earlier project's files contain, and the difference between the
two, the target `y_cm`. The builder script `build_training_table.py` in the planning repository made the matching (see *Where the data
come from*).

## How to run the project

```bash
pip install -r requirements.txt
jupyter nbconvert --to notebook --execute --inplace notebook/modeling.ipynb
```

The notebook was made and tested with Python 3.14.6 on Windows 11. It downloads nothing and runs in about one minute on a laptop
(83 folds, three fitted models per fold counting the follow-up).

The command runs every cell top to bottom and stores the outputs in the notebook file. To step through the cells in a
browser instead, install the notebook interface as well (`pip install notebook`; it is not in `requirements.txt`) and open
the file with `jupyter notebook notebook/modeling.ipynb`.

The notebook needs only the files in `notebook/`; before submission it was executed in a fresh clone of this repository, with
nothing else present. `requirements.txt` was created with `pip freeze > requirements.txt` in a new virtual environment that holds
only what the notebook needs: pandas, NumPy, scikit-learn and Matplotlib for the modelling, nbconvert and ipykernel to execute it,
and what those install. The stored outputs of the notebook come from a run in that environment. The pinned versions need
Python 3.12 or newer.

### Where the data come from

The training table was made by `build_training_table.py`, which joins the two parsed PAHdb libraries; it stays in
the capstone's planning repository, in the module's folder
[`modules/04_calibrated_harmonic`](https://github.com/thebreadishard/udacity-capstone-plan/tree/master/plans/05_delta-probed-ir-pipeline/modules/04_calibrated_harmonic),
together with `notebook/make_notebook.py` (writes and executes this notebook), `make_summary.py` (builds the
report) and `PROVENANCE.md` (sources, checksums and the table's distinctness from the Module 02 and 03 datasets).

## Data source and citation

The training table is derived from the NASA Ames PAH IR Spectroscopic Database (PAHdb): its computed library version 4.00 and
its laboratory library version 3.10. The libraries themselves are not redistributed here. This repository holds the 2,477 pairs
the pairing rule forms: for each, the laboratory band's position and relative strength, the computed band's position, scale
factor and strength, and descriptors of the molecule. The full libraries are freely available from PAHdb
([computed](https://www.astrochemistry.org/pahdb/theoretical/4.00), [laboratory](https://www.astrochemistry.org/pahdb/experimental/3.10)).
PAHdb asks its users to cite:

- Boersma, C., Bauschlicher, C. W., Jr., Ricca, A., Mattioda, A. L., Cami, J., Peeters, E., Sánchez de Armas, F., Puerta Saborido, G., Hudgins, D. M., & Allamandola, L. J. (2014). The NASA Ames PAH IR Spectroscopic Database version 2.00: Updated content, web site, and on(off)line tools. *The Astrophysical Journal Supplement Series, 211*(1), 8. https://doi.org/10.1088/0067-0049/211/1/8
- Bauschlicher, C. W., Jr., Ricca, A., Boersma, C., & Allamandola, L. J. (2018). The NASA Ames PAH IR Spectroscopic Database: Computational version 3.00 with updated content and the introduction of multiple scaling factors. *The Astrophysical Journal Supplement Series, 234*(2), 32. https://doi.org/10.3847/1538-4365/aaa019
- Mattioda, A. L., Hudgins, D. M., Boersma, C., Bauschlicher, C. W., Jr., Ricca, A., Cami, J., Peeters, E., Sánchez de Armas, F., Puerta Saborido, G., & Allamandola, L. J. (2020). The NASA Ames PAH IR Spectroscopic Database: The laboratory spectra. *The Astrophysical Journal Supplement Series, 251*(2), 22. https://doi.org/10.3847/1538-4365/abc2c8
- Ricca, A., Boersma, C., Maragkoudakis, A., Roser, J. E., Shannon, M. J., Allamandola, L. J., & Bauschlicher, C. W., Jr. (2026). The NASA Ames PAH IR Spectroscopic Database: Computational version 4.00, software tools, website, and documentation. *The Astrophysical Journal Supplement Series, 282*(1), 7. https://doi.org/10.3847/1538-4365/ae1c38

The laboratory papers behind the individual measurements are named in the table's column `lab_doi`, for the rows whose database record names one (1,849 of the 2,477).

## Use of AI assistance

All code and text of this module — the notebook, the script that made its table, this README and the written report — were written with Claude (Anthropic), an AI assistant, under my direction. I typed none of the code by hand. What is mine: the question, the choice of the data, the recipe and the decisions along the way, and the review of the code, the outputs and the text. Every number traces to a named script and commit, and the text was revised against the notebook's actual outputs. The data are laboratory measurements and quantum-chemical calculations from NASA's public database, not AI-generated.

## Files

- `RECIPE.md` — the recipe as it was fixed on 12 September 2026, committed alone before the first training run, with its dated notes. It is
  kept as written and uses the planning repository's working terms: *line A* is the library as published (the zero model), the *ladder* is the
  capstone's set of test molecules, the *opponent column* is the baseline's held-out prediction for those molecules, the *uncertainty layer* is
  the spread of the baseline's held-out errors, and numbered *decisions* are entries in the capstone's decision log. Its plan to publish the
  table as a separate release was dropped on 18 October 2026: the table is public in this repository and in the planning repository.
- `notebook/modeling.ipynb` — Load and inspect · Preparation and preprocessing · Model selection and training · Evaluation ·
  Follow-up of 3 October 2026 (the tree model with early stopping; the first run's numbers stand) · Summary.
- `notebook/training_table.csv` — the dataset (2,477 rows × 28 columns).
- `notebook/model_results.json` — the metrics the report's table and text are built from.
- `notebook/opponent_column_ladder.csv` — the held-out predictions for the capstone's six test molecules.
- `notebook/uncertainty_layer.csv` — the 68 % and 95 % quantiles of the chosen model's held-out absolute errors, per band family.
- `notebook/figures/` — the three figures, as the notebook writes them.
- `module_summary.pdf` — the Machine Learning Analysis Report in the Udacity APA 7 template.
- `requirements.txt` — the pinned environment.
- `SUBMISSION.txt` — the list of files this repository holds.

## Repository

Submitted as the public repository `udacity-applied-machine-learning`, on its one branch `main`. Its commit history is this module's own,
carried over from the capstone's planning repository
[udacity-capstone-plan](https://github.com/thebreadishard/udacity-capstone-plan), where the module lives as
`plans/05_delta-probed-ir-pipeline/modules/04_calibrated_harmonic/`. The last commit on `main` keeps only the files listed in `SUBMISSION.txt`.
