"""Module 08 — the industry synthesis: request officer, certificate generator, replay worker (28 September 2026).

The pipeline repository stays the source of truth: everything here reads the website export (`website/export/out`), the corpus manifest and
ledger, module 03's tolerance table, module 05's learning-curve records, module 07's rule table and launch checks, and the measured price table.
Nothing here writes into a run directory."""
import sys

from . import paths

if paths.snapshot_mode():
    raise RuntimeError("module 08's snapshot mode is retired (18 Dec 2026, TASKS 422): the code it shares with the plan moved to "
                       "the plan's package dpir, which snapshot/ does not hold; the submitted module is the repository "
                       "udacity-industry-ai-synthesis, tag udacity-passed-2026-12-17")

# the plan's package dpir (src/), which holds the code module 08 shares with the plan's live scripts
sys.path.insert(0, str(paths.resolve("src")))
