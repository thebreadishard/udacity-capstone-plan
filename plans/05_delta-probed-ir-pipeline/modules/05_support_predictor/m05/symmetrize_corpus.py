"""Write the symmetrized corpus a `--symmetrize` recipe trains on (TASKS 388): every molecule folder averaged over its symmetries
(`molecular_symmetry.symmetrized_folder`) into a sibling folder, with a record of what each folder became.

    python m05/symmetrize_corpus.py corpus/molecules corpus/molecules_symmetrized

The output sits beside the input so that the trainer finds the same manifest.csv one level up. A folder already written is kept, so an
interrupted run resumes. A folder that cannot be symmetrized (no geometry, a linear molecule) is named in the record with its reason and
not written: the trainer then cannot read it, as it cannot read such a folder in the stored corpus.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import molecular_symmetry as MS

PROGRESS_EVERY = 100


def record_path(dst: Path) -> Path:
    return dst.parent / f"{dst.name}_record.json"


def symmetrize_all(src: Path, dst: Path) -> dict:
    """Symmetrize every folder of `src` into `dst`; returns the run's record."""
    dst.mkdir(exist_ok=True)
    folders = sorted(p for p in src.iterdir() if p.is_dir())
    written, kept, refused, maps, moved = 0, 0, {}, Counter(), 0.0
    t0 = time.time()
    for k, d in enumerate(folders, 1):
        if (dst / d.name).exists():
            kept += 1
        else:
            try:
                rec = MS.symmetrized_folder(d, dst / d.name)
            except (OSError, ValueError, KeyError) as e:
                refused[d.name] = f"{type(e).__name__}: {e}"
            else:
                written += 1
                maps[rec["maps"]] += 1
                moved = max(moved, rec["moved_bohr"])
        if k % PROGRESS_EVERY == 0 or k == len(folders):
            print(f"=== (SYM) progress {k}/{len(folders)}: written {written}, kept {kept}, refused {len(refused)}, "
                  f"{time.time() - t0:.0f} s", flush=True)
    return {"source": str(src), "output": str(dst), "folders": len(folders), "written": written, "kept_from_before": kept,
            "refused": refused, "maps_written": dict(sorted(maps.items())), "largest_move_bohr_written": moved,
            "tol_bohr": MS.IMAGE_TOL_BOHR}


def write_record(path: Path, record: dict) -> None:
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(record, indent=1), encoding="utf-8")
    os.replace(tmp, path)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("source", type=Path, help="a corpus folder of molecule folders (corpus/molecules)")
    ap.add_argument("output", type=Path, help="the symmetrized corpus, beside the source (corpus/molecules_symmetrized)")
    a = ap.parse_args(argv)
    if a.source.resolve().parent != a.output.resolve().parent:
        ap.error("the output must sit beside the source, where the trainer finds the manifest")
    if not a.source.is_dir():
        ap.error(f"{a.source} is not a folder")
    print(f"=== (SYM) starting: {a.source} -> {a.output}", flush=True)
    record = symmetrize_all(a.source, a.output)
    write_record(record_path(a.output), record)
    print(f"=== (SYM) run done: written {record['written']}, kept {record['kept_from_before']}, refused {len(record['refused'])}; "
          f"record {record_path(a.output).name}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
