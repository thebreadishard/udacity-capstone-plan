"""probes/list_rehearsal_read.py on synthetic records with the regime's edge cases. The expected numbers are worked out by
hand in the tests' comments, not taken from the script: the standard error over copies and over the random arm's draws,
the least-squares power law and its count, a curve that flattens, falls by almost nothing or does not fall, a cell read by
its worst kind, a hole that needs its error and its ten molecules, the list against the random arm around two standard
errors, and every refusal — records outside the schema, repeated, on different molecules, or missing for an arm or a set."""
import json
import math
import sys
from pathlib import Path

import pytest

PLAN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLAN / "probes"))
import list_rehearsal_read as R  # noqa: E402

LINES = R.Lines()
SIZES = {"L100": 100, "L200": 200, "L300": 300, "L600": 533}
THIRD = (-0.1, 0.0, 0.1)            # three copies around a mean: standard deviation 0.1, standard error 0.1/√3


def record(arm: str, kind: str, error_cm: float, **given: object) -> dict:
    """One molecule's record whose rms error of that kind is `error_cm` over four modes."""
    base = dict(arm=arm, copy=0, draw=0, set="test", molecule="T_1", cell="", kind=kind, sq_sum=4 * error_cm ** 2, n_modes=4)
    return {**base, **given}


def flat(error: float) -> dict[str, float]:
    return dict.fromkeys(R.KINDS, error)


def on_test(arm: str, errors: dict[str, float], shifts: tuple[float, ...] = (0.0, 0.0, 0.0), draw: int = 0) -> list[dict]:
    """An arm's test-set records on the one molecule T_1: per kind the given error, shifted per copy."""
    return [record(arm, kind, error + shift, copy=c, draw=draw) for kind, error in errors.items() for c, shift in enumerate(shifts)]


def cell(name: str, errors: dict[str, float], molecules: int, copies: int = 3) -> list[dict]:
    """A cell's records for arm L600: `molecules` molecules, each with the given error per kind, in every copy."""
    return [record("L600", kind, error, set="cells", cell=name, molecule=f"{name}_{m}", copy=c)
            for kind, error in errors.items() for m in range(molecules) for c in range(copies)]


def whole(l600: dict[str, float] | None = None, cells: list[dict] | None = None) -> list[dict]:
    """Four list arms falling 4.0, 3.0, 2.6 to 2.1 cm⁻¹ on every kind unless L600 is given, with one quiet cell."""
    arms = {"L100": flat(4.0), "L200": flat(3.0), "L300": flat(2.6), "L600": l600 or flat(2.1)}
    return [*(r for arm, errors in arms.items() for r in on_test(arm, errors)),
            *(cells if cells is not None else cell("quiet", flat(1.0), 12))]


def kinds(records: list[dict], arm: str) -> dict:
    return R.kind_errors(R.trained_copies(records, arm, "test"), arm)


def test_the_error_is_the_rms_over_modes_then_the_mean_over_copies_with_its_standard_error() -> None:
    # copy 0: molecules at 1 and 3 cm⁻¹, four modes each → √((4·1 + 4·9)/8) = √5; copies 1 and 2 at 2.0 and 2.5
    others = [record("L600", k, 1.0, copy=c, molecule=m) for k in R.KINDS if k != "CH-oop" for c in range(3) for m in ("a", "b")]
    records = [record("L600", "CH-oop", 1.0, molecule="a"), record("L600", "CH-oop", 3.0, molecule="b"),
               *(record("L600", "CH-oop", e, copy=c, molecule=m) for c, e in ((1, 2.0), (2, 2.5)) for m in ("a", "b")), *others]
    values = [math.sqrt(5.0), 2.0, 2.5]
    mean = sum(values) / 3
    found = kinds(records, "L600")["CH-oop"]
    assert found["cm"] == pytest.approx(mean)
    assert found["standard_error"] == pytest.approx(math.sqrt(sum((v - mean) ** 2 for v in values) / 2 / 3))
    assert found["values"] == 3
    assert kinds(on_test("L600", flat(2.0), THIRD), "L600")["other"]["standard_error"] == pytest.approx(0.1 / math.sqrt(3))


