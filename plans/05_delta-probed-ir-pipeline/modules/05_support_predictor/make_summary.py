#!/usr/bin/env python
"""Builds module_summary.docx (the Deep Learning Systems Analysis Report, under the one name the course gives it) in the Udacity APA 7
template (Rubrics/APA7_template.docx) with the nine sections the Module 05 instructions prescribe, then converts it to module_summary.pdf
with Word (COM automation through PowerShell). Run:  python make_summary.py

Every number in the text is read from a record: notebook/results.json (written by the executed notebook), the stored notebook it
belongs to, the earlier execution's record, the release manifest, the follow-up records and Module 04's results. The facts of the
comparison come from `m05/comparison_read.py`, the implementation the notebook's closing cells are written from. Where the wording of
a sentence depends on a number, the sentence is chosen by that number or the build stops (`need`), so a new execution of the notebook
cannot leave a false sentence standing. Citations are APA author-year; every source listed is cited and every citation is listed.

The record of a quick pipeline check is refused, and so is a results.json without `loss_curves` (an execution from before they were
recorded): the sentences on the learning rate, the batch size and the loss curves rest on them.
"""
import datetime
import json
import math
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.shared import Inches, Pt
from docx.text.paragraph import Paragraph

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import summary_format  # noqa: E402  the template's formatting, one implementation for every module's report

sys.path.insert(0, str(HERE / "m05"))   # the reading of the experiment's record (shared with the notebook's builder) and of the follow-ups
import comparison_read as cr  # noqa: E402
import followup_reads as reads  # noqa: E402

USAGE = "usage: python make_summary.py   (no arguments)"
TEMPLATE = HERE.parents[3] / "Rubrics" / "APA7_template.docx"
NB = HERE / "notebook"
FIG = NB / "figures"
OUT_DOCX = HERE / "module_summary.docx"
GLOSSARY = "https://github.com/thebreadishard/udacity-capstone-plan/blob/master/plans/05_delta-probed-ir-pipeline/modules/GLOSSARY.md"
DATA_URL = ("https://github.com/thebreadishard/udacity-capstone-plan/tree/master/plans/05_delta-probed-ir-pipeline/modules/"
            "05_support_predictor/data/corpus_release")
FAM = cr.FAMILY_WORDS
ORDER = ("ring-ip", "CH-oop", "CH-stretch", "other")
WORDS = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six"}
LOSS_FIGURE_INCHES = 4.2        # the two loss figures are narrower than the page: they hold one panel
BATCH_MOLECULES = 8             # SOURCE_FACTS checks it against the training cell
EARLIER_EXECUTION = datetime.date(2026, 10, 8)    # the earlier execution of the same experiment; its record carries this date in its name
FOLLOWUP_PERIOD = "between 23 September and 10 October 2026"    # the dates of the sections of notebook/followups.ipynb
# Observed on 13 December 2026 and held by no record: a second execution in the same environment gave a results.json equal to the byte.
# The two environments are the system Python (October) and a clean virtual environment (December); why they differ was not found.
REPEATED_EXECUTION = ("Repeated in the same environment, the later execution reproduced itself exactly; the two executions ran in different "
                      "Python environments, and the cause of the difference between them was not established.")
# What the text says about the architecture, the training and the evaluation is in no result record; these lines of the sources carry it.
SOURCE_FACTS = {
    NB / "make_notebook.py": [
        "nn.Linear(cfg.d_in, cfg.d_model), nn.GELU(), nn.Linear(cfg.d_model, cfg.d_model)", "self.norm = nn.LayerNorm(cfg.d_model)",
        "d_model: int = 64", "n_heads: int = 4", "d_ff: int = 256", "dropout: float = 0.1", "lr: float = 1e-3", "weight_decay: float = 1e-2",
        'activation="gelu", batch_first=True, norm_first=True',
        f"def train(cfg, seed, epochs=EPOCHS, bs={BATCH_MOLECULES}, patience=PATIENCE)", "PATIENCE = {cr.PATIENCE} ",
        "nn.utils.clip_grad_norm_(m.parameters(), 1.0)", "torch.optim.AdamW(", "THETA = 0.1 ", "n_layers=2)", "n_layers=4)",
        "hashlib.sha1(mol_id.encode())", '["block"] for m, _, _ in models]).mean(0)',
        "valid = maskb[:, :, None] & maskb[:, None, :] & ~eye", "score = torch.where(same, score, torch.zeros_like(score))"],
}


def need(condition: bool, reason: str) -> None:
    """Stop the build when a sentence of the report would no longer be true."""
    if not condition:
        raise SystemExit(f"make_summary: {reason}")


def required(value: Any, what: str) -> Any:
    """A follow-up number the report quotes; its record must exist."""
    if value is None:
        raise SystemExit(f"make_summary: the record for {what} is missing")
    return value


def read_json(path: Path) -> Any:
    need(path.is_file(), f"{path} is missing")
    return json.loads(path.read_text(encoding="utf-8"))


def count_word(count: int) -> str:
    """A small count as a word; a count the table does not hold stays a digit."""
    return WORDS.get(count, str(count))


def ordered(families: list[str]) -> list[str]:
    """Families in the order of the report's table."""
    return [k for k in ORDER if k in families]


def runs_phrase(count: int, total: int) -> str:
    return "every run" if count == total else f"{count_word(count)} of the {count_word(total)} runs"


def f1(x: float) -> str:
    return "—" if x is None or math.isnan(x) else f"{x:.1f}"


def f2(x: float) -> str:
    return "—" if x is None or math.isnan(x) else f"{x:.2f}"


def long_date(day: datetime.date) -> str:
    return f"{day.day} {day:%B} {day.year}"


if sys.argv[1:]:
    raise SystemExit(f"{USAGE}\nnot understood: {' '.join(sys.argv[1:])}")

for source, snippets in SOURCE_FACTS.items():
    source_text = source.read_text(encoding="utf-8")
    for snippet in snippets:
        need(snippet in source_text, f"{source.name} no longer holds {snippet!r}; the report's description of the model or the training is stale")

