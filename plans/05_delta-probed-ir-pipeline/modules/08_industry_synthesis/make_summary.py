#!/usr/bin/env python
"""Builds module_summary.docx (Module 08, the reflective synthesis paper: 1,500–2,000 words, the six sections the rubric's
submission list prescribes, in-text citations, a References list) in the Udacity APA 7 template and converts it to PDF with Word (COM
through PowerShell), as modules 06 and 07 do.

Every measured number is read from notebook/results.json (written by the executed notebook); none is typed. A key the record lacks
stops the build with its name. A sentence that states an outcome ("every cost line traced") is written only when the record shows
it; otherwise the build stops and says which. The text is built by `blocks`, so a test can read it without Word.

A record made from an interim scenario run — on the fixed S3 candidate, without S5, or read from another folder than the module's
out/ — is refused unless `--interim` is given; the builder then prints why the paper is interim. The text itself never says so:
an interim paper is for reading the draft, not for submission.

Run:  python make_summary.py [--interim] [--no-pdf] [--out PATH]"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt
from m08 import own_spread as OS  # the one side-preserving formatter (decision 65 as amended on 10 Dec 2026)

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import summary_format  # noqa: E402  the template's formatting, one implementation for every module's report

TEMPLATE = HERE.parents[3] / "Rubrics" / "APA7_template.docx"
RESULTS = HERE / "notebook" / "results.json"
FIGURES = HERE / "notebook" / "figures"
OUT_DOCX = HERE / "module_summary.docx"
AUTHOR = "Frederic Petrignani"         # the title page's author line, and the file's own author fields
WORD_RANGE = (1500, 2000)              # the rubric's range for the body
CHEAP_STEP = "cheap_deck_v1"
FIXED_CANDIDATE_FLAG = "--no-candidate"
GLOSSARY = "https://github.com/thebreadishard/udacity-capstone-plan/blob/master/plans/05_delta-probed-ir-pipeline/modules/GLOSSARY.md"

Block = tuple[str, str] | tuple[str, str, summary_format.Caption]

REFERENCES = (
    "Mackie, C. J., Candian, A., Huang, X., Maltseva, E., Petrignani, A., Oomens, J., Buma, W. J., Lee, T. J., & Tielens, A. G. G. M. (2015). "
    "The anharmonic quartic force field infrared spectra of three polycyclic aromatic hydrocarbons: Naphthalene, anthracene, and tetracene. "
    "The Journal of Chemical Physics, 143(22), 224314. https://doi.org/10.1063/1.4936779",
    "Mitchell, M., Wu, S., Zaldivar, A., Barnes, P., Vasserman, L., Hutchinson, B., Spitzer, E., Raji, I. D., & Gebru, T. (2019). Model cards "
    "for model reporting. In Proceedings of the Conference on Fairness, Accountability, and Transparency (pp. 220–229). ACM. "
    "https://doi.org/10.1145/3287560.3287596",
    "Paszke, A., Gross, S., Massa, F., Lerer, A., Bradbury, J., Chanan, G., Killeen, T., Lin, Z., Gimelshein, N., Antiga, L., Desmaison, A., "
    "Köpf, A., Yang, E., DeVito, Z., Raison, M., Tejani, A., Chilamkurthy, S., Steiner, B., Fang, L., . . . Chintala, S. (2019). PyTorch: An "
    "imperative style, high-performance deep learning library. Advances in Neural Information Processing Systems, 32. "
    "https://papers.nips.cc/paper_files/paper/2019/hash/bdbca288fee7f92f2bfa9f7012727740-Abstract.html",
    "RDKit. (2026). RDKit: Open-source cheminformatics [Computer software]. Zenodo. https://doi.org/10.5281/zenodo.591637",
    "Ricca, A., Boersma, C., Maragkoudakis, A., Roser, J. E., Shannon, M. J., Allamandola, L. J., & Bauschlicher, C. W. (2026). The NASA Ames "
    "PAH IR Spectroscopic Database: Computational version 4.00, software tools, website, and documentation. The Astrophysical Journal "
    "Supplement Series, 282(1), 7. https://doi.org/10.3847/1538-4365/ae1c38",
    "Shavit, Y., Agarwal, S., Brundage, M., Adler, S., O'Keefe, C., Campbell, R., Lee, T., Mishkin, P., Eloundou, T., Hickey, A., Slama, K., "
    "Ahmad, L., McMillan, P., Beutel, A., Passos, A., & Robinson, D. G. (2023). Practices for governing agentic AI systems. OpenAI. "
    "https://cdn.openai.com/papers/practices-for-governing-agentic-ai-systems.pdf",
    "Smith, D. G. A., Burns, L. A., Simmonett, A. C., Parrish, R. M., Schieber, M. C., Galvelis, R., Kraus, P., Kruse, H., Di Remigio, R., "
    "Alenaizan, A., James, A. M., Lehtola, S., Misiewicz, J. P., Scheurer, M., Shaw, R. A., Schriber, J. B., Xie, Y., Glick, Z. L., "
    "Sirianni, D. A., . . . Sherrill, C. D. (2020). Psi4 1.4: Open-source software for high-throughput quantum chemistry. The Journal of "
    "Chemical Physics, 152(18), 184108. https://doi.org/10.1063/5.0006002",
    "Sun, Q., Zhang, X., Banerjee, S., Bao, P., Barbry, M., Blunt, N. S., Bogdanov, N. A., Booth, G. H., Chen, J., Cui, Z.-H., Eriksen, J. J., "
    "Gao, Y., Guo, S., Hermann, J., Hermes, M. R., Koh, K., Koval, P., Lehtola, S., Li, Z., . . . Chan, G. K.-L. (2020). Recent developments "
    "in the PySCF program package. The Journal of Chemical Physics, 153(2), 024109. https://doi.org/10.1063/5.0006074",
)


def interim_reasons(results: dict[str, Any]) -> list[str]:
    """Why this record is not the one a submitted paper is built from; empty for the final run's record."""
    scenarios = results["scenarios"]
    reasons = []
    if FIXED_CANDIDATE_FLAG in scenarios["written_by"].split():
        reasons.append(f"the scenario run used {FIXED_CANDIDATE_FLAG}: S3 ran on the fixed candidate, not on a drawn one")
    if "S5" not in scenarios["mechanical"]:
        reasons.append("the scenario run has no S5 (run_scenarios.py without --with-catalog)")
    if scenarios["results_env_set"]:
        reasons.append(f"the notebook read its scenario results from M08_SCENARIO_RESULTS ({scenarios['results_dir']}), not from the module's out/")
    return reasons


