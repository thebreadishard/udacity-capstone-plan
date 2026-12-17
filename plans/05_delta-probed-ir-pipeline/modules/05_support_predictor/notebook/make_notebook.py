#!/usr/bin/env python
"""Writes and executes the Module 05 notebook `deep_learning.ipynb` from the source cells kept here.

The notebook is the graded experiment and nothing else (Rubrics/05, Tasks 1–6): task type declared · dataset loaded and inspected with
representative samples · baseline Transformer in PyTorch with the architecture definition shown · training with loss curves · exactly
one controlled change · evaluation of both with a direct comparison · a reading of the comparison · a 4–6 sentence summary as the last
cell. The follow-up experiments are the stored record `followups.ipynb`, split off on 13 December 2026 with their outputs; this builder
does not rebuild them.

Data: `data/corpus_release/<release>.npz` written by `m05/build_release.py`. Model: the cell of section 2. Results go to
`notebook/results.json`; the reading and the summary are written from that record after the execution by `m05/comparison_read.py`, the
one implementation `make_summary.py` words the report from as well.

The notebook on its own (opened in Jupyter, or `jupyter nbconvert --execute`) writes its figures to `figures/`. This builder names
another folder for the kernel it starts, in the environment variable M05_FIGURES: a full run's figures go to `figures_building/` and are
moved into `figures/` (which the report embeds) only after the execution and the closing cells have succeeded, like the notebook itself.
When anything fails after the execution has started, the stored notebook, `figures/` and `results.json` are as they were before the run,
and the notebook as far as it was executed stays on disk as `deep_learning.building.ipynb`.
M05_QUICK=1 is a pipeline check (3 epochs, one seed): results to `results_quick.json`, figures to `figures_quick/`, the notebook to
`deep_learning.quick.ipynb`, never a result.

Run:  python notebook/make_notebook.py   with exactly one of: no flag (execute) · `--check-only` (compile every code cell, write
nothing) · `--refill` (rewrite the stored notebook's two closing cells from results.json, execute nothing) · `--draft-to PATH` (write
the unexecuted notebook to PATH and nothing else). While executing, one `[m05nb] cell i/n start|done` line per cell for the run's watch.
"""
import contextlib
import hashlib
import inspect
import json
import os
import sys
from collections.abc import Callable, Iterator
from pathlib import Path

import nbformat
import numpy as np
from nbclient import NotebookClient
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "m05"))   # the reading of a results record, shared with the report's builder
import comparison_read as cr  # noqa: E402

USAGE = "usage: python notebook/make_notebook.py [--check-only | --refill | --draft-to PATH]"
RELEASE = os.environ.get("M05_RELEASE", "layerA2_2026-09-23")
EPOCHS, SEEDS = 30, [0, 1, 2]
NOTEBOOK = HERE / "deep_learning.ipynb"
FIGURES = HERE / "figures"
STAGING_NAME, QUICK_FIGURES_NAME = "figures_building", "figures_quick"
FIGURES_VARIABLE = "M05_FIGURES"   # the setup cell writes its figures to the folder this names, when it is set
BUILDING_NAME, QUICK_NOTEBOOK_NAME = "deep_learning.building.ipynb", "deep_learning.quick.ipynb"
FIGURE_FILES = ("fig1_targets.png", "figure2_baseline.png", "figure3_4layers.png", "fig4_test_errors.png")
GLOSSARY = "https://github.com/thebreadishard/udacity-capstone-plan/blob/master/plans/05_delta-probed-ir-pipeline/modules/GLOSSARY.md"
DATA_URL = ("https://github.com/thebreadishard/udacity-capstone-plan/tree/master/plans/05_delta-probed-ir-pipeline/modules/"
            "05_support_predictor/data/corpus_release")
RECIPE_URL = ("https://github.com/thebreadishard/udacity-capstone-plan/blob/master/plans/05_delta-probed-ir-pipeline/modules/"
              "05_support_predictor/RECIPE.md")
READING_TAG, SUMMARY_TAG = "m05-reading", "m05-summary"
PLACEHOLDER = "*Written from `results.json` after the execution; this notebook has not been executed yet.*"


def split_of(mol_id: str) -> str:
    """The split of a molecule, from a hash of its identifier: of the ten hash values one is test and one is validation."""
    h = int(hashlib.sha1(mol_id.encode()).hexdigest(), 16) % 10
    return "test" if h == 0 else ("val" if h == 1 else "train")


with np.load(HERE.parent / "data" / "corpus_release" / f"{RELEASE}.npz") as _release:
    N_MOL, N_MODES, D_IN = int(_release["mask"].shape[0]), int(_release["mask"].sum()), int(_release["tokens"].shape[2])
    _splits = [split_of(str(mol_id)) for mol_id in _release["ids"]]
    _same_family = (_release["family"][:, :, None] == _release["family"][:, None, :]) & _release["mask"][:, :, None] & _release["mask"][:, None, :]
    N_LABELS = int(_same_family.sum())
N_SPLIT = {name: _splits.count(name) for name in ("train", "val", "test")}
P3_ZERO, P3_BEST = cr.project3_errors(json.loads((HERE.parents[1] / "04_calibrated_harmonic" / "notebook" / "model_results.json")
                                                 .read_text(encoding="utf-8")))
cells = []


