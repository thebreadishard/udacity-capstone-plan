"""The writer of a frozen split's network folder on a made-up split, corpus and checkpoints with a stand-in for aromir
(TASKS 455): what goes into training.json, what is refused before anything is written, and that the folder appears whole or
not at all."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

PLAN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLAN / "probes"))
import split_networks as SN  # noqa: E402

NEW, SIZE = "split_test_new_ring_2026-01-01", "split_test_size_2026-01-01"
SETS = {"training": ("split_training_2026-01-01", ["T_1", "T_2"]), "validation": ("split_validation_2026-01-01", ["V_1"]),
        "test_new_ring": (NEW, ["N_1", "N_2"]), "test_size": (SIZE, ["S_1"])}
SMILES = {"T_1": "c1ccccc1", "T_2": "C1=CC=CC=C1P", "V_1": "Cc1ccccc1", "N_1": "c1ccoc1", "N_2": "c1ccsc1", "S_1": "c1ccc2ccccc2c1"}
SYMBOLS = {"T_1": ["C"] * 6 + ["H"] * 6, "T_2": ["C"] * 6 + ["H"] * 7 + ["P"], "V_1": ["C"] * 7 + ["H"] * 8}


def fake_aromir(root: Path, loads: list[Path]) -> SimpleNamespace:
    """A stand-in with the entry points the writer uses: a SMILES is standardised to lower case, a conversion writes the two
    files of a seed, and the loader says what it was shown."""
    def convert(checkpoint: Path, folder: Path, name: str, version: str) -> SimpleNamespace:
        stored = json.loads(checkpoint.read_text(encoding="utf-8"))
        (folder / f"{name}.safetensors").write_bytes(b"weights")
        (folder / f"{name}.json").write_text(json.dumps({"network_version": version}), encoding="utf-8")
        return SimpleNamespace(seed=stored.get("converted_seed", stored["seed"]))

    def load_unmeasured(folder: Path) -> SimpleNamespace:
        loads.append(folder)
        if (root / "aromir_refuses").exists():
            raise SystemExit("aromir: the seeds and the training record do not belong together")
        training = json.loads((folder / SN.TRAINING_FILE).read_text(encoding="utf-8"))
        return SimpleNamespace(networks=sorted(folder.glob("seed-*.safetensors")), network_version=training["network_version"])

    return SimpleNamespace(admission=SimpleNamespace(standard_smiles=str.lower), network_convert=SimpleNamespace(convert=convert),
                           release=SimpleNamespace(load_unmeasured=load_unmeasured))


@pytest.fixture
def world(tmp_path, monkeypatch):
    """A split folder with its table, a corpus with the trained molecules' geometries, and two seeds' checkpoints and
    records (as JSON: the checkpoint reader is replaced)."""
    split, corpus = tmp_path / "split", tmp_path / "corpus"
    split.mkdir()
    rows = ["id\tset\tstate\theavy\tsystems\tsmiles"]
    for table_name, (stem, ids) in SETS.items():
        (split / f"{stem}.txt").write_text("\n".join(ids) + "\n", encoding="utf-8")
        rows += [f"{i}\t{table_name}\tusable\t6\tC1CCCCC1\t{SMILES[i]}" for i in ids]
    (split / "split_2026-01-01.tsv").write_text("\n".join(rows) + "\n", encoding="utf-8")
    for mol_id, symbols in SYMBOLS.items():
        (corpus / mol_id).mkdir(parents=True)
        (corpus / mol_id / "geometry.json").write_text(json.dumps({"symbols": [s.upper() for s in symbols]}), encoding="utf-8")
    sha = SN.FS.load(split).sha256
    pairs = []
    for seed in (1, 0):
        checkpoint, record = tmp_path / f"model_seed{seed}.pt", tmp_path / f"seed{seed}.json"
        checkpoint.write_text(json.dumps({"seed": seed, "n": 2, "args": {"split": "frozen"}, "train_ids": ["T_1", "T_2"]}), encoding="utf-8")
        record.write_text(json.dumps({"seeds": [seed], "pool_ids": ["T_1", "T_2"],
                                      "frozen_split": {"sha256": sha, "validation_ids": ["V_1"]}}), encoding="utf-8")
        pairs.append((checkpoint, record))
    loads: list[Path] = []
    monkeypatch.setattr(SN, "read_checkpoint", lambda path: json.loads(path.read_text(encoding="utf-8")))
    monkeypatch.setattr(SN.sr, "load_aromir", lambda _src: fake_aromir(tmp_path, loads))
    out = tmp_path / "networks"
    return SimpleNamespace(root=tmp_path, split=split, corpus=corpus, out=out, pairs=pairs, loads=loads,
                           request=lambda **k: SN.Request(**({"aromir_src": tmp_path, "split_dir": split, "corpus": corpus, "out": out,
                                                              "network_version": "9.9", "pairs": tuple(pairs)} | k)))


def rewrite(path: Path, **changes) -> None:
    path.write_text(json.dumps(json.loads(path.read_text(encoding="utf-8")) | changes), encoding="utf-8")


def left_behind(world) -> list[str]:
    """What a refused call left in the out folder's parent beside what the fixture made."""
    return sorted(p.name for p in world.root.iterdir() if p.name.startswith(".") or p == world.out)