R = read_json(NB / "results.json")
need(not R["quick"], "notebook/results.json is the record of a quick pipeline check; the report is built from a full execution only")
cr.check_headlines(R)
need("loss_curves" in R, "notebook/results.json holds no loss_curves; execute the notebook again first (python notebook/make_notebook.py)")
STORED = read_json(NB / "deep_learning.ipynb")
LACKING = cr.stored_output_mismatches(cr.notebook_output_text(STORED), R)
need(not LACKING, f"results.json is not the record of the stored notebook's execution; its outputs lack {'; '.join(LACKING)}")
EXECUTED = cr.execution_date(STORED)
MAN = read_json(HERE / "data" / "corpus_release" / R["release"].replace(".npz", "_manifest.json"))
RELEASE = R["release"].removesuffix(".npz")
RMS = R["test_rms"]
AP = R["pair_ap"]
PARAMS = R["parameters"]
SPLITS = R["splits"]
N_SEEDS = len(R["seeds"])
need(set(RMS) == set(ORDER), "the families of results.json are not the four the report describes")
need(R["n_molecules"] == MAN["n_molecules"] == sum(SPLITS.values()), "molecule counts of results.json, the manifest and the split differ")
need(R["n_modes_total"] == sum(MAN["mode_counts_per_family"].values()), "the sample count of results.json is not the manifest's")
need(R["n_modes_total"] >= 1000, "fewer than the course's 1,000 samples")
need(MAN["d_in"] == 23, "the token is no longer 23 numbers; the report lists its parts")
N_SUBSTITUTED = sum(m["layer"] == "A2" for m in MAN["molecules"])     # layer A2: a ring system with one substituent
ATOMS = [m["n_atoms"] for m in MAN["molecules"]]
need({m["layer"] for m in MAN["molecules"]} == {"A", "A2"}, "the release holds another layer than A and A2; the report describes those two")

# ---- the comparison's verdicts, each decided by the numbers (m05/comparison_read.py)
BEATS_RULES = ordered(cr.beats_both_rules(RMS))
LOSES_TO_MEDIAN = ordered(cr.loses_to_median(RMS))
MEDIAN_BETTER = ordered(cr.median_strictly_better(RMS))
MEDIAN_TIED = [k for k in LOSES_TO_MEDIAN if k not in MEDIAN_BETTER]
need(len(BEATS_RULES) + len(LOSES_TO_MEDIAN) == len(ORDER), "a family in which the baseline beats the median rule but not the zero rule: unworded")
need(all(RMS[k]["family-median"]["diag"] < 0.5 * RMS[k]["zero"]["diag"] for k in LOSES_TO_MEDIAN),
     "a family lost to a median rule that itself explains little: the sentence on 'one constant per family' does not hold")
COUPLING_GAP = cr.coupling_gap(RMS)
DEEPER_BETTER, DEEPER_WORSE = (ordered(side) for side in cr.depth_sides(RMS))
DEPTH_FAMILY, DEPTH_GAP = cr.largest_depth_gap(RMS)
MORE_PARAMETERS = PARAMS["4 layers"] / PARAMS["baseline"] - 1
BEST_EPOCHS = [epoch for per_model in R["best_epochs"].values() for epoch in per_model]     # counted from 0 in the record
N_CAPPED, N_RUNS = cr.capped_runs(R)                                                        # runs that the cap ended, not early stopping
CAPPED_PER_MODEL = cr.capped_per_model(R)
need(AP["baseline"] > AP["resonance-rule"] and AP["4 layers"] > AP["resonance-rule"], "the pair head no longer beats the resonance rule")
need(max(AP["baseline"], AP["4 layers"]) < 0.5, "the report calls the pair head's ranking weak; its average precision is now above 0.5")

# ---- the earlier execution of the same experiment: how far two executions lie apart
R0 = read_json(NB / f"results_{EARLIER_EXECUTION.isoformat()}.json")
need(all(R0[key] == R[key] for key in ("release", "splits", "epochs", "seeds", "parameters")) and not R0["quick"],
     "the earlier execution's record is not of the same experiment (release, split, epochs, seeds or parameters differ)")
need(EXECUTED > EARLIER_EXECUTION, "the stored notebook was not executed after the earlier execution the report compares it with")
EXECUTION_SPREAD = cr.execution_spread(RMS, R0["test_rms"])
SAME_DIRECTION = ordered(cr.same_depth_direction(RMS, R0["test_rms"]))
BEYOND_SPREAD = [k for k in ORDER if abs(RMS[k]["4 layers"]["diag"] - RMS[k]["baseline"]["diag"]) > EXECUTION_SPREAD]

P3_ZERO, P3_BEST = cr.project3_errors(read_json(HERE.parent / "04_calibrated_harmonic" / "notebook" / "model_results.json"))


DEPTH_VERDICT = cr.depth_verdict(RMS, subject="four layers")     # the notebook's verdict, with the report's subject


def exceptions_text() -> str:
    """The families in which one constant per family does as well as the baseline or better; empty when there is none."""
    if not LOSES_TO_MEDIAN:
        return ""
    cases = "; ".join(f"{FAM[k]}: {f2(RMS[k]['family-median']['diag'])} for the family median, {f2(RMS[k]['baseline']['diag'])} for the baseline, "
                      f"{f2(RMS[k]['zero']['diag'])} for no correction" for k in LOSES_TO_MEDIAN)
    clauses = [f"{cr.family_phrase(fams)}, in which the family-median rule is {word}"
               for fams, word in ((MEDIAN_BETTER, "better than the network"), (MEDIAN_TIED, "as good as the network")) if fams]
    noun = "exception is" if len(LOSES_TO_MEDIAN) == 1 else "exceptions are"
    return (f" The {noun} {', and '.join(clauses)} ({cases}). There the two calculations differ mostly by one common offset, a single "
            "constant already describes it, and the network adds nothing to that constant.")


def shifts_text() -> str:
    """Finding on the band shifts: where the baseline beats both rules, and where one constant per family does as well."""
    examples = "; ".join(f"{FAM[k]} {f2(RMS[k]['baseline']['diag'])} cm⁻¹ against {f2(RMS[k]['zero']['diag'])} for no correction and "
                         f"{f2(RMS[k]['family-median']['diag'])} for the family median" for k in BEATS_RULES)
    return (f"The band shifts were learned. The baseline beats both rules that need no learning in {count_word(len(BEATS_RULES))} of the "
            f"{count_word(len(ORDER))} families (Table 1, Figure 3): {examples}." + exceptions_text())


def depth_sides_text() -> str:
    """In how many families the four-layer model is better and worse on the band shifts, and by how much at most."""
    sides = [f"{word} in {count_word(len(fams))} ({cr.listed([FAM[k] for k in fams])})"
             for word, fams in (("better", DEEPER_BETTER), ("worse", DEEPER_WORSE)) if fams]
    if not sides:
        return f"On the band shifts the four-layer model has the baseline's error in each of the {count_word(len(ORDER))} families"
    return (f"On the band shifts the four-layer model is {' and '.join(sides)} of the {count_word(len(ORDER))} families, by at most "
            f"{DEPTH_GAP:.2f} cm⁻¹ ({FAM[DEPTH_FAMILY]})")


