"""v1.5's primitive settings through the trainer (TASKS 149): the config and its refusal, the saved record and its reading (records before
the switches are the carried construction), the target cache's folder, the hybrid head's parities in the canonical row order, the loader
and pair-builder guard, and the inference loader. The features themselves: `test_internal_coords.py`."""
from __future__ import annotations

import json
import sys

import numpy as np
import pytest

torch = pytest.importorskip("torch")
from pin_tools import M05, PIN_CORPUS  # noqa: E402

sys.path.insert(0, str(M05))
import e7_t2_sqm as T2  # noqa: E402
import internal_coords as IC  # noqa: E402
import rungC_hybrid as RH  # noqa: E402
import rungC_infer as RI  # noqa: E402
import rungC_train as RT  # noqa: E402
from rungC_config import TrainConfig, config_from_argv  # noqa: E402

torch.set_num_threads(1)
PHENANTHRENE = PIN_CORPUS / "molecules" / "A_541c53d1a5"
V15 = IC.PrimitiveSettings(angle_choice="canonical", dihedral_encoding="cos")
REPAIRED = IC.PrimitiveSettings(angle_choice="canonical", dihedral_encoding="cos", linear_reference="molecule")
SIGN_FREE = IC.PrimitiveSettings(angle_choice="canonical", dihedral_encoding="cos", linear_reference="molecule", sign_free=True)
HYBRID = dict(molecules="m", out_prefix="o", head="hybrid", aux="pattern", pair_features=True)


def test_the_config_defaults_to_the_carried_construction() -> None:
    assert TrainConfig(molecules="m", out_prefix="o").primitives == IC.CARRIED


def test_the_command_line_sets_both_switches() -> None:
    cfg = config_from_argv(["m", "o", "--head", "hybrid", "--aux", "pattern", "--pair-features", "--angle-choice", "canonical",
                            "--dihedral-encoding", "cos"])
    assert cfg.primitives == V15


def test_the_command_line_sets_the_linear_reference() -> None:
    cfg = config_from_argv(["m", "o", "--head", "hybrid", "--aux", "pattern", "--pair-features", "--angle-choice", "canonical",
                            "--dihedral-encoding", "cos", "--linear-reference", "molecule"])
    assert cfg.primitives == REPAIRED


def test_a_dihedral_encoding_without_pair_features_is_refused() -> None:
    with pytest.raises(ValueError, match="--dihedral-encoding"):
        TrainConfig(molecules="m", out_prefix="o", head="hybrid", aux="pattern", dihedral_encoding="cos")


@pytest.mark.parametrize("choice", IC.ANGLE_CHOICES)
def test_the_angle_choice_combines_with_every_head(choice: str) -> None:
    assert TrainConfig(molecules="m", out_prefix="o", angle_choice=choice).primitives.angle_choice == choice


def test_the_spatial_choice_is_accepted_on_the_command_line_and_an_unknown_one_refused() -> None:
    assert config_from_argv(["m", "o", "--angle-choice", "canonical_spatial"]).angle_choice == "canonical_spatial"
    with pytest.raises(ValueError, match="angle_choice"):
        TrainConfig(molecules="m", out_prefix="o", angle_choice="alphabetical")


@pytest.mark.parametrize("record, expected", [
    ({}, IC.CARRIED),
    ({"angle_choice": "canonical", "dihedral_encoding": "cos"}, V15),      # saved before the linear reference: the lab's
    ({"angle_choice": "canonical", "dihedral_encoding": "cos", "linear_reference": "molecule"}, REPAIRED),   # saved on 6 Dec: signed
    ({"angle_choice": "canonical", "dihedral_encoding": "cos", "linear_reference": "molecule", "sign_free": True}, SIGN_FREE),
    ({"angle_choice": "canonical_spatial", "dihedral_encoding": "cos", "linear_reference": "molecule", "sign_free": True},
     IC.PrimitiveSettings(angle_choice="canonical_spatial", dihedral_encoding="cos", linear_reference="molecule", sign_free=True)),
])
def test_record_primitives(record: dict, expected: IC.PrimitiveSettings) -> None:
    assert RT.record_primitives(record) == expected


@pytest.mark.parametrize("record", [{"angle_choice": "canonical"}, {"linear_reference": "molecule"},
                                    {"angle_choice": "canonical", "linear_reference": "molecule"},
                                    {"angle_choice": "canonical", "dihedral_encoding": "cos", "sign_free": True}])