def test_the_folder_holds_every_seed_and_what_they_trained_on(world):
    training = SN.run(world.request())
    assert training == json.loads((world.out / SN.TRAINING_FILE).read_text(encoding="utf-8"))
    assert training == {"network_version": "9.9", "elements": ["C", "H", "P"], "min_atoms": 12, "max_atoms": 15,
                        "trained_smiles": sorted(SMILES[i].lower() for i in ("T_1", "T_2", "V_1")),
                        "held_out_smiles": {NEW: ["c1ccoc1", "c1ccsc1"], SIZE: ["c1ccc2ccccc2c1"]}, "soft_mode_repair": False}
    assert sorted(p.name for p in world.out.iterdir()) == [SN.sr.PROVENANCE, "seed-0.json", "seed-0.safetensors", "seed-1.json",
                                                           "seed-1.safetensors", SN.TRAINING_FILE]
    assert len(world.loads) == 1 and world.loads[0] != world.out          # aromir loaded it before it was moved into place
    assert left_behind(world) == [world.out.name]


def test_the_command_line_takes_a_checkpoint_and_a_record_per_seed(world, capsys):
    arguments = [str(world.root), str(world.split), str(world.corpus), str(world.out), "9.9"]
    assert SN.main([*arguments, *(str(path) for pair in world.pairs for path in pair)]) == 0
    assert "2 seeds [0, 1] of network 9.9" in capsys.readouterr().out
    for too_few in ([*arguments, str(world.pairs[0][0])], arguments):
        with pytest.raises(SystemExit, match=r"split_networks\.py <aromir src>"):
            SN.main(too_few)


@pytest.mark.parametrize(("change", "message"), [
    (lambda w: rewrite(w.pairs[0][0], args={"split": "e6"}), "not trained under a frozen split"),
    (lambda w: rewrite(w.pairs[0][1], frozen_split=None), "not the record of a training under a frozen split"),
    (lambda w: rewrite(w.pairs[0][1], frozen_split={"sha256": {}, "validation_ids": ["V_1"]}), "other checksums"),
    (lambda w: rewrite(w.pairs[0][1], seeds=[0, 1]), "one record per seed"),
    (lambda w: rewrite(w.pairs[0][0], seed=0), "one record per seed"),
    (lambda w: [rewrite(path, **change) for path, change in zip(w.pairs[0], ({"seed": 0}, {"seeds": [0]}), strict=True)], "a seed twice"),
    (lambda w: rewrite(w.pairs[0][0], train_ids=[]), "fitted no molecule"),
    (lambda w: rewrite(w.pairs[0][0], train_ids=["T_1", "N_1"]), "not in the training file"),
    (lambda w: rewrite(w.pairs[0][1], pool_ids=["T_2", "T_1"]), "other molecules than the first 2 of its record's pool"),
    (lambda w: rewrite(w.pairs[0][0], n=1), "other molecules than the first 1 of its record's pool"),
    (lambda w: [rewrite(path, **change) for path, change in zip(w.pairs[0], ({"n": 1, "train_ids": ["T_1"]}, {}), strict=True)],
     "did not fit and stop on the same molecules: seed 0 fitted 2, stopped on 1; seed 1 fitted 1, stopped on 1"),
    (lambda w: rewrite(w.pairs[0][0], converted_seed=7), "aromir's conversion gives seed 7"),
    (lambda w: (w.split / "second.tsv").write_text("id\tsmiles\n", encoding="utf-8"), "2 tables"),
    (lambda w: rewrite(w.pairs[0][1], frozen_split={"sha256": SN.FS.load(w.split).sha256, "validation_ids": []}), "stopped on no molecule"),
    (lambda w: rewrite(w.pairs[0][1], frozen_split={"sha256": SN.FS.load(w.split).sha256, "validation_ids": ["T_1"]}),
     "not in the validation file"),
    (lambda w: (w.corpus / "T_2" / "geometry.json").unlink(), "no geometry.json for 1 trained molecules"),
    (lambda w: (w.root / "aromir_refuses").touch(), "do not belong together"),
])
def test_what_does_not_belong_together_is_refused_and_nothing_is_written(world, change, message):
    change(world)
    with pytest.raises(SystemExit, match=message):
        SN.run(world.request())
    assert left_behind(world) == []


