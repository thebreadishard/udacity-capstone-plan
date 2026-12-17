"""m05/followup_reads.py: the two readers the report's section 'What Followed' uses return the committed record's numbers, and None for
an absent record."""
import importlib.util
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "modules" / "05_support_predictor" / "m05" / "followup_reads.py"
spec = importlib.util.spec_from_file_location("followup_reads", SCRIPT)
reads = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reads)

EQUIVARIANT = "E7_rungC_carried_kd_750_saved_2026-10-02"


def test_absent_records_read_as_none():
    assert reads.record("no_such_record.json") is None
    assert reads.seed_mean("no_such_record", 750) is None


def test_the_equivariant_network_as_the_report_quotes_it():
    rec = reads.record(f"{EQUIVARIANT}.json")
    assert rec["pool"] == 750 and len(rec["holdout_a"]) == 10 and len(rec["holdout_b"]) == 39
    assert reads.seed_mean(EQUIVARIANT, 750) == pytest.approx(0.22, abs=0.005)
    assert reads.seed_mean(EQUIVARIANT, 750, "a", "corrected_freq_rms") == pytest.approx(2.7, abs=0.05)
    assert reads.seed_mean(EQUIVARIANT, 750, "b", "corrected_freq_rms") == pytest.approx(3.6, abs=0.05)
