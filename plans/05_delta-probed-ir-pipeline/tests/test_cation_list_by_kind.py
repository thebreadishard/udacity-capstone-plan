"""probes/cation_list_by_kind.py: the rule on small made-up corpora, and the approved list of 1 Dec 2026 held to the rule."""
import csv
import hashlib
import math
import sys
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

import pytest

PLAN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLAN / "probes"))
import cation_list_by_kind as CL  # noqa: E402  the probes folder is put on the path just above

APPROVED = PLAN / "modules" / "05_support_predictor" / "out" / "anchor_plan" / "cation_list_2026-12-01c" / "cation_list.csv"
APPROVED_SHA256 = "96a2ada1a094224aebfcc1d009dc31efa451e9f0edcfdaefff68432f89fc077d"
APPROVED_ROWS = 253
# hours = functions / 100; fitted GB = functions / 16, and measured peaks up to 1.25 times the fit:
# furan (83 functions) 0.83 h, 5.19 GB fitted, 6.48 with the margin; coronene (384) 24.0 GB fitted, 30.0 with the margin
MODELS = CL.CostModels(wall=(math.log(36.0), 1.0), peak=(math.log(1 / 16), 1.0), runs=27, largest_functions=260, peak_margin=1.25,
                       wall_ratio_range=(0.05, 9.0))
FURANS = ["c1ccoc1", "Cc1ccco1", "Cc1ccc(C)o1", "CCc1ccco1", "c1ccc2occc2c1", "Cc1cc2ccccc2o1", "c1ccc2c(c1)oc1ccccc12"]
CORONENE, METHYLCORONENE = "c1cc2ccc3ccc4ccc5ccc6ccc1c1c2c3c4c5c61", "Cc1cc2ccc3ccc4ccc5ccc6ccc1c1c2c3c4c5c61"
NITROBENZENE, AZULENE, HYDROXYPYRIDINE = "O=[N+]([O-])c1ccccc1", "c1ccc2cccc2cc1", "Oc1ccccn1"
MINOR_FORMS = ("Oc1cccs1", "Oc1ccc[nH]1", "Oc1ccoc1", "Sc1ccco1", "Sc1cc2ccccc2s1", "C=C(O)c1ccccn1")


def atoms_of(smiles: str) -> int:
    return CL.Chem.AddHs(CL.Chem.MolFromSmiles(smiles)).GetNumAtoms()


def neutral(layer: str, sha: str, smiles: str, status: str = "done") -> dict[str, dict]:
    return {f"{layer}_{sha}": {"id": f"{layer}_{sha}", "layer": layer, "smiles": smiles, "name": f"m{sha}", "n_atoms": str(atoms_of(smiles)),
                               "status": status, "note": ""}}


def cation(sha: str, smiles: str, status: str, parent: str | None = None) -> dict[str, dict]:
    note = f"pool3 cation; parent {parent}; charge 1 mult 2" if parent else ""
    return {f"P3c_{sha}": {"id": f"P3c_{sha}", "layer": "P3c", "smiles": smiles, "name": f"c{sha}", "n_atoms": "12", "status": status,
                           "note": note}}


def corpus(neutrals: dict[str, str], cations: dict[str, str] | None = None, layer: str = "A") -> dict[str, dict]:
    """A manifest: neutral rows {sha: smiles} in one layer, and cation rows {sha: status} in the cation layer."""
    rows: dict[str, dict] = {}
    for sha, smiles in neutrals.items():
        rows.update(neutral(layer, sha, smiles))
    for sha, status in (cations or {}).items():
        rows.update(cation(sha, neutrals[sha], status))
    return rows


def furan_corpus() -> dict[str, dict]:
    return corpus({f"f{k}": s for k, s in enumerate(FURANS)})


def shard_hessian(corpus_dir: Path, molecule_id: str) -> None:
    """An empty file where a fetched shard keeps a molecule's ωB97X Hessian."""
    folder = corpus_dir / "shards_a" / "lane" / molecule_id
    folder.mkdir(parents=True)
    (folder / "hessian_wb97x.npz").write_bytes(b"")


