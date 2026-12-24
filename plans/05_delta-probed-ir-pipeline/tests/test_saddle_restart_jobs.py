"""probes/saddle_restart_jobs.py (23 Dec 2026, TASKS 342): a finished batch's saddle-point molecules get the runner's job again, from
the optimised geometry displaced along the imaginary B3LYP mode. Synthetic folders: a Hessian built from chosen eigenvectors."""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

PLAN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLAN / "probes"))
import saddle_restart_jobs as S  # noqa: E402

SYMBOLS = ["P", "C", "H", "H"]
DECK = {"deck": "v1", "threads": 16, "memory_gb": 24}
MASSES = np.array([30.974, 12.0, 1.008, 1.008])
COORDS_BOHR = np.array([[0.0, 0.0, 0.0], [3.4, 0.1, 0.0], [-0.9, 2.3, 0.4], [-0.8, -1.1, 2.2]])
AU_PER_CM2 = 1822.888486209 / 219474.6313705 ** 2      # eigenvalue of the mass-weighted Hessian per cm-2, as saddle_restarts converts


def hessian(lowest_cm: float) -> tuple[np.ndarray, np.ndarray]:
    """A 12x12 Cartesian Hessian with six zero modes, one mode at `lowest_cm` (negative = imaginary) and five real ones; and the
    Cartesian direction of that lowest mode."""
    vectors, _ = np.linalg.qr(np.random.default_rng(7).normal(size=(12, 12)))
    cm = np.array([0.0] * 6 + [lowest_cm, 400.0, 900.0, 1200.0, 2300.0, 2400.0])
    weighted = (vectors * (np.sign(cm) * cm ** 2 * AU_PER_CM2)) @ vectors.T
    root = np.sqrt(np.repeat(MASSES, 3))
    return weighted * np.outer(root, root), (vectors[:, 6] / root).reshape(4, 3)


def folder(tmp: Path, mid: str, lowest_cm: float, symbols: list[str] | None = None) -> np.ndarray:
    """One finished molecule folder under tmp/batch; returns the Cartesian direction of its lowest mode."""
    where = tmp / "batch" / "molecules" / mid
    where.mkdir(parents=True)
    H, direction = hessian(lowest_cm)
    np.savez(where / S.HESSIAN, H_raw=H, H_projected=H)
    (where / "geometry.json").write_text(json.dumps({"symbols": symbols or SYMBOLS, "coords_bohr": COORDS_BOHR.tolist(),
                                                     "masses_amu": MASSES.tolist()}), encoding="utf-8")
    start = [[s, *xyz] for s, xyz in zip(SYMBOLS, (COORDS_BOHR * S.BOHR + 0.3).tolist(), strict=True)]
    (where / "job.json").write_text(json.dumps({"id": mid, "layer": "L", "xyz_angstrom": start, "deck": DECK,
                                                "out_dir": f"/old/molecules/{mid}", "optimise": True,
                                                "source": {"list": "test", "name": "phosphine", "smiles": "CP"}}), encoding="utf-8")
    return direction


def test_the_restart_starts_from_the_optimised_geometry_displaced_along_the_imaginary_mode(tmp_path):
    direction = folder(tmp_path, "L_saddle", -80.0)
    assert S.main(["--batch", str(tmp_path / "batch"), "--out", str(tmp_path / "restart"), "--server-root", "/new/molecules/",
                   "--ids", "L_saddle", "--amplitude", "0.25"]) == 0
    job = json.loads((tmp_path / "restart" / "molecules" / "L_saddle" / "job.json").read_text(encoding="utf-8"))
    assert [atom[0] for atom in job["xyz_angstrom"]] == SYMBOLS
    moved = np.array([atom[1:] for atom in job["xyz_angstrom"]]) - COORDS_BOHR * S.BOHR      # from the optimised geometry, not the job's start
    assert np.abs(moved).max() == pytest.approx(0.25)
    assert abs(np.vdot(moved, direction)) == pytest.approx(np.linalg.norm(moved) * np.linalg.norm(direction))   # along the mode
    assert job["out_dir"] == "/new/molecules/L_saddle" and job["optimise"] is True and job["deck"] == DECK
    assert job["source"]["restart_from"] == {"batch_folder": (tmp_path / "batch" / "molecules" / "L_saddle").resolve().as_posix(),
                                             "functional": "b3lyp", "imaginary_cm": -80.0, "displacement_angstrom": 0.25}
    assert (tmp_path / "restart" / "ids.txt").read_text(encoding="utf-8").splitlines()[1:] == ["L_saddle"]
    assert not (tmp_path / "restart.partial").exists()
    assert json.loads((tmp_path / "batch" / "molecules" / "L_saddle" / "job.json").read_text(encoding="utf-8"))["out_dir"] == "/old/molecules/L_saddle"


