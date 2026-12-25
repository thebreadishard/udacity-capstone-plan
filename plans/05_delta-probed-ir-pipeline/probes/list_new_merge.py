"""The anchor list's molecules without a manifest row into the corpus, each with its row (TASKS 342): the step that
`probes/list_new_molecules_jobs.py` left open. Its batches were filled by `probes/labels_batch_ccx53.sh` (psi4 optimisation at the
corpus deck, then analytic B3LYP and ωB97X labels); a molecule that ended on a B3LYP saddle point was run again from a geometry off
the saddle (`probes/saddle_restart_jobs.py`), on one side or on both. So a molecule can have several folders.

Each source is `<machine>=<batch folder>` with the batch's `ids.txt` and `molecules/<id>/`; a machine may be named more than once.
The rows are the ones the jobs were written from (`list_new_molecules_jobs.molecule_rows`: the id is the hash of the canonical
SMILES, and a molecule that another layer's row already holds is refused). Checked before anything is written, with the checks of
`probes/opt_batch_merge.py`:
- every id of a source is a molecule of the list, and every folder's job is that molecule at the corpus deck with an optimised
  geometry that is the SMILES's molecule — one folder that is not refuses the whole merge, also when the molecule has another;
- a folder counts when it is ready by the trainer's own test (`large_pah_ready.state`: no imaginary mode at either functional
  among the rest). Of several ready folders of one molecule the one with the lowest optimised energy is merged; a molecule without
  a ready folder is named with every folder's state and left out, row and all; a molecule of the list in no source is counted;
- a row the manifest already holds under the id must be the row this merge writes, and a folder the corpus already holds must be
  ready and have the chosen geometry: a second run writes nothing twice.
`--write` copies each folder beside corpus/molecules and moves it in whole, then appends the rows (status done; a dated copy of the
manifest is kept beside it, never written over), under the corpus lock and `opt_batch_merge`'s guards against another writer of
the manifest and against a reader of the corpus. Folders first, because a done row without its folder would be wrong; until the
rows are there a trainer that starts stops on a folder without a row (`m05/holdout_twins.py`). A second run finishes a merge
that stopped between the two; one that stopped while copying leaves the staging folder, which is looked at and removed by hand
first. The symmetrised copy of the corpus (`m05/symmetrize_corpus.py`) is not written here.

`--supplement <list>` (repeatable) names a list of the definitive split's supplementary test molecules (TASKS 475), built into
jobs by the same tool and so in the same layer; its molecules are merged by the same checks and their note says what they are.
The anchor list is named all the same: the layer's rows must all be molecules of the lists given.

    python probes/list_new_merge.py --list probes/results_m1/anchor_ideal_2026-11-29/dft_owed/dft_owed_new.tsv \
        --source Asus18=probes/results_m1/list_new_dft_2026-12-19/laptop \
        --source Asus18=probes/results_m1/list_new_dft_restart_2026-12-23/plus [--source …] [--write]
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from dataclasses import dataclass
from pathlib import Path

PLAN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLAN / "probes"))
import cation_fill_manifest as CF  # noqa: E402
import list_new_molecules_jobs as LN  # noqa: E402
import opt_batch_merge as OM  # noqa: E402
from pool3_candidates import manifest_rows, sha  # noqa: E402

NOTE = "anchor list molecule without a row (TASKS 342): psi4 optimisation, analytic labels only; merged from {batch}"
SUPPLEMENT_NOTE = ("supplementary test molecule of the definitive split (TASKS 475; the registration's amendments 3 to 5): psi4 "
                   "optimisation, analytic labels only; merged from {batch}")
RESTART_NOTE = "; run again off a B3LYP saddle point ({imaginary_cm:.1f} cm-1)"
BACKUP_LABEL = "list_new_merge"


@dataclass(frozen=True)
class Source:
    """One batch folder and the machine that filled it."""

    machine: str
    folder: Path


@dataclass(frozen=True)
class Plan:
    """What a merge will do: the folders to copy, the manifest rows to append, and the molecules left out with their reason."""

    copy: tuple[OM.Item, ...]
    rows: tuple[dict, ...]
    not_ready: dict[str, str]
    absent: tuple[str, ...]            # molecules of the list that no source lists


def parse_sources(pairs: list[str]) -> list[Source]:
    """The sources with their folders resolved, so that a row's note does not depend on how a path was typed; a pair without
    both parts, a folder that is not a batch or has no folder above it to name it by, or one folder twice is refused."""
    sources = []
    for pair in pairs:
        machine, _, folder = pair.partition("=")
        if not machine or not folder:
            raise SystemExit(f"--source {pair!r}: give <machine>=<batch folder>")
        path = Path(folder).resolve()
        if not (path / "ids.txt").is_file() or not (path / "molecules").is_dir():
            raise SystemExit(f"--source {pair!r}: no ids.txt and molecules/ under {folder}")
        if not path.name or not path.parent.name:
            raise SystemExit(f"--source {pair!r}: {path} has no folder above it to name the batch by")
        if path in {s.folder for s in sources}:
            raise SystemExit(f"--source {pair!r}: {folder} is given twice")
        sources.append(Source(machine, path))
    return sources


def candidates(sources: list[Source], listed: set[str]) -> dict[str, list[Source]]:
    """Per molecule id the sources that list it; an id that is not a molecule of the list, or twice in one batch, is refused."""
    found: dict[str, list[Source]] = {}
    for source in sources:
        ids = OM.batch_ids(source.folder)
        if len(set(ids)) != len(ids):
            raise ValueError(f"{source.folder}: an id is listed twice in ids.txt")
        unknown = sorted(set(ids) - listed)
        if unknown:
            raise ValueError(f"{source.folder}: not molecules of the list: {unknown}")
        for mol_id in ids:
            found.setdefault(mol_id, []).append(source)
    return found


def optimised_energy(folder: Path) -> float:
    """The optimised energy of a ready folder, from its result.json; a missing or non-finite one is refused."""
    try:
        energy = float(json.loads((folder / "result.json").read_text(encoding="utf-8"))["e_opt"])
    except (OSError, KeyError, TypeError, ValueError) as e:
        raise ValueError(f"{folder}: no optimised energy in result.json ({type(e).__name__}: {e})") from e
    if not math.isfinite(energy):
        raise ValueError(f"{folder}: no optimised energy in result.json (it holds {energy})")
    return energy


def chosen(mol_id: str, row: dict, sources: list[Source], deck_file: Path) -> tuple[OM.Item | None, str]:
    """The ready folder of lowest optimised energy as an item, or None with every folder's state."""
    ready, states = [], []
    for source in sources:
        folder = source.folder / "molecules" / mol_id
        deck = OM.check_molecule(mol_id, folder, row, deck_file)
        state = OM.state_of(folder)
        states.append(f"{source.folder.name}: {state}")
        if state == "ready":
            ready.append((optimised_energy(folder), OM.Item(mol_id, source.machine, folder, deck)))
    if not ready:
        return None, "; ".join(states)
    return min(ready, key=lambda pair: pair[0])[1], ""


