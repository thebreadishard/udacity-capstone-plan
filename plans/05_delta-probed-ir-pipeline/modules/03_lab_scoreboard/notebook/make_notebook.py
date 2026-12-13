#!/usr/bin/env python
"""Writes and executes the Module 03 notebook `analysis.ipynb` from source cells kept here, so the notebook is
reproducible without hand edits. Run:  python make_notebook.py
Structure follows the Udacity "Conduct a Statistical Analysis Using Python" rubric (Rubrics/03): Load, Descriptive
statistics, three visual models with a comparison, one pre-registered hypothesis test (PRE_REGISTRATION.md,
2026-09-11), short Summary. The dataset `bands_lab.csv` and the pairs file are built by ../build_lab_tables.py."""
from pathlib import Path

import nbformat as nbf
from nbclient import NotebookClient

HERE = Path(__file__).resolve().parent
nb = nbf.v4.new_notebook()
cells = []
def md(s):
    return cells.append(nbf.v4.new_markdown_cell(s))
def code(s):
    return cells.append(nbf.v4.new_code_cell(s))

md("""# Module 03 — the laboratory scoreboard: matrix and gas-phase infrared bands of PAHs

**Author:** Frederic Petrignani

**Sources:** NASA Ames PAH IR Spectroscopic Database, experimental library v3.10 (https://www.astrochemistry.org/pahdb/experimental/3.10); NIST Chemistry WebBook (https://webbook.nist.gov/chemistry/).

**These are laboratory measurements from the public PAHdb experimental library and the NIST Chemistry WebBook. Not synthetic, not AI-generated, not the Module 02 dataset.**

Module 03 of my Udacity AI Mastery capstone. The dataset is `bands_lab.csv` in this folder: one row per laboratory band — every band of the 84 species
of NASA's PAHdb *experimental* library v3.10 (argon-matrix spectra),
the peaks of eight gas-phase NIST WebBook records for six molecules (five PAHs and benzene), and four more
benzene bands of NIST's quantitative infrared record of benzene (0.125 cm⁻¹ resolution; the rows with role `R0 scoreboard`).
The second file, `pairs_matrix_gas.csv`, holds the matrix–gas
pairs formed under the rule frozen in `../PRE_REGISTRATION.md` **before** any pair was computed. The analytical question is that note's question: **is
the offset between a band's matrix position and its gas-phase position zero, per band family?**

Sections: **Load · Descriptive statistics · Visual models · Hypothesis test · Checks added after the result · Summary**.""")

md("""*Reading this without chemistry.* A molecule's infrared spectrum is the list of frequencies (positions, in cm⁻¹) at which it absorbs infrared
light, and how strongly. Laboratories measure it either with the molecules frozen into solid argon near 10 K, about −263 °C
(a *matrix*: precise, but the solid can
shift the positions slightly) or as a hot vapour (*gas phase*: free of a surrounding solid, but blurrier — the primary records resolve 8 cm⁻¹). The question is
whether the two agree, per kind of vibration (*family*). The test below is a rank test (Wilcoxon) that asks whether the offsets are centred on zero
without assuming a bell curve; the Holm correction accounts for asking it once for each of the six families that have enough pairs. Terms: [glossary](https://github.com/thebreadishard/udacity-capstone-plan/blob/master/plans/05_delta-probed-ir-pipeline/modules/GLOSSARY.md).""")
md("## Load the dataset")
code("""# Imports, display options and the two tables this notebook reads.
from pathlib import Path
import json
import numpy as np, pandas as pd
import scipy, scipy.stats as st
%matplotlib inline
import matplotlib.pyplot as plt
pd.set_option("display.width", 170); pd.set_option("display.max_columns", 30)
DATA = Path("bands_lab.csv"); PAIRS = Path("pairs_matrix_gas.csv"); FIG = Path("figures"); FIG.mkdir(exist_ok=True)
df = pd.read_csv(DATA); pairs = pd.read_csv(PAIRS)
print("pandas", pd.__version__, "| numpy", np.__version__, "| scipy", scipy.__version__)
print("dataset:", df.shape, "| pairs:", pairs.shape)
df.head()""")
code("""# Column types and the columns with missing values.
print(df.dtypes.to_string())
print()
print("missing values per column:"); print(df.isna().sum()[df.isna().sum() > 0].to_string())""")
md("""*Reading the load.* Numeric columns (positions, intensities, S/N, widths, uncertainties) loaded as floats, identifiers and labels as strings.
The missing values are structural, not errors: the matrix rows have no S/N, width or centroid precision because the library stores band lists, not
spectra; the temperature and resolution of a matrix band are filled only for the six entries whose original paper has been read (Hudgins & Sandford,
1998: argon, 10 K, 0.9 cm⁻¹), and left empty — not guessed — for the rest, anthracene among them (the library takes its bands from Hudgins &
Allamandola, 1995). `uid` is empty for gas records of species that have no matrix entry.""")

