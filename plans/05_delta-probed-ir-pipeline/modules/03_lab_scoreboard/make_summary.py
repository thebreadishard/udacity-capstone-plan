#!/usr/bin/env python
"""Builds Statistical_Analysis_Report.docx (the Statistical Analysis Report; Task 7's name) in the Udacity APA 7 template
(Rubrics/APA7_template.docx) with the sections the Module 03 instructions prescribe, then converts it to
Statistical_Analysis_Report.pdf with Word (COM automation through PowerShell), and copies it to module_summary.pdf — the name the
rubric's overview and grading table use for the same report. Run:  python make_summary.py
Every number in the text is read from notebook/bands_lab.csv, notebook/pairs_matrix_gas.csv and
notebook/test_results.json (written by the executed notebook); citations are APA author-year and the
References list contains exactly the sources cited."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pandas as pd
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.shared import Inches, Pt

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import summary_format  # noqa: E402  the template's formatting, one implementation for every module's report

TEMPLATE = HERE.parents[3] / "Rubrics" / "APA7_template.docx"
NB = HERE / "notebook"
FIG = NB / "figures"
OUT_DOCX = HERE / "Statistical_Analysis_Report.docx"
OUT_COPY = HERE / "module_summary.pdf"

# ---------------- numbers (read, not typed)
df = pd.read_csv(NB / "bands_lab.csv")
pairs = pd.read_csv(NB / "pairs_matrix_gas.csv")
T = json.loads((NB / "test_results.json").read_text(encoding="utf-8"))
S = json.loads((NB / "sensitivity_results.json").read_text(encoding="utf-8"))
V_NEAREST, V_CLEAN, V_BOTH = (S["variants"][k] for k in ("nearest band, all pairs", "pre-registered rule, without doubtful peaks",
                                                          "nearest band, without doubtful peaks"))
if min(v["median_low"] for v in S["variants"].values()) <= 0:
    raise SystemExit("the report says every tested family's median stays positive in every check; sensitivity_results.json says otherwise")
CAL = [row["series_minus_cell"] for row in S["benzene_calibration"]]
ORIGINS = S["naphthalene_origins"]
TWO = S["naphthalene_two_records"]
POSITION = S["position_below_2000"]
SEVEN = S["holm_seven_pairs"]
WORDS = {2: "two", 3: "three", 4: "four", 6: "six"}
# the families in which a zero offset is rejected under the registered pairing and under every post-hoc variant
ALWAYS = set.intersection(*({r["family"] for r in v["per_family"] if (r.get("p_holm") or 1) < 0.05} for v in S["variants"].values()))
if len(ALWAYS) != 2:
    raise SystemExit(f"the report and the README say the difference stays firm in two of the six families; the variants agree on {len(ALWAYS)}")
if POSITION["p_without_moved"] >= 0.05 or POSITION["spearman_without_moved"] >= POSITION["spearman"]:
    raise SystemExit("the report says the trend with position is weaker but present without the pairs the two pairings treat "
                     "differently; sensitivity_results.json says otherwise")
if not SEVEN["holm_registered"] < 0.05 <= SEVEN["holm_nearest"]:
    raise SystemExit("the report says the seven-pair families' adjusted p-value crosses 0.05 between the two pairings; "
                     "sensitivity_results.json says otherwise")
if POSITION["spearman"] <= 0 or POSITION["p"] >= 0.05 or POSITION["p_nearest"] < 0.05 or S["matrix_bands_ch_stretch_per_molecule"] != [1, 1, 1, 1]:
    raise SystemExit("the report says the offset grows with position below 2,000 cm⁻¹ under the registered pairing and not with the nearest "
                     "band, and that the library has one C–H stretch band for each of the four molecules; sensitivity_results.json says otherwise")
matrix_shift = [row["matrix_minus_origin"] for row in ORIGINS]
gas_shift = [row["primary_gas_minus_origin"] for row in ORIGINS]
cal_below = sorted(c for c in CAL if c < 0)
n_raised = sum(shift_value > 1 for shift_value in matrix_shift)
n_within_cal = sum(abs(g) <= abs(min(CAL)) for g in gas_shift)
records_apart = max(abs(r["primary_gas_minus_origin"] - r["secondary_gas_minus_origin"]) for r in ORIGINS if r["secondary_gas_minus_origin"] is not None)
pooled_medians = [v["median"] for v in S["variants"].values()]
family_lows, family_highs = [v["median_low"] for v in S["variants"].values()], [v["median_high"] for v in S["variants"].values()]
if len(cal_below) != 3 or max(gas_shift) >= 0 or TWO["median_primary_minus_secondary"] >= 0 or n_raised != 3:
    raise SystemExit("the checks paragraph describes three benzene bands below the reference, three naphthalene bands raised by the matrix, "
                     "the primary hot record below every origin and below the secondary; sensitivity_results.json says otherwise")
prim = pairs[pairs.gas_role == "primary"]
n_rows, n_cols = df.shape
n_matrix = int((df.phase == "matrix").sum()); n_gas = int((df.phase == "gas").sum())
n_matrix_entries = int(df.loc[df.phase == "matrix", "uid"].nunique())
n_gas_records = int(df.loc[df.phase == "gas", "record"].nunique()); n_gas_species = int(df.loc[df.phase == "gas", "species"].nunique())
n_pairs, n_prim = len(pairs), len(prim)
n_prim_peaks = int(df[(df.role == "primary")].shape[0])
u_c_med = prim.u_c_gas_cm.median()
fam = pd.DataFrame(T["per_family"])
tested = fam[fam.status == "tested"].sort_values("p_holm")
untested = fam[fam.status != "tested"]
n_tested = len(tested); n_reject = int((tested.decision == "reject H0").sum())
not_positive = tested.loc[~(tested["median"] > 0), "family"].tolist()
if not_positive or tested.empty:
    raise SystemExit(f"the Results text says every tested family's median offset is positive; not so for {not_positive or 'no tested family'}")
med_lo, med_hi = tested["median"].min(), tested["median"].max()
below_2000 = fam[fam.family != "CH-stretch"].assign(name=lambda f: f.family.str.split(" (", regex=False).str[0]).set_index("name")["median"]
middle = below_2000.drop(["low / skeletal", "overtone / combination region"])
if below_2000.idxmin() != "low / skeletal" or below_2000.idxmax() != "overtone / combination region" or len(middle) != 5:
    raise SystemExit("the report names the low-frequency family as the lowest median below 2,000 cm⁻¹ and the overtone / combination "
                     "region as the highest, with five families between them; test_results.json says otherwise")
ph_lo, ph_hi = tested.p_holm.min(), tested.p_holm.max()
pooled = T["pooled"]; sec = T["secondary_naphthalene_245C"]
by_species = prim.groupby("species").delta_cm.agg(["count", "median"]).round(2)
n_multi = int((prim.n_candidates > 1).sum())
n_above = int((prim.delta_cm > 0).sum())
n_fine = int((prim.u_c_gas_cm < 1).sum())
share8 = (prim.delta_cm.abs() <= 8).mean()

def fmt_fam(name):
    return name.split(" (")[0]


def signed(value):
    """A difference with its sign, the minus as the typographic sign; a dash where there is none."""
    return "—" if value is None else f"{value:+.2f}".replace("-", "−")

# ---------------- document
doc, TEMPLATE_FORMAT = summary_format.open_template(TEMPLATE)

def para(text="", bold=False, center=False, italic=False, size=None, indent_first=True):
    p = doc.add_paragraph()
    if center: p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if not indent_first: p.paragraph_format.first_line_indent = Pt(0)
    r = p.add_run(text); r.bold = bold; r.italic = italic
    if size: r.font.size = Pt(size)
    return p

def heading(text, level=1):
    p = doc.add_paragraph(); p.paragraph_format.first_line_indent = Pt(0)
    if level == 1: p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(text); r.bold = True
    return p

def page_break():
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

def figure(name, number, title, note="", width=6.0):
    summary_format.add_figure(doc, FIG / name, summary_format.Caption(number, title, note), width_inches=width)


def table(header, rows, number, title, note=""):
    summary_format.add_table(doc, header, rows, summary_format.Caption(number, title, note))


TITLE = "Argon Matrix Versus Hot Vapour: A Pre-Registered Statistical Analysis of Infrared Band Positions of Four PAHs"

# ---------------- title page
for _ in range(6): para(indent_first=False)
para(TITLE, bold=True, center=True, indent_first=False)
para(indent_first=False)
para("Frederic Petrignani", center=True, indent_first=False)
para("Udacity AI Mastery Capstone", center=True, indent_first=False)
para("Module 03 — Conduct a Statistical Analysis Using Python", center=True, indent_first=False)
para("Statistical Analysis Report", center=True, indent_first=False)
para("13 December 2026", center=True, indent_first=False)
page_break()

# ---------------- body
para(TITLE, bold=True, center=True, indent_first=False)

heading("Overview")
para(f"I analysed laboratory infrared band positions of polycyclic aromatic hydrocarbons (PAHs) measured in two "
     f"ways: frozen in an argon matrix near 10 K (the NASA Ames PAH IR Spectroscopic Database's experimental library, version 3.10, "
     f"https://www.astrochemistry.org/pahdb/experimental/3.10; Mattioda et al., 2020) and as a hot vapour (gas-phase records of the "
     f"NIST Chemistry WebBook, https://webbook.nist.gov/chemistry/; Linstrom, 1997). The question is whether a band lies at the same "
     f"position in both kinds of measurement, for each band family (each kind of vibration). It does not: over all {pooled['n']} pairs "
     f"the matrix position lies a median of {pooled['median']:.1f} cm⁻¹ above the hot-vapour position; the pre-registered test finds the "
     f"difference in all {WORDS[n_reject]} families tested, and checks added afterwards leave it firm in {WORDS[len(ALWAYS)]} and likely in "
     f"the other {WORDS[n_tested - len(ALWAYS)]}, which have too few bands or doubtful pairings to settle it. The answer matters because my larger "
     f"capstone project computes band positions and will later compare them with laboratory measurements, so it must know how "
     f"far two kinds of measurement differ from each other.")
heading("For Readers Without Chemistry")
para("For a reader without chemistry: a molecule's infrared spectrum is the list of frequencies at which it absorbs infrared light (its band "
     "positions, given in the unit cm⁻¹) and how strongly. Laboratories measure such spectra in two ways: with the molecules frozen into solid "
     "argon near 10 K (a matrix), which is precise but can shift the positions slightly, or as a hot vapour, which is free of a surrounding solid but "
     "blurrier. This report asks, for each kind of vibration (a band family), whether the two agree. The test used is a rank test that asks whether the "
     "offsets are centred on zero without assuming a bell-shaped distribution, with a correction for asking the question "
     "once for each of the six families that have enough pairs. "
     "A one-page glossary of the capstone's terms is in its planning repository (https://github.com/thebreadishard/udacity-capstone-plan/blob/master/plans/05_delta-probed-ir-pipeline/modules/GLOSSARY.md).")

heading("Dataset Description")
para(f"Each row of the dataset is one laboratory band: its position in wavenumbers (cm⁻¹), its intensity, the molecule "
     f"(formula, charge, carbon count), the phase (matrix or gas), the source record, the stated resolution and temperature "
     f"where the source documents them, the signal-to-noise ratio and width of gas-phase peaks, two uncertainty columns "
     f"(resolution term and centroid precision) and a frequency-range family label. The table has {n_rows:,} rows and "
     f"{n_cols} columns: {n_matrix:,} matrix bands from {n_matrix_entries} PAHdb entries, {n_gas} gas-phase peaks from "
     f"{n_gas_records} records of {n_gas_species} molecules — benzene among them, four of whose bands come from a quantitative cell spectrum "
     f"(Chu et al., 1999) and are counted in the {n_gas}. "
     f"A second file holds the {n_pairs} matrix–gas pairs for the four neutral PAHs present on both sides (naphthalene, "
     f"anthracene, pyrene, chrysene), {n_prim} of them against the primary gas record of each molecule. The key variables "
     f"examined were the band position by phase and family, and the paired offset Δ = ν(matrix) − ν(gas). The data are public "
     f"laboratory measurements available before this project started; they are neither synthetic nor AI-generated.")

heading("Methods")
para("Descriptive statistics. Before the planned test I screened the data as initial data analysis recommends: summary "
     "statistics of the numeric columns, counts of every categorical column, the distribution of the key numeric variable "
     "by group, and an explicit account of the missing values and of why they are missing. Lusa et al. (2024) describe this "
     "screening — univariate and multivariate descriptions and the evaluation of missing data, carried out against a "
     "pre-specified analysis plan and reported before the research question is addressed — as a foundation of reproducible "
     "analysis; I followed that order, with the analysis plan (the pre-registration) committed to version control before the pairs existed.")
para("Visual models. A histogram of band positions by phase (Figure 1) shows whether the two sources cover the same "
     "spectral range and where each is dense; a boxplot of the paired offset per family (Figure 2) matches the question, "
     "which is asked per family, and shows medians, spread and group sizes at once; a scatter plot of every pair's offset "
     "against its gas-phase position, by species (Figure 3), keeps the information the boxplot hides — which molecule and "
     "which position each pair comes from — and lets a secondary column be overlaid.")
para("Hypothesis test. The offsets are paired differences of a few observations per family with no reason to expect a "
     "normal distribution and with occasional outliers from mismatched pairs, so I used the Wilcoxon signed-rank test "
     "(Wilcoxon, 1945), a rank-based test for paired data whose null hypothesis is that the differences are distributed "
     "symmetrically about zero. It assumes the pairs within a family are exchangeable and the differences are measured on a "
     "scale where ranking is meaningful; it does not assume normality. It also treats the pairs as independent, which holds only "
     "approximately here (see the limitations). Because several families are tested at once, the "
     "significance level α = 0.05 is applied with the Holm–Bonferroni step-down correction over the families tested (Holm, 1979), "
     "and a family with fewer than "
     "six pairs cannot reach α under the exact two-sided test and is reported as inconclusive by construction rather than "
     "tested. A pooled test over all primary pairs is reported as a declared secondary result, and Table 1 gives a percentile bootstrap "
     "interval of each family's median (10,000 resamples; Efron, 1979). All of this — the species, "
     "the peak definition, the ±20 cm⁻¹ largest-intensity one-to-one matching rule, the test, α, the correction and the "
     "minimum group size — was written down and committed before the pairing was computed, so that no choice could be tuned "
     "on the outcome; Lusa et al. (2024) frame initial data analysis as informing, and where necessary documenting changes "
     "to, a plan that already exists, and no change was needed here. The notebook is rebuilt and executed by a script, so "
     "the figures and the test come from the same tables every time (Danchev, 2022).")
figure("fig1_positions_by_phase.png", 1, "Band Positions of the Matrix Library and the Gas-Phase Peaks",
       "Densities per cm⁻¹ in bins of 25 cm⁻¹. The horizontal axis runs from high to low wavenumbers, the convention in infrared spectroscopy.")

heading("Results")
para(f"The matrix side dominates the dataset ({n_matrix:,} of {n_rows:,} rows) and is densest between about 700 and 1,650 cm⁻¹; "
     f"the gas records cover the same range and add weak features above 1,650 cm⁻¹, including peaks near 2,350 and above "
     f"3,500 cm⁻¹ that are most likely residual atmospheric carbon dioxide and water in the gas records and have no matrix "
     f"counterpart (Figure 1). The four primary gas records belong to one collection of the WebBook, the NIST/EPA vapour-phase collection: "
     f"naphthalene and anthracene were measured by Sadtler Research Laboratories, with no instrument stated in the records, pyrene and chrysene "
     f"with a gas-chromatograph infrared detector at NIST. The collection's benzene record, of the same origin as the naphthalene and anthracene "
     f"records, also shows weak humps, too wide to be bands of benzene, "
     f"near 1,230 and between about 1,620 and 1,720 cm⁻¹, ranges in which the PAH records have paired peaks; they are taken up "
     f"in the checks at the end of this section. "
     f"The gas records differ sharply in quality: the stated resolution is 8 cm⁻¹ for "
     f"the six records of that collection against 0.125 cm⁻¹ for the quantitative benzene cell record, while the centroid "
     f"precision from the signal-to-noise is small (median {u_c_med:.2f} cm⁻¹ among the primary pairs). The resolution, not "
     f"the noise, limits what these records can show. Resolution is the width below which neighbouring peaks merge; the centre "
     f"of a separate peak is usually located far more finely (below 1 cm⁻¹ for {n_fine} of the {n_prim} pairs), and random error "
     f"from blur would scatter the offsets to both sides of zero, so an offset smaller than the resolution is not random "
     f"scatter when nearly all pairs share its sign ({n_above} of {n_prim} do); a one-sided calibration error of the gas records "
     f"is not excluded by that. A check added after the result bears on it: the collection's benzene record lies "
     f"{abs(cal_below[-1]):.2f} to {abs(cal_below[0]):.2f} cm⁻¹ below NIST's benzene record at 0.125 cm⁻¹ resolution on three bands and "
     f"{max(CAL):.2f} cm⁻¹ above it on the fourth (Chu et al., 1999), heat and resolution included. Differences of that size can arise from heat and from the "
     f"8 cm⁻¹ resolution alone, so the record gives no sign of a wavenumber error larger than that and nothing that could be "
     f"subtracted from the offset; it is one record, of the same origin as two of the four. "
     f"The pre-registered plan asked for both precisions beside every offset in the report; that table of "
     f"{n_prim} rows is in the notebook, with the counts of unmatched gas peaks and matrix bands.")
para(f"Of the eight families that have pairs, {n_tested} have at least six pairs and were tested. In each of them the median offset is positive: "
     f"the matrix position lies above the hot gas-phase position (Figure 2, Table 1). The test rejects a zero offset in "
     f"{n_reject} of the {n_tested}, with medians from {med_lo:+.2f} to {med_hi:+.2f} cm⁻¹ and Holm-adjusted p-values from "
     f"{ph_lo:.3f} to {ph_hi:.3f}. The C–H stretch (n = {int(untested[untested.family=='CH-stretch'].n.iloc[0])}) and the "
     f"low-frequency family (n = {int(untested[untested.family=='low / skeletal'].n.iloc[0])}) are inconclusive by "
     f"construction. The declared secondary pooled test over all {pooled['n']} primary pairs gives W = {pooled['W']:.1f}, "
     f"p = {pooled['p']:.1e}, median {pooled['median']:+.2f} cm⁻¹. The four molecules agree with one another (medians "
     + ", ".join(f"{s} {by_species.loc[s, 'median']:+.2f} cm⁻¹ (n = {int(by_species.loc[s, 'count'])})" for s in by_species.index) +
     f"; Figure 3), and naphthalene's secondary column against the 245 °C record gives a median of {sec['median']:+.2f} cm⁻¹ "
     f"(n = {sec['n']}). {share8:.0%} of the primary offsets lie within ±8 cm⁻¹, the gas resolution.")
figure("fig2_delta_by_family.png", 2, "Offset Between Matrix and Gas-Phase Band Positions per Band Family",
       "The offset is Δ = ν(matrix) − ν(gas, hot vapour), for the primary pairs of four PAHs. The grey band is ±8 cm⁻¹, the gas resolution.")
rows = []
for _, r in fam.sort_values("median").iterrows():
    if r.status == "tested":
        rows.append([fmt_fam(r.family), int(r.n), f"{r['median']:+.2f}", f"[{r.ci_low:+.2f}, {r.ci_high:+.2f}]", f"{r.W:.0f}", f"{r.p:.4f}", f"{r.p_holm:.4f}", r.decision])
    else:
        rows.append([fmt_fam(r.family), int(r.n), f"{r['median']:+.2f}", f"[{r.ci_low:+.2f}, {r.ci_high:+.2f}]", "—", "—", "—", "inconclusive by construction"])
table(["Family", "n", "Median Δ (cm⁻¹)", "95 % bootstrap CI of median", "W", "p", "p (Holm)", "Decision at α = 0.05"], rows,
      1, "Pre-Registered Wilcoxon Signed-Rank Test of a Zero Matrix−Gas Offset per Family",
      "Primary pairs. A family with fewer than six pairs (n < 6) was not tested; neither that nor a failure to reject would be "
      "evidence of a zero offset. For those two families the bootstrap interval is the range of their four and five offsets and "
      "covers less than 95 %. "
      "Families are ranges of the wavenumber scale named after the dominant motion: CH = carbon–hydrogen, CC = ring carbons, "
      "ip and oop = bending in and out of the molecule's plane, skeletal = the whole frame.")
figure("fig3_delta_vs_position.png", 3, "Offset of Every Pair Against Its Gas-Phase Position, by Species",
       "Hollow circles are naphthalene against the 245 °C Coblentz record (secondary column). "
       "The horizontal axis runs from high to low wavenumbers, as in Figure 1.")
para(f"Checks added after the result. None of what follows was pre-registered; the test above remains the registered analysis. "
     f"First, the matching rule: in {S['moved_pairs']} of the {n_prim} primary pairs a weaker matrix band lies nearer to the gas peak "
     f"than the most intense one, and these are the largest offsets of the overtone / combination region. Paired with the nearest "
     f"band instead, every tested family keeps a positive median ({V_NEAREST['median_low']:+.2f} to {V_NEAREST['median_high']:+.2f} cm⁻¹; "
     f"the nearest band gives the smallest possible offset by construction, so this variant is a lower bound, not a better pairing), "
     f"the pooled median is {V_NEAREST['median']:+.2f} cm⁻¹ with {V_NEAREST['above_zero']} of {V_NEAREST['n']} offsets above zero "
     f"(pooled p = {V_NEAREST['pooled_p']:.1e}), but the test rejects a zero offset in only {V_NEAREST['families_rejected']} of the "
     f"{V_NEAREST['families_tested']} families after the Holm correction (largest adjusted p = {V_NEAREST['p_holm_high']:.3f}). "
     f"Only three pairs of one family changed. The other families drop out because the correction ties the families together: "
     f"{WORDS[SEVEN['n_families']]} families have seven pairs, for which the smallest attainable p-value is {SEVEN['p_min']:.4f}, and their "
     f"adjusted p-value moves from {SEVEN['holm_registered']:.3f} to {SEVEN['holm_nearest']:.4f} once the overtone / combination "
     f"region no longer ranks among the strongest. "
     f"Second, doubtful gas peaks: the peak lists of the PAH records contain broad features of their own (wider than 200 cm⁻¹), and the "
     f"spectra were not inspected band by band. "
     f"As a precaution, with thresholds that are one choice among several, the {S['doubtful_pairs']} primary pairs whose gas peak lies "
     f"within 4 cm⁻¹ of a maximum of such a hump or is itself wider than 100 cm⁻¹ were set aside; that leaves the medians positive "
     f"({V_CLEAN['median_low']:+.2f} to {V_CLEAN['median_high']:+.2f} cm⁻¹) with {V_CLEAN['families_rejected']} of "
     f"{V_CLEAN['families_tested']} families rejecting; with both changes together {V_BOTH['families_rejected']} of "
     f"{V_BOTH['families_tested']} reject (pooled p = {V_BOTH['pooled_p']:.1e}). The sign of the offset and its pooled size are therefore "
     f"stable against these choices of pairing (pooled median {min(pooled_medians):+.2f} to {max(pooled_medians):+.2f} cm⁻¹ across the variants; "
     f"family medians from "
     f"{min(family_lows):+.2f} to {max(family_highs):+.2f} cm⁻¹), while a zero offset is rejected at α = 0.05 "
     f"under every variant in {WORDS[len(ALWAYS)]} of the {WORDS[n_tested]} families only. "
     f"Third, for naphthalene the position of "
     f"the cold, isolated molecule is known from rotationally resolved spectra for four bands (Chawananon et al., 2022). Against those "
     f"band origins the matrix positions lie {signed(min(matrix_shift))} to {signed(max(matrix_shift))} cm⁻¹ away, above the origin by more "
     f"than 1 cm⁻¹ on {n_raised} of the four bands and by more than 2 cm⁻¹ on {sum(v > 2 for v in matrix_shift)} (Table 2; the library's resolution "
     f"is 0.9 cm⁻¹): there the part of the argon is visible. The hot-gas positions of the primary "
     f"record lie below the origin on all four ({signed(min(gas_shift))} to {signed(max(gas_shift))} cm⁻¹), but on {n_within_cal} of them by "
     f"no more than the benzene difference above, and the second hot record disagrees with the first by up to {records_apart:.2f} cm⁻¹ on "
     f"these bands; over the {TWO['n']} bands paired with both, the primary record lies a median of "
     f"{abs(TWO['median_primary_minus_secondary']):.2f} cm⁻¹ below the secondary ({TWO['below_zero']} of {TWO['n']}). "
     f"The part of the heat can therefore not be read from these records. Fourth, below 2,000 cm⁻¹ the offset grows with the band position "
     f"under the pre-registered pairing (Spearman ρ = {POSITION['spearman']:.2f}, p = {POSITION['p']:.3f}, n = {POSITION['n']}) but not "
     f"with the nearest band (ρ = {POSITION['spearman_nearest']:.2f}, p = {POSITION['p_nearest']:.2f}); without the three pairs that the "
     f"two pairings treat differently it is weaker but present (ρ = {POSITION['spearman_without_moved']:.2f}, "
     f"p = {POSITION['p_without_moved']:.3f}, n = {POSITION['n_without_moved']}), so those three pairs make the trend look stronger "
     f"than it is, but do not create it. In Table 1 the low-frequency family has the lowest median of the families below 2,000 cm⁻¹ and the overtone / "
     f"combination region the highest; the five families between them have medians of {middle.min():+.2f} to {middle.max():+.2f} cm⁻¹ without a steady rise.")
table(["Band", "Origin (cm⁻¹)", "Matrix − origin", "Hot gas, primary − origin", "Hot gas, secondary − origin"],
      [[r["mode"], f"{r['origin']:.2f}", signed(r["matrix_minus_origin"]), signed(r["primary_gas_minus_origin"]), signed(r["secondary_gas_minus_origin"])]
       for r in ORIGINS],
      2, "Naphthalene: Matrix and Hot-Gas Positions Against Rotationally Resolved Band Origins",
      "Differences in cm⁻¹. Origins from Chawananon et al. (2022), Table 1. Primary is the record of the NIST/EPA vapour-phase collection, secondary the "
      "245 °C Coblentz record; a dash means the record has no paired peak there. Added after the result; not pre-registered.")

heading("Interpretation for a Non-Technical Audience")
para("Chemists measure the infrared \"fingerprint\" of a molecule in two very different ways. In one, the molecule is "
     "trapped in a block of frozen argon at about ten degrees above absolute zero; in the other, it is a hot vapour. "
     "The fingerprint lines should be almost the same, but not exactly: the frozen argon nudges "
     "them a little, and heat moves them as well. I asked a simple question with a rule written down in advance: "
     "when the same line is measured both ways, does it sit at the same place? For four molecules and about sixty "
     "lines, it does not. The frozen-argon lines sit consistently a little higher — by about three to six units on "
     "the wavenumber scale, less than one percent of a line's position — and the direction is the same in "
     "every group of lines that had enough data to judge. Checks made afterwards confirm the direction and the overall size. "
     "For the separate groups of lines the difference is firm in two of the six; in the other four it is likely, but too few lines "
     "or doubtful pairings leave it open. Part of the reason is known. In a hot molecule many slow "
     "vibrations are already in motion, which loosens its bonds a little and lowers its lines, some more than others: "
     "Joblin et al. (1995) measured a lowering of about 0.01 to 0.03 units per degree in hot naphthalene and pyrene "
     "vapour, depending on the line. For coronene-type molecules the lowering departs from a straight line only below roughly 200 K "
     "(Pech et al., 2002), so over a few hundred degrees it amounts to several units, "
     "a size comparable to what is found here. An independent measurement points the same way: for pyrene vapour at 570 K, "
     "recorded at a resolution of 1 cm⁻¹, Joblin et al. (1994) found every line below 1,700 cm⁻¹ lower than in a neon matrix at 4 K, "
     "by 1 to 8 units, and attributed the difference mostly to temperature. The argon atoms around a trapped molecule shift its lines too, by "
     "amounts that differ from line to line (Hudgins & Sandford, 1998). The offset is small, but it is larger than the accuracy my "
     "larger project aims for, so knowing it, and knowing that it is systematic rather than random, is what this "
     "analysis was for. For one molecule a finer yardstick exists: for four lines of naphthalene the position of the cold, free molecule "
     "has been measured very precisely (Chawananon et al., 2022). Against it the frozen-argon lines lie one to three and a half "
     "units higher on three of the four, so there the part of the argon can be seen. The hot-gas lines of the record used here lie "
     "lower on all four, but a second hot record of the same molecule disagrees with the first by as much, so these data cannot tell "
     "how much of the difference is due to the heat.")

heading("Limitations and Potential Bias")
para(f"Limitations of the dataset. The gas-phase records that could be paired are vapour-phase library spectra (two measured with a "
     f"gas-chromatograph infrared detector, two without a stated instrument) reported at a "
     "stated 8 cm⁻¹ resolution on a 4 cm⁻¹ grid, so an individual position is coarse even though the systematic offset "
     "is resolved; the quantity measured is the offset between the sources as they exist — a cold argon matrix against a hot "
     "vapour whose temperature the records do not state — and not the matrix shift at equal temperature; only four "
     "molecules carry the result; and the matrix library reports band lists rather than spectra, so its own centroid "
     "precision is not measurable here. The maximum of a band in a hot vapour is the top of an unresolved envelope of rotational and "
     "hot-band structure and need not coincide with the band's origin, so the centroid precision quoted in this report says how "
     "finely that maximum is located given the noise, not how accurately a band centre is known. In the C–H stretch region the library lists one band per "
     "molecule where spectra of cold molecules resolve many bands (Maltseva et al., 2015, 2016), so each of the four pairs there sets one "
     "library entry against one unresolved maximum. The lowering by heat is among the largest in the C–H stretch (Joblin et al., 1995; "
     "Pech et al., 2002), so the near-zero median of those four pairs is not what heat alone would give; it may reflect the pairing "
     "rather than the molecules. The library takes anthracene's bands "
     f"({int(by_species.loc['anthracene', 'count'])} of the {n_prim} pairs) from Hudgins and Allamandola (1995), and the dataset carries no "
     "temperature or resolution for them; 10 K and 0.9 cm⁻¹ are documented for the other three molecules (Hudgins & Sandford, 1998), "
     "so the pre-registration's '10 K' holds for anthracene only as far as that paper bears it out, which was not checked. "
     "The pre-registration and the dataset's own labels call all four primary gas records gas-chromatograph records with a hot light pipe; "
     "the records themselves state that instrument for pyrene and chrysene only. Matrix shifts "
     "of 0–15 cm⁻¹ relative to the gas phase are the published order of "
     "magnitude for these molecules (Hudgins & Sandford, 1998), the same order of size as the offsets found. Gas-phase "
     "measurements on cold, isolated molecules exist for the same four molecules: in the C–H stretch region for all four "
     "(Maltseva et al., 2015, 2016) and below 2,000 cm⁻¹ for naphthalene and anthracene only, at a bandwidth of about 1 % "
     "of the frequency (Lemmens et al., 2019); they were not part of this dataset. Pairing the matrix bands with those "
     "cold positions, under a rule fixed in advance, would remove most of the temperature difference and is the natural "
     "next analysis, within the limits of that coverage and resolution.")
para(f"Potential sources of bias. The matching rule pairs each gas peak with the most intense matrix band within "
     f"±20 cm⁻¹; where more than one candidate existed ({n_multi} of {n_prim} primary pairs) a different choice would "
     f"change that pair's offset, and the rule was fixed in advance precisely so that this choice could not be made with "
     f"the result in view. Only gas peaks strong enough to pass the noise threshold are paired, so weak bands are "
     f"under-represented, and the family labels are a frequency-range rule rather than a spectroscopic assignment, so a "
     f"band can sit in a neighbouring family. The four gas records come from one collection and the bands "
     f"of one molecule are not independent: an offset "
     f"belonging to a record would move all families together, so the six rejections are not six independent confirmations and the "
     f"pooled p-value overstates the evidence. At the level of molecules the result is four of four, which a sign test, added after the result, cannot call "
     f"significant (two-sided, p = 0.125). Finally, there is an interest to declare: my capstone's own "
     f"predictions will later be compared with laboratory measurements such as these, which is why the analysis was pre-registered "
     f"and why every constant is printed with the tables rather than chosen later.")
para("Use of AI assistance. All code and text of this module, this report included, were written with Claude "
     "(Anthropic), an AI assistant, under my direction. I typed none of the code by hand. What is mine: the question, the "
     "choice of the data, the decisions along the way, and the review of the code, the outputs and the text. Every number "
     "traces to a named script and commit, and the text was revised against the notebook's actual outputs.")

page_break()
heading("References")
REFS = [
 "Chawananon, S., Pirali, O., Goubet, M., & Asselin, P. (2022). Characterizing centrosymmetric two-ring PAHs using jet-cooled high "
 "resolution mid-infrared laser spectroscopy and anharmonic quantum chemical calculations. The Journal of Chemical Physics, 157(6), "
 "Article 064301. https://doi.org/10.1063/5.0096777",
 "Chu, P. M., Guenther, F. R., Rhoderick, G. C., & Lafferty, W. J. (1999). The NIST quantitative infrared database. Journal of Research of the National Institute of Standards and Technology, 104(1), 59–81. https://doi.org/10.6028/jres.104.004",
 "Danchev, V. (2022). Reproducible data science with Python: An open learning resource. Journal of Open Source Education, 5(56), Article 156. https://doi.org/10.21105/jose.00156",
 "Efron, B. (1979). Bootstrap methods: Another look at the jackknife. The Annals of Statistics, 7(1), 1–26. https://doi.org/10.1214/aos/1176344552",
 "Holm, S. (1979). A simple sequentially rejective multiple test procedure. Scandinavian Journal of Statistics, 6(2), 65–70. https://www.jstor.org/stable/4615733",
 "Hudgins, D. M., & Allamandola, L. J. (1995). Infrared spectroscopy of matrix-isolated polycyclic aromatic hydrocarbon cations. 3. The "
 "polyacenes anthracene, tetracene, and pentacene. The Journal of Physical Chemistry, 99(22), 8978–8986. https://doi.org/10.1021/j100022a007",
 "Hudgins, D. M., & Sandford, S. A. (1998). Infrared spectroscopy of matrix isolated polycyclic aromatic hydrocarbons. 1. PAHs containing two to four rings. The Journal of Physical Chemistry A, 102(2), 329–343. https://doi.org/10.1021/jp9834816",
 "Joblin, C., Boissel, P., Léger, A., d'Hendecourt, L., & Défourneau, D. (1995). Infrared spectroscopy of gas-phase PAH molecules. "
 "II. Role of the temperature. Astronomy and Astrophysics, 299, 835–846. https://ui.adsabs.harvard.edu/abs/1995A&A...299..835J",
 "Joblin, C., d'Hendecourt, L., Léger, A., & Défourneau, D. (1994). Infrared spectroscopy of gas-phase PAH molecules. "
 "I. Role of the physical environment. Astronomy and Astrophysics, 281, 923–936. https://ui.adsabs.harvard.edu/abs/1994A&A...281..923J",
 "Lemmens, A. K., Rap, D. B., Thunnissen, J. M. M., Mackie, C. J., Candian, A., Tielens, A. G. G. M., Rijs, A. M., & Buma, W. J. (2019). "
 "Anharmonicity in the mid-infrared spectra of polycyclic aromatic hydrocarbons: Molecular beam spectroscopy and calculations. Astronomy & "
 "Astrophysics, 628, Article A130. https://doi.org/10.1051/0004-6361/201935631",
 "Linstrom, P. (1997). NIST Chemistry WebBook, NIST Standard Reference Database 69 [Data set]. National Institute of Standards and Technology. https://doi.org/10.18434/T4D303",
 "Lusa, L., Proust-Lima, C., Schmidt, C. O., Lee, K. J., le Cessie, S., Baillie, M., Lawrence, F., & Huebner, M., on behalf of TG3 of the "
 "STRATOS Initiative. (2024). Initial data analysis for longitudinal studies to build a solid foundation for reproducible analysis. PLOS ONE, "
 "19(5), Article e0295726. https://doi.org/10.1371/journal.pone.0295726",
 "Maltseva, E., Petrignani, A., Candian, A., Mackie, C. J., Huang, X., Lee, T. J., Tielens, A. G. G. M., Oomens, J., & Buma, W. J. (2015). "
 "High-resolution IR absorption spectroscopy of polycyclic aromatic hydrocarbons: The realm of anharmonicity. The Astrophysical Journal, "
 "814(1), Article 23. https://doi.org/10.1088/0004-637X/814/1/23",
 "Maltseva, E., Petrignani, A., Candian, A., Mackie, C. J., Huang, X., Lee, T. J., Tielens, A. G. G. M., Oomens, J., & Buma, W. J. (2016). "
 "High-resolution IR absorption spectroscopy of polycyclic aromatic hydrocarbons in the 3 μm region: Role of periphery. The Astrophysical "
 "Journal, 831(1), Article 58. https://doi.org/10.3847/0004-637X/831/1/58",
 "Mattioda, A. L., Hudgins, D. M., Boersma, C., Bauschlicher, C. W., Jr., Ricca, A., Cami, J., Peeters, E., Sánchez de Armas, F., Puerta "
 "Saborido, G., & Allamandola, L. J. (2020). The NASA Ames PAH IR Spectroscopic Database: The laboratory spectra. The Astrophysical Journal "
 "Supplement Series, 251(2), Article 22. https://doi.org/10.3847/1538-4365/abc2c8",
 "Pech, C., Joblin, C., & Boissel, P. (2002). The profiles of the aromatic infrared bands explained with molecular carriers. "
 "Astronomy & Astrophysics, 388(2), 639–651. https://doi.org/10.1051/0004-6361:20020416",
 "Wilcoxon, F. (1945). Individual comparisons by ranking methods. Biometrics Bulletin, 1(6), 80–83. https://doi.org/10.2307/3001968",
]
for ref in REFS:
    p = doc.add_paragraph(); p.paragraph_format.first_line_indent = Inches(-0.5); p.paragraph_format.left_indent = Inches(0.5)
    p.add_run(ref)

summary_format.apply_template_format(doc, TEMPLATE_FORMAT)
doc.save(str(OUT_DOCX)); print("written", OUT_DOCX)

# ---------------- PDF via Word (COM through PowerShell)
ps = f'''$w = New-Object -ComObject Word.Application; $w.Visible = $false
$d = $w.Documents.Open("{OUT_DOCX}"); $d.SaveAs2("{OUT_DOCX.with_suffix('.pdf')}", 17); $d.Close(); $w.Quit()'''
r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, check=False)   # Word may be absent: reported, not fatal
print("pdf:", OUT_DOCX.with_suffix(".pdf").exists(), f"(powershell exit {r.returncode})", r.stderr[:300])
if OUT_DOCX.with_suffix(".pdf").exists():
    shutil.copyfile(OUT_DOCX.with_suffix(".pdf"), OUT_COPY)
    print("copy:", OUT_COPY.name)
