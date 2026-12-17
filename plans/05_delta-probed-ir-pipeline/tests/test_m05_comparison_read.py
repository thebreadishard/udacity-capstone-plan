"""m05/comparison_read.py: the facts read from a results record of module 05's experiment, and every branch of the notebook's two closing
texts, on synthetic records. Nothing is read from or written to the module's folders."""
import copy
import datetime
import importlib.util
import re
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "modules" / "05_support_predictor" / "m05" / "comparison_read.py"
spec = importlib.util.spec_from_file_location("comparison_read", SCRIPT)
cr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cr)

FAMILIES = ("CH-stretch", "CH-oop", "ring-ip", "other")
ZERO = {"CH-stretch": 43.78, "CH-oop": 24.08, "ring-ip": 20.34, "other": 19.23}
MEDIAN = {"CH-stretch": 2.71, "CH-oop": 8.12, "ring-ip": 15.64, "other": 14.53}
COUPLING = {"CH-stretch": 0.47, "CH-oop": 3.21, "ring-ip": 4.02, "other": 2.42}
BASELINE = {"CH-stretch": 2.97, "CH-oop": 4.04, "ring-ip": 5.35, "other": 8.08}
MIXED = {"CH-stretch": 2.65, "CH-oop": 4.54, "ring-ip": 5.60, "other": 9.36}


def table(baseline: dict = BASELINE, deeper: dict = MIXED) -> dict:
    return {fam: {"zero": {"diag": ZERO[fam], "coup": COUPLING[fam]}, "family-median": {"diag": MEDIAN[fam], "coup": COUPLING[fam]},
                  "baseline": {"diag": baseline[fam], "coup": COUPLING[fam]}, "4 layers": {"diag": deeper[fam], "coup": COUPLING[fam]}}
            for fam in FAMILIES}


def record(**changes) -> dict:
    base = {"release": "synthetic.npz", "n_molecules": 224, "n_modes_total": 14607, "splits": {"train": 186, "val": 18, "test": 20},
            "quick": False, "epochs": 30, "seeds": [0, 1, 2], "parameters": {"baseline": 135939, "4 layers": 235907},
            "best_epochs": {"baseline": [29, 29, 29], "4 layers": [17, 29, 16]}, "test_rms": table(),
            "pair_ap": {"baseline": 0.2923, "4 layers": 0.2646, "resonance-rule": 0.0623}}
    rec = {**copy.deepcopy(base), **changes}
    return rec if "loss_curves" in changes else with_curves(rec)


def curve(best: int, length: int, val_offset: float = -5.0, train_keeps_falling: bool = True) -> dict:
    """A run whose validation loss has its minimum at `best` and whose training loss falls throughout (or stops falling at `best`)."""
    train = [20.0 - 0.1 * (epoch if train_keeps_falling else min(epoch, best)) for epoch in range(length)]
    val = [20.0 + val_offset + 0.2 * abs(epoch - best) for epoch in range(length)]
    return {"train": train, "val": val}


def with_curves(rec: dict, **curve_options) -> dict:
    rec["loss_curves"] = {name: [curve(best, rec["epochs"] if cr.is_capped(best, rec["epochs"]) else best + cr.PATIENCE + 1, **curve_options)
                                 for best in epochs] for name, epochs in rec["best_epochs"].items()}
    return rec


def test_the_cap_ends_a_run_whose_best_epoch_leaves_early_stopping_no_epoch():
    # the training loop breaks in epoch ep (from 0) when ep - best >= PATIENCE; with 30 epochs the last ep is 29
    assert cr.is_capped(30 - cr.PATIENCE, 30)
    assert not cr.is_capped(30 - cr.PATIENCE - 1, 30)
    rec = record(best_epochs={"baseline": [24, 23, 29], "4 layers": [23, 0, 24]})
    assert cr.capped_per_model(rec) == {"baseline": (2, 3), "4 layers": (1, 3)}
    assert cr.capped_runs(rec) == (3, 6)


def test_facts_of_the_mixed_record():
    rms = table()
    assert cr.depth_sides(rms) == (["CH-stretch"], ["CH-oop", "ring-ip", "other"])
    assert cr.largest_depth_gap(rms) == ("other", pytest.approx(1.28))
    assert cr.beats_both_rules(rms) == ["CH-oop", "ring-ip", "other"]
    assert cr.loses_to_median(rms) == cr.median_strictly_better(rms) == ["CH-stretch"]
    assert cr.coupling_gap(rms) == 0
    assert cr.coupling_departures(rms) == []
    assert cr.headline_problems(record()) == []


