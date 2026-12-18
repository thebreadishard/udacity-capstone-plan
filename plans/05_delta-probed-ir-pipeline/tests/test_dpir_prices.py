"""The price table (`src/dpir/prices.py`): every step sourced and its euros the hours times the machine's list price, the anchor's line the sum
of its measured parts with the seconds of the record the run logs gave, and the cost line of a run that already happened. Moved here
from module 08's own tests (TASKS 422 step 4)."""
from __future__ import annotations

import json
import re

from dpir import prices
from pin_tools import PLAN

# a file of the repository inside a source line: a name with one of the extensions the sources use, with or without folders, and
# with * where the source names several files (worker_*.log)
REPO_FILE = re.compile(r"(?<![\w/.*-])((?:[\w.-]+/)*[\w.*-]+\.(?:md|json|log|txt|csv|py))(?![\w/])")
ANCHOR_EUR = 5.83                       # the anchor's price that module 08's officer sentences were pinned on


def test_price_table_is_sourced_and_arithmetic():
    for m in prices.MACHINES.values():
        assert m["source"] and m["eur_per_hour"] >= 0
    for step in prices.STEPS:
        p = prices.step_price(step)
        assert p["source"] and p["measured_on"] and abs(p["eur_ex_vat"] - round(p["hours"] * prices.MACHINES[p["machine"]]["eur_per_hour"], 2)) < 0.011
        named = REPO_FILE.findall(p["source"])
        assert named, f"{step} names no file as its source"
        for path in named:
            assert any(found.is_file() for found in PLAN.glob(path)), f"{step} names {path} as its source and no such file is in the repository"
    assert prices.host_class("ubuntu-32gb-hel1-18") == "CPX62" and prices.host_class("Asus18") == "laptop"
    assert prices.host_class("ubuntu-128gb-hel1-2") == "CCX53"


def test_the_anchors_price_is_the_sum_of_its_measured_parts():
    anchor = prices.anchor_price()
    parts = [prices.step_price(step) for _, step in prices.ANCHOR_PARTS]
    assert anchor["parts"] == parts and [p["machine"] for p in parts] == ["CPX62", "CCX53"]
    assert anchor["eur_ex_vat"] == round(sum(p["eur_ex_vat"] for p in parts), 2) == ANCHOR_EUR
    assert abs(anchor["hours"] - sum(p["hours"] for p in parts)) < 0.011
    assert "two-route checks" in anchor["note"] and "larger molecule costs more" in anchor["note"]
    assert prices.ANCHOR_STEP not in prices.STEPS and "anchor_e8_cc_hessian_naphthalene" not in prices.STEPS


def test_the_anchors_seconds_are_the_records():
    """The table types the seconds; the record `probes/anchor_price_from_logs.py` wrote from the run logs holds the same ones."""
    record = json.loads((PLAN / prices.ANCHOR_RECORD).read_text(encoding="utf-8"))
    cc, mp2 = record["cc_dz_hessian"], record["mp2_basis_step"]
    assert cc["n_atoms"] == prices.ANCHOR_ATOMS == prices.anchor_price()["measured_atoms"]
    assert (cc["machine_seconds"], cc["machine"]) == (prices.CC_RUN_S, prices.STEPS["anchor_cc_dz_hessian_naphthalene"]["machine"])
    assert cc["reference"]["two_route_checks_sum_s"] == prices.CC_TWO_ROUTE_CHECKS_S and cc["parts"]["lost_before_relaunch_s"] == prices.CC_LOST_S
    assert (mp2["job_seconds"], mp2["machine_seconds"], mp2["lanes_sharing"]) == (prices.MP2_JOB_S, prices.MP2_CHARGED_S, [4])


def test_a_run_that_happened_is_priced_by_its_machine_or_said_to_be_unpriced():
    line = prices.price_of_run(7200.04, "ubuntu-32gb-hel1-18")
    assert (line["machine_class"], line["seconds"], line["hours"]) == ("CPX62", 7200.0, 2.0)
    assert line["eur_ex_vat"] == prices.eur(2.0, "CPX62") and line["source"] == prices.MACHINES["CPX62"]["source"]
    unknown = prices.price_of_run(60.0, "somewhere-else")
    assert (unknown["machine_class"], unknown["eur_ex_vat"]) == ("unknown", None) and "not in the price table" in unknown["source"]
