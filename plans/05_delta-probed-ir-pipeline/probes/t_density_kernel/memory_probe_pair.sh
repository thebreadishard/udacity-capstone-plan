#!/usr/bin/env bash
# TASKS 346: the same benzene CCSD(T)/cc-pVDZ gradient through the old t_density_fast (main checkout, master) and the new one
# (worktree cc-grad-memory), one after the other, each in its own process, so that their peak memories can be compared.
set -euo pipefail
PY=/home/thebreadishard/qc05/bin/python
OLD=/mnt/c/Users/thebr/Documents/CapstonePlan/plans/05_delta-probed-ir-pipeline/probes/t_density_kernel
NEW=/mnt/c/Users/thebr/Documents/CapstonePlan-wt-ccmem/plans/05_delta-probed-ir-pipeline/probes/t_density_kernel
OUT=${1:?usage: memory_probe_pair.sh <out folder>}
echo "=== (TMEM) start"
"$PY" "$NEW/memory_probe.py" "$OLD" "$OUT/old.json" benzene > "$OUT/old_pyscf.log" 2>&1
grep '=== (TMEM)' "$OUT/old_pyscf.log"
"$PY" "$NEW/memory_probe.py" "$NEW" "$OUT/new.json" benzene > "$OUT/new_pyscf.log" 2>&1
grep '=== (TMEM)' "$OUT/new_pyscf.log"
echo "=== (TMEM) all done"
