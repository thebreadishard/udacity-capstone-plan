#!/usr/bin/env python
"""Writes and executes the Module 02 notebook `data_workflow.ipynb` from source cells kept here, so the
notebook is reproducible without hand edits. Run:  python make_notebook.py
Structure follows the Udacity AI Programming Foundations rubric (Rubrics/02): Setup, Ingestion,
Cleaning (two documented functions), EDA (one documented function), Visualizations (five, titled and
labelled), Summary. Nothing is trained (EDA without machine learning)."""
from pathlib import Path

import nbformat as nbf
from nbclient import NotebookClient

HERE = Path(__file__).resolve().parent
nb = nbf.v4.new_notebook(); cells = []
def md(s):
    return cells.append(nbf.v4.new_markdown_cell(s))
def code(s):
    return cells.append(nbf.v4.new_code_cell(s))

md("""# Module 02 — the opponent atlas: a data workflow on NASA's PAHdb computed library

**Author:** Frederic Petrignani

*Code and text in this notebook were written with Claude (Anthropic), an AI assistant, under the author's direction: the author set the question,
chose the data, made the decisions and reviewed the result. See "Use of AI assistance" in the README.*

**The table read here is parsed from the public NASA Ames PAHdb v4.00 computed library (DOI 10.3847/1538-4365/ae1c38). It is computed science data,
not AI-generated. In the capstone it is the reference: the existing predictions that the capstone's own predictions will be compared with (hence the
module's name, the opponent atlas). It is not training data.**

PAHdb was built so that astronomers can fit observed infrared emission with mixtures of many computed spectra. It makes no claim of accuracy per
molecule, and this notebook only describes what the library holds.

This is Module 02 of my Udacity AI Mastery capstone; the README says in one paragraph what the capstone is and where this module fits. The dataset is
the species table `species_pahdb_theoretical_4.00.csv` in this folder (10,749 rows × 27 columns). It was made from the library's XML download by a
parser, `build_opponent_atlas.py`, which is kept in [the module's
folder](https://github.com/thebreadishard/udacity-capstone-plan/tree/master/plans/05_delta-probed-ir-pipeline/modules/02_opponent_atlas) of the
capstone's planning repository, beside `PROVENANCE.md` with the sources, versions and checksums. The library's table of single bands (2.5 million
rows, 51 MB) is left out of this repository to keep it small; the plots that need it read small summaries of it from `bands_derived/`. The written
summary with citations is `module_summary.pdf` at the top of this repository.

Sections: **Setup · Ingestion · Cleaning · EDA · Visualizations · Summary**. The sections that need it open with a few lines for readers without
chemistry, and every figure is followed by what it shows in plain words.""")

md("""*Reading this without chemistry.* A molecule vibrates in many ways, and each vibration absorbs infrared light at one colour. One such absorption
is a *band*: it has a position (the colour, in the unit cm⁻¹) and a strength (the intensity). The list of a molecule's bands is its infrared spectrum.
Space glows in the infrared bands of one family of molecules, the flat carbon-ring molecules called polycyclic aromatic hydrocarbons (PAHs), and
astronomers compare that glow with mixtures of computed spectra to learn which sizes and charges are present. NASA's library holds such spectra,
*computed* rather than measured, for 10,749 species: PAHs and close relatives of them (with a nitrogen, oxygen, silicon or metal atom, or with
hydrogen added or with some or all of it removed). A molecule can be electrically neutral or carry a charge — electrons taken away (a *cation*, +1; a
*dication*, +2; nine species carry +3) or one added (an *anion*, −1) — and each charge state has its own spectrum and its own entry.

Two technical words recur. The *basis set* (named 6-31G* or 4-31G) is the level of detail of the calculation: a larger one is more accurate and more
expensive. A *scale factor* is a number close to one (in this library mostly between 0.95 and 0.98) by which the computed positions are multiplied to
bring them closer to measurements. One-line definitions of every such term are in the [glossary of the capstone's planning
repository](https://github.com/thebreadishard/udacity-capstone-plan/blob/master/plans/05_delta-probed-ir-pipeline/modules/GLOSSARY.md).""")
md("## Setup")
code("""import json
from pathlib import Path
import numpy as np, pandas as pd
%matplotlib inline
import matplotlib.pyplot as plt
pd.set_option("display.width", 160); pd.set_option("display.max_columns", 30)
DATA = Path("species_pahdb_theoretical_4.00.csv")      # the tabular dataset, beside this notebook
OUT = Path("..") / "out"; FIG = Path("figures"); FIG.mkdir(exist_ok=True)
print("pandas", pd.__version__, "| numpy", np.__version__, "| dataset:", DATA, DATA.exists())""")

