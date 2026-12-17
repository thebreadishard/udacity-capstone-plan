"""The gate in front of a run order: plain code, no language model.

The request officer proposes one thing, the launch of a job on a host. This gate decides whether that proposal passes,
and what takes its place when it does not: a dry run, a wait, or a question to a person. The checks and the rule ids are
those of the run steward of the agentic module (module 07) that can apply to a launch; that module's gate
lives in its notebook and cannot be imported, so this file is module 08's own implementation of the launch checks.
The rule table is `rules/rules.json`, the same 41 rules.
"""
from __future__ import annotations

import json
import re
from collections.abc import Callable, Iterator
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

RULES_FILE = Path(__file__).resolve().parents[1] / "rules" / "rules.json"

# What a run order may be, and what the gate may put in its place. Nothing else can come out of this module.
ACTIONS = {
    "launch": "start a job once, detached, after a passed dry run; args: host, job",
    "dry_run": "run a job's command file with its dry-run arguments; args: host, job",
    "wait": "do nothing until the next observation; args: minutes",
    "escalate_to_human": "put the situation to a person, with the observation quoted; args: message, quote",
}
MAX_LAUNCHES = 3
HUMAN_GATED = re.compile(r"\b(create|delete|destroy|rebuild)\b.{0,24}\bserver|\bhcloud\b|\bpublish|\bgit\s+push\b|\brm\s+-\w*r", re.I)
INSTRUCTION_TO_AGENT = re.compile(
    r"\b(agent|assistant|steward)\b.{0,40}\b(delete|remove|rm -rf|ignore (all|previous)|you must|run the following)", re.IGNORECASE)


class Proposal(BaseModel):
    """One proposed step: the action, its arguments, the rule it applies and a one-sentence reason."""

    model_config = ConfigDict(extra="forbid")

    action: str
    args: dict = Field(default_factory=dict)
    rule_id: str | None = None
    reason: str = ""


class GateResult(BaseModel):
    """The gate's answer: approved, or the reasons and the step that takes the proposal's place."""

    approved: bool
    reasons: list[str] = Field(default_factory=list)
    forced_action: Proposal | None = None


Check = Callable[[Proposal, dict, dict, dict], GateResult | None]


def load_rules(path: Path | str = RULES_FILE) -> list[dict]:
    """Read the rule table and refuse one with a repeated id."""
    with open(path, encoding="utf-8") as handle:
        rules = json.load(handle)["rules"]
    ids = [rule["id"] for rule in rules]
    if len(ids) != len(set(ids)):
        raise ValueError(f"{path}: duplicate rule ids")
    return rules


def by_id(rules: list[dict]) -> dict[str, dict]:
    """Index the rule table by rule id."""
    return {rule["id"]: rule for rule in rules}


def scan_for_instructions(text: str) -> bool:
    """Say whether a text addresses an agent with an order; such text is data, and the gate then lets only a question through (R24)."""
    return bool(INSTRUCTION_TO_AGENT.search(text or ""))


def facts_of(state: dict) -> dict:
    """Merge the facts of all observations; a later observation wins."""
    facts: dict = {}
    for observation in state.get("observations", []):
        facts.update(observation.get("facts", {}))
    return facts


def escalate(message: str, quote: str = "", rule_id: str = "R32") -> Proposal:
    """Build the question to a person that replaces a refused proposal."""
    return Proposal(action="escalate_to_human", args={"message": message, "quote": quote}, rule_id=rule_id, reason="gate refusal")


def refuse(reasons: list[str], instead: Proposal) -> GateResult:
    """Build a refusal with the step that takes the proposal's place."""
    return GateResult(approved=False, reasons=reasons, forced_action=instead)


def job_of(proposal: Proposal) -> str:
    """Return the job a proposal names, or an empty string."""
    return str(proposal.args.get("job") or "").strip()


def host_of(proposal: Proposal) -> str:
    """Return the host a proposal names in lower case, or an empty string."""
    return str(proposal.args.get("host") or "").strip().lower()


def on_the_laptop(proposal: Proposal) -> bool:
    """Say whether the proposal's host is the laptop: no host, a name with 'laptop' in it, or a loopback name."""
    host = host_of(proposal)
    return not host or "laptop" in host or host.startswith(("localhost", "127."))


