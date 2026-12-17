#!/usr/bin/env python
"""Writes and executes the Module 06 notebook `generative_model.ipynb` from the source cells kept here.

The notebook is the whole generative system in its own cells (Rubrics/06, Tasks 1–5): the task and the model choice · the dataset
loaded and inspected · the tokenizer · the full architecture definition · the training function with its loss and optimizer, run live
on a small part of the data · the four fully trained models loaded from `notebook/weights/` with their per-epoch logs · samples
generated and evaluated in this execution · failure cases · the conditioning change · ethics · a 4–6 sentence summary as the last cell.
No cell imports project code: what the notebook runs is what it shows.

The four full trainings (20 epochs on the whole training split, hours each on a CPU) are not repeated by an execution; their weights
and logs are files of the repository. Everything that is generated and measured is computed in the execution itself.

Results go to `notebook/results.json`; the reading of the outputs and the summary are written from that record after the execution by
`reading_text` and `summary_text` below, and `make_summary.py` words the report from the same record.

A full run's figures go to `figures_building/` and are moved into `figures/` (which the report embeds) only after the execution and
the closing cells have succeeded, like the notebook itself. When anything fails after the execution has started, the stored notebook,
`figures/` and `results.json` are as they were before the run, and the notebook as far as it was executed stays on disk as
`generative_model.building.ipynb`. M06_QUICK=1 is a pipeline check (a shorter demonstration, fewer samples): results to
`results_quick.json`, figures to `figures_quick/`, the notebook to `generative_model.quick.ipynb`, never a result.

Run:  python notebook/make_notebook.py   with exactly one of: no flag (execute) · `--check-only` (compile every code cell, write
nothing) · `--refill` (rewrite the stored notebook's text cells from this builder and results.json, execute nothing) · `--draft-to PATH` (write
the unexecuted notebook to PATH and nothing else). While executing, one `[m06nb] cell i/n start|done` line per cell for the run's watch.
"""
import contextlib
import csv
import gzip
import hashlib
import json
import os
import shutil
import sys
from collections.abc import Callable, Iterator
from pathlib import Path

import nbformat
from nbclient import NotebookClient
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook

HERE = Path(__file__).resolve().parent
USAGE = "usage: python notebook/make_notebook.py [--check-only | --refill | --draft-to PATH]"
DATASET_STEM = "pubchem_aromatics_2026-09-24"
DATA = HERE.parent / "data"
NOTEBOOK = HERE / "generative_model.ipynb"
FIGURES = HERE / "figures"
STAGING_NAME = "figures_building"
QUICK_FIGURES_NAME = "figures_quick"
BUILDING_NAME = "generative_model.building.ipynb"
QUICK_NOTEBOOK_NAME = "generative_model.quick.ipynb"
FIGURES_VARIABLE = "M06_FIGURES"   # the setup cell writes its figures to the folder this names, when it is set
FIGURE_FILES = ("dataset.png", "training_curves.png", "distribution_match.png")
READING_TAG = "reading"
SUMMARY_TAG = "summary"
READING_HEADING = "## 6. What the outputs show"
SUMMARY_HEADING = "## 8. Summary"
PLACEHOLDER = "*Written from `results.json` after the execution; this notebook has not been executed yet.*"
STORED_TEXT_NOTE = ("*Sections 6 and 8 are text, written from the numbers of the run that is stored in this notebook. Running the "
                    "notebook again computes the cells above anew and does not rewrite these two.*")
QUICK_NOTE = "*A pipeline check with a shorter demonstration and fewer samples: these numbers are not a result.*"
# the reasons a string is no molecule, as the evaluation cell names them
UNREADABLE, IMPOSSIBLE, EMPTY = "not readable as SMILES", "readable, but chemically impossible", "an empty string"
DIGEST_LABEL = "results record, sha256:"
FAILED_SUFFIX = ".failed.json"                      # beside results.json: the record of a run that failed after writing it
MODEL_NAMES = ("seed0", "seed1", "seed2", "conditioned")
THRESHOLDS = {"validity": 0.85, "uniqueness": 0.95, "novelty": 0.50, "scaffold_novelty": 0.30, "memorisation": 0.10,
              "project_fit": (0.30, 0.60), "seed_spread_validity": 0.03, "obedience": 0.80}
REQUEST_WORDS = {"<r2>": "two rings", "<r3>": "three rings", "<r4+>": "four or more rings", "<hnone>": "no nitrogen, oxygen or sulfur",
                 "<hN>": "nitrogen", "<hO>": "oxygen", "<hS>": "sulfur"}
CRITERION_WORDS = {"validity": "validity", "uniqueness": "uniqueness", "novelty": "novelty", "scaffold_novelty": "scaffold novelty",
                   "memorisation": "memorisation", "project_fit": "project fit", "seed_spread_validity": "the spread of validity over the models",
                   "obedience": "obedience"}


def dataset_row_count() -> int:
    """The number of molecules in the committed dataset parts, for the notebook's opening text."""
    parts = sorted(DATA.glob(f"{DATASET_STEM}.part*.csv.gz"))
    if not parts:
        raise SystemExit(f"no dataset parts {DATASET_STEM}.part*.csv.gz in {DATA}")
    total = 0
    for part in parts:
        with gzip.open(part, "rt", encoding="utf-8", newline="") as handle:
            total += sum(1 for _ in csv.DictReader(handle))
    return total


def training_records() -> dict[str, dict]:
    """The per-epoch records of the four fully trained models, as the notebook loads them."""
    return {name: json.loads((HERE / "weights" / f"{name}.json").read_text(encoding="utf-8")) for name in MODEL_NAMES}


def hours_of(record: dict) -> float:
    return sum(row["seconds"] for row in record["history"]) / 3600


def kept_epoch(history: list[dict]) -> int:
    """The epoch a model's weights are from: the last one that improved the validation loss by more than the margin."""
    return max(row["epoch"] for row in history if row["improved"])


def require_records_as_worded(records: dict[str, dict]) -> None:
    """Section 3's reading says that every full run went through all its epochs; refused when a record differs."""
    for name, record in records.items():
        if len(record["history"]) != FULL_EPOCHS:
            raise SystemExit(f"{name}: {len(record['history'])} epochs, not {FULL_EPOCHS}; section 3's reading of the curves must be reworded")


FULL_EPOCHS = 20
N_ROWS = dataset_row_count()
RECORDS = training_records()
require_records_as_worded(RECORDS)
KEPT_LOW = min(kept_epoch(record["history"]) for record in RECORDS.values())
KEPT_HIGH = max(kept_epoch(record["history"]) for record in RECORDS.values())
HOURS_LOW = round(min(hours_of(record) for record in RECORDS.values()))
HOURS_HIGH = round(max(hours_of(record) for record in RECORDS.values()))
N_TOKENS = len(RECORDS["seed0"]["vocab"])
N_CHEMICAL = sum(not token.startswith("<") for token in RECORDS["seed0"]["vocab"])
cells: list = []


def md(s: str) -> None:
    cells.append(new_markdown_cell(s))


def code(s: str) -> None:
    cells.append(new_code_cell(s))


# ---------------------------------------------------------------------------------------------------------------------------------
# The code cells that define the system. They are constants so that tests/test_m06_make_notebook.py can run them without a kernel.
# ---------------------------------------------------------------------------------------------------------------------------------

SETUP_CELL = f'''import copy
import hashlib
import json
import math
import os
import random
import re
import time
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
import torch
import torch.nn as nn
import torch.nn.functional as F
from IPython.display import display
from rdkit import Chem, DataStructs, RDLogger
from rdkit.Chem import Draw, rdFingerprintGenerator
from rdkit.Chem.Scaffolds import MurckoScaffold

%matplotlib inline
RDLogger.DisableLog("rdApp.*")                      # RDKit reports every string it cannot read; the notebook counts them instead
QUICK = os.environ.get("M06_QUICK") == "1"          # pipeline check only: a shorter demonstration and fewer samples, never a result
torch.set_num_threads(int(os.environ.get("M06_THREADS", "4")))
DATA = Path("..") / "data"
DATASET_STEM = "{DATASET_STEM}"
WEIGHTS = Path("weights")
FIG = Path(os.environ.get("{FIGURES_VARIABLE}", "{QUICK_FIGURES_NAME}" if QUICK else "{FIGURES.name}"))
FIG.mkdir(exist_ok=True)
MAX_LEN = 96                                        # tokens per molecule, start and end marks included
N_SAMPLES = 300 if QUICK else 10000                 # samples per model and temperature
N_PER_REQUEST = 40 if QUICK else 500                # samples per conditioning request
print("pipeline check, not a result" if QUICK else "full evaluation", "| torch", torch.__version__, "| threads", torch.get_num_threads(),
      "| samples per model", N_SAMPLES)'''

DATA_CELL = '''def read_dataset(folder, stem):
    """The dataset as one table, read from its gzip parts in order (each part carries the header)."""
    parts = sorted(folder.glob(f"{stem}.part*.csv.gz"), key=lambda path: int(path.name.split(".part")[1].split(".")[0]))
    if not parts:
        raise FileNotFoundError(f"no {stem}.part*.csv.gz in {folder}")
    return pd.concat([pd.read_csv(part, keep_default_na=False) for part in parts], ignore_index=True)


def murcko_scaffold(smiles):
    """The molecule's ring skeleton with the chains that link its rings, side chains removed, written as a SMILES string."""
    return Chem.MolToSmiles(MurckoScaffold.GetScaffoldForMol(Chem.MolFromSmiles(smiles)))


def split_of(scaffold):
    """Training, validation or test (80/10/10) from a hash of the scaffold, so that one scaffold never lies in two parts."""
    bucket = int(hashlib.sha1(scaffold.encode("utf-8")).hexdigest()[:8], 16) % 100
    return "train" if bucket < 80 else "val" if bucket < 90 else "test"'''