def moved_epochs_text() -> str:
    """Which model's best epochs differ between the two executions, counted from 1; said as a clause that continues a sentence."""
    moved = [f"the best epochs of the {cr.RUN_WORDS[name]} runs moved from {cr.listed([str(epoch + 1) for epoch in R0['best_epochs'][name]])} "
             f"to {cr.listed([str(epoch + 1) for epoch in epochs])}" for name, epochs in R["best_epochs"].items() if epochs != R0["best_epochs"][name]]
    return ", and " + cr.listed(moved) if moved else ", with the same best epochs in every run"


def two_executions_text() -> str:
    """What the earlier execution of the same experiment says about the size of a difference between the two depths."""
    text = ("How far two executions of this experiment lie apart is shown by an earlier one. The same experiment with the same seeds, executed "
            f"on {long_date(EARLIER_EXECUTION)} (notebook/results_{EARLIER_EXECUTION.isoformat()}.json), differs from Table 1 by up to "
            f"{EXECUTION_SPREAD:.2f} cm⁻¹ in a cell of the table{moved_epochs_text()}. {REPEATED_EXECUTION} ")
    if not BEYOND_SPREAD:
        text += "The difference between two and four layers is within what the two executions differ by, in every family. "
    else:
        text += (f"The difference between two and four layers exceeds what the two executions differ by in "
                 f"{cr.family_phrase(BEYOND_SPREAD)}" + (" only" if len(BEYOND_SPREAD) < len(ORDER) else "") + ". ")
    if DEEPER_BETTER or DEEPER_WORSE:
        text += (f"Its direction is the same in both executions in {count_word(len(SAME_DIRECTION)) if SAME_DIRECTION else 'none'} of the "
                 f"{count_word(len(ORDER))} families. ")
    return text


def depth_text() -> str:
    """Finding on the controlled change, read beside the earlier execution, with the trade-off and the notebook's sentence on what to keep."""
    trade_off = (f"The trade-off is capacity against data: the deeper model has {PARAMS['4 layers']:,} parameters against "
                 f"{PARAMS['baseline']:,}, {MORE_PARAMETERS:.0%} more to store and to train, for {SPLITS['train']} training molecules. ")
    return (f"Depth: {DEPTH_VERDICT}. {depth_sides_text()}; the pair head's average precision is {AP['4 layers']:.2f} against "
            f"{AP['baseline']:.2f}. " + two_executions_text() + trade_off + cr.configuration_to_keep(R))


def unequal_lengths_text() -> str:
    """Which model's runs the cap ended, when the two models were not trained equally long; empty otherwise."""
    if len({count for count, _ in CAPPED_PER_MODEL.values()}) < 2:
        return ""
    parts = [f"{count_word(count) if count else 'none'} of the {count_word(total)} {cr.RUN_WORDS[name]} runs"
             for name, (count, total) in CAPPED_PER_MODEL.items()]
    return f" The cap ended {cr.listed(parts)}, so the two models were not trained equally long."


def epochs_text() -> str:
    """Finding on the training itself: whether early stopping or the epoch cap ended the runs, and what the curves show."""
    first, last = min(BEST_EPOCHS) + 1, max(BEST_EPOCHS) + 1
    curves = " " + cr.validation_note(R)
    if N_RUNS == N_CAPPED:
        return (f"Training: the cap ended every run. The best validation loss fell in epochs {first} to {last} of {R['epochs']}, counted from "
                f"1, in all {count_word(N_RUNS)} runs (Figures 1 and 2), so early stopping with a patience of {cr.PATIENCE} epochs ended no run "
                "and both models may be slightly under-trained. The comparison between them stays fair, because both ran under the same cap."
                + curves)
    if N_CAPPED == 0:
        return (f"Training: early stopping ended every run. The best validation loss fell in epochs {first} to {last} of {R['epochs']}, "
                "counted from 1 (Figures 1 and 2)." + curves)
    return (f"Training: early stopping ended {count_word(N_RUNS - N_CAPPED)} of the {count_word(N_RUNS)} runs and the cap of {R['epochs']} "
            f"epochs ended {count_word(N_CAPPED)}.{unequal_lengths_text()} The best validation loss fell in epochs {first} to {last}, counted "
            f"from 1 (Figures 1 and 2); a best epoch within the last {cr.PATIENCE} of the cap means that run might have improved further."
            + curves)


def optimiser_text() -> str:
    """Learning rate and batch size, each with what this experiment's own loss curves show of it."""
    updates = math.ceil(SPLITS["train"] / BATCH_MOLECULES)
    fell, steps = cr.training_fall_steps(R, "baseline")
    first, best = cr.validation_fall(R, "baseline")
    return (f"with a weight decay of 1e-2 and a learning rate of 1e-3, at which the baseline's training loss fell in {fell} of {steps} "
            f"steps from one epoch to the next (Figure 1), and batches of {BATCH_MOLECULES} molecules, which give {updates} weight updates per "
            f"epoch on the {SPLITS['train']} training molecules and brought the baseline's validation loss from {first:.1f} in the first epoch "
            f"to {best:.1f} at its best")


doc, TEMPLATE_FORMAT = summary_format.open_template(TEMPLATE)


def para(text: str = "", bold: bool = False, center: bool = False, indent_first: bool = True) -> Paragraph:
    p = doc.add_paragraph()
    if center:
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if not indent_first:
        p.paragraph_format.first_line_indent = Pt(0)
    p.add_run(text).bold = bold
    return p


def heading(text: str) -> None:
    para(text, bold=True, center=True, indent_first=False)  # centred, as the template's headings


def figure(name: str, number: int, title: str, note: str = "", width: float = summary_format.FIGURE_WIDTH_INCHES) -> None:
    summary_format.add_figure(doc, FIG / name, summary_format.Caption(number, title, note), width_inches=width)


# ---- title page (APA 7 student paper)
TITLE = "Can a Transformer Learn How One Calculation of a Molecule's Vibrations Differs From Another? A Controlled Comparison of Encoder Depth"
for _ in range(6):
    para(indent_first=False)
para(TITLE, bold=True, center=True, indent_first=False)
para(indent_first=False)
para("Frederic Petrignani", center=True, indent_first=False)
para("Udacity AI Mastery Capstone", center=True, indent_first=False)
para("Deep Learning Systems: the course's Project 4 (my Module 05)", center=True, indent_first=False)
para("Deep Learning Systems Analysis Report", center=True, indent_first=False)
para(long_date(EXECUTED), center=True, indent_first=False)    # one date: the day the notebook this report reads was executed
doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
para(TITLE, bold=True, center=True, indent_first=False)  # the template repeats the title above the text

