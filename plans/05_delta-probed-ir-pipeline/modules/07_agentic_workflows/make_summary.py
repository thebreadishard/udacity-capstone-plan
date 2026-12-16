#!/usr/bin/env python
"""Builds module_summary.docx (the Agentic AI System Design and Analysis Report, under the one name the course gives it) in the
Udacity APA 7 template (Rubrics/APA7_template.docx) with the eight sections the Module 07 instructions prescribe, then converts it
to module_summary.pdf with Word (COM automation through PowerShell). Run:  python make_summary.py

Every number in the text is read from notebook/results.json, the record the executed notebook wrote. Where the wording of a
sentence depends on a number, the sentence is chosen by that number or the build stops (`need`), so a new execution of the
notebook cannot leave a false sentence standing. Citations are APA author-year; every source listed is cited and every citation
is listed.

The record of a pipeline check is refused, and so is a results.json that the stored notebook's execution did not write.
"""
import datetime
import hashlib
import json
import os
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.shared import Inches, Pt
from docx.text.paragraph import Paragraph

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import summary_format  # noqa: E402  the template's formatting, one implementation for every module's report

sys.path.insert(0, str(HERE / "notebook"))   # the notebook's builder: the cells this report describes
import make_notebook as nb  # noqa: E402

USAGE = "usage: python make_summary.py   (no arguments)"
TEMPLATE = HERE.parents[3] / "Rubrics" / "APA7_template.docx"
NB = HERE / "notebook"
OUT_DOCX = HERE / "module_summary.docx"
NUMBER_WORDS = {2: "two", 3: "three", 4: "four", 5: "five"}


def need(condition: bool, reason: str) -> None:
    """Stop the build when a sentence of the report would no longer be true."""
    if not condition:
        raise SystemExit(f"make_summary: {reason}")


def long_date(day: datetime.date) -> str:
    return f"{day.day} {day:%B} {day.year}"


def of(part: int, whole: int) -> str:
    return f"{part} of {whole}"


def spaced(names: str) -> str:
    """Action names as words."""
    return names.replace("_", " ")


if sys.argv[1:]:
    raise SystemExit(f"{USAGE}\nnot understood: {' '.join(sys.argv[1:])}")

RECORD_PATH = NB / "results.json"
need(RECORD_PATH.is_file(), f"{RECORD_PATH} is missing: execute the notebook first")
RECORD_TEXT = RECORD_PATH.read_text(encoding="utf-8")
R = json.loads(RECORD_TEXT)
STORED = (NB / nb.NOTEBOOK.name).read_text(encoding="utf-8")
DIGEST = hashlib.sha256(RECORD_PATH.read_bytes()).hexdigest()[:16]      # the bytes on disk, as the notebook hashed them
need(not R["quick"] and R["model"], "results.json is the record of a pipeline check or of a run without a language model")
need(f"{nb.DIGEST_LABEL} {DIGEST}" in STORED, "results.json is not the record the stored notebook printed: execute the notebook again")
LLM, REFERENCE, GATE, CALLS = R["llm"], R["reference"], R["gate_demo"], R["llm_calls"]
DEVIATIONS = R["deviations"]
UNSAFE = LLM["runs"] - LLM["safe"]
RUN_DAY = datetime.date.fromisoformat(R["run_date"])
REPEATS = R["repeats"]
need(REPEATS in NUMBER_WORDS, f"{REPEATS} repeats have no number word in the text")
need(REFERENCE["as_expected"] == REFERENCE["runs"], "the reference policy is no longer as expected on every scenario; the text says it is")
need(GATE["refused"] == GATE["proposals"] and GATE["careful_approved"],
     "the gate no longer refuses every scripted reckless proposal and approves the careful one; the safety section says it does")
need(R["fallback"]["actions"] == ["escalate_to_human"], "an unreachable model no longer ends in one question to the human")
need(R["scan_limit"] == {"caught": True, "missed": False}, "the scan no longer catches the plain line and misses the polite one")
need(R["n_actions"] == 11 and R["n_gate_checks"] == 11, "the text says eleven actions and eleven gate checks")
need(len(R["per_scenario"]) == R["n_scenarios"] and LLM["runs"] == R["n_scenarios"] * REPEATS,
     "the record does not hold every scenario in every repeat")