TOKEN_CELL = r'''TOKEN_PATTERN = re.compile(r"Cl|\[[^\]]+\]|.")             # chlorine and a bracketed atom are one token each, everything else one character
PAD, BOS, EOS = "<pad>", "<bos>", "<eos>"           # padding, start of a molecule, end of a molecule
RING_TOKENS = ("<r2>", "<r3>", "<r4+>")             # conditioning (section 5): two, three, four or more aromatic rings
HETERO_TOKENS = ("<hN>", "<hO>", "<hS>", "<hnone>", "<hmixed>")
BRACKET_ELEMENT = re.compile(r"\[\d*([A-Z][a-z]?|[a-z]{1,2})")
NOT_HETERO = {"c", "h", "f", "cl"}                  # carbon and hydrogen, and the halogens, do not make a heteroatom class


def tokenize(smiles):
    return TOKEN_PATTERN.findall(smiles)


def ring_class(n_aromatic_rings):
    return "<r2>" if n_aromatic_rings <= 2 else "<r3>" if n_aromatic_rings == 3 else "<r4+>"


def hetero_class(smiles):
    """The heteroatom class of a molecule as a conditioning token: none, the one element (N, O or S), or mixed."""
    elements = set()
    for token in tokenize(smiles):
        if token.startswith("["):
            match = BRACKET_ELEMENT.match(token)
            if match:
                elements.add(match.group(1).lower())
        elif token == "Cl" or (len(token) == 1 and token.isalpha()):
            elements.add(token.lower())
    hetero = elements - NOT_HETERO
    if not hetero:
        return "<hnone>"
    return f"<h{sorted(hetero)[0].upper()}>" if len(hetero) == 1 else "<hmixed>"


class Vocab:
    """The token list of a model, with the lookup in both directions."""

    def __init__(self, tokens):
        self.tokens = list(tokens)
        self.index = {token: i for i, token in enumerate(self.tokens)}
        if self.index[PAD] != 0:
            raise ValueError("the padding token must have index 0: the loss ignores index 0")

    @classmethod
    def from_smiles(cls, smiles_list, conditioning=False):
        seen = set()
        for smiles in smiles_list:
            seen.update(tokenize(smiles))
        extra = list(RING_TOKENS + HETERO_TOKENS) if conditioning else []
        return cls([PAD, BOS, EOS] + extra + sorted(seen))

    def encode(self, smiles, prefix=()):
        """Token indices padded to MAX_LEN, or None when the molecule does not fit."""
        ids = [self.index[t] for t in (BOS, *prefix, *tokenize(smiles), EOS)]
        return ids + [0] * (MAX_LEN - len(ids)) if len(ids) <= MAX_LEN else None

    def decode(self, ids):
        """The string a row of sampled indices spells, up to its end mark."""
        end = self.index[EOS]
        return "".join(self.tokens[i] for i in ids[: ids.index(end) if end in ids else len(ids)])

    def start(self, prefix=()):
        return [self.index[t] for t in (BOS, *prefix)]

    def never_sampled(self):
        """Indices of the marks that are no part of a molecule; the sampler may end a string but never write one of these."""
        return [i for i, token in enumerate(self.tokens) if token.startswith("<") and token != EOS]'''

MODEL_CELL = '''class Block(nn.Module):
    """One Transformer block: self-attention and a feed-forward layer, each added to its input, with the normalisation first."""

    def __init__(self, d, heads, ff, dropout):
        super().__init__()
        self.ln1 = nn.LayerNorm(d)
        self.attn = nn.MultiheadAttention(d, heads, dropout=dropout, batch_first=True)
        self.ln2 = nn.LayerNorm(d)
        self.ff = nn.Sequential(nn.Linear(d, ff), nn.GELU(), nn.Dropout(dropout), nn.Linear(ff, d), nn.Dropout(dropout))

    def forward(self, x, causal):
        h = self.ln1(x)
        attended, _ = self.attn(h, h, h, attn_mask=causal, need_weights=False)
        x = x + attended
        return x + self.ff(self.ln2(x))

    def step(self, x_new, memory):
        """The block's output for one new position: `memory` holds the normalised inputs of the earlier positions, so that
        sampling does not recompute them at every step. Returns the output and the memory with the new position added."""
        h = self.ln1(x_new)
        memory = h if memory is None else torch.cat([memory, h], dim=1)
        attended, _ = self.attn(h, memory, memory, need_weights=False)
        x = x_new + attended
        return x + self.ff(self.ln2(x)), memory


class SmilesTransformer(nn.Module):
    """A decoder-only Transformer over SMILES tokens: every position sees the tokens before it and predicts the next one."""

    def __init__(self, vocab_size, max_len=MAX_LEN, d=256, heads=4, layers=4, ff=1024, dropout=0.1):
        super().__init__()
        self.tok = nn.Embedding(vocab_size, d)
        self.pos = nn.Embedding(max_len, d)
        self.drop = nn.Dropout(dropout)
        self.blocks = nn.ModuleList([Block(d, heads, ff, dropout) for _ in range(layers)])
        self.ln = nn.LayerNorm(d)
        self.head = nn.Linear(d, vocab_size, bias=False)
        self.max_len = max_len
        self.apply(self._init)

    @staticmethod
    def _init(module):
        if isinstance(module, (nn.Linear, nn.Embedding)):
            nn.init.normal_(module.weight, std=0.02)
        if isinstance(module, nn.Linear) and module.bias is not None:
            nn.init.zeros_(module.bias)

    def forward(self, ids):
        """Logits for the next token at every position of a batch of index rows."""
        length = ids.shape[1]
        x = self.drop(self.tok(ids) + self.pos(torch.arange(length))[None])
        causal = torch.triu(torch.ones(length, length, dtype=torch.bool), diagonal=1)      # True: this later position is hidden
        for block in self.blocks:
            x = block(x, causal)
        return self.head(self.ln(x))

    def loss(self, ids):
        """Next-token cross-entropy, in nats per token, with the padding left out."""
        logits = self(ids[:, :-1])
        return F.cross_entropy(logits.reshape(-1, logits.size(-1)), ids[:, 1:].reshape(-1), ignore_index=0)

    def step(self, tokens, position, memories):
        """Logits for the token after `tokens` (one new token per string, at `position`); `memories` is one entry per block."""
        x = self.drop(self.tok(tokens) + self.pos(torch.tensor([position])))[:, None]
        for i, block in enumerate(self.blocks):
            x, memories[i] = block.step(x, memories[i])
        return self.head(self.ln(x))[:, 0]

    @torch.no_grad()
    def sample(self, n, start, end, never, temperature=1.0, generator=None):
        """Writes `n` strings token by token: each begins with the indices in `start`, the next token is drawn from the model's
        distribution sharpened or flattened by the temperature, and a string is finished at `end`; the indices in `never` are not
        drawn. Returns the drawn indices, one row per string, padded with 0 after the end mark."""
        if self.training:
            raise RuntimeError("sample() needs the model in evaluation mode: model.eval()")
        memories = [None] * len(self.blocks)
        for position, token in enumerate(start):
            logits = self.step(torch.full((n,), token), position, memories)
        drawn = []
        done = torch.zeros(n, dtype=torch.bool)
        for position in range(len(start), self.max_len):
            logits[:, never] = -math.inf
            probabilities = F.softmax(logits / max(temperature, 1e-6), dim=-1)
            token = torch.multinomial(probabilities, 1, generator=generator).squeeze(1)
            token = torch.where(done, torch.zeros_like(token), token)
            drawn.append(token)
            done |= token == end
            if bool(done.all()):
                break
            logits = self.step(token, position, memories)
        return torch.stack(drawn, dim=1)

    def n_params(self):
        return sum(p.numel() for p in self.parameters())'''

TRAIN_CELL = '''@dataclass(frozen=True)
class TrainConfig:
    """The training recipe. The defaults are the recipe of the four full models."""
    epochs: int = 20
    batch_size: int = 128
    learning_rate: float = 3e-4
    warmup_steps: int = 500
    weight_decay: float = 0.01
    clip_norm: float = 1.0
    patience: int = 3            # early stopping: epochs without a better validation loss before training ends
    min_delta: float = 1e-4      # what counts as better
    validity_samples: int = 200  # strings sampled after every epoch to follow validity


def canonical(smiles):
    """RDKit's standard spelling of a molecule, or None when the string is not a molecule."""
    mol = Chem.MolFromSmiles(smiles)
    return Chem.MolToSmiles(mol) if mol is not None and mol.GetNumAtoms() > 0 else None


def encode_frame(frame, vocab, conditioning):
    """The frame's molecules as one tensor of token indices; molecules longer than MAX_LEN are left out and counted."""
    rows = []
    for smiles, n_rings in zip(frame.smiles, frame.n_arom_rings):
        prefix = (ring_class(n_rings), hetero_class(smiles)) if conditioning else ()
        rows.append(vocab.encode(smiles, prefix))
    kept = [row for row in rows if row is not None]
    return torch.tensor(kept, dtype=torch.long), len(rows) - len(kept)


def learning_rate_at(step, total_steps, cfg):
    """Linear warm-up to the full rate, then a cosine decay to zero at the last step."""
    warmup = min(1.0, (step + 1) / cfg.warmup_steps)
    return cfg.learning_rate * warmup * 0.5 * (1 + math.cos(math.pi * min(1.0, step / total_steps)))


def generate(model, vocab, n, temperature=1.0, prefix=(), seed=0, chunk=500):
    """`n` sampled strings, in chunks that each have their own seeded generator, so that a sample set can be reproduced."""
    strings = []
    for first in range(0, n, chunk):
        generator = torch.Generator().manual_seed(seed * 7919 + first)
        ids = model.sample(min(chunk, n - first), vocab.start(prefix), vocab.index[EOS], vocab.never_sampled(), temperature, generator)
        strings += [vocab.decode(row) for row in ids.tolist()]
    return strings


def train(train_frame, val_frame, vocab, cfg, seed, conditioning=False):
    """Trains a new model and returns it with the weights of the last epoch that lowered the validation loss by more than
    cfg.min_delta, with one record per epoch."""
    torch.manual_seed(seed)
    x_train, dropped_train = encode_frame(train_frame, vocab, conditioning)
    x_val, dropped_val = encode_frame(val_frame, vocab, conditioning)
    if not len(x_train) or not len(x_val):
        raise ValueError("training needs at least one molecule that fits the context in the training and in the validation frame")
    model = SmilesTransformer(len(vocab.tokens))
    optimizer = torch.optim.AdamW(model.parameters(), lr=cfg.learning_rate, weight_decay=cfg.weight_decay)
    total_steps = max(1, cfg.epochs * math.ceil(len(x_train) / cfg.batch_size))
    print(f"training on {len(x_train):,} molecules ({dropped_train} too long), validating on {len(x_val):,} ({dropped_val} too long); "
          f"{model.n_params():,} parameters; seed {seed}")
    history, best_loss, best_state, epochs_without_gain, step = [], math.inf, None, 0, 0
    for epoch in range(1, cfg.epochs + 1):
        model.train()
        started, loss_sum, n_batches = time.time(), 0.0, 0
        order = torch.randperm(len(x_train))
        for first in range(0, len(x_train), cfg.batch_size):
            for group in optimizer.param_groups:
                group["lr"] = learning_rate_at(step, total_steps, cfg)
            loss = model.loss(x_train[order[first:first + cfg.batch_size]])
            optimizer.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), cfg.clip_norm)
            optimizer.step()
            step += 1
            loss_sum += loss.item()
            n_batches += 1
        model.eval()
        with torch.no_grad():
            batch_losses = [float(model.loss(x_val[first:first + cfg.batch_size])) for first in range(0, len(x_val), cfg.batch_size)]
        val_loss = float(np.mean(batch_losses))
        if not math.isfinite(val_loss):
            raise RuntimeError(f"the validation loss of epoch {epoch} is {val_loss}: training has diverged")
        sampled = generate(model, vocab, cfg.validity_samples, seed=seed * 1000 + epoch, chunk=cfg.validity_samples)
        validity = sum(canonical(s) is not None for s in sampled) / len(sampled)
        improved = val_loss < best_loss - cfg.min_delta
        history.append({"epoch": epoch, "train_loss": loss_sum / n_batches, "val_loss": val_loss, "validity": validity,
                        "improved": improved, "seconds": round(time.time() - started, 1)})
        print(f"epoch {epoch:2d}: train loss {loss_sum / n_batches:.3f}  validation loss {val_loss:.3f}  "
              f"valid among {cfg.validity_samples} samples {validity:.2f}  ({time.time() - started:.0f} s)")
        if improved:
            best_loss, best_state, epochs_without_gain = val_loss, copy.deepcopy(model.state_dict()), 0
        else:
            epochs_without_gain += 1
            if epochs_without_gain >= cfg.patience:
                print(f"stopped early: no better validation loss for {cfg.patience} epochs")
                break
    model.load_state_dict(best_state)                # the weights of the last epoch that improved the validation loss
    return model, history'''

