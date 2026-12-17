#!/usr/bin/env python
"""Builds module_summary.docx (the Generative AI Analysis and Ethics Report, under the one name the course gives it) in the Udacity
APA 7 template (Rubrics/APA7_template.docx) with the seven sections the Module 06 instructions prescribe, then converts it to
module_summary.pdf with Word (COM automation through PowerShell). Run:  python make_summary.py

Every number in the text is read from a record: notebook/results.json (written by the executed notebook) and the four training
records in notebook/weights/. Where the wording of a sentence depends on a number, the sentence is chosen by that number or the build
stops (`need`), so a new execution of the notebook cannot leave a false sentence standing. What the text says about the model and the
training recipe is checked against the notebook builder's cells (`SOURCE_FACTS`), and the dataset's counts against data/README.md.
Citations are APA author-year; every source listed is cited and every citation is listed.

The record of a quick pipeline check is refused, and so is a results.json that the stored notebook's execution did not write.
"""
import datetime
import hashlib
import json
import os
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

sys.path.insert(0, str(HERE / "notebook"))   # the notebook's builder: the cells this report describes and the reading of the record
import make_notebook as nb  # noqa: E402

USAGE = "usage: python make_summary.py   (no arguments)"
TEMPLATE = HERE.parents[3] / "Rubrics" / "APA7_template.docx"
NB = HERE / "notebook"
FIG = NB / "figures"
OUT_DOCX = HERE / "module_summary.docx"
N_CORES = 9
SOURCE_FACTS = {
    NB / "make_notebook.py": [
        "def __init__(self, vocab_size, max_len=MAX_LEN, d=256, heads=4, layers=4, ff=1024, dropout=0.1)", "MAX_LEN = 96 ",
        "self.ln1 = nn.LayerNorm(d)", "nn.Linear(d, ff), nn.GELU()", "epochs: int = 20", "batch_size: int = 128",
        "learning_rate: float = 3e-4", "warmup_steps: int = 500", "weight_decay: float = 0.01", "clip_norm: float = 1.0",
        "patience: int = 3 ", "torch.optim.AdamW(", "demo_cfg = TrainConfig(epochs=1 if QUICK else 3, warmup_steps=30)",
        "demo_size = 500 if QUICK else 4000", "NGRAM_ORDER = 5", "for temperature in (1.0, 0.7):", "MAX_HEAVY = 30 ",
        'ELEMENTS = {"C", "H", "N", "O", "S", "F", "Cl"}', "fpSize=2048", "min(40000, len(train_set))",
        'check["validity_margin"] >= 0.25 and check["project_fit_margin"] >= 0.15', "n_requested = round(N_SAMPLES * count / len(train_frame))",
        "min_delta: float = 1e-4 ", "validity_samples: int = 200 ", "then a cosine decay to zero", "memorisation=share(memorised, samples)",
        'read_thresholds({{"obedience": obedience_of_all_samples}}, THRESHOLDS)'],
    HERE / "data" / "README.md": ["| union of the core searches | 404,877 |", "| **unique canonical SMILES (the dataset)** | **160,972** |",
                                  "naphthalene", "quinoline", "isoquinoline", "indole", "benzofuran", "benzothiophene", "quinoxaline",
                                  "benzimidazole", "azulene", "PUG-REST"],
}


def need(condition: bool, reason: str) -> None:
    """Stop the build when a sentence of the report would no longer be true."""
    if not condition:
        raise SystemExit(f"make_summary: {reason}")


def read_json(path: Path) -> Any:
    need(path.is_file(), f"{path} is missing")
    return json.loads(path.read_text(encoding="utf-8"))


def long_date(day: datetime.date) -> str:
    return f"{day.day} {day:%B} {day.year}"


def execution_date(notebook: dict) -> datetime.date:
    """The day (UTC) on which a stored notebook's first code cell was executed, from the timestamp the kernel left in the cell."""
    for cell in notebook["cells"]:
        stamp = cell.get("metadata", {}).get("execution", {}).get("iopub.execute_input")
        if stamp:
            return datetime.datetime.fromisoformat(stamp.replace("Z", "+00:00")).date()
    raise SystemExit("make_summary: the stored notebook holds no execution timestamp")


def pct(value: float, digits: int = 0) -> str:
    return nb.pct(value, digits)


def f2(value: float) -> str:
    return f"{value:.2f}"