heading("Report Overview")
para("I addressed a supervised learning problem on sequences: predicting, for every vibration of a molecule, how an inexpensive "
     "quantum-chemical calculation of that vibration must be corrected to agree with a second calculation. The dataset is my own corpus of "
     f"computed molecular force fields (release {RELEASE}), {R['n_modes_total']:,} samples (vibrations) in {R['n_molecules']} molecules, public in the "
     f"submitted repository and in my planning repository on GitHub ({DATA_URL}). The model is an encoder-only Transformer (Vaswani et al., 2017) "
     "implemented in PyTorch (Paszke et al., 2019), with two encoder layers in the baseline and four in the one controlled change. On "
     f"{SPLITS['test']} test molecules the baseline learned how far the bands shift (ring in-plane vibrations: "
     f"{f2(RMS['ring-ip']['baseline']['diag'])} cm⁻¹ against {f2(RMS['ring-ip']['zero']['diag'])} uncorrected), the couplings between "
     f"vibrations were not learned, and {DEPTH_VERDICT}.")

heading("For Readers Without Chemistry")
para("A molecule absorbs infrared light at particular frequencies. Each is called a band, and its position is given in the unit cm⁻¹. The "
     "positions follow from a table of spring stiffnesses between the molecule's atoms, the Hessian; each band belongs to one vibration of the "
     "molecule (a normal mode). An inexpensive calculation gives that table with systematic errors. An expensive one, of the kind called coupled "
     "cluster, is far more accurate but affordable only for small molecules. My capstone trains a network to predict the difference between "
     "two such tables, so that the expensive calculation is needed for a few molecules only. In this project both tables are inexpensive ones, "
     "two variants of density-functional theory (DFT) named B3LYP (Becke, 1993; Stephens et al., 1994) and ωB97X (Chai & Head-Gordon, 2008): "
     "such differences can be computed for hundreds of molecules, and "
     "they show whether a difference of this kind can be learned at all. Every error of this experiment is therefore measured against another "
     "calculation, not against a laboratory, on molecules the network never saw and per kind of vibration (a family: C–H stretch, C–H "
     "out-of-plane bend, ring in-plane, other). The correction has two parts: how far each band shifts, and the couplings. A coupling says "
     "how much two vibrations of the first calculation mix when the second calculation is used; it moves bands and shares intensity between "
     "them.")
para("This project follows the course's Project 3 (my Module 04), in which three models could not learn the mismatch between a published library "
     f"of computed spectra and laboratory measurements: the mean absolute error went from {P3_ZERO:.2f} to {P3_BEST:.2f} cm⁻¹ at best. This "
     "project learns a cleaner target, a difference between two calculations, which holds no measurement conditions and no wrongly paired "
     f"bands. A one-page glossary accompanies the modules ({GLOSSARY}).")

heading("Dataset and Task Description")
para(f"What the data represent. Each of the {R['n_molecules']} molecules was computed twice on the same geometry with the quantum-chemistry "
     "program psi4 (Smith et al., 2020): its Hessian at the B3LYP/6-31G* level and at the ωB97X/6-31G* level. The first calculation gives the molecule's "
     f"vibrations and with them the input, one token of {MAN['d_in']} numbers per vibration: its frequency, its family, the shares of carbon, "
     "hydrogen, nitrogen and oxygen in the motion, how localised and how far out of the molecular plane the motion is, and twelve classes for "
     "the kinds of hydrogen and carbon atoms that move. The difference between the two Hessians gives the label: a correction matrix K in cm⁻¹ "
     "in the basis of those vibrations. Its diagonal element K_ii is the first-order shift of band i, its shift before any coupling is taken "
     "into account; an off-diagonal element K_ij is the coupling between vibrations i and j. The network predicts the family blocks: the parts "
     "of K whose rows and columns are vibrations of one family.")
para("Size. A sample is one vibration: a token with its row of the correction matrix as label, as every token carries its own label in the "
     f"token-level labelling of text. Release {RELEASE} holds {R['n_modes_total']:,} samples in {R['n_molecules']} molecules of up to "
     f"{MAN['max_modes']} vibrations each ({', '.join(f'{FAM[k]} {v:,}' for k, v in MAN['mode_counts_per_family'].items())}), above the "
     f"course's minimum of 1,000 samples. The molecules are aromatic and have {min(ATOMS)} to {max(ATOMS)} atoms; {N_SUBSTITUTED} of them carry "
     "one substituent on a ring system.")
para("How the data support the task. A molecule is one sequence of tokens of variable length, and its labels are statements about pairs of "
     "tokens, because the label of a vibration involves the other vibrations of the same molecule. Self-attention relates every token to every "
     "other in one layer (Vaswani et al., 2017), which makes a Transformer the fitting model type.")
para(f"Source. The data are public, in the submitted repository with a manifest of checksums and at {DATA_URL}. They are not synthetic: "
     "they are the output of a quantum-chemistry program for real molecules, the kind of computed reference data this field publishes and "
     "trains on, not drawn from a generative model and not AI-generated. They are not reused: my earlier capstone projects used NASA's PAH "
     "database and laboratory spectra from NIST.")
para(f"Split. The split is by molecule ({SPLITS['train']} for training, {SPLITS['val']} for validation, {SPLITS['test']} for testing, assigned "
     "by a hash of the molecule's identifier), never by vibration. The vibrations of one molecule share that molecule's systematic difference, "
     "so a split by vibration would place a molecule on both sides and reward memorising it; holding out whole groups is the appropriate "
     "design for data with this structure (Roberts et al., 2017).")

heading("Model Architecture and Design Decisions")
para(f"The baseline has three parts. The token embedding turns the {MAN['d_in']} numbers of a vibration into a vector of width 64 with a linear "
     "layer, a GELU activation (Hendrycks & Gimpel, 2016), a second linear layer and a layer normalisation (Ba et al., 2016). Two learned "
     "molecule tokens, for charge and spin multiplicity, join the sequence, so that ions can be added later without a change of architecture. No "
     "positional encoding is added: the order of the vibrations in the sequence carries no information, and each token already carries its "
     "frequency.")