def note_of(folder: Path, origin: str = NOTE) -> str:
    """The row's note: what the molecule is (`origin`, NOTE or SUPPLEMENT_NOTE), the batch the folder came from, and the
    saddle point a restarted job left."""
    note = origin.format(batch=f"{folder.parents[2].name}/{folder.parents[1].name}")
    restart = json.loads((folder / "job.json").read_text(encoding="utf-8"))["source"].get("restart_from")
    if restart is None:
        return note
    try:
        return note + RESTART_NOTE.format(imaginary_cm=float(restart["imaginary_cm"]))
    except (KeyError, TypeError, ValueError) as e:
        raise ValueError(f"{folder}: its job's restart_from cannot be read ({type(e).__name__}: {e})") from e


def manifest_row(row: dict, item: OM.Item, origin: str = NOTE) -> dict:
    """The manifest row of a merged molecule, in the manifest's own columns."""
    return dict(id=row["id"], layer=row["layer"], priority=sha(row["smiles"]), name=row["name"], smiles=row["smiles"], qm9_label="",
                n_heavy=str(row["n_heavy"]), n_atoms=str(row["n_atoms"]), status="done", machine=item.host, deck=item.deck,
                note=note_of(item.folder, origin))


def settle(item: OM.Item, new_row: dict, held: dict | None, corpus: Path) -> tuple[bool, bool]:
    """Whether the folder is still to copy and the row still to append; a folder or row already there that is another is refused."""
    dst = corpus / "molecules" / item.mol_id
    if dst.exists() and (OM.state_of(dst) != "ready"
                         or (dst / "geometry.json").read_bytes() != (item.folder / "geometry.json").read_bytes()):
        raise ValueError(f"{item.mol_id}: {dst} exists and is not the chosen ready folder {item.folder}")
    if held is not None and held != new_row:
        different = sorted(k for k in new_row if held.get(k) != new_row[k])
        raise ValueError(f"{item.mol_id}: the manifest holds another row under this id (differs in {different})")
    return not dst.exists(), held is None


