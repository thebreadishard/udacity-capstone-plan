"""Module 05's notebook builder: it does exactly one thing per call and refuses anything else before writing; `--check-only` and
`--draft-to` leave the executed notebook alone (TASKS 20); a quick check and a failed run cannot overwrite the stored figures; `--refill`
rewrites the closing cells only from the record of the stored execution. Everything written goes to tmp_path."""
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import nbformat
import pytest
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook, new_output

MODULE = Path(__file__).resolve().parents[1] / "modules" / "05_support_predictor"
NOTEBOOK = MODULE / "notebook" / "deep_learning.ipynb"
spec = importlib.util.spec_from_file_location("m05_make_notebook", MODULE / "notebook" / "make_notebook.py")
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)      # builds the cells in memory; the actions run only under __main__
cr = builder.cr


def run_builder(*arguments: str, quick: bool = False) -> subprocess.CompletedProcess:
    env = {**os.environ, "PYTHONUTF8": "1"}
    env.pop("M05_QUICK", None)
    if quick:
        env["M05_QUICK"] = "1"
    return subprocess.run([sys.executable, "notebook/make_notebook.py", *arguments], cwd=MODULE, env=env,
                          capture_output=True, text=True, check=False, timeout=300)


def record() -> dict:
    families = {"CH-stretch": (43.78, 2.71, 2.97, 2.65, 0.47), "CH-oop": (24.08, 8.12, 4.04, 4.54, 3.21),
                "ring-ip": (20.34, 15.64, 5.35, 5.60, 4.02), "other": (19.23, 14.53, 8.08, 9.36, 2.42)}
    rms = {fam: {name: {"diag": diag, "coup": coup} for name, diag in zip(("zero", "family-median", "baseline", "4 layers"), values, strict=True)}
           for fam, (*values, coup) in families.items()}
    return {"release": "synthetic.npz", "n_molecules": 224, "n_modes_total": 14607, "splits": {"train": 186, "val": 18, "test": 20},
            "quick": False, "epochs": 30, "seeds": [0, 1, 2], "parameters": {"baseline": 135939, "4 layers": 235907},
            "best_epochs": {"baseline": [29, 29, 29], "4 layers": [17, 29, 16]}, "test_rms": rms,
            "pair_ap": {"baseline": 0.2923, "4 layers": 0.2646, "resonance-rule": 0.0623},
            "loss_curves": {name: [{"train": [20.0 - 0.1 * epoch for epoch in range(30)], "val": [15.0 + 0.2 * abs(epoch - best) for epoch in range(30)]}
                                   for best in bests] for name, bests in (("baseline", [29, 29, 29]), ("4 layers", [17, 29, 16]))}}


def stored_notebook(rec: dict) -> nbformat.NotebookNode:
    """A stand-in for an executed notebook: the evaluation outputs of `rec`, and the two tagged closing cells."""
    lines = "".join(cr.AP_LINE.format(name=name, ap=rec["pair_ap"][name], rule=rec["pair_ap"]["resonance-rule"]) + "\n" for name in cr.NETWORKS)
    ring = rec["test_rms"]["ring-ip"]
    row = "ring-ip " + " ".join(f"{ring[name]['diag']:.2f}" for name in ("4 layers", "baseline", "family-median", "zero"))
    evaluation = new_code_cell("tab", outputs=[new_output("stream", name="stdout", text=lines),
                                               new_output("execute_result", data={"text/plain": row}, execution_count=1)])
    return new_notebook(cells=[evaluation, new_markdown_cell("old reading", metadata={"tags": [builder.READING_TAG]}),
                               new_markdown_cell("old summary", metadata={"tags": [builder.SUMMARY_TAG]})])


def test_check_only_writes_nothing():
    before = NOTEBOOK.stat().st_mtime_ns
    done = run_builder("--check-only")
    assert done.returncode == 0, done.stderr
    assert "every code cell compiles; nothing written" in done.stdout
    assert NOTEBOOK.stat().st_mtime_ns == before
    assert not (MODULE / "notebook" / "deep_learning.building.ipynb").exists()


def test_draft_to_writes_only_the_draft(tmp_path):
    before = NOTEBOOK.stat().st_mtime_ns
    draft = tmp_path / "draft.ipynb"
    done = run_builder("--draft-to", str(draft))
    assert done.returncode == 0, done.stderr
    assert draft.exists()
    assert NOTEBOOK.stat().st_mtime_ns == before


