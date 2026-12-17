#!/usr/bin/env python
"""Writes and executes the Module 04 notebook `modeling.ipynb` from source cells kept here. Run:  python make_notebook.py
Structure follows the Udacity "Applied Machine Learning" rubric (Rubrics/04): Load and inspect, Preparation and
preprocessing, Model selection and training, Evaluation (metrics, tables, figures), Summary. The models, features,
split and metrics are those of ../RECIPE.md (2026-09-12), written before this notebook first ran."""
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

md("""# Module 04 — can a model learn the error of NASA's computed infrared band positions?

**Author:** Frederic Petrignani

**Problem type: supervised regression.** Each row of the dataset pairs one infrared band measured in the laboratory with the band that NASA's library
computes for the same molecule. The target is the library's error for that band, y = ν(laboratory) − ν(library), in cm⁻¹. A model that predicted y
would correct the library, and the corrected library would be the fairest thing to compare my capstone's own method with. So that I could not shape
that comparison afterwards, the recipe — target, pairing rule, features, four models, the way of holding molecules out, the metrics, no tuning, random
seed 0 — was written down in `RECIPE.md` (in the repository's root) and committed before this notebook first ran.

**The dataset** is `training_table.csv`: 2,477 pairs for 83 database entries (an entry is one molecule in one charge state; at least 25 molecules
occur in more than one), derived from
two public libraries of the NASA Ames PAH IR Spectroscopic Database (computed library version 4.00, laboratory library version 3.10). It is not
AI-generated. The README says where it comes from and how it differs from the datasets of my two earlier capstone projects.

Sections: **Load and inspect · Preparation and preprocessing · Model selection and training · Evaluation · Follow-up with early stopping · Summary**.""")

