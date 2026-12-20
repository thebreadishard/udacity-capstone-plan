"""probes/anchor_ideal_list.py: the scope and the classes, what the pool keeps out and how it names, the order in which a class
is filled, the overflow, the plan's checks, the inputs' checks."""
from __future__ import annotations

import dataclasses
import sys
from pathlib import Path

import pytest

pytest.importorskip("rdkit")
from rdkit import Chem
from rdkit.Chem.rdMolDescriptors import CalcMolFormula

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "probes"))
import anchor_ideal_list as L

PRICES = L.Prices()
NONE: frozenset[str] = frozenset()
SIDE = "hydrocarbon with side group"


def row(mol_id: str, smiles: str, layer: str = "B", status: str = "pending", name: str = "") -> dict[str, str]:
    return {"id": mol_id, "name": name or mol_id, "smiles": smiles, "layer": layer, "status": status}


def make(mol_id: str, smiles: str, named: bool = False, **fields: str) -> L.Candidate:
    made = L.candidate(row(mol_id, smiles, **fields), PRICES)
    if made is None:
        raise ValueError(f"{smiles} is out of scope")
    return dataclasses.replace(made, named=named)


def canonical(smiles: str) -> str:
    return Chem.MolToSmiles(Chem.MolFromSmiles(smiles))


@pytest.mark.parametrize(("smiles", "kind"), [
    ("c1ccccc1", "aromatic hydrocarbon"),
    ("c1ccc(-c2ccccc2)cc1", "aromatic hydrocarbon"),
    ("Cc1ccccc1", SIDE),
    ("C1c2ccccc2-c2ccccc12", SIDE),
    ("c1ccncc1", "nitrogen in ring"),
    ("N#Cc1ccccc1", "nitrogen side group"),
    ("O=Cc1ccccc1", "carbonyl: aldehyde"),
    ("O=Cc1ccncc1", "carbonyl: aldehyde"),
    ("CC(=O)c1ccccc1", "carbonyl: ketone"),
    ("O=C1C=CC(=O)C=C1", "carbonyl: quinone"),
    ("O=C1C=CC=CC1=O", "carbonyl: quinone"),
    ("O=C1c2ccccc2C(=O)c2ccccc12", "carbonyl: quinone"),
    ("O=C1C(=O)c2cccc3cccc1c23", "carbonyl: quinone"),
    ("O=C1c2ccccc2-c2ccccc12", "carbonyl: ring ketone"),
    ("O=C1CCc2ccccc12", "carbonyl: ring ketone"),
    ("O=c1cccccc1", "carbonyl: ring ketone"),
    ("O=c1c2ccccc2oc2ccccc12", "carbonyl: other"),
    ("O=c1ccc2ccccc2o1", "carbonyl: other"),
    ("O=c1cc[nH]cc1", "carbonyl: other"),
    ("O=C1OC(=O)c2cccc3cccc1c23", "carbonyl: other"),
    ("COC(=O)c1ccccc1", "carbonyl: other"),
    ("NC(=O)c1ccccc1", "carbonyl: other"),
    ("O=C(O)C(=O)c1ccccc1", "carbonyl: other"),
    ("O=C=Nc1ccccc1", "carbonyl: other"),
    ("O=C1CC(=O)c2ccccc12", "carbonyl: ring ketone"),
    ("c1ccc2occc2c1", "oxygen in ring"),
    ("Oc1ccccc1", "oxygen side group"),
    ("c1ccc2sccc2c1", "sulfur in ring"),
    ("c1ccc2c(c1)Sc1ccccc1S2", "sulfur in ring"),
    ("Sc1ccccc1", "sulfur side group"),
    ("c1ccpcc1", "phosphorus in ring"),
    ("c1ccc2[pH]ccc2c1", "phosphorus in ring"),
    ("Pc1ccccc1", "phosphorus side group"),
    ("P#Cc1ccccc1", "phosphorus side group"),
    ("Pc1ccc2sccc2c1", "phosphorus side group"),
    ("CP(C)(=O)c1ccccc1", "phosphorus side group"),
])
def test_a_molecule_in_scope_gets_its_most_specific_class(smiles: str, kind: str) -> None:
    assert L.classify(Chem.MolFromSmiles(smiles)) == kind


