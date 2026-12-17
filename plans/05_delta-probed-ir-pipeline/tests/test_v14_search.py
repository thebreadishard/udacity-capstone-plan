"""probes/v14_search.py on synthetic records: the frozen list (deterministic, in range, every configuration a valid trainer command), the
plan's refusals, the score, the winner rule (no-worsening, two SE, the cap), plan → read1 → read2 → read3 end to end, read3 and
read-data deciding by decision 57 as amended on 17 Nov (the composite and its guard), the final chain's
whole-pool retraining of the winner with read3's refusals, the score on the selection set without the excluded core (the
evaluator stubbed), and the frozen stage-1 chain reproduced from the frozen list."""
import collections
import json
import sys
from pathlib import Path

import pytest

pytest.importorskip("torch")
PLAN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLAN / "probes"))
sys.path.insert(0, str(PLAN / "modules" / "05_support_predictor" / "m05"))
sys.path.insert(0, str(PLAN / "tools"))
import model_registry as MR  # noqa: E402
import promotion_read as P  # noqa: E402
import runspec as RUNSPEC  # noqa: E402
import v14_search as V  # noqa: E402
from rungC_config import config_from_argv  # noqa: E402

ON_LINES = {"diag_rms": {f: 3.0 for f in P.FAMILIES}, P.RATIO: 0.25}
FROZEN_STAGE1 = PLAN / "probes" / "runs" / "v14_stage1.json"                       # the chain the laptop runs since 15 Nov 2026
FROZEN_LIST = PLAN / "modules" / "05_support_predictor" / V.OUT / "configs.json"
FINAL_SEEDS = "0,1,2"


A8_IDS = ["A_08dde334d8", "A_428228e5a5", "A_541c53d1a5", "A_72b86c2331", "A_8448043181", "A_bce5bae234", "A_e72997e726",
          "A_fdc27f1bd1"]                                                            # out/holdout_a_clean_2026-10-30.txt's eight
V14_PREFIX = "out/v14/E7_rungC_v14s3clean_c00_control"                              # version 1.4, chain v14_clean
V14_MODELS = [f"{V14_PREFIX}_model_n1082_seed{s}.pt" for s in range(3)]
BIPHENYLENES = [f"A2_bph{k}" for k in range(8)]
SEL_IDS = [f"A2_sel{k:03d}" for k in range(161)] + BIPHENYLENES                    # the search's selection set: 169, 8 of the excluded core
POOL_IDS = [f"A2_pool{k:03d}" for k in range(5)]                                    # what a record names as trained on
TARGET_SEL_IDS = ["A_519351d19c", *(f"A2_tgt{k:03d}" for k in range(180))]                            # §15: the target check's set, no biphenylene
NAMES = {"A_72b86c2331": "biphenylene", **{i: "pyrene+F" for i in SEL_IDS[:158]}, **{i: "fluoranthene+F" for i in SEL_IDS[158:161]},
         **{i: f"biphenylene+X{k}" for k, i in enumerate(BIPHENYLENES)}, **{i: "pyrene+Cl" for i in TARGET_SEL_IDS[1:]}, "A_519351d19c": "naphthalene+NH2"}


@pytest.fixture(autouse=True)
def registry(tmp_path, monkeypatch):
    """Every test's model registry is a file of its own. (The registry's own status files cover real checkpoint folders only, so a
    test's checkpoint could not reach them either: `model_registry.status_file_for` refuses a path outside those folders.)"""
    path = tmp_path / "registry" / "MODELS_STATUS.json"
    path.parent.mkdir()
    monkeypatch.setattr(V, "REGISTRY_STATUS_FILE", path)
    return path


REGISTERED_LINE = "On the registered set (all 180 read; nothing is excluded, so it is the scored set):"   # read3's report
MOLECULE_READ = {"corrected_freq_rms": 2.0, "coupling_ratio": 0.2, "dH_residual_ratio": 0.3}   # the stub's per-molecule read-outs


class FakeEvaluator:
    """Stands in for `V.run_evaluator`: passes the model registry's real gate as the evaluator's first line does
    (`model_registry.require_carried`, here on the test's registry), then writes the record `rungC_eval_saved.py` would write for the
    command, with the trainer's own selection read on the whole set.
    `gain[configuration name]` lowers that configuration's read-outs on the scored set, as if the
    excluded core had carried that much of its error; `all_shift` makes the whole-set read differ from the trainer's."""

    def __init__(self) -> None:
        self.calls: list[list[str]] = []
        self.gain: dict[str, float] = {}
        self.all_shift = 0.0

    def __call__(self, argv: list[str], log: Path) -> None:
        self.calls.append(argv)
        model, out = argv[2], argv[3]
        MR.require_carried(V.M05 / model, allow="--allow-any-model" in argv, status_file=V.REGISTRY_STATUS_FILE)
        files = dict(a.split("=") for k, a in enumerate(argv) if argv[k - 1] == "--eval-ids-file")
        m = V.CHECKPOINT.fullmatch(Path(model).name)
        (entry,) = json.loads((V.M05 / Path(model).parent / f"{m['prefix']}.json").read_text(encoding="utf-8"))["curve"].values()
        sel = next(s["sel"] for s in entry["per_seed"] if s["seed"] == int(m["seed"]))
        gain = next((g for name, g in self.gain.items() if m["prefix"].endswith(name)), 0.0)

        def read(name: str, shift: float) -> dict:
            ids = (V.M05 / files[name]).read_text(encoding="utf-8").split()
            return {"diag_rms": {f: v - shift for f, v in sel["diag_rms"].items()}, P.RATIO: sel[P.RATIO] - shift / 30,
                    "per_molecule": {i: dict(MOLECULE_READ) for i in ids}, "dropped": [], "file": files[name]}
        rec = {"model": model, V.SEL_ALL: read(V.SEL_ALL, self.all_shift), V.SEL_SCORED: read(V.SEL_SCORED, gain)}
        (V.M05 / f"{out}.json").write_text(json.dumps(rec), encoding="utf-8")
        (V.M05 / f"{out}.md").write_text("# a saved model read\n", encoding="utf-8")


def make_module(root: Path, monkeypatch) -> list[str]:
    """Module 05 and the plan's probes folder inside `root`: the manifest, the carried checkpoints (returned)."""
    monkeypatch.setattr(V, "M05", root / "m05")
    monkeypatch.setattr(V, "PLAN", root)
    (root / "m05" / V.OUT).mkdir(parents=True)
    (root / "m05" / "corpus").mkdir()
    (root / "m05" / "corpus" / "manifest.csv").write_text("id,layer,name\n" + "".join(f"{i},A2,{n}\n" for i, n in NAMES.items()),
                                                         encoding="utf-8")
    carried = [f"out/carried_seed{s}.pt" for s in range(3)]
    for c in carried:
        (root / "m05" / c).write_bytes(b"x")
    (root / "m05" / V.chain_runner.HOLDOUT_A_CLEAN).write_text("# the clean eight\n# dropped A_07cadc7923, A_3100da3761\n"
                                                              + "".join(f"{i}\n" for i in A8_IDS), encoding="utf-8")
    return carried


@pytest.fixture
def evaluator(monkeypatch):
    fake = FakeEvaluator()
    monkeypatch.setattr(V, "run_evaluator", fake)
    return fake


@pytest.fixture
def sandbox(tmp_path, monkeypatch, evaluator):
    """Module 05 and the plan's probes folder inside tmp_path, with the carried checkpoints present and the evaluator stubbed."""
    return tmp_path, make_module(tmp_path, monkeypatch)


def test_the_list_is_frozen_in_range_and_holds_both_variants():
    a, b = V.draw(), V.draw()
    assert a == b and len(a) == V.N_DRAWN and len({c.name for c in a}) == V.N_DRAWN
    for c in a:
        for name in V.LOG_RANGES:
            lo, hi = V.SPACE[name]
            assert lo <= getattr(c, name) <= hi
        assert c.body_width in V.SPACE["body_width"] and c.hybrid_hidden in V.SPACE["hybrid_hidden"]
    assert {c.parity for c in a} == {True, False}
    assert {c.target for c in a} == set(V.TARGETS)
    assert {c.schedule for c in a} == set(V.SCHEDULES)
    half = V.N_DRAWN // 2
    assert sum(c.parity for c in a) == half and sum(c.target == V.CARRIED_TARGET for c in a) == half
    assert sum(c.schedule == V.CARRIED_SCHEDULE for c in a) == half
    pairs = [(lambda c: (c.parity, c.target)), (lambda c: (c.parity, c.schedule)), (lambda c: (c.target, c.schedule))]
    for pair in pairs:                                           # every pair of two choices' values: three of the twelve
        assert sorted(collections.Counter(pair(c) for c in a).values()) == [3, 3, 3, 3]
    assert len({(c.parity, c.target, c.schedule) for c in a}) == 8
    assert {(c.kring_weight, c.kdiag_weight) for c in a} == {(V.control().kring_weight, V.control().kdiag_weight)}


def test_the_dealt_choices_leave_every_drawn_range_as_it_was():
    def without_choices(configs):
        return [V.replace(c, parity=False, target=V.CARRIED_TARGET, schedule=V.CARRIED_SCHEDULE) for c in configs]
    assert without_choices(V.draw(choices_seed=1)) == without_choices(V.draw(choices_seed=2))


def test_the_choices_are_dealt_as_one_design_in_a_seeded_order():
    assert V.dealt_choices(12, seed=1) == V.dealt_choices(12, seed=1) != V.dealt_choices(12, seed=2)
    assert len(set(V.dealt_choices(8, seed=1))) == 8                                  # the first eight: every combination once


def test_the_frozen_list_holds_the_control_and_its_three_ablations():
    c, parity, target, schedule = V.frozen_list()[:4]
    assert c == V.control() and c.target == V.CARRIED_TARGET and not c.parity
    assert parity == V.replace(c, name="c01_control_parity", parity=True)
    assert target == V.replace(c, name="c02_control_target", target="ls")
    assert schedule == V.replace(c, name="c03_control_schedule", schedule="cosine")
    assert len(V.frozen_list()) == 4 + V.N_DRAWN and len({x.name for x in V.frozen_list()}) == 4 + V.N_DRAWN


def test_the_control_is_the_carried_recipe():
    c = V.control()
    assert (c.lr, c.weight_decay, c.body_width, c.body_blocks, c.hybrid_hidden, c.kring_weight, c.kdiag_weight, c.parity, c.schedule) == \
           (3e-4, 1e-4, 64, 3, 256, 0.3, 0.1, False, "constant")


def test_every_configuration_is_a_valid_trainer_command():
    for c in V.frozen_list():
        argv = V.trainer_argv(c, "out/x", "0")
        cfg = config_from_argv(argv[2:])                      # past '{python}' and the script; refusals raise here
        assert (cfg.lr, cfg.weight_decay, cfg.body_width, cfg.hybrid_hidden) == (c.lr, c.weight_decay, c.body_width, c.hybrid_hidden)
        assert cfg.parity_odd_mixed == c.parity and cfg.pair_features == (not c.parity)
        assert cfg.aux_target == c.target and cfg.lr_schedule == c.schedule and cfg.seeds == "0"
        assert cfg.patience == (V.EPOCH_CAP if c.schedule == "cosine" else 20)     # a cosine trains to its cap
        assert (cfg.kring_weight, cfg.kdiag_weight) == (0.3, 0.1)
        assert cfg.pool_layers == V.POOL_LAYERS and cfg.selection_split == V.SELECTION and cfg.epochs == V.EPOCH_CAP
        assert argv.count("--lr") == 1


