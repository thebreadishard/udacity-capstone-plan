"""tools/windows_tree.py: which processes belong to a tree, and that a real tree ends whole."""
import subprocess
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import windows_tree as W


def processes(*rows: tuple[int, int, int]) -> dict[int, W.Process]:
    return {pid: W.Process(pid, parent, created) for pid, parent, created in rows}


def test_the_tree_holds_children_and_their_children_and_no_neighbour():
    table = processes((10, 1, 100), (11, 10, 110), (12, 11, 120), (13, 10, 130), (20, 1, 100), (21, 20, 110))
    assert W.tree_of([10], table) == {10, 11, 12, 13}
    assert W.tree_of([11, 20], table) == {11, 12, 20, 21}


def test_a_root_that_has_gone_and_a_reused_number_are_left_alone():
    table = processes((10, 1, 500), (11, 10, 100), (12, 10, 600))      # 11 is older than 10: 10's number was given out again
    assert W.tree_of([10], table) == {10, 12}
    assert W.tree_of([99], table) == set() and W.tree_of([], table) == set()


def test_a_process_that_names_itself_as_parent_ends_the_walk():
    assert W.tree_of([0], processes((0, 0, 0), (4, 0, 0))) == {0, 4}


def test_the_listing_is_read_and_a_strange_line_stops_it():
    assert W.parse_listing("10 1 100\r\n\r\n11 10 0\r\n") == processes((10, 1, 100), (11, 10, 0))
    with pytest.raises(ValueError, match="not a line of the process listing"):
        W.parse_listing("10 1 100\nGet-CimInstance : Access denied\n")


@pytest.mark.parametrize("arguments", [[], ["12", "x"], ["-3"]])
def test_the_command_line_takes_process_numbers_only(arguments):
    with pytest.raises(SystemExit, match="usage"):
        W.main(arguments)


CHILD = "import time\nwhile True: time.sleep(1)"
PARENT = f"import subprocess, sys, time\nchild = subprocess.Popen([sys.executable, '-c', {CHILD!r}])\nprint(child.pid, flush=True)\nwhile True: time.sleep(1)"


@pytest.mark.skipif(sys.platform != "win32", reason="Windows processes")
def test_a_real_tree_ends_whole_and_a_neighbour_stays(capsys):
    parent = subprocess.Popen([sys.executable, "-c", PARENT], stdout=subprocess.PIPE, text=True)
    neighbour = subprocess.Popen([sys.executable, "-c", CHILD])
    try:
        child = int(parent.stdout.readline())
        assert W.main([str(parent.pid)]) == 0
        assert capsys.readouterr().out.strip() == "tree_ended=2"
        parent.wait(timeout=10)
        for _ in range(40):
            if child not in W.snapshot():
                break
            time.sleep(0.25)
        assert child not in W.snapshot() and neighbour.poll() is None
    finally:
        for process in (parent, neighbour):
            process.kill()
