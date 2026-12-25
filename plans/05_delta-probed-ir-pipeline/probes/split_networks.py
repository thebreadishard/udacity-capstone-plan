"""The networks of a frozen split as a folder aromir loads before their error is measured (TASKS 455).

    python split_networks.py <aromir src> <split folder> <corpus molecules> <out folder> <network version>
                             <checkpoint> <training record> [<checkpoint> <training record> ...]

One checkpoint and its training record per seed, as `probes/split_read.py` wants them: a record that names one seed, made on
this split folder as it is today (by its checksums). `<out folder>` gets every seed's weights and recipe in aromir's own
format (`seed-<n>.safetensors`, `seed-<n>.json`, written by aromir's converter), `provenance.json` (per network file the
checkpoint and the training record it came from, each with its sha256, which the read checks) and `training.json`: the molecules a seed
fitted or stopped on and the test sets it never saw, each as the SMILES aromir's admission gives it. `aromir.release.
load_unmeasured` reads such a folder; it holds no `evaluation.json`, which exists only after the one read of the test sets.

Refused before anything is written: a checkpoint that was not trained under a frozen split, a record of another split or of
other seeds than its checkpoint's, a seed twice, fitted molecules that are not the first of the record's pool (the trainer
fits `pool[:n]`) or not of the training file, a stopped-on molecule that is not one of the validation file, seeds that
fitted or stopped on different molecules, a trained molecule the corpus has no geometry for, and a test molecule whose
SMILES is that of a trained one or of a molecule of another test set: the id files keep ids apart, and two ids can be one
molecule. Two ids of one set that are one molecule are named in the output and counted once in training.json.

Read-only on the corpus, the split folder and the checkpoints; no network is run. The out folder must not exist and appears
whole or not at all.
"""

from __future__ import annotations

import csv
import json
import os
import shutil
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import split_read as sr
from aromir_common import aromir_symbol

FS = sr.FS
TRAINING_FILE = "training.json"
SOFT_MODE_REPAIR = False       # the trainer reads the corpus Hessians as computed (and averaged), so aromir prepares none


@dataclass(frozen=True)
class Request:
    """One call: the split, the corpus, where the folder goes, and a checkpoint with its record per seed. Refused as it is
    made: a missing folder or file, an out folder that exists, no pair, a file named twice."""

    aromir_src: Path
    split_dir: Path
    corpus: Path
    out: Path
    network_version: str
    pairs: tuple[tuple[Path, Path], ...]

    def __post_init__(self) -> None:
        for path in (self.aromir_src, self.split_dir, self.corpus):
            if not path.is_dir():
                raise SystemExit(f"{path}: no such folder")
        if self.out.exists():
            raise SystemExit(f"{self.out} exists: a folder of networks is written once")
        if not self.out.parent.is_dir():
            raise SystemExit(f"{self.out.parent}: no such folder to write {self.out.name} in")
        if not self.pairs:
            raise SystemExit("no checkpoint: one checkpoint and its training record per seed")
        files = [path for pair in self.pairs for path in pair]
        missing = [str(path) for path in files if not path.is_file()]
        if missing:
            raise SystemExit(f"no such file: {missing}")
        if len({path.resolve() for path in files}) != len(files):
            raise SystemExit("a checkpoint or a training record is named twice; one of each per seed")


@dataclass(frozen=True)
class Seed:
    """One trained seed: its checkpoint, its number and the molecules it fitted and stopped on."""

    checkpoint: Path
    record: Path
    seed: int
    fitted: tuple[str, ...]
    stopped_on: tuple[str, ...]


def read_checkpoint(path: Path) -> dict[str, Any]:
    """A trainer's checkpoint: a pickle of tensors, settings and provenance, this repository's own file."""
    import torch

    return torch.load(path, map_location="cpu", weights_only=False)


