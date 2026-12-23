#!/usr/bin/env bash
# probes/wsl_capped.sh <cap_MB> -- command … (19 Oct 2026; after the out-of-memory of 19 Oct 00:46) — runs the command inside WSL in a
# systemd user scope with MemoryMax=<cap_MB> and no swap, so the kernel stops the whole process tree at the cap instead of letting it take
# memory from the other jobs. The cap is what a run spec's memory.peak_gb may cite: a bound that holds, where a measured peak may not.
# Exit 137 or 143 with a 'KILLED…' line that says which it was — over the cap, from outside, or not known — otherwise the command's own exit
# code. 143: after the kernel's OOM kill systemd stops the rest of the scope with SIGTERM (5-6 Nov 2026, TASKS 185: three kills read as WSL stops).
# Tested 19 Oct on WSL Ubuntu with systemd: 100 MB under a 300 MB cap passes, 600 MB is killed (exit 137).
#   bash probes/wsl_capped.sh 1536 -- bash probes/xtb_anharmonic.sh …
set -u
# no-set-e: the command's exit code is read and reported
CAP=${1:?cap in MB}; shift
[ "${1:-}" = "--" ] && shift
[ "$#" -gt 0 ] || { echo "wsl_capped.sh: no command"; exit 2; }
case "$CAP" in ''|*[!0-9]*) echo "wsl_capped.sh: cap '$CAP' is not a whole number of MB"; exit 2 ;; esac
command -v systemd-run > /dev/null || { echo "wsl_capped.sh: systemd-run missing - no cap, not run"; exit 2; }
# CAP_SCOPE=system (25 Oct 2026, the cations on the labels CCX53): a root run on a server uses a system scope — a user scope there belongs
# to the ssh session's user manager, which stops when the session ends; the default stays the WSL user scope.
case "${CAP_SCOPE:-user}" in
  user) MODE=(--user) ;;
  system) MODE=() ;;
  *) echo "wsl_capped.sh: CAP_SCOPE must be user or system, not '${CAP_SCOPE}'"; exit 2 ;;
esac
# The scope has a name of its own, so the kernel's out-of-memory line for it can be told from any other (22 Dec 2026, TASKS 464: 'over
# the cap, or stopped from outside' was read as a standby twice while the journal said memory). The three endings below are what
# tools/runspec.py reads: only the first, a kill the journal confirms, makes the resume task hold the run instead of relaunching it.
UNIT="capped-$$-$(date '+%s')"
START=$(date '+%s')
systemd-run "${MODE[@]}" --scope --quiet --unit "$UNIT" -p MemoryMax="${CAP}M" -p MemorySwapMax=0 "$@"
rc=$?
case "$rc" in
  137|143)
    for _ in 1 2 3; do   # the kernel's line can reach the journal a second after the exit (seen 25 Oct 2026, cation_oom_check.sh)
      kernel_log=$(journalctl -k --no-pager --since "@$START" 2> /dev/null) || { kernel_log=; unreadable=1; break; }
      echo "$kernel_log" | grep -q "oom_memcg=.*$UNIT" && break
      sleep 1
    done
    if [ -n "${unreadable:-}" ]; then
      echo "KILLED: exit $rc, over the cap of $CAP MB or stopped from outside — the kernel's journal could not be read to tell which"
    elif echo "$kernel_log" | grep -q "oom_memcg=.*$UNIT"; then
      echo "KILLED: over the cap of $CAP MB (the kernel's journal names the out-of-memory kill in scope $UNIT)"
    else
      echo "KILLED from outside (exit $rc): the kernel's journal has no out-of-memory kill in scope $UNIT, capped at $CAP MB"
    fi ;;
esac
exit "$rc"