def test_a_record_with_part_of_the_primitive_settings_is_refused(record: dict) -> None:
    with pytest.raises(ValueError, match="without the other"):
        RT.record_primitives(record)


def test_the_saved_model_carries_its_settings_only_when_they_are_not_the_carried_ones(tmp_path) -> None:
    model = RH.HybridDeltaFModel(aggregation="sum", n_pair_features=66)
    loss = RT.LossSettings(mode="pattern", kring_weight=0.3, kdiag_weight=0.0, kdiag_mode="all", class_scale=torch.ones(RH.N_PAIR_CLASSES))
    base = dict(aggregation="sum", tensor_input=False, sqm_scale=False, pattern="f", aux_target="projected", ls_lam=1e-3, head="hybrid")
    repaired = {**base, "angle_choice": "canonical", "dihedral_encoding": "cos", "linear_reference": "molecule"}
    spatial = IC.PrimitiveSettings(angle_choice="canonical_spatial", dihedral_encoding="cos", linear_reference="molecule")
    for args, expected in ((base, IC.CARRIED), (repaired, REPAIRED), ({**repaired, "angle_choice": "canonical_spatial"}, spatial)):
        path = tmp_path / f"{expected.angle_choice}.pt"
        RT.save_hybrid_model(model, loss, path, args, n=1, seed=0, primitives=expected)
        _m, ck = RT.load_hybrid_model(path)
        assert RT.tensor_config(ck).primitives == expected
        assert set(RT.PRIMITIVE_KEYS) & ck.keys() == (set() if expected == IC.CARRIED else set(RT.PRIMITIVE_KEYS))


def test_the_target_cache_keeps_the_angle_choices_apart() -> None:
    assert RT.cache_pattern(TrainConfig(molecules="m", out_prefix="o", pattern="f")) == "f"
    assert RT.cache_pattern(TrainConfig(molecules="m", out_prefix="o", pattern="f", angle_choice="canonical")) == "f-canonical"
    molecule = TrainConfig(molecules="m", out_prefix="o", pattern="f", angle_choice="canonical", linear_reference="molecule")
    assert RT.cache_pattern(molecule) == "f-canonical-molecule-reference"
    spatial = TrainConfig(molecules="m", out_prefix="o", pattern="f", angle_choice="canonical_spatial", linear_reference="molecule")
    assert RT.cache_pattern(spatial) == "f-canonical_spatial-molecule-reference"


@pytest.fixture(scope="module")
def phenanthrene() -> tuple[list[str], np.ndarray]:
    g = json.loads((PHENANTHRENE / "geometry.json").read_text(encoding="utf-8"))
    return list(g["symbols"]), np.asarray(g["coords_bohr"], float)


def test_the_parities_follow_the_canonical_rows(phenanthrene) -> None:
    symbols, x = phenanthrene
    S = np.diag([1.0, 1.0, -1.0])
    B0 = T2.internals(symbols, x, V15)[0]
    B1 = T2.internals(symbols, x @ S, V15)[0]                       # the same canonical order: the bond graph does not see the reflection
    ref = (B0.reshape(len(B0), -1, 3) @ S).reshape(len(B0), -1)
    odd = (B1 * ref).sum(1) < 0
    np.testing.assert_array_equal(RH.primitive_parity(symbols, x, V15)[0], odd)


def test_a_loader_built_another_way_is_refused(phenanthrene) -> None:
    symbols, x = phenanthrene
    with np.load(PHENANTHRENE / "hessian_b3lyp_analytic.npz") as z:
        H = np.asarray(z["H_projected"], float)
    B, _ = T2.internals(symbols, x)                                   # the carried construction
    m = {"B": B, "F_low": T2.to_internal(H, B)[0]}
    with pytest.raises(ValueError, match="differ from the loader's B"):
        RT.pattern_classes(PHENANTHRENE, m, "f", V15)


def test_the_inference_loader_builds_the_model_s_primitives(phenanthrene) -> None:
    symbols, x = phenanthrene
    _m, mol = RI.low_level(PHENANTHRENE, V15)
    np.testing.assert_allclose(mol["B"], T2.internals(symbols, x, V15)[0], atol=1e-12)


