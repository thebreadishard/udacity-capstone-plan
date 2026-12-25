#!/usr/bin/env bash
# low_mode_patch_lanes.sh <batch root> <TAG> <ids file> <out dir> — TASKS 218 (a) on a label server: the label modes below BELOW
# cm-1 of the batch's molecules named in the ids file (one per line, '#' comments) measured with grid-response gradients by
# probes/low_mode_patch_run.py, LANES molecules at a time × THREADS, each under a memory cap. <batch root> is a folder as
# probes/labels_batch_ccx53.sh fills it (molecules/<id>/ with geometry.json and both analytic Hessians) and holds the code
# (probes/, modules/05_support_predictor/corpus/); the label files are only read. The measured Hessians go to <out dir>/<id>/, the
# runner's log of a molecule to <out dir>_work/logs/<id>.log. A molecule whose report is there is kept, so the script can be run again.
# A molecule without labels is named and counted, not waited for: start this when the batch's labels have ended.
#   one line per molecule: "  <id> measured <s> s: …", "  <id> kept", "  <id> NO LABELS",
#   "  <id> MEASUREMENT FAILED (exit <rc>): <the last line of its log>" (a molecule stopped at the cap shows its KILLED line there)
#   ends "=== (<TAG>) all done: <n> failures or skips" and exits non-zero when n > 0
# Settings (environment): QC05 (the pyscf python), LANES 4, THREADS 8, CAP_MB 24576 (per molecule), BELOW 100, QC_TMP /root/qc_tmp.
set -uo pipefail
# no-set-e: a molecule that fails is reported and the others continue; the end marker counts the failures
[ $# -eq 4 ] || { echo "usage: low_mode_patch_lanes.sh <batch root> <TAG> <ids file> <out dir>"; exit 2; }
ROOT=$1; TAG=$2; IDS_FILE=$3; OUT=$4
WORK=${OUT}_work     # logs and per-molecule ids files: the runner takes every folder inside <out dir> for a result
QC05=${QC05:-/root/miniforge3/envs/qc05/bin/python}
LANES=${LANES:-4}; THREADS=${THREADS:-8}; CAP_MB=${CAP_MB:-24576}; BELOW=${BELOW:-100}; QC_TMP=${QC_TMP:-/root/qc_tmp}
mark() { echo "=== ($TAG) $* $(date '+%F %T')"; }
for v in LANES THREADS CAP_MB BELOW; do
  [[ ${!v} =~ ^[1-9][0-9]*$ ]] || { mark "STOPPED: $v must be a positive integer, not '${!v}'"; exit 1; }
done
RUNNER=$ROOT/probes/low_mode_patch_run.py
CAPPED=$ROOT/probes/wsl_capped.sh
for f in "$QC05" "$RUNNER" "$CAPPED" "$IDS_FILE"; do [ -f "$f" ] || { mark "STOPPED: $f missing"; exit 1; }; done
[ -d "$ROOT/molecules" ] || { mark "STOPPED: no folder $ROOT/molecules"; exit 1; }
mapfile -t IDS < <(tr -d '\r' < "$IDS_FILE" | grep -v '^#' | awk 'NF {print $1}')
[ "${#IDS[@]}" -gt 0 ] || { mark "STOPPED: no molecule in $IDS_FILE"; exit 1; }
# a molecule named twice would be measured by two lanes at once, into one folder
TWICE=$(printf '%s\n' "${IDS[@]}" | sort | uniq -d | head -3 | tr '\n' ' ')
[ -z "$TWICE" ] || { mark "STOPPED: named twice in $IDS_FILE: $TWICE"; exit 1; }
mkdir -p "$OUT" "$WORK/logs" "$WORK/ids" "$QC_TMP" || { mark "STOPPED: cannot make $OUT"; exit 1; }
PYSCF_MB=$((CAP_MB / 2))     # half the cap, as the other grid-response runners: the gradient holds arrays outside max_memory
export ROOT OUT WORK QC05 THREADS CAP_MB BELOW PYSCF_MB RUNNER CAPPED
export PYSCF_TMPDIR=$QC_TMP TMPDIR=$QC_TMP OMP_NUM_THREADS=$THREADS PYTHONUNBUFFERED=1 CAP_SCOPE=system

runner() {    # the runner on the ids file $1, under the cap
  bash "$CAPPED" "$CAP_MB" -- "$QC05" "$RUNNER" "$ROOT/molecules" "$OUT" --ids "$1" --below "$BELOW" --threads "$THREADS" \
    --max-memory "$PYSCF_MB"
}
one() {
  local id=$1 d=$ROOT/molecules/$1 t0 rc
  for f in geometry.json hessian_b3lyp_analytic.npz hessian_wb97x_analytic.npz; do
    [ -f "$d/$f" ] || { echo "  $id NO LABELS"; return; }
  done
  [ -f "$OUT/$id/report.json" ] && { echo "  $id kept"; return; }
  echo "$id" > "$WORK/ids/$id.txt"
  t0=$(date +%s)
  runner "$WORK/ids/$id.txt" > "$WORK/logs/$id.log" 2>&1
  rc=$?
  if [ "$rc" -eq 0 ] && [ -f "$OUT/$id/report.json" ]; then
    echo "  $id measured $(($(date +%s) - t0)) s: $(grep '^(LMP) 1/1' "$WORK/logs/$id.log" | tail -1 | cut -d: -f2-)"
  else
    echo "  $id MEASUREMENT FAILED (exit $rc): $(tail -n 1 "$WORK/logs/$id.log" | cut -c1-160)"
  fi
}
export -f one runner

mark "armed: ${#IDS[@]} molecules from $IDS_FILE, below $BELOW cm-1; $LANES lanes x $THREADS threads, cap $CAP_MB MB a molecule"
# The out folder's settings (run_settings.json) are written by the first runner that starts. So molecules go one at a time (one
# lane of the LANES busy) until that file is there; the lanes take the molecules after those and share the folder.
first=0
for id in "${IDS[@]}"; do
  [ -f "$OUT/run_settings.json" ] && break
  one "$id"
  first=$((first + 1))
done
[ -f "$OUT/run_settings.json" ] || { mark "STOPPED: no molecule has labels or none could be measured, see $WORK/logs"; exit 1; }
if [ "$first" -lt "${#IDS[@]}" ]; then
  printf '%s\n' "${IDS[@]:$first}" | xargs -P "$LANES" -I{} bash -c 'one {}'
fi
failed=0
for id in "${IDS[@]}"; do [ -f "$OUT/$id/report.json" ] || failed=$((failed + 1)); done
mark "all done: $failed failures or skips"
[ "$failed" -eq 0 ]