def ids(chosen: list) -> list[str]:
    return [c.cation_id for c in chosen]


def test_kind_of_follows_the_list_of_600():
    assert CL.kind_of("c1ccccc1") == "aromatic hydrocarbon"
    assert CL.kind_of("Cc1ccccc1") == "hydrocarbon with side group"
    assert CL.kind_of("c1ccoc1") == "oxygen in ring"
    assert CL.kind_of("c1ccsc1") == "sulfur in ring"
    assert CL.kind_of("c1ccc2[pH]ccc2c1") == "phosphorus in ring"
    assert all(CL.kind_of(s) is None for s in ("Fc1ccccc1", NITROBENZENE, "CCO", AZULENE, HYDROXYPYRIDINE, *MINOR_FORMS))


def test_what_the_rule_leaves_out_is_named_by_its_reason():
    assert CL.left_out("c1ccccc1") is None
    assert CL.left_out("Fc1ccccc1") == CL.OTHER_ELEMENT
    assert CL.left_out(NITROBENZENE) == CL.CHARGED_NOTATION          # C, H, N, O only, and still out: as on the list of 600
    assert CL.left_out("CCO") == CL.NO_KIND
    assert CL.left_out(AZULENE) == CL.STRUCTURE                      # a seven- and a five-membered ring
    assert CL.left_out(HYDROXYPYRIDINE) == CL.STRUCTURE              # the minor form of 2-pyridone
    assert all(CL.left_out(s) == CL.MINOR_FORM for s in MINOR_FORMS)     # they exist mainly as their keto forms
    assert CL.left_out("Oc1ccccc1") is None and CL.left_out("Oc1ccc2occc2c1") is None   # a phenol is no minor form
    assert all(CL.left_out(s) is None for s in ("OC(=O)c1ccccc1", "COC=Cc1ccccc1", "OCC=Cc1ccccc1", "SC=Cc1ccccc1"))
    # an acid, an enol ether and an allyl alcohol are no enols; the ene-thiol stays by choice
    assert CL.left_out("[CH2]c1ccccc1") == CL.CHARGED_NOTATION and CL.left_out("c1ccccc1.c1ccoc1") == CL.CHARGED_NOTATION
    with pytest.raises(ValueError, match="unreadable"):
        CL.left_out("not a molecule")


def test_survey_sorts_molecules_into_done_candidates_and_left_out():
    manifest = corpus({"a": "c1ccccc1", "b": "c1ccc2ccccc2c1", "c": "c1ccoc1", "d": "Fc1ccccc1", "e": "Clc1ccccc1", "n": NITROBENZENE,
                       "u": "c1ccsc1"}, cations={"a": "done", "c": "pending", "d": "pending", "e": "done", "n": "pending"})
    manifest.update(corpus({"q": "c1ccncc1"}, layer="C"))             # the QM9 layer is never a parent
    computed = {i for i in manifest if not i.endswith("_u")}
    found = CL.survey(manifest, computed, MODELS)
    assert found.neutrals == Counter({"aromatic hydrocarbon": 2, "oxygen in ring": 1})     # thiophene 'u' is not computed
    assert found.done == Counter({"aromatic hydrocarbon": 1})
    assert +found.left_out_pending == Counter({CL.OTHER_ELEMENT: 1, CL.CHARGED_NOTATION: 1})
    assert +found.left_out_done == Counter({CL.OTHER_ELEMENT: 1})
    assert {k: ids(v) for k, v in found.candidates.items()} == {"aromatic hydrocarbon": ["P3c_b"], "oxygen in ring": ["P3c_c"]}
    naphthalene, furan = found.candidates["aromatic hydrocarbon"][0], found.candidates["oxygen in ring"][0]
    assert (naphthalene.parent_id, naphthalene.n_atoms, naphthalene.functions, naphthalene.in_manifest) == ("A_b", 18, 166, False)
    assert naphthalene.hours == pytest.approx(1.66)
    assert (naphthalene.peak_gb_fit, naphthalene.peak_gb) == (pytest.approx(10.375), pytest.approx(12.96875))
    assert furan.in_manifest is True and furan.extrapolated is False


