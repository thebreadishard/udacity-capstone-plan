"""The pipeline's first version (TASKS 146, decision 64; `PIPELINE_BUILD_NOTE_2026-10-29.md`): one neutral, closed-shell aromatic molecule in
— a SMILES or an xyz file — and its infrared spectrum out, band positions and heights, computed on the laptop alone.

Each step is one function on existing code:

1. `start_geometry` — the corpus's own start geometry (`corpus/run_corpus.start_geometry`: RDKit ETKDG + MMFF, seed 0), or the given xyz
   with its atoms in the order the canonical SMILES gives (`smiles_route_order`);
   then `from_corpus` (`m08/reuse.py`, TASKS 150): a molecule the corpus computed at these settings takes its optimised geometry,
   Hessian and APT from there, in the canonical atom order, and skips steps 2–3; the record says which folder, or why not;
2. `optimise` — `corpus/psi4_worker.py` with deck v1 and "hessians": false, in the Windows conda env `qc` (psi4 1.11, the deck's engine);
   an optimised geometry whose bonds are not the admitted molecule's is refused here, before the Hessian (`same_molecule`, TASKS 279);
3. `low_level` — `corpus/analytic_hessians.py --functionals b3lyp` in WSL pyscf under `probes/wsl_capped.sh`: the analytic B3LYP Hessian
   and its APT;
4. `correction` — the carried ΔH network's seeds through `m05/rungC_infer.py`: their mean ΔH and each seed's;
5. `spectra` — `m08.spectrum.series` on H_low + ΔH with the B3LYP APT, each seed's positions beside it, and as the baseline only the
   B3LYP spectrum with PAHdb's 6-31G* factor per region (Bauschlicher et al. 2018, Table 2; `probes/scale_factor_baseline.py`);
   then `measure_own_spread` (`m08/own_spread.py`, aromir's rule): the networks correct the molecule again turned, mirrored and
   listed in other atom orders, and a band is licensed only where its own position stayed within the licence line of the printed one;
6. `anharmonic.step` (`m08/anharmonic.py`, TASKS 211; asked for with --anharmonic-minutes) — each band's anharmonic position ν = ω + Δ_anh
   beside its harmonic ω: the registered model x2* on the molecule's GFN2-xTB quartic force field (computed in WSL under
   `probes/wsl_capped.sh`), carried from the B3LYP modes to the corrected bands by mode overlap. A band the step cannot serve keeps ω
   and says why; a molecule whose force field cannot be made keeps every ω and says why. No licence is claimed for ν.

**Two deliveries.** A GFN2-xTB force field took 19 minutes for a 12-atom molecule and 53 to 98 for 20 atoms on this laptop
(`probes/results_m1/s2_xtb_2026-10-18`, two processes), where steps 1–5 take minutes. So the pipeline delivers after step 5: the
complete record and certificate at harmonic positions, saying that step 6 is running and what it will add. Step 6 then runs under
a time budget (--anharmonic-minutes; the force field is stopped there, inside WSL), and the record and certificate
are written a second time: with each band's ν, its Δ_anh and the step's error bar — or, where the step ran out of time or
failed, finalised at the harmonic positions with the reason. `pipeline.json` lists both deliveries with their times. A time said
of 'the pipeline' — the demo's half hour — is the first delivery's; the second adds the anharmonic estimate and nothing else.

**The step's default.** --anharmonic-minutes defaults to 0: off until the first real run has passed its four checks (TASKS 211):
Δ_anh per band within about 1 cm⁻¹ of the stored-field certificate on benzene, no band lost beyond the stored case (28 of 30
stepped), degenerate pairs with equal steps, time and peak memory recorded; then the default becomes 120. Until then no run of
the pipeline starts a GFN2-xTB force field unless its command names a budget (the run is
`probes/runspecs/pipeline_benzene_anharmonic.json`, the checks `probes/results_m1/anharmonic_step_2026-11-16/first_run_checks.py`),
and a certificate without the step says in one line that the step exists, was not run, and how it is switched on.

Every refusal — the charge state, a radical, no aromatic ring, more than one molecule, an element the carried models never saw, a model
that is not carried, an output folder in use — comes before step 1, and so does the reading of the anharmonic step's artefact. A molecule
with a kind of charged atom or a size of aromatic ring the networks' training molecules lack is admitted with that caveat
(`m08.domain`, TASKS 279): its positions are printed and no band of it is licensed. The record
says of every band which position it prints (`m08/positions.py`). A run that stops — refused, failed or interrupted — says so in its
`progress.json` with the reason (a refusal at admission writes one in the folder made for it), so the live show does not wait on it.

    python -m m08.pipeline --name benzene --smiles c1ccccc1 --out <folder> [--threads 6] [--psi4-python <qc env python>]
                          [--pyscf-python <WSL python>] [--no-reuse] [--anharmonic-minutes 120 | --no-anharmonic]
"""
from __future__ import annotations

import argparse
import json
import os
import shlex
import subprocess
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path, PureWindowsPath
from typing import Any

import numpy as np
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from . import domain as DOMAIN
from . import molecule as M
from . import paths
from . import reuse as R
from .catalog import PLAN, Catalog
from .progress import Progress
from .spectrum import cheap_apt, series

M05 = paths.resolve("modules/05_support_predictor", must_exist=False)   # module 05: live in the plan, its copy in a submitted snapshot
# the code imported from outside this module's folder: the live folders in the plan repository, their copies under snapshot/ in a
# submitted one (m08/make_snapshot.py copies the source of every module the scenarios import)
CODE_FOLDERS = ("modules/05_support_predictor/m05", "modules/05_support_predictor/corpus", "probes", "src")
for _p in CODE_FOLDERS:
    sys.path.insert(0, str(paths.resolve(_p)))
import model_registry as MR  # noqa: E402  (module 05's code is not a package)
import molecular_symmetry as MS  # noqa: E402
import network_kind as NK  # noqa: E402
import run_corpus as RC  # noqa: E402
import rungC_infer as RI  # noqa: E402
import rungC_train as RT  # noqa: E402
from anchor_registry import sha16  # noqa: E402
from apt import CPHF_BOUND, SUM_RULE_LIMIT  # noqa: E402
from learning_curve_layerA import normal_modes  # noqa: E402
from rungC_equivariant import Z_OF  # noqa: E402
from rungC_intensities import mode_intensities  # noqa: E402
from scale_factor_baseline import PAHDB_FACTORS, TABLE2_REGION_EDGES, pahdb_scaled  # noqa: E402