def met(name: str) -> str:
    return "met" if VERDICT[name] else "not met"


if sys.argv[1:]:
    raise SystemExit(f"{USAGE}\nnot understood: {' '.join(sys.argv[1:])}")

for source, snippets in SOURCE_FACTS.items():
    source_text = source.read_text(encoding="utf-8")
    for snippet in snippets:
        need(snippet in source_text, f"{source.name} no longer holds {snippet!r}; the report's description is stale")

RECORD_TEXT = (NB / "results.json").read_text(encoding="utf-8")
R = json.loads(RECORD_TEXT)
need(not R["quick"], "notebook/results.json is the record of a quick pipeline check; the report is built from a full execution only")
STORED = read_json(NB / "generative_model.ipynb")
DIGEST = hashlib.sha256(RECORD_TEXT.encode("utf-8")).hexdigest()[:16]
PRINTED = "".join("".join(output.get("text", "")) for cell in STORED["cells"] for output in cell.get("outputs", []))
need(f"{nb.DIGEST_LABEL} {DIGEST}" in PRINTED, "results.json is not the record that the stored notebook's execution wrote")
EXECUTED = execution_date(STORED)
MEAN = R["seed_mean"]
VERDICT = R["verdict"]
FAIL = R["failures"]
COND = R["conditioning"]
BASE = R["baseline"]["metrics"]
BASE_CHECK = R["baseline"]["check"]
DEMO = R["demonstration"]
SPLITS = R["splits"]
THRESHOLDS = nb.THRESHOLDS
FACTS = nb.training_facts(R)
TOTAL_HOURS = sum(row["hours"] for row in R["training"])
PER_REQUEST = COND["per_request"]
LEAST_OBEYED = min(PER_REQUEST, key=lambda row: row["obedience"])
LEAST_VALID = min(PER_REQUEST, key=lambda row: row["validity"])
MOST_OBEYED = max(PER_REQUEST, key=lambda row: row["obedience"])
EXAMPLE_UNREADABLE = nb.first_example(R, nb.UNREADABLE)
EXAMPLE_IMPOSSIBLE = nb.first_example(R, nb.IMPOSSIBLE)
COOL = nb.cooler_sampling(R)     # refuses a record in which temperature 0.7 does not raise validity and copies and lower variety
MIX = COND["in_training_proportions"]
SEED0 = R["metrics"]["seed0_T1.0"]
CLASS_COUNTS = COND["class_counts"]
N_CHEMICAL = R["vocab_size"] - 3

need(R["n_rows"] == 160972, f"the notebook loaded {R['n_rows']:,} molecules, not the 160,972 of data/README.md")
need(len(PER_REQUEST) == 12, f"the record holds {len(PER_REQUEST)} requests; the text says twelve")
need(set(VERDICT) == set(THRESHOLDS), "the record's verdict does not cover every threshold; Table 1 lists all of them")
need(set(FAIL["invalid_reasons"]) <= {nb.UNREADABLE, nb.IMPOSSIBLE}, "an invalid string of a third kind; the text names two kinds")
need(not VERDICT["project_fit"] and MEAN["project_fit"] > THRESHOLDS["project_fit"][1],
     "the project fit is no longer above its range; the evaluation section explains a value above it")
need(R["n_too_long"] == 0, "a molecule no longer fits the context; the dataset section says that every molecule fits")
# Obedience was written down as a share of all samples; what its verdict means beside the share among the valid samples.
if VERDICT["obedience"]:
    OBEDIENCE_READING = ""
else:
    OBEDIENCE_READING = (
        f" Obedience was written down as the share of all samples that give what is asked for, and that share is "
        f"{pct(COND['obedience_of_all_samples'], 1)}. Among the valid samples it is {pct(COND['obedience_all'], 1)}, which "
        + ("would meet the threshold: the conditioned model mostly gives the kind that is asked for when it writes a molecule at all, "
           "and loses the threshold on the strings that are no molecule." if COND["obedience_all"] >= THRESHOLDS["obedience"]
           else "is below the threshold as well."))
