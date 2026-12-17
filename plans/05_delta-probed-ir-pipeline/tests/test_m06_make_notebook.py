"""Module 06's notebook builder and the cells it writes: one action per call, nothing stored is replaced by a failed or a quick run,
the closing texts follow the results record, and the notebook's own model, sampler, training function and metrics behave as the
notebook says. Everything written goes to tmp_path."""
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import nbformat
import pytest
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook, new_output

MODULE = Path(__file__).resolve().parents[1] / "modules" / "06_generative_candidates"
NOTEBOOK = MODULE / "notebook" / "generative_model.ipynb"
WEIGHTS = MODULE / "notebook" / "weights"
spec = importlib.util.spec_from_file_location("m06_make_notebook", MODULE / "notebook" / "make_notebook.py")
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)      # builds the cells in memory; the actions run only under __main__

MODEL_HEADER = "import math\nimport re\nimport torch\nimport torch.nn as nn\nimport torch.nn.functional as F\n"
SMILES = ["c1ccc2ccccc2c1", "c1ccc2ncccc2c1", "Clc1ccc2ccccc2c1", "c1ccc2occc2c1", "c1ccc2sccc2c1", "Cc1ccc2[nH]ccc2c1"]


def run_builder(*arguments: str, quick: bool = False) -> subprocess.CompletedProcess:
    env = {**os.environ, "PYTHONUTF8": "1"}
    env.pop("M06_QUICK", None)
    if quick:
        env["M06_QUICK"] = "1"
    return subprocess.run([sys.executable, "notebook/make_notebook.py", *arguments], cwd=MODULE, env=env,
                          capture_output=True, text=True, check=False, timeout=300)


def max_len() -> int:
    return int(re.search(r"^MAX_LEN = (\d+)", builder.SETUP_CELL, re.MULTILINE).group(1))


def model_namespace() -> dict:
    """The tokenizer and model cells on the imports they need, without the plotting and chemistry libraries of the setup cell."""
    space: dict = {}
    exec(MODEL_HEADER + f"MAX_LEN = {max_len()}\n", space)
    exec(builder.TOKEN_CELL, space)
    exec(builder.MODEL_CELL, space)
    return space


def full_namespace() -> dict:
    """Every defining cell of the notebook, the IPython magic left out; needs the notebook's whole environment."""
    for library in ("rdkit", "seaborn", "matplotlib", "pandas", "IPython"):
        pytest.importorskip(library)
    space: dict = {}
    # without the IPython magic, and without the line that makes the figures folder in the working directory
    setup = "\n".join(line for line in builder.SETUP_CELL.splitlines() if not line.startswith("%") and ".mkdir(" not in line)
    for cell in (setup, builder.DATA_CELL, builder.TOKEN_CELL, builder.MODEL_CELL, builder.TRAIN_CELL, builder.EVAL_CELL, builder.BASELINE_CELL):
        exec(cell, space)
    return space


def record(**changes: object) -> dict:
    """A results record as the notebook writes it, with round numbers."""
    def metrics(validity: float, memorisation: float, uniqueness: float) -> dict:
        return {"n_samples": 10000, "validity": validity, "uniqueness": uniqueness, "novelty": 0.9, "scaffold_novelty": 0.5,
                "memorisation": memorisation, "project_fit": 0.95, "distance_heavy_atoms": 1.0, "distance_aromatic_rings": 0.14,
                "distance_heteroatoms": 0.07, "seconds": 60.0}
    rec = {
        "quick": False, "dataset": "synthetic", "n_rows": 160972, "splits": {"train": 125065, "val": 15434, "test": 20473}, "n_too_long": 0,
        "n_several_parts": 4000, "vocab_size": 33, "params": 3201024, "n_samples": 10000,
        "demonstration": {"molecules": 4000, "epochs": 3, "minutes": 5.0, "history": [], "validity": 0.02, "n_samples": 1000},
        "training": [{"model": name, "epochs": 20, "weights from epoch": epoch, "validation loss": 0.55, "hours": hours}
                     for name, epoch, hours in (("seed0", 19, 10.1), ("seed1", 18, 11.6), ("seed2", 18, 17.0), ("conditioned", 17, 11.6))],
        "metrics": {f"seed{seed}_T{temperature}": metrics(*values) for seed in (0, 1, 2)
                    for temperature, values in ((1.0, (0.92, 0.098, 0.99)), (0.7, (0.98, 0.185, 0.94)))},
        "seed_mean": {**metrics(0.92, 0.098, 0.99), "seed_spread_validity": 0.004},
        "thresholds": builder.THRESHOLDS,
        "verdict": {"validity": True, "uniqueness": True, "novelty": True, "scaffold_novelty": True, "memorisation": True,
                    "project_fit": False, "seed_spread_validity": True, "obedience": False},
        "verdict_seed0": {"validity": True, "uniqueness": True, "novelty": True},
        "baseline": {"metrics": metrics(0.03, 0.003, 0.86), "check": {"beaten": True}},
        "failures": {"n_invalid": 761, "invalid_reasons": {"not readable as SMILES": 500, "readable, but chemically impossible": 261},
                     "invalid_examples": [{"string": "c1ccc(", "reason": "not readable as SMILES"},
                                          {"string": "c1cc1c", "reason": "readable, but chemically impossible"}],
                     "n_memorised_distinct": 853, "memorised_examples": ["c1ccc2ccccc2c1"], "n_novel": 8000, "n_outside": 400,
                     "outside_reasons": {"no fused aromatic rings": 300, "a charged atom": 100}, "n_several_parts": 200, "n_unique": 9000},
        "neighbours": [],
        "conditioning": {"obedience_all": 0.869, "n_per_request": 500, "obedience_of_all_samples": 0.72,
                         "in_training_proportions": metrics(0.92, 0.08, 0.99), "class_counts": {"<r2> <hN>": 100},
                         "per_request": [{"request": "<r2> <hN>", "validity": 0.97, "obedience": 0.979},
                                         {"request": "<r2> <hS>", "validity": 0.858, "obedience": 0.625},
                                         {"request": "<r4+> <hnone>", "validity": 0.486, "obedience": 0.811}]},
    }
    rec.update(changes)
    return rec