from dpir.provenance import git_state, provenance  # noqa: E402

BASELINE_BASIS = "6-31G*"              # the basis of the B3LYP Hessian (deck v1), so the row of PAHdb's factors the baseline takes
PIPELINE_VERSION = "0.15"              # modules/PIPELINE.md
NETWORK = "ΔH-network"
CORPUS_ROOT = M05 / "corpus"
CORPUS = CORPUS_ROOT / "molecules"
PSI4_WORKER = M05 / "corpus" / "psi4_worker.py"
ANALYTIC = M05 / "corpus" / "analytic_hessians.py"
WSL_CAPPED = PLAN / "probes" / "wsl_capped.sh"
WSL_PYSCF = "~/qc215/bin/python"      # pyscf 2.15.0: the low-mode repair needs it, and 2.14.0 refuses it (TASKS 225)
WSL_PYSCF_VERSION = "2.15.0"           # the pyscf of WSL_PYSCF's environment
LOW_GRID = (99, 590)                   # the analytic Hessian's and APT's grid: the corpus's labels, so a reused folder is what step 3 computes
PYSCF_HEADROOM_MB = 584                # pyscf's max_memory below the cap: probes/cation_analytic_all.sh's measured margin (19 Oct 2026)
KILLED_AT_CAP = (137, 143)             # wsl_capped.sh's kill, and the systemd scope's (probes/cation_oom_check.sh)
APT_FAILED = 3                         # analytic_hessians.py: the Hessian is written, the APT failed its checks
CORRECTION = "correction.npz"
RELEASE_CHECKS_SUFFIX = "_release_checks.json"   # probes/release_checks.py's record beside the release checkpoints
TRUTH_HESSIAN = "hessian_wb97x_analytic.npz"   # a corpus folder's ωB97X Hessian: the network's target
REUSE_SETTINGS = R.Settings(deck=RC.DECK, grid=LOW_GRID, cphf_bound=CPHF_BOUND, sum_rule_limit=SUM_RULE_LIMIT)


class Refused(Exception):
    """The molecule or the settings are refused before any computation; `reasons` names each."""

    def __init__(self, reasons: list[str]) -> None:
        super().__init__("; ".join(reasons))
        self.reasons = reasons


class AnotherMolecule(RuntimeError):
    """The optimisation formed or broke a bond: its minimum is not the molecule admitted (aromir's `AnotherMoleculeError`)."""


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


def default_psi4_python() -> Path | None:
    """The qc env's interpreter as run_corpus.py takes it: CORPUS_QC_PYTHON, no personal default path."""
    return RC.QC_PYTHON


class PipelineConfig(BaseModel):
    """One request's settings, checked when built; refused combinations raise before anything is read."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    name: str = Field(pattern=r"^[A-Za-z0-9_-]{1,64}$")
    out_root: Path
    smiles: str | None = None
    xyz: Path | None = None
    charge: int = 0
    multiplicity: int = 1
    models: tuple[Path, ...] = Field(default_factory=lambda: product_networks().models)        # looked up at build time, so a test can
    psi4_python: Path | None = Field(default_factory=lambda: default_psi4_python())     # point it at a pin model
    pyscf_python: str = Field(WSL_PYSCF, pattern=r"^[~A-Za-z0-9_./-]+$")
    threads: int = Field(6, ge=1, le=32)    # the timed runs' count: the time estimate is fitted at the thread count it is asked for
    psi4_memory_gb: int = Field(4, ge=1, le=64)
    wsl_cap_mb: int = Field(6144, ge=2048, le=65536)
    reuse_corpus: bool = True                # TASKS 150: steps 2–3 from the corpus where it holds the molecule at these settings
    reuse_only: bool = False                 # TASKS 146: refuse a molecule the corpus cannot give steps 2–3 for, before computing
    corpus: Path = CORPUS_ROOT               # its manifest.csv and molecules/
    # TASKS 211: step 6's time budget, each band's ν = ω + Δ_anh; 0 is off. The default is 0 for now —
    # off until the first real run has passed its four checks (TASKS 211): Δ_anh per band within about 1 cm⁻¹ of the stored-field
    # certificate on benzene, no band lost beyond the stored case (28 of 30 stepped), degenerate pairs with equal steps, time and
    # peak memory recorded; then the default becomes 120
    # (decided 14 Nov 2026: on by default; held back on 16 Nov, because the nightly suite and the demo rehearsal run the pipeline
    # beside a live training and the step has not yet run once on a pipeline geometry)
    anharmonic_minutes: float = Field(0, ge=0, le=2880)
    anharmonic_shards: int = Field(2, ge=1, le=16)              # dxtb processes of the xtb force field; threads // shards threads each
    anharmonic_cap_mb: int = Field(1536, ge=1024, le=16384)     # its WSL cap: the bound probes/runspecs/routea_xtb.json ran under

    @field_validator("models")
    @classmethod
    def _some_models(cls, v: tuple[Path, ...]) -> tuple[Path, ...]:
        if not v:
            raise ValueError(f"no model: the registry lists no carried {NETWORK} checkpoint")
        return v

    @field_validator("out_root")
    @classmethod
    def _absolute(cls, v: Path) -> Path:
        return v.resolve()                 # psi4 (Windows) and pyscf (WSL) must name the same folder

    @model_validator(mode="after")
    def _one_closed_shell_input(self) -> PipelineConfig:
        if (self.smiles is None) == (self.xyz is None):
            raise ValueError("give exactly one of smiles and xyz")
        if (self.charge, self.multiplicity) != (0, 1):
            raise ValueError(f"charge {self.charge}, multiplicity {self.multiplicity}: this version is for neutral closed-shell molecules "
                             "(cations and other open shells are on the backlog; TASKS 98, 121)")
        if self.psi4_python is None or not self.psi4_python.is_file():
            raise ValueError(f"the qc env's python ({self.psi4_python}) is not a file: set CORPUS_QC_PYTHON or pass --psi4-python")
        if self.xyz is not None and not self.xyz.is_file():
            raise ValueError(f"{self.xyz}: no such xyz file")
        if self.reuse_only and not self.reuse_corpus:
            raise ValueError("--reuse-only with --no-reuse: nothing could run")
        if self.anharmonic_shards > self.threads:
            raise ValueError(f"{self.anharmonic_shards} force-field processes on {self.threads} threads: more processes than cores")
        if 0 < self.anharmonic_minutes < 1:
            raise ValueError(f"an anharmonic time budget of {self.anharmonic_minutes:g} minutes: at least 1, or 0 to switch the step off")
        return self

    @property
    def folder(self) -> Path:
        return self.out_root / self.name

    @property
    def anharmonic(self) -> bool:
        """Whether step 6 runs: it has a time budget."""
        return self.anharmonic_minutes > 0


@dataclass(frozen=True)
class Admission:
    """What the refusal checks read — the molecule's elements and size against the carried models' training set, the models' registry
    entries — and the canonical SMILES and formula the certificate names the molecule by. When `models` are release networks
    (decision 66), `measurement_models` are the version's measurement networks, whose records give the error bars; when they are
    measurement networks although the version has release networks, `release_held_back` says why."""

    smiles: str
    formula: str
    elements: tuple[str, ...]
    n_atoms: int
    training_elements: tuple[str, ...]
    training_atoms: tuple[int, int]
    models: tuple[dict, ...]
    measurement_models: tuple[dict, ...] = ()
    release_held_back: str | None = None
    input_changes: tuple[str, ...] = ()
    outside_training_chemistry: tuple[str, ...] = ()

    def record(self) -> dict:
        """The admission as pipeline.json holds it. The two fields of decision 66, what reading the input changed (`m08.molecule`:
        atom maps cleared) and what the molecule holds that no training molecule does (`m08.domain`) are written only when they say
        something, so a run of measurement networks on a plainly written molecule inside the training chemistry writes the record it
        always wrote."""
        optional = ("measurement_models", "release_held_back", "input_changes", "outside_training_chemistry")
        kept = {k: v for k, v in vars(self).items() if k not in optional or v}
        return kept | {"inside_training_sizes": self.inside_training_sizes}

    @property
    def inside_training_sizes(self) -> bool:
        return self.training_atoms[0] <= self.n_atoms <= self.training_atoms[1]


def rdkit_molecule(cfg: PipelineConfig) -> M.Standardised | None:
    """The request as the pipeline's molecule (`m08.molecule.standard_molecule`) with explicit hydrogens — an xyz file's bonds from its
    geometry, its atoms in the file's order — or None when it does not parse."""
    if cfg.smiles is not None:
        return M.from_smiles(cfg.smiles)
    return M.from_xyz(cfg.xyz, cfg.charge)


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