def trained_seed(checkpoint: Path, record_path: Path, split: FS.FrozenSplit) -> Seed:
    """One checkpoint against its record and the split. Refused: see the module's first lines."""
    stored = read_checkpoint(checkpoint)
    if stored["args"].get("split") != "frozen":
        raise SystemExit(f"{checkpoint.name}: not trained under a frozen split (--split {stored['args'].get('split')!r})")
    record = json.loads(record_path.read_text(encoding="utf-8"))
    frozen = record.get("frozen_split")
    if not isinstance(frozen, dict):
        raise SystemExit(f"{record_path.name}: not the record of a training under a frozen split")
    if frozen.get("sha256") != split.sha256:
        raise SystemExit(f"{record_path.name}: its split has other checksums than {split.folder} has today")
    seed = int(stored["seed"])
    if record.get("seeds") != [seed]:
        raise SystemExit(f"{record_path.name}: the record of seeds {record.get('seeds')}, {checkpoint.name} holds seed {seed}; one "
                         "record per seed")
    fitted, stopped_on = tuple(stored.get("train_ids") or ()), tuple(frozen.get("validation_ids") or ())
    pool = tuple(record.get("pool_ids") or ())[:int(stored["n"])]
    for fault, wrong in (("fitted no molecule, by its own list", not fitted),
                         ("fitted molecules that are not in the training file", sorted(set(fitted) - set(split.training))),
                         (f"fitted other molecules than the first {stored['n']} of its record's pool", fitted != pool),
                         ("stopped on no molecule, by its record", not stopped_on),
                         ("stopped on molecules that are not in the validation file", sorted(set(stopped_on) - set(split.validation)))):
        if wrong:
            raise SystemExit(f"{checkpoint.name}: {fault}" + (f" ({len(wrong)}): {wrong[:5]}" if isinstance(wrong, list) else ""))
    return Seed(checkpoint, record_path, seed, fitted, stopped_on)


def trained_seeds(pairs: tuple[tuple[Path, Path], ...], split: FS.FrozenSplit) -> list[Seed]:
    """Every pair read, in the seeds' order. Refused: a seed twice, and seeds that fitted or stopped on different molecules (the
    corpus changed between their trainings)."""
    seeds = sorted((trained_seed(checkpoint, record, split) for checkpoint, record in pairs), key=lambda one: one.seed)
    numbers = [one.seed for one in seeds]
    if len(set(numbers)) != len(numbers):
        raise SystemExit(f"seeds {numbers}: a seed twice")
    if len({(frozenset(one.fitted), frozenset(one.stopped_on)) for one in seeds}) != 1:
        raise SystemExit(f"seeds {numbers}: they did not fit and stop on the same molecules: "
                         + "; ".join(f"seed {one.seed} fitted {len(one.fitted)}, stopped on {len(one.stopped_on)}" for one in seeds))
    return seeds


def table_smiles(split_dir: Path) -> dict[str, str]:
    """Every molecule's SMILES, from the split folder's one table."""
    tables = sorted(split_dir.glob("*.tsv"))
    if len(tables) != 1:
        raise SystemExit(f"{split_dir}: {len(tables)} tables (*.tsv), expected one")
    with tables[0].open(encoding="utf-8-sig", newline="") as handle:
        return {row["id"]: row["smiles"] for row in csv.DictReader(handle, delimiter="\t")}


def standard_smiles(aromir: SimpleNamespace, ids: set[str], smiles: dict[str, str]) -> dict[str, str]:
    """The SMILES aromir's admission gives each molecule, by id. Refused: a molecule the table lacks or gives no SMILES."""
    missing = sorted(i for i in ids if not smiles.get(i))
    if missing:
        raise SystemExit(f"{len(missing)} molecules without a SMILES in the split's table: {missing[:5]}")
    return {i: aromir.admission.standard_smiles(smiles[i]) for i in sorted(ids)}


def same_molecule(standard: dict[str, str]) -> dict[str, list[str]]:
    """The ids of every SMILES."""
    by_smiles: dict[str, list[str]] = {}
    for mol_id, one in standard.items():
        by_smiles.setdefault(one, []).append(mol_id)
    return by_smiles


def say_doubles(name: str, by_smiles: dict[str, list[str]]) -> None:
    """Name the molecules a set holds under more than one id; training.json counts each once."""
    doubles = [f"{' = '.join(ids)} ({one})" for one, ids in by_smiles.items() if len(ids) > 1]
    if doubles:
        print(f"{name}: {len(doubles)} molecules under more than one id, each counted once in {TRAINING_FILE}: " + "; ".join(doubles),
              flush=True)


def held_out_smiles(aromir: SimpleNamespace, split: FS.FrozenSplit, smiles: dict[str, str], trained: dict[str, str]) -> dict[str, list[str]]:
    """Per test set its molecules' SMILES. Refused, all of them named: a test molecule whose SMILES a trained one has, or a
    molecule of another test set."""
    seen = {one: f"trained {ids}" for one, ids in same_molecule(trained).items()}
    held_out, twins = {}, []
    for name, ids in sorted(split.tests.items()):
        by_smiles = same_molecule(standard_smiles(aromir, set(ids), smiles))
        say_doubles(name, by_smiles)
        twins += [f"{name} {mine} = {seen[one]} ({one})" for one, mine in by_smiles.items() if one in seen]
        seen |= {one: f"{name} {mine}" for one, mine in by_smiles.items() if one not in seen}
        held_out[name] = sorted(by_smiles)
    if twins:
        raise SystemExit(f"{len(twins)} test molecules are a trained molecule or a molecule of another test set under another id; "
                         "an error on them is no measurement of its own: " + "; ".join(twins))
    return held_out


