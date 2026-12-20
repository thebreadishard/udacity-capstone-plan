"""The rung-C trainer's settings as one validated, frozen object (TASKS 72, 16 Oct 2026).

`rungC_train.py` grew one flag per lever; a flag that did nothing in a combination was ignored without a word (`--kdiag-weight` outside
`--aux both`, the hybrid-head switches under the Cartesian head, `--patience` without an inner validation set), and `--save-model` with the
wrong head was refused only after the first seed had trained. `TrainConfig` refuses every such combination before any data is loaded and
lists all of them at once. Field names are the command line's `dest` names, so a checkpoint's `args` and a record's fields keep their keys.

The defaults are still the registered recipe C1 of 27 Sep 2026; the carried recipe is `probes/chain_runner.RECIPE_V11`. Moving the defaults
to the carried recipe waits until no queued chain relies on a default (TASKS 72)."""
from __future__ import annotations

import argparse
import math
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Literal

from internal_coords import ANGLE_CHOICES, PrimitiveSettings
from learning_curve_layerA import FAMILIES
from network_kind import MEASUREMENT, RELEASE
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from rungC_equivariant import AGGREGATION, AGGREGATIONS, AUX_WEIGHT, N_BLOCKS, N_S
from rungC_targets import LAM_REL

KRING_WEIGHT = 1.0
HYBRID_HIDDEN = 128
WEIGHT_DECAY = 1e-4
LR_SCHEDULES = ("constant", "cosine")
LR_WARMUP_EPOCHS = 5         # cosine: the rate climbs linearly to its value over these epochs, so a high rate does not meet a fresh head
LR_FLOOR = 0.01              # cosine: the rate ends at this fraction of its value at the epoch cap, not at zero
MAX_SELECTION_FRACTION = 0.3
EPOCHS = 60
SMOKE_EPOCHS = 2
SMOKE_POOL = 5
SMOKE_HOLDOUT = 3
NAMED_SIZES = ("all", "half")
RELEASE_LAYERS = frozenset({"A", "A2"})   # hold-out (a) is drawn from layer A, hold-out (b) from layer A2 (`e6_learning_curve.splits`)
HYBRID_ONLY = {"sqm_scale": "--sqm-scale", "pair_features": "--pair-features", "parity_odd_mixed": "--parity-odd-mixed",
               "sign_carrier": "--sign-carrier",
               "hinge_feature": "--hinge-feature", "save_model": "--save-model"}


def learning_rate(lr: float, schedule: str, epoch: int, epochs: int) -> float:
    """The learning rate of one epoch (0-based) of a run capped at `epochs`.

    'constant' is `lr`. 'cosine' climbs linearly to `lr` over the first LR_WARMUP_EPOCHS epochs and then follows half a cosine down
    to LR_FLOOR · lr at the last epoch of the cap; a run that early stopping ends sooner has simply used the first part of the curve.
    """
    if schedule == "constant":
        return lr
    if schedule != "cosine":
        raise ValueError(f"lr schedule {schedule!r}: one of {LR_SCHEDULES}")
    if epoch < LR_WARMUP_EPOCHS:
        return lr * (epoch + 1) / LR_WARMUP_EPOCHS
    progress = min((epoch - LR_WARMUP_EPOCHS + 1) / max(epochs - LR_WARMUP_EPOCHS, 1), 1.0)
    return lr * (LR_FLOOR + (1.0 - LR_FLOOR) * 0.5 * (1.0 + math.cos(math.pi * progress)))