def record_file(folder: Path, rec: dict) -> tuple[Path, str]:
    """The record written as the notebook writes it, and the digest line the notebook prints for it."""
    text = json.dumps(rec, indent=1)
    path = folder / "results.json"
    path.write_text(text, encoding="utf-8")
    return path, f"{builder.DIGEST_LABEL} {hashlib.sha256(text.encode('utf-8')).hexdigest()[:16]}"


def stored_notebook(digest_line: str) -> nbformat.NotebookNode:
    """A stand-in for an executed notebook: the cell that printed the record's digest, and the two tagged closing cells."""
    writer = new_code_cell("results", outputs=[new_output("stream", name="stdout", text=f"results.json written | {digest_line}\n")])
    return new_notebook(cells=[writer, new_markdown_cell("old reading", metadata={"tags": [builder.READING_TAG]}),
                               new_markdown_cell("old summary", metadata={"tags": [builder.SUMMARY_TAG]})])


def sentences(text: str) -> list[str]:
    """Sentences of a paragraph: a full stop, a space and a capital letter separate two of them (a decimal point does not)."""
    return re.split(r"(?<=[.!?]) (?=[A-Z])", text.strip())


# ---- one action per call

def test_check_only_writes_nothing():
    before = NOTEBOOK.stat().st_mtime_ns if NOTEBOOK.exists() else None
    done = run_builder("--check-only")
    assert done.returncode == 0, done.stderr
    assert "every code cell compiles; nothing written" in done.stdout
    assert (NOTEBOOK.stat().st_mtime_ns if NOTEBOOK.exists() else None) == before


def test_draft_to_writes_only_the_draft(tmp_path):
    draft = tmp_path / "draft.ipynb"
    done = run_builder("--draft-to", str(draft))
    assert done.returncode == 0, done.stderr
    assert all(not cell.get("outputs") for cell in nbformat.read(draft, as_version=4).cells)


@pytest.mark.parametrize("arguments", [("--bogus",), ("--check-only", "--refill"), ("--draft-to",), ("--refill", "extra"), ("check-only",)])
def test_anything_but_one_known_flag_is_refused(arguments):
    with pytest.raises(SystemExit, match="not understood"):
        builder.parse_mode(list(arguments))


def test_parse_mode(tmp_path):
    assert builder.parse_mode([]) == ("execute", None)
    assert builder.parse_mode(["--check-only"]) == ("check-only", None)
    assert builder.parse_mode(["--refill"]) == ("refill", None)
    assert builder.parse_mode(["--draft-to", str(tmp_path / "d.ipynb")]) == ("draft-to", tmp_path / "d.ipynb")
    with pytest.raises(SystemExit, match="the stored notebook"):
        builder.parse_mode(["--draft-to", str(builder.NOTEBOOK)])


def test_refill_is_refused_under_quick_mode(monkeypatch):
    monkeypatch.setenv("M06_QUICK", "1")
    monkeypatch.setattr(builder, "refill", lambda *_: pytest.fail("refill ran under M06_QUICK=1"))
    with pytest.raises(SystemExit, match="refused under M06_QUICK=1"):
        builder.main(["--refill"])


def test_check_cells_names_a_cell_that_does_not_compile():
    with pytest.raises(SyntaxError) as error:
        builder.check_cells([new_markdown_cell("text"), new_code_cell("x = (1,")])
    assert error.value.filename == "<cell 2>"


def test_the_figure_folder_variable_is_put_back(monkeypatch):
    monkeypatch.setenv(builder.FIGURES_VARIABLE, "mine")
    with builder.kernel_figures("staging"):
        assert os.environ[builder.FIGURES_VARIABLE] == "staging"
    assert os.environ[builder.FIGURES_VARIABLE] == "mine"


# ---- what the notebook is

def code_sources(notebook_cells: list) -> list[str]:
    return [cell.source for cell in notebook_cells if cell.cell_type == "code"]


@pytest.mark.parametrize("which", ["built", "stored"])
def test_the_notebook_defines_its_system_in_its_own_cells(which):
    if which == "stored" and not NOTEBOOK.exists():
        pytest.skip("no stored notebook")
    notebook_cells = builder.cells if which == "built" else nbformat.read(NOTEBOOK, as_version=4).cells
    sources = code_sources(notebook_cells)
    for cell in (builder.DATA_CELL, builder.TOKEN_CELL, builder.MODEL_CELL, builder.TRAIN_CELL, builder.EVAL_CELL, builder.BASELINE_CELL):
        assert sources.count(cell) == 1
    assert not any("sys.path" in source or "m06" in source.replace("[m06nb]", "") for source in sources)
    if which == "stored":
        assert sources == code_sources(builder.cells)      # the stored notebook is this builder's


