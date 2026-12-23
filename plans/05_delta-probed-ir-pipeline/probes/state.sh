#!/bin/bash
# no-set-e: polling / diagnostic script — an empty grep or pgrep is a normal outcome and every step handles its own failure (rule of 28 Sep 2026)
# Cheap project digest: answers "where do we stand" in ~30 lines, so nobody reads the ledger for it.
# Written 16 Sep 2026. Costs one tool call; the ledger alone is ~33k tokens.
cd "$(dirname "$0")/../../.." || exit 1
R=plans/05_delta-probed-ir-pipeline
LED="$R/GoalGathering/notes/Mandate_2026-09-13_Affordable_Plan_Obstacle_Ledger.md"
echo "=== $(date '+%Y-%m-%d %H:%M') ============================================"
echo "--- compute jobs (WSL) ---"
J=$(wsl.exe -e bash -c "ps -eo pid,etime,comm --sort=-etime | grep -iE 'python|psi4'" 2>/dev/null | tr -d '\r' | head -5)
[ -n "$J" ] && echo "$J" | sed 's/^/  /' || echo "  (none running)"
echo "--- heartbeats of logs touched in the last 24 h ---"
find "$R/probes" -name '*.log' -mmin -1440 2>/dev/null | while read -r f; do
  h=$(grep -a 'heartbeat' "$f" | tail -1)
  [ -n "$h" ] && printf "  %-42s %s\n" "$(basename "$f")" "${h#--- }"
done
echo "--- guards and watchdogs ---"
for g in $(find "$R/probes" -name 'host_guard*.log' -mmin -1440 2>/dev/null); do
  echo "  $(basename "$g"): $(tail -1 "$g")"
