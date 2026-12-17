#!/usr/bin/env python
"""Builds module_summary.docx (the Machine Learning Analysis Report, under the one name the course gives it) in the Udacity APA 7 template
(Rubrics/APA7_template.docx) with the sections the Module 04 instructions prescribe, then converts it to
module_summary.pdf with Word (COM automation through PowerShell). Run:  python make_summary.py
Every number in the text is read from notebook/training_table.csv and notebook/model_results.json (written by
the executed notebook); citations are APA author-year and the References list contains exactly the sources cited."""
import json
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
OUT_DOCX = HERE / "module_summary.docx"

df = pd.read_csv(NB / "training_table.csv", dtype={"uid": str})
R = json.loads((NB / "model_results.json").read_text(encoding="utf-8"))
O = R["overall"]; D = R["diagnostics"]; best = R["best_by_recipe_rule"]
unc = pd.read_csv(NB / "uncertainty_layer.csv", index_col=0)
n_rows, n_cols = df.shape
n_mol = df.uid.nunique()
PF = R["per_family"]
GAIN = {fam: row["MAE zero"] - min(row["MAE family_mean"], row["MAE ridge"], row["MAE hgb"]) for fam, row in PF.items()}
GAIN_FAMILY = max(GAIN, key=GAIN.get)
N_TREES_WORSE = sum(row["MAE hgb"] > row["MAE zero"] for row in PF.values())
WORDS = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven"}
TEST = df[df.ladder.notna() & (df.ladder != "")]
N_TEST = TEST.uid.nunique()
CHARGES = df.groupby("uid").charge.first()
ENTRIES = df.groupby("uid")[["species_name", "charge"]].first()
# Matched by name, which is a lower bound: the database names some ions differently from their neutral molecule.
CHARGE_STATES = ENTRIES.groupby("species_name").charge.nunique()
N_MULTI = int((CHARGE_STATES > 1).sum())
N_SHARED = int(ENTRIES.species_name.map(CHARGE_STATES).gt(1).sum())
SHARE_OF_POSITION = O["zero"]["MAE"] / df.nu_lab_cm.median()      # the typical error against a typical line's position
if O["zero"]["MAE"] - O[best]["MAE"] >= 0.1 or SHARE_OF_POSITION >= 0.01:
    raise SystemExit("the report's sentences on the size of the error no longer match the results")
if set(CHARGES.unique()) != {-1, 0, 1} or (df.n_c.min(), df.n_c.max()) != (10, 50):
    raise SystemExit("the report's sentence on charges and sizes no longer matches the table")
NAMES = {"zero": "zero model (library as published)", "family_mean": "per-family constant", "ridge": "ridge regression", "hgb": "gradient-boosted trees"}

doc, TEMPLATE_FORMAT = summary_format.open_template(TEMPLATE)

def para(text="", bold=False, center=False, italic=False, size=None, indent_first=True):
    p = doc.add_paragraph()
    if center: p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if not indent_first: p.paragraph_format.first_line_indent = Pt(0)
    r = p.add_run(text); r.bold = bold; r.italic = italic
    if size: r.font.size = Pt(size)
    return p

def heading(text):
    p = doc.add_paragraph(); p.paragraph_format.first_line_indent = Pt(0); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(text); r.bold = True
    return p

def page_break():
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

def figure(name, number, title, note="", width=6.0):
    summary_format.add_figure(doc, FIG / name, summary_format.Caption(number, title, note), width_inches=width)


def table(header, rows, number, title, note=""):
    summary_format.add_table(doc, header, rows, summary_format.Caption(number, title, note))


TITLE = "Can a Model Learn the Error of Scaled-Harmonic DFT? A Leave-One-Molecule-Out Regression on Paired Computed and Laboratory PAH Bands"