def test_the_summary_is_the_last_cell_and_the_reading_comes_before_the_ethics():
    tags = [cell.metadata.get("tags", [None])[0] for cell in builder.cells]
    assert tags[-1] == builder.SUMMARY_TAG and builder.cells[-1].cell_type == "markdown"
    assert tags.count(builder.READING_TAG) == 1 and tags.count(builder.SUMMARY_TAG) == 1
    assert builder.cells[tags.index(builder.READING_TAG) + 1].source.startswith("## 7. Ethics")


def test_no_cell_writes_into_the_stored_figures_folder_or_over_the_stored_record():
    sources = "\n".join(code_sources(builder.cells))
    assert '"figures/' not in sources and "savefig(FIG /" in sources
    assert 'Path("results_quick.json" if QUICK else "results.json")' in sources


def test_the_fixed_text_takes_its_numbers_from_the_training_records():
    records = builder.training_records()
    assert len(records["seed0"]["vocab"]) == builder.N_TOKENS and builder.N_TOKENS - 3 == builder.N_CHEMICAL
    kept = [builder.kept_epoch(r["history"]) for r in records.values()]
    assert (min(kept), max(kept)) == (builder.KEPT_LOW, builder.KEPT_HIGH)
    opening = builder.cells[0].source
    assert f"alphabet of {builder.N_CHEMICAL} chemical symbols" in opening and f"{builder.N_ROWS:,} such lines" in opening
    assert f"between\n{builder.HOURS_LOW} and {builder.HOURS_HIGH} hours" in opening


def test_a_training_record_that_stopped_early_is_refused_by_the_fixed_text():
    records = builder.training_records()
    records["seed1"] = {**records["seed1"], "history": records["seed1"]["history"][:-1]}
    with pytest.raises(SystemExit, match="seed1: 19 epochs"):
        builder.require_records_as_worded(records)


def test_each_stored_record_keeps_the_weights_of_the_last_epoch_that_improved_by_the_margin():
    for record_ in builder.training_records().values():
        best = float("inf")
        for row in record_["history"]:
            assert row["improved"] == (row["val_loss"] < best - 1e-4)
            best = row["val_loss"] if row["improved"] else best


# ---- the tokenizer and the model

def test_the_vocabulary_encodes_and_decodes_and_refuses_a_molecule_that_does_not_fit():
    nb = model_namespace()
    vocab = nb["Vocab"].from_smiles(SMILES)
    assert vocab.tokens[:3] == ["<pad>", "<bos>", "<eos>"] and "Cl" in vocab.tokens and "[nH]" in vocab.tokens
    for smiles in SMILES:
        ids = vocab.encode(smiles)
        assert len(ids) == max_len() and ids[0] == vocab.index["<bos>"]
        assert vocab.decode(ids[1:]) == smiles
    assert vocab.encode("C" * max_len()) is None and vocab.encode("C" * (max_len() - 2)) is not None
    conditioned = nb["Vocab"].from_smiles(SMILES, conditioning=True)
    assert conditioned.encode("c1ccc2ccccc2c1", ("<r2>", "<hnone>"))[1:3] == [conditioned.index["<r2>"], conditioned.index["<hnone>"]]
    assert {conditioned.tokens[i] for i in conditioned.never_sampled()} == {"<pad>", "<bos>", *nb["RING_TOKENS"], *nb["HETERO_TOKENS"]}
    with pytest.raises(ValueError, match="padding token"):
        nb["Vocab"](["<bos>", "<pad>", "<eos>"])


@pytest.mark.parametrize(("smiles", "expected"), [("c1ccc2ccccc2c1", "<hnone>"), ("c1ccc2ncccc2c1", "<hN>"), ("Cc1ccc2[nH]ccc2c1", "<hN>"),
                                                  ("Clc1ccc2ccccc2c1", "<hnone>"), ("Fc1ccc2occc2c1", "<hO>"), ("c1ccc2sccc2c1", "<hS>"),
                                                  ("c1nc2occc2s1", "<hmixed>")])
def test_the_heteroatom_class(smiles, expected):
    assert model_namespace()["hetero_class"](smiles) == expected


def test_the_ring_class():
    ring_class = model_namespace()["ring_class"]
    assert [ring_class(n) for n in (1, 2, 3, 4, 7)] == ["<r2>", "<r2>", "<r3>", "<r4+>", "<r4+>"]


def test_the_model_has_the_stored_models_size_and_loads_their_weights():
    torch = pytest.importorskip("torch")
    nb = model_namespace()
    for name, record_ in builder.training_records().items():
        model = nb["SmilesTransformer"](len(record_["vocab"]))
        assert model.n_params() == record_["params"]
        if not (WEIGHTS / f"{name}.pt").exists():
            pytest.skip("no weights in this checkout")
        model.load_state_dict(torch.load(WEIGHTS / f"{name}.pt", weights_only=True))      # strict: every tensor, no extra one


def test_the_sampling_path_gives_the_scores_of_the_forward_pass():
    torch = pytest.importorskip("torch")
    nb = model_namespace()
    torch.manual_seed(3)
    model = nb["SmilesTransformer"](12).eval()
    ids = torch.randint(1, 12, (5, 30))
    with torch.no_grad():
        memories = [None] * len(model.blocks)
        stepped = torch.stack([model.step(ids[:, p], p, memories) for p in range(ids.shape[1])], dim=1)
        assert torch.allclose(stepped, model(ids), atol=1e-5)


