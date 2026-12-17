"""The open-shell anchor read rule on synthetic records: every rule's switch, both sides of every line, incomplete records, and
records it must not read."""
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
WITH_LINE = dataclasses.replace(LINES, orbital_hessian_lowest=5e-3)
PROBES = Path(__file__).resolve().parents[1] / "probes"
N_PAIRS = 4


def pair(i: int) -> dict[str, Any]:
    return {"label": f"q{i}", "s2_p": 0.781, "s2_m": 0.779, "orbital_hessian_lowest_p": 0.020 + i * 1e-3, "orbital_hessian_lowest_m": 0.022,
            "cphf_residual_p": 2e-8, "cphf_residual_m": 3e-8}


def good() -> dict[str, Any]:
    """A doublet cation's complete record with every rule comfortably inside its line."""
    return {
        "two_s": 1,
        "expected_pairs": N_PAIRS,
        "reference": {"s2": 0.78, "orbital_hessian_lowest": 0.021, "cphf_residual": 1e-8},
        "displacements": [pair(i) for i in range(N_PAIRS)],
        "energy_route": {"max_grad_diff": 3e-6, "n_coordinates": N_PAIRS},
        "hessian_status": "VALID",
        "rohf_modes": [{"mode": 3 * i, "omega_uhf": 400.0 + 300 * i, "omega_rohf": 400.5 + 300 * i} for i in range(LINES.rohf_modes_min)],
    }


def changed(path: list[Any], value: Any) -> dict[str, Any]:
    record = copy.deepcopy(good())
    holder = record
    for key in path[:-1]:
        holder = holder[key]
    holder[path[-1]] = value
    return record


def finding(record: dict[str, Any], rule: str, lines: G.Lines = WITH_LINE) -> G.Finding:
    return next(f for f in G.read(record, lines) if f.rule.startswith(rule))


def test_a_good_record_is_accepted_with_every_rule_passing_once_the_instability_line_exists() -> None:
    findings = G.read(good(), WITH_LINE)
    assert [f.rule[:2] for f in findings] == ["R2", "D1", "R3", "R4", "D2", "H1", "S1"]
    assert {f.verdict for f in findings} == {G.PASS}
    assert G.verdict(findings) == "ACCEPTED"


def test_without_a_registered_instability_line_no_record_is_accepted() -> None:
    assert LINES.orbital_hessian_lowest is None
    findings = G.read(good())
    assert finding(good(), "R3", LINES).verdict == G.UNCHECKED
    assert G.verdict(findings) == "INCOMPLETE"


# ---- each rule at its line

@pytest.mark.parametrize(("s2", "expected"), [(0.75 + LINES.s2_excess - 1e-9, G.PASS), (0.75 + LINES.s2_excess + 1e-6, G.REFUSE), (0.745, G.PASS)])
def test_spin_contamination_at_its_line(s2: float, expected: str) -> None:
    record = changed(["reference", "s2"], s2)
    assert finding(record, "R2").verdict == expected


def test_a_triplet_is_read_against_its_own_expectation() -> None:
    record = changed(["two_s"], 2)
    record["reference"]["s2"] = 2.05
    assert finding(record, "R2").verdict == G.PASS


def test_a_spin_far_below_the_exact_value_is_a_wrong_record() -> None:
    with pytest.raises(G.RecordError, match="below S"):
        G.read(changed(["reference", "s2"], 0.10))


@pytest.mark.parametrize(("drift", "expected"), [(LINES.s2_drift * 0.99, G.PASS), (LINES.s2_drift * 1.01, G.REFUSE)])
@pytest.mark.parametrize("side", ["s2_p", "s2_m"])
def test_a_spin_jump_at_one_displaced_point_refuses_and_is_named(drift: float, expected: str, side: str) -> None:
    found = finding(changed(["displacements", 2, side], 0.78 + drift), "D1")
    assert found.verdict == expected
    assert f"q2 {side[-1]}" in found.detail


@pytest.mark.parametrize(("where", "expected_at"), [(["reference", "orbital_hessian_lowest"], "the reference"),
                                                    (["displacements", 2, "orbital_hessian_lowest_m"], "q2 m")])
def test_a_point_near_an_orbital_instability_refuses_and_is_named(where: list[Any], expected_at: str) -> None:
    found = finding(changed(where, 4e-3), "R3")
    assert found.verdict == G.REFUSE
    assert expected_at in found.detail


@pytest.mark.parametrize(("residual", "expected"), [(LINES.cphf_residual * 0.99, G.PASS), (LINES.cphf_residual * 1.01, G.REFUSE)])
@pytest.mark.parametrize("where", [["reference", "cphf_residual"], ["displacements", 1, "cphf_residual_p"]])
def test_the_orbital_response_residual_at_its_line(residual: float, expected: str, where: list[Any]) -> None:
    assert finding(changed(where, residual), "R4").verdict == expected