def test_a_molecule_under_two_neutral_ids_is_one_molecule():
    manifest = {**neutral("A", "x", "c1ccoc1"), **neutral("B", "x", "c1ccoc1"), **cation("x", "c1ccoc1", "done", parent="B_x"),
                **neutral("A", "y", "Cc1ccco1"), **neutral("B", "y", "Cc1ccco1"),
                **neutral("A", "z", "c1ccsc1", status="pending"), **neutral("B", "z", "c1ccsc1")}
    found = CL.survey(manifest, {"A_x", "B_x", "A_y", "B_y", "B_z"}, MODELS)
    assert found.neutrals == Counter({"oxygen in ring": 2, "sulfur in ring": 1})
    assert found.done == Counter({"oxygen in ring": 1})               # one cation, not one per neutral row
    assert [(c.cation_id, c.parent_id) for c in found.candidates["oxygen in ring"]] == [("P3c_y", "A_y")]   # the smaller id
    assert [(c.cation_id, c.parent_id) for c in found.candidates["sulfur in ring"]] == [("P3c_z", "B_z")]   # the computed row
    assert CL.parents(manifest, {"A_x", "B_x"}, {"x": "B_x"})["x"] == ("B_x", True)     # the row the cation's note names
    assert CL.parents(manifest, {"A_x"}, {"x": "B_x"})["x"] == ("A_x", True)            # unless that row is not computed
    assert CL.parents(manifest, set(), {})["y"] == ("A_y", False)
    with pytest.raises(ValueError, match="share a hash"):
        CL.survey({**neutral("A", "w", "c1ccoc1"), **neutral("B", "w", "c1ccsc1")}, {"A_w"}, MODELS)


def test_statuses_the_builder_does_not_know_are_refused_or_skipped():
    with pytest.raises(ValueError, match="status 'failed'"):
        CL.survey({**neutral("A", "a", "c1ccoc1"), **cation("a", "c1ccoc1", "failed")}, {"A_a"}, MODELS)
    unusable = {**neutral("A", "a", "c1ccoc1", status="failed"), **neutral("A", "b", "c1ccsc1", status="moved")}
    assert not CL.survey(unusable, {"A_a", "A_b"}, MODELS).candidates    # a failed or moved row is no parent, whatever lies in a shard


@pytest.mark.parametrize(("have", "want", "picked"), [(7, 3, [0, 3, 6]), (7, 7, list(range(7))), (7, 9, list(range(7))), (7, 1, [0]),
                                                       (7, 0, []), (7, -2, []), (10, 4, [0, 3, 6, 9]), (0, 3, [])])
def test_spread_takes_evenly_from_the_smallest_to_the_largest(have, want, picked):
    ordered = list(range(have))
    assert CL.spread(ordered, want) == [ordered[k] for k in picked]


def test_choose_fills_a_kind_to_the_count_less_what_is_done_spread_over_the_sizes():
    manifest = furan_corpus()
    manifest.update(cation("f1", FURANS[1], "done"))                     # one furan's cation exists
    found = CL.survey(manifest, set(manifest), MODELS)
    # six candidates; dibenzofuran f6 (211 functions, 13.2 GB fitted, 16.5 with the margin) is over the 16 GB cap. The five
    # that fit, by size: f0, then f2 and f3 (equal size, the id decides), f4, f5. 4 less 1 done = 3 of them: positions 0, 2, 4
    assert ids(CL.choose(found, CL.Rule(per_kind=4))) == ["P3c_f0", "P3c_f3", "P3c_f5"]
    assert ids(CL.choose(found, CL.Rule(per_kind=1))) == []
    assert ids(CL.choose(found, CL.Rule(per_kind=30))) == ["P3c_f0", "P3c_f2", "P3c_f3", "P3c_f4", "P3c_f5"]
    assert len(CL.choose(found, CL.Rule(per_kind=30, cap_gb=17.0))) == 6


