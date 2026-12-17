"""What a results record of Module 05's graded experiment says: its facts, and the notebook's two closing cells written from them.

One implementation for both readers of `notebook/results.json`: `notebook/make_notebook.py` writes the notebook's reading and summary
with `reading_text` and `summary_text`, and `make_summary.py` words the report from the same facts (`capped_runs`, `depth_sides`,
`beats_both_rules`, `loses_to_median`, `coupling_gap`, `largest_depth_gap`, `execution_spread`) and takes the verdict on the depth
and the sentence on the configuration to keep from `depth_verdict` and `configuration_to_keep`. A closing text that would state a false
headline is not written: `check_headlines` stops the build with the reason. A quick pipeline check gets one sentence and no reading.
"""
import datetime
from typing import Any, NamedTuple

PATIENCE = 6              # early-stopping patience in epochs; the notebook's training cell takes it from here
UNLEARNED_SHARE = 0.10    # couplings count as not learned while a network stays within this share of the zero rule's error
NETWORKS = ("baseline", "4 layers")
RUN_WORDS = {"baseline": "baseline", "4 layers": "four-layer"}   # a model's name before 'runs'
FAMILY_WORDS = {"CH-stretch": "C–H stretch", "CH-oop": "C–H out-of-plane", "ring-ip": "ring in-plane", "other": "other"}
HEADLINE_FAMILY = "ring-ip"   # the family whose band shifts every overview sentence quotes
# The evaluation cell prints this line per network; `stored_output_mismatches` looks for it in a stored notebook.
AP_LINE = "{name}: pair-head average precision {ap:.3f} (resonance rule {rule:.3f})"
READING_HEADING = "### 5.1 Reading the comparison"
SUMMARY_HEADING = "## 6. Summary"


class RunEnding(NamedTuple):
    """How one training run ended, read from its loss curves."""
    capped: bool            # the epoch cap ended it, not early stopping
    rise: float             # validation loss at the last epoch minus its minimum
    training_fell: bool     # the training loss was lower at the last epoch than at the best one


def listed(items: list[str]) -> str:
    """'a', 'a and b', 'a, b and c'."""
    if not items:
        raise ValueError("nothing to list")
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def family_phrase(families: list[str]) -> str:
    """'the ring in-plane family', 'the ring in-plane and “other” families' (the family named other is quoted: 'the other family' misreads)."""
    words = [f"“{FAMILY_WORDS[fam]}”" if fam == "other" else FAMILY_WORDS[fam] for fam in families]
    return f"the {listed(words)} {'family' if len(families) == 1 else 'families'}"


def is_capped(best_epoch: int, epochs: int) -> bool:
    """Whether the cap ended a run. The training loop stops early in the first epoch that lies PATIENCE after the best one (both counted
    from 0), so a best epoch within the last PATIENCE epochs of the cap leaves early stopping no epoch to act in."""
    return best_epoch >= epochs - PATIENCE


def capped_per_model(R: dict) -> dict[str, tuple[int, int]]:
    """Per model: the number of runs the cap ended, and the number of runs."""
    return {name: (sum(is_capped(epoch, R["epochs"]) for epoch in epochs), len(epochs)) for name, epochs in R["best_epochs"].items()}


def capped_runs(R: dict) -> tuple[int, int]:
    """The number of runs the cap ended, and the number of runs, over both models."""
    per_model = capped_per_model(R).values()
    return sum(capped for capped, _ in per_model), sum(runs for _, runs in per_model)


def depth_sides(rms: dict) -> tuple[list[str], list[str]]:
    """The families in which four layers lower, and in which they raise, the test RMS of the band shifts."""
    better = [fam for fam in rms if rms[fam]["4 layers"]["diag"] < rms[fam]["baseline"]["diag"]]
    worse = [fam for fam in rms if rms[fam]["4 layers"]["diag"] > rms[fam]["baseline"]["diag"]]
    return better, worse


