#!/usr/bin/env bash
set -euo pipefail
# fetch_night2x.sh <night21|night22> <job> (20 Nov 2026) — the full fetch of one job of a rented CCX53 of the night of 20 November
# that runs TASKS 215's lanes of amendment 3 (GoalGathering/notes/PreRegistration_2026-11-20_Imaginary_Label_Reoptimisation.md),
# once the job has ended. probes/fetch_night20.sh's pattern, by server name. It deletes nothing, on either side, and refuses a
# destination that exists.
#   gate   /root/night_gate (the gate molecule's inputs and records) and /root/night_ops (the code archive, the env build, both pip
#          freezes, the status script) → probes/results_m1/<server>_2026-11-20/fetch_gate/
#   215    /root/night_215 (inputs, the lanes' out folders, logs, command files) once no lane runs any more (a lane the night cut
#          off is stopped first with `tools/runspec.py stop`) → probes/results_m1/<server>_2026-11-20/fetch_215/, and from that copy
#          every molecule folder of out/lane<k>/ into probes/results_m1/imaginary_reopt_2026-11-20/reoptimised_<server>/<id>/, the
#          layout probes/imaginary_reopt_read.py reads (night20's is reoptimised/). An unfinished molecule's folder is copied as it
#          is. LANES_215 names the lanes that were launched (default "0 1 2 3"): each must have left its pid file.
# A job has ended when its out folder exists, every run it expects left a non-empty pid file and no process of that run's group is
# left (tools/remote_launch.sh's pid leads the run's own process group); a lane that was stopped has ended by this rule.
# The sha256 comparison of every file with the server and the FETCHED record (in <dst>/FETCHED.txt and the server's fetched.log) are
# tools/fetch_server_full.sh's, called with VERIFY_ONLY=1. The copy itself is made here, as that tool makes it (one tar stream; Git
# Bash has no rsync), because the tool lists every folder of miniforge3/envs with `conda list` and qc215 is a venv there, on which
# `conda list` fails: the listing written here is `conda list` of qc05 and `pip freeze` of both envs.
# The read's folder is assembled under <target>.partial and renamed as the last step, so a failed assembly never stands under the
# name a read expects.
# The last line is "FETCHED <server> <job> <date> <n files>"; without it nothing may be deleted. Exit 1 on any failure.
# Record note (27 Nov 2026, at the commit; the servers are gone and this script will not run again): there are two FETCHED
# lines. The one in <dst>/FETCHED.txt and in the server's fetched.log certifies the sha256-verified copy; this script's own
# last line also needs the read folder's assembly and counts that folder's files (the copy's for the gate job), so the two
# counts differ. A failed assembly therefore said 'NOT fetched' here while the copy's FETCHED line already stood. The ERR
# trap has no `set -E`, so a failure inside a function ended the script without the trap's message.
#   bash probes/fetch_night2x.sh night21 215
trap 'echo "fetch_night2x.sh stopped at line $LINENO (exit $?) - NOT fetched" >&2' ERR
HOST=${1:?server: night21 or night22}
JOB=${2:?job: gate or 215}
case "$HOST" in night21|night22) ;; *) echo "unknown server '$HOST' (night21, night22; night20 has probes/fetch_night20.sh)"; exit 2 ;; esac
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
BASE=$HERE/results_m1/${HOST}_2026-11-20
DST=$BASE/fetch_$JOB
FULL=$HERE/../tools/fetch_server_full.sh
. "$HERE/../tools/hosts.sh"
ENVS=/root/miniforge3/envs

# sha256 of every file under $1 (hash only, sorted, one per line); names differ between the copy and the read's folder, contents do not
hashes() { (cd "$1" && find . -type f "${@:2}" -print0 | xargs -0 -r sha256sum | cut -c1-64 | LC_ALL=C sort); }

# on_host <command>: host_ssh's output, with its status as this function's (host_ssh is written for callers without set -e)
on_host() { local out rc=0; set +e; out=$(host_ssh "$HOST" "$1"); rc=$?; set -e; printf '%s\n' "$out"; return "$rc"; }

# ended <workdir> <folder that must exist> <run name>…: the remote check that every named run was started and none is left
ended() {
  local work=$1 must=$2
  shift 2
  echo "cd $work && test -d $must && for n in $*; do test -s \$n.pid || exit 1; ! pgrep -g \"\$(cat \$n.pid)\" > /dev/null || exit 1; done"
}

