"""Bind a release folder's records into its release.json by the hash aromir checks, in one of aromir's record formats.

    python bind_records.py <release folder> <format>

Format 1 binds the four records v1.4 binds; format 2 (v1.5) adds invariance.json. The records are aromir's
RECORDED_FILES_BY_FORMAT[format], hashed with aromir's own `release.record_sha256`; `record_format` and `record_sha256` go after
`seed_sha256`, replacing any earlier binding (v1.5 is bound in format 1 first, so that the folder loads for measuring its
invariance record, then in format 2). Run with aromir on PYTHONPATH, after evaluate.sh has put evaluation.json and
measured.json into the folder.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from aromir import release


def main() -> None:
    folder, record_format = Path(sys.argv[1]), int(sys.argv[2])
    if record_format not in release.RECORDED_FILES_BY_FORMAT:
        raise SystemExit(f"format {record_format}: aromir knows {sorted(release.RECORDED_FILES_BY_FORMAT)}")
    path = folder / release.RELEASE_FILE
    record = json.loads(path.read_text(encoding="utf-8"))
    if "seed_sha256" not in record:
        raise SystemExit(f"{path} has no seed_sha256 to place the hashes after")
    hashes = {name: release.record_sha256(folder / name) for name in release.RECORDED_FILES_BY_FORMAT[record_format]}
    bound = {}
    for key, value in record.items():
        if key in ("record_format", "record_sha256"):
            continue
        bound[key] = value
        if key == "seed_sha256":
            bound["record_format"] = record_format
            bound["record_sha256"] = hashes
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(bound, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp, path)
    print(f"bound {sorted(hashes)} into {path} (format {record_format})", flush=True)


if __name__ == "__main__":
    main()