def test_the_sampler_never_draws_a_mark_ends_at_the_end_mark_and_refuses_training_mode():
    torch = pytest.importorskip("torch")
    nb = model_namespace()
    vocab = nb["Vocab"].from_smiles(SMILES, conditioning=True)
    torch.manual_seed(0)
    model = nb["SmilesTransformer"](len(vocab.tokens))
    with pytest.raises(RuntimeError, match="evaluation mode"):
        model.sample(4, vocab.start(), vocab.index["<eos>"], vocab.never_sampled())
    model.eval()
    start = vocab.start(("<r2>", "<hN>"))
    drawn = model.sample(64, start, vocab.index["<eos>"], vocab.never_sampled(), generator=torch.Generator().manual_seed(1))
    assert drawn.shape[0] == 64 and drawn.shape[1] <= max_len() - len(start)
    end = vocab.index["<eos>"]
    for row in drawn.tolist():
        body = row[: row.index(end)] if end in row else row
        assert not set(body) & set(vocab.never_sampled())            # an untrained model would draw them about one time in three
        assert all(i == 0 for i in row[len(body) + 1:])               # only padding after the end mark
    again = model.sample(64, start, end, vocab.never_sampled(), generator=torch.Generator().manual_seed(1))
    assert torch.equal(drawn, again)


# ---- training, metrics and the baseline (the notebook's whole environment)

def test_training_keeps_the_best_epoch_and_stops_after_the_patience():
    nb = full_namespace()
    pd = nb["pd"]
    frame = pd.DataFrame({"smiles": SMILES * 8, "n_arom_rings": [2] * (len(SMILES) * 8)})
    vocab = nb["Vocab"].from_smiles(SMILES, conditioning=True)
    cfg = nb["TrainConfig"](epochs=5, batch_size=16, warmup_steps=2, patience=1, min_delta=1e9, validity_samples=8)
    model, history = nb["train"](frame, frame.head(12), vocab, cfg, seed=0, conditioning=True)
    assert [row["improved"] for row in history] == [True, False]     # nothing beats the first epoch by 1e9, and the patience is one
    assert not model.training
    cfg = nb["TrainConfig"](epochs=2, batch_size=16, warmup_steps=2, validity_samples=8)
    _, history = nb["train"](frame, frame.head(12), vocab, cfg, seed=0)
    assert len(history) == 2 and history[1]["train_loss"] < history[0]["train_loss"]
    assert set(history[0]) == {"epoch", "train_loss", "val_loss", "validity", "improved", "seconds"}


def test_the_encoder_leaves_out_and_counts_a_molecule_that_does_not_fit():
    nb = full_namespace()
    frame = nb["pd"].DataFrame({"smiles": ["c1ccc2ccccc2c1", "C" * 200], "n_arom_rings": [2, 0]})
    encoded, dropped = nb["encode_frame"](frame, nb["Vocab"].from_smiles(frame.smiles), conditioning=False)
    assert tuple(encoded.shape) == (1, max_len()) and dropped == 1


def test_why_a_molecule_is_outside_the_datasets_kind():
    outside_family = full_namespace()["outside_family"]
    assert outside_family("c1ccc2ccccc2c1") is None
    assert outside_family("c1ccc2cc[nH+]cc2c1") == "a charged atom"
    assert outside_family("Brc1ccc2ccccc2c1") == "an element outside the dataset's"
    assert outside_family("c1ccc(-c2ccccc2)cc1") == "no fused aromatic rings"
    assert outside_family("c1ccc2ccccc2c1" + "C" * 30) == "more than 30 heavy atoms"


def test_the_metrics_of_a_hand_made_sample_set():
    nb = full_namespace()
    train = {"c1ccc2ccccc2c1"}
    scaffolds = {nb["murcko_scaffold"](s) for s in train}
    test_counts = nb["np"].array([nb["descriptors"](s) for s in ("c1ccc2ccccc2c1", "c1ccc2ncccc2c1")])
    samples = ["c1ccc2ccccc2c1", "c1ccc2ccccc2c1", "Cc1ccc2ccccc2c1", "c1ccc2ncccc2c1", "c1ccc(", "c1cc1c", ""]
    metrics, groups = nb["evaluate_samples"](samples, train, scaffolds, test_counts)
    assert metrics["validity"] == pytest.approx(4 / 7) and len(groups["invalid"]) == 3
    assert metrics["uniqueness"] == pytest.approx(3 / 4)             # naphthalene twice
    assert metrics["novelty"] == pytest.approx(2 / 3)                # the methyl and the aza molecule are not in the training set
    assert metrics["scaffold_novelty"] == pytest.approx(1 / 3)       # methylnaphthalene has naphthalene's scaffold
    assert metrics["memorisation"] == pytest.approx(2 / 7) and groups["memorised"] == ["c1ccc2ccccc2c1"]
    assert metrics["project_fit"] == 1.0
    empty, _ = nb["evaluate_samples"](["c1ccc(", ""], train, scaffolds, test_counts)
    assert empty == {"n_samples": 2, "validity": 0.0}                # no valid molecule: no other metric, never a silent zero
    copies, _ = nb["evaluate_samples"](["c1ccc2ccccc2c1"], train, scaffolds, test_counts)
    assert copies["memorisation"] == 1.0 and copies["novelty"] == 0.0 and "project_fit" not in copies
    with pytest.raises(ValueError, match="share of nothing"):
        nb["evaluate_samples"]([], train, scaffolds, test_counts)