def test_the_random_arms_standard_error_is_over_its_draws_not_its_copies() -> None:
    # draw means 2, 3 and 4 with no spread between the copies of a draw: mean 3, standard error 1/√3 (pooled: 0.289)
    records = [r for draw, error in enumerate((2.0, 3.0, 4.0)) for r in on_test("R", flat(error), draw=draw)]
    found = kinds(records, "R")["ring-ip"]
    assert found == {"cm": pytest.approx(3.0), "standard_error": pytest.approx(1 / math.sqrt(3)), "values": 3}
    uneven = [*records, *on_test("R", flat(3.0), (0.0, 0.0), draw=3)]
    with pytest.raises(SystemExit, match="different numbers of copies"):
        kinds(uneven, "R")


def test_a_molecule_without_modes_of_a_kind_adds_nothing_and_a_copy_without_the_kind_is_refused() -> None:
    quiet = [record("L600", k, 0.0 if k == "other" else 2.0, molecule="none", sq_sum=0.0 if k == "other" else 16.0,
                    n_modes=0 if k == "other" else 4) for k in R.KINDS]
    assert kinds([*on_test("L600", flat(2.0), (0.0,)), *quiet], "L600")["other"]["cm"] == pytest.approx(2.0)
    with pytest.raises(SystemExit, match="holds no other mode"):
        kinds(quiet, "L600")


def test_a_kind_exactly_on_the_line_is_within_and_just_above_is_not() -> None:
    on = R.read(whole({**flat(1.5), "CH-oop": 2.0}), SIZES, LINES)
    above = R.read(whole({**flat(1.5), "CH-oop": 2.001}), SIZES, LINES)
    assert on["within_line"]["CH-oop"] is True
    assert above["within_line"]["CH-oop"] is False
    assert on["forecast"]["CH-oop"] == {"forecast": None, "why": "the line is met at the largest count"}


def test_the_forecast_is_the_least_squares_power_law() -> None:
    # ln n = 4.60517, 5.29832, 5.99146; ln e = 2.07944, 1.38629, 0.91629: slope −0.80624/0.96091 = −0.83904,
    # ln count = 5.29832 + (0.69315 − 1.46067)/(−0.83904) = 6.21308 → 499 (the two end points alone would give 522)
    found = R.count_at_line([100, 200, 400], [8.0, 4.0, 2.5], LINES)
    assert found["forecast"] == 499
    assert found["exponent"] == pytest.approx(-0.83904, abs=1e-5)
    # two arms: slope ln(2.1/2.6)/ln(533/300) = −0.37160, ln count = ln 533 + ln(2/2.1)/slope = 6.40982 → 608
    assert R.count_at_line([300, 533], [2.6, 2.1], LINES)["forecast"] == 608


@pytest.mark.parametrize(("sizes", "errors", "why"), [
    ([100, 200, 300], [4.0, 4.0, 3.0], "does not fall"), ([100, 200, 300], [4.0, 3.0, 3.5], "does not fall"),
    ([100, 200, 300], [4.0, 3.0, 0.0], "the line is met"), ([100, 200, 300], [1e-9, 1e-10, 2.5], "does not fall"),
    ([100, 200, 300], [3.02, 3.01, 3.0], "beyond 10 times"), ([100, 200, 300], [3.0000002, 3.0000001, 3.0], "beyond 10 times"),
    ([300, 533], [2.1000001, 2.1], "beyond 10 times"), ([100, 200, 300, 533], [5.0, 2.6, 2.3, 2.2], "flattens"),
    ([100, 200, 300], [100.0, 3.0, 2.9], "flattens"), ([100, 200, 300], [float("nan"), 3.0, 2.5], "not a finite number"),
    ([100, 200, 300], [float("inf"), 3.0, 2.5], "not a finite number"),
    # a forecast that rounds to the largest count, and a fall of one unit in the last place (equal logarithms)
    ([300, 533], [2.6, 2.0005], "flattens"), ([100, 200, 400], [8.0, 4.0, 2.0000001], "flattens"),
    ([300, 533], [math.nextafter(1000.0, 2000.0), 1000.0], "beyond 10 times"),
])
def test_no_forecast_from_a_curve_that_cannot_carry_one(sizes: list[int], errors: list[float], why: str) -> None:
    found = R.count_at_line(sizes, errors, LINES)
    assert found["forecast"] is None
    assert why in found["why"]