def network_kinds(models: tuple[Path, ...]) -> dict[str, str]:
    """Each model file's kind (decision 66: measurement or release), from its checkpoint's own saved arguments."""
    import torch

    return {p.name: NK.kind_of_checkpoint(torch.load(p, map_location="cpu", weights_only=False), p.name) for p in models}


def training_set(models: tuple[Path, ...]) -> tuple[tuple[str, ...], tuple[int, int]]:
    """The elements and the atom-count range of the molecules the models were trained on, from each checkpoint's train_ids and the corpus."""
    elements: set[str] = set()
    sizes = []
    for i in sorted(train_ids(models)):
        g = CORPUS / i / "geometry.json"
        if not g.is_file():
            raise FileNotFoundError(f"{i}, a training molecule of the carried models, has no {g}")
        symbols = json.loads(g.read_text(encoding="utf-8"))["symbols"]
        elements |= {s.upper() for s in symbols}
        sizes.append(len(symbols))
    return tuple(sorted(elements)), (min(sizes), max(sizes))


def model_entries(models: tuple[Path, ...]) -> tuple[list[dict], list[str]]:
    """Each model's registry entry with its file hash, and the reasons to refuse: a model that is not carried (decision 55), or seeds of
    different versions."""
    entries, reasons = [], []
    for p in models:
        try:
            s = MR.require_carried(p, kind=None)                # either kind: `admitted_models` sorts them
        except SystemExit as e:
            reasons.append(str(e))
            continue
        released = {NK.FIELD: NK.RELEASE} if NK.stated_kind(s, p.name) == NK.RELEASE else {}       # a measurement entry is as it always was
        entries.append({"path": str(p), "sha16": sha16(p), "network": s["network"], "version": s["version"], "status": s["status"]} | released)
    if len({e["version"] for e in entries}) > 1:
        reasons.append(f"the models are of different versions: {sorted({e['version'] for e in entries})}")
    if len({NK.stated_kind(e, e["path"]) for e in entries}) > 1:
        reasons.append("the models are of both kinds, measurement and release (decision 66): step 4 runs the seeds of one")
    return entries, reasons


@dataclass(frozen=True)
class AdmittedModels:
    """The models' registry entries; for release networks the measurement networks' entries; why release networks are held back."""

    entries: tuple[dict, ...]
    measurement: tuple[dict, ...] = ()
    held_back: str | None = None


def admitted_models(models: tuple[Path, ...]) -> tuple[AdmittedModels, list[str]]:
    """`model_entries`, and decision 66's part of the admission. A registry entry whose kind its checkpoint contradicts is refused.
    Release networks run only with carried measurement networks of their version (the error bars are read on those) and a checks
    record that passed for exactly these files. Measurement networks run as always; when the carried version has release networks,
    the reason they are not the ones running goes into the record."""
    entries, reasons = model_entries(models)
    if reasons:
        return AdmittedModels(tuple(entries)), reasons
    entered = {Path(e["path"]).name: NK.stated_kind(e, e["path"]) for e in entries}
    reasons = [f"{name} is entered in the registry as a {entered[name]} network and its checkpoint says {kind} (decision 66)"
               for name, kind in network_kinds(models).items() if kind != entered[name]]
    measurement, release = carried_models(NK.MEASUREMENT), carried_models(NK.RELEASE)
    if NK.RELEASE not in entered.values():
        held_back = (release_checks_reason(release, measurement) or "this run was given the measurement networks") if release else None
        return AdmittedModels(tuple(entries), held_back=held_back), reasons
    measured, measured_reasons = model_entries(measurement)
    if {e["version"] for e in measured} != {e["version"] for e in entries}:
        reasons.append(f"the release networks are of version {sorted({e['version'] for e in entries})} and the carried measurement networks, "
                       f"whose records give the error bars, of {sorted({e['version'] for e in measured})}")
    if reason := release_checks_reason(models, measurement):
        reasons.append(f"release networks run only after their checks have passed (decision 66): {reason}")
    return AdmittedModels(tuple(entries), tuple(measured)), reasons + measured_reasons