for _ in range(6): para(indent_first=False)
para(TITLE, bold=True, center=True, indent_first=False)
para(indent_first=False)
para("Frederic Petrignani", center=True, indent_first=False)
para("Udacity AI Mastery Capstone", center=True, indent_first=False)
para("Module 04 — Applied Machine Learning: Model Design, Training, and Performance Evaluation", center=True, indent_first=False)
para("Machine Learning Analysis Report", center=True, indent_first=False)
para("12 September 2026, revised 13 December 2026", center=True, indent_first=False)
page_break()
para(TITLE, bold=True, center=True, indent_first=False)

heading("Overview")
para("I addressed a supervised regression problem: predicting, for each infrared band of a polycyclic aromatic hydrocarbon "
     "(PAH), the error that NASA's library of computed spectra makes against the laboratory band position, from descriptors of "
     f"the band and the molecule alone. The dataset is a table of {n_rows:,} paired bands that I derived from two public libraries of the NASA "
     "Ames PAH IR Spectroscopic Database: the computed library version 4.00 "
     "(https://www.astrochemistry.org/pahdb/theoretical/4.00; Ricca et al., 2026) and the experimental, argon-matrix "
     "library version 3.10 (https://www.astrochemistry.org/pahdb/experimental/3.10; Mattioda et al., 2020). I trained "
     "a per-family constant, a ridge regression and a gradient-boosted tree ensemble under a recipe fixed before the first run, and "
     "judged each on molecules it had not seen. None of them learned the error: the best model under the recipe lowers the mean absolute "
     f"error from {O['zero']['MAE']:.2f} to {O[best]['MAE']:.2f} cm⁻¹, so the line my larger capstone project has to beat is, in effect, "
     "the library as published.")
heading("For Readers Without Chemistry")
para("A molecule absorbs infrared light at particular frequencies. Each is called a band, and its position is given in the unit cm⁻¹. NASA's "
     "library computes these positions and multiplies them by a fixed number slightly below one, a scale factor, to bring them closer to "
     "measurements. This report asks whether a machine-learning model can predict the error that remains, band by band, from simple facts about "
     "the band and the molecule. The library's calculation is of the kind called density functional theory (DFT), and it treats each vibration as an "
     "ideal spring (the harmonic approximation), which is why a scale factor is needed at all. The laboratory positions were measured on molecules "
     "frozen into solid argon (an argon matrix), which shifts them slightly from those of free molecules in a "
     "gas. Each model is judged on molecules it never saw, by how far its corrected positions still lie from the "
     "laboratory ones. The zero model predicts no correction at all: it is the library as published, and the line the other models have to "
     "beat. A one-page glossary accompanies the modules (https://github.com/thebreadishard/udacity-capstone-plan/blob/master/plans/05_delta-probed-ir-pipeline/modules/GLOSSARY.md).")

heading("Dataset Description")
para(f"Each row pairs one laboratory band with the computed band of the same molecule that the fixed join rule assigns "
     f"to it (nearest free computed band with intensity of at least 1 km/mol within ±30 cm⁻¹, laboratory bands taken in "
     f"descending intensity, one-to-one). The table has {n_rows:,} rows and {n_cols} columns for {n_mol} database entries "
     f"(an entry is one molecule in one charge state; at least {N_MULTI} molecules occur in more than one) of "
     f"{df.n_c.min()} to {df.n_c.max()} carbon atoms, neutral, cationic and anionic. The target is y = ν(lab) − ν(scaled), in cm⁻¹; its mean is "
     f"{df.y_cm.mean():+.2f}, its standard deviation {df.y_cm.std():.2f}, and the mean absolute error of the uncorrected "
     f"library is {O['zero']['MAE']:.2f} cm⁻¹. Features per band are the unscaled harmonic frequency, the logarithm of "
     f"the computed intensity, the relative intensity within the molecule, the stored scale-factor region and a "
     f"frequency-range family label; per molecule the carbon and hydrogen counts, the charge, a nitrogen flag and four "
     f"hydrogen-adjacency counts. No laboratory quantity is a feature. The table is derived from public measured and "
     f"computed science data, is not AI-generated, and is not the dataset of Project 1 (my Module 02: the computed library's entries, "
     f"nothing from the laboratory) or of Project 2 (my Module 03: laboratory bands, without a computed counterpart of any band): a row "
     f"here is a matched pair of one computed and one laboratory band, and the target, their difference, is in neither earlier table.")