@pytest.mark.parametrize("smiles", [
    "Fc1ccccc1", "Clc1ccccc1", "Brc1ccccc1", "c1ccc([SiH3])cc1",     # elements
    "C1CCCCC1", "CCO", "O=C1CCCCC1", "O=C1C=C1",                     # no aromatic ring and no quinone ring
    "O=C1CCC(=O)CC1", "O=C1CCC(=O)C1", "O=C1C=CC1=O",                # saturated or four-membered diketones are no quinones
    "c1cc[nH+]cc1", "O=[N+]([O-])c1ccccc1", "[O-][n+]1ccccc1",       # a charged atom: cation, nitro, N-oxide
    "[CH2]c1ccccc1", "[O]c1ccccc1",                                  # radicals
    "c1ccccc1.c1ccncc1",                                             # two fragments
])
def test_what_is_out_of_scope_gets_no_class(smiles: str) -> None:
    assert L.classify(Chem.MolFromSmiles(smiles)) is None


def test_the_quotas_are_six_hundred_and_the_new_entries_are_the_named_molecules() -> None:
    assert sum(L.QUOTAS.values()) == 600
    formulas = {name: CalcMolFormula(Chem.MolFromSmiles(s)) for name, s in L.NEW_ENTRIES.items()}
    expected = {"anthracene": "C14H10", "phenanthrene": "C14H10", "pyrene": "C16H10", "fluoranthene": "C16H10",
                "acenaphthylene": "C12H8", "tetracene": "C18H12", "chrysene": "C18H12", "triphenylene": "C18H12",
                "benz[a]anthracene": "C18H12", "9,10-anthraquinone": "C14H8O2", "phenalenone": "C13H8O",
                "9-cyanoanthracene": "C15H9N", "2-cyanoindene": "C10H7N", "1-cyanopyrene": "C17H9N", "1,10-phenanthroline": "C12H8N2",
                "benzo[h]quinoline": "C13H9N", "thianthrene": "C12H8S2", "p-benzoquinone": "C6H4O2",
                "phosphinine": "C5H5P", "1H-phosphole": "C4H5P", "phosphinoline": "C9H7P", "phenylphosphine": "C6H7P",
                "phenylphosphaethyne": "C7H5P", "5H-benzo[b]phosphindole": "C12H9P", "1,3,5-triphosphinine": "C3H3P3",
                "coronene": "C24H12", "corannulene": "C20H10", "perylene": "C20H12", "pentacene": "C22H14",
                "indeno[1,2,3-cd]pyrene": "C22H12", "benzo[ghi]fluoranthene": "C18H10", "pyrene-4,5-dione": "C16H8O2",
                "1,4-anthraquinone": "C14H8O2", "benzanthrone": "C17H10O", "2,3-benzotropone": "C11H8O",
                "1,3-indandione": "C9H6O2"}
    assert {name: formulas[name] for name in expected} == expected
    assert len({canonical(s) for s in L.NEW_ENTRIES.values()}) == len(L.NEW_ENTRIES)
    assert all(L.classify(Chem.MolFromSmiles(s)) in L.QUOTAS for s in L.NEW_ENTRIES.values())


def test_the_named_entries_fill_the_quinones_and_the_ring_ketones_and_every_entry_is_within_its_classs_reach() -> None:
    plan = L.ListPlan()
    entries = [make(f"NEW_{name}", smiles, layer="new") for name, smiles in L.NEW_ENTRIES.items()]
    per_class = {kind: sum(c.kind == kind for c in entries) for kind in ("carbonyl: quinone", "carbonyl: ring ketone")}
    assert per_class == {kind: L.QUOTAS[kind] for kind in per_class}
    assert sum(c.kind == "aromatic hydrocarbon" for c in entries) == 25   # the corpus's named layers hold five more
    assert [c.name for c in entries if c.functions > plan.reach(c.kind)] == []
    assert max(c.functions for c in entries if c.kind == "aromatic hydrocarbon") == 396   # coronene
    named = {c.canonical: dataclasses.replace(c, named=True) for c in entries}
    assert len(L.deep_named(named, plan, NONE)) <= plan.depth_count


