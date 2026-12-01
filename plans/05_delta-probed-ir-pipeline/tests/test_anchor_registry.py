"""Anchor registry (7 Oct 2026): one carried entry per molecule; a carried file must be VALID, unchanged and carry H_raw/H_projected; reads take the
carried file or refuse (override named); one read uses one tier. Synthetic files in a temporary plan root — no quantum chemistry."""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

PLAN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLAN / "modules" / "05_support_predictor" / "m05"))
import anchor_registry as AR  # noqa: E402


def _npz(root: Path, rel: str, status="VALID"):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    np.savez(p, H_raw=np.eye(3), H_projected=np.eye(3), status=status)
    return p


def _entry(root, rel, mol="A_x", status="carried", tier="DZ", kind="full", charge=0):  # noqa: PLR0913  one keyword per field a test varies
    return dict(mol_id=mol, name="x", charge=charge, path=rel, level="CCSD(T)/cc-pVDZ", tier=tier, kind=kind, status=status, date="2026-10-07",
                sha16=AR.sha16(root / rel), checks="—", note="—")


def test_one_carried_per_molecule_and_valid_files(tmp_path):
    _npz(tmp_path, "a/h.npz")
    _npz(tmp_path, "b/h.npz")
    _npz(tmp_path, "c/hessian_ccsd_t_IMAGINARY.npz", status="IMAGINARY")
    ok = [_entry(tmp_path, "a/h.npz"), _entry(tmp_path, "b/h.npz", status="superseded")]
    assert AR.check_all(ok, tmp_path) == []
    two = [_entry(tmp_path, "a/h.npz"), _entry(tmp_path, "b/h.npz")]
    assert any("exactly one" in q for q in AR.check_all(two, tmp_path))
    bad = [_entry(tmp_path, "c/hessian_ccsd_t_IMAGINARY.npz")]
    assert any("own verdict" in q for q in AR.check_all(bad, tmp_path))
    _npz(tmp_path, "d/hessian_ccsd_t_REFUSED.npz")                              # VALID by its own checks, refused by the open-shell rule
    assert any("own verdict" in q for q in AR.check_all([_entry(tmp_path, "d/hessian_ccsd_t_REFUSED.npz")], tmp_path))


def test_changed_file_is_caught(tmp_path):
    _npz(tmp_path, "a/h.npz")
    e = _entry(tmp_path, "a/h.npz")
    np.savez(tmp_path / "a/h.npz", H_raw=2 * np.eye(3), H_projected=np.eye(3), status="VALID")
    assert any("changed" in q for q in AR.check_all([e], tmp_path))
    with pytest.raises(SystemExit, match="changed"):
        AR.require_carried_anchor("A_x", tmp_path / "a/h.npz", entries=[e], root=tmp_path)


def test_require_carried_refuses_others_and_names_the_carried_file(tmp_path):
    _npz(tmp_path, "a/h.npz")
    _npz(tmp_path, "b/h.npz")
    entries = [_entry(tmp_path, "a/h.npz"), _entry(tmp_path, "b/h.npz", status="superseded")]
    assert AR.require_carried_anchor("A_x", tmp_path / "a/h.npz", entries=entries, root=tmp_path)["path"] == "a/h.npz"
    with pytest.raises(SystemExit, match=r"carried version is a/h\.npz"):
        AR.require_carried_anchor("A_x", tmp_path / "b/h.npz", entries=entries, root=tmp_path)
    assert AR.require_carried_anchor("A_x", tmp_path / "b/h.npz", allow=True, entries=entries, root=tmp_path) is None
    with pytest.raises(SystemExit, match="registered for A_x"):
        AR.require_carried_anchor("A_y", tmp_path / "a/h.npz", entries=entries, root=tmp_path)


def test_one_tier_per_read(tmp_path):
    a = dict(tier="TZ")
    b = dict(tier="DZ")
    assert AR.require_one_tier({"A": a, "B": dict(tier="TZ")}) == "TZ"
    with pytest.raises(SystemExit, match="several tiers"):
        AR.require_one_tier({"A": a, "B": b})
    assert AR.require_one_tier({"A": a, "B": b}, allow=True) is None


def test_the_project_registry_is_consistent():
    if not AR.STATUS_FILE.exists():
        pytest.skip("no registry")
    entries = json.loads(AR.STATUS_FILE.read_text(encoding="utf-8"))["anchors"]
    present = [e for e in entries if (AR.PLAN / e["path"]).exists()]
    if len(present) < len(entries):
        pytest.skip("anchor files not on this machine (CI)")
    assert AR.check_all(entries, layers=AR.manifest_layers()) == []