def admit(cfg: PipelineConfig) -> Admission:
    """Every refusal before any computation; raises Refused with all reasons found."""
    reasons = []
    if cfg.folder.exists() and any(cfg.folder.iterdir()) and not Progress.refused_only(cfg.folder):
        reasons.append(f"{cfg.folder} exists and is not empty: a result is never overwritten")
    admitted, model_reasons = admitted_models(cfg.models)
    reasons += model_reasons
    got = rdkit_molecule(cfg)
    if got is None:
        raise Refused([*reasons, f"the input ({cfg.smiles or cfg.xyz}) does not parse as a molecule"])
    m = got.mol
    from rdkit import Chem

    elements = tuple(sorted({a.GetSymbol().upper() for a in m.GetAtoms()}))
    if (fragments := len(Chem.GetMolFrags(m))) > 1:
        reasons.append(f"the input holds {fragments} separate molecules: one molecule per run")
    if sum(a.GetFormalCharge() for a in m.GetAtoms()) != 0:
        reasons.append("the molecule carries a net formal charge: this version is for neutral molecules")
    if any(a.GetNumRadicalElectrons() for a in m.GetAtoms()):
        reasons.append("the molecule has unpaired electrons: this version is for closed-shell molecules")
    if not any(a.GetIsAromatic() for a in m.GetAtoms()):
        reasons.append("no aromatic ring: the carried models were trained on aromatic molecules only")
    if model_reasons:
        raise Refused(reasons)
    training_elements, training_atoms = training_set(cfg.models)
    unseen = sorted(set(elements) - set(training_elements) | (set(elements) - set(Z_OF)))
    if unseen:
        reasons.append(f"element(s) {', '.join(unseen)} outside the carried models' training set ({', '.join(training_elements)})")
    if reasons:
        raise Refused(reasons)
    from rdkit.Chem.rdMolDescriptors import CalcMolFormula

    from . import seen as S  # that module imports this one

    smiles = M.canonical_of(m)
    return Admission(smiles, CalcMolFormula(m), elements, m.GetNumAtoms(), training_elements, training_atoms,
                     admitted.entries, admitted.measurement, admitted.held_back, got.notes,
                     DOMAIN.outside_training_chemistry(smiles, S.trained_smiles(cfg.models)))


def canonical_smiles(smiles: str) -> str:
    """The canonical SMILES of the pipeline's molecule (`m08.molecule`): parsed again it numbers the atoms the same way for every writing
    of the molecule."""
    if (c := M.canonical(smiles)) is None:
        raise ValueError(f"{smiles}: does not parse as a molecule")
    return c


def smiles_route_order(m) -> list[int]:
    """The atoms of an RDKit molecule with explicit hydrogens in the order the SMILES route numbers them: the heavy atoms as the canonical
    SMILES writes them (parsed again, RDKit numbers them in that order), then the hydrogens as AddHs appends them, heavy atom by heavy
    atom. Hydrogens on one heavy atom (a methyl's) are equivalent in the bond graph and keep their order in the input."""
    from rdkit import Chem

    heavy = [a.GetIdx() for a in m.GetAtoms() if a.GetAtomicNum() > 1]
    skeleton = M.without_hydrogens(m)                                  # the heavy atoms keep their relative order
    Chem.MolToSmiles(skeleton)
    written = [heavy[k] for k in skeleton.GetPropsAsDict(True, True)["_smilesAtomOutputOrder"]]
    hydrogens = [h.GetIdx() for c in written for h in sorted(m.GetAtomWithIdx(c).GetNeighbors(), key=lambda a: a.GetIdx())
                 if h.GetAtomicNum() == 1]
    if sorted(written + hydrogens) != list(range(m.GetNumAtoms())):
        raise ValueError("the SMILES route's order does not cover every atom once (a hydrogen bonded to no heavy atom?)")
    return written + hydrogens


def xyz_order(cfg: PipelineConfig) -> list[int]:
    """The xyz file's atom index of each atom the pipeline computes, in the SMILES route's order (`smiles_route_order`)."""
    got = rdkit_molecule(cfg)
    if got is None:
        raise ValueError(f"{cfg.xyz}: does not parse as a molecule")
    return smiles_route_order(got.mol)


def xyz_atoms(path: Path) -> list[list]:
    """An xyz file's atoms as [symbol, x, y, z] in Å, in the file's order."""
    lines = path.read_text(encoding="utf-8").split("\n")
    n = int(lines[0])
    return [[w[0], float(w[1]), float(w[2]), float(w[3])] for w in (ln.split() for ln in lines[2:2 + n])]


def start_geometry(cfg: PipelineConfig) -> tuple[list[list], dict | None]:
    """(atoms as [symbol, x, y, z] in Å, the optimiser options): the corpus's start geometry and options from the canonical SMILES —
    the network's answer depends on the atom order (up to 2.9 cm⁻¹ between two writings of phenanthrene, probes/network_invariance_check.py,
    30 Oct 2026), so every writing must reach it in one order — or the xyz's own geometry, its atoms put in that same order (0.7)."""
    if cfg.smiles is not None:
        smiles = canonical_smiles(cfg.smiles)
        xyz, _optimise = RC.start_geometry({"layer": "A", "smiles": smiles})
        return xyz, RC.opt_options_for({"smiles": smiles})
    atoms = xyz_atoms(cfg.xyz)
    return [atoms[k] for k in xyz_order(cfg)], None


def _run(argv: list[str], log: Path, what: str) -> int:
    """One external step with its output in `log`; the exit code."""
    with log.open("w", encoding="utf-8") as fh:
        rc = subprocess.run(argv, stdout=fh, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, check=False).returncode
    print(f"[pipeline] {what}: exit {rc} ({log.name})", flush=True)
    return rc


def optimise(cfg: PipelineConfig, xyz: list[list], opt_options: dict | None) -> dict:
    """Step 2: the B3LYP/6-31G* optimisation of deck v1 (no Hessians); psi4's result.json."""
    d = cfg.folder
    deck = json.loads(RC.DECK.read_text(encoding="utf-8")) | {"threads": cfg.threads, "memory_gb": cfg.psi4_memory_gb}
    job = {"id": cfg.name, "layer": "pipeline", "xyz_angstrom": xyz, "deck": deck, "out_dir": str(d), "optimise": True, "grid_check": False,
           "hessians": False} | ({"opt_options": opt_options} if opt_options else {})
    (d / "job.json").write_text(json.dumps(job), encoding="utf-8")
    rc = _run([str(cfg.psi4_python), str(PSI4_WORKER), str(d / "job.json")], d / "psi4_worker.log", "optimisation (psi4)")
    res = json.loads((d / "result.json").read_text(encoding="utf-8")) if (d / "result.json").is_file() else {}
    if rc != 0 or res.get("status") != "done" or not (d / "geometry.json").is_file():
        raise RuntimeError(f"the optimisation failed (exit {rc}): {res.get('error', 'no result.json')[-800:]}")
    same_molecule(cfg)
    return res


