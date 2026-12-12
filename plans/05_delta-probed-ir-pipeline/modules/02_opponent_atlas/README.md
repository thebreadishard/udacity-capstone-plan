# Module 02 — the opponent atlas (Udacity AI Programming Foundations project)

## The capstone this module belongs to

This repository is one of seven modules (02–08) of my Udacity AI Mastery capstone. The capstone builds a system that
predicts a molecule's infrared spectrum — the colours of infrared light it absorbs and emits — for flat carbon-ring
molecules (polycyclic aromatic hydrocarbons, PAHs), the family whose infrared glow astronomers see throughout space:
a neural network corrects
a cheap quantum-chemical calculation, and the system states how well each number is known. Module 02, this repository,
maps the predictions that already exist and that the system's own are compared with: NASA's public library of computed
PAH spectra, which was built so that astronomers can fit observed infrared emission with mixtures of many computed spectra.
The later modules collect laboratory measurements to score against (03), build the strongest fair version of the
existing approach (04), train the correcting network (05), generate candidate molecules (06), add an agent that watches
the long calculations (07) and join everything into one pipeline (08). All seven are planned and developed in the
capstone's planning repository, [udacity-capstone-plan](https://github.com/thebreadishard/udacity-capstone-plan).

## Project description

A reproducible data workflow that reads NASA's public library of computed infrared spectra of PAHs into tidy tables,
cleans them, and explores what the library contains: how many molecules of which size and electric charge, which scale
factors were applied (the factors by which the library multiplies its computed numbers to bring them closer to
measurements), and which of the capstone's test molecules have an entry. Those test molecules are a short list that
runs from small to large — benzene, naphthalene, pyrene, coronene, then classes of 54 to several hundred carbon atoms —
and is called the *test ladder*, each step a *rung*. The result is the "opponent atlas": the reference predictions that
the capstone's pipeline ([module 08](https://github.com/thebreadishard/udacity-capstone-plan/tree/master/plans/05_delta-probed-ir-pipeline/modules/08_industry_synthesis), in the planning repository) will later be
compared against.

