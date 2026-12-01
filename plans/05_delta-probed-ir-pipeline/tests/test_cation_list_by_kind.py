"""probes/cation_list_by_kind.py: the rule on small made-up corpora, and the approved list of 1 Dec 2026 held to the rule."""
import csv
import math
import sys
from collections import Counter
from pathlib import Path

import pytest

PLAN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLAN / "probes"))
import cation_list_by_kind as CL  # noqa: E402  the probes folder is put on the path just above

APPROVED = PLAN / "modules" / "05_support_predictor" / "out" / "anchor_plan" / "cation_list_2026-12-01" / "cation_list.csv"
# hours = functions / 100 and GB = functions / 20: benzene (102 functions) 1.0 h and 5.1 GB, coronene (384) 3.8 h and 19.2 GB
MODELS = CL.CostModels(wall=(math.log(36.0), 1.0), peak=(math.log(0.05), 1.0), runs=27, largest_functions=260)
FURANS = ["c1ccoc1", "Cc1ccco1", "Cc1ccc(C)o1", "CCc1ccco1", "c1ccc2occc2c1", "Cc1cc2ccccc2o1", "c1ccc2c(c1)oc1ccccc12"]


def atoms_of(smiles: str) -> int:
    return CL.Chem.AddHs(CL.Chem.MolFromSmiles(smiles)).GetNumAtoms()


def corpus(neutrals: dict[str, str], cations: dict[str, str] | None = None, layer: str = "A") -> dict[str, dict]:
    """A manifest: neutral rows {sha: smiles} in one layer, and cation rows {sha: status} in the cation layer."""
    rows = {f"{layer}_{sha}": {"layer": layer, "smiles": s, "name": f"m{sha}", "n_atoms": str(atoms_of(s)), "status": "done"}
            for sha, s in neutrals.items()}
    rows.update({f"P3c_{sha}": {"layer": "P3c", "smiles": neutrals.get(sha, "c1ccccc1"), "name": f"c{sha}", "n_atoms": "12", "status": status}
                 for sha, status in (cations or {}).items()})
    return rows


def furan_corpus() -> dict[str, dict]:
    return corpus({f"f{k}": s for k, s in enumerate(FURANS)})


def test_kind_of_follows_the_list_of_600_and_its_scope():
    assert CL.kind_of("c1ccccc1") == "aromatic hydrocarbon"
    assert CL.kind_of("Cc1ccccc1") == "hydrocarbon with side group"
    assert CL.kind_of("c1ccoc1") == "oxygen in ring"
    assert CL.kind_of("c1ccsc1") == "sulfur in ring"
    assert CL.kind_of("Fc1ccccc1") is None                  # a halogen: outside the scope of 25 Nov
    assert CL.kind_of("CCO") is None                        # in scope, in no kind: not aromatic
    with pytest.raises(ValueError, match="unreadable"):
        CL.kind_of("not a molecule")


def test_survey_sorts_rows_into_done_candidates_and_out_of_scope():
    manifest = corpus({"a": "c1ccccc1", "b": "c1ccc2ccccc2c1", "c": "c1ccoc1", "d": "Fc1ccccc1", "e": "Clc1ccccc1", "u": "c1ccsc1"},
                      cations={"a": "done", "c": "pending", "d": "pending", "e": "done"})
    manifest.update(corpus({"q": "c1ccncc1"}, layer="C"))   # the QM9 layer is never a parent
    computed = {i for i in manifest if not i.endswith("_u")}
    found = CL.survey(manifest, computed, MODELS)
    assert found.neutrals == Counter({"aromatic hydrocarbon": 2, "oxygen in ring": 1})     # thiophene 'u' is not computed
    assert found.done == Counter({"aromatic hydrocarbon": 1})
    assert found.out_of_scope_pending == 1                  # fluorobenzene's pending cation; chlorobenzene's is done
    assert {k: [c.cation_id for c in v] for k, v in found.candidates.items()} == {"aromatic hydrocarbon": ["P3c_b"], "oxygen in ring": ["P3c_c"]}
    naphthalene, furan = found.candidates["aromatic hydrocarbon"][0], found.candidates["oxygen in ring"][0]
    assert (naphthalene.parent_id, naphthalene.n_atoms, naphthalene.functions, naphthalene.in_manifest) == ("A_b", 18, 166, False)
    assert naphthalene.hours == pytest.approx(1.66) and naphthalene.peak_gb == pytest.approx(8.3)
    assert furan.in_manifest is True


@pytest.mark.parametrize(("have", "want", "picked"), [(7, 3, [0, 3, 6]), (7, 7, list(range(7))), (7, 9, list(range(7))), (7, 1, [0]),
                                                       (7, 0, []), (7, -2, []), (10, 4, [0, 3, 6, 9]), (0, 3, [])])
def test_spread_takes_evenly_from_the_smallest_to_the_largest(have, want, picked):
    ordered = list(range(have))
    assert CL.spread(ordered, want) == [ordered[k] for k in picked]


def test_choose_fills_a_kind_to_the_count_less_what_is_done_spread_over_the_sizes():
    manifest = furan_corpus()
    manifest.update(corpus({"f1": FURANS[1]}, cations={"f1": "done"}))      # one furan's cation exists
    found = CL.survey(manifest, set(manifest), MODELS)
    chosen = CL.choose(found, CL.Rule(per_kind=4))
    assert [c.cation_id for c in chosen] == ["P3c_f0", "P3c_f3", "P3c_f6"]  # 4 less 1 done, of six candidates ordered by size
    assert [c.cation_id for c in CL.choose(found, CL.Rule(per_kind=1))] == []
    assert len(CL.choose(found, CL.Rule(per_kind=30))) == 6


