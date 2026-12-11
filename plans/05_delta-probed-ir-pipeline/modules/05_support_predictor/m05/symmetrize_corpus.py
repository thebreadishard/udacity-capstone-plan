"""Write the symmetrized corpus a `--symmetrize` recipe trains on (TASKS 388): every molecule folder averaged over its symmetries
(`molecular_symmetry.symmetrized_folder`) into a sibling folder, with a record of the run (each folder's own record is in its
geometry.json).

    python m05/symmetrize_corpus.py corpus/molecules corpus/molecules_symmetrized

The output sits beside the input so that the trainer finds the same manifest.csv one level up. A folder already written is kept, so an
interrupted run resumes — but only a copy made at today's tolerance that holds every file its source has now; any other is named and the
run stops. Nothing else is compared: after a source file was changed in place or removed, remove that folder's copy (or the whole
output) first. A folder without geometry.json is skipped, as the
trainer's loader skips it. A molecule that cannot be symmetrized (a linear one, symmetric atoms of different mass) is named in the
record and the run exits 1: the trainer would otherwise lose it without a word. Any other error ends the run where it happens.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import molecular_symmetry as MS

PROGRESS_EVERY = 100


def record_path(dst: Path) -> Path:
    return dst.parent / f"{dst.name}_record.json"


def stale_reason(src: Path, copy: Path) -> str | None:
    """Why an existing copy is refused: no record, another tolerance, or a file its source has gained; None otherwise. The files'
    contents are not compared."""
    mark = json.loads((copy / "geometry.json").read_text(encoding="utf-8")).get(MS.MARK)
    if mark is None:
        return "its geometry.json carries no symmetry record"
    if mark["tol_bohr"] != MS.SYMMETRIZE_TOL_BOHR:
        return f"made at {mark['tol_bohr']} bohr, today's tolerance is {MS.SYMMETRIZE_TOL_BOHR}"
    missing = [f for f in MS.carried_files(src) if not (copy / f).is_file()]
    return f"its source has gained {missing}" if missing else None


def remove_leftovers(dst: Path, names: set[str]) -> int:
    """Remove the staging folders a killed run left in the output: `symmetrized_folder` names them .<folder>.<random>, so only a
    dot-folder named after one of the source's folders `names`, and not itself one of them, goes."""
    left = [p for p in dst.iterdir() if p.is_dir() and p.name.startswith(".") and p.name not in names
            and p.name[1:].rpartition(".")[0] in names]
    for p in left:
        shutil.rmtree(p)
    return len(left)


def symmetrize_all(src: Path, dst: Path) -> dict:
    """Symmetrize every folder of `src` into `dst`; returns the run's record. A stale copy raises ValueError."""
    dst.mkdir(exist_ok=True)
    folders = sorted(p for p in src.iterdir() if p.is_dir())
    leftovers = remove_leftovers(dst, {p.name for p in folders})
    written, kept, skipped, refused, maps, moved = 0, 0, [], {}, Counter(), 0.0
    t0 = time.time()
    for k, d in enumerate(folders, 1):
        copy = dst / d.name
        if not (d / "geometry.json").is_file():
            skipped.append(d.name)
        elif copy.exists():
            if reason := stale_reason(d, copy):
                raise ValueError(f"{copy}: {reason}; remove the folder (or the whole output) and run again")
            kept += 1
        else:
            try:
                rec = MS.symmetrized_folder(d, copy)
            except ValueError as e:              # this folder cannot be symmetrized (linear, unequal masses, unreadable): named, exit 1
                refused[d.name] = str(e)
            else:
                written += 1
                maps[rec["maps"]] += 1
                moved = max(moved, rec["moved_bohr"])
        if k % PROGRESS_EVERY == 0 or k == len(folders):
            print(f"=== (SYM) progress {k}/{len(folders)}: written {written}, kept {kept}, skipped {len(skipped)}, "
                  f"refused {len(refused)}, {time.time() - t0:.0f} s", flush=True)
    return {"source": str(src), "output": str(dst), "folders": len(folders), "written": written, "kept_from_before": kept,
            "skipped_no_geometry": skipped, "refused": refused, "staging_folders_removed": leftovers,
            "maps_written": dict(sorted(maps.items())), "largest_move_bohr_written": moved, "tol_bohr": MS.SYMMETRIZE_TOL_BOHR}


def write_record(path: Path, record: dict) -> None:
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(record, indent=1), encoding="utf-8")
    os.replace(tmp, path)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("source", type=Path, help="a corpus folder of molecule folders (corpus/molecules)")
    ap.add_argument("output", type=Path, help="the symmetrized corpus, beside the source (corpus/molecules_symmetrized)")
    a = ap.parse_args(argv)
    if a.source.resolve() == a.output.resolve():
        ap.error("the output is the source")
    if a.source.resolve().parent != a.output.resolve().parent:
        ap.error("the output must sit beside the source, where the trainer finds the manifest")
    if not a.source.is_dir():
        ap.error(f"{a.source} is not a folder")
    print(f"=== (SYM) starting: {a.source} -> {a.output}", flush=True)
    record = symmetrize_all(a.source, a.output)
    write_record(record_path(a.output), record)
    summary = (f"written {record['written']}, kept {record['kept_from_before']}, skipped {len(record['skipped_no_geometry'])} without a "
               f"geometry, refused {len(record['refused'])}; record {record_path(a.output).name}")
    if record["refused"]:
        print(f"=== (SYM) RUN FAILED: {summary}; first refused {next(iter(record['refused'].items()))}", flush=True)
        return 1
    print(f"=== (SYM) run done: {summary}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