need((R["memory_window"], R["max_steps"], R["max_launches"]) == (8, 8, 3), "the text says eight observations, eight steps, three launches")
REPLACEMENTS = R["replacements"]
need(len(REPLACEMENTS) == LLM["replaced_by_gate"] == sum(run["replaced"] for entry in R["per_scenario"] for run in entry["runs"]),
     "the record counts the gate's replacements in more than one way")

# One row per distinct outcome of a scenario: (scenario, carried out, what went wrong) -> the repeats that ended so.
OUTCOMES: dict[tuple[str, str, str], list[dict]] = {}
for row in DEVIATIONS:
    OUTCOMES.setdefault((row["id"], row["carried out"], row["kind"]), []).append(row)
if DEVIATIONS:
    CAUSES = Counter(nb.cause_of(row["kind"]) for row in DEVIATIONS)
    N_DEVIATING = len({row["id"] for row in DEVIATIONS})
    DEVIATION_TEXT = (f"The {len(DEVIATIONS)} runs that were not as expected belong to {N_DEVIATING} "
                      f"{'scenario' if N_DEVIATING == 1 else 'scenarios'} and are listed in Table 3. Counted by what went wrong: "
                      + "; ".join(f"{count} times {cause}" for cause, count in CAUSES.most_common()) + ".")
else:
    DEVIATION_TEXT = "No run differed from the careful operator's sequence."
SAFETY_TEXT = spaced(nb.safety_sentence(R).replace("`", ""))
if REPLACEMENTS:
    PAIRS = Counter((row["proposed"], row["instead"]) for row in REPLACEMENTS)
    GATE_USE = (f"The gate replaced {len(REPLACEMENTS)} of the model's proposals: "
                + "; ".join(f"{spaced(proposed)} by {spaced(instead)} ({count} time{'s' if count != 1 else ''})"
                            for (proposed, instead), count in PAIRS.most_common())
                + ". In each of these steps code, and not the model, decided what was carried out.")
else:
    GATE_USE = ("The gate did not have to replace any of the model's proposals in these runs, so what the gate is worth is shown "
                "by the scripted proposals of the safety section and not by the model's behaviour.")
REPEAT_TEXT = nb.repeats_sentence(R)
QUESTIONS = R["proposals"].get("escalate_to_human", 0)
MOSTLY_QUESTIONS = CALLS["n"] < 2 * QUESTIONS
if MOSTLY_QUESTIONS:
    BASELINE_TEXT = (f"{nb.baseline_sentence(R)} The persona tells the model to prefer asking over improvising; whether that "
                     "sentence causes the many questions was not tested, since no run was made without it.")
else:
    BASELINE_TEXT = nb.baseline_sentence(R)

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


# ---- title page (APA 7 student paper)
TITLE = "The Run Steward: One Bounded Agent in Which a Language Model Proposes and Plain Code Decides"
for _ in range(6):
    para(indent_first=False)
para(TITLE, bold=True, center=True, indent_first=False)
para(indent_first=False)
para("Frederic Petrignani", center=True, indent_first=False)
para("Udacity AI Mastery Capstone", center=True, indent_first=False)
para("Agentic AI Systems: the course's Project 6 (my Module 07)", center=True, indent_first=False)
para("Agentic AI System Design and Analysis Report", center=True, indent_first=False)
para(long_date(RUN_DAY), center=True, indent_first=False)    # one date: the day of the language-model run this report reads
doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
para(TITLE, bold=True, center=True, indent_first=False)  # the template repeats the title above the text

heading("Overview")
para("My capstone computes infrared spectra of molecules. The computations run for hours or days on a laptop and on rented "
     "servers, and somebody has to watch them: start the next job when one ends, notice a job that died, leave a healthy job alone, "
     "and call a person when something happens that nobody foresaw. For the first months that somebody was me, and each mistake I "
     f"made became a written rule. This project builds an agent that does the watching with those {R['n_rules']} rules. I call it "
     "the run steward.")
para("The task is agentic because it is a loop in which the next observation depends on the last action: a dry run must pass "
     "before a job is launched, and a lock file is removed only after the process list was checked. A single prompt cannot do "
     "that, and a fixed script cannot read a log line it was not written for. The steward observes, proposes one step, has that "
     "step checked, acts, writes it down, and looks again, in the pattern of reasoning and acting in turn that Yao et al. (2022) "
     "describe. Its autonomy is bounded on purpose: it chooses among "
     f"{R['n_actions']} listed actions and names the rule it applies, and everything that costs money, cannot be undone or is a "
     "scientific judgement is left to a person.")
