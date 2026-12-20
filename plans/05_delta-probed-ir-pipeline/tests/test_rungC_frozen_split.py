"""The rung-C trainer under --split frozen (TASKS 448): it trains on the split folder's training molecules, stops on its
validation molecules and reads no test molecule; the e6 split is as it was."""
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

pytest.importorskip("torch")
PLAN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLAN / "modules" / "05_support_predictor" / "m05"))
import e6_learning_curve as E6  # noqa: E402
import network_kind as NK  # noqa: E402
import rungC_train as RT  # noqa: E402
from rungC_config import TrainConfig, argv_of, config_from_argv, parse_config  # noqa: E402

TRAINING = ["A_1", "A_2", "B_3", "B_4", "L_5", "G_6"]
VALIDATION = ["A_7", "G_8"]
TESTS = {"split_test_new_x": ["A_9", "G_10"], "split_test_size_x": ["T_11"]}


@pytest.fixture
def split_dir(tmp_path: Path) -> Path:
    files = {"split_training_x": TRAINING, "split_validation_x": VALIDATION, **TESTS}
    for name, ids in files.items():
        (tmp_path / f"{name}.txt").write_text("\n".join(ids) + "\n", encoding="utf-8")
    return tmp_path


def config(split_dir: Path, **kw) -> TrainConfig:
    settings = {"molecules": "mol", "out_prefix": "out", "split": "frozen", "split_dir": str(split_dir), "sizes": "all",
                "patience": 20, "event_log": False} | kw
    return TrainConfig(**settings).resolved()


def loaded(ids: list[str], analytic: list[str] | None = None) -> tuple:
    """`load_corpus`'s answer for a corpus of these ids: (mols, test_a, test_b, cores, pool, substituted)."""
    mols = {i: {"masses": [1.0, 12.0], "layer": i.split("_")[0], "core": "x"} for i in ids}
    return mols, [], [], [], list(ids), list(ids if analytic is None else analytic)


def select(monkeypatch, cfg: TrainConfig, ids: list[str], analytic: list[str] | None = None, log=lambda _line: None) -> RT.Corpus:
    monkeypatch.setattr(RT, "load_corpus", lambda *_a, **_k: loaded(ids, analytic))
    return RT.select_corpus(cfg, log)


EVERY = [*TRAINING, *VALIDATION, *TESTS["split_test_new_x"], *TESTS["split_test_size_x"], "B_99"]


def test_the_pool_is_the_training_file_and_nothing_else(monkeypatch, split_dir):
    corpus = select(monkeypatch, config(split_dir), EVERY)
    assert sorted(corpus.pool) == sorted(TRAINING)
    assert corpus.pool == sorted(TRAINING, key=E6.sha)            # hash order: a smaller size is a fixed part of the pool
    assert corpus.validation == VALIDATION
    assert corpus.sizes == [len(TRAINING)]
    assert corpus.tests == {}                                      # no test molecule is read by the trainer
    held = {i for ids in TESTS.values() for i in ids} | set(VALIDATION) | {"B_99"}
    assert not held.intersection(corpus.pool)


def test_a_molecule_of_no_file_is_not_trained_on(monkeypatch, split_dir):
    assert "B_99" not in select(monkeypatch, config(split_dir), EVERY).pool


def test_a_listed_molecule_the_corpus_lacks_drops_out_and_is_counted(monkeypatch, split_dir):
    lines: list[str] = []
    corpus = select(monkeypatch, config(split_dir), [i for i in EVERY if i not in ("B_4", "G_8")], log=lines.append)
    assert "B_4" not in corpus.pool and len(corpus.pool) == 5 and corpus.validation == ["A_7"]
    assert corpus.frozen["listed"] == {"training": 6, "validation": 2}
    assert corpus.frozen["not_in_corpus"] == {"training": ["B_4"], "validation": ["G_8"]}
    assert any("training 5 of 6 listed, validation 1 of 2" in line for line in lines)