def largest_depth_gap(rms: dict) -> tuple[str, float]:
    """The family with the largest difference between the two networks' band-shift RMS, and that difference in cm⁻¹."""
    gaps = {fam: abs(rms[fam]["4 layers"]["diag"] - rms[fam]["baseline"]["diag"]) for fam in rms}
    widest = max(gaps, key=gaps.get)
    return widest, gaps[widest]


def beats_both_rules(rms: dict) -> list[str]:
    """The families in which the baseline's band-shift RMS is below both the zero rule's and the family-median rule's."""
    return [fam for fam in rms if rms[fam]["baseline"]["diag"] < min(rms[fam]["zero"]["diag"], rms[fam]["family-median"]["diag"])]


def loses_to_median(rms: dict) -> list[str]:
    """The families in which the family-median rule is as good as the baseline on the band shifts, or better."""
    return [fam for fam in rms if rms[fam]["baseline"]["diag"] >= rms[fam]["family-median"]["diag"]]


def median_strictly_better(rms: dict) -> list[str]:
    """The families in which the family-median rule has a strictly lower band-shift RMS than the baseline."""
    return [fam for fam in rms if rms[fam]["baseline"]["diag"] > rms[fam]["family-median"]["diag"]]


def coupling_gap(rms: dict) -> float:
    """The largest distance, over families and both networks, between a network's coupling RMS and the zero rule's, in cm⁻¹."""
    return max(abs(rms[fam][name]["coup"] - rms[fam]["zero"]["coup"]) for fam in rms for name in NETWORKS)


def coupling_departures(rms: dict) -> list[tuple[str, str]]:
    """(family, network) wherever a network's coupling RMS differs from the zero rule's by UNLEARNED_SHARE of it or more, either way."""
    return [(fam, name) for fam in rms for name in NETWORKS
            if abs(rms[fam][name]["coup"] - rms[fam]["zero"]["coup"]) >= UNLEARNED_SHARE * rms[fam]["zero"]["coup"]]


def execution_spread(rms: dict, other_rms: dict) -> float:
    """The largest difference in one cell (family, network, shifts or couplings) between two executions of the experiment, in cm⁻¹."""
    if set(rms) != set(other_rms):
        raise ValueError(f"the two executions do not hold the same families: {sorted(rms)} against {sorted(other_rms)}")
    return max(abs(rms[fam][name][part] - other_rms[fam][name][part]) for fam in rms for name in NETWORKS for part in ("diag", "coup"))


def same_depth_direction(rms: dict, other_rms: dict) -> list[str]:
    """The families in which four layers change the band-shift RMS in the same direction in two executions (both lower or both higher)."""
    def direction(table: dict, fam: str) -> int:
        difference = table[fam]["4 layers"]["diag"] - table[fam]["baseline"]["diag"]
        return (difference > 0) - (difference < 0)
    return [fam for fam in rms if direction(rms, fam) == direction(other_rms, fam) != 0]


def headline_problems(R: dict) -> list[str]:
    """Why the closing text's two headlines (shifts learned, couplings not) would be false for this record; empty when they hold."""
    rms = R["test_rms"]
    problems = []
    if HEADLINE_FAMILY not in beats_both_rules(rms):
        problems.append(f"the baseline does not beat both rules on the {FAMILY_WORDS[HEADLINE_FAMILY]} band shifts "
                        f"({rms[HEADLINE_FAMILY]['baseline']['diag']} against zero rule {rms[HEADLINE_FAMILY]['zero']['diag']} and "
                        f"family-median rule {rms[HEADLINE_FAMILY]['family-median']['diag']})")
    for fam, name in coupling_departures(rms):
        problems.append(f"{name} differs from the zero rule on the {FAMILY_WORDS[fam]} couplings by {UNLEARNED_SHARE:.0%} of its error or "
                        f"more ({rms[fam][name]['coup']} against {rms[fam]['zero']['coup']})")
    return problems