need(BASE_CHECK["beaten"], "the Transformer no longer beats the counting baseline by the rule; the evaluation section says it does")
need(EXAMPLE_UNREADABLE is not None and EXAMPLE_IMPOSSIBLE is not None, "the record holds no example of each kind of invalid string")
need(MEAN["validity"] > 10 * DEMO["validity"], "the demonstration model is no longer far below the full models; the training section says it is")
need(LEAST_OBEYED["obedience"] < COND["obedience_all"] - 0.1, "no request is obeyed clearly less often than the average; the text says one is")
need(FAIL["n_several_parts"] > 0 and R["n_several_parts"] > 0, "no salts in the data or the samples; the dataset and limitation sections name them")
need(MEAN["distance_heavy_atoms"] < BASE["distance_heavy_atoms"], "the samples are no closer to the test part than the baseline's")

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


def figure(name: str, number: int, title: str, note: str = "") -> None:
    summary_format.add_figure(doc, FIG / name, summary_format.Caption(number, title, note))


def table(header: list[str], rows: list[list[str]], number: int, title: str, note: str = "") -> None:
    summary_format.add_table(doc, header, rows, summary_format.Caption(number, title, note))


# ---- title page (APA 7 student paper)
TITLE = "A Small Transformer That Writes New Aromatic Molecules: What It Gets Right, What It Copies, and How Far It Can Be Steered"
for _ in range(6):
    para(indent_first=False)
para(TITLE, bold=True, center=True, indent_first=False)
para(indent_first=False)
para("Frederic Petrignani", center=True, indent_first=False)
para("Udacity AI Mastery Capstone", center=True, indent_first=False)
para("Generative AI Applications: the course's Project 5 (my Module 06)", center=True, indent_first=False)
para("Generative AI Analysis and Ethics Report", center=True, indent_first=False)
para(long_date(EXECUTED), center=True, indent_first=False)    # one date: the day the notebook this report reads was executed
doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
para(TITLE, bold=True, center=True, indent_first=False)  # the template repeats the title above the text

heading("Overview")
para("A molecule can be written as a line of text. In the notation called SMILES (Weininger, 1988), c1ccccc1 is benzene, a ring of six "
     "carbon atoms. This project trains a small language model on such lines and lets it write new ones. The generative task is to "
     "produce new fused-aromatic molecules, which are flat systems of carbon rings that share an edge, as valid SMILES strings that are "
     "not copies of the training data. In my capstone these strings are candidates for a later calculation of their infrared spectra; a "
     "generated string is a proposal and never a claim about a molecule.")
para(f"The dataset is {R['n_rows']:,} molecules of this kind from the public PubChem database (Kim et al., 2025). The model is a "
     f"character-level, decoder-only Transformer (Vaswani et al., 2017) with {R['params']:,} parameters, written in PyTorch (Paszke et al., "
     f"2019) and trained from scratch; this is the Transformer-based sequence generation among the approaches the project allows. At "
     f"sampling temperature 1.0 and on the mean of three trained models, {pct(MEAN['validity'])} of {R['n_samples']:,} generated strings "
     f"are valid molecules, {pct(MEAN['uniqueness'])} of the valid ones are distinct and {pct(MEAN['novelty'])} of the distinct ones are "
     f"not in the training data. The model also fails in three ways that this report measures: it writes strings that are no molecule, "
     f"it returns training molecules as they are ({pct(MEAN['memorisation'], 1)} of its samples), and it writes new molecules "
     f"that are not of the dataset's kind. A variant of the model that takes a request for a kind of molecule follows it in "
     f"{pct(COND['obedience_of_all_samples'])} of its samples. {nb.verdict_sentence(R)}")

heading("Dataset or Prompt Description")
para(f"The data are records of PubChem, a public database of molecules that chemists have deposited (Kim et al., 2025). I retrieved, "
     f"through PubChem's programming interface, every record that contains one of {N_CORES} fused-aromatic ring systems (naphthalene, "
     f"quinoline, isoquinoline, indole, benzofuran, benzothiophene, quinoxaline, benzimidazole and azulene), 404,877 records in all, and "
     f"filtered them with the chemistry toolkit RDKit (RDKit, 2026): readable, electrically neutral, made of carbon, hydrogen, nitrogen, "
     f"oxygen, sulfur, fluorine and chlorine only, at most 30 atoms other than hydrogen, and at least two fused aromatic rings. One row "
     f"per distinct molecule remains: {R['n_rows']:,} rows, each with the PubChem identifier, the SMILES string, the formula and two "
     f"counts. The file, the query and the count after every filter are in the repository. The records are real and "
     f"human-made; nothing in the set is synthetic or generated by an AI, and no earlier project of my capstone uses it.")
