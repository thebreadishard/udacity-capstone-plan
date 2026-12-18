"""The stated error of a network (`src/dpir/accuracy.py`) and the licence read on it (`src/dpir/licence.py`): each model's one evaluation
record and clean hold-out (a) read, the first-order read-outs as chain 35's read reports them, a model's key under module 05's out/, the
records of a model in a subfolder, and the caveat sentence every page prints with the licence. Records are read as JSON; no model file
is loaded. Moved here from module 08's live-certificate test (TASKS 422 step 4); the certificate itself went with module 08."""
from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from dpir import accuracy as A
from dpir import licence
from dpir import networks as N

V13 = tuple(f"E7_rungC_chain35_analytic_model_n750_seed{s}.pt" for s in range(3))
CAVEAT = ("Licence caveat: other on hold-out (a) rests on 8 molecules: the 95 % interval of a bootstrap over molecules is 1.68–3.76 cm⁻¹ "
          "and crosses the line (70 % of the resamples lie under it).")


@pytest.fixture(scope="module")
def accuracy() -> dict:
    return A.accuracy_of(V13)


def test_each_model_has_its_one_evaluation_record():
    assert [p.name for p in A.evaluation_records(V13)] == [f"E7_rungC_chain35_analytic_eval_frozenb_seed{s}.json" for s in range(3)]


@pytest.mark.parametrize("name, match", [("rungC_cc_pin_model.pt", "not a rung-C model file name"),
                                         ("E7_rungC_nochain_model_n750_seed0.pt", "0 evaluation records")])
def test_a_model_without_exactly_one_record_is_refused(name, match):
    with pytest.raises(ValueError, match=match):
        A.evaluation_records((name,))


def test_the_first_order_read_outs_are_chain_35s_read():
    """The seed means of `out/E7_rungC_chain35_read.md` (28 Oct 2026), which the model registry's note for v1.3 repeats: the first-order
    quantity on hold-out (a) as stored (ten molecules), which no licence is read on."""
    accuracy = A.network_accuracy(A.evaluation_records(V13))
    mean = {h: {q: v["mean"] for q, v in accuracy["holdouts"][h]["readouts"].items()} for h in ("a", "b")}
    assert mean["a"] == {"ring-ip": 1.66, "CH-stretch": 1.15, "CH-oop": 1.99, "other": 3.35, "coupling_ratio": 0.172}
    assert mean["b"] == {"ring-ip": 2.12, "CH-stretch": 2.5, "CH-oop": 2.7, "other": 3.89, "coupling_ratio": 0.263}
    a = accuracy["holdouts"]["a"]["readouts"]
    assert a["other"]["within_target"] is False and a["ring-ip"]["within_target"] is True and a["CH-stretch"]["target"] == 3.0
    assert len(a["other"]["seeds"]) == 3 and accuracy["holdouts"]["a"]["shape"]["n_molecules"] == 10
    with pytest.raises(A.NoProductError):
        licence.state(accuracy)


def test_the_licence_follows_the_product_error_of_the_files_that_ran(accuracy):
    """Decision 65 as amended on 16 Nov 2026: a family is licensed where the error of the corrected band positions of the seed-mean
    correction is within 3 cm⁻¹ on both hold-outs."""
    s = licence.state(accuracy)
    assert s["licensed_families"] == ["ring-ip", "CH-stretch", "CH-oop", "other"] and "other (2.78 / 2.77); not licensed: none" in s["statement"]
    assert "other on hold-out (a) rests on 8 molecules" in s["statement"] and "1.68–3.76 cm⁻¹" in s["statement"]


def test_the_clean_hold_out_a_replaces_a_in_both_quantities(accuracy):
    """TASKS 157 (the user, 30 Oct 2026): hold-out (a) read on the eight molecules never trained on under any id."""
    clean = A.clean_a_records(V13)
    assert [p.name for p in clean] == [f"E7_rungC_chain35_analytic_a8read_seed{s}.json" for s in range(3)]
    acc = A.network_accuracy(A.evaluation_records(V13), clean)
    mean = {h: {q: v["mean"] for q, v in acc["holdouts"][h]["readouts"].items() if q != "coupling_ratio"} for h in ("a", "b")}
    assert mean["a"] == {"ring-ip": 1.77, "CH-stretch": 1.19, "CH-oop": 2.17, "other": 3.62}
    assert mean["b"] == {"ring-ip": 2.12, "CH-stretch": 2.5, "CH-oop": 2.7, "other": 3.89}
    assert acc["holdouts"]["a"]["n_molecules"] == 8 and acc["holdouts"]["a"]["description"] == A.CLEAN_A
    assert accuracy["holdouts"]["a"]["readouts"] == acc["holdouts"]["a"]["readouts"] and accuracy["holdouts"]["a"]["description"] == A.CLEAN_A
    assert {v["n_molecules"] for v in accuracy["holdouts"]["a"]["product"].values()} == {8}