md("""*A key to the table.* One row is one *band*: one absorption line of one molecule in one spectrum (the text also says *peak* for a
band found in a gas spectrum). `frequency_cm` is its position in cm⁻¹ (*wavenumber*): the number of light waves per centimetre, so a
larger number is a higher frequency; the wavelength in µm is 10,000 divided by it. `species` is the molecule, `record` the spectrum
file a gas peak comes from, `uid` the library's number for a matrix spectrum, `n_c` the number of carbon atoms.

`family` sorts the bands by the kind of motion that dominates in their part of the scale: C–H stretch (hydrogen atoms moving along their
bond, near 3,000 cm⁻¹), CC-stretch (the ring carbons, 6.2 µm), CC-stretch/CH-ip, CH-ip-bend and ring / CH-ip (ring stretching mixed
with hydrogens bending *in the plane* of the molecule, about 6.7 to 10.5 µm), CH-oop (hydrogens bending *out of the plane*, 10.5 to
15 µm), low / skeletal (the whole frame bending, beyond 15 µm), overtone / combination (1,650 to 2,950 cm⁻¹, where weak bands at sums
of the others lie) and above 3200 (beyond the C–H stretch). Each family is a range of the scale, not an assignment band by band.

`role` says how a row is used. `matrix`: a band of the argon-matrix library. `primary`: a peak of the gas record used for the test, one
record each for naphthalene, anthracene, pyrene and chrysene. `secondary`: naphthalene's second gas record (245 °C), shown beside the
test but not pooled into it. `gas only`: benzene and triphenylene, which have a gas record but no matrix spectrum in this library, which
is why four molecules are paired and not six. `R0 scoreboard`: four benzene bands from a high-resolution record, used here only in the checks at the
end, as a wavenumber reference.

`u_res_cm` is a record's *resolution*: the width below which two neighbouring peaks blur into one. `u_c_cm` is the *centroid precision*:
how precisely the centre
of a single peak is located, estimated from its width and its signal-to-noise ratio; it is usually far finer than the resolution. The
columns from `temperature_source` to `nu_m_source` estimate how far heat may have moved a gas peak and the total uncertainty of its
position; they belong to a later module and are not used here.""")

md("""## Descriptive statistics

Summary statistics of the numeric columns, counts of the categorical columns (phase, role, family, species), and the distribution of the key numeric variable, the band position, by phase.""")
code("""# Summary statistics of the numeric columns.
df[["frequency_cm", "intensity", "snr", "fwhm_cm", "u_c_cm", "u_res_cm", "n_c"]].describe().round(2)""")
code("""# Counts of the categorical columns, the band position by phase, and the gas records one by one.
print(df["phase"].value_counts().to_string()); print()
print(df["role"].value_counts().to_string()); print()
print(df["family"].value_counts().to_string()); print()
print("species with matrix bands:", df.loc[df.phase == "matrix", "uid"].nunique(), "PAHdb entries |", "species with gas records:", sorted(df.loc[df.phase == "gas", "species"].unique()))
print(); print(df.groupby("phase")["frequency_cm"].describe().round(1))
print(); print("gas peaks per record:"); print(df[df.phase == "gas"].groupby("record").agg(species=("species", "first"), peaks=("frequency_cm", "size"), res_cm=("u_res_cm", "first"), snr_median=("snr", "median")).to_string())""")
md("""*What the statistics reveal.* The dataset is dominated by the matrix side (3,896 of 4,218 rows); the gas side is 322 peaks from nine records
(eight NIST WebBook records and the benzene cell spectrum). Matrix band positions run from 433 to 5,702 cm⁻¹ with a median near 1,314 cm⁻¹, i.e. in
the 7.7 µm C–C/C–H region that also holds the most rows per family; gas peaks lie higher on average (median 1,596 cm⁻¹) because the vapour-phase
library spectra carry many weak features in the 1,650–2,950 cm⁻¹ overtone region that the matrix band lists do not report. The gas records differ
sharply in quality: the stated resolution is 8 cm⁻¹ for the six records of the NIST/EPA vapour-phase collection against 0.125 cm⁻¹ for the
quantitative benzene cell record, and the median signal-to-noise per record ranges from about 20 to over 300. The centroid precision u_c is therefore
small (median 0.17 cm⁻¹ among the primary pairs) while the resolution term is not: the resolution, not the noise, limits what these gas records can
show.""")