para(f"The set supports the task because it holds one kind of molecule in large number: enough examples for a small model to learn "
     f"both the notation and the way rings are fused. Preparation is light. A string is cut into tokens, one character each, except "
     f"that chlorine and an atom in square brackets are one token; the vocabulary has {N_CHEMICAL} chemical tokens and three marks for "
     f"padding, start and end. Every molecule fits the context of 96 tokens. The split into {SPLITS['train']:,} training, "
     f"{SPLITS['val']:,} validation and {SPLITS['test']:,} test molecules is made by scaffold, the ring skeleton of a molecule without "
     f"its side chains (Bemis & Murcko, 1996), so that a ring skeleton of the test part never occurs in the training part and a sample "
     f"that is called new is not a near-copy. One property of the data matters later: {R['n_several_parts']:,} records "
     f"({pct(R['n_several_parts'] / R['n_rows'], 1)}) are salts or mixtures, written as two or more parts joined by full stops. The filters "
     f"let them through, and the model learns to write them.")
figure("dataset.png", 1, "Size, Ring Count and String Length of the Molecules in the Dataset")

heading("Model Design and Training Approach")
para("The model treats molecule generation as language modelling: it reads the tokens of a string from left to right and predicts "
     "the next one, as recurrent networks were first shown to do for SMILES (Segler et al., 2018). I chose a Transformer for it "
     "because its self-attention lets every position use all earlier ones directly (Vaswani et al., 2017), and SMILES needs that: a "
     "ring that is opened by a digit must be closed by the same digit many tokens later. The two other approaches the project offers "
     "fit this task less well. A generative adversarial network has to pass gradients through discrete tokens, which needs "
     "reinforcement-learning workarounds (Guimaraes et al., 2017), and a variational autoencoder buys a continuous latent space, which "
     "this task does not use, at the price of invalid decoded strings (Gómez-Bombarelli et al., 2018). The model is written directly "
     "in PyTorch. The Hugging Face Transformers library is not used, because its pretrained models and tokenizers are for natural "
     f"language, and this task has an alphabet of {N_CHEMICAL} chemical symbols and I start from no pretrained model.")
para("The architecture is a decoder only, since there is no input sequence to encode. Token and position vectors of 256 numbers are "
     "added and pass through four blocks of causal self-attention with four heads and a feed-forward layer of 1,024 units, with the "
     "normalisation placed before each sub-layer, which trains stably without tuning (Xiong et al., 2020), and a dropout of 0.1. "
     "Training minimises the next-token cross-entropy with the AdamW optimiser (Loshchilov & Hutter, 2019) at a learning rate of "
     "3e-4 that warms up over 500 steps and then decays along a cosine curve, batches of 128 molecules and gradients clipped at norm "
     "1. After every epoch the validation loss is measured; the weights of the last epoch that lowered it by more than 0.0001 are "
     "kept, and training stops when three epochs in a row bring no such improvement.")
para(f"Four models were trained this way on the whole training part for {FACTS['epochs']} epochs: three that differ only in their "
     f"random seed, to see how much of a result is chance, and one with the conditioning described below. A training takes "
     f"{FACTS['hours_low']:.0f} to {FACTS['hours_high']:.0f} hours on a CPU, {TOTAL_HOURS:.0f} hours for the four. The kept weights are "
     f"from epochs {FACTS['kept_low']} to {FACTS['kept_high']}: the validation loss flattened as the learning rate went to zero "
     f"(Figure 2). Because of that cost, the notebook does not repeat the four trainings when it is executed. It loads their weights "
     f"and per-epoch records, and it trains one more model live with the same function, on {DEMO['molecules']:,} molecules for "
     f"{DEMO['epochs']} epochs, to show the training code at work. That demonstration model writes valid molecules in "
     f"{pct(DEMO['validity'])} of its samples, against {pct(MEAN['validity'])} for the full models, which is the difference the long "
     f"training makes. Everything that is generated and measured is computed when the notebook runs.")
figure("training_curves.png", 2, "Loss per Epoch of the Live Demonstration and of the Four Full Models",
       "Right panel: the share of valid molecules among 200 samples drawn after each epoch of the full trainings.")