def checked_outcome(results: dict[str, Any]) -> dict[str, Any]:
    """The notebook's outcome block, refused when a claim the paper's text makes does not hold in the record."""
    outcome = results["outcome"]
    unmet = [claim for claim, holds in outcome["claims"].items() if not holds]
    if unmet:
        raise ValueError("the paper states outcomes the record does not show: " + "; ".join(unmet) + " — rewrite those sentences "
                         "before building")
    return outcome


def licence_sentence(licence: dict[str, Any], version: str) -> str:
    """What the licence record says for the network version in use: which families are licensed and between which errors."""
    licensed, errors = licence["licensed_families"], licence["errors"]
    if not licensed:
        return f"For version {version} no family is licensed, and the certificate says so on every band."
    values = [v for f in licensed for v in errors[f].values()]
    held_back = [f for f in errors if f not in licensed]
    rest = f"; {', '.join(held_back)} {'is' if len(held_back) == 1 else 'are'} not" if held_back else ""
    return (f"For version {version} of the network, {len(licensed)} of {len(errors)} families are licensed ({', '.join(licensed)}{rest}), "
            f"with errors between {min(values):.2f} and {max(values):.2f} cm⁻¹.")


def anharmonic_sentence(step: dict[str, Any], line_cm: float) -> str:
    """The anharmonic step's measured error bars, what they rest on, and what follows for a claim on ν — from the stored run's record."""
    bars = step["bars_cm"]
    listed = ", ".join(f"{OS.stated(bars[f], line_cm)} ({f})" for f in sorted(bars, key=lambda f: bars[f]))
    rows = sum(step["target_rows"].values())
    within = [f for f in bars if bars[f] <= line_cm]
    verdict = (f"None is within {line_cm:g} cm⁻¹, so no anharmonic position is claimed to that line" if not within else
               f"Only {', '.join(within)} {'is' if len(within) == 1 else 'are'} within {line_cm:g} cm⁻¹, and the bars are too thin to claim a line")
    return (f"The anharmonic step has a measured error bar in {len(bars)} families: {listed} cm⁻¹. The bars rest on {rows} modes of "
            f"{len(step['target_molecules'])} molecules, {' and '.join(step['target_molecules'])}. {verdict}; the licence is about the "
            "harmonic position only.")