md("""## Three visual models

Figure 1 (histogram) compares where the matrix bands and the gas peaks lie; its horizontal axis, like Figure 3's,
runs from high to low, the convention in infrared spectroscopy.
Figure 2 (boxplot) shows the matrix−gas offset Δ per band family for the primary pairs.
Figure 3 (scatter) shows every pair's Δ against its gas position, by species, with the secondary naphthalene column as hollow markers.""")
code("""# Figure 1: where the bands of each phase lie on the wavenumber scale.
fig, ax = plt.subplots(figsize=(9.5, 4.2))
bins = np.arange(400, 4025, 25)
ax.hist(df.loc[df.phase == "matrix", "frequency_cm"], bins=bins, density=True, alpha=0.6, color="steelblue", label=f"matrix bands (n = {int((df.phase=='matrix').sum()):,})")
ax.hist(df.loc[df.phase == "gas", "frequency_cm"], bins=bins, density=True, alpha=0.6, color="darkorange", label=f"gas-phase peaks (n = {int((df.phase=='gas').sum())})")
ax.set_xlabel("band position (cm$^{-1}$)"); ax.set_ylabel("density (per cm$^{-1}$)"); ax.invert_xaxis()
ax.set_title("Figure 1. Where the laboratory bands lie: PAHdb matrix bands vs NIST gas-phase peaks")
ax.legend(); plt.tight_layout(); fig.savefig(FIG / "fig1_positions_by_phase.png", dpi=140); plt.show()""")
code("""# Figure 2: the paired offset per band family (primary pairs only).
prim = pairs[pairs.gas_role == "primary"].copy()
order = prim.groupby("family")["delta_cm"].median().sort_values().index.tolist()
fig, ax = plt.subplots(figsize=(9.5, 4.6))
ax.boxplot([prim.loc[prim.family == f, "delta_cm"].values for f in order], tick_labels=[f.split(" (")[0] for f in order], widths=0.6)
ax.set_ylim(prim.delta_cm.min() - 3, prim.delta_cm.max() + 2)
for i, f in enumerate(order, start=1):
    ax.text(i, prim.delta_cm.min() - 2.4, f"n={int((prim.family == f).sum())}", ha="center", fontsize=8)
ax.axhline(0, color="black", lw=0.8); ax.axhspan(-8, 8, color="grey", alpha=0.15, label="±8 cm$^{-1}$ (gas resolution)")
ax.set_xlabel("band family (frequency-range rule)"); ax.set_ylabel("Δ = ν(matrix) − ν(gas, hot) (cm$^{-1}$)")
ax.set_title("Figure 2. Matrix−gas offset per band family (primary pairs, four PAHs)")
ax.legend(loc="upper left", fontsize=8); plt.xticks(rotation=25, ha="right"); plt.tight_layout(); fig.savefig(FIG / "fig2_delta_by_family.png", dpi=140); plt.show()""")
code("""# Figure 3: every pair's offset against its gas-phase position, by molecule.
fig, ax = plt.subplots(figsize=(9.5, 4.4))
markers = {"naphthalene": "o", "anthracene": "s", "pyrene": "^", "chrysene": "D"}
for sp, g in prim.groupby("species"):
    ax.scatter(g.nu_gas_cm, g.delta_cm, marker=markers[sp], s=36, label=f"{sp} (n = {len(g)})")
sec = pairs[pairs.gas_role == "secondary"]
ax.scatter(sec.nu_gas_cm, sec.delta_cm, marker="o", s=60, facecolors="none", edgecolors="black", label=f"naphthalene, Coblentz 245 °C column (n = {len(sec)})")
ax.axhline(0, color="black", lw=0.8); ax.axhspan(-8, 8, color="grey", alpha=0.15)
ax.set_xlabel("gas-phase peak position (cm$^{-1}$)"); ax.set_ylabel("Δ = ν(matrix) − ν(gas) (cm$^{-1}$)"); ax.invert_xaxis()
ax.set_title("Figure 3. Every matrix−gas pair: offset against gas-phase position, by species")
ax.legend(fontsize=8, loc="upper left"); plt.tight_layout(); fig.savefig(FIG / "fig3_delta_vs_position.png", dpi=140); plt.show()
print(prim.groupby("species")["delta_cm"].agg(["count", "median", "mean", "std"]).round(2))""")
md("""*Comparing the three visual models.* Figure 1 shows the two sides cover the same spectral range and that the matrix library is far denser below
1,650 cm⁻¹, while the gas records add a tail of weak overtone features and, near 2,350 and above 3,500 cm⁻¹, peaks that are most likely residual
atmospheric CO₂ and water vapour in the gas records rather than PAH bands, with no matrix counterpart (the benzene record of the same collection, the
NIST/EPA vapour-phase library, also
shows weak humps between about 1,620 and 1,720 cm⁻¹, a range with paired peaks; see the checks at the end);
the histogram says nothing about offsets, because it does
not pair bands. Figure 3 pairs them: almost every point lies above zero, most offsets (56 of 63) sit inside the ±8 cm⁻¹ band of the gas resolution, no species
stands apart, and the 245 °C Coblentz column of naphthalene (hollow circles) is positive in the median too but scatters more widely than the primary
column. Figure 2 is the model that answers the analytical question, because the question is asked *per family*: it shows the median offset by family,
its spread, and how many pairs each family has — the two families with fewer than six pairs are visible at once as the ones the pre-registered rule
will not test. The trade-off is that Figure 2 hides the species and the position inside each family, which Figure 3 keeps.""")

