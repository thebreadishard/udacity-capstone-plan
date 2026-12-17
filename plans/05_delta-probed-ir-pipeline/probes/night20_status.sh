#!/usr/bin/env bash
# night20_status.sh (20 Nov 2026) — where the jobs on the rented CCX53 night20 stand, in one call: per job the lanes alive, the
# molecules done of the total, each lane's last log line with its age, then the server's load and free memory. Reads only.
# The server side is probes/night20_status_remote.sh; it is copied to /root/night20_ops/ under a name that carries its sha256, so a
# changed script is a new file there and nothing on the server is overwritten.
#   bash probes/night20_status.sh
set -euo pipefail
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
. "$HERE/../tools/hosts.sh"
HOST=night20
# One line per job: name|workdir on the server|total|glob of the files that count as done (relative to the workdir).
# Record note (27 Nov 2026, at the commit): three of night20's jobs are listed (gate, 218b and 218c are not), and 215's
# total of 41 is the whole list — after the split over three servers night20 held 15 of the 41, so its status read
# 'n / 41' for a server that could not reach 41.
JOBS=(
  "218 low-mode sample|/root/night20_218|20|out_lane*/*/report.json"
  "211 benzonitrile G field (Hessians)|/root/night20_211|67|g_label/g/benzonitrile/G/hess/*.json"
  "215 re-optimisation (molecules labelled)|/root/night20_215|41|out/lane*/*/analytic_check.json"
)
REMOTE_SRC=$HERE/night20_status_remote.sh
SHA=$(sha256sum < "$REMOTE_SRC" | cut -c1-12)
REMOTE=/root/night20_ops/night20_status_remote_$SHA.sh
IP=$(host_ip "$HOST")
if ! host_ssh "$HOST" "test -f $REMOTE"; then
  host_ssh "$HOST" "mkdir -p /root/night20_ops" || { echo "night20 unreachable or another machine"; exit 1; }
  scp -q -i "$HOME/.ssh/hetzner_g_measure" -o BatchMode=yes "$REMOTE_SRC" "root@$IP:$REMOTE"
fi
ARGS=$(printf '%q ' "${JOBS[@]}")
host_ssh "$HOST" "bash $REMOTE $ARGS"