def same_molecule(cfg: PipelineConfig) -> None:
    """Refuse an optimised geometry whose bonds are not the admitted molecule's (`molecule.changed_bonds`), with aromir's message
    (`pipeline._same_molecule` at 52cf119); the geometry stays in the folder. A request admitted gives the same canonical SMILES here.

    Raises:
        AnotherMolecule: A bond formed or broke in the optimisation.
    """
    got = rdkit_molecule(cfg)
    if got is None:
        raise ValueError(f"the input ({cfg.smiles or cfg.xyz}) does not parse as a molecule, though it was admitted")
    smiles = M.canonical_of(got.mol)
    path = cfg.folder / "geometry.json"
    geometry = json.loads(path.read_text(encoding="utf-8"))
    changes = M.changed_bonds(smiles, geometry["symbols"], np.asarray(geometry["coords_bohr"], float) * R.BOHR_ANGSTROM)
    if changes:
        raise AnotherMolecule(
            f"the optimised geometry is another molecule than {smiles}: {'; '.join(changes)} "
            "(atoms numbered in the canonical order). Its spectrum would be named after a "
            f"molecule it is not. The geometry is kept in {path}")


def wsl_path(p: Path) -> str:
    """An absolute Windows path as WSL mounts it (C:\\x\\y → /mnt/c/x/y); the callers pass resolved paths."""
    w = PureWindowsPath(p)
    if not w.drive or not w.is_absolute():
        raise ValueError(f"{p}: not an absolute Windows drive path")
    return "/mnt/" + w.drive[0].lower() + "/" + "/".join(w.parts[1:])


def low_level_command(cfg: PipelineConfig) -> list[str]:
    """Step 3's command: analytic_hessians.py on the folder, B3LYP only, under the WSL memory cap."""
    q = shlex.quote
    inner = (f"export PYSCF_TMPDIR=$HOME/qc_tmp TMPDIR=$HOME/qc_tmp OMP_NUM_THREADS={cfg.threads} PYTHONUNBUFFERED=1; mkdir -p $HOME/qc_tmp; "
             f"cd {q(wsl_path(ANALYTIC.parent))} && bash {q(wsl_path(WSL_CAPPED))} {cfg.wsl_cap_mb} -- {cfg.pyscf_python} {ANALYTIC.name} "
             f"{q(wsl_path(cfg.folder))} --functionals b3lyp --grid {LOW_GRID[0]},{LOW_GRID[1]} --threads {cfg.threads} "
             f"--max-memory {cfg.wsl_cap_mb - PYSCF_HEADROOM_MB}")
    return ["wsl.exe", "-e", "bash", "-lc", inner]


def low_level(cfg: PipelineConfig) -> dict:
    """Step 3: the analytic B3LYP Hessian and APT; refuses a geometry with an imaginary mode. analytic_check.json's B3LYP entry."""
    d = cfg.folder
    rc = _run(low_level_command(cfg), d / "analytic.log", "analytic B3LYP Hessian and APT (WSL pyscf)")
    if rc in KILLED_AT_CAP:
        raise RuntimeError(f"the analytic Hessian was stopped at the WSL cap of {cfg.wsl_cap_mb} MB: raise --wsl-cap-mb")
    if rc == APT_FAILED:
        raise RuntimeError("the APT failed its checks (analytic.log): no heights can be drawn")
    if rc != 0 or not (d / RI.LOW_HESSIAN).is_file():
        raise RuntimeError(f"the analytic Hessian failed (exit {rc}; analytic.log)")
    n_imag = json.loads((d / "result.json").read_text(encoding="utf-8"))["n_imaginary_b3lyp"]
    if n_imag:
        raise RuntimeError(f"{n_imag} imaginary B3LYP mode(s): the optimised geometry is not a minimum, so no spectrum is drawn")
    return json.loads((d / "analytic_check.json").read_text(encoding="utf-8"))


def from_corpus(cfg: PipelineConfig, xyz: list[list], opt_options: dict | None) -> dict:
    """Steps 2–3 from the corpus (`m08/reuse.py`) when it holds the molecule as these steps would compute it: the record of what was
    reused, or why it was not."""
    if not cfg.reuse_corpus:
        return {"reused": False, "why": ["switched off (--no-reuse)"]}
    if cfg.smiles is None:
        return {"reused": False, "why": ["an xyz input is optimised from its own geometry"]}
    start = R.Start(np.asarray([row[1:] for row in xyz], float), opt_options)
    return R.reuse(canonical_smiles(cfg.smiles), start, cfg.folder, cfg.corpus, REUSE_SETTINGS)


def low_level_files(cfg: PipelineConfig, seconds: dict[str, float], progress: Progress) -> tuple[dict, dict, dict]:
    """Steps 1–3: (the optimisation's result, the analytic check, the reuse record), from the corpus or computed; each step's seconds,
    and each station's state in `progress`."""
    t = time.time()
    progress.start("geometry")
    xyz, opt_options = start_geometry(cfg)
    progress.done("geometry")
    reused = from_corpus(cfg, xyz, opt_options)
    if reused["reused"]:
        seconds["reuse"] = round(time.time() - t, 1)
        d = cfg.folder
        psi4 = json.loads((d / "result.json").read_text(encoding="utf-8"))
        check = json.loads((d / "analytic_check.json").read_text(encoding="utf-8"))
        progress.reused("optimise", psi4["timings_s"]["optimise"])
        progress.reused("hessian", check["b3lyp"]["seconds"])
        return psi4, check, reused
    if cfg.reuse_only:
        raise Refused([f"--reuse-only: the corpus cannot give steps 2–3 — {'; '.join(reused['why'])}"])
    print(f"[pipeline] computed, not reused: {'; '.join(reused['why'])}", flush=True)
    progress.start("optimise")
    psi4 = optimise(cfg, xyz, opt_options)
    progress.done("optimise")
    seconds["optimise"] = round(time.time() - t, 1)
    t = time.time()
    progress.start("hessian")
    check = low_level(cfg)
    progress.done("hessian")
    seconds["low_level"] = round(time.time() - t, 1)
    return psi4, check, reused


def load_networks(models: tuple[Path, ...]) -> list[tuple[Any, Any]]:
    """Each seed's network with the settings its input tensors are built under. The own-spread check loads them once for all its
    presentations; the pipeline loads them for step 4 and again for that check (`correction`, `measure_own_spread`)."""
    loaded = []
    for p in models:
        model, ck = RT.load_hybrid_model(p)
        loaded.append((model, RT.tensor_config(ck)))
    return loaded


