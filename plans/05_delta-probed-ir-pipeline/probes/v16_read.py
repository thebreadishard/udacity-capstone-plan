"""The registered read of v1.6, the retrain with every presentation repair and the sign carrier (TASKS 349; chain `probes/runs/v16_retrain.json`,
registered before any seed trains): `version_read.py`'s rule on v1.6 against v1.5, kept under this name for the chain that ran it.

v1.6 is c07's recipe (v1.5's) on the whole pool without any hold-out twin of any charge, with the repaired inputs (canonical angle choice,
cos dihedrals, linear reference from the molecule), the sign carrier and B⁺ from exactly 3N − 6 singular values (TASKS 236), seeds 0, 1
and 2. Its purpose is one answer per molecule however the molecule is presented, not a lower error, so its hold-out error is judged
NOT WORSE or WORSE than v1.5's.

    python probes/v16_read.py            prints the verdict and writes out/v16/v16_read.json (module 05)
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import carrier_screen_read as CS  # noqa: F401  the read's rule, imported here by the tests
from version_read import HOLDOUTS, M05, READS, SEEDS, read, same_molecules  # noqa: F401  HOLDOUTS, SEEDS, same_molecules: the tests

SPEC = READS["v16"]
NEW, OLD, RECORD = SPEC.new_records, SPEC.old_records, SPEC.record


def main(root: Path = M05, record_path: Path | None = None) -> dict:
    return read(SPEC, root, record_path)


if __name__ == "__main__":
    main()