def test_obedience_counts_valid_samples_of_the_requested_classes():
    nb = full_namespace()
    samples = ["c1ccc2ncccc2c1", "c1ccc2ccccc2c1", "c1ccc2cc3ncccc3cc2c1", "c1ccc("]
    assert nb["count_obeyed"](samples, "<r2>", "<hN>") == (1, 3)
    # one aromatic ring or none is not "two rings", whatever class the training data's smallest molecules fall in
    assert nb["count_obeyed"](["c1ccccc1", "CCO", "c1ccncc1", "c1ccc2ccccc2c1"], "<r2>", "<hnone>") == (1, 4)


def test_why_a_string_is_no_molecule():
    nb = full_namespace()
    assert nb["why_invalid"]("") == nb["EMPTY"]
    assert nb["why_invalid"]("c1ccc(") == nb["UNREADABLE"]
    assert nb["why_invalid"]("c1cc1c") == nb["IMPOSSIBLE"]
    assert (nb["UNREADABLE"], nb["IMPOSSIBLE"]) == (builder.UNREADABLE, builder.IMPOSSIBLE)      # the closing texts look these up


def test_seed_means_and_the_reading_of_the_thresholds():
    nb = full_namespace()
    per_seed = [{"n_samples": 10, "seconds": 1.0, "validity": v, "uniqueness": 0.96, "novelty": 0.5, "scaffold_novelty": 0.29,
                 "memorisation": 0.09, "project_fit": p, "distance_heavy_atoms": 1.0} for v, p in ((0.84, 0.3), (0.85, 0.6), (0.89, 0.6))]
    mean = nb["seed_means"](per_seed)
    assert mean["validity"] == pytest.approx(0.86) and mean["seed_spread_validity"] == pytest.approx(0.05)
    assert "n_samples" not in mean and "seconds" not in mean
    verdict = nb["read_thresholds"](mean, builder.THRESHOLDS)
    assert verdict == {"validity": True, "uniqueness": True, "novelty": True, "scaffold_novelty": False, "memorisation": True,
                       "project_fit": True, "seed_spread_validity": False}      # a distance has no threshold
    assert nb["read_thresholds"]({"project_fit": 0.61, "obedience": 0.8, "memorisation": 0.1001}, builder.THRESHOLDS) == {
        "project_fit": False, "obedience": True, "memorisation": False}
    assert nb["read_thresholds"]({"validity": 0.84, "memorisation": 0.1}, builder.THRESHOLDS) == {"validity": False, "memorisation": True}


def test_the_rule_for_the_counting_baseline():
    nb = full_namespace()
    distances = {key: 1.0 for key in nb["DISTANCE_KEYS"]}
    model = {"validity": 0.9, "project_fit": 0.9, **{key: 0.5 for key in distances}}
    assert nb["baseline_rule"](model, {"validity": 0.65, "project_fit": 0.75, **distances})["beaten"]
    assert not nb["baseline_rule"](model, {"validity": 0.66, "project_fit": 0.75, **distances})["beaten"]
    assert not nb["baseline_rule"](model, {"validity": 0.1, "project_fit": 0.76, **distances})["beaten"]
    assert not nb["baseline_rule"](model, {"validity": 0.1, "project_fit": 0.1, **distances, "distance_heteroatoms": 0.5})["beaten"]
    with pytest.raises(RuntimeError, match="no project_fit"):
        nb["baseline_rule"](model, {"validity": 0.0})


def test_the_counting_baseline_writes_only_what_it_has_seen():
    nb = full_namespace()
    counts = nb["fit_ngrams"](["CCO"], 3)
    rng = nb["random"].Random(0)
    assert {nb["sample_ngram"](counts, 3, rng) for _ in range(20)} == {"CCO"}


# ---- the closing texts

def test_the_summary_is_five_sentences_and_names_the_four_things_the_project_asks_for():
    text = builder.summary_text(record())
    heading, body = text.split("\n\n", 1)
    assert heading == builder.SUMMARY_HEADING and 4 <= len(sentences(body)) <= 6
    for phrase in ("decoder-only Transformer", "92 % of 10,000 samples are valid", "challenge in training was time",
                   "fails in strings that are no molecule, in copies and in steering", "62 % for two rings with sulfur",
                   "6 were met; not met: project fit (0.950, predicted between 0.3 and 0.6); obedience (0.720, predicted at least 0.8)", "10 to 17 hours"):
        assert phrase in body, phrase


def test_the_closing_texts_follow_the_verdict():
    all_met = record(verdict={name: True for name in record()["verdict"]})
    assert "All 8 thresholds that were written down before training were met" in builder.summary_text(all_met)
    two_missed = record()
    two_missed["verdict"]["memorisation"] = False
    two_missed["seed_mean"]["memorisation"] = 0.104
    reading = builder.reading_text(two_missed)
    assert "5 were met; not met: memorisation (0.104, predicted at most 0.1); project fit (0.950, predicted between 0.3 and 0.6)" in reading
    assert 4 <= len(sentences(builder.summary_text(two_missed).split("\n\n", 1)[1])) <= 6