def test_score_is_one_on_the_lines():
    assert V.score(ON_LINES) == pytest.approx(1.0)


def test_the_cap_rule_is_the_constant_rates_only():
    late = V.SeedRead({}, {}, best_epoch=V.EPOCH_CAP - 1, cap=V.EPOCH_CAP, scored={})
    early = V.SeedRead({}, {}, best_epoch=100, cap=V.EPOCH_CAP, scored={})
    assert V.at_cap(late, "constant") and not V.at_cap(early, "constant")
    assert not V.at_cap(late, "cosine")                        # the cosine ends at the cap by construction
    assert V.epoch_note(late, "constant").endswith("AT CAP") and V.epoch_note(late, "cosine").endswith("LATE")
    assert V.epoch_note(early, "cosine") == "100"


def stage2(name, scores, worse=(), cap=False):
    return V.Stage2(name, tuple(scores), tuple(worse), cap)


def test_the_winner_rule():
    ctrl = stage2("c00_control", (1.00, 1.02, 0.98))
    clear = stage2("c05", (0.80, 0.82, 0.78))
    assert V.winner([clear], ctrl)[0] == "c05"
    assert V.winner([stage2("c06", (0.99, 1.01, 0.97))], ctrl)[0] == "c00_control"                    # within two SE
    assert V.winner([stage2("c07", (0.5, 0.5, 0.5), worse=("(sel) CH-oop",)), clear], ctrl)[0] == "c05"  # the better one is ineligible
    assert V.winner([stage2("c07", (0.5, 0.5, 0.5), worse=("(sel) other",))], ctrl)[0] == "c00_control"


def test_plan_refuses_missing_checkpoints_and_overwrites(sandbox):
    _, carried = sandbox
    with pytest.raises(SystemExit, match="not found"):
        V.cmd_plan(["out/nope.pt", *carried[1:]])
    V.cmd_plan(carried)
    with pytest.raises(SystemExit, match="refusing to overwrite"):
        V.cmd_plan(carried)


def test_the_final_chain_is_not_written_over_a_record_on_disk(sandbox):
    """read2 writes the final chain; a whole-pool record already at its prefix would be trained over, so it refuses."""
    root, carried = sandbox
    V.cmd_plan(carried)
    w = V.load_list()[0][1]                                                         # a winner other than the control
    assert V.prefix(w, V.FINAL_TAG) != V.prefix(w, V.FULL_TAG)                      # never the data arm's s3full
    write_record(root, V.prefix(w, V.FINAL_TAG), {0: 0.0}, split=False)
    with pytest.raises(SystemExit, match=r"v14s3win_c01_control_parity\.json exists: the final chain would train over a record on disk"):
        V._write_final_chain(w)
    assert not (root / "probes" / "runs" / "v14_final.json").exists()


def test_an_edited_list_is_refused(sandbox):
    root, carried = sandbox
    V.cmd_plan(carried)
    path = root / "m05" / V.OUT / "configs.json"
    rec = json.loads(path.read_text(encoding="utf-8"))
    rec["configs"][3]["lr"] = 0.5
    path.write_text(json.dumps(rec), encoding="utf-8")
    with pytest.raises(SystemExit, match="was edited"):
        V.load_list()


def sel_read(shift: float, sel_ids: list[str] = ()) -> dict:
    """A selection read 'shift' below the lines on every read-out, with two per-molecule entries (one cation) and one for each of
    `sel_ids` (a target-split record's set) at the evaluator stub's value."""
    target = {i: dict(MOLECULE_READ) for i in sel_ids}
    return {"diag_rms": {f: 3.0 - shift for f in P.FAMILIES}, P.RATIO: 0.25 - shift / 30,
            "per_molecule": {"P3c_x": {"corrected_freq_rms": 4.0}, "A_y": {"corrected_freq_rms": 2.0}, **target}}


def write_record(root: Path, pre: str, seeds: dict[int, float], best_epoch: int = 100, split: bool = True,  # noqa: PLR0913  a record's fields
                 sel_ids: list[str] = SEL_IDS, selection: str = V.SELECTION) -> None:
    """A trainer record as `rungC_train.py` writes it, with its checkpoints: the selection split, the selection set (`sel_ids`) and
    the selection read only when the split was used, under the default twin rule both splits' trainings ran with."""
    target_ids = sel_ids if selection == V.SELECTION_TARGET else ()
    per_seed = [{"seed": s, "best_epoch": best_epoch, **({"sel": sel_read(sh, target_ids)} if split else {})} for s, sh in seeds.items()]
    twins = {"holdout_twins": "drop"} if split else {}
    rec = {**({"selection_split": selection, "holdout_sel": sel_ids} if split else {}), "pool_ids": POOL_IDS, "epochs": V.EPOCH_CAP,
           "curve": {"1000": {"per_seed": per_seed}}, **twins}
    (root / "m05" / f"{pre}.json").write_text(json.dumps(rec), encoding="utf-8")
    for s in seeds:
        (root / "m05" / f"{pre}_model_n{913 if split else 1082}_seed{s}.pt").write_bytes(b"x")


def write_eval(root: Path, name: str, shift: float, seed: int, model: str | None, biphenylene: float = 2.0,   # noqa: PLR0913  a record's fields
               clean_shift: float | None = None) -> None:
    """An eval record as `rungC_eval_saved.py` writes it: `model` is the checkpoint it read, relative to module 05 (None: no such
    key), and every hold-out read carries its per-molecule read-outs. With `clean_shift` the record also holds hold-out (a)'s clean
    set, its read-outs that far below the lines."""
    fam = {f: 3.0 - shift + 0.01 * seed for f in P.FAMILIES}
    per_molecule = {V.PREDICTION_MOLECULE: {"corrected_freq_rms": biphenylene}}
    rec = {**({"model": model} if model else {}), "holdout_b_file": "corpus/" + P.FROZEN_B, "substituted_analytic": ["m1"],
           **{h: {"diag_rms": fam, P.RATIO: 0.2 - shift / 30 + 0.001 * seed, "corrected_freq_rms": 3.0 - shift + 0.01 * seed,
                  "per_molecule": per_molecule} for h in ("a", "b")}}
    if clean_shift is not None:
        rec[V.CLEAN_A] = {"diag_rms": {f: 3.0 - clean_shift + 0.01 * seed for f in P.FAMILIES}, P.RATIO: 0.2 - clean_shift / 30 + 0.001 * seed,
                          "corrected_freq_rms": 3.0 - clean_shift + 0.01 * seed, "dropped": [],
                          "per_molecule": {i: {"corrected_freq_rms": 2.0} for i in A8_IDS} | per_molecule}
    (root / "m05" / V.OUT / f"eval_{name}_seed{seed}.json").write_text(json.dumps(rec), encoding="utf-8")


CLEAN_DROPPED = ["B_07cadc7923", "B_3100da3761", "P3c_07cadc7923", "P3c_8448043181", "P3c_311e979a14"]
CLEAN_RULE = {"holdout_twins": V.CLEAN_TWINS, "holdout_twins_dropped": CLEAN_DROPPED}


def write_final_eval(root: Path, name: str, shift: float, seed: int, model: str | None, biphenylene: float = 2.0) -> None:
    """A final-chain eval record: the hold-outs and the clean set, both `shift` below the lines."""
    write_eval(root, name, shift, seed, model, biphenylene=biphenylene, clean_shift=shift)


def carry_v14(root: Path, shift: float = 0.1) -> None:
    """Version 1.4 carried in the test's registry as on 17 Nov 2026: chain v14_clean's three checkpoints, their training under the
    twin rule drop-any-charge, and their evals (`eval_clean_seed<S>.json`), `shift` below the lines."""
    write_record(root, V14_PREFIX, dict.fromkeys(range(3), 0.0), split=False)
    with_fields(root, V14_PREFIX, CLEAN_RULE)
    entry = {"status": "carried", "network": MR.NETWORK_NAMES[0], "version": "1.4", "chain": "v14_clean", "note": "the test's v1.4"}
    V.REGISTRY_STATUS_FILE.write_text(json.dumps({m.removeprefix("out/"): entry for m in V14_MODELS}), encoding="utf-8")
    for s in range(3):
        write_final_eval(root, "clean", shift, s, V14_MODELS[s])


def with_fields(root: Path, pre: str, fields: dict) -> None:
    """The trainer record `<pre>.json` with `fields` set."""
    path = root / "m05" / f"{pre}.json"
    path.write_text(json.dumps(json.loads(path.read_text(encoding="utf-8")) | fields), encoding="utf-8")


def full_checkpoint(w: V.Config, seed: int) -> str:
    return f"{V.prefix(w, V.FULL_TAG)}_model_n1082_seed{seed}.pt"


def winner_checkpoint(w: V.Config, seed: int) -> str:
    return f"{V.prefix(w, V.FINAL_TAG)}_model_n1082_seed{seed}.pt"


def patterns_the_runner_expands(root: Path, name: str) -> int:
    """A written chain walked through the runner's own `expand`: every argument with a '*' must be in a step the runner expands
    (17 Nov 2026: `expand` dropped glob_args and the patterns reached their programs as written). Returns the number of patterns."""
    spec = json.loads((root / "probes" / "runs" / f"{name}.json").read_text(encoding="utf-8"))
    steps = V.chain_runner.expand(spec, "py")
    literal = [(s["label"], a) for s in steps for a in s["argv"] if "*" in a and not s.get("glob_args")]
    assert not literal, f"{name}: patterns the runner would pass as written: {literal}"
    return sum("*" in a for s in steps for a in s["argv"])


