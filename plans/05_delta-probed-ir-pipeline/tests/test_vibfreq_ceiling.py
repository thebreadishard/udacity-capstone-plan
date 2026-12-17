"""probes/vibfreq_ceiling.py on made-up modes and a made-up table: the kinds follow the rule at and beside its limits, a
label the ring cannot carry and a cell that is no number are refused, the damaged label is repaired through the real reader,
each correction recovers the relation it models without seeing the left-out molecule, the statistics are those of the errors,
rings whose counts do not fit a planar molecule are refused, and the real dataset, when present, gives 38, 70 and 24 modes."""
import json
import sys
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pytest

PLAN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLAN / "probes"))
import vibfreq_ceiling as V  # noqa: E402  probes are scripts, found through the path set above

LABELS = frozenset({"A1", "A2", "B1", "B2"})
PLAIN = V.Ring("x", "plain", 4, LABELS, frozenset({"A2", "B1"}))
MIXED = V.Ring("y", "mixed", 4, LABELS, frozenset({"A2"}), mixed_label="B1", mixed_below_cm1=1000.0)
HEADER = "Molecule\tMode\tExpFreq_New\tCCSD(T)-F12c_Freqs\tSymmetry\tMode_Description\n"
DATASET = PLAN / "modules" / "05_support_predictor" / "data" / "external_vibfreq1295" / "VIBFREQ1295_Data.tab"
LAWS = {"offset": lambda w: w - 12.0, "scale": lambda w: 0.97 * w, "affine": lambda w: 5.0 + 0.98 * w}


def modes_of(molecule: str, kind: str, pairs: list[tuple[float, float]]) -> list[V.Mode]:
    return [V.Mode(molecule, kind, measured, harmonic) for harmonic, measured in pairs]


def write_table(path: Path, name: str, cells: list[tuple[str, str]], first: float = 500.0) -> None:
    """A table of one ring: (symmetry cell as it stands in the file, experimental value as text) per mode."""
    rows = "".join(f"{name}\t{i + 1}\t{value}\t{first + 10.0 + 100.0 * i}\t{label}\tbend\n" for i, (label, value) in enumerate(cells))
    path.write_bytes((HEADER + rows).encode("latin-1"))


@pytest.mark.parametrize(("ring", "label", "measured", "kind"), [
    (PLAIN, "A1", 3050.0, "X-H stretch"), (PLAIN, "B1", 3050.0, "X-H stretch"), (PLAIN, "B1", 1500.0, "out of plane"),
    (PLAIN, "A1", 700.0, "other in plane"), (PLAIN, "A1", 2300.0, "other in plane"), (PLAIN, "A1", 2300.1, "X-H stretch"),
    (MIXED, "B1", 745.0, "out of plane"), (MIXED, "B1", 1557.0, "other in plane"), (MIXED, "B1", 1000.0, "other in plane"),
    (MIXED, "B1", 999.9, "out of plane"), (MIXED, "A2", 1200.0, "out of plane"), (MIXED, "B2", 745.0, "other in plane"),
])
def test_the_kind_follows_the_rule(ring: V.Ring, label: str, measured: float, kind: str) -> None:
    assert V.kind_of(ring, label, measured) == kind


def test_a_label_the_ring_cannot_carry_is_refused() -> None:
    with pytest.raises(SystemExit, match="symmetry label 'B3' is not one of"):
        V.kind_of(PLAIN, "B3", 700.0)


@pytest.mark.parametrize("settings", [
    {"mixed_label": "B1"}, {"mixed_below_cm1": 1000.0}, {"mixed_label": "E", "mixed_below_cm1": 1000.0},
])
def test_a_ring_with_half_a_mixed_rule_or_a_foreign_label_is_refused_when_built(settings: dict) -> None:
    with pytest.raises(ValueError, match=r"mixed label|not among"):
        V.Ring("z", "z", 4, LABELS, frozenset({"A2"}), **settings)
    with pytest.raises(ValueError, match="not among"):
        V.Ring("z", "z", 4, LABELS, frozenset({"E"}))