para("The backbone is an encoder-only Transformer (Vaswani et al., 2017) with two layers, four attention heads, a feed-forward width of 256 "
     "and dropout of 0.1 (Srivastava et al., 2014). The normalisation is placed before each sub-layer, an arrangement whose gradients are "
     "well-behaved at initialisation, so that it trains without the learning-rate warm-up that the original arrangement needs (Xiong et al., "
     "2020). Self-attention suits the task because a coupling is a statement about two vibrations at once. A recurrent network reads its input "
     "in an order and its result depends on that order, which the vibrations do not have, and a convolution would impose a locality in "
     "frequency that couplings do not respect. An encoder alone is enough, because the output is one value per pair of input tokens and no new "
     "sequence is generated.")
para("Two output heads read the resulting vectors. The block head writes the correction matrix in cm⁻¹ inside each family: a diagonal element "
     "K_ii from the vector of vibration i alone, and a coupling K_ij from the vectors of the two vibrations with their frequency difference. It "
     "is a regression, so its last layers are linear with no activation. "
     "The pair head writes one logit per pair for 'this pair carries a large correction' (at least a tenth of the molecule's largest shift): a "
     "binary classification. The loss is the mean squared error over the family-block elements plus a binary cross-entropy in which the rare "
     "positive class is weighted by its rarity, the standard losses for a regression and for a binary classification (Goodfellow et al., "
     f"2016). Training uses AdamW (Loshchilov & Hutter, 2019) {optimiser_text()}. Gradients are clipped at norm 1 (Pascanu et al., 2013), "
     f"and a run lasts at most {R['epochs']} epochs, with early stopping on the validation loss (Prechelt, 1998) at a patience of "
     f"{cr.PATIENCE} epochs. Each "
     f"configuration is trained with {count_word(N_SEEDS)} seed{'s' if N_SEEDS > 1 else ''}"
     + (", and the reported prediction is the mean over the resulting networks, an ensemble of networks that differ in their random "
        "initialisation and in the order of the training data (Lakshminarayanan et al., 2017). " if N_SEEDS > 1 else ". ")
     + f"The model is small on purpose ({PARAMS['baseline']:,} parameters): the corpus holds hundreds of molecules, not millions, and the "
     "physics enters through the tokens, as features computed from the first calculation.")
figure("figure2_baseline.png", 1, "Training and Validation Loss per Epoch for the Baseline", "One pair of curves per seed.",
       width=LOSS_FIGURE_INCHES)

heading("Experimental Comparison")
para(f"Exactly one aspect was changed: the depth of the backbone, from two to four encoder layers ({PARAMS['4 layers']:,} parameters against "
     f"{PARAMS['baseline']:,}). Tokens, heads, width, dropout, optimiser, learning rate, batch size, epoch cap, early-stopping rule, split and "
     "seeds were identical. The change is a meaningful one for this task. The label couples every vibration of a family with every other; one "
     "attention layer relates pairs of vibrations, and each further layer relates what the layer below found. If the corrections are governed "
     "by longer chains of interaction (a substituent changes a ring vibration, which changes a C–H bend), depth should help. If the tokens "
     f"already carry what matters, the added layers only add parameters that fit the {SPLITS['train']} training molecules more closely without "
     "a gain on unseen ones, the overfitting that dropout and early stopping are meant to limit (Goodfellow et al., 2016; Prechelt, 1998; "
     "Srivastava et al., 2014). Each layer also adds parameters and computing time, so the answer matters for the design of the larger system. "
     "Task, split, seeds and this one change were pre-registered, that is, written down before the first run. The training departs from "
     f"that plan in three places, which the notebook names: batches of {BATCH_MOLECULES} molecules instead of 32, early stopping on the "
     "validation loss instead of the pair head's average precision, and class weights taken per batch instead of over the training set. "
     "The plan also held a second comparison, a learned against a structural prior, which this experiment does not run.")
figure("figure3_4layers.png", 2, "Training and Validation Loss per Epoch for Four Layers", "One pair of curves per seed.",
       width=LOSS_FIGURE_INCHES)

heading("Results and Interpretation")
para(f"The baseline learned the band shifts and did not learn the couplings, and {DEPTH_VERDICT}. Table 1 holds the execution of the "
     f"notebook of {long_date(EXECUTED)}. Every number is a root-mean-square error on the {SPLITS['test']} test molecules against the ωB97X "
     "calculation, read beside two rules that need no learning: the zero rule (no correction) and the family-median rule (every vibration "
     "gets the median shift of its family in the training set, and no coupling).")
rows = [[FAM[k], f2(RMS[k]["zero"]["diag"]), f2(RMS[k]["family-median"]["diag"]), f2(RMS[k]["baseline"]["diag"]), f2(RMS[k]["4 layers"]["diag"]),
         f2(RMS[k]["zero"]["coup"]), f2(RMS[k]["baseline"]["coup"]), f2(RMS[k]["4 layers"]["coup"])] for k in ORDER]
summary_format.add_table(doc, ["Family", "Shifts: Zero rule", "Family median", "Baseline", "4 layers", "Couplings: Zero", "Baseline", "4 layers"], rows,
                         summary_format.Caption(1, "Root-Mean-Square Error on the Test Molecules",
                                                "In cm⁻¹, against the ωB97X calculation. Band shifts are the diagonal of the block, couplings the "
                                                "off-diagonal."))
para(shifts_text())
para(f"The couplings were not learned, and this is the specific behaviour of the model I did not expect. In every family both networks have the "
     f"error of the zero rule to within {COUPLING_GAP:.2f} cm⁻¹ (ring in-plane: {RMS['ring-ip']['baseline']['coup']:.2f} for the baseline against "
     f"{RMS['ring-ip']['zero']['coup']:.2f}; Figure 3, right-hand panel). A network that had learned part of the couplings would lie clearly "
     "below the zero rule; these networks predict almost no coupling at all. The work that followed traced this to the way the target is "
     "written, not to the size of the network (see What Followed). The pair head, which only has to say which pairs carry a large correction, "
     f"does better than the physical rule it is compared with: an average precision of {AP['baseline']:.2f} against {AP['resonance-rule']:.2f} "
     "for a rule that ranks the pairs of one family by how close their frequencies lie and gives every pair of two different families the "
     "score zero. Average precision is the fitting metric when positives are rare (Saito & Rehmsmeier, 2015); a perfect ranking scores 1, so "
     "this ranking is still weak.")
para(depth_text())
para(epochs_text())
figure("fig4_test_errors.png", 3, "Test Error per Family for the Two Rules and the Two Configurations",
       "Left: band shifts. Right: couplings. In cm⁻¹.")