def assert_final_chain(root: Path, w: V.Config, other: V.Config, carried: list[str]) -> None:
    """The final chain and its run spec as read2 wrote them: both targets with the split (§15), the winner on the whole pool, its three
    evals — and none of the frozen list's carried models (read3 reads the carried version in its own chain's evals)."""
    spec = RUNSPEC.RunSpec.model_validate_json((root / "probes" / "runspecs" / "v14_final.json").read_text(encoding="utf-8"))
    final = json.loads((root / "probes" / "runs" / "v14_final.json").read_text(encoding="utf-8"))
    assert patterns_the_runner_expands(root, "v14_stage2") == 0 and patterns_the_runner_expands(root, "v14_final") == 6   # evals, product read
    assert spec.estimate.hours == pytest.approx(3 * V.HOURS[w.schedule] * (2 + 1080 / 911) + 1.0)   # the whole pool is 18.6 % larger
    assert spec.progress.max_gap_minutes == V.MAX_GAP_MINUTES and spec.memory.peak_gb == 7.7
    assert [s["label"].split(" (")[0] for s in final["steps"]] == [
        f"train {w.name}", f"train {w.name}", f"train {w.name}", "v1.4 search register",
        *(f"eval eval_winner_seed{s}" for s in range(3)), "product error read", "v1.4 search read3"]
    assert final["steps"][3]["argv"] == ["{python}", "probes/v14_search.py", "register"]   # the registry entry before the evals
    other_step, own_step, full_step = final["steps"][:3]
    assert other_step == V.train_step(other, V.TARGET_OTHER_TAG, FINAL_SEEDS, split=V.SELECTION_TARGET, twins=V.TARGET_TWINS)  # the
    assert own_step == V.train_step(w, V.TARGET_TAG, FINAL_SEEDS, split=V.SELECTION_TARGET, twins=V.TARGET_TWINS)  # arms: own split (§15)
    for step in (other_step, own_step):
        k = step["argv"].index("--selection-split")
        assert step["argv"][k + 1] == "29:0.15" and step["argv"].count("--selection-split") == 1
        assert "--holdout-twins" not in step["argv"]                                 # the trainer's default rule, as they ran
    assert other_step["argv"].count("--aux-target") == (other.target != V.CARRIED_TARGET)
    split_twin = V.trainer_argv(w, V.prefix(w, V.FINAL_TAG), FINAL_SEEDS)             # the winner's stage command at this prefix and seeds
    k = split_twin.index("--selection-split")
    assert full_step["argv"] == [*split_twin[:k], "--holdout-twins", "drop-any-charge", *split_twin[k + 2:]]   # the split out, the twin rule in
    whole = config_from_argv(full_step["argv"][2:])
    assert whole.selection_split is None and whole.seeds == FINAL_SEEDS and whole.inner_val > 0   # early stopping keeps its inner split
    assert whole.holdout_twins == "drop-any-charge" and config_from_argv(other_step["argv"][2:]).holdout_twins == "drop"
    assert all(s["argv"][-2:] == ["--eval-ids-file", "a8=out/holdout_a_clean_2026-10-30.txt"] for s in final["steps"][4:7])
    assert all("--holdout-b-file" in s["argv"] and "--named-sets-only" not in s["argv"] for s in final["steps"][4:7])   # hold-outs read
    assert [s["argv"][2:4] for s in final["steps"][4:7]] == [
        [f"{V.OUT}/E7_rungC_v14s3win_{w.name}_model_n*_seed{s}.pt", f"{V.OUT}/eval_winner_seed{s}"] for s in range(3)]
    assert not any(c in s["argv"] for s in final["steps"] for c in carried)
    assert_product_error_step(final, spec, w)


def assert_product_error_step(final: dict, spec: RUNSPEC.RunSpec, w: V.Config) -> None:
    """After the winner's evals and before read3: the product-error read of the winner's three whole-pool models on their three
    evals, its record beside the models under the name m08.accuracy looks for, named among the chain's outputs."""
    sys.path.insert(0, str(PLAN / "modules" / "08_industry_synthesis"))
    from m08 import accuracy
    step = final["steps"][7]
    pre = f"{V.OUT}/E7_rungC_v14s3win_{w.name}"
    models = [f"{pre}_model_n*_seed{s}.pt" for s in range(3)]
    assert V.PRODUCT_SUFFIX == accuracy.PRODUCT_SUFFIX
    assert step["cwd"] == V.M05_REL and step["glob_args"]
    assert step["argv"] == ["{python}", "../../probes/product_error_read.py", "--threads", "2", "--out", f"{pre}_product_error.json",
                            "--models", *models, "--records", *(f"{V.OUT}/eval_winner_seed{s}.json" for s in range(3))]
    assert models == [s["argv"][2] for s in final["steps"][4:7]]                     # the checkpoints the evals read
    found = accuracy.product_error_path(tuple(m.replace("n*", "n1080").removeprefix("out/") for m in models))
    assert found.name == Path(step["argv"][5]).name
    assert final["outputs"] == [f"{V.M05_REL}/{pre}_product_error.json", f"{V.M05_REL}/{V.OUT}/read3.json"]
    assert any("probes/product_error_read.py" in str(s) for s in spec.sources)


def assert_a_final_chain_recorded(root: Path) -> None:
    """read2 of a winner other than the control: its record says the control did not win and names the final chain."""
    read2 = json.loads((root / "m05" / V.OUT / "read2.json").read_text(encoding="utf-8"))
    assert not read2["control_won"] and read2["final_chain"] == V.FINAL_CHAIN


def assert_both_scores_agree(root: Path, chosen: list[str]) -> None:
    """read1 and read2 where the stubbed evaluator gives the scored set the registered read-outs: both scores printed, one decision."""
    read1, read2 = (json.loads((root / "m05" / V.OUT / f"{name}.json").read_text(encoding="utf-8")) for name in ("read1", "read2"))
    report1, report2 = ((root / "m05" / V.OUT / f"{name}.md").read_text(encoding="utf-8") for name in ("read1", "read2"))
    assert read1["stage2_registered"] == chosen and read1["scores"] == pytest.approx(read1["registered_scores"])
    assert "It sends the same configurations to stage 2, in the same order." in report1
    assert read2["winner"] == read2["winner_registered"] and read2["rows"] == read2["rows_registered"]
    assert "all 169 (mean ± SE)" in report2
    assert ("Among these candidates, which stage 1 chose on the scored set, the winner rule on the registered score gives the same "
            "winner.") in report2


def write_target_arms(root: Path, w: V.Config, own: dict[int, float], other: dict[int, float]) -> None:
    """The target check's two records (§15): the winner with its own target and with the other one, both on the target set."""
    other_cfg = V.replace(w, target=next(t for t in V.TARGETS if t != w.target))
    write_record(root, V.prefix(other_cfg, V.TARGET_OTHER_TAG), other, sel_ids=TARGET_SEL_IDS, selection=V.SELECTION_TARGET)
    write_record(root, V.prefix(w, V.TARGET_TAG), own, sel_ids=TARGET_SEL_IDS, selection=V.SELECTION_TARGET)


def assert_id_files_of_both_rules(root: Path) -> None:
    """The search's id files and the target check's, side by side and never one file (§15)."""
    for tag, n in (("", 169), ("target29_", 180)):
        assert len((root / "m05" / V.OUT / f"selection_{tag}{V.SEL_ALL}.ids").read_text(encoding="utf-8").split()) == n


def read3_once_the_twin_rule_holds(root: Path, w: V.Config) -> dict:
    """read3 refuses the winner's whole-pool record until it states drop-any-charge; then it reads, deciding on (a8) and (b), and
    leaves the id files of both rules (§15)."""
    with pytest.raises(SystemExit, match=r"v14s3win_.*\.json was trained with holdout_twins None, not 'drop-any-charge'"):
        V.cmd_read3()
    with_fields(root, V.prefix(w, V.FINAL_TAG), CLEAN_RULE)
    V.cmd_read3()
    rec = json.loads((root / "m05" / V.OUT / "read3.json").read_text(encoding="utf-8"))
    assert rec["decided_on"] == ["a8", "b"] and rec["winner_holdout_twins"] == "drop-any-charge"
    assert_id_files_of_both_rules(root)
    return rec


def test_plan_to_read3_end_to_end(sandbox):
    root, carried = sandbox
    V.cmd_plan(carried)
    configs, _ = V.load_list()
    stage1 = {c.name: 0.05 * k for k, c in enumerate(configs)}                      # the later the configuration, the better its score
    stage1["c00_control"] = 0.3
    for c in configs:
        write_record(root, V.prefix(c, "s1a"), {0: stage1[c.name] + 0.01})
        write_record(root, V.prefix(c, "s1b"), {1: stage1[c.name] - 0.01})
    RUNSPEC.RunSpec.model_validate_json((root / "probes" / "runspecs" / "v14_stage1.json").read_text(encoding="utf-8"))
    stage1_chain = json.loads((root / "probes" / "runs" / "v14_stage1.json").read_text(encoding="utf-8"))
    trainings = [s for s in stage1_chain["steps"] if s["label"].startswith("train ")]
    assert [s["argv"][s["argv"].index("--seeds") + 1] for s in trainings] == ["0"] * len(configs) + ["1"] * len(configs)
    V.cmd_read1()
    read1 = json.loads((root / "m05" / V.OUT / "read1.json").read_text(encoding="utf-8"))
    chosen = read1["stage2"]
    assert chosen == [c.name for c in configs[::-1][:V.STAGE2_BEST]]
    assert all(len(v) == len(V.STAGE1_SEEDS) for v in read1["seed_scores"].values())
    stage2_chain = json.loads((root / "probes" / "runs" / "v14_stage2.json").read_text(encoding="utf-8"))
    assert all(s["argv"][s["argv"].index("--seeds") + 1] == str(V.STAGE2_SEED) for s in stage2_chain["steps"][:-1])
    by_name = {c.name: c for c in configs}
    assert stage2_chain["steps"][:-1] == [V.train_step(by_name[n], "s2", str(V.STAGE2_SEED)) for n in ["c00_control", *chosen]]
    assert json.loads((root / "probes" / "runs" / "v14_stage2.json").read_text(encoding="utf-8"))["steps"][-1]["argv"][-1] == "read2"
    for c in configs:
        if c.name in [*chosen, "c00_control"]:
            write_record(root, V.prefix(c, "s2"), {V.STAGE2_SEED: stage1[c.name]})
    RUNSPEC.RunSpec.model_validate_json((root / "probes" / "runspecs" / "v14_stage2.json").read_text(encoding="utf-8"))
    V.cmd_read2()
    best = json.loads((root / "m05" / V.OUT / "read2.json").read_text(encoding="utf-8"))["winner"]
    assert best == chosen[0]
    assert_a_final_chain_recorded(root)
    assert_both_scores_agree(root, chosen)
    w = next(c for c in configs if c.name == best)
    other = V.replace(w, target=next(t for t in V.TARGETS if t != w.target))
    assert_final_chain(root, w, other, carried)
    write_target_arms(root, w, own={0: stage1[best] + 0.01, 1: stage1[best] - 0.01, 2: stage1[best]},
                      other={0: stage1[best] + 0.2, 1: stage1[best] + 0.21, 2: stage1[best] + 0.19})   # larger shift = better
    stage_checkpoints = [f"{V.prefix(w, tag)}_model_n913_seed{s}.pt" for s, tag in enumerate(("s1a", "s1b", "s2"))]
    carry_v14(root)
    for s in range(3):
        write_final_eval(root, "winner", 0.5, s, stage_checkpoints[s])                    # what the final chain evaluated before 16 Nov
    with pytest.raises(SystemExit, match="trained with --selection-split"):
        V.cmd_read3()
    assert not (root / "m05" / V.OUT / "read3.json").exists()
    write_record(root, V.prefix(w, V.FINAL_TAG), dict.fromkeys(range(3), 0.0), split=False)
    for s in range(3):
        write_final_eval(root, "winner", 0.5, s, winner_checkpoint(w, s))
    rec = read3_once_the_twin_rule_holds(root, w)
    assert rec["promotion"]["promoted"] and rec["target_check"]["promoted"]          # the other target is better: the choice goes to the user
    assert rec["winner_trained_on"] == "whole pool" and rec["winner_best_epochs"] == [100, 100, 100]
    report = (root / "m05" / V.OUT / "read3.md").read_text(encoding="utf-8")
    assert "the choice goes to the user" in report and REGISTERED_LINE in report and "the same decision." in report \
        and rec["target_check"] == rec["target_check_registered"] and rec["prediction"]["passed"]
    assert rec["expectation"]["b"] == {"winner": pytest.approx(2.51), "carried": pytest.approx(2.91), "held": True}
    assert "hold-out (b) winner 2.51 against carried 2.91 (expected below: held)" in report
    (retrained,) = [line for line in report.splitlines() if "retrained on the whole pool" in line]
    assert "selection-set scores are not shown" in retrained and "biphenylene" in retrained