class TrainConfig(BaseModel):
    """Every setting of one trainer run. Construct it with `parse_config`, or directly in tests; it is valid or it does not exist."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    molecules: str
    out_prefix: str
    threads: int = Field(8, ge=1)
    sizes: str = "45,100,175"
    pool_layers: str = "A,A2"
    seeds: str = "0,1,2"
    epochs: int | None = Field(None, ge=1)
    lr: float = Field(1e-3, gt=0)
    weight_decay: float = Field(WEIGHT_DECAY, ge=0)
    lr_schedule: Literal["constant", "cosine"] = "constant"
    selection_split: str | None = None
    split: Literal["e6", "layerB", "frozen"] = "e6"
    split_dir: str | None = None           # --split frozen: the folder of id files that is the split (`frozen_split`)
    use_analytic: bool = False
    smoke: bool = False
    aux_weight: float = Field(AUX_WEIGHT, ge=0)
    loss: Literal["registered", "internal"] = "registered"
    scale: Literal["rms", "class"] = "rms"
    inner_val: float = Field(0.0, ge=0, lt=1)
    patience: int = Field(0, ge=0)
    kring_weight: float = Field(KRING_WEIGHT, ge=0)
    hinge_feature: bool = False
    kdiag_mode: Literal["all", "family", "family-low"] = "all"
    kdiag_weight: float = Field(0.0, ge=0)
    save_model: bool = False
    size_test_min_atoms: int = Field(0, ge=0)
    pool_max_atoms: int = Field(0, ge=0)
    exclude_ids_file: str | None = None
    # TASKS 157: a hold-out molecule's twin leaves the pool; drop-any-charge: its twin of any charge too (TASKS 253); keep = v1.3's pool
    holdout_twins: Literal["drop", "drop-any-charge", "keep"] = "drop"
    network_kind: Literal["measurement", "release"] = MEASUREMENT   # decision 66: release trains on the hold-outs too and reads none
    aux: Literal["all", "pattern", "kring", "both"] = "all"
    zero_hlow: bool = False
    tensor_input: bool = False
    head: Literal["cartesian", "hybrid"] = "cartesian"
    sqm_scale: bool = False
    pair_features: bool = False
    parity_odd_mixed: bool = False
    sign_carrier: bool = False                                          # TASKS 349: on sign pairs |F_pq| in, ΔF_pq = F_low,pq · h out
    hybrid_hidden: int = Field(HYBRID_HIDDEN, ge=1)
    pattern: Literal["c", "d", "e", "f"] = "c"
    angle_choice: str = "geometric"                                     # TASKS 149, 382: one of ANGLE_CHOICES
    symmetrize: bool = False                                            # TASKS 388: train on a symmetrized corpus, read symmetrized
    dihedral_encoding: Literal["raw", "cos", "cossin"] = "raw"
    linear_reference: Literal["lab", "molecule"] = "lab"               # TASKS 349: "molecule" turns linear bends with the molecule
    phosphorus: bool = False                                            # TASKS 457: an element slot for P in rung B's pair features
    aux_target: Literal["projected", "ls", "kfit"] = "projected"
    ls_lam: float = Field(LAM_REL, ge=0)
    body_blocks: int = Field(N_BLOCKS, ge=1)
    body_width: int = Field(N_S, ge=1)
    overfit_one: str | None = None
    pretrained: str | None = None
    aggregation: str = AGGREGATION
    pretrained_elements: list[int] | None = None
    family_scale: str | None = None
    distortion_file: str | None = None
    event_log: bool = True          # a TensorBoard log of every training beside the record (`rungC_history.EventLog`); not a model setting

    @field_validator("family_scale")
    @classmethod
    def _family_scale_list(cls, v: str | None) -> str | None:
        if v is not None:
            parse_family_scale(v)
        return v

    @field_validator("distortion_file")
    @classmethod
    def _distortion_readable(cls, v: str | None) -> str | None:
        if v is not None:
            load_distortion(v)
        return v

    @field_validator("selection_split")
    @classmethod
    def _selection_spec(cls, v: str | None) -> str | None:
        if v is not None:
            parse_selection_split(v)
        return v

    @field_validator("aggregation")
    @classmethod
    def _known_aggregation(cls, v: str) -> str:
        if v not in AGGREGATIONS:
            raise ValueError(f"aggregation {v!r}: one of {list(AGGREGATIONS)}")
        return v

    @field_validator("sizes")
    @classmethod
    def _size_list(cls, v: str) -> str:
        bad = [s for s in v.split(",") if s not in NAMED_SIZES and not (s.isdigit() and int(s) > 0)]
        if bad:
            raise ValueError(f"sizes {v!r}: positive integers or {NAMED_SIZES}, not {bad}")
        return v

    @field_validator("angle_choice")
    @classmethod
    def _known_angle_choice(cls, v: str) -> str:
        if v not in ANGLE_CHOICES:
            raise ValueError(f"angle_choice must be one of {ANGLE_CHOICES}, got {v!r}")
        return v

    @field_validator("seeds")
    @classmethod
    def _seed_list(cls, v: str) -> str:
        if not all(s.isdigit() for s in v.split(",")):
            raise ValueError(f"seeds {v!r}: comma-separated non-negative integers")
        return v

    @model_validator(mode="after")
    def _combinations(self) -> TrainConfig:
        if problems := self.conflicts():
            raise ValueError("options that do not combine:\n  - " + "\n  - ".join(problems))
        return self

    def conflicts(self) -> list[str]:
        """Every combination in which an option would do nothing, or something other than its name says."""
        hybrid_only = [f"{flag} works only with --head hybrid" for field, flag in HYBRID_ONLY.items() if self.head != "hybrid" and getattr(self, field)]
        return hybrid_only + [reason for applies, reason in CONFLICTS if applies(self)]

    @property
    def primitives(self) -> PrimitiveSettings:
        """How the primitives are built and how a dihedral enters the pair features (`internal_coords`)."""
        return PrimitiveSettings(angle_choice=self.angle_choice, dihedral_encoding=self.dihedral_encoding,
                                 linear_reference=self.linear_reference, sign_free=self.sign_carrier and self.pair_features,
                                 phosphorus=self.phosphorus)

    def missing_files(self) -> list[str]:
        """Input files the run names that do not exist — checked before the corpus is loaded."""
        files = [f"{flag} {path}: not found" for flag, path in (("--exclude-ids-file", self.exclude_ids_file), ("--pretrained", self.pretrained))
                 if path and not Path(path).is_file()]
        folders = [f"--split-dir {self.split_dir}: not found"] if self.split_dir and not Path(self.split_dir).is_dir() else []
        return files + folders

    def resolved(self) -> TrainConfig:
        """The settings the run trains with: the epoch default of the mode (2 under --smoke, else 60), and --overfit-one's documented
        diagnostic recipe (no inner validation, no early stopping)."""
        update: dict = {"epochs": self.epochs or (SMOKE_EPOCHS if self.smoke else EPOCHS)}
        if self.overfit_one:
            update |= {"inner_val": 0.0, "patience": 0}
        return self.model_copy(update=update)

    @property
    def seed_list(self) -> list[int]:
        return [int(s) for s in self.seeds.split(",")]

    @property
    def selection(self) -> tuple[int, float] | None:
        """(seed, fraction) of the selection set, or None."""
        return parse_selection_split(self.selection_split) if self.selection_split else None

    @property
    def family_scales(self) -> dict[str, float]:
        """The --family-scale factors per mode family; empty when the labels are not distorted."""
        return parse_family_scale(self.family_scale) if self.family_scale else {}

    @property
    def distortion(self) -> Distortion | None:
        """The --distortion-file, read and checked; None when the label is not distorted per molecule."""
        return load_distortion(self.distortion_file) if self.distortion_file else None


def parse_selection_split(text: str) -> tuple[int, float]:
    """'SEED:FRACTION' as (seed, fraction): a non-negative integer seed and a fraction in (0, MAX_SELECTION_FRACTION]."""
    seed, sep, fraction = text.partition(":")
    if not sep or not seed.isdigit():
        raise ValueError(f"selection_split {text!r}: SEED:FRACTION with a non-negative integer seed")
    try:
        f = float(fraction)
    except ValueError:
        raise ValueError(f"selection_split {text!r}: the fraction is not a number") from None
    if not 0 < f <= MAX_SELECTION_FRACTION:
        raise ValueError(f"selection_split {text!r}: the fraction must lie in (0, {MAX_SELECTION_FRACTION}]")
    return int(seed), f


def parse_family_scale(text: str) -> dict[str, float]:
    """'CH-oop=-0.43,other=-1.16' as {family: factor}; refuses an unknown or repeated family and a factor that is not a finite number."""
    out: dict[str, float] = {}
    for item in text.split(","):
        name, sep, value = item.partition("=")
        if not sep or name not in FAMILIES:
            raise ValueError(f"family_scale {item!r}: <family>=<factor> with a family of {FAMILIES}")
        if name in out:
            raise ValueError(f"family_scale: {name} given twice")
        try:
            factor = float(value)
        except ValueError:
            raise ValueError(f"family_scale {item!r}: the factor is not a number") from None
        if not math.isfinite(factor):
            raise ValueError(f"family_scale {item!r}: the factor is not finite")
        out[name] = factor
    return out


class FamilyFactors(BaseModel):
    """One family's two factors (TASKS 82): on its mean first-order shift and on the rest of its diagonal block; each a number, or one
    number per molecule context."""

    model_config = ConfigDict(frozen=True, extra="forbid")
    mean: float | dict[str, float]
    rest: float | dict[str, float]

    @field_validator("mean", "rest")
    @classmethod
    def _finite(cls, v: float | dict[str, float]) -> float | dict[str, float]:
        if not all(math.isfinite(x) for x in (v.values() if isinstance(v, dict) else [v])):
            raise ValueError("a factor is not finite")
        return v

    def at(self, context: str) -> tuple[float, float]:
        """(mean factor, rest factor) for a molecule of this context."""
        mean, rest = (f[context] if isinstance(f, dict) else f for f in (self.mean, self.rest))
        return mean, rest


class Distortion(BaseModel):
    """--distortion-file: the training label's distortion per molecule — the factors per family and every molecule's context, written
    by `probes/anchor_price_plan.py distortion`."""

    model_config = ConfigDict(frozen=True, extra="forbid")
    about: str
    families: dict[str, FamilyFactors]
    contexts: dict[str, str]

    @model_validator(mode="after")
    def _complete(self) -> Distortion:
        if unknown := set(self.families) - set(FAMILIES):
            raise ValueError(f"families {sorted(unknown)} are not of {FAMILIES}")
        used = set(self.contexts.values())
        for name, f in self.families.items():
            for part in (f.mean, f.rest):
                if isinstance(part, dict) and (missing := used - set(part)):
                    raise ValueError(f"{name}: no factor for the contexts {sorted(missing)}")
        return self

    def missing(self, ids: Sequence[str] | set[str]) -> list[str]:
        """The ids without a context."""
        return sorted(set(ids) - set(self.contexts))

    def factors(self, mol_id: str) -> dict[str, tuple[float, float]]:
        """Per family (mean factor, rest factor) for one molecule."""
        context = self.contexts[mol_id]
        return {name: f.at(context) for name, f in self.families.items()}


def load_distortion(path: str) -> Distortion:
    """The distortion file, read and validated; refuses a missing file and every inconsistency before any data is loaded."""
    p = Path(path)
    if not p.is_file():
        raise ValueError(f"distortion_file {path}: no such file")
    return Distortion.model_validate_json(p.read_text(encoding="utf-8"))


CONFLICTS: tuple[tuple[Callable[[TrainConfig], object], str], ...] = (   # (truthy when the conflict applies, the reason)
    (lambda c: c.head == "hybrid" and c.aux not in ("pattern", "kring", "both"),
     "--head hybrid needs --aux pattern, kring or both: its output lives on the pattern"),
    (lambda c: c.head != "hybrid" and c.hybrid_hidden != HYBRID_HIDDEN,
     "--hybrid-hidden sets the width of the hybrid head; the Cartesian head has none"),
    (lambda c: c.parity_odd_mixed and c.pair_features,
     "--parity-odd-mixed with --pair-features: rung B's pair features carry signed primitive values (parity-odd)"),
    (lambda c: c.sign_carrier and c.parity_odd_mixed,
     "--sign-carrier with --parity-odd-mixed: the carrier replaces the sine factor"),
    (lambda c: c.sign_carrier and c.pair_features and c.dihedral_encoding != "cos",
     "--sign-carrier with --pair-features needs --dihedral-encoding cos: raw and cossin carry a dihedral's sign"),
    (lambda c: c.head == "hybrid" and c.scale == "class",
     "--scale class sets the Cartesian head's output scale; the hybrid head has none"),
    (lambda c: c.aux != "both" and (c.kdiag_weight or c.kring_weight != KRING_WEIGHT),
     "--kring-weight and --kdiag-weight weigh terms inside --aux both only"),
    (lambda c: c.kdiag_mode != "all" and not c.kdiag_weight,
     "--kdiag-mode chooses the form of a K-diagonal term that --kdiag-weight 0 switches off"),
    (lambda c: c.aux_target != "projected" and c.aux not in ("pattern", "both"),
     "--aux-target replaces the pattern term's target; --aux all/kring have no pattern term"),
    (lambda c: c.ls_lam != LAM_REL and c.aux_target == "projected",
     "--ls-lam is the ridge of the ls/kfit targets; the projected target has none"),
    (lambda c: c.loss == "internal" and c.aux_weight != AUX_WEIGHT,
     "--aux-weight weighs the internal term beside the Cartesian one; --loss internal trains on the internal term alone"),
    (lambda c: c.lr_schedule == "cosine" and c.epochs is not None and c.epochs <= LR_WARMUP_EPOCHS,
     f"--lr-schedule cosine warms up over {LR_WARMUP_EPOCHS} epochs; --epochs must exceed that for the rate to come down at all"),
    (lambda c: c.patience and not c.inner_val and c.split != "frozen",
     "--patience stops on the inner validation set; --inner-val 0 has none, so early stopping would be off"),
    # a frozen split is its folder: nothing else may move a molecule into or out of the training or validation set
    (lambda c: (c.split == "frozen") != bool(c.split_dir),
     "--split frozen and --split-dir go together: the folder of id files is the split"),
    (lambda c: c.split == "frozen" and not c.patience,
     "--split frozen needs --patience: the split's validation set is there to choose the epoch, and without patience the last "
     "epoch's weights are kept"),
    (lambda c: c.split == "frozen" and c.pool_layers != TrainConfig.model_fields["pool_layers"].default,
     "--pool-layers filters the e6 pool; --split frozen trains on the molecules of its training file, whatever their layer"),
    (lambda c: c.split == "frozen" and c.inner_val,
     "--split frozen stops on the split's validation file; --inner-val would draw a second validation set from the training molecules"),
    (lambda c: c.split == "frozen" and (c.size_test_min_atoms or c.pool_max_atoms or c.exclude_ids_file or c.selection_split),
     "--split frozen takes its training molecules from the split folder; the size split, --exclude-ids-file and --selection-split act "
     "on the e6 pool"),
    (lambda c: c.split == "frozen" and c.holdout_twins != "drop",
     "--split frozen has no hold-out twins rule: one molecule under two ids is kept in one set by the rule that wrote the id files"),
    (lambda c: c.split == "frozen" and c.network_kind == RELEASE,
     "--split frozen with --network-kind release: a frozen split holds its test molecules back; a release network trains on them"),
    (lambda c: c.split == "frozen" and c.overfit_one,
     "--overfit-one trains and reads one molecule; --split frozen trains on its folder's molecules and reads none"),
    (lambda c: c.pretrained and c.tensor_input,
     "--tensor-input is a fresh-body variant; the pretrained bodies carry no weights for it"),
    (lambda c: c.pretrained and (c.body_blocks, c.body_width) != (N_BLOCKS, N_S),
     f"--body-blocks/--body-width do not fit a pretrained body ({N_BLOCKS}, {N_S})"),
    (lambda c: c.pretrained_elements and not c.pretrained,
     "--pretrained-elements describes a --pretrained checkpoint, and none is given"),
    (lambda c: c.split == "layerB" and (c.size_test_min_atoms or c.pool_max_atoms or c.exclude_ids_file),
     "--split layerB builds its own pool; the size split and --exclude-ids-file act on the e6 pool"),
    (lambda c: c.smoke and c.overfit_one,
     "--smoke and --overfit-one each set the pool, sizes and hold-outs; choose one"),
    (lambda c: c.selection_split and c.split == "layerB",
     "--selection-split draws from the e6 pool; --split layerB builds its own"),
    (lambda c: c.selection_split and c.overfit_one,
     "--overfit-one trains and reads one molecule; a selection set needs a pool"),
    (lambda c: c.dihedral_encoding != "raw" and not c.pair_features,
     "--dihedral-encoding changes rung B's pair features; without --pair-features no head reads them"),
    (lambda c: c.phosphorus and not c.pair_features,
     "--phosphorus adds an element slot to rung B's pair features; without --pair-features no head reads it"),
    (lambda c: c.family_scale and c.distortion_file,
     "--family-scale and --distortion-file both distort the training label; choose one"),
    # decision 66: a release network trains on every molecule with labels and has no hold-out, so nothing may hold molecules back or read one
    (lambda c: c.network_kind == RELEASE and c.selection_split,
     "--network-kind release with --selection-split: a selection set is held out of the training and read as a hold-out; a release "
     "network holds nothing out"),
    (lambda c: c.network_kind == RELEASE and c.size_test_min_atoms,
     "--network-kind release with --size-test-min-atoms: the size test holds the large molecules out as hold-out (s); a release network "
     "holds nothing out"),
    (lambda c: c.network_kind == RELEASE and c.pool_max_atoms,
     "--network-kind release with --pool-max-atoms: a release network trains on every molecule with labels, the large ones included"),
    (lambda c: c.network_kind == RELEASE and c.exclude_ids_file,
     "--network-kind release with --exclude-ids-file: a coverage ablation leaves molecules out; a release network trains on every "
     "molecule with labels"),
    (lambda c: c.network_kind == RELEASE and c.split == "layerB",
     "--network-kind release with --split layerB: that split reads layer A as hold-out (a) and builds hold-out (c) per size; the "
     "release pool is the e6 pool with its hold-outs"),
    (lambda c: c.network_kind == RELEASE and c.overfit_one,
     "--network-kind release with --overfit-one: the diagnostic reads its one molecule as both hold-outs; a release network reads none"),
    (lambda c: c.network_kind == RELEASE and c.sizes != "all",
     "--network-kind release needs --sizes all: a pool cut would train on a part of the molecules, and the learning curve's smaller "
     "sizes have no hold-out to be read on"),
    (lambda c: c.network_kind == RELEASE and c.split == "e6" and c.pool_layers and not set(c.pool_layers.split(",")) >= RELEASE_LAYERS,
     "--network-kind release needs layers A and A2 in --pool-layers: hold-out (a) is of layer A and hold-out (b) of layer A2, and a "
     "filter that drops either would leave the hold-out untrained without a word"),
)


def _output_arguments(ap: argparse.ArgumentParser) -> None:
    """What a run writes beside its record."""
    ap.add_argument("--save-model", action="store_true", help="hybrid head: save the trained model per size and seed next to the record")
    ap.add_argument("--event-log", action=argparse.BooleanOptionalAction, default=True,
                    help="write each training's curves as a TensorBoard event log in <out_prefix>_tb/n<n>_seed<seed>/ (default on; "
                         "--no-event-log switches it off; the training is the same to the bit either way)")


def _holdout_arguments(ap: argparse.ArgumentParser) -> None:
    """Which molecules a training may see beside its pool."""
    ap.add_argument("--holdout-twins", default="drop", choices=["drop", "drop-any-charge", "keep"],
                    help="TASKS 157 (30 Oct 2026): drop pool molecules that are a hold-out molecule under another id (default); "
                         "drop-any-charge: also under another charge, the radical cation of a hold-out molecule (TASKS 253); keep = v1.3's pool")
    ap.add_argument("--network-kind", default=MEASUREMENT, choices=[MEASUREMENT, RELEASE],
                    help="decision 66 (17 Nov 2026): 'measurement' (default) trains without the hold-outs, and every error, licence and "
                         "promotion is read on it; 'release' trains on the pool, hold-outs (a) and (b) and their twins — with "
                         "--use-analytic only the hold-out molecules that have analytic labels — reads no hold-out at all and is what "
                         "the pipeline ships once probes/release_checks.py has passed; --holdout-twins has no hold-out to act for then")


def _add_primitive_options(ap: argparse.ArgumentParser) -> None:
    """How the primitives are built and encoded (`internal_coords.PrimitiveSettings`)."""
    ap.add_argument("--angle-choice", default="geometric", choices=list(ANGLE_CHOICES),
                    help="TASKS 149: 'canonical' builds the primitives on the atoms in canonical order (v1.5, v1.6); 'canonical_spatial' "
                         "breaks that order's graph ties by interatomic distances, so twisted rings no longer depend on the writing (TASKS "
                         "382); 'geometric' = geomeTRIC's own choice (the carried models)")
    ap.add_argument("--dihedral-encoding", default="raw", choices=["raw", "cos", "cossin"],
                    help="TASKS 149: a dihedral's value in rung B's pair features — 'cos' = cos φ, continuous across ±π and reflection-even "
                         "(v1.5's candidate, with --angle-choice canonical); 'cossin' adds sin φ; 'raw' = φ (the carried models)")
    ap.add_argument("--linear-reference", default="lab", choices=["lab", "molecule"],
                    help="TASKS 349: the reference vector of a linear centre's two bends — 'molecule' = from the atoms around it, so the "
                         "bends turn with the molecule; 'lab' = geomeTRIC's lab axis (the carried models)")
    ap.add_argument("--phosphorus", action="store_true",
                    help="TASKS 457: rung B's pair features get an element slot for phosphorus after the carried seven, so a "
                         "network sees which atom is P; without it (the carried models) a molecule with phosphorus is refused "
                         "where its pair features are built")
    ap.add_argument("--symmetrize", action="store_true",
                    help="TASKS 388: the molecules are averaged over their symmetries before their inputs are built — the corpus "
                         "must be a symmetrized one (m05/symmetrize_corpus.py; refused otherwise) and a saved model symmetrizes "
                         "what it reads, so the inputs no longer depend on the decimals of a symmetric molecule")


def _add_split_options(ap: argparse.ArgumentParser) -> None:
    """Which split the run trains under, and a frozen split's folder."""
    ap.add_argument("--split", default="e6", help="e6 (default) or layerB, as in e7_rungB_pairs.py; frozen: the id files of --split-dir")
    ap.add_argument("--split-dir", default=None, metavar="FOLDER",
                    help="split frozen: the folder with split_training_*.txt, split_validation_*.txt and split_test_*.txt; the run trains "
                         "on the first, stops on the second and reads no test molecule")