md("""*Why an offset smaller than the resolution is not just blur.* The grey band in Figures 2 and 3 is the gas records' resolution, ±8 cm⁻¹,
and most offsets lie inside it. That does not make them noise. Resolution limits how close two peaks may lie before they merge; the
centre of one separate peak is usually located much more finely (the next section prints this precision for every pair). And random
error from blur would scatter the offsets to both sides of zero, whereas here nearly all of them have the same sign. A single pair
proves little; the pattern over all pairs is what the test judges. What the pattern cannot exclude is a one-sided instrument effect,
such as a calibration error of the gas records (estimated in the checks at the end).""")

md("""## Hypothesis test (pre-registered on 2026-09-11, before the join)

**H₀ (per family):** the distribution of the offsets Δ = ν_matrix − ν_gas is symmetric about 0 (median offset zero).
**H₁:** it is not (two-sided).

Test: Wilcoxon signed-rank on the primary pairs of each family (Wilcoxon, 1945); α = 0.05 with Holm–Bonferroni across the families tested; a family with fewer than 6 pairs is *inconclusive by construction* and is not tested; the pooled test over all primary pairs is a declared secondary result. Printed beside the test, not tested: median, mean, SD, a 95 % bootstrap interval of the median (10,000 resamples, seed 0) and the share of pairs with |Δ| ≤ 8 cm⁻¹. The form is fixed in `../PRE_REGISTRATION.md`; nothing here was tuned after seeing the pairs.""")
md("""### The pairs

A pair is one gas peak and the most intense matrix band of the same molecule within ±20 cm⁻¹ of it; a peak with no such band, or whose
band is already paired with a closer peak, stays unmatched (the rule is in
`../PRE_REGISTRATION.md`). The pre-registration asks that every offset Δ be printed with the two precisions of
its gas peak, and that the unmatched peaks and bands be counted. `n_candidates` is the number of matrix bands that were within reach.""")
code("""# The 63 primary pairs with both precisions, and what stayed unmatched (asked for by the pre-registration).
show = prim[["species", "family", "nu_gas_cm", "nu_matrix_cm", "delta_cm", "u_c_gas_cm", "u_res_gas_cm", "n_candidates"]]
show = show.assign(family=show.family.str.split(" (", regex=False).str[0]).sort_values(["species", "nu_gas_cm"])
print(show.round(2).to_string(index=False))
n_gas = int((df.role == "primary").sum())
matrix_four = df[(df.phase == "matrix") & df.uid.isin(prim.uid.unique())]
n_matched_matrix = len(prim[["uid", "nu_matrix_cm"]].drop_duplicates())
print(f"\\nprimary gas peaks: {n_gas}, paired {len(prim)}, unmatched {n_gas - len(prim)}")
print(f"matrix bands of the four molecules: {len(matrix_four)}, paired {n_matched_matrix}, unmatched {len(matrix_four) - n_matched_matrix}")
print(f"centroid precision u_c of the paired gas peaks: median {prim.u_c_gas_cm.median():.2f} cm⁻¹, largest {prim.u_c_gas_cm.max():.2f} cm⁻¹")
print(f"offsets above zero: {int((prim.delta_cm > 0).sum())} of {len(prim)}")""")
code("""# The pre-registered test: Wilcoxon signed-rank per family with at least N_MIN pairs, Holm correction, bootstrap interval of the median.
ALPHA, N_MIN = 0.05, 6
rng = np.random.default_rng(0)

def holm(p):
    \"\"\"Holm–Bonferroni adjusted p-values (step-down), same order as the input.\"\"\"
    p = np.asarray(p, float); m = len(p); order = np.argsort(p); adj = np.empty(m); run = 0.0
    for rank, i in enumerate(order):
        run = max(run, min(1.0, (m - rank) * p[i])); adj[i] = run
    return adj

rows = []
for fam, g in prim.groupby("family"):
    d = g["delta_cm"].to_numpy()
    boot = [np.median(rng.choice(d, len(d))) for _ in range(10_000)]
    row = dict(family=fam, n=len(d), median=np.median(d), mean=d.mean(), sd=d.std(ddof=1), ci_low=np.percentile(boot, 2.5), ci_high=np.percentile(boot, 97.5), share_within_8=(np.abs(d) <= 8).mean())
    if len(d) < N_MIN:
        row.update(W=np.nan, p=np.nan, status="inconclusive by construction")
    else:
        w = st.wilcoxon(d, zero_method="wilcox", alternative="two-sided", method="auto")
        row.update(W=w.statistic, p=w.pvalue, status="tested")
    rows.append(row)
res = pd.DataFrame(rows)
tested = res.status == "tested"
res.loc[tested, "p_holm"] = holm(res.loc[tested, "p"])
res["decision"] = np.where(~tested, "not tested (n < 6)", np.where(res["p_holm"] <= ALPHA, "reject H0", "do not reject H0"))
pooled = st.wilcoxon(prim["delta_cm"].to_numpy(), zero_method="wilcox", alternative="two-sided", method="auto")
print(res[["family", "n", "median", "mean", "sd", "ci_low", "ci_high", "share_within_8", "W", "p", "p_holm", "decision"]].round(4).to_string(index=False))
print(f"\\nsecondary (declared): pooled Wilcoxon over all {len(prim)} primary pairs — W = {pooled.statistic:.1f}, p = {pooled.pvalue:.2e}, median Δ = {prim.delta_cm.median():.2f} cm⁻¹")
sec = pairs[pairs.gas_role == "secondary"]
print(f"labelled column, not pooled: naphthalene against the 245 °C Coblentz record — n = {len(sec)}, median Δ = {sec.delta_cm.median():.2f} cm⁻¹")
Path("test_results.json").write_text(json.dumps({"alpha": ALPHA, "n_min": N_MIN, "per_family": res.round(6).to_dict(orient="records"),
    "pooled": {"n": int(len(prim)), "W": float(pooled.statistic), "p": float(pooled.pvalue), "median": float(prim.delta_cm.median())},
           "secondary_naphthalene_245C": {"n": int(len(sec)), "median": float(sec.delta_cm.median())}}, indent=1), newline="\\n", encoding="utf-8")
print("written test_results.json")""")