def test_a_test_molecule_that_is_a_trained_one_under_another_id_is_refused(world):
    table = world.split / "split_2026-01-01.tsv"
    table.write_text(table.read_text(encoding="utf-8").replace("\tc1ccoc1", "\tC1CCCCC1"), encoding="utf-8")
    with pytest.raises(SystemExit, match=r"1 test molecules are a trained molecule or .*N_1'\] = trained \['T_1'\]"):
        SN.run(world.request())
    assert left_behind(world) == []


def test_a_molecule_without_a_smiles_in_the_table_is_refused(world):
    table = world.split / "split_2026-01-01.tsv"
    table.write_text(table.read_text(encoding="utf-8").replace("\tc1ccsc1", "\t"), encoding="utf-8")
    with pytest.raises(SystemExit, match=r"1 molecules without a SMILES in the split's table: \['N_2'\]"):
        SN.run(world.request())


@pytest.mark.parametrize(("change", "message"), [
    (lambda w: {"split_dir": w.root / "nowhere"}, "no such folder"),
    (lambda w: {"out": w.split}, "written once"),
    (lambda w: {"out": w.root / "nowhere" / "networks"}, "no such folder to write"),
    (lambda _w: {"pairs": ()}, "no checkpoint"),
    (lambda w: {"pairs": ((w.pairs[0][0], w.root / "no_record.json"),)}, "no such file"),
    (lambda w: {"pairs": (w.pairs[0], w.pairs[0])}, "named twice"),
])
def test_a_request_is_checked_as_it_is_made(world, change, message):
    with pytest.raises(SystemExit, match=message):
        world.request(**change(world))


def test_a_checkpoint_is_read_as_the_trainer_wrote_it(tmp_path):
    import torch

    path = tmp_path / "model.pt"
    torch.save({"seed": 3, "args": {"split": "frozen"}, "train_ids": ["T_1"]}, path)
    assert SN.read_checkpoint(path) == {"seed": 3, "args": {"split": "frozen"}, "train_ids": ["T_1"]}


def test_a_molecule_in_two_test_sets_is_refused_and_one_twice_in_a_set_is_named(world, capsys):
    table = world.split / "split_2026-01-01.tsv"
    text = table.read_text(encoding="utf-8")
    table.write_text(text.replace("\tc1ccc2ccccc2c1", "\tC1CCOC1"), encoding="utf-8")
    with pytest.raises(SystemExit, match=r"S_1'\] = split_test_new_ring_2026-01-01 \['N_1'\]"):
        SN.run(world.request())
    assert left_behind(world) == []
    table.write_text(text.replace("\tc1ccsc1", "\tC1CCOC1"), encoding="utf-8")
    training = SN.run(world.request())
    assert training["held_out_smiles"][NEW] == ["c1ccoc1"]
    assert f"{NEW}: 1 molecules under more than one id, each counted once in training.json: N_1 = N_2 (c1ccoc1)" in capsys.readouterr().out


def test_the_folder_says_which_checkpoint_and_record_each_network_came_from(world):
    request = world.request()
    SN.run(request)
    provenance = json.loads((world.out / SN.sr.PROVENANCE).read_text(encoding="utf-8"))
    assert sorted(provenance) == ["seed-0.safetensors", "seed-1.safetensors"]
    one = provenance["seed-0.safetensors"]
    checkpoint, record = next(pair for pair in request.pairs if "seed0" in pair[0].name)
    assert (one["seed"], one["checkpoint"], one["training_record"]) == (0, checkpoint.name, record.name)
    assert one["checkpoint_sha256"] == SN.sr.sha256_of(checkpoint) and one["training_record_sha256"] == SN.sr.sha256_of(record)
    assert one["network_sha256"] == SN.sr.sha256_of(world.out / "seed-0.safetensors")