def test_phosphorus_has_fifty_entries_thirty_in_the_ring_and_all_trivalent_without_another_hetero_element() -> None:
    mols = [Chem.MolFromSmiles(s) for s in L.PHOSPHORUS_ENTRIES.values()]
    assert all(a.GetTotalValence() == 3 for mol in mols for a in mol.GetAtoms() if a.GetSymbol() == "P")
    kinds = [L.classify(mol) for mol in mols]
    assert kinds.count("phosphorus in ring") == L.QUOTAS["phosphorus in ring"] == 30
    assert kinds.count("phosphorus side group") == L.QUOTAS["phosphorus side group"] == 20
    assert all(L.is_plain(Chem.MolFromSmiles(s)) for s in L.PHOSPHORUS_ENTRIES.values())
    assert all(L.PHOSPHORUS_ENTRIES[name] == L.NEW_ENTRIES[name] for name in L.PHOSPHORUS_ENTRIES)


def test_a_phosphorus_molecule_is_priced_with_sulfurs_function_counts() -> None:
    row = {"id": "N_p", "name": "phosphinine", "smiles": "c1ccpcc1", "layer": "new", "status": "not in corpus"}
    made = L.candidate(row, PRICES)
    assert made is not None and made.functions == 5 * 14 + 18 + 5 * 5
    assert made.core_hours == pytest.approx(PRICES.core_hours(11, 113, 5 * 55 + 59 + 5 * 30))


def test_every_phosphorus_entry_lies_within_the_breadth_limit_and_states_its_double_bonds() -> None:
    limit = L.ListPlan().breadth_limit
    for name, smiles in L.PHOSPHORUS_ENTRIES.items():
        made = L.candidate({"id": name, "name": name, "smiles": smiles, "layer": "new", "status": "not in corpus"}, PRICES)
        assert made is not None and made.functions <= limit, name
        mol = Chem.MolFromSmiles(smiles)
        Chem.FindPotentialStereoBonds(mol)
        assert not any(b.GetStereo() == Chem.BondStereo.STEREOANY for b in mol.GetBonds()), name


def test_the_yardsticks_rings_are_the_candidates_tools_own() -> None:
    rings = pytest.importorskip("measured_rings_candidates")
    assert {canonical(s) for s in L.YARDSTICK_RINGS} == {canonical(s) for s in rings.RINGS.values()}


def test_the_price_is_the_cc_rule_times_the_factor_plus_the_mp2_gradients() -> None:
    thiazole = Chem.AddHs(Chem.MolFromSmiles("c1cscn1"))
    atoms, functions = thiazole.GetNumAtoms(), L.AP.basis_functions("c1cscn1")
    ano = sum(L.ANO_PVQZ_FUNCTIONS[a.GetSymbol()] for a in thiazole.GetAtoms())
    assert (atoms, ano) == (8, 369)
    cc = 16 * 1.3 * L.AP.anchor_hours(atoms, functions)
    assert PRICES.core_hours(atoms, functions, ano) == pytest.approx(cc + 48 * 450.0 * 4 / 3600)
    assert PRICES.core_hours(atoms, functions, 2 * ano) == pytest.approx(cc + 48 * 450.0 * 2 ** 2.3 * 4 / 3600)


@pytest.mark.parametrize(("smiles", "plain"), [
    ("O=Cc1ccccc1", True), ("O=Cc1ccccc1C=O", True), ("Oc1ccccc1", True), ("c1ccncc1", True), ("c1ccccc1", True),
    ("O=Cc1ccncc1", False), ("Oc1cccs1", False), ("N#CC(=O)c1ccccc1", False), ("CC(=O)c1ccccc1C=O", False),
    ("O=C(O)C(=O)c1ccccc1", False),
])
def test_plain_means_one_hetero_element_and_one_kind_of_carbonyl(smiles: str, plain: bool) -> None:
    assert L.is_plain(Chem.MolFromSmiles(smiles)) is plain


