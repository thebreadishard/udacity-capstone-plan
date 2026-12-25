"""`probes/list_new_merge.py` on a small stand-in corpus, list and batches: the folder it chooses among several, the rows it
appends, what it leaves out and refuses, a second run, and the guard it takes over from `opt_batch_merge`."""
import csv
import json
import sys
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("rdkit")
from rdkit import Chem
from rdkit.Chem import AllChem

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "probes"))
import list_new_merge as M
from pool3_candidates import sha

FIELDS = M.CF.BM.FIELDS
DECK = {"low_functional": "B3LYP", "basis": "6-31G*", "threads": 8, "memory_gb": 12}
JOB_DECK = dict(DECK, threads=4, memory_gb=6)
LISTED = {"pyridine": "c1ccncc1", "benzene": "c1ccccc1"}
IDS = {name: f"L_{sha(M.LN.BM.canon(smiles))[:10]}" for name, smiles in LISTED.items()}
PYRIDINE, BENZENE = IDS["pyridine"], IDS["benzene"]


def geometry(smiles: str, seed: int = 7) -> dict:
    """A force-field geometry of the SMILES in the corpus's geometry.json form."""
    mol = Chem.AddHs(Chem.MolFromSmiles(smiles))
    AllChem.EmbedMolecule(mol, randomSeed=seed)
    AllChem.MMFFOptimizeMolecule(mol)
    return {"symbols": [a.GetSymbol() for a in mol.GetAtoms()], "coords_bohr": (mol.GetConformer().GetPositions() / M.OM.BOHR).tolist()}


def molecule(batch: Path, name: str, energy: float = -100.0, **vary) -> Path:
    """A batch's molecule folder; vary: imaginary (bool), restart (the saddle's wavenumber), seed (another geometry), energy
    None for a result without one."""
    smiles = M.LN.BM.canon(LISTED[name])
    geom = geometry(smiles, vary.get("seed", 7))
    folder = batch / "molecules" / IDS[name]
    folder.mkdir(parents=True)
    source = {"smiles": smiles, "name": name}
    if "restart" in vary:
        source["restart_from"] = {"imaginary_cm": vary["restart"]}
    (folder / "job.json").write_text(json.dumps({"id": IDS[name], "deck": JOB_DECK, "source": source}))
    (folder / "geometry.json").write_text(json.dumps(geom))
    result = {"status": "done", "labels": "analytic_only"} | ({} if energy is None else {"e_opt": energy})
    (folder / "result.json").write_text(json.dumps(result))
    freq = np.concatenate([np.zeros(6), np.linspace(400.0, 3200.0, 3 * len(geom["symbols"]) - 6)])
    if vary.get("imaginary", False):
        freq[6] = -55.0
    for tag in ("b3lyp", "wb97x"):
        np.savez(folder / f"hessian_{tag}_analytic.npz", freq_cm=freq)
    np.savez(folder / "dipole_b3lyp_cphf.npz", passed=True)
    return folder


def batch_at(path: Path, ids: list[str]) -> Path:
    (path / "molecules").mkdir(parents=True)
    (path / "ids.txt").write_text("# header\n" + "".join(f"{i}\n" for i in ids))
    return path