def test_the_sign_carrier_makes_the_pair_features_sign_free_only_where_there_are_any() -> None:
    with_features = config_from_argv(["m", "o", "--head", "hybrid", "--aux", "pattern", "--pair-features", "--angle-choice", "canonical",
                                      "--dihedral-encoding", "cos", "--linear-reference", "molecule", "--sign-carrier"])
    assert with_features.primitives == SIGN_FREE
    without = config_from_argv(["m", "o", "--head", "hybrid", "--aux", "pattern", "--sign-carrier"])
    assert without.sign_carrier and without.primitives == IC.CARRIED


def test_shared_primitives_refuses_models_built_two_ways() -> None:
    v15 = RT.primitive_record(V15)
    assert RT.shared_primitives([{}, {}]) == IC.CARRIED
    assert RT.shared_primitives([v15, v15]) == V15
    with pytest.raises(ValueError, match="2 ways"):
        RT.shared_primitives([{}, v15])


def test_the_record_names_every_primitive_key_or_none() -> None:
    assert RT.primitive_record(IC.CARRIED) == {}
    assert RT.primitive_record(SIGN_FREE) == {"angle_choice": "canonical", "dihedral_encoding": "cos", "linear_reference": "molecule",
                                             "sign_free": True, "phosphorus": False}
    assert RT.record_primitives(RT.primitive_record(SIGN_FREE)) == SIGN_FREE


def test_input_tensors_refuses_an_entry_built_under_other_settings() -> None:
    """A corpus loaded the carried way and a model built canonically: B's rows are not the ones the model's pairs index."""
    cfg = RT.TensorSettings(aux="pattern", head="hybrid", pattern="f", aux_target=None, ls_lam=None, primitives=V15)
    with pytest.raises(ValueError, match="load the corpus with the model's settings"):
        RT.input_tensors({}, {"primitives": IC.CARRIED}, PHENANTHRENE, cfg)


def test_the_loaders_record_the_settings_b_was_built_under() -> None:
    _m, mol = RI.low_level(PHENANTHRENE, V15)
    assert mol["primitives"] == V15


def test_sign_free_features_need_the_cos_encoding() -> None:
    for encoding in ("raw", "cossin"):
        with pytest.raises(ValueError, match="sign_free needs dihedral_encoding"):
            IC.PrimitiveSettings(dihedral_encoding=encoding, sign_free=True)


def test_the_saved_model_carries_the_sign_carrier(tmp_path) -> None:
    model = RH.HybridDeltaFModel(aggregation="sum", n_pair_features=66, sign_carrier=True)
    loss = RT.LossSettings(mode="pattern", kring_weight=0.3, kdiag_weight=0.0, kdiag_mode="all", class_scale=torch.ones(RH.N_PAIR_CLASSES))
    args = dict(aggregation="sum", tensor_input=False, sqm_scale=False, pattern="f", aux_target="projected", ls_lam=1e-3, head="hybrid",
                angle_choice="canonical", dihedral_encoding="cos", linear_reference="molecule", pair_features=True, sign_carrier=True)
    path = tmp_path / "carrier.pt"
    cfg = TrainConfig(molecules="m", out_prefix="o", head="hybrid", aux="pattern", **{k: v for k, v in args.items() if k in (
        "angle_choice", "dihedral_encoding", "linear_reference", "pair_features", "sign_carrier")})
    RT.save_hybrid_model(model, loss, path, args, n=1, seed=0, primitives=cfg.primitives)
    loaded, ck = RT.load_hybrid_model(path)
    assert "sign_free" not in ck["args"]                                        # the args rebuild a TrainConfig (the release chain)
    assert loaded.sign_carrier and not loaded.parity_odd
    assert RT.tensor_config(ck).primitives == SIGN_FREE


@pytest.mark.parametrize("on", [False, True])
def test_the_trainer_builds_the_head_the_switch_names(on: bool) -> None:
    cfg = TrainConfig(molecules="m", out_prefix="o", head="hybrid", aux="pattern", sign_carrier=on)
    import rungC_equivariant as RC
    water = RC.to_torch(RC.water())
    tensors = {"w": {**water, "F_int": torch.eye(3), "pairs": torch.tensor([[0, 0], [0, 1], [1, 2]])}}
    model = RT._hybrid_model(cfg, tensors, ["w"], 0, torch.ones(RH.N_PAIR_CLASSES), log=lambda _s: None)
    assert model.sign_carrier == on