def test_the_charge_is_a_whole_number_and_the_files_own(tmp_path):
    _npz(tmp_path, "a/h.npz")
    cation = tmp_path / "c" / "h.npz"
    cation.parent.mkdir()
    np.savez(cation, H_raw=np.eye(3), H_projected=np.eye(3), status="VALID", charge=1, spin=1)
    assert AR.check_entry(_entry(tmp_path, "c/h.npz", mol="P3c_x", charge=1, status="experimental"), tmp_path) == []
    assert any("the file states 1" in q for q in AR.check_entry(_entry(tmp_path, "c/h.npz", mol="P3c_x"), tmp_path))
    for bad in (True, 1.0, "1", None):
        assert any("not a whole number" in q for q in AR.check_entry(_entry(tmp_path, "a/h.npz", charge=bad), tmp_path)), bad
    without = {k: v for k, v in _entry(tmp_path, "a/h.npz").items() if k != "charge"}
    assert any("fields missing ['charge']" in q for q in AR.check_entry(without, tmp_path))


def test_a_cations_anchor_is_registered_but_not_carried_yet(tmp_path):
    cation = tmp_path / "c" / "h.npz"
    cation.parent.mkdir()
    np.savez(cation, H_raw=np.eye(3), H_projected=np.eye(3), status="VALID", charge=1, spin=1)
    layers = {"P3c_x": AR.CATION_LAYER}
    assert AR.check_entry(_entry(tmp_path, "c/h.npz", mol="P3c_x", charge=1, status="experimental"), tmp_path, layers) == []
    carried = AR.check_entry(_entry(tmp_path, "c/h.npz", mol="P3c_x", charge=1), tmp_path, layers)
    assert carried == ["c/h.npz: a cation's anchor cannot be carried yet (charge 1; TASKS 363)"]


def test_the_charge_follows_the_manifest_layer_of_the_id(tmp_path):
    _npz(tmp_path, "a/h.npz")
    layers = {"A_x": "A", "P3c_x": AR.CATION_LAYER}
    assert AR.check_entry(_entry(tmp_path, "a/h.npz"), tmp_path, layers) == []
    assert AR.check_entry(_entry(tmp_path, "a/h.npz", mol="P3c_x", charge=1, status="experimental"), tmp_path, layers) == []
    under_neutral = AR.check_entry(_entry(tmp_path, "a/h.npz", charge=1), tmp_path, layers)      # a cation under its neutral's id
    assert any("charge 1 under A_x, a row of layer A" in q for q in under_neutral)
    assert any("charge 0 under P3c_x" in q for q in AR.check_entry(_entry(tmp_path, "a/h.npz", mol="P3c_x"), tmp_path, layers))
    assert any("A_y is not a manifest id" in q for q in AR.check_entry(_entry(tmp_path, "a/h.npz", mol="A_y"), tmp_path, layers))
    missing_file = AR.check_entry(_entry(tmp_path, "a/h.npz", charge=1) | {"path": "gone.npz"}, tmp_path, layers)
    assert any("charge 1 under A_x" in q for q in missing_file) and any("file missing" in q for q in missing_file)


def test_register_refuses_a_cation_under_a_neutral_id(tmp_path):
    _npz(tmp_path, "a/h.npz")
    sf = tmp_path / "S.json"
    AR.save([], sf)
    new = dict(mol_id="A_x", name="x", charge=1, path="a/h.npz", level="CCSD(T)/cc-pVDZ", tier="DZ", kind="full", status="experimental",
               date="2026-12-01", checks="—", note="—")
    with pytest.raises(SystemExit, match="charge 1 under A_x"):
        AR.register(new, root=tmp_path, status_file=sf, layers={"A_x": "A"})
    assert AR.load(sf) == []


def test_the_manifest_reader_and_the_project_registry_against_it(tmp_path):
    manifest = tmp_path / "manifest.csv"
    manifest.write_text("id,layer,name\nA_x,A,x\nP3c_x,P3c,x\n", encoding="utf-8")
    assert AR.manifest_layers(manifest) == {"A_x": "A", "P3c_x": "P3c"}
    entries = json.loads(AR.STATUS_FILE.read_text(encoding="utf-8"))["anchors"]
    layers = AR.manifest_layers()
    assert [q for e in entries for q in AR.charge_problems(e, None, layers)] == []


def test_register_promotes_and_supersedes(tmp_path):
    _npz(tmp_path, "a/h.npz")
    _npz(tmp_path, "b/h.npz")
    sf = tmp_path / "S.json"
    AR.save([_entry(tmp_path, "a/h.npz")], sf)
    new = dict(mol_id="A_x", name="x", charge=0, path="b/h.npz", level="composite", tier="TZ", kind="composite", status="experimental", date="2026-10-08",
               checks="—", note="—")
    out = AR.register(new, promote=True, root=tmp_path, status_file=sf)
    st = {e["path"]: e["status"] for e in out}
    assert st == {"a/h.npz": "superseded", "b/h.npz": "carried"} and "superseded 2026-10-08 by b/h.npz" in out[0]["note"]
    assert AR.load(sf) == out
    with pytest.raises(SystemExit, match="already registered"):
        AR.register(new, root=tmp_path, status_file=sf)
