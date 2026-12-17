"""tools/windows_tree.py: which processes belong to a tree, and that a real tree ends whole."""
import subprocess
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import windows_tree as W

TOOL = (50, 1, 500)


def table(*rows: tuple[int, int, int]) -> dict[int, W.Process]:
    return {pid: W.Process(pid, parent, created) for pid, parent, created in rows}


def pids(processes: set[W.Process]) -> set[int]:
    return {process.pid for process in processes}


def test_the_tree_holds_children_and_their_children_and_no_neighbour():
    processes = table((10, 1, 100), (11, 10, 110), (12, 11, 120), (13, 10, 130), (20, 1, 100), (21, 20, 110))
    assert pids(W.tree_of({processes[10]}, processes)) == {10, 11, 12, 13}
    assert pids(W.tree_of({processes[11], processes[20]}, processes)) == {11, 12, 20, 21}


def test_a_reused_number_is_no_child_and_no_root():
    processes = table((10, 1, 500), (11, 10, 100), (12, 10, 600))      # 11 is older than 10: 10's number was given out again
    assert pids(W.tree_of({processes[10]}, processes)) == {10, 12}
    assert W.tree_of({W.Process(10, 1, 400)}, processes) == set()      # the root that was ended; its number now names another
    assert W.tree_of(set(), processes) == set()


def test_a_root_is_a_running_process_older_than_the_tool_and_not_the_tool():
    processes = table((10, 1, 100), (11, 1, 900), TOOL)                # 11 got its number after the tool started
    named = [W.Named(10), W.Named(11), W.Named(99), W.Named(50)]
    assert W.roots_of(named, processes, own_pid=50) == {processes[10]}


def test_a_root_named_with_its_creation_time_is_that_process_or_nobody():
    processes = table((10, 1, 100), TOOL)
    assert W.roots_of([W.Named(10, 100)], processes, own_pid=50) == {processes[10]}
    assert W.roots_of([W.Named(10, 90)], processes, own_pid=50) == set()        # the number has gone to another since


@pytest.mark.parametrize("named, own, words", [([0, 10], 50, "system process"), ([4], 50, "system process"), ([10], 51, "own process")])
def test_a_system_process_or_a_listing_without_the_tool_is_refused(named, own, words):
    with pytest.raises(ValueError, match=words):
        W.roots_of([W.Named(pid) for pid in named], table((0, 0, 0), (4, 0, 0), (10, 1, 100), TOOL), own_pid=own)


def test_what_is_left_is_the_survivor_its_children_and_an_orphan_from_before_the_kill():
    parent, survivor = W.Process(10, 1, 100), W.Process(11, 10, 110)
    ended = {parent: 700, survivor: 700}
    processes = table((11, 10, 110), (12, 11, 800), (13, 10, 650), (14, 13, 900))
    assert pids(W.remaining(ended, processes)) == {11, 12, 13, 14}


def test_a_stranger_with_an_ended_number_keeps_its_children():
    ended = {W.Process(10, 1, 100): 700, W.Process(11, 10, 110): 700}
    reused = table((11, 1, 750), (300, 11, 760), (301, 300, 770))      # 11 is another process now, with its own family
    assert W.remaining(ended, reused) == set()
    after_the_kill = table((300, 11, 760))                             # nobody has 11, but 300 was created after 11 was ended
    assert W.remaining(ended, after_the_kill) == set()


def test_the_listing_is_read_and_a_strange_line_stops_it():
    assert W.parse_listing("10 1 100\r\n\r\n11 10 0\r\n") == table((10, 1, 100), (11, 10, 0))
    with pytest.raises(ValueError, match="not a line of the process listing"):
        W.parse_listing("10 1 100\nGet-CimInstance : Access denied\n")


def test_the_command_line_takes_numbers_with_or_without_a_creation_time():
    assert W.parse_arguments(["12", "13:638000"]) == [W.Named(12), W.Named(13, 638000)]