MODEL_CELL = '''# the architecture definition
@dataclass(frozen=True)
class DeltaHConfig:
    # input: one token per vibration
    n_families: int = 4          # C–H stretch, C–H out-of-plane, ring in-plane, other (one-hot)
    n_elements: int = 4          # mass-weighted share of C, H, N, O in the motion
    n_env: int = 13              # twelve atom-environment classes and the out-of-plane share
    max_charge: int = 2          # the charge token has 5 classes (−2 … +2)
    max_mult: int = 4            # the multiplicity token covers 1 … 4
    # backbone
    d_model: int = 64
    n_heads: int = 4
    n_layers: int = 2            # the one setting the controlled comparison changes
    d_ff: int = 256              # 4 × d_model, the usual ratio
    dropout: float = 0.1
    # heads
    d_pair: int = 64             # width of the two pair networks
    # optimiser
    lr: float = 1e-3
    weight_decay: float = 1e-2

    @property
    def d_in(self) -> int:
        # ω/1000 (1) + family + element shares + localisation (1) + environment features
        return 1 + self.n_families + self.n_elements + 1 + self.n_env


class TokenEmbedding(nn.Module):
    """Vibration token (d_in numbers) → vector of width d_model; charge and multiplicity → one vector each.

    No positional encoding: the order of the vibrations carries no information, and the frequency is already in the token.
    The features arrive on a fixed scale (ω/1000, shares in [0, 1]) and pass through a two-layer MLP.
    """

    def __init__(self, cfg: DeltaHConfig):
        super().__init__()
        self.mode_mlp = nn.Sequential(
            nn.Linear(cfg.d_in, cfg.d_model), nn.GELU(), nn.Linear(cfg.d_model, cfg.d_model)
        )
        self.charge_emb = nn.Embedding(2 * cfg.max_charge + 1, cfg.d_model)   # index = charge + max_charge
        self.mult_emb = nn.Embedding(cfg.max_mult + 1, cfg.d_model)           # index = multiplicity
        self.type_emb = nn.Embedding(3, cfg.d_model)                          # 0 = vibration, 1 = charge, 2 = multiplicity
        self.max_charge = cfg.max_charge
        self.norm = nn.LayerNorm(cfg.d_model)
        self.drop = nn.Dropout(cfg.dropout)

    def forward(self, tokens, charge, mult, mask):
        B = tokens.shape[0]
        h_modes = self.mode_mlp(tokens) + self.type_emb.weight[0]                                   # (B, M, d)
        h_charge = (self.charge_emb(charge + self.max_charge) + self.type_emb.weight[1])[:, None]   # (B, 1, d)
        h_mult = (self.mult_emb(mult) + self.type_emb.weight[2])[:, None]                           # (B, 1, d)
        h = torch.cat([h_charge, h_mult, h_modes], dim=1)                                           # (B, 2 + M, d)
        full_mask = torch.cat([torch.ones(B, 2, dtype=torch.bool, device=mask.device), mask], dim=1)
        return self.drop(self.norm(h)), full_mask


class Backbone(nn.Module):
    """Transformer encoder: n_layers × (multi-head self-attention → feed-forward), normalisation before each sub-layer.

    Every vibration attends to every other vibration of the same molecule and to the two molecule tokens, so a ring vibration
    can use which other ring vibrations there are and how far they lie from it in frequency.
    """

    def __init__(self, cfg: DeltaHConfig):
        super().__init__()
        layer = nn.TransformerEncoderLayer(
            d_model=cfg.d_model, nhead=cfg.n_heads, dim_feedforward=cfg.d_ff, dropout=cfg.dropout,
            activation="gelu", batch_first=True, norm_first=True,
        )
        self.encoder = nn.TransformerEncoder(layer, num_layers=cfg.n_layers, enable_nested_tensor=False)
        self.norm = nn.LayerNorm(cfg.d_model)

    def forward(self, h, full_mask):
        h = self.encoder(h, src_key_padding_mask=~full_mask)  # PyTorch masks True = ignore
        return self.norm(h)                                    # (B, 2 + M, d): one context vector per token


def pair_features(h, omega):
    """Symmetric features of a pair of vibrations [h_i + h_j, |h_i − h_j|, h_i ⊙ h_j, |ω_i − ω_j|/1000] → (B, M, M, 3d + 1)."""
    hi, hj = h[:, :, None, :], h[:, None, :, :]
    d_omega = (omega[:, :, None] - omega[:, None, :]).abs()[..., None]
    return torch.cat([hi + hj, (hi - hj).abs(), hi * hj, d_omega], dim=-1)


class BlockHead(nn.Module):
    """The correction matrix K inside each family: K_ii from the context vector of vibration i, K_ij (i ≠ j) from the pair
    features; zero between families and outside the molecule.

    The pair features are symmetric, so K_ij = K_ji in evaluation mode; with dropout on, (i, j) and (j, i) draw different
    masks, so the block is symmetrised explicitly.
    """

    def __init__(self, cfg: DeltaHConfig):
        super().__init__()
        d = cfg.d_model
        self.diag = nn.Sequential(nn.Linear(d, d), nn.GELU(), nn.Dropout(cfg.dropout), nn.Linear(d, 1))
        self.offdiag = nn.Sequential(nn.Linear(3 * d + 1, cfg.d_pair), nn.GELU(), nn.Dropout(cfg.dropout), nn.Linear(cfg.d_pair, 1))

    def forward(self, h, omega, family, mask):
        diag = self.diag(h).squeeze(-1)                                       # (B, M)
        off = self.offdiag(pair_features(h, omega)).squeeze(-1)               # (B, M, M)
        off = 0.5 * (off + off.transpose(1, 2))                               # exactly symmetric, also with dropout on
        same_family = family[:, :, None] == family[:, None, :]
        valid = mask[:, :, None] & mask[:, None, :]
        eye = torch.eye(h.shape[1], dtype=torch.bool, device=h.device)[None]
        block = torch.where(eye, torch.diag_embed(diag), off)
        return block * (same_family & valid)                                  # (B, M, M), symmetric


class PairHead(nn.Module):
    """One logit per pair of vibrations: does the pair carry a large correction (the label of section 3)?"""

    def __init__(self, cfg: DeltaHConfig):
        super().__init__()
        d = cfg.d_model
        self.mlp = nn.Sequential(nn.Linear(3 * d + 1, cfg.d_pair), nn.GELU(), nn.Dropout(cfg.dropout), nn.Linear(cfg.d_pair, 1))

    def forward(self, h, omega, mask):
        logits = self.mlp(pair_features(h, omega)).squeeze(-1)                # (B, M, M)
        valid = mask[:, :, None] & mask[:, None, :]
        return logits.masked_fill(~valid, -1e4)


class DeltaHModel(nn.Module):
    """Token embedding → Transformer backbone → the block head and the pair head."""

    def __init__(self, cfg: DeltaHConfig):
        super().__init__()
        self.embed = TokenEmbedding(cfg)
        self.backbone = Backbone(cfg)
        self.block_head = BlockHead(cfg)
        self.pair_head = PairHead(cfg)
        self.apply(self._init)

    @staticmethod
    def _init(m):
        # Xavier for linear layers with zero bias; embeddings from a narrow normal distribution
        if isinstance(m, nn.Linear):
            nn.init.xavier_uniform_(m.weight)
            if m.bias is not None:
                nn.init.zeros_(m.bias)
        elif isinstance(m, nn.Embedding):
            nn.init.normal_(m.weight, std=0.02)

    def forward(self, tokens, family, charge, mult, mask):
        omega = tokens[..., 0]                                               # ω/1000 is the first token feature
        h, full_mask = self.embed(tokens, charge, mult, mask)
        ctx_modes = self.backbone(h, full_mask)[:, 2:]                       # the two molecule tokens are dropped after the encoder
        return {"block": self.block_head(ctx_modes, omega, family, mask), "pair_logits": self.pair_head(ctx_modes, omega, mask)}

    def n_parameters(self) -> int:
        return sum(p.numel() for p in self.parameters() if p.requires_grad)


def block_loss(pred_block, target_block, family, mask):
    """Mean squared error over the elements of K inside the family blocks of each molecule: shifts and couplings both count."""
    same = ((family[:, :, None] == family[:, None, :]) & mask[:, :, None] & mask[:, None, :]).float()
    return (same * (pred_block - target_block) ** 2).sum() / same.sum().clamp_min(1.0)'''