def test_the_damaged_label_is_repaired_through_the_reader(tmp_path: Path) -> None:
    ring = V.Ring("o", "oxazole-like", 4, V.CS, frozenset({"A''"}))
    table = tmp_path / "data.tab"
    # the dataset's own damage: a quoted cell that ends in backslash-quote swallows the tab and the next column
    damaged = '"A\\""\t"Ring Torsion"'
    rows = "".join(f'o\t{i + 1}\t{500 + 100 * i}\t{510 + 100 * i}\t"A\'"\t"bend"\n' for i in range(5))
    table.write_bytes((HEADER + rows + f"o\t6\t450\t455\t{damaged}\n").encode("latin-1"))
    modes = V.read_modes(table, (ring,))
    assert [m.kind for m in modes] == ["other in plane"] * 5 + ["out of plane"]
    assert (modes[-1].measured, modes[-1].harmonic) == (450.0, 455.0)
    assert V.symmetry_label("A' ") == "A'"


@pytest.mark.parametrize("model", sorted(LAWS))
def test_a_correction_recovers_the_relation_it_models(model: str) -> None:
    law: Callable[[float], float] = LAWS[model]
    modes = [m for name in ("a", "b", "c") for m in modes_of(name, "other in plane", [(w, law(w)) for w in (600.0, 900.0, 1400.0)])]
    errors = V.errors_by_molecule(modes, "other in plane", model, leave_out=True)
    assert sorted(errors) == ["a", "b", "c"]
    assert max(np.abs(e).max() for e in errors.values()) < 1e-9


@pytest.mark.parametrize("model", sorted(LAWS))
def test_the_fit_never_sees_the_left_out_molecule(model: str) -> None:
    law = LAWS[model]
    kept = modes_of("a", "out of plane", [(w, law(w)) for w in (600.0, 900.0)]) + modes_of("b", "out of plane", [(700.0, law(700.0))])
    odd = modes_of("c", "out of plane", [(750.0, law(750.0) + 40.0)])
    errors = V.errors_by_molecule(kept + odd, "out of plane", model, leave_out=True)
    assert errors["c"].tolist() == pytest.approx([-40.0])     # the law of a and b, untouched by c's own shift
    together = V.errors_by_molecule(kept + odd, "out of plane", model, leave_out=False)
    assert abs(together["c"][0]) < 40.0                        # fitted on all, c pulls the fit towards itself


def test_no_correction_leaves_the_shift_and_an_unknown_model_is_refused() -> None:
    modes = modes_of("a", "out of plane", [(700.0, 690.0)]) + modes_of("b", "out of plane", [(800.0, 795.0)])
    errors = V.errors_by_molecule(modes, "out of plane", "none", leave_out=True)
    assert (errors["a"].tolist(), errors["b"].tolist()) == ([10.0], [5.0])
    with pytest.raises(ValueError, match="unknown model"):
        V.errors_by_molecule(modes, "out of plane", "cubic", leave_out=True)
    with pytest.raises(SystemExit, match="needs two"):
        V.errors_by_molecule(modes[:1], "out of plane", "offset", leave_out=True)


def test_the_summary_is_that_of_the_errors() -> None:
    left_out = {"a": np.array([1.0, -3.0]), "b": np.array([4.0, 2.0, -2.0])}
    s = V.summary(left_out, {"a": np.array([1.0, -1.0]), "b": np.array([2.0, 0.0, 0.0])})
    assert (s["modes"], s["molecules"], s["within"]) == (5, 2, 3)          # 1, 2 and 2 are within 2.0: the limit counts
    assert s["mae"] == pytest.approx(12.0 / 5.0)
    assert s["median_abs"] == 2.0
    assert s["mae_trimmed"] == pytest.approx(8.0 / 4.0)                    # one of five dropped: the 4
    assert s["mae_in_sample"] == pytest.approx(4.0 / 5.0)
    assert s["bias"] == pytest.approx(2.0 / 5.0)
    assert s["rmse"] == pytest.approx(np.sqrt(34.0 / 5.0))
    assert s["q95_abs"] == pytest.approx(np.quantile([1.0, 2.0, 2.0, 3.0, 4.0], 0.95))
    assert s["molecule_bias_sd"] == pytest.approx(np.std([-1.0, 4.0 / 3.0], ddof=1))
    assert s["per_molecule"]["a"] == {"modes": 2, "bias": -1.0, "mae": 2.0}