def symmetrized_input(models: tuple[Path, ...], d: Path) -> dict | None:
    """Between the low level and the network (TASKS 388): under networks that read symmetrized molecules, the folder's molecule is made
    exactly symmetric where it is — geometry, Hessian and APT averaged over its symmetries, the computed files kept in its
    `as_computed` folder — so that the network, the spectrum and the licence's own spread read one molecule. Returns geometry.json's
    symmetry record, or None under networks that read molecules as they are."""
    return MS.symmetrize_in_place(d) if reads_symmetrized(models) else None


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
    """Step 4: the seeds' mean ΔH and each seed's (Cartesian, hartree/bohr², the low level's frame)."""
    per_seed = seed_corrections(load_networks(models), d)
    return np.mean(per_seed, axis=0), per_seed


def measure_own_spread(models: tuple[Path, ...], d: Path, smiles: str) -> float:
    """The licence's measurement on this molecule (`m08/own_spread.py`): the networks correct it again turned, mirrored and listed in
    other atom orders, and how far each band lay from the saved correction's is written beside it for the certificate. Returns its
    seconds."""
    from . import own_spread as OS  # that module imports this one

    t = time.time()
    OS.measure_result(models, d, smiles)
    return round(time.time() - t, 1)


def save_correction(d: Path, dH: np.ndarray, dH_seeds: list[np.ndarray], models: tuple[Path, ...]) -> None:
    """The network's output beside its inputs — the seed mean and each seed's ΔH with the models' file names — so that the certificate
    reads the result instead of re-running the network."""
    tmp = d / f"{CORRECTION}.tmp.npz"
    np.savez(tmp, dH=dH, dH_seeds=np.stack(dH_seeds), models=np.array([m.name for m in models]))
    os.replace(tmp, d / CORRECTION)


def scaled_baseline(sticks: list[dict]) -> list[dict]:
    """The B3LYP sticks with PAHdb's 6-31G* factor of each stick's region: the baseline beside the network, never in its place."""
    scaled = pahdb_scaled(np.array([s["omega_cm"] for s in sticks]), BASELINE_BASIS, TABLE2_REGION_EDGES)
    return [dict(s, omega_cm=round(float(x), 1)) for s, x in zip(sticks, scaled, strict=True)]


def seed_ranges(H_low: np.ndarray, masses: np.ndarray, dH: np.ndarray, dH_seeds: list[np.ndarray]) -> list[list[float]]:
    """Each band's range over the seeds, bands in the mean's order of ascending position: the seeds' modes paired with the mean's by rank
    among all 3N−6 vibrational modes (the family rule's `normal_modes`), not among those above the line of `mode_intensities`, so that a mode
    one seed alone leaves under the line keeps its partner (by shape, a degenerate pair would be split arbitrarily)."""
    zero = np.zeros((3, H_low.shape[0]))
    w_listed = np.sort(mode_intensities(H_low + dH, masses, zero)[0])
    w_mean = np.sort(normal_modes(H_low + dH, masses)[1])
    listed = np.isin(w_mean, w_listed)
    if listed.sum() != len(w_listed):
        raise RuntimeError("the listed modes of the mean are not among its 3N−6 vibrational modes")
    paired = np.round(np.array([np.sort(normal_modes(H_low + x, masses)[1])[listed] for x in dH_seeds]), 1)
    return [[float(lo), float(hi)] for lo, hi in zip(paired.min(0), paired.max(0), strict=True)]


def spectra(d: Path, dH: np.ndarray, dH_seeds: list[np.ndarray]) -> dict:
    """Step 5: the network's spectrum (seed-mean ΔH) with each stick's range over the seeds, and the scaled B3LYP baseline."""
    hessian = d / RI.LOW_HESSIAN
    apt = cheap_apt(d)
    if apt is None:
        raise RuntimeError(f"{d.name}: no passed B3LYP APT, so no heights")
    masses = np.asarray(json.loads((d / "geometry.json").read_text(encoding="utf-8"))["masses_amu"], float)
    with np.load(hessian) as z:
        H_low = z["H_projected"]
    net = series(hessian, masses, apt, H=H_low + dH)
    for stick, span in zip(net["sticks"], seed_ranges(H_low, masses, dH, dH_seeds), strict=True):
        stick["seed_range_cm"] = span
    b3lyp = series(hessian, masses, apt)
    baseline = dict(b3lyp, sticks=scaled_baseline(b3lyp["sticks"]),
                    label=f"baseline only: B3LYP/6-31G* scaled by PAHdb's {BASELINE_BASIS} factors {list(PAHDB_FACTORS[BASELINE_BASIS])} per region "
                          "(Bauschlicher et al. 2018, Table 2; probes/scale_factor_baseline.py)")
    return {"network": net, "baseline": baseline}