# copy_and_check <label> <remote command that succeeds only when the job has ended> <part under /root>…
copy_and_check() {
  local label=$1 ready=$2 ip
  shift 2
  [ ! -e "$DST" ] || { echo "$DST exists - refusing"; return 1; }
  on_host "$ready" > /dev/null || { echo "$label has not ended on $HOST (failed: $ready) - NOT fetched"; return 1; }
  ip=$(host_ip "$HOST")
  mkdir -p "$DST/server"
  # the machine-id pin was checked by host_ssh just above; the stream is binary, so it cannot pass through host_ssh's text capture
  $HOSTS_SSH -o ServerAliveInterval=30 "root@$ip" "tar -C /root -czf - $*" | tar -C "$DST" -xzf -
  on_host "cat /root/fetched.log 2>/dev/null || echo '(no fetched.log on the server)'" > "$DST/server/fetched_log_at_fetch.txt"
  on_host "echo '### qc05 (conda list)'; /root/miniforge3/bin/conda list -n qc05 && for e in qc05 qc215; do echo \"### \$e (pip freeze)\"; $ENVS/\$e/bin/python -m pip freeze || exit 1; done" \
    > "$DST/server/conda_lists.txt"
  VERIFY_ONLY=1 bash "$FULL" "$HOST" "$label" "$DST" "$@"
  grep -q "^FETCHED $label " "$DST/FETCHED.txt" || { echo "no FETCHED line in $DST/FETCHED.txt - NOT fetched"; return 1; }
}

# fresh_target <folder>: refuse a read's folder, or its .partial, that exists (asked before the copy; the .partial is made after it)
fresh_target() {
  [ ! -e "$1" ] || { echo "$1 exists - refusing (a read's folder is made once, from a complete fetch)"; return 1; }
  [ ! -e "$1.partial" ] || { echo "$1.partial exists from a failed assembly - look at it and move it aside first"; return 1; }
}

# molecules_into <partial target> <lane folder>…: every molecule folder of the lanes, each id once
molecules_into() {
  local partial=$1 lane mol id
  shift
  for lane in "$@"; do
    [ -d "$lane" ] || continue
    for mol in "$lane"/*/; do
      [ -d "$mol" ] || continue
      id=$(basename "$mol")
      [ ! -e "$partial/$id" ] || { echo "$id is in two lanes - NOT fetched"; return 1; }
      cp -r "$mol" "$partial/$id"
    done
  done
}

# finish_target <target> <source folder> [find tests…]: every source file is in the .partial by sha256 and there is at least one; rename
finish_target() {
  local target=$1 src=$2 missing
  shift 2
  n=$(hashes "$target.partial" | wc -l)
  [ "$n" -gt 0 ] || { echo "nothing was assembled into $target.partial - NOT fetched"; return 1; }
  missing=$(LC_ALL=C comm -23 <(hashes "$src" "$@" | uniq) <(hashes "$target.partial" | uniq) | wc -l)
  [ "$missing" = 0 ] || { echo "$missing file(s) of $src are not in $target.partial by sha256 - NOT fetched"; return 1; }
  mv "$target.partial" "$target"
}

case "$JOB" in
  gate)
    copy_and_check "$HOST-gate" "test -d /root/night_gate/out && test -f /root/night_gate/out/B_1e0fa2d7f0/report.json && test -f /root/night_ops/pip_freeze_qc215.txt" \
      night_gate night_ops
    n=$(hashes "$DST/night_gate" | wc -l); n=$((n + $(hashes "$DST/night_ops" | wc -l)))
    [ "$n" -gt 0 ] || { echo "the copy holds no file - NOT fetched"; exit 1; }
    ;;
  215)
    TARGET=$HERE/results_m1/imaginary_reopt_2026-11-20/reoptimised_$HOST
    NAMES=""
    for k in ${LANES_215:-0 1 2 3}; do NAMES="$NAMES ${HOST}_215_lane$k"; done
    [ -n "$NAMES" ] || { echo "LANES_215 names no lane - NOT fetched"; exit 1; }
    fresh_target "$TARGET"
    # shellcheck disable=SC2086  (the run names are separate words on purpose)
    copy_and_check "$HOST-215" "$(ended /root/night_215 out $NAMES)" night_215
    mkdir "$TARGET.partial"
    molecules_into "$TARGET.partial" "$DST"/night_215/out/lane*
    finish_target "$TARGET" "$DST/night_215/out"
    echo "reoptimised_$HOST: $(find "$TARGET" -mindepth 1 -maxdepth 1 -type d | wc -l) molecule folders, $(find "$TARGET" -mindepth 2 -maxdepth 2 -name analytic_check.json | wc -l) labelled, $n files, each lane file found there by sha256"
    ;;
  *) echo "unknown job '$JOB' (gate, 215)"; exit 2 ;;
esac
echo "FETCHED $HOST $JOB $(date '+%F %T') $n files"
