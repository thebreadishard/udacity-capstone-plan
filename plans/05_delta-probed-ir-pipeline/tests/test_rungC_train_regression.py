"""Regression pin of the rung-C trainer (TASKS 72): small runs on the frozen corpus must give the same record and the same saved model to the
bit. The pins are written by the trainer as it stood before the refactor (master 95291f4b, 16 Oct 2026), on the frozen corpus.

The corpus is `tests/data/rungC_pin_corpus/` (built by `tests/data/make_rungC_pin_corpus.py`: 27 molecules, only the files the trainer reads,
a sha256 per file), so the pin reads the same bytes on every machine. Bit-identity of the training itself holds only in the environment the
pin was written in (platform, Python, torch, numpy, geomeTRIC, recorded in the golden): elsewhere the pin skips in CI and fails locally,
so an upgrade cannot switch the guard off unnoticed. It first ran on the live corpus, whose pool and class scales moved when chain 40 merged
64 molecules into it (16 Oct 11:32): red without a code change, a pin that could not tell drift from a regression.

Three cases, cut to mechanics size by `--smoke` (5 pool molecules, seed 0, hold-outs cut to 3), each with `--save-model`. Two train the
chains' recipe (`chain_runner.BASE` and `RECIPE_V11`) exactly as `chain_runner` passes it: 'carried' as it is (3 epochs); 'chainlike'
with the switches the queued chains add — an excluded-ids file (chains 41, 43), a size hold-out (chain 42; at the frozen set's own scale)
and the kfit target (chain 44) — 2 epochs. 'release_v18' trains the carried release recipe (TASKS 438): the arguments of
`probes/runs/release_v18.json`'s training step, read from that launch record, with its epochs and pool layers replaced by the pin's
(6 epochs, as the cosine schedule warms up over 5; the frozen set's layers A, A2, B) and its patience kept (300: the best-state restore
runs, no early stop in 6 epochs), on the symmetrized copy of the frozen corpus
(`tests/data/make_rungC_pin_symmetrized.py`), as v1.8 trains on `corpus/molecules_symmetrized`. Each runs in a fresh single-threaded
process. Wall-clock fields, provenance and the run's own temporary paths are dropped;
everything else must match to the last bit — the record including its training history, and the checkpoint's settings and a sha256 of
every state tensor. Shared tools: `tests/pin_tools.py`.

Rewritten on 17 Nov 2026, when the trainer began to record the main term on the inner-validation molecules: against the pin before it
the record gained `val_main` in every history entry and `inner_val_main` per seed, and nothing else moved (every earlier number and every
state tensor's digest the same). Once more the same day for `lr` in every history entry, again nothing else; and on 18 Dec 2026 for
the checkpoint's `symmetrize` setting (TASKS 388, false in the two cases then pinned), again nothing else; and on 20 Dec 2026 for
`phosphorus` (TASKS 457, false) in the release case's record, checkpoint and checkpoint settings, three keys and nothing else — a
recipe that is not the carried one names every primitive setting. The TensorBoard event log
(`--event-log`, on by default) is no part of the record or the checkpoint: 'carried' is pinned with it, without it and with its folder
blocked by a file, against one golden; with it the log must hold the record's history, blocked the training must finish the same and
its record say `event_log_incomplete`.

    python tests/test_rungC_train_regression.py --write-golden [TRAINER]   # with the old trainer before a refactor, or after a deliberate change
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from pin_tools import (
    DATA,
    M05,
    PIN_CORPUS,
    SYMMETRIZED,
    SYMMETRIZED_RECORD,
    corpus_changes,
    digest,
    environment,
    event_scalars,
    first_difference,
    pin_record,
    require_frozen_corpus,
    require_frozen_symmetrized_copy,
    require_pinning_environment,
    single_thread_env,
    stable,
    symmetrized_copy_changes,
)

GOLDEN = DATA / "rungC_train_golden.json"
TRAINER = M05 / "rungC_train.py"
VOLATILE = frozenset({"date", "provenance", "seconds", "exclude_ids_file"})
RUN_PATHS = frozenset({"molecules", "out_prefix", "exclude_ids_file"})    # the run's own temporary paths, in the checkpoint's args
RELEASE_CASE = "release_v18"
RELEASE_RUN = DATA.parents[1] / "probes" / "runs" / "release_v18.json"      # the launch record of v1.8's release networks
RELEASE_CORPUS = "corpus/molecules_symmetrized"
PIN_OWN_OPTIONS = frozenset({"--epochs", "--pool-layers"})          # each takes one value; the pin sets its own
CASES = {"carried": ["--epochs", "3"],
         "chainlike": ["--epochs", "2", "--size-test-min-atoms", "{size_min_atoms}", "--aux-target", "kfit", "--exclude-ids-file", "{excluded}"],
         RELEASE_CASE: ["--epochs", "6", "--pool-layers", "A,A2,B"]}
PINNED = [("carried", "on"), ("carried", "off"), ("carried", "blocked"), ("chainlike", "on"), (RELEASE_CASE, "on")]   # (case, the event log)

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "probes"))
sys.path.insert(0, str(M05))


def checkpoint_summary(path: Path) -> dict:
    """The saved model as JSON: every setting, the args without the run's paths, a digest per state tensor."""
    import torch

    ck = torch.load(path, map_location="cpu", weights_only=False)
    out = {k: v for k, v in ck.items() if k not in {"state", "args", "provenance", "aux_class_scale"}}
    out["args"] = {k: v for k, v in ck["args"].items() if k not in RUN_PATHS}
    out["aux_class_scale"] = None if ck["aux_class_scale"] is None else ck["aux_class_scale"].tolist()
    out["state"] = {k: [list(v.shape), str(v.dtype), digest(v)] for k, v in ck["state"].items()}
    return json.loads(json.dumps(out))


