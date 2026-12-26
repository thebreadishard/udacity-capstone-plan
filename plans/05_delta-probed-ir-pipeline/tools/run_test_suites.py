"""Every test suite of the repository, each with the interpreter it needs, as one regular local check (11 Oct 2026).

Why: CI runs only `plans/05_delta-probed-ir-pipeline/tests` without pyscf (pyproject `testpaths = ["tests"]`), so the website
export's tests and the pyscf tests that only run in WSL were checked by hand or not at all; a module's scenario test once failed
unnoticed for days. Modules 06, 07 and 08 are submitted and frozen, and their suites no longer run. This script runs the rest, writes
the result to `probes/watch_state/test_suites.json` (git-ignored) and prints one line per suite. `probes/state.sh` shows the last result
(`--summary`); the nightly scheduled task runs it after the data backup (`tools/backup_task.cmd`).

Cost on the laptop (TASKS 370): the nightly selection of plan 05 (`-m "not slow"`, 4207 tests) took 68 min in one process on 18 Dec
2026 and 32.5 min on four pytest-xdist workers on 19 Dec; four workers that start Git Bash processes slow each other, so the
gain is two-fold, not four-fold. It must not slow a running job: Windows suites run at idle priority with two threads (per
worker for plan 05), the WSL suite at nice 19 with one thread. Memory of the plan 05 suite (TASKS 439, 19 Dec 2026: its nightly
selection on four workers, started by hand with two threads, the tree's working sets summed every 5 s): a sampled peak of 3.9 GB
at 4 min, 3.6 GB at most after 7 min, one process at most 1.2 GB. In the first minute, and again at about 15 min, the system's
available memory fell up to 2.5 GB more than the summed working sets: by 5.5 GB at most from the start. So the suite asks for
5.5 GB with the question a laptop run's launch asks (runspec.room_problems: within the 13 GB budget beside the laptop runs in
progress, and beside one the free commit keeps its margin); without room it is skipped that night, visibly, and is no failure
(TASKS 441). Two windows stay unseen, for the suite's ~35 min after the 03:30 backup: a laptop run launched meanwhile does not
see the suite, and a chain waiting for its start line is not counted and may reach it meanwhile.

    python tools/run_test_suites.py             # run every suite; exit 1 when one fails
    python tools/run_test_suites.py --summary   # print the last result (for state.sh); no tests run
"""
import argparse
import ast
import datetime
import glob
import json
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

PLAN =os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ROOT = os.path.abspath(os.path.join(PLAN, "..", ".."))
STATE = os.path.join(PLAN, "probes", "watch_state", "test_suites.json")
SYSTEM_PY = r"C:\Users\thebr\AppData\Local\Programs\Python\Python314\python.exe"   # torch, rdkit (memory 'Python interpreters on the laptop')
WSL_PY = "~/qc215/bin/python"   # pyscf 2.15.0, what the label route and the grid-response code run on (14 Nov 2026:
                                # qc05 carries 2.14.0, which lacks the private name grid_response_blocked.py follows, so
                                # five files errored at collection and the suite reported FAIL without running)
STALE_HOURS = 48
TIMEOUT_S = 3600
PLAN05_PEAK_GB = 5.5   # basis: the largest fall of available physical memory under the four-worker suite (TASKS 439), not its
                       # commit charge; a laptop run's stated peak is a working-set figure too
SKIPPED = "skipped"   # a suite that did not fit beside the laptop runs in progress; not a failure, but no test ran
COLUMNS = "400"            # pytest cuts its short summary to the terminal width (80 when there is none): a long test id lost its message
MAX_ERROR_LINES = 40