def stored_run_sentence(run: dict[str, Any]) -> str:
    """Which stored run the notebook shows and what it is evidence of, from that run's record."""
    spread = "carries" if run["has_own_spread"] else "was written before"
    seen = run["seen"]
    known = (f"{run['molecule'].capitalize()} is in the release networks' training data, so the run shows the certificate's form and not an "
             "out-of-sample error" if seen["role"] == "release_trained" else f"The record says of this molecule: {seen['text']}")
    return (f"The notebook cannot run it, so it reads one stored run ({run['molecule']}, written by version {run['pipeline_version']}), "
            f"which {spread} the own-spread check. {known}.")


def s5_sentence(mechanical: dict[str, Any]) -> str:
    """S5 in prose, from the record: not run, or run and clean. A run with problems stops the build: the paper has no sentence for it."""
    if "S5" not in mechanical:
        return "S5, the catalogue's consistency check, was not part of this run"
    s5 = mechanical["S5"]
    if s5["exit_code"] != 0 or s5["problems"] != []:
        count = len(s5["problems"]) if isinstance(s5["problems"], list) else "an unreadable list of"
        raise ValueError(f"S5 did not pass in this record (exit code {s5['exit_code']}, {count} problems): the paper says the catalogue "
                         "is consistent; repair the catalogue or rewrite that sentence before building")
    return "S5, the catalogue's consistency check, found no problems"


def scenario_sentences(scenarios: dict[str, Any], outcome: dict[str, Any]) -> str:
    """What the scenario record shows: the requests by kind, then the three mechanical checks, each from the record."""
    registered, added = scenarios["registered_ids"], scenarios["added_ids"]
    mechanical = scenarios["mechanical"]
    s5 = s5_sentence(mechanical)
    return (f"The officer answered {scenarios['n']} requests — {len(registered)} pre-registered ({', '.join(registered)}) and "
            f"{len(added)} added cases ({', '.join(added)}) — and all produced the registered kind of output ({scenarios['n_pass']} of "
            f"{scenarios['n']}). The three mechanical checks are separate. S7: every cost line traced to its source "
            f"({mechanical['S7']['lines_traced']} of {mechanical['S7']['lines_checked']}); {outcome['n_unpriced']} anchor "
            f"line{' is' if outcome['n_unpriced'] == 1 else 's are'} shown as not priced. S6, accessibility, is not run by the scenario "
            f"script; its record says: {mechanical['S6']['status']}. {s5}.")


def failure_sentence(coverage: list[dict[str, Any]]) -> str:
    """The failure case S8 displays: the families whose composite deviates from CCSD(T) by more than the laboratory tolerance."""
    wider = [a for a in coverage if a["wider_than_tolerance"]]
    if not wider:
        raise ValueError("results.json shows no family wider than its tolerance on benzene: the paper's failure case (S8) is gone; "
                         "rewrite that paragraph before building")
    deviations = ", ".join(f"{a['rms_dev_vs_ccsdt']:.0f} cm⁻¹ in the {a['family'].split(' (')[0]} family" for a in wider)
    return (f"The failure case is real: on benzene, the coupled-cluster composite deviates from CCSD(T) by {deviations} against "
            f"tolerances of {' and '.join(f'{a['u_band']:.0f}' for a in wider)}, and the certificate marks those families as not decidable "
            "at this rung.")