def write_manifest(corpus: Path, rows: list[dict]) -> None:
    with (corpus / "manifest.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(dict.fromkeys(FIELDS, "") | r for r in rows)


@pytest.fixture
def world(tmp_path, monkeypatch):
    monkeypatch.setattr(M.OM, "command_lines", list)                            # no other process, unless a test names one
    corpus = tmp_path / "corpus"
    (corpus / "molecules").mkdir(parents=True)
    (corpus / "decks").mkdir()
    (corpus / "decks" / "deck_v1.json").write_text(json.dumps(DECK))
    write_manifest(corpus, [{"id": "A_old", "layer": "A", "smiles": "C", "status": "done", "deck": "abc", "note": "kept"}])
    listed = tmp_path / "list.tsv"
    listed.write_text("name\tsmiles\tclass\tatoms\n" + "".join(
        f"{name}\t{smiles}\tring\t{len(geometry(smiles)['symbols'])}\n" for name, smiles in LISTED.items()), encoding="utf-8")
    first = batch_at(tmp_path / "run1" / "laptop", [PYRIDINE, BENZENE])
    return {"corpus": corpus, "first": first, "tmp": tmp_path,
            "argv": ["--list", str(listed), "--corpus", str(corpus), "--source", f"Asus18={first}"]}


def manifest(world) -> dict[str, dict]:
    with (world["corpus"] / "manifest.csv").open(newline="", encoding="utf-8") as f:
        return {r["id"]: r for r in csv.DictReader(f)}


def test_a_ready_molecule_gets_its_folder_and_row_and_one_on_a_saddle_point_is_named_and_left_out(world, capsys):
    molecule(world["first"], "pyridine")
    molecule(world["first"], "benzene", imaginary=True)
    assert M.main(world["argv"]) == 0
    assert not (world["corpus"] / "molecules" / PYRIDINE).exists(), "without --write nothing is written"
    assert M.main([*world["argv"], "--write"]) == 0
    out = capsys.readouterr().out
    assert f"left out  {BENZENE}: laptop:" in out
    assert "1 folders to copy, 1 rows to append, 1 molecules left out, 0 of the list in no source" in out
    rows = manifest(world)
    assert set(rows) == {"A_old", PYRIDINE} and rows["A_old"]["note"] == "kept"
    row = rows[PYRIDINE]
    assert (row["layer"], row["name"], row["smiles"], row["status"], row["machine"]) == ("L", "pyridine", "c1ccncc1", "done", "Asus18")
    assert row["priority"] == sha("c1ccncc1") and row["priority"].startswith(PYRIDINE[2:])
    assert (row["n_heavy"], row["n_atoms"]) == ("6", "11") and row["deck"] == M.OM.LM.deck_hash(JOB_DECK, world["corpus"] / "decks" / "deck_v1.json")
    assert row["note"].endswith("merged from run1/laptop")
    assert (world["corpus"] / "molecules" / PYRIDINE / "geometry.json").is_file()
    assert len(list(world["corpus"].glob("manifest.csv.pre_list_new_merge_*"))) == 1
    assert not (world["corpus"] / "corpus.lock").exists()


def test_of_several_ready_folders_the_lowest_energy_is_merged_and_a_restart_is_noted(world):
    molecule(world["first"], "pyridine", imaginary=True)
    molecule(world["first"], "benzene")
    plus = batch_at(world["tmp"] / "restart" / "plus", [PYRIDINE])
    minus = batch_at(world["tmp"] / "restart" / "minus", [PYRIDINE])
    kept = molecule(plus, "pyridine", energy=-100.6, restart=-37.04, seed=11)
    molecule(minus, "pyridine", energy=-100.5, restart=-37.04, seed=13)
    argv = [*world["argv"], "--source", f"Asus18b={plus}", "--source", f"Asus18={minus}", "--write"]
    assert M.main(argv) == 0
    rows = manifest(world)
    assert rows[PYRIDINE]["machine"] == "Asus18b", "the lower energy, which is neither the first nor the last source"
    assert rows[PYRIDINE]["note"].endswith("merged from restart/plus; run again off a B3LYP saddle point (-37.0 cm-1)")
    assert "saddle" not in rows[BENZENE]["note"]
    assert (world["corpus"] / "molecules" / PYRIDINE / "geometry.json").read_bytes() == (kept / "geometry.json").read_bytes()


def test_a_second_run_writes_nothing_and_an_interrupted_one_is_finished(world, capsys):
    molecule(world["first"], "pyridine")
    molecule(world["first"], "benzene")
    assert M.main([*world["argv"], "--write"]) == 0
    capsys.readouterr()
    assert M.main([*world["argv"], "--write"]) == 0
    assert "0 folders to copy, 0 rows to append" in capsys.readouterr().out
    backups = list(world["corpus"].glob("manifest.csv.pre_list_new_merge_*"))
    assert len(backups) == 1
    write_manifest(world["corpus"], [r for i, r in manifest(world).items() if i != BENZENE])   # the folder moved in, the row not yet
    kept = backups[0].read_bytes()
    with pytest.raises(FileExistsError, match="this very minute"):               # the first write's copy is not written over
        M.main([*world["argv"], "--write"])
    assert backups[0].read_bytes() == kept and BENZENE not in manifest(world)
    backups[0].rename(backups[0].with_name("manifest.csv.pre_list_new_merge_earlier"))
    assert M.main([*world["argv"], "--write"]) == 0
    assert "0 folders to copy, 1 rows to append" in capsys.readouterr().out
    assert manifest(world)[BENZENE]["status"] == "done"


def test_a_source_s_note_does_not_depend_on_how_its_path_is_typed(world, monkeypatch):
    molecule(world["first"], "pyridine")
    molecule(world["first"], "benzene")
    monkeypatch.chdir(world["first"].parent)
    argv = [*world["argv"][:-1], "Asus18=laptop"]
    assert M.main([*argv, "--write"]) == 0
    assert manifest(world)[PYRIDINE]["note"].endswith("merged from run1/laptop")
    assert M.main(world["argv"]) == 0, "the same folder typed in full is the same row"


def test_a_molecule_of_the_list_in_no_source_is_counted(world, capsys):
    molecule(world["first"], "pyridine")
    (world["first"] / "ids.txt").write_text(f"{PYRIDINE}\n")
    assert M.main(world["argv"]) == 0
    assert "1 folders to copy, 1 rows to append, 0 molecules left out, 1 of the list in no source" in capsys.readouterr().out


def test_a_staging_folder_left_by_an_interrupted_copy_refuses_by_name(world):
    molecule(world["first"], "pyridine")
    molecule(world["first"], "benzene")
    (world["corpus"] / M.OM.STAGING).mkdir()
    with pytest.raises(SystemExit, match="left from an interrupted merge"):
        M.main([*world["argv"], "--write"])
    assert set(manifest(world)) == {"A_old"} and not (world["corpus"] / "corpus.lock").exists()


@pytest.mark.parametrize(("change", "says"), [
    (lambda w: write_manifest(w["corpus"], [{"id": PYRIDINE, "layer": "L", "smiles": "c1ccncc1", "status": "pending"}]),
     "holds another row under this id"),
    (lambda w: write_manifest(w["corpus"], [{"id": "L_stray", "layer": "L", "smiles": "CC", "status": "done"}]),
     "not molecules of the list"),
    (lambda w: molecule(w["corpus"], "pyridine", seed=23), "is not the chosen ready folder"),
    (lambda w: molecule(w["corpus"], "pyridine", imaginary=True), "is not the chosen ready folder"),
    (lambda w: (w["first"] / "molecules" / PYRIDINE / "result.json").write_text('{"labels": "analytic_only", "e_opt": NaN}'),
     "it holds nan"),
    (lambda w: (w["first"] / "molecules" / PYRIDINE / "job.json").write_text(json.dumps(
        {"id": PYRIDINE, "deck": JOB_DECK, "source": {"smiles": "c1ccncc1", "restart_from": {}}})), "restart_from cannot be read"),
    (lambda w: (w["first"] / "ids.txt").write_text(f"{PYRIDINE}\n{PYRIDINE}\n"), "listed twice"),
    (lambda w: (w["first"] / "ids.txt").write_text(f"{PYRIDINE}\nL_0000000000\n"), "not molecules of the list"),
    (lambda w: (w["first"] / "molecules" / PYRIDINE / "result.json").write_text('{"status": "done", "labels": "analytic_only"}'),
     "no optimised energy"),
])
def test_what_does_not_fit_the_list_or_the_corpus_is_refused_and_nothing_is_written(world, change, says):
    molecule(world["first"], "pyridine")
    molecule(world["first"], "benzene")
    change(world)
    before = (world["corpus"] / "manifest.csv").read_bytes()
    with pytest.raises(SystemExit, match=says):
        M.main([*world["argv"], "--write"])
    assert (world["corpus"] / "manifest.csv").read_bytes() == before
    assert not (world["corpus"] / "molecules" / BENZENE).exists()
    left = {p.name for p in world["corpus"].iterdir()} - {"manifest.csv", "molecules", "decks"}
    assert not left, "no lock, staging folder or manifest copy is left"


def test_a_molecule_another_layer_holds_is_refused(world):
    molecule(world["first"], "pyridine")
    write_manifest(world["corpus"], [{"id": "B_p1", "layer": "B", "smiles": "n1ccccc1", "status": "done"}])
    with pytest.raises(SystemExit, match="is the manifest row B_p1"):
        M.main(world["argv"])


def test_a_row_without_a_ready_folder_in_the_sources_is_refused(world):
    molecule(world["first"], "pyridine")
    molecule(world["first"], "benzene")
    assert M.main([*world["argv"], "--write"]) == 0
    np.savez(world["first"] / "molecules" / PYRIDINE / "hessian_b3lyp_analytic.npz", freq_cm=np.array([0.0] * 6 + [-55.0] + [500.0] * 26))
    with pytest.raises(SystemExit, match="has a manifest row and no ready folder"):
        M.main(world["argv"])


def test_writing_beside_a_reader_of_the_corpus_needs_a_reason(world, monkeypatch, capsys):
    molecule(world["first"], "pyridine")
    molecule(world["first"], "benzene")
    monkeypatch.setattr(M.OM, "command_lines", lambda: ["python rungC_train.py --chain 42"])
    with pytest.raises(SystemExit, match="a chain, training or evaluation runs here"):
        M.main([*world["argv"], "--write"])
    assert set(manifest(world)) == {"A_old"} and not (world["corpus"] / "corpus.lock").exists()
    assert M.main([*world["argv"], "--write", "--beside-training", "its pool is frozen"]) == 0
    assert "merged beside a running reader of the corpus: its pool is frozen" in capsys.readouterr().out


def test_bad_arguments_are_refused(world, tmp_path):
    with pytest.raises(SystemExit, match="belongs to --write"):
        M.main([*world["argv"], "--beside-training", "why"])
    with pytest.raises(SystemExit, match="given twice"):
        M.main([*world["argv"], "--source", f"other={world['first']}"])
    with pytest.raises(SystemExit, match=r"no ids\.txt and molecules/"):
        M.main([*world["argv"], "--source", f"other={tmp_path}"])
    with pytest.raises(SystemExit, match="give <machine>=<batch folder>"):
        M.main([*world["argv"], "--source", "nothing"])
    with pytest.raises(SystemExit, match="no list file"):
        M.main(["--list", str(tmp_path / "none.tsv"), *world["argv"][2:]])


def supplement_world(world, monkeypatch) -> tuple[Path, Path, list[str]]:
    """A supplement list of one molecule (thiophene) with its batch, and the arguments that name both."""
    name, smiles = "supplement-1", M.LN.BM.canon("c1ccsc1")
    monkeypatch.setitem(LISTED, name, smiles)
    monkeypatch.setitem(IDS, name, f"L_{sha(smiles)[:10]}")
    listed = world["tmp"] / "supplement.tsv"
    listed.write_text(f"name\tsmiles\tclass\tatoms\n{name}\t{smiles}\tsupplement\t{len(geometry(smiles)['symbols'])}\n", encoding="utf-8")
    batch = batch_at(world["tmp"] / "supplement_bands" / "laptop", [IDS[name]])
    return listed, batch, ["--supplement", str(listed), "--source", f"Asus18={batch}"]


def test_a_molecule_of_a_supplement_list_is_merged_with_a_note_that_says_so(world, monkeypatch):
    molecule(world["first"], "pyridine")
    molecule(world["first"], "benzene")
    _, batch, extra = supplement_world(world, monkeypatch)
    molecule(batch, "supplement-1")
    assert M.main([*world["argv"], *extra, "--write"]) == 0
    rows = manifest(world)
    assert rows[IDS["supplement-1"]]["note"].startswith("supplementary test molecule of the definitive split")
    assert rows[IDS["supplement-1"]]["note"].endswith("merged from supplement_bands/laptop")
    assert rows[PYRIDINE]["note"].startswith("anchor list molecule without a row")
    with pytest.raises(SystemExit, match=r"rows that are not molecules of the lists given .*--supplement"):
        M.main(world["argv"])                       # the anchor list alone no longer explains the layer's rows
    assert M.main([*world["argv"], *extra, "--write"]) == 0 and manifest(world) == rows, "a second run writes nothing twice"


def test_a_supplement_list_that_is_not_there_is_refused(world):
    with pytest.raises(SystemExit, match="no list file"):
        M.main([*world["argv"], "--supplement", str(world["tmp"] / "nowhere.tsv")])
