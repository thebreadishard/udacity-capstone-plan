#!/usr/bin/env bash
# The same CCSD(T)/cc-pVDZ gradient through two versions of t_density_fast, one after the other, each in its own process, so
# that their peak memories can be compared (TASKS 346).
# usage: memory_probe_pair.sh <python> <old folder> <new folder> <out folder> <molecule>
set -euo pipefail
PY=${1:?python}; OLD=${2:?old folder}; NEW=${3:?new folder}; OUT=${4:?out folder}; MOLECULE=${5:?molecule}
HERE=$(cd "$(dirname "$0")" && pwd)
echo "=== (TMEM) start"
"$PY" "$HERE/memory_probe.py" "$OLD" "$OUT/old.json" "$MOLECULE" > "$OUT/old_pyscf.log" 2>&1
grep '^=== (TMEM)' "$OUT/old_pyscf.log"
"$PY" "$HERE/memory_probe.py" "$NEW" "$OUT/new.json" "$MOLECULE" > "$OUT/new_pyscf.log" 2>&1
grep '^=== (TMEM)' "$OUT/new_pyscf.log"
echo "=== (TMEM) all done"