heading("Limitations and Risks")
U1 = read_json(NB / "results_followup.json")
need(U1["screen"]["above_100"] == 1 and U1["benzene_split"] == "train", "benzene is no longer the one faulty label, in the training split")
para("Dataset. The target is a stand-in: the difference between two inexpensive calculations, not the correction towards the expensive one that "
     f"the capstone is after. The corpus is small ({R['n_molecules']} molecules) and narrow (aromatic molecules of at most {max(ATOMS)} atoms), "
     f"and every number of Table 1 rests on {SPLITS['test']} test molecules, without a confidence interval. One label was later found to be "
     "faulty: the corpus Hessian of benzene, a training molecule, disagreed with a second calculation by up to "
     f"{U1['benzene_check']['max_freq_disagreement_cm']:.0f} cm⁻¹ (see What Followed). The family of a vibration comes from a rule on its "
     "frequency and motion, so a vibration that the rule misplaces is trained and scored in the wrong block.")
cap_sentence = (f"The epoch cap ended {runs_phrase(N_CAPPED, N_RUNS)}, so the errors may be higher than the architecture allows; the audit of "
                "the cap is reported in What Followed. " if N_CAPPED else "")
seed_sentence = (f"The {count_word(N_SEEDS)} seeds are averaged into one prediction, so the spread between seeds is not shown; the one measure "
                 f"of how far two executions lie apart is the earlier one, which differs by up to {EXECUTION_SPREAD:.2f} cm⁻¹. " if N_SEEDS > 1
                 else "One seed was trained, so nothing is known about the spread between seeds. ")
para("Architecture, training and evaluation. The target is written per pair of vibrations, a form in which the couplings were not learned, so "
     "the model predicts band shifts only. " + cap_sentence + "One validation split serves both early stopping and the choice of the best "
     "epoch, and the split is a single one, not a cross-validation. " + seed_sentence + "The band shifts are first-order shifts, not final "
     "corrected frequencies, and the pair head's positives are rare, which makes its average precision a noisy number on so few molecules.")

heading("Ethical and Responsible Use")
para("The data are computed properties of molecules and hold no personal information; code and data are released openly. The specific risk of "
     "this model is misplaced trust. A corrected spectrum looks like the result of a better calculation, and its user cannot see where the "
     f"network is outside the range it was trained on: aromatic molecules of at most {max(ATOMS)} atoms, a selection bias of the corpus. "
     "Computed infrared spectra are used to identify molecules, for example in astronomical observations, and a correction that is wrong "
     "without warning can support a wrong identification. In this report every prediction therefore stands beside the uncorrected calculation "
     "and the two simple rules it must beat, and every error names its yardstick; a released model would carry a model card stating the kinds "
     "of molecules it was trained and tested on (Mitchell et al., 2019). A second, smaller concern is the energy that computing consumes, "
     "documented for the training of large language models (Strubell et al., 2019): here every label is a quantum-chemical calculation, and "
     "enlarging the corpus repeats that computing cost.")

heading("Future Improvements")
future = ["More molecules, and molecules of other kinds: larger ring systems, ions (the charge and multiplicity tokens exist for them) and other "
          "substituents, with the error plotted against the number of training molecules to see whether the data or the model is the limit.",
          "A target in local coordinates: the correction written per pair of nearby bonds and angles, so that a coupling belongs to a place in "
          "the molecule and can be learned.",
          "Labels from the expensive calculation for a small number of molecules, so that the network learns the correction the capstone is "
          "after and not its stand-in."]
if N_CAPPED:
    future.insert(0, f"A longer epoch cap: the cap of {R['epochs']} epochs ended {runs_phrase(N_CAPPED, N_RUNS)}; the audit of the cap at a "
                     "hundred epochs is reported in What Followed.")
para("These are the next steps as seen from this experiment, with more time, data and computing resources; What Followed reports which of them "
     "were since taken. " + " ".join(f"({number}) {step}" for number, step in enumerate(future, start=1)))

heading("What Followed")
U2 = read_json(NB / "results_followup2.json")
U5 = read_json(NB / "results_followup5.json")
E7, CC_NEAR, CC_WIDER = U1["e7"], U2["e8"]["pattern_c_cc"]["dH_residual_ratio"], U2["e8"]["pattern_d_cc_mask"]["dH_residual_ratio"]
PAIR_MODEL = required(reads.record("E7_rungB_2026-09-23_analytic.json"), "the pair model in local coordinates")
EQUIVARIANT = "E7_rungC_carried_kd_750_saved_2026-10-02"
EQ = required(reads.record(f"{EQUIVARIANT}.json"), "the equivariant network on 750 molecules")
eq_seen = required(reads.seed_mean(EQUIVARIANT, EQ["pool"], "a", "corrected_freq_rms"), "the equivariant network, test molecules")
eq_new = required(reads.seed_mean(EQUIVARIANT, EQ["pool"], "b", "corrected_freq_rms"), "the equivariant network, unseen ring systems")
eq_zero = required(reads.seed_mean(EQUIVARIANT, EQ["pool"], "a", "corrected_freq_rms_zero_rule"), "the equivariant network, no correction")
eq_ratio = required(reads.seed_mean(EQUIVARIANT, EQ["pool"], "a", "coupling_ratio"), "the equivariant network, couplings")
EQ_SET_ASIDE = {len(seed["inner_val_ids"]) for seed in EQ["curve"][str(EQ["pool"])]["per_seed"]}
moved = max(abs(U5["test_rms"][k][m][part] - U5["test_rms_cap30"][k][m][part]) for k in U5["test_rms"] for m in U5["test_rms"][k]
            for part in ("diag", "coup"))
audit_epochs = [epoch + 1 for per_model in U5["best_epochs"].values() for epoch in per_model]
need("equivariant" in EQ["model"] and E7["ratio_a"][-1] < 1 and eq_ratio < E7["ratio_a"][-1] and CC_WIDER < CC_NEAR < 0.5,
     "a follow-up record no longer supports its sentence in 'What Followed'")
need(PAIR_MODEL["readings"]["ratio_a_full"] == E7["ratio_a"][-1] and PAIR_MODEL["pool"] == E7["sizes"][-1],
     "the pair model's record is not the one results_followup.json quotes")
need(len(EQ_SET_ASIDE) == 1, "the equivariant network's seeds set aside different numbers of molecules for early stopping")
need(max(audit_epochs) <= U5["epochs_cap"] - U5["patience"] and U5["test_rms_cap30"]["ring-ip"]["baseline"] == R0["test_rms"]["ring-ip"]["baseline"],
     "the epoch-cap audit did not end by early stopping, or was not run against the execution the report names")
