"""The pre-commit path guard: run scratch and live run directories are refused; a frozen copy in module 08's snapshot is not live."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import check_staged_paths as guard

MODULE_08 = "plans/05_delta-probed-ir-pipeline/modules/08_industry_synthesis"
CORPUS_FILE = "modules/05_support_predictor/corpus/molecules/A_8448043181/geometry.json"


@pytest.mark.parametrize("path", [
    f"plans/05_delta-probed-ir-pipeline/{CORPUS_FILE}",
    "plans/05_delta-probed-ir-pipeline/modules/05_support_predictor/corpus/molecules_symmetrized/A_1/geometry.json",
    "plans/05_delta-probed-ir-pipeline/probes/results_vpt2/benzene_vpt2_psi4.out",
    "somewhere/timer.dat",
    f"{MODULE_08}/snapshot/probes/results_vpt2/psi4.out",           # scratch stays scratch, also inside the snapshot
    f"plans/05_delta-probed-ir-pipeline/modules/07_agentic_workflows/snapshot/{CORPUS_FILE}",   # only module 08 has a snapshot
])
def test_scratch_and_live_run_directories_are_refused(path: str, capsys: pytest.CaptureFixture[str]) -> None:
    assert guard.main([path]) == 1
    assert path in capsys.readouterr().out


@pytest.mark.parametrize("path", [
    f"{MODULE_08}/snapshot/{CORPUS_FILE}",
    f"{MODULE_08}\\snapshot\\{CORPUS_FILE}",
    f"{MODULE_08}/m08/officer.py",
])
def test_a_frozen_corpus_copy_and_ordinary_files_pass(path: str) -> None:
    assert guard.main([path]) == 0