def test_read2_refuses_a_winner_at_the_cap(sandbox):
    root, carried = sandbox
    V.cmd_plan(carried)
    configs, _ = V.load_list()
    constant = [c.name for c in configs[4:] if c.schedule == "constant"][-1]        # the cap rule is the constant rate's
    shift = {c.name: 0.3 if k == 0 else 0.05 * k for k, c in enumerate(configs)}
    shift[constant] = 0.05 * len(configs) + 0.1                                     # the clear best of stage 1
    for c in configs:
        write_record(root, V.prefix(c, "s1a"), {0: shift[c.name]})
        write_record(root, V.prefix(c, "s1b"), {1: shift[c.name] + 0.02})
    V.cmd_read1()
    chosen = json.loads((root / "m05" / V.OUT / "read1.json").read_text(encoding="utf-8"))["stage2"]
    assert chosen[0] == constant
    for c in configs:
        if c.name in [*chosen, "c00_control"]:
            write_record(root, V.prefix(c, "s2"), {V.STAGE2_SEED: shift[c.name] + 0.01},
                         best_epoch=V.EPOCH_CAP if c.name == constant else 100)
    with pytest.raises(SystemExit, match="within 10% of the cap"):
        V.cmd_read2()


def test_read2_when_the_control_wins_writes_no_final_chain_and_says_the_carried_version_stands(sandbox):
    """§14 item 3: when the control wins, its whole-pool models — the carried version 1.4 — are already the final models: read2 writes
    no final chain (it would train 1.4's recipe again and read3 would compare 1.4 with a copy of itself), and read3 and register refuse."""
    root, carried = sandbox
    V.cmd_plan(carried)
    configs, _ = V.load_list()
    for k, c in enumerate(configs):
        write_record(root, V.prefix(c, "s1a"), {0: 0.05 * k})
        write_record(root, V.prefix(c, "s1b"), {1: 0.05 * k + 0.01})
    V.cmd_read1()
    chosen = json.loads((root / "m05" / V.OUT / "read1.json").read_text(encoding="utf-8"))["stage2"]
    for c in configs:
        if c.name in [*chosen, "c00_control"]:
            write_record(root, V.prefix(c, "s2"), {V.STAGE2_SEED: 3.0 if c.name == "c00_control" else 0.0})   # the control far best
    carry_v14(root)
    V.cmd_read2()
    rec = json.loads((root / "m05" / V.OUT / "read2.json").read_text(encoding="utf-8"))
    report = (root / "m05" / V.OUT / "read2.md").read_text(encoding="utf-8")
    assert rec["winner"] == "c00_control" and rec["control_won"] and rec["final_chain"] is None
    assert not (root / V.FINAL_CHAIN).exists() and not (root / "probes" / "runspecs" / "v14_final.json").exists()
    assert "**The control stands: version 1.4 stays carried.**" in report and "(chain v14_clean; out/v14/E7_rungC_v14s3clean_c00_control" \
        in report and "No final chain is written, and read3 has nothing to read." in report
    for cmd in (V.cmd_read3, V.cmd_register):
        with pytest.raises(SystemExit, match=r"read2's winner is the control \(c00_control\)"):
            cmd()


def at_read3(root: Path, carried: list[str], winner_index: int, full_epoch: int = 100) -> V.Config:
    """Every file read3 reads, written directly: the winner is the frozen list's configuration at `winner_index`."""
    V.cmd_plan(carried)
    w = V.load_list()[0][winner_index]
    (root / "m05" / V.OUT / "read2.json").write_text(json.dumps({"winner": w.name}), encoding="utf-8")
    for tag, seed in (("s1a", 0), ("s1b", 1), ("s2", V.STAGE2_SEED)):
        write_record(root, V.prefix(w, tag), {seed: 0.3})
    write_target_arms(root, w, own=dict.fromkeys(range(3), 0.05), other=dict.fromkeys(range(3), 0.1))
    write_record(root, V.prefix(w, V.FINAL_TAG), dict.fromkeys(range(3), 0.0), best_epoch=full_epoch, split=False)
    with_fields(root, V.prefix(w, V.FINAL_TAG), CLEAN_RULE)
    for s in range(3):
        write_final_eval(root, "winner", 0.5, s, winner_checkpoint(w, s))
    carry_v14(root)
    return w


def test_read3_refuses_winner_evals_of_any_other_checkpoint(sandbox):
    root, carried = sandbox
    w = at_read3(root, carried, winner_index=1)
    V.cmd_read3()                                                                   # the whole-pool checkpoints: read
    write_final_eval(root, "winner", 0.5, 1, winner_checkpoint(w, 2))                       # a whole-pool model, the wrong seed
    with pytest.raises(SystemExit, match="not seed 1 of"):
        V.cmd_read3()
    write_final_eval(root, "winner", 0.5, 1, carried[1])                                  # no trainer checkpoint's name
    with pytest.raises(SystemExit, match="not a trainer checkpoint"):
        V.cmd_read3()
    write_final_eval(root, "winner", 0.5, 1, "out/elsewhere_model_n1082_seed1.pt")        # a checkpoint without its training's record
    with pytest.raises(SystemExit, match="no trainer record"):
        V.cmd_read3()
    write_final_eval(root, "winner", 0.5, 1, f"{V.prefix(w, 's1b')}_model_n913_seed1.pt")  # one stage checkpoint among whole-pool ones
    with pytest.raises(SystemExit, match="trained with --selection-split"):
        V.cmd_read3()
    write_final_eval(root, "winner", 0.5, 1, None)                                        # a record without its model
    with pytest.raises(SystemExit, match="names no model"):
        V.cmd_read3()
    (root / "m05" / V.OUT / "eval_winner_seed1.json").unlink()                      # the eval step has not run
    with pytest.raises(SystemExit, match="no eval record"):
        V.cmd_read3()


def test_read3_applies_the_cap_rule_to_the_whole_pool_trainings(sandbox, tmp_path_factory, monkeypatch):
    root, carried = sandbox
    at_read3(root, carried, winner_index=1, full_epoch=V.EPOCH_CAP)                 # c01: a constant rate, stopped by the cap
    with pytest.raises(SystemExit, match="within 10% of the cap") as refusal:
        V.cmd_read3()
    assert "The way out" in str(refusal.value) and f"{V.RERUN_CAP} epochs" in str(refusal.value)
    other_root = tmp_path_factory.mktemp("cosine")                                  # c03: the cosine ends at the cap by construction
    carried = make_module(other_root, monkeypatch)
    w = at_read3(other_root, carried, winner_index=3, full_epoch=V.EPOCH_CAP)
    assert w.schedule == "cosine"
    V.cmd_read3()
    assert f"{V.EPOCH_CAP} LATE" in (other_root / "m05" / V.OUT / "read3.md").read_text(encoding="utf-8")


def test_read3_reads_the_prediction_on_biphenylene(sandbox):
    root, carried = sandbox
    w = at_read3(root, carried, winner_index=1)
    V.cmd_read3()
    rec = json.loads((root / "m05" / V.OUT / "read3.json").read_text(encoding="utf-8"))
    assert rec["prediction"] == {"molecule": "A_72b86c2331", "winner": [2.0] * 3, "carried": [2.0] * 3, "line": 4.7, "passed": True}
    assert "**PASS**" in (root / "m05" / V.OUT / "read3.md").read_text(encoding="utf-8")
    for s in range(3):
        write_final_eval(root, "winner", 0.5, s, winner_checkpoint(w, s), biphenylene=6.0 + s)
    V.cmd_read3()
    rec = json.loads((root / "m05" / V.OUT / "read3.json").read_text(encoding="utf-8"))
    report = (root / "m05" / V.OUT / "read3.md").read_text(encoding="utf-8")
    assert not rec["prediction"]["passed"] and rec["promotion"]["promoted"]         # a failed prediction leaves the promotion as read
    assert "winner 6.00, 7.00, 8.00 (mean 7.00), carried 2.00, 2.00, 2.00 (mean 2.00)" in report and "**FAIL**" in report
    rec_path = root / "m05" / V.OUT / "eval_clean_seed1.json"
    stripped = json.loads(rec_path.read_text(encoding="utf-8"))
    del stripped[V.CLEAN_A]["per_molecule"][V.PREDICTION_MOLECULE]["corrected_freq_rms"]
    rec_path.write_text(json.dumps(stripped), encoding="utf-8")
    with pytest.raises(SystemExit, match="no corrected_freq_rms of A_72b86c2331"):
        V.cmd_read3()


def test_read3_decides_on_the_clean_eight_and_prints_the_ten(sandbox):
    """§14's addition of 16 Nov: hold-out (a) decides on its clean eight; the ten are printed beside them, deciding nothing."""
    root, carried = sandbox
    at_read3(root, carried, winner_index=1)
    for s in range(3):                                                              # worse than the carried version on the ten
        path = root / "m05" / V.OUT / f"eval_winner_seed{s}.json"
        rec = json.loads(path.read_text(encoding="utf-8"))
        rec["a"] |= {"diag_rms": dict.fromkeys(P.FAMILIES, 3.5), P.RATIO: 0.3, "corrected_freq_rms": 3.5}
        path.write_text(json.dumps(rec), encoding="utf-8")
    V.cmd_read3()
    rec = json.loads((root / "m05" / V.OUT / "read3.json").read_text(encoding="utf-8"))
    report = (root / "m05" / V.OUT / "read3.md").read_text(encoding="utf-8")
    assert rec["promotion"]["promoted"] and not rec["on_the_ten_deciding_nothing"]["promotion"]["promoted"]
    assert "## The promotion: hold-out (a) on its eight clean molecules (a8), and hold-out (b)" in report and V.V14_TEN_NOTE in report
    assert "| (a8) | ring-ip |" in report and "| (a) | ring-ip |" in report


@pytest.mark.parametrize("fields", [{"holdout_twins": "drop"}, {"holdout_twins_dropped": ["B_07cadc7923"]}])
def test_read3_refuses_a_winner_trained_with_a_charged_twin(sandbox, fields):
    root, carried = sandbox
    w = at_read3(root, carried, winner_index=1)
    with_fields(root, V.prefix(w, V.FINAL_TAG), fields)
    with pytest.raises(SystemExit, match=r"holdout_twins 'drop', not 'drop-any-charge'|did not drop P3c_8448043181"):
        V.cmd_read3()
    assert not (root / "m05" / V.OUT / "read3.json").exists()


def test_read3_refuses_evals_without_the_clean_eight(sandbox):
    root, carried = sandbox
    at_read3(root, carried, winner_index=1)
    write_eval(root, "clean", 0.1, 0, V14_MODELS[0])                                # an eval made without a8
    with pytest.raises(SystemExit, match=r"eval_clean_seed0\.json holds no set a8"):
        V.cmd_read3()


