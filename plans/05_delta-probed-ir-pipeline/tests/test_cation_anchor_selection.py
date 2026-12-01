"""The cation-anchor proposal: sizes, the symmetry rule, the price's scaling, the choice per kind, and the pool's exclusions."""
from __future__ import annotations

import csv
import io
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "probes"))
import cation_anchor_selection as S

RULE = S.Rule()


@pytest.mark.parametrize(("smiles", "atoms", "functions"), [("c1ccccc1", 12, 114), ("c1ccncc1", 11, 109), ("c1ccsc1", 9, 94), ("Cc1ccco1", 12, 114)])
def test_sizes_count_hydrogens_and_ccpvdz_functions(smiles: str, atoms: int, functions: int) -> None:
    assert S.sizes(smiles) == (atoms, functions)


def test_an_element_without_a_function_count_is_refused() -> None:
    with pytest.raises(ValueError, match="no cc-pVDZ function count"):
        S.sizes("Fc1ccccc1")


def test_an_unreadable_smiles_is_refused() -> None:
    with pytest.raises(ValueError, match="not a readable SMILES"):
        S.sizes("c1ccc")


@pytest.mark.parametrize(("smiles", "symmetric"), [
    ("c1ccccc1", True),                                   # benzene, D6h
    ("c1ccc2c(c1)c1ccccc1c1ccccc21", True),               # triphenylene, D3h
    ("Cc1cc(C)cc(C)c1", True),                            # mesitylene
    ("CC(C)(C)c1ccccc1", True),                           # tert-butyl: left out with them, the safe side
    ("c1ccc2ccccc2c1", False),                            # naphthalene, D2h: twofold only
    ("c1ccncc1", False),
    ("Cc1ccccc1", False),
    ("c1ccc2cc3ccccc3cc2c1", False),                      # anthracene
])
def test_threefold_or_higher_symmetry_of_the_skeleton(smiles: str, symmetric: bool) -> None:
    assert S.threefold_or_higher(smiles) is symmetric


def test_a_skeleton_with_too_many_automorphisms_counts_as_symmetric(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(S, "MAX_MATCHES", 2)
    assert S.threefold_or_higher("c1ccc2ccccc2c1") is True


@pytest.mark.parametrize(("permutation", "order"), [((0, 1, 2), 1), ((1, 0, 2), 2), ((1, 2, 0), 3), ((1, 0, 3, 4, 2), 6)])
def test_the_order_of_a_permutation(permutation: tuple[int, ...], order: int) -> None:
    assert S._order(permutation) == order


def test_the_reference_molecule_costs_its_measured_gradient_times_its_count() -> None:
    benzene = S.Cation("k", "benzene", "c1ccccc1", "x", 12, 114)
    row = benzene.priced(RULE)
    assert row["gradients"] == 72
    assert row["hours_python"] == round(72 * 7017 / 3600)
    assert row["hours_c"] == round(72 * 7017 / 3600 / 14)


def test_the_price_follows_the_power_law() -> None:
    twice = S.Cation("k", "n", "s", "x", 12, 228).priced(RULE)["hours_python"]
    assert twice == pytest.approx(2 ** 7 * 72 * 7017 / 3600, rel=1e-3)


@pytest.mark.parametrize("bad", [dict(per_kind=0), dict(reference_seconds=0.0), dict(exponent=-1.0), dict(c_factor=0.0)])
def test_a_rule_is_checked_when_built(bad: dict[str, float]) -> None:
    with pytest.raises(ValueError, match="selection rule"):
        S.Rule(**bad)


def cation(kind: str, name: str, functions: int, atoms: int = 10) -> S.Cation:
    return S.Cation(kind, name, name, "src", atoms, functions)


def test_the_cheapest_of_every_kind_are_chosen_and_ties_repeat() -> None:
    cations = [cation("a", "a3", 130), cation("a", "a1", 100), cation("a", "a2", 100, atoms=9), cation("b", "b1", 300), cation("a", "a4", 140)]
    chosen = S.choose(cations, S.Rule(per_kind=3))
    assert [c.name for c in chosen] == ["a2", "a1", "a3", "b1"]
    assert S.choose(list(reversed(cations)), S.Rule(per_kind=3)) == chosen


def test_the_pool_keeps_one_per_molecule_and_counts_what_it_leaves_out() -> None:
    entries = [("P3c_1", "pyridine", "c1ccncc1"), ("L_2", "pyridine again", "n1ccccc1"), ("L_3", "benzene", "c1ccccc1"),
               ("L_4", "fluorobenzene", "Fc1ccccc1"), ("L_5", "naphthalene", "c1ccc2ccccc2c1")]
    kept, out = S.pool(entries)
    assert [(c.name, c.source) for c in kept] == [("pyridine", "P3c_1"), ("naphthalene", "L_5")]
    assert out == {"outside the list of 600's scope": 1, "threefold or higher symmetry (Jahn–Teller)": 1, "the same molecule twice": 1}
    assert kept[0].kind == "nitrogen in ring"
    assert kept[1].kind == "aromatic hydrocarbon"


def test_done_cations_come_with_their_neutrals_smiles_and_an_orphan_is_refused() -> None:
    manifest = {
        "A_aa": dict(layer="A", status="done", smiles="c1ccncc1", name="pyridine"),
        "P3c_aa": dict(layer="P3c", status="done", smiles="", name=""),
        "A_bb": dict(layer="A", status="done", smiles="c1ccoc1", name="furan"),
        "P3c_bb": dict(layer="P3c", status="pending", smiles="", name=""),
    }
    assert S.done_cations(manifest) == [("P3c_aa", "pyridine", "c1ccncc1")]
    manifest["P3c_cc"] = dict(layer="P3c", status="done", smiles="", name="")
    with pytest.raises(ValueError, match="P3c_cc is done and has no neutral row"):
        S.done_cations(manifest)


def test_the_list_file_and_the_written_table(tmp_path: Path) -> None:
    listed = tmp_path / "cation_list.csv"
    listed.write_text('id,name,parent_smiles\nP3c_1,"dibenz[a,h]anthracene",c1ccc2c(c1)ccc1cc3c(ccc4ccccc43)cc12\n', encoding="utf-8")
    assert S.listed_cations(listed) == [("P3c_1", "dibenz[a,h]anthracene", "c1ccc2c(c1)ccc1cc3c(ccc4ccccc43)cc12")]
    chosen = [cation("a", "a, with a comma", 114, atoms=12)]
    rows = list(csv.DictReader(io.StringIO(S.csv_text(chosen, RULE))))
    assert tuple(rows[0]) == S.COLUMNS
    assert rows[0]["name"] == "a, with a comma"
    assert rows[0]["hours_python"] == "140"
    text = S.report(chosen, 5, {"reason": 2}, RULE)
    assert "1 cations, the 3 with the fewest" in text
    assert "2 reason" in text
    assert "| a | a, with a comma | 12 | 114 | 72 | 140 | 10 |" in text


def test_an_existing_selection_is_never_overwritten(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (tmp_path / S.REPORT_NAME).write_text("kept", encoding="utf-8")
    with pytest.raises(SystemExit):
        S.main(["--list-csv", str(tmp_path / "none.csv"), "--out-dir", str(tmp_path)])
    assert "already holds a selection" in capsys.readouterr().err
    assert (tmp_path / S.REPORT_NAME).read_text(encoding="utf-8") == "kept"