def test_a_cell_is_read_by_its_worst_kind_and_a_hole_needs_its_error_and_its_ten_molecules() -> None:
    # pooled over all modes "mixed" would read √((4·81 + 60·1)/64) = 2.45; its CH stretches are at 9 cm⁻¹
    mixed = [record("L600", "CH-stretch", 9.0, set="cells", cell="mixed", molecule=f"x{m}", copy=c) for m in range(10) for c in range(2)]
    mixed += [record("L600", "other", 1.0, set="cells", cell="mixed", molecule=f"x{m}", copy=c, sq_sum=60.0, n_modes=60)
              for m in range(10) for c in range(2)]
    records = [*mixed, *cell("few", flat(9.0), 9, 2), *cell("edge", flat(4.0), 30, 2), *cell("ten", flat(4.5), 10, 2)]
    found = R.cell_errors(R.trained_copies(records, "L600", "cells"), LINES)
    assert {name: v["hole"] for name, v in found.items()} == {"mixed": True, "few": False, "edge": False, "ten": True}
    assert (found["mixed"]["worst_kind"], found["mixed"]["cm"]) == ("CH-stretch", pytest.approx(9.0))
    assert found["mixed"]["kinds_cm"] == {"CH-stretch": pytest.approx(9.0), "other": pytest.approx(1.0)}
    assert (found["few"]["molecules"], found["edge"]["cm"]) == (9, pytest.approx(4.0))


def test_a_cells_error_is_the_mean_over_copies_and_its_molecules_are_those_that_carry_the_worst_kind() -> None:
    # ten molecules, CH stretches at 9 (copy 0) and 7 (copy 1) on one of them only: mean 8, resting on 1 molecule → no hole
    lone = [record("L600", "CH-stretch", (9.0, 7.0)[c] if m == 0 else 0.0, set="cells", cell="lone", molecule=f"l{m}", copy=c,
                   n_modes=4 if m == 0 else 0) for m in range(10) for c in range(2)]
    lone += [record("L600", "other", 1.0, set="cells", cell="lone", molecule=f"l{m}", copy=c) for m in range(10) for c in range(2)]
    found = R.cell_errors(R.trained_copies(lone, "L600", "cells"), LINES)["lone"]
    assert (found["worst_kind"], found["cm"], found["molecules"], found["hole"]) == ("CH-stretch", pytest.approx(8.0), 1, False)
    empty = [record("L600", "other", 0.0, set="cells", cell="void", molecule="v", n_modes=0)]
    with pytest.raises(SystemExit, match="cell void holds no mode of any kind"):
        R.cell_errors(R.trained_copies(empty, "L600", "cells"), LINES)


@pytest.mark.parametrize(("random_mean", "verdict"), [
    # L600 2.0 ± 0.1/√3 and R ± 0.1/√3 over three draws: the difference's error is 0.08165, two of them 0.1633
    (2.16, "no difference"), (2.17, "the list is better"), (1.83, "the random arm is better"), (1.84, "no difference"),
])
def test_the_list_against_the_random_arm_around_two_standard_errors(random_mean: float, verdict: str) -> None:
    listed = on_test("L600", flat(2.0), THIRD)
    drawn = [r for draw, shift in enumerate(THIRD) for r in on_test("R", flat(random_mean + shift), draw=draw)]
    found = R.against_random(kinds(listed, "L600"), kinds(drawn, "R"), LINES)["CH-oop"]
    assert found["verdict"] == verdict
    assert found["difference_cm"] == pytest.approx(2.0 - random_mean)
    assert found["standard_error"] == pytest.approx(math.hypot(0.1, 0.1) / math.sqrt(3))