heading("Output Evaluation and Interpretation")
para(f"I measured each set of {R['n_samples']:,} samples with the measures that are standard for molecule generators (Brown et al., "
     f"2019; Polykovskiy et al., 2020): validity, the share of strings that RDKit reads as a molecule; uniqueness, the share of the "
     f"valid ones that are distinct; and novelty, the share of the distinct ones that are not in the training part. To these I added "
     f"the share whose ring skeleton is new, the share of all samples that are training molecules returned as they are "
     f"(memorisation), the share of new molecules that are of the dataset's kind (project fit), and the distance between the samples "
     f"and the test part in three counts. I wrote a threshold for each measure down before the first full training, as a prediction "
     f"of what a working model should reach. Table 1 sets the measurements against them. {nb.seed0_sentence(R)}")
table(["Measure", "Measured", "Threshold", "Verdict"],
      [["Validity", pct(MEAN["validity"], 1), f"at least {pct(THRESHOLDS['validity'])}", met("validity")],
       ["Uniqueness", pct(MEAN["uniqueness"], 1), f"at least {pct(THRESHOLDS['uniqueness'])}", met("uniqueness")],
       ["Novelty", pct(MEAN["novelty"], 1), f"at least {pct(THRESHOLDS['novelty'])}", met("novelty")],
       ["New ring skeleton", pct(MEAN["scaffold_novelty"], 1), f"at least {pct(THRESHOLDS['scaffold_novelty'])}", met("scaffold_novelty")],
       ["Memorisation", pct(MEAN["memorisation"], 1), f"at most {pct(THRESHOLDS['memorisation'])}", met("memorisation")],
       ["Project fit", pct(MEAN["project_fit"], 1),
        f"{pct(THRESHOLDS['project_fit'][0])} to {pct(THRESHOLDS['project_fit'][1])}", met("project_fit")],
       ["Spread of validity over the seeds", pct(MEAN["seed_spread_validity"], 1),
        f"at most {pct(THRESHOLDS['seed_spread_validity'])}", met("seed_spread_validity")],
       ["Obedience to a request", pct(COND["obedience_of_all_samples"], 1), f"at least {pct(THRESHOLDS['obedience'])}", met("obedience")]],
      1, "The Measures Against the Thresholds Written Down Before Training",
      "Mean of the three seeds at temperature 1.0. Memorisation and obedience are shares of all samples, as they were written down; "
      "obedience is of the conditioned model over twelve requests.")
para(f"{nb.verdict_sentence(R)}{nb.project_fit_sentence(R)}{OBEDIENCE_READING}")
para(f"The model has learned the notation. A control that only counts which token follows each run of four tokens writes valid "
     f"molecules in {pct(BASE['validity'])} of its samples, where the Transformer reaches {pct(MEAN['validity'])}: counts of short "
     f"runs cannot close a ring that was opened twenty tokens earlier, and attention can. The samples also have the sizes of real "
     f"molecules. Their counts of heavy atoms lie {MEAN['distance_heavy_atoms']:.1f} atoms from the test part's on average, against "
     f"{BASE['distance_heavy_atoms']:.1f} for the control (Figure 3).")
figure("distribution_match.png", 3, "Three Counts of the Sampled Molecules Against the Test Part",
       "Samples of the model with seed 0 at temperature 1.0.")
para(f"The model fails in three ways. First, strings that are no molecule. Of the {R['n_samples']:,} samples of one model, "
     f"{FAIL['n_invalid']:,} are invalid: {FAIL['invalid_reasons'].get(nb.UNREADABLE, 0):,} that RDKit cannot read at all and "
     f"{FAIL['invalid_reasons'].get(nb.IMPOSSIBLE, 0):,} that it reads but that describe an impossible molecule. An example of the first "
     f"kind is {EXAMPLE_UNREADABLE} and of the second {EXAMPLE_IMPOSSIBLE}. Second, copies. {pct(MEAN['memorisation'], 1)} of the "
     f"samples are training molecules, {FAIL['n_memorised_distinct']:,} distinct ones in that sample set. A lower sampling temperature "
     f"makes the model prefer its likeliest tokens, and at 0.7 validity rises to {pct(COOL['validity'])}, but memorisation rises to "
     f"{pct(COOL['memorisation'], 1)} and uniqueness falls to {pct(COOL['uniqueness'])}: the model becomes more careful and more repetitive "
     f"at once. Third, molecules of another kind. Of {FAIL['n_novel']:,} new molecules, {FAIL['n_outside']:,} are outside the "
     f"dataset's kind, and {FAIL['n_several_parts']:,} of the {FAIL['n_unique']:,} distinct sampled molecules are written in more "
     f"than one part, as the salts in the data are.")
