#!/usr/bin/env bash
# probes/ccsd_oop_rows.sh <planeframe.json> <out dir> <basis>… (TASKS 319, idea 2; the registration is
# GoalGathering/notes/PreRegistration_2026-11-26_CC_Ideas_Split_and_Transfer.md, test A) — runs in WSL. The water smoke of
# ccsd_oop_rows.py first, then the CCSD rows of the plan's out-of-plane coordinates in each basis, in the order given (the small
# one first), each into <out dir>/ccsd_rows_<basis>. A basis whose rows.npz exists is skipped; kept gradients are reused.
# THREADS (default 8), MAXMEM_MB for pyscf's max_memory (default 8000). Markers '=== (CCSDLANE) …', a failure as
# '=== (CCSDLANE) FAILED: …', the end line '=== (CCSDLANE) all done'.
set -euo pipefail
PLANEFRAME=${1:?planeframe.json}
OUT=${2:?out dir}
shift 2
mark() { echo "=== (CCSDLANE) $* $(date '+%F %T')"; }
[ "$#" -gt 0 ] || { mark "refusing to start: no basis given"; exit 1; }
HERE=$(cd "$(dirname "$0")" && pwd)
PY=$HOME/qc215/bin/python
THREADS=${THREADS:-8}
MAXMEM_MB=${MAXMEM_MB:-8000}
for needed in "$PLANEFRAME" "$PY" "$HERE/ccsd_oop_rows.py"; do
  [ -e "$needed" ] || { mark "refusing to start: $needed missing"; exit 1; }
done
mkdir -p "$OUT" "$HOME/pyscf_tmp"
export OMP_NUM_THREADS=$THREADS PYSCF_TMPDIR=$HOME/pyscf_tmp PYTHONUNBUFFERED=1
cd "$HERE"
mark "start: $* on $THREADS threads, max_memory $MAXMEM_MB MB, pyscf $("$PY" -c 'import pyscf; print(pyscf.__version__)')"
if ! "$PY" ccsd_oop_rows.py smoke "$OUT/smoke_water" --threads "$THREADS"; then
  mark "FAILED: the water smoke"
  exit 1
fi
for basis in "$@"; do
  dir=$OUT/ccsd_rows_$(echo "$basis" | tr -d '-' | tr 'A-Z' 'a-z')
  if [ -f "$dir/rows.npz" ]; then mark "$basis: rows.npz exists, skipped"; continue; fi
  if ! "$PY" ccsd_oop_rows.py rows "$PLANEFRAME" "$basis" "$dir" --threads "$THREADS" --max-memory "$MAXMEM_MB"; then
    mark "FAILED: $basis (see the lines above and $dir/pyscf.log)"
    exit 1
  fi
  mark "$basis done"
done
mark "all done"