def plan(records: list[dict], sources: list[Source], corpus: Path, supplement: frozenset[str] = frozenset()) -> Plan:
    """Every molecule of the sources checked; refusals raise ValueError, molecules without a ready folder are named.
    `supplement` holds the names of the records that came from a supplement list."""
    manifest = manifest_rows(corpus / "manifest.csv")
    own = {r["id"]: r for r in manifest if r["layer"] == LN.LAYER}
    rows = {r["id"]: r for r in LN.molecule_rows(records, [r for r in manifest if r["layer"] != LN.LAYER])}
    stray = sorted(set(own) - set(rows))
    if stray:
        raise ValueError(f"the manifest holds layer {LN.LAYER} rows that are not molecules of the lists given (a supplement "
                         f"list is named with --supplement): {stray}")
    copy, append, not_ready = [], [], {}
    found = candidates(sources, set(rows))
    for mol_id, among in sorted(found.items()):
        item, states = chosen(mol_id, rows[mol_id], among, corpus / "decks" / "deck_v1.json")
        if item is None:
            if mol_id in own:
                raise ValueError(f"{mol_id}: it has a manifest row and no ready folder in the sources ({states})")
            not_ready[mol_id] = states
            continue
        new_row = manifest_row(rows[mol_id], item, SUPPLEMENT_NOTE if rows[mol_id]["name"] in supplement else NOTE)
        to_copy, to_append = settle(item, new_row, own.get(mol_id), corpus)
        if to_copy:
            copy.append(item)
        if to_append:
            append.append(new_row)
    return Plan(tuple(copy), tuple(append), not_ready, tuple(sorted(set(rows) - set(found))))


def main(argv: list[str] | None = None) -> int:
    """Check the arguments, print the plan and, with --write, carry it out under the corpus lock."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--list", required=True, type=Path, help="tab-separated: name, smiles, class, atoms")
    ap.add_argument("--supplement", action="append", default=[], type=Path,
                    help="a list of the definitive split's supplementary test molecules, same columns; repeat per list")
    ap.add_argument("--source", action="append", required=True, help="<machine>=<batch folder>; repeat per batch")
    ap.add_argument("--corpus", type=Path, default=OM.CORPUS)
    ap.add_argument("--write", action="store_true", help="copy the folders and append the rows")
    ap.add_argument("--beside-training", default="", help="with --write: why merging while a chain or training runs here is right")
    a = ap.parse_args(argv)
    if a.beside_training and not a.write:
        raise SystemExit("--beside-training belongs to --write")
    for path in (a.list, *a.supplement):
        if not path.is_file():
            raise SystemExit(f"no list file {path}")
    extra = [record for path in a.supplement for record in LN.listed(path)]
    try:
        p = plan(LN.listed(a.list) + extra, parse_sources(a.source), a.corpus, frozenset(r["name"] for r in extra))
    except ValueError as e:
        raise SystemExit(f"refused, nothing written: {e}") from e
    for mol_id, why in sorted(p.not_ready.items()):
        print(f"left out  {mol_id}: {why}")
    for item in p.copy:
        print(f"merge     {item.mol_id} from {item.folder.parents[1]}")
    print(f"{len(p.copy)} folders to copy, {len(p.rows)} rows to append, {len(p.not_ready)} molecules left out, "
          f"{len(p.absent)} of the list in no source")
    if not a.write:
        return 0
    with OM.corpus_lock(a.corpus):
        readers = OM.refuse_unsafe_write(a.beside_training)
        try:
            OM.copy_folders(p.copy, a.corpus)
        except FileExistsError as e:
            raise SystemExit(f"refused, nothing written: {e}") from e
        print(f"copied {len(p.copy)} folders into {a.corpus / 'molecules'}")
        if p.rows:
            backup = CF.write(list(p.rows), a.corpus / "manifest.csv", BACKUP_LABEL)
            print(f"{len(p.rows)} manifest rows appended; the previous manifest kept as {backup.name}"
                  + (f"; merged beside a running reader of the corpus: {a.beside_training}" if readers else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