def check_headlines(R: dict) -> None:
    """Stops the build when a full run's record contradicts 'the band shifts are learned, the couplings are not'."""
    if R["quick"]:
        return
    problems = headline_problems(R)
    if problems:
        raise SystemExit("the closing text is not written, its headline would be false: " + "; ".join(problems))


def project3_errors(model_results: dict) -> tuple[float, float]:
    """Module 04's mean absolute error against laboratory band positions: without a model, and with its best model."""
    zero = model_results["overall"]["zero"]["MAE"]
    best = model_results["overall"][model_results["best_by_recipe_rule"]]["MAE"]
    if not 0 <= zero - best < 0.5:
        raise SystemExit(f"Module 04's best model now gains {zero - best:.2f} cm⁻¹ on no model; the storyline 'could not learn the "
                         "mismatch' does not hold")
    return zero, best


def notebook_output_text(notebook: dict) -> str:
    """Every printed line and every plain-text result of a stored notebook's code cells."""
    parts = []
    for cell in notebook["cells"]:
        for output in cell.get("outputs", []):
            text = output.get("text", "") if output["output_type"] == "stream" else output.get("data", {}).get("text/plain", "")
            parts.append(text if isinstance(text, str) else "".join(text))
    return "\n".join(parts)


def stored_output_mismatches(output_text: str, R: dict) -> list[str]:
    """What a stored notebook's outputs lack if `R` is the record of its execution: the two average-precision lines its evaluation cell
    prints, and the ring in-plane row of its table with the four band-shift errors of the record."""
    missing = []
    for name in NETWORKS:
        line = AP_LINE.format(name=name, ap=R["pair_ap"][name], rule=R["pair_ap"]["resonance-rule"])
        if line not in output_text:
            missing.append(f"the line {line!r}")
    wanted = {f"{R['test_rms'][HEADLINE_FAMILY][model]['diag']:.2f}" for model in ("zero", "family-median", *NETWORKS)}
    rows = [line.split() for line in output_text.splitlines() if line.split()[:1] == [HEADLINE_FAMILY]]
    if not any(wanted <= set(row) for row in rows):
        missing.append(f"a table row {HEADLINE_FAMILY} with {sorted(wanted)}")
    return missing


def execution_date(notebook: dict) -> datetime.date:
    """The day (UTC) on which a stored notebook's first code cell was executed, from the timestamp the kernel left in the cell."""
    for cell in notebook["cells"]:
        stamp = cell.get("metadata", {}).get("execution", {}).get("iopub.execute_input")
        if stamp:
            return datetime.datetime.fromisoformat(stamp.replace("Z", "+00:00")).date()
    raise ValueError("the stored notebook holds no execution timestamp")


def run_endings(R: dict) -> dict[str, list[RunEnding]]:
    """Per model and seed, how the run ended, from `loss_curves` and `best_epochs`."""
    endings = {}
    for name, curves in R["loss_curves"].items():
        best_epochs = R["best_epochs"][name]
        if len(curves) != len(best_epochs):
            raise ValueError(f"{name}: {len(curves)} loss curves for {len(best_epochs)} runs")
        endings[name] = []
        for curve, best in zip(curves, best_epochs, strict=True):
            if not best < len(curve["val"]) == len(curve["train"]):
                raise ValueError(f"{name}: a loss curve of {len(curve['val'])} epochs does not hold its best epoch {best}")
            endings[name].append(RunEnding(is_capped(best, R["epochs"]), curve["val"][-1] - curve["val"][best],
                                           curve["train"][-1] < curve["train"][best]))
    return endings


def validation_below_training(R: dict) -> tuple[int, int]:
    """In how many recorded epochs, over all runs, the validation loss lies below the training loss; and the number of epochs."""
    pairs = [(train, val) for curves in R["loss_curves"].values() for curve in curves
             for train, val in zip(curve["train"], curve["val"], strict=True)]
    return sum(val < train for train, val in pairs), len(pairs)


