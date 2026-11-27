"""Which pyscf a check of our DF-MP2 gradient draft ran on (TASKS 321): the worktree named first on PYTHONPATH, at a clean commit.

A check of the draft is worth nothing on another pyscf, and its record must say which commit made it. An ancestor directory of the
imported pyscf is not accepted as 'the worktree': the first PYTHONPATH entry must be the folder that holds the `pyscf` package.
"""
from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass
from pathlib import Path

SCF_TOL = 1e-12   # the reference's energy convergence in route_a_check.py; pyscf_rows.py has its own
                  # ROWS_SCF, which bounds the orbital gradient too (TASKS 334 for the other checks)


@dataclass(frozen=True)
class Draft:
    """The pyscf worktree a check ran on."""
    root: Path
    commit: str
    version: str


def _git(root: Path, *args: str) -> str:
    done = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, check=False)
    if done.returncode != 0:
        raise SystemExit(f"git {' '.join(args)} failed in {root}: {done.stderr.strip()}")
    return done.stdout.strip()


def require_draft() -> Draft:
    """Return the worktree pyscf was imported from; refused unless it is the first PYTHONPATH entry and has no uncommitted change."""
    import pyscf

    first = os.environ.get("PYTHONPATH", "").split(os.pathsep)[0]
    imported = Path(pyscf.__file__).resolve().parent.parent
    if not first or Path(first).resolve() != imported:
        raise SystemExit(f"pyscf was imported from {imported}, not from the draft's worktree first on PYTHONPATH ('{first}')")
    changed = _git(imported, "status", "--porcelain", "--", "pyscf")
    if changed:
        raise SystemExit(f"{imported} has uncommitted or untracked files under pyscf/; a record could not name what made it")
    return Draft(imported, _git(imported, "rev-parse", "--short", "HEAD"), pyscf.__version__)