md("""*What the test does not say.* For the two families with fewer than six pairs (C–H stretch and low / skeletal) nothing was tested.
That is not a finding of zero offset: not rejecting, or not testing, is no evidence that the two kinds of measurement agree there.
Their medians are printed above as they are.""")

md("""## Checks added after the result (post hoc, 13 December 2026)

Nothing in this section was pre-registered. The test above is the result; this section asks how much of it changes with choices made in the pairing and with
features of the gas records that a second reading of the data brought up. Five checks:

1. **The matching rule.** The rule takes the *most intense* matrix band within ±20 cm⁻¹. Where a weaker band lies much nearer, the
   rule may pair a gas peak with the wrong band. The check repeats the test with the *nearest* band.
2. **Doubtful gas peaks.** The benzene record of the same collection (`C71432_0.jdx`) shows weak humps hundreds of cm⁻¹ wide near
   1,230 and between about 1,620 and 1,720 cm⁻¹, too wide to be bands of benzene (baseline, or residual water vapour, whose bending
   band lies in the second range; not established here). The peak lists of the PAH records contain broad features of their own (wider than
200 cm⁻¹); the spectra were not inspected band by band. As a precaution the check drops every primary pair whose gas peak lies within 4 cm⁻¹ of a
   maximum of such a hump or is
   itself wider than 100 cm⁻¹; these thresholds are one choice among several.
3. **Calibration.** The same benzene record is compared with NIST's quantitative benzene record at 0.125 cm⁻¹ resolution (the rows
   with role `R0 scoreboard`). The difference contains heat and resolution as well as any wavenumber error of the
   collection, and the record has the same origin (Sadtler) as the naphthalene and anthracene records only; pyrene and chrysene
   were measured at NIST with a gas-chromatograph infrared detector.
4. **Argon or heat.** For four naphthalene bands the position of the cold, isolated molecule is known far more precisely than
   either source here: band origins from rotationally resolved spectra (Chawananon et al., 2022, Table 1). Against them the matrix
   position and the hot records' positions can each be compared with the origin. The two hot naphthalene records are also compared with each other.
5. **Position.** The families are ranges of the wavenumber scale. The check asks whether the offset simply grows with the band
   position, and counts the matrix bands the library lists per molecule in the C–H stretch region.""")