def test_choose_holds_the_caps_against_the_peak_with_its_margin_and_widens_them_for_pure_aromatic_hydrocarbons():
    manifest = corpus({"p": "c1ccccc1", "c": CORONENE, "m": METHYLCORONENE, "t": "Cc1ccccc1"})
    found = CL.survey(manifest, set(manifest), MODELS)
    assert CL.kind_of(CORONENE) == "aromatic hydrocarbon" and atoms_of(CORONENE) == 36
    assert ids(CL.choose(found, CL.Rule())) == ["P3c_p", "P3c_c", "P3c_t"]                       # kinds in name order
    assert ids(CL.choose(found, CL.Rule(pah_max_atoms=30))) == ["P3c_p", "P3c_t"]                # coronene has 36 atoms
    assert ids(CL.choose(found, CL.Rule(pah_cap_gb=26.0))) == ["P3c_p", "P3c_t"]                 # 24.0 GB fitted, 30.0 with the margin
    assert ids(CL.choose(found, CL.Rule(max_atoms=40, cap_gb=32.0, pah_cap_gb=32.0))) == ["P3c_p", "P3c_c", "P3c_t", "P3c_m"]
    assert ids(CL.choose(found, CL.Rule(cap_gb=9.0))) == ["P3c_p", "P3c_c"]                      # toluene: 7.56 GB fitted, 9.45 with it
    no_margin = CL.survey(manifest, set(manifest), CL.dataclasses.replace(MODELS, peak_margin=1.0))
    assert ids(CL.choose(no_margin, CL.Rule(pah_cap_gb=26.0))) == ["P3c_p", "P3c_c", "P3c_t"]


def test_a_list_that_names_a_cation_twice_is_refused():
    one = CL.survey(corpus({"a": "c1ccoc1"}), {"A_a"}, MODELS).candidates["oxygen in ring"][0]
    twice = CL.Survey(Counter(), Counter(), {"oxygen in ring": [one], "sulfur in ring": [one]}, Counter(), Counter())
    with pytest.raises(RuntimeError, match="twice"):
        CL.choose(twice, CL.Rule())


@pytest.mark.parametrize("bad", [{"per_kind": 0}, {"max_atoms": 0}, {"cap_gb": 0.0}, {"cap_gb": float("nan")}, {"pah_cap_gb": float("inf")},
                                 {"pah_max_atoms": 20}, {"pah_cap_gb": 8.0}, {"per_kind": 2.5}])
def test_a_rule_that_cannot_be_meant_is_refused(bad):
    with pytest.raises(ValueError, match=r"caps|positive|whole"):
        CL.Rule(**bad)


def test_cost_models_fit_the_runs_and_say_how_far_they_lie_from_the_fit(monkeypatch, tmp_path):
    manifest = corpus({"a": "c1ccoc1", "b": "c1ccccc1", "c": "c1ccc2ccccc2c1"})      # 83, 102 and 166 functions
    exact = {"A_a": (83 / 16, 36.0 * 83), "A_b": (102 / 16, 36.0 * 102), "A_c": (166 / 16, 36.0 * 166)}
    monkeypatch.setattr(CL.cp, "cation_runs", lambda _log: exact)
    models = CL.cost_models(tmp_path / "log", manifest)
    assert models.wall == pytest.approx((math.log(36.0), 1.0)) and models.peak == pytest.approx((math.log(1 / 16), 1.0))
    assert (models.runs, models.largest_functions) == (3, 166)
    assert models.peak_margin == pytest.approx(1.0) and models.wall_ratio_range == pytest.approx((1.0, 1.0))
    monkeypatch.setattr(CL.cp, "cation_runs", lambda _log: {**exact, "A_b": (2 * 102 / 16, 36.0 * 102)})
    assert CL.cost_models(tmp_path / "log", manifest).peak_margin > 1.2             # one run's peak far above the others' law
    monkeypatch.setattr(CL.cp, "cation_runs", lambda _log: {"A_a": exact["A_a"], "A_b": exact["A_b"]})
    with pytest.raises(ValueError, match="at least three"):
        CL.cost_models(tmp_path / "log", manifest)
    monkeypatch.setattr(CL.cp, "cation_runs", lambda _log: {**exact, "A_gone": (5.0, 3600.0)})
    with pytest.raises(ValueError, match="does not hold"):
        CL.cost_models(tmp_path / "log", manifest)


