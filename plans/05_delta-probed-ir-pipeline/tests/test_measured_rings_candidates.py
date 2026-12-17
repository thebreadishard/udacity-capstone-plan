"""probes/measured_rings_candidates.py: fourteen rings with the right formula and tautomer, ids by the manifest's rule, a ring
the manifest holds is refused, the batch has a job per ring whose out_dir is the server's folder, the manifest is not written,
and wrong arguments and an existing batch are refused."""
import sys
from pathlib import Path

import pytest
from rdkit import Chem
from rdkit.Chem import rdMolDescriptors

PLAN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLAN / "probes"))
import corpus_opt_jobs  # noqa: E402
import measured_rings_candidates as C  # noqa: E402

BENZENE = dict(id="A_8448043181", layer="A", name="benzene", smiles="c1ccccc1")
FORMULAS = {
    "furan": "C4H4O", "pyrrole": "C4H5N", "thiophene": "C4H4S", "pyrazine": "C4H4N2", "pyrimidine": "C4H4N2",
    "pyridazine": "C4H4N2", "s-triazine": "C3H3N3", "1,3-oxazole": "C3H3NO", "1,2-oxazole": "C3H3NO", "thiazole": "C3H3NS",
    "imidazole": "C3H4N2", "pyrazole": "C3H4N2", "1H-tetrazole": "CH2N4", "2H-tetrazole": "CH2N4",
}
ARGS = ["--host", "anc2", "--server-root", "/root/dft2/molecules", "--threads", "4", "--memory-gb", "6"]


def nh_neighbours(smiles: str) -> list[str]:
    """The elements bonded to the ring's N-H, sorted."""
    mol = Chem.MolFromSmiles(smiles)
    (nh,) = [a for a in mol.GetAtoms() if a.GetSymbol() == "N" and a.GetTotalNumHs() == 1]
    return sorted(n.GetSymbol() for n in nh.GetNeighbors())


def test_fourteen_neutral_closed_shell_rings_with_their_formulas() -> None:
    rows = C.ring_rows([BENZENE])
    assert {r["name"]: rdMolDescriptors.CalcMolFormula(Chem.MolFromSmiles(r["smiles"])) for r in rows} == FORMULAS
    for r in rows:
        mol = Chem.MolFromSmiles(r["smiles"])
        assert Chem.GetFormalCharge(mol) == 0
        assert sum(a.GetNumRadicalElectrons() for a in mol.GetAtoms()) == 0
        assert r["layer"] == "M"
        assert r["id"] == "M_" + C.sha(r["smiles"])[:10]
    assert [r["n_atoms"] for r in rows] == sorted(r["n_atoms"] for r in rows)


@pytest.mark.parametrize(("name", "neighbours"), [
    ("pyrrole", ["C", "C"]), ("imidazole", ["C", "C"]), ("pyrazole", ["C", "N"]),
    ("1H-tetrazole", ["C", "N"]), ("2H-tetrazole", ["N", "N"]),
])
def test_the_hydrogen_sits_on_the_named_nitrogen(name: str, neighbours: list[str]) -> None:
    assert nh_neighbours(C.RINGS[name]) == neighbours


@pytest.mark.parametrize(("name", "hetero_bonded"), [("1,2-oxazole", True), ("1,3-oxazole", False), ("thiazole", False)])
def test_the_two_hetero_atoms_are_placed_as_named(name: str, hetero_bonded: bool) -> None:
    mol = Chem.MolFromSmiles(C.RINGS[name])
    bonded = any({b.GetBeginAtom().GetSymbol(), b.GetEndAtom().GetSymbol()} <= {"N", "O", "S"} for b in mol.GetBonds())
    assert bonded == hetero_bonded


def test_a_ring_the_manifest_holds_is_refused() -> None:
    held = dict(BENZENE, id="B_0000000000", layer="B", name="furan", smiles="o1cccc1")
    with pytest.raises(SystemExit, match=r"furan .* is the manifest row B_0000000000"):
        C.ring_rows([held])


def test_the_batch_has_a_job_per_ring_and_leaves_the_manifest_alone(tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    manifest = tmp_path / "manifest.csv"
    manifest.write_bytes(b"id,layer,priority,name,smiles,qm9_label,n_heavy,n_atoms,status,machine,deck,note\r\n"
                         b"A_8448043181,A,x,benzene,c1ccccc1,,6,12,done,m,d,\r\n")
    before = manifest.read_bytes()
    out = tmp_path / "batch"
    assert C.main([*ARGS, "--out", str(out), "--manifest", str(manifest)]) == 0
    assert manifest.read_bytes() == before
    ids = corpus_opt_jobs.read_ids(out / "anc2" / "ids.txt")
    assert len(ids) == 14
    assert sorted(p.name for p in (out / "anc2" / "molecules").iterdir()) == sorted(ids)
    job = C.json.loads((out / "anc2" / "molecules" / ids[0] / "job.json").read_text(encoding="utf-8"))
    assert job["out_dir"] == f"/root/dft2/molecules/{ids[0]}"
    assert (job["layer"], job["optimise"], job["hessians"]) == ("M", True, False)
    assert (job["deck"]["threads"], job["deck"]["memory_gb"]) == (4, 6)
    assert len(job["xyz_angstrom"]) == 7
    assert job["source"]["name"] in ("1H-tetrazole", "2H-tetrazole")
    assert "14 jobs for anc2" in capsys.readouterr().out
    with pytest.raises(SystemExit, match="exists"):
        C.main([*ARGS, "--out", str(out), "--manifest", str(manifest)])


@pytest.mark.parametrize(("changed", "message"), [
    ({"--server-root": "dft2/molecules"}, "absolute"), ({"--threads": "0"}, "positive"), ({"--memory-gb": "0"}, "positive"),
])
def test_wrong_arguments_are_refused_before_anything_is_written(tmp_path: Path, changed: dict, message: str) -> None:
    args = list(ARGS)
    for flag, value in changed.items():
        args[args.index(flag) + 1] = value
    with pytest.raises(SystemExit, match=message):
        C.main([*args, "--out", str(tmp_path / "batch")])
    assert not (tmp_path / "batch").exists()
    assert not (tmp_path / "batch.partial").exists()