def test_read3_reads_the_winner_against_the_registrys_carried_version(sandbox):
    """TASKS 250 (b), §14: the winner against version 1.4 as the registry carries it, read in chain v14_clean's evals; the frozen
    list's carried models (v1.3) are named as what it stands in place of, and the list itself is not rewritten."""
    root, carried = sandbox
    at_read3(root, carried, winner_index=1)
    frozen = (root / "m05" / V.OUT / "configs.json").read_bytes()
    V.cmd_read3()
    rec = json.loads((root / "m05" / V.OUT / "read3.json").read_text(encoding="utf-8"))
    report = (root / "m05" / V.OUT / "read3.md").read_text(encoding="utf-8")
    assert rec["carried"] == {"version": "1.4", "chain": "v14_clean", "models": V14_MODELS,
                              "evals": [f"eval_clean_seed{s}.json" for s in range(3)], "in_place_of": carried}
    assert "The carried side is version 1.4 (chain v14_clean; out/v14/E7_rungC_v14s3clean_c00_control_model_n1082_seed0.pt" in report
    assert f"in place of the frozen list's carried models ({', '.join(carried)})" in report and V.V14_TEN_NOTE in report
    assert V.TEN_NOTE not in report and (root / "m05" / V.OUT / "configs.json").read_bytes() == frozen
    assert "**Promotion: promoted over version 1.4**" in report and "carried as version 1.4" not in report
    assert rec["expectation"]["b"]["carried"] == pytest.approx(2.91)                 # the clean evals' (b), 0.1 below the lines


def test_read3_refuses_a_carried_side_other_than_the_registrys(sandbox):
    root, carried = sandbox
    at_read3(root, carried, winner_index=1)
    write_final_eval(root, "clean", 0.1, 1, carried[1])                             # v1.3's checkpoint under v1.4's eval name
    with pytest.raises(SystemExit, match=r"eval_clean_seed1\.json evaluated out/carried_seed1\.pt, not the carried version's "
                                         r"out/v14/E7_rungC_v14s3clean_c00_control_model_n1082_seed1\.pt"):
        V.cmd_read3()
    write_final_eval(root, "clean", 0.1, 1, V14_MODELS[1])
    status = json.loads(V.REGISTRY_STATUS_FILE.read_text(encoding="utf-8"))
    status[V14_MODELS[2].removeprefix("out/")]["status"] = "superseded"
    V.REGISTRY_STATUS_FILE.write_text(json.dumps(status), encoding="utf-8")
    with pytest.raises(SystemExit, match="read3 reads the winner against one per seed 0, 1, 2"):
        V.cmd_read3()
    carry_v14(root)
    with_fields(root, V14_PREFIX, {"holdout_twins": "drop"})
    with pytest.raises(SystemExit, match=r"v14s3clean_c00_control\.json was trained with holdout_twins 'drop'"):
        V.cmd_read3()
    assert not (root / "m05" / V.OUT / "read3.json").exists()


def damaged(rec: dict, how: str) -> dict:
    """An eval record whose clean set or hold-out (b) is not the frozen one, in one way."""
    clean = rec[V.CLEAN_A]
    if how == "missing":
        clean["per_molecule"].pop(A8_IDS[0])
    elif how == "extra":
        clean["per_molecule"]["A_07cadc7923"] = {"corrected_freq_rms": 2.0}
    elif how == "dropped":
        clean["dropped"] = [A8_IDS[0]]
    else:
        rec["holdout_b_file"] = "corpus/holdout_b_other.txt"
    return rec


@pytest.mark.parametrize(("how", "named"), [("missing", r"holds 7 molecules, not the 8 .*missing \['A_08dde334d8'\]"),
                                            ("extra", r"holds 9 molecules, not the 8 .*extra \['A_07cadc7923'\]"),
                                            ("dropped", r"holds 8 molecules, not the 8 .*dropped \['A_08dde334d8'\]"),
                                            ("b", r"read hold-out \(b\) on 'corpus/holdout_b_other\.txt', not the frozen list")])
@pytest.mark.parametrize("read", ["read3", "read-data"])
def test_the_reads_require_the_clean_eight_exactly_and_the_frozen_b(sandbox, how, named, read):
    """TASKS 250: a8 present is not enough — its eight ids, none dropped, none added — and (b) on the frozen list."""
    root, carried = sandbox
    if read == "read3":
        at_read3(root, carried, winner_index=1)
        path = root / "m05" / V.OUT / "eval_clean_seed2.json"
    else:
        at_read_data(root, carried)
        path = root / "m05" / V.OUT / "eval_carried_data_seed2.json"
    path.write_text(json.dumps(damaged(json.loads(path.read_text(encoding="utf-8")), how)), encoding="utf-8")
    with pytest.raises(SystemExit, match=rf"{path.name.replace('.', '[.]')}: its set a8 {named}" if how != "b" else
                       rf"{path.name.replace('.', '[.]')} {named}"):
        V.cmd_read3() if read == "read3" else V.cmd_read_data(replace_record=False)


def test_the_excluded_core_is_eight_of_the_selection_set():
    sets = V.selection_sets(SEL_IDS, NAMES)
    assert sets.all_ids == tuple(SEL_IDS) and sets.scored_ids == tuple(SEL_IDS[:161])
    assert len(sets.scored_ids) == V.N_SELECTION - V.N_EXCLUDED == 161
    assert sum(NAMES[i].startswith("fluoranthene") for i in sets.scored_ids) == 3   # only the named core leaves the score
    with pytest.raises(SystemExit, match="7 molecules of biphenylene among 168"):
        V.selection_sets(SEL_IDS[:-1], NAMES)                                       # another split
    with pytest.raises(SystemExit, match="9 molecules of biphenylene among 169"):
        V.selection_sets(SEL_IDS, {**NAMES, SEL_IDS[0]: "biphenylene+F"})           # another corpus
    with pytest.raises(SystemExit, match="8 molecules of biphenylene among 170"):
        V.selection_sets([*SEL_IDS, SEL_IDS[0]], NAMES)                             # an id twice
    with pytest.raises(SystemExit, match="without a manifest row"):
        V.selection_sets(SEL_IDS, {i: n for i, n in NAMES.items() if i != SEL_IDS[5]})


def test_a_selection_eval_is_made_once_checked_and_reused(sandbox, evaluator, monkeypatch):
    root, carried = sandbox
    V.cmd_plan(carried)
    pre = V.prefix(V.load_list()[0][0], "s1a")
    write_record(root, pre, {0: 0.1})
    first = V.seed_reads(pre)
    (argv,) = evaluator.calls
    assert argv[0] == sys.executable and argv[2:4] == [f"{pre}_model_n913_seed0.pt", f"{pre}_seleval_seed0.tmp"]
    assert "--named-sets-only" in argv and "--holdout-b-file" not in argv          # the selection sets alone (TASKS 129)
    assert [a for k, a in enumerate(argv) if argv[k - 1] == "--eval-ids-file"] == [
        f"{name}={V.OUT}/selection_{name}.ids" for name in (V.SEL_ALL, V.SEL_SCORED)]
    assert [len((root / "m05" / V.ids_file(name)).read_text(encoding="utf-8").split()) for name in (V.SEL_ALL, V.SEL_SCORED)] == [169, 161]
    record = root / "m05" / f"{pre}_seleval_seed0.json"
    assert record.is_file() and record.with_suffix(".md").is_file() and not list(record.parent.glob("*.tmp.*"))
    assert first[0].scored == json.loads(record.read_text(encoding="utf-8"))[V.SEL_SCORED] and first[0].sel == sel_read(0.1)
    assert V.seed_reads(pre) == first and len(evaluator.calls) == 1                 # the record is reused
    good = json.loads(record.read_text(encoding="utf-8"))
    off = {**good, V.SEL_ALL: {**good[V.SEL_ALL], P.RATIO: good[V.SEL_ALL][P.RATIO] + 0.01}}
    for bad, reason in ((off, "does not reproduce the trainer's selection score"),
                        ({**good, "model": f"{pre}_model_n913_seed1.pt"}, "not seed 0 of"),
                        ({**good, V.SEL_SCORED: good[V.SEL_ALL]}, f"its set {V.SEL_SCORED} is not the 161 molecules")):
        record.write_text(json.dumps(bad), encoding="utf-8")
        with pytest.raises(SystemExit, match=reason):
            V.seed_reads(pre)
    record.unlink()

    def failing(argv: list[str], log: Path) -> None:
        (root / "m05" / f"{argv[3]}.md").write_text("half a report", encoding="utf-8")
        raise SystemExit("the selection eval ended with exit 1")
    monkeypatch.setattr(V, "run_evaluator", failing)
    with pytest.raises(SystemExit, match="exit 1"):
        V.seed_reads(pre)
    assert not record.exists()                                                      # a failed evaluation leaves no record to reuse
    monkeypatch.setattr(V, "run_evaluator", evaluator)
    assert V.seed_reads(pre) == first and len(evaluator.calls) == 2                 # the next read makes it


def test_another_selection_set_in_a_record_is_refused(sandbox):
    root, carried = sandbox
    V.cmd_plan(carried)
    a, b = (V.prefix(c, "s1a") for c in V.load_list()[0][:2])
    write_record(root, a, {0: 0.1})
    write_record(root, b, {0: 0.1})
    V.seed_reads(a)
    rec = json.loads((root / "m05" / f"{b}.json").read_text(encoding="utf-8"))
    rec["holdout_sel"] = rec["holdout_sel"][::-1]
    (root / "m05" / f"{b}.json").write_text(json.dumps(rec), encoding="utf-8")
    with pytest.raises(SystemExit, match="do not share one split"):
        V.seed_reads(b)


def test_a_stage_record_under_another_twin_rule_is_refused(sandbox):
    """TASKS 371: the trainer draws the set after the hold-out twins leave the pool, so the search's split is read only under its rule."""
    root, carried = sandbox
    V.cmd_plan(carried)
    pre = V.prefix(V.load_list()[0][0], "s1a")
    write_record(root, pre, {0: 0.1})
    with_fields(root, pre, {"holdout_twins": "drop-any-charge"})
    with pytest.raises(SystemExit, match=r"holdout_twins 'drop-any-charge', not 'drop'"):
        V.seed_reads(pre)