def test_clean_reads_for_some_models_only_are_refused():
    assert A.clean_a_records(("E7_rungC_nochain_model_n750_seed0.pt",)) is None
    with pytest.raises(ValueError, match="some models only"):
        A.clean_a_records((V13[0], "E7_rungC_nochain_model_n750_seed1.pt"))


@pytest.mark.parametrize("path, key", [
    ("C:\\Users\\x\\plans\\05_delta-probed-ir-pipeline\\modules\\05_support_predictor\\out\\v14\\m_model_n1_seed0.pt", "v14/m_model_n1_seed0.pt"),
    ("/home/x/plans/05_delta-probed-ir-pipeline/modules/05_support_predictor/out/m_model_n1_seed0.pt", "m_model_n1_seed0.pt"),
    ("out/v14/m_model_n1_seed0.pt", "v14/m_model_n1_seed0.pt"),
    (A.M05_OUT / "v14" / "m_model_n1_seed0.pt", "v14/m_model_n1_seed0.pt")])
def test_a_models_key_is_its_path_under_module_05s_out(path, key):
    assert A.model_key(path) == key


@pytest.mark.parametrize("path", ["m_model_n1_seed0.pt", "C:\\elsewhere\\m_model_n1_seed0.pt", str(A.M05_OUT)])
def test_a_path_outside_module_05s_out_has_no_key(path):
    with pytest.raises(ValueError, match="not a checkpoint under module 05's out/"):
        A.model_key(path)


def test_the_carried_version_is_read_by_the_registrys_key_under_out(monkeypatch):
    """v1.4's registry keys carry their folder (`v14/…_seed0.pt`); a look-up by file name alone raised KeyError (TASKS 264)."""
    keys = [f"v14/E7_rungC_x_model_n1_seed{s}.pt" for s in range(3)]
    monkeypatch.setattr(N, "carried_models", lambda kind: tuple(N.MR.OUT / k for k in keys))   # accuracy's networks: dpir.networks
    monkeypatch.setattr(N.MR, "read_status", lambda path: {k: {"version": "1.4"} for k in keys})
    assert A.carried_version() == "1.4"


@pytest.fixture
def v13_files() -> list[Path]:
    """v1.3's evaluation, clean hold-out (a) and product-error records as they lie in module 05's out/."""
    return [*A.evaluation_records(V13), *A.clean_a_records(V13), A.product_error_path(V13)]


def test_a_model_in_a_subfolder_finds_its_records_beside_it(tmp_path, monkeypatch, v13_files):
    """TASKS 264: v1.4's checkpoints lie in out/v14/, and their records beside them; a model directly in out/ reads out/ as before."""
    sub = tmp_path / "v14"
    sub.mkdir()
    for p in v13_files:
        shutil.copy(p, sub / p.name)
    shutil.copy(v13_files[0], tmp_path / v13_files[0].name)                    # a stray copy in out/ is not the subfolder model's record
    monkeypatch.setattr(A, "M05_OUT", tmp_path)
    keys = tuple(f"v14/{n}" for n in V13)
    assert A.evaluation_records(keys) == [sub / p.name for p in v13_files[:3]]
    assert A.clean_a_records(keys) == [sub / p.name for p in v13_files[3:6]]
    assert A.product_error_path(keys) == A.product_error_record(keys) == sub / v13_files[6].name
    assert A.evaluation_records(V13[:1]) == [tmp_path / v13_files[0].name]
    with pytest.raises(ValueError, match=r"0 evaluation records in .*v14"):
        A.evaluation_records(("v14/E7_rungC_nochain_model_n750_seed0.pt",))
    shutil.copy(v13_files[0], sub / v13_files[0].name.replace("_eval_", "_eval_again_"))
    with pytest.raises(ValueError, match=r"2 evaluation records in .*v14"):
        A.evaluation_records(keys[:1])
    with pytest.raises(ValueError, match="some models only"):
        A.clean_a_records((keys[0], "v14/E7_rungC_nochain_model_n750_seed1.pt"))
    with pytest.raises(ValueError, match="lie in 2 folders"):
        A.product_error_path((keys[0], V13[1]))


def test_a_record_without_its_training_record_is_refused(tmp_path):
    """Whether hold-out (a)'s twins were trained on is read from the training record beside the evaluation; without it, no guess."""
    record = shutil.copy(A.evaluation_records(V13)[0], tmp_path)
    with pytest.raises(FileNotFoundError, match=r"no training record E7_rungC_chain35_analytic\.json beside it"):
        A.holdout_twins_setting(Path(record))


def test_the_caveat_sentence_is_the_licences_caveats_or_nothing(accuracy):
    """v1.3's licence names 'other' on an interval that crosses the line; a licence stored before the amendment of 16 Nov 2026 has no
    caveats field and prints none, and an empty list prints none."""
    assert licence.caveat_sentence(licence.state(accuracy)) == CAVEAT
    assert licence.caveat_sentence({}) == "" and licence.caveat_sentence({"caveats": []}) == ""