def test_phosphorus_has_a_basis_count():
    assert CL.ap.basis_functions("c1ccc2[pH]ccc2c1", CL.ap.BASIS_FUNCTIONS_631GS) == 8 * 15 + 19 + 7 * 2


def test_the_csv_and_the_report_say_what_was_chosen():
    small_runs = CL.dataclasses.replace(MODELS, largest_functions=100)
    found = CL.survey({**furan_corpus(), **neutral("B", "h", "Fc1ccccc1"), **cation("h", "Fc1ccccc1", "pending")},
                      {f"A_f{k}" for k in range(7)} | {"B_h"}, small_runs)
    chosen = CL.choose(found, CL.Rule(per_kind=3))
    rows = list(csv.DictReader(CL.csv_text(chosen).splitlines()))
    assert tuple(rows[0]) == CL.COLUMNS
    assert [(r["order"], r["id"], r["parent_id"], r["kind"], r["charge"], r["multiplicity"], r["in_manifest"], r["extrapolated"])
            for r in rows] == [("1", "P3c_f0", "A_f0", "oxygen in ring", "1", "2", "no", "no"),
                               ("2", "P3c_f2", "A_f2", "oxygen in ring", "1", "2", "no", "yes"),
                               ("3", "P3c_f5", "A_f5", "oxygen in ring", "1", "2", "no", "yes")]
    # the six that fit the cap (dibenzofuran does not), three of them: positions 0, 2.5 and 5 — the half rounds to the even 2
    assert (rows[0]["n_atoms"], rows[0]["functions_631gs"], rows[0]["laptop_hours"], rows[0]["peak_gb_fit"],
            rows[0]["peak_gb_with_margin"]) == ("9", "83", "0.8", "5.2", "6.5")
    text = CL.report(found, chosen, CL.Rule(per_kind=3), small_runs)
    assert "**3 cations**, 9–18 atoms" in text
    assert "| oxygen in ring | 7 | 0 | 7 | 3 |" in text
    assert "2 cations of the list are larger" in text
    assert "up to 1.25 times above the fit" in text and "between 0.05 and 9.00 times the fit" in text
    assert f"- {CL.OTHER_ELEMENT}: 1 / 0" in text and f"- {CL.CHARGED_NOTATION}: 0 / 0" in text
    assert "**0 cations**." in CL.report(found, [], CL.Rule(per_kind=3), small_runs)


def test_a_list_is_a_record_and_is_never_written_over(tmp_path):
    first, second = tmp_path / CL.LIST_NAME, tmp_path / CL.REPORT_NAME
    CL.publish({first: "list\n", second: "report\n"})
    assert (first.read_text(encoding="utf-8"), second.read_text(encoding="utf-8")) == ("list\n", "report\n")
    assert sorted(p.name for p in tmp_path.iterdir()) == [CL.LIST_NAME, CL.REPORT_NAME]      # no temp file left
    with pytest.raises(FileExistsError, match="record"):
        CL.publish({first: "again\n", tmp_path / "other.md": "x\n"})
    assert first.read_text(encoding="utf-8") == "list\n" and not (tmp_path / "other.md").exists()


def test_a_corpus_folder_without_its_data_is_refused(tmp_path):
    (tmp_path / "shards_a").mkdir()                                   # a shard folder without a Hessian is no data either
    with pytest.raises(FileNotFoundError, match="no shard Hessian"):
        CL.computed_neutrals(furan_corpus(), tmp_path)
    shard_hessian(tmp_path, "A_new")
    computed, note = CL.computed_neutrals(furan_corpus(), tmp_path)
    assert computed == {f"A_f{k}" for k in range(7)} | {"A_new"}
    assert "7 rows the manifest marks done and 1 more" in note
    shard_hessian(tmp_path / "merged", "A_f0")                        # every shard Hessian already marked done: still data
    merged = {**furan_corpus(), **cation("f0", FURANS[0], "done")}
    assert "7 rows the manifest marks done and 0 more" in CL.computed_neutrals(merged, tmp_path / "merged")[1]


