#!/usr/bin/env python
"""Ends Windows processes together with everything they started, from one listing taken before the first of them ends.

    python tools/windows_tree.py PID [PID ...]

`taskkill /T` walks the tree while it kills. A run's processes hang together by more than parent links: when the process
that writes a run's log ends first, the computing process dies of its closed pipe before its own children were listed,
and they stay. So the whole set is fixed first, from one snapshot, and then ended in one call.

A process counts as a child only when it was created after its parent: Windows gives the number of an ended process to
a new one, and a parent link to such a number names a stranger.
"""
import subprocess
import sys
from dataclasses import dataclass

LISTING = ("Get-CimInstance Win32_Process | ForEach-Object { "
           '"$($_.ProcessId) $($_.ParentProcessId) $(if ($_.CreationDate) { $_.CreationDate.Ticks } else { 0 })" }')


@dataclass(frozen=True)
class Process:
    pid: int
    parent: int
    created: int      # .NET ticks; 0 where Windows gives no creation time (its own system processes)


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


def tree_of(roots: list[int], processes: dict[int, Process]) -> set[int]:
    """The roots that are running and everything they started, directly or through processes they started."""
    children: dict[int, list[Process]] = {}
    for process in processes.values():
        children.setdefault(process.parent, []).append(process)
    found: set[int] = set()
    waiting = [pid for pid in roots if pid in processes]
    while waiting:
        pid = waiting.pop()
        if pid in found:
            continue
        found.add(pid)
        waiting += [child.pid for child in children.get(pid, []) if child.pid != pid and child.created >= processes[pid].created]
    return found


def snapshot() -> dict[int, Process]:
    """Every process of this machine, read once."""
    done = subprocess.run(["powershell", "-NoProfile", "-Command", LISTING], capture_output=True, text=True, check=False)
    if done.returncode != 0:
        raise SystemExit(f"windows_tree: the process listing failed: {done.stderr.strip()}")
    return parse_listing(done.stdout)


def end(pids: set[int]) -> None:
    """Ends the processes in one call; one that has gone in the meantime is no error."""
    if pids:
        arguments = [part for pid in sorted(pids) for part in ("/PID", str(pid))]
        subprocess.run(["taskkill", "/F", *arguments], capture_output=True, check=False)


def main(argv: list[str]) -> int:
    if not argv or not all(argument.isdigit() for argument in argv):
        raise SystemExit("usage: windows_tree.py PID [PID ...]")
    if sys.platform != "win32":
        raise SystemExit("windows_tree: this ends Windows processes; a server's run is ended through its process group")
    pids = tree_of([int(argument) for argument in argv], snapshot())
    end(pids)
    print(f"tree_ended={len(pids)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