md("""## Ingestion

*Without chemistry.* The table has one row per *species*: one entry of the library, with its own identifier (`uid`). A species is one molecule in one
charge state. Two rows can show the same formula and still be different species: the first two rows below are both C6H6O, the same atoms arranged in
two different ways (such molecules are called *isomers*).

The columns: identifier (`uid`), formula, charge, counts of each element, symmetry, the method and basis set of the calculation, the scale factors
found on its bands, the number of vibrations (`n_modes`), and the DOIs of the papers it comes from. The basis set is read from the *route line*
(`route`): the line of settings that the quantum-chemistry program Gaussian was given for that calculation. The method is a field of its own in the
library.""")
code("""sp = pd.read_csv(DATA, dtype={"uid": str, "charge": str})
print(sp.shape)
sp.head()""")
md("""*Harmonic and anharmonic, without chemistry.* The cheap way to compute a vibration treats every chemical bond as an ideal spring. That is the
*harmonic* calculation: it is fast enough for thousands of large molecules, but it puts the bands a few per cent too high. The scale factor is the
after-the-fact repair: one number that corrects for the spring assumption and for the limits of the method and the basis set, which is why each basis
set has its own factors. An *anharmonic* calculation drops the ideal-spring assumption: a bond gets softer as it stretches, and the vibrations
influence each other, which also gives the weaker extra bands that a harmonic calculation cannot give. It is used without a scale factor, but it costs
far more, so it exists for few molecules. The main library read above is harmonic and scaled (10,749 species). The next cell reads three smaller
tables for the comparison of coverage further down: the anharmonic library that PAHdb hosts (45 species) and two published sets of predictions made
with machine learning, Mai et al. (2025, [doi:10.1093/mnras/staf1156](https://doi.org/10.1093/mnras/staf1156)) and Bos et al. (2025,
[doi:10.1021/acsomega.5c10225](https://doi.org/10.1021/acsomega.5c10225)). Each such set of existing predictions is called a *comparison line* in the
capstone: line A is the main library, line B the anharmonic one, line C the set of Mai et al., and the fourth the set of Bos et al. The four do not
predict the same thing in the same way (line C, for one, gives spectra at a temperature, not a list of bands of a molecule at rest), so the comparison
below is of coverage only: which molecules each holds. Of these three only the list of species is used here.""")
code("""# the species tables of the three other comparison lines: PAHdb anharmonic, Mai 2025, Bos 2025
# The full band table of the computed library (2,517,399 rows, 51 MB, out/theoretical_4.00/bands.csv.gz) is not in the repository;
# notebook/bands_derived/ holds exactly the aggregates and samples the cells below need, written by notebook/make_bands_derived.py.
DER = Path("bands_derived")
bands_summary = json.load(open(DER / "summary.json"))
scale_summary = pd.read_csv(DER / "scale_summary.csv", index_col="scale")
fig2_samples = pd.read_csv(DER / "fig2_samples.csv")
neutral_hist = pd.read_csv(DER / "neutral_intensity_hist.csv")
neutral_family = pd.read_csv(DER / "neutral_family_intensity.csv", index_col="family")["summed_intensity_km_mol"]
b617 = pd.read_csv(DER / "uid617_bands.csv", dtype={"uid": str, "charge": str})
an_sp = pd.read_csv(OUT / "anharmonic_1.00/species.csv", dtype={"uid": str, "charge": str})
lc_sp = pd.read_csv(OUT / "lineC_mai2025/species.csv", dtype={"uid": str})
cheap_sp = pd.read_csv(OUT / "cheapline_bos2025/species.csv", dtype={"uid": str, "charge": str})
print(f"bands: {bands_summary['n_rows']:,} rows; anharmonic: {len(an_sp)} species; line C: {len(lc_sp):,}; Bos 2025: {len(cheap_sp)}")
print("missing values per column (species):"); print(sp.isna().sum()[sp.isna().sum() > 0])""")