def md(s: str) -> None:
    cells.append(new_markdown_cell(s))


def code(s: str) -> None:
    cells.append(new_code_cell(s))


md(f"""# Module 05 — a Transformer that learns how a cheap calculation of a molecule's vibrations must be corrected

**Author:** Frederic Petrignani — the course's Project 4, Deep Learning Systems (my Module 05)

**Task type: sequence modelling with a Transformer** (PyTorch). A molecule enters as a sequence of tokens, one token per vibration
(normal mode) of a cheap quantum-chemical calculation. It is a sequence in the Transformer's sense — a variable-length list of tokens;
their order carries no information here, so no positional encoding is used. For every pair of vibrations of the same kind the network
predicts one element of a correction matrix `K` towards a second calculation. The diagonal of `K` is how far each absorption band
shifts. An off-diagonal element is a *coupling*: how much two vibrations of the cheap calculation mix when the second calculation is
used; a coupling moves bands and shares intensity between them. A second output head predicts which pairs carry a large correction at
all.

**Dataset.** My own corpus of computed molecular force fields: for each molecule the Hessian (the table of second derivatives of the
energy, which fixes the vibrations) at two levels of density-functional theory, B3LYP/6-31G* and ωB97X/6-31G*, on the same geometry. The
release used here, `data/corpus_release/{RELEASE}.npz`, holds **{N_MODES:,} samples (vibrations) in {N_MOL} molecules, which carry
{N_LABELS:,} labels (elements of `K`)**. It is in this
repository with a manifest of checksums, and public in the capstone's planning repository ([data folder]({DATA_URL})). The numbers are
the output of the quantum-chemistry program psi4 for real molecules: computed reference data of the kind this field publishes and
trains on, not data drawn from a generative model and not AI-generated. The dataset was not used in my earlier capstone projects,
which used NASA's PAH database and laboratory spectra from NIST.

**Set-up of the experiment.** Task, split, seeds and the one controlled change were written down before the first run,
in a recipe file that is kept in the planning repository ([RECIPE.md]({RECIPE_URL})).
Baseline: an encoder with two layers. The one change: four layers, everything else equal. That file is the capstone's planning
record and holds more than this experiment; the cells below are what ran. Beside the depth comparison the recipe planned a second
one, a learned against a structural prior, which this module does not run. The training differs from the plan in three places. It
planned batches of 32 molecules; the runs use batches of 8, which give
{-(-N_SPLIT['train'] // 8)} weight updates per epoch on the {N_SPLIT['train']} training molecules where batches of 32 give
{-(-N_SPLIT['train'] // 32)}. It planned early stopping on the pair head's validation average
precision; the runs stop on the validation loss, which covers both heads. It planned to weight the
two classes of the pair label by their share in the training set; the runs weight them by their share in each batch. Gradient
clipping, weight decay and the patience of the early stopping were not in the plan and are set in the cells that use them; the token
features and the pair features are the ones section 1 and the model cell define, and of the planned pair metrics the notebook
reports the average precision.

**After this notebook.** What I investigated after this experiment (a faulty label found by a second calculation route, why the
couplings were not learned, and the model designs that followed) is in `followups.ipynb`, a dated record outside the graded experiment.

Sections: **Setup · 1 Load and inspect · 2 Baseline model · 3 Training · 4 Controlled comparison · 5 Evaluation · 6 Summary**.""")