def test_the_reading_quotes_this_executions_examples_and_survives_a_run_without_them():
    reading = builder.reading_text(record())
    assert reading.startswith(builder.READING_HEADING)
    assert "`c1ccc(`" in reading and "`c1cc1c`" in reading and "761 are no molecule: 500 that RDKit cannot read" in reading
    assert "300 with no fused aromatic rings; 100 with a charged atom" in reading
    assert "least for two rings with sulfur (62 %)" in reading and "four or more rings with no nitrogen, oxygen or sulfur, 49 %" in reading
    assert "epochs 17 to 19 of 20" in reading and "in 72 % of its samples, the strings that are no molecule included" in reading
    assert "By the rule fixed before training the Transformer beats it" in reading
    assert "read on that model alone, the three verdicts are the same." in reading
    bare = record()
    bare["failures"].update(invalid_examples=[], invalid_reasons={}, n_invalid=0, outside_reasons={}, n_outside=0)
    reading = builder.reading_text(bare)
    assert "0 are not of the dataset's kind. And" in reading and "0 that RDKit cannot read" in reading


def test_a_pipeline_check_says_so_in_both_closing_texts():
    quick = record(quick=True)
    assert builder.QUICK_NOTE in builder.reading_text(quick) and builder.QUICK_NOTE in builder.summary_text(quick)
    assert builder.QUICK_NOTE not in builder.reading_text(record()) + builder.summary_text(record())


def test_fill_closing_cells_needs_both_tagged_cells():
    notebook = stored_notebook("x")
    builder.fill_closing_cells(notebook, record())
    assert notebook.cells[1].source.startswith(builder.READING_HEADING) and notebook.cells[2].source.startswith(builder.SUMMARY_HEADING)
    with pytest.raises(SystemExit, match="closing cells not found"):
        builder.fill_closing_cells(new_notebook(cells=[new_markdown_cell("no tags")]), record())


# ---- refill

def test_refill_rewrites_the_closing_cells_from_the_record_of_the_stored_execution(tmp_path):
    results_path, digest_line = record_file(tmp_path, record())
    notebook_path = tmp_path / "generative_model.ipynb"
    nbformat.write(stored_notebook(digest_line), notebook_path)
    builder.refill(notebook_path, results_path)
    refilled = nbformat.read(notebook_path, as_version=4)
    assert refilled.cells[1].source.startswith(builder.READING_HEADING) and refilled.cells[2].source.startswith(builder.SUMMARY_HEADING)
    assert not (tmp_path / "generative_model.refilling.ipynb").exists()


def test_refill_refuses_a_record_of_another_execution(tmp_path):
    _, digest_line = record_file(tmp_path, record())
    notebook_path = tmp_path / "generative_model.ipynb"
    nbformat.write(stored_notebook(digest_line), notebook_path)
    other, _ = record_file(tmp_path, record(n_rows=1))
    before = notebook_path.read_bytes()
    with pytest.raises(SystemExit, match="not the record written by the execution"):
        builder.refill(notebook_path, other)
    assert notebook_path.read_bytes() == before


# ---- an execution replaces what is stored only when all of it succeeded

class Workspace:
    """A folder like the notebook's, with a stored result, and a stand-in for the kernel that 'executes' into it."""

    def __init__(self, folder: Path, recorded: dict, figures: tuple[str, ...] = builder.FIGURE_FILES, error: Exception | None = None):
        self.folder, self.recorded, self.figure_names, self.error = folder, recorded, figures, error
        self.stored, self.results, self.figures = folder / builder.NOTEBOOK.name, folder / "results.json", folder / builder.FIGURES.name
        self.building = folder / builder.BUILDING_NAME
        self.figures.mkdir()
        for name in builder.FIGURE_FILES:
            (self.figures / name).write_text("stored", encoding="utf-8")
        self.stored.write_text("stored notebook", encoding="utf-8")
        self.results.write_text("stored record", encoding="utf-8")
        self.seen_variable = None
        self.notebook = stored_notebook("x")
        self.notebook.cells[0].outputs = []
        for cell in self.notebook.cells[1:]:
            cell.source = builder.PLACEHOLDER

    def run(self, notebook: nbformat.NotebookNode, folder: Path) -> None:
        self.seen_variable = os.environ.get(builder.FIGURES_VARIABLE)
        notebook.cells[0].outputs = [new_output("stream", name="stdout", text="executed\n")]
        (folder / self.seen_variable).mkdir()
        for name in self.figure_names:
            (folder / self.seen_variable / name).write_text("new", encoding="utf-8")
        self.results.write_text(json.dumps(self.recorded), encoding="utf-8")
        if self.error is not None:
            raise self.error

    def unchanged(self) -> bool:
        return (self.stored.read_text(encoding="utf-8") == "stored notebook" and self.results.read_text(encoding="utf-8") == "stored record"
                and all((self.figures / name).read_text(encoding="utf-8") == "stored" for name in builder.FIGURE_FILES))


def test_a_successful_execution_replaces_notebook_figures_and_record_together(tmp_path, monkeypatch):
    monkeypatch.delenv(builder.FIGURES_VARIABLE, raising=False)
    work = Workspace(tmp_path, record())
    builder.execute(work.notebook, quick=False, folder=tmp_path, run=work.run)
    assert work.seen_variable == builder.STAGING_NAME and builder.FIGURES_VARIABLE not in os.environ
    assert all((work.figures / name).read_text(encoding="utf-8") == "new" for name in builder.FIGURE_FILES)
    stored = nbformat.read(work.stored, as_version=4)
    assert stored.cells[0].outputs[0].text == "executed\n" and stored.cells[2].source.startswith(builder.SUMMARY_HEADING)
    assert json.loads(work.results.read_text(encoding="utf-8")) == json.loads(json.dumps(work.recorded))
    assert not work.building.exists() and not (tmp_path / builder.STAGING_NAME).exists()


