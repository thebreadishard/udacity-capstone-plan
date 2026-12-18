"""The pipeline's first version (`modules/08_industry_synthesis/m08/pipeline.py`, TASKS 146) without a machine: the settings and every
refusal before any computation, the external steps' commands and failure paths (the commands are captured, not run), and steps 4–5 on
the frozen corpus's benzene with the transfer pin's model (`tests/data/rungC_cc_pin_model.pt`, never a carried model's file)."""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import numpy as np
import pytest
from pydantic import ValidationError

from pin_tools import DATA, PIN_CORPUS, PLAN, require_frozen_corpus

sys.path.insert(0, str(PLAN / "modules" / "08_industry_synthesis"))
from m08 import pipeline as P
from m08.progress import Progress
from m08.spectrum import series

from dpir import networks as N

PIN_MODEL = DATA / "rungC_cc_pin_model.pt"
BENZENE = "A_8448043181"
TRAINING = (("C", "H", "N", "O"), (6, 40))


def config(tmp_path: Path, **kw) -> P.PipelineConfig:
    base = dict(name="mol", out_root=tmp_path, smiles="c1ccccc1", models=(PIN_MODEL,), psi4_python=Path(sys.executable))
    return P.PipelineConfig(**(base | kw))


@pytest.fixture
def pin_registry(monkeypatch):
    """The pin model counts as carried and the training set is fixed, so the refusals are tested without the registry's files."""
    monkeypatch.setattr(P.MR, "require_carried", lambda p, kind=None: {"status": "carried", "network": P.NETWORK, "version": "pin"})
    monkeypatch.setattr(P, "training_set", lambda models: TRAINING)


@pytest.mark.parametrize("kw, match", [
    (dict(smiles=None), "exactly one of smiles and xyz"),
    (dict(xyz=Path(__file__)), "exactly one of smiles and xyz"),
    (dict(charge=1), "neutral closed-shell"),
    (dict(multiplicity=2), "neutral closed-shell"),
    (dict(name="a b"), "pattern"),
    (dict(psi4_python=Path("no_such_python.exe")), "CORPUS_QC_PYTHON"),
    (dict(models=()), "no model"),
    (dict(threads=0), "greater than or equal"),
    (dict(unknown=1), "Extra inputs"),
    (dict(reuse_only=True, reuse_corpus=False), "--reuse-only with --no-reuse"),
])
def test_settings_that_do_not_combine_are_refused_when_built(tmp_path, kw, match):
    with pytest.raises(ValueError, match=match):
        config(tmp_path, **kw)


def test_the_carried_networks_are_three_seeds_of_one_version_per_kind_the_same_for_both():
    """Three measurement seeds, and three release seeds of the same version or none (a version carried before its release
    networks are trained has none)."""
    with pytest.raises(ValueError, match="network kind"):
        P.carried_models("both")
    status = P.MR.read_status(P.MR.STATUS_FILE)
    versions = set()
    for kind in (P.NK.MEASUREMENT, P.NK.RELEASE):
        models = P.carried_models(kind)
        keys = sorted(P.MR.checkpoint_key(m, P.MR.OUT) for m in models)      # the registry keys a checkpoint by its path under out/
        assert keys == P.MR.carried_keys(status, P.NETWORK, kind)
        seeds = sorted(m.stem.rpartition("_seed")[2] for m in models)
        assert seeds == ["0", "1", "2"] or (kind == P.NK.RELEASE and seeds == [])
        assert all(status[k]["network"] == P.NETWORK and status[k]["status"] == "carried" for k in keys)
        versions |= {str(status[k]["version"]) for k in keys}
    assert len(versions) == 1


@pytest.mark.parametrize("smiles, reason", [
    ("C1CCCCC1", "no aromatic ring"),
    ("[CH2]c1ccccc1", "unpaired electrons"),
    ("c1cc[nH+]cc1", "net formal charge"),
    ("Brc1ccccc1", "element(s) BR outside"),
    ("c1ccccc1(", "does not parse"),
    ("c1ccccc1.c1ccncc1", "2 separate molecules"),
])
def test_a_molecule_outside_the_models_reach_is_refused(tmp_path, pin_registry, smiles, reason):
    with pytest.raises(P.Refused, match=reason.replace("(", r"\(").replace(")", r"\)")):
        P.admit(config(tmp_path, smiles=smiles))


def test_a_model_that_is_not_carried_is_refused(tmp_path):
    superseded = PLAN / "modules" / "05_support_predictor" / "out" / "E7_rungC_chain34_kdfamily_750_2026-10-05_model_n750_seed0.pt"
    with pytest.raises(P.Refused, match="superseded"):
        P.admit(config(tmp_path, models=(superseded,)))