para("The experiment left one thing open: the band shifts were learned, the couplings were not. The weeks that followed answered why. "
     "The couplings had been written per pair of vibrations of the whole molecule, a form in which these networks did not learn them. Written "
     "per pair of nearby bonds and angles, a coupling belongs to a place in the molecule, and it was learned. Three steps showed it. Steps "
     "(1) and (3) are measured as above, ωB97X against B3LYP on molecules held out from training; step (2) is a property of one molecule, "
     "benzene.")
para("(1) The couplings can be learned in local coordinates. A small feed-forward network on pairs of nearby bonds and angles, trained on "
     f"{E7['sizes'][-1]} molecules, brought the ring-coupling error on {len(PAIR_MODEL['holdout_a'])} test molecules to "
     f"{E7['ratio_a'][-1]:.2f} of the zero rule's; the Transformer above stayed at the zero rule. (2) The correction is largely local. For "
     "benzene, computed with coupled cluster (the expensive, far more accurate calculation), a pattern of nearby pairs leaves "
     f"{CC_NEAR:.0%} of the root-mean-square of the correction matrix unexplained, and a wider pattern {CC_WIDER:.0%}. (3) An equivariant "
     "network, one whose output turns with the molecule (Batzner et al., 2022), was trained with the local target on a pool of "
     f"{EQ['pool']} molecules, {next(iter(EQ_SET_ASIDE))} of them set aside for early stopping. It reached {eq_seen:.1f} cm⁻¹ in corrected "
     f"frequency against {eq_zero:.1f} uncorrected on {len(EQ['holdout_a'])} test molecules, and {eq_new:.1f} on {len(EQ['holdout_b'])} test "
     f"molecules whose ring systems were absent from training; its ring-coupling error was {eq_ratio:.2f} of the zero rule's. This is the "
     "route the capstone's network took.")
SCREEN = read_json(HERE / "data" / "second_route" / "corpus_screen_2026-09-23.json")
SCREENED = {row["id"] for row in SCREEN["rows"]}
RELEASED = {m["id"] for m in MAN["molecules"]}
need(len(SCREENED) == U1["screen"]["n"] and RELEASED <= SCREENED, "the screen's record is not the one results_followup.json counts")
LEFT_OUT, OTHER_REASONS = {row[0] for row in MAN["skipped"]}, {row[1] for row in MAN["skipped"]} - {"imaginary"}
need(SCREENED - RELEASED == LEFT_OUT and not OTHER_REASONS,
     "the screened molecules outside the release are no longer the ones the release left out for an imaginary frequency")
para(f"Two checks on the experiment itself. A screen of the {len(SCREENED)} molecules computed by then (this release holds the "
     f"{len(RELEASED)} of them without an imaginary frequency) "
     "for an unusually large difference between the two calculations flagged benzene alone above 100 cm⁻¹; "
     f"computing benzene a second way confirmed that the corpus value was wrong, by up to {U1['benzene_check']['max_freq_disagreement_cm']:.0f} "
     "cm⁻¹. With the label replaced and the baseline retrained, the ring in-plane error was "
     f"{U1['test_rms_diag_corrected']['ring-ip']['baseline_retrained']:.1f} cm⁻¹, against {R0['test_rms']['ring-ip']['baseline']['diag']:.1f} "
     f"before. And the epoch cap was audited at {U5['epochs_cap']}: the best epochs moved to {min(audit_epochs)}–{max(audit_epochs)}, early "
     f"stopping ended every run, and no test error moved by more than {moved:.2f} cm⁻¹. The follow-ups were run {FOLLOWUP_PERIOD}; where "
     f"one compares with this experiment it uses the execution of {long_date(EARLIER_EXECUTION)}, not the one of Table 1. Their dated record "
     "is notebook/followups.ipynb, outside the graded experiment.")

heading("Use of AI Assistance")
para("All code and text of this module, this report included, were written with Claude (Anthropic), an AI assistant, under my direction. "
     "What is mine: the question, the choice of the data, the decisions along the way, and the review of the "
     "code, the outputs and the text. Every number in this report is read from a result file by the script that builds it, and the text was "
     "revised against the notebook's actual outputs.")

