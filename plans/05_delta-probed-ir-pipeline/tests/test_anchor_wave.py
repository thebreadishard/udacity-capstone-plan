"""`probes/anchor_wave.sh` with stand-ins for the anchor runner and the two APT scripts: which steps follow each end of the
Hessian run, and what a relaunch finds. Needs bash; the real programs are each anchor's own run."""
import shutil
import subprocess
from pathlib import Path

import pytest

from conftest import SHELL_HANG_GUARD_S

PLAN = Path(__file__).resolve().parents[1]
BASH = shutil.which("bash")
needs_bash = pytest.mark.skipif(BASH is None, reason="needs bash")
RUNNER = """#!/usr/bin/env bash
# stands in for run_anchors_hel23_parallel.sh: the file named in MAKE appears in the entry's output folder
IFS='|' read -r name geom out rest <<< "$ANCHOR_LIST"
mkdir -p "$out"; echo run >> "$out/runner_calls.txt"
[ -z "$MAKE" ] || { echo hessian > "$out/$MAKE"; echo apt > "$out/apt_ccsd_t.npz"; }   # the FD run writes its own APT beside either Hessian
"""
PYTHON = """#!/usr/bin/env bash
# stands in for the server's python: cc_apt_field.py writes its --out file, cc_apt_field_check.py passes or fails by APT_CHECK
case "$1" in
  cc_apt_field.py) while [ $# -gt 0 ]; do [ "$1" = --out ] && echo apt > "$2"; shift; done ;;
  cc_apt_field_check.py) echo "$*" > check_args.txt; echo '{"passed": true}'; exit "${APT_CHECK:-0}" ;;
esac
"""


@pytest.fixture
def wave(tmp_path):
    root = tmp_path / "probes"
    root.mkdir()
    for name, text in (("run_anchors_hel23_parallel.sh", RUNNER), ("python", PYTHON)):
        (root / name).write_text(text, newline="\n")
        (root / name).chmod(0o755)
    (tmp_path / "list.txt").write_text("T_1|geom.json|2|8|10000\n", newline="\n")
    return {"root": root, "log": tmp_path / "anchors.log", "list": tmp_path / "list.txt", "out": root / "results" / "T_1_ccpvdz"}


def run(wave, make, apt_check="0"):
    env = {"PATH": "/usr/bin:/bin", "ROOT": str(wave["root"]), "PY": str(wave["root"] / "python"), "LOG": str(wave["log"]),
           "MAKE": make, "APT_CHECK": apt_check}
    done = subprocess.run([BASH, str(PLAN / "probes" / "anchor_wave.sh"), str(wave["list"])], capture_output=True, text=True, env=env,
                          check=False, timeout=SHELL_HANG_GUARD_S)
    assert done.returncode == 0, done.stdout + done.stderr
    return wave["log"].read_text()


@needs_bash
def test_a_done_hessian_gets_its_apt(wave):
    log = run(wave, "hessian_ccsd_t.npz")
    assert "T_1 hessian DONE" in log and "T_1 apt PASS" in log and (wave["out"] / "apt_ccsd_t_field.npz").exists()


@needs_bash
def test_an_imaginary_hessian_gets_its_apt_too(wave):
    log = run(wave, "hessian_ccsd_t_IMAGINARY.npz")
    assert "T_1 hessian IMAGINARY" in log and "T_1 apt PASS" in log and (wave["out"] / "apt_ccsd_t_field.npz").exists()
    assert log.rstrip().splitlines()[-1].startswith("=== (AS3) wave done")
    asked = (wave["root"] / "check_args.txt").read_text()
    assert "apt_ccsd_t_field.npz --ref results/T_1_ccpvdz/apt_ccsd_t.npz --line 1e-3" in asked     # the two routes are compared


@needs_bash
def test_a_failed_hessian_gets_no_apt(wave):
    log = run(wave, "")
    assert "T_1 hessian FAILED" in log and "T_1 apt" not in log and not (wave["out"] / "apt_ccsd_t_field.npz").exists()
    assert log.rstrip().splitlines()[-1].startswith("=== (AS3) wave done")


@needs_bash
def test_a_failed_apt_check_is_logged_as_fail(wave):
    assert "T_1 apt FAIL" in run(wave, "hessian_ccsd_t_IMAGINARY.npz", apt_check="1")


@needs_bash
def test_a_relaunch_finds_an_imaginary_hessian_and_makes_only_the_missing_apt(wave):
    wave["out"].mkdir(parents=True)
    (wave["out"] / "hessian_ccsd_t_IMAGINARY.npz").write_text("hessian")
    log = run(wave, "hessian_ccsd_t.npz")
    assert "T_1 hessian IMAGINARY (found, not recomputed)" in log and "T_1 apt PASS" in log
    assert not (wave["out"] / "runner_calls.txt").exists() and not (wave["out"] / "hessian_ccsd_t.npz").exists()
