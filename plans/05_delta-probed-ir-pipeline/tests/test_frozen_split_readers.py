"""A network of a frozen split is refused by every reader of the e6 split's hold-outs (TASKS 455): its test molecules are read
once, by the split's registered read, and none of these readers knows its sets. On made-up checkpoints; no corpus is loaded."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

torch = pytest.importorskip("torch")
PLAN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLAN / "probes"))
sys.path.insert(0, str(PLAN / "modules" / "05_support_predictor" / "m05"))
import frozen_split as FS  # noqa: E402
import model_registry as MR  # noqa: E402
import network_kind as NK  # noqa: E402

FROZEN = {"lr": 1e-3, "split": "frozen", "split_dir": "corpus/split_2026-12-20", NK.FIELD: NK.MEASUREMENT}
E6 = {"lr": 1e-3, "split": "e6", NK.FIELD: NK.MEASUREMENT}
REFUSAL = r"m\.pt was trained under the frozen split corpus/split_2026-12-20"


def checkpoint(path: Path, args: dict | None) -> Path:
    torch.save({"train_ids": ["A_x"]} if args is None else {"args": args, "train_ids": ["A_x"]}, path)
    return path


def test_the_guard_refuses_a_frozen_split_and_names_the_reading():
    with pytest.raises(FS.FrozenSplitNetworkError, match=REFUSAL + r": its error on set a would pick"):
        FS.refuse_checkpoint({"args": FROZEN}, "m.pt", "its error on set a")


@pytest.mark.parametrize("ck", [{"args": E6}, {"args": {"lr": 1e-3}}, {"args": None}, {}, None, {"args": {"split": "layerB"}}],
                         ids=["e6", "from before the option", "args None", "no args", "not a checkpoint", "layerB"])
def test_the_guard_passes_every_other_checkpoint(ck):
    FS.refuse_checkpoint(ck, "m.pt", "its error on set a")


def test_the_registrys_gate_reads_the_files_themselves(tmp_path):
    e6 = checkpoint(tmp_path / "e6.pt", E6)
    old = checkpoint(tmp_path / "old.pt", None)
    MR.require_e6_split([e6, old], "its product error on the hold-outs")
    with pytest.raises(SystemExit, match=REFUSAL + r": its product error on the hold-outs would pick"):
        MR.require_e6_split([e6, checkpoint(tmp_path / "m.pt", FROZEN)], "its product error on the hold-outs")


def test_the_evaluator_refuses_before_the_corpus_is_loaded(tmp_path, monkeypatch):
    import rungC_eval_saved as EV

    def load_corpus(*_args, **_kwargs):
        raise AssertionError("the corpus was loaded")

    model = tmp_path / "m.pt"
    monkeypatch.setattr(EV.MR, "require_carried", lambda *_a, **_k: "carried")
    monkeypatch.setattr(EV, "load_corpus", load_corpus)
    monkeypatch.setattr(sys, "argv", ["rungC_eval_saved.py", str(model), str(tmp_path / "read"), "--allow-any-model"])
    monkeypatch.setattr(EV, "load_hybrid_model", lambda _path: (None, {"args": FROZEN}))
    with pytest.raises(SystemExit, match=REFUSAL + r": this evaluator's read would pick"):
        EV.main()
    monkeypatch.setattr(EV, "load_hybrid_model", lambda _path: (None, {"args": E6}))
    monkeypatch.setattr(EV, "tensor_config", lambda _ck: (_ for _ in ()).throw(RuntimeError("past the guard")))
    with pytest.raises(RuntimeError, match="past the guard"):         # an e6 network goes on to its read
        EV.main()
    assert list(tmp_path.iterdir()) == []          # no record, no cache folder


def test_the_product_error_read_refuses_before_a_molecule_is_read(tmp_path, monkeypatch):
    import product_error_read as PER

    def holdout_sets(*_args, **_kwargs):
        raise AssertionError("the hold-outs were read")

    model = checkpoint(tmp_path / "m.pt", FROZEN)
    (tmp_path / "corpus" / "molecules").mkdir(parents=True)
    monkeypatch.setattr(PER, "inputs", lambda _cfg: PER.Inputs(models=(model,), stem="m", records=[], clean=None, version="x"))
    monkeypatch.setattr(PER, "holdout_sets", holdout_sets)
    with pytest.raises(SystemExit, match=REFUSAL + r": its product error on the hold-outs would pick"):
        PER.main(["--m05", str(tmp_path), "--out", str(tmp_path / "out.json")])
    assert not (tmp_path / "out.json").exists()


@pytest.mark.parametrize("script", ["engine_check.py", "rungC_low_modes_noise.py", "pipeline_vs_corpus.py", "product_error_read.py"])
def test_every_reader_of_a_hold_out_error_calls_the_gate_beside_decision_66s(script):
    text = (PLAN / "probes" / script).read_text(encoding="utf-8")
    assert text.count("MR.require_e6_split(") == text.count("MR.require_measurement(") >= 1