*For readers without chemistry:* molecules vibrate, and each vibration absorbs infrared light at one colour. One such
absorption is called a *band*: it has a position (the colour) and a strength. The list of a molecule's bands is its
infrared spectrum. A molecule can also be electrically neutral or carry a *charge* — one or more electrons taken away
(a cation) or one added (an anion) — and a charged molecule has a different spectrum, so the library stores every
charge state as an entry of its own. NASA keeps a library of *computed* spectra for thousands of PAHs; this module
reads that library into clean tables and asks what it holds, how the numbers were adjusted, and which of the
capstone's test molecules it covers. Terms such as basis set, scale factor and cation are explained in the notebook
where they first appear, and in the [glossary of the capstone's planning repository](https://github.com/thebreadishard/udacity-capstone-plan/blob/master/plans/05_delta-probed-ir-pipeline/modules/GLOSSARY.md).

**What I built:** a Jupyter notebook with two cleaning functions, one EDA function and five labelled
figures (`notebook/data_workflow.ipynb`), and a written summary (`module_summary.pdf`). The tables the
notebook reads were made by a streaming XML parser for NASA's library and by two smaller readers for two other
published sets of predictions that the capstone compares itself with (named under *Files* below); those scripts stay
in the planning repository (see *Where the data come from* below).

**Dataset:** NASA Ames PAH IR Spectroscopic Database, computed library version 4.00 —
[astrochemistry.org/pahdb/theoretical/4.00](https://www.astrochemistry.org/pahdb/theoretical/4.00) (the
derived tabular file used by the notebook is `notebook/species_pahdb_theoretical_4.00.csv`, 10,749 rows × 27 columns).
The data are computed science data, not AI-generated. The page behind the link describes the library; the file itself comes through the download form linked on that page ([download form](https://www.astrochemistry.org/pahdb/theoretical/4.00/download/view)), which asks for an e-mail address and sends the link by mail. Running the notebook does not need that download: the tables made from it are in this repository.

## How to run the project

```bash
pip install -r requirements.txt
jupyter nbconvert --to notebook --execute --inplace notebook/data_workflow.ipynb
```

The notebook was made and tested with Python 3.14.6 on Windows 11. It downloads nothing and runs in about 15 seconds on a laptop.

The command runs every cell top to bottom and stores the outputs in the notebook file. To step through the cells in a
browser instead, install the notebook interface as well (`pip install notebook`; it is not in `requirements.txt`) and open
the file with `jupyter notebook notebook/data_workflow.ipynb`.

Everything the notebook reads is in this repository: the species table
beside it, the three small comparison tables under `out/`, and `notebook/bands_derived/` — the aggregates and
samples of the computed library's band table (one row per band of every molecule: 2,517,399 rows, 51 MB, not included in this repository) that the band-level cells use.
Before submission the notebook was executed in a fresh clone of this repository, with nothing else present.

`requirements.txt` was created with `pip freeze > requirements.txt` in a new virtual environment that holds only what the notebook
needs: pandas, numpy and matplotlib for the analysis, nbconvert and ipykernel to execute it, and the packages those five install.
The stored outputs of the notebook come from a run in that environment. The pinned versions need Python 3.12 or newer; the notebook
itself uses only the three analysis packages.

### Where the data come from

The tables were made from the PAHdb XML download by scripts that stay in the planning repository, in the module's
folder [`modules/02_opponent_atlas`](https://github.com/thebreadishard/udacity-capstone-plan/tree/master/plans/05_delta-probed-ir-pipeline/modules/02_opponent_atlas): `build_opponent_atlas.py` (the
streaming parser), `build_line_c_table.py` and `build_cheap_line_table.py` (the readers for the Mai 2025 and Bos 2025 predictions),
`notebook/make_bands_derived.py` (the band aggregates) and `notebook/make_notebook.py` (writes and executes this
notebook). Sources, versions and checksums are in that folder's `PROVENANCE.md`, the long-form report in `REPORT.md`.

## Reflection questions

**Where could poor data cleaning introduce bias?** Three places.

1. *Charge hidden in the formula.* The library writes a molecule's charge at the end of its formula (`C54H18-` is
   `C54H18` with one extra electron). If that suffix were not split off, the neutral and the charged form of one
   molecule would count as two different compositions: the library would seem to hold more distinct molecules than it
   does, and the two forms could not be set side by side. The notebook splits the suffix off and checks it against the
   library's own charge field.
2. *An unknown level of calculation.* The *basis set* is the level of detail of a quantum-chemical calculation; the
   library uses two, and each has its own scale factors. For 32 entries the basis set cannot be read from the file.
   Silently giving them the most common one would put them in a group they may not belong to, and every comparison
   between the two basis sets would carry that error. The notebook flags these 32 instead of guessing.
3. *Look-alikes that are not duplicates.* Entries that share a formula and a charge are mostly isomers: different
   molecules built from the same atoms. Some are the same molecule in another electronic state. Dropping them as
   "duplicates" would remove thousands of entries and misstate how well the larger molecules are covered. The notebook
   keeps them.

**How would the workflow change for a machine-learning project?** The tables would need a
train/validation/test split by *molecule*, not by band, because the bands of one molecule are strongly
correlated; feature columns (size, charge, basis set) would be encoded — not the family label, which is derived from the band
position and would give the answer away; and the scale factor
would have to be divided out before any model sees the band positions, or the model
would learn the database's post-processing instead of the physics.

**How would you prepare it for a neural network?** Per-molecule inputs would become fixed-size
representations (a spectrum cut into bins, or a list of bands padded to one length), targets would be standardised, and
the same molecule-level split would be enforced; the molecules computed with the coarser 4-31G basis set would be held
out or flagged, since they are computed at a different level.

**Where could agentic automation help?** The download and version checks (fetching a new library
release, verifying its checksum, re-running the parser and diffing the species and scale-factor
tables against the previous version) are a repeatable pipeline an agent could run on a schedule, with
a human reviewing the diff. The scale-factor discrepancy this module found is exactly the kind of
change such a check would surface.

## Data source and citation

The tables in this repository are derived from the NASA Ames PAH IR Spectroscopic Database (PAHdb), computed library
version 4.00, and from its anharmonic library version 1.00. The library itself is not redistributed here: this repository
holds one row per species (formula, charge, method, scale factors), small summaries of the band table, and the bands of a
single species (`notebook/bands_derived/uid617_bands.csv`, for Figure 5). The full data are freely available from
[PAHdb's download form](https://www.astrochemistry.org/pahdb/theoretical/4.00/download/view). PAHdb asks its users to cite:

- Boersma, C., Bauschlicher, C. W., Jr., Ricca, A., Mattioda, A. L., Cami, J., Peeters, E., Sánchez de Armas, F., Puerta Saborido, G., Hudgins, D. M., & Allamandola, L. J. (2014). The NASA Ames PAH IR Spectroscopic Database version 2.00: Updated content, web site, and on(off)line tools. *The Astrophysical Journal Supplement Series, 211*(1), 8. https://doi.org/10.1088/0067-0049/211/1/8
- Bauschlicher, C. W., Jr., Ricca, A., Boersma, C., & Allamandola, L. J. (2018). The NASA Ames PAH IR Spectroscopic Database: Computational version 3.00 with updated content and the introduction of multiple scaling factors. *The Astrophysical Journal Supplement Series, 234*(2), 32. https://doi.org/10.3847/1538-4365/aaa019
- Mattioda, A. L., Hudgins, D. M., Boersma, C., Bauschlicher, C. W., Jr., Ricca, A., Cami, J., Peeters, E., Sánchez de Armas, F., Puerta Saborido, G., & Allamandola, L. J. (2020). The NASA Ames PAH IR Spectroscopic Database: The laboratory spectra. *The Astrophysical Journal Supplement Series, 251*(2), 22. https://doi.org/10.3847/1538-4365/abc2c8
- Ricca, A., Boersma, C., Maragkoudakis, A., Roser, J. E., Shannon, M. J., Allamandola, L. J., & Bauschlicher, C. W., Jr. (2026). The NASA Ames PAH IR Spectroscopic Database: Computational version 4.00, software tools, website, and documentation. *The Astrophysical Journal Supplement Series, 282*(1), 7. https://doi.org/10.3847/1538-4365/ae1c38

## Use of AI assistance

All code and text of this module — the notebook, the scripts that made its tables, this README and the written summary — were written with Claude (Anthropic), an AI assistant, under my direction. I typed none of the code by hand. What is mine: the question, the choice of the data, the decisions along the way, the downloads (the PAHdb form is filled in by a person), and the review of the code, the outputs and the text. Every number traces to a named script and commit, and the text was revised against the notebook's actual outputs. The data themselves are computed science data from NASA's library, not AI-generated.

## Files

- `notebook/data_workflow.ipynb` — Setup · Ingestion · Cleaning · EDA · Visualizations · Summary.
- `notebook/species_pahdb_theoretical_4.00.csv` — the tidy species table of the computed library (10,749 rows × 27 columns).
- `notebook/bands_derived/` — aggregates and samples of the band table that the band-level cells read.
- `notebook/figures/` — the five figures, as the notebook writes them.
- `out/anharmonic_1.00/species.csv`, `out/lineC_mai2025/species.csv`, `out/cheapline_bos2025/species.csv` — the species
  tables of three other published sets of predictions (PAHdb's anharmonic library, the Mai 2025 peak lists, the Bos 2025 table).
  The capstone calls each such set a *comparison line*. Mai et al. (2025): <https://doi.org/10.1093/mnras/staf1156>; Bos et al. (2025):
  <https://doi.org/10.1021/acsomega.5c10225>.
- `module_summary.pdf` — the written summary in the Udacity APA 7 template.
- `SUBMISSION.txt` — the list of files this repository holds.

## Repository

Submitted as the repository `ai-programming-foundations-project` (the name Task 2 of the rubric gives), with two branches: `main` and the development branch `module-02-opponent-atlas`. Its commit history is this module's own, carried over from the planning repository [udacity-capstone-plan](https://github.com/thebreadishard/udacity-capstone-plan), where the module lives as `plans/05_delta-probed-ir-pipeline/modules/02_opponent_atlas/`. The last commit on `main` keeps only the files listed in `SUBMISSION.txt`: the notebook, the data it reads, the figures and the summary.