def build_parser(description: str) -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=description)
    ap.add_argument("molecules")
    ap.add_argument("out_prefix")
    ap.add_argument("--threads", type=int, default=8)
    ap.add_argument("--sizes", default="45,100,175", help="the pair model's registered sizes; 'all' = the whole pool, 'half' = half of it")
    ap.add_argument("--pool-layers", default="A,A2",
                    help="split e6: keep only these layers in the pool (the registered floor's pool was layer A + A2; layer B entered the corpus later)")
    ap.add_argument("--seeds", default="0,1,2")
    ap.add_argument("--epochs", type=int, default=None, help=f"default {EPOCHS} ({SMOKE_EPOCHS} under --smoke unless given)")
    ap.add_argument("--lr", type=float, default=1e-3)
    _add_split_options(ap)
    ap.add_argument("--use-analytic", action="store_true")
    ap.add_argument("--smoke", action="store_true",
                    help=f"{SMOKE_POOL} pool molecules, {SMOKE_EPOCHS} epochs, seed 0, hold-outs cut to {SMOKE_HOLDOUT} each: mechanics only, never a result")
    ap.add_argument("--aux-weight", type=float, default=AUX_WEIGHT, help="weight of the internal term beside the Cartesian one (registered 0.1)")
    ap.add_argument("--loss", default="registered", choices=["registered", "internal"], help="'internal' = the relative internal-ΔF term alone")
    ap.add_argument("--scale", default="rms", choices=["rms", "class"],
                    help="Cartesian head: output scale = training RMS ΔH (registered) or one per entry class")
    ap.add_argument("--weight-decay", type=float, default=WEIGHT_DECAY, help="AdamW's decoupled weight decay")
    ap.add_argument("--lr-schedule", default="constant", choices=LR_SCHEDULES,
                    help=f"'cosine' = a linear warm-up over {LR_WARMUP_EPOCHS} epochs, then a cosine from --lr down to {LR_FLOOR:g} of it at "
                         "the epoch cap; 'constant' (the carried recipe) keeps --lr")
    ap.add_argument("--selection-split", default=None, metavar="SEED:FRACTION",
                    help="a selection set for choosing hyperparameters: whole scaffold cores drawn from the pool with this seed until "
                         "the fraction of the pool is reached; never trained, read as hold-out (sel)")
    ap.add_argument("--inner-val", type=float, default=0.0, help="fraction of the training ids held out per seed as inner validation")
    ap.add_argument("--patience", type=int, default=0, help="early stopping on the inner validation term, best state restored (0 = off)")
    ap.add_argument("--kring-weight", type=float, default=KRING_WEIGHT, help="weight of the kring term inside --aux both (the pattern term keeps weight 1)")
    ap.add_argument("--hinge-feature", action="store_true", help="hybrid head: train the hinge-class embedding of the body "
                    "(ring4 / ring5 / linear / rotor / sp3 per atom, from the bond graph); without it the embedding stays frozen at zero")
    ap.add_argument("--kdiag-mode", default="all", choices=["all", "family", "family-low"],
                    help="the K-diagonal term: 'all' = one relative mse over all modes; 'family' = the mean over mode families of the per-family "
                         "relative mse, so that CH-oop and other weigh as much as the C–H stretches; 'family-low' = as 'family' with the 'other' "
                         "modes below 700 cm⁻¹ as their own family")
    ap.add_argument("--kdiag-weight", type=float, default=0.0, help="weight of a term on the diagonal of K over all modes inside --aux both (0 = off)")
    _output_arguments(ap)
    ap.add_argument("--size-test-min-atoms", type=int, default=0, help="pool molecules with at least this many atoms become hold-out (s) and never train")
    ap.add_argument("--pool-max-atoms", type=int, default=0, help="train only on pool molecules with at most this many atoms")
    ap.add_argument("--exclude-ids-file", default=None, help="coverage ablation: ids (one per line) dropped from the training pool; hold-outs untouched")
    _holdout_arguments(ap)
    ap.add_argument("--aux", default="all", choices=["all", "pattern", "kring", "both"],
                    help="internal term: 'all' (registered) = every entry of B⁺ᵀ ΔH B⁺; 'pattern' = the pair model's pattern only, one "
                         "standardisation scale per pair class; 'kring' = the ring-mode block of K; 'both' = pattern + kring")
    ap.add_argument("--zero-hlow", action="store_true", help="diagnostic: zero the B3LYP Hessian input channels; the ratio must collapse towards the zero rule")
    ap.add_argument("--tensor-input", action="store_true", help="the B3LYP 3×3 pair blocks as rank-2 equivariant edge features (fresh body only)")
    ap.add_argument("--head", default="cartesian", choices=["cartesian", "hybrid"],
                    help="'hybrid' = equivariant encoder → ΔF on the pair model's pattern (with F_low,pq/pp/qq as inputs) → ΔH = Bᵀ ΔF B")
    ap.add_argument("--sqm-scale", action="store_true", help="hybrid head: add α_class · F_low,pq to the residual (one α per pair class, initialised at 0)")
    ap.add_argument("--pair-features", action="store_true", help="hybrid head: rung B's 66 pair features beside the encoder's features")
    ap.add_argument("--parity-odd-mixed", action="store_true", help="hybrid head (TASKS 52): reflection-equivariant — a pair of a parity-odd "
                    "primitive (dihedral, wag) and an even one gets ΔF = r · sin(odd value) and |F_pq| as input; off = the carried models' head")
    ap.add_argument("--sign-carrier", action="store_true", help="hybrid head (TASKS 349): on every pair holding a dihedral, "
                    "out-of-plane, linear or other row, |F_pq| in and ΔF_pq = F_low,pq · h out, covariant under every row-sign "
                    "convention (mirror, atom order, the sign of a molecule linear "
                    "reference; the lab reference is not a sign convention); replaces "
                    "--parity-odd-mixed; off = the carried models' head")
    ap.add_argument("--hybrid-hidden", type=int, default=HYBRID_HIDDEN, help="hybrid head: width of its MLP")
    ap.add_argument("--pattern", default="c", choices=["c", "d", "e", "f"], help="'c' = the registered pattern; 'd' = (c) + disjoint pairs one bond "
                    "apart; 'e' / 'f' = up to two / three bonds apart")
    _add_primitive_options(ap)
    ap.add_argument("--aux-target", default="projected", choices=["projected", "ls", "kfit"],
                    help="target of the pattern term — 'projected' = B⁺ᵀ ΔH B⁺ on the pattern (registered), 'ls' = the mass-weighted least-squares "
                         "ΔF supported on the pattern, 'kfit' = the same in the read-out's metric, the mode-basis K; both ridge-anchored by --ls-lam")
    ap.add_argument("--ls-lam", type=float, default=LAM_REL, help="ridge of the ls/kfit target toward the projected truth, relative to the normal "
                    "matrix's mean diagonal (0 = plain least squares — explodes on redundant internals)")
    ap.add_argument("--body-blocks", type=int, default=N_BLOCKS, help=f"interaction blocks of a fresh body (registered: {N_BLOCKS})")
    ap.add_argument("--body-width", type=int, default=N_S, help=f"scalar and vector channels of a fresh body (registered: {N_S})")
    ap.add_argument("--overfit-one", default=None, metavar="ID",
                    help="diagnostic: pool, size and both hold-outs = this one molecule; no inner validation, no early stopping; must reach ratio << 0.1")
    ap.add_argument("--pretrained", default=None, help="a `rungC_pretrain.py` checkpoint; its body is loaded, the head re-initialised per seed")
    ap.add_argument("--aggregation", default=AGGREGATION, choices=list(AGGREGATIONS),
                    help="neighbour-message pooling in the body: mean (default since 28 Sep) or sum (the body registered on 25 Sep)")
    ap.add_argument("--family-scale", default=None, metavar="FAMILY=FACTOR,...",
                    help="proxy check (a): multiply each named mode family's diagonal block of the training label (low level's mode basis) by its "
                         "factor; the read-outs still compare with the undistorted label")
    ap.add_argument("--distortion-file", default=None, metavar="JSON",
                    help="the anchor price (TASKS 82): distort the training label per molecule — per family one factor on the mean first-order "
                         "shift and one on the rest of the block, by the molecule's context (probes/anchor_price_plan.py distortion)")
    ap.add_argument("--pretrained-elements", default=None,
                    help="comma list of atomic numbers a pre-28-Sep checkpoint was trained on (Hessian QM9: 1,6,7,8,9); newer checkpoints carry it")
    return ap