def test_under_use_analytic_a_molecule_without_analytic_labels_drops_out(monkeypatch, split_dir):
    analytic = [i for i in EVERY if i != "L_5"]
    assert "L_5" not in select(monkeypatch, config(split_dir, use_analytic=True), EVERY, analytic).pool
    assert "L_5" in select(monkeypatch, config(split_dir), EVERY, analytic).pool


def test_no_training_or_no_validation_molecule_in_the_corpus_is_refused(monkeypatch, split_dir):
    with pytest.raises(SystemExit, match="0 of its training and 2 of its validation"):
        select(monkeypatch, config(split_dir), VALIDATION)
    with pytest.raises(SystemExit, match="6 of its training and 0 of its validation"):
        select(monkeypatch, config(split_dir), TRAINING)


def test_a_test_id_in_the_training_file_stops_the_run(monkeypatch, split_dir):
    (split_dir / "split_training_x.txt").write_text("A_1\nA_9\n", encoding="utf-8")
    with pytest.raises(ValueError, match="A_9 is in training and in split_test_new_x"):
        select(monkeypatch, config(split_dir), EVERY)


def test_every_seed_stops_on_the_validation_file_and_fits_all_of_the_pool(monkeypatch, split_dir):
    cfg = config(split_dir)
    corpus = select(monkeypatch, cfg, EVERY)
    for seed in (0, 1, 2):
        assert RT.fold_ids(cfg, corpus, corpus.pool, seed) == (VALIDATION, corpus.pool)
    assert RT.fold_ids(cfg, corpus, corpus.pool[:3], 0) == (VALIDATION, corpus.pool[:3])     # the learning curve's part


def test_the_e6_split_keeps_its_seeded_inner_split():
    cfg = TrainConfig(molecules="mol", out_prefix="out", inner_val=0.15, patience=20).resolved()
    ids = [f"A_{k}" for k in range(20)]
    corpus = RT.Corpus(mols={}, pool=ids, tests={}, cores=[], sizes=[20], seeds=[0], n_atoms={})
    assert RT.fold_ids(cfg, corpus, ids, 0) == RT.inner_split(ids, 0, 0.15)
    assert RT.inner_split(ids, 0, 0.15)[0] == ["A_6", "A_7", "A_12"]         # pinned on the function as it was before --split frozen
    assert RT.fold_ids(cfg, corpus, ids, 1) != RT.fold_ids(cfg, corpus, ids, 0)


def test_the_record_names_the_split_and_no_hold_out(monkeypatch, split_dir):
    cfg = config(split_dir)
    corpus = select(monkeypatch, cfg, EVERY)
    fields = RT.split_fields(cfg, corpus)
    assert fields[NK.FIELD] == NK.MEASUREMENT and "holdout_a" not in fields and "holdout_b" not in fields
    frozen = fields["frozen_split"]
    assert frozen["split_dir"] == str(split_dir) and frozen["validation_ids"] == VALIDATION
    assert frozen["tests_not_read"] == {"split_test_new_x": 2, "split_test_size_x": 1}
    assert set(frozen["sha256"]) == {"split_training_x.txt", "split_validation_x.txt", "split_test_new_x.txt", "split_test_size_x.txt"}
    assert "no test molecule is read" in RT.corpus_line(cfg, corpus)


def test_smoke_cuts_the_pool_and_the_validation_set(monkeypatch, split_dir):
    corpus = select(monkeypatch, config(split_dir, smoke=True), EVERY)
    assert corpus.sizes == [min(RT.SMOKE_POOL, len(TRAINING))] and corpus.validation == VALIDATION[:RT.SMOKE_HOLDOUT]


