#!/usr/bin/env bash
# low_mode_patch_deploy.sh <host> <batch folder on the host> <ids file> [<check molecule folder>] — TASKS 218 (a): the code of the
# low-mode measurement onto a label server, into a code root of its own (/root/lmp), so the batch's running tree is not touched:
#   /root/lmp/probes, /root/lmp/modules/05_support_predictor/corpus   this checkout's files, the ones the runner imports
#   /root/lmp/molecules -> <batch folder>/molecules                    a link: the labels are read where the batch writes them
#   /root/lmp/<the ids file's name>                                    the ids file
#   /root/lmp/check/molecules/<id>                                     with a fourth argument: a labelled molecule of this machine,
#                                                                      for the two-machine check before the run
# The host is reached through tools/hosts.sh (the pinned machine). Nothing is started. Run from the plan folder. Refused while a
# measurement runs on the host: the link to the molecules would be turned under it. /root/lmp/COMMIT names this checkout's commit,
# with '+uncommitted' when the deployed folders differ from it.
set -euo pipefail
[ $# -eq 3 ] || [ $# -eq 4 ] || { echo "usage: low_mode_patch_deploy.sh <host> <batch folder on the host> <ids file> [<check molecule folder>]"; exit 2; }
HOST=$1; BATCH=$2; IDS=$3; CHECK=${4:-}
P=$(cd "$(dirname "$0")/.." && pwd)
DEST=/root/lmp
PROBES=(low_mode_patch_lanes.sh low_mode_patch_run.py low_mode_patch.py hessian_grid_response_fd.py qc_common.py butterfly_scan.py
        json_records.py library_log.py wsl_capped.sh)
CORPUS=(analytic_hessians.py grid_response_blocked.py vibrations.py constants.py scf_policy.py apt.py)
. "$P/tools/hosts.sh"
IP=$(host_ip "$HOST")
[ -f "$IDS" ] || { echo "no ids file $IDS"; exit 1; }
IDS_NAME=$(basename "$IDS")
case "$IDS_NAME" in *[!A-Za-z0-9_.-]*) echo "the ids file's name '$IDS_NAME' has a character outside A-Za-z0-9_.-"; exit 1 ;; esac
case "$BATCH" in /*) ;; *) echo "the batch folder '$BATCH' is not an absolute path"; exit 1 ;; esac
case "$BATCH" in *[!A-Za-z0-9_./-]*) echo "the batch folder '$BATCH' has a character outside A-Za-z0-9_./-"; exit 1 ;; esac
for f in "${PROBES[@]}"; do [ -f "$P/probes/$f" ] || { echo "missing probes/$f"; exit 1; }; done
for f in "${CORPUS[@]}"; do [ -f "$P/modules/05_support_predictor/corpus/$f" ] || { echo "missing corpus/$f"; exit 1; }; done
host_ssh "$HOST" "! pgrep -f '[l]ow_mode_patch_lanes.sh' > /dev/null" || { echo "a measurement runs on $HOST: nothing deployed"; exit 1; }
host_ssh "$HOST" "[ -d $BATCH/molecules ] && mkdir -p $DEST/probes $DEST/modules/05_support_predictor/corpus $DEST/check/molecules \
  && ln -sfn $BATCH/molecules $DEST/molecules" || { echo "no folder $BATCH/molecules on $HOST, or $DEST could not be made"; exit 1; }
( cd "$P/probes" && tar cf - "${PROBES[@]}" ) | $HOSTS_SSH "root@$IP" "tar xf - -C $DEST/probes"
( cd "$P/modules/05_support_predictor/corpus" && tar cf - "${CORPUS[@]}" ) | $HOSTS_SSH "root@$IP" "tar xf - -C $DEST/modules/05_support_predictor/corpus"
$HOSTS_SSH "root@$IP" "cat > $DEST/$IDS_NAME" < "$IDS"
if [ -n "$CHECK" ]; then
  [ -f "$CHECK/geometry.json" ] || { echo "no labelled molecule in $CHECK"; exit 1; }
  ( cd "$(dirname "$CHECK")" && tar cf - "$(basename "$CHECK")"/geometry.json "$(basename "$CHECK")"/hessian_b3lyp_analytic.npz \
      "$(basename "$CHECK")"/hessian_wb97x_analytic.npz ) | $HOSTS_SSH "root@$IP" "tar xf - -C $DEST/check/molecules"
fi
COMMIT=$(git -C "$P" rev-parse HEAD)
[ -z "$(git -C "$P" status --porcelain -- probes modules/05_support_predictor/corpus)" ] || COMMIT="$COMMIT+uncommitted"
echo "$COMMIT" | $HOSTS_SSH "root@$IP" "cat > $DEST/COMMIT"
host_ssh "$HOST" "ls $DEST $DEST/probes | tr '\n' ' '; echo; grep -vc '^#' $DEST/$IDS_NAME; ls $DEST/molecules | wc -l"
echo "deployed to $HOST:$DEST"