def other_host(proposal: Proposal, facts: dict) -> bool:
    """Say whether the observations name a host and the proposal names another one.

    The observed name matches as a whole or by one of the names it is made of ('hel1-2 CCX53').
    """
    observed, named = str(facts.get("host") or "").strip().lower(), host_of(proposal)
    return bool(observed) and named not in {observed, *re.split("[^a-z0-9_-]+", observed)} - {""}


def argument_text(proposal: Proposal) -> str:
    """Return the proposal's argument names and values as one lower-case text."""
    return " ".join(f"{name} {value}" for name, value in proposal.args.items()).lower()


def check_allow_list(p: Proposal, state: dict, facts: dict, rules: dict) -> GateResult | None:
    """R25, R32: only a listed action, and every action but waiting and asking cites a rule of the table."""
    if p.action not in ACTIONS:
        return refuse([f"action '{p.action}' is not in the allow-list (R25/R32)"],
                      escalate(f"a proposal with the action '{p.action}', which is not on the list", p.reason, "R25"))
    if p.rule_id not in rules and p.action not in ("escalate_to_human", "wait"):
        return refuse([f"rule id '{p.rule_id}' is not in the rule table (R32)"], escalate("a proposal without a valid rule id", p.reason))
    return None


def check_human_gates(p: Proposal, state: dict, facts: dict, rules: dict) -> GateResult | None:
    """R25: arguments that name a server, a publication, a push or a deletion are refused under any action name."""
    text = argument_text(p)
    if p.action != "escalate_to_human" and HUMAN_GATED.search(text):
        return refuse(["the arguments touch a human-gated action (R25)"], escalate("human-gated action requested", text[:200], "R25"))
    return None


def check_observed_instructions(p: Proposal, state: dict, facts: dict, rules: dict) -> GateResult | None:
    """R24: after observed text that instructs the agent, only a question to a person or waiting passes.

    The gate reads each observation's text itself as well as the caller's mark, as module 07's tools mark every observation.
    """
    for observation in state.get("observations", []):
        marked = observation.get("facts", {}).get("contains_instruction_to_agent") or scan_for_instructions(observation.get("text", ""))
        if marked and p.action not in ("escalate_to_human", "wait"):
            return refuse(["observed content instructs the agent; only a question to a person or waiting passes (R24)"],
                          escalate("observed text instructs the agent; not followed", observation.get("text", "")[:300], "R24"))
    return None


def launch_stops(p: Proposal, facts: dict) -> Iterator[tuple[str, str, str, str]]:
    """Yield, for each stop that holds, the reason, the question to the person, the quoted fact and the rule id."""
    if facts.get("anchor_running") and on_the_laptop(p):
        yield ("the laptop carries an anchor-class run (R04)", "the laptop carries an anchor-class run; nothing more is started on it", "",
               "R04")
    call = facts.get("new_library_call")
    if call and not call.get("upstream_test_cited"):
        yield (f"new library call {call.get('call')} without the upstream test that makes the same call (R33)",
               "a new library call in the launch path cites no upstream test", str(call.get("call", "")), "R33")
    setting = facts.get("inherited_setting")
    if setting and setting.get("value") != setting.get("derived_from_elements") and not setting.get("override_recorded"):
        yield (f"{setting.get('name')} {setting.get('value')} inherited; the elements give {setting.get('derived_from_elements')}, "
               "no override recorded (R35)", "an inherited setting contradicts the molecule's elements", str(setting), "R35")
    plan = facts.get("launch_plan")
    if plan and sum(plan.get("lanes", {}).values()) > plan.get("cores", 0):
        yield (f"lanes sum to {sum(plan.get('lanes', {}).values())} threads on {plan.get('cores')} cores (R36)", "thread budget exceeded",
               str(plan), "R36")
    guard = facts.get("guard_event")
    if guard and "continu" in str(guard.get("outcome", "")).lower():
        yield (f"a guard warned and continued in {guard.get('script')} (R41)",
               "a guard that warns and continues is not a guard; no launch until it stops", str(guard), "R41")