def training_fall_steps(R: dict, name: str) -> tuple[int, int]:
    """In how many epoch-to-epoch steps of one model's runs the training loss fell; and the number of steps."""
    steps = [later < earlier for curve in R["loss_curves"][name] for earlier, later in zip(curve["train"], curve["train"][1:], strict=False)]
    return sum(steps), len(steps)


def validation_fall(R: dict, name: str) -> tuple[float, float]:
    """One model's validation loss in the first epoch and at the best epoch, each a mean over its runs."""
    curves, best_epochs = R["loss_curves"][name], R["best_epochs"][name]
    first = sum(curve["val"][0] for curve in curves) / len(curves)
    best = sum(curve["val"][epoch] for curve, epoch in zip(curves, best_epochs, strict=True)) / len(curves)
    return first, best


def depth_verdict(rms: dict, subject: str = "Twice the depth") -> str:
    """What four layers did to the band shifts, in one clause that opens with `subject`. 'Lowered' or 'raised' without a count is said
    only when it holds in every family; a change in some families with the others tied names how many."""
    better, worse = depth_sides(rms)
    if better and worse:
        return f"{subject} brought no consistent gain"
    changed = better or worse
    if not changed:
        return f"{subject} gave the same errors on the band shifts"
    clause = f"{subject} {'lowered' if better else 'raised'} the error of the band shifts"
    if len(changed) == len(rms):
        return clause
    return f"{clause} in {len(changed)} of the {len(rms)} families and left the others unchanged"


def _depth_detail(rms: dict) -> str:
    """In how many families the four-layer model is better and worse, and by how much at most."""
    better, worse = depth_sides(rms)
    widest, gap = largest_depth_gap(rms)
    sides = [f"{word} in {len(fams)} ({', '.join(FAMILY_WORDS[fam] for fam in fams)})" for word, fams in (("better", better), ("worse", worse)) if fams]
    if not sides:
        return f"the four-layer model has the baseline's error in each of the {len(rms)} families"
    return f"the four-layer model is {' and '.join(sides)} of the {len(rms)} families, by at most {gap:.2f} cm⁻¹ ({FAMILY_WORDS[widest]})"


def configuration_to_keep(R: dict) -> str:
    """Which of the two configurations this run speaks for, and what the other costs."""
    rms, parameters = R["test_rms"], R["parameters"]
    better, worse = depth_sides(rms)
    extra = parameters["4 layers"] - parameters["baseline"]
    if len(better) == len(rms):
        return (f"In this run the deeper model is the better one in every family; it costs {extra:,} more parameters "
                f"({extra / parameters['baseline']:.0%}).")
    if not better and not worse:
        return f"The two models are equal on the band shifts, and the baseline reaches that error with {extra:,} fewer parameters."
    return "The baseline, with fewer parameters, is the configuration to keep."


def _shifts_paragraph(rms: dict) -> str:
    """The band shifts: the baseline against the two rules, and the families in which the family-median rule does as well or better."""
    shifts = "; ".join(f"{FAMILY_WORDS[fam]} {rms[fam]['baseline']['diag']:.2f} against {rms[fam]['zero']['diag']:.2f} (zero rule) and "
                       f"{rms[fam]['family-median']['diag']:.2f} (family-median rule)" for fam in rms)
    beats, strict = beats_both_rules(rms), median_strictly_better(rms)
    tied = [fam for fam in loses_to_median(rms) if fam not in strict]
    only_median = [fam for fam in rms if fam not in beats and fam not in strict and fam not in tied]
    text = (f"**The band shifts are learned.** Baseline test RMS in cm⁻¹: {shifts}. The baseline beats both rules in {len(beats)} of the "
            f"{len(rms)} families ({', '.join(FAMILY_WORDS[fam] for fam in beats)}).")
    clauses = [f"in {family_phrase(fams)} the family-median rule is {word}" for fams, word in ((strict, "better"), (tied, "as good")) if fams]
    if clauses:
        sentence = " and ".join(clauses)
        text += (f" {sentence[0].upper()}{sentence[1:]}: there one constant per family already describes the shift, and the network adds "
                 "nothing to it.")
    if only_median:
        text += f" In {family_phrase(only_median)} the baseline beats the family-median rule but not the zero rule."
    return text