def test_main_writes_the_list_once_and_takes_the_rule_from_its_options(tmp_path, monkeypatch, capsys):
    manifest = tmp_path / "manifest.csv"
    with manifest.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=["id", "layer", "smiles", "name", "n_atoms", "status", "note"])
        writer.writeheader()
        writer.writerows({"id": i, **row} for i, row in furan_corpus().items())
    shard_hessian(tmp_path / "corpus", "A_elsewhere")
    monkeypatch.setattr(CL.cp, "Sources", lambda: SimpleNamespace(manifest=manifest, corpus=tmp_path / "corpus", cation_log=tmp_path / "log"))
    monkeypatch.setattr(CL.cp, "cation_runs", lambda _log: {f"A_f{k}": (n / 16, 36.0 * n) for k, n in ((0, 83), (1, 102), (4, 136))})
    out = tmp_path / "list"
    assert CL.main(["--out-dir", str(out), "--per-kind", "2"]) == 0
    with (out / CL.LIST_NAME).open(encoding="utf-8", newline="") as fh:
        assert [r["id"] for r in csv.DictReader(fh)] == ["P3c_f0", "P3c_f6"]         # the smallest and the largest of seven
    assert "Rule: 2 cations per kind" in (out / CL.REPORT_NAME).read_text(encoding="utf-8")
    assert "2 cations" in capsys.readouterr().out
    for argv in (["--out-dir", str(out)], ["--out-dir", str(tmp_path / "new"), "--pah-max-atoms", "10"],
                 ["--out-dir", str(tmp_path / "new"), "--cap-gb", "nan"]):
        with pytest.raises(SystemExit) as refusal:
            CL.main(argv)
        assert refusal.value.code == 2
    assert not (tmp_path / "new").exists()


