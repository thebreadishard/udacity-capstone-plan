#!/usr/bin/env bash
# probes/upstream_dfmp2_grad/run_rows_vs_psi4.sh <out dir> <name> <corpus geometry.json> <psi4 row file.npz> <basis file> <jkfit> <ri>
# (TASKS 340) — runs in WSL. One molecule's MP2 Hessian rows by the pyscf draft's DF-MP2 gradient (worktree WT, default
# ~/pyscf-wt-dfmp2grad2, env ~/qc215) on the plan of psi4's row file, in a basis read from a file in NWChem format with the
# fitting sets named — the production case of the composite's basis step (ano-pVQZ with cc-pVQZ fitting sets) — and then the two
# programs' rows compared absolutely by compare_rows.py: row by row, and the two full Hessians' frequencies in cm-1. Resumable:
# pyscf_rows.py keeps every finished row. A worktree with uncommitted changes is refused by pyscf_rows.py (draft_env).
# THREADS (default 8), MAXMEM_MB for pyscf's max_memory (default 6000).
# Markers '=== (PR) …', a failure as '=== (PR) FAILED: …', the end line '=== (PR) all done: <name>'.
set -euo pipefail
OUT=${1:?out dir}; NAME=${2:?name}; GEOM=${3:?geometry.json}; PSI4_ROWS=${4:?psi4 row file}; BASIS_FILE=${5:?basis file}
JKFIT=${6:?SCF fitting set}; RI=${7:?MP2 fitting set}
mark() { echo "=== (PR) $* $(date '+%F %T')"; }
HERE=$(cd "$(dirname "$0")" && pwd)
WT=${WT:-$HOME/pyscf-wt-dfmp2grad2}
THREADS=${THREADS:-8}
MAXMEM_MB=${MAXMEM_MB:-6000}
PY=$HOME/qc215/bin/python
for needed in "$WT/pyscf/df/grad/mp2.py" "$PY" "$GEOM" "$PSI4_ROWS" "$BASIS_FILE"; do
  [ -e "$needed" ] || { mark "refusing to start: $needed missing"; exit 1; }
done
mkdir -p "$OUT" "$HOME/pyscf_tmp"
ROWS=$OUT/${NAME}_pyscf_rows.npz
mark "start: $NAME, draft at $(git -C "$WT" rev-parse --short HEAD), $THREADS threads, pyscf max_memory $MAXMEM_MB MB"
if ! PYTHONPATH=$WT OMP_NUM_THREADS=$THREADS PYSCF_TMPDIR=$HOME/pyscf_tmp "$PY" "$HERE/pyscf_rows.py" --like "$PSI4_ROWS" \
    --symbols-from "$GEOM" --basis-file "$BASIS_FILE" --df-basis-scf "$JKFIT" --df-basis-mp2 "$RI" --out "$ROWS" \
    --max-memory-mb "$MAXMEM_MB"; then
  mark "FAILED: $NAME pyscf rows"
  exit 1
fi
if ! "$PY" "$HERE/compare_rows.py" "$ROWS" "$PSI4_ROWS" --out "$OUT/${NAME}_compare.json" --geometry "$GEOM" > "$OUT/${NAME}_compare.txt" 2>&1; then
  cat "$OUT/${NAME}_compare.txt"
  mark "FAILED: $NAME comparison: a line was missed or the files do not match (see ${NAME}_compare.txt)"
  exit 1
fi
cat "$OUT/${NAME}_compare.txt"
mark "all done: $NAME"