md("""## Cleaning

*Without chemistry.* Two things in the raw table would mislead a count, and one thing looks like a problem but is not.

1. **The charge is hidden in the formula.** The `formula` field writes the charge at its end (`C54H18-` is C54H18 with one extra electron; `C384H48+2`
   lacks two), so one composition appears under several formula strings. The first function adds a clean `formula_core` column without that suffix and
   checks the suffix against the library's separate `charge` field.
2. **The level of the calculation is not always stated.** The basis set appears only in the free-text route line (for example `#b3lyp/6-31G* freq`:
   method B3LYP, basis set 6-31G*, task "compute the vibrations"). For 31 species the line says `chkbas`, "take the basis set from an earlier file",
   so the name is not there, and one species names a basis set the parser does not know. The second function flags these 32 as unresolved; they are
   not guessed.
3. **Entries with the same formula and charge are kept.** Most are different molecules built from the same atoms (*isomers*), not
   duplicates. In 71 of the 638 such groups the entries differ in spin multiplicity (how the electrons are paired); some of those are
   the same molecule in another electronic state. The cell's output gives the count.""")
code("""def split_charge_suffix(df: pd.DataFrame) -> pd.DataFrame:
    \"\"\"Add `formula_core` (formula without its charge suffix) and `charge_from_formula` (the integer charge
    read from that suffix), and assert that the suffix agrees with the `charge` column for every row.

    The PAHdb formula string encodes charge as a trailing '+', '-', '+2', ...; leaving it in place would
    make one composition look like several. Returns a new DataFrame; the input is not modified.
    \"\"\"
    out = df.copy()
    out["formula_core"] = out["formula"].str.replace(r"[+-]\\d*$", "", regex=True)
    sign = out["formula"].str.extract(r"([+-])(\\d*)$")
    q = sign[0].map({"+": 1, "-": -1}).fillna(0) * sign[1].replace("", "1").fillna("0").astype(int)
    out["charge_from_formula"] = q.astype(int)
    mismatch = (out["charge_from_formula"] != out["charge"].astype(int)).sum()
    assert mismatch == 0, f"{mismatch} rows where the formula suffix disagrees with the charge column"
    return out

def flag_unresolved_basis(df: pd.DataFrame) -> pd.DataFrame:
    \"\"\"Add a boolean `basis_resolved` column and normalise the `basis` label.

    The basis set is parsed from the Gaussian route comment ('#becke3lyp/6-31G* freq ...'); species whose
    route reads the basis from a checkpoint ('chkbas') or names none get basis_resolved = False and the
    label '?', so that later groupings never silently assign them to a basis. Returns a new DataFrame.
    \"\"\"
    out = df.copy()
    out["basis"] = out["basis"].fillna("?").str.lower()
    out["basis_resolved"] = ~out["basis"].isin(["?", ""])
    return out

sp = flag_unresolved_basis(split_charge_suffix(sp))
print("formula strings with a charge suffix:", (sp["formula"] != sp["formula_core"]).sum(), "of", len(sp))
print("basis resolved:", sp["basis_resolved"].sum(), "| unresolved:", (~sp["basis_resolved"]).sum())
print("uid unique:", sp["uid"].is_unique, "| bands with non-positive frequency:", bands_summary["n_nonpositive_frequency"], "| negative intensities:", bands_summary["n_negative_intensity"])
keys = ["formula_core", "charge"]
iso = sp.groupby(keys).uid.nunique()
print("(formula, charge) groups:", len(iso), "| groups with > 1 uid (kept):", int((iso > 1).sum()), "| largest:", iso.idxmax(), int(iso.max()),
      "| species that would be lost if such entries were dropped:", int(len(sp) - len(iso)))
# the state label opens with the spin multiplicity ("2-A'"); 12 species are labelled "???" and are left out of this count
spin = sp["symmetry"].str.extract(r"^(\\d+)-")[0]
print("groups whose entries differ in spin multiplicity:", int((spin.groupby([sp[k] for k in keys]).nunique() > 1).sum()))
sp[~sp["basis_resolved"]][["uid", "formula", "charge", "n_c", "route"]].head(8)""")