md(f"""*Reading this without chemistry.* The colours at which a molecule absorbs infrared light (its bands) follow from a table of
spring stiffnesses between its atoms (the Hessian). A cheap calculation gives that table with systematic errors; an expensive one gets
it right but is affordable only for small molecules. My capstone trains a network to predict the *difference* between two such tables
from the cheap one, so that the expensive calculation is needed for a few molecules only. In this notebook both tables are cheap ones
(two variants of density-functional theory): such differences can be computed for hundreds of molecules, and they show whether the
difference can be learned at all before expensive data are spent on it. The network is judged on molecules it never saw, per kind of
vibration (*family*: C–H stretch, C–H out-of-plane bend, ring in-plane, other), in cm⁻¹, the unit in which band positions are given;
uncorrected, the two calculations differ by tens of cm⁻¹. The notebook follows the course's Project 3 (my Module 04), in which three
models could not learn the mismatch between a published library of computed spectra and laboratory measurements: the mean absolute
error against the laboratory band positions was {P3_ZERO:.2f} cm⁻¹ without a model and {P3_BEST:.2f} cm⁻¹ with the best one. A
difference between two calculations holds no measurement conditions and no wrongly paired bands. Terms are defined in the
[glossary]({GLOSSARY}).""")
md("## Setup")
code(f"""import json, hashlib, os, time
from dataclasses import dataclass
from pathlib import Path
import numpy as np, pandas as pd, torch, torch.nn as nn
%matplotlib inline
import matplotlib.pyplot as plt
torch.set_num_threads(int(os.environ.get("M05_THREADS", "2")))
QUICK = os.environ.get("M05_QUICK") == "1"          # pipeline check only: fewer epochs, one seed — never a result
RELEASE = Path("..") / "data" / "corpus_release" / "{RELEASE}.npz"
# figures go to figures/ (a pipeline check: {QUICK_FIGURES_NAME}/), or to the folder the environment variable {FIGURES_VARIABLE} names
FIG = Path(os.environ.get("{FIGURES_VARIABLE}", "{QUICK_FIGURES_NAME}" if QUICK else "{FIGURES.name}")); FIG.mkdir(exist_ok=True)
FAMILIES = ["CH-stretch", "CH-oop", "ring-ip", "other"]
FAMILY_WORDS = {cr.FAMILY_WORDS!r}
THETA = 0.1                                          # a pair carries a large correction when |K_ij| >= THETA * the molecule's largest |K_kk|
PATIENCE = {cr.PATIENCE}                                         # early stopping: epochs without a better validation loss before a run ends
EPOCHS, SEEDS = (3, [0]) if QUICK else ({EPOCHS}, {SEEDS})
AP_LINE = {cr.AP_LINE!r}
print("torch", torch.__version__, "| release:", RELEASE.name, RELEASE.exists(), "| quick mode:", QUICK)""")

md(f"""## 1. Load and inspect the dataset

**What a sample is.** The unit the network learns from is one vibration: a token of {D_IN} numbers computed at the cheap level, with
its row of the correction matrix as the label. As in the token-level labelling of text, where every token carries its own label, every
vibration here carries its own: the release holds {N_MODES:,} labelled vibrations, in {N_MOL} sequences (molecules); the cells below
count them. A molecule is one sequence, because the label of a vibration involves the other vibrations of the same molecule.

A token holds only cheap-level information: ω/1000 (the vibration's frequency), the family one-hot, the mass-weighted shares of C, H,
N and O in the motion, a localisation number (1 when the motion is spread evenly over all atoms, small when a few atoms carry it), the
out-of-plane share (how much of the motion is perpendicular to the plane of the molecule) and twelve atom-environment classes (the
share of the motion on each of twelve kinds of atom, told apart by element and surroundings). The target `K` is the correction matrix
in the basis of the cheap calculation's vibrations, in cm⁻¹; the model never sees it as input. A diagonal element is the *first-order
shift* of a band: its shift before any coupling is taken into account. The part of `K` whose rows and columns are vibrations of one
family is that family's *block*; the network predicts the family blocks.""")
code("""z = np.load(RELEASE); man = json.load(open(str(RELEASE).replace(".npz", "_manifest.json")))
ids, mask, tokens, family, omega, K = z["ids"], z["mask"], z["tokens"], z["family"], z["omega_cm"], z["K"]
N, M, D = tokens.shape
print(f"{N} molecules, up to {M} modes each, {D} token features; total modes {int(mask.sum()):,}; "
      f"built {man['built_utc']} UTC from {man['n_molecules']} folders")
print("token layout:", man["token_layout"]); print("target:", man["target"])
print("dtypes:", tokens.dtype, family.dtype, K.dtype, "| shapes:", tokens.shape, family.shape, K.shape)
print("modes per family:", man["mode_counts_per_family"])""")
code("""# the sample count: vibrations (tokens), and the labels they carry (pairs of vibrations of one family, each an element of K)
same_family = (family[:, :, None] == family[:, None, :]) & mask[:, :, None] & mask[:, None, :]
print(f"samples: {int(mask.sum()):,} vibrations in {N} molecules ({int(mask.sum(1).min())} to {int(mask.sum(1).max())} per molecule)")
print(f"labels: {int(same_family.sum()):,} elements of K inside the family blocks, of which {int(mask.sum()):,} on the diagonal")""")
code("""# representative samples: for three molecules, the first two vibrations of each family (some token features and the diagonal label)
rows = []
for i in [0, N // 2, N - 1]:
    for f, name in enumerate(FAMILIES):
        for j in np.where(mask[i] & (family[i] == f))[0][:2]:
            rows.append(dict(molecule=ids[i], mode=int(j), omega_cm=round(float(omega[i, j]), 1), family=name,
                             share_C=round(float(tokens[i, j, 5]), 2), share_H=round(float(tokens[i, j, 6]), 2), K_ii_cm=round(float(K[i, j, j]), 1)))
pd.DataFrame(rows)""")
code("""# data quality: padding, symmetry of K, magnitude of the diagonal and couplings, family balance
diag = np.concatenate([np.diag(K[i])[mask[i]] for i in range(N)])
off = np.concatenate([K[i][np.ix_(mask[i], mask[i])][~np.eye(int(mask[i].sum()), dtype=bool)] for i in range(N)])
asym = max(float(np.abs(K[i][np.ix_(mask[i], mask[i])] - K[i][np.ix_(mask[i], mask[i])].T).max()) for i in range(N))
print(f"padded positions: {int((~mask).sum()):,} of {mask.size:,}; K symmetric to {asym:.1e} cm⁻¹")
print(f"diagonal (first-order shifts): median {np.median(diag):+.1f}, 5–95 % {np.percentile(diag, 5):+.1f} … {np.percentile(diag, 95):+.1f} cm⁻¹")
print(f"couplings |K_ij|: median {np.median(np.abs(off)):.2f}, 95 % {np.percentile(np.abs(off), 95):.2f}, max {np.abs(off).max():.1f} cm⁻¹")
fig, axes = plt.subplots(1, 2, figsize=(10, 3.4))
axes[0].hist(diag, bins=60, color="steelblue"); axes[0].set_xlabel("K_ii (cm$^{-1}$)"); axes[0].set_title("Per-mode first-order shifts")
axes[1].hist(np.log10(np.abs(off) + 1e-3), bins=60, color="darkorange"); axes[1].set_xlabel("log10 |K_ij| (cm$^{-1}$)"); axes[1].set_title("Couplings")
plt.tight_layout(); fig.savefig(FIG / "fig1_targets.png", dpi=140); plt.show()""")
md(f"""*Preprocessing considerations.* Sequences have different lengths, so molecules are padded to the longest one and a mask keeps
padding out of attention, loss and metrics. Targets are in cm⁻¹ and are not standardised: the loss is a plain squared error over the
filled family-block elements, so a 1 cm⁻¹ error means the same thing everywhere. Splits are **by molecule**, never by mode, because the
modes of one molecule are strongly correlated: a hash of the molecule's identifier assigns {N_SPLIT['train']} molecules to training,
{N_SPLIT['val']} to validation and {N_SPLIT['test']} to test (the next cell prints the counts).""")
code(inspect.getsource(split_of) + """split = np.array([split_of(s) for s in ids])
idx = {s: np.where(split == s)[0] for s in ("train", "val", "test")}
print({s: len(v) for s, v in idx.items()})
T = dict(tokens=torch.tensor(tokens), family=torch.tensor(family).clamp_min(0), mask=torch.tensor(mask), K=torch.tensor(K),
         charge=torch.tensor(z["charge"]).long(), mult=torch.tensor(z["mult"]).long(), omega=torch.tensor(omega))""")

