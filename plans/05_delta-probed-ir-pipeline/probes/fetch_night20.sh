#!/usr/bin/env bash
set -euo pipefail
# fetch_night20.sh <job> (20 Nov 2026) — the full fetch of one job of the rented CCX53 night20, once the job has ended. It deletes
# nothing, on either side, and refuses a destination that exists.
#   gate   /root/night20_gate (the gate molecule's inputs and records) and /root/night20_ops (the env build, both pip freezes)
#          → probes/results_m1/night20_2026-11-20/fetch_gate/
#   218    /root/night20_218 (inputs, the four lanes' out folders, logs, command files; TASKS 218 with its amendment 1)
#          → probes/results_m1/night20_2026-11-20/fetch_218/, and from that copy the molecule folders and run_settings.json of the four
#          lanes into probes/results_m1/low_mode_threshold_2026-11-20/patch_below60/ (the lanes' pyscf.log stay in the copy: four
#          files of one name). Every file of the lanes' out folders except pyscf.log is then looked up by sha256 in patch_below60.
#   218b   /root/night20_218b (the step check's extension at --step 0.02, two lanes; TASKS 218, amendment 2), as 218
#          → …/fetch_218b/ and probes/results_m1/low_mode_threshold_2026-11-20/patch_step02_below60_extension/
#   218c   /root/night20_218c (the q² test of amendment 3: two molecules at --step 0.04, one process into out/), as 218
#          → …/fetch_218c/ and probes/results_m1/low_mode_threshold_2026-11-20/patch_step04_q2test/ (the two molecule folders
#          and run_settings.json)
#   211    /root/night20_211 (benzonitrile's geometry, the water smoke, the G force field, logs; TASKS 211 part B)
#          → probes/results_m1/night20_2026-11-20/fetch_211/, and from that copy g_label/g into
#          probes/results_m1/anharmonic_step_substituted_2026-11-20/g_label/g, the layout probes/g_label_for_step.sh writes on the
#          laptop (its selection.json and the GVPT2 label gvpt2_g/ are made on the laptop, from this folder).
#   215    /root/night20_215 (inputs, the smoke, the lanes' out folders, logs; TASKS 215) once no lane runs any more (a lane the
#          night cut off is stopped first with `tools/runspec.py stop`) → probes/results_m1/night20_2026-11-20/fetch_215/, and from
#          that copy every molecule folder of out/lane<k>/ into probes/results_m1/imaginary_reopt_2026-11-20/reoptimised/<id>/,
#          where probes/imaginary_reopt_read.py reads them. An unfinished molecule's folder is copied as it is. LANES_215 names
#          the lanes that were launched (default "0 1 2 3"): each must have left its pid file.
# A job has ended when its out folder exists, every run it expects left a non-empty pid file and no process of that run's group is
# left (tools/remote_launch.sh's pid leads the run's own process group); 218 and 218b also ask exit code 0 and every report.
# The sha256 comparison of every file with the server and the FETCHED record (in <dst>/FETCHED.txt and the server's fetched.log) are
# tools/fetch_server_full.sh's, called with VERIFY_ONLY=1. The copy itself is made here, as that tool makes it (one tar stream; Git
# Bash has no rsync), because the tool lists every folder of miniforge3/envs with `conda list` and night20's qc215 is a venv there
# (built as tools/build_env_beside.py builds the laptop's), on which `conda list` fails: the listing written here is `conda list`
# of qc05 and `pip freeze` of both envs.
# A read's folder is assembled under <target>.partial and renamed as the last step, so a failed assembly never stands under the
# name a read expects.
# The last line is "FETCHED night20 <job> <date> <n files>"; without it nothing may be deleted. Exit 1 on any failure.
# Record note (27 Nov 2026, at the commit; the servers are gone and this script will not run again): there are two FETCHED
# lines. The one in <dst>/FETCHED.txt and in the server's fetched.log certifies the sha256-verified copy; this script's own
# last line also needs the read folder's assembly and counts that folder's files (the copy's for the gate job), so the two
# counts differ. A failed assembly therefore said 'NOT fetched' here while the copy's FETCHED line already stood. The ERR
# trap has no `set -E`, so a failure inside a function ended the script without the trap's message.
#   bash probes/fetch_night20.sh 218
trap 'echo "fetch_night20.sh stopped at line $LINENO (exit $?) - NOT fetched" >&2' ERR
JOB=${1:?job: gate, 218, 218b, 218c, 211 or 215}
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
BASE=$HERE/results_m1/night20_2026-11-20
DST=$BASE/fetch_$JOB
FULL=$HERE/../tools/fetch_server_full.sh
HOST=night20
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

