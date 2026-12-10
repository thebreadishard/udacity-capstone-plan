"""The network-free input check (TASKS 387): the symmetry search and the image map, the check's power on the recipe that moved with the
writing (v1.6's), and every chain that declares an order-invariant angle choice held to it."""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "probes"))
import input_invariance as II
from network_invariance_check import random_rotation

G = II.G
RUNS = II.PLAN / "probes" / "runs"
BENZENE, DIPHENYL_ETHER, METHYLANTHRACENE = "A_8448043181", "A_5a75c6c39e", "A_78896cfe24"


def geometry(mol_id: str) -> tuple[list[str], np.ndarray]:
    g = json.loads((II.ORDER_CORPUS / mol_id / "geometry.json").read_text(encoding="utf-8"))
    return list(g["symbols"]), np.asarray(g["coords_bohr"], float)


def test_benzene_has_its_twelve_symmetries_each_an_orthogonal_map() -> None:
    symbols, x = geometry(BENZENE)
    images = G.symmetry_images(symbols, x)
    assert len(images) == 11                                   # D6h as permutations of a planar ring: 12, the identity left out
    c = x - x.mean(axis=0)
    for s, R in images:
        np.testing.assert_allclose(R @ R.T, np.eye(3), atol=1e-12)
        np.testing.assert_allclose(c[s], c @ R.T, atol=10 * G.IMAGE_TOL_BOHR)


def test_an_image_presentation_lists_the_same_geometry() -> None:
    """Listed atom i read as stored atom s[perm[i]] turned by M Rᵀ is where the presentation put it."""
    symbols, x = geometry(BENZENE)
    rng = np.random.default_rng(3)
    c = x - x.mean(axis=0)
    pres = G.Presentation("listing", rng.permutation(len(x)), random_rotation(rng) @ G.MIRROR)
    listed = c[pres.perm] @ pres.M.T
    for s, R in G.symmetry_images(symbols, x):
        image = G.image_presentation(pres, s, R)
        np.testing.assert_allclose(c[image.perm] @ image.M.T, listed, atol=1e-3)


def test_a_molecule_without_symmetry_has_only_the_identity() -> None:
    rng = np.random.default_rng(5)
    x = rng.normal(size=(9, 3)) * 3.0
    assert [s.tolist() for s in G.distance_symmetries(["C"] * 9, x)] == [list(range(9))]


def test_the_symmetry_search_is_refused_past_its_bound(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(G, "MAX_IMAGES", 4)
    with pytest.raises(ValueError, match="image search is refused"):
        G.symmetry_images(*geometry(BENZENE))


def test_an_image_is_told_from_a_difference_on_the_real_path() -> None:
    """Benzene relisted by its own symmetries under v1.6's recipe (graph ties broken by the listing): one such listing gives the stored
    inputs mapped by a symmetry — an image, which the gate used to count as a failure — and the others give other inputs."""
    cfg = II.chain_recipes(RUNS / "v16_retrain.json")[0]
    head, src = II.head_of(cfg), II.ORDER_CORPUS / BENZENE
    symbols, x = geometry(BENZENE)
    images = G.symmetry_images(symbols, x)
    ref = G.head_inputs(src, cfg, head)
    with_search, without = [], []
    for s, _R in images:
        pres = G.Presentation("listing", s, np.eye(3))
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp) / "presented"
            G.write_presented(src, d, pres)
            cur = G.head_inputs(d, cfg, head)
        with_search.append(G.judged_inputs(ref, cur, pres, images)[0])
        without.append(G.judged_inputs(ref, cur, pres, [])[0])
    assert "image" in with_search and "same" not in with_search
    assert set(without) == {"differs"}


def test_the_check_refuses_the_recipe_v16_trained_on() -> None:
    """The power the guard needs: v1.6's recipe moved diphenyl ether's bands by 2.4 cm⁻¹ across listings (TASKS 382)."""
    problems = II.chain_problems(RUNS / "v16_retrain.json", II.order_corpus([DIPHENYL_ETHER, METHYLANTHRACENE]))
    assert len(problems) == 1 and "diphenyl ether" in problems[0] and "9-methylanthracene" in problems[0]


@pytest.mark.parametrize("chain", II.guarded_chains(), ids=lambda c: c.stem)
def test_every_chain_with_an_order_invariant_recipe_builds_the_same_inputs_for_every_writing(chain: Path) -> None:
    assert II.chain_problems(chain) == []


def test_the_guarded_chains_are_found() -> None:
    assert RUNS / "v17_retrain.json" in II.guarded_chains()


def test_a_chain_lists_each_recipe_once(tmp_path: Path) -> None:
    train = json.loads((RUNS / "v17_retrain.json").read_text(encoding="utf-8"))["steps"][0]
    other = {"kind": "cmd", "argv": ["{python}", "../../probes/rungC_eval_saved.py", "x.pt"], "log": "x.log"}
    chain = tmp_path / "c.json"
    chain.write_text(json.dumps({"steps": [train, other, train]}), encoding="utf-8")
    assert len(II.training_steps(chain)) == 2
    assert len(II.chain_recipes(chain)) == 1


def test_an_unreadable_recipe_and_a_non_analytic_one_are_refused_as_problems(tmp_path: Path) -> None:
    train = json.loads((RUNS / "v17_retrain.json").read_text(encoding="utf-8"))["steps"][0]
    bad = dict(train, argv=[*train["argv"], "--distortion-file", "no_such_distortion.json"])
    chain = tmp_path / "bad.json"
    chain.write_text(json.dumps({"steps": [bad]}), encoding="utf-8")
    assert "cannot be read" in II.chain_problems(chain)[0]
    plain = dict(train, argv=[a for a in train["argv"] if a != "--use-analytic"])
    chain.write_text(json.dumps({"steps": [plain]}), encoding="utf-8")
    assert "without --use-analytic" in II.chain_problems(chain)[0]


def test_the_command_line_refuses_an_unknown_molecule_and_a_chain_without_training(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="not in"):
        II.order_corpus(["no_such_molecule"])
    chain = tmp_path / "c.json"
    chain.write_text(json.dumps({"steps": [{"kind": "cmd", "argv": ["{python}", "a.py"], "log": "a.log"}]}), encoding="utf-8")
    with pytest.raises(SystemExit, match="no step runs"):
        II.main(["--chain", str(chain)])