def _fields(ns: argparse.Namespace) -> dict:
    fields = dict(vars(ns))
    if fields["pretrained_elements"]:
        fields["pretrained_elements"] = [int(z) for z in fields["pretrained_elements"].split(",")]
    return fields


def argv_of(cfg: TrainConfig) -> list[str]:
    """The command line that parses back into `cfg`: the two positionals, then every option whose value is not the parser's default
    (a flag is its field's name with dashes). Refuses a config it cannot write back to the same settings."""
    defaults = _fields(build_parser("").parse_args([cfg.molecules, cfg.out_prefix]))
    argv = [cfg.molecules, cfg.out_prefix]
    for field, value in cfg.model_dump().items():
        flag = "--" + field.replace("_", "-")
        if field in ("molecules", "out_prefix") or value == defaults[field]:
            continue
        if isinstance(value, bool):
            argv.append(flag if value else "--no-" + flag[2:])
        else:
            argv += [flag, ",".join(str(v) for v in value) if isinstance(value, list) else str(value)]
    if config_from_argv(argv) != cfg:
        raise ValueError(f"no command line gives these settings back: {argv}")
    return argv


def config_from_argv(argv: Sequence[str], description: str = "rung C trainer") -> TrainConfig:
    """The command line as a validated config, combinations only: input files are checked where the run starts (`parse_config`), because a
    chain's relative paths resolve in its step's folder and an earlier step may write them."""
    return TrainConfig(**_fields(build_parser(description).parse_args(argv)))


def parse_config(argv: Sequence[str] | None = None, description: str = "rung C trainer") -> TrainConfig:
    """The command line as a validated config; a conflict or a missing input file ends the program with every reason listed."""
    ap = build_parser(description)
    try:
        cfg = TrainConfig(**_fields(ap.parse_args(argv)))
    except ValueError as e:
        ap.error(str(e))
    if missing := cfg.missing_files():
        ap.error("; ".join(missing))
    return cfg
