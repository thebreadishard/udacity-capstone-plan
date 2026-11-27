#!/usr/bin/env bash
# probes/upstream_dfmp2_grad/run_rows_swap.sh <out dir> (TASKS 321; GoalGathering/notes/Design_2026-11-26_pyscf_DFMP2_Gradient.md,
# validation 4) — runs in WSL. Naphthalene's MP2 rows in cc-pVDZ and cc-pVTZ by the pyscf draft's DF-MP2 gradient (worktree WT,
# default ~/pyscf-wt-dfmp2grad2, env ~/qc215), on the plan of the psi4 DF-MP2 row files of 19 Oct, then the swap test of
# probes/dfmp2_swap_check.py with psi4's rows in the place of the 'conventional' ones: the same base, psi4's basis step against
# the draft's, in cm-1 (lines 0.5 adopt, 2.0 refused). A worktree with uncommitted changes is refused.
# Markers '=== (ROWS) …', a failure as '=== (ROWS) FAILED: …', the end line '=== (ROWS) all done: swap <verdict>'
# (a 'refused' swap is a failure).
set -euo pipefail
OUT=${1:?out dir}
mark() { echo "=== (ROWS) $* $(date '+%F %T')"; }
HERE=$(cd "$(dirname "$0")" && pwd)
PLAN=$(cd "$HERE/../.." && pwd)
WT=${WT:-$HOME/pyscf-wt-dfmp2grad2}
THREADS=${THREADS:-8}
MAXMEM_MB=${MAXMEM_MB:-6000}
PY=$HOME/qc215/bin/python
HELD=$PLAN/probes/results_m1/dfmp2_composite_2026-10-19
GEOM=$PLAN/modules/05_support_predictor/corpus/molecules/A_01f3186607/geometry.json
for needed in "$WT/pyscf/df/grad/mp2.py" "$PY" "$GEOM" "$HELD/dfmp2_rows_naphthalene_ccpvdz.npz" "$HELD/dfmp2_rows_naphthalene_ccpvtz.npz"; do
  [ -e "$needed" ] || { mark "refusing to start: $needed missing"; exit 1; }
done
COMMIT=$(git -C "$WT" rev-parse --short HEAD) || { mark "refusing to start: $WT is not a git worktree"; exit 1; }
DIRTY=$(git -C "$WT" status --porcelain -- pyscf) || { mark "refusing to start: git status failed in $WT"; exit 1; }
[ -z "$DIRTY" ] || { mark "refusing to start: uncommitted or untracked files under $WT/pyscf"; exit 1; }
mkdir -p "$OUT" "$HOME/pyscf_tmp"
mark "start: draft at $COMMIT, $THREADS threads, pyscf max_memory $MAXMEM_MB MB"

for basis in ccpvdz ccpvtz; do
  if ! PYTHONPATH=$WT OMP_NUM_THREADS=$THREADS PYSCF_TMPDIR=$HOME/pyscf_tmp /usr/bin/time -v -o "$OUT/rows_$basis.time" \
      "$PY" "$HERE/pyscf_rows.py" --like "$HELD/dfmp2_rows_naphthalene_$basis.npz" --symbols-from "$GEOM" \
      --out "$OUT/pyscf_rows_naphthalene_$basis.npz" --max-memory-mb "$MAXMEM_MB" 2> "$OUT/rows_$basis.err"; then
    mark "FAILED: rows $basis (see $OUT/rows_$basis.err)"
    exit 1
  fi
  mark "rows $basis done; peak RSS $(grep 'Maximum resident' "$OUT/rows_$basis.time" | awk '{print $NF}') kB"
  if ! "$PY" "$HERE/compare_rows.py" "$OUT/pyscf_rows_naphthalene_$basis.npz" "$HELD/dfmp2_rows_naphthalene_$basis.npz" \
      --geometry "$GEOM" --out "$OUT/rows_psi4_vs_pyscf_$basis.json"; then
    mark "FAILED: rows $basis differ from psi4's beyond the line, or the files do not belong together"
    exit 1
  fi
done
if ! "$PY" "$PLAN/probes/dfmp2_swap_check.py" --geometry "$GEOM" \
    --conv-dz "$HELD/dfmp2_rows_naphthalene_ccpvdz.npz" --conv-tz "$HELD/dfmp2_rows_naphthalene_ccpvtz.npz" \
    --df-dz "$OUT/pyscf_rows_naphthalene_ccpvdz.npz" --df-tz "$OUT/pyscf_rows_naphthalene_ccpvtz.npz" --out "$OUT/swap_psi4_vs_pyscf"; then
  mark "FAILED: swap test"
  exit 1
fi
# The swap check exits 0 for every verdict, so the end line states it; 'refused' is a failure of this run.
VERDICT=$(grep -o '"verdict": "[a-z]*"' "$OUT/swap_psi4_vs_pyscf.json" | cut -d'"' -f4) || VERDICT=
case "$VERDICT" in
  adopt|noted) mark "all done: swap $VERDICT" ;;
  *) mark "FAILED: swap verdict '${VERDICT:-unreadable}'"; exit 1 ;;
esac