md("""## EDA

*Without chemistry.* The capstone checks itself on a fixed list of test molecules that runs from small to large, called its *ladder*; each step is a
*rung*: benzene (R0, 6 carbon atoms), naphthalene (R1, 10), pyrene and the molecules of formula C18H12 (R2), coronene (R3, 24), then two classes of
large molecules (R4–R5: 54 to 216 carbon atoms; R6: 300 and more). The question of this section is how much of that ladder the library covers, and
what the library looks like by size, charge and basis set.

One function, `coverage_summary`, counts the species per rung. It is used again below for each comparison line. The tables of size by charge and of
basis sets come from pandas directly.

The section also counts what the species are made of. Of the 10,749, 7,845 hold only carbon and hydrogen: the PAHs proper. Among the others, 812 have
no hydrogen, 1,977 hold nitrogen, 84 oxygen and 31 another element. All are computed with the method B3LYP, except seven (BP86).""")
code("""LADDER = [("R0 benzene", ["C6H6"]), ("R1 naphthalene", ["C10H8"]), ("R2 pyrene", ["C16H10"]), ("R2 C18H12 isomers", ["C18H12"]),
          ("R3 coronene", ["C24H12"]), ("R4–R5 class (54–216 C)", (54, 216)), ("R6 class (≥ 300 C)", (300, 10_000))]

def coverage_summary(df: pd.DataFrame, n_c_col: str = "n_c", formula_col: str = "formula") -> pd.Series:
    \"\"\"Count species per ladder rung for one comparison line.

    A rung is either a list of molecular formulas (matched on the formula without charge suffix, all charges
    counted) or an (n_min, n_max) carbon-count range. Returns a Series indexed by rung label.
    \"\"\"
    core = df[formula_col].astype(str).str.replace(r"[+-]\\d*$", "", regex=True)
    n_c = df[n_c_col].astype(int)
    out = {}
    for label, rule in LADDER:
        out[label] = int(core.isin(rule).sum()) if isinstance(rule, list) else int(((n_c >= rule[0]) & (n_c <= rule[1])).sum())
    return pd.Series(out, name="species")

bins = [0, 10, 20, 30, 40, 50, 75, 100, 150, 200, 300, 400]
# n_c is a whole number, so the class (10, 20] is written 11–20: no two labels share a number
sp["n_c_bin"] = pd.cut(sp["n_c"], bins, labels=[f"{lo + 1}–{hi}" for lo, hi in zip(bins[:-1], bins[1:])])
print(pd.crosstab(sp["n_c_bin"], sp["charge"]).reindex(columns=["-1", "0", "1", "2", "3"], fill_value=0))
n_small, n_gap = int((sp["n_c"] <= 20).sum()), int(sp["n_c"].between(25, 53).sum())  # 25–53: between coronene and the first large class
print(f"20 or fewer carbon atoms: {n_small} species ({n_small / len(sp):.1%}) | 25–53: {n_gap} ({n_gap / len(sp):.1%})")
print(); print(sp["basis"].value_counts())
print("smallest 4-31G species n_c =", sp.loc[sp.basis == "4-31g", "n_c"].min(), "| largest 6-31G* species n_c =", sp.loc[sp.basis == "6-31g*", "n_c"].max())
print("smallest species in the library:", sp.sort_values("n_c").formula.head(6).tolist())
n_other_atoms = sp.n_atoms - sp.n_c - sp.n_h - sp.n_n - sp.n_o
print("only C and H:", int(((sp.n_n == 0) & (sp.n_o == 0) & (n_other_atoms == 0) & (sp.n_h > 0)).sum()), "| no hydrogen:", int((sp.n_h == 0).sum()),
      "| with N:", int((sp.n_n > 0).sum()), "| with O:", int((sp.n_o > 0).sum()), "| with another element:", int((n_other_atoms > 0).sum()))
print("methods:", sp["method"].value_counts().to_dict())
coverage_summary(sp)""")