@pytest.mark.parametrize(("extra", "message"), [
    ({"split_dir": None}, "--split frozen and --split-dir go together"),
    ({"patience": 0}, "--split frozen needs --patience"),
    ({"pool_layers": "A,A2,B"}, "--pool-layers filters the e6 pool"),
    ({"inner_val": 0.15}, "--inner-val would draw a second validation set"),
    ({"exclude_ids_file": "x.txt"}, "takes its training molecules from the split folder"),
    ({"size_test_min_atoms": 30}, "takes its training molecules from the split folder"),
    ({"pool_max_atoms": 30}, "takes its training molecules from the split folder"),
    ({"selection_split": "0:0.1"}, "takes its training molecules from the split folder"),
    ({"holdout_twins": "drop-any-charge"}, "has no hold-out twins rule"),
    ({"network_kind": "release"}, "a release network trains on them"),
    ({"overfit_one": "A_1"}, "--split frozen trains on its folder's molecules"),
])
def test_options_that_would_move_a_molecule_are_refused(split_dir, extra, message):
    settings = {"molecules": "mol", "out_prefix": "out", "split": "frozen", "split_dir": str(split_dir), "sizes": "all",
                "patience": 20} | extra
    with pytest.raises(ValueError) as refused:
        TrainConfig(**settings)
    assert message in str(refused.value)
    assert str(refused.value).count("\n  - ") == 1          # this option alone is what is refused


def test_a_split_dir_without_split_frozen_is_refused(split_dir):
    with pytest.raises(ValueError, match="--split frozen and --split-dir go together"):
        TrainConfig(molecules="mol", out_prefix="out", split_dir=str(split_dir))


def test_patience_needs_no_inner_val_under_a_frozen_split_and_still_does_without(split_dir):
    assert config(split_dir).patience == 20
    with pytest.raises(ValueError, match="--patience stops on the inner validation set"):
        TrainConfig(molecules="mol", out_prefix="out", patience=20)


def test_the_command_line_gives_the_settings_and_back(split_dir):
    argv = ["mol", "out", "--split", "frozen", "--split-dir", str(split_dir), "--sizes", "all", "--patience", "20"]
    cfg = parse_config(argv)
    assert (cfg.split, cfg.split_dir, cfg.patience) == ("frozen", str(split_dir), 20)
    assert config_from_argv(argv_of(cfg)) == cfg


def test_a_split_dir_that_does_not_exist_is_named_before_the_corpus_is_loaded(tmp_path):
    cfg = TrainConfig(molecules="mol", out_prefix="out", split="frozen", split_dir=str(tmp_path / "nowhere"), sizes="all", patience=20)
    assert cfg.missing_files() == [f"--split-dir {tmp_path / 'nowhere'}: not found"]


def test_a_faulty_folder_is_refused_before_the_corpus_is_loaded(monkeypatch, split_dir):
    (split_dir / "split_test_size_x.txt").unlink()
    (split_dir / "split_test_new_x.txt").unlink()

    def load_corpus(*_args, **_kwargs):
        raise AssertionError("the corpus was loaded")

    monkeypatch.setattr(RT, "load_corpus", load_corpus)
    with pytest.raises(ValueError, match="a split without a test set is not one"):
        RT.select_corpus(config(split_dir), lambda _line: None)


def test_every_molecule_a_seed_fits_or_stops_on_gets_its_tensors_and_no_other(monkeypatch, split_dir):
    cfg = config(split_dir)
    corpus = select(monkeypatch, cfg, EVERY)
    monkeypatch.setattr(RT, "load_molecule", lambda folder, use_analytic: {"folder": folder.name})
    monkeypatch.setattr(RT, "molecule_tensors", lambda i, *_rest: {"id": i})
    tensors, _ = RT.build_tensors(cfg, corpus)
    validation, fit = RT.fold_ids(cfg, corpus, corpus.pool, 0)
    assert set(tensors) == set(validation) | set(fit) == set(TRAINING) | set(VALIDATION)