def test_no_verdict_from_one_value_or_from_no_spread() -> None:
    one = R.against_random(kinds(on_test("L600", flat(2.0), (0.0,)), "L600"), kinds(on_test("R", flat(3.0), (0.0,)), "R"), LINES)
    still = R.against_random(kinds(on_test("L600", flat(2.0)), "L600"),
                             kinds([r for d in range(2) for r in on_test("R", flat(3.0), draw=d)], "R"), LINES)
    assert one["other"] == {"difference_cm": pytest.approx(-1.0), "standard_error": None, "verdict": "no verdict: an arm has one value"}
    assert still["other"]["verdict"] == "no verdict: no spread within either arm"


def test_the_whole_read_writes_its_file_and_reports(tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    drawn = [r for draw, shift in enumerate(THIRD) for r in on_test("R", flat(2.6 + shift), draw=draw)]
    path = tmp_path / "records.jsonl"
    path.write_text("\n".join(json.dumps(r) for r in [*whole(cells=cell("aza|4", flat(5.0), 12)), *drawn]) + "\n", encoding="utf-8")
    out = tmp_path / "read.json"
    assert R.main([str(path), "--sizes", *(f"{a}={n}" for a, n in SIZES.items()), "--out", str(out)]) == 0
    text = capsys.readouterr().out
    result = json.loads(out.read_text(encoding="utf-8"))
    assert (result["holes"], result["test_molecules"]) == (["aza|4"], 1)
    assert not any(result["within_line"].values())
    # ln n = 4.60517, 5.29832, 5.70378, 6.27852; ln e = 1.38629, 1.09861, 0.95551, 0.74194:
    # dx = −0.86628, −0.17313, 0.23233, 0.80707; dy = 0.34070, 0.05302, −0.09008, −0.30365;
    # slope −0.57032/1.48575 = −0.38386, ln count = 5.47145 + (0.69315 − 1.04559)/(−0.38386) = 6.38960 → 596
    assert {v["forecast"] for v in result["forecast"].values()} == {596}
    assert result["kinds"]["L600"]["other"]["standard_error"] == pytest.approx(0.0)
    assert result["against_random"]["other"]["verdict"] == "the list is better"
    assert "above the line of 2; a power law meets the line at about 596 molecules" in text
    assert "holes (worst kind above 4 cm⁻¹ on at least 10 molecules): 1" in text and "aza|4: CH-stretch 5.00 cm⁻¹ on 12 molecules" in text
    assert "L600 − R, CH-oop" in text and "test molecules: 1" in text
    assert not (tmp_path / "read.json.tmp").exists()


def test_one_arm_and_one_copy_read_without_forecast_and_without_a_bare_nan(tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    path = tmp_path / "records.jsonl"
    path.write_text("\n".join(json.dumps(r) for r in [*on_test("L600", flat(2.5), (0.0,)), *cell("quiet", flat(1.0), 3, 1)]),
                    encoding="utf-8")
    assert R.main([str(path), "--sizes", "L600=533", "--out", str(tmp_path / "one.json")]) == 0
    text = (tmp_path / "one.json").read_text(encoding="utf-8")
    assert "NaN" not in text and json.loads(text)["kinds"]["L600"]["other"]["standard_error"] is None
    assert json.loads(text)["forecast"] == {}
    assert "(one copy) — above the line of 2; no forecast: one arm" in capsys.readouterr().out
    assert R.main([str(path), "--sizes", "L600=533"]) == 0
    with pytest.raises(SystemExit, match="no records file"):
        R.main([str(tmp_path / "absent.jsonl"), "--sizes", "L600=533"])
    before = path.read_bytes()
    for out in (tmp_path / "no" / "such" / "read.json", path):
        with pytest.raises(SystemExit, match="its folder does not exist, or it is the records file itself"):
            R.main([str(path), "--sizes", "L600=533", "--out", str(out)])
    assert path.read_bytes() == before


def test_the_report_names_a_kind_within_the_line_a_refused_forecast_and_an_arm_with_one_value() -> None:
    flattening = {"L100": 5.0, "L200": 2.6, "L300": 2.3, "L600": 2.2}
    records = [*(r for arm, e in flattening.items() for r in on_test(arm, {**flat(1.0), "CH-oop": e}, THIRD)),
               *cell("quiet", flat(1.0), 12), *on_test("R", flat(3.0), THIRD)]
    text = "\n".join(R.report(R.read(records, SIZES, LINES), LINES))
    assert "ring-ip     L100 1.00, L200 1.00, L300 1.00, L600 1.00 cm⁻¹ (± 0.06 over 3 copies) — within the line of 2" in text
    assert "above the line of 2; no forecast: the curve flattens" in text
    assert "L600 − R, other       -2.00 cm⁻¹: no verdict: an arm has one value" in text
    assert "holes (worst kind above 4 cm⁻¹ on at least 10 molecules): 0" in text


def test_a_file_with_a_byte_order_mark_and_windows_line_ends_is_read_with_true_line_numbers(tmp_path: Path) -> None:
    path = tmp_path / "records.jsonl"
    good = json.dumps(record("L600", "other", 2.0))
    path.write_bytes(b"\xef\xbb\xbf" + (good + "\r\n\r\n" + good.replace("other", "ring-ip") + "\r\n{broken\r\n").encode())
    with pytest.raises(SystemExit, match=r"records\.jsonl:4: not JSON"):
        R.load(path)


@pytest.mark.parametrize(("changed", "rule"), [
    ({"arm": "L400"}, "arm"), ({"kind": "CH-bend"}, "kind"), ({"set": "train"}, "set"), ({"copy": "0"}, "copy"),
    ({"copy": None}, "copy"), ({"copy": True}, "copy"), ({"draw": 1}, "draw"), ({"draw": [0]}, "draw"), ({"molecule": ""}, "molecule"),
    ({"molecule": None}, "molecule"), ({"cell": "aza|4"}, "cell"), ({"set": "cells"}, "cell"), ({"cell": ["x"]}, "cell"),
    ({"n_modes": 2.5}, "n_modes"), ({"n_modes": True}, "n_modes"), ({"n_modes": -1}, "n_modes"), ({"sq_sum": -1.0}, "sq_sum"),
    ({"n_modes": 10 ** 400}, "n_modes"), ({"copy": 0.0}, "copy"), ({"draw": -1}, "draw"),
    ({"sq_sum": float("nan")}, "sq_sum"), ({"sq_sum": True}, "sq_sum"), ({"sq_sum": 10 ** 400}, "sq_sum"),
    ({"n_modes": 0}, "sq_sum: 0 where there are no modes"),
])
def test_a_record_outside_the_schema_is_refused_with_its_line_and_rule(tmp_path: Path, changed: dict, rule: str) -> None:
    path = tmp_path / "records.jsonl"
    path.write_text(json.dumps(record("L600", "other", 2.0)) + "\n\n" + json.dumps({**record("L600", "ring-ip", 2.0), **changed}) + "\n",
                    encoding="utf-8")
    with pytest.raises(SystemExit, match=rf"records\.jsonl:3: outside the schema — {rule}"):
        R.load(path)


@pytest.mark.parametrize(("line", "said"), [
    ("{broken", "not JSON"), ('{"copy": ' + "9" * 5000 + "}", "not JSON"), ("3", "not an object"),
    (json.dumps({**record("L600", "other", 2.0), "seed": 1}), "not an object"),
    (json.dumps(record("L600", "other", 2.0)), "a second record"), (json.dumps(record("L600", "other", 6.0)), "a second record"),
])
def test_a_line_that_is_no_record_or_repeats_one_is_refused(tmp_path: Path, line: str, said: str) -> None:
    path = tmp_path / "records.jsonl"
    path.write_text(json.dumps(record("L600", "other", 2.0)) + "\n" + line + "\n", encoding="utf-8")
    with pytest.raises(SystemExit, match=rf"records\.jsonl:2: .*{said}"):
        R.load(path)
    path.write_text("\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="no records"):
        R.load(path)


@pytest.mark.parametrize(("records", "said"), [
    ([r for r in whole() if not (r["arm"] == "L100" and r["set"] == "test")] + [record("L100", "other", 1.0, set="cells", cell="quiet", molecule="q")],
     "arm L100 has no records of the set 'test'"),
    ([r for r in whole() if r["set"] == "test"], "arm L600 has no records of the set 'cells'"),
    ([r for r in whole() if not (r["set"] == "cells" and r["copy"] == 2)], "not read from the same trained copies"),
    ([*whole(), record("L600", "other", 2.0, molecule="T_2")], "arm L600, set 'test': its trained copies are evaluated on different"),
    ([r for r in whole() if not (r["arm"] == "L600" and r["set"] == "test" and r["copy"] == 1 and r["kind"] == "CH-oop")],
     "arm L600, set 'test': its trained copies are evaluated on different"),
    ([{**r, "n_modes": 40} if (r["arm"], r["set"], r["copy"], r["kind"]) == ("L600", "test", 1, "CH-oop") else r for r in whole()],
     "arm L600, set 'test': its trained copies are evaluated on different"),
    ([r for r in whole() if not (r["set"] == "cells" and r["copy"] == 0 and r["kind"] == "CH-stretch" and r["molecule"] == "quiet_3")],
     "arm L600, set 'cells': its trained copies are evaluated on different"),
    ([*whole(), *(record("L300", k, 2.6, molecule="T_2", copy=c) for k in R.KINDS for c in range(3))],
     "the arms are not tested on the same molecules, kinds and mode counts"),
    ([*whole(), record("L300", "other", 9.0, set="cells", cell="elsewhere", molecule="e_0")], "the cells are read for L600 only"),
    ([*whole(), *(record("L600", k, 2.0, copy=c, draw=1) for k in R.KINDS for c in range(3))], "arm L600 carries draws"),
    ([*whole(), *on_test("R", {k: 2.0 for k in R.KINDS if k != "other"})], "the arms are not tested on the same"),
    ([*whole(), record("R", "other", 1.0, set="cells", cell="quiet", molecule="quiet_0")], "arm R has no records of the set 'test'"),
    ([*whole(), record("L600", "other", 1.0, set="cells", cell="quiet", molecule="T_1")], "in both sets or in two cells"),
    ([*whole(), record("L600", "other", 1.0, set="cells", cell="second", molecule="quiet_0")], "in both sets or in two cells"),
])
def test_records_that_do_not_cover_the_read_are_refused(records: list[dict], said: str) -> None:
    with pytest.raises(SystemExit, match=said):
        R.read(records, SIZES, LINES)


@pytest.mark.parametrize(("sizes", "said"), [
    ({"L100": 100, "L200": 200, "L300": 300}, "L600 is required"), ({"L100": 100, "L600": 533}, "the records hold"),
    ({"L100": 300, "L200": 200, "L300": 100, "L600": 533}, "must rise"), ({"L100": 100, "L200": 100, "L300": 300, "L600": 533}, "must rise"),
])
def test_sizes_that_do_not_fit_the_records_are_refused(sizes: dict, said: str) -> None:
    with pytest.raises(SystemExit, match=said):
        R.read(whole(), sizes, LINES)


def test_records_of_the_random_arm_alone_are_refused() -> None:
    with pytest.raises(SystemExit, match="L600 is required"):
        R.read(on_test("R", flat(2.0)), {"L600": 533}, LINES)


@pytest.mark.parametrize("pair", ["R=533", "L600", "L600=0", "L600=many", "L600=5²", "L600=٥"])
def test_a_size_that_is_not_a_list_arm_with_a_count_is_refused(pair: str) -> None:
    with pytest.raises(SystemExit, match="ARM=COUNT"):
        R.sizes_of(["L100=100", pair])
    with pytest.raises(SystemExit, match="ARM=COUNT"):
        R.sizes_of(["L600=533", "L600=534"])


@pytest.mark.parametrize("given", [{"kind_cm": 0.0}, {"hole_cm": 0.0}, {"hole_molecules": 0}, {"standard_errors": 0.0},
                                   {"forecast_reach": 1.0}])
def test_lines_that_are_not_positive_are_refused(given: dict) -> None:
    with pytest.raises(ValueError, match="lines must be positive"):
        R.Lines(**given)