md("""## Visualizations

Five figures, each with a title and labelled axes, and each followed by what it shows in plain words. Figure 1: the library by size and charge. Figure
2: the scale factors as the file stores them. Figure 3: where in the spectrum the bands lie, by kind of vibration. Figure 4: how much of the ladder
each comparison line covers. Figure 5: the spectrum of the largest molecule.""")
code("""ct = pd.crosstab(sp["n_c_bin"], sp["charge"]).reindex(columns=["-1", "0", "1", "2", "3"], fill_value=0)
fig, ax = plt.subplots(figsize=(9, 4.2))
ct.plot(kind="bar", stacked=True, ax=ax, width=0.85, colormap="viridis")
ax.set_xlabel("carbon atoms per species"); ax.set_ylabel("number of species")
ax.set_title("Figure 1. PAHdb theoretical v4.00: 10,749 species by size and charge")
ax.set_ylim(0, ct.sum(axis=1).max() * 1.08); ax.axvline(8.5, color="crimson", ls="--", lw=1)  # left edge of the 201–300 bar
ax.text(8.4, ct.sum(axis=1).max() * 1.02, "4-31G is named only right of this line (n_C from 212)", color="crimson", fontsize=9, ha="right")
ax.legend(title="charge", fontsize=8); plt.xticks(rotation=45, ha="right"); plt.tight_layout(); fig.savefig(FIG / "fig1_species_by_size_charge.png", dpi=140); plt.show()""")
md("""*Figure 1 interpretation.* Each bar is a size class (number of carbon atoms), split by charge. Most of the library sits between 21 and 100
carbon atoms. Between 21 and 40 carbon atoms neutrals are the largest group and dications the second (798 and 495 at 21–30, 1,660 and 1,130 at
31–40), while singly charged cations are few there (41 and 119); above 40 the charge states are far more
even. That says which calculations were contributed to the library, not
how common these molecules are. The smaller basis set 4-31G is named by 14 species, all with 212 or more carbon atoms, the largest molecule (384)
among them; other species of up to 294 carbon atoms use 6-31G*.""")
code("""sc = scale_summary  # per stored scale factor: min, max, count of the scaled frequency (from the full band table)
print(sc.head(8))
fig, ax = plt.subplots(figsize=(9, 4.2))
for s_, g in fig2_samples.groupby("scale"):  # 4,000-band samples (random_state 0) of the six most frequent factors
    ax.scatter(g.frequency_unscaled_cm, [s_] * len(g), s=2, label=f"{s_} (n={int(g.n_bands.iloc[0]):,})")
for v in (0.964, 0.979, 0.975): ax.axhline(v, color="grey", ls=":", lw=0.8)
ax.text(3900, 0.9805, "v4.00 paper refit: 0.975 (>9 um) / 0.979 (4-9 um) / 0.964 (3 um) - not in the file", fontsize=8, color="grey", ha="right")
ax.set_xlabel("unscaled harmonic frequency (cm$^{-1}$)"); ax.set_ylabel("scale factor stored with the band"); ax.set_title("Figure 2. Scale factors as stored in v4.00 (six most frequent; 4,000-band samples)")
ax.legend(fontsize=7, markerscale=4, loc="lower left"); plt.tight_layout(); fig.savefig(FIG / "fig2_scale_factors_as_stored.png", dpi=140); plt.show()""")
md("""*Figure 2 interpretation.* Every dot is a band (a sample of 4,000 per factor): across, the position as first computed; up, the scale factor the
file stores with it. Almost all bands (99.8 %) carry one of three factors per basis set, one for each region of the spectrum, here from low to high
position: 0.9794 / 0.9691 / 0.9597 for the 6-31G* species and 0.9563 / 0.9523 / 0.9595 for the 4-31G species. Small groups of bands carry other
factors, such as the row at 0.9097 in the figure; the table above lists the eight most frequent of fifteen. The three per basis set are the values
given for the library's version 3.00 (Bauschlicher et al., 2018). They differ from the three values we read in the paper on version 4.00 (Ricca et
al., 2026): 0.975 / 0.979 / 0.964 in the same order, the grey dotted lines, which no band in the file carries. Which of the two sets is intended we do
not know; both are reported.""")
code("""fig, axes = plt.subplots(1, 2, figsize=(11, 3.8))
axes[0].bar(neutral_hist.bin_left_cm, neutral_hist.summed_intensity_km_mol, width=10, align="edge", color="steelblue")  # neutral species, 10 cm-1 bins
axes[0].set_xlabel("scaled position (cm$^{-1}$)"); axes[0].set_ylabel("summed intensity (km/mol per 10 cm$^{-1}$)"); axes[0].set_title("Figure 3a. Neutral species: intensity-weighted band positions")
# names for display; the data files keep the parser's labels, which other tables use as keys
DISPLAY = {"overtone / combination region": "1650-2950 cm-1 (other stretches)",
           "CH-oop (10.5-15 um; benzene nu11 at 673 included)": "CH-oop (10.5-15 um)"}
fam = neutral_family.sort_values().rename(index=DISPLAY)
axes[1].barh(fam.index, fam.values, color="darkorange"); axes[1].set_xlabel("summed intensity (km/mol)"); axes[1].set_ylabel("family label"); axes[1].set_title("Figure 3b. Summed intensity by family label")
plt.tight_layout(); fig.savefig(FIG / "fig3_positions_by_family.png", dpi=140); plt.show()
print(fam.round(0))""")
md("""*Figure 3 interpretation.* Left: where the neutral molecules absorb, all added up. Right: the same total per *family*, a group of vibrations of
one kind, such as a carbon–hydrogen bond stretching or bending out of the molecule's plane. Astronomers name these features by wavelength in
micrometres (µm = 10,000 divided by the position in cm⁻¹). Summed over all neutral species, the intensity is spread over the regions known for PAHs:
3.3 µm (C–H stretch), 6.2 and 7.7 µm (C–C stretch and in-plane C–H motion), 8.6 µm (in-plane C–H bend) and 11–14 µm (out-of-plane C–H bend). The sums
depend on how wide each window is and on which species the library holds, so they are not a ranking of the bands of a single molecule. The window
from 1650 to 2950 cm⁻¹ holds stretches of other bonds: C=O, triple bonds, and C–H on carbon atoms that carry extra hydrogen. The family label used
here is a rule on the band's position, not an analysis of how the atoms move.""")
code("""lines = {"A: PAHdb theoretical 4.00": sp, "B: PAHdb anharmonic 1.00": an_sp, "C: Mai 2025 MLMD": lc_sp, "Bos 2025 (ML-scaled)": cheap_sp}
cov = pd.DataFrame({name: coverage_summary(df) for name, df in lines.items()}).T
print(cov)
fig, ax = plt.subplots(figsize=(10, 3.6))
ax.imshow(np.where(cov.values > 0, np.log10(cov.values + 1), np.nan), cmap="YlGn", aspect="auto")
for i in range(cov.shape[0]):
    for j in range(cov.shape[1]):
        v = cov.values[i, j]; ax.text(j, i, f"{v:,}" if v else "—", ha="center", va="center", fontsize=9, color="black" if v else "crimson")
ax.set_xticks(range(cov.shape[1])); ax.set_xticklabels(cov.columns, rotation=30, ha="right", fontsize=8); ax.set_yticks(range(cov.shape[0])); ax.set_yticklabels(cov.index, fontsize=8)
ax.set_xlabel("ladder rung"); ax.set_ylabel("comparison line"); ax.set_title("Figure 4. Entries per ladder rung and comparison line (species counts, all charges)")
plt.tight_layout(); fig.savefig(FIG / "fig4_ladder_coverage.png", dpi=140); plt.show()""")
md("""*Figure 4 interpretation.* Rows are the comparison lines, columns the rungs of the ladder; a number is how many species that line holds for that
rung, a dash means none. Benzene (R0) is a single ring, so strictly not a PAH, and only the anharmonic line holds it. From naphthalene to the C18H12
molecules all four lines have entries; the anharmonic line stops before coronene; on the rungs above coronene only lines A and C have entries, and
above 300 carbon atoms only line A, with two species. The existing predictions thin out at the top of the ladder.""")
code("""c384 = sp[(sp.n_c >= 300) & (sp.n_c <= 400)][["uid", "formula", "charge", "symmetry", "basis", "n_modes", "scales_seen"]]; print(c384.to_string(index=False))
fig, ax = plt.subplots(figsize=(9, 3.6))  # b617: every band of uid 617, from bands_derived
ax.vlines(b617.frequency_cm, 0, b617.intensity_km_mol, color="black", lw=0.8)
ax.set_xlabel("scaled position (cm$^{-1}$)"); ax.set_ylabel("intensity (km/mol)"); ax.set_title("Figure 5. C$_{384}$H$_{48}$ (uid 617): B3LYP/4-31G scaled harmonic sticks — the only prediction at this size")
plt.tight_layout(); fig.savefig(FIG / "fig5_c384h48_sticks.png", dpi=140); plt.show()
print(f"{len(b617)} modes; {int((b617.intensity_km_mol > 1).sum())} with I > 1 km/mol; strongest:")
strongest = b617.sort_values("intensity_km_mol", ascending=False).head(6).replace({"family": DISPLAY})
print(strongest[["frequency_cm", "intensity_km_mol", "symmetry", "family"]].to_string(index=False))""")
md("""*Figure 5 interpretation.* Each vertical line (a "stick") is one band of the largest molecule in the library, C₃₈₄H₄₈: its position across, its
strength up. The molecule is present twice (uid 617 neutral, uid 4447 as a dication) and has 1,290 vibrations. The strongest sticks are the C–H
out-of-plane band near 913 cm⁻¹ and the pair of C–H stretches near 3060–3070 cm⁻¹. This answers a question the capstone's plan had left open:
molecules of this size do exist in the library, and of the four sets catalogued here only line A holds them.""")