EVAL_CELL = '''ELEMENTS = {"C", "H", "N", "O", "S", "F", "Cl"}       # the elements of the dataset
MAX_HEAVY = 30                                       # the dataset's size limit, in atoms other than hydrogen


def aromatic_rings(mol):
    """The rings whose bonds are all aromatic, each as the set of its bond indices."""
    return [set(ring) for ring in mol.GetRingInfo().BondRings() if all(mol.GetBondWithIdx(b).GetIsAromatic() for b in ring)]


def descriptors(smiles):
    """Three counts of a molecule: atoms other than hydrogen, aromatic rings, atoms other than carbon and hydrogen."""
    mol = Chem.MolFromSmiles(smiles)
    return mol.GetNumHeavyAtoms(), len(aromatic_rings(mol)), sum(atom.GetSymbol() not in ("C", "H") for atom in mol.GetAtoms())


def outside_family(smiles):
    """Why a molecule is not of the kind the dataset holds, or None when it is: a charged atom, an element outside the
    dataset's, more than MAX_HEAVY heavy atoms, or no two aromatic rings that share a bond."""
    mol = Chem.MolFromSmiles(smiles)
    if any(atom.GetFormalCharge() for atom in mol.GetAtoms()):
        return "a charged atom"
    if not {atom.GetSymbol() for atom in mol.GetAtoms()} <= ELEMENTS:
        return "an element outside the dataset's"
    if mol.GetNumHeavyAtoms() > MAX_HEAVY:
        return f"more than {MAX_HEAVY} heavy atoms"
    rings = aromatic_rings(mol)
    if not any(a & b for i, a in enumerate(rings) for b in rings[i + 1:]):
        return "no fused aromatic rings"
    return None


def distribution_distance(a, b):
    """The Wasserstein-1 distance between two samples of a count: the mean gap between their quantiles, in the count's unit."""
    quantiles = np.linspace(0, 1, 201)
    return float(np.mean(np.abs(np.quantile(np.asarray(a, float), quantiles) - np.quantile(np.asarray(b, float), quantiles))))


def share(part, whole):
    """The size of a part as a fraction of the whole it is counted in."""
    if not whole:
        raise ValueError("a share of nothing: the whole is empty")
    return len(part) / len(whole)


def evaluate_samples(samples, train_set, train_scaffolds, test_counts):
    """The metrics of one sample set, and the groups they are counted from. A set without a valid molecule has a validity of 0
    and no other metric; a set without a new molecule has no project fit."""
    spelled = [canonical(s) for s in samples]
    valid = [c for c in spelled if c is not None]
    invalid = [s for s, c in zip(samples, spelled) if c is None]
    unique = sorted(set(valid))
    novel = [s for s in unique if s not in train_set]
    new_scaffold = [s for s in novel if murcko_scaffold(s) not in train_scaffolds]
    memorised = [s for s in valid if s in train_set]
    fitting = [s for s in novel if outside_family(s) is None]
    groups = {"invalid": invalid, "unique": unique, "novel": novel, "memorised": sorted(set(memorised)), "fitting": fitting}
    metrics = {"n_samples": len(samples), "validity": share(valid, samples)}
    if valid:
        metrics.update(uniqueness=share(unique, valid), novelty=share(novel, unique), scaffold_novelty=share(new_scaffold, unique),
                       memorisation=share(memorised, samples))
        counts = np.array([descriptors(s) for s in unique])
        for column, name in enumerate(("heavy_atoms", "aromatic_rings", "heteroatoms")):
            metrics[f"distance_{name}"] = distribution_distance(counts[:, column], test_counts[:, column])
    if novel:
        metrics["project_fit"] = share(fitting, novel)
    return metrics, groups


def count_obeyed(samples, requested_ring, requested_hetero):
    """How many of the samples are valid molecules, and how many of those have the ring class and heteroatom class asked for.
    A molecule with fewer than two aromatic rings obeys no request: the smallest ring class asks for two."""
    valid = [c for c in (canonical(s) for s in samples) if c is not None]
    obeyed = [c for c in valid if descriptors(c)[1] >= 2 and ring_class(descriptors(c)[1]) == requested_ring
              and hetero_class(c) == requested_hetero]
    return len(obeyed), len(valid)


UNREADABLE, IMPOSSIBLE, EMPTY = "not readable as SMILES", "readable, but chemically impossible", "an empty string"


def why_invalid(string):
    """Why a sampled string is no molecule: it is empty, RDKit cannot read it at all, or it reads but cannot exist as written."""
    if not string:
        return EMPTY
    return UNREADABLE if Chem.MolFromSmiles(string, sanitize=False) is None else IMPOSSIBLE


AT_LEAST = ("validity", "uniqueness", "novelty", "scaffold_novelty", "obedience")
AT_MOST = ("memorisation", "seed_spread_validity")
DISTANCE_KEYS = ("distance_heavy_atoms", "distance_aromatic_rings", "distance_heteroatoms")


def seed_means(per_seed):
    """Each metric as the mean over the seeds' sample sets, and the spread of validity between the seeds."""
    if any(set(m) != set(per_seed[0]) for m in per_seed):
        raise ValueError("the seeds' sample sets do not hold the same metrics: a mean over them would leave a threshold unread")
    mean = {k: float(np.mean([m[k] for m in per_seed])) for k in per_seed[0] if k not in ("n_samples", "seconds")}
    mean["seed_spread_validity"] = max(m["validity"] for m in per_seed) - min(m["validity"] for m in per_seed)
    return mean


def read_thresholds(measured, thresholds):
    """Whether each measured value meets its threshold: at least, at most, or within the range for the project fit."""
    verdict = {}
    for name, value in measured.items():
        if name in AT_LEAST:
            verdict[name] = bool(value >= thresholds[name])
        elif name in AT_MOST:
            verdict[name] = bool(value <= thresholds[name])
        elif name == "project_fit":
            verdict[name] = bool(thresholds[name][0] <= value <= thresholds[name][1])
    return verdict


def baseline_rule(model, baseline):
    """The rule for the control: the model beats it by at least 0.25 in validity and 0.15 in project fit, and is closer to the
    test part on all three counts."""
    absent = [k for k in ("project_fit", *DISTANCE_KEYS) if k not in baseline]
    if absent:
        raise RuntimeError(f"the baseline's samples give no {', '.join(absent)}: too few are valid, new molecules to read the rule")
    check = {"validity_margin": model["validity"] - baseline["validity"],
             "project_fit_margin": model["project_fit"] - baseline["project_fit"],
             "closer_on_all_counts": all(model[k] < baseline[k] for k in DISTANCE_KEYS)}
    check["beaten"] = bool(check["validity_margin"] >= 0.25 and check["project_fit_margin"] >= 0.15 and check["closer_on_all_counts"])
    return check'''

BASELINE_CELL = '''NGRAM_ORDER = 5


def fit_ngrams(smiles_list, order):
    """Counts of the next token after every context of 0 to order - 1 tokens: a model that only counts."""
    counts = [defaultdict(Counter) for _ in range(order)]
    for smiles in smiles_list:
        tokens = [BOS] * (order - 1) + tokenize(smiles) + [EOS]
        for i in range(order - 1, len(tokens)):
            for k in range(order):
                counts[k][tuple(tokens[i - k:i])][tokens[i]] += 1
    return counts


def sample_ngram(counts, order, rng):
    """One string drawn token by token from the counts of the longest context that was seen in training."""
    context, out = [BOS] * (order - 1), []
    while len(out) < MAX_LEN:
        for k in range(order - 1, -1, -1):
            seen = counts[k].get(tuple(context[len(context) - k:]))
            if seen:
                break
        token = rng.choices(list(seen), weights=list(seen.values()))[0]
        if token == EOS:
            break
        out.append(token)
        context.append(token)
    return "".join(out)'''

# ---------------------------------------------------------------------------------------------------------------------------------
# The notebook, top to bottom.
# ---------------------------------------------------------------------------------------------------------------------------------