def release_argv() -> list[str]:
    """The arguments v1.8's release networks were trained with, after the corpus and the output prefix."""
    step = json.loads(RELEASE_RUN.read_text(encoding="utf-8"))["steps"][0]
    argv = step["argv"]
    if argv[0] != "{python}" or Path(argv[1]).name != "rungC_train.py" or argv[2] != RELEASE_CORPUS or not argv[4].startswith("--"):
        raise ValueError(f"{RELEASE_RUN}'s first step is not a training on {RELEASE_CORPUS}: {argv[:5]}")
    if joined := [a for a in argv[4:] if "=" in a]:
        raise ValueError(f"{RELEASE_RUN} writes {joined} as --option=value; release_switches reads an option and its value apart")
    return argv[4:]


def release_switches() -> list[str]:
    """The release recipe without the options the pin sets itself (each with its value) and without --save-model, which every case adds."""
    out, argv = [], iter(release_argv())
    for arg in argv:
        if arg in PIN_OWN_OPTIONS:
            next(argv)
        elif arg != "--save-model":
            out.append(arg)
    return out


def recipe_of(case: str) -> tuple[Path, list[str]]:
    """The corpus folder a case trains on and its recipe: the release recipe on the symmetrized copy, or the chains' on the corpus."""
    import chain_runner

    if case == RELEASE_CASE:
        return PIN_CORPUS / SYMMETRIZED, release_switches()
    return PIN_CORPUS / "molecules", [*chain_runner.BASE, *chain_runner.RECIPE_V11]


def trainer_argv(case: str, workdir: Path) -> list[str]:
    """The trainer's command line for one case on the frozen corpus, its excluded-ids file written into `workdir`."""
    record = pin_record()
    excluded = workdir / "excluded.txt"
    excluded.write_text("\n".join(record["excluded"]) + "\n", encoding="utf-8")
    extra = [a.format(excluded=excluded, size_min_atoms=record["size_min_atoms"]) for a in CASES[case]]
    corpus, recipe = recipe_of(case)
    return [str(corpus), str(workdir / case), *recipe, "--smoke", "--threads", "1", "--seeds", "0", "--save-model", *extra]


def run_pin(case: str, workdir: Path, trainer: Path = TRAINER, extra: tuple[str, ...] = ()) -> dict:
    """Run one case in a fresh single-threaded process; the stable record and the checkpoint."""
    subprocess.run([sys.executable, str(trainer), *trainer_argv(case, workdir), *extra], env=single_thread_env(), stdin=subprocess.DEVNULL,
                   check=True)
    out = stable(json.loads((workdir / f"{case}.json").read_text(encoding="utf-8")), VOLATILE)
    return {"record": out, "checkpoint": checkpoint_summary(workdir / f"{case}_model_n5_seed0.pt")}


def test_the_frozen_corpus_is_as_recorded():
    assert (changes := corpus_changes(PIN_CORPUS, pin_record())) == [], changes


def test_the_symmetrized_copy_is_as_recorded():
    assert (changes := symmetrized_copy_changes()) == [], changes


def logged_history_differs(case: str, workdir: Path, record: dict) -> str | None:
    """The event log of the pinned training against the record's history: None when every series is the history's, as stored (32 bit)."""
    import numpy as np
    import rungC_history as RH

    history = record["curve"]["5"]["per_seed"][0]["train_history"]
    scalars = event_scalars(RH.event_log_dir(workdir / case, 5, 0))
    for key, tag in RH.SCALAR_TAGS.items():
        if scalars.get(tag) != [(h["epoch"], float(np.float32(h[key]))) for h in history]:
            return f"{tag}: {scalars.get(tag)} is not the record's {key}"
    return None