md(f"""## 2. Baseline model (PyTorch)

The next cell defines the model. It has three parts. A **token embedding**: two linear
layers with a GELU activation between them turn the {D_IN} features of a vibration into a vector of width 64; two learned molecule
tokens, for the charge and for the spin multiplicity (one more than the number of unpaired electrons), join the sequence, so that
ions can be added later without a change of architecture; a learned vector per kind of token (vibration, charge, multiplicity) is
added, and a LayerNorm follows. An **encoder-only Transformer backbone**: 2 layers, 4
attention heads, width 64, feed-forward width 256, dropout 0.1, normalisation before each sub-layer and once more after the last
layer. Two **output heads** on the resulting vectors: the *block head* writes a diagonal element K_ii from the vector of vibration i
alone, and a coupling K_ij from the vectors of the two vibrations (i, j) with their frequency difference, for every pair inside a
family; the *pair head* writes a logit for "this pair carries a large correction" (at least a tenth of the
molecule's largest shift: THETA in the setup cell). The outputs are real numbers in cm⁻¹ (a regression) and one logit per pair (a
binary classification).

*Why a Transformer.* The input is a variable-length list of tokens that interact through pairs (a coupling is a statement about two
vibrations at once). Self-attention relates every token to every other in one layer and, without a positional encoding, treats the
tokens without regard to their order. A recurrent network reads its input in an order and its result depends on that order, which the
vibrations do not have; a convolution would impose a locality in frequency that couplings do not respect. *Why small.* The corpus is
hundreds of molecules, not millions; the second cell below prints the number of parameters.""")
code(MODEL_CELL)
code("""cfg = DeltaHConfig(n_layers=2)
model = DeltaHModel(cfg)
if cfg.d_in != D: raise ValueError(f"the model expects {cfg.d_in} token features, the release holds {D}")
print(model); print("parameters:", f"{model.n_parameters():,}")""")

md(f"""## 3. Training

Loss = block loss (mean squared error over the label elements: the pairs of vibrations of one family) + the pair head's binary
cross-entropy with the positive class weighted by its rarity. Optimiser: AdamW (learning rate 1e-3, weight decay 1e-2), batches of 8
molecules, gradient clipping at norm 1, at most {EPOCHS} epochs with early stopping on the validation loss (patience {cr.PATIENCE}
epochs), {len(SEEDS)} seeds. Training progress is shown as loss curves; epochs are counted from 1 in everything printed.""")
code("""def batches(ix, bs, rng=None):
    ix = np.array(ix);
    if rng is not None: rng.shuffle(ix)
    for s in range(0, len(ix), bs): yield ix[s:s + bs]

def pair_labels(Kb, maskb):
    scale = (torch.diagonal(Kb, dim1=1, dim2=2).abs() * maskb).amax(1)                      # max_k |K_kk| per molecule
    lab = (Kb.abs() >= THETA * scale[:, None, None]).float()
    eye = torch.eye(Kb.shape[1], dtype=torch.bool)[None]
    valid = maskb[:, :, None] & maskb[:, None, :] & ~eye
    return lab, valid

def losses(m, b):
    out = m(T["tokens"][b], T["family"][b], T["charge"][b], T["mult"][b], T["mask"][b])
    lb = block_loss(out["block"], T["K"][b], T["family"][b], T["mask"][b])
    lab, valid = pair_labels(T["K"][b], T["mask"][b])
    pos = lab[valid].mean().clamp(1e-3, 0.5); w = torch.where(lab > 0, (1 - pos) / pos, torch.ones_like(lab))
    lp = (nn.functional.binary_cross_entropy_with_logits(out["pair_logits"], lab, weight=w, reduction="none") * valid).sum() / valid.sum().clamp_min(1)
    return lb, lp, out

def train(cfg, seed, epochs=EPOCHS, bs=8, patience=PATIENCE):
    torch.manual_seed(seed); rng = np.random.default_rng(seed)
    m = DeltaHModel(cfg); opt = torch.optim.AdamW(m.parameters(), lr=cfg.lr, weight_decay=cfg.weight_decay)
    hist = {"train": [], "val": []}; best = (float("inf"), None, 0)
    for ep in range(epochs):
        m.train(); tl = []
        for b in batches(idx["train"], bs, rng):
            lb, lp, _ = losses(m, torch.tensor(b)); loss = lb + lp
            opt.zero_grad(); loss.backward(); nn.utils.clip_grad_norm_(m.parameters(), 1.0); opt.step(); tl.append(loss.item())
        m.eval()
        with torch.no_grad():
            lb, lp, _ = losses(m, torch.tensor(idx["val"])); vl = float(lb + lp)
        hist["train"].append(float(np.mean(tl))); hist["val"].append(vl)
        if vl < best[0] - 1e-4: best = (vl, {k: v.clone() for k, v in m.state_dict().items()}, ep)
        elif ep - best[2] >= patience: break
    m.load_state_dict(best[1]); m.eval()
    return m, hist, best[2]                                                                 # best[2]: the best epoch, counted from 0

t0 = time.time(); runs = {"baseline": [train(cfg, s) for s in SEEDS]}
print(f"baseline: {len(SEEDS)} seed(s), best epochs (counted from 1) {[r[2] + 1 for r in runs['baseline']]}, {time.time() - t0:.0f} s")""")
code("""def plot_curves(runs, title, file_name):
    fig, ax = plt.subplots(figsize=(6, 3.4))
    for k, (m, h, be) in enumerate(runs):
        epoch = range(1, len(h["train"]) + 1)
        ax.plot(epoch, h["train"], color="steelblue", alpha=0.6, label="training" if k == 0 else None)
        ax.plot(epoch, h["val"], color="darkorange", alpha=0.8, label="validation" if k == 0 else None)
    ax.set_xlabel("epoch"); ax.set_ylabel("loss (block MSE + pair BCE)"); ax.legend()
    ax.set_title(f"{title}: loss per epoch, {len(runs)} seed(s)"); plt.tight_layout()
    fig.savefig(FIG / file_name, dpi=140); plt.show()
plot_curves(runs["baseline"], "Baseline (two layers)", "figure2_baseline.png")""")