md("""*Reading this without chemistry.* A molecule absorbs infrared light at particular frequencies; each is called a *band*, and its *position* is
given in the unit cm⁻¹. NASA's library computes these positions and multiplies them by a fixed number slightly below one, a *scale factor*, to bring
them closer to measurements. The target y of every row is how far that adjusted computed position still lies from the position measured in the
laboratory, where the molecules were frozen into solid argon. A model that predicted y from simple facts about the band and its molecule would correct
the library at no cost. Every model is judged on molecules it never saw, by the mean absolute error of its corrected positions in cm⁻¹. The *zero
model* predicts no correction at all: it is the library as published, and the line every other model has to beat. Terms:
[glossary](https://github.com/thebreadishard/udacity-capstone-plan/blob/master/plans/05_delta-probed-ir-pipeline/modules/GLOSSARY.md).""")
md("## Load and inspect the dataset")
code("""# Load the table and show its first rows.
from pathlib import Path
import json
import numpy as np, pandas as pd
import sklearn
from sklearn.model_selection import LeaveOneGroupOut, KFold
from sklearn.linear_model import Ridge
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import make_pipeline
%matplotlib inline
import matplotlib.pyplot as plt
pd.set_option("display.width", 170); pd.set_option("display.max_columns", 40)
DATA = Path("training_table.csv"); FIG = Path("figures"); FIG.mkdir(exist_ok=True)
df = pd.read_csv(DATA, dtype={"uid": str})
print("scikit-learn", sklearn.__version__, "| pandas", pd.__version__, "| dataset:", df.shape)
df.head()""")
md("""*Key to the table.* One row is one pair of a laboratory band and a computed band of the same molecule.

- **The molecule:** `uid` (the database's number for it), `species_name`, `formula`, `charge`, `n_c` and `n_h` (carbon and hydrogen atoms), `has_n` (1
  if it contains nitrogen), `n_solo`, `n_duo`, `n_trio`, `n_quartet` (hydrogen atoms counted by how many sit next to each other on one ring: alone, in
  twos, threes or fours), `point_group` (its symmetry class), `ladder` (filled in for the six molecules my capstone uses as its test molecules) and
  `lab_doi` (the paper the measurement comes from).
- **The laboratory band:** `nu_lab_cm` (measured position) and `rel_int_lab` (its strength relative to the molecule's strongest band).
- **The computed band:** `nu_scaled_cm` (the library's position), `nu_unscaled_cm` (the position before the scale factor), `scale` and `scale_region`
  (the factor and which of the library's three frequency regions it belongs to), `intensity_km_mol`, `log10_intensity`, `rel_int_comp` (strength, its
  logarithm, and strength relative to the molecule's strongest computed band), `irrep` (the symmetry label of the vibration; not used as a feature)
  and `family` (the kind of vibration, by frequency range).
- **The pair:** `pair_id`, `n_candidates` (how many computed bands lay within the pairing window) and the target `y_cm`.""")
code("""# Column types, missing values, pairs per entry and the spread of the target.
print(df.dtypes.to_string()); print()
print("missing values per column:", df.isna().sum()[df.isna().sum() > 0].to_dict() or "none")
states = df.groupby("uid")[["species_name", "charge"]].first().groupby("species_name").charge.nunique()
print("molecule names:", len(states), "| names that occur in more than one charge state:", int((states > 1).sum()),
      "(a lower bound: the database names some ions differently from their neutral molecule)")
per_entry = df.uid.value_counts()
print("entries (a molecule in one charge state):", df.uid.nunique(),
      "| pairs per entry: min", per_entry.min(), "median", int(per_entry.median()), "max", per_entry.max())
print("target y (cm^-1): mean %.2f, median %.2f, SD %.2f, |y| > 15: %.1f %%" % (df.y_cm.mean(), df.y_cm.median(), df.y_cm.std(), 100 * (df.y_cm.abs() > 15).mean()))
print("pairs whose laboratory band had more than one computed candidate within the window:", int((df.n_candidates > 1).sum()), "of", len(df))""")
md("""*Data quality notes.* The features and the target have no missing values: every row is a matched pair with all descriptors from the
PAHdb record. Two descriptive columns that no model uses have gaps: `ladder` is filled in only for the six test molecules, and `lab_doi` is
empty for 628 rows whose database record names no paper. Two issues are visible before modelling. First, the target has heavy tails — about one pair
in nine has |y| above 15 cm⁻¹, larger than the published order of scaled-DFT-versus-matrix mismatch (typically within 5, worst about 15 cm⁻¹; Hudgins
& Sandford, 1998), so some pairs are probably mis-assignments of the fixed join rule rather than true errors. Second, most laboratory bands had
several computed candidates within the ±30 cm⁻¹ window; the rule takes the nearest free one, which is a choice the data cannot verify. Both are
limitations of the dataset, declared here and kept as they are: the recipe forbids tuning the join after seeing the result.""")

md("""## Preparation and preprocessing

The features are those the recipe names: per band the unscaled harmonic frequency, log₁₀ intensity, relative intensity within the molecule, the stored
scale-factor region (categorical) and the frequency-range family (categorical); per molecule the carbon and hydrogen counts, charge, a nitrogen flag
and the four hydrogen-adjacency counts. No laboratory quantity is a feature. Numeric features are standardised for the ridge model (its penalty is
scale-dependent) and passed through unchanged to the tree model (which is scale-invariant); the two categorical columns are one-hot encoded for both.
The evaluation groups are the molecules (PAHdb `uid`), so that no molecule appears on both sides of a split.""")
code("""# The features, the target, the groups (database entries) and the two preprocessing pipelines.
NUM = ["nu_unscaled_cm", "log10_intensity", "rel_int_comp", "n_c", "n_h", "charge", "has_n", "n_solo", "n_duo", "n_trio", "n_quartet"]
CAT = ["family", "scale_region"]
X = df[NUM + CAT].copy(); X["scale_region"] = X["scale_region"].astype(str)
y = df["y_cm"].to_numpy(); groups = df["uid"].to_numpy()
pre_scaled = ColumnTransformer([("num", StandardScaler(), NUM), ("cat", OneHotEncoder(handle_unknown="ignore"), CAT)])
pre_trees = ColumnTransformer([("num", "passthrough", NUM), ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CAT)])
print("feature matrix:", X.shape, "| numeric:", len(NUM), "| categorical:", CAT, "->", int(X.family.nunique() + X.scale_region.nunique()), "one-hot columns")
print("groups (database entries):", len(np.unique(groups)))
X.describe().round(2).T.head(12)""")