def test_a_job_of_an_older_deck_restarts_without_a_name_and_without_psi4s_hessians(tmp_path, capsys):
    folder(tmp_path, "B_old", -7.0)
    where = tmp_path / "batch" / "molecules" / "B_old" / "job.json"
    old = json.loads(where.read_text(encoding="utf-8"))
    del old["source"]
    where.write_text(json.dumps(dict(old, hessians=True, optimise=False, opt_options={"opt_coordinates": "cartesian"})),
                     encoding="utf-8")
    assert S.main(["--batch", str(tmp_path / "batch"), "--out", str(tmp_path / "restart"), "--server-root", "/new/molecules",
                   "--ids", "B_old"]) == 0
    job = json.loads((tmp_path / "restart" / "molecules" / "B_old" / "job.json").read_text(encoding="utf-8"))
    assert job["hessians"] is False and job["optimise"] is True                # whatever the finished job asked of psi4
    assert job["opt_options"] == {"opt_coordinates": "cartesian"}                # the job's own options stay
    assert list(job["source"]) == ["restart_from"]
    assert capsys.readouterr().out == "B_old: -7.0 cm-1, displaced 0.25 A\n"


@pytest.mark.parametrize(("own", "tight"), [
    ({"opt_coordinates": "cartesian", "geom_maxiter": 200}, {"opt_coordinates": "cartesian", "g_convergence": "gau_tight", "geom_maxiter": 200}),
    ({"g_convergence": "qchem", "geom_maxiter": 50}, {"g_convergence": "gau_tight", "geom_maxiter": 150}),
])
def test_tight_joins_the_jobs_own_optimiser_options_and_keeps_the_larger_step_limit(tmp_path, own, tight):
    folder(tmp_path, "B_triple", -28.0)
    where = tmp_path / "batch" / "molecules" / "B_triple" / "job.json"
    where.write_text(json.dumps(dict(json.loads(where.read_text(encoding="utf-8")), opt_options=own)), encoding="utf-8")
    assert S.restart_job(where.parent, "/x/B_triple", S.Restart(tight=True))["opt_options"] == tight
    assert S.restart_job(where.parent, "/x/B_triple", S.Restart())["opt_options"] == own


def test_tight_gives_its_options_to_a_job_without_any_and_the_default_adds_none(tmp_path, capsys):
    folder(tmp_path, "L_saddle", -80.0)
    assert S.main(["--batch", str(tmp_path / "batch"), "--out", str(tmp_path / "restart"), "--server-root", "/new/molecules",
                   "--ids", "L_saddle", "--tight"]) == 0
    job = json.loads((tmp_path / "restart" / "molecules" / "L_saddle" / "job.json").read_text(encoding="utf-8"))
    assert job["opt_options"] == {"g_convergence": "gau_tight", "geom_maxiter": 150} and job["hessians"] is False
    assert capsys.readouterr().out == "L_saddle phosphine: -80.0 cm-1, displaced 0.25 A\n"
    plain = S.restart_job(tmp_path / "batch" / "molecules" / "L_saddle", "/x/L_saddle", S.Restart())
    assert "opt_options" not in plain and plain["hessians"] is False and plain["deck"] == DECK


def test_the_hosts_threads_and_memory_replace_the_decks_and_nothing_else(tmp_path):
    folder(tmp_path, "B_server", -7.0)
    where = tmp_path / "batch" / "molecules" / "B_server" / "job.json"
    old = json.loads(where.read_text(encoding="utf-8"))
    assert S.main(["--batch", str(tmp_path / "batch"), "--out", str(tmp_path / "restart"), "--server-root", "/new/molecules",
                   "--ids", "B_server", "--threads", "8", "--memory-gb", "6"]) == 0
    job = json.loads((tmp_path / "restart" / "molecules" / "B_server" / "job.json").read_text(encoding="utf-8"))
    assert job["deck"] == {"deck": "v1", "threads": 8, "memory_gb": 6}
    assert {key: value for key, value in job.items() if key not in ("deck", "xyz_angstrom", "out_dir", "source", "hessians")} \
        == {key: value for key, value in old.items() if key not in ("deck", "xyz_angstrom", "out_dir", "source")}
    kept = S.restart_job(tmp_path / "batch" / "molecules" / "B_server", "/x/B_server", S.Restart(memory_gb=6))
    assert kept["deck"] == {"deck": "v1", "threads": 16, "memory_gb": 6}


def test_a_deck_that_names_no_threads_or_memory_is_refused_unless_the_restart_gives_them(tmp_path):
    folder(tmp_path, "B_bare", -7.0)
    where = tmp_path / "batch" / "molecules" / "B_bare" / "job.json"
    where.write_text(json.dumps(dict(json.loads(where.read_text(encoding="utf-8")), deck={"deck": "v1", "threads": 4})), encoding="utf-8")
    with pytest.raises(SystemExit, match="B_bare: the job's deck names no memory_gb for psi4"):
        S.restart_job(where.parent, "/x/B_bare", S.Restart())
    assert S.restart_job(where.parent, "/x/B_bare", S.Restart(memory_gb=6))["deck"] == {"deck": "v1", "threads": 4, "memory_gb": 6}


@pytest.mark.parametrize(("settings", "words"), [
    ({"amplitude": 0.0}, "amplitude must be a step off the saddle"),
    ({"threads": 2.5}, "threads must be a whole number of at least 1"),
    ({"memory_gb": 0}, "memory_gb must be a whole number of at least 1"),
])
def test_the_settings_of_a_restart_are_checked_when_they_are_made(settings, words):
    with pytest.raises(ValueError, match=words):
        S.Restart(**settings)