md("""## 4. Controlled comparison: one change

**What changed:** the depth of the backbone, 2 → 4 encoder layers. **Everything else is identical:** tokens, heads, width, dropout, optimiser,
learning rate, batch size, epochs, early-stopping rule, splits and seeds. **Why this change:** the label couples every vibration of a family
with every other; one attention layer sees pairs, two layers see pairs of pairs. If the corrections are governed by longer chains of
interaction (a substituent changing a ring vibration changing a C–H bend), depth should help; if the tokens already carry what matters, the
deeper model should only overfit (fit the training molecules more closely without a gain on unseen ones) on a corpus of this size. Either
outcome is informative for the design of the larger system.""")
code("""cfg4 = DeltaHConfig(n_layers=4)
t0 = time.time(); runs["4 layers"] = [train(cfg4, s) for s in SEEDS]
print(f"4 layers: parameters {DeltaHModel(cfg4).n_parameters():,} (baseline {model.n_parameters():,}); "
      f"best epochs (counted from 1) {[r[2] + 1 for r in runs['4 layers']]}, {time.time() - t0:.0f} s")
plot_curves(runs["4 layers"], "Four layers", "figure3_4layers.png")""")

md("""## 5. Evaluation and comparison

Metrics fit for the task, on the held-out test molecules. **Block head:** root-mean-square error of the predicted family-block elements in
cm⁻¹, per family and separately for the diagonal (band shifts) and the couplings, against two rules that need no learning — the *zero rule*
(no correction) and the *family-median rule* (each mode gets the training-set median shift of its family, couplings zero). **Pair head:**
average precision of its ranking of the pairs, against the *resonance rule*, which also needs no learning: two vibrations
of nearly equal frequency mix most easily, so the rule ranks the pairs of one family by how close their frequencies lie (score
1/|ω_i² − ω_j²|) and gives a pair of two different families the score zero. The learned head has to beat a free physical rule, not
chance.""")
code("""def average_precision(score, label):
    o = np.argsort(-score); l = label[o];
    if l.sum() == 0: return float("nan")
    prec = np.cumsum(l) / (np.arange(len(l)) + 1); return float((prec * l).sum() / l.sum())

def rms(x):
    return float(x.pow(2).mean().sqrt()) if x.numel() else float("nan")

def evaluate(models, ix):
    b = torch.tensor(ix); res = {}
    fam = T["family"][b]; mk = T["mask"][b]; Kt = T["K"][b]
    same = (fam[:, :, None] == fam[:, None, :]) & mk[:, :, None] & mk[:, None, :]
    eye = torch.eye(Kt.shape[1], dtype=torch.bool)[None]
    with torch.no_grad():
        preds = torch.stack([m(T["tokens"][b], fam, T["charge"][b], T["mult"][b], mk)["block"] for m, _, _ in models]).mean(0)
        logits = torch.stack([m(T["tokens"][b], fam, T["charge"][b], T["mult"][b], mk)["pair_logits"] for m, _, _ in models]).mean(0)
    err = (preds - Kt)
    for k, F in enumerate(FAMILIES):
        inF = same & (fam[:, :, None] == k)
        res[F] = {"diag": rms(err[inF & eye]), "coup": rms(err[inF & ~eye])}
    lab, valid = pair_labels(Kt, mk)
    ap = average_precision(logits[valid].numpy(), lab[valid].numpy())
    return res, ap

def rules(ix):
    b = torch.tensor(ix); fam = T["family"][b]; mk = T["mask"][b]; Kt = T["K"][b]; om = T["omega"][b]
    same = (fam[:, :, None] == fam[:, None, :]) & mk[:, :, None] & mk[:, None, :]; eye = torch.eye(Kt.shape[1], dtype=torch.bool)[None]
    tr = torch.tensor(idx["train"]); med = {}
    for k in range(len(FAMILIES)):
        dtr = torch.diagonal(T["K"][tr], dim1=1, dim2=2)[(T["family"][tr] == k) & T["mask"][tr]]
        med[k] = float(dtr.median()) if dtr.numel() else 0.0
    out = {"zero": {}, "family-median": {}}
    for k, F in enumerate(FAMILIES):
        inF = same & (fam[:, :, None] == k)
        out["zero"][F] = {"diag": rms(Kt[inF & eye]), "coup": rms(Kt[inF & ~eye])}
        out["family-median"][F] = {"diag": rms(Kt[inF & eye] - med[k]), "coup": out["zero"][F]["coup"]}
    lab, valid = pair_labels(Kt, mk)
    w2 = om.pow(2); score = 1.0 / (w2[:, :, None] - w2[:, None, :]).abs().clamp_min(1.0); score = torch.where(same, score, torch.zeros_like(score))
    return out, average_precision(score[valid].numpy(), lab[valid].numpy())

rule_rms, ap_rule = rules(idx["test"])
table = []; aps = {}
for name, ms in runs.items():
    r, ap = evaluate(ms, idx["test"])
    for F in FAMILIES: table.append(dict(model=name, family=F, rms_diag=r[F]["diag"], rms_coup=r[F]["coup"]))
    print(AP_LINE.format(name=name, ap=ap, rule=ap_rule)); aps[name] = ap
for rule in ("zero", "family-median"):
    for F in FAMILIES: table.append(dict(model=rule, family=F, rms_diag=rule_rms[rule][F]["diag"], rms_coup=rule_rms[rule][F]["coup"]))
tab = pd.DataFrame(table).pivot(index="family", columns="model", values=["rms_diag", "rms_coup"]).round(2)
tab""")
code("""# the same table as a bar chart, with the legend below the panels so that it covers no bar
MODEL_WORDS = {"zero": "zero rule", "family-median": "family-median rule", "baseline": "baseline (2 layers)", "4 layers": "4 layers"}
fig, axes = plt.subplots(1, 2, figsize=(11, 4.0))
for ax, what, title in ((axes[0], "rms_diag", "Band shifts (diagonal): RMS error on the test molecules"),
                        (axes[1], "rms_coup", "Couplings: RMS error on the test molecules")):
    sub = tab[what].loc[FAMILIES, list(MODEL_WORDS)].rename(index=FAMILY_WORDS, columns=MODEL_WORDS)
    sub.plot.bar(ax=ax, width=0.8, legend=False); ax.set_title(title); ax.set_ylabel("cm$^{-1}$"); ax.set_xlabel(""); ax.tick_params(axis="x", rotation=0)
handles, labels = axes[0].get_legend_handles_labels()
fig.legend(handles, labels, loc="lower center", ncol=len(labels), frameon=False)
plt.tight_layout(rect=(0, 0.08, 1, 1)); fig.savefig(FIG / "fig4_test_errors.png", dpi=140); plt.show()
results = dict(release=RELEASE.name, n_molecules=int(N), n_modes_total=int(mask.sum()), splits={s: int(len(v)) for s, v in idx.items()},
               quick=QUICK, epochs=EPOCHS, seeds=SEEDS,
               parameters={"baseline": model.n_parameters(), "4 layers": DeltaHModel(cfg4).n_parameters()},
               best_epochs={k: [r[2] for r in v] for k, v in runs.items()},                             # counted from 0
               test_rms={F: {m_: {"diag": float(tab["rms_diag"].loc[F, m_]), "coup": float(tab["rms_coup"].loc[F, m_])} for m_ in MODEL_WORDS}
                         for F in FAMILIES},
               pair_ap={"baseline": aps["baseline"], "4 layers": aps["4 layers"], "resonance-rule": ap_rule},
               final_val_loss={k: [r[1]["val"][r[2]] for r in v] for k, v in runs.items()},
               # per epoch, for the reading below and the report
               loss_curves={k: [{"train": r[1]["train"], "val": r[1]["val"]} for r in v] for k, v in runs.items()})
RESULTS = Path("results_quick.json" if QUICK else "results.json")      # the pipeline check never overwrites a result
RESULTS.write_text(json.dumps(results, indent=1), encoding="utf-8"); print(RESULTS.name, "written")""")

