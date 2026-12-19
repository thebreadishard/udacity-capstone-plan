"""Build the symmetrized copy of the rung-C pin's frozen corpus (TASKS 438): the corpus a `--symmetrize` recipe trains on.

v1.8's release networks train on `corpus/molecules_symmetrized`, the output of `m05/symmetrize_corpus.py` (TASKS 388). The pin's
release case reads the same kind of corpus: this runs that script on `rungC_pin_corpus/molecules` into
`rungC_pin_corpus/molecules_symmetrized` (beside it, so the trainer finds the same manifest.csv) and records a sha256 per written file
in `pin_corpus_symmetrized.json`, with the sha256 of the frozen corpus's own record it was made from. The copy is then frozen bytes like
the corpus itself: a change of the symmetrization does not move the pin until the copy is built again and the pin re-written.

    python tests/data/make_rungC_pin_symmetrized.py      # refuses an existing copy: remove the folder and pin_corpus_symmetrized.json

The symmetrizer's own run record (`molecules_symmetrized_record.json`, with this machine's paths) is read into the pin's record —
its tolerance, how many molecules had how many maps, the largest move — and removed.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / "modules" / "05_support_predictor" / "m05"))
import symmetrize_corpus  # noqa: E402

from pin_tools import PIN_CORPUS, SYMMETRIZED, SYMMETRIZED_RECORD, corpus_changes, pin_record, sha256  # noqa: E402


def build() -> dict:
    """Symmetrize the frozen corpus and return the record of the copy."""
    if changes := corpus_changes(PIN_CORPUS, pin_record()):
        raise SystemExit(f"the frozen corpus differs from its record: {changes[:5]}")
    output = PIN_CORPUS / SYMMETRIZED
    run_record = symmetrize_corpus.record_path(output)
    if existing := [p for p in (output, SYMMETRIZED_RECORD, run_record) if p.exists()]:
        raise SystemExit(f"{[str(p) for p in existing]} exist: remove them to build the copy again")
    if symmetrize_corpus.main([str(PIN_CORPUS / "molecules"), str(output)]) != 0:
        raise SystemExit(f"m05/symmetrize_corpus.py refused a molecule of the frozen corpus (see {run_record})")
    run = json.loads(run_record.read_text(encoding="utf-8"))
    run_record.unlink()
    files = sorted(p for p in output.glob("*/*") if p.is_file())
    return {"rule": "tests/data/make_rungC_pin_symmetrized.py docstring", "made_from_record_sha256": sha256(PIN_CORPUS / "pin_corpus.json"),
            "symmetrizer": {k: run[k] for k in ("tol_bohr", "maps_written", "largest_move_bohr_written")},
            "molecules": [{"id": d.name} for d in sorted(output.iterdir()) if d.is_dir()],
            "sha256": {f"{p.parent.name}/{p.name}": sha256(p) for p in files}}


def main() -> int:
    record = build()
    tmp = SYMMETRIZED_RECORD.with_name(SYMMETRIZED_RECORD.name + ".tmp")
    tmp.write_text(json.dumps(record, indent=1), encoding="utf-8")
    os.replace(tmp, SYMMETRIZED_RECORD)
    print(f"{len(record['molecules'])} molecules, {len(record['sha256'])} files recorded in {SYMMETRIZED_RECORD}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