def _epochs_paragraph(R: dict) -> str:
    """Whether early stopping or the epoch cap ended the runs, with the best epoch of every run counted from 1."""
    capped, runs = capped_runs(R)
    per_model = "; ".join(f"{name}: {', '.join(str(epoch + 1) for epoch in epochs)}" for name, epochs in R["best_epochs"].items())
    best = f"Best epoch of each run, counted from 1, of {R['epochs']} allowed: {per_model}."
    if capped == runs:
        return (f"**The training stopped at the cap, not by itself.** {best} Early stopping (patience {PATIENCE}) ended no run, so both models "
                "may be slightly under-trained. The comparison between them stays fair, because both ran under the same cap.")
    if capped == 0:
        return f"**Early stopping ended every run.** {best} No run was cut short by the cap of {R['epochs']} epochs."
    text = (f"**Early stopping ended {runs - capped} of the {runs} runs; the cap ended the other {capped}.** {best} A run whose best epoch "
            f"lies within the last {PATIENCE} might have improved further.")
    shares = capped_per_model(R)
    if len({count for count, _ in shares.values()}) > 1:
        text += (" The cap ended " + listed([f"{count} of the {total} {RUN_WORDS[name]} runs" for name, (count, total) in shares.items()])
                 + ", so the two models were not trained equally long.")
    return text


def _ending_sentence(name: str, endings: list[RunEnding], epochs: int) -> str:
    """One model's runs: how many early stopping ended and where their validation loss stood then, and how many the cap ended."""
    stopped = [ending for ending in endings if not ending.capped]
    capped = len(endings) - len(stopped)
    parts = []
    if stopped:
        rise = sum(ending.rise for ending in stopped) / len(stopped)
        fell = sum(ending.training_fell for ending in stopped)
        clause = (f"in {len(stopped)} the validation loss did not improve for {PATIENCE} epochs after its best epoch and ended {rise:.2f} "
                  f"above its minimum{' on average' if len(stopped) > 1 else ''}")
        if fell:
            clause += ", while the training loss kept falling" + ("" if fell == len(stopped) else f" in {fell} of them")
        parts.append(clause)
    if capped:
        parts.append(f"in {capped} the validation loss reached its minimum within the last {PATIENCE} epochs, so the cap of {epochs} epochs, "
                     f"not early stopping, ended {'it' if capped == 1 else 'them'}")
    return f"Of the {len(endings)} {RUN_WORDS[name]} runs: {'; '.join(parts)}."


def validation_note(R: dict) -> str:
    """Where the validation loss lies against the training loss, and why it can lie below it."""
    below, epochs = validation_below_training(R)
    text = f"The validation loss lies below the training loss in {below} of the {epochs} recorded epochs."
    if 2 * below > epochs:
        text += (" That is expected here and is no error: dropout is switched on only while training, and the training loss of an epoch is an "
                 "average taken while the weights are still improving, whereas the validation loss is measured at the end of the epoch.")
    return text


def _curves_paragraph(R: dict) -> str:
    """What the loss curves show: validation against training loss, and per model how its runs ended."""
    endings = " ".join(_ending_sentence(name, endings, R["epochs"]) for name, endings in run_endings(R).items())
    return f"**What the loss curves show.** {validation_note(R)} {endings}"


def _seeds_phrase(R: dict) -> str:
    """'one seed', '3 seeds'."""
    return "one seed" if len(R["seeds"]) == 1 else f"{len(R['seeds'])} seeds"