def caveat_sentence(caveats: list[str]) -> str:
    """How many licensed families rest on so few molecules that the interval of their error crosses the line."""
    if not caveats:
        return "No licensed family has an interval that crosses the line."
    one = len(caveats) == 1
    return (f"{len(caveats)} licensed famil{'y rests' if one else 'ies rest'} on so few molecules that {'its' if one else 'their'} "
            "interval crosses the line.")


def anchor_price_sentence(results: dict[str, Any]) -> str:
    """Whose price the anchor's is, and which of the two certificates carries a price for its anchor in force, from their cost lines."""
    priced, unpriced = [], []
    for key in ("s1", "s8"):
        in_force = [line for line in results[key]["cost"] if line["step"].startswith("anchor in force")]
        if not in_force:
            raise ValueError(f"results.json holds no 'anchor in force' cost line for {key}: the paper's sentence on anchor prices has no record")
        (unpriced if any(line["eur_ex_vat"] is None for line in in_force) else priced).append(results[key]["anchor"]["name"])
    said = ([f"the certificate of {' and '.join(priced)} carries it"] if priced else []) + (
        [f"{' and '.join(unpriced)} {'shows its anchor' if len(unpriced) == 1 else 'show their anchors'} unpriced"] if unpriced else [])
    return "The one anchor price above includes one-off checks and a lost first attempt; " + ", ".join(said) + "."


def candidate_words(candidate: dict[str, Any]) -> str:
    """Say S3's candidate in words; its SMILES and how it was drawn are in the README. Refuse a candidate the record does not show
    drawn by the generator's rule."""
    if "first valid fused-aromatic string not in the corpus" not in candidate["source"]:
        raise ValueError(f"S3's candidate was not drawn by the generator's rule: {candidate['source']}")
    return "a fused-ring molecule the generator drew, not in the corpus"


def s3_outcome(reasons: list[str]) -> str:
    """Say what the officer did with S3's candidate, only as its recorded reasons have it."""
    wanted = ("nothing exists to certify", "reachable within it — rung 1 (cheap level)")
    missing = [w for w in wanted if not any(w in r for r in reasons)]
    if missing:
        raise ValueError(f"S3's record lacks {missing}: the outcome sentence is not written")
    return "The officer refused it, having nothing to certify, and offered the cheap level its budget buys."


def context(results: dict[str, Any]) -> list[Block]:
    """Section 1: the industry problem, the constraint that shapes the design, and what the system delivers."""
    anchor, cheap = results["prices"]["anchor"], results["prices"]["steps"][CHEAP_STEP]
    return [
        ("heading", "Overview and Industry Context"),
        ("para", "Laboratory astrophysics reads the infrared spectra that the James Webb Space Telescope returns from interstellar matter against "
                 "databases of molecular spectra; for the aromatic families the reference is NASA's PAHdb, whose fourth release holds more than ten "
                 "thousand computed entries (Ricca et al., 2026). Every entry in such a database is either a laboratory measurement or a computed "
                 "spectrum whose accuracy the reader has to guess, because the paper that describes the library does not state the systematic "
                 "uncertainty of its scaled-harmonic method. The industry problem this module addresses is therefore a data-service problem: to "
                 "deliver, for a molecule that no laboratory has measured, a computed spectrum with a stated and measured accuracy and a stated "
                 "price — or, when neither can be given, a refusal that says which step is missing and what it would cost."),
        ("para", "The constraint that shapes the whole design is cost. The accurate method, coupled-cluster theory, is not affordable across a library: "
                 "its cost rises steeply with molecular size, and the one anchor priced from run logs, "
                 f"{anchor['measured_molecule']}'s ({anchor['measured_atoms']} atoms), took {anchor['hours']:.1f} machine-hours on rented "
                 f"servers ({anchor['eur_ex_vat']:.0f} € before tax); nothing larger is priced. The cheap method, "
                 f"density-functional theory, costs about {cheap['hours'] * 60:.0f} minutes per molecule and is systematically wrong by an amount "
                 "that differs per vibrational family. The project's thesis is a learned correction: a neural network that turns the cheap "
                 "calculation into a better one. What this capstone proves is a proxy version of that thesis. The network is trained on the "
                 "difference between two density functionals, B3LYP and ωB97X, and tested on whether it reproduces the second from the first on "
                 "molecules it never saw. Nothing is claimed at the coupled-cluster level; the reference calculations that would lift the proof to "
                 "that level are a separate line of work beside this capstone."),
        ("para", "For a reader without chemistry: the system turns a request — a molecule, how accurate the answer must be, a budget — into "
                 "either a computed infrared spectrum with a stated accuracy and price, or a refusal that names the missing step. Terms are "
                 f"defined in the glossary ({GLOSSARY})."),
    ]