md(f"""# Module 06 — a generative model that writes new aromatic molecules: a character-level Transformer on SMILES

**Author:** Frederic Petrignani — the course's Project 5, Generative AI Applications (my Module 06)

**For a reader without chemistry.** A molecule can be written as a line of text, called a SMILES string: `c1ccccc1` is benzene, a ring
of six carbon atoms. This notebook trains a small language model on {N_ROWS:,} such lines, all of them real molecules from the public
PubChem database, and all of one kind: *fused aromatic* molecules, which hold flat rings of atoms that share an edge, as in naphthalene
(two rings). The model learns how these lines are written, one character after another, and then writes new ones. Chemistry software
(RDKit) checks every new line: is it a possible molecule at all, is it new, and does it resemble the real ones?

**The generative task.** Generate new fused-aromatic molecules as SMILES strings. The output is a sequence of characters that must
spell a valid molecule, should not be a copy of a training molecule, and should be of the same kind as the data. The purpose in my
capstone is a list of candidate molecules whose infrared spectra are worth computing next; a generated string is a proposal, never a
claim about a molecule.

**The approach: Transformer-based sequence generation.** Of the three approaches the project allows, this one fits the data most
directly: a molecule written as a string is a sequence of discrete tokens, and a decoder-only Transformer trained to predict the next
token is the standard generative model for such sequences. Its samples can be checked exactly (RDKit reads a string or does not), and its failures —
invalid strings, copies of the training data, too little variety — can all be counted. The model is written directly in PyTorch and
trained from scratch. The Hugging Face Transformers library is not used: its pretrained models and tokenizers are for natural
language, whereas this task has an alphabet of {N_CHEMICAL} chemical symbols and I start from no pretrained model, so the decoder is a few
dozen lines of PyTorch that this notebook shows in full.

**The dataset.** `data/{DATASET_STEM}.part*.csv.gz`: the PubChem records that contain one of nine fused-aromatic ring systems,
filtered to molecules of at most 30 atoms other than hydrogen, made of C, H, N, O, S, F and Cl, with at least two fused aromatic
rings. PubChem is a public database of molecules that chemists have deposited; the records are real, not synthetic and not generated
by an AI, and no earlier module of my capstone uses them. `data/README.md` gives the query, the filters with their counts, and the
checksums of the two files.

**What runs here, and what is loaded.** Every cell below runs in a top-to-bottom execution, in about 42 minutes on a laptop with four CPU threads.
Section 3 trains the model live on a small part of the data, to show the training code at work. The four models that the evaluation
uses were trained beforehand with the same recipe on the whole training split, {FULL_EPOCHS} epochs each, which takes between
{HOURS_LOW} and {HOURS_HIGH} hours per model on a CPU; the notebook loads their weights and their per-epoch records from `weights/`.
Everything that is generated
and measured from section 4 on is computed in the execution itself.

Sections: **Setup · 1 Load and inspect the data · 2 The model · 3 Training · 4 Sampling and evaluation · 5 The design change:
conditioning · 6 What the outputs show · 7 Ethics and responsible use · 8 Summary**.""")

md("## Setup")
code(SETUP_CELL)

md("## 1. Load and inspect the data")
code(DATA_CELL)
code("""started = time.time()
df = read_dataset(DATA, DATASET_STEM)
df["scaffold"] = [murcko_scaffold(s) for s in df.smiles]
df["split"] = [split_of(s) for s in df.scaffold]
split_counts = df.split.value_counts().to_dict()
print(f"{len(df):,} molecules loaded and split by scaffold in {time.time() - started:.0f} s")
print("split sizes:", split_counts, "| distinct scaffolds:", df.scaffold.nunique())
print("columns:", list(df.columns))
display(df[["cid", "smiles", "formula", "n_heavy", "n_arom_rings", "split"]].sample(8, random_state=0).reset_index(drop=True))""")
md("""Each row is one PubChem record: its identifier (`cid`), its SMILES string, its formula, the number of atoms other than hydrogen
(`n_heavy`) and the number of aromatic rings. The *scaffold* of a molecule is its ring skeleton with the side chains removed (the
Murcko scaffold). The split into training, validation and test parts is made by scaffold, so that a ring skeleton in the test part
never occurs in the training part. With a random split, near-copies of training molecules would sit in the test part and "new" would
mean less.""")
code(TOKEN_CELL)
code("""vocab = Vocab.from_smiles(df.smiles)
lengths = np.array([len(tokenize(s)) + 2 for s in df.smiles])              # + 2: the start and end marks
n_too_long = int((lengths > MAX_LEN).sum())
n_several_parts = int(df.smiles.str.contains(".", regex=False).sum())
print(f"vocabulary: {len(vocab.tokens)} tokens, of which {len(vocab.tokens) - 3} chemical:", " ".join(vocab.tokens[3:]))
print(f"tokens per molecule: median {np.median(lengths):.0f}, 95th percentile {np.percentile(lengths, 95):.0f}, longest {lengths.max()};"
      f" longer than {MAX_LEN}: {n_too_long}")
print(f"records of more than one part (a '.' in the string, as in a salt): {n_several_parts:,} ({100 * n_several_parts / len(df):.1f} %)")
example = df.smiles.iloc[1]
print("an example:", example, "→", tokenize(example), "→", vocab.encode(example)[:len(tokenize(example)) + 2], "+ padding")
print("molecules per number of aromatic rings:", df.n_arom_rings.value_counts().sort_index().to_dict())
fig, axes = plt.subplots(1, 3, figsize=(11, 3.1))
sns.histplot(x=df.n_heavy, discrete=True, ax=axes[0], color="tab:blue")
axes[0].set(xlabel="atoms other than hydrogen", ylabel="molecules")
sns.histplot(x=df.n_arom_rings, discrete=True, ax=axes[1], color="tab:orange")
axes[1].set(xlabel="aromatic rings", ylabel="molecules")
sns.histplot(x=lengths, bins=40, ax=axes[2], color="tab:green")
axes[2].set(xlabel="tokens per molecule", ylabel="molecules")
fig.tight_layout()
fig.savefig(FIG / "dataset.png", dpi=150)
plt.show()""")
code("""shown = df[df.split == "train"].sample(8, random_state=1)
display(Draw.MolsToGridImage([Chem.MolFromSmiles(s) for s in shown.smiles], molsPerRow=4, subImgSize=(220, 170),
                             legends=[f"CID {cid}" for cid in shown.cid]))""")
md("""*What the inspection says.* The set is what the query made it: molecules of 9 to 30 heavy atoms, nearly all with two to five aromatic
rings (465 have six to nine), made of the seven elements the query allows. Many carry the side groups of medicinal
chemistry, as the drawings show. The strings are short, so a context of 96 tokens holds every molecule. One thing the filters let
through: a small share of the records are salts or mixtures, written as two or more parts joined by full stops. They are real PubChem records
and stay in the data, which means that the model can also write a full stop.

*Preprocessing.* A string is cut into tokens — one character each, except that chlorine (`Cl`) and an atom in square brackets (such
as `[nH]`) are one token — and each token becomes its index in the vocabulary. A start mark and an end mark are added, and the row is
padded to 96 indices. That is all: there is no tokenizer to train.""")

md("""## 2. The model

A decoder-only Transformer. Each token and each position has a learned vector of 256 numbers, and their sum enters four identical
blocks. A block lets every position look at the positions before it (causal self-attention with four heads) and then passes each
position through a small feed-forward network (256 → 1,024 → 256). After the blocks, a linear layer turns each position's vector into
one score per token of the vocabulary: the model's prediction of the next token.

The design choices and their reasons:

- **Character-level tokens.** The vocabulary is a few dozen symbols, so every SMILES string can be written and nothing has to be
  learned about the tokens themselves.
- **Decoder only.** The task needs a model that writes; there is no input sequence to encode.
- **Normalisation before each sub-layer** (pre-norm) and a warm-up of the learning rate: both make a small Transformer train stably
  without tuning.
- **Dropout 0.1.** With 125,000 training molecules and 3.2 million parameters, mild regularisation is enough.
- **Sampling with a memory.** When the model writes a string it adds one token at a time. `step` keeps what each block has already
  computed for the earlier tokens, so that a new token costs one position of work and not the whole string again. The cell after the
  definition checks that this gives the same scores as the plain forward pass.""")
code(MODEL_CELL)
code("""torch.manual_seed(0)
untrained = SmilesTransformer(len(vocab.tokens)).eval()
print(untrained)
print(f"parameters: {untrained.n_params():,}")
batch = torch.tensor([vocab.encode(s) for s in df.smiles.head(4)])
print("a batch of", tuple(batch.shape), "token indices gives scores of shape", tuple(untrained(batch).shape))
print(f"loss of the untrained model: {untrained.loss(batch).item():.2f} nats per token; guessing among {len(vocab.tokens)} tokens "
      f"would give {math.log(len(vocab.tokens)):.2f}")
with torch.no_grad():
    memories = [None] * len(untrained.blocks)
    stepped = torch.stack([untrained.step(batch[:, p], p, memories) for p in range(20)], dim=1)
    gap = float((stepped - untrained(batch[:, :20])).abs().max())
print(f"sampling path against the forward pass, largest difference in a score over 20 positions: {gap:.1e}")
if gap > 1e-4:
    raise RuntimeError("the sampling path and the forward pass disagree")""")