def test_the_approved_list_of_1_december_is_unchanged_and_keeps_its_rule():
    assert hashlib.sha256(APPROVED.read_bytes().replace(b"\r\n", b"\n")).hexdigest() == APPROVED_SHA256
    with APPROVED.open(encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    rule = CL.Rule()
    assert len(rows) == APPROVED_ROWS == len({r["id"] for r in rows}) == len({CL.Chem.CanonSmiles(r["parent_smiles"]) for r in rows})
    assert [r["order"] for r in rows] == [str(k) for k in range(1, len(rows) + 1)]
    assert all(r["id"] == "P3c_" + r["parent_id"].split("_", 1)[1] and (r["charge"], r["multiplicity"]) == ("1", "2") for r in rows)
    assert all(CL.kind_of(r["parent_smiles"]) == r["kind"] for r in rows)       # a possible parent, in the kind it is listed under
    for r in rows:
        max_atoms, cap_gb = rule.caps(r["kind"])
        assert int(r["n_atoms"]) == atoms_of(r["parent_smiles"]) <= max_atoms, r["id"]
        assert float(r["peak_gb_fit"]) <= float(r["peak_gb_with_margin"]) <= cap_gb, r["id"]
        assert int(r["functions_631gs"]) == CL.ap.basis_functions(r["parent_smiles"], CL.ap.BASIS_FUNCTIONS_631GS), r["id"]
    per_kind = Counter(r["kind"] for r in rows)
    assert max(per_kind.values()) <= rule.per_kind
    assert per_kind["oxygen in ring"] == per_kind["sulfur in ring"] == 30      # the two kinds the cation layer did not hold


def test_a_run_far_from_the_others_is_set_aside_and_named(monkeypatch, tmp_path):
    sizes = {"a": "c1ccoc1", "b": "c1ccccc1", "c": "c1ccc2ccccc2c1", "d": "Cc1ccccc1", "e": "c1ccc2occc2c1", "f": "c1ccc2c(c1)oc1ccccc12"}
    manifest = corpus(sizes)
    functions = {i: CL.ap.basis_functions(row["smiles"], CL.ap.BASIS_FUNCTIONS_631GS) for i, row in manifest.items()}
    runs = {i: (n / 16, 36.0 * n) for i, n in functions.items()}
    runs["A_f"] = (runs["A_f"][0], runs["A_f"][1] / 20)                # the largest run was resumed: a twentieth of its time
    monkeypatch.setattr(CL.cp, "cation_runs", lambda _log: runs)
    models = CL.cost_models(tmp_path / "log", manifest)
    assert models.set_aside == ("A_f",) and models.runs == 5
    assert models.largest_functions == functions["A_c"]                # naphthalene, 166: the run set aside does not bound the fit
    assert models.wall == pytest.approx((math.log(36.0), 1.0)) and models.wall_ratio_range == pytest.approx((1.0, 1.0))
    monkeypatch.setattr(CL.cp, "cation_runs", lambda _log: {"A_a": (5.0, 1.0), "A_b": (6.0, 5e6), "A_c": (7.0, 3.0)})
    with pytest.raises(ValueError, match="no fit"):
        CL.cost_models(tmp_path / "log", manifest)


def test_a_cation_row_is_never_lost_from_the_counts():
    done_before_its_parent = {**neutral("A", "a", "c1ccoc1", status="pending"), **cation("a", "c1ccoc1", "done")}
    found = CL.survey(done_before_its_parent, set(), MODELS)
    assert found.done == Counter({"oxygen in ring": 1}) and not found.neutrals and not found.candidates
    with pytest.raises(ValueError, match="no usable neutral row"):
        CL.survey({**neutral("A", "a", "c1ccoc1", status="moved"), **cation("a", "c1ccoc1", "pending")}, {"A_a"}, MODELS)


def test_an_extrapolated_cation_near_its_cap_stays_and_is_marked():
    manifest = corpus({"p": "c1ccccc1", "c": CORONENE})
    found = CL.survey(manifest, set(manifest), MODELS)
    marks = {c.cation_id: (c.extrapolated, c.near_cap) for c in CL.choose(found, CL.Rule())}
    assert marks == {"P3c_p": (False, False), "P3c_c": (True, True)}      # coronene: 384 functions, 30.0 GB of a 32 GB cap
    wide = {c.cation_id: c.near_cap for c in CL.choose(found, CL.Rule(pah_cap_gb=40.0))}
    assert wide == {"P3c_p": False, "P3c_c": False}                       # 30.0 GB is under nine tenths of 40
    text = CL.report(found, CL.choose(found, CL.Rule()), CL.Rule(), CL.dataclasses.replace(MODELS, set_aside=("P3c_x", "P3c_y")), "Computed: 2.")
    assert "**1 cations are extrapolations above 90% of their memory cap**" in text
    assert "Set aside as no measurement of one calculation's time (more than 3 times from the fit of all runs): P3c_x, P3c_y." in text
    assert "\nComputed: 2.\n" in text
    assert "| carbonyl: quinone | 0 | 0 | 0 | 0 | 0 |" in text and "| phosphorus in ring | 0 | 0 | 0 | 0 | 0 |" in text
    assert [r["near_cap"] for r in csv.DictReader(CL.csv_text(CL.choose(found, CL.Rule())).splitlines())] == ["no", "yes"]


def test_one_molecule_under_two_hashes_is_refused():
    manifest = {**neutral("A", "a", "c1ccoc1"), **neutral("B", "b", "o1cccc1")}       # furan written twice
    with pytest.raises(RuntimeError, match="molecule twice"):
        CL.choose(CL.survey(manifest, {"A_a", "B_b"}, MODELS), CL.Rule())


def test_a_list_whose_report_cannot_be_written_leaves_nothing(tmp_path, monkeypatch):
    real_link, calls = CL.os.link, []

    def second_fails(src, dst):
        calls.append(dst)
        if len(calls) == 2:
            raise OSError("no hard links here")
        real_link(src, dst)

    monkeypatch.setattr(CL.os, "link", second_fails)
    with pytest.raises(OSError, match="no hard links"):
        CL.publish({tmp_path / CL.LIST_NAME: "list\n", tmp_path / CL.REPORT_NAME: "report\n"})
    assert list(tmp_path.iterdir()) == []                                 # the folder can be used again