md("""## Model selection and training

Four models, as the recipe names them, all trained inside a leave-one-molecule-out loop (83 folds, one per database entry: each entry is predicted by
a model that never saw any of its bands; an ion of the same molecule, where the table holds one, is another entry and stays in the training data):

0. **zero model** — predict y = 0, that is, the library as published (the line the other three have to beat);
1. **per-family constant** — the training fold's mean error per family (the simplest recalibration of the scale factors);
2. **ridge regression** (α = 1) on the standardised features — a linear model, chosen as the transparent baseline;
3. **gradient-boosted trees** (`HistGradientBoostingRegressor`, library defaults, `random_state=0`) — a non-linear model able to use interactions between size, family and intensity (Friedman, 2001).

No hyper-parameter search is run: the recipe sets the tuning budget to zero. The leave-one-molecule-out split is the grouped cross-validation
appropriate when rows are clustered — here, bands within a molecule share that molecule's systematic error (Roberts et al., 2017).""")
code("""# Train every model once per fold; each fold holds out one database entry.
def make_models():
    \"\"\"Fresh, unfitted model pipelines for one fold (RECIPE §Models; defaults, seed 0).\"\"\"
    return {"ridge": make_pipeline(pre_scaled, Ridge(alpha=1.0)),
            "hgb": make_pipeline(pre_trees, HistGradientBoostingRegressor(random_state=0))}

pred = {k: np.zeros(len(df)) for k in ["zero", "family_mean", "ridge", "hgb"]}
logo = LeaveOneGroupOut()
for fold, (tr, te) in enumerate(logo.split(X, y, groups)):
    fam_mean = df.iloc[tr].groupby("family")["y_cm"].mean()
    pred["family_mean"][te] = df.iloc[te]["family"].map(fam_mean).fillna(y[tr].mean()).to_numpy()
    for name, model in make_models().items():
        model.fit(X.iloc[tr], y[tr])                     # training happens here, once per fold and model
        pred[name][te] = model.predict(X.iloc[te])
print("trained %d folds x 2 fitted models (+ 2 analytic models); held-out predictions for every one of %d pairs" % (logo.get_n_splits(groups=groups), len(df)))""")