md("""## Summary

**What the dataset taught us.** The PAHdb computed library holds 10,749 species and 2,517,399 bands, most between 21 and 100 carbon atoms, with
neutrals the largest group and dications the second. Fourteen species, all with 212 or more carbon atoms, name the smaller basis set 4-31G, while
species of up to 294 carbon atoms use 6-31G*: there is no single size at which the basis set changes. Benzene, the capstone's first test molecule, is
a single ring and so not a PAH; the library does not hold it (the smallest entries are phenol- and indene-like species; the smallest plain PAH is
naphthalene). That fits the capstone's choice to use benzene as a small test of its methods and not as a target.

**Patterns and insights.** The scale factors stored with the bands are the values given for version 3.00 (Bauschlicher et al., 2018); they differ from
the three values we read in the paper on version 4.00 (Ricca et al., 2026). The difference moves the band positions by 4–15 cm⁻¹, which is the size of
the improvement the capstone hopes to demonstrate, so it matters which set a comparison uses. The capstone's decision, recorded before any result
existed, is to compare with the library as it is served and to print a column at the paper's values beside it.

**What the exploration may change.** Three of the ladder's four small rungs (benzene, naphthalene and pyrene) have 20 or fewer carbon atoms, a
range that holds 3.3 % of the library's species, and the fourth, coronene, has 24. The next rung starts at 54. Between the two, at 25 to 53 carbon
atoms, the ladder has no rung, and that stretch holds 47.5 % of the library. The capstone chose its small rungs where an accurate measurement or a
far more accurate, far more expensive calculation exists to check a prediction against, so they show whether a prediction is right for small
molecules, but not for the sizes in that gap. Two actions follow as candidates, neither decided yet: adding test molecules between coronene and
the first large class, where such a measurement or an affordable calculation exists, and reporting, beside the error per rung, an error weighted
by the library's size distribution.

**Assumptions and limitations.** The family label is a rule on the band's position; a proper assignment would need the motion of the atoms in each
vibration, which the XML does not carry. The basis set is inferred from a free-text route line, and 32 species stay unresolved. We read the stored
positions as already scaled, because dividing by the stored factor returns numbers in the range of unscaled calculations; this was checked on
naphthalene's C–H stretch, not on every species.

**Surprising or unclear.** That the factors in the file and the values we read in the paper differ was unexpected. We do not know which is intended,
and the report treats it as a difference between versions, not as a fault. Nothing in this notebook is trained: it is exploration only, and its tables
are the reference that the capstone's own predictions are later compared with.""")

nb["cells"] = cells
nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
path = HERE / "data_workflow.ipynb"
nbf.write(nb, path)
NotebookClient(nb, timeout=900, kernel_name="python3", resources={"metadata": {"path": str(HERE)}}).execute()
nbf.write(nb, path)
print("executed and written:", path)
