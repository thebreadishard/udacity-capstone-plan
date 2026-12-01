"""Resident memory of one command against the lines of its log (TASKS 346, 1 Dec 2026).

    python probes/memory_profile.py --samples out/memory.tsv --log out/pyscf.log [--interval 5] -- command …

Starts the command, and every `--interval` seconds writes one row:
  seconds        since the start
  tree_rss_kb    VmRSS summed over the command and every process below it (/proc/<pid>/status; pages that forked workers share
                 are counted once per process)
  max_hwm_kb     the largest VmHWM among the processes alive at that moment — the peak of one process, not of the tree
  processes      how many processes that is
  log_lines      complete lines of the log (−1 when the log could not be read; the reason is then in the next column)
  last_log_line  its last non-empty line
The log's lines name the stage a calculation is in, so the rows say which stage holds the memory. Each row is flushed, so a run that
is killed keeps its rows; an allocation inside the last interval before a kill is not in them, and a memory cap also counts page
cache, which these columns do not. SIGTERM, SIGHUP and SIGINT are passed on to the command's whole tree. Linux only. Exits with
the command's exit code, 128 + N when signal N ended it; 127 when it did not start; 2 on a refusal before the start.
"""
from __future__ import annotations

import argparse
import contextlib
import math
import os
import signal
import subprocess
import sys
import time
from collections.abc import Iterator
from pathlib import Path
from typing import TextIO

LAST_LINE_CHARS = 100
HEADER = "seconds\ttree_rss_kb\tmax_hwm_kb\tprocesses\tlog_lines\tlast_log_line\n"
PROC = Path("/proc")
FORWARDED = (signal.SIGTERM, signal.SIGINT) + ((signal.SIGHUP,) if hasattr(signal, "SIGHUP") else ())
NOT_STARTED = 127
LOG_CHUNK_BYTES = 1 << 20      # the wrapper runs inside the command's memory cap: a large library log is read in pieces
PARTIAL_KEPT_BYTES = 4096      # of a line that has not ended yet (a progress bar never ends its line)


class NotStartedError(RuntimeError):
    """The command could not be started."""


def _say(message: str) -> None:
    print(f"memory_profile.py: {message}", file=sys.stderr, flush=True)


def read_status_kb(status_text: str) -> tuple[int, int] | None:
    """VmRSS and VmHWM in kB from the text of /proc/<pid>/status; None for a process that has no memory fields (a zombie, a kernel
    thread). A field that is there and does not parse is an error, not an ended process."""
    found: dict[str, int] = {}
    for line in status_text.splitlines():
        name, _, rest = line.partition(":")
        if name in ("VmRSS", "VmHWM"):
            fields = rest.split()
            if not fields or not fields[0].isdigit():
                raise ValueError(f"/proc status line not understood: {line!r}")
            found[name] = int(fields[0])
    if not found:
        return None
    if len(found) != 2:
        raise ValueError("/proc status holds only one of VmRSS and VmHWM")
    return found["VmRSS"], found["VmHWM"]


def shell_exit_code(returncode: int) -> int:
    """Popen's return code as a shell reports it: 128 + N for a command ended by signal N, so an OOM kill reads 137."""
    return 128 - returncode if returncode < 0 else returncode


def signal_name(number: int) -> str:
    """SIGTERM for 15; a real-time signal has no name in Python and reads 'signal 35'."""
    try:
        return signal.Signals(number).name
    except ValueError:
        return f"signal {number}"