def test_choose_holds_the_caps_and_widens_them_for_pure_aromatic_hydrocarbons():
    coronene, methylcoronene = "c1cc2ccc3ccc4ccc5ccc6ccc1c1c2c3c4c5c61", "Cc1cc2ccc3ccc4ccc5ccc6ccc1c1c2c3c4c5c61"
    manifest = corpus({"p": "c1ccccc1", "c": coronene, "m": methylcoronene, "t": "Cc1ccccc1"})
    found = CL.survey(manifest, set(manifest), MODELS)
    assert CL.kind_of(coronene) == "aromatic hydrocarbon" and atoms_of(coronene) == 36
    assert [c.cation_id for c in CL.choose(found, CL.Rule())] == ["P3c_p", "P3c_c", "P3c_t"]         # kinds in name order
    assert [c.cation_id for c in CL.choose(found, CL.Rule(pah_max_atoms=30))] == ["P3c_p", "P3c_t"]  # 36 atoms
    assert [c.cation_id for c in CL.choose(found, CL.Rule(pah_cap_gb=16.0))] == ["P3c_p", "P3c_t"]   # 19.2 GB
    assert [c.cation_id for c in CL.choose(found, CL.Rule(max_atoms=40, cap_gb=30.0, pah_cap_gb=32.0))] == ["P3c_p", "P3c_c", "P3c_t", "P3c_m"]
    assert [c.cation_id for c in CL.choose(found, CL.Rule(cap_gb=5.0))] == ["P3c_p", "P3c_c"]        # toluene needs 5.85 GB


@pytest.mark.parametrize("bad", [{"per_kind": 0}, {"max_atoms": 0}, {"cap_gb": 0.0}, {"pah_max_atoms": 20}, {"pah_cap_gb": 8.0}])
def test_a_rule_that_cannot_be_meant_is_refused(bad):
    with pytest.raises(ValueError, match=r"caps|positive"):
        CL.Rule(**bad)


def test_cost_models_refuse_a_fit_on_two_runs(monkeypatch, tmp_path):
    monkeypatch.setattr(CL.cp, "cation_runs", lambda _log: {"A_a": (5.0, 3600.0), "A_b": (8.0, 6000.0)})
    with pytest.raises(ValueError, match="at least three"):
        CL.cost_models(tmp_path / "log", corpus({"a": "c1ccccc1", "b": "c1ccc2ccccc2c1"}))


def test_the_csv_and_the_report_say_what_was_chosen():
    found = CL.survey(furan_corpus(), {f"A_f{k}" for k in range(7)}, MODELS)
    chosen = CL.choose(found, CL.Rule(per_kind=3))
    rows = list(csv.DictReader(CL.csv_text(chosen).splitlines()))
    assert tuple(rows[0]) == CL.COLUMNS
    assert [(r["order"], r["id"], r["parent_id"], r["kind"], r["charge"], r["multiplicity"], r["in_manifest"]) for r in rows] == [
        ("1", "P3c_f0", "A_f0", "oxygen in ring", "1", "2", "no"), ("2", "P3c_f3", "A_f3", "oxygen in ring", "1", "2", "no"),
        ("3", "P3c_f6", "A_f6", "oxygen in ring", "1", "2", "no")]
    assert (rows[0]["n_atoms"], rows[0]["functions_631gs"], rows[0]["laptop_hours"], rows[0]["peak_gb"]) == ("9", "83", "0.8", "4.2")
    text = CL.report(found, chosen, CL.Rule(per_kind=3), MODELS)
    assert "**3 cations**, 9–21 atoms" in text
    assert "| oxygen in ring | 7 | 0 | 7 | 3 |" in text
    assert "0 cations of the list are larger" in text
    assert "**0 cations**." in CL.report(found, [], CL.Rule(per_kind=3), MODELS)


def test_a_list_is_a_record_and_is_not_written_over(tmp_path):
    target = tmp_path / CL.LIST_NAME
    CL.write_new(target, "first\n")
    with pytest.raises(FileExistsError, match="record"):
        CL.write_new(target, "second\n")
    assert target.read_text(encoding="utf-8") == "first\n"
    with pytest.raises(SystemExit) as refusal:              # main refuses the folder before it reads the corpus
        CL.main(["--out-dir", str(tmp_path)])
    assert refusal.value.code == 2
    with pytest.raises(SystemExit) as refusal:
        CL.main(["--out-dir", str(tmp_path / "new"), "--pah-max-atoms", "10"])
    assert refusal.value.code == 2 and not (tmp_path / "new").exists()


def test_the_approved_list_of_1_december_keeps_its_rule():
    with APPROVED.open(encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    rule = CL.Rule()
    assert len(rows) == 252 and len({r["id"] for r in rows}) == 252
    assert [r["order"] for r in rows] == [str(k) for k in range(1, 253)]
    assert all(r["id"] == "P3c_" + r["parent_id"].split("_", 1)[1] and (r["charge"], r["multiplicity"]) == ("1", "2") for r in rows)
    assert all(CL.kind_of(r["parent_smiles"]) == r["kind"] for r in rows)       # in scope, and in the kind it is listed under
    for r in rows:
        max_atoms, cap_gb = rule.caps(r["kind"])
        assert int(r["n_atoms"]) <= max_atoms and float(r["peak_gb"]) <= cap_gb, r["id"]
    per_kind = Counter(r["kind"] for r in rows)
    assert max(per_kind.values()) <= rule.per_kind
    assert per_kind["oxygen in ring"] == per_kind["sulfur in ring"] == 30      # the two kinds the cation layer did not hold