@pytest.mark.parametrize("arguments", [("--bogus",), ("--check-only", "--refill"), ("--draft-to",), ("--refill", "extra"), ("check-only",)])
def test_anything_but_one_known_flag_is_refused_before_anything_is_written(arguments):
    before = NOTEBOOK.stat().st_mtime_ns
    done = run_builder(*arguments)
    assert done.returncode != 0
    assert builder.USAGE in done.stderr
    assert NOTEBOOK.stat().st_mtime_ns == before
    assert not (MODULE / "notebook" / "deep_learning.building.ipynb").exists()


def test_parse_mode():
    assert builder.parse_mode([]) == ("execute", None)
    assert builder.parse_mode(["--check-only"]) == ("check-only", None)
    assert builder.parse_mode(["--refill"]) == ("refill", None)
    assert builder.parse_mode(["--draft-to", "x.ipynb"]) == ("draft-to", Path("x.ipynb"))
    with pytest.raises(SystemExit, match="usage"):
        builder.parse_mode(["--draft-to", "x.ipynb", "--refill"])
    with pytest.raises(SystemExit, match="usage"):
        builder.parse_mode(["--draft-to", "--check-only"])
    for stored in (str(NOTEBOOK), str(NOTEBOOK.parent / "figures" / ".." / NOTEBOOK.name)):
        with pytest.raises(SystemExit, match="is the stored notebook"):
            builder.parse_mode(["--draft-to", stored])


def test_refill_is_refused_under_quick_mode():
    before = NOTEBOOK.stat().st_mtime_ns
    done = run_builder("--refill", quick=True)
    assert done.returncode != 0
    assert "refused under M05_QUICK=1" in done.stderr
    assert NOTEBOOK.stat().st_mtime_ns == before


def test_no_cell_writes_into_the_stored_figures_folder():
    sources = [cell.source for cell in builder.cells if cell.cell_type == "code"]
    setup = next(source for source in sources if "FIG = Path(" in source)
    # the notebook on its own (a grader's `jupyter nbconvert --execute`) writes to figures/; only the builder's variable redirects it
    assert 'FIG = Path(os.environ.get("M05_FIGURES", "figures_quick" if QUICK else "figures")); FIG.mkdir(exist_ok=True)' in setup
    assert (builder.FIGURES_VARIABLE, builder.QUICK_FIGURES_NAME, builder.FIGURES.name) == ("M05_FIGURES", "figures_quick", "figures")
    assert builder.STAGING_NAME not in (builder.FIGURES.name, builder.QUICK_FIGURES_NAME)
    for source in sources:
        assert builder.STAGING_NAME not in source and 'Path("figures")' not in source
    named = [name for name in builder.FIGURE_FILES if any(f'"{name}"' in source for source in sources)]
    assert named == list(builder.FIGURE_FILES)          # every figure the builder promotes is written by a cell under its stored name
    assert all("savefig(FIG / " in source for source in sources if "savefig(" in source)


def test_the_training_cell_takes_its_patience_and_the_split_from_the_one_implementation():
    sources = "\n".join(cell.source for cell in builder.cells if cell.cell_type == "code")
    assert f"PATIENCE = {cr.PATIENCE} " in sources and "patience=PATIENCE)" in sources and "patience=6" not in sources
    assert "def split_of(mol_id: str) -> str:" in sources
    assert sum(builder.N_SPLIT.values()) == builder.N_MOL
    assert f"FAMILY_WORDS = {cr.FAMILY_WORDS!r}" in sources and f"AP_LINE = {cr.AP_LINE!r}" in sources


def test_the_summary_is_the_last_cell_and_the_builder_types_no_result():
    assert builder.cells[-1].metadata["tags"] == [builder.SUMMARY_TAG] and builder.cells[-2].metadata["tags"] == [builder.READING_TAG]
    source = (MODULE / "notebook" / "make_notebook.py").read_text(encoding="utf-8")
    for typed in ("136 k", "6.49", "6.40", "80 %", "permutation-aware", "psi4 and pyscf", '"Figure 2"', '"Figure 3"'):
        assert typed not in source
    markdown = "\n".join(cell.source for cell in builder.cells if cell.cell_type == "markdown")
    assert f"{builder.P3_ZERO:.2f} cm⁻¹ without a model and {builder.P3_BEST:.2f} cm⁻¹ with the best one" in markdown
    assert f"{builder.N_MODES:,} labelled vibrations, in {builder.N_MOL} sequences" in markdown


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
    assert all((target / name).read_text(encoding="utf-8") == "new" for name in builder.FIGURE_FILES)
    assert not staging.exists()