class LogTail:
    """The number of complete lines of a growing log and its last non-empty line, reading only what was appended since the last call.
    A log that shrank is read again from its start; one that was replaced by a longer file between two calls is not noticed."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self._offset = 0
        self._lines = 0
        self._last = ""
        self._partial = b""
        self._failure_said = False

    def position(self) -> tuple[int, str]:
        """(lines, last non-empty line); a log that does not exist yet counts as empty."""
        try:
            with self.path.open("rb") as fh:
                if fh.seek(0, 2) < self._offset:
                    self._offset, self._lines, self._last, self._partial = 0, 0, "", b""
                fh.seek(self._offset)
                while chunk := fh.read(LOG_CHUNK_BYTES):
                    self._take(chunk)
        except FileNotFoundError:
            pass
        return self._lines, self._last

    def _take(self, chunk: bytes) -> None:
        self._offset += len(chunk)
        *complete, partial = (self._partial + chunk).split(b"\n")
        self._partial = partial[-PARTIAL_KEPT_BYTES:]
        self._lines += len(complete)
        filled = next((line for line in reversed(complete) if line.strip()), None)
        if filled is not None:
            self._last = filled.decode("utf-8", errors="replace").strip().replace("\t", " ")[:LAST_LINE_CHARS]

    def columns(self) -> tuple[int, str]:
        """position(), or (−1, the reason) when the log cannot be read: the memory columns of the row are kept either way."""
        try:
            return self.position()
        except OSError as error:
            if not self._failure_said:
                _say(f"the log cannot be read, its columns say so from here on: {error}")
                self._failure_said = True
            return -1, f"log unreadable: {error}".replace("\t", " ")[:LAST_LINE_CHARS]


def process_tree(pid: int) -> list[int]:
    """The pid, then every process below it (/proc/<pid>/task/*/children): a launcher between the wrapper and the calculation
    (bash, env) would otherwise be sampled, or signalled, in its place."""
    found, queue = [], [pid]
    while queue:
        current = queue.pop(0)
        found.append(current)
        for children in (PROC / str(current) / "task").glob("*/children"):
            with contextlib.suppress(OSError):  # that process ended while its tree was being read
                queue.extend(int(child) for child in children.read_text(encoding="ascii").split())
    return found


def sample_row(seconds: float, pid: int, tail: LogTail) -> str:
    """One row of the samples file, or a comment line when no process of the tree has memory to report."""
    readings = []
    for member in process_tree(pid):
        with contextlib.suppress(FileNotFoundError, ProcessLookupError):  # ended between the walk and the read
            reading = read_status_kb((PROC / str(member) / "status").read_text(encoding="ascii", errors="replace"))
            if reading is not None:
                readings.append(reading)
    if not readings:
        return f"# {seconds:.1f} s: no process of the command's tree has memory to report\n"
    n_lines, last = tail.columns()
    return f"{seconds:.1f}\t{sum(r[0] for r in readings)}\t{max(r[1] for r in readings)}\t{len(readings)}\t{n_lines}\t{last}\n"


@contextlib.contextmanager
def _forwarding(running: list[subprocess.Popen]) -> Iterator[None]:
    """Pass SIGTERM, SIGHUP and SIGINT on to every process of the commands in `running`: stopping the wrapper alone must not leave
    a calculation running unseen. Installed before the command starts, so no signal finds the wrapper without it."""
    def forward(signum: int, _frame: object) -> None:
        for process in running:
            if process.poll() is None:
                for pid in process_tree(process.pid):   # the whole tree is listed before its first member is ended
                    with contextlib.suppress(ProcessLookupError, PermissionError):
                        os.kill(pid, signum)

    previous = {number: signal.signal(number, forward) for number in FORWARDED}
    try:
        yield
    finally:
        for number, handler in previous.items():
            signal.signal(number, handler)


def _write(out: TextIO, text: str) -> None:
    """A line into the samples file; a failed write (a full disk, a lost mount) is reported and must not end the command's run."""
    try:
        out.write(text)
        out.flush()
    except OSError as error:
        _say(f"a line could not be written to the samples file: {error}")


@contextlib.contextmanager
def _samples_file(path: Path) -> Iterator[TextIO]:
    """The new samples file. Closing it may fail where writing failed (the buffer is flushed again); that is reported, so the
    command's exit code is still what the wrapper returns."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        out = path.open("x", encoding="utf-8", newline="\n")
    except OSError as error:
        raise RuntimeError(f"the samples file {path} cannot be created: {error}") from error
    try:
        yield out
    finally:
        try:
            out.close()
        except OSError as error:
            _say(f"the samples file could not be closed cleanly: {error}")


def _sample_until_end(process: subprocess.Popen, out: TextIO, tail: LogTail, interval: float) -> int:
    started = time.monotonic()
    rows = 0
    while process.poll() is None:
        seconds = time.monotonic() - started
        try:
            row = sample_row(seconds, process.pid, tail)
        except Exception as error:  # noqa: BLE001  whatever fails in a sample, the command runs on and its exit code is returned
            row = f"# {seconds:.1f} s: sample failed: {error!r}\n"
        rows += not row.startswith("#")
        _write(out, row)
        with contextlib.suppress(subprocess.TimeoutExpired):
            process.wait(timeout=interval)
    code = process.returncode
    how = f" (ended by {signal_name(-code)})" if code < 0 else ""
    _write(out, f"# exit code {shell_exit_code(code)}{how} after {time.monotonic() - started:.1f} s, {rows} rows\n")
    if rows == 0:
        _say("no memory row was written for this run — read the comment lines of the samples file")
    return shell_exit_code(code)


def _refuse_what_cannot_run(samples: Path, log: Path) -> None:
    if not (PROC / "self" / "status").exists():
        raise RuntimeError("it reads /proc/<pid>/status and runs on Linux only")
    if not any((PROC / "self" / "task").glob("*/children")):
        raise RuntimeError("this kernel has no /proc/<pid>/task/<tid>/children (CONFIG_PROC_CHILDREN): the command's tree cannot be read")
    if samples.exists() or samples.is_symlink():
        raise RuntimeError(f"{samples} exists — an earlier run's rows; move it aside or name another file")
    if log.is_dir():
        raise RuntimeError(f"--log {log} is a directory")


def profile(command: list[str], samples: Path, log: Path, interval: float) -> int:
    """Run the command and sample it until it ends; returns its exit code as a shell reports it. Refuses before the start: no Linux
    /proc with children lists, a samples file that exists (an earlier run's rows are evidence), a log path that is a directory."""
    _refuse_what_cannot_run(samples, log)
    running: list[subprocess.Popen] = []
    try:
        with _samples_file(samples) as out, _forwarding(running):
            _write(out, HEADER)
            try:
                process = subprocess.Popen(command)
            except OSError as error:
                raise NotStartedError(f"the command did not start: {error}") from error
            running.append(process)
            with process:
                code = _sample_until_end(process, out, LogTail(log), interval)
    except NotStartedError:
        samples.unlink(missing_ok=True)   # a header alone is no evidence and would refuse the corrected launch
        raise
    return code


def main(argv: list[str] | None = None) -> int:
    """Parse the arguments, refuse what cannot run, profile the command."""
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0], allow_abbrev=False)
    ap.add_argument("--samples", type=Path, required=True, help="the TSV file the rows go to; must not exist")
    ap.add_argument("--log", type=Path, required=True, help="the log whose lines name the stage (pyscf.log)")
    ap.add_argument("--interval", type=float, default=5.0, help="seconds between two rows")
    ap.add_argument("command", nargs=argparse.REMAINDER, help="-- followed by the command")
    a = ap.parse_args(argv)
    command = a.command[1:] if a.command[:1] == ["--"] else a.command
    if not command:
        ap.error("no command after --")
    if not (math.isfinite(a.interval) and a.interval > 0):
        ap.error("--interval must be a positive, finite number of seconds")
    try:
        return profile(command, a.samples, a.log, a.interval)
    except NotStartedError as error:
        _say(str(error))
        return NOT_STARTED
    except RuntimeError as error:
        _say(str(error))
        return 2


if __name__ == "__main__":
    sys.exit(main())