def test_a_used_output_folder_is_refused_and_nothing_runs(tmp_path, pin_registry, monkeypatch):
    (tmp_path / "mol").mkdir()
    (tmp_path / "mol" / "pipeline.json").write_text("{}", encoding="utf-8")
    monkeypatch.setattr(P, "start_geometry", lambda cfg: pytest.fail("a step ran after a refusal"))
    with pytest.raises(P.Refused, match="never overwritten"):
        P.run(config(tmp_path))
    assert sorted(p.name for p in (tmp_path / "mol").iterdir()) == ["pipeline.json"]     # another run's folder: no record written in it


def test_a_refusal_at_admission_leaves_a_record_the_live_show_reads(tmp_path, pin_registry, monkeypatch):
    """Demo review 3: a refused run wrote no progress record, so the page kept showing the run before it. The record says why, starts
    no step, and a corrected request may take the folder over."""
    with pytest.raises(P.Refused, match="no aromatic ring"):
        P.run(config(tmp_path, smiles="C1CCCCC1"))
    rec = json.loads((tmp_path / "mol" / "progress.json").read_text(encoding="utf-8"))
    assert rec["failed"]["before_start"] and rec["failed"]["reason"].startswith("refused: no aromatic ring")
    assert {s["state"] for s in rec["steps"].values()} == {"pending"} and not rec["finished"] and rec["molecule"]["given"] == "C1CCCCC1"
    assert Progress.refused_only(tmp_path / "mol") and P.admit(config(tmp_path)).smiles == "c1ccccc1"


def test_a_run_that_fails_after_its_first_step_says_so_where_it_stopped(tmp_path, pin_registry, monkeypatch):
    def broken(cfg):
        raise RuntimeError("the optimisation failed (exit 1)")

    monkeypatch.setattr(P, "start_geometry", broken)
    with pytest.raises(RuntimeError, match="exit 1"):
        P.run(config(tmp_path))
    rec = json.loads((tmp_path / "mol" / "progress.json").read_text(encoding="utf-8"))
    assert rec["failed"] == {"reason": "failed: RuntimeError: the optimisation failed (exit 1)"}
    assert rec["steps"]["molecule"]["state"] == "done" and rec["steps"]["geometry"]["state"] == "failed" and not rec["finished"]
    assert not Progress.refused_only(tmp_path / "mol")


@pytest.mark.parametrize("error, said", [(P.Refused(["a", "b"]), "refused: a; b"), (KeyboardInterrupt(), "interrupted (Ctrl-C)"),
                                         (ValueError(), "failed: ValueError")])
def test_each_way_of_stopping_has_its_words(error, said):
    assert P.failure_reason(error) == said


def test_benzene_is_admitted_with_its_size_against_the_training_range(tmp_path, pin_registry):
    adm = P.admit(config(tmp_path))
    assert adm.elements == ("C", "H") and adm.n_atoms == 12 and adm.inside_training_sizes
    assert adm.smiles == "c1ccccc1" and adm.formula == "C6H6"


def write_xyz(path: Path, atoms: list[list]) -> Path:
    path.write_text(f"{len(atoms)}\nrequest\n" + "\n".join(f"{s} {x:.10f} {y:.10f} {z:.10f}" for s, x, y, z in atoms) + "\n",
                    encoding="utf-8")
    return path


def bond_graph(atoms: list[list]) -> tuple[list[str], np.ndarray]:
    """(element per position, adjacency matrix) of atoms as [symbol, x, y, z] in Å."""
    from rdkit import Chem
    from rdkit.Chem import rdDetermineBonds

    m = Chem.MolFromXYZBlock(f"{len(atoms)}\n\n" + "\n".join(f"{s} {x} {y} {z}" for s, x, y, z in atoms))
    rdDetermineBonds.DetermineConnectivity(m)
    return [a.GetSymbol() for a in m.GetAtoms()], Chem.GetAdjacencyMatrix(m)


def corpus_atoms(mol_id: str) -> list[list]:
    g = json.loads((PIN_CORPUS / "molecules" / mol_id / "geometry.json").read_text(encoding="utf-8"))
    b = 0.529177210903
    return [[s.capitalize(), x * b, y * b, z * b] for s, (x, y, z) in zip(g["symbols"], g["coords_bohr"], strict=True)]


