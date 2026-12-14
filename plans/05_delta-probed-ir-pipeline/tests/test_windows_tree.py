"""tools/windows_tree.py: which processes belong to a tree, and that a real tree ends whole."""
import subprocess
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import windows_tree as W


def table(*rows: tuple[int, int, int]) -> dict[int, W.Process]:
    return {pid: W.Process(pid, parent, created) for pid, parent, created in rows}


def test_the_tree_holds_children_and_their_children_and_no_neighbour():
    processes = table((10, 1, 100), (11, 10, 110), (12, 11, 120), (13, 10, 130), (20, 1, 100), (21, 20, 110))
    assert {p.pid for p in W.tree_of({processes[10]}, processes)} == {10, 11, 12, 13}
    assert {p.pid for p in W.tree_of({processes[11], processes[20]}, processes)} == {11, 12, 20, 21}


def test_a_reused_number_is_no_child_and_no_root():
    processes = table((10, 1, 500), (11, 10, 100), (12, 10, 600))      # 11 is older than 10: 10's number was given out again
    assert {p.pid for p in W.tree_of({processes[10]}, processes)} == {10, 12}
    assert W.tree_of({W.Process(10, 1, 400)}, processes) == set()      # the root that was ended; its number now names another
    assert W.tree_of(set(), processes) == set()


def test_a_root_is_a_running_process_older_than_the_tool():
    processes = table((10, 1, 100), (11, 1, 900), (50, 1, 500))        # 50 is the tool; 11 got its number after the tool started
    assert W.roots_of([10, 11, 99], processes, own_pid=50) == {processes[10]}


@pytest.mark.parametrize("pids, own, words", [([0, 10], 50, "system process"), ([4], 50, "system process"), ([10], 51, "own process")])
def test_a_system_process_or_a_listing_without_the_tool_is_refused(pids, own, words):
    with pytest.raises(ValueError, match=words):
        W.roots_of(pids, table((0, 0, 0), (4, 0, 0), (10, 1, 100), (50, 1, 500)), own_pid=own)


def test_the_listing_is_read_and_a_strange_line_stops_it():
    assert W.parse_listing("10 1 100\r\n\r\n11 10 0\r\n") == table((10, 1, 100), (11, 10, 0))
    with pytest.raises(ValueError, match="not a line of the process listing"):
        W.parse_listing("10 1 100\nGet-CimInstance : Access denied\n")


@pytest.mark.parametrize("arguments", [[], ["12", "x"], ["-3"]])
def test_the_command_line_takes_process_numbers_only(arguments):
    with pytest.raises(SystemExit, match="usage"):
        W.main(arguments)


def scripted(monkeypatch, listings: list[dict[int, W.Process]]) -> list[set[int]]:
    """Runs end_tree on prepared listings; returns the pids of each kill call."""
    killed: list[set[int]] = []
    remaining = iter(listings)
    monkeypatch.setattr(W, "snapshot", lambda: next(remaining))
    monkeypatch.setattr(W, "end", lambda processes: killed.append({p.pid for p in processes}))
    monkeypatch.setattr(W.os, "getpid", lambda: 50)
    return killed


def test_a_child_started_during_the_first_listing_is_ended_in_the_next_round(monkeypatch):
    tool = (50, 1, 500)
    killed = scripted(monkeypatch, [table((10, 1, 100), (11, 10, 110), tool), table((12, 11, 600), tool), table(tool)])
    ended, left = W.end_tree([10])
    assert killed == [{10, 11}, {12}] and ended == 3 and left == set()


def test_a_process_that_does_not_end_is_reported_and_the_exit_code_says_so(monkeypatch, capsys):
    stubborn = table((10, 1, 100), (11, 10, 110), (50, 1, 500))
    killed = scripted(monkeypatch, [stubborn] + [table((11, 10, 110), (50, 1, 500))] * W.ROUNDS)
    monkeypatch.setattr(W.sys, "platform", "win32")
    assert W.main(["10"]) == 1 and len(killed) == W.ROUNDS
    assert capsys.readouterr().out.splitlines() == ["tree_ended=1", "tree_left=1 11"]


def test_a_listing_that_cannot_be_used_is_said_and_ends_nothing(monkeypatch, capsys):
    killed = scripted(monkeypatch, [table((10, 1, 100))])              # the tool itself is missing from it
    monkeypatch.setattr(W.sys, "platform", "win32")
    assert W.main(["10"]) == 2 and killed == []
    assert capsys.readouterr().out.startswith("tree_error=this tool's own process")


CHILD = "import time\nwhile True: time.sleep(1)"
PARENT = f"import subprocess, sys, time\nchild = subprocess.Popen([sys.executable, '-c', {CHILD!r}])\nprint(child.pid, flush=True)\nwhile True: time.sleep(1)"


def _gone(pid: int) -> bool:
    for _ in range(40):
        if pid not in W.snapshot():
            return True
        time.sleep(0.25)
    return False


@pytest.mark.skipif(sys.platform != "win32", reason="Windows processes")
def test_a_real_tree_ends_whole_and_a_neighbour_stays():
    parent = subprocess.Popen([sys.executable, "-c", PARENT], stdout=subprocess.PIPE, text=True)
    neighbour = subprocess.Popen([sys.executable, "-c", CHILD])
    child = int(parent.stdout.readline())
    try:
        tool = subprocess.run([sys.executable, W.__file__, str(parent.pid)], capture_output=True, text=True, check=False)   # as the stop calls it
        assert (tool.returncode, tool.stdout.splitlines()) == (0, ["tree_ended=2", "tree_left=0"])
        parent.wait(timeout=10)
        assert _gone(child) and neighbour.poll() is None
    finally:
        for process in (parent, neighbour):
            process.kill()
        subprocess.run(["taskkill", "/F", "/PID", str(child)], capture_output=True, check=False)
