#!/usr/bin/env bash
# night2x_status.sh <night21|night22> (20 Nov 2026) — where TASKS 215's four lanes on a rented CCX53 of the night of 20 November
# stand, in one call: per lane alive or not, the molecules labelled of its list, the molecule it is on, its last log line with its
# age; then the server's load and free memory. Reads only. probes/night20_status.sh's pattern, by server name.
# The server side is probes/night2x_status_remote.sh; it is copied to /root/night_ops/ under a name that carries its sha256, so a
# changed script is a new file there and nothing on the server is overwritten.
#   bash probes/night2x_status.sh night21
set -euo pipefail
HOST=${1:?server: night21 or night22}
case "$HOST" in night21|night22) ;; *) echo "unknown server '$HOST' (night21, night22; night20 has probes/night20_status.sh)"; exit 2 ;; esac
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
. "$HERE/../tools/hosts.sh"
REMOTE_SRC=$HERE/night2x_status_remote.sh
SHA=$(sha256sum < "$REMOTE_SRC" | cut -c1-12)
REMOTE=/root/night_ops/night2x_status_remote_$SHA.sh
IP=$(host_ip "$HOST")
if ! host_ssh "$HOST" "test -f $REMOTE"; then
  host_ssh "$HOST" "mkdir -p /root/night_ops" || { echo "$HOST unreachable or another machine"; exit 1; }
  scp -q -i "$HOME/.ssh/hetzner_g_measure" -o BatchMode=yes "$REMOTE_SRC" "root@$IP:$REMOTE"
fi
host_ssh "$HOST" "bash $REMOTE $HOST"
