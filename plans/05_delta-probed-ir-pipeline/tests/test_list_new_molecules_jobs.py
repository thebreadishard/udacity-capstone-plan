"""probes/list_new_molecules_jobs.py: the list's molecules without a manifest row become layer-L jobs with ids by the
manifest's rule; a record that is malformed, charged, a radical, in the manifest, miscounted or a repeat is refused, also
when --only selects other molecules; the manifest is not written; a folder that is not POSIX, wrong arguments, an empty
list and an existing batch are refused."""
import json
import sys
from pathlib import Path

import pytest

PLAN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLAN / "probes"))
import corpus_opt_jobs  # noqa: E402
import list_new_molecules_jobs as N  # noqa: E402

BENZENE = dict(id="A_8448043181", layer="A", name="benzene", smiles="c1ccccc1")
PHOSPHININE = dict(name="phosphinine", smiles="c1ccpcc1", **{"class": "phosphorus in ring"}, atoms="11")
RECORDS = [dict(name="phenylphosphine", smiles="Pc1ccccc1", **{"class": "phosphorus side group"}, atoms="14"), PHOSPHININE]
HEADER = "name\tsmiles\tclass\tatoms\n"
MANIFEST = (b"id,layer,priority,name,smiles,qm9_label,n_heavy,n_atoms,status,machine,deck,note\r\n"
            b"A_8448043181,A,x,benzene,c1ccccc1,,6,12,done,m,d,\r\n")


def list_file(folder: Path, body: str | None = None, header: str = HEADER) -> Path:
    path = folder / "new.tsv"
    if body is None:
        body = "".join(f"{r['name']}\t{r['smiles']}\t{r['class']}\t{r['atoms']}\n" for r in RECORDS)
    path.write_text(header + body, encoding="utf-8")
    return path


def arguments(folder: Path, **changed: str) -> list[str]:
    manifest = folder / "manifest.csv"
    manifest.write_bytes(MANIFEST)
    given = {"--list": str(list_file(folder)), "--host": "laptop", "--server-root": "/root/dft3/molecules", "--threads": "4",
             "--memory-gb": "6", "--out": str(folder / "batch"), "--manifest": str(manifest), **changed}
    return [part for pair in given.items() for part in pair]


def test_rows_are_layer_l_with_the_manifests_id_rule_smallest_first() -> None:
    rows = N.molecule_rows(RECORDS, [BENZENE])
    assert [r["name"] for r in rows] == ["phosphinine", "phenylphosphine"]
    assert [(r["n_heavy"], r["n_atoms"]) for r in rows] == [(6, 11), (7, 14)]
    for r in rows:
        assert r["layer"] == "L"
        assert r["id"] == "L_" + N.sha(r["smiles"])[:10]
    assert "L" in corpus_opt_jobs.NEUTRAL_SINGLET_LAYERS


def test_only_keeps_the_named_molecules_and_refuses_an_unknown_name() -> None:
    assert [r["name"] for r in N.molecule_rows(RECORDS, [BENZENE], ["phenylphosphine"])] == ["phenylphosphine"]
    with pytest.raises(SystemExit, match=r"does not hold: \['phosphole'\]"):
        N.molecule_rows(RECORDS, [BENZENE], ["phosphole"])


@pytest.mark.parametrize(("record", "said"), [
    (dict(PHOSPHININE, atoms="12"), "the list says 12 atoms, its SMILES has 11"),
    (dict(PHOSPHININE, atoms="eleven"), "whole number of atoms"),
    (dict(PHOSPHININE, name=" phosphinine"), "plain name"),
    (dict(PHOSPHININE, name=""), "plain name"),
    (dict(PHOSPHININE, smiles="c1ccpcc"), "RDKit does not read"),
    (dict(PHOSPHININE, smiles="c1cc[nH+]cc1", atoms="12"), "charged or a radical"),
    (dict(PHOSPHININE, smiles="[c]1ccccc1", atoms="11"), "charged or a radical"),
])
def test_a_faulty_record_is_refused_with_its_reason(record: dict, said: str) -> None:
    with pytest.raises(SystemExit, match=said):
        N.molecule_rows([record], [BENZENE])


def test_a_fault_elsewhere_in_the_list_refuses_a_batch_of_other_molecules() -> None:
    faulty = [*RECORDS, dict(PHOSPHININE, name="pyridinium", smiles="c1cc[nH+]cc1", atoms="12")]
    with pytest.raises(SystemExit, match=r"pyridinium .* is charged or a radical"):
        N.molecule_rows(faulty, [BENZENE], ["phosphinine"])


