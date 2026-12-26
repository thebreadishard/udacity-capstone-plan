"""tools/run_test_suites.py (11 Oct 2026): parsing pytest's closing line, the verdict rule, the pyscf file discovery and the state.sh line;
the runner's refusal row and its timeout path (the latter runs a small python stand-in for a suite)."""
import datetime
import os
import sys
from pathlib import Path

PLAN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLAN / "tools"))
from run_test_suites import MAX_ERROR_LINES, counts, error_lines, failures, pyscf_tests, summary, verdict  # noqa: E402


def test_counts_read_the_closing_line():
    assert counts("3 failed, 327 passed, 7 skipped, 1 deselected, 4 warnings in 118.42s") == {
        "failed": 3, "passed": 327, "skipped": 7, "deselected": 1}
    assert counts("26 skipped, 9 deselected, 5 errors in 14.48s")["error"] == 5
    assert counts("timeout after 1800 s") == {}


def test_failures_keep_the_names_from_the_short_summary():
    text = "..F.E\n=== short test summary info ===\nFAILED tests/a.py::t_one - AssertionError: x\nERROR tests/b.py::t_two\n" \
           "1 failed, 3 passed, 1 error in 2.0s"
    assert failures(text) == ["FAILED tests/a.py::t_one - AssertionError: x", "ERROR tests/b.py::t_two"]
    assert failures("5 passed in 1.0s") == []
    assert len(failures("\n".join(f"FAILED t{i}" for i in range(30)))) == 20


def test_error_lines_keep_the_reason_of_a_failure():
    text = ("____ test_x ____\n    def test_x():\n>       assert f() == 2\nE       assert 1 == 2\nE        +  where 1 = f()\n"
            "tests/a.py:3: AssertionError\nFAILED tests/a.py::test_x - assert 1 == 2\n1 failed in 0.1s\n")
    assert error_lines(text) == ["E       assert 1 == 2", "E        +  where 1 = f()"]
    assert len(error_lines("E x\n" * 100)) == MAX_ERROR_LINES


def test_a_pass_needs_exit_zero_and_a_passed_test():
    assert verdict(0, {"passed": 4}) == "pass"
    assert verdict(1, {"passed": 4, "failed": 1}) == "FAIL"
    assert verdict(5, {}) == "FAIL"                              # nothing collected
    assert verdict(0, {"skipped": 3}) == "FAIL"                  # everything skipped is not a check


def test_pyscf_tests_are_found_by_their_importorskip(tmp_path):
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_a.py").write_text('pytest.importorskip("pyscf")\n', encoding="utf-8")
    (tmp_path / "tests" / "test_b.py").write_text("import numpy\n", encoding="utf-8")
    assert pyscf_tests(str(tmp_path)) == ["tests/test_a.py"]
    assert "tests/test_apt_route_c.py" in pyscf_tests()


def test_a_file_that_only_writes_the_call_as_text_is_not_a_pyscf_test(tmp_path):
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_writer.py").write_text("LINE = 'pytest.importorskip(\"pyscf\")'\n", encoding="utf-8")
    (tmp_path / "tests" / "test_comment.py").write_text('# pytest.importorskip("pyscf")\n', encoding="utf-8")
    (tmp_path / "tests" / "test_other.py").write_text('import pytest\npytest.importorskip("psi4")\n', encoding="utf-8")
    (tmp_path / "tests" / "test_kept.py").write_text('import pytest\npyscf = pytest.importorskip("pyscf")\n', encoding="utf-8")
    (tmp_path / "tests" / "test_fixture.py").write_text(
        'import pytest\n\n\ndef test_x():\n    pytest.importorskip("pyscf")\n', encoding="utf-8")
    (tmp_path / "tests" / "conftest.py").write_text('import pytest\npytest.importorskip("pyscf")\n', encoding="utf-8")
    (tmp_path / "tests" / "test_bare.py").write_text('from pytest import importorskip\nimportorskip("pyscf")\n', encoding="utf-8")
    assert pyscf_tests(str(tmp_path)) == ["tests/test_bare.py", "tests/test_fixture.py", "tests/test_kept.py"]
    assert "tests/test_run_test_suites.py" not in pyscf_tests()   # this file writes the line into a fixture file (TASKS 479)