@pytest.mark.parametrize(("gap", "expected"), [(LINES.energy_gradient * 0.99, G.PASS), (LINES.energy_gradient * 1.01, G.REFUSE), (0.0, G.PASS)])
def test_the_energy_route_to_the_reference_gradient_at_its_line(gap: float, expected: str) -> None:
    assert finding(changed(["energy_route", "max_grad_diff"], gap), "D2").verdict == expected


@pytest.mark.parametrize(("status", "expected"), [("VALID", G.PASS), ("INVALID", G.REFUSE), ("IMAGINARY", G.REFUSE), (None, G.UNCHECKED)])
def test_the_runners_verdict_on_the_hessian_is_taken_over(status: str | None, expected: str) -> None:
    assert finding(changed(["hessian_status"], status), "H1").verdict == expected


@pytest.mark.parametrize(("shift", "expected"), [(LINES.rohf_shift - 0.01, G.PASS), (LINES.rohf_shift + 0.01, G.REFUSE), (-LINES.rohf_shift - 0.01, G.REFUSE)])
def test_the_rohf_route_at_its_line(shift: float, expected: str) -> None:
    record = good()
    record["rohf_modes"][3]["omega_rohf"] = record["rohf_modes"][3]["omega_uhf"] + shift
    assert finding(record, "S1").verdict == expected


# ---- one implementation of the runner's constants

def test_the_energy_route_line_is_the_runners() -> None:
    stated = re.search(r"^ENERGY_GRAD_LIMIT = (\S+)", (PROBES / "e8_cc_hessian_fd.py").read_text(encoding="utf-8"), flags=re.MULTILINE)
    assert stated is not None
    assert float(stated.group(1)) == LINES.energy_gradient


def test_the_hessian_statuses_are_the_checks_own() -> None:
    checks = (PROBES / "e8_hessian_checks.py").read_text(encoding="utf-8")
    assert set(re.findall(r'status = "([A-Z]+)"', checks)) | set(re.findall(r'"status": "([A-Z]+)"', checks)) == G.HESSIAN_STATUSES


# ---- incomplete records pass nothing vacuously

def test_missing_displaced_pairs_leave_the_rules_over_points_unchecked() -> None:
    record = good()
    record["displacements"] = record["displacements"][:1]
    record["energy_route"]["n_coordinates"] = 1
    findings = G.read(record, WITH_LINE)
    assert {f.rule[:2]: f.verdict for f in findings} == {"R2": G.PASS, "D1": G.UNCHECKED, "R3": G.UNCHECKED, "R4": G.UNCHECKED,
                                                         "D2": G.UNCHECKED, "H1": G.PASS, "S1": G.PASS}
    assert "1 of 4 displaced pairs" in finding(record, "D1").detail
    assert G.verdict(findings) == "INCOMPLETE"


def test_a_refusal_is_not_hidden_by_an_incomplete_record() -> None:
    record = good()
    record["displacements"] = record["displacements"][:2]
    record["displacements"][1]["cphf_residual_m"] = LINES.cphf_residual * 3
    record["energy_route"] = {"max_grad_diff": LINES.energy_gradient * 3, "n_coordinates": 2}
    assert finding(record, "R4").verdict == G.REFUSE
    assert finding(record, "D2").verdict == G.REFUSE
    assert G.verdict(G.read(record, WITH_LINE)) == "REFUSED"


def test_an_energy_route_over_fewer_coordinates_than_planned_is_unchecked() -> None:
    assert finding(changed(["energy_route", "n_coordinates"], N_PAIRS - 1), "D2").verdict == G.UNCHECKED


def test_too_few_rohf_modes_is_unchecked_even_when_they_agree() -> None:
    record = good()
    record["rohf_modes"] = record["rohf_modes"][: LINES.rohf_modes_min - 1]
    assert finding(record, "S1").verdict == G.UNCHECKED
    assert G.verdict(G.read(record, WITH_LINE)) == "INCOMPLETE"


def test_a_refusal_outranks_an_unchecked_rule() -> None:
    record = changed(["rohf_modes"], [])
    record["hessian_status"] = "IMAGINARY"
    assert G.verdict(G.read(record)) == "REFUSED"


# ---- records the rule must not read

