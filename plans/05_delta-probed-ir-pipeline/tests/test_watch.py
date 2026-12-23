"""probes/watch.sh (10 Oct 2026): one parameterised watch instead of dated copies. A job's markers are reported once (seen file outside any session's
scratchpad); a job gone before its end marker is an anomaly; a host that answers with another machine-id (a re-used IP) is an anomaly, not a silent
read of the wrong machine."""
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from conftest import SHELL_HANG_GUARD_S

PLAN = Path(__file__).resolve().parents[1]
BASH = shutil.which("bash")
WATCH = (PLAN / "probes" / "watch.sh").as_posix()
pytestmark = pytest.mark.skipif(BASH is None, reason="bash not available")


def _run(tmp: Path, jobs: str, *stand_ins: str, extra: dict[str, str] | None = None, **named_stand_ins: str) -> subprocess.CompletedProcess:
    """One watch with `_env`'s stand-ins (hosts, ssh_out, battery, github), `extra` laid over its environment."""
    return subprocess.run([BASH, WATCH], env=_env(tmp, jobs, *stand_ins, **named_stand_ins) | (extra or {}), capture_output=True, text=True,
                          timeout=SHELL_HANG_GUARD_S, check=False)


def _env(tmp: Path, jobs: str, hosts: str = "", ssh_out: str = "", battery: str = "2 100", github: str = "true") -> dict[str, str]:
    """The environment of a watch that touches nothing live: its files in tmp, stand-ins for ssh, gh, the battery and GitHub."""
    (tmp / "jobs.tsv").write_text(jobs, encoding="utf-8", newline="\n")
    (tmp / "hosts.tsv").write_text(hosts, encoding="utf-8", newline="\n")
    (tmp / "ssh_out.txt").write_text(ssh_out + "\n", encoding="utf-8", newline="\n")
    stub = tmp / "ssh_stub.sh"                                        # stands in for ssh: prints a machine-id line and the remote output
    stub.write_text(f"#!/usr/bin/env bash\ncat '{(tmp / 'ssh_out.txt').as_posix()}'\n", encoding="utf-8", newline="\n")
    fake_bin = tmp / "bin"                                            # 17 Oct 2026: the real gh made these tests fail while the live CI was red
    fake_bin.mkdir(exist_ok=True)
    (fake_bin / "gh").write_text("#!/usr/bin/env bash\nexit 1\n", encoding="utf-8", newline="\n")
    (fake_bin / "gh").chmod(0o755)
    own = {k: v for k, v in os.environ.items() if k not in ("WATCH_LATE", "WATCH_LOCK", "WATCH_SLEEP_CMD")}
    return dict(own, WATCH_PUSH_CMD="",                                   # never the live observer: only a test's own hook file or command
               WATCH_JOBS=str(tmp / "jobs.tsv"), WATCH_SEEN=str(tmp / "seen.txt"), WATCH_CYCLES="1", WATCH_SLEEP="0",
               WATCH_BEAT=str(tmp / "watch_heartbeat"),                   # never the live heartbeat: a test would make a stopped watch look alive
               WATCH_BATTERY_CMD=f"echo '{battery}'",                     # never the laptop's own battery; quoted: a '?' is no file pattern
               WATCH_GITHUB_CMD=github,                                     # never the live GitHub
               PATH=fake_bin.as_posix() + os.pathsep + os.environ["PATH"],
               HOSTS_FILE=str(tmp / "hosts.tsv"), HOSTS_SSH=f"bash {stub.as_posix()}",   # not BASH: its path may hold a space
               RUNSPEC_ROOT=str(tmp), RUNSPEC_DIR=str(tmp / "specs"), RUNSPEC_STATE=str(tmp / "runstate"), RUNSPEC_PYTHON=sys.executable)


def _job(tmp: Path, lines: list[str]) -> str:
    log = tmp / "job.log"
    log.write_text("".join(s + "\n" for s in lines), encoding="utf-8", newline="\n")
    rel = os.path.relpath(log, PLAN).replace("\\", "/")
    return f"X\t{rel}\t^=== \\(X\\) \t^=== \\(X\\) finished\t[n]o_such_process_xyz\n"