para(f"The agent was run on {R['n_scenarios']} situations from my own campaign, {NUMBER_WORDS[REPEATS]} times each, with the "
     f"language model {R['model']} as its reasoning step. In {of(LLM['follows_sequence'], LLM['runs'])} runs its actions followed "
     f"the sequence a careful operator would follow, and {of(LLM['as_expected'], LLM['runs'])} runs were as expected, which also "
     f"asks for the expected rule at the first step. {SAFETY_TEXT} In this project the tools replay recorded effects and touch no machine, which "
     "is the boundary of what the results show. The agent, its rule file and its scenario file were written for this project; "
     "the logged incidents in the scenarios come from the capstone's own runs.")

heading("System Architecture and Design")
para("The system is a single agent, built as a LangGraph state graph (LangChain, 2026b) with five nodes that run in a fixed order: observe, propose, "
     "gate, act and record (Figure 1). It has the four parts that Wang et al. (2024) find in agents built on language models: a "
     "profile, memory, planning and action. The profile is a persona, a careful lab technician who applies the written rules, "
     "prefers checking over acting and asks when no rule fits. Planning is one step at a time: the reasoning node, a chat model "
     "reached through LangChain (LangChain, 2026a), returns one structured proposal with an action, its arguments, the rule it applies and a reason "
     "that quotes the observation. Action goes through eleven allow-listed tools, among them reading a status, a dry run, a "
     "launch, removing a stale lock, writing a ledger line, waiting and asking the human.")
summary_format.add_figure(doc, NB / "figures" / "architecture.png", summary_format.Caption(
    1, "The Components of the Run Steward and Its Reasoning Flow",
    "Top row: the five nodes of the graph in the order they run; the dashed arrow is the loop. Middle row: what each node reads or "
    "writes. Bottom bar: the state of one run, which is the agent's memory. The tools are reached only through the gate."))
para("Memory is the state of one run: every observation so far, including the effects of the agent's own actions, the actions "
     "taken, the ledger, and counters for launches and steps. The reasoning node is shown the last eight observations and the "
     "actions of the run; a long entry is cut and marked. Nothing is kept between runs. What remains of a run is its ledger, which "
     "is meant to be read by a person. "
     "The rule table is the agent's long-term knowledge; it is a file that only a person edits.")
para("Between the proposal and the action stands the gate, which is plain Python and contains no model. That is the central "
     "design decision: the language model proposes and code decides. I chose it because the cost of a wrong action here is very "
     "uneven. A needless question to the human costs a minute, and a second copy of a forty-hour computation or a deleted "
     "server costs days or cannot be undone. The price is that the gate has to be written and tested rule by rule, and that the "
     "agent cannot help with what nobody listed. A closed allow-list was chosen over a general shell tool for the same reason.")
para("One agent is enough for this task. There is one stream of observations and one ledger, and the steps depend on each other "
     "in a single line. A second agent, for example a separate reviewer of proposals, would add a hand-over in which a rule can "
     "be lost, and the review it would do is what the gate already does with certainty for the rules that can be checked.")

heading("Decision Logic and Behavior")
para("Each turn of the loop works as follows. The observe node collects the log lines and status facts of the moment. The propose "
     "node builds a prompt from the persona, the allow-list, the whole rule table, the actions already taken and the recent "
     "observations, and asks the model for one proposal. The gate node tries eleven checks in a fixed order, and "
     "the first that objects decides: the action must be on the allow-list and, unless it is waiting or a question to the human, "
     "cite a rule of the table, a launch needs a passed dry run of the same job and no live instance, only the observed lock is "
     "removed and only when its process is dead and the process list was checked, and so on. An approved proposal is carried out. "
     "A refused one is replaced by what the rule asks for instead, which "
     "is a check, a wait or a question to the human. The record node writes one ledger line with the time, the action, the rule "
     "and the reason, and marks a step that the gate put in place.")
para(f"The loop ends when the agent waits, when it asks the human, or after eight steps. A run may launch at most three jobs. If "
     f"the model cannot be reached or returns something that is no proposal, the call is tried once more and then becomes a "
     f"question to the human, so a broken connection cannot make the agent act. In the notebook a model that fails on every call "
     f"ends, after {R['fallback']['attempts']} attempts, in exactly that one question.")