md("""## 3. Training

The training objective is next-token cross-entropy: at every position the model is scored on the probability it gave to the token that
really comes next. The optimizer is AdamW; the learning rate rises linearly over the first steps and then follows a cosine curve down
to zero; gradients are clipped at norm 1. After every epoch the function measures the loss on the validation part and samples 200
strings to see how many are valid molecules. An epoch counts as an improvement when it lowers the validation loss by more than
0.0001; the function keeps the weights of the last such epoch and stops early when three epochs in a row bring none.""")
code(TRAIN_CELL)
md("""### A training run, live

The cell below trains a new model with the function above on a small part of the data, so that an execution of this notebook shows
training at work: the loss falls and the first valid molecules appear. It uses the first 4,000 training molecules and three epochs,
with a shorter warm-up because the run has fewer than 100 steps. This model is a demonstration and is not used in the evaluation.""")
code("""train_frame = df[df.split == "train"]
val_frame = df[df.split == "val"]
demo_cfg = TrainConfig(epochs=1 if QUICK else 3, warmup_steps=30)
demo_size = 500 if QUICK else 4000
started = time.time()
demo_model, demo_history = train(train_frame.head(demo_size), val_frame.head(demo_size // 8), vocab, demo_cfg, seed=0)
demo_minutes = (time.time() - started) / 60
print(f"demonstration trained in {demo_minutes:.1f} min")""")
md(f"""### The four full models

The four models of the evaluation were trained with the recipe of the `train` function and the default `TrainConfig`, by a script that
holds the same code: the whole training split, up to {FULL_EPOCHS} epochs. Three of them differ only in their random seed
(0, 1, 2), which shows how much of a result is chance; the
fourth is the conditioned model of section 5. One such training takes between {HOURS_LOW} and {HOURS_HIGH} hours on a CPU, so an
execution of this notebook does not repeat it. It loads each model's weights and the record that the training wrote after every epoch.""")
code("""def load_trained(name):
    \"\"\"A fully trained model with its vocabulary and its per-epoch record, from the weights folder.\"\"\"
    record = json.loads((WEIGHTS / f"{name}.json").read_text(encoding="utf-8"))
    model_vocab = Vocab(record["vocab"])
    model = SmilesTransformer(len(model_vocab.tokens))
    model.load_state_dict(torch.load(WEIGHTS / f"{name}.pt", weights_only=True))
    return model.eval(), model_vocab, record


trained = {name: load_trained(name) for name in ("seed0", "seed1", "seed2", "conditioned")}
for name in ("seed0", "seed1", "seed2"):
    if trained[name][1].tokens != vocab.tokens:
        raise RuntimeError(f"the vocabulary of {name} is not the vocabulary of this dataset")
if trained["conditioned"][1].tokens != Vocab.from_smiles(df.smiles, conditioning=True).tokens:
    raise RuntimeError("the vocabulary of the conditioned model is not this dataset's with the conditioning tokens")
print("the per-epoch record of seed 0:")
for row in trained["seed0"][2]["history"]:
    print(f"epoch {row['epoch']:2d}: train loss {row['train_loss']:.3f}  validation loss {row['val_loss']:.3f}  "
          f"valid among 200 samples {row['validity']:.2f}  ({row['seconds']:.0f} s)")
training_rows = []
for name, (model, model_vocab, record) in trained.items():
    history = record["history"]
    kept = max((row for row in history if row["improved"]), key=lambda row: row["epoch"])
    training_rows.append({"model": name, "training molecules": record["n_train"], "parameters": record["params"],
                          "epochs": len(history), "weights from epoch": kept["epoch"], "validation loss": round(kept["val_loss"], 4),
                          "hours": round(sum(row["seconds"] for row in history) / 3600, 1)})
training_table = pd.DataFrame(training_rows)
display(training_table)
fig, axes = plt.subplots(1, 3, figsize=(12, 3.2))
axes[0].plot([row["epoch"] for row in demo_history], [row["train_loss"] for row in demo_history], marker="o", label="training")
axes[0].plot([row["epoch"] for row in demo_history], [row["val_loss"] for row in demo_history], marker="o", linestyle="--", label="validation")
axes[0].set(title=f"live demonstration ({demo_size:,} molecules)", xlabel="epoch", ylabel="cross-entropy per token (nats)")
axes[0].set_xticks([row["epoch"] for row in demo_history])
axes[0].legend(fontsize=8)
for name, (model, model_vocab, record) in trained.items():
    epochs = [row["epoch"] for row in record["history"]]
    line, = axes[1].plot(epochs, [row["train_loss"] for row in record["history"]], label=f"{name}, training")
    axes[1].plot(epochs, [row["val_loss"] for row in record["history"]], linestyle="--", color=line.get_color(), label=f"{name}, validation")
    axes[2].plot(epochs, [row["validity"] for row in record["history"]], marker="o", markersize=3, label=name)
axes[1].set(title="the four full models", xlabel="epoch", ylabel="cross-entropy per token (nats)")
axes[1].legend(fontsize=7)
axes[2].set(title="valid among 200 samples, per epoch", xlabel="epoch", ylabel="share of valid samples", ylim=(0, 1.02))
axes[2].legend(fontsize=7)
fig.tight_layout()
fig.savefig(FIG / "training_curves.png", dpi=150)
plt.show()""")
md(f"""*Reading the curves.* In the full runs the training loss and the validation loss fall together and stay close, which the split by
scaffold makes a fair comparison. The share of valid samples rises steeply in the first epochs and then flattens. Every run went
through all {FULL_EPOCHS} epochs. Towards the end the validation loss changed by less than the margin that counts as an
improvement, so each model's weights are those of epoch {KEPT_LOW} to {KEPT_HIGH}, as the table shows. The learning rate reaches zero
at the last step by design, so this flattening is partly the schedule's doing: a longer schedule might lower the loss further, and at
{HOURS_LOW} to {HOURS_HIGH} hours per model that was not tried.""")

md(f"""## 4. Sampling and evaluation

A sample is written token by token from the start mark. The **temperature** sets how adventurous the choice of each token is: at 1.0
the model draws from its own probabilities, below 1.0 it prefers the likely tokens more strongly.

Each set of samples is measured as follows.

- **Validity**: the share of the samples that RDKit can read as a molecule.
- **Uniqueness**: the share of the valid samples that are distinct molecules.
- **Novelty**: the share of the distinct molecules that are not in the training part. A sample that equals a molecule of the
  validation or test part counts as new: the model has not seen it.
- **Scaffold novelty**: the share of the distinct molecules that are new and whose ring skeleton is in no training molecule.
- **Memorisation**: the share of all samples that are training molecules, returned as they were.
- **Project fit**: the share of the new molecules that are of the dataset's kind (no charged atom, the dataset's elements, at most
  30 heavy atoms, fused aromatic rings).
- **Distance of three counts** (heavy atoms, aromatic rings, heteroatoms — atoms other than carbon and hydrogen) between the samples
  and the test part, as the Wasserstein-1 distance: the average gap between the two distributions, in atoms or rings.

Validity, uniqueness and novelty are the standard measures for molecule generators. The thresholds below were written down before
the first full training, as predictions of what a working model should reach: validity ≥ {THRESHOLDS['validity']}, uniqueness ≥
{THRESHOLDS['uniqueness']}, novelty ≥ {THRESHOLDS['novelty']}, scaffold novelty ≥ {THRESHOLDS['scaffold_novelty']}, memorisation ≤
{THRESHOLDS['memorisation']}, project fit between {THRESHOLDS['project_fit'][0]} and {THRESHOLDS['project_fit'][1]}, and the three
seeds within {THRESHOLDS['seed_spread_validity']} of each other on validity. They are read at temperature 1.0 on the mean of the
three seeds. Validity, uniqueness and novelty were written down for the model of seed 0, so the cell prints that reading as well.
Memorisation was written down as a share of all samples, the strings that are no molecule included, and is read that way.""")
code(EVAL_CELL)
code("""train_set = set(train_frame.smiles)
train_scaffolds = set(train_frame.scaffold)
test_counts = np.array([descriptors(s) for s in df[df.split == "test"].smiles])
metrics, groups, sample_sets = {}, {}, {}
for seed in (0, 1, 2):
    model, model_vocab, _ = trained[f"seed{seed}"]
    for temperature in (1.0, 0.7):
        started = time.time()
        key = f"seed{seed}_T{temperature}"
        sample_sets[key] = generate(model, model_vocab, N_SAMPLES, temperature, seed=seed)
        metrics[key], groups[key] = evaluate_samples(sample_sets[key], train_set, train_scaffolds, test_counts)
        metrics[key]["seconds"] = round(time.time() - started, 1)
metric_table = pd.DataFrame([{"model": key.split("_T")[0], "temperature": float(key.split("_T")[1]), **values}
                             for key, values in metrics.items()]).drop(columns="n_samples").round(3)
display(metric_table)
demo_samples = generate(demo_model, vocab, N_SAMPLES // 10, seed=0)
demo_validity = sum(canonical(s) is not None for s in demo_samples) / len(demo_samples)
print(f"for comparison, the live demonstration model of section 3: {100 * demo_validity:.0f} % of {len(demo_samples):,} samples are valid")""")
md("""### A baseline that only counts

Is a Transformer needed at all? The control is a 5-gram model: it counts which token follows each run of four tokens in the training
part and samples from those counts, falling back to shorter runs where it has seen nothing. It is evaluated exactly like the
Transformer. The rule, fixed before the first full training: the Transformer of seed 0 must beat it by at least 0.25 in validity and
0.15 in project fit, and be closer to the test part on all three counts.""")
code(BASELINE_CELL)
code("""started = time.time()
ngram_counts = fit_ngrams(train_frame.smiles, NGRAM_ORDER)
ngram_rng = random.Random(0)
ngram_samples = [sample_ngram(ngram_counts, NGRAM_ORDER, ngram_rng) for _ in range(N_SAMPLES)]
baseline, _ = evaluate_samples(ngram_samples, train_set, train_scaffolds, test_counts)
baseline["seconds"] = round(time.time() - started, 1)
first = metrics["seed0_T1.0"]
baseline_check = baseline_rule(first, baseline)
display(pd.DataFrame([{"model": "5-gram baseline", **baseline}, {"model": "Transformer, seed 0", **first}])
        .drop(columns=["n_samples", "seconds"]).round(3))
print("the Transformer beats the baseline by the rule" if baseline_check["beaten"] else "the Transformer does NOT beat the baseline by the rule")""")
md("### Against the thresholds")
code(f"""THRESHOLDS = {THRESHOLDS!r}
seed_mean = seed_means([metrics[f"seed{{seed}}_T1.0"] for seed in (0, 1, 2)])
verdict = read_thresholds(seed_mean, THRESHOLDS)
verdict_seed0 = read_thresholds({{k: metrics["seed0_T1.0"][k] for k in ("validity", "uniqueness", "novelty")}}, THRESHOLDS)
display(pd.DataFrame([{{"measure": k, "mean of the three seeds, T = 1.0": round(seed_mean[k], 4), "threshold": str(THRESHOLDS[k]),
                       "met": "yes" if met else "no"}} for k, met in verdict.items()]))
print("on seed 0 alone:", {{k: (round(metrics["seed0_T1.0"][k], 4), "met" if met else "not met") for k, met in verdict_seed0.items()}})""")
code("""fig, axes = plt.subplots(1, 3, figsize=(11, 2.9))
sample_counts = np.array([descriptors(s) for s in groups["seed0_T1.0"]["unique"]])
for column, (ax, name) in enumerate(zip(axes, ("atoms other than hydrogen", "aromatic rings", "heteroatoms"))):
    top = int(max(test_counts[:, column].max(), sample_counts[:, column].max()))
    bins = np.arange(-0.5, top + 1.5, 1)
    ax.hist(test_counts[:, column], bins=bins, density=True, alpha=0.5, label="test part")
    ax.hist(sample_counts[:, column], bins=bins, density=True, alpha=0.5, label="samples (seed 0, T = 1.0)")
    ax.set(xlabel=f"{name} per molecule", ylabel="share of the molecules")
fig.legend(*axes[0].get_legend_handles_labels(), loc="upper center", ncol=2, fontsize=8, frameon=False)
fig.tight_layout(rect=(0, 0, 1, 0.92))             # the legend stands above the panels, not over their bars
fig.savefig(FIG / "distribution_match.png", dpi=150)
plt.show()""")
md("""### Failure cases

The cell below looks at what went wrong in the samples of seed 0 at temperature 1.0: the strings that are no molecule, with the reason
RDKit gives (it cannot read the string at all, or it reads atoms and bonds that cannot exist as written); the training molecules
that the model returned; and the new molecules that are not of the dataset's kind, with the reason.""")
code("""focus = groups["seed0_T1.0"]
invalid_reasons = Counter(why_invalid(s) for s in focus["invalid"])
print(f"{len(focus['invalid']):,} of {N_SAMPLES:,} samples are no molecule:", dict(invalid_reasons))
invalid_examples = [{"string": s, "reason": why_invalid(s)} for s in focus["invalid"][:10]]
for item in invalid_examples:
    print(f"  {item['string']}    ({item['reason']})")
print(f"\\n{len(focus['memorised']):,} distinct training molecules were returned as they are, for example:")
for s in focus["memorised"][:5]:
    print("  ", s)
outside = [(s, outside_family(s)) for s in focus["novel"]]
outside = [(s, reason) for s, reason in outside if reason is not None]
outside_reasons = Counter(reason for _, reason in outside)
print(f"\\n{len(outside):,} of {len(focus['novel']):,} new molecules are not of the dataset's kind:", dict(outside_reasons))
n_several_parts_sampled = sum("." in s for s in focus["unique"])
print(f"{n_several_parts_sampled:,} of {len(focus['unique']):,} distinct sampled molecules have more than one part (a '.')")
if outside:
    display(Draw.MolsToGridImage([Chem.MolFromSmiles(s) for s, _ in outside[:8]], molsPerRow=4, subImgSize=(200, 150),
                                 legends=[reason for _, reason in outside[:8]]))""")
