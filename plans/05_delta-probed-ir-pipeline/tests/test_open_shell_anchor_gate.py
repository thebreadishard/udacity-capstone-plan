"""The open-shell anchor read rule on synthetic records: every rule's switch, the edges of every line, and records it must not read."""
from __future__ import annotations

import copy
import dataclasses
import json
import math
import re
import sys
from pathlib import Path
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "probes"))
import open_shell_anchor_gate as G

LINES = G.REGISTERED


def good() -> dict[str, Any]:
    """A doublet cation's record with every rule comfortably inside its line."""
    return {
        "two_s": 1,
        "reference": {"s2": 0.78, "orbital_hessian": 0.021, "scf_converged": True, "uhf_stable": True, "ccsd_converged": True, "lambda_converged": True},
        "displacements": [
            {"label": f"q{i}", "s2_plus": 0.781, "s2_minus": 0.779, "orbital_hessian_p": 0.020 + i * 1e-3, "orbital_hessian_m": 0.022}
            for i in range(4)
        ],
        "energy_route_gradient": 3e-6,
        "hessian": {"asymmetry": 2e-5, "imaginary": 0},
        "rohf_modes": [{"omega_uhf": 400.0 + 300 * i, "omega_rohf": 400.5 + 300 * i} for i in range(LINES.rohf_modes_min)],
    }


def verdict_of(record: dict[str, Any], rule: str) -> str:
    return next(finding.verdict for finding in G.read(record) if finding.rule.startswith(rule))


def changed(path: list[Any], value: Any) -> dict[str, Any]:
    record = copy.deepcopy(good())
    holder = record
    for key in path[:-1]:
        holder = holder[key]
    holder[path[-1]] = value
    return record


WITH_LINE = dataclasses.replace(LINES, orbital_hessian=5e-3)


def test_a_good_record_is_accepted_with_every_rule_passing_once_the_instability_line_exists() -> None:
    findings = G.read(good(), WITH_LINE)
    assert [finding.verdict for finding in findings] == [G.PASS] * 8
    assert G.verdict(findings) == "ACCEPTED"


def test_without_a_registered_instability_line_no_record_is_accepted() -> None:
    assert LINES.orbital_hessian is None
    findings = G.read(good())
    assert [f.verdict for f in findings if f.rule.startswith("R3")] == [G.UNCHECKED]
    assert G.verdict(findings) == "INCOMPLETE"


@pytest.mark.parametrize(("where", "expected_at"), [(["reference", "orbital_hessian"], "the reference"),
                                                    (["displacements", 2, "orbital_hessian_m"], "q2 m")])
def test_a_point_near_an_orbital_instability_refuses_and_is_named(where: list[Any], expected_at: str) -> None:
    finding = next(f for f in G.read(changed(where, 4e-3), WITH_LINE) if f.rule.startswith("R3"))
    assert finding.verdict == G.REFUSE
    assert expected_at in finding.detail


@pytest.mark.parametrize("flag", ["scf_converged", "uhf_stable", "ccsd_converged", "lambda_converged"])
def test_each_failed_convergence_flag_refuses_and_is_named(flag: str) -> None:
    findings = G.read(changed(["reference", flag], False))
    assert findings[0].verdict == G.REFUSE
    assert flag in findings[0].detail
    assert G.verdict(findings) == "REFUSED"


@pytest.mark.parametrize(("s2", "expected"), [(0.75 + LINES.s2_excess - 1e-9, G.PASS), (0.75 + LINES.s2_excess + 1e-6, G.REFUSE), (0.74, G.PASS)])
def test_spin_contamination_at_its_line(s2: float, expected: str) -> None:
    record = changed(["reference", "s2"], s2)
    for pair in record["displacements"]:
        pair["s2_plus"] = pair["s2_minus"] = s2
    assert verdict_of(record, "R2") == expected


def test_a_triplet_is_read_against_its_own_expectation() -> None:
    record = changed(["two_s"], 2)
    record["reference"]["s2"] = 2.05
    for pair in record["displacements"]:
        pair["s2_plus"] = pair["s2_minus"] = 2.05
    assert verdict_of(record, "R2") == G.PASS


@pytest.mark.parametrize(("drift", "expected"), [(LINES.s2_drift * 0.99, G.PASS), (LINES.s2_drift * 1.01, G.REFUSE)])
@pytest.mark.parametrize("side", ["s2_plus", "s2_minus"])
def test_a_spin_jump_at_one_displaced_point_refuses(drift: float, expected: str, side: str) -> None:
    record = changed(["displacements", 2, side], 0.78 + drift)
    finding = next(f for f in G.read(record) if f.rule.startswith("D1"))
    assert finding.verdict == expected
    assert "q2" in finding.detail


@pytest.mark.parametrize(("gap", "expected"), [(LINES.energy_gradient * 0.99, G.PASS), (LINES.energy_gradient * 1.01, G.REFUSE), (0.0, G.PASS)])
def test_the_energy_route_to_the_reference_gradient_at_its_line(gap: float, expected: str) -> None:
    assert verdict_of(changed(["energy_route_gradient"], gap), "D2") == expected