def test_refill_rewrites_the_closing_cells_from_the_record_of_the_stored_execution(tmp_path):
    rec = record()
    notebook_path, results_path = tmp_path / "deep_learning.ipynb", tmp_path / "results.json"
    nbformat.write(stored_notebook(rec), notebook_path)
    results_path.write_text(json.dumps(rec), encoding="utf-8")
    builder.refill(notebook_path, results_path)
    refilled = nbformat.read(notebook_path, as_version=4)
    assert refilled.cells[1].source.startswith(cr.READING_HEADING) and "**The band shifts are learned.**" in refilled.cells[1].source
    assert refilled.cells[2].source.startswith(cr.SUMMARY_HEADING)
    assert "**What the loss curves show.**" in refilled.cells[1].source
    assert not (tmp_path / "deep_learning.refilling.ipynb").exists()


def test_refill_refuses_a_record_of_another_execution(tmp_path):
    rec = record()
    notebook_path, results_path = tmp_path / "deep_learning.ipynb", tmp_path / "results.json"
    nbformat.write(stored_notebook(rec), notebook_path)
    rec["test_rms"]["ring-ip"]["baseline"]["diag"] = 5.37
    results_path.write_text(json.dumps(rec), encoding="utf-8")
    before = notebook_path.read_bytes()
    with pytest.raises(SystemExit, match="not the record of the execution stored"):
        builder.refill(notebook_path, results_path)
    assert notebook_path.read_bytes() == before


def test_refill_refuses_a_record_without_loss_curves(tmp_path):
    rec = record()
    notebook_path, results_path = tmp_path / "deep_learning.ipynb", tmp_path / "results.json"
    nbformat.write(stored_notebook(rec), notebook_path)
    del rec["loss_curves"]
    results_path.write_text(json.dumps(rec), encoding="utf-8")
    before = notebook_path.read_bytes()
    with pytest.raises(SystemExit, match="no loss_curves"):
        builder.refill(notebook_path, results_path)
    assert notebook_path.read_bytes() == before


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
        self.notebook = stored_notebook(record())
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

    def kept_notebook(self) -> nbformat.NotebookNode:
        return nbformat.read(self.building, as_version=4)


def test_a_successful_execution_replaces_notebook_figures_and_record_together(tmp_path, monkeypatch):
    monkeypatch.delenv(builder.FIGURES_VARIABLE, raising=False)
    work = Workspace(tmp_path, record())
    builder.execute(work.notebook, quick=False, folder=tmp_path, run=work.run)
    assert work.seen_variable == builder.STAGING_NAME and builder.FIGURES_VARIABLE not in os.environ
    assert all((work.figures / name).read_text(encoding="utf-8") == "new" for name in builder.FIGURE_FILES)
    stored = nbformat.read(work.stored, as_version=4)
    assert stored.cells[0].outputs[0].text == "executed\n" and stored.cells[2].source.startswith(cr.SUMMARY_HEADING)
    assert json.loads(work.results.read_text(encoding="utf-8")) == work.recorded
    assert not work.building.exists() and not (tmp_path / builder.STAGING_NAME).exists()


def test_a_refused_closing_text_leaves_everything_stored_and_keeps_the_executed_notebook(tmp_path, capsys):
    false_headline = record()
    false_headline["test_rms"]["ring-ip"]["baseline"]["diag"] = 16.0
    work = Workspace(tmp_path, false_headline)
    with pytest.raises(SystemExit, match="headline would be false"):
        builder.execute(work.notebook, quick=False, folder=tmp_path, run=work.run)
    assert work.unchanged()              # also the figures: promoting them before the closing cells are written would fail here
    kept = work.kept_notebook()
    assert kept.cells[0].outputs[0].text == "executed\n" and [cell.source for cell in kept.cells[1:]] == [builder.PLACEHOLDER] * 2
    assert str(work.building) in capsys.readouterr().out


def test_a_cell_error_leaves_everything_stored_and_keeps_the_outputs_so_far(tmp_path):
    work = Workspace(tmp_path, record(), error=RuntimeError("a cell failed"))
    with pytest.raises(RuntimeError, match="a cell failed"):
        builder.execute(work.notebook, quick=False, folder=tmp_path, run=work.run)
    assert work.unchanged() and work.kept_notebook().cells[0].outputs[0].text == "executed\n"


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
    quick = {**record(), "quick": True, "epochs": 3, "seeds": [0]}
    work = Workspace(tmp_path, quick)
    work.results = tmp_path / "results_quick.json"            # where a quick run's cell writes its record
    builder.execute(work.notebook, quick=True, folder=tmp_path, run=work.run)
    assert work.seen_variable == builder.QUICK_FIGURES_NAME
    assert (tmp_path / "results.json").read_text(encoding="utf-8") == "stored record" and work.stored.read_text(encoding="utf-8") == "stored notebook"
    assert all((work.figures / name).read_text(encoding="utf-8") == "stored" for name in builder.FIGURE_FILES)
    assert "quick check of the pipeline" in nbformat.read(tmp_path / builder.QUICK_NOTEBOOK_NAME, as_version=4).cells[2].source