@pytest.mark.parametrize(("smiles", "status", "eligible"), [
    ("Cc1ccccc1", "pending", True), ("Cc1ccccc1", "done", True), ("Cc1ccccc1", "failed", False), ("Cc1ccccc1", "moved", False),
    ("Oc1ccccn1", "done", False), ("Sc1ccccn1", "done", False), ("Oc1ccncc1", "done", False), ("Oc1cccnc1", "done", True),
    ("Oc1ccc2[nH]c3ccccc3c2c1", "done", True), ("Oc1ccc2cccnc2c1", "done", True), ("Oc1ccc2c(c1)[nH]cc2", "done", True),
    ("Oc1ccnc2ccccc12", "done", False), ("Oc1ccc2ccccc2n1", "done", False),
    ("c1ccc2c(c1)-c1ccccc1-2", "done", False), ("c1ccc2cccc-2cc1", "done", False),
])
def test_a_generated_molecule_needs_plain_rings_a_usable_row_and_no_mobile_hydrogen(smiles: str, status: str, eligible: bool) -> None:
    assert make("x", smiles, status=status).eligible is eligible


def test_an_unreadable_smiles_is_an_error() -> None:
    with pytest.raises(ValueError, match="B_bad"):
        L.candidate(row("B_bad", "c1ccccc"), PRICES)
    with pytest.raises(ValueError, match="B_empty"):
        L.candidate(row("B_empty", ""), PRICES)


def test_the_pool_keeps_the_yardsticks_rings_the_skipped_layers_and_failed_rows_out() -> None:
    rows = [row("B_furan", "o1cccc1"), row("C_benzene", "c1ccccc1", layer="C"), row("P3c_x", "c1ccncc1", layer="P3c"),
            row("C_empty", "", layer="C"), row("B_toluene", "Cc1ccccc1"), row("B_failed", "CCc1ccccc1", status="failed"),
            row("B_kept", "C=Cc1ccccc1", status="failed")]
    found = L.pool(rows, PRICES, frozenset({"B_kept"}))
    ids = {c.mol_id for c in found.values()}
    assert {"B_toluene", "B_kept"} <= ids
    assert not ids & {"B_furan", "C_benzene", "P3c_x", "B_failed"}
    assert not {canonical(s) for s in L.YARDSTICK_RINGS} & set(found)


def test_one_row_per_molecule_have_then_done_then_pending_then_new_and_a_named_layer_first() -> None:
    naphthalene = canonical("c1ccc2ccccc2c1")
    rows = [row("B_pending", "c1ccc2ccccc2c1"), row("A_done", "C1=CC=C2C=CC=CC2=C1", layer="A", status="done"),
            row("B_have", "c1ccc2ccccc2c1"), row("B_done", "c1ccc2ccccc2c1", status="done")]
    assert L.pool(rows, PRICES, NONE)[naphthalene].mol_id == "A_done"
    assert L.pool(rows[::-1], PRICES, NONE)[naphthalene].mol_id == "A_done"
    assert L.pool(rows, PRICES, frozenset({"B_have"}))[naphthalene].mol_id == "B_have"
    assert L.pool(rows[:1], PRICES, NONE)[naphthalene].mol_id == "B_pending"
    anthracene = canonical(L.NEW_ENTRIES["anthracene"])
    assert L.pool([], PRICES, NONE)[anthracene].mol_id == "NEW_anthracene"