md("""## Evaluation

The metrics are those of the recipe: the mean absolute error (MAE, the primary one, because my capstone compares positions band by band),
root-mean-square error, R² of the predicted against the actual error, and the share of bands whose corrected position lies within 5 cm⁻¹ of the
laboratory band; overall and per family, for all four models side by side.""")
code("""# Held-out metrics per model, overall and per band family.
def metrics(p):
    \"\"\"MAE, RMSE, R² and the share within 5 cm⁻¹ of the predicted corrections p against the observed errors y.\"\"\"
    r = y - p
    return dict(MAE=np.abs(r).mean(), RMSE=np.sqrt((r ** 2).mean()), R2=1 - (r ** 2).sum() / ((y - y.mean()) ** 2).sum(), within_5=(np.abs(r) <= 5).mean())
overall = pd.DataFrame({k: metrics(p) for k, p in pred.items()}).T
print(overall.round(3))
for k, p in pred.items(): df["res_" + k] = y - p
per_family = df.groupby("family")[[f"res_{k}" for k in pred]].agg(lambda s: np.abs(s).mean()).round(2)
per_family.columns = [c.replace("res_", "MAE ") for c in per_family.columns]; per_family["n"] = df.family.value_counts()
print(); print(per_family)
gain = per_family["MAE zero"].to_numpy()[:, None] - per_family[["MAE family_mean", "MAE ridge", "MAE hgb"]].to_numpy()
print(); print("largest gain of any model in any family: %.2f cm^-1 | families in which the trees are worse than the zero model: %d of %d"
               % (gain.max(), (per_family["MAE hgb"] > per_family["MAE zero"]).sum(), len(per_family)))
best = overall["MAE"].idxmin()
print(f"\\nRule of the recipe (lowest held-out MAE): {best}  ({overall.loc[best, 'MAE']:.3f} vs zero model {overall.loc['zero', 'MAE']:.3f} cm^-1)")""")
code("""# Figure 1: residuals of the library as published and of the tree model.
fig, ax = plt.subplots(figsize=(9.5, 4.2))
bins = np.arange(-30, 30.5, 1.0)
ax.hist(df.res_zero, bins=bins, alpha=0.55, color="steelblue", label=f"zero model (the library as published), MAE {overall.loc['zero','MAE']:.2f}")
ax.hist(df.res_hgb, bins=bins, alpha=0.55, color="darkorange", label=f"gradient-boosted trees, held out, MAE {overall.loc['hgb','MAE']:.2f}")
ax.set_xlabel("residual  ν(lab) − ν(corrected)  (cm$^{-1}$)"); ax.set_ylabel("number of bands")
ax.set_title("Figure 1. Residual against the laboratory band, 2,477 pairs (leave-one-molecule-out)")
ax.legend(fontsize=8); plt.tight_layout(); fig.savefig(FIG / "fig1_residuals.png", dpi=140); plt.show()""")
code("""# Figure 2: held-out mean absolute error per band family, four models.
fig, ax = plt.subplots(figsize=(9.5, 4.4))
pf = per_family.drop(columns="n"); pf.index = [i.split(" (")[0] for i in pf.index]
pf = pf.rename(columns={"MAE zero": "zero model (library as published)", "MAE family_mean": "per-family constant",
                        "MAE ridge": "ridge regression", "MAE hgb": "gradient-boosted trees"})
pf.plot(kind="bar", ax=ax, width=0.8)
ax.set_ylabel("MAE of the corrected position (cm$^{-1}$)"); ax.set_xlabel("band family")
ax.set_title("Figure 2. Held-out MAE per family: zero model, per-family constant, ridge, gradient-boosted trees")
ax.legend(fontsize=8); plt.xticks(rotation=25, ha="right"); plt.tight_layout(); fig.savefig(FIG / "fig2_mae_by_family.png", dpi=140); plt.show()""")
code("""# Figure 3: predicted against actual error for the tree model.
fig, ax = plt.subplots(figsize=(6.2, 5.2))
ax.scatter(y, pred["hgb"], s=8, alpha=0.5)
lim = (-35, 35); ax.plot(lim, lim, color="black", lw=0.8); ax.set_xlim(lim); ax.set_ylim(lim)
ax.set_xlabel("actual error y = ν(lab) − ν(scaled)  (cm$^{-1}$)"); ax.set_ylabel("predicted error, held out  (cm$^{-1}$)")
ax.set_title(f"Figure 3. Trees: predicted vs actual error, held out (R² = {overall.loc['hgb','R2']:.3f})", fontsize=10)
plt.tight_layout(); fig.savefig(FIG / "fig3_pred_vs_actual.png", dpi=140); plt.show()""")
md("""*Reading the figures.* Figure 1: the residual distribution of the corrected library is indistinguishable from that of the uncorrected one; both
have the same core and the same heavy tails. Figure 2: the largest gain of any model in any family is about 1 cm⁻¹, and in four of the seven families
the tree model is slightly worse than no correction at all. Figure 3 shows why: the predicted error hardly varies with the actual error — the
descriptors carry almost no information about which bands the scaled-harmonic library gets wrong.""")
code("""# Two checks on why no model learns: (a) is the failure caused by the strict split? a 5-fold split of single bands for comparison (not a model choice);
# (b) how much of the error is a per-molecule offset a model could have learned, versus band-to-band scatter within a molecule?
p_inst = np.zeros(len(df))
for tr, te in KFold(5, shuffle=True, random_state=0).split(X):
    m = make_models()["hgb"].fit(X.iloc[tr], y[tr]); p_inst[te] = m.predict(X.iloc[te])
print("gradient-boosted trees, MAE: leave-one-molecule-out %.3f | instance-level 5-fold %.3f | zero model %.3f" % (overall.loc['hgb','MAE'], np.abs(y - p_inst).mean(), overall.loc['zero','MAE']))
mol = df.groupby("uid")["y_cm"].agg(["mean", "std", "count"])
print("SD of the per-molecule mean error: %.2f cm^-1 | mean within-molecule SD: %.2f cm^-1" % (mol["mean"].std(), mol["std"].mean()))
strong = df.rel_int_lab >= 0.1
print("strong laboratory bands (>= 10 %% of the molecule's strongest, n = %d): MAE zero %.2f, trees %.2f" % (strong.sum(), np.abs(y[strong]).mean(), np.abs((y - pred['hgb'])[strong]).mean()))""")
code("""# What the capstone uses later: the held-out predictions for its six test molecules and the spread of the chosen model's errors.
lad = df[df.ladder.notna() & (df.ladder != "")].copy()
lad_tab = lad.groupby(["uid", "species_name"])[["res_zero", "res_family_mean", "res_ridge", "res_hgb"]].agg(lambda s: np.abs(s).mean()).round(2)
lad_tab["n"] = lad.groupby(["uid", "species_name"]).size(); print(lad_tab)
cols = ["pair_id", "uid", "species_name", "ladder", "family", "nu_lab_cm", "nu_scaled_cm", "y_cm"] + [f"res_{k}" for k in pred]
out = lad[cols].copy()
for k in pred: out[f"pred_{k}"] = (lad["y_cm"] - lad[f"res_{k}"]).round(3)
out.to_csv("opponent_column_ladder.csv", index=False)
unc = df.groupby("family")[f"res_{best}"].agg(q68=lambda s: np.percentile(np.abs(s), 68), q95=lambda s: np.percentile(np.abs(s), 95), n="size").round(2)
unc.loc["all families"] = [np.percentile(np.abs(df[f"res_{best}"]), 68), np.percentile(np.abs(df[f"res_{best}"]), 95), len(df)]
unc.to_csv("uncertainty_layer.csv"); print(); print(f"uncertainty layer (|residual| quantiles of the chosen model '{best}', held out):"); print(unc)
Path("model_results.json").write_text(json.dumps({"overall": overall.round(6).to_dict(orient="index"),
           "per_family": per_family.round(4).to_dict(orient="index"), "best_by_recipe_rule": best,
           "ladder": {f"{i[1]}": {c: float(v) for c, v in r.items()} for i, r in lad_tab.iterrows()},
           "diagnostics": {"hgb_mae_instance_5fold": float(np.abs(y - p_inst).mean()), "sd_molecule_mean_offset": float(mol["mean"].std()), "mean_within_molecule_sd": float(mol["std"].mean()),
                           "n_strong": int(strong.sum()), "mae_zero_strong": float(np.abs(y[strong]).mean()), "mae_hgb_strong": float(np.abs((y - pred['hgb'])[strong]).mean()),
                           "share_abs_y_gt_15": float((np.abs(y) > 15).mean()), "n_pairs": int(len(df)), "n_molecules": int(df.uid.nunique())}},
          indent=1))
print("written opponent_column_ladder.csv, uncertainty_layer.csv, model_results.json")""")