def test_two_executions():
    first, second = table(), table(baseline={**BASELINE, "CH-oop": 4.22}, deeper={**MIXED, "CH-oop": 3.97, "other": 8.52})
    assert cr.execution_spread(first, second) == pytest.approx(0.84)
    assert cr.same_depth_direction(first, second) == ["CH-stretch", "ring-ip", "other"]
    assert cr.same_depth_direction(first, table(deeper=BASELINE)) == []          # a tie has no direction
    with pytest.raises(ValueError, match="same families"):
        cr.execution_spread(first, {"ring-ip": first["ring-ip"]})


def test_phrases():
    assert cr.listed(["a"]) == "a" and cr.listed(["a", "b"]) == "a and b" and cr.listed(["a", "b", "c"]) == "a, b and c"
    with pytest.raises(ValueError):
        cr.listed([])
    assert cr.family_phrase(["ring-ip"]) == "the ring in-plane family"
    assert cr.family_phrase(["CH-stretch", "other"]) == "the C–H stretch and “other” families"


@pytest.mark.parametrize(("deeper", "verdict", "keep"), [
    (MIXED, "Twice the depth brought no consistent gain", "The baseline, with fewer parameters, is the configuration to keep."),
    ({fam: value - 0.5 for fam, value in BASELINE.items()}, "Twice the depth lowered the error of the band shifts",
     "In this run the deeper model is the better one in every family; it costs 99,968 more parameters (74%)."),
    ({**BASELINE, "other": 7.0}, "Twice the depth lowered the error of the band shifts in 1 of the 4 families and left the others "
                                 "unchanged",
     "The baseline, with fewer parameters, is the configuration to keep."),
    ({**BASELINE, "other": 9.0, "ring-ip": 6.0}, "Twice the depth raised the error of the band shifts in 2 of the 4 families and left the "
                                                  "others unchanged", "The baseline, with fewer parameters, is the configuration to keep."),
    ({fam: value + 0.5 for fam, value in BASELINE.items()}, "Twice the depth raised the error of the band shifts",
     "The baseline, with fewer parameters, is the configuration to keep."),
    (BASELINE, "Twice the depth gave the same errors on the band shifts",
     "The two models are equal on the band shifts, and the baseline reaches that error with 99,968 fewer parameters."),
])
def test_depth_wording_follows_the_numbers(deeper, verdict, keep):
    rec = record(test_rms=table(deeper=deeper))
    reading, summary = cr.reading_text(rec), cr.summary_text(rec)
    assert f"**{verdict}.**" in reading and keep in reading
    assert cr.depth_verdict(rec["test_rms"]) == verdict and cr.configuration_to_keep(rec) == keep
    assert cr.depth_verdict(rec["test_rms"], subject="four layers") == verdict.replace("Twice the depth", "four layers")
    assert f"{verdict}: " in summary
    assert ("configuration to keep" in reading) == ("keep" in keep)
    if deeper is BASELINE:
        assert "the four-layer model has the baseline's error in each of the 4 families" in reading


@pytest.mark.parametrize(("best_epochs", "expected", "absent"), [
    ({"baseline": [29, 29, 29], "4 layers": [29, 28, 24]}, "**The training stopped at the cap, not by itself.**", "Early stopping ended"),
    ({"baseline": [29, 29, 29], "4 layers": [17, 29, 16]}, "**Early stopping ended 2 of the 6 runs; the cap ended the other 4.**", "never"),
    ({"baseline": [10, 12, 23], "4 layers": [9, 8, 7]}, "**Early stopping ended every run.**", "the other 0"),
])
def test_epochs_wording_follows_the_numbers(best_epochs, expected, absent):
    rec = record(best_epochs=best_epochs)
    reading = cr.reading_text(rec)
    assert expected in reading and absent not in reading and "the other 0" not in reading
    assert ("not early stopping, ended" in cr.summary_text(rec)) == (cr.capped_runs(rec)[0] > 0)


def test_best_epochs_are_counted_from_one_and_unequal_lengths_are_said():
    reading = cr.reading_text(record())
    assert "counted from 1, of 30 allowed: baseline: 30, 30, 30; 4 layers: 18, 30, 17." in reading
    assert "The cap ended 3 of the 3 baseline runs and 1 of the 3 four-layer runs, so the two models were not trained equally long." in reading
    equal = cr.reading_text(record(best_epochs={"baseline": [29, 3, 4], "4 layers": [5, 29, 6]}))
    assert "not trained equally long" not in equal
    assert "A run whose best epoch lies within the last 6 might have improved further." in reading and "was still improving" not in reading