def test_the_other_side_of_the_saddle_is_the_negative_amplitude(tmp_path):
    folder(tmp_path, "L_saddle", -80.0)
    plus = S.restart_job(tmp_path / "batch" / "molecules" / "L_saddle", "/x/L_saddle", S.Restart(0.25))
    minus = S.restart_job(tmp_path / "batch" / "molecules" / "L_saddle", "/x/L_saddle", S.Restart(-0.25))
    middle = (np.array([a[1:] for a in plus["xyz_angstrom"]]) + np.array([a[1:] for a in minus["xyz_angstrom"]])) / 2
    assert middle == pytest.approx(COORDS_BOHR * S.BOHR)


@pytest.mark.parametrize(("make", "args", "words"), [
    (lambda tmp: folder(tmp, "L_min", 150.0), ["--ids", "L_min"], "no imaginary mode"),
    (lambda tmp: folder(tmp, "L_other", -80.0, ["P", "C", "H", "O"]), ["--ids", "L_other"], "are not the optimised geometry's"),
    (lambda tmp: folder(tmp, "L_saddle", -80.0), ["--ids", "L_saddle", "L_saddle"], "named twice"),
    (lambda tmp: folder(tmp, "L_saddle", -80.0), ["--ids", "L_saddle", "--amplitude", "0"], "step off the saddle"),
    (lambda tmp: folder(tmp, "L_saddle", -80.0), ["--ids", "L_saddle", "--amplitude", "nan"], "step off the saddle"),
    (lambda tmp: folder(tmp, "L_saddle", -80.0), ["--ids", "L_saddle", "--amplitude", "2.5"], "at most 1.0 Angstrom"),
    (lambda tmp: folder(tmp, "L_saddle", -80.0), ["--ids", "L_saddle", "--threads", "0"], "settings: threads must be a whole number of at least 1"),
    (lambda tmp: folder(tmp, "L_saddle", -80.0), ["--ids", "L_saddle", "--memory-gb", "-4"], "settings: memory_gb must be a whole number of at least 1"),
    (lambda tmp: (folder(tmp, "L_saddle", -80.0), (tmp / "restart").mkdir()), ["--ids", "L_saddle"], "exists"),
    (lambda tmp: (folder(tmp, "L_saddle", -80.0), (tmp / "restart.partial").mkdir()), ["--ids", "L_saddle"], "exists"),
    (lambda tmp: folder(tmp, "L_saddle", -80.0), ["--ids", "L_saddle", "L_nope"], "L_nope: no job.json in"),
    (lambda tmp: (folder(tmp, "L_saddle", -80.0), folder(tmp, "L_min", 150.0)), ["--ids", "L_saddle", "L_min"], "no imaginary mode"),
    (lambda tmp: folder(tmp, "L_saddle", -80.0), ["--ids", "../molecules/L_saddle"], "plain name"),
    (lambda tmp: folder(tmp, "L_saddle", -80.0), ["--ids", "L_saddle", "--server-root", "/old/molecules"], "finished job's own folder"),
    (lambda tmp: folder(tmp, "L_saddle", -80.0), ["--ids", "L_saddle", "--server-root", "/new"], "must end in /molecules"),
])
def test_refusals_write_nothing(tmp_path, make, args, words):
    make(tmp_path)
    before = sorted(p.name for p in tmp_path.iterdir())
    with pytest.raises(SystemExit, match=words):
        S.main(["--batch", str(tmp_path / "batch"), "--out", str(tmp_path / "restart"), "--server-root", "/new/molecules", *args])
    assert sorted(p.name for p in tmp_path.iterdir()) == before


def test_a_server_root_rewritten_by_git_bash_is_refused(tmp_path):
    folder(tmp_path, "L_saddle", -80.0)
    with pytest.raises(SystemExit, match="absolute POSIX folder"):
        S.main(["--batch", str(tmp_path / "batch"), "--out", str(tmp_path / "restart"), "--server-root", "C:/Program Files/Git/new",
                "--ids", "L_saddle"])


def test_a_soft_saddle_mode_is_found_under_a_larger_rotation_residual_of_the_raw_hessian(tmp_path):
    folder(tmp_path, "L_soft", -12.0)
    where = tmp_path / "batch" / "molecules" / "L_soft" / S.HESSIAN
    with np.load(where) as data:
        projected = data["H_projected"]
    vectors, _ = np.linalg.qr(np.random.default_rng(7).normal(size=(12, 12)))
    root = np.sqrt(np.repeat(MASSES, 3))
    residual = (vectors[:, :6] * (np.array([15.0, -14.0, 13.0, 0.0, 0.0, 0.0]) ** 2 * AU_PER_CM2)) @ vectors[:, :6].T
    np.savez(where, H_raw=projected + residual * np.outer(root, root), H_projected=projected)
    job = S.restart_job(where.parent, "/new/molecules/L_soft", S.Restart(0.25))
    assert job["source"]["restart_from"]["imaginary_cm"] == -12.0