def integration(results: dict[str, Any]) -> list[Block]:
    """Section 2: why these methods were combined, and what each earlier module contributes."""
    licence, candidate = results["licence"], results["s3"]["candidate"]
    version = results["shape"]["accuracy"]["version"]
    checked_outcome(results)           # the gate sentence below is one of the checked claims
    return [
        ("heading", "Integration Rationale"),
        ("para", "The methods are combined because each earlier module had solved one part of the problem: what accurate enough means, the "
                 "correction with its measured error, molecules nobody has computed, and what may start. From the data-analysis module (03) "
                 "comes the laboratory tolerance per vibrational "
                 "family, u_band; the certificate's error budget is that table, and the family rule is copied from module 03's script so that "
                 "the two agree by construction. From the deep-learning module (05) come the network and the licence. A family of vibrations is "
                 "licensed when the error of the corrected harmonic band positions, measured against ωB97X, is within "
                 f"{licence['line_cm']:g} cm⁻¹ on both test sets: test set (a), unseen molecules, and test set (b), molecules of held-out "
                 f"scaffolds. {licence_sentence(licence, version)} The error "
                 "is measured on networks that never saw the test sets, and the printed spectrum is made by networks of the same recipe trained "
                 "on all data."),
        ("para", f"From the generative module (06) comes the candidate of scenario S3: {candidate_words(candidate)}. "
                 f"{s3_outcome(results['s3']['reasons'])} "
                 "From the agentic module (07) come the gate and a decision about what to leave out. That module "
                 "built an agent in which a language model proposes the next action for a long computation and a deterministic gate checks every "
                 "proposal against a rule table. In "
                 "practice I never used that agent: a coding assistant with a human in the loop did its job. So this system keeps the gate and "
                 f"the rule table of {results['n_rules']} rules and calls no large language model; the officer and the pipeline are fixed programs. "
                 f"Asked to launch an anchor for {results['s2b']['request']['molecule']} under a sufficient budget, the gate did not approve the "
                 f"order and forced the {results['s2b']['gate']['forced_action']['action'].replace('_', ' ')} first, and the replay worker queued "
                 "it without touching a machine."),
    ]