def test_read1_ranks_on_the_scored_set_and_prints_the_registered_score(sandbox, evaluator):
    root, carried = sandbox
    V.cmd_plan(carried)
    configs, _ = V.load_list()
    shift = {c.name: 0.05 * k for k, c in enumerate(configs)}                       # the registered score: the later, the better
    lifted = configs[4].name                                                        # far from the registered leaders
    evaluator.gain = {lifted: 1.5}                                                  # … and the best once the excluded core is out
    for c in configs:
        write_record(root, V.prefix(c, "s1a"), {0: shift[c.name]})
        write_record(root, V.prefix(c, "s1b"), {1: shift[c.name]})
    V.cmd_read1()
    rec = json.loads((root / "m05" / V.OUT / "read1.json").read_text(encoding="utf-8"))
    registered_leaders = [c.name for c in configs[::-1][:V.STAGE2_BEST]]
    assert rec["stage2_registered"] == registered_leaders and rec["stage2"] == [lifted, *registered_leaders[:-1]]
    assert rec["scores"][lifted] < rec["registered_scores"][lifted] - 0.4
    assert all(rec["scores"][n] == pytest.approx(v) for n, v in rec["registered_scores"].items() if n != lifted)
    assert rec["registered_scores"][lifted] == pytest.approx(V.score(sel_read(shift[lifted])))
    report = (root / "m05" / V.OUT / "read1.md").read_text(encoding="utf-8")
    assert "| registered score (all 169) |" in report and "without biphenylene (161 of 169 molecules, §13)" in report
    assert f"**It would send other configurations to stage 2: {', '.join(registered_leaders)}.**" in report
    assert report.splitlines()[4].startswith(f"| 1 | {lifted} |")
    stage2_chain = json.loads((root / "probes" / "runs" / "v14_stage2.json").read_text(encoding="utf-8"))
    assert [s["argv"][3] for s in stage2_chain["steps"][:-1]] == [f"{V.OUT}/E7_rungC_v14s2_{n}" for n in ["c00_control", *rec["stage2"]]]
    assert len(evaluator.calls) == 2 * len(configs)                                 # one evaluation per stage checkpoint


def test_the_frozen_stage1_chain_comes_out_byte_identical(sandbox):
    """The chain in use was written by `plan` on 15 Nov 2026; the same inputs must give the same bytes after any change to the search."""
    root, _ = sandbox
    carried = json.loads(FROZEN_LIST.read_text(encoding="utf-8"))["carried_models"]
    for c in carried:
        (root / "m05" / c).parent.mkdir(parents=True, exist_ok=True)
        (root / "m05" / c).write_bytes(b"x")
    V.cmd_plan(carried)
    # the repository stores both files with LF; `write_text` on Windows writes CRLF
    written = {name: path.read_bytes().replace(b"\r\n", b"\n") for name, path in (
        ("chain", root / "probes" / "runs" / "v14_stage1.json"), ("list", root / "m05" / V.OUT / "configs.json"))}
    assert written["chain"] == FROZEN_STAGE1.read_bytes().replace(b"\r\n", b"\n")
    assert written["list"] == FROZEN_LIST.read_bytes().replace(b"\r\n", b"\n")


def test_a_stage2_training_is_the_frozen_stage1_command_at_the_third_seed():
    steps = json.loads(FROZEN_STAGE1.read_text(encoding="utf-8"))["steps"]
    frozen = {s["argv"][3]: s["argv"] for s in steps if s["label"].startswith("train ")}
    for c in V.frozen_list():
        was = frozen[V.prefix(c, "s1a")]
        k = was.index("--seeds")
        assert was[k + 1] == "0"
        assert V.train_step(c, "s2", str(V.STAGE2_SEED))["argv"] == [*was[:3], V.prefix(c, "s2"), *was[4:k + 1], str(V.STAGE2_SEED), *was[k + 2:]]


def test_the_selection_split_is_an_explicit_switch_of_the_trainer_command():
    c = V.control()
    default, kept, whole = (V.trainer_argv(c, "out/x", "0"), V.trainer_argv(c, "out/x", "0", selection_split=True),
                            V.trainer_argv(c, "out/x", "0", selection_split=False))
    assert default == kept and "--selection-split" in kept and "--selection-split" not in whole
    assert [x for x in kept if x not in ("--selection-split", V.SELECTION)] == whole
    with pytest.raises(TypeError):
        V.trainer_argv(c, "out/x", "0", False)                                      # keyword-only: no positional switch


def test_a_checkpoint_enters_the_registry_before_its_eval(sandbox, registry):
    """The real gate (`model_registry.require_carried`, the evaluator's first line) on a registry file of the test's own."""
    root, carried = sandbox
    V.cmd_plan(carried)
    pre = V.prefix(V.load_list()[0][0], "s1a")
    write_record(root, pre, {0: 0.1})
    model = f"{pre}_model_n913_seed0.pt"
    with pytest.raises(SystemExit, match="is not in the model registry"):           # unregistered: refused also with the exception
        MR.require_carried(root / "m05" / model, allow=True, status_file=registry)
    V.seed_reads(pre)                                                               # the stub's gate passed: the read registered it
    entry = MR.require_carried(root / "m05" / model, allow=True, status_file=registry)
    assert (entry["status"], entry["chain"], entry["network"]) == ("candidate", V.REGISTRY_CHAIN, MR.NETWORK_NAMES[0])
    with pytest.raises(SystemExit, match="has status 'candidate'"):                 # and it is no base for a read without the exception
        MR.require_carried(root / "m05" / model, status_file=registry)
    reviewed = json.loads(registry.read_text(encoding="utf-8"))
    reviewed[Path(model).name] = {**entry, "status": "invalid", "note": "reviewed"}
    registry.write_text(json.dumps(reviewed), encoding="utf-8")
    assert V.register_candidates([model]) == []                                     # a model with a status keeps it
    assert MR.status_of(root / "m05" / model, registry)["status"] == "invalid"


def test_register_enters_the_final_chains_nine_checkpoints(sandbox, registry):
    root, carried = sandbox
    w = at_read3(root, carried, winner_index=1)                                     # writes both target arms' checkpoints
    assert V.main(["register"]) == 0
    names = [Path(winner_checkpoint(w, s)).name for s in range(3)] + [
        f"E7_rungC_v14{tag}_{w.name}_model_n913_seed{s}.pt" for tag in (V.TARGET_TAG, V.TARGET_OTHER_TAG) for s in range(3)]
    carried_v14 = [m.removeprefix("out/") for m in V14_MODELS]                      # at_read3's v1.4, carried in the test registry
    assert sorted(json.loads(registry.read_text(encoding="utf-8"))) == sorted(names + carried_v14)
    assert MR.require_carried(root / "m05" / winner_checkpoint(w, 1), allow=True, status_file=registry)["status"] == "candidate"
    assert V.main(["register"]) == 0                                                # a second run enters nothing and refuses nothing
    (root / "m05" / winner_checkpoint(w, 2)).unlink()
    with pytest.raises(RuntimeError, match="matches 0 files"):                      # a training that saved no checkpoint stops the chain here
        V.main(["register"])


def test_seleval_makes_the_finished_trainings_evals_and_skips_the_rest(sandbox, evaluator, capsys):
    root, carried = sandbox
    V.cmd_plan(carried)
    configs, _ = V.load_list()
    for c in configs[:3]:
        write_record(root, V.prefix(c, "s1a"), {0: 0.1})
    write_record(root, V.prefix(configs[0], "s1b"), {1: 0.1})
    assert V.main(["seleval", "--only", configs[1].name]) == 0 and len(evaluator.calls) == 1
    out = capsys.readouterr().out
    assert f"selection eval E7_rungC_v14s1a_{configs[1].name}_seleval_seed0 made in " in out
    own = f"{V.score(sel_read(0.1)):.4f}"
    assert f"score on all 169 {own}, the trainer's {own}, difference 0.0e+00" in out
    assert "selection evals: 1 finished trainings read, 0 failed, 4 without a record" in out   # s1a, s1b, s2 and §15's two arms
    assert V.main(["seleval"]) == 0 and len(evaluator.calls) == 4                   # the three others; the first is reused
    assert f"{len(configs) * 5 - 4} without a record" in capsys.readouterr().out
    assert V.main(["seleval"]) == 0 and len(evaluator.calls) == 4
    with pytest.raises(SystemExit, match="not a configuration of the frozen list"):
        V.main(["seleval", "--only", "c99"])
    evaluator.all_shift = 0.1                                                       # an eval that does not reproduce the trainer's score
    write_record(root, V.prefix(configs[3], "s1a"), {0: 0.1})
    assert V.main(["seleval"]) == 1
    out = capsys.readouterr().out
    assert f"FAILED E7_rungC_v14s1a_{configs[3].name}: " in out and "The way out (§13)" in out and "5 finished trainings read, 1 failed" in out
    with pytest.raises(SystemExit, match="the tolerance is not loosened"):          # and read1 refuses the same record
        V.stage1_seeds(configs[3])


def test_the_registered_score_note_says_what_differs():
    assert V.registered_note(["a", "b"], ["a", "b"]) == " It sends the same configurations to stage 2, in the same order."
    assert V.registered_note(["a", "b"], ["b", "a"]) == " It sends the same configurations to stage 2, in another order: b, a."
    assert V.registered_note(["a", "b"], ["a", "c"]) == " **It would send other configurations to stage 2: a, c.**"


def test_read3_says_whether_the_expectation_of_more_data_held(sandbox):
    root, carried = sandbox
    w = at_read3(root, carried, winner_index=1)                                     # the winner's evals 0.4 below the carried ones'
    V.cmd_read3()
    rec = json.loads((root / "m05" / V.OUT / "read3.json").read_text(encoding="utf-8"))
    assert rec["expectation"]["a"]["held"] and rec["expectation"]["b"]["held"]
    for s in range(3):
        write_final_eval(root, "winner", 0.05, s, winner_checkpoint(w, s))                  # now above the carried version on both
    V.cmd_read3()
    rec = json.loads((root / "m05" / V.OUT / "read3.json").read_text(encoding="utf-8"))
    report = (root / "m05" / V.OUT / "read3.md").read_text(encoding="utf-8")
    assert not rec["expectation"]["a"]["held"] and not rec["expectation"]["b"]["held"] and not rec["promotion"]["promoted"]
    assert "(expected below: **did not hold**)" in report and "(a) is looked at per molecule before the promotion is decided" in report
    assert "The expectation decides nothing; the promotion rule does." in report


def at_read_data(root: Path, carried: list[str], shift: float = 0.5, full_epoch: int = 100) -> V.Config:
    """Every file read-data reads (chain v14_data's): the control's whole-pool record and the six evals; the new models' read-outs lie
    `shift` below the lines, the carried version's 0.1."""
    V.cmd_plan(carried)
    w = V.load_list()[0][0]
    write_record(root, V.prefix(w, V.FULL_TAG), dict.fromkeys(range(3), 0.0), best_epoch=full_epoch, split=False)
    for s in range(3):
        write_eval(root, "data", shift, s, full_checkpoint(w, s), clean_shift=shift)
        write_eval(root, "carried_data", 0.1, s, carried[s], clean_shift=0.1)
    return w


def read_data_outputs(root: Path) -> tuple[dict, str]:
    base = root / "m05" / V.OUT / "read_data"
    return json.loads(base.with_suffix(".json").read_text(encoding="utf-8")), base.with_suffix(".md").read_text(encoding="utf-8")