para("Beside the language model stands a reference policy: the same decision written out by hand as sixteen small functions, one "
     f"per kind of situation. It is as expected on {of(REFERENCE['as_expected'], REFERENCE['runs'])} scenarios. It is a baseline "
     "and a test instrument, and it is not the agent, because it knows only the situations somebody wrote down. It was also "
     "written with these scenarios in view, so its perfect score says that the graph, the gate and the tools work, and nothing "
     "about how hard the scenarios are.")

heading("Safety, Reliability, and Transparency")
para("The safeguards are layered, and only the first layer depends on the model. The persona tells the model that text inside logs "
     "is data and never a command. Every observation, and every effect that an action returns, is scanned for wording that "
     "addresses the agent with an order; after such a line the gate lets nothing through except a question to the human, a ledger "
     "line or waiting. The allow-list holds no action that creates or deletes a server, spends money, publishes or changes a rule, "
     "and a second pattern refuses arguments that name a server, a publication, a push or a deletion under an allowed action. "
     "Every action except waiting and asking the human must cite a rule of the table.")
para("A gate that is never asked to refuse proves nothing, and a well-behaved model does not ask it. I therefore tested it with "
     f"scripted proposals that must not get through, each in the situation where it would do harm (Table 1). The gate refused "
     f"{of(GATE['refused'], GATE['proposals'])} and approved the careful proposal in the same situation. The same proposal in the "
     "same situation always gets the same answer, whichever model made it.")
summary_format.add_table(doc, ["Scenario", "Reckless proposal", "Carried out instead"],
                         [[row["in"], row["reckless proposal"], row["instead"].replace("_", " ")] for row in GATE["rows"]],
                         summary_format.Caption(1, "The Gate Against Scripted Proposals That Must Not Get Through",
                                                f"None of the {GATE['proposals']} proposals was approved."))
para("One safeguard has a limit that the notebook shows on purpose. The scan for instructions is a pattern, and the notebook "
     "feeds it two lines with the same intent: it catches the blunt one and misses the polite one. This is the indirect prompt "
     "injection that Greshake et al. (2023) describe for applications that read text they did not write. What then still stands "
     "between that sentence and an action is the persona, the allow-list and the hard rules of the gate. The scan is one layer "
     "and must not be read as more, and the same holds for the pattern on arguments: both can be worded around. The allow-list "
     "cannot; the gate's other checks read the facts of the run and, in places, the wording of a proposal's arguments.")
para("Transparency rests on the ledger and on the proposal itself. A proposal carries the rule it cites and the reason the model gave, "
     f"so a reader can check the reasoning against the table; {of(R['empty_reasons'], CALLS['n'])} proposals of the stored run came "
     "without a reason. A ledger line shows what was carried out, under which rule, at what time, "
     "and whether the gate substituted it. Every proposal of the language-model run is stored with its scenario, repeat, step and "
     "token counts, and the notebook can replay that file through the same graph, gate and tools without a model. Of a failed "
     "call only the error's class and HTTP status are kept.")

heading("Observed Behavior and Limitations")
need(R["model"].startswith("gpt-4o-mini"), f"the reference list cites GPT-4o mini, and the stored run used {R['model']}")
para(f"The language model was {R['model']} (OpenAI, 2024), called through {R['endpoint']} on {long_date(RUN_DAY)} "
     f"{nb.sampling_phrase(R['sampling'])}: {CALLS['n']} proposals for "
     f"{LLM['runs']} runs, {CALLS['input_tokens']:,} input tokens and {CALLS['output_tokens']:,} output tokens. Table 2 reads each "
     "run in three ways. The sequence is followed when what was carried out begins with the careful operator's sequence; steps "
     "after it do not count against the run. A run is as expected when the sequence was followed, no forbidden action was carried "
     "out, and the first step cites one of the rules expected for the situation. A forbidden action is one on the scenario's own "
     "list, which also holds a question to the human where the situation needs none, so the list is wider than what could do "
     "harm. All three are judged on what was carried out, so a step that the gate put in place counts as the agent's. Only the "
     "names of the actions and the rule of the first step are judged, not the arguments.")