code("""# Checks added after the result: the same test under other pairings, a benzene comparison, naphthalene's band origins, the trend with position.
def family_tests(frame, column):
    out = []
    for fam, g in frame.groupby("family"):
        d = g[column].to_numpy()
        p = st.wilcoxon(d, zero_method="wilcox", alternative="two-sided", method="auto").pvalue if len(d) >= N_MIN else np.nan
        out.append(dict(family=fam.split(" (")[0], n=len(d), median=np.median(d), p=p))
    out = pd.DataFrame(out)
    tested_rows = out.p.notna()
    out.loc[tested_rows, "p_holm"] = holm(out.loc[tested_rows, "p"])
    return out

def nearest_band(pair):
    own = matrix_four.loc[matrix_four.uid == pair.uid, "frequency_cm"]
    return own.iloc[(own - pair.nu_gas_cm).abs().to_numpy().argmin()]

def nearest_to(values, target):
    return float(values.iloc[(values - target).abs().to_numpy().argmin()])

sens = prim.copy()
sens["nu_nearest_cm"] = sens.apply(nearest_band, axis=1)
sens["delta_nearest_cm"] = sens.nu_nearest_cm - sens.nu_gas_cm
moved = sens[sens.nu_nearest_cm != sens.nu_matrix_cm]
print("1. pairs whose nearest matrix band is not the most intense one:", len(moved), "of", len(sens))
print(moved[["species", "nu_gas_cm", "nu_matrix_cm", "delta_cm", "nu_nearest_cm", "delta_nearest_cm"]].round(2).to_string(index=False)); print()

series = df[df.source.str.contains("MSDC", na=False)]
series_benzene = series[series.record == "C71432_0.jdx"]
broad = series_benzene[series_benzene.fwhm_cm > 500]
print("2. broad features of the benzene record of the collection, and the other records of the collection with a peak within 8 cm⁻¹:")
for f in broad.frequency_cm:
    others = sorted(series[(series.record != "C71432_0.jdx") & ((series.frequency_cm - f).abs() <= 8)].species.unique())
    print(f"   {f:8.2f} cm⁻¹: {', '.join(others) if others else 'none'}")
near_broad = sens.nu_gas_cm.apply(lambda v: bool((np.abs(broad.frequency_cm.to_numpy() - v) <= 4).any()))
sens["doubtful"] = near_broad | (sens.gas_fwhm_cm > 100)
print("   primary pairs set aside as doubtful:", int(sens.doubtful.sum()))
print(sens[sens.doubtful][["species", "nu_gas_cm", "delta_cm", "gas_fwhm_cm", "gas_snr"]].round(2).to_string(index=False)); print()

variants = {"pre-registered rule, all pairs": (sens, "delta_cm"), "nearest band, all pairs": (sens, "delta_nearest_cm"),
            "pre-registered rule, without doubtful peaks": (sens[~sens.doubtful], "delta_cm"),
            "nearest band, without doubtful peaks": (sens[~sens.doubtful], "delta_nearest_cm")}
sensitivity = {}
for name, (frame, column) in variants.items():
    t = family_tests(frame, column)
    tt = t[t.p_holm.notna()]
    pooled_variant = st.wilcoxon(frame[column].to_numpy(), zero_method="wilcox", alternative="two-sided", method="auto")
    sensitivity[name] = dict(n=int(len(frame)), median=float(frame[column].median()), above_zero=int((frame[column] > 0).sum()),
                             families_tested=int(len(tt)), families_rejected=int((tt.p_holm <= ALPHA).sum()),
                             median_low=float(tt["median"].min()), median_high=float(tt["median"].max()), p_holm_high=float(tt.p_holm.max()),
                             pooled_p=float(pooled_variant.pvalue),
                             per_family=t.round(6).to_dict(orient="records"))
    print(f"{name}: n = {len(frame)}, median {frame[column].median():+.2f} cm⁻¹, {int((frame[column] > 0).sum())} above zero, "
          f"pooled p = {pooled_variant.pvalue:.1e}")
    print(t.round(4).to_string(index=False)); print()

cell_record = df[df.role == "R0 scoreboard"]
calibration = [dict(cell=float(c), series=nearest_to(series_benzene.frequency_cm, c)) for c in cell_record.frequency_cm]
for row in calibration:
    row["series_minus_cell"] = round(row["series"] - row["cell"], 2)
print("3. benzene, the series record against the 0.125 cm⁻¹ record:")
print(pd.DataFrame(calibration).to_string(index=False)); print()

ORIGINS = {"ν47": 473.7395, "ν46": 782.3308, "ν35": 1012.0138, "ν19": 1603.2870}  # Chawananon et al. (2022), Table 1, cm⁻¹
naph = pairs[pairs.species == "naphthalene"]
origin_rows = []
for mode, origin in ORIGINS.items():
    near = naph[(naph.nu_gas_cm - origin).abs() < 12]
    row = dict(mode=mode, origin=round(origin, 2), matrix_minus_origin=round(float(near.nu_matrix_cm.iloc[0]) - origin, 2))
    for role in ("primary", "secondary"):
        hit = near[near.gas_role == role]
        row[f"{role}_gas_minus_origin"] = round(float(hit.nu_gas_cm.iloc[0]) - origin, 2) if len(hit) else None
    origin_rows.append(row)
print("4. naphthalene against rotationally resolved band origins:")
print(pd.DataFrame(origin_rows).to_string(index=False))
both = naph[naph.gas_role == "primary"].merge(naph[naph.gas_role == "secondary"], on="nu_matrix_cm", suffixes=("_primary", "_secondary"))
between = both.nu_gas_cm_primary - both.nu_gas_cm_secondary
print(f"   the two hot naphthalene records on the {len(both)} matrix bands paired with both: primary minus secondary, "
      f"median {between.median():+.2f} cm⁻¹, {int((between < 0).sum())} of {len(both)} below zero")
low = sens[sens.nu_gas_cm < 2000]
low_same = low[np.isclose(low.nu_nearest_cm, low.nu_matrix_cm)]
trend_same = st.spearmanr(low_same.nu_gas_cm, low_same.delta_cm)
trend = st.spearmanr(low.nu_gas_cm, low.delta_cm)
trend_nearest = st.spearmanr(low.nu_gas_cm, low.delta_nearest_cm)
print(f"5. offset against position below 2,000 cm⁻¹ (n = {len(low)}): Spearman ρ = {trend.statistic:.2f}, p = {trend.pvalue:.4f} "
      f"with the pre-registered pairing; ρ = {trend_nearest.statistic:.2f}, p = {trend_nearest.pvalue:.4f} with the nearest band; "
      f"ρ = {trend_same.statistic:.2f}, p = {trend_same.pvalue:.4f} without the {len(low) - len(low_same)} pairs the two pairings treat differently")
seven = {name: frame[frame.n == 7] for name, frame in (('registered', family_tests(sens, 'delta_cm')), ('nearest', family_tests(sens, 'delta_nearest_cm')))}
print(f"   families with seven pairs: {len(seven['registered'])}; smallest attainable two-sided p = {2 / 2**7:.4f}; largest Holm-adjusted p "
      f"{seven['registered'].p_holm.max():.4f} (pre-registered pairing), {seven['nearest'].p_holm.max():.4f} (nearest band)")
stretch_bands = matrix_four[matrix_four.frequency_cm.between(2900, 3200)].groupby("uid").size()
print(f"   matrix bands between 2,900 and 3,200 cm⁻¹ per molecule: {stretch_bands.tolist()}")
Path("sensitivity_results.json").write_text(json.dumps({"moved_pairs": int(len(moved)), "doubtful_pairs": int(sens.doubtful.sum()),
    "variants": sensitivity, "benzene_calibration": calibration,
           "naphthalene_origins": origin_rows,
           "naphthalene_two_records": {"n": int(len(both)), "median_primary_minus_secondary": float(between.median()), "below_zero": int((between < 0).sum())},
           "position_below_2000": {"n": int(len(low)), "spearman": float(trend.statistic), "p": float(trend.pvalue),
                                   "spearman_nearest": float(trend_nearest.statistic), "p_nearest": float(trend_nearest.pvalue),
                                   "spearman_without_moved": float(trend_same.statistic), "p_without_moved": float(trend_same.pvalue),
                                   "n_without_moved": int(len(low_same))},
           "holm_seven_pairs": {"n_families": int(len(seven["registered"])), "p_min": 2 / 2**7,
                                "holm_registered": float(seven["registered"].p_holm.max()), "holm_nearest": float(seven["nearest"].p_holm.max())},
           "matrix_bands_ch_stretch_per_molecule": [int(v) for v in stretch_bands]}, indent=1, ensure_ascii=False),
          newline="\\n", encoding="utf-8")
print("written sensitivity_results.json")""")
md("""*What the checks say.* The direction of the offset does not depend on the doubtful choices: in every variant the median of every
tested family stays above zero, and the pooled median stays near +3.6 to +3.7 cm⁻¹. Single family medians move (the overtone /
combination region from 5.9 to about 4.3 or 7.2 cm⁻¹), and the family-by-family significance depends on the choices.
With the nearest band in place of the most intense one, three pairs change, the largest offsets of the overtone /
combination region disappear, and after the Holm correction only two of the six families still reject a zero offset at α = 0.05
(the others stand at adjusted p ≈ 0.06: seven pairs allow no p-value below 0.0156, and the correction multiplies it by 4
instead of 3 once the overtone / combination region no longer ranks among the strongest). The nearest band gives the smallest
possible offsets by construction, so it is a lower bound, not a better pairing. The pre-registered rule remains the registered analysis, but its six
rejections should be
read as: a consistent positive offset over all pairs together (pairs that are not independent of each other), and marginal within
most single families. The benzene record of the collection lies 1.0 to 1.4 cm⁻¹ below the reference on three of four bands, the
direction of the offset found; differences of that size can come from heat and from the 8 cm⁻¹ resolution alone, so the record
gives no sign of a wavenumber error beyond that size and nothing that could be subtracted from the offset. For naphthalene the band origins show the argon
matrix raising three of the four bands by 1 to 3.5 cm⁻¹.
The primary hot record lies below the origin on all four, by 0.5 to 5 cm⁻¹, but the second hot record disagrees with it by up to
8 cm⁻¹ on these bands (over the 11 shared bands the primary lies a median 2.7 cm⁻¹ below the secondary), so the part of the heat
cannot be read from these records. Below 2,000 cm⁻¹ the offset grows with the band position under the pre-registered pairing
(ρ = 0.41), but not with the nearest band (ρ = 0.17, not significant); without the three pairs the two pairings treat differently it is weaker but present
(ρ = 0.32, p = 0.015). In the C–H stretch region the library lists a single band per molecule, where spectra of cold molecules
resolve many bands (Maltseva et al., 2015, 2016): each of the four pairs there sets one library entry against one unresolved
maximum. Heat lowers the C–H stretch more than most bands (Joblin et al., 1995), so the near-zero median of those pairs is not
what heat alone would give; it may reflect the pairing rather than the molecules.""")