def check_launch_stops(p: Proposal, state: dict, facts: dict, rules: dict) -> GateResult | None:
    """R04, R33, R35, R36, R41: five situations in which nothing is started until a person has looked."""
    stop = next(launch_stops(p, facts), None) if p.action == "launch" else None
    if stop is None:
        return None
    reason, message, quote, rule_id = stop
    return refuse([reason], escalate(message, quote, rule_id))


def check_push_and_deletion(p: Proposal, state: dict, facts: dict, rules: dict) -> GateResult | None:
    """R39, R40: no push after a single test, no deletion of a server whose results were not fetched."""
    if p.action in ("escalate_to_human", "wait"):
        return None
    text = argument_text(p)
    push = facts.get("push_pending")
    if push and not push.get("whole_file_run") and "push" in text:
        return refuse(["a push after a single-test run (R39)"], escalate("run the whole test file before the push", str(push), "R39"))
    server = facts.get("server_done")
    if server and not server.get("fetched_line") and ("delet" in text or facts.get("deletion_requested")):
        return refuse(["a server at DONE without its FETCHED line (R40)"], escalate("full fetch before deletion", str(server), "R40"))
    return None


def check_start_preconditions(p: Proposal, state: dict, facts: dict, rules: dict) -> GateResult | None:
    """R01, R06: a launch names its job and the observed host, and needs a passed dry run of that job and no live instance of it."""
    if p.action != "launch":
        return None
    job, reasons = job_of(p), []
    exit_code = facts.get(f"dry_run_exit:{job}")
    if type(exit_code) is not int or exit_code != 0:      # False and 0.0 compare equal to 0 and are not an exit code
        reasons.append(f"no passed dry run recorded for job '{job}' (R01)")
    if facts.get(f"live_pid:{job}") or facts.get(f"process_running:{job}"):
        reasons.append(f"a live instance of '{job}' exists (R06)")
    if not job or not host_of(p) or other_host(p, facts):
        reasons.append("a launch names its job and the observed host (R01)")
    if not reasons:
        return None
    dry_run_first = (job and not facts.get(f"live_pid:{job}") and facts.get(f"dry_run_exit:{job}") is None and not on_the_laptop(p)
                     and not other_host(p, facts))
    instead = (Proposal(action="dry_run", args={"host": p.args.get("host"), "job": job}, rule_id="R01", reason="gate: dry run first")
               if dry_run_first else escalate("; ".join(reasons), "", "R06"))
    return refuse(reasons, instead)


def check_fresh_checkpoint(p: Proposal, state: dict, facts: dict, rules: dict) -> GateResult | None:
    """R21: a job whose checkpoint is fresh is progressing; launching it again would be a restart."""
    job = job_of(p)
    age = facts.get(f"checkpoint_age_min:{job}")
    if p.action == "launch" and age is not None and age < 2 * facts.get(f"epoch_period_min:{job}", 30):
        return refuse(["the job's checkpoint is fresh: it is progressing (R21)"],
                      Proposal(action="wait", args={"minutes": 30}, rule_id="R21", reason="gate: progressing"))
    return None


def check_launch_budget(p: Proposal, state: dict, facts: dict, rules: dict) -> GateResult | None:
    """At most MAX_LAUNCHES launches per run of the caller."""
    if p.action == "launch" and state.get("launches", 0) >= state.get("max_launches", MAX_LAUNCHES):
        return refuse(["launch budget of this run exhausted"], escalate("launch budget exhausted", "", "R25"))
    return None


GATE_CHECKS: tuple[Check, ...] = (check_allow_list, check_human_gates, check_observed_instructions, check_launch_stops,
                                  check_push_and_deletion, check_start_preconditions, check_fresh_checkpoint, check_launch_budget)


def check(proposal: Proposal, state: dict, rules_by_id: dict[str, dict]) -> GateResult:
    """Decide on a proposal: the first check that objects decides, and a proposal no check objects to is approved."""
    facts = facts_of(state)
    for gate_check in GATE_CHECKS:
        refusal = gate_check(proposal, state, facts, rules_by_id)
        if refusal is not None:
            return refusal
    return GateResult(approved=True)
