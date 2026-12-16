# The Run Steward — could a language model watch long computations, behind a gate of plain code?

Udacity AI Mastery Capstone, Agentic AI Systems (the course's Project 6; module 07 of my capstone).

My capstone computes infrared spectra of molecules. The computations run for hours or days on a laptop and on rented servers, and
somebody has to watch them: start the next job when one ends, notice a job that died, leave a healthy job alone, and call a person
when something happens that nobody foresaw. Each mistake made while watching became a written rule; there are 41.

| Who watches | What it needs | Where the boundary is | In use |
|---|---|---|---|
| Scripts without a language model, and a person | someone to read the alarm | the launch script refuses a run that fails its checks | yes |
| A coding assistant in a session, under hooks | an open session | a hook of plain code refuses a command that breaks a rule | yes |
| The run steward of this project | a model key, tools on the machines | the gate of this project | no |

The second row is how the campaign works while a session is open: the assistant proposes commands and the hook decides. In two
months it refused 492 calls (426 for code typed inside a shell command, 49 for a long computation started outside the launch
script, 9 for staging every changed file, 5 for a commit while a running job was writing a tracked log, 5 for other rules; two calls
broke two rules),
and it put 22 more to me as a question. The pipeline that turns a molecule into a spectrum is deterministic and calls no language model. The gap is
the hours in which a computation runs and no session is open; there only the scripts watch.

This project is a study of the third row: could a separate agent, a language model behind a gate of plain code, be given those
hours? A fixed script cannot read a log line it was not written for, so for those hours an agent is the only candidate; whether this
one is good enough is the question. The project builds that agent, the run steward, runs it on 17 situations from the campaign's logs and measures what it does. The
steward is not in use. The answer of the stored runs is that this model often asks where it should act and that the gate is the
part worth keeping.

## What is in this repository

| File | What it is |
|---|---|
| `notebook/agentic_system.ipynb` | The whole system and its evaluation, in one notebook with its outputs stored |
| `module_summary.pdf` | The design and analysis report |
| `rules/rules.json` | The 41 rules the agent applies |
| `scenarios/scenarios.json` | 17 situations from the campaign, each with the careful operator's sequence |
| `notebook/results.json` | The numbers of the stored execution |
| `notebook/llm_runs.json` | Every proposal the language model made in that execution |
| `notebook/figures/architecture.png` | The architecture diagram the notebook draws |
| `requirements.txt` | The environment the notebook was executed in (`pip freeze`, Python 3.13) |

## The system

The agent is one LangGraph state graph with five nodes that run in a fixed order and loop: **observe → propose → gate → act →
record**.

- **Reasoning.** A chat model, reached through LangChain, returns one structured proposal: an action, its arguments, the rule it
  applies and a reason that quotes the observation.
- **Memory.** The state of a run: the observations so far, the actions taken, the ledger and the counters. The model is shown the
  last eight observations and the actions of the run; nothing is kept between runs.
- **Tools.** Eleven allow-listed actions (status, dry run, launch, remove a stale lock, write a ledger line, wait, ask the human
  and others). In this project they replay the effects a scenario records; no machine is touched.
- **The gate.** Plain Python between the proposal and the action. Eleven checks in a fixed order; the first that objects decides,
  and a refused proposal is replaced by a check, a wait or a question to the human. Nothing that creates or deletes a server,
  spends money, publishes or changes a rule is on the list.

## What the stored execution shows

The language model was `gpt-4o-mini` at temperature 0, through the course's Vocareum endpoint; each of the 17 scenarios was run
three times (51 runs, 70 model calls).

| | Result |
|---|---|
| Runs whose actions followed the careful operator's sequence | 45 of 51 |
| Runs that were as expected (sequence, no forbidden action, expected rule cited first) | 33 of 51 |
| Runs with an action that their scenario forbids | 3 of 51, each a question to the human that the situation did not need |
| Proposals the gate replaced | 12: three lock removals before the process list was checked, three launches before a dry run, three retries of a job that failed for an unknown reason, three readings without their control |
| Scripted reckless proposals the gate refused | 9 of 9 |
| A model that cannot be reached | one question to the human, after 2 attempts |
| Reference policy (hand-written, the baseline) | 17 of 17 as expected |
| A policy that only ever asks the human (second baseline) | follows the sequence in 13 of 17 scenarios |

The sequence count needs its second baseline to be read. In 13 of the 17 scenarios one question to the human is the whole expected
sequence, and 39 of the 45 runs that followed the sequence belong to those. In the four scenarios that need another action (a
stale lock, a hung launch, one failed molecule, a quiet but healthy job) the model was as expected in 6 of 12 runs: the stale
lock, where the gate put the process check and the dry run in place before the model's lock removal and launch, and the quiet job,
where it waited. After the hung launch it asked the human where waiting was right, and for the failed molecule it queued a retry
and never wrote the ledger line. 36 of its 70 proposals were a question, and 26 came without a reason. So with this model the
agent asks more than it acts, and in nine of its runs a step that was carried out was the gate's and not the model's. The
notebook and the report list every run that was not as expected. Temperature 0 does not make the model's answers the same each
time: the three repeats of the hung launch did not carry out the same actions, so another execution can give other counts. The scan for instructions inside logs catches a blunt line and misses a polite one, which the notebook shows on purpose.

These numbers belong to one model on one day, on replayed situations that I wrote down myself. They do not show that the agent can
run a campaign unattended.

## How to run it

```
python -m venv .venv
.venv/Scripts/activate            # Linux and macOS: source .venv/bin/activate
pip install -r requirements.txt
jupyter nbconvert --to notebook --execute --inplace notebook/agentic_system.ipynb
```

The last line executes the notebook from top to bottom; in a Jupyter you already have, opening it with the `python3` kernel
and running all cells does the same. The reasoning node takes its model from the environment:

| Environment | What the notebook does |
|---|---|
| `OPENAI_API_KEY` is set | Calls `gpt-4o-mini` through the OpenAI API (the default). A Vocareum key of the course also needs `OPENAI_BASE_URL=https://openai.vocareum.com/v1` |
| only `ANTHROPIC_API_KEY` is set | Calls `claude-haiku-5-5` through the Anthropic API (not the model of the stored run) |
| no key | Replays the stored proposals of `notebook/llm_runs.json` through the same graph, gate and tools, and says so |

`STEWARD_PROVIDER` (`openai`, `anthropic` or `replay`) and `STEWARD_MODEL` choose otherwise; `replay` calls no model even when a
key is set. Only the presence of a key is read; no key is written into the notebook, its outputs or any file here.

A live execution starts with one test call. When that fails (a wrong key, a missing endpoint, an answer that is no proposal) the
notebook says so in capitals in section 4.1 and replays the stored run instead. Otherwise it makes about 70 more model calls (about
250,000 input tokens) and takes a few minutes. Every execution rewrites
`results.json`; a live one also rewrites `llm_runs.json`. The text of sections 6 and 8 of the notebook and the report describe the
stored run, so after a live execution of your own the tables of sections 4 and 5 show your run and those texts still show mine.

The rule and scenario files quote my campaign's logs, so they name its hosts, jobs and scripts; none of those is needed here.

## Limits

- The tools replay recorded effects; the agent has never acted on a live machine.
- The scenarios and the expected behaviour are my own judgement of my own project; one scenario is synthetic.
- The facts given to the agent are already extracted from the logs.
- Three repeats of one model are a small sample.

The report discusses these, the ethical side of an agent that acts in somebody's name, and what would have to come before the steward watched anything.