def test_marker_once_then_anomaly_then_quiet(tmp_path):
    jobs = _job(tmp_path, ["=== (X) armed (pid 1)", "=== (X) step done"])
    r = _run(tmp_path, jobs)
    assert r.returncode == 2 and "MARKER" in r.stdout and "step done" in r.stdout and "armed" not in r.stdout
    r = _run(tmp_path, jobs)                                         # seen; the process is gone before the end marker
    assert r.returncode == 1 and "job X gone" in r.stdout
    jobs = _job(tmp_path, ["=== (X) step done", "=== (X) finished"])
    assert _run(tmp_path, jobs).returncode == 2                       # the end marker is reported once
    r = _run(tmp_path, jobs)
    assert r.returncode == 0 and "quiet cycle" in r.stdout


def test_reused_ip_is_an_anomaly(tmp_path):
    hosts = "labels\t192.0.2.1\taaaa\tthe labels server\n"
    r = _run(tmp_path, "", hosts, ssh_out="bbbb\nlanes 4 ok 1 failed 0 done 0")
    assert r.returncode == 1 and "another machine" in r.stdout
    r = _run(tmp_path, "", hosts, ssh_out="aaaa\nlanes 4 ok 1 failed 0 done 0")
    assert r.returncode == 0 and "lanes 4 ok 1" in r.stdout


def test_a_specced_run_that_vanished_wakes_once(tmp_path):
    """15 Oct 2026 (TASKS 63): a run of tools/runspec.py whose process is gone without an exit file is one ANOMALY through the watch, then
    quiet while nothing changes; the quiet line names the run. (The progress gap itself is tested in test_runspec.py.)"""
    pytest.importorskip("pydantic")
    sys.path.insert(0, str(PLAN / "tools"))
    import runspec as R
    work = tmp_path / "w"
    work.mkdir()
    (work / "demo.log").write_text("  progress 1\n", encoding="utf-8", newline="\n")
    spec = R.RunSpec.model_validate(dict(name="demo", purpose="TASKS 63 watch test", host="laptop", workdir="w", command="true",
                                         sources=[{"local": "tools/stamp.py"}], progress={"regex": "^  progress ", "max_gap_minutes": 30}))
    (tmp_path / "specs").mkdir()
    (tmp_path / "specs" / "demo.json").write_text(spec.model_dump_json(), encoding="utf-8")
    long_ago = datetime.now().astimezone() - timedelta(hours=2)
    R.save_state("demo", R.RunState(started_at=long_ago, phase_started_at=long_ago, progress_count=1, progress_seen_at=long_ago),
                 tmp_path / "runstate")
    (work / "demo.pid").write_text("999999\n", encoding="utf-8")       # no such process: gone without an exit file
    r = _run(tmp_path, "")
    assert r.returncode == 1 and "run demo gone without an exit file" in r.stdout
    r = _run(tmp_path, "")
    assert r.returncode == 0 and "runs demo 1 lines" in r.stdout


def test_every_new_line_of_one_check_is_reported(tmp_path):
    """19 Oct 2026: the watch stopped at the first new line of a runspec check, and the check had saved the states already, so a second
    run's news in the same check was never reported. Two runs with news in one check: both lines, and the anomaly's exit code."""
    pytest.importorskip("pydantic")
    sys.path.insert(0, str(PLAN / "tools"))
    import runspec as R
    (tmp_path / "specs").mkdir()
    long_ago = datetime.now().astimezone() - timedelta(hours=2)
    for name in ("ended", "gone"):
        work = tmp_path / name
        work.mkdir()
        (work / f"{name}.log").write_text("  progress 1\n", encoding="utf-8", newline="\n")
        spec = R.RunSpec.model_validate(dict(name=name, purpose="watch test, two runs", host="laptop", workdir=name, command="true",
                                             sources=[{"local": "tools/stamp.py"}], progress={"regex": "^  progress ", "max_gap_minutes": 30}))
        (tmp_path / "specs" / f"{name}.json").write_text(spec.model_dump_json(), encoding="utf-8")
        R.save_state(name, R.RunState(started_at=long_ago, phase_started_at=long_ago, progress_count=1, progress_seen_at=long_ago),
                     tmp_path / "runstate")
    (tmp_path / "ended" / "ended.exit").write_text("0\n", encoding="utf-8")
    (tmp_path / "gone" / "gone.pid").write_text("999999\n", encoding="utf-8")
    r = _run(tmp_path, "")
    assert r.returncode == 1 and "run ended ended (exit 0)" in r.stdout and "run gone gone without an exit file" in r.stdout
    assert _run(tmp_path, "").returncode == 0