heading("Modeling Approach")
para("Preparation. The features and the target have no missing values (two descriptive columns that no model uses have gaps: the test-molecule "
     "label and, for a quarter of the rows, the source paper). The two categorical columns (family, scale-factor region) are one-hot "
     "encoded; the numeric features are standardised for the ridge model, whose penalty depends on feature scale, and "
     "passed through unchanged to the tree ensemble, which is invariant to monotone rescaling. The molecule identifier is "
     "kept as the grouping variable for the split and never used as a feature.")
para("Model selection. Four models were fixed in advance. The zero model predicts no correction and is the reference: "
     "it is the library as published. The per-family constant predicts each family's mean error in the training fold, the "
     "simplest recalibration of the scale factors. Ridge regression (Hoerl & Kennard, 1970) is the transparent linear baseline. "
     "Gradient-boosted trees (Friedman, 2001), in scikit-learn's histogram implementation (Pedregosa et al., 2011) with library "
     "defaults, can represent "
     "interactions between size, family and intensity that a linear model cannot. No hyper-parameter search was run: the "
     "recipe set the tuning budget to zero so that the baseline is reproducible from the defaults, with the random seed 0. "
     "The approach follows the machine-learning correction of DFT scale factors published by Bos et al. (2025), implemented "
     "independently on the public library's own frequencies.")
para("Evaluation. Bands of one molecule share that molecule's systematic error, so a random split of bands would place "
     "a molecule on both sides and reward memorising it; grouped cross-validation, holding out whole clusters, is the "
     "appropriate design when observations are structured in this way (Roberts et al., 2017). I therefore used "
     f"leave-one-molecule-out: {n_mol} folds, one per database entry, each predicted by models that never saw any of its bands. The "
     "primary metric is the mean absolute error (MAE) of the corrected position against the laboratory band, because the "
     "larger project compares positions band by band and the MAE is the plain average of the size of those errors (Willmott & Matsuura, 2005); "
     "the root-mean-square error, the coefficient of determination R² and "
     "the share of bands within 5 cm⁻¹ are reported beside it. The models assume that the descriptors carry information "
     "about the error, that pairs within a fold are exchangeable, and, for ridge, that the relation is additive in the "
     "features.")

heading("Results")
para(f"No model learns the error (Table 1). The best held-out MAE, {O[best]['MAE']:.2f} cm⁻¹ for the {NAMES[best]}, "
     f"improves on the uncorrected library's {O['zero']['MAE']:.2f} by less than a tenth of a wavenumber; R² is at most "
     f"{max(O[k]['R2'] for k in O):.3f}, and the share of bands within 5 cm⁻¹ moves from {O['zero']['within_5']:.1%} to "
     f"{O[best]['within_5']:.1%}. Figure 1 shows the residual distributions of the library and of the tree model lying on top of each other, with the same "
     f"heavy tails; Figure 2 shows that the largest gain of any model in any family is {GAIN[GAIN_FAMILY]:.1f} cm⁻¹ "
     f"({GAIN_FAMILY.split(' (')[0]}) and that the tree model is slightly worse than no correction at all in {WORDS[N_TREES_WORSE]} of the "
     f"{WORDS[len(PF)]} families; Figure 3 shows the predicted error hardly varying with the "
     f"actual one. Two diagnostics locate the cause. An instance-level five-fold split, which lets a molecule sit on both "
     f"sides, gives the trees an MAE of {D['hgb_mae_instance_5fold']:.2f} cm⁻¹ — no better — so the failure is not a "
     f"consequence of the strict split. And the error decomposes into a per-molecule offset with a standard deviation of "
     f"{D['sd_molecule_mean_offset']:.2f} cm⁻¹ and band-to-band scatter within a molecule with a standard deviation of "
     f"{D['mean_within_molecule_sd']:.2f} cm⁻¹: what a molecule-level descriptor could predict is small, and the "
     f"band-level descriptors do not predict the rest. Restricting to the {D['n_strong']} strong laboratory bands changes "
     f"the picture only in level (MAE {D['mae_zero_strong']:.2f} uncorrected, {D['mae_hgb_strong']:.2f} with trees). "
     f"By the recipe's rule (lowest held-out MAE) the chosen model is the {NAMES[best]}; it differs from the library as published by "
     f"{O['zero']['MAE'] - O[best]['MAE']:.2f} cm⁻¹, so the line to beat is in effect the library itself. Its errors are spread widely: "
     f"68 % of held-out absolute residuals lie within {unc.loc['all families', 'q68']:.1f} cm⁻¹ and 95 % "
     f"within {unc.loc['all families', 'q95']:.1f} cm⁻¹.")