@pytest.mark.parametrize("smiles, mol_id", [("c1ccc2c(c1)ccc1ccccc12", "A_541c53d1a5"), ("Cc1ccccc1", None)],
                         ids=["phenanthrene", "toluene"])
def test_an_xyz_input_takes_the_smiles_route_s_order(tmp_path, pin_registry, smiles, mol_id):
    """Pipeline 0.7: any order of an xyz file reaches the SMILES route's order — the same element at every position and the same bond
    graph as the canonical SMILES's start geometry — with the file's own coordinates."""
    reference, _ = P.start_geometry(config(tmp_path, smiles=smiles))
    atoms = corpus_atoms(mol_id) if mol_id else [[s, *map(float, xyz)] for s, *xyz in reference]
    ref_graph = bond_graph(reference)
    rng = np.random.default_rng(0)
    for trial in range(4):
        file_order = rng.permutation(len(atoms))
        xyz = write_xyz(tmp_path / f"request{trial}.xyz", [atoms[k] for k in file_order])
        cfg = config(tmp_path, smiles=None, xyz=xyz)
        assert P.admit(cfg).smiles == P.canonical_smiles(smiles)
        out, options = P.start_geometry(cfg)
        assert options is None
        elements, adjacency = bond_graph(out)
        assert elements == ref_graph[0] and (adjacency == ref_graph[1]).all()
        order = P.xyz_order(cfg)
        written = P.xyz_atoms(xyz)
        assert out == [written[k] for k in order]                       # the file's coordinates, only renumbered


def test_two_writings_of_a_molecule_start_from_one_geometry(tmp_path):
    """Pipeline 0.2: the atom order comes from the canonical SMILES, so the network sees one order whatever the request's writing."""
    a, _ = P.start_geometry(config(tmp_path, smiles="c1ccc2c(c1)ccc1ccccc12"))
    b, _ = P.start_geometry(config(tmp_path, smiles="c1ccc2c3ccccc3ccc2c1"))
    assert a == b and P.canonical_smiles("c1ccc2c3ccccc3ccc2c1") == "c1ccc2c(c1)ccc1ccccc12"


def test_the_optimisation_job_is_deck_v1_without_hessians(tmp_path, monkeypatch):
    cfg = config(tmp_path, threads=3, psi4_memory_gb=5)
    cfg.folder.mkdir()
    seen = {}

    def fake_run(argv, log, what):
        seen["argv"] = argv
        (cfg.folder / "result.json").write_text(json.dumps({"status": "done", "e_opt": -1.0}), encoding="utf-8")
        atoms, _ = P.start_geometry(cfg)
        geometry = {"symbols": [a[0] for a in atoms], "coords_bohr": [[x / P.R.BOHR_ANGSTROM for x in a[1:]] for a in atoms]}
        (cfg.folder / "geometry.json").write_text(json.dumps(geometry), encoding="utf-8")
        return 0

    monkeypatch.setattr(P, "_run", fake_run)
    P.optimise(cfg, [["H", 0.0, 0.0, 0.0]], None)
    job = json.loads((cfg.folder / "job.json").read_text(encoding="utf-8"))
    deck = json.loads(P.RC.DECK.read_text(encoding="utf-8"))
    assert job["hessians"] is False and job["optimise"] is True and "opt_options" not in job
    assert job["deck"] == deck | {"threads": 3, "memory_gb": 5}
    assert seen["argv"] == [str(cfg.psi4_python), str(P.PSI4_WORKER), str(cfg.folder / "job.json")]


def test_a_failed_optimisation_raises_with_psi4s_error(tmp_path, monkeypatch):
    cfg = config(tmp_path)
    cfg.folder.mkdir()

    def fake_run(argv, log, what):
        (cfg.folder / "result.json").write_text(json.dumps({"status": "failed", "error": "optking did not converge"}), encoding="utf-8")
        return 1

    monkeypatch.setattr(P, "_run", fake_run)
    with pytest.raises(RuntimeError, match="optking did not converge"):
        P.optimise(cfg, [], None)


@pytest.mark.skipif(sys.platform != "win32", reason="the WSL step's command names the laptop's Windows paths")
def test_the_low_level_runs_b3lyp_alone_under_the_cap(tmp_path):
    cfg = config(tmp_path, wsl_cap_mb=8192, threads=6)
    argv = P.low_level_command(cfg)
    assert argv[:4] == ["wsl.exe", "-e", "bash", "-lc"]
    inner = argv[4]
    assert "--functionals b3lyp" in inner and f"--max-memory {8192 - P.PYSCF_HEADROOM_MB}" in inner and "wsl_capped.sh 8192 --" in inner
    assert P.wsl_path(cfg.folder) in inner and "OMP_NUM_THREADS=6" in inner
    assert P.WSL_PYSCF in inner                                   # the default, when the caller names none