@pytest.mark.parametrize(
    ("path", "value"),
    [
        (["two_s"], 0),
        (["two_s"], None),
        (["two_s"], 1.9),
        (["two_s"], True),
        (["expected_pairs"], N_PAIRS - 1),          # more pairs in the record than planned
        (["expected_pairs"], 4.0),
        (["displacements", 0, "label"], "  "),
        (["expected_pairs"], None),
        (["reference"], None),
        (["reference", "s2"], math.nan),
        (["reference", "s2"], "0.78"),
        (["reference", "s2"], True),
        (["reference", "orbital_hessian_lowest"], None),
        (["reference", "cphf_residual"], -1e-9),
        (["reference", "scf_converged"], True),      # an entry the record does not have
        (["displacements"], None),
        (["displacements", 0], "q0"),
        (["displacements", 0, "label"], None),
        (["displacements", 0, "label"], "q1"),       # a label twice
        (["displacements", 0, "s2_m"], math.inf),
        (["displacements", 1, "orbital_hessian_lowest_p"], "0.02"),
        (["displacements", 1, "s2_plus"], 0.78),     # a misspelt entry
        (["energy_route"], None),
        (["energy_route", "max_grad_diff"], -1e-6),
        (["energy_route", "n_coordinates"], N_PAIRS + 1),
        (["energy_route", "n_coordinates"], 3.5),
        (["hessian_status"], "valid"),
        (["hessian_status"], 0),
        (["rohf_modes"], None),
        (["rohf_modes", 0, "omega_rohf"], 0.0),
        (["rohf_modes", 0, "omega_uhf"], -30.0),
        (["rohf_modes", 1, "mode"], 0),              # a mode twice
        (["rohf_modes", 1, "mode"], 2.5),
        (["imaginary"], 0),                          # an unknown top-level entry
    ],
)
def test_a_record_the_rule_cannot_read_raises_instead_of_judging(path: list[Any], value: Any) -> None:
    with pytest.raises(G.RecordError):
        G.read(changed(path, value), WITH_LINE)


@pytest.mark.parametrize("key", ["s2_p", "cphf_residual_m", "orbital_hessian_lowest_p"])
def test_a_missing_displacement_field_raises_and_is_named(key: str) -> None:
    record = good()
    del record["displacements"][0][key]
    with pytest.raises(G.RecordError, match=key):
        G.read(record)


@pytest.mark.parametrize("key", ["two_s", "expected_pairs", "reference", "displacements", "energy_route", "hessian_status", "rohf_modes"])
def test_a_missing_top_level_entry_raises(key: str) -> None:
    record = good()
    del record[key]
    with pytest.raises(G.RecordError):
        G.read(record)


def test_a_record_without_a_planned_pair_raises_even_when_everything_else_would_pass() -> None:
    record = good()
    record.update(expected_pairs=0, displacements=[])
    record["energy_route"]["n_coordinates"] = 0
    with pytest.raises(G.RecordError, match="no displaced pair was planned"):
        G.read(record, WITH_LINE)


def test_a_record_that_is_not_an_object_raises() -> None:
    with pytest.raises(G.RecordError):
        G.read([good()])  # type: ignore[arg-type]  the wrong type is the point


# ---- the record built from a run folder

def line(label: str, s2: float = 0.78, **more: float) -> dict[str, Any]:
    return {"point": label, "s2": s2, "orbital_hessian_lowest": 0.02, "cphf_residual": 1e-8, "stability_rounds": 0, "e_hf": -1.0,
            "e_ccsd": -0.2, "e_t": -0.01, "seconds_lambda": 3.0, "seconds_gradient": 4.0, **more}


ROUTE = {"max_grad_diff": 3e-6, "n_coordinates": 2, "passed": True, "worst_coordinate": 5}
PLANNED = ["02", "05"]
RUN_LINES = [line("reference"), line("02_p", 0.781), line("02_m", 0.779), line("05_p"), line("05_m")]


def test_a_finished_run_gives_a_record_the_rule_reads_as_incomplete_for_the_second_route_only() -> None:
    record = G.record_from_run(1, PLANNED, RUN_LINES, ROUTE, "VALID")
    assert record["expected_pairs"] == 2
    assert [p["label"] for p in record["displacements"]] == PLANNED
    assert record["displacements"][0]["s2_p"] == 0.781
    assert record["energy_route"] == {"max_grad_diff": 3e-6, "n_coordinates": 2}
    verdicts = {f.rule[:2]: f.verdict for f in G.read(record, WITH_LINE)}
    assert verdicts == {"R2": G.PASS, "D1": G.PASS, "R3": G.PASS, "R4": G.PASS, "D2": G.PASS, "H1": G.PASS, "S1": G.UNCHECKED}


def test_a_point_computed_twice_counts_by_its_last_line() -> None:
    record = G.record_from_run(1, PLANNED, [*RUN_LINES, line("reference", 0.80), line("05_m", 0.90)], ROUTE, "VALID")
    assert record["reference"]["s2"] == 0.80
    assert record["displacements"][1]["s2_m"] == 0.90