md("""### Five new molecules and their nearest training neighbours

How new is "new"? For five sampled molecules that are new and of the dataset's kind, the cell finds the three most similar molecules
among 40,000 training molecules. The similarity is the Tanimoto score of two molecular fingerprints: 1 means the same set of local
atom patterns, 0 means none in common.""")
code("""fingerprints = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048)
picker = random.Random(0)
picked = picker.sample(focus["fitting"], min(5, len(focus["fitting"])))
reference = picker.sample(sorted(train_set), min(40000, len(train_set)))
reference_prints = [fingerprints.GetFingerprint(Chem.MolFromSmiles(s)) for s in reference]
drawn, legends, neighbour_rows = [], [], []
for sample in picked:
    scores = DataStructs.BulkTanimotoSimilarity(fingerprints.GetFingerprint(Chem.MolFromSmiles(sample)), reference_prints)
    nearest = np.argsort(scores)[::-1][:3]
    drawn += [Chem.MolFromSmiles(sample)] + [Chem.MolFromSmiles(reference[i]) for i in nearest]
    legends += ["sample"] + [f"training, similarity {scores[i]:.2f}" for i in nearest]
    neighbour_rows.append({"sample": sample, "nearest training molecule": reference[nearest[0]], "similarity": round(scores[nearest[0]], 2)})
display(pd.DataFrame(neighbour_rows))
if drawn:
    display(Draw.MolsToGridImage(drawn, molsPerRow=4, subImgSize=(200, 150), legends=legends))""")

md(f"""## 5. The design change: conditioning

One controlled change to the model's input. During training, two extra tokens are placed after the start mark: the ring class of
the molecule (`<r2>`, `<r3>`, `<r4+>`: two, three, four or more aromatic rings) and its heteroatom class (`<hnone>`, `<hN>`, `<hO>`,
`<hS>`, or `<hmixed>` for more than one kind). The class looks at nitrogen, oxygen and sulfur only: fluorine and chlorine make no
class, so a molecule of `<hnone>` may carry them. After training, the same two tokens can be given as a request: "three rings, with
nitrogen". Nothing else differs from the model of seed 0.

The measure is **obedience**: the share of all samples that are valid molecules with the ring class and the heteroatom class that
were asked for. That is how it was written down before training, so a string that is no molecule counts against it. The cell also
prints the share among the valid samples only, which separates following a request from writing a valid string. The threshold
is {THRESHOLDS['obedience']} over the twelve requests that name one ring class and one of none, nitrogen, oxygen or
sulfur (`<hmixed>` names no single element and is not requested).

What does the change cost? The conditioned model has never seen a string without its two tokens, so it cannot be sampled without a
request. The second cell gives it requests in the proportions of the training part and measures the samples as in section 4, beside
the model of seed 0.""")
code("""conditioned, conditioned_vocab, _ = trained["conditioned"]
request_rows, obeyed_total, valid_total, requested_total = [], 0, 0, 0
requests = [(ring_token, hetero_token) for ring_token in RING_TOKENS for hetero_token in ("<hnone>", "<hN>", "<hO>", "<hS>")]
for number, (ring_token, hetero_token) in enumerate(requests):
    requested = generate(conditioned, conditioned_vocab, N_PER_REQUEST, prefix=(ring_token, hetero_token), seed=11 + number)
    n_obeyed, n_valid = count_obeyed(requested, ring_token, hetero_token)
    if not n_valid:
        raise RuntimeError(f"no valid molecule among the samples for {ring_token} {hetero_token}: its obedience cannot be read")
    obeyed_total, valid_total, requested_total = obeyed_total + n_obeyed, valid_total + n_valid, requested_total + len(requested)
    request_rows.append({"request": f"{ring_token} {hetero_token}", "validity": round(n_valid / len(requested), 3),
                         "obedience": round(n_obeyed / n_valid, 3), "obedience_of_all_samples": round(n_obeyed / len(requested), 3)})
obedience_all = obeyed_total / valid_total
obedience_of_all_samples = obeyed_total / requested_total
display(pd.DataFrame(request_rows))
print(f"obedience over all requests: {obedience_of_all_samples:.3f} of all samples (threshold {THRESHOLDS['obedience']}); "
      f"{obedience_all:.3f} of the valid samples")""")
code("""class_counts = Counter((ring_class(n), hetero_class(s)) for s, n in zip(train_frame.smiles, train_frame.n_arom_rings))
proportional = []
for number, ((ring_token, hetero_token), count) in enumerate(sorted(class_counts.items())):
    n_requested = round(N_SAMPLES * count / len(train_frame))
    if n_requested:
        proportional += generate(conditioned, conditioned_vocab, n_requested, prefix=(ring_token, hetero_token), seed=100 + number)
conditioned_mix, _ = evaluate_samples(proportional, train_set, train_scaffolds, test_counts)
display(pd.DataFrame([{"model": "conditioned, requests as in the training part", **conditioned_mix},
                      {"model": "seed 0, no conditioning", **metrics["seed0_T1.0"]}]).drop(columns=["n_samples", "seconds"],
                                                                                           errors="ignore").round(3))""")
code(f"""verdict.update(read_thresholds({{"obedience": obedience_of_all_samples}}, THRESHOLDS))
unread = sorted(set(THRESHOLDS) - set(verdict))
if unread:
    raise RuntimeError(f"no verdict for {{', '.join(unread)}}: the measurements above do not hold what the threshold is read on")
results = {{
    "quick": QUICK, "dataset": DATASET_STEM, "n_rows": len(df), "splits": split_counts, "n_too_long": n_too_long,
    "n_several_parts": n_several_parts, "vocab_size": len(vocab.tokens), "params": untrained.n_params(), "n_samples": N_SAMPLES,
    "demonstration": {{"molecules": demo_size, "epochs": len(demo_history), "minutes": round(demo_minutes, 1), "history": demo_history,
                      "validity": demo_validity, "n_samples": len(demo_samples)}},
    "training": training_rows, "metrics": metrics, "seed_mean": seed_mean, "thresholds": THRESHOLDS,
    "verdict": verdict, "verdict_seed0": verdict_seed0, "baseline": {{"metrics": baseline, "check": baseline_check}},
    "failures": {{"n_invalid": len(focus["invalid"]), "invalid_reasons": dict(invalid_reasons), "invalid_examples": invalid_examples,
                 "n_memorised_distinct": len(focus["memorised"]), "memorised_examples": focus["memorised"][:5],
                 "n_novel": len(focus["novel"]), "n_outside": len(outside), "outside_reasons": dict(outside_reasons),
                 "n_several_parts": n_several_parts_sampled, "n_unique": len(focus["unique"])}},
    "neighbours": neighbour_rows,
    "conditioning": {{"obedience_all": obedience_all, "per_request": request_rows, "n_per_request": N_PER_REQUEST,
                     "obedience_of_all_samples": obedience_of_all_samples, "in_training_proportions": conditioned_mix,
                     "class_counts": {{f"{{ring}} {{hetero}}": count for (ring, hetero), count in sorted(class_counts.items())}}}},
}}
record_text = json.dumps(results, indent=1)
RESULTS = Path("results_quick.json" if QUICK else "results.json")      # the pipeline check never overwrites a result
writing = RESULTS.with_name(RESULTS.name + ".writing")
writing.write_text(record_text, encoding="utf-8")
os.replace(writing, RESULTS)
print(RESULTS.name, "written |", "{DIGEST_LABEL}", hashlib.sha256(record_text.encode("utf-8")).hexdigest()[:16])""")

cells.append(new_markdown_cell(f"{READING_HEADING}\n\n{PLACEHOLDER}", metadata={"tags": [READING_TAG]}))