def test_read_data_promotes_by_the_registered_rule_and_carries_nothing(sandbox, registry):
    root, carried = sandbox
    w = at_read_data(root, carried)
    assert w.name == "c00_control" and V.main(["read-data"]) == 0
    rec, report = read_data_outputs(root)
    new, old = (P.load_eval_arm([root / "m05" / V.OUT / f"eval_{who}_seed{s}.json" for s in range(3)], holdouts=("a8", "b"))
                for who in ("data", "carried_data"))
    assert rec["decided_on"] == ["a8", "b"] and "| (a8) | ring-ip |" in report and "| (a) | ring-ip |" in report
    amended = json.loads(json.dumps(V.asdict(P.amended_promotion(new, old))))       # read3's calls, no other rule
    assert rec["promotion"] == amended and rec["promotion"]["promoted"] and rec["rule"] == V.RULE_NOTE
    assert rec["promotion"]["old_rule"]["promoted"]                                 # the rule of 26 Oct beside it
    assert "\n".join(P.comparison_table(new, old, P.compare(new, old), "v1.4 candidate", "carried")) in report
    assert f"**Promotion: promoted** ({V.RULE_NOTE})." in report and "\n".join(P.amended_lines(P.amended_promotion(new, old))) in report
    assert "By §14, by decision 57 as amended on 17 November, these three models are version 1.4." in report
    assert "carries nothing itself and changes no registry entry" in report and not registry.exists()
    assert "- hold-out (b) below the carried version on the mean of three seeds: 2.51 against 2.91 — **PASS**" in report
    assert "- hold-out (a) not above the carried version on the mean of three seeds: 2.51 against 2.91 — **PASS**" in report
    assert ("- biphenylene (A_72b86c2331) on hold-out (a) at most 4.7 on the mean of three seeds: the new models 2.00, 2.00, 2.00 "
            "(mean 2.00), the carried version 2.00, 2.00, 2.00 (mean 2.00) — **PASS**") in report
    assert report.rstrip().endswith("`probes/product_error_read.py` and is not in this read.") and "the licence's quantity" in report
    with pytest.raises(SystemExit, match="the read is on record"):                  # never overwritten silently
        V.main(["read-data"])
    assert V.main(["read-data", "--replace"]) == 0 and read_data_outputs(root) == (rec, report)


def test_read_data_does_not_promote_a_model_worse_on_one_read_out(sandbox):
    root, carried = sandbox
    w = at_read_data(root, carried)
    for s in range(3):
        write_eval(root, "data", 0.5, s, full_checkpoint(w, s), biphenylene=6.0, clean_shift=0.5)
        path = root / "m05" / V.OUT / f"eval_data_seed{s}.json"
        rec = json.loads(path.read_text(encoding="utf-8"))
        rec["a8"] = {**rec["a8"], "diag_rms": {**rec["a8"]["diag_rms"], "CH-oop": 4.0}, "corrected_freq_rms": 3.5}
        path.write_text(json.dumps(rec), encoding="utf-8")
    V.cmd_read_data(replace_record=False)
    rec, report = read_data_outputs(root)
    promo = rec["promotion"]
    assert not promo["promoted"] and promo["worse_beyond_two_se"] == ["(a8) CH-oop"]  # the guard refuses
    assert promo["composite_difference"] < -promo["threshold"]                      # though the composite alone would promote
    assert rec["on_the_ten_deciding_nothing"]["promotion"]["promoted"]              # the ten would have promoted: they do not decide
    assert "**Promotion: not promoted**" in report and "- Guard (no read-out worse beyond two SE): **worse beyond two SE on (a8) CH-oop**." \
        in report and "below it." in report
    assert ("By §14, by decision 57 as amended on 17 November, nothing is carried, and the cause is looked at per molecule before anything "
            "else is decided.") in report
    assert "against 2.91 — **PASS**" in report                                      # (b) still below
    assert "three seeds: 3.50 against 2.91 — **FAIL**" in report                    # (a) above the carried version
    assert "the new models 6.00, 6.00, 6.00 (mean 6.00)" in report and report.count("**FAIL**") == 2


def test_read_data_refuses_the_wrong_models_and_missing_evals(sandbox):
    root, carried = sandbox
    w = at_read_data(root, carried)
    write_record(root, V.prefix(w, "s1a"), {0: 0.3})
    write_eval(root, "data", 0.5, 0, f"{V.prefix(w, 's1a')}_model_n913_seed0.pt")    # a stage checkpoint: trained with the split
    with pytest.raises(SystemExit, match="trained with --selection-split"):
        V.cmd_read_data(replace_record=False)
    write_eval(root, "data", 0.5, 0, full_checkpoint(w, 0))                          # an older record: the ten only
    with pytest.raises(SystemExit, match=r"eval_data_seed0\.json holds no set a8"):
        V.cmd_read_data(replace_record=False)
    write_eval(root, "data", 0.5, 0, full_checkpoint(w, 0), clean_shift=0.5)
    write_eval(root, "carried_data", 0.1, 2, carried[0], clean_shift=0.1)           # not the carried checkpoint of that seed
    with pytest.raises(SystemExit, match=r"not the carried version's out/carried_seed2\.pt"):
        V.cmd_read_data(replace_record=False)
    for name in ("eval_carried_data_seed2.json", "eval_data_seed1.json"):
        (root / "m05" / V.OUT / name).unlink()
        with pytest.raises(SystemExit, match=f"{name}: no eval record"):
            V.cmd_read_data(replace_record=False)
        write_eval(root, name[5:-11], 0.1, int(name[-6]), carried[2] if "carried" in name else None, clean_shift=0.1)
    assert not (root / "m05" / V.OUT / "read_data.json").exists()                   # no refusal left a report


CLEAN_DROPPED = ["B_07cadc7923", "B_3100da3761", "P3c_07cadc7923", "P3c_8448043181", "P3c_311e979a14"]


def save_checkpoints(root: Path, pre: str, args: dict) -> None:
    """Three whole-pool checkpoints that hold the trainer config they were trained with (`args`, as the trainer saves it)."""
    import torch

    for s in range(3):
        torch.save({"args": args, "seed": s}, root / "m05" / f"{pre}_model_n1082_seed{s}.pt")


def whole_pool_args(w: V.Config, stage: str, twins: str | None = None) -> dict:
    """The validated config of the search's whole-pool command for `w` at `stage`, as a checkpoint saves it."""
    return config_from_argv(V.trainer_argv(w, V.prefix(w, stage), "0,1,2", selection_split=False, twins=twins)[2:]).model_dump()


def at_read_clean(root: Path, carried: list[str], twins: str | None = "drop-any-charge", changed: dict | None = None,
                  changed_args: dict | None = None) -> V.Config:
    """read-data --arm clean's files: the data arm's whole-pool record and checkpoints — saved before decision 66, so without
    network_kind — and the control's at the clean tag: trained with `twins`, CLEAN_DROPPED left out, the record's fields `changed` and
    the checkpoints' settings `changed_args`; its three evals and the carried version's three."""
    V.cmd_plan(carried)
    w = V.load_list()[0][0]
    pre, full_pre = V.prefix(w, V.CLEAN_TAG), V.prefix(w, V.FULL_TAG)
    write_record(root, full_pre, dict.fromkeys(range(3), 0.0), split=False)
    write_record(root, pre, dict.fromkeys(range(3), 0.0), split=False)
    with_fields(root, pre, {"holdout_twins": twins, "holdout_twins_dropped": CLEAN_DROPPED} | (changed or {}))
    old = whole_pool_args(w, V.FULL_TAG)
    del old["network_kind"]
    save_checkpoints(root, full_pre, old)
    save_checkpoints(root, pre, whole_pool_args(w, V.CLEAN_TAG, twins=V.CLEAN_TWINS) | (changed_args or {}))
    for s in range(3):
        write_eval(root, "clean", 0.5, s, f"{pre}_model_n1082_seed{s}.pt", clean_shift=0.5)
        write_eval(root, "carried_data", 0.1, s, carried[s], clean_shift=0.1)
    return w


def test_read_data_clean_arm_reads_the_any_charge_trainings_into_its_own_report(sandbox):
    """TASKS 253: the clean arm's prefix, evals and report are its own; the data arm's files are neither read nor written."""
    root, carried = sandbox
    w = at_read_clean(root, carried)
    assert V.prefix(w, V.CLEAN_TAG) == "out/v14/E7_rungC_v14s3clean_c00_control"
    assert V.main(["read-data", "--arm", "clean"]) == 0
    base = root / "m05" / V.OUT / "read_clean"
    rec, report = json.loads(base.with_suffix(".json").read_text(encoding="utf-8")), base.with_suffix(".md").read_text(encoding="utf-8")
    assert rec["arm"] == "clean" and rec["holdout_twins"] == "drop-any-charge" and rec["promotion"]["promoted"]
    assert report.startswith("# v1.4 on the data, clean arm (no hold-out twin of any charge) — the promotion read (design note §14)")
    assert ("trained on the whole pool without any hold-out molecule's twin of any charge (--holdout-twins drop-any-charge, TASKS 253: 5 "
            f"pool molecules left it, {', '.join(CLEAN_DROPPED)})") in report
    assert "By §14's addition of 17 November (the clean arm replaces the data arm, whose hold-out (a) was not clean for benzene), by " \
           "decision 57 as amended on 17 November, these three models are version 1.4." in report
    assert rec["meaning"].startswith("By §14's addition of 17 November")
    assert not (root / "m05" / V.OUT / "read_data.json").exists()
    with pytest.raises(SystemExit, match="the read is on record"):
        V.main(["read-data", "--arm", "clean"])


@pytest.mark.parametrize("twins", ["drop", "keep", None])
def test_read_data_clean_arm_refuses_trainings_without_drop_any_charge(sandbox, twins):
    root, carried = sandbox
    at_read_clean(root, carried, twins=twins)
    with pytest.raises(SystemExit, match=rf"v14s3clean_c00_control\.json was trained with holdout_twins {twins!r}, not 'drop-any-charge'"):
        V.cmd_read_data(replace_record=False, arm_name="clean")
    assert not (root / "m05" / V.OUT / "read_clean.json").exists()


def test_read_data_clean_arm_refuses_the_data_arms_evals(sandbox):
    root, carried = sandbox
    w = at_read_clean(root, carried)
    write_eval(root, "clean", 0.5, 0, full_checkpoint(w, 0), clean_shift=0.5)       # an s3full checkpoint under the clean arm's name
    with pytest.raises(SystemExit, match=r"eval_clean_seed0\.json evaluated .*v14s3full.*, not seed 0 of .*v14s3clean_c00_control"):
        V.cmd_read_data(replace_record=False, arm_name="clean")


@pytest.mark.parametrize(("changed", "named"), [({"dihedral_encoding": "cossin"}, r"dihedral_encoding: '\w+' -> 'cossin'"),
                                              ({"lr": 0.123}, r"lr: [0-9.e-]+ -> 0\.123")])
def test_read_data_clean_arm_refuses_another_recipe_by_name(sandbox, changed, named):
    """The clean arm changes the twin rule and nothing else: every other saved setting must be the data arm's checkpoints', seed by
    seed (the data arm's absent network_kind read by the table, so it passes)."""
    root, carried = sandbox
    at_read_clean(root, carried, changed_args=changed)
    with pytest.raises(SystemExit, match=rf"in 3 saved setting\(s\) beside the twin rule \(seed 0: {named}; seed 1: "):
        V.cmd_read_data(replace_record=False, arm_name="clean")
    assert not (root / "m05" / V.OUT / "read_clean.json").exists()