def test_a_half_computed_pair_is_not_a_pair_and_leaves_the_record_incomplete() -> None:
    record = G.record_from_run(1, PLANNED, RUN_LINES[:4], {**ROUTE, "n_coordinates": 1}, None)
    assert [p["label"] for p in record["displacements"]] == ["02"]
    assert finding(record, "D1").verdict == G.UNCHECKED
    assert finding(record, "H1").verdict == G.UNCHECKED


@pytest.mark.parametrize(("lines", "problem"), [
    (RUN_LINES[1:], "no diagnostics line of the reference"),
    ([*RUN_LINES, line("2_p")], "neither the reference nor a planned"),
    ([*RUN_LINES, line("02_x")], "neither the reference nor a planned"),
    ([*RUN_LINES, line(None)], "neither the reference nor a planned"),      # type: ignore[arg-type]  a wrong label is the point
    ([*RUN_LINES, {k: v for k, v in line("05_m").items() if k != "s2"}], "'s2' is missing"),
    ([*RUN_LINES, line("05_m", s2=float("nan"))], "not a finite number"),
    ([*RUN_LINES, line("02_p", surprise=1.0)], "unknown entries"),
    ([*RUN_LINES, "02_p"], "not an object"),
])
def test_a_line_the_builder_cannot_place_raises(lines: list[Any], problem: str) -> None:
    with pytest.raises(G.RecordError, match=problem):
        G.record_from_run(1, PLANNED, lines, ROUTE, "VALID")


def test_another_runs_points_in_the_folder_are_refused_not_dropped() -> None:
    for stray in ("07_p", "113_m"):
        with pytest.raises(G.RecordError, match="neither the reference nor a planned coordinate"):
            G.record_from_run(1, PLANNED, [*RUN_LINES, line(stray)], ROUTE, "VALID")


def test_the_labels_have_one_implementation() -> None:
    assert (G.pair_label(2), G.point_label(2, "p"), G.point_label(113, "m")) == ("02", "02_p", "113_m")
    assert all(G.POINT_LABEL.fullmatch(G.point_label(k, sign)) for k in (0, 7, 99, 100) for sign in G.SIGNS)
    with pytest.raises(ValueError, match="'p' or 'm'"):
        G.point_label(2, "x")


def test_the_points_file_is_read_or_named_as_unreadable(tmp_path: Path) -> None:
    path = tmp_path / "open_shell_points.jsonl"
    with pytest.raises(G.RecordError, match=r"no points file open_shell_points\.jsonl"):
        G.read_point_lines(path)
    path.write_text(json.dumps(line("reference")) + "\n\n" + json.dumps(line("02_p")) + "\n", encoding="utf-8")
    assert [entry["point"] for entry in G.read_point_lines(path)] == ["reference", "02_p"]
    path.write_text(json.dumps(line("reference")) + '\n{"point": "02_p", "s2": 0.7', encoding="utf-8")      # killed while writing
    with pytest.raises(G.RecordError, match="not JSON"):
        G.read_point_lines(path)


def test_the_builder_knows_every_entry_of_a_points_diagnostics() -> None:
    source = (PROBES / "open_shell_cc.py").read_text(encoding="utf-8")
    block = source[source.index("class Diagnostics:"): source.index("def as_record")]
    assert set(re.findall(r"^    (\w+): (?:float|int)$", block, flags=re.MULTILINE)) == set(G.POINT_KEYS) | G.EXTRA_POINT_KEYS


# ---- the lines themselves

@pytest.mark.parametrize("bad", [dict(s2_excess=math.nan), dict(orbital_hessian_lowest=math.nan), dict(cphf_residual=0.0),
                                 dict(energy_gradient=-1e-5), dict(rohf_modes_min=2.5), dict(s2_drift=True), dict(rohf_shift="2")])
def test_lines_are_checked_when_built(bad: dict[str, Any]) -> None:
    with pytest.raises(ValueError, match="line '"):
        dataclasses.replace(LINES, **bad)


# ---- the command line

def test_the_command_line_accepts_only_when_every_record_is_accepted(tmp_path: Path, capsys: pytest.CaptureFixture[str],
                                                                     monkeypatch: pytest.MonkeyPatch) -> None:
    fine, flipped = tmp_path / "fine.json", tmp_path / "flipped.json"
    fine.write_text(json.dumps(good()), encoding="utf-8")
    flipped.write_text(json.dumps(changed(["hessian_status"], "IMAGINARY")), encoding="utf-8")
    assert G.main([str(fine)]) == 1, "under the registered lines R3 has no line, so nothing is accepted"
    assert "fine.json: INCOMPLETE" in capsys.readouterr().out
    monkeypatch.setattr(G, "REGISTERED", WITH_LINE)
    assert G.main([str(fine)]) == 0
    assert G.main([str(fine), str(flipped)]) == 1
    printed = capsys.readouterr().out
    assert "fine.json: ACCEPTED" in printed
    assert "flipped.json: REFUSED" in printed