para(f"The one design change I measured is conditioning. Two extra tokens after the start mark tell the model during training how "
     f"many aromatic rings the molecule has (two, three, four or more) and which of nitrogen, oxygen and sulfur it contains (none, "
     f"one of them, or several; fluorine and chlorine are not looked at). Afterwards the same tokens serve as a request. Over twelve "
     f"requests the model gives what is asked for in {pct(COND['obedience_of_all_samples'])} of its samples, the strings that are no "
     f"molecule included, and in {pct(COND['obedience_all'])} of its valid samples (Table 2). Among the valid samples it is most "
     f"reliable for {nb.request_words(MOST_OBEYED['request'])} ({pct(MOST_OBEYED['obedience'])}) and least for "
     f"{nb.request_words(LEAST_OBEYED['request'])} ({pct(LEAST_OBEYED['obedience'])}), and for "
     f"{nb.request_words(LEAST_VALID['request'])}, {pct(LEAST_VALID['validity'])} of its strings are valid at all. To see "
     f"what the change costs, I gave the conditioned model requests in the proportions of the training data: {pct(MIX['validity'], 1)} "
     f"of those samples are valid and {pct(MIX['memorisation'], 1)} are training molecules, against "
     f"{pct(SEED0['validity'], 1)} and {pct(SEED0['memorisation'], 1)} for the model of the same seed without conditioning.")
table(["Request", "Valid", "Obeyed, of the valid", "Obeyed, of all samples"],
      [[nb.request_words(row["request"]), pct(row["validity"], 1), pct(row["obedience"], 1), pct(row["obedience_of_all_samples"], 1)]
       for row in PER_REQUEST],
      2, "The Conditioned Model on Each Request", f"{COND['n_per_request']} samples per request at temperature 1.0.")

heading("Ethical Considerations and Responsible Use")
para("The first concern is bias in the data. PubChem holds what chemists have made, studied or patented (Kim et al., 2025), and the "
     "molecules in my dataset carry the side groups of medicinal chemistry. The model reproduces that distribution closely, as Figure "
     "3 shows, so its proposals lean towards drug-like molecules and away from the bare ring systems that the infrared astronomy of "
     "my capstone is about. A user who takes the samples as a neutral picture of aromatic chemistry would be misled; they show what "
     "is common in one database.")
para(f"The second concern is copying, which is where creative ownership enters. {pct(MEAN['memorisation'], 1)} of the model's "
     f"samples are records that someone deposited. The records are public, so a copy discloses nothing private, but a copy presented "
     f"as a new proposal would take credit that belongs to the depositor. The novelty measures of the field exist for that reason "
     f"(Brown et al., 2019), and the responsible use of this model is the one the notebook practises: every sample is compared with "
     f"the training part before it is called new.")
para("The third concern is misuse. Generators of molecules can be turned towards harm: a model built to avoid toxicity was made to "
     "propose toxic molecules by reversing its objective (Urbina et al., 2022). My model has no such objective to reverse. It optimises "
     "no property, predicts no toxicity and gives no route to make anything, and the only request it takes is a ring count and an "
     "element class. Some polycyclic aromatic molecules are carcinogens, so the samples are labelled as candidates for a calculation "
     "and nothing else. A related risk is over-trust: a string that RDKit accepts obeys the rules of valence, which does not make "
     f"the molecule stable or possible to make. Last, the four trainings took {TOTAL_HOURS:.0f} hours on a CPU. To avoid spending them "
     f"again at every execution, the trained weights are part of the repository.")

heading("Limitations and Future Improvements")
para(f"The model has four limits. It is small and its training was cut by its schedule: the validation loss flattened as the learning "
     f"rate reached zero, and I did not test whether a longer schedule or a larger model would write fewer invalid strings, since one "
     f"training already takes {FACTS['hours_low']:.0f} to {FACTS['hours_high']:.0f} hours. Its representation makes validity "
     f"something to be learned; in the SELFIES notation every string is a valid molecule by construction (Krenn et al., 2020). Its "
     f"data come from one database and include salts, which the model reproduces. And the evaluation checks strings against the rules "
     f"of valence and counts atoms and rings; it does not test whether a proposed molecule is stable.")