cells.append(new_markdown_cell(f"{cr.READING_HEADING}\n\n{PLACEHOLDER}", metadata={"tags": [READING_TAG]}))
cells.append(new_markdown_cell(f"{cr.SUMMARY_HEADING}\n\n{PLACEHOLDER}", metadata={"tags": [SUMMARY_TAG]}))


def check_cells(notebook_cells: list) -> None:
    """Compiles every code cell, IPython magics left out, so a queued execution cannot fail on a syntax error."""
    for index, cell in enumerate(notebook_cells, start=1):
        if cell.cell_type == "code":
            source = "\n".join(line for line in cell.source.splitlines() if not line.lstrip().startswith("%"))
            compile(source, f"<cell {index}>", "exec")


def cell_reporter(phase: str):
    """An nbclient hook printing one flushed line per cell: the cells run inside one library call, so the watch sees no other output."""
    def report(cell, cell_index: int, **_) -> None:
        print(f"[m05nb] cell {cell_index + 1}/{len(cells)} {phase}", flush=True)
    return report


def parse_mode(arguments: list[str]) -> tuple[str, Path | None]:
    """The one thing this call does — execute, check-only, refill or draft-to — and the draft's path; anything else is refused."""
    if not arguments:
        return "execute", None
    if arguments in (["--check-only"], ["--refill"]):
        return arguments[0].removeprefix("--"), None
    if len(arguments) == 2 and arguments[0] == "--draft-to" and not arguments[1].startswith("--"):
        if Path(arguments[1]).resolve() == NOTEBOOK.resolve():
            raise SystemExit(f"--draft-to refused: {arguments[1]} is the stored notebook, and a draft holds no outputs")
        return "draft-to", Path(arguments[1])
    raise SystemExit(f"{USAGE}\nnot understood: {' '.join(arguments)}")