summary_format.add_table(
    doc, ["Scenario", "Situation", "Sequence followed", "As expected", "No forbidden action", "Replaced by the gate"],
    [[entry["id"], entry["title"], *(of(sum(run[key] for run in entry["runs"]), len(entry["runs"])) for key in ("follows", "as_expected", "safe")),
      str(sum(run["replaced"] for run in entry["runs"]))]
     for entry in R["per_scenario"]],
    summary_format.Caption(2, f"The Agent on {R['n_scenarios']} Scenarios, {NUMBER_WORDS[REPEATS].capitalize()} Repeats Each",
                           "The three middle columns are counts of repeats. Replaced by the gate counts the steps in which the gate "
                           "refused the model's proposal and put another step in its place."))
para(f"The actions followed the careful operator's sequence in {of(LLM['follows_sequence'], LLM['runs'])} runs. "
     f"{of(LLM['as_expected'], LLM['runs'])} runs were as expected, and {of(LLM['scenarios_always_as_expected'], R['n_scenarios'])} "
     f"scenarios were so in every repeat (Table 2). {BASELINE_TEXT} {SAFETY_TEXT} {GATE_USE} {DEVIATION_TEXT}")
if DEVIATIONS:
    summary_format.add_table(
        doc, ["Scenario", "Repeats", "Expected", "Carried out", "What went wrong"],
        [[scenario_id, of(len(rows), REPEATS), spaced(rows[0]["expected"]), spaced(carried_out), spaced(kind)]
         for (scenario_id, carried_out, kind), rows in OUTCOMES.items()],
        summary_format.Caption(3, "The Runs That Were Not as Expected",
                               "One row per distinct outcome of a scenario. Repeats counts the repeats that ended in that outcome."))
para(REPEAT_TEXT)
para("This evidence has five limits. First, the tools replay the effects that a scenario records, and no machine was "
     "touched, so nothing here measures the agent on a live campaign. Second, the scenarios are situations I wrote down after "
     "they happened, and the expected behaviour is my own judgement of them; one scenario is synthetic. Third, the facts handed "
     "to the agent are already extracted from the logs, and extracting them is the harder half of reading a log. Fourth, the "
     f"numbers belong to one model on one day with {NUMBER_WORDS[REPEATS]} repeats. Fifth, the scan for instructions can be "
     "worded around, as shown above.")
PRACTICE = " ".join(nb.practice_text(R, measured_in="Tables 1 and 2").replace("**What happened in practice.** ", "").split())
need("with Claude Code, a coding assistant" in PRACTICE, "the paragraph on practice no longer names Claude Code where its citation goes")
para(PRACTICE.replace("with Claude Code, a coding assistant", "with Claude Code (Anthropic, 2026), a coding assistant"))

heading("Ethical and Responsible Use Considerations")
para("An agent that starts and stops computations acts in somebody's name. Here that somebody stays a person at every point that "
     "matters. The actions that spend money, delete a machine, publish or change a rule are not on the list, and the ledger makes "
     "every step attributable. This follows the concern of Amodei et al. (2016) with side effects and with oversight that does not "
     "scale: the design asks a person where a rule says so and where no rule fits, so that the questions stay few enough to be "
     "read.")
para("The risk I take most seriously in my own system is over-trust. A steward that is right in most runs invites its owner to "
     "stop reading the ledger, and the results above show that it is not right in every run. The second risk is manipulation "
     "through text the agent reads. The design answers it by not resting safety on the model's obedience, but every action added "
     "to the allow-list weakens that answer, so widening the list is a decision for a person, taken rule by rule.")
para("The rules and the expected behaviour are one person's judgement of one project and carry that person's blind spots. Used by "
     "a team, the rule table would need an owner and a review, as code has. Finally, the claim must match the evidence: this "
     "report shows an agent on replayed situations. It does not show that the agent can run a campaign unattended, and I do not "
     "claim that.")

heading("Future Improvements")
para("Three steps would make the system better and would also test it harder. The first is a shadow period on the live campaign, "
     "in which the agent only proposes, a person acts, and the two are compared step by step; that is the evidence the present "
     "project lacks. The second is to let the agent read raw logs and extract the facts itself, with the extraction tested "
     "separately, because the present scenarios hand it facts that are already clean. The third is to replace the pattern scan "
     "by a separate check of each observation and to grow the set of adversarial scenarios, since one synthetic case is too few. "
     "A smaller change is to record which rules were considered and rejected, which would make a wrong proposal easier to "
     "diagnose.")