para(f"The realistic next steps follow from these. Remove the records of more than one part from the data and retrain, which costs "
     f"one training. Train a SELFIES variant and compare it on the same measures and thresholds. Find out why some requests are obeyed "
     f"less than others: the training data hold {CLASS_COUNTS[LEAST_OBEYED['request']]:,} examples of "
     f"{nb.request_words(LEAST_OBEYED['request'])} and {CLASS_COUNTS[MOST_OBEYED['request']]:,} of "
     f"{nb.request_words(MOST_OBEYED['request'])}, and I did not test whether obedience follows such counts. And run the proposals "
     f"through a quick quantum-chemical calculation, which is the test of a candidate that matters for my capstone.")

heading("Use of AI Assistance")
para("All code and text of this module, this report included, were written with Claude (Anthropic), an AI assistant, under my direction. "
     "What is mine: the question, the choice of the data, the decisions along the way, and the review of the "
     "code, the outputs and the text. Every number in this report is read from a result file by the script that builds it, and the text was "
     "revised against the notebook's actual outputs.")

heading("References")
# In-text citation -> the reference. Both directions are checked: every source listed is cited, and every citation in the text is listed.
REFS = {
    "Bemis & Murcko, 1996":
        "Bemis, G. W., & Murcko, M. A. (1996). The properties of known drugs. 1. Molecular frameworks. Journal of Medicinal Chemistry, "
        "39(15), 2887–2893. https://doi.org/10.1021/jm9602928",
    "Brown et al., 2019":
        "Brown, N., Fiscato, M., Segler, M. H. S., & Vaucher, A. C. (2019). GuacaMol: Benchmarking models for de novo molecular design. "
        "Journal of Chemical Information and Modeling, 59(3), 1096–1108. https://doi.org/10.1021/acs.jcim.8b00839",
    "Gómez-Bombarelli et al., 2018":
        "Gómez-Bombarelli, R., Wei, J. N., Duvenaud, D., Hernández-Lobato, J. M., Sánchez-Lengeling, B., Sheberla, D., "
        "Aguilera-Iparraguirre, J., Hirzel, T. D., Adams, R. P., & Aspuru-Guzik, A. (2018). Automatic chemical design using a data-driven "
        "continuous representation of molecules. ACS Central Science, 4(2), 268–276. https://doi.org/10.1021/acscentsci.7b00572",
    "Guimaraes et al., 2017":
        "Guimaraes, G. L., Sanchez-Lengeling, B., Outeiral, C., Farias, P. L. C., & Aspuru-Guzik, A. (2017). Objective-reinforced "
        "generative adversarial networks (ORGAN) for sequence generation models (arXiv:1705.10843). arXiv. "
        "https://arxiv.org/abs/1705.10843",
    "Kim et al., 2025":
        "Kim, S., Chen, J., Cheng, T., Gindulyte, A., He, J., He, S., Li, Q., Shoemaker, B. A., Thiessen, P. A., Yu, B., Zaslavsky, L., "
        "Zhang, J., & Bolton, E. E. (2025). PubChem 2025 update. Nucleic Acids Research, 53(D1), D1516–D1525. "
        "https://doi.org/10.1093/nar/gkae1059",
    "Krenn et al., 2020":
        "Krenn, M., Häse, F., Nigam, A., Friederich, P., & Aspuru-Guzik, A. (2020). Self-referencing embedded strings (SELFIES): A 100% "
        "robust molecular string representation. Machine Learning: Science and Technology, 1(4), Article 045024. "
        "https://doi.org/10.1088/2632-2153/aba947",
    "Loshchilov & Hutter, 2019":
        "Loshchilov, I., & Hutter, F. (2019, May 6–9). Decoupled weight decay regularization [Conference paper]. 7th International Conference on "
        "Learning Representations, New Orleans, LA, United States. https://arxiv.org/abs/1711.05101",
    "Paszke et al., 2019":
        "Paszke, A., Gross, S., Massa, F., Lerer, A., Bradbury, J., Chanan, G., Killeen, T., Lin, Z., Gimelshein, N., Antiga, L., Desmaison, A., "
        "Köpf, A., Yang, E., DeVito, Z., Raison, M., Tejani, A., Chilamkurthy, S., Steiner, B., Fang, L., . . . Chintala, S. (2019). PyTorch: An "
        "imperative style, high-performance deep learning library. Advances in Neural Information Processing Systems, 32. "
        "https://proceedings.neurips.cc/paper/2019/hash/bdbca288fee7f92f2bfa9f7012727740-Abstract.html",
    "Polykovskiy et al., 2020":
        "Polykovskiy, D., Zhebrak, A., Sanchez-Lengeling, B., Golovanov, S., Tatanov, O., Belyaev, S., Kurbanov, R., Artamonov, A., "
        "Aladinskiy, V., Veselov, M., Kadurin, A., Johansson, S., Chen, H., Nikolenko, S., Aspuru-Guzik, A., & Zhavoronkov, A. (2020). "
        "Molecular Sets (MOSES): A benchmarking platform for molecular generation models. Frontiers in Pharmacology, 11, Article 565644. "
        "https://doi.org/10.3389/fphar.2020.565644",
    "RDKit, 2026":
        "RDKit. (2026). RDKit: Open-source cheminformatics (Version 2026.03.6) [Computer software]. https://www.rdkit.org",
    "Segler et al., 2018":
        "Segler, M. H. S., Kogej, T., Tyrchan, C., & Waller, M. P. (2018). Generating focused molecule libraries for drug discovery with "
        "recurrent neural networks. ACS Central Science, 4(1), 120–131. https://doi.org/10.1021/acscentsci.7b00512",
    "Urbina et al., 2022":
        "Urbina, F., Lentzos, F., Invernizzi, C., & Ekins, S. (2022). Dual use of artificial-intelligence-powered drug discovery. Nature "
        "Machine Intelligence, 4(3), 189–191. https://doi.org/10.1038/s42256-022-00465-9",
    "Vaswani et al., 2017":
        "Vaswani, A., Shazeer, N., Parmar, N., Uszkoreit, J., Jones, L., Gomez, A. N., Kaiser, Ł., & Polosukhin, I. (2017). Attention is all you "
        "need. Advances in Neural Information Processing Systems, 30. "
        "https://proceedings.neurips.cc/paper/2017/hash/3f5ee243547dee91fbd053c1c4a845aa-Abstract.html",
    "Weininger, 1988":
        "Weininger, D. (1988). SMILES, a chemical language and information system. 1. Introduction to methodology and encoding rules. "
        "Journal of Chemical Information and Computer Sciences, 28(1), 31–36. https://doi.org/10.1021/ci00057a005",
    "Xiong et al., 2020":
        "Xiong, R., Yang, Y., He, D., Zheng, K., Zheng, S., Xing, C., Zhang, H., Lan, Y., Wang, L., & Liu, T.-Y. (2020). On layer normalization in the "
        "Transformer architecture. In Proceedings of the 37th International Conference on Machine Learning (pp. 10524–10533). PMLR. "
        "https://proceedings.mlr.press/v119/xiong20b.html",
}
# A citation in the text: 'Name et al., 2017', 'Name & Name, 2016' or 'Name, 1998' (a line break of the source inside it is a space here).
CITATION = re.compile(r"[A-Z][A-Za-zÀ-ž-]+(?: et al\.| & [A-Z][A-Za-zÀ-ž-]+)?, \d{4}")
BODY = "\n".join(p.text for p in doc.paragraphs)
need(list(REFS) == sorted(REFS, key=lambda citation: citation.replace("ó", "o").lower()), "the references are not in alphabetical order")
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
OUT_PDF = OUT_DOCX.with_suffix(".pdf")
BUILDING_PDF = OUT_PDF.with_name("module_summary.building.pdf")
ps = f'''$w = New-Object -ComObject Word.Application; $w.Visible = $false
$d = $w.Documents.Open("{OUT_DOCX}"); $d.SaveAs2("{BUILDING_PDF}", 17); $d.Close(); $w.Quit()'''
# Word's own failures leave the exit code at 0: the stored PDF is replaced only by a PDF that this call wrote.
BUILDING_PDF.unlink(missing_ok=True)
subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True)
need(BUILDING_PDF.is_file(), f"Word wrote no PDF from {OUT_DOCX.name}; {OUT_PDF.name} is the one of before")
try:
    os.replace(BUILDING_PDF, OUT_PDF)
except PermissionError as error:
    raise SystemExit(f"make_summary: {OUT_PDF.name} cannot be replaced (is it open in a viewer?); the new one is {BUILDING_PDF.name}") from error
print("written", OUT_PDF)