# patch_job <workdir name> <lanes> <reports expected> <target folder name>: a low-mode patch run of several lanes (218, 218b)
patch_job() {
  local work=$1 lanes=$2 want=$3 target=$HERE/results_m1/low_mode_threshold_2026-11-20/$4 src=$DST/$1 names="" k reports
  for k in $lanes; do names="$names ${work}_lane$k"; done
  fresh_target "$target"
  copy_and_check "${work/_/-}" "$(ended "/root/$work" "out_lane${lanes%% *}" $names) && for n in $names; do [ \"\$(cat \$n.exit 2>/dev/null)\" = 0 ] || exit 1; done && [ \"\$(ls out_lane*/*/report.json | wc -l)\" = $want ]" \
    "$work"
  mkdir "$target.partial"
  for k in $lanes; do
    cmp -s "$src/out_lane${lanes%% *}/run_settings.json" "$src/out_lane$k/run_settings.json" \
      || { echo "run_settings.json of lane $k differs from the first lane's - NOT fetched into $target"; return 1; }
  done
  cp "$src/out_lane${lanes%% *}/run_settings.json" "$target.partial/run_settings.json"
  molecules_into "$target.partial" "$src"/out_lane*
  reports=$(find "$target.partial" -mindepth 2 -maxdepth 2 -name report.json | wc -l)
  [ "$reports" = "$want" ] || { echo "$target.partial holds $reports reports, not $want - NOT fetched"; return 1; }
  finish_target "$target" "$src" -path './out_lane*' ! -name pyscf.log
  echo "$4: $reports molecules, $n files, each lane file found there by sha256"
}

case "$JOB" in
  gate)
    copy_and_check night20-gate "test -d /root/night20_gate/out && test -f /root/night20_gate/out/B_1e0fa2d7f0/report.json && test -f /root/night20_ops/pip_freeze_qc215.txt" \
      night20_gate night20_ops
    n=$(hashes "$DST/night20_gate" | wc -l); n=$((n + $(hashes "$DST/night20_ops" | wc -l)))
    [ "$n" -gt 0 ] || { echo "the copy holds no file - NOT fetched"; exit 1; }
    ;;
  218) patch_job night20_218 "0 1 2 3" 20 patch_below60 ;;
  218b) patch_job night20_218b "0 1" 13 patch_step02_below60_extension ;;
  218c)
    TARGET=$HERE/results_m1/low_mode_threshold_2026-11-20/patch_step04_q2test
    fresh_target "$TARGET"
    copy_and_check night20-218c "$(ended /root/night20_218c out night20_218c) && [ \"\$(cat night20_218c.exit 2>/dev/null)\" = 0 ] && [ \"\$(ls out/*/report.json | wc -l)\" = 2 ]" \
      night20_218c
    SRC=$DST/night20_218c/out
    mkdir "$TARGET.partial"
    cp "$SRC/run_settings.json" "$TARGET.partial/run_settings.json"
    molecules_into "$TARGET.partial" "$SRC"
    [ "$(find "$TARGET.partial" -mindepth 1 -maxdepth 1 -type d | wc -l)" = 2 ] || { echo "$TARGET.partial does not hold exactly two molecule folders - NOT fetched"; exit 1; }
    finish_target "$TARGET" "$SRC" ! -name pyscf.log
    echo "patch_step04_q2test: 2 molecules, $n files, each file of the run's out folder found there by sha256"
    ;;
  211)
    TARGET=$HERE/results_m1/anharmonic_step_substituted_2026-11-20/g_label
    fresh_target "$TARGET"
    # ended: the field's run is gone with exit code 0 and its force field is assembled (a NOISY field is assembled too, and is a result)
    copy_and_check night20-211 "$(ended /root/night20_211 g_label/g/benzonitrile/G night20_211_g_field) && [ \"\$(cat night20_211_g_field.exit 2>/dev/null)\" = 0 ] && test -f g_label/g/benzonitrile/G/qff_report.npz" \
      night20_211
    mkdir "$TARGET.partial"
    cp -r "$DST/night20_211/g_label/g" "$TARGET.partial/g"
    finish_target "$TARGET" "$DST/night20_211/g_label"
    echo "g_label: $(find "$TARGET/g/benzonitrile/G/hess" -name '*.json' | wc -l) Hessians, $n files, each server file found there by sha256$([ ! -f "$TARGET/g/benzonitrile/G/NOISY" ] || echo '; the field is NOISY')"
    ;;
  215)
    TARGET=$HERE/results_m1/imaginary_reopt_2026-11-20/reoptimised
    NAMES=night20_215_smoke
    for k in ${LANES_215:-0 1 2 3}; do NAMES="$NAMES night20_215_n20_lane$k"; done   # the lanes of amendment 3's three-server split
    fresh_target "$TARGET"
    # shellcheck disable=SC2086  (the run names are separate words on purpose)
    copy_and_check night20-215 "$(ended /root/night20_215 out $NAMES)" night20_215
    mkdir "$TARGET.partial"
    molecules_into "$TARGET.partial" "$DST"/night20_215/out/lane*
    finish_target "$TARGET" "$DST/night20_215/out"
    echo "reoptimised: $(find "$TARGET" -mindepth 1 -maxdepth 1 -type d | wc -l) molecule folders, $(find "$TARGET" -mindepth 2 -maxdepth 2 -name analytic_check.json | wc -l) labelled, $n files, each lane file found there by sha256"
    ;;
  *) echo "unknown job '$JOB' (gate, 218, 218b, 218c, 211, 215)"; exit 2 ;;
esac
echo "FETCHED night20 $JOB $(date '+%F %T') $n files"