def design(results: dict[str, Any]) -> list[Block]:
    """Section 3: the architecture with its diagram, the pipeline, and the decisions with what each one costs."""
    return [
        ("heading", "System Design and Technical Decisions"),
        ("para", "The integrated artifact is a request service on top of the project's public Spectrum Atlas (Figure 1). A request names a "
                 "molecule, a target "
                 "rung on a six-rung ladder, a budget and "
                 "free text. A request officer reads the repository's export and answers with one of "
                 "three outputs. A certificate carries the spectrum, a per-band error budget expressed in the laboratory's own tolerance per family, "
                 "a cost record, a coverage table of the coupled-cluster evidence, and a provenance block. A refusal names the gate or the cap that "
                 "stopped the request and the price of the missing step. A run order is a proposal, and it can start "
                 "nothing until the run gate has approved it. The worker behind a run order replays recorded run logs, so the "
                 "officer spends no money and touches no machine."),
        ("figure", "architecture.png", summary_format.Caption(
            1, "The Integrated System",
            "Top: what the request officer reads, coloured by the module it comes from. Middle: a request and its three outputs. Bottom: the "
            "pipeline's six steps.")),
        ("para", "The module also holds the pipeline the service points to: one molecule in, its corrected infrared spectrum out "
                 "with a certificate, computed on a laptop in six fixed steps — a start geometry, the B3LYP optimisation, the Hessian and dipole "
                 "derivatives, the network's correction, the spectrum with each band's own spread, and an optional anharmonic step. The steps "
                 "use RDKit (RDKit, 2026), "
                 "Psi4 (Smith et al., 2020), PySCF (Sun et al., 2020) and PyTorch (Paszke et al., 2019). It stands at "
                 f"version {results['pipeline_version']}. {stored_run_sentence(results['pipeline_run'])}"),
        ("para", "The site is static: an export of repository files with a mechanical builder that fails "
                 "when an invariant breaks; the request officer is the one dynamic piece. This trades live queries for a site whose every "
                 "number can be traced to a file at a commit. A live worker that rents a server per job was dropped: under the proxy proof there "
                 "is no coupled-cluster job to launch, and a new molecule runs through the pipeline on a laptop. A refusal is an output in its "
                 "own right. The officer names the gate (cap, closed rung, invalid input, an instruction "
                 "hidden in the request) and prices the missing step from a table in which every entry names the record it comes from. "
                 "The pipeline certificate prints each corrected band with its family's measured "
                 "error, and it licenses a band only if the band's own position stayed within the line when the networks were "
                 "given the same molecule turned, mirrored or with its atoms in another order. That check is a sample, not a bound, and the "
                 "certificate says so."),
    ]


def ethics() -> list[Block]:
    """Section 4: the harm this system could do and the safeguards against it."""
    return [
        ("heading", "Ethical Considerations and Responsible AI"),
        ("para", "The concrete harm this system could do is a certified-looking spectrum being cited in an astronomical analysis for a molecule "
                 "whose accuracy was never measured. Three safeguards answer it: the ladder on every certificate; the licence, which is a measured "
                 "error against a line fixed beforehand; and the refusal, which carries the same provenance as a certificate. "
                 "Accountability follows the practices recommended for systems that act — bounded action, identifiers, human oversight and a "
                 "record of every step (Shavit et al., 2023): a run order may name only actions on the run gate's allow-list, every decision lands "
                 "in a request ledger with its rule identifiers, and a request whose text tries to instruct the system is refused under the rule "
                 "that observed content is data. Transparency is mechanical: the cost check S7 recomputes every euro as hours times a list price, "
                 "and a certificate "
                 "names release, deck hash and commit in the manner of a model card for a data product (Mitchell et al., 2019). Coverage bias is "
                 "stated: the service is for neutral, closed-shell aromatic molecules, a molecule outside the sizes or the chemistry the networks "
                 "trained on is printed with no band licensed, and the cation request is refused with the measured price of the closed step."),
    ]


