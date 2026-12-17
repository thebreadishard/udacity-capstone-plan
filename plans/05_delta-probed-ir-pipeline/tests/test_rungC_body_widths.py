"""The equivariant body needs equal scalar and vector widths: its update adds the n_v-wide vector-vector product to the n_s-wide
scalars. The trainer's config carries one width for both, so a run cannot ask for unequal ones; the body refuses them when it is built,
for every other builder. Nothing here reads a molecule beyond synthetic water."""
import sys
from pathlib import Path

import pytest

torch = pytest.importorskip("torch")
PLAN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLAN / "modules" / "05_support_predictor" / "m05"))
import rungC_equivariant as RC  # noqa: E402
from pydantic import ValidationError  # noqa: E402
from rungC_config import TrainConfig, parse_config  # noqa: E402
from rungC_hybrid import HybridDeltaFModel  # noqa: E402

torch.set_num_threads(1)
REASON = r"n_s == n_v"


@pytest.mark.parametrize("build", [
    lambda: RC.Interaction(32, 64),
    lambda: RC.DeltaHessianModel(n_s=32, n_v=64),
    lambda: RC.DeltaHessianModel(n_s=64, n_v=32, tensor_input=True),
    lambda: HybridDeltaFModel(n_s=32, n_v=64),
], ids=["interaction", "cartesian-body", "tensor-input-body", "hybrid-model"])
def test_unequal_widths_are_refused_when_the_body_is_built(build):
    with pytest.raises(ValueError, match=REASON):
        build()


def test_equal_non_default_widths_still_build_and_run():
    torch.manual_seed(0)
    model = RC.DeltaHessianModel(n_s=32, n_v=32).double()
    err = RC.equivariance_errors(model, RC.water(), seed=1)
    assert err["rotation"] < 1e-6


def test_the_trainer_settings_carry_one_width_for_both():
    cfg = parse_config(["mol", "out", "--body-width", "32"])
    assert cfg.body_width == 32
    for name in ("n_s", "n_v"):
        with pytest.raises(ValidationError, match="Extra inputs are not permitted"):
            TrainConfig(molecules="mol", out_prefix="out", **{name: 32})
