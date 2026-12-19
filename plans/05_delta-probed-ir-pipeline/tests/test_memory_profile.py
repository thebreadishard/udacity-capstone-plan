"""probes/memory_profile.py: the parsing, the refusals before a start, and sampled runs where /proc exists."""
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

from conftest import SHELL_HANG_GUARD_S

PROBES = Path(__file__).resolve().parents[1] / "probes"
sys.path.insert(0, str(PROBES))
import memory_profile as MP  # noqa: E402  the probes folder is put on the path just above

STATUS = "Name:\tpython\nState:\tR (running)\nVmPeak:\t  900 kB\nVmHWM:\t  11524932 kB\nVmRSS:\t  11093012 kB\nThreads:\t22\n"
LINUX = pytest.mark.skipif(not Path("/proc/self/status").exists(), reason="needs Linux /proc")
HOLD_50_MB = "import time; block = bytearray(50_000_000); time.sleep(1.5)"


def rows_of(samples: Path) -> list[list[str]]:
    return [line.split("\t") for line in samples.read_text(encoding="utf-8").splitlines()[1:] if not line.startswith("#")]


def fake_proc(tmp_path: Path, tree: dict[int, list[int]] | None = None, status: dict[int, str] | None = None) -> Path:
    """A /proc with the files the tool looks at: self, and for each pid of `tree` its children list and status text."""
    proc = tmp_path / "proc"
    (proc / "self" / "task" / "1").mkdir(parents=True)
    (proc / "self" / "status").write_text(STATUS, encoding="ascii")
    (proc / "self" / "task" / "1" / "children").write_text("", encoding="ascii")
    for pid, children in (tree or {}).items():
        (proc / str(pid) / "task" / str(pid)).mkdir(parents=True)
        (proc / str(pid) / "task" / str(pid) / "children").write_text(" ".join(map(str, children)), encoding="ascii")
        if status and pid in status:
            (proc / str(pid) / "status").write_text(status[pid], encoding="ascii")
    return proc


def test_status_text_gives_rss_and_peak():
    assert MP.read_status_kb(STATUS) == (11093012, 11524932)


def test_a_process_without_memory_fields_reads_as_none():
    assert MP.read_status_kb("Name:\tpython\nState:\tZ (zombie)\n") is None


@pytest.mark.parametrize("text", ["VmRSS:\t  many kB\nVmHWM:\t 5 kB\n", "VmRSS:\nVmHWM:\t 5 kB\n", "VmRSS:\t 5 kB\n"])
def test_a_status_text_that_does_not_parse_is_an_error_not_an_ended_process(text):
    with pytest.raises(ValueError, match="status"):
        MP.read_status_kb(text)


@pytest.mark.parametrize(("returncode", "expected"), [(0, 0), (3, 3), (-9, 137), (-15, 143)])
def test_a_signal_ended_command_reads_as_a_shell_reports_it(returncode, expected):
    assert MP.shell_exit_code(returncode) == expected


def test_log_tail_reads_what_was_appended_and_waits_for_a_line_s_end(tmp_path):
    log = tmp_path / "pyscf.log"
    tail = MP.LogTail(log)
    assert tail.position() == (0, "")                       # no log yet
    log.write_bytes(b"cycle = 1\r\ncycle = 2\tdone\n\nhalf a li")
    assert tail.position() == (3, "cycle = 2 done")         # the unfinished line is not counted, the empty one is not 'last'
    with log.open("ab") as fh:
        fh.write(b"ne\n" + b"x" * 500 + b"\n")
    lines, last = tail.position()
    assert lines == 5
    assert last == "x" * MP.LAST_LINE_CHARS
    assert tail.position() == (5, last)                     # nothing appended: unchanged