heading("References")
# In-text citation -> the reference. Both directions are checked: every source listed is cited, and every citation in the text is listed.
REFS = {
    "Ba et al., 2016":
        "Ba, J. L., Kiros, J. R., & Hinton, G. E. (2016). Layer normalization (arXiv:1607.06450). arXiv. https://arxiv.org/abs/1607.06450",
    "Batzner et al., 2022":
        "Batzner, S., Musaelian, A., Sun, L., Geiger, M., Mailoa, J. P., Kornbluth, M., Molinari, N., Smidt, T. E., & Kozinsky, B. (2022). "
        "E(3)-equivariant graph neural networks for data-efficient and accurate interatomic potentials. Nature Communications, 13(1), Article 2453. "
        "https://doi.org/10.1038/s41467-022-29939-5",
    "Becke, 1993":
        "Becke, A. D. (1993). Density-functional thermochemistry. III. The role of exact exchange. The Journal of Chemical Physics, 98(7), "
        "5648–5652. https://doi.org/10.1063/1.464913",
    "Chai & Head-Gordon, 2008":
        "Chai, J.-D., & Head-Gordon, M. (2008). Systematic optimization of long-range corrected hybrid density functionals. The Journal of "
        "Chemical Physics, 128(8), Article 084106. https://doi.org/10.1063/1.2834918",
    "Goodfellow et al., 2016":
        "Goodfellow, I., Bengio, Y., & Courville, A. (2016). Deep learning. MIT Press. https://www.deeplearningbook.org",
    "Hendrycks & Gimpel, 2016":
        "Hendrycks, D., & Gimpel, K. (2016). Gaussian error linear units (GELUs) (arXiv:1606.08415). arXiv. https://arxiv.org/abs/1606.08415",
    "Lakshminarayanan et al., 2017":
        "Lakshminarayanan, B., Pritzel, A., & Blundell, C. (2017). Simple and scalable predictive uncertainty estimation using deep ensembles. "
        "Advances in Neural Information Processing Systems, 30. "
        "https://proceedings.neurips.cc/paper/2017/hash/9ef2ed4b7fd2c810847ffa5fa85bce38-Abstract.html",
    "Loshchilov & Hutter, 2019":
        "Loshchilov, I., & Hutter, F. (2019, May 6–9). Decoupled weight decay regularization [Conference paper]. 7th International Conference on "
        "Learning Representations, New Orleans, LA, United States. https://arxiv.org/abs/1711.05101",
    "Mitchell et al., 2019":
        "Mitchell, M., Wu, S., Zaldivar, A., Barnes, P., Vasserman, L., Hutchinson, B., Spitzer, E., Raji, I. D., & Gebru, T. (2019). Model cards "
        "for model reporting. In Proceedings of the Conference on Fairness, Accountability, and Transparency (pp. 220–229). ACM. "
        "https://doi.org/10.1145/3287560.3287596",
    "Pascanu et al., 2013":
        "Pascanu, R., Mikolov, T., & Bengio, Y. (2013). On the difficulty of training recurrent neural networks. In Proceedings of the 30th "
        "International Conference on Machine Learning (pp. 1310–1318). PMLR. "
        "https://proceedings.mlr.press/v28/pascanu13.html",
    "Paszke et al., 2019":
        "Paszke, A., Gross, S., Massa, F., Lerer, A., Bradbury, J., Chanan, G., Killeen, T., Lin, Z., Gimelshein, N., Antiga, L., Desmaison, A., "
        "Köpf, A., Yang, E., DeVito, Z., Raison, M., Tejani, A., Chilamkurthy, S., Steiner, B., Fang, L., . . . Chintala, S. (2019). PyTorch: An "
        "imperative style, high-performance deep learning library. Advances in Neural Information Processing Systems, 32. "
        "https://proceedings.neurips.cc/paper/2019/hash/bdbca288fee7f92f2bfa9f7012727740-Abstract.html",
    "Prechelt, 1998":
        "Prechelt, L. (1998). Early stopping — but when? In G. B. Orr & K.-R. Müller (Eds.), Neural networks: Tricks of the trade (pp. 55–69). "
        "Springer. https://doi.org/10.1007/3-540-49430-8_3",
    "Roberts et al., 2017":
        "Roberts, D. R., Bahn, V., Ciuti, S., Boyce, M. S., Elith, J., Guillera-Arroita, G., Hauenstein, S., Lahoz-Monfort, J. J., Schröder, B., "
        "Thuiller, W., Warton, D. I., Wintle, B. A., Hartig, F., & Dormann, C. F. (2017). Cross-validation strategies for data with temporal, "
        "spatial, hierarchical, or phylogenetic structure. Ecography, 40(8), 913–929. https://doi.org/10.1111/ecog.02881",
    "Saito & Rehmsmeier, 2015":
        "Saito, T., & Rehmsmeier, M. (2015). The precision-recall plot is more informative than the ROC plot when evaluating binary classifiers "
        "on imbalanced datasets. PLOS ONE, 10(3), Article e0118432. https://doi.org/10.1371/journal.pone.0118432",
    "Smith et al., 2020":
        "Smith, D. G. A., Burns, L. A., Simmonett, A. C., Parrish, R. M., Schieber, M. C., Galvelis, R., Kraus, P., Kruse, H., Di Remigio, R., "
        "Alenaizan, A., James, A. M., Lehtola, S., Misiewicz, J. P., Scheurer, M., Shaw, R. A., Schriber, J. B., Xie, Y., Glick, Z. L., "
        "Sirianni, D. A., . . . Sherrill, C. D. (2020). Psi4 1.4: Open-source software for high-throughput quantum chemistry. The Journal of "
        "Chemical Physics, 152(18), Article 184108. https://doi.org/10.1063/5.0006002",
    "Srivastava et al., 2014":
        "Srivastava, N., Hinton, G., Krizhevsky, A., Sutskever, I., & Salakhutdinov, R. (2014). Dropout: A simple way to prevent neural networks "
        "from overfitting. Journal of Machine Learning Research, 15(56), 1929–1958. https://jmlr.org/papers/v15/srivastava14a.html",
    "Stephens et al., 1994":
        "Stephens, P. J., Devlin, F. J., Chabalowski, C. F., & Frisch, M. J. (1994). Ab initio calculation of vibrational absorption and "
        "circular dichroism spectra using density functional force fields. The Journal of Physical Chemistry, 98(45), 11623–11627. "
        "https://doi.org/10.1021/j100096a001",
    "Strubell et al., 2019":
        "Strubell, E., Ganesh, A., & McCallum, A. (2019). Energy and policy considerations for deep learning in NLP. In Proceedings of the 57th "
        "Annual Meeting of the Association for Computational Linguistics (pp. 3645–3650). Association for Computational Linguistics. "
        "https://doi.org/10.18653/v1/P19-1355",
    "Vaswani et al., 2017":
        "Vaswani, A., Shazeer, N., Parmar, N., Uszkoreit, J., Jones, L., Gomez, A. N., Kaiser, Ł., & Polosukhin, I. (2017). Attention is all you "
        "need. Advances in Neural Information Processing Systems, 30. "
        "https://proceedings.neurips.cc/paper/2017/hash/3f5ee243547dee91fbd053c1c4a845aa-Abstract.html",
    "Xiong et al., 2020":
        "Xiong, R., Yang, Y., He, D., Zheng, K., Zheng, S., Xing, C., Zhang, H., Lan, Y., Wang, L., & Liu, T.-Y. (2020). On layer normalization in the "
        "Transformer architecture. In Proceedings of the 37th International Conference on Machine Learning (pp. 10524–10533). PMLR. "
        "https://proceedings.mlr.press/v119/xiong20b.html",
}
# A citation in the text: 'Name et al., 2017', 'Name & Name, 2016' or 'Name, 1998' (a line break of the source inside it is a space here).
CITATION = re.compile(r"[A-Z][A-Za-zÀ-ž-]+(?: et al\.| & [A-Z][A-Za-zÀ-ž-]+)?, \d{4}")
BODY = "\n".join(p.text for p in doc.paragraphs)
need(list(REFS) == sorted(REFS), "the references are not in alphabetical order")
UNLISTED = sorted(set(CITATION.findall(BODY)) - set(REFS))
need(not UNLISTED, f"cited in the text but not in the reference list: {UNLISTED}")
for citation, reference in REFS.items():
    need(citation in BODY, f"the reference {citation} is not cited in the text")
    p = para(reference, indent_first=False)
    p.paragraph_format.left_indent = Inches(0.5)
    p.paragraph_format.first_line_indent = Inches(-0.5)

summary_format.apply_template_format(doc, TEMPLATE_FORMAT)
doc.save(str(OUT_DOCX))
print("written", OUT_DOCX)
ps = f'''$w = New-Object -ComObject Word.Application; $w.Visible = $false
$d = $w.Documents.Open("{OUT_DOCX}"); $d.SaveAs2("{OUT_DOCX.with_suffix('.pdf')}", 17); $d.Close(); $w.Quit()'''
subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True)
print("pdf:", OUT_DOCX.with_suffix(".pdf").exists())
