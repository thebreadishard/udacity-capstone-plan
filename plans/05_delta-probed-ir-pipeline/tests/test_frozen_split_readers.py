"""A network of a frozen split is refused by the readers of the e6 split's hold-outs and of molecules named by hand (TASKS 455):
its test molecules are read once, by the split's registered read, and none of these readers knows its sets. On made-up
checkpoints; no corpus is loaded."""
from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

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
REFUSAL = r"m\.pt was trained under the frozen split corpus/split_2026-12-20: "


def checkpoint(path: Path, args: dict | None) -> Path:
    torch.save({"train_ids": ["A_x"]} if args is None else {"args": args, "train_ids": ["A_x"]}, path)
    return path


def never(what: str):
    """A stand-in for a step that must not be reached."""
    def reached(*_args, **_kwargs):
        raise AssertionError(what)
    return reached


def test_the_guard_refuses_a_frozen_split_and_names_the_reading():
    with pytest.raises(FS.FrozenSplitNetworkError, match=REFUSAL + "its error on set a is refused, because this reader takes"):
        FS.refuse_checkpoint({"args": FROZEN}, "m.pt", "its error on set a")


@pytest.mark.parametrize("ck", [{"args": E6}, {"args": {"lr": 1e-3}}, {"args": None}, {}, {"args": {"split": "layerB"}}],
                         ids=["e6", "from before the option", "args None", "no args", "layerB"])
def test_the_guard_passes_every_other_checkpoint(ck):
    FS.refuse_checkpoint(ck, "m.pt", "its error on set a")


def test_the_guard_does_not_pass_what_is_no_checkpoint():
    with pytest.raises(TypeError, match=r"m\.pt: a checkpoint is a mapping, not NoneType"):
        FS.refuse_checkpoint(None, "m.pt", "its error on set a")


def test_the_registrys_gate_reads_the_files_themselves(tmp_path):
    e6 = checkpoint(tmp_path / "e6.pt", E6)
    old = checkpoint(tmp_path / "old.pt", None)
    MR.require_e6_split([e6, old], "its product error on the hold-outs")
    with pytest.raises(SystemExit, match=REFUSAL + "its product error on the hold-outs is refused"):
        MR.require_e6_split([e6, checkpoint(tmp_path / "m.pt", FROZEN)], "its product error on the hold-outs")


def test_the_evaluator_refuses_before_the_corpus_is_loaded(tmp_path, monkeypatch):
    """The corpus load is the first step after the guard that the stubs leave standing: an e6 network reaches it, a frozen one
    does not — with a file of ids named by hand as well."""
    import rungC_eval_saved as EV

    def load_corpus(*_args, **_kwargs):
        raise RuntimeError("the corpus is loaded")

    model = tmp_path / "m.pt"
    ids = tmp_path / "ids.txt"
    ids.write_text("A_x\n", encoding="utf-8")
    argv = ["rungC_eval_saved.py", str(model), str(tmp_path / "read"), "--allow-any-model"]
    monkeypatch.setattr(EV.MR, "require_carried", lambda *_a, **_k: "carried")
    monkeypatch.setattr(EV, "tensor_config", lambda _ck: SimpleNamespace(primitives=None, symmetrize=False))
    monkeypatch.setattr(EV, "load_corpus", load_corpus)
    for extra in ([], ["--named-sets-only", "--eval-ids-file", f"mine={ids}"]):
        monkeypatch.setattr(sys, "argv", argv + extra)
        monkeypatch.setattr(EV, "load_hybrid_model", lambda _path: (None, {"args": FROZEN}))
        with pytest.raises(SystemExit, match=REFUSAL + "this evaluator's read is refused"):
            EV.main()
        monkeypatch.setattr(EV, "load_hybrid_model", lambda _path: (None, {"args": E6}))
        with pytest.raises(RuntimeError, match="the corpus is loaded"):
            EV.main()
    assert sorted(p.name for p in tmp_path.iterdir()) == ["ids.txt"]          # no record, no cache folder


def test_the_product_error_read_refuses_before_a_molecule_is_read(tmp_path, monkeypatch):
    import product_error_read as PER

    model = checkpoint(tmp_path / "m.pt", FROZEN)
    (tmp_path / "corpus" / "molecules").mkdir(parents=True)
    monkeypatch.setattr(PER, "inputs", lambda _cfg: PER.Inputs(models=(model,), stem="m", records=[], clean=None, version="x"))
    monkeypatch.setattr(PER, "holdout_sets", never("the hold-outs were read"))
    with pytest.raises(SystemExit, match=REFUSAL + "its product error on the hold-outs is refused"):
        PER.main(["--m05", str(tmp_path), "--out", str(tmp_path / "out.json")])
    assert not (tmp_path / "out.json").exists()


def test_the_engine_check_refuses_before_a_network_is_built(tmp_path, monkeypatch):
    import engine_check as EC
    import rungC_train as RT

    monkeypatch.setattr(RT, "load_hybrid_model", never("a network was built"))
    with pytest.raises(SystemExit, match=REFUSAL + "its error on the check's hold-out molecules is refused"):
        EC.family_errors(tmp_path, ["A_x"], [checkpoint(tmp_path / "m.pt", FROZEN)])


def test_the_low_modes_read_refuses_before_the_corpus_is_loaded(tmp_path, monkeypatch):
    import rungC_low_modes_noise as LM

    monkeypatch.setattr(LM, "load_hybrid_model", never("a network was built"))
    monkeypatch.setattr(LM, "load_corpus", never("the corpus was loaded"))
    monkeypatch.setattr(sys, "argv", ["rungC_low_modes_noise.py", str(tmp_path / "out"), str(checkpoint(tmp_path / "m.pt", FROZEN))])
    with pytest.raises(SystemExit, match=REFUSAL + r"its error on hold-out \(a\) is refused"):
        LM.main()


def test_the_release_checks_refuse_a_frozen_network_as_they_load_it(tmp_path, monkeypatch):
    """Their leak test compares a hold-out's ids with the checkpoint's training ids, and a frozen split's validation molecules
    are not among those."""
    import release_checks as RC

    monkeypatch.setattr(RC.P.MR, "result_record", never("the training record was read"))
    with pytest.raises(SystemExit, match=REFUSAL + "a release check is refused"):
        RC.load_net(checkpoint(tmp_path / "m.pt", FROZEN))


@pytest.mark.parametrize("script", ["probes/pipeline_vs_corpus.py", "modules/05_support_predictor/m05/proxy_transfer_check.py",
                                    "modules/05_support_predictor/m05/rungC_cc_transfer.py"])
def test_the_scripts_without_a_test_of_their_own_name_the_gate_beside_decision_66s(script):
    """A reminder in the source, not a proof of behaviour: these three run quantum chemistry or a training after the gate."""
    lines = [line.strip() for line in (PLAN / script).read_text(encoding="utf-8").splitlines()]
    gates = [n for n, line in enumerate(lines) if "MR.require_measurement(" in line and not line.startswith("#")]
    assert gates and all("MR.require_e6_split(" in lines[n + 1] and not lines[n + 1].startswith("#") for n in gates)