def fill_closing_cells(notebook: nbformat.NotebookNode, recorded: dict) -> None:
    """Writes the reading and the summary into their tagged cells from a results record; both texts are built before a cell changes."""
    texts = {READING_TAG: cr.reading_text(recorded), SUMMARY_TAG: cr.summary_text(recorded)}
    for cell in notebook.cells:
        for tag in cell.metadata.get("tags", []):
            if tag in texts:
                cell.source = texts.pop(tag)
    if texts:
        raise SystemExit(f"closing cells not found for {sorted(texts)}")


def refill(notebook_path: Path, results_path: Path) -> None:
    """Rewrites the stored notebook's closing cells from the results record of its own execution; nothing is executed. A record of
    another execution is refused, and so is one without loss curves (`comparison_read.reading_text`)."""
    recorded = json.loads(results_path.read_text(encoding="utf-8"))
    stored = nbformat.read(notebook_path, as_version=4)
    lacking = cr.stored_output_mismatches(cr.notebook_output_text(stored), recorded)
    if lacking:
        raise SystemExit(f"--refill refused: {results_path.name} is not the record of the execution stored in {notebook_path.name}; "
                         f"the stored outputs lack {'; '.join(lacking)}")
    fill_closing_cells(stored, recorded)
    refilled = notebook_path.with_name("deep_learning.refilling.ipynb")
    nbformat.write(stored, refilled)
    os.replace(refilled, notebook_path)
    print(f"refilled the closing cells of {notebook_path} from {results_path.name}; nothing executed")


def require_figures(staging: Path) -> None:
    """Stops when the execution did not leave every figure the report embeds."""
    absent = [name for name in FIGURE_FILES if not (staging / name).is_file()]
    if absent:
        raise SystemExit(f"the execution left no {', '.join(absent)} in {staging}; the stored figures are unchanged")


def promote_figures(staging: Path, target: Path) -> None:
    """Moves a successful full run's figures over the stored ones; every figure must be there before the first is moved."""
    require_figures(staging)
    for name in FIGURE_FILES:
        os.replace(staging / name, target / name)
    staging.rmdir()


@contextlib.contextmanager
def kernel_figures(folder_name: str) -> Iterator[None]:
    """Names the figure folder for the kernel an execution starts (the setup cell reads the variable) and puts the variable back."""
    before = os.environ.get(FIGURES_VARIABLE)
    os.environ[FIGURES_VARIABLE] = folder_name
    try:
        yield
    finally:
        if before is None:
            del os.environ[FIGURES_VARIABLE]
        else:
            os.environ[FIGURES_VARIABLE] = before


def run_cells(notebook: nbformat.NotebookNode, folder: Path) -> None:
    """Executes every cell, in a kernel started in `folder`."""
    NotebookClient(notebook, timeout=10800, kernel_name="python3", resources={"metadata": {"path": str(folder)}},
                   on_cell_start=cell_reporter("start"), on_cell_executed=cell_reporter("done")).execute()


def restore_record(path: Path, before: bytes | None) -> None:
    """Puts a results record back as it was before a failed run: its bytes of then, or no file when there was none."""
    if before is None:
        path.unlink(missing_ok=True)
        return
    restoring = path.with_name(path.name + ".restoring")
    restoring.write_bytes(before)
    os.replace(restoring, path)


def execute(notebook: nbformat.NotebookNode, quick: bool, folder: Path = HERE,
            run: Callable[[nbformat.NotebookNode, Path], None] = run_cells) -> None:
    """Executes the notebook and replaces the stored notebook and figures only after the execution, the closing cells and the figures
    succeeded (a failed run once left the notebook without outputs). On any failure after the start the results record is put back,
    nothing stored is touched, and the notebook as far as it was executed stays under the building name. A quick check is written beside
    the stored result and replaces nothing."""
    building = folder / BUILDING_NAME
    results = folder / ("results_quick.json" if quick else "results.json")
    staging = folder / (QUICK_FIGURES_NAME if quick else STAGING_NAME)
    results_before = results.read_bytes() if results.is_file() else None
    nbformat.write(notebook, building)
    try:
        with kernel_figures(staging.name):
            run(notebook, folder)
        nbformat.write(notebook, building)     # executed, closing cells not yet written: what stays on disk when their text is refused
        fill_closing_cells(notebook, json.loads(results.read_text(encoding="utf-8")))
        require_figures(staging)
    except BaseException:
        nbformat.write(notebook, building)     # after a cell error: the outputs up to that cell
        restore_record(results, results_before)
        print(f"FAILED: the stored notebook, {FIGURES.name}/ and {results.name} are as they were before this run; the notebook as far as "
              f"it was executed is {building}", flush=True)
        raise
    nbformat.write(notebook, building)
    if quick:
        os.replace(building, folder / QUICK_NOTEBOOK_NAME)
        print(f"pipeline check executed; written beside the stored notebook: {QUICK_NOTEBOOK_NAME}, figures in {QUICK_FIGURES_NAME}/")
        return
    promote_figures(staging, folder / FIGURES.name)
    os.replace(building, folder / NOTEBOOK.name)
    print("executed and written:", folder / NOTEBOOK.name)


def main(arguments: list[str]) -> None:
    mode, draft_path = parse_mode(arguments)
    quick = os.environ.get("M05_QUICK") == "1"
    if mode == "refill" and quick:
        raise SystemExit("--refill rewrites the closing cells of the stored result from results.json; it is refused under M05_QUICK=1")
    notebook = new_notebook(cells=cells, metadata={"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"}})
    if mode == "check-only":
        check_cells(notebook.cells)
        print(f"check-only: {len(notebook.cells)} cells, every code cell compiles; nothing written")
    elif mode == "refill":
        refill(NOTEBOOK, HERE / "results.json")
    elif mode == "draft-to":
        nbformat.write(notebook, draft_path)
        print(f"draft: {len(notebook.cells)} cells written to {draft_path}")
    else:
        execute(notebook, quick)


if __name__ == "__main__":
    main(sys.argv[1:])