def test_a_molecule_the_manifest_holds_is_refused() -> None:
    held = dict(BENZENE, id="B_0000000000", layer="B", name="x", smiles="P1=CC=CC=C1")
    with pytest.raises(SystemExit, match=r"phosphinine .* is the manifest row B_0000000000"):
        N.molecule_rows(RECORDS, [held])


@pytest.mark.parametrize(("second", "said"), [
    (dict(PHOSPHININE, name="phosphabenzene", smiles="P1=CC=CC=C1"), "one canonical SMILES"),
    (dict(PHOSPHININE, smiles="Pc1ccccc1", atoms="14"), "one name"),
])
def test_a_repeated_molecule_or_name_is_refused_also_under_only(second: dict, said: str) -> None:
    with pytest.raises(SystemExit, match=said):
        N.molecule_rows([PHOSPHININE, second], [BENZENE], ["phosphinine"])


def test_a_list_file_with_other_columns_or_a_short_row_is_refused(tmp_path: Path) -> None:
    with pytest.raises(SystemExit, match="expected"):
        N.listed(list_file(tmp_path, header="name\tsmiles\tatoms\tclass\n"))
    with pytest.raises(SystemExit, match="1 rows without exactly 4 columns"):
        N.listed(list_file(tmp_path, body="phosphinine\tc1ccpcc1\tphosphorus in ring\n"))


def test_the_batch_has_a_job_per_molecule_and_leaves_the_manifest_alone(tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    args = arguments(tmp_path, **{"--server-root": "/root/dft3/molecules/"})
    assert N.main(args) == 0
    assert (tmp_path / "manifest.csv").read_bytes() == MANIFEST
    batch = tmp_path / "batch" / "laptop"
    assert (batch / "ids.txt").read_text(encoding="utf-8").splitlines()[0] == f"# {N.LIST_NAME}, smallest first"
    ids = corpus_opt_jobs.read_ids(batch / "ids.txt")
    assert sorted(p.name for p in (batch / "molecules").iterdir()) == sorted(ids)
    job = json.loads((batch / "molecules" / ids[0] / "job.json").read_text(encoding="utf-8"))
    assert job["out_dir"] == f"/root/dft3/molecules/{ids[0]}"
    assert (job["layer"], job["optimise"], job["hessians"]) == ("L", True, False)
    assert (job["deck"]["threads"], job["deck"]["memory_gb"]) == (4, 6)
    assert sorted(a[0] for a in job["xyz_angstrom"]) == sorted("CCCCCHHHHHP")
    assert job["source"] == {"list": N.LIST_NAME, "name": "phosphinine", "smiles": job["source"]["smiles"]}
    assert "2 jobs for laptop" in capsys.readouterr().out
    with pytest.raises(SystemExit, match="exists"):
        N.main(args)


def test_only_on_the_command_line_is_repeatable(tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    assert N.main([*arguments(tmp_path), "--only", "phosphinine"]) == 0
    assert "1 jobs for laptop" in capsys.readouterr().out
    other = tmp_path / "second"
    other.mkdir()
    assert N.main([*arguments(other), "--only", "phosphinine", "--only", "phenylphosphine"]) == 0
    assert "2 jobs for laptop" in capsys.readouterr().out


@pytest.mark.parametrize("folder", ["dft3/molecules", "C:/Program Files/Git/root/dft3/molecules", "C:\\work", "/", "//"])
def test_a_folder_that_is_not_an_absolute_posix_path_is_refused(tmp_path: Path, folder: str) -> None:
    with pytest.raises(SystemExit, match="absolute POSIX folder"):
        N.main(arguments(tmp_path, **{"--server-root": folder}))
    assert not (tmp_path / "batch").exists()


@pytest.mark.parametrize(("changed", "message"), [
    ({"--threads": "0"}, "positive"), ({"--memory-gb": "0"}, "positive"), ({"--list": "no/such/list.tsv"}, "no list file"),
])
def test_wrong_arguments_are_refused_before_anything_is_written(tmp_path: Path, changed: dict, message: str) -> None:
    with pytest.raises(SystemExit, match=message):
        N.main(arguments(tmp_path, **changed))
    assert not (tmp_path / "batch").exists()
    assert not (tmp_path / "batch.partial").exists()


def test_a_list_without_molecules_writes_no_batch(tmp_path: Path) -> None:
    args = arguments(tmp_path)
    list_file(tmp_path, body="")
    with pytest.raises(SystemExit, match="holds no molecule"):
        N.main(args)
    assert not (tmp_path / "batch").exists()
    assert not (tmp_path / "batch.partial").exists()
