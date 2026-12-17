"""Gate 1's script mode decides each path apart: on a pyscf without the blocked open-shell (T) code the RHF checks still write the stamp
and the UHF checks are not run, so a closed-shell run is not refused for what only an open shell needs."""
import json
import os
import sys
from collections.abc import Callable
from pathlib import Path

import pytest

pytest.importorskip("pyscf")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_acceptance_water as G

MISSING = "pyscf 0.0-test has no pyscf.cc.uccsd_t_blocked"


def stub_check(name: str, ran: list[str]) -> Callable[[], dict]:
    def check() -> dict:
        ran.append(name)
        return {name: 0.0}
    check.__name__ = name
    return check


def run_gate(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, missing: str | None) -> tuple[int, list[str], dict]:
    ran: list[str] = []
    monkeypatch.setattr(G, "CHECKS", [(stub_check("rhf_check", ran), "rhf"), (stub_check("uhf_check", ran), "uhf")])
    monkeypatch.setattr(G.OS, "blocked_open_shell_t_missing", lambda: missing)
    stamp = tmp_path / "gate1.json"
    monkeypatch.setattr(G.E, "GATE1_STAMP", str(stamp))
    code = G.main()
    return code, ran, json.loads(stamp.read_text())


def test_without_the_blocked_code_the_rhf_path_is_stamped_and_the_uhf_checks_are_not_run(
        monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, ran, stamp = run_gate(monkeypatch, tmp_path, MISSING)
    assert code == 2
    assert ran == ["rhf_check"]
    assert stamp["paths"] == {"rhf": True, "uhf": False}
    assert f"gate 1 not run (uhf path) uhf_check: {MISSING}" in capsys.readouterr().out


def test_with_the_blocked_code_both_paths_run(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    code, ran, stamp = run_gate(monkeypatch, tmp_path, None)
    assert code == 0
    assert ran == ["rhf_check", "uhf_check"]
    assert stamp["paths"] == {"rhf": True, "uhf": True}


def test_every_open_shell_check_is_on_the_uhf_path() -> None:
    """The split's point: no check on the RHF path computes charge 1 (H2O+), which a released pyscf refuses."""
    paths = {check.__name__: path for check, path in G.CHECKS}
    assert paths["check_uhf_energy_vs_psi4"] == "uhf"
    assert paths["check_uhf_gradient_vs_energy_fd"] == "uhf"
    assert paths["check_rhf_energy_vs_psi4"] == "rhf"