rows = [[NAMES[k], f"{O[k]['MAE']:.2f}", f"{O[k]['RMSE']:.2f}", f"{O[k]['R2']:.3f}", f"{O[k]['within_5']:.1%}"]
        for k in ["zero", "family_mean", "ridge", "hgb"]]
table(["Model", "MAE (cm⁻¹)", "RMSE (cm⁻¹)", "R²", "Within 5 cm⁻¹"], rows, 1, "Held-Out Performance per Model",
      f"Leave-one-molecule-out over {n_mol} database entries and {n_rows:,} pairs.")
figure("fig1_residuals.png", 1, "Residual of the Corrected Band Position Against the Laboratory Band",
       "The uncorrected library against gradient-boosted trees, held out.")
figure("fig2_mae_by_family.png", 2, "Held-Out MAE per Band Family for the Four Models")
figure("fig3_pred_vs_actual.png", 3, "Predicted Against Actual Error for Gradient-Boosted Trees", "Held-out predictions.", width=4.6)
F = R["followup_2026-10-03_early_stopping"]
if F["folds_best_within_10pct_of_cap"] != 0:
    raise SystemExit("the report says no fold stopped near the iteration cap; the results say otherwise")
if best != "ridge":
    raise SystemExit("the follow-up paragraph compares the trees with ridge as the chosen model; the results choose another")
para(f"Follow-up of 3 October 2026. After the first run my capstone adopted a rule for every model it trains (27 September 2026): part of "
     f"the training data is set aside for validation, training stops when the validation score no longer improves, and the best iteration "
     f"is recorded. Under that rule the tree model was rerun with early stopping "
     f"(validation fraction 0.1, patience 10 iterations) in the same leave-one-molecule-out loop; the numbers of Table 1 stand as "
     f"run. Result: MAE {F['overall']['MAE']:.2f} cm⁻¹, RMSE {F['overall']['RMSE']:.2f}, R² {F['overall']['R2']:.3f}, "
     f"{F['overall']['within_5']:.1%} of bands within 5 cm⁻¹, with a median best iteration of {F['best_iter_median']:.0f} of 100 "
     f"and no fold within 10 % of the cap. The trees stop over-fitting and land {abs(F['overall']['MAE'] - O['ridge']['MAE']):.2f} cm⁻¹ "
     f"{'below' if F['overall']['MAE'] < O['ridge']['MAE'] else 'above'} the ridge model and {abs(O['zero']['MAE'] - F['overall']['MAE']):.2f} cm⁻¹ from "
     f"the uncorrected library, with R² still near zero, so the conclusion does not change. The chosen model stays the ridge: the two differ by less than "
     f"the noise of the comparison and ridge is the simpler model (my decision of 4 October 2026).")

