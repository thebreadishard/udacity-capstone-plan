#!/usr/bin/env bash
# memory_probe_pair.sh with a memory profile per process: the same CCSD(T)/cc-pVDZ gradient through two versions of
# t_density_fast, one after the other, each under probes/memory_profile.py (RSS every 2 s against its pyscf log), so that the
# stage holding each version's peak is on record (TASKS 346).
# usage: memory_profile_pair.sh <python> <old folder> <new folder> <out folder> <molecule> <memory_profile.py> [max_memory MB]
set -euo pipefail
PY=${1:?python}; OLD=${2:?old folder}; NEW=${3:?new folder}; OUT=${4:?out folder}; MOLECULE=${5:?molecule}
PROFILE=${6:?memory_profile.py}; MAX_MEMORY=${7:-4000}
HERE=$(cd "$(dirname "$0")" && pwd)
echo "=== (TMEM) start"
# Both versions are measured even when the first is killed (a version that exceeds its cap is itself the result); each one's exit
# status is printed, and the pair fails when either did.
failed=0
for version in old new; do
  if [ "$version" = old ]; then folder=$OLD; else folder=$NEW; fi
  if "$PY" "$PROFILE" --samples "$OUT/${version}_memory.tsv" --log "$OUT/${version}_pyscf.log" --interval 2 -- \
    "$PY" "$HERE/memory_probe.py" "$folder" "$OUT/$version.json" "$MOLECULE" --max-memory "$MAX_MEMORY" > "$OUT/${version}_pyscf.log" 2>&1
  then status=0; else status=$?; failed=1; fi
  grep '^=== (TMEM)' "$OUT/${version}_pyscf.log" || true
  echo "=== (TMEM) $version exit $status"
done
echo "=== (TMEM) all done"
exit $failed