def test_log_tail_joins_a_character_split_between_two_reads_and_starts_again_when_the_log_shrank(tmp_path):
    log = tmp_path / "pyscf.log"
    whole = "één\n".encode()
    log.write_bytes(whole[:1])
    tail = MP.LogTail(log)
    assert tail.position() == (0, "")
    log.write_bytes(whole + b"twee\ndrie\n")
    assert tail.position() == (3, "drie")
    log.write_bytes(b"new\n")
    assert tail.position() == (1, "new")


def test_log_tail_reads_a_large_log_in_pieces_and_keeps_little_of_an_endless_line(tmp_path, monkeypatch):
    monkeypatch.setattr(MP, "LOG_CHUNK_BYTES", 7)
    monkeypatch.setattr(MP, "PARTIAL_KEPT_BYTES", 12)       # longer than the lines here, shorter than the endless one
    log = tmp_path / "pyscf.log"
    log.write_bytes(b"first line\nsecond line\n" + b"=" * 40)
    tail = MP.LogTail(log)
    assert tail.position() == (2, "second line")
    assert len(tail._partial) == 12                         # the bound itself is what is tested


def test_an_unreadable_log_keeps_the_memory_columns_and_says_so_once(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(MP, "PROC", fake_proc(tmp_path, {7: []}, {7: STATUS}))
    tail = MP.LogTail(tmp_path)                             # a directory: opening it fails
    first, second = MP.sample_row(1.0, 7, tail), MP.sample_row(2.0, 7, tail)
    assert first.split("\t")[:5] == ["1.0", "11093012", "11524932", "1", "-1"]
    assert first.split("\t")[5].startswith("log unreadable: ")
    assert second.split("\t")[4] == "-1"
    assert capsys.readouterr().err.count("the log cannot be read") == 1


def test_process_tree_lists_the_root_first_and_survives_a_child_that_is_gone(tmp_path, monkeypatch):
    monkeypatch.setattr(MP, "PROC", fake_proc(tmp_path, {10: [11, 12], 11: [13], 13: []}))   # 12 has no folder: it ended
    assert MP.process_tree(10) == [10, 11, 12, 13]


def test_sample_row_sums_the_tree_and_skips_what_has_no_memory(tmp_path, monkeypatch):
    zombie = "Name:\tsh\nState:\tZ (zombie)\n"
    small = "VmHWM:\t 300 kB\nVmRSS:\t 200 kB\n"
    monkeypatch.setattr(MP, "PROC", fake_proc(tmp_path, {10: [11, 12, 13], 11: [], 12: []}, {10: small, 11: STATUS, 12: zombie}))
    log = tmp_path / "l"
    log.write_text("E(CCSD) = -1\n", encoding="utf-8")
    row = MP.sample_row(12.44, 10, MP.LogTail(log))
    assert row == "12.4\t11093212\t11524932\t2\t1\tE(CCSD) = -1\n"
    assert row.count("\t") == MP.HEADER.count("\t")
    assert MP.sample_row(3.0, 12, MP.LogTail(log)) == "# 3.0 s: no process of the command's tree has memory to report\n"


class _Broken:
    def write(self, _text: str) -> None:
        raise OSError(28, "No space left on device")

    def flush(self) -> None:
        raise OSError(28, "No space left on device")

    def close(self) -> None:
        raise OSError(28, "No space left on device")


def test_a_write_that_fails_is_reported_and_does_not_raise(capsys):
    MP._write(_Broken(), "a row\n")
    assert "could not be written" in capsys.readouterr().err


def test_a_samples_file_that_fails_on_closing_is_reported_and_does_not_raise(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(Path, "open", lambda *_args, **_kwargs: _Broken())
    with MP._samples_file(tmp_path / "s.tsv") as out:
        MP._write(out, "a row\n")
    monkeypatch.undo()
    assert "could not be closed cleanly" in capsys.readouterr().err


def test_a_signal_without_a_name_still_reads(tmp_path):
    assert MP.signal_name(signal.SIGTERM) == "SIGTERM"
    assert MP.signal_name(35) == "signal 35"
    assert MP.shell_exit_code(-35) == 163


@pytest.mark.parametrize("extra", [[], ["--interval", "0", "--", "true"], ["--interval", "-1", "--", "true"],
                                   ["--interval", "nan", "--", "true"], ["--interval", "inf", "--", "true"],
                                   ["--sam", "x", "--", "true"]])
def test_main_refuses_bad_arguments_before_anything_runs(tmp_path, extra):
    base = [] if "--sam" in extra else ["--samples", str(tmp_path / "s.tsv")]
    with pytest.raises(SystemExit) as refusal:
        MP.main([*base, "--log", str(tmp_path / "l"), *extra])
    assert refusal.value.code == 2
    assert not (tmp_path / "s.tsv").exists()


def test_refused_without_linux_proc_and_without_children_lists(tmp_path, monkeypatch, capsys):
    args = ["--samples", str(tmp_path / "s.tsv"), "--log", str(tmp_path / "l"), "--", "true"]
    monkeypatch.setattr(MP, "PROC", tmp_path / "no_proc")
    assert MP.main(args) == 2
    assert "Linux only" in capsys.readouterr().err
    proc = fake_proc(tmp_path)
    (proc / "self" / "task" / "1" / "children").unlink()
    monkeypatch.setattr(MP, "PROC", proc)
    assert MP.main(args) == 2
    assert "CONFIG_PROC_CHILDREN" in capsys.readouterr().err
    assert not (tmp_path / "s.tsv").exists()


def test_an_existing_samples_file_is_kept_and_the_run_refused(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(MP, "PROC", fake_proc(tmp_path))
    samples = tmp_path / "s.tsv"
    samples.write_text("an earlier run's rows\n", encoding="utf-8")
    assert MP.main(["--samples", str(samples), "--log", str(tmp_path / "l"), "--", "true"]) == 2
    assert "exists" in capsys.readouterr().err
    assert samples.read_text(encoding="utf-8") == "an earlier run's rows\n"


def test_a_log_path_that_is_a_directory_and_a_samples_path_that_cannot_be_made_are_refused(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(MP, "PROC", fake_proc(tmp_path))
    assert MP.main(["--samples", str(tmp_path / "s.tsv"), "--log", str(tmp_path), "--", "true"]) == 2
    assert "is a directory" in capsys.readouterr().err
    blocker = tmp_path / "a_file"
    blocker.write_text("", encoding="utf-8")
    assert MP.main(["--samples", str(blocker / "s.tsv"), "--log", str(tmp_path / "l"), "--", "true"]) == 2
    assert "cannot be created" in capsys.readouterr().err
    assert not (tmp_path / "s.tsv").exists()


@LINUX
def test_a_command_that_does_not_start_gives_127_and_leaves_no_file_in_the_way(tmp_path, capsys):
    samples = tmp_path / "s.tsv"
    assert MP.main(["--samples", str(samples), "--log", str(tmp_path / "l"), "--", str(tmp_path / "no_such_program")]) == 127
    assert "did not start" in capsys.readouterr().err
    assert not samples.exists()


@LINUX
def test_a_sampled_run_keeps_its_rows_and_its_exit_code(tmp_path):
    log = tmp_path / "run.log"
    log.write_text("stage one\n", encoding="utf-8")
    samples = tmp_path / "deep" / "memory.tsv"
    code = MP.main(["--samples", str(samples), "--log", str(log), "--interval", "0.2", "--",
                    sys.executable, "-c", HOLD_50_MB + "; raise SystemExit(3)"])
    text = samples.read_text(encoding="utf-8")
    rows = rows_of(samples)
    assert code == 3
    assert text.startswith(MP.HEADER)
    assert max(int(row[1]) for row in rows) > 50_000        # the command's own 50 MB, in kB
    assert rows[-1][3:] == ["1", "1", "stage one"]
    assert text.splitlines()[-1].startswith("# exit code 3 after ")
    assert text.splitlines()[-1].endswith(f", {len(rows)} rows")


@LINUX
def test_a_sample_that_fails_is_a_comment_line_and_the_exit_code_survives(tmp_path, monkeypatch, capsys):
    def broken(*_args):
        raise KeyError("a fault in the sampler")

    monkeypatch.setattr(MP, "sample_row", broken)
    samples = tmp_path / "memory.tsv"
    code = MP.main(["--samples", str(samples), "--log", str(tmp_path / "l"), "--interval", "0.1", "--",
                    sys.executable, "-c", "import time; time.sleep(0.4); raise SystemExit(5)"])
    text = samples.read_text(encoding="utf-8")
    assert code == 5
    assert "s: sample failed: KeyError('a fault in the sampler')" in text
    assert text.splitlines()[-1].endswith(", 0 rows")
    assert "no memory row was written" in capsys.readouterr().err


@LINUX
def test_a_launcher_in_between_does_not_hide_the_command_s_memory(tmp_path):
    samples = tmp_path / "memory.tsv"
    code = MP.main(["--samples", str(samples), "--log", str(tmp_path / "none.log"), "--interval", "0.2", "--",
                    "bash", "-c", f"{sys.executable} -c '{HOLD_50_MB}'; true"])
    rows = rows_of(samples)
    assert code == 0
    assert max(int(row[1]) for row in rows) > 50_000
    assert max(int(row[3]) for row in rows) == 2            # bash and python
    assert rows[-1][4:] == ["0", ""]                        # a log that never appears


@LINUX
def test_a_command_killed_by_a_signal_reads_137_and_keeps_its_rows(tmp_path):
    samples = tmp_path / "memory.tsv"
    code = MP.main(["--samples", str(samples), "--log", str(tmp_path / "l"), "--interval", "0.2", "--",
                    sys.executable, "-c", "import os, signal, time; time.sleep(0.6); os.kill(os.getpid(), signal.SIGKILL)"])
    assert code == 137
    assert rows_of(samples)
    assert "# exit code 137 (ended by SIGKILL) after " in samples.read_text(encoding="utf-8")


@LINUX
@pytest.mark.parametrize(("signal_name", "launcher"), [("SIGTERM", False), ("SIGHUP", False), ("SIGINT", False), ("SIGTERM", True)])
def test_a_signal_to_the_wrapper_reaches_the_command_also_behind_a_launcher(tmp_path, signal_name, launcher):
    samples, pid_file = tmp_path / "memory.tsv", tmp_path / "child.pid"
    child = f'import os, signal, time; signal.signal(signal.SIGINT, signal.SIG_DFL); open("{pid_file}", "w").write(str(os.getpid())); time.sleep(60)'
    command = ["bash", "-c", f"{sys.executable} -c '{child}'; true"] if launcher else [sys.executable, "-c", child]
    number = getattr(signal, signal_name)
    wrapper = subprocess.Popen([sys.executable, str(PROBES / "memory_profile.py"), "--samples", str(samples), "--log",
                                str(tmp_path / "l"), "--interval", "0.2", "--", *command])
    try:
        deadline = time.monotonic() + 20
        while not (pid_file.exists() and pid_file.read_text()) and time.monotonic() < deadline:
            time.sleep(0.1)
        assert pid_file.exists() and pid_file.read_text(), "the command never started"
        child_pid = int(pid_file.read_text())
        wrapper.send_signal(number)
        assert wrapper.wait(timeout=SHELL_HANG_GUARD_S) == 128 + number
        gone_by = time.monotonic() + 5
        while Path(f"/proc/{child_pid}").exists() and time.monotonic() < gone_by:
            time.sleep(0.05)
        assert not Path(f"/proc/{child_pid}").exists()      # the calculation did not outlive its wrapper
    finally:
        wrapper.kill()
        wrapper.wait()
    assert rows_of(samples)
    assert f"# exit code {128 + number} (ended by {signal_name}) after " in samples.read_text(encoding="utf-8")