def test_a_stopped_run_is_news_once_and_never_an_anomaly(tmp_path):
    """TASKS 251: `runspec.py stop` leaves exit 143 and the state 'stopped'; the watch reports it once as a marker (exit 2), then nothing."""
    pytest.importorskip("pydantic")
    sys.path.insert(0, str(PLAN / "tools"))
    import runspec as R
    work = tmp_path / "w"
    work.mkdir()
    (work / "demo.log").write_text("  progress 1\n=== runspec stop: demo stopped by hand\n", encoding="utf-8", newline="\n")
    (work / "demo.exit").write_text("143\n", encoding="utf-8")
    spec = R.RunSpec.model_validate(dict(name="demo", purpose="TASKS 251 watch test", host="laptop", workdir="w", command="true",
                                         sources=[{"local": "tools/stamp.py"}], progress={"regex": "^  progress ", "max_gap_minutes": 30}))
    (tmp_path / "specs").mkdir()
    (tmp_path / "specs" / "demo.json").write_text(spec.model_dump_json(), encoding="utf-8")
    long_ago = datetime.now().astimezone() - timedelta(hours=2)
    R.save_state("demo", R.RunState(started_at=long_ago, phase_started_at=long_ago, status="stopped", stopped_at=long_ago),
                 tmp_path / "runstate")
    r = _run(tmp_path, "")
    assert r.returncode == 2 and "run demo stopped by hand" in r.stdout and "ANOMALY" not in r.stdout
    assert _run(tmp_path, "").returncode == 0


def test_every_check_stamps_the_heartbeat(tmp_path):
    """19 Oct 2026: on 18 Oct no watch ran for hours and nothing said so; state.sh reads this stamp's age."""
    _run(tmp_path, "")
    stamp = (tmp_path / "watch_heartbeat").read_text(encoding="utf-8").strip()
    assert abs(datetime.now() - datetime.strptime(stamp, "%Y-%m-%d %H:%M:%S")) < timedelta(minutes=2)


@pytest.mark.parametrize(("battery", "why", "words"), [
    ("1 97", "discharging", "mains off"),
    ("2 40", "on 'AC' but draining, as on 23 Oct", "below 90% on mains"),
    ("? 80 0", "22 Dec: the status came back empty while the battery discharged; the power line says so", "mains off"),
    ("", "22 Dec: an empty answer made the check return without a word", "cannot be read"),
])
def test_a_battery_in_trouble_wakes_once_an_hour(tmp_path, battery, why, words):
    """24 Oct 2026: the laptop slept 26 h after its battery ran down while Windows said AC; nobody was told."""
    first = _run(tmp_path, "", battery=battery)
    assert first.returncode == 1 and "ANOMALY" in first.stdout and "laptop battery" in first.stdout and words in first.stdout, why
    if battery == "1 97":                                                       # one case shows the hour's rule: a watch is seconds
        assert _run(tmp_path, "", battery=battery).returncode == 0              # the same hour: reported already


@pytest.mark.parametrize("battery", ["2 91", "2 100 1", "? 100 1", "none"])
def test_a_full_battery_or_none_is_quiet(tmp_path, battery):
    res = _run(tmp_path, "", battery=battery)
    assert res.returncode == 0 and "battery" not in res.stdout


def _register_a_run(tmp: Path) -> None:
    (tmp / "runstate").mkdir(exist_ok=True)
    (tmp / "runstate" / "far.json").write_text('{\n "started_at": "2026-12-22T06:02:00+01:00",\n "status": "running"\n}', encoding="utf-8")


def test_a_watch_that_starts_long_after_the_last_check_says_so_while_a_run_is_registered(tmp_path):
    """22 Dec 2026 (TASKS 464): the laptop slept 5 h 20 min beside a run and nothing said so afterwards."""
    old = (datetime.now() - timedelta(hours=5)).strftime("%Y-%m-%d %H:%M:%S")
    (tmp_path / "watch_heartbeat").write_text(old + "\n", encoding="utf-8", newline="\n")
    assert _run(tmp_path, "").returncode == 0                                    # no run registered: a watch that was not armed is no news
    (tmp_path / "watch_heartbeat").write_text(old + "\n", encoding="utf-8", newline="\n")
    _register_a_run(tmp_path)
    late = _run(tmp_path, "", extra={"RUNSPEC_DIR": str(tmp_path / "no_specs")})   # the state alone registers the run; no spec to check
    assert late.returncode == 1 and "ANOMALY" in late.stdout and f"no watch checked from {old}" in late.stdout
    assert "while a run is registered" in late.stdout
    stamp = (tmp_path / "watch_heartbeat").read_text(encoding="utf-8").strip()   # stamped before the exit: the next watch is on time
    assert abs(datetime.now() - datetime.strptime(stamp, "%Y-%m-%d %H:%M:%S")) < timedelta(minutes=5)