# name, interpreter, working directory (relative to the repository root), pytest arguments, the memory it may draw (GB; None: not counted)
SUITES = [
    ("plan 05", SYSTEM_PY, "plans/05_delta-probed-ir-pipeline", ["tests", "-n", "4", "--dist", "worksteal"], PLAN05_PEAK_GB),   # pytest-xdist
    # modules 06, 07 and 08 are submitted and frozen: their suites are gone (TASKS 422); what module 08 shared lives in src/dpir
    ("website export", SYSTEM_PY, "website/export", ["tests"], None),
]


def git_unix_tools(git_exe):
    """Git for Windows' usr/bin and mingw64/bin for the git executable found on PATH (the folder above it that holds usr/bin/bash.exe);
    [] when there is none (not Windows, or no Git for Windows)."""
    if not git_exe:
        return []
    for root in Path(git_exe).resolve().parents:
        if (root / "usr" / "bin" / "bash.exe").exists():
            return [str(root / "usr" / "bin"), str(root / "mingw64" / "bin")]
    return []


def suite_env(base, git_exe):
    """The suites' environment: UTF-8, two threads, a wide terminal for pytest's summary, and Git's unix tools ahead of System32's tar and
    find, which the nightly task's PATH puts first (the shell scripts under test need GNU tar and find; 20-22 Oct 2026)."""
    env = dict(base, PYTHONUTF8="1", OMP_NUM_THREADS="2", MKL_NUM_THREADS="2", COLUMNS=COLUMNS)
    tools = git_unix_tools(git_exe)
    if tools:
        env["PATH"] = os.pathsep.join([*tools, base.get("PATH", "")])
    return env


def called_name(call: ast.Call) -> str:
    """The name a call is made by: `importorskip` for both pytest.importorskip(...) and a bare importorskip(...)."""
    if isinstance(call.func, ast.Attribute):
        return call.func.attr
    if isinstance(call.func, ast.Name):
        return call.func.id
    return ""


def skips_without_pyscf(source: str) -> bool:
    """Whether the code calls importorskip("pyscf"). The call counts, not its words: a file that only writes that line as text
    is not a pyscf test. Code that does not parse counts as one, so that pytest reports the file and the night keeps its record."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return True
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or not node.args or called_name(node) != "importorskip":
            continue
        module = node.args[0]
        if isinstance(module, ast.Constant) and module.value == "pyscf":
            return True
    return False


def pyscf_tests(plan: str = PLAN) -> list[str]:
    """The plan's test files that skip without pyscf: they run only in WSL (relative paths, sorted)."""
    found = []
    for path in glob.glob(os.path.join(plan, "tests", "test_*.py")):
        with open(path, encoding="utf-8") as handle:
            if skips_without_pyscf(handle.read()):
                found.append(os.path.relpath(path, plan).replace(os.sep, "/"))
    return sorted(found)


def counts(text):
    """pytest's closing counts ('3 failed, 327 passed, 7 skipped in 118s') as a dict; {} when the line is missing."""
    out = {}
    for n, word in re.findall(r"(\d+) (passed|failed|errors?|skipped|deselected|xfailed|xpassed)", text):
        out["error" if word.startswith("error") else word] = out.get("error" if word.startswith("error") else word, 0) + int(n)
    return out


def failures(text):
    """pytest's short-summary lines for failed and erroring tests (its default -r fE), at most 20, each cut to 500 characters."""
    return [ln[:500] for ln in text.splitlines() if ln.startswith(("FAILED ", "ERROR "))][:20]


def error_lines(text):
    """pytest's 'E ' lines (the raised error and its explanation) from the failure reports, at most 40, each cut to 300 characters: the
    reason a failure had, kept for the morning (the 20-21 Oct nightly failures came without one)."""
    return [ln[:300] for ln in text.splitlines() if ln.startswith("E ")][:MAX_ERROR_LINES]


def verdict(rc, c):
    """'pass' only for exit 0 with at least one test passed; pytest exit 5 (nothing collected) is a failure of the check itself."""
    return "pass" if rc == 0 and c.get("passed", 0) > 0 and not c.get("failed") and not c.get("error") else "FAIL"