@pytest.mark.skipif(sys.platform != "win32", reason="the WSL step's command names the laptop's Windows paths")
def test_the_hessian_step_runs_on_the_interpreter_it_is_given(tmp_path):
    """TASKS 225: the low-mode repair needs pyscf 2.15.0, so which WSL python step 3 uses is a setting, not a constant.

    The default is the newer one; the older is what the pipeline ran on until 14 November and is what a caller would ask for
    to reproduce a result from before it."""
    older = "~/qc05/bin/python"
    assert older != P.WSL_PYSCF, "the test needs an interpreter that is not the default to tell an override from it"
    inner = P.low_level_command(config(tmp_path, pyscf_python=older))[4]
    assert older in inner and P.WSL_PYSCF not in inner


def test_an_interpreter_that_is_not_a_path_is_refused(tmp_path):
    with pytest.raises(ValidationError):
        config(tmp_path, pyscf_python="python; rm -rf /")


@pytest.mark.parametrize("rc, match", [(137, "WSL cap"), (143, "WSL cap"), (3, "APT failed"), (1, "analytic Hessian failed")])
def test_a_failed_low_level_raises_with_the_reason(tmp_path, monkeypatch, rc, match):
    cfg = config(tmp_path)
    cfg.folder.mkdir()
    monkeypatch.setattr(P, "low_level_command", lambda cfg: ["wsl.exe"])
    monkeypatch.setattr(P, "_run", lambda argv, log, what: rc)
    with pytest.raises(RuntimeError, match=match):
        P.low_level(cfg)


def test_an_imaginary_mode_stops_the_spectrum(tmp_path, monkeypatch):
    cfg = config(tmp_path)
    cfg.folder.mkdir()
    (cfg.folder / P.RI.LOW_HESSIAN).write_bytes(b"")
    (cfg.folder / "result.json").write_text(json.dumps({"n_imaginary_b3lyp": 1}), encoding="utf-8")
    monkeypatch.setattr(P, "low_level_command", lambda cfg: ["wsl.exe"])
    monkeypatch.setattr(P, "_run", lambda argv, log, what: 0)
    with pytest.raises(RuntimeError, match="not a minimum"):
        P.low_level(cfg)


def test_wsl_paths():
    assert P.wsl_path("C:\\Users\\x\\a b") == "/mnt/c/Users/x/a b"
    with pytest.raises(ValueError, match="not an absolute Windows drive path"):
        P.wsl_path("relative\\x")


def test_the_baseline_scales_each_region_by_pahdbs_6_31gs_factor():
    """Our Hessians are B3LYP/6-31G*: the baseline takes PAHdb's 6-31G* row, not the 4-31G one (0.956, 0.952; TASKS 247)."""
    sticks = [dict(omega_cm=w, km_mol=1.0) for w in (800.0, 1600.0, 3000.0)]
    assert [s["omega_cm"] for s in P.scaled_baseline(sticks)] == [round(800 * 0.979, 1), round(1600 * 0.969, 1), round(3000 * 0.960, 1)]
    assert P.scaled_baseline([dict(omega_cm=1111.05, km_mol=1.0)])[0]["omega_cm"] == round(1111.05 * 0.979, 1)   # below Table 2's 10000/9


@pytest.fixture
def benzene(tmp_path) -> Path:
    require_frozen_corpus()
    d = tmp_path / BENZENE
    shutil.copytree(PIN_CORPUS / "molecules" / BENZENE, d)
    return d


def test_the_correction_is_the_seeds_mean_and_each_seeds_range(benzene):
    dH, seeds = P.correction((PIN_MODEL, PIN_MODEL), benzene)
    assert len(seeds) == 2 and np.array_equal(dH, seeds[0]) and np.abs(dH).max() > 0
    out = P.spectra(benzene, dH, seeds)
    sticks = out["network"]["sticks"]
    assert len(sticks) == 30 and all(s["seed_range_cm"] == [s["omega_cm"]] * 2 for s in sticks)
    assert out["baseline"]["sticks"] != sticks and "baseline only" in out["baseline"]["label"]
    assert "PAHdb's 6-31G* factors [0.979, 0.969, 0.96]" in out["baseline"]["label"]