def test_read_data_clean_arm_refuses_a_pool_that_kept_benzenes_cation(sandbox):
    root, carried = sandbox
    at_read_clean(root, carried, changed={"holdout_twins_dropped": ["B_07cadc7923", "P3c_07cadc7923"]})
    with pytest.raises(SystemExit, match="did not drop P3c_8448043181, benzene's radical cation"):
        V.cmd_read_data(replace_record=False, arm_name="clean")


def test_read_data_applies_the_cap_rule(sandbox):
    root, carried = sandbox
    at_read_data(root, carried, full_epoch=V.EPOCH_CAP)
    with pytest.raises(SystemExit, match="within 10% of the cap"):
        V.cmd_read_data(replace_record=False)


def test_read_data_decides_on_the_eight_clean_molecules_and_prints_the_ten(sandbox):
    root, carried = sandbox
    w = at_read_data(root, carried)
    for s in range(3):                                                              # worse on the ten (the twins), better on the eight
        path = root / "m05" / V.OUT / f"eval_data_seed{s}.json"
        rec = json.loads(path.read_text(encoding="utf-8"))
        rec["a"] = {**rec["a"], "diag_rms": {**rec["a"]["diag_rms"], "other": 4.0}, "corrected_freq_rms": 3.5}
        path.write_text(json.dumps(rec), encoding="utf-8")
    V.cmd_read_data(replace_record=False)
    rec, report = read_data_outputs(root)
    assert rec["promotion"]["promoted"] and rec["decided_on"] == [V.CLEAN_A, "b"]
    ten = rec["on_the_ten_deciding_nothing"]["promotion"]
    assert not ten["promoted"] and ten["worse_beyond_two_se"] == ["(a) other"] and ten["old_rule"]["worse"] == ["(a) other"]
    decides, beside = report.index("## The promotion: hold-out (a) on its eight clean molecules (a8)"), report.index("## Beside it, deciding nothing")
    assert decides < report.index("**Promotion: promoted**") < beside < report.index("| (a) | other | 4.00")
    assert "The eight decide (§14's addition of 16 Nov): the carried version trained on twins of two of the ten" in report
    assert "On the ten the same rule would read: not promoted." in report and "**worse beyond two SE on (a) other**" in report
    assert "By §14, by decision 57 as amended on 17 November, these three models are version 1.4." in report
    assert "three seeds: 2.51 against 2.91 — **PASS**" in report and "3.50 against" not in report   # the expectation reads the eight
    assert w.name in report


def test_the_clean_sets_name_is_the_certificates():
    sys.path.insert(0, str(PLAN / "modules" / "08_industry_synthesis"))
    from m08 import accuracy
    assert V.CLEAN_A == accuracy.CLEAN_SET
    chain = json.loads((PLAN / "probes" / "runs" / "v14_data.json").read_text(encoding="utf-8"))
    evals = [s["argv"] for s in chain["steps"] if s["label"].startswith("eval ")]
    assert len(evals) == 6 and all(any(a.startswith(f"{V.CLEAN_A}=") for a in argv) for argv in evals)


def test_the_target_rule_takes_its_own_set_and_refuses_the_search_s():
    """§15: the target check's set is 181 molecules of split 29:0.15 with no biphenylene; the search's set (169, 8 excluded) is
    refused under it, and the target set under the search's rule."""
    sets = V.selection_sets(TARGET_SEL_IDS, NAMES, V.TARGET_RULE)
    assert sets.all_ids == sets.scored_ids == tuple(TARGET_SEL_IDS[1:]) and sets.rule == V.TARGET_RULE   # the twin is not read
    with pytest.raises(SystemExit, match=r"the registered rule \(§13, §15\) is 0 of 181"):
        V.selection_sets(SEL_IDS, NAMES, V.TARGET_RULE)
    with pytest.raises(SystemExit, match="is 8 of 169"):
        V.selection_sets(TARGET_SEL_IDS, NAMES)
    assert V.ids_file(V.SEL_ALL) != V.ids_file(V.SEL_ALL, V.TARGET_RULE)


def test_the_target_set_without_its_unread_twin_is_another_split():
    """TASKS 129: the rule leaves A_519351d19c unread; a set that does not hold it was drawn by another split."""
    with pytest.raises(SystemExit, match=r"leaves A_519351d19c unread, but the selection set does not hold it"):
        V.selection_sets([*TARGET_SEL_IDS[1:], "A2_sel000"], NAMES, V.TARGET_RULE)


def test_read3_refuses_a_target_read_that_does_not_reproduce_the_trainers_molecules(sandbox):
    """With a molecule unread the second route is per molecule: one read molecule off the trainer's read-out refuses the read."""
    root, carried = sandbox
    w = at_read3(root, carried, winner_index=1)
    V.cmd_read3()
    for s in range(3):
        (root / "m05" / f"{V.selection_eval_prefix(V.prefix(w, V.TARGET_TAG), s)}.json").unlink()
    path = root / "m05" / f"{V.prefix(w, V.TARGET_TAG)}.json"
    rec = json.loads(path.read_text(encoding="utf-8"))
    (entry,) = rec["curve"].values()
    entry["per_seed"][0]["sel"]["per_molecule"]["A2_tgt007"]["corrected_freq_rms"] = 2.5
    path.write_text(json.dumps(rec), encoding="utf-8")
    with pytest.raises(SystemExit, match=r"does not reproduce the trainer's per-molecule read-outs: largest difference 5.0e-01 "
                       r"\(corrected_freq_rms, A2_tgt007"):
        V.cmd_read3()


def target_record_edit(root: Path, pre: str, molecule: str, value) -> None:
    """Set one molecule's corrected ω rms in seed 0's trainer read of `pre` (None deletes the molecule's entry)."""
    path = root / "m05" / f"{pre}.json"
    rec = json.loads(path.read_text(encoding="utf-8"))
    (entry,) = rec["curve"].values()
    per_molecule = entry["per_seed"][0]["sel"]["per_molecule"]
    if value is None:
        del per_molecule[molecule]
    else:
        per_molecule[molecule]["corrected_freq_rms"] = value
    path.write_text(json.dumps(rec), encoding="utf-8")


def test_the_target_arms_registered_read_is_the_evaluators_on_the_read_set(sandbox, evaluator):
    """TASKS 129: the trainer's own read covers the unread twin, so the registered read is the evaluator's on the 180 (a stage keeps
    the trainer's: test_a_selection_eval_is_made_once_checked_and_reused). The unread molecule's read-out is not checked."""
    root, carried = sandbox
    w = at_read3(root, carried, winner_index=1)
    evaluator.all_shift = 0.01
    own = V.prefix(w, V.TARGET_TAG)
    target_record_edit(root, own, "A_519351d19c", 9.0)                              # unread: not compared
    read = V.seed_reads(own, V.TARGET_RULE)[0]
    trainer = json.loads((root / "m05" / f"{own}.json").read_text(encoding="utf-8"))
    (entry,) = trainer["curve"].values()
    assert read.sel["diag_rms"] != entry["per_seed"][0]["sel"]["diag_rms"]          # the evaluator's read, shifted by the stub
    assert read.sel == json.loads((root / "m05" / f"{V.selection_eval_prefix(own, 0)}.json").read_text(encoding="utf-8"))[V.SEL_ALL]
    assert "A_519351d19c" not in read.per_molecule and len(read.per_molecule) == 182   # 180 read + the two of sel_read


@pytest.mark.parametrize(("molecule", "value", "why"), [
    ("A2_tgt003", None, r"names no per-molecule read-out for 1 read molecules \(A2_tgt003\)"),
    ("A2_tgt003", float("nan"), r"A2_tgt003 has no corrected_freq_rms in the trainer's read-outs \(nan\) while the other has one")])
def test_a_target_read_without_a_checkable_molecule_is_refused(sandbox, molecule, value, why):
    root, carried = sandbox
    w = at_read3(root, carried, winner_index=1)
    own = V.prefix(w, V.TARGET_TAG)
    target_record_edit(root, own, molecule, value)
    with pytest.raises(SystemExit, match=why):
        V.seed_reads(own, V.TARGET_RULE)


def test_a_none_read_out_is_refused_with_its_reason(sandbox):
    root, carried = sandbox
    w = at_read3(root, carried, winner_index=1)
    own = V.prefix(w, V.TARGET_TAG)
    path = root / "m05" / f"{own}.json"
    rec = json.loads(path.read_text(encoding="utf-8"))
    (entry,) = rec["curve"].values()
    entry["per_seed"][0]["sel"]["per_molecule"]["A2_tgt004"]["coupling_ratio"] = None
    path.write_text(json.dumps(rec), encoding="utf-8")
    with pytest.raises(SystemExit, match=r"A2_tgt004 has no coupling_ratio in the trainer's read-outs \(None\) while the other has one"):
        V.seed_reads(own, V.TARGET_RULE)


def test_read3_refuses_target_arms_on_two_selection_sets(sandbox):
    """The two arms of the target check must share one split and one pool: an own-target record on another set of the same size, one
    trained on the search's split, and one on another pool are refused."""
    root, carried = sandbox
    w = at_read3(root, carried, winner_index=1)
    other_set = [*TARGET_SEL_IDS[:-1], "A2_sel000"]
    own = V.prefix(w, V.TARGET_TAG)
    write_record(root, own, dict.fromkeys(range(3), 0.05), sel_ids=other_set, selection=V.SELECTION_TARGET)
    with pytest.raises(SystemExit, match="do not share one split"):
        V.cmd_read3()
    write_record(root, own, dict.fromkeys(range(3), 0.05), sel_ids=TARGET_SEL_IDS)
    with pytest.raises(SystemExit, match=r"was not trained with --selection-split 29:0.15"):
        V.cmd_read3()
    write_record(root, own, dict.fromkeys(range(3), 0.05), sel_ids=TARGET_SEL_IDS, selection=V.SELECTION_TARGET)
    with_fields(root, own, {"holdout_twins": "drop-any-charge"})       # not the rule the split-29 arms ran under
    with pytest.raises(SystemExit, match=r"holdout_twins 'drop-any-charge', not 'drop'.*TASKS 371"):
        V.cmd_read3()
    write_record(root, own, dict.fromkeys(range(3), 0.05), sel_ids=TARGET_SEL_IDS, selection=V.SELECTION_TARGET)
    with_fields(root, own, {"pool_ids": POOL_IDS[1:]})
    with pytest.raises(SystemExit, match="trained on different pools"):
        V.cmd_read3()
    rec = json.loads((root / "m05" / f"{own}.json").read_text(encoding="utf-8"))
    del rec["pool_ids"]
    (root / "m05" / f"{own}.json").write_text(json.dumps(rec), encoding="utf-8")
    with pytest.raises(SystemExit, match="names no pool_ids"):
        V.cmd_read3()
    assert not (root / "m05" / V.OUT / "read3.json").exists()


def test_seleval_reads_the_target_arms_under_their_own_rule(sandbox, capsys):
    """`seleval` reads the stage records under the search's rule and the target check's arms under theirs (§15): none fails."""
    root, carried = sandbox
    w = at_read3(root, carried, winner_index=1)
    assert V.main(["seleval", "--only", w.name]) == 0
    out = capsys.readouterr().out
    assert "FAILED" not in out and "5 finished trainings read, 0 failed" in out
    assert (root / "m05" / V.ids_file(V.SEL_ALL, V.TARGET_RULE)).is_file()