def test_a_false_headline_leaves_the_closing_cells_as_they_were():
    rec = record()
    rec["test_rms"]["ring-ip"]["baseline"]["diag"] = 16.0
    notebook = stored_notebook(rec)
    with pytest.raises(SystemExit, match="headline would be false"):
        builder.fill_closing_cells(notebook, rec)
    assert [cell.source for cell in notebook.cells[1:]] == ["old reading", "old summary"]
    with pytest.raises(SystemExit, match="closing cells not found"):
        builder.fill_closing_cells(new_notebook(cells=[new_markdown_cell("no tags")]), record())


def model_cells(notebook_cells: list) -> list[str]:
    return [cell.source for cell in notebook_cells if cell.cell_type == "code" and "class DeltaHModel(" in cell.source]


@pytest.mark.parametrize("which", ["built", "stored"])
def test_the_model_is_defined_in_one_cell_and_no_cell_imports_a_model_file(which):
    """The notebook defines its model in one cell, the builder's text to the letter, in the built notebook and in the stored, executed
    one; no code cell reaches for a model file beside it."""
    notebook_cells = builder.cells if which == "built" else nbformat.read(NOTEBOOK, as_version=4).cells
    (cell,) = model_cells(notebook_cells)
    assert cell == builder.MODEL_CELL
    assert not any("deltah_model" in c.source or "sys.path" in c.source for c in notebook_cells if c.cell_type == "code")


def model_namespace() -> dict:
    """The setup cell's imports and the model cell, run as the kernel runs them. The plotting import is left out: the model does not use
    it and the test environment of CI does not hold matplotlib."""
    setup = next(cell.source for cell in builder.cells if cell.cell_type == "code")
    imports = "\n".join(line for line in setup.splitlines() if line.startswith(("import ", "from ")) and "matplotlib" not in line)
    namespace: dict = {}
    exec(imports + "\n" + model_cells(builder.cells)[0], namespace)
    return namespace


def test_the_model_cell_runs_on_the_setup_cells_imports_alone_with_the_releases_token_width():
    """The cell needs no import of its own, its defaults are the experiment's configuration (the release's token width, the stored
    run's parameter counts), and the comparison's one change is one argument."""
    namespace = model_namespace()
    config, model = namespace["DeltaHConfig"], namespace["DeltaHModel"]
    assert config().d_in == builder.D_IN
    assert config() == config(n_layers=2)
    assert model(config()).n_parameters() == 135939
    assert model(config(n_layers=4)).n_parameters() == 235907


def test_the_model_cell_writes_a_symmetric_block_inside_the_families_and_the_loss_counts_only_those_elements():
    namespace = model_namespace()
    torch = namespace["torch"]
    torch.manual_seed(0)
    cfg = namespace["DeltaHConfig"]()
    model = namespace["DeltaHModel"](cfg).eval()
    tokens = torch.rand(2, 5, cfg.d_in)
    family = torch.tensor([[0, 0, 1, 1, 3], [2, 2, 2, 0, 0]])
    mask = torch.tensor([[True, True, True, True, True], [True, True, True, False, False]])
    with torch.no_grad():
        out = model(tokens, family, torch.zeros(2, dtype=torch.long), torch.ones(2, dtype=torch.long), mask)
    assert set(out) == {"block", "pair_logits"}
    block = out["block"]
    assert torch.allclose(block, block.transpose(1, 2))
    with torch.no_grad():
        dropped = model.train()(tokens, family, torch.zeros(2, dtype=torch.long), torch.ones(2, dtype=torch.long), mask)["block"]
    assert torch.equal(dropped, dropped.transpose(1, 2))                     # with dropout on, only the explicit symmetrisation gives this
    padded = ~(mask[:, :, None] & mask[:, None, :])
    assert torch.all(out["pair_logits"][padded] == -1e4)                     # a pair with a padded vibration can never be ranked first
    inside = (family[:, :, None] == family[:, None, :]) & mask[:, :, None] & mask[:, None, :]
    assert torch.all(block[~inside] == 0) and torch.all(block[inside] != 0)
    target = block + inside.float()                                          # off by one on every counted element, and by five elsewhere
    assert float(namespace["block_loss"](block, target + 5 * (~inside).float(), family, mask)) == pytest.approx(1.0)
