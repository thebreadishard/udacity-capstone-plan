"""v1.4 §7 (26 Oct 2026): the selection set and the weight decay. The selection set is drawn by whole scaffold cores with its own seed,
never splits a core, keeps a molecule's twins (any charge) on its side (TASKS 371), reaches its fraction, keeps the pool's order and is
refused where it cannot work; the weight decay reaches AdamW."""
import sys
from pathlib import Path

import pytest

torch = pytest.importorskip("torch")
PLAN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLAN / "modules" / "05_support_predictor" / "m05"))
import rungC_train as RT  # noqa: E402
from rungC_config import MAX_SELECTION_FRACTION, WEIGHT_DECAY, TrainConfig, config_from_argv, parse_selection_split  # noqa: E402


def config(**kw) -> TrainConfig:
    return TrainConfig(molecules="mol", out_prefix="out", **kw)


def pool_of(cores: dict[str, int]) -> tuple[list, dict]:
    """A pool with `count` molecules per core, ids '<core>_<k>', in an order that interleaves the cores."""
    mols = {f"{c}_{k}": {"core": c} for c, count in cores.items() for k in range(count)}
    return sorted(mols, key=lambda i: (int(i.rsplit("_", 1)[1]), i)), mols


def own_keys(pool: list) -> dict[str, tuple[str, int]]:
    """Twin keys under which no two molecules are one molecule."""
    return {i: (i, 0) for i in pool}


def test_the_split_takes_whole_cores_until_the_fraction():
    pool, mols = pool_of({"anthracene": 6, "pyrene": 5, "fluorene": 4, "phenanthrene": 3, "chrysene": 2})
    rest, sel = RT.selection_split(pool, mols, seed=7, fraction=0.25, keys=own_keys(pool))
    sel_cores = {mols[i]["core"] for i in sel}
    assert not sel_cores & {mols[i]["core"] for i in rest}                      # no core on both sides
    assert len(sel) >= 0.25 * len(pool) and set(rest) | set(sel) == set(pool)
    assert rest == [i for i in pool if i in set(rest)]                          # the pool's order is kept
    assert RT.selection_split(pool, mols, seed=7, fraction=0.25, keys=own_keys(pool)) == (rest, sel)  # fixed by its seed


@pytest.mark.parametrize(("seed", "fraction", "expected"), [
    (7, 0.25, ["anthracene_0", "fluorene_0", "anthracene_1", "fluorene_1", "anthracene_2", "fluorene_2", "anthracene_3", "fluorene_3",
               "anthracene_4", "anthracene_5"]),
    (3, 0.4, ["fluorene_0", "pyrene_0", "fluorene_1", "pyrene_1", "fluorene_2", "pyrene_2", "fluorene_3", "pyrene_3", "pyrene_4"])])
def test_without_twins_the_draw_is_the_one_before_twins_were_kept_together(seed, fraction, expected):
    """Pinned on the code before TASKS 371. The search's split 26 drew its stages' sets with it from the pool before the hold-out twins
    left it; the trainer now draws after (`split_pool`), so a stage retrained on 26:0.15 may draw another set, which `selection_sets`
    (another size) or `write_ids_files` (where the search's ids files exist) refuses."""
    pool, mols = pool_of({"anthracene": 6, "pyrene": 5, "fluorene": 4, "phenanthrene": 3, "chrysene": 2})
    assert RT.selection_split(pool, mols, seed, fraction, own_keys(pool))[1] == expected


@pytest.mark.parametrize("charge", [0, 1])
def test_a_twin_of_a_drawn_molecule_comes_along_from_its_own_core(charge):
    """TASKS 371: 2-naphthylamine was A_519351d19c in the selection set and B_519351d19c in training. A twin under another id, of the
    same or another charge, joins its core to the drawn one, and only that core comes along."""
    pool, mols = pool_of({"anthracene": 6, "pyrene": 5, "fluorene": 4, "phenanthrene": 3, "chrysene": 2})
    keys = own_keys(pool) | {"chrysene_1": ("anthracene_2", charge)}
    _, before = RT.selection_split(pool, mols, 7, 0.25, own_keys(pool))
    rest, sel = RT.selection_split(pool, mols, 7, 0.25, keys)
    assert "anthracene_2" in before and "chrysene_1" not in before
    assert {"anthracene_2", "chrysene_1"} <= set(sel)
    assert {mols[i]["core"] for i in sel} == {mols[i]["core"] for i in before} | {"chrysene"}
    assert set(rest) | set(sel) == set(pool) and not set(rest) & set(sel)