def sizes_and_elements(corpus: Path, ids: set[str]) -> tuple[list[str], int, int]:
    """The elements of the trained molecules and the smallest and largest atom count. Refused: one without a geometry."""
    missing = sorted(i for i in ids if not (corpus / i / "geometry.json").is_file())
    if missing:
        raise SystemExit(f"{corpus}: no geometry.json for {len(missing)} trained molecules: {missing[:5]}")
    elements: set[str] = set()
    counts = []
    for mol_id in ids:
        symbols = json.loads((corpus / mol_id / "geometry.json").read_text(encoding="utf-8"))["symbols"]
        elements |= {aromir_symbol(symbol) for symbol in symbols}
        counts.append(len(symbols))
    return sorted(elements), min(counts), max(counts)


def training_record(request: Request, aromir: SimpleNamespace, split: FS.FrozenSplit, seeds: list[Seed]) -> dict[str, Any]:
    """aromir's training.json for these seeds: what they fitted or stopped on, and the test sets none of them saw."""
    trained_ids = {i for one in seeds for i in (*one.fitted, *one.stopped_on)}
    smiles = table_smiles(request.split_dir)
    trained = standard_smiles(aromir, trained_ids, smiles)
    say_doubles("trained", same_molecule(trained))
    held_out = held_out_smiles(aromir, split, smiles, trained)
    elements, smallest, largest = sizes_and_elements(request.corpus, trained_ids)
    return {"network_version": request.network_version, "elements": elements, "min_atoms": smallest, "max_atoms": largest,
            "trained_smiles": sorted(set(trained.values())), "held_out_smiles": held_out, "soft_mode_repair": SOFT_MODE_REPAIR}


def write_folder(request: Request, aromir: SimpleNamespace, seeds: list[Seed], training: dict[str, Any]) -> Any:
    """The seeds converted and the training record, in a folder beside the target that is moved into place once aromir has
    loaded it as unmeasured networks; what aromir loaded."""
    scratch = Path(tempfile.mkdtemp(prefix=f".{request.out.name}.", dir=request.out.parent))
    try:
        for one in seeds:
            recipe = aromir.network_convert.convert(one.checkpoint, scratch, f"seed-{one.seed}", request.network_version)
            if recipe.seed != one.seed:
                raise SystemExit(f"{one.checkpoint.name}: aromir's conversion gives seed {recipe.seed}, the checkpoint holds {one.seed}")
        (scratch / TRAINING_FILE).write_text(json.dumps(training, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        provenance = {f"seed-{one.seed}.safetensors": {
            "seed": one.seed, "checkpoint": one.checkpoint.name, "checkpoint_sha256": sr.sha256_of(one.checkpoint),
            "training_record": one.record.name, "training_record_sha256": sr.sha256_of(one.record),
            "network_sha256": sr.sha256_of(scratch / f"seed-{one.seed}.safetensors")} for one in seeds}
        (scratch / sr.PROVENANCE).write_text(json.dumps(provenance, indent=1) + "\n", encoding="utf-8")
        loaded = aromir.release.load_unmeasured(scratch)
        os.replace(scratch, request.out)
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    return loaded


def run(request: Request) -> dict[str, Any]:
    """Build the folder of one request and return its training record."""
    split = FS.load(request.split_dir)
    seeds = trained_seeds(request.pairs, split)
    aromir = sr.load_aromir(request.aromir_src)
    training = training_record(request, aromir, split, seeds)
    loaded = write_folder(request, aromir, seeds, training)
    print(f"{request.out}: {len(loaded.networks)} seeds {[one.seed for one in seeds]} of network {loaded.network_version}; "
          f"{len(training['trained_smiles'])} trained molecules, {training['min_atoms']}-{training['max_atoms']} atoms, "
          f"{training['elements']}; held out " + ", ".join(f"{name} {len(v)}" for name, v in training["held_out_smiles"].items()),
          flush=True)
    return training


def main(argv: list[str] | None = None) -> int:
    """Read the command line (see the module's first lines) and build the folder."""
    args = sys.argv[1:] if argv is None else argv
    if len(args) < 7 or len(args) % 2 == 0:
        raise SystemExit(__doc__)
    paths = [Path(a) for a in args[5:]]
    run(Request(*(Path(a) for a in args[:4]), args[4], tuple(zip(paths[0::2], paths[1::2], strict=True))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