def test_the_energy_route_line_is_the_runners() -> None:
    runner = (Path(__file__).resolve().parents[1] / "probes" / "e8_cc_hessian_fd.py").read_text(encoding="utf-8")
    stated = re.search(r"^ENERGY_GRAD_LIMIT = (\S+)", runner, flags=re.MULTILINE)
    assert stated is not None
    assert float(stated.group(1)) == LINES.energy_gradient


def test_no_displacement_is_unchecked_and_the_record_incomplete() -> None:
    findings = G.read(changed(["displacements"], []))
    assert [f.verdict for f in findings if f.rule[0] == "D"] == [G.UNCHECKED, G.UNCHECKED]
    assert G.verdict(findings) == "INCOMPLETE"


@pytest.mark.parametrize(("asymmetry", "expected"), [(LINES.asymmetry * 0.99, G.PASS), (LINES.asymmetry * 1.01, G.REFUSE)])
def test_hessian_asymmetry_at_its_line(asymmetry: float, expected: str) -> None:
    assert verdict_of(changed(["hessian", "asymmetry"], asymmetry), "H1") == expected


def test_an_imaginary_frequency_refuses() -> None:
    assert verdict_of(changed(["hessian", "imaginary"], 1), "H2") == G.REFUSE


def test_too_few_rohf_modes_is_unchecked_even_when_they_agree() -> None:
    record = good()
    record["rohf_modes"] = record["rohf_modes"][: LINES.rohf_modes_min - 1]
    assert verdict_of(record, "S1") == G.UNCHECKED
    assert G.verdict(G.read(record, WITH_LINE)) == "INCOMPLETE"


@pytest.mark.parametrize(("shift", "expected"), [(LINES.rohf_shift - 0.01, G.PASS), (LINES.rohf_shift + 0.01, G.REFUSE), (-LINES.rohf_shift - 0.01, G.REFUSE)])
def test_the_rohf_route_at_its_line(shift: float, expected: str) -> None:
    record = good()
    record["rohf_modes"][3]["omega_rohf"] = record["rohf_modes"][3]["omega_uhf"] + shift
    assert verdict_of(record, "S1") == expected


def test_a_refusal_outranks_an_unchecked_rule() -> None:
    record = changed(["rohf_modes"], [])
    record["hessian"]["imaginary"] = 2
    assert G.verdict(G.read(record)) == "REFUSED"


@pytest.mark.parametrize(
    ("path", "value"),
    [
        (["two_s"], 0),
        (["two_s"], None),
        (["reference"], None),
        (["reference", "s2"], math.nan),
        (["reference", "s2"], "0.78"),
        (["reference", "s2"], True),
        (["reference", "orbital_hessian"], None),
        (["displacements", 1, "orbital_hessian_p"], "0.02"),
        (["reference", "uhf_stable"], 1),
        (["displacements"], None),
        (["displacements", 0], "q0"),
        (["displacements", 0, "s2_minus"], math.inf),
        (["energy_route_gradient"], -1e-6),
        (["energy_route_gradient"], None),
        (["hessian", "asymmetry"], -1e-5),
        (["hessian", "imaginary"], -1),
        (["rohf_modes"], None),
        (["rohf_modes", 0, "omega_rohf"], 0.0),
        (["rohf_modes", 0, "omega_uhf"], -30.0),
    ],
)
def test_a_record_the_rule_cannot_read_raises_instead_of_judging(path: list[Any], value: Any) -> None:
    with pytest.raises(G.RecordError):
        G.read(changed(path, value))


@pytest.mark.parametrize("key", ["s2_plus", "s2_minus"])
def test_a_missing_displacement_field_raises(key: str) -> None:
    record = good()
    del record["displacements"][0][key]
    with pytest.raises(G.RecordError, match=key):
        G.read(record)


def test_a_record_that_is_not_an_object_raises() -> None:
    with pytest.raises(G.RecordError):
        G.read([good()])  # type: ignore[arg-type]  the wrong type is the point


def test_the_command_line_accepts_only_when_every_record_is_accepted(tmp_path: Path, capsys: pytest.CaptureFixture[str],
                                                                     monkeypatch: pytest.MonkeyPatch) -> None:
    fine, flipped = tmp_path / "fine.json", tmp_path / "flipped.json"
    fine.write_text(json.dumps(good()), encoding="utf-8")
    flipped.write_text(json.dumps(changed(["hessian", "imaginary"], 1)), encoding="utf-8")
    monkeypatch.setattr(G, "REGISTERED", WITH_LINE)
    assert G.main([str(fine)]) == 0
    assert G.main([str(fine), str(flipped)]) == 1
    printed = capsys.readouterr().out
    assert "fine.json: ACCEPTED" in printed
    assert "flipped.json: REFUSED" in printed