def test_a_record_the_closing_texts_cannot_be_written_from_leaves_everything_stored(tmp_path, capsys):
    broken = record()
    del broken["conditioning"]
    work = Workspace(tmp_path, broken)
    with pytest.raises(KeyError):
        builder.execute(work.notebook, quick=False, folder=tmp_path, run=work.run)
    assert work.unchanged()
    kept = nbformat.read(work.building, as_version=4)
    assert kept.cells[0].outputs[0].text == "executed\n" and [cell.source for cell in kept.cells[1:]] == [builder.PLACEHOLDER] * 2
    assert str(work.building) in capsys.readouterr().out


def test_a_cell_error_leaves_everything_stored_and_keeps_the_outputs_so_far(tmp_path):
    work = Workspace(tmp_path, record(), error=RuntimeError("a cell failed"))
    with pytest.raises(RuntimeError, match="a cell failed"):
        builder.execute(work.notebook, quick=False, folder=tmp_path, run=work.run)
    assert work.unchanged() and nbformat.read(work.building, as_version=4).cells[0].outputs[0].text == "executed\n"


def test_a_missing_figure_leaves_everything_stored(tmp_path):
    work = Workspace(tmp_path, record(), figures=builder.FIGURE_FILES[:-1])
    with pytest.raises(SystemExit, match=builder.FIGURE_FILES[-1]):
        builder.execute(work.notebook, quick=False, folder=tmp_path, run=work.run)
    assert work.unchanged() and work.building.exists()


def test_a_failed_first_execution_leaves_no_record_behind(tmp_path):
    work = Workspace(tmp_path, record(), error=RuntimeError("a cell failed"))
    work.results.unlink()
    with pytest.raises(RuntimeError):
        builder.execute(work.notebook, quick=False, folder=tmp_path, run=work.run)
    assert not work.results.exists()


def test_a_quick_check_writes_beside_the_stored_result(tmp_path):
    work = Workspace(tmp_path, record(quick=True))
    work.results = tmp_path / "results_quick.json"            # where a quick run's cell writes its record
    builder.execute(work.notebook, quick=True, folder=tmp_path, run=work.run)
    assert work.seen_variable == builder.QUICK_FIGURES_NAME
    assert (tmp_path / "results.json").read_text(encoding="utf-8") == "stored record" and work.stored.read_text(encoding="utf-8") == "stored notebook"
    assert all((work.figures / name).read_text(encoding="utf-8") == "stored" for name in builder.FIGURE_FILES)
    assert builder.QUICK_NOTE in nbformat.read(tmp_path / builder.QUICK_NOTEBOOK_NAME, as_version=4).cells[2].source


def test_promote_figures_moves_all_or_nothing(tmp_path):
    staging, target = tmp_path / "staging", tmp_path / "figures"
    staging.mkdir()
    target.mkdir()
    for name in builder.FIGURE_FILES:
        (target / name).write_text("stored", encoding="utf-8")
    for name in builder.FIGURE_FILES[:-1]:
        (staging / name).write_text("new", encoding="utf-8")
    with pytest.raises(SystemExit, match=builder.FIGURE_FILES[-1]):
        builder.promote_figures(staging, target)
    assert all((target / name).read_text(encoding="utf-8") == "stored" for name in builder.FIGURE_FILES)
    (staging / builder.FIGURE_FILES[-1]).write_text("new", encoding="utf-8")
    builder.promote_figures(staging, target)
    assert all((target / name).read_text(encoding="utf-8") == "new" for name in builder.FIGURE_FILES) and not staging.exists()


def test_the_closing_texts_say_so_when_the_baseline_is_not_beaten_or_seed_0_reads_differently():
    lost = record()
    lost["baseline"]["check"]["beaten"] = False
    lost["verdict_seed0"]["novelty"] = False
    reading = builder.reading_text(lost)
    assert "the Transformer does not beat it, which counts as a failure of the model" in reading
    assert "read on that model alone, the verdict differs for novelty." in reading


@pytest.mark.parametrize("measure", ["validity", "memorisation", "uniqueness"])
def test_a_record_that_contradicts_the_sentence_on_temperature_is_refused(measure):
    rec = record()
    for seed in (0, 1, 2):
        rec["metrics"][f"seed{seed}_T0.7"][measure] = rec["seed_mean"][measure] + (0.01 if measure == "uniqueness" else -0.01)
    for text in (builder.reading_text, builder.summary_text):
        with pytest.raises(SystemExit, match=r"temperature 0\.7 would be false"):
            text(rec)


def test_figures_left_by_an_earlier_run_are_never_taken_for_this_ones(tmp_path):
    work = Workspace(tmp_path, record(), figures=())
    stale = tmp_path / builder.STAGING_NAME
    stale.mkdir()
    for name in (*builder.FIGURE_FILES, "extra.png"):
        (stale / name).write_text("stale", encoding="utf-8")
    with pytest.raises(SystemExit, match=builder.FIGURE_FILES[0]):
        builder.execute(work.notebook, quick=False, folder=tmp_path, run=work.run)
    assert work.unchanged()


def test_a_failure_while_the_figures_are_moved_puts_the_stored_ones_back(tmp_path, monkeypatch):
    work = Workspace(tmp_path, record())
    replace = os.replace

    def failing_replace(source, target):
        if Path(source) == tmp_path / builder.STAGING_NAME / builder.FIGURE_FILES[1]:
            raise PermissionError("the figure is open in a viewer")
        replace(source, target)

    monkeypatch.setattr(builder.os, "replace", failing_replace)
    with pytest.raises(PermissionError):
        builder.execute(work.notebook, quick=False, folder=tmp_path, run=work.run)
    monkeypatch.undo()
    assert work.unchanged() and work.building.exists()