@pytest.mark.parametrize(("case", "event_log"), PINNED)
def test_the_pinned_run_is_unchanged(case, event_log, tmp_path):
    pytest.importorskip("torch")
    pytest.importorskip("geometric")
    if event_log != "off":
        pytest.importorskip("tensorboard")                   # without the package only the run that asks for no log can be pinned
    if not GOLDEN.exists():
        pytest.fail(f"no pin at {GOLDEN}: write it with --write-golden before changing the trainer")
    require_frozen_corpus()
    if case == RELEASE_CASE:
        require_frozen_symmetrized_copy()
    golden = json.loads(GOLDEN.read_text(encoding="utf-8"))
    require_pinning_environment(golden)
    if event_log == "blocked":
        (tmp_path / f"{case}_tb").write_text("a file where the logs' folder goes", encoding="utf-8")
    run = run_pin(case, tmp_path, extra=("--no-event-log",) if event_log == "off" else ())
    notes = [seed.pop("event_log_incomplete", None) for seed in run["record"]["curve"]["5"]["per_seed"]]
    assert (diff := first_difference(golden[case], run)) is None, diff
    if event_log == "on":
        assert notes == [None] and (diff := logged_history_differs(case, tmp_path, golden[case]["record"])) is None, diff
    elif event_log == "blocked":
        assert len(notes) == 1 and notes[0] and "Error" in notes[0] and (tmp_path / f"{case}_tb").is_file()
    else:
        assert notes == [None] and not (tmp_path / f"{case}_tb").exists()


def test_the_chainlike_case_exercises_its_switches():
    """The second pin covers the queued chains' paths only if its record shows them: the exclusion, the size hold-out, the kfit target."""
    if not GOLDEN.exists():
        pytest.skip("no pin yet")
    rec = json.loads(GOLDEN.read_text(encoding="utf-8"))["chainlike"]["record"]
    assert rec["excluded_ids"] == pin_record()["excluded"] and rec["holdout_s"] and rec["aux_target"] == "kfit"
    assert rec["target_residuals"] and all("readout_target" in v for v in rec["target_residuals"].values())


def test_the_release_case_trains_the_release_recipe():
    """The third pin covers v1.8 only if it trains what the release did: the launch record's recipe, symmetrized, as release networks."""
    switches = release_switches()
    for option in ("--symmetrize", "--sign-carrier", "--angle-choice", "--network-kind", "--lr-schedule"):
        assert option in switches, option
    assert not PIN_OWN_OPTIONS & set(switches) and "--save-model" not in switches
    if not GOLDEN.exists():
        pytest.skip("no pin yet")
    args = json.loads(GOLDEN.read_text(encoding="utf-8"))[RELEASE_CASE]["checkpoint"]["args"]
    assert args["symmetrize"] is True and args["network_kind"] == "release" and args["angle_choice"] == "canonical_spatial"
    def value(option: str) -> str:
        return switches[switches.index(option) + 1]

    assert args["patience"] == int(value("--patience")) > 0 and args["lr"] == float(value("--lr"))
    assert args["hybrid_hidden"] == int(value("--hybrid-hidden")) and args["body_blocks"] == int(value("--body-blocks"))


def test_the_pin_records_the_validation_main_term():
    """Every case trains with an inner-validation set, so every one shows the main term on it: per epoch and on the final weights."""
    import math

    if not GOLDEN.exists():
        pytest.skip("no pin yet")
    golden = json.loads(GOLDEN.read_text(encoding="utf-8"))
    for case in sorted(CASES):
        seeds = [s for row in golden[case]["record"]["curve"].values() for s in row["per_seed"]]
        assert seeds and all(s["inner_val_ids"] and math.isfinite(s["inner_val_main"]) for s in seeds)
        assert all(math.isfinite(h["val_main"]) and math.isfinite(h["val_aux"]) for s in seeds for h in s["train_history"])


if __name__ == "__main__":
    if not sys.argv[1:] or sys.argv[1] != "--write-golden" or len(sys.argv) > 3:
        sys.exit(__doc__)
    import tempfile

    if changes := corpus_changes(PIN_CORPUS, pin_record()):
        sys.exit(f"the frozen corpus differs from its record: {changes[:5]}")
    if not SYMMETRIZED_RECORD.exists():
        sys.exit(f"no record {SYMMETRIZED_RECORD}: build the copy with tests/data/make_rungC_pin_symmetrized.py")
    if changes := symmetrized_copy_changes():
        sys.exit(f"the symmetrized copy differs from its record: {changes[:5]}")
    trainer = Path(sys.argv[2]) if len(sys.argv) == 3 else TRAINER
    pins: dict = {"environment": environment()}
    for case in sorted(CASES):
        with tempfile.TemporaryDirectory() as tmp:
            pins[case] = run_pin(case, Path(tmp), trainer)
    staged = GOLDEN.with_name(GOLDEN.name + ".tmp")
    staged.write_text(json.dumps(pins, indent=1, sort_keys=True), encoding="utf-8")
    os.replace(staged, GOLDEN)
    print(f"pinned {sorted(pins)} with {trainer} to {GOLDEN}")