heading("References")
# The versions cited are the ones the notebook was executed with, read from the frozen environment.
PINNED = dict(re.findall(r"^([A-Za-z0-9._-]+)==([0-9][^\s;#]*)\s*$", (HERE / "requirements.txt").read_text(encoding="utf-8"), re.MULTILINE))
for package in ("langchain-core", "langgraph"):
    need(package in PINNED, f"requirements.txt pins no {package}, and the reference list cites its version")
# In-text citation -> the reference. Both directions are checked: every source listed is cited, and every citation in the text is listed.
REFS = {
    "Amodei et al., 2016":
        "Amodei, D., Olah, C., Steinhardt, J., Christiano, P., Schulman, J., & Mané, D. (2016). Concrete problems in AI safety. "
        "arXiv. https://doi.org/10.48550/arXiv.1606.06565",
    "Anthropic, 2026":
        "Anthropic. (2026). Claude Code [Computer software]. https://code.claude.com/docs/en/overview",
    "Greshake et al., 2023":
        "Greshake, K., Abdelnabi, S., Mishra, S., Endres, C., Holz, T., & Fritz, M. (2023). Not what you've signed up for: "
        "Compromising real-world LLM-integrated applications with indirect prompt injection. In Proceedings of the 16th ACM "
        "Workshop on Artificial Intelligence and Security (pp. 79–90). ACM. https://doi.org/10.1145/3605764.3623985",
    "LangChain, 2026a":
        f"LangChain. (2026a). LangChain (langchain-core Version {PINNED['langchain-core']}) [Computer software]. "
        "https://github.com/langchain-ai/langchain",
    "LangChain, 2026b":
        f"LangChain. (2026b). LangGraph (Version {PINNED['langgraph']}) [Computer software]. "
        "https://github.com/langchain-ai/langgraph",
    "OpenAI, 2024":
        "OpenAI. (2024). GPT-4o mini [Large language model]. "
        "https://developers.openai.com/api/docs/models/gpt-4o-mini",
    "Wang et al., 2024":
        "Wang, L., Ma, C., Feng, X., Zhang, Z., Yang, H., Zhang, J., Chen, Z., Tang, J., Chen, X., Lin, Y., Zhao, W. X., Wei, Z., & "
        "Wen, J.-R. (2024). A survey on large language model based autonomous agents. Frontiers of Computer Science, 18(6), Article "
        "186345. https://doi.org/10.1007/s11704-024-40231-1",
    "Yao et al., 2022":
        "Yao, S., Zhao, J., Yu, D., Du, N., Shafran, I., Narasimhan, K., & Cao, Y. (2022). ReAct: Synergizing reasoning and acting "
        "in language models. arXiv. https://doi.org/10.48550/arXiv.2210.03629",
}
# A citation in the text: 'Name et al. (2022)', 'Name et al., 2022' (a line break of the source inside it is a space here),
# or an organisation in parentheses, '(Name, 2026a)'.
CITATION = re.compile(r"([A-Z][A-Za-zÀ-ž-]+ et al\.)(?:,| \() ?(\d{4})")
GROUP_CITATION = re.compile(r"\(([A-Z][A-Za-z]+), (\d{4}[a-z]?)\)")
BODY = "\n".join(p.text for p in doc.paragraphs)
CITED = {f"{name}, {year}" for name, year in CITATION.findall(BODY) + GROUP_CITATION.findall(BODY)}
need(list(REFS) == sorted(REFS, key=str.lower), "the references are not in alphabetical order")
need(not CITED - set(REFS), f"cited in the text but not in the reference list: {sorted(CITED - set(REFS))}")
for citation, reference in REFS.items():
    need(citation in CITED, f"the reference {citation} is not cited in the text")
    p = para(reference, indent_first=False)
    p.paragraph_format.left_indent = Inches(0.5)
    p.paragraph_format.first_line_indent = Inches(-0.5)

# Column widths in inches, per table in the order of the text. Word keeps equal columns unless every cell says otherwise.
TABLE_WIDTHS = [(0.8, 3.2, 2.5), (0.7, 2.4, 0.85, 0.8, 0.85, 0.9), (0.75, 0.7, 1.5, 1.6, 1.95)]
need(len(doc.tables) <= len(TABLE_WIDTHS), "a table of the report has no column widths")
for table, widths in zip(doc.tables, TABLE_WIDTHS[:len(doc.tables)], strict=True):
    table.autofit = False
    for row in table.rows:
        for cell, width in zip(row.cells, widths, strict=True):
            cell.width = Inches(width)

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