def write_json(path: Path, rec: dict) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(rec, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
    os.replace(tmp, path)


Deliver = Callable[[Path, str], None]
ONLY_DELIVERY = "only: harmonic, the anharmonic step is switched off"
FIRST_DELIVERY = "first: harmonic, the anharmonic step is running"
SECOND_DELIVERY = "second: with the anharmonic positions"
FINAL_HARMONIC = "second: harmonic, final — the anharmonic step was not applied"


RESUMED_DELIVERY = "resumed: with the anharmonic positions"
RESUMED_HARMONIC = "resumed: harmonic, final — the anharmonic step was not applied"
SHOWN = {ONLY_DELIVERY: "final: harmonic, the anharmonic step is switched off", SECOND_DELIVERY: "final: with the anharmonic positions",
         FINAL_HARMONIC: "final: harmonic, the anharmonic step was not applied",
         RESUMED_DELIVERY: "final: with the anharmonic positions (the step was taken up again)",
         RESUMED_HARMONIC: "final: harmonic, the anharmonic step was not applied (taken up again)"}


@dataclass(frozen=True)
class Delivering:
    """What a run delivers with: its folder, its start, the certificate's writer (None in a test) and its progress record (None
    for a result folder that has none: a copy, or a result of a pipeline before 0.9)."""
    folder: Path
    t0: float
    deliver: Deliver | None
    progress: Progress | None


def _deliver(rec: dict, what: str, ctx: Delivering) -> None:
    """One delivery: the record with this delivery's number, name and time written to <folder>/pipeline.json, then `deliver`
    (the certificate's writer) on the folder, then the progress record — finished from the first delivery on, so that the live
    show has the result then and reads it again when the delivery's number changes. The first delivery names its deadline."""
    final_by = rec["spectra"]["anharmonic"].get("final_by") if what == FIRST_DELIVERY else None
    number = len(rec["deliveries"]) + 1
    rec["deliveries"].append({"number": number, "delivery": what, "at": time.strftime("%Y-%m-%d %H:%M:%S"),
                              "seconds_since_start": round(time.time() - ctx.t0, 1), "final_by": final_by})
    rec["commit_at_end"] = git_state(str(Path(__file__).parent)).get("commit")
    write_json(ctx.folder / "pipeline.json", rec)
    if ctx.deliver is not None:
        ctx.deliver(ctx.folder, what)
    if ctx.progress is not None:
        shown = SHOWN.get(what, f"harmonic delivered, anharmonic step running, final by {final_by}")
        ctx.progress.delivered(number, shown, final=what != FIRST_DELIVERY)


def _second_delivery(rec: dict, step6, dH: np.ndarray, ctx: Delivering) -> None:
    """Step 6 on a record that has been delivered once, and the second delivery. Nothing that ends the step is swallowed and
    nothing leaves the first delivery standing as 'running': on an error, on Ctrl-C and on SystemExit the record is first
    finalised at its harmonic positions with what happened as the reason, delivered, and then the exception is raised. (A process
    killed from outside cannot do that; the first delivery's own text says what holds after its deadline.)"""
    from . import anharmonic as AN  # that module imports this one
    from . import positions as POS

    t = time.time()
    try:
        out = AN.step(step6, dH, rec["spectra"])
    except BaseException as e:
        # after an interrupt the force field's scope in WSL is not this process's child any more: the reason names it
        how, scope = ("failed", "") if isinstance(e, Exception) else ("was interrupted", AN.scope_note(step6.folder))
        said = f": {e}" if str(e) else ""
        rec["spectra"] = AN.not_applied(rec["spectra"], f"the anharmonic step {how}: {type(e).__name__}{said}{scope}")
        rec["seconds"]["anharmonic"] = round(time.time() - t, 1)
        _deliver(rec, FINAL_HARMONIC, ctx)
        raise
    rec["spectra"] = out
    rec["seconds"]["anharmonic"] = round(time.time() - t, 1)
    applied = out["anharmonic"]["status"] == POS.APPLIED
    _deliver(rec, SECOND_DELIVERY if applied else FINAL_HARMONIC, ctx)


def failure_reason(e: BaseException) -> str:
    """What a progress record says of the exception that stopped a run."""
    if isinstance(e, Refused):
        return "refused: " + "; ".join(e.reasons)
    if isinstance(e, KeyboardInterrupt):
        return "interrupted (Ctrl-C)"
    return f"failed: {type(e).__name__}" + (f": {e}" if str(e) else "")


def record_refusal(cfg: PipelineConfig, refused: Refused) -> None:
    """A refused molecule's progress record, in the folder made for it, so the live show says why instead of showing the run before
    it — never in a folder in use, which is another run's. The machine's own refusals (the anharmonic step's preflight) come later and
    leave no folder."""
    if cfg.folder.exists() and any(cfg.folder.iterdir()) and not Progress.refused_only(cfg.folder):
        return
    given = {"smiles": None, "formula": None, "n_atoms": None, "given": cfg.smiles or str(cfg.xyz)}
    Progress.refused(cfg.folder, cfg.name, PIPELINE_VERSION, given, failure_reason(refused))


def run(cfg: PipelineConfig, deliver: Deliver | None = None) -> dict:
    """The whole pipeline for one molecule; the record is written to <folder>/pipeline.json — after step 5 and again after
    step 6 — and returned. `deliver(folder, what)` is called at each delivery (the command line writes the certificate there).
    A run that stops after its progress record exists marks it failed with the reason (`Progress.fail`), a refused molecule gets one
    (`record_refusal`), and the exception is raised again."""
    started: list[Progress] = []                 # the run's progress record, once `_steps` has made it
    try:
        return _steps(cfg, deliver, started)
    except BaseException as e:
        if started:
            started[0].fail(failure_reason(e))
        raise


def _steps(cfg: PipelineConfig, deliver: Deliver | None, started: list[Progress]) -> dict:
    """`run`'s steps; the progress record is put in `started` as soon as it exists."""
    import torch

    from . import anharmonic as AN  # that module imports this one

    t0 = time.time()
    try:
        adm = admit(cfg)
    except Refused as r:
        record_refusal(cfg, r)
        raise
    if cfg.anharmonic:
        AN.preflight()                # a machine that could not own and stop the force field is refused here, not after an hour
    # the step's artefact is read and checked here — its probe rows predicted — before the first step computes anything
    step6 = AN.Request(cfg.name, cfg.folder, adm.smiles, AN.load_artefact() if cfg.anharmonic else None,
                       AN.FieldSettings.of(cfg.threads, cfg.anharmonic_shards, cfg.anharmonic_cap_mb, cfg.anharmonic_minutes)
                       if cfg.anharmonic else None)
    launched = provenance()          # before the first step: a commit made during the run must not be named as the code that ran
    torch.set_num_threads(cfg.threads)
    d = cfg.folder
    d.mkdir(parents=True, exist_ok=True)
    progress = Progress(d, cfg.name, PIPELINE_VERSION, {"smiles": adm.smiles, "formula": adm.formula, "n_atoms": adm.n_atoms})
    started.append(progress)
    progress.start("molecule")
    progress.done("molecule")                               # admitted before the folder existed
    seconds: dict[str, float] = {}
    psi4, check, reused = low_level_files(cfg, seconds, progress)
    t = time.time()
    progress.start("network")
    symmetry = symmetrized_input(cfg.models, d)
    dH, dH_seeds = correction(cfg.models, d)
    save_correction(d, dH, dH_seeds, cfg.models)
    progress.done("network")
    progress.start("spectrum")
    out = AN.first_delivery(step6, spectra(d, dH, dH_seeds))
    seconds["correction_and_spectra"] = round(time.time() - t, 1)
    seconds["own_spread"] = measure_own_spread(cfg.models, d, adm.smiles)   # before the first delivery: its certificate reads it
    progress.done("spectrum")                                # the six stations are the first delivery's; step 6 has none of its own
    rec = {"pipeline_version": PIPELINE_VERSION, "name": cfg.name,
           "input": {"smiles": cfg.smiles, "xyz": cfg.xyz, "xyz_atom_order": xyz_order(cfg) if cfg.xyz is not None else None},
           "settings": cfg.model_dump(mode="json"), "admission": adm.record(),
           "deck": {"file": str(RC.DECK), "sha16": sha16(RC.DECK)}, "optimisation": {k: psi4.get(k) for k in ("e_opt", "timings_s", "opt_options")},
           "low_level": check, "reuse": reused, "symmetry": symmetry, "seconds": seconds, "spectra": out, "provenance": launched, "deliveries": []}
    ctx = Delivering(d, t0, deliver, progress)
    if not cfg.anharmonic:
        _deliver(rec, ONLY_DELIVERY, ctx)
        return rec
    _deliver(rec, FIRST_DELIVERY, ctx)
    _second_delivery(rec, step6, dH, ctx)
    return rec


def step3_pyscf(cfg: PipelineConfig) -> str | None:
    """The pyscf version step 3 will run: the default interpreter's, or None for one given on the command line (unknown before the run)."""
    return WSL_PYSCF_VERSION if cfg.pyscf_python == WSL_PYSCF else None


def pyscf_as_recorded(cfg: PipelineConfig, rec: dict) -> str | None:
    """A line when step 3, computed by this run, recorded another pyscf than the one the time estimate assumed (`step3_pyscf`); None
    when they agree or when steps 2–3 came from the corpus."""
    if rec["reuse"]["reused"]:
        return None
    recorded = (rec["low_level"]["b3lyp"].get("software") or {}).get("pyscf")
    assumed = step3_pyscf(cfg)
    if recorded == assumed:
        return None
    return f"step 3 recorded pyscf {recorded}; the time estimate assumed {assumed or 'an unknown version'}"


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--name", required=True, help="the result folder's name under --out")
    ap.add_argument("--out", required=True, type=Path)
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--smiles")
    src.add_argument("--xyz", type=Path, help="an xyz file in Å; its geometry is the optimisation's start")
    ap.add_argument("--psi4-python", type=Path, help="the qc env's python (default: CORPUS_QC_PYTHON)")
    ap.add_argument("--pyscf-python",
                    help="the WSL python step 3 runs the label route on; the low-mode repair needs pyscf 2.15.0 or newer")
    ap.add_argument("--threads", type=int, default=6, help="the timed runs' count, so the time estimate holds (default 6)")
    ap.add_argument("--psi4-memory-gb", type=int, default=4)
    ap.add_argument("--wsl-cap-mb", type=int, default=6144)
    ap.add_argument("--no-reuse", action="store_true", help="compute steps 2-3 even where the corpus holds the molecule (TASKS 150)")
    ap.add_argument("--corpus", type=Path, help="the corpus folder to reuse from (default: module 05's)")
    ap.add_argument("--reuse-only", action="store_true", help="refuse, before computing, a molecule the corpus cannot give steps 2-3 for")
    off = ap.add_mutually_exclusive_group()
    off.add_argument("--no-anharmonic", action="store_true",
                     help="skip step 6: every band at its harmonic position, and the record says the step was switched off (TASKS 211)")
    off.add_argument("--anharmonic-minutes", type=float,
                     help="switch step 6 on with this time budget (the default is 0, off, until its first real run has passed its "
                          "checks; 120 is the intended default): the force field is stopped there and the certificate finalised as harmonic")
    ap.add_argument("--anharmonic-shards", type=int, default=2, help="dxtb processes of the GFN2-xTB force field (step 6)")
    ap.add_argument("--anharmonic-cap-mb", type=int, default=1536, help="the WSL memory cap of the GFN2-xTB force field (step 6)")
    ap.add_argument("--check-only", action="store_true", help="the refusal checks alone (a run spec's dry run): nothing is computed or written")
    return ap.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    if paths.snapshot_mode():
        raise SystemExit("the pipeline runs in the plan's repository: a submitted copy holds neither its quantum-chemistry steps nor "
                         "the release networks; the notebook shows a stored run")
    from .live_certificate import certificate, write  # that module imports this one
    from .runtime import announce

    a = parse_args(argv)
    given = {k: v for k, v in dict(smiles=a.smiles, xyz=a.xyz, psi4_python=a.psi4_python, pyscf_python=a.pyscf_python, corpus=a.corpus,
                                   anharmonic_minutes=0 if a.no_anharmonic else a.anharmonic_minutes).items() if v is not None}
    cfg = PipelineConfig(name=a.name, out_root=a.out, threads=a.threads, psi4_memory_gb=a.psi4_memory_gb, wsl_cap_mb=a.wsl_cap_mb,
                         reuse_corpus=not a.no_reuse, reuse_only=a.reuse_only,
                         anharmonic_shards=a.anharmonic_shards, anharmonic_cap_mb=a.anharmonic_cap_mb, **given)
    try:
        if a.check_only:
            adm = admit(cfg)
            print(f"[pipeline] admitted: {cfg.name}, {adm.n_atoms} atoms ({', '.join(adm.elements)}); models "
                  f"{', '.join(Path(m['path']).name for m in adm.models)}; training sizes {adm.training_atoms}", flush=True)
            for caveat in adm.outside_training_chemistry:          # aromir's cli sentence
                print(f"[pipeline] outside the training chemistry, so no band of it will be licensed: {caveat}", flush=True)
            print(f"[pipeline] {announce(adm.smiles, cfg.threads, step3_pyscf(cfg))}", flush=True)
            return 0
        catalog = Catalog()             # the certificate's catalogue and tolerances: read before any computation
        print(f"[pipeline] {announce(cfg.smiles, cfg.threads, step3_pyscf(cfg))}", flush=True)

        def deliver(folder: Path, what: str) -> None:
            """The certificate of the record as it stands at this delivery, written over the earlier delivery's."""
            _, md = write(certificate(folder, catalog), folder)
            print(f"[pipeline] delivery ({what}): {md}", flush=True)

        rec = run(cfg, deliver)
    except Refused as r:
        print("REFUSED: " + "\n  ".join(["", *r.reasons]), flush=True)
        return 2
    if differs := pyscf_as_recorded(cfg, rec):
        print(f"[pipeline] {differs}", flush=True)
    n = len(rec["spectra"]["network"]["sticks"])
    print(f"[pipeline] done: {n} bands, {cfg.folder / 'pipeline.json'} ({sum(rec['seconds'].values()):.0f} s)", flush=True)
    print(f"[pipeline] certificate: {cfg.folder / 'certificate.md'}", flush=True)      # the last line: a run spec's end marker
    return 0


if __name__ == "__main__":
    sys.exit(main())