# ---- the registered denominators, complete verdicts and a failure that keeps its record

def test_a_failed_run_keeps_the_record_it_wrote_and_the_last_step_is_guarded(tmp_path, monkeypatch, capsys):
    work = Workspace(tmp_path, record())
    replace = os.replace

    def failing_replace(source, target):
        if Path(target) == work.stored:
            raise PermissionError("the notebook is open in an editor")
        replace(source, target)

    monkeypatch.setattr(builder.os, "replace", failing_replace)
    with pytest.raises(PermissionError):
        builder.execute(work.notebook, quick=False, folder=tmp_path, run=work.run)
    monkeypatch.undo()
    assert work.unchanged() and work.building.exists()
    kept = tmp_path / ("results" + builder.FAILED_SUFFIX)
    assert json.loads(kept.read_text(encoding="utf-8")) == json.loads(json.dumps(work.recorded)) and kept.name in capsys.readouterr().out


def test_a_cell_error_before_any_record_keeps_none(tmp_path, capsys):
    work = Workspace(tmp_path, record())
    stale = tmp_path / ("results" + builder.FAILED_SUFFIX)
    stale.write_text("the record of an earlier failed run", encoding="utf-8")

    def fails_at_once(notebook, folder):
        raise RuntimeError("a cell failed")

    with pytest.raises(RuntimeError):
        builder.execute(work.notebook, quick=False, folder=tmp_path, run=fails_at_once)
    assert not stale.exists() and builder.FAILED_SUFFIX not in capsys.readouterr().out


def test_seed_means_refuse_sample_sets_with_different_metrics():
    nb = full_namespace()
    whole = {"n_samples": 10, "validity": 0.9, "project_fit": 0.5}
    with pytest.raises(ValueError, match="do not hold the same metrics"):
        nb["seed_means"]([whole, {"n_samples": 10, "validity": 0.9}])


@pytest.mark.parametrize(("value", "phrase"), [(0.95, "lies above its range"), (0.2, "lies below its range"), (0.45, "")])
def test_a_project_fit_outside_its_range_is_explained_on_its_own_side(value, phrase):
    changed = record()
    changed["seed_mean"]["project_fit"] = value
    sentence = builder.project_fit_sentence(changed)
    assert (phrase in sentence and sentence.startswith(" The project fit")) if phrase else sentence == ""
    if value > builder.THRESHOLDS["project_fit"][1]:
        assert "show only: a charged atom and no fused aromatic rings." in sentence


def test_the_reading_counts_empty_strings_and_reads_obedience_on_all_samples():
    changed = record()
    changed["failures"]["invalid_reasons"][builder.EMPTY] = 61
    reading = builder.reading_text(changed)
    assert "61 are empty strings." in reading and "61 are empty" not in builder.reading_text(record())
    assert "in 72 % of its samples" in reading and "among its valid samples the share is 87 %" in reading
    assert "obedience (0.720, predicted at least 0.8)" in reading


def test_a_pipeline_check_is_not_refused_for_what_its_few_samples_show():
    flat = record(quick=True)
    for seed in (0, 1, 2):
        flat["metrics"][f"seed{seed}_T0.7"]["uniqueness"] = flat["seed_mean"]["uniqueness"]
    assert builder.cooler_sampling(flat)["uniqueness"] == pytest.approx(flat["seed_mean"]["uniqueness"])
    flat["quick"] = False
    flat["metrics"]["seed0_T0.7"]["uniqueness"] += 0.01                # clearly above the mean: the sentence would be false
    with pytest.raises(SystemExit, match="would be false"):
        builder.cooler_sampling(flat)


def test_refill_takes_the_builders_text_cells_and_refuses_a_changed_code_cell(tmp_path):
    stored = new_notebook(cells=[new_markdown_cell("an old opening"), new_code_cell("print(1)"),
                                 new_markdown_cell(builder.PLACEHOLDER, metadata={"tags": [builder.READING_TAG]}),
                                 new_markdown_cell(builder.PLACEHOLDER, metadata={"tags": [builder.SUMMARY_TAG]})])
    recorded = record()
    record_text = json.dumps(recorded)
    digest = hashlib.sha256(record_text.encode("utf-8")).hexdigest()[:16]
    stored.cells[1].outputs = [new_output("stream", name="stdout", text=f"{builder.DIGEST_LABEL} {digest}\n")]
    notebook_path, results_path = tmp_path / "stored.ipynb", tmp_path / "results.json"
    nbformat.write(stored, notebook_path)
    results_path.write_text(record_text, encoding="utf-8")
    built = [new_markdown_cell("the new opening"), new_code_cell("print(1)"), new_markdown_cell("x"), new_markdown_cell("y")]
    builder.refill(notebook_path, results_path, built)
    after = nbformat.read(notebook_path, as_version=4)
    assert after.cells[0].source == "the new opening" and after.cells[1].outputs[0].text.startswith(builder.DIGEST_LABEL)
    assert after.cells[2].source.startswith(builder.READING_HEADING) and builder.STORED_TEXT_NOTE in after.cells[2].source
    built[1] = new_code_cell("print(2)")
    with pytest.raises(SystemExit, match="code cell 2"):
        builder.refill(notebook_path, results_path, built)
    with pytest.raises(SystemExit, match="does not have the builder's cells"):
        builder.refill(notebook_path, results_path, built[:3])