heading("Interpretation for a Non-Technical Audience")
para("Computers can predict where a molecule's infrared \"fingerprint\" lines fall, but the predictions are a little "
     "off, and chemists routinely multiply them by a correction factor to bring them closer to what is measured. I asked "
     "whether a computer program could learn a smarter correction: given simple facts about a line and its molecule, can "
     "it guess how far off the prediction is for that particular line? The answer, tested fairly by always hiding the "
     "molecule being judged, is no. The learned corrections were no better than the plain correction factors already "
     "built into the library, and the reason is visible in the data: the remaining errors do not follow the size of the "
     "molecule or the type of line in any pattern the program could find. For my larger project this is useful rather "
     f"than disappointing. It sets the line that the project's own method has to beat: the library itself, with a typical error of about "
     f"{O['zero']['MAE']:.1f} cm⁻¹, which is less than one percent of a typical line's position. And it shows that simple facts about a line and its "
     "molecule are not enough to do better, which is why my project computes the physics the library leaves out instead of fitting "
     "around it. The next module of the capstone takes that route. Its network does not learn the mismatch with the laboratory; it "
     "learns the difference between two quantum-chemical calculations of the same molecule, a target that holds no measurement "
     "conditions and no wrongly paired lines. In that module's main run of 23 September 2026 both calculations were inexpensive ones, "
     "standing in for the cheap-against-accurate difference the capstone is after, and the part of their difference that shifts the "
     "lines was learned (the couplings between vibrations were not, in that run). On 20 molecules the network had not seen, for example, "
     "the unpredicted part of the ring vibrations' shift fell from about 20 to about 5 cm⁻¹ (Module 05 of this capstone; the yardstick "
     "there is another calculation, not the laboratory, so these numbers are not to be set beside the ones above).")

heading("Limitations and Potential Bias")
para(f"Limitations. The pairing of laboratory and computed bands is itself a model: a fixed nearest-neighbour rule within "
     f"a window. About {D['share_abs_y_gt_15']:.0%} of pairs have an error above 15 cm⁻¹, larger than the published scale "
     f"of scaled-DFT-versus-matrix mismatch for these molecules (typically within 5, at worst about 15 cm⁻¹; Hudgins & "
     f"Sandford, 1998), so a fraction of the pairs are probably mis-assigned; such pairs inflate every model's error "
     f"equally and cap the attainable R². The laboratory side is argon-matrix data, not gas phase, so the learned "
     f"correction, had there been one, would have been a matrix-calibrated one. Only {n_mol} database entries of at most {df.n_c.max()} "
     f"carbon atoms are available, and the {WORDS[N_TEST]} test molecules of the larger project are among them. Holding a molecule out does "
     f"not hold out its ions: at least {N_SHARED} of the {n_mol} entries are a molecule that the table also holds in another charge state (counted by "
     f"name; the database names some ions differently, so the true number is higher), and that other entry "
     f"stays in the training folds; this favours the models, and they still learned nothing. The metrics are "
     f"averages over bands of unequal reliability, weak and strong alike.")
para("Bias and responsible use. The dataset over-represents the molecules that laboratory groups chose to measure — "
     "mostly compact, neutral or singly charged PAHs of 10 to 50 carbons — and any model trained on it would carry that "
     "selection into predictions for larger or differently shaped molecules — a sampling bias in the sense of Mehrabi et al. "
     "(2021). A second risk is specific to my project: "
     "this baseline is what my own method will be compared with, so I had an interest in a weak baseline. The step "
     "taken against that interest was to fix the recipe — target, join, features, models, split, metrics, zero tuning "
     "and the rule for choosing the baseline column — in a note committed to version control before the first training "
     "run, and to report the diagnostics that would have exposed a split artefact. A stricter pairing rule is a plausible "
     "improvement, and it will be decided on its own merits before its effect on the model ranking is looked at.")
para("Use of AI assistance. All code and text of this module, this report included, were written with Claude "
     "(Anthropic), an AI assistant, under my direction. I typed none of the code by hand. What is mine: the question, the "
     "choice of the data, the decisions along the way, and the review of the code, the outputs and the text. Every number "
     "traces to a named script and commit, and the text was revised against the notebook's actual outputs.")