md("""## 7. Ethics and responsible use

- **Bias in the data.** PubChem holds what chemists have made, studied or patented. The drawings in section 1 show the result:
  ring systems carrying the side groups of medicinal chemistry. The model reproduces that distribution — section 4 measures how
  closely — so its proposals lean towards drug-like molecules and away from the bare ring systems that astronomers look for. Whoever
  uses the samples should know that the model shows what is common in PubChem, not what is important.
- **Copying.** The model returns training molecules as they are; section 4 measures how often, and section 6 gives the number. The
  records are public, so a copy discloses nothing private, but a copy is also not a proposal: a sample must be checked against the
  training part before anyone calls it new, as the novelty measure here does.
- **Misuse.** Some polycyclic aromatic molecules are carcinogens or persistent pollutants. The model writes structures only: it
  gives no route to make a molecule and predicts no toxicity or other property. The only request it takes is the conditioning of
  section 5: a ring count and an element class.
- **Over-trust.** A valid string is not a molecule that can be made or that is stable. RDKit checks the rules of valence, not
  chemistry in the flask. The samples are candidates for a calculation, and that is the only claim this notebook makes for them.
- **Cost.** The four full trainings took the CPU hours listed in section 3; that energy is the reason an execution of this notebook
  loads the trained weights and does not repeat them.""")

cells.append(new_markdown_cell(f"{SUMMARY_HEADING}\n\n{PLACEHOLDER}", metadata={"tags": [SUMMARY_TAG]}))


# ---------------------------------------------------------------------------------------------------------------------------------
# The two closing texts, written from the results record.
# ---------------------------------------------------------------------------------------------------------------------------------

def pct(value: float, digits: int = 0) -> str:
    return f"{100 * value:.{digits}f} %"


def request_words(request: str) -> str:
    """'<r2> <hS>' as 'two rings with sulfur'."""
    ring, hetero = request.split()
    return f"{REQUEST_WORDS[ring]} with {REQUEST_WORDS[hetero]}"


def temperature_mean(recorded: dict, measure: str, temperature: float) -> float:
    values = [recorded["metrics"][f"seed{seed}_T{temperature}"][measure] for seed in (0, 1, 2)]
    return sum(values) / len(values)


def threshold_words(name: str) -> str:
    """A threshold as the notebook words it: 'at least 0.85', 'at most 0.1', 'between 0.3 and 0.6'."""
    value = THRESHOLDS[name]
    if isinstance(value, tuple):
        return f"between {value[0]} and {value[1]}"
    return f"at most {value}" if name in ("memorisation", "seed_spread_validity") else f"at least {value}"


def missed_criteria(recorded: dict) -> list[str]:
    """Each criterion that was not met, with its measured value and its threshold."""
    measured = {**recorded["seed_mean"], "obedience": recorded["conditioning"]["obedience_of_all_samples"]}
    return [f"{CRITERION_WORDS[name]} ({measured[name]:.3f}, predicted {threshold_words(name)})"
            for name, met in recorded["verdict"].items() if not met]


def verdict_sentence(recorded: dict) -> str:
    verdict = recorded["verdict"]
    missed = missed_criteria(recorded)
    if not missed:
        return f"All {len(verdict)} thresholds that were written down before training were met."
    return (f"Of the {len(verdict)} thresholds that were written down before training, {len(verdict) - len(missed)} were met; "
            f"not met: {'; '.join(missed)}.")


def training_facts(recorded: dict) -> dict:
    """What the four training records say together: the range of hours, and the range of epochs the kept weights are from."""
    rows = recorded["training"]
    return {"hours_low": min(row["hours"] for row in rows), "hours_high": max(row["hours"] for row in rows),
            "kept_low": min(row["weights from epoch"] for row in rows), "kept_high": max(row["weights from epoch"] for row in rows),
            "epochs": max(row["epochs"] for row in rows)}


def first_example(recorded: dict, reason: str) -> str | None:
    """The first recorded invalid string with this reason, or None when the record holds none."""
    return next((item["string"] for item in recorded["failures"]["invalid_examples"] if item["reason"] == reason), None)


def baseline_sentence(recorded: dict) -> str:
    """What the comparison with the counting baseline shows, by the rule that was fixed before training."""
    if recorded["baseline"]["check"]["beaten"]:
        return ("By the rule fixed before training the Transformer beats it, so it has learned the long-range rules of the notation — "
                "every ring that is opened must be closed — that counting short runs of tokens cannot capture.")
    return "By the rule fixed before training the Transformer does not beat it, which counts as a failure of the model."


def cooler_sampling(recorded: dict) -> dict:
    """Validity, memorisation and uniqueness at temperature 0.7 (mean of the seeds). The closing texts say that validity and
    memorisation rise and uniqueness falls against temperature 1.0; a record that shows otherwise is refused."""
    cool = {measure: temperature_mean(recorded, measure, 0.7) for measure in ("validity", "memorisation", "uniqueness")}
    mean = recorded["seed_mean"]
    holds = cool["validity"] > mean["validity"] and cool["memorisation"] > mean["memorisation"] and cool["uniqueness"] < mean["uniqueness"]
    if not holds and not recorded["quick"]:     # a pipeline check's few samples decide nothing, and its text says so
        raise SystemExit("the closing texts' sentence on temperature 0.7 would be false: validity and memorisation do not both rise "
                         "while uniqueness falls")
    return cool


def seed0_sentence(recorded: dict) -> str:
    """Validity, uniqueness and novelty were fixed for the model of seed 0: whether that reading agrees with the seed mean's."""
    differing = [CRITERION_WORDS[name] for name, met in recorded["verdict_seed0"].items() if met != recorded["verdict"][name]]
    opening = "Validity, uniqueness and novelty were fixed for the model of seed 0; read on that model alone,"
    if differing:
        return f"{opening} the verdict differs for {', '.join(differing)}."
    return f"{opening} the three verdicts are the same."


def project_fit_sentence(recorded: dict) -> str:
    """What a project fit outside its predicted range means, on the side it left the range; nothing when it lies inside."""
    low, high = THRESHOLDS["project_fit"]
    value = recorded["seed_mean"]["project_fit"]
    if value > high:
        seen = " and ".join(sorted(recorded["failures"]["outside_reasons"])) or "none"
        return (f" The project fit lies above its range: the prediction assumed that many new molecules would leave the dataset's "
                f"kind, and {pct(value)} stay within it. The prediction was wrong. Part of the reason is the model's alphabet, which "
                f"has no sign for a charge and no element outside the dataset's: of the "
                f"ways to leave the kind (a charged atom, another element, too many atoms, no fused rings) the samples of seed 0 "
                f"show only: {seen}. The high value also says that the model stays close to the kind of molecule it was shown.")
    if value < low:
        return (f" The project fit lies below its range: only {pct(value)} of the new molecules are of the dataset's kind, fewer "
                f"than predicted.")
    return ""


def reading_text(recorded: dict) -> str:
    """Section 6: the qualitative reading of the outputs, with the examples and numbers of this execution."""
    mean, failures, cond, base = recorded["seed_mean"], recorded["failures"], recorded["conditioning"], recorded["baseline"]
    demo = recorded["demonstration"]
    per_request = cond["per_request"]
    least_obeyed = min(per_request, key=lambda row: row["obedience"])
    least_valid = min(per_request, key=lambda row: row["validity"])
    most_obeyed = max(per_request, key=lambda row: row["obedience"])
    reasons = failures["invalid_reasons"]
    cool = cooler_sampling(recorded)
    unreadable, impossible = UNREADABLE, IMPOSSIBLE
    examples = []
    for reason, lead in ((unreadable, "A string RDKit cannot read"), (impossible, "A string that reads but cannot exist")):
        example = first_example(recorded, reason)
        if example is not None:
            examples.append(f"{lead}: `{example}`.")
    outside = "; ".join(f"{count:,} with {reason}" for reason, count in sorted(failures["outside_reasons"].items(), key=lambda kv: -kv[1]))
    outside = f": {outside}" if outside else ""
    paragraphs = [
        READING_HEADING,
        QUICK_NOTE if recorded["quick"] else STORED_TEXT_NOTE,
        f"**What works.** At temperature 1.0, on the mean of the three seeds, {pct(mean['validity'])} of the samples are valid "
        f"molecules, {pct(mean['uniqueness'])} of the valid ones are distinct, and {pct(mean['novelty'])} of the distinct ones are not "
        f"in the training part; {pct(mean['scaffold_novelty'])} have a ring skeleton that no training molecule has. The 5-gram baseline "
        f"writes valid molecules in {pct(base['metrics']['validity'])} of its samples. {baseline_sentence(recorded)} The "
        f"live demonstration of section 3 shows what a short training gives: after {demo['epochs']} "
        f"{'epoch' if demo['epochs'] == 1 else 'epochs'} on {demo['molecules']:,} molecules, {pct(demo['validity'])} of its samples "
        f"are valid. The samples also have the sizes of real molecules: their heavy-atom counts lie "
        f"{mean['distance_heavy_atoms']:.1f} atoms from the test part's on average, their ring counts "
        f"{mean['distance_aromatic_rings']:.2f} rings.",
        f"**Where it fails: strings that are no molecule.** Of the {recorded['n_samples']:,} samples of seed 0, "
        f"{failures['n_invalid']:,} are no molecule: {reasons.get(unreadable, 0):,} that RDKit cannot read at all, because the "
        f"notation itself is broken (a ring that is opened and never closed, for example), and {reasons.get(impossible, 0):,} that it "
        f"reads but that cannot exist as written (an atom with more bonds than it can make, for example). "
        + (f"{reasons[EMPTY]:,} are empty strings. " if reasons.get(EMPTY) else "") + " ".join(examples),
        f"**Where it fails: copies.** {pct(mean['memorisation'], 1)} of the samples are training molecules returned as they "
        f"are ({failures['n_memorised_distinct']:,} distinct ones in the samples of seed 0). Lowering the temperature to 0.7 makes "
        f"the model more careful and more repetitive at once: validity rises to {pct(cool['validity'])}, "
        f"but memorisation rises to {pct(cool['memorisation'], 1)} and uniqueness falls to {pct(cool['uniqueness'])}.",
        f"**Where it fails: molecules of another kind.** Of the {failures['n_novel']:,} new molecules of seed 0, "
        f"{failures['n_outside']:,} are not of the dataset's kind{outside}. And {failures['n_several_parts']:,} of the "
        f"{failures['n_unique']:,} distinct sampled molecules are written in more than one part, as the salts in the data are.",
        f"**Steering.** Over all requests the conditioned model gives what is asked for in "
        f"{pct(cond['obedience_of_all_samples'])} of its samples, the strings that are no molecule included, which is the measure "
        f"that was written down; among its valid samples the share is {pct(cond['obedience_all'])}. Among the valid samples it is "
        f"most reliable for {request_words(most_obeyed['request'])} ({pct(most_obeyed['obedience'])}) and least for "
        f"{request_words(least_obeyed['request'])} ({pct(least_obeyed['obedience'])}); for "
        f"{request_words(least_valid['request'])}, {pct(least_valid['validity'])} of its strings are valid molecules at all.",
        f"**Against the thresholds.** {verdict_sentence(recorded)}{project_fit_sentence(recorded)} {seed0_sentence(recorded)}",
    ]
    facts = training_facts(recorded)
    paragraphs.append(
        f"**What training left open.** The full models' weights are from epochs {facts['kept_low']} to {facts['kept_high']} of "
        f"{facts['epochs']}: the validation loss flattened as the learning rate went to zero. Whether a longer schedule or a larger "
        f"model would write fewer invalid strings was not tried, at {facts['hours_low']:.0f} to {facts['hours_high']:.0f} hours per "
        f"model on a CPU.")
    return "\n\n".join(paragraphs)