def test_losing_families_one_several_and_a_tie():
    one = cr.reading_text(record())
    assert "In the C–H stretch family the family-median rule is better: there one constant" in one
    assert "The baseline beats both rules in 3 of the 4 families (C–H out-of-plane, ring in-plane, other)." in one
    several = cr.reading_text(record(test_rms=table(baseline={**BASELINE, "other": 15.0})))
    assert "In the C–H stretch and “other” families the family-median rule is better: " in several
    tie = cr.reading_text(record(test_rms=table(baseline={**BASELINE, "CH-stretch": 2.71, "other": 15.0})))
    assert "In the “other” family the family-median rule is better and in the C–H stretch family the family-median rule is as good: " in tie
    assert "as good or better" not in one + several + tie
    none = cr.reading_text(record(test_rms=table(baseline={**BASELINE, "CH-stretch": 2.0})))
    assert "family-median rule is" not in none and "4 of the 4 families" in none


def test_a_family_that_beats_the_median_rule_only_is_worded():
    rms = table()
    rms["other"]["zero"]["diag"] = 8.0          # the baseline (8.08) beats the median rule (14.53) but not this zero rule
    reading = cr.reading_text(record(test_rms=rms))
    assert "In the “other” family the baseline beats the family-median rule but not the zero rule." in reading


def test_quick_check_says_only_that_it_was_one():
    rms = table(baseline={**BASELINE, "ring-ip": 30.0})        # a headline that would be false in a full run
    rec = record(quick=True, epochs=3, seeds=[0], best_epochs={"baseline": [2], "4 layers": [2]}, test_rms=rms)
    note = "This was a quick check of the pipeline (3 epochs, one seed), run to see that every cell executes. Its numbers are not results " \
           "and are not read here."
    assert cr.reading_text(rec) == f"{cr.READING_HEADING}\n\n{note}"
    assert cr.summary_text(rec) == f"{cr.SUMMARY_HEADING}\n\n{note}"


def test_a_false_headline_on_the_shifts_stops_the_text():
    rec = record(test_rms=table(baseline={**BASELINE, "ring-ip": 16.0}))      # above the family-median rule's 15.64
    for write in (cr.reading_text, cr.summary_text, cr.check_headlines):
        with pytest.raises(SystemExit, match="does not beat both rules on the ring in-plane band shifts"):
            write(rec)


@pytest.mark.parametrize(("coupling", "stops"), [(4.02 * 0.89, True), (4.02 * 1.11, True), (4.02 * 1.09, False), (4.02 * 0.91, False)])
def test_couplings_that_leave_the_zero_rule_either_way_stop_the_text(coupling, stops):
    rms = table()
    rms["ring-ip"]["4 layers"]["coup"] = coupling
    rec = record(test_rms=rms)
    if stops:
        with pytest.raises(SystemExit, match="4 layers differs from the zero rule on the ring in-plane couplings"):
            cr.reading_text(rec)
        with pytest.raises(SystemExit):
            cr.summary_text(rec)
    else:
        assert "**The couplings are not learned.**" in cr.reading_text(rec)


def test_a_full_record_without_curves_is_refused():
    rec = record()
    del rec["loss_curves"]
    with pytest.raises(SystemExit, match="no loss_curves"):
        cr.reading_text(rec)


def test_the_couplings_paragraph_says_what_is_measured():
    reading = cr.reading_text(record())
    assert "In every family the coupling errors of both networks equal those of the zero rule, which predicts no coupling at all, to " \
           "within 0.00 cm⁻¹." in reading
    assert "learned to predict" not in reading


def test_curves_paragraph_validation_below_training_and_the_endings():
    reading = cr.reading_text(with_curves(record()))
    assert "**What the loss curves show.** The validation loss lies below the training loss in" in reading
    assert "That is expected here and is no error: dropout is switched on only while training" in reading
    assert "Of the 3 baseline runs: in 3 the validation loss reached its minimum within the last 6 epochs, so the cap of 30 epochs, not " \
           "early stopping, ended them." in reading
    assert "Of the 3 four-layer runs: in 2 the validation loss did not improve for 6 epochs after its best epoch and ended 1.20 above its " \
           "minimum on average, while the training loss kept falling; in 1 the validation loss reached its minimum within the last 6 epochs, " \
           "so the cap of 30 epochs, not early stopping, ended it." in reading
    assert "overfitting" not in reading
    one = cr.reading_text(record(best_epochs={"baseline": [29, 29, 29], "4 layers": [17, 29, 29]}))
    assert "Of the 3 four-layer runs: in 1 the validation loss did not improve for 6 epochs after its best epoch and ended 1.20 above its " \
           "minimum, while the training loss kept falling; in 2 the validation loss reached its minimum within the last 6 epochs, so the " \
           "cap of 30 epochs, not early stopping, ended them." in one