def stop_tree(p: subprocess.Popen) -> str:
    """Stop `p` and every process under it: xdist workers and bash grandchildren, which killing `p` alone leaves running (through
    wsl.exe its Linux processes end too: a sleeper was gone at once, 19 Dec 2026). A process whose parent had already exited is out of
    reach. Never raises, so the runner still writes its record: '' when the tree stopped, else the reason, for the output."""
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True, check=False, timeout=60)
        else:
            os.killpg(p.pid, signal.SIGKILL)   # the suite leads its own session (start_new_session in run())
        p.wait(timeout=60)
    except (OSError, subprocess.TimeoutExpired) as e:
        return f"\nthe suite's process tree was not stopped: {e}"
    return ""


def run(cmd, cwd, env, windows_idle):
    """A suite's exit code, output and seconds. The output goes to temp files, not pipes: a child that inherited a pipe kept
    communicate() waiting after a timeout without a limit (TASKS 440). Past TIMEOUT_S, or on any exception (Ctrl-C included), the tree is
    stopped; after a timeout the output so far is kept. A background process a test leaves behind after a normal exit is not stopped."""
    t0 = time.time()
    flags = getattr(subprocess, "IDLE_PRIORITY_CLASS", 0) if windows_idle else 0
    try:
        with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
            try:
                p = subprocess.Popen(cmd, cwd=cwd, env=env, stdout=out, stderr=err, creationflags=flags,
                                     start_new_session=os.name != "nt")
            except OSError as e:
                return -1, f"could not start: {e}", round(time.time() - t0)
            try:
                rc, note = p.wait(timeout=TIMEOUT_S), ""
            except subprocess.TimeoutExpired:
                rc, note = -1, stop_tree(p) + f"\ntimeout after {TIMEOUT_S} s"
            except BaseException:
                stop_tree(p)
                raise
            text = read_back(out) + read_back(err) + note
    except OSError as e:   # the temp files: made, read or closed
        return -1, f"could not keep the output: {e}", round(time.time() - t0)
    return rc, text, round(time.time() - t0)


def read_back(f) -> str:
    """What a suite wrote into the temp file `f`."""
    f.seek(0)
    return f.read().decode("utf-8", errors="replace")


def xdist_missing(py: str) -> str | None:
    """Why `py` cannot run a suite on pytest-xdist workers, or None when it can. Without xdist pytest refuses `-n` and the result's
    tail says only 'rootdir: …'; an interpreter that does not start is reported as run() reports it, not raised."""
    try:
        probe = subprocess.run([py, "-c", "import xdist"], capture_output=True, check=False, timeout=120)
    except (OSError, subprocess.TimeoutExpired) as e:
        return f"could not start: {e}"
    return None if probe.returncode == 0 else f"pytest-xdist is not installed in {py}: {py} -m pip install pytest-xdist"


def room_refusal(peak_gb: float, name: str) -> tuple[str, str] | None:
    """(verdict, reason) when a suite must not start for memory, None when it may: SKIPPED when runspec's laptop budget has no room,
    FAIL when the question itself fails (a damaged run state, pydantic missing), so the night still writes its record and says so.
    runspec is imported here, not at the top, so `--summary` does not need pydantic."""
    try:
        import runspec  # tools/ is this script's own folder
        problems = runspec.room_problems(peak_gb, name)
    except Exception as e:  # noqa: BLE001  any failure of the question is reported, never raised: the record must be written
        return "FAIL", f"budget check failed: {type(e).__name__}: {e}"
    return (SKIPPED, f"not run: {'; '.join(problems)}") if problems else None


