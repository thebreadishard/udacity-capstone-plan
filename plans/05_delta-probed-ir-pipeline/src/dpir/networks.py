"""The ΔH network's step of the pipeline: which carried networks run (decisions 55 and 66), what their checkpoints say, and the
correction they make for one molecule folder.

The networks are module 05's (`m05/rungC_train.py` builds and loads them, `m05/rungC_infer.py` runs them); the registry is
`model_registry`. Those modules, and the module-05 and probes/ modules the scripts reach through this one (`MR`, `NK`, `RI`, `RT`,
`sha16`; `CORPUS`), are part of its interface.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from dpir.paths import CORPUS

# isort: split
# module 05's code and probes/, on the path through dpir.paths
import model_registry as MR
import network_kind as NK
import rungC_infer as RI
import rungC_train as RT
from anchor_registry import sha16

__all__ = ["CORPUS", "MR", "NETWORK", "NK", "RELEASE_CHECKS_SUFFIX", "RI", "RT", "TRUTH_HESSIAN", "ProductNetworks", "carried_models",
           "correction", "inner_validation_share", "load_networks", "product_networks", "reads_symmetrized", "release_checks_reason",
           "seed_corrections", "sha16", "train_ids"]

NETWORK = "ΔH-network"
RELEASE_CHECKS_SUFFIX = "_release_checks.json"   # probes/release_checks.py's record beside the release checkpoints
TRUTH_HESSIAN = "hessian_wb97x_analytic.npz"   # a corpus folder's ωB97X Hessian: the network's target


def carried_models(kind: str) -> tuple[Path, ...]:
    """The carried ΔH-network version's checkpoints of one kind in the model registry (decisions 55 and 66), one file per seed:
    `NK.MEASUREMENT` for anything that reads an error, `NK.RELEASE` for the networks trained on the hold-outs too."""
    return tuple(sorted(MR.OUT / k for k in MR.carried_keys(MR.read_status(MR.STATUS_FILE), NETWORK, kind)))


@dataclass(frozen=True)
class ProductNetworks:
    """The networks step 4 runs (decision 66), and why a carried version's release networks are not among them when they exist."""

    models: tuple[Path, ...]
    kind: str
    held_back: str | None = None


def release_checks_reason(release: tuple[Path, ...], measurement: tuple[Path, ...]) -> str | None:
    """None when `probes/release_checks.py`'s record beside the release checkpoints passed for exactly these files of both kinds
    (names, and hashes where this machine has the files); else why the release networks may not be run."""
    stems = {p.name.partition("_model_")[0] for p in release}
    if len(stems) != 1:
        return f"the release checkpoints are of {len(stems)} stems ({sorted(stems)}); one version's share one"
    path = release[0].parent / f"{stems.pop()}{RELEASE_CHECKS_SUFFIX}"
    if not path.is_file():
        return f"no checks record {path.name} beside them (python probes/release_checks.py makes it)"
    rec = json.loads(path.read_text(encoding="utf-8"))
    if rec.get("passed") is not True:
        return f"{path.name} refused them: {'; '.join(rec.get('refusals', [])) or 'no reason recorded'}"
    for kind, files in ((NK.RELEASE, release), (NK.MEASUREMENT, measurement)):
        if sorted(rec[kind]) != sorted(p.name for p in files):
            return f"{path.name} checked other {kind} networks ({', '.join(rec[kind])})"
        differ = [p.name for p in files if p.is_file() and rec["model_sha16"][p.name] != sha16(p)]
        if differ:
            return f"{path.name} checked other files of the same names: {', '.join(differ)}"
    return None


def product_networks() -> ProductNetworks:
    """What the pipeline ships: the carried version's release networks when it has them and their checks record passed; otherwise
    its measurement networks, as before decision 66 — with the reason when release networks exist and are held back."""
    measurement, release = carried_models(NK.MEASUREMENT), carried_models(NK.RELEASE)
    if not release:
        return ProductNetworks(measurement, NK.MEASUREMENT)
    reason = release_checks_reason(release, measurement)
    if reason:
        return ProductNetworks(measurement, NK.MEASUREMENT, reason)
    return ProductNetworks(release, NK.RELEASE)


def train_ids(models: tuple[Path, ...]) -> set[str]:
    """Every molecule a model fitted or stopped on (its checkpoint's train_ids, the inner validation included), over all models."""
    import torch

    ids: set[str] = set()
    for p in models:
        ids |= set(torch.load(p, map_location="cpu", weights_only=False)["train_ids"])
    return ids


def inner_validation_share(models: tuple[Path, ...]) -> float:
    """The share of its training molecules each model was stopped on and not fitted on (its checkpoint's --inner-val); models of
    different shares are not one recipe and are refused."""
    import torch

    shares = {float(torch.load(p, map_location="cpu", weights_only=False)["args"]["inner_val"]) for p in models}
    if len(shares) != 1:
        raise ValueError(f"the models were trained with {len(shares)} inner-validation shares ({sorted(shares)}); one recipe has one")
    return shares.pop()


def load_networks(models: tuple[Path, ...]) -> list[tuple[Any, Any]]:
    """Each seed's network with the settings its input tensors are built under, loaded once for every molecule they correct."""
    loaded = []
    for p in models:
        model, ck = RT.load_hybrid_model(p)
        loaded.append((model, RT.tensor_config(ck)))
    return loaded


def reads_symmetrized(models: tuple[Path, ...]) -> bool:
    """Whether these networks read symmetrized molecules (TASKS 388); networks of both kinds are refused."""
    if not models:
        raise ValueError("no networks named: nothing says how the molecule is read")
    kinds = {RT.record_symmetrize(RT.load_hybrid_model(p)[1]) for p in models}
    if len(kinds) != 1:
        raise ValueError("the networks read molecules two ways (symmetrized and as they are): one molecule cannot serve both")
    return kinds.pop()


def seed_corrections(networks: list[tuple[Any, Any]], d: Path) -> list[np.ndarray]:
    """Each seed's ΔH (Cartesian, hartree/bohr², the low level's frame) for the molecule of folder `d`: its geometry.json and its
    low-level Hessian, as `rungC_infer` reads them."""
    return [RI.delta_H(model, RI.input_tensors_of(d, settings)).numpy().astype(float) for model, settings in networks]


def correction(models: tuple[Path, ...], d: Path) -> tuple[np.ndarray, list[np.ndarray]]:
    """The pipeline's step 4: the seeds' mean ΔH and each seed's (Cartesian, hartree/bohr², the low level's frame)."""
    per_seed = seed_corrections(load_networks(models), d)
    return np.mean(per_seed, axis=0), per_seed