page_break()
heading("References")
REFS = [
 "Bos, R., King, M., Calangian, A. J., Davin, K. A., McCraley, S., Putnam, R. A., Manjarrés, J., & Stoneburner, S. J. (2025). Ethereal AI: Infrared spectra of polycyclic aromatic hydrocarbons with machine learning DFT scaling factors. ACS Omega, 10(50), 62282–62290. https://doi.org/10.1021/acsomega.5c10225",
 "Friedman, J. H. (2001). Greedy function approximation: A gradient boosting machine. The Annals of Statistics, 29(5), 1189–1232. https://doi.org/10.1214/aos/1013203451",
 "Hoerl, A. E., & Kennard, R. W. (1970). Ridge regression: Biased estimation for nonorthogonal problems. Technometrics, 12(1), 55–67. https://doi.org/10.1080/00401706.1970.10488634",
 "Hudgins, D. M., & Sandford, S. A. (1998). Infrared spectroscopy of matrix isolated polycyclic aromatic hydrocarbons. 1. PAHs containing two to four rings. The Journal of Physical Chemistry A, 102(2), 329–343. https://doi.org/10.1021/jp9834816",
 "Mattioda, A. L., Hudgins, D. M., Boersma, C., Bauschlicher, C. W., Jr., Ricca, A., Cami, J., Peeters, E., Sánchez de Armas, F., Puerta Saborido, G., & Allamandola, L. J. (2020). The NASA Ames PAH IR Spectroscopic Database: The laboratory spectra. The Astrophysical Journal Supplement Series, 251(2), 22. https://doi.org/10.3847/1538-4365/abc2c8",
 "Mehrabi, N., Morstatter, F., Saxena, N., Lerman, K., & Galstyan, A. (2021). A survey on bias and fairness in machine learning. ACM Computing Surveys, 54(6), Article 115. https://doi.org/10.1145/3457607",
 "Pedregosa, F., Varoquaux, G., Gramfort, A., Michel, V., Thirion, B., Grisel, O., Blondel, M., Prettenhofer, P., "
 "Weiss, R., Dubourg, V., Vanderplas, J., Passos, A., Cournapeau, D., Brucher, M., Perrot, M., & Duchesnay, É. (2011). "
 "Scikit-learn: Machine learning in Python. "
 "Journal of Machine Learning Research, 12, 2825–2830. https://jmlr.org/papers/v12/pedregosa11a.html",
 "Ricca, A., Boersma, C., Maragkoudakis, A., Roser, J. E., Shannon, M. J., Allamandola, L. J., & Bauschlicher, C. W., Jr. (2026). The NASA Ames PAH IR Spectroscopic Database: Computational version 4.00, software tools, website, and documentation. The Astrophysical Journal Supplement Series, 282(1), 7. https://doi.org/10.3847/1538-4365/ae1c38",
 "Roberts, D. R., Bahn, V., Ciuti, S., Boyce, M. S., Elith, J., Guillera-Arroita, G., Hauenstein, S., Lahoz-Monfort, J. J., Schröder, B., Thuiller, W., Warton, D. I., Wintle, B. A., Hartig, F., & Dormann, C. F. (2017). Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure. Ecography, 40(8), 913–929. https://doi.org/10.1111/ecog.02881",
 "Willmott, C. J., & Matsuura, K. (2005). Advantages of the mean absolute error (MAE) over the root mean square error (RMSE) in assessing average model performance. Climate Research, 30(1), 79–82. https://doi.org/10.3354/cr030079",
]
for ref in REFS:
    p = doc.add_paragraph(); p.paragraph_format.first_line_indent = Inches(-0.5); p.paragraph_format.left_indent = Inches(0.5)
    p.add_run(ref)

summary_format.apply_template_format(doc, TEMPLATE_FORMAT)
doc.save(str(OUT_DOCX)); print("written", OUT_DOCX)
ps = f'''$w = New-Object -ComObject Word.Application; $w.Visible = $false
$d = $w.Documents.Open("{OUT_DOCX}"); $d.SaveAs2("{OUT_DOCX.with_suffix('.pdf')}", 17); $d.Close(); $w.Quit()'''
r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, check=False)   # Word may be absent: reported, not fatal
print("pdf:", OUT_DOCX.with_suffix(".pdf").exists(), f"(powershell exit {r.returncode})", r.stderr[:300])