def test_a_planar_ring_is_read(tmp_path: Path) -> None:
    table = tmp_path / "data.tab"
    write_table(table, "x", [("A1", "500"), ("A1", "600"), ("A1", "700"), ("A1", "800"), ("A1", "900"), ("B1", "1000.5")])
    modes = V.read_modes(table, (PLAIN,))
    assert [m.kind for m in modes].count("out of plane") == 1
    assert (modes[0].measured, modes[0].harmonic) == (500.0, 510.0)


def test_the_mixed_label_is_split_by_wavenumber_in_the_reader(tmp_path: Path) -> None:
    table = tmp_path / "data.tab"
    write_table(table, "y", [("A1", "500"), ("B1", "745"), ("A1", "700"), ("B1", "1557"), ("A1", "900"), ("B2", "1000")])
    assert [m.kind for m in V.read_modes(table, (MIXED,))].count("out of plane") == 1


@pytest.mark.parametrize(("cells", "message"), [
    ([("A1", "500")] * 4 + [("B1", "600")] * 2, "2 out-of-plane modes by the labels, a planar molecule has 1"),
    ([("A1", "500")] * 4 + [("B1", "600")], "5 rows, 3N - 6 is 6"),
    ([("A1", "500")] * 5 + [("B1", "nan")], "mode 6: ExpFreq_New is 'nan', not a number"),
    ([("A1", "500")] * 5 + [("B1", "NA")], "mode 6: ExpFreq_New is 'NA', not a number"),
    ([("A1", "500")] * 5 + [("E", "600")], "symmetry label 'E'"),
])
def test_a_table_that_does_not_fit_is_refused(tmp_path: Path, cells: list[tuple[str, str]], message: str) -> None:
    table = tmp_path / "data.tab"
    write_table(table, "x", cells)
    with pytest.raises(SystemExit, match=message):
        V.read_modes(table, (PLAIN,))


def test_a_mode_listed_twice_is_refused(tmp_path: Path) -> None:
    table = tmp_path / "data.tab"
    row = "x\t1\t500\t510\tA1\tbend\n"
    table.write_bytes((HEADER + row * 5 + "x\t2\t600\t610\tB1\tbend\n").encode("latin-1"))
    with pytest.raises(SystemExit, match="a mode is listed twice"):
        V.read_modes(table, (PLAIN,))


def test_main_refuses_a_wrong_call() -> None:
    with pytest.raises(SystemExit, match="<out prefix>"):
        V.main(["only one"])


@pytest.mark.skipif(not DATASET.is_file(), reason="the downloaded dataset is not in this checkout")
def test_the_real_dataset_gives_the_pinned_counts_and_both_files(tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    prefix = tmp_path / "ceiling_2026.11"                # a dot in the prefix must not cut the name
    assert V.main([str(DATASET), str(prefix)]) == 0
    record = json.loads((tmp_path / "ceiling_2026.11.json").read_text(encoding="utf-8"))
    assert record["modes_per_kind"] == {"out of plane": 38, "other in plane": 70, "X-H stretch": 24}
    assert record["whole_number_values"] == 46
    assert record["mixed_label_rings"] == ["furan"]
    assert record["all"]["X-H stretch"]["scale"]["mae"] == pytest.approx(10.9, abs=0.05)
    assert record["without_mixed_label_rings"]["out of plane"]["none"]["modes"] == 32
    assert len(record["source_sha256"]) == 64
    assert (tmp_path / "ceiling_2026.11.md").read_text(encoding="utf-8") + "\n" == capsys.readouterr().out