def test_a_core_drawn_through_its_twin_is_not_drawn_twice():
    pool, mols = pool_of({"a": 4, "b": 4, "c": 4, "d": 4})
    keys = own_keys(pool) | {"b_0": ("a_0", 0), "c_0": ("a_1", 0)}
    for seed in range(20):
        rest, sel = RT.selection_split(pool, mols, seed, 0.2, keys)
        assert len(sel) == len(set(sel)) and set(rest) | set(sel) == set(pool)
        assert {"a", "b", "c"} <= {mols[i]["core"] for i in sel} or not {"a", "b", "c"} & {mols[i]["core"] for i in sel}


def test_two_linked_groups_join_into_one():
    """a~b and c~d are two groups until b~c joins them root to root: all four cores sit on one side."""
    pool, mols = pool_of({"a": 3, "b": 3, "c": 3, "d": 3, "e": 3, "f": 3})
    keys = own_keys(pool) | {"b_0": ("a_0", 0), "d_0": ("c_0", 0), "c_1": ("b_1", 0)}
    assert RT.twin_linked_cores(pool, mols, keys)["a"] == frozenset("abcd")
    for seed in range(20):
        _, sel = RT.selection_split(pool, mols, seed, 0.1, keys)
        drawn = {mols[i]["core"] for i in sel}
        assert set("abcd") <= drawn or not set("abcd") & drawn


def test_a_pool_id_without_a_twin_key_is_refused():
    pool, mols = pool_of({"a": 3, "b": 3})
    keys = own_keys(pool)
    del keys["b_2"]
    with pytest.raises(SystemExit, match="no manifest row for 1 pool ids"):
        RT.selection_split(pool, mols, 0, 0.1, keys)


def test_the_split_refuses_to_take_every_core():
    pool, mols = pool_of({"a": 3})                                              # one core: any fraction takes it all
    with pytest.raises(SystemExit, match="takes every scaffold core"):
        RT.selection_split(pool, mols, seed=0, fraction=0.1, keys=own_keys(pool))


@pytest.mark.parametrize("text", ["7", "x:0.1", "7:abc", "7:0", f"7:{MAX_SELECTION_FRACTION + 0.01}", "-1:0.1"])
def test_bad_selection_specs_are_refused(text):
    with pytest.raises(ValueError, match="selection_split"):
        parse_selection_split(text)


def test_the_selection_spec_parses_and_conflicts_are_refused():
    assert config(selection_split="7:0.15").selection == (7, 0.15) and config().selection is None
    with pytest.raises(ValueError, match="--selection-split draws from the e6 pool"):
        config(selection_split="7:0.15", split="layerB")
    with pytest.raises(ValueError, match="a selection set needs a pool"):
        config(selection_split="7:0.15", overfit_one="A_x")


def test_weight_decay_defaults_to_the_carried_value_and_reaches_adamw(monkeypatch):
    assert config().weight_decay == WEIGHT_DECAY == 1e-4
    assert config_from_argv(["mol", "out", "--weight-decay", "3e-5"]).weight_decay == 3e-5
    with pytest.raises(ValueError):
        config(weight_decay=-1e-4)
    seen = {}

    class Stop(Exception):
        pass

    def fake_adamw(params, lr, weight_decay):
        seen.update(lr=lr, weight_decay=weight_decay)
        raise Stop

    monkeypatch.setattr(RT.torch.optim, "AdamW", fake_adamw)
    fold = RT.Fold(tensors={}, fit_ids=[], val_ids=[])
    with pytest.raises(Stop):
        RT._fit(torch.nn.Linear(1, 1), None, config(weight_decay=3e-5, epochs=1), fold, 0, RT.Progress())
    assert seen == {"lr": 1e-3, "weight_decay": 3e-5}