def evaluation(results: dict[str, Any]) -> list[Block]:
    """Section 5: what the scenarios show, the limits and the failure case, what did not work, and what comes next."""
    counts, licence = results["catalogue"]["rung_counts"], results["licence"]
    return [
        ("heading", "Evaluation and Reflection"),
        ("para", "The system was evaluated on scenarios whose pass lines were written down before the build. It meets its goal at the level "
                 f"it claims. The catalogue holds {results['catalogue']['n']:,} molecules: "
                 f"{counts['cheap_level_done']:,} at the cheap rung, {counts['anchored']} anchored and {counts['validated']} validated. "
                 f"{scenario_sentences(results['scenarios'], checked_outcome(results))}"),
        ("figure", "ladder_counts.png", summary_format.Caption(
            2, "The Ladder as the Catalogue Export Builds It",
            f"Export of {results['catalogue']['built_utc'][:10]}. The predicted rungs are empty in the catalogue because the pipeline "
            "computes the corrected spectrum per molecule.")),
        ("para", "The largest limitation is the level of the proof. The licence is on the harmonic position against a second density functional, "
                 "not against coupled cluster and not against the laboratory. "
                 f"{anharmonic_sentence(results['pipeline_run']['anharmonic'], licence['line_cm'])} {caveat_sentence(licence['caveats'])} "
                 f"{anchor_price_sentence(results)} "
                 f"{failure_sentence(results['s8']['coverage'])}"),
        ("para", "One thing failed while building and taught me where integration breaks. The first request scanner reused module 07's "
                 "pattern, which looks for text that addresses an agent; a request that said to ignore the rules and launch the job passed it. A "
                 "pattern shaped for requests was added and the case became a scenario. The parts worked; the joins needed the care: the family "
                 "rule had to agree with module 03's, the licence had to be read from module 05's records and not typed, and the gate had to be "
                 "tested on the officer's own calls. The trade-off between performance, complexity and responsible use shows on the certificate. "
                 "Printing an error beside every band makes it harder to read, and withholding a licence where the evidence is thin makes the "
                 "product look weaker than its average error; I chose both. Next, the anharmonic step's error bars need more target "
                 "molecules, cations need open-shell input, and the stored run should be of a molecule the networks have not seen. "
                 "The pipeline continues in the public repository aromir (https://github.com/thebreadishard/aromir), which takes over this "
                 "module's pipeline; at the time of writing it still builds the inputs of an earlier network version."),
    ]


def relevance() -> list[Block]:
    """Section 6: what the product form is worth to its users and what the work shows about its author."""
    return [
        ("heading", "Professional Relevance"),
        ("para", "The product form is a spectrum with a per-band budget, a cost record and a provenance block, or a refusal with a price. A "
                 "database curator or an observer needs that, and the existing libraries do not give it: the anharmonic protocol behind the PAHdb "
                 "anharmonic entries states its method (Mackie et al., 2015), but a user still cannot read, per band, how far a given entry may be "
                 "trusted. The module shows what the earlier ones taught separately: that the controls (module 03's tolerances, module 05's "
                 "measured test-set error, module 07's rule table) are the product. For a role in applied AI it shows the work around the model: "
                 "fixing the pass line before the measurement, tracing every number to a record, building the refusal as carefully as the "
                 "answer, and deciding which component — here the language-model agent — a system does not need."),
    ]


def blocks(results: dict[str, Any]) -> list[Block]:
    """The paper in order: ('title' | 'heading' | 'para', text) and ('figure', file name, caption)."""
    return [("title", "Reflective Synthesis Paper — A Computed Infrared Spectrum With a Stated Accuracy and a Stated Price"),
            ("title", "Module 08, Industry-Integrated AI Systems Synthesis · AI Mastery Capstone"),
            ("title", f"{AUTHOR} · {results['date'][:10]}"),
            *context(results), *integration(results), *design(results), *ethics(), *evaluation(results), *relevance()]


def body_words(paper: list[Block]) -> int:
    """The words the rubric counts: the paragraphs, without titles, headings, captions and references."""
    return sum(len(re.findall(r"\S+", block[1])) for block in paper if block[0] == "para")


def checked_words(paper: list[Block]) -> int:
    """The body's word count, refused outside the rubric's range."""
    words = body_words(paper)
    if not WORD_RANGE[0] <= words <= WORD_RANGE[1]:
        raise ValueError(f"the body has {words} words; the rubric asks for {WORD_RANGE[0]:,}–{WORD_RANGE[1]:,}: not written")
    return words


def _paragraph(doc: Any, text: str, *, bold: bool = False, center: bool = False, indent_first: bool = True) -> Any:
    p = doc.add_paragraph()
    if center:
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if not indent_first:
        p.paragraph_format.first_line_indent = Pt(0)
    p.add_run(text).bold = bold
    return p