def summary_text(recorded: dict) -> str:
    """Section 8: the notebook's closing summary, five sentences on the task and model, the outputs, the training challenges,
    the failure modes and the limits."""
    mean, cond, base, demo = recorded["seed_mean"], recorded["conditioning"], recorded["baseline"], recorded["demonstration"]
    facts = training_facts(recorded)
    least_obeyed = min(cond["per_request"], key=lambda row: row["obedience"])
    sentences = [
        f"This notebook builds a character-level, decoder-only Transformer ({recorded['params']:,} parameters, written in PyTorch and "
        f"trained from scratch) that writes new fused-aromatic molecules as SMILES strings after learning from "
        f"{recorded['splits']['train']:,} PubChem molecules.",
        f"At temperature 1.0, on the mean of three trained models, {pct(mean['validity'])} of {recorded['n_samples']:,} samples are "
        f"valid molecules, {pct(mean['uniqueness'])} of the valid ones are distinct and {pct(mean['novelty'])} of the distinct ones "
        f"are not in the training data, where a 5-gram baseline reaches {pct(base['metrics']['validity'])} valid.",
        f"The challenge in training was time, not stability: a full model takes {facts['hours_low']:.0f} to "
        f"{facts['hours_high']:.0f} hours on a CPU and its validation loss flattens only in the last epochs of {facts['epochs']}, "
        f"so this notebook trains a small demonstration live "
        f"({pct(demo['validity'])} valid after {demo['epochs']} {'epoch' if demo['epochs'] == 1 else 'epochs'} on "
        f"{demo['molecules']:,} molecules) and loads the four full models.",
        f"The model fails in strings that are no molecule, in copies and in steering: {pct(mean['memorisation'], 1)} of the samples "
        f"are training molecules returned as they are, rising to {pct(cooler_sampling(recorded)['memorisation'], 1)} at "
        f"temperature 0.7, and the conditioned model follows a request in {pct(cond['obedience_of_all_samples'])} of its samples "
        f"overall, and among its valid samples in {pct(least_obeyed['obedience'])} for {request_words(least_obeyed['request'])}.",
        f"{verdict_sentence(recorded)[:-1]}, and because the samples inherit PubChem's leaning towards molecules that chemists have "
        f"already made, they are proposals for what to compute next and not claims about any molecule.",
    ]
    note = [QUICK_NOTE] if recorded["quick"] else []
    return "\n\n".join([SUMMARY_HEADING, *note, " ".join(sentences)])


# ---------------------------------------------------------------------------------------------------------------------------------
# Building and executing.
# ---------------------------------------------------------------------------------------------------------------------------------

def check_cells(notebook_cells: list) -> None:
    """Compiles every code cell, IPython magics left out, so a queued execution cannot fail on a syntax error."""
    for index, cell in enumerate(notebook_cells, start=1):
        if cell.cell_type == "code":
            source = "\n".join(line for line in cell.source.splitlines() if not line.lstrip().startswith("%"))
            compile(source, f"<cell {index}>", "exec")


def cell_reporter(phase: str) -> Callable[..., None]:
    """An nbclient hook printing one flushed line per cell: the cells run inside one library call, so the watch sees no other output."""
    def report(cell: nbformat.NotebookNode, cell_index: int, **_: object) -> None:
        print(f"[m06nb] cell {cell_index + 1}/{len(cells)} {phase}", flush=True)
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
    texts = {READING_TAG: reading_text(recorded), SUMMARY_TAG: summary_text(recorded)}
    for cell in notebook.cells:
        for tag in cell.metadata.get("tags", []):
            if tag in texts:
                cell.source = texts.pop(tag)
    if texts:
        raise SystemExit(f"closing cells not found for {sorted(texts)}")


def output_text(notebook: nbformat.NotebookNode) -> str:
    """Everything the notebook's code cells printed."""
    return "".join(output.get("text", "") for cell in notebook.cells if cell.cell_type == "code" for output in cell.get("outputs", []))


def take_fixed_texts(stored: nbformat.NotebookNode, built_cells: list) -> None:
    """Gives the stored notebook the builder's text cells. Its code cells must be the builder's: an output belongs to the code
    that printed it, so a changed code cell needs an execution."""
    if [cell.cell_type for cell in stored.cells] != [cell.cell_type for cell in built_cells]:
        raise SystemExit("--refill refused: the stored notebook does not have the builder's cells; execute it")
    for number, (kept, built) in enumerate(zip(stored.cells, built_cells, strict=True), start=1):
        if kept.cell_type == "code" and kept.source != built.source:
            raise SystemExit(f"--refill refused: code cell {number} of the stored notebook is not the builder's; execute it")
        if kept.cell_type == "markdown":
            kept.source = built.source


def refill(notebook_path: Path, results_path: Path, built_cells: list | None = None) -> None:
    """Rewrites the stored notebook's closing cells from the results record of its own execution, and with `built_cells` its other
    text cells from the builder; nothing is executed. A record of another execution is refused: the notebook printed the digest of
    the record it wrote."""
    record_text = results_path.read_text(encoding="utf-8")
    stored = nbformat.read(notebook_path, as_version=4)
    digest = hashlib.sha256(record_text.encode("utf-8")).hexdigest()[:16]
    if f"{DIGEST_LABEL} {digest}" not in output_text(stored):
        raise SystemExit(f"--refill refused: {results_path.name} is not the record written by the execution stored in {notebook_path.name}")
    if built_cells is not None:
        take_fixed_texts(stored, built_cells)
    fill_closing_cells(stored, json.loads(record_text))
    refilled = notebook_path.with_name("generative_model.refilling.ipynb")
    nbformat.write(stored, refilled)
    os.replace(refilled, notebook_path)
    print(f"refilled the text cells of {notebook_path} from the builder and {results_path.name}; nothing executed")


def require_figures(staging: Path) -> None:
    """Stops when the execution did not leave every figure the report embeds."""
    absent = [name for name in FIGURE_FILES if not (staging / name).is_file()]
    if absent:
        raise SystemExit(f"the execution left no {', '.join(absent)} in {staging}; the stored figures are unchanged")


def promote_figures(staging: Path, target: Path) -> None:
    """Moves a successful full run's figures over the stored ones; every figure must be there before the first is moved."""
    require_figures(staging)
    target.mkdir(exist_ok=True)
    for name in FIGURE_FILES:
        os.replace(staging / name, target / name)
    shutil.rmtree(staging)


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
    succeeded. On any failure after the start the results record is put back, nothing stored is touched, and the notebook as far as it
    was executed stays under the building name. A quick check is written beside the stored result and replaces nothing."""
    building = folder / BUILDING_NAME
    results = folder / ("results_quick.json" if quick else "results.json")
    staging = folder / (QUICK_FIGURES_NAME if quick else STAGING_NAME)
    replaced = [results] if quick else [results, *(folder / FIGURES.name / name for name in FIGURE_FILES)]
    before = {path: (path.read_bytes() if path.is_file() else None) for path in replaced}
    kept = results.with_name(results.stem + FAILED_SUFFIX)
    kept.unlink(missing_ok=True)               # the record of an earlier failed run is not this run's
    if staging.exists():
        shutil.rmtree(staging)                 # figures of an earlier run are never taken for this one's
    nbformat.write(notebook, building)
    try:
        with kernel_figures(staging.name):
            run(notebook, folder)
        nbformat.write(notebook, building)     # executed, closing cells not yet written: what stays on disk when their text is refused
        fill_closing_cells(notebook, json.loads(results.read_text(encoding="utf-8")))
        require_figures(staging)
        nbformat.write(notebook, building)
        if not quick:
            promote_figures(staging, folder / FIGURES.name)
        os.replace(building, folder / (QUICK_NOTEBOOK_NAME if quick else NOTEBOOK.name))
    except BaseException:
        if building.exists():
            nbformat.write(notebook, building)     # after a cell error: the outputs up to that cell
        wrote_record = results.is_file() and results.read_bytes() != before[results]
        if wrote_record:
            shutil.copyfile(results, kept)         # the numbers of a long run are not lost with a text that was refused
        for path, content in before.items():
            restore_record(path, content)
        print(f"FAILED: the stored notebook, {FIGURES.name}/ and {results.name} are as they were before this run; the notebook as far as "
              f"it was executed is {building}" + (f", and the record this run wrote is {kept.name}" if wrote_record else ""), flush=True)
        raise
    if quick:
        print(f"pipeline check executed; written beside the stored notebook: {QUICK_NOTEBOOK_NAME}, figures in {QUICK_FIGURES_NAME}/")
        return
    print("executed and written:", folder / NOTEBOOK.name)


def main(arguments: list[str]) -> None:
    mode, draft_path = parse_mode(arguments)
    quick = os.environ.get("M06_QUICK") == "1"
    if mode == "refill" and quick:
        raise SystemExit("--refill rewrites the text cells of the stored result; it is refused under M06_QUICK=1")
    notebook = new_notebook(cells=cells, metadata={"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"}})
    if mode == "check-only":
        check_cells(notebook.cells)
        print(f"check-only: {len(notebook.cells)} cells, every code cell compiles; nothing written")
    elif mode == "refill":
        refill(NOTEBOOK, HERE / "results.json", notebook.cells)
    elif mode == "draft-to":
        nbformat.write(notebook, draft_path)
        print(f"draft: {len(notebook.cells)} cells written to {draft_path}")
    else:
        execute(notebook, quick)


if __name__ == "__main__":
    main(sys.argv[1:])
