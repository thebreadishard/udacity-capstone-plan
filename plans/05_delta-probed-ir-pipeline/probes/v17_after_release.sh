#!/usr/bin/env bash
# probes/v17_after_release.sh [--dry-run] (10 Dec 2026, TASKS 382; the user: "Ja, daarna starten") — launches v17_retrain through runspec
# once release_v16 has printed its end line; a failed release launches nothing (its outputs need a look first). It waits outside the
# v17 spec because launch counts a run's memory at once and the laptop's budget holds one training; it runs itself through runspec
# (probes/runspecs/v17_after_release.json), whose log gets the (V17W) lines below.
# runspec counts release_v16 as running until the watch's next check sees its exit file (up to ten minutes after the end line), so a
# launch refused in that window is tried again, every WAIT_S seconds for at most RETRY_S.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
LOG=probes/results_m1/release_v16.log
WAIT_S=${WAIT_S:-300}
RETRY_S=${RETRY_S:-3600}
say() { echo "=== (V17W) $* $(date '+%F %T')"; }
v17_status() { python tools/runspec.py list | awk -F'\t' '$1 == "v17_retrain" {print $2}'; }
if [ "${1:-}" = "--dry-run" ]; then
  grep -qE '^=== \(REL\) (armed|starting)' "$LOG" || { echo "no release_v16 log at $LOG"; exit 1; }
  echo "v17_retrain now: $(v17_status); would wait for release_v16's end line, then: python tools/runspec.py launch probes/runspecs/v17_retrain.json"
  python tools/runspec.py validate probes/runspecs/v17_retrain.json
  exit 0
fi
say "starting: wait for release_v16's end"
until grep -qE '^=== \(REL\) (run done|RUN FAILED)' "$LOG"; do
  say "progress: release_v16 still running"
  sleep "$WAIT_S"
done
if grep -qE '^=== \(REL\) RUN FAILED' "$LOG"; then
  say "RUN FAILED: release_v16 failed, v17 not launched"
  exit 1
fi
deadline=$(( $(date +%s) + RETRY_S ))
while true; do
  if [ "$(v17_status)" = "running" ]; then
    say "run done: v17_retrain already launched"
    exit 0
  fi
  if python tools/runspec.py launch probes/runspecs/v17_retrain.json; then
    say "run done: v17_retrain launched"
    exit 0
  fi
  if [ "$(date +%s)" -ge "$deadline" ]; then
    say "RUN FAILED: v17_retrain launch refused for $RETRY_S s (above)"
    exit 1
  fi
  say "progress: launch refused (above), trying again in $WAIT_S s"
  sleep "$WAIT_S"
done