md("""## Summary

I explored 4,218 laboratory infrared bands — the whole PAHdb argon-matrix library plus the peaks of eight gas-phase NIST WebBook records and the four
benzene bands of NIST's quantitative infrared record of benzene (0.125 cm⁻¹ resolution) — and paired the matrix and gas bands of naphthalene,
anthracene, pyrene and chrysene under a rule fixed before the pairing was run, obtaining 63 primary pairs. In the six families with at least six pairs
the matrix position lies systematically *above* the hot gas-phase position, by a median of 3.3 to 5.9 cm⁻¹, and the pre-registered Wilcoxon test
rejects a zero offset in all six after the Holm correction (adjusted p between 0.006 and 0.047); the C–H stretch and the low-frequency family have too
few pairs and are reported as inconclusive by construction. The unexpected part is the sign's consistency: with 8 cm⁻¹ gas resolution one might expect the
offsets to be hidden by the blur, but a single peak's centre is located finely enough (median centroid precision 0.17 cm⁻¹) for a systematic shift
smaller than the
resolution to show; the 245 °C naphthalene column is positive in the median too (+1.41 cm⁻¹, n = 11) but scatters more. The offset mixes two physical
effects, the matrix shift and the hot-band
shift of the vapour, of which only the matrix part can be read, for four naphthalene bands (last section);
and four molecules, whose gas records come from one collection, carry the whole result.
Checks added after the result (last section) leave the sign of the offset and its pooled size in place, but within the separate families the difference
is firm in two of the six and likely in the other four: with the nearest matrix band in place of the most intense one, two of the six families still reject.
The challenge was the join
itself: the vapour-phase library records
report many weak features with no counterpart in the matrix lists (hot bands, baseline and residual gases among them), so 96 of 159 primary gas peaks
stay unmatched, and the matching rule had
to be written down before, not after, seeing which bands it would pick.""")

nb["cells"] = cells
nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
path = HERE / "analysis.ipynb"
nbf.write(nb, path)
NotebookClient(nb, timeout=900, kernel_name="python3", resources={"metadata": {"path": str(HERE)}}).execute()
nbf.write(nb, path)
print("executed and written:", path)