done
# 20 Sep 2026: the watchers run detached inside WSL (anchor_watch_wsl.sh, e6_watch_wsl.sh); the old Windows night watch is retired
NW=$(wsl.exe -e bash -c "pgrep -fc 'watch_wsl.sh|_watch_[a-z0-9]+\.sh'" 2>/dev/null | tr -d '
')
echo "  WSL watchers running: ${NW:-0} (anchor, E6, and one per Helsinki job (vpt2, r0); relaunch recipe in memory 'Watchdogs in WSL')"
for w in anchor_watch e6_watch vpt2_watch r0_watch; do W=$(ls -t /c/Users/thebr/AppData/Local/Temp/claude/*/*/scratchpad/$w.log 2>/dev/null | head -1); [ -n "$W" ] && { printf "  %s last: " "$w"; tail -1 "$W" | cut -c1-120; }; done
echo "--- memory and disk ---"
printf "  host free %s GB   C: free %s GB\n" \
  "$(powershell.exe -NoProfile -Command "[math]::Round((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1MB,1)" 2>/dev/null | tr -d '\r')" \
  "$(powershell.exe -NoProfile -Command "[math]::Round((Get-PSDrive C).Free/1GB,0)" 2>/dev/null | tr -d '\r')"
BAT=$(powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "$(cygpath -w "$PWD/$R/probes/battery_state.ps1")" \
  2>/dev/null | tr -d '\r')
read -r BAT_ST BAT_PCT BAT_LINE <<< "$BAT"   # '<status> <percent> <power line>', '?' for a value Windows did not give; 'none' = no battery
[ -n "${BAT_PCT:-}" ] && echo "  battery ${BAT_PCT}% (Win32_Battery status $BAT_ST; 2 = AC, 1 = discharging; power line ${BAT_LINE:-?}: 1 = mains, 0 = battery; the watch wakes below 90 %)"
echo "--- monitor processes (expect 1 poller + its wrapper; 26 Sep 2026: 93 orphans found) ---"
echo "  $(ps -ef 2>/dev/null | grep -c "[m]onitor_cmd_") monitor_cmd processes; $(ps -ef 2>/dev/null | grep -c "[s]sh -i") ssh sessions"
echo "--- git ---"
echo "  $(git status --porcelain | wc -l) uncommitted paths; HEAD: $(git log --oneline -1)"
# 30 Sep 2026: CI had been red for five days unnoticed — the digest now shows the last CI result on every session start
echo "  CI (last plan05 run): $(gh run list --repo thebreadishard/udacity-capstone-plan --workflow plan05 --limit 1 --json conclusion,status,headSha,createdAt --jq '.[0] | (.conclusion // .status) + " on " + .headSha[:7] + " " + .createdAt[:16]' 2>/dev/null || echo 'gh unavailable')"
# 9 Oct 2026: the data mirror had stood still for ten days unnoticed — the digest shows its last backup commit and flags one older than two days
MIRROR=/c/Users/thebr/Documents/CapstoneData
if [ -d "$MIRROR/.git" ]; then
  last=$(git -C "$MIRROR" log -1 --format=%ct 2>/dev/null || echo 0); age_h=$(( ($(date +%s) - last) / 3600 ))
  echo "  data backup (capstone-data): last commit $(git -C "$MIRROR" log -1 --format='%ad' --date=format:'%Y-%m-%d %H:%M' 2>/dev/null), ${age_h} h ago$([ "$age_h" -gt 48 ] && echo ' — STALE: check the scheduled task CapstoneDataBackup')"
  # 13 Oct 2026: the 03:30 run failed (exit 1) and the digest said only '26 h ago' — the task log's last exit code is shown when it is not 0
  last_exit=$(grep -o 'backup task end, exit [0-9]*' "$LOCALAPPDATA/Temp/claude/backup_task.log" 2>/dev/null | tail -1 | grep -o '[0-9]*$')
  [ -n "$last_exit" ] && [ "$last_exit" != "0" ] && echo "  data backup: LAST RUN FAILED (exit $last_exit) — see %LOCALAPPDATA%/Temp/claude/backup_task.log"
  # 19 Oct 2026: the watch stamps probes/watch_state/watch_heartbeat at every check (10 min apart); older than 25 min = no watch runs
  beat=plans/05_delta-probed-ir-pipeline/probes/watch_state/watch_heartbeat
  if [ -f "$beat" ]; then
    beat_min=$(( ($(date +%s) - $(date -d "$(cat "$beat")" +%s)) / 60 ))
    echo "  watch: last check $(cat "$beat"), ${beat_min} min ago$([ "$beat_min" -gt 25 ] && echo ' — NOT RUNNING: re-arm probes/watch.sh')"
  else
    echo "  watch: no heartbeat file yet — NOT RUNNING or older than 19 Oct: re-arm probes/watch.sh"
  fi
  # 13 Oct 2026: the scheduled task CapstoneResumeJobs relaunches unfinished laptop jobs that are not running (tools/resume_laptop_jobs.sh)
  echo "  resume task: $(tail -n 1 plans/05_delta-probed-ir-pipeline/probes/watch_state/resume.log 2>/dev/null | cut -c1-110)"
  [ -f plans/05_delta-probed-ir-pipeline/probes/watch_state/RELAUNCHED.txt ] && echo "  RELAUNCHED by the resume task (last 3): $(tail -n 3 plans/05_delta-probed-ir-pipeline/probes/watch_state/RELAUNCHED.txt | tr '
' ';' | cut -c1-150)"
fi
# 11 Oct 2026: pyscf can publish a release during the project, some carrying our merged pull requests — the digest shows the newest PyPI
# release against the pinned versions; a newer one goes through the upgrade checklist of the software ledger, never mid-run
timeout 15 python "$R/tools/upstream_releases.py" 2>/dev/null || echo "  upstream releases: check failed"
# 11 Oct 2026: CI runs only the plan's tests without pyscf; the module suites, the website export's tests and the WSL pyscf tests run
# nightly through tools/run_test_suites.py (after the data backup) — the digest shows the last result, a failure or a stale run
timeout 15 python "$R/tools/run_test_suites.py" --summary 2>/dev/null || echo "  test suites: summary failed"
echo "--- three most recent ledger entries (first line each) ---"
sed -n '/^## 6. Log/,$p' "$LED" | grep -a '^- \*\*' | head -3 | cut -c1-140 | sed 's/^/  /'
echo "=== grep the ledger only if something above needs explaining ==="

# 20 Sep 2026: the watchers run detached inside WSL and write alarms to files (the app no longer keeps Monitors alive)
echo "--- alarm files of the detached WSL watchers (empty = healthy) ---"
for f in /c/Users/thebr/AppData/Local/Temp/claude/*/*/scratchpad/anchor_alarms.log /c/Users/thebr/AppData/Local/Temp/claude/*/*/scratchpad/e6_alarms.log /c/Users/thebr/AppData/Local/Temp/claude/*/*/scratchpad/vpt2_alarms.log /c/Users/thebr/AppData/Local/Temp/claude/*/*/scratchpad/r0_alarms.log; do [ -f "$f" ] && { printf "  %s: " "$(basename "$f")"; if [ -s "$f" ]; then tail -2 "$f" | cut -c1-140; else echo "(empty)"; fi; }; done