def quick_note(R: dict) -> str:
    """All a quick pipeline check says in a closing cell: what it was, and that its numbers are not read."""
    return (f"This was a quick check of the pipeline ({R['epochs']} epochs, {_seeds_phrase(R)}), run to see that every cell executes. Its "
            "numbers are not results and are not read here.")


def reading_text(R: dict[str, Any]) -> str:
    """Section 5.1: what the comparison shows, every clause decided by the recorded numbers.

    A full run's record without `loss_curves` (an execution from before they were recorded) is refused."""
    if R["quick"]:
        return f"{READING_HEADING}\n\n{quick_note(R)}"
    check_headlines(R)
    if "loss_curves" not in R:
        raise SystemExit("the results record holds no loss_curves; execute the notebook again before the reading is written")
    rms = R["test_rms"]
    paragraphs = [
        _shifts_paragraph(rms),
        "**The couplings are not learned.** In every family the coupling errors of both networks equal those of the zero rule, which "
        f"predicts no coupling at all, to within {coupling_gap(rms):.2f} cm⁻¹. This is the specific behaviour of the model I did not "
        "expect; the right-hand panel of the bar chart above shows it as bars of nearly equal height in every family.",
        f"**{depth_verdict(rms)}.** On the band shifts {_depth_detail(rms)}, with {R['parameters']['4 layers']:,} parameters against "
        f"{R['parameters']['baseline']:,}; the pair head's average precision is {R['pair_ap']['4 layers']:.2f} against "
        f"{R['pair_ap']['baseline']:.2f} (resonance rule {R['pair_ap']['resonance-rule']:.2f}). The seeds are averaged into one prediction, "
        f"so this run does not show how much of such a difference is the variation between runs. {configuration_to_keep(R)}",
        _epochs_paragraph(R),
        _curves_paragraph(R),
    ]
    return "\n\n".join([READING_HEADING, *paragraphs])


def summary_text(R: dict[str, Any]) -> str:
    """Section 6: the notebook's closing summary, six sentences, written from the recorded numbers."""
    if R["quick"]:
        return f"{SUMMARY_HEADING}\n\n{quick_note(R)}"
    check_headlines(R)
    rms = R["test_rms"]
    ring, oop = rms["ring-ip"], rms["CH-oop"]
    capped, runs = capped_runs(R)
    challenge = f"The main challenge was the small corpus: {R['splits']['test']} test molecules carry every number above"
    if capped:
        challenge += f", and the cap of {R['epochs']} epochs, not early stopping, ended {capped} of the {runs} training runs"
    sentences = [
        f"The task was sequence modelling with a Transformer: from tokens of a cheap calculation, predict the correction of each vibration "
        f"towards a second calculation, on my own corpus of {R['n_modes_total']:,} vibrations in {R['n_molecules']} molecules, split by "
        f"molecule into {R['splits']['train']} / {R['splits']['val']} / {R['splits']['test']} for training, validation and test.",
        f"The baseline was an encoder with two layers ({R['parameters']['baseline']:,} parameters); the one controlled change was four layers "
        f"({R['parameters']['4 layers']:,} parameters), everything else equal, {_seeds_phrase(R)} each.",
        f"On the test molecules the baseline predicts the band shifts of the ring in-plane vibrations to {ring['baseline']['diag']:.2f} cm⁻¹ "
        f"RMS against {ring['zero']['diag']:.2f} without correction, and those of the C–H out-of-plane vibrations to "
        f"{oop['baseline']['diag']:.2f} against {oop['zero']['diag']:.2f}.",
        f"{depth_verdict(rms)}: {_depth_detail(rms)}.",
        f"The unexpected outcome is that the couplings between vibrations were not learned: both models stay within "
        f"{coupling_gap(rms):.2f} cm⁻¹ of predicting no coupling.",
        challenge + ".",
    ]
    return f"{SUMMARY_HEADING}\n\n" + " ".join(sentences)