@pytest.mark.parametrize("arguments", [[], ["12", "x"], ["-3"], ["12:"], ["1:2:3"]])
def test_the_command_line_refuses_anything_else_with_the_code_of_an_error(arguments, capsys):
    assert W.main(arguments) == 2                                      # never 1: that is the caller's 'keep this list'
    assert capsys.readouterr().out == f"tree_error={W.USAGE}\n"


def test_the_clock_of_the_tool_is_the_clock_of_the_listing():
    if sys.platform != "win32":
        pytest.skip("Windows processes")
    before = W.utc_ticks()
    child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(20)"])
    try:
        created = W.snapshot()[child.pid].created
        assert before - 10_000_000 <= created <= W.utc_ticks()         # within a second of the process's own creation time
    finally:
        child.kill()
        child.wait()


def scripted(monkeypatch, listings: list[dict[int, W.Process]], now: int = 1000) -> list[list[int]]:
    """Runs end_tree on prepared listings; returns the pids of each kill call, in the order of the call."""
    killed: list[list[int]] = []
    left = iter(listings)
    monkeypatch.setattr(W, "snapshot", lambda: next(left))
    monkeypatch.setattr(W, "end", lambda processes: killed.append(sorted(p.pid for p in processes)))
    monkeypatch.setattr(W, "utc_ticks", lambda: now)
    monkeypatch.setattr(W.os, "getpid", lambda: 50)
    return killed


def test_a_child_started_during_the_first_listing_is_ended_in_the_next_round(monkeypatch):
    killed = scripted(monkeypatch, [table((10, 1, 100), (11, 10, 110), TOOL), table((12, 11, 600), TOOL), table(TOOL)])
    ended, left = W.end_tree([W.Named(10)])
    assert killed == [[10, 11], [12]] and ended == 3 and left == set()


def test_a_process_that_does_not_end_is_reported_with_its_creation_time_and_the_exit_code_says_so(monkeypatch, capsys):
    stubborn = table((10, 1, 100), (11, 10, 110), TOOL)
    killed = scripted(monkeypatch, [stubborn] + [table((11, 10, 110), TOOL)] * W.ROUNDS)
    monkeypatch.setattr(W.sys, "platform", "win32")
    assert W.main(["10"]) == 1 and len(killed) == W.ROUNDS
    assert capsys.readouterr().out.splitlines() == ["tree_ended=1", "tree_left=1 11:110"]


@pytest.mark.parametrize("failure, words", [(None, "this tool's own process"), (OSError("no powershell"), "no powershell")])
def test_a_listing_that_cannot_be_used_is_said_and_ends_nothing(monkeypatch, capsys, failure, words):
    killed = scripted(monkeypatch, [table((10, 1, 100))])              # the tool itself is missing from it
    if failure:
        monkeypatch.setattr(W, "snapshot", lambda: (_ for _ in ()).throw(failure))
    monkeypatch.setattr(W.sys, "platform", "win32")
    assert W.main(["10"]) == 2 and killed == []
    assert capsys.readouterr().out.startswith(f"tree_error={words}")


def test_the_oldest_process_is_named_first_to_windows(monkeypatch):
    calls = []
    monkeypatch.setattr(W.subprocess, "run", lambda command, **_: calls.append(command))
    W.end({W.Process(7, 9, 300), W.Process(9, 1, 100), W.Process(8, 9, 200)})
    assert calls == [["taskkill", "/F", "/PID", "9", "/PID", "8", "/PID", "7"]]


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
    child = None
    try:
        child = int(parent.stdout.readline())
        tool = subprocess.run([sys.executable, W.__file__, str(parent.pid)], capture_output=True, text=True, check=False)   # as the stop calls it
        assert (tool.returncode, tool.stdout.splitlines()) == (0, ["tree_ended=2", "tree_left=0"])
        parent.wait(timeout=10)
        assert _gone(child) and neighbour.poll() is None
    finally:
        for process in (parent, neighbour):
            process.kill()
            process.wait()
        if child is not None:
            subprocess.run(["taskkill", "/F", "/PID", str(child)], capture_output=True, check=False)