def trained_under(monkeypatch, cfg: TrainConfig, corpus: RT.Corpus, n: int) -> tuple[RT.Fold, dict, list, dict]:
    """`train_and_read` with the training, the validation terms, the predictor and the saving stubbed: (the fold trained, the
    record entry, the table rows, the settings a checkpoint would carry)."""
    seen: dict = {}

    def train_fold(fold, _seed, _cfg, _progress):
        seen["fold"] = fold
        return SimpleNamespace(model=None, history=[{}], loss=SimpleNamespace(class_scale=None), best_epoch=1, output_scale=1.0,
                               class_scale=None)

    def save(_model, _loss, _path, args, *_rest, **_named):
        seen["args"] = args

    monkeypatch.setattr(RT, "train_fold", train_fold)
    monkeypatch.setattr(RT, "inner_val_terms", lambda *_a: (0.5, 0.25))
    monkeypatch.setattr(RT, "predictor", lambda *_a: None)
    monkeypatch.setattr(RT, "save_hybrid_model", save)
    out, rows = RT.train_and_read(cfg, corpus, {}, n, 0, lambda _line: None)
    return seen["fold"], out, rows, seen["args"]


def test_a_seed_trains_on_the_pool_stops_on_the_validation_file_and_reads_nothing(monkeypatch, split_dir, tmp_path):
    cfg = config(split_dir, save_model=True, head="hybrid", aux="both", out_prefix=str(tmp_path / "run"))
    corpus = select(monkeypatch, cfg, EVERY)
    for n in (3, len(corpus.pool)):
        fold, out, rows, args = trained_under(monkeypatch, cfg, corpus, n)
        assert (fold.fit_ids, fold.val_ids) == (corpus.pool[:n], VALIDATION)
        assert rows == [] and out["inner_val_ids"] == VALIDATION and (out["inner_val_main"], out["inner_val_aux"]) == (0.5, 0.25)
        assert not {"a", "b", "s", "sel", "c"} & set(out)                       # no hold-out entry: nothing was read
        assert args["split"] == "frozen" and args["split_dir"] == str(split_dir)


def test_a_checkpoint_of_the_e6_split_carries_no_split_dir(monkeypatch, tmp_path):
    cfg = TrainConfig(molecules="mol", out_prefix=str(tmp_path / "run"), inner_val=0.15, patience=20, save_model=True, head="hybrid", aux="both",
                      event_log=False).resolved()
    ids = [f"A_{k}" for k in range(20)]
    corpus = RT.Corpus(mols={}, pool=ids, tests={}, cores=[], sizes=[20], seeds=[0], n_atoms={})
    fold, _out, _rows, args = trained_under(monkeypatch, cfg, corpus, 20)
    assert "split_dir" not in args and (fold.val_ids, fold.fit_ids) == RT.inner_split(ids, 0, 0.15)


def test_the_record_says_that_no_layer_filter_and_no_twins_rule_ran(monkeypatch, split_dir):
    cfg = config(split_dir)
    corpus = select(monkeypatch, cfg, EVERY)
    record = RT.new_record(cfg, corpus, {})
    assert record["pool_layers"] is None and record["holdout_twins"] is None and record["zero_rule"] == {}
    assert record["pool_ids"] == corpus.pool and record["frozen_split"]["validation_ids"] == VALIDATION
    assert "holdout_a" not in record


def test_the_table_header_names_the_split_and_the_e6_header_is_as_it_was(split_dir):
    frozen = "\n".join(RT.table_header(config(split_dir), "2026-12-20"))
    assert f"validation and training molecules from the frozen split {split_dir.name}, patience 20; " in frozen
    assert "pool layers" not in frozen and "inner validation" not in frozen
    e6 = TrainConfig(molecules="mol", out_prefix="out", inner_val=0.15, patience=20, pool_layers="A,A2,B").resolved()
    assert "output scale rms, inner validation 0.15, patience 20; pool layers A,A2,B; " in "\n".join(RT.table_header(e6, "2026-12-20"))