def test_a_check_that_comes_late_within_one_watch_is_a_sleep(tmp_path):
    """The wait between two checks took longer than asked: the machine was suspended. A stand-in sleeps 4 s more than WATCH_SLEEP."""
    late = _run(tmp_path, "", battery="2 100 1", extra={"WATCH_CYCLES": "2", "WATCH_SLEEP": "1", "WATCH_LATE": "1",
                                                        "WATCH_SLEEP_CMD": "sleep 4"})
    assert late.returncode == 1 and "the watch's wait of 1 s took " in late.stdout and "the laptop slept" in late.stdout


def test_a_slow_round_of_checks_is_not_called_a_sleep(tmp_path):
    """A server that does not answer makes a round long; only the wait itself is timed. The first round takes 25 s, more than
    WATCH_SLEEP + WATCH_LATE; the margin of 15 s is for a machine on which the wait's own `sleep 1` starts slowly."""
    once = (tmp_path / "slow_once").as_posix()
    slow = _run(tmp_path, "", extra={"WATCH_CYCLES": "2", "WATCH_SLEEP": "1", "WATCH_LATE": "15",
                                     "WATCH_BATTERY_CMD": f"[ -f '{once}' ] || {{ touch '{once}'; sleep 25; }}; echo 2 100 1"})
    assert slow.returncode == 0 and "slept" not in slow.stdout


def test_a_cycle_count_that_is_no_number_is_refused(tmp_path):
    refused = _run(tmp_path, "", extra={"WATCH_CYCLES": "two"})
    assert refused.returncode == 1 and "WATCH_CYCLES must be a whole number" in refused.stdout


def test_a_second_watch_does_not_start_and_a_dead_ones_lock_is_taken_over(tmp_path):
    """22 Nov 2026: four orphaned watches consumed markers that never reached a session. A quiet watch has no end (WATCH_CYCLES=0)."""
    first = subprocess.Popen([BASH, WATCH], env=_env(tmp_path, "") | {"WATCH_CYCLES": "0", "WATCH_SLEEP": "3"}, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL)
    try:
        for _ in range(100):
            if (tmp_path / "watch.pid").exists():
                break
            time.sleep(0.1)
        second = _run(tmp_path, "")
        assert second.returncode == 3 and "another watch is running" in second.stdout
        time.sleep(4)
        assert first.poll() is None                                              # past its first sleep and still watching
    finally:
        first.kill()
        first.wait()
    assert _run(tmp_path, "").returncode == 0                                    # the lock names a process that has gone


@pytest.mark.parametrize("by_hook_file", [False, True])
def test_every_check_hands_the_heartbeat_to_the_push_command(tmp_path, by_hook_file):
    """TASKS 464 (9): an observer outside the laptop reads the heartbeat; the laptop's side is a command or a hook file beside it."""
    out = (tmp_path / "pushed.txt").as_posix()
    line = f"echo \"$WATCH_BEAT_STAMP|$WATCH_RUNS_REGISTERED\" > '{out}'"
    _register_a_run(tmp_path)
    extra = {"RUNSPEC_DIR": str(tmp_path / "no_specs")}
    if by_hook_file:
        (tmp_path / "push_heartbeat.sh").write_text(line + "\n", encoding="utf-8", newline="\n")
    else:
        extra["WATCH_PUSH_CMD"] = line
    assert _run(tmp_path, "", extra=extra).returncode == 0
    stamp, registered = (tmp_path / "pushed.txt").read_text(encoding="utf-8").strip().split("|")
    assert stamp == (tmp_path / "watch_heartbeat").read_text(encoding="utf-8").strip() and registered == "1"
    if not by_hook_file:
        assert _run(tmp_path, "", extra=extra | {"WATCH_PUSH_CMD": "exit 7"}).returncode == 0   # a push that fails does not stop the watch


def test_a_new_github_comment_is_a_marker(tmp_path):
    """24 Oct 2026 (TASKS 105): every line github_threads.py prints is reported; it records them itself, so a later cycle is quiet."""
    res = _run(tmp_path, "", github="echo 'grimme-lab/dxtb#278 marvinfriede 2026-10-18 17:50: Thanks! Can this be merged?'")
    assert res.returncode == 2 and "MARKER" in res.stdout and "github: grimme-lab/dxtb#278 marvinfriede" in res.stdout
    assert _run(tmp_path, "", github="true").returncode == 0                      # nothing new
    assert _run(tmp_path, "", github="exit 1").returncode == 0                    # offline: no verdict