def test_a_test_file_that_does_not_parse_goes_to_pytest_and_does_not_stop_the_night(tmp_path):
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_broken.py").write_text("def test_x(:\n    pass\n", encoding="utf-8")
    (tmp_path / "tests" / "test_plain.py").write_text("import numpy\n", encoding="utf-8")
    assert pyscf_tests(str(tmp_path)) == ["tests/test_broken.py"]


def test_summary_flags_failures_and_a_stale_result():
    now = datetime.datetime(2026, 10, 12, 4, 0)
    rows = [dict(suite="module 08", verdict="pass", counts={"passed": 11}), dict(suite="module 07", verdict="FAIL", counts={"passed": 28, "failed": 1})]
    line = summary(dict(finished="2026-10-12T03:34:00", suites=rows), now)
    assert "1/2 pass, 39 tests" in line and "FAILED: module 07" in line and "STALE" not in line
    assert "STALE" in summary(dict(finished="2026-10-09T03:34:00", suites=rows[:1]), now)
    assert "never run" in summary(None)


def test_git_unix_tools_go_first_on_the_suites_path(tmp_path):
    from run_test_suites import suite_env
    root = tmp_path / "Git"
    for sub in ("usr/bin", "mingw64/bin", "cmd"):
        (root / sub).mkdir(parents=True)
    (root / "usr" / "bin" / "bash.exe").write_text("", encoding="utf-8")
    (root / "cmd" / "git.exe").write_text("", encoding="utf-8")
    system_dir = str(tmp_path / "System32")                      # a separator-free stand-in for C:\\Windows\\System32 on any platform
    env = suite_env({"PATH": system_dir}, str(root / "cmd" / "git.exe"))
    parts = env["PATH"].split(os.pathsep)
    assert parts[:2] == [str((root / "usr" / "bin").resolve()), str((root / "mingw64" / "bin").resolve())]
    assert parts[-1] == system_dir and env["COLUMNS"] == "400"


def test_without_git_for_windows_the_path_is_unchanged(tmp_path):
    from run_test_suites import suite_env
    assert suite_env({"PATH": "/usr/bin"}, None)["PATH"] == "/usr/bin"
    (tmp_path / "git").write_text("", encoding="utf-8")
    assert suite_env({"PATH": "/usr/bin"}, str(tmp_path / "git"))["PATH"] == "/usr/bin"


def test_the_xdist_check_asks_the_suites_own_interpreter():
    """The plan 05 suite runs on pytest-xdist workers; an interpreter without it is reported by name, not as pytest's usage error."""
    import importlib.util

    from run_test_suites import xdist_missing

    assert (xdist_missing(sys.executable) is None) is (importlib.util.find_spec("xdist") is not None)
    assert xdist_missing(str(Path(sys.executable).with_name("no_such_python.exe"))).startswith("could not start:")


def test_a_suite_that_cannot_use_xdist_is_a_failed_row_and_is_not_run(monkeypatch):
    """The refusal row: the suite is not started, its rc is -1, the reason is its tail and its verdict FAIL."""
    import run_test_suites as R

    started = []
    monkeypatch.setattr(R, "SUITES", [("plan 05", "py", ".", ["tests", "-n", "4"], None)])
    monkeypatch.setattr(R, "xdist_missing", lambda py: "pytest-xdist is not installed in py")
    monkeypatch.setattr(R, "pyscf_tests", list)
    monkeypatch.setattr(R, "run", lambda cmd, *a, **k: (started.append(cmd[0]), (0, "1 passed in 1s", 1))[1])
    rows = R.run_all()
    assert started == ["wsl.exe"]
    assert rows[0]["rc"] == -1 and rows[0]["tail"] == ["pytest-xdist is not installed in py"] and rows[0]["verdict"] == "FAIL"


def test_a_suite_past_its_limit_comes_back_although_a_grandchild_holds_its_output(tmp_path, monkeypatch):
    """TASKS 440: on a timeout the whole process tree is stopped and the output read from a file, so a child that inherited the output
    (an xdist worker, a bash grandchild) cannot keep the runner waiting; the output so far is kept, the timeout is its last line."""
    import subprocess
    import time

    import run_test_suites as R

    marker = tmp_path / "grandchild.pid"
    suite = tmp_path / "suite.py"
    suite.write_text(
        "import subprocess, sys, time\n"
        "print('collected 3 items', flush=True)\n"
        "g = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(45)'])\n"
        f"open({str(marker)!r}, 'w').write(str(g.pid))\n"
        "time.sleep(45)\n", encoding="utf-8")
    monkeypatch.setattr(R, "TIMEOUT_S", 3)
    t0 = time.monotonic()
    rc, text, _ = R.run([sys.executable, str(suite)], str(tmp_path), dict(R.os.environ), windows_idle=False)
    elapsed = time.monotonic() - t0
    assert elapsed < 30, f"the runner waited {elapsed:.0f} s for a child of the timed-out suite"
    assert rc == -1
    assert "collected 3 items" in text and text.strip().splitlines()[-1] == "timeout after 3 s"
    grandchild = int(marker.read_text())

    def alive() -> bool:
        if R.os.name == "nt":
            listed = subprocess.run(["tasklist", "/FI", f"PID eq {grandchild}"], capture_output=True, text=True, check=False).stdout
            return str(grandchild) in listed
        try:
            stat = Path(f"/proc/{grandchild}/stat").read_text()
        except FileNotFoundError:   # reaped
            return False
        return stat.split(") ")[-1][:1] != "Z"   # a zombie has ended; it waits only to be reaped

    gone_by = time.monotonic() + 10   # a kill takes effect asynchronously
    while alive() and time.monotonic() < gone_by:
        time.sleep(0.2)
    assert not alive(), "the grandchild outlived the timeout"


def test_a_suite_that_does_not_fit_the_laptop_budget_is_skipped_visibly(monkeypatch):
    """TASKS 441: the suite asks runspec's budget for its peak; without room it is not started, its row says why, and the night is not
    a failure — but the summary names it."""
    import run_test_suites as R
    import runspec

    started, asked = [], []
    monkeypatch.setattr(R, "SUITES", [("plan 05", "py", ".", ["tests"], 5.5), ("website export", "py", ".", ["tests"], None)])
    monkeypatch.setattr(runspec, "room_problems", lambda gb, name: asked.append((gb, name)) or ["memory: 5.5 GB + 9 GB = 14.5 GB > 13 GB"])
    monkeypatch.setattr(R, "pyscf_tests", list)
    monkeypatch.setattr(R, "run", lambda cmd, *a, **k: (started.append(cmd), (0, "1 passed in 1s", 1))[1])
    rows = R.run_all()
    assert asked == [(5.5, "nightly plan 05")]
    assert len(started) == 2                                     # website export and WSL; not plan 05
    assert rows[0]["verdict"] == R.SKIPPED and rows[0]["tail"] == ["not run: memory: 5.5 GB + 9 GB = 14.5 GB > 13 GB"]
    assert [r["verdict"] for r in rows[1:]] == ["pass", "pass"]
    line = summary({"finished": "2026-12-20T04:00:00", "suites": rows}, now=datetime.datetime(2026, 12, 20, 5))
    assert "2/3 pass" in line and "SKIPPED for memory: plan 05" in line and "FAILED" not in line


def test_a_suite_with_room_runs(monkeypatch):
    import run_test_suites as R
    import runspec

    started = []
    monkeypatch.setattr(R, "SUITES", [("plan 05", "py", ".", ["tests"], 5.5)])
    monkeypatch.setattr(runspec, "room_problems", lambda gb, name: [])
    monkeypatch.setattr(R, "pyscf_tests", list)
    monkeypatch.setattr(R, "run", lambda cmd, *a, **k: (started.append(cmd[0]), (0, "1 passed in 1s", 1))[1])
    rows = R.run_all()
    assert started == ["py", "wsl.exe"] and rows[0]["verdict"] == "pass"


def test_a_failing_budget_question_is_a_failed_row_and_the_night_goes_on(monkeypatch):
    import run_test_suites as R
    import runspec

    def broken(gb, name):
        raise ValueError("damaged state file")

    started = []
    monkeypatch.setattr(R, "SUITES", [("plan 05", "py", ".", ["tests"], 5.5), ("website export", "py", ".", ["tests"], None)])
    monkeypatch.setattr(runspec, "room_problems", broken)
    monkeypatch.setattr(R, "pyscf_tests", list)
    monkeypatch.setattr(R, "run", lambda cmd, *a, **k: (started.append(cmd[0]), (0, "1 passed in 1s", 1))[1])
    rows = R.run_all()
    assert rows[0]["verdict"] == "FAIL" and rows[0]["tail"] == ["budget check failed: ValueError: damaged state file"]
    assert started == ["py", "wsl.exe"]


def test_a_skipped_night_exits_zero_and_writes_its_record(tmp_path, monkeypatch):
    import json

    import run_test_suites as R

    rows = [dict(suite="plan 05", rc=None, seconds=0, counts={}, tail=["not run: memory"], failures=[], errors=[], verdict=R.SKIPPED),
            dict(suite="website export", rc=0, seconds=1, counts={"passed": 1}, tail=["1 passed"], failures=[], errors=[], verdict="pass")]
    monkeypatch.setattr(R, "run_all", lambda: rows)
    monkeypatch.setattr(R, "STATE", str(tmp_path / "test_suites.json"))
    monkeypatch.setattr(sys, "argv", ["run_test_suites.py"])
    assert R.main() == 0
    assert json.loads((tmp_path / "test_suites.json").read_text(encoding="utf-8"))["suites"][0]["verdict"] == R.SKIPPED


def test_the_plan_05_suite_asks_for_its_measured_memory():
    import run_test_suites as R

    assert {name: peak for name, *_, peak in R.SUITES} == {"plan 05": R.PLAN05_PEAK_GB, "website export": None}
