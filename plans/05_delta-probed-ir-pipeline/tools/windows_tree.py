#!/usr/bin/env python
"""Ends Windows processes together with everything they started, and says what it could not end.

    python tools/windows_tree.py PID [PID ...]      prints tree_ended=<n> and tree_left=<n>; exit 1 when something is left

`taskkill /T` walks the tree while it kills. A run's processes hang together by more than parent links: when the process
that writes a run's log ends first, the computing process dies of its closed pipe before its own children were listed,
and they stay. So the whole set is fixed first, from one snapshot, and ended in one call; then the listing is read again,
because a process can start a child while the first listing is taken.

Two guards against a number that Windows has given out again: a process counts as a child only when it was created
after its parent, and a root only when it existed before this tool started.
"""
import os
import subprocess
import sys
from dataclasses import dataclass

# UTC ticks: local ticks step back at the autumn clock change, and a child would look older than its parent.
LISTING = ("Get-CimInstance Win32_Process | ForEach-Object { "
           '"$($_.ProcessId) $($_.ParentProcessId) $(if ($_.CreationDate) { $_.CreationDate.ToUniversalTime().Ticks } else { 0 })" }')
SYSTEM_PIDS = frozenset({0, 4})     # Idle and System: every process descends from them
ROUNDS = 5


@dataclass(frozen=True)
class Process:
    pid: int
    parent: int
    created: int      # .NET ticks, UTC; 0 where Windows gives no creation time (its own system processes)


def parse_listing(text: str) -> dict[int, Process]:
    """The processes of a LISTING output, by pid; a line that is not three integers stops the reading."""
    processes = {}
    for line in text.splitlines():
        if not line.strip():
            continue
        fields = line.split()
        if len(fields) != 3 or not all(field.isdigit() for field in fields):
            raise ValueError(f"not a line of the process listing: {line!r}")
        pid, parent, created = (int(field) for field in fields)
        processes[pid] = Process(pid, parent, created)
    return processes


def tree_of(roots: set[Process], processes: dict[int, Process]) -> set[Process]:
    """The roots that are still the same running process, and everything they started, directly or through what they started."""
    children: dict[int, list[Process]] = {}
    for process in processes.values():
        children.setdefault(process.parent, []).append(process)
    found: set[Process] = set()
    waiting = [root for root in roots if processes.get(root.pid) == root]
    while waiting:
        process = waiting.pop()
        if process in found:
            continue
        found.add(process)
        waiting += [child for child in children.get(process.pid, []) if child.pid != process.pid and child.created >= process.created]
    return found


def remaining(ended: set[Process], processes: dict[int, Process]) -> set[Process]:
    """What is left of processes that were told to end: those that still run, and what they started while the listing before was
    read - also under a parent that has gone since."""
    by_pid = {process.pid: process for process in ended}
    orphans = {child for child in processes.values()
               if child.parent in by_pid and child not in ended and child.created >= by_pid[child.parent].created}
    return tree_of(ended | orphans, processes)


def roots_of(pids: list[int], processes: dict[int, Process], own_pid: int) -> set[Process]:
    """The named processes that run and are older than this tool: a number given out again since the caller read it is a stranger."""
    refused = SYSTEM_PIDS.intersection(pids)
    if refused:
        raise ValueError(f"a system process is no run's root: {sorted(refused)}")
    if own_pid not in processes:
        raise ValueError("this tool's own process is not in the listing; the listing cannot be trusted")
    started = processes[own_pid].created
    return {processes[pid] for pid in pids if pid in processes and processes[pid].created <= started}


def snapshot() -> dict[int, Process]:
    """Every process of this machine, read once."""
    done = subprocess.run(["powershell", "-NoProfile", "-Command", LISTING], capture_output=True, text=True, check=False)
    if done.returncode != 0:
        raise RuntimeError(f"the process listing failed: {done.stderr.strip()}")
    return parse_listing(done.stdout)


def end(processes: set[Process]) -> None:
    """Asks Windows to end the processes in one call. taskkill's exit code is not read: it is 128 as soon as one of them
    had gone by itself, and the next listing is what says whether they ended."""
    arguments = [part for process in sorted(processes, key=lambda p: p.pid) for part in ("/PID", str(process.pid))]
    subprocess.run(["taskkill", "/F", *arguments], capture_output=True, check=False)


def end_tree(pids: list[int]) -> tuple[int, set[Process]]:
    """Ends the trees of the named processes; returns how many processes were ended and those that are left after ROUNDS listings."""
    listing = snapshot()
    ended: set[Process] = set()
    left = tree_of(roots_of(pids, listing, os.getpid()), listing)
    for _ in range(ROUNDS):
        if not left:
            break
        end(left)
        ended |= left
        left = remaining(ended, snapshot())
    return len(ended - left), left


def main(argv: list[str]) -> int:
    """The command line: 0 when the trees have gone, 1 when a process is left, 2 when the listing cannot be used."""
    if not argv or not all(argument.isdigit() for argument in argv):
        raise SystemExit("usage: windows_tree.py PID [PID ...]")
    if sys.platform != "win32":
        raise SystemExit("windows_tree: this ends Windows processes; a server's run is ended through its process group")
    try:
        ended, left = end_tree([int(argument) for argument in argv])
    except (ValueError, RuntimeError) as error:
        print(f"tree_error={error}")
        return 2
    print(f"tree_ended={ended}")
    print(f"tree_left={len(left)}" + "".join(f" {process.pid}" for process in sorted(left, key=lambda p: p.pid)))
    return 1 if left else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