def run_all():
    env = suite_env(os.environ, shutil.which("git"))
    pytest = ["-m", "pytest", "-q", "-p", "no:cacheprovider", "-m", "not slow"]
    rows = []
    for name, py, rel, args, peak_gb in SUITES:
        if peak_gb is not None and (refusal := room_refusal(peak_gb, f"nightly {name}")):
            verdict_, reason = refusal
            rows.append(dict(suite=name, rc=None, seconds=0, counts={}, tail=[reason], failures=[], errors=[], verdict=verdict_))
            continue
        missing = xdist_missing(py) if "-n" in args else None
        if missing:
            rc, text, s = -1, missing, 0
        else:
            rc, text, s = run([py, *pytest, *args], os.path.join(ROOT, rel), env, windows_idle=True)
        rows.append(dict(suite=name, rc=rc, seconds=s, counts=counts(text), tail=text.strip().splitlines()[-1:] or [""], failures=failures(text),
                         errors=error_lines(text)))
    wsl_plan = "/mnt/" + PLAN[0].lower() + PLAN[2:].replace("\\", "/")
    args = " ".join(shlex.quote(x) for x in [*pytest, *pyscf_tests()])               # bash -lc reads one string: quote every word
    cmd = f"cd {shlex.quote(wsl_plan)} && COLUMNS={COLUMNS} OMP_NUM_THREADS=1 nice -n 19 {WSL_PY} {args}"
    rc, text, s = run(["wsl.exe", "-e", "bash", "-lc", cmd], ROOT, env, windows_idle=False)
    rows.append(dict(suite="plan 05 pyscf (WSL)", rc=rc, seconds=s, counts=counts(text), tail=text.strip().splitlines()[-1:] or [""],
                     failures=failures(text), errors=error_lines(text)))
    for r in rows:
        r.setdefault("verdict", verdict(r["rc"], r["counts"]))
    return rows


def summary(state, now=None):
    """One line for state.sh from the saved result."""
    if not state:
        return "  test suites: never run — python tools/run_test_suites.py"
    now = now or datetime.datetime.now()
    age = (now - datetime.datetime.fromisoformat(state["finished"])).total_seconds() / 3600
    failed = [r["suite"] for r in state["suites"] if r["verdict"] not in ("pass", SKIPPED)]
    skipped = [r["suite"] for r in state["suites"] if r["verdict"] == SKIPPED]
    passed = sum(r["counts"].get("passed", 0) for r in state["suites"])
    line = (f"  test suites (last run {state['finished'][:16].replace('T', ' ')}, {age:.0f} h ago): "
            f"{len(state['suites']) - len(failed) - len(skipped)}/{len(state['suites'])} pass, {passed} tests")
    if skipped:
        line += " — SKIPPED for memory: " + ", ".join(skipped)
    if failed:
        line += " — FAILED: " + ", ".join(failed)
    if age > STALE_HOURS:
        line += f" — STALE (> {STALE_HOURS} h): check the scheduled task CapstoneDataBackup"
    return line


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--summary", action="store_true", help="print the last result for state.sh; run nothing")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")                                    # Git Bash reads UTF-8; Windows Python writes cp1252
    if a.summary:
        if not os.path.exists(STATE):
            print(summary(None))
            return 0
        with open(STATE, encoding="utf-8") as f:
            print(summary(json.load(f)))
        return 0
    started = datetime.datetime.now().isoformat(timespec="seconds")
    rows = run_all()
    state = dict(started=started, finished=datetime.datetime.now().isoformat(timespec="seconds"), suites=rows)
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    tmp = STATE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=1)
    os.replace(tmp, STATE)
    for r in rows:
        print(f"{r['suite']}: {r['verdict']} {r['counts']} ({r['seconds']} s){'' if r['verdict'] == 'pass' else ' — ' + r['tail'][0]}", flush=True)
        for ln in r.get("failures", []):
            print(f"    {ln}", flush=True)
        for ln in r.get("errors", [])[:10]:
            print(f"      {ln}", flush=True)
    return 0 if all(r["verdict"] in ("pass", SKIPPED) for r in rows) else 1


if __name__ == "__main__":
    sys.exit(main())