def test_curves_paragraph_validation_above_training_and_no_overfitting_claim():
    rec = with_curves(record(), val_offset=5.0, train_keeps_falling=False)
    assert cr.validation_below_training(rec)[0] == 0
    reading = cr.reading_text(rec)
    assert "The validation loss lies below the training loss in 0 of the" in reading
    assert "That is expected" not in reading and "while the training loss kept falling" not in reading


def test_curve_readers():
    rec = with_curves(record())
    endings = cr.run_endings(rec)
    assert [ending.capped for ending in endings["4 layers"]] == [False, True, False]
    assert endings["4 layers"][0].rise == pytest.approx(0.2 * cr.PATIENCE) and endings["4 layers"][0].training_fell
    assert cr.training_fall_steps(rec, "baseline") == (87, 87)
    first, best = cr.validation_fall(rec, "baseline")
    assert first == pytest.approx(15.0 + 0.2 * 29) and best == pytest.approx(15.0)
    rec["loss_curves"]["baseline"][0]["val"] = [1.0, 2.0]
    with pytest.raises(ValueError, match="does not hold its best epoch"):
        cr.run_endings(rec)
    del rec["loss_curves"]["baseline"][0]
    with pytest.raises(ValueError, match="2 loss curves for 3 runs"):
        cr.run_endings(rec)


def test_the_summary_is_the_rubrics_four_to_six_sentences():
    for rec in (record(), record(best_epochs={"baseline": [1, 2, 3], "4 layers": [1, 2, 3]}), record(test_rms=table(deeper=BASELINE))):
        body = cr.summary_text(rec).removeprefix(f"{cr.SUMMARY_HEADING}\n\n")
        assert 4 <= len(re.findall(r"[.](?: |$)", body)) <= 6
    assert "3 seeds each" in cr.summary_text(record())
    assert "one seed each" in cr.summary_text(record(seeds=[0], best_epochs={"baseline": [29], "4 layers": [29]}))


def test_stored_outputs_are_matched_to_their_record():
    rec = record()
    lines = [cr.AP_LINE.format(name=name, ap=rec["pair_ap"][name], rule=rec["pair_ap"]["resonance-rule"]) for name in cr.NETWORKS]
    row = "ring-ip         5.60     5.35         15.64  20.34     4.02     4.02"
    notebook = {"cells": [{"cell_type": "markdown", "source": "text"},
                          {"cell_type": "code", "outputs": [{"output_type": "stream", "name": "stdout", "text": [lines[0] + "\n", lines[1] + "\n"]},
                                                            {"output_type": "execute_result", "data": {"text/plain": "family\n" + row}}]},
                          {"cell_type": "code", "outputs": [{"output_type": "display_data", "data": {"image/png": "AAAA"}}]}]}
    text = cr.notebook_output_text(notebook)
    assert cr.stored_output_mismatches(text, rec) == []
    other = record(test_rms=table(baseline={**BASELINE, "ring-ip": 5.37}))
    assert cr.stored_output_mismatches(text, other) == ["a table row ring-ip with ['15.64', '20.34', '5.37', '5.60']"]
    other["pair_ap"]["baseline"] = 0.31
    assert len(cr.stored_output_mismatches(text, other)) == 2
    assert len(cr.stored_output_mismatches("", rec)) == 3


def test_execution_date_is_read_from_the_first_executed_cell():
    notebook = {"cells": [{"cell_type": "markdown", "metadata": {}},
                          {"cell_type": "code", "metadata": {"execution": {"iopub.execute_input": "2026-12-13T19:41:55.502081Z"}}}]}
    assert cr.execution_date(notebook) == datetime.date(2026, 12, 13)
    with pytest.raises(ValueError, match="no execution timestamp"):
        cr.execution_date({"cells": [{"cell_type": "code", "metadata": {}}]})


def test_project3_errors_and_its_storyline_guard():
    results = {"overall": {"zero": {"MAE": 6.4915}, "ridge": {"MAE": 6.3991}}, "best_by_recipe_rule": "ridge"}
    assert cr.project3_errors(results) == (6.4915, 6.3991)
    results["overall"]["ridge"]["MAE"] = 3.0
    with pytest.raises(SystemExit, match="could not learn"):
        cr.project3_errors(results)
