#!/usr/bin/env python
"""Ends Windows processes together with everything they started, and says what it could not end.

    python tools/windows_tree.py PID[:CREATED] [...]    prints tree_ended=<n> and tree_left=<n> [PID:CREATED ...]
                                                        exit 0: nothing left · 1: something left · 2: tree_error=<why it could not work>

`taskkill /T` walks the tree while it kills. A run's processes hang together by more than parent links: when the process
that writes a run's log ends first, the computing process dies of its closed pipe before its own children were listed,
and they stay. So the whole set is fixed first, from one snapshot, and ended in one call; then the listing is read again,
because a process can start a child while the first listing is taken.

Windows gives the number of an ended process to a new one, so a number alone names nobody for long:
- a process counts as a child only when it was created after its parent;
- a root counts only when it existed before this tool started, and a root named with its creation time (as tree_left
  prints it, for a later call) only when that is still its creation time;
- a child found under a parent that has gone counts only when it was created before that parent was ended, and while
  nobody else has the parent's number.
"""
import os
import subprocess
import sys
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

# UTC ticks: local ticks step back at the autumn clock change, and a child would look older than its parent.
LISTING = ("Get-CimInstance Win32_Process | ForEach-Object { "
           '"$($_.ProcessId) $($_.ParentProcessId) $(if ($_.CreationDate) { $_.CreationDate.ToUniversalTime().Ticks } else { 0 })" }')
SYSTEM_PIDS = frozenset({0, 4})     # Idle and System: every process descends from them
ROUNDS = 5
USAGE = "usage: windows_tree.py PID[:CREATED] [...]"
TICK_ZERO = datetime(1, 1, 1, tzinfo=UTC)


@dataclass(frozen=True)
class Process:
    pid: int
    parent: int
    created: int      # .NET ticks, UTC; 0 where Windows gives no creation time (its own system processes)


@dataclass(frozen=True)
class Named:
    """A root as the caller names it: the creation time is known when an earlier call of this tool printed it."""
    pid: int
    created: int | None = None


def utc_ticks() -> int:
    """Now, on the clock and in the unit of Process.created."""
    return (datetime.now(UTC) - TICK_ZERO) // timedelta(microseconds=1) * 10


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


def remaining(ended: dict[Process, int], processes: dict[int, Process]) -> set[Process]:
    """What is left of processes that were told to end (each with the time of that call): those that still run with what they
    started, and what one of them started before it went."""
    by_pid = {process.pid: process for process in ended}
    orphans = set()
    for child in processes.values():
        parent = by_pid.get(child.parent)
        # A parent that still runs is walked by tree_of. Under a number that a stranger holds now nothing is taken, although a
        # real orphan can hide there: ending a stranger's child is the worse mistake.
        if parent is None or child in ended or parent.pid in processes:
            continue
        if parent.created <= child.created <= ended[parent]:
            orphans.add(child)
    return tree_of(set(ended) | orphans, processes)


def roots_of(named: list[Named], processes: dict[int, Process], own_pid: int) -> set[Process]:
    """The named processes that run, are not this tool, and are who the caller meant (see the module's rules on numbers)."""
    refused = SYSTEM_PIDS.intersection(name.pid for name in named)
    if refused:
        raise ValueError(f"a system process is no run's root: {sorted(refused)}")
    if own_pid not in processes:
        raise ValueError("this tool's own process is not in the listing; the listing cannot be trusted")
    started = processes[own_pid].created
    roots = set()
    for name in named:
        process = processes.get(name.pid)
        if process is None or process.pid == own_pid or process.created > started:
            continue
        if name.created is None or name.created == process.created:
            roots.add(process)
    return roots


def snapshot() -> dict[int, Process]:
    """Every process of this machine, read once."""
    done = subprocess.run(["powershell", "-NoProfile", "-Command", LISTING], capture_output=True, text=True, check=False)
    if done.returncode != 0:
        raise RuntimeError(f"the process listing failed: {done.stderr.strip()}")
    return parse_listing(done.stdout)


def end(processes: set[Process]) -> None:
    """Asks Windows to end the processes in one call, the oldest first: a queue script goes before the job it would follow up.
    taskkill's exit code is not read: it is 128 as soon as one of them had gone by itself, and the next listing is what says
    whether they ended."""
    arguments = [part for process in sorted(processes, key=lambda p: (p.created, p.pid)) for part in ("/PID", str(process.pid))]
    subprocess.run(["taskkill", "/F", *arguments], capture_output=True, check=False)


def end_tree(named: list[Named]) -> tuple[int, set[Process]]:
    """Ends the trees of the named processes; returns how many processes were ended and those that are left after ROUNDS listings."""
    listing = snapshot()
    ended: dict[Process, int] = {}
    left = tree_of(roots_of(named, listing, os.getpid()), listing)
    for _ in range(ROUNDS):
        if not left:
            break
        end(left)
        stamp = utc_ticks()
        ended.update((process, stamp) for process in left)
        left = remaining(ended, snapshot())
    return len(set(ended) - left), left


def parse_arguments(argv: list[str]) -> list[Named]:
    """PID or PID:CREATED per argument; anything else is refused with the usage."""
    named = []
    for argument in argv:
        fields = argument.split(":")
        if len(fields) > 2 or not all(field.isdigit() for field in fields):
            raise ValueError(USAGE)
        named.append(Named(*(int(field) for field in fields)))
    if not named:
        raise ValueError(USAGE)
    return named


def main(argv: list[str]) -> int:
    """The command line: 0 when the trees have gone, 1 when a process is left - and only then, the caller keeps the printed
    list for its next call - and 2 with tree_error= when this tool could not do its work."""
    try:
        named = parse_arguments(argv)
        if sys.platform != "win32":
            raise ValueError("this ends Windows processes; a server's run is ended through its process group")
        ended, left = end_tree(named)
    except (ValueError, RuntimeError, OSError) as error:
        print(f"tree_error={error}")
        return 2
    print(f"tree_ended={ended}")
    print(f"tree_left={len(left)}" + "".join(f" {p.pid}:{p.created}" for p in sorted(left, key=lambda p: p.pid)))
    return 1 if left else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