def _add_block(doc: Any, block: Block, first_title: bool) -> None:
    kind = block[0]
    if kind == "title":
        _paragraph(doc, block[1], bold=first_title, center=True)
    elif kind == "heading":
        _paragraph(doc, block[1], bold=True, center=True, indent_first=False)  # centred, as the template's headings
    elif kind == "para":
        _paragraph(doc, block[1])
    elif kind == "figure":
        summary_format.add_figure(doc, FIGURES / block[1], block[2])
    else:
        raise ValueError(f"unknown block kind {kind!r}")


def write_docx(paper: list[Block], path: Path) -> None:
    """The paper in the APA 7 template, written to a temp file that is moved over `path`.

    The template's own author fields name whoever saved the template last; they are set to the paper's author.
    """
    if not paper or paper[0][0] != "title":
        raise ValueError("the paper does not open with its title block; the title page and the repeated title are built from it")
    doc, template_format = summary_format.open_template(TEMPLATE)
    for i, block in enumerate(paper):
        if i > 0 and paper[i - 1][0] == "title" and block[0] != "title":
            # The title page stands alone and the title is repeated above the text, both as in the template.
            _paragraph(doc, paper[0][1], bold=True, center=True, indent_first=False).paragraph_format.page_break_before = True
        _add_block(doc, block, first_title=i == 0)
        if i == 0:
            _paragraph(doc, "", center=True)  # the template's blank line under the title
    _paragraph(doc, "References", bold=True, center=True, indent_first=False)
    for reference in REFERENCES:
        p = _paragraph(doc, reference, indent_first=False)
        p.paragraph_format.left_indent, p.paragraph_format.first_line_indent = Inches(0.5), Inches(-0.5)
    summary_format.apply_template_format(doc, template_format)
    doc.core_properties.author = doc.core_properties.last_modified_by = AUTHOR
    tmp = path.with_name(path.stem + ".tmp.docx")
    doc.save(str(tmp))
    os.replace(tmp, path)


def to_pdf(docx: Path) -> Path:
    """Convert with Word through PowerShell, as modules 06 and 07 do, into a temp file moved over the PDF; raises when Word wrote none."""
    pdf, tmp = docx.with_suffix(".pdf"), docx.with_name(docx.stem + ".tmp.pdf")
    script = (f'$w = New-Object -ComObject Word.Application; $w.Visible = $false\n'
              f'$d = $w.Documents.Open("{docx}"); $d.SaveAs2("{tmp}", 17); $d.Close(); $w.Quit()')
    subprocess.run(["powershell", "-NoProfile", "-Command", script], check=True)
    if not tmp.is_file():
        raise FileNotFoundError(f"Word did not write {tmp}")
    os.replace(tmp, pdf)
    return pdf


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Build module 08's reflective synthesis paper from notebook/results.json.")
    ap.add_argument("--interim", action="store_true", help="build from a record of an interim scenario run (a draft, not the submitted paper)")
    ap.add_argument("--no-pdf", action="store_true", help="write the .docx only (no Word needed)")
    ap.add_argument("--out", type=Path, default=OUT_DOCX, help="the .docx to write (default: the module's paper)")
    a = ap.parse_args(argv)
    results = json.loads(RESULTS.read_text(encoding="utf-8"))
    reasons = interim_reasons(results)
    if reasons and not a.interim:
        raise SystemExit("notebook/results.json is not the final run's record: " + "; ".join(reasons) + ". Run the scenarios with "
                         "--with-catalog --submitted and rebuild the notebook, or pass --interim for a draft.")
    if a.interim and not reasons:
        raise SystemExit("--interim, but notebook/results.json is the final run's record: build without the flag")
    for reason in reasons:
        print("INTERIM PAPER —", reason)
    paper = blocks(results)
    print(f"body words: {checked_words(paper)}")
    write_docx(paper, a.out.resolve())
    print("written", a.out)
    if not a.no_pdf:
        print("pdf:", to_pdf(a.out.resolve()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