md("""## Follow-up of 3 October 2026 — the tree model with early stopping

After the first run my capstone adopted a rule for every model it trains (27 September 2026): part of the training data is set aside as a validation
set, training stops when the validation score no longer improves, and the best iteration is recorded. scikit-learn's `HistGradientBoostingRegressor`
leaves early stopping off below 10,000 rows, so the tree model above ran its full 100 iterations in every fold. This section reruns the tree model
alone with `early_stopping=True, validation_fraction=0.1, n_iter_no_change=10` inside the same leave-one-molecule-out loop and records, per fold, how
many iterations ran and which one had the best validation score. The numbers above stand as they were run. Early stopping can make the tree model less
erratic; it cannot give it information the features do not hold.""")
code("""# The tree model again, now with early stopping; the iterations are recorded per fold.
hgb_es = np.zeros(len(df)); n_run, n_best = [], []
for tr, te in logo.split(X, y, groups):
    m = make_pipeline(pre_trees, HistGradientBoostingRegressor(random_state=0, early_stopping=True, validation_fraction=0.1, n_iter_no_change=10))
    m.fit(X.iloc[tr], y[tr]); hgb_es[te] = m.predict(X.iloc[te])
    n_run.append(int(m[-1].n_iter_)); n_best.append(int(np.argmax(m[-1].validation_score_)) + 1)
es = metrics(hgb_es)
print("trees with early stopping, leave-one-molecule-out:              MAE %.3f  RMSE %.3f  R2 %.3f  within 5 cm^-1 %.3f"
      % (es["MAE"], es["RMSE"], es["R2"], es["within_5"]))
print("trees as recorded above (full 100 iterations):                MAE %.3f  RMSE %.3f  R2 %.3f  within 5 cm^-1 %.3f" % tuple(overall.loc["hgb", ["MAE", "RMSE", "R2", "within_5"]]))
print("iterations run per fold: median %d (range %d-%d); best validation iteration: median %d (range %d-%d); folds whose best iteration lies within 10 %% of the cap: %d of %d"
      % (np.median(n_run), min(n_run), max(n_run), np.median(n_best), min(n_best), max(n_best), sum(b >= 90 for b in n_best), len(n_best)))
R = json.loads(Path("model_results.json").read_text(encoding="utf-8"))
R["followup_2026-10-03_early_stopping"] = {"model": "hgb", "settings": {"early_stopping": True, "validation_fraction": 0.1, "n_iter_no_change": 10, "random_state": 0},
    "overall": {k: float(v) for k, v in es.items()}, "n_iter_run_per_fold": n_run, "best_iter_per_fold": n_best,
    "n_iter_run_median": float(np.median(n_run)), "best_iter_median": float(np.median(n_best)), "folds_best_within_10pct_of_cap": int(sum(b >= 90 for b in n_best))}
Path("model_results.json").write_text(json.dumps(R, indent=1)); print("model_results.json: follow-up block added")""")