def test_a_molecule_is_named_by_its_structure_not_by_its_row() -> None:
    benzaldehyde = canonical(L.NEW_ENTRIES["benzaldehyde"])
    found = L.pool([row("B_x", "O=Cc1ccccc1", name="benzene+CHO"), row("B_y", "O=Cc1ccc(C)cc1", name="benzene+CHO+CH3"),
                    row("A_z", "C=Cc1ccccc1", layer="A", name="styrene"), row("B_z", "C=Cc1ccccc1", status="done", name="benzene+vinyl")],
                   PRICES, NONE)
    assert (found[benzaldehyde].mol_id, found[benzaldehyde].name, found[benzaldehyde].named) == ("B_x", "benzaldehyde", True)
    assert found[canonical("O=Cc1ccc(C)cc1")].named is False
    styrene = found[canonical("C=Cc1ccccc1")]
    assert (styrene.mol_id, styrene.name, styrene.named) == ("B_z", "styrene", True)


def test_a_new_entry_out_of_scope_stops_the_run(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(L, "NEW_ENTRIES", {"fluorobenzene": "Fc1ccccc1"})
    with pytest.raises(SystemExit, match="fluorobenzene"):
        L.pool([], PRICES, NONE)


def test_scaffolds_take_turns_plain_before_mixed_then_the_cheaper() -> None:
    benzenes = [make("b1", "Cc1ccccc1"), make("b2", "Cc1ccccc1C"), make("b3", "Cc1cccc(C)c1C")]
    naphthalenes = [make("n1", "Cc1cccc2ccccc12"), make("n2", "Cc1ccc2ccccc2c1C")]
    assert [c.mol_id for c in L.take_turns(naphthalenes + benzenes, 4)] == ["b1", "n1", "b2", "n2"]
    assert len(L.take_turns(benzenes, 10)) == 3
    assert L.take_turns(benzenes, 0) == []


def test_in_a_band_the_plain_molecules_are_placed_before_any_mixed_one() -> None:
    mixed = [make("m1", "O=Cc1ccncc1"), make("m2", "O=Cc1cnccn1"), make("m3", "O=Cc1cccs1")]
    plain = [make("p1", "O=Cc1ccc2ccccc2c1"), make("p2", "O=Cc1ccccc1")]
    assert max(c.core_hours for c in mixed) < max(c.core_hours for c in plain)
    assert len({c.scaffold for c in mixed + plain}) == 5
    assert [c.mol_id for c in L.plain_first(mixed + plain, 2)] == ["p2", "p1"]
    assert [c.mol_id for c in L.plain_first(mixed + plain, 3)][:2] == ["p2", "p1"]
    assert len(L.plain_first(mixed + plain, 9)) == 5
    plan = L.ListPlan(quotas={"carbonyl: aldehyde": 2}, overflow=())
    assert {c.mol_id for c in L.fill_class(mixed + plain, 2, plan, NONE, [])} == {"p1", "p2"}


def test_a_class_is_filled_have_then_depth_then_named_then_generated_and_not_past_its_quota() -> None:
    have_one = make("B_have", "Cc1ccc(C)c(C)c1C")
    deep = make("NEW_deep", "Cc1c2ccccc2cc2ccccc12", named=True, layer="new")
    named = make("B_toluene", "Cc1ccccc1", named=True)
    generated = [make("B_xylene", "Cc1ccccc1C"), make("B_methylnaphthalene", "Cc1cccc2ccccc12"), make("B_mesitylene", "Cc1cc(C)cc(C)c1")]
    plan = L.ListPlan(quotas={SIDE: 4}, overflow=())
    chosen = L.fill_class([*generated, named, have_one, deep], 4, plan, frozenset({"B_have"}), [deep])
    assert [c.mol_id for c in chosen[:3]] == ["B_have", "NEW_deep", "B_toluene"]
    assert len(chosen) == 4
    assert chosen[3] in generated
    assert len(L.fill_class([*generated, named], 10, plan, NONE, [])) == 4
    assert [c.mol_id for c in L.fill_class([named, deep], 1, plan, NONE, [deep])] == ["NEW_deep"]


def test_what_we_have_is_kept_even_beyond_the_quota_and_nothing_else_is_added() -> None:
    members = [make("B_a", "Cc1ccccc1"), make("B_b", "Cc1ccccc1C"), make("B_c", "Cc1cccc(C)c1")]
    chosen = L.fill_class(members, 1, L.ListPlan(quotas={SIDE: 1}, overflow=()), frozenset({"B_a", "B_b"}), [])
    assert {c.mol_id for c in chosen} == {"B_a", "B_b"}


def test_a_generated_molecule_that_is_not_eligible_is_never_chosen() -> None:
    lactim, failed, para = make("B_lactim", "Oc1ccccn1"), make("B_failed", "Oc1cccnc1", status="failed"), make("B_para", "Oc1ccncc1C")
    fine = make("B_fine", "Oc1cccnc1C")
    assert (lactim.eligible, failed.eligible, para.eligible, fine.eligible) == (False, False, False, True)
    plan = L.ListPlan(quotas={"oxygen side group": 5}, overflow=())
    assert [c.mol_id for c in L.fill_class([lactim, failed, para, fine], 5, plan, NONE, [])] == ["B_fine"]


def test_the_bands_spread_the_generated_places_over_sizes_and_a_thin_bands_places_are_filled_elsewhere() -> None:
    small = [make(f"s{k}", s) for k, s in enumerate(["Cc1ccccc1", "C#Cc1ccccc1"])]
    large = [make(f"l{k}", s) for k, s in enumerate(["Cc1cccc2ccccc12", "Cc1ccc2ccccc2c1", "CCc1cccc2ccccc12", "C=Cc1cccc2ccccc12"])]
    assert max(c.functions for c in small) <= 150 < min(c.functions for c in large) <= 250
    plan = L.ListPlan(quotas={SIDE: 4}, bands=((150, 0.5), (250, 0.5)), overflow=())
    chosen = L.fill_class(small + large, 4, plan, NONE, [])
    assert (sum(c in small for c in chosen), sum(c in large for c in chosen)) == (2, 2)
    thin = L.fill_class(small[:1] + large, 4, plan, NONE, [])
    assert (len(thin), sum(c in large for c in thin)) == (4, 3)


def test_depth_is_the_cheapest_named_molecules_above_the_breadth_limit_and_counts_inside_the_quota() -> None:
    pyrene = make("G_pyrene", "c1cc2ccc3cccc4ccc(c1)c2c34", named=True, layer="G")
    tetracene = make("NEW_tetracene", "c1ccc2cc3cc4ccccc4cc3cc2c1", named=True, layer="new")
    generated = make("G_big", "Cc1c2ccccc2cc2ccccc12", layer="G")
    pentacene = make("A_big", "c1ccc2cc3cc4cc5ccccc5cc4cc3cc2c1", named=True, layer="A")
    assert 250 < pyrene.functions < tetracene.functions <= 315 < pentacene.functions <= 400
    assert 250 < generated.functions <= 315
    candidates = {c.canonical: c for c in (pyrene, tetracene, generated, pentacene)}
    no_own_limit = L.ListPlan(class_depth_limits={})
    picked = L.choose(candidates, no_own_limit, NONE)
    assert [c.mol_id for c in picked["aromatic hydrocarbon"]] == ["G_pyrene", "NEW_tetracene"]
    assert picked[SIDE] == []
    one = L.choose(candidates, L.ListPlan(depth_count=1), NONE)
    assert [c.mol_id for members in one.values() for c in members] == ["G_pyrene"]
    capped = L.choose(candidates, L.ListPlan(quotas={"aromatic hydrocarbon": 1}, overflow=()), NONE)
    assert [c.mol_id for c in capped["aromatic hydrocarbon"]] == ["G_pyrene"]
    kept = L.choose(candidates, no_own_limit, frozenset({"A_big"}))
    assert "A_big" in {c.mol_id for c in kept["aromatic hydrocarbon"]}


def test_places_a_class_cannot_fill_go_to_the_overflow_classes_in_order() -> None:
    toluenes = [make(f"B_{k}", s) for k, s in enumerate(["Cc1ccccc1", "Cc1ccccc1C", "Cc1cccc(C)c1", "Cc1ccc(C)cc1"])]
    pyridines = [make(f"N_{k}", s) for k, s in enumerate(["Cc1ccncc1", "Cc1cccnc1", "Cc1ccccn1"])]
    candidates = {c.canonical: c for c in [make("A_benzene", "c1ccccc1", named=True, layer="A"), *toluenes, *pyridines]}
    plan = L.ListPlan(quotas={"aromatic hydrocarbon": 3, "nitrogen in ring": 1, SIDE: 1}, overflow=("nitrogen in ring", SIDE))
    chosen = L.choose(candidates, plan, NONE)
    assert {kind: len(members) for kind, members in chosen.items()} == {"aromatic hydrocarbon": 1, "nitrogen in ring": 3, SIDE: 1}
    none = L.choose(candidates, dataclasses.replace(plan, overflow=()), NONE)
    assert sum(len(members) for members in none.values()) == 3


def test_a_class_with_its_own_depth_limit_reaches_further_and_no_other_class_does() -> None:
    pentacene = make("NEW_pentacene", "c1ccc2cc3cc4cc5ccccc5cc4cc3cc2c1", named=True, layer="new")
    ovalene = make("A_ovalene", "c1cc2ccc3cc4ccc5ccc6ccc7cc8ccc1c1c2c3c2c4c5c6c7c2c81", named=True, layer="A")
    quinone = make("NEW_tetracenequinone", "O=C1c2ccccc2C(=O)c2cc3ccccc3cc12", named=True, layer="new")
    assert 315 < pentacene.functions <= 400 < ovalene.functions
    assert 315 < quinone.functions <= 400
    assert quinone.kind == "carbonyl: quinone"
    candidates = {c.canonical: c for c in (pentacene, ovalene, quinone)}
    picked = L.choose(candidates, L.ListPlan(), NONE)
    assert [c.mol_id for members in picked.values() for c in members] == ["NEW_pentacene"]
    wider = L.choose(candidates, L.ListPlan(class_depth_limits={"carbonyl: quinone": 400}), NONE)
    assert [c.mol_id for members in wider.values() for c in members] == ["NEW_tetracenequinone"]


def test_the_named_molecules_the_depth_count_leaves_out_are_the_dearest_and_can_be_named() -> None:
    tetracene = make("NEW_tetracene", "c1ccc2cc3cc4ccccc4cc3cc2c1", named=True, layer="new")
    pentacene = make("NEW_pentacene", "c1ccc2cc3cc4cc5ccccc5cc4cc3cc2c1", named=True, layer="new")
    generated = make("G_big", "Cc1c2ccccc2cc2ccccc12", layer="G")
    candidates = {c.canonical: c for c in (pentacene, tetracene, generated)}
    plan = L.ListPlan(depth_count=1)
    assert [c.mol_id for c in L.deep_named(candidates, plan, NONE)] == ["NEW_tetracene", "NEW_pentacene"]
    assert [c.mol_id for members in L.choose(candidates, plan, NONE).values() for c in members] == ["NEW_tetracene"]
    assert L.deep_named(candidates, plan, frozenset({"NEW_tetracene", "NEW_pentacene"})) == []


@pytest.mark.parametrize("fields", [
    {"bands": ((200, 0.5), (150, 0.5))},
    {"bands": ((150, 0.5), (250, 0.4))},
    {"depth_limit": 250},
    {"depth_count": -1},
    {"class_depth_limits": {"aromatic hydrocarbon": 315}},
    {"class_depth_limits": {"pure PAH": 400}},
    {"quotas": {"aromatic hydrocarbon": -1}},
    {"quotas": {"pure PAH": 5}},
    {"quotas": {"aromatic hydrocarbon": 5}, "overflow": ("nitrogen in ring",)},
])
def test_a_plan_that_does_not_hold_together_is_refused(fields: dict) -> None:
    with pytest.raises(ValueError, match=r"bands must rise|depth must lie|does not know"):
        L.ListPlan(**fields)


def test_an_id_the_manifest_does_not_know_is_refused() -> None:
    registry = [{"mol_id": "A_1", "status": "carried"}, {"mol_id": "A_2", "status": "invalid"}]
    assert L.what_we_have(registry, ["B_3"], {"A_1", "B_3"}) == frozenset({"A_1", "B_3"})
    with pytest.raises(SystemExit, match="B_typo"):
        L.what_we_have(registry, ["B_typo"], {"A_1"})


def test_the_summary_and_the_table_say_what_is_chosen_and_what_is_still_to_make() -> None:
    toluene = make("A_toluene", "Cc1ccccc1", named=True, layer="A", status="done")
    picoline, methylfuran = make("B_picoline", "Cc1ccncc1"), make("B_furan+CH3", "Cc1ccco1")
    chosen = {SIDE: [toluene], "nitrogen in ring": [picoline], "oxygen in ring": [methylfuran]}
    plan = L.ListPlan(quotas={SIDE: 2, "nitrogen in ring": 1, "oxygen in ring": 1}, overflow=(), class_depth_limits={})
    lines = L.summary(chosen, plan, frozenset({"A_toluene"}), 9)
    assert "By size, to make: up to 150: 2, up to 200: 0, up to 250: 0, up to 315: 0" in lines
    pentacene = make("NEW_pentacene", "c1ccc2cc3cc4cc5ccccc5cc4cc3cc2c1", named=True, layer="new")
    chosen = {"aromatic hydrocarbon": [pentacene], **chosen}
    plan = L.ListPlan(quotas={"aromatic hydrocarbon": 1, SIDE: 2, "nitrogen in ring": 1, "oxygen in ring": 1}, overflow=())
    lines = L.summary(chosen, plan, frozenset({"A_toluene"}), 9)
    assert lines[3].startswith(f"| {SIDE} | 2 | 1 | 1 | 1 | 0 | 0 | 0 | 1 | 0 |")
    assert any(line.startswith("Chosen 4 of 5; we have or are making 1 in scope (9 more are not listed") for line in lines)
    assert any(line.startswith("Substituted relatives of a yardstick ring") and ": 1 —" in line for line in lines)
    assert any(line.startswith("Depth (up to 315, aromatic hydrocarbon up to 400; 40 places") for line in lines)
    assert "By size, to make: up to 150: 2, up to 200: 0, up to 250: 0, up to 315: 0, up to 400: 1" in lines
    text = L.table(chosen, frozenset({"A_toluene"})).splitlines()
    assert text[2].split("\t")[-3:] == ["named", "", "have or making"]
    assert text[3].split("\t")[:2] == ["nitrogen in ring", "B_picoline"]
    assert text[4].endswith("\tpending")


def test_main_writes_the_list_and_the_report(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    manifest, registry, making = tmp_path / "manifest.csv", tmp_path / "registry.json", tmp_path / "making.txt"
    manifest.write_text("id,layer,name,smiles,status\nA_1,A,toluene,Cc1ccccc1,done\nB_2,B,benzene+F,Fc1ccccc1,done\n"
                        "B_3,B,pyridine+CH3,Cc1ccncc1,pending\n", encoding="utf-8")
    registry.write_text('{"anchors": [{"mol_id": "A_1", "status": "carried"}, {"mol_id": "B_2", "status": "carried"}]}', encoding="utf-8")
    making.write_text("B_3\n", encoding="utf-8")
    monkeypatch.setattr(L.AP, "MANIFEST", manifest)
    monkeypatch.setattr(L, "REGISTRY", registry)
    assert L.main([str(tmp_path / "out"), "--making", str(making)]) == 0
    listed = (tmp_path / "out" / "ideal_list.tsv").read_text(encoding="utf-8")
    assert "A_1\ttoluene" in listed
    assert "B_3\tpyridine+CH3" in listed
    assert "B_2" not in listed
    assert "we have or are making 2 in scope (1 more are not listed" in capsys.readouterr().out
    assert not list((tmp_path / "out").glob("*.tmp"))