def test_a_zero_correction_gives_the_b3lyp_spectrum(benzene):
    zero = np.zeros((36, 36))
    out = P.spectra(benzene, zero, [zero])
    masses = np.asarray(json.loads((benzene / "geometry.json").read_text(encoding="utf-8"))["masses_amu"], float)
    b3lyp = series(benzene / P.RI.LOW_HESSIAN, masses, P.cheap_apt(benzene))
    assert [{k: s[k] for k in ("omega_cm", "km_mol")} for s in out["network"]["sticks"]] == b3lyp["sticks"]


@pytest.fixture
def pin_defaults(monkeypatch):
    monkeypatch.setattr(P, "carried_models", lambda kind: (PIN_MODEL,) if kind == P.NK.MEASUREMENT else ())
    monkeypatch.setattr(N, "carried_models", P.carried_models)       # product_networks, in dpir, reads its own module's name
    monkeypatch.setattr(P, "default_psi4_python", lambda: Path(sys.executable))


def test_check_only_admits_and_writes_nothing(tmp_path, pin_registry, pin_defaults, capsys):
    argv = ["--name", "benzene", "--smiles", "c1ccccc1", "--out", str(tmp_path / "out"), "--check-only"]
    assert P.main(argv) == 0
    assert "[pipeline] admitted: benzene, 12 atoms (C, H)" in capsys.readouterr().out and not (tmp_path / "out").exists()


def test_reuse_only_refuses_a_molecule_the_corpus_cannot_give_before_computing(tmp_path, monkeypatch):
    """Pipeline 0.8: the show's batch never falls into psi4 and pyscf by itself."""
    def computed(*_args, **_kw):
        raise AssertionError("a step was computed")

    monkeypatch.setattr(P, "start_geometry", lambda cfg: ([["C", 0.0, 0.0, 0.0]], None))
    monkeypatch.setattr(P, "from_corpus", lambda cfg, xyz, opt: {"reused": False, "why": ["no corpus folder holds it"]})
    monkeypatch.setattr(P, "optimise", computed)
    monkeypatch.setattr(P, "low_level", computed)
    with pytest.raises(P.Refused, match="--reuse-only: the corpus cannot give steps 2–3 — no corpus folder holds it"):
        cfg = config(tmp_path, reuse_only=True)
        cfg.folder.mkdir(parents=True)
        P.low_level_files(cfg, {}, Progress(cfg.folder, cfg.name, P.PIPELINE_VERSION, {}))


def test_a_refusal_exits_2_with_its_reasons(tmp_path, pin_registry, pin_defaults, capsys):
    assert P.main(["--name", "x", "--smiles", "C1CCCCC1", "--out", str(tmp_path), "--check-only"]) == 2
    out = capsys.readouterr().out
    assert "REFUSED" in out and "no aromatic ring" in out


def test_the_output_folder_is_absolute(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert config(Path("rel")).out_root == (tmp_path / "rel").resolve()


def test_the_record_names_the_commit_at_launch_and_the_commit_at_the_end(tmp_path, pin_registry, monkeypatch):
    calls: list[str] = []
    monkeypatch.setattr(P, "provenance", lambda: calls.append("provenance") or {"commit": "launch", "dirty": "no"})
    monkeypatch.setattr(P, "git_state", lambda cwd=None: {"commit": "end", "dirty": "no"})
    monkeypatch.setattr(P, "start_geometry", lambda cfg: calls.append("start_geometry") or ([], None))
    monkeypatch.setattr(P, "optimise", lambda cfg, xyz, opt: {})
    monkeypatch.setattr(P, "low_level", lambda cfg: {})
    monkeypatch.setattr(P, "correction", lambda models, d: (np.zeros(1), []))
    monkeypatch.setattr(P, "save_correction", lambda *a: None)
    monkeypatch.setattr(P, "measure_own_spread", lambda models, d, smiles: calls.append("own spread") or 7.5)
    monkeypatch.setattr(P, "spectra", lambda d, dH, dH_seeds: {"network": {"sticks": []}})
    # the stubbed steps give no geometry; the corpus holds benzene at the reuse settings since 2 Nov, so reuse stays out of this test,
    # and so does step 6, which reads the geometry (its own tests: tests/test_m08_anharmonic.py)
    rec = P.run(config(tmp_path, reuse_corpus=False, anharmonic_minutes=0))
    assert calls == ["provenance", "start_geometry", "own spread"] and rec["seconds"]["own_spread"] == 7.5
    assert rec["provenance"]["commit"] == "launch" and rec["commit_at_end"] == "end"
    assert json.loads((tmp_path / "mol" / "pipeline.json").read_text(encoding="utf-8"))["commit_at_end"] == "end"