md("""## Summary

I modelled the error of NASA's computed PAH band positions against laboratory positions as a supervised regression on 2,477 paired bands of 83
database entries (a molecule and its ion are separate entries), with the recipe fixed before the first run. A per-family constant, a ridge regression and
gradient-boosted trees were each judged on molecules they had not seen, against the zero model, which is the library as published. None of them
learned the error: the best held-out mean absolute error is 6.40 cm⁻¹ (ridge) against 6.49 for no correction at all, and 6.34 for the trees once early
stopping is added; R² is at most 0.02. Letting a molecule sit on both sides of the split does not help the tree model either, so the cause is not the
strict split: the error varies from band to band within a molecule (standard deviation about 9 cm⁻¹) far more than from molecule to molecule (about 2
cm⁻¹), and the features do not tell the bands apart. The main limitation is the pairing itself: about one pair in nine has an error above 15 cm⁻¹,
more than published comparisons of such calculations with such measurements report, which points to wrongly paired bands that raise every model's
error alike. For my capstone the result fixes the line to beat, in effect the library as published (the chosen model's held-out errors lie
within about 7 cm⁻¹ for 68 % of the bands and within about 22 cm⁻¹ for 95 %), and it supports the route of the next module, which learns the
difference between two calculations of the same molecule instead of the mismatch with the laboratory.""")

nb["cells"] = cells
nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
path = HERE / "modeling.ipynb"
nbf.write(nb, path)
NotebookClient(nb, timeout=1800, kernel_name="python3", resources={"metadata": {"path": str(HERE)}}).execute()
nbf.write(nb, path)
print("executed and written:", path)
