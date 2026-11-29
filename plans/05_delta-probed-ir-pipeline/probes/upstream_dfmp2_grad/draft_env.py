"""Which pyscf a check of our DF-MP2 gradient draft ran on (TASKS 321): the worktree named first on PYTHONPATH, at a clean commit.
Also the checks' one SCF convergence setting (ROWS_SCF) with the function that applies and enforces it (converge).

A check of the draft is worth nothing on another pyscf, and its record must say which commit made it. An ancestor directory of the
imported pyscf is not accepted as 'the worktree': the first PYTHONPATH entry must be the folder that holds the `pyscf` package.
"""
from __future__ import annotations

import hashlib
import os
import subprocess
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

SCF_TOL = 1e-12   # the reference's energy convergence in route_a_check.py, where both routes share one SCF; the rows and
                  # the comparison with psi4 use ROWS_SCF below, which bounds the orbital gradient too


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
    # twelve digits, not git's own choice: that length grows with a repository's objects, and one commit must read the same
    # from the laptop's worktree and from a server's fresh clone (compare_rows.py --one-program compares the texts)
    return Draft(imported, _git(imported, "rev-parse", "--short=12", "HEAD"), pyscf.__version__)


@dataclass(frozen=True)
class ScfTolerance:
    """When the reference counts as converged: the energy change, and the orbital gradient's norm (None: pyscf's own rule,
    the square root of the energy's)."""
    energy: float
    orbital_gradient: float | None

    def __post_init__(self) -> None:
        if self.energy <= 0 or (self.orbital_gradient is not None and self.orbital_gradient <= 0):
            raise ValueError(f"a convergence threshold must be positive: {self}")

    def text(self) -> str:
        return f"SCF {self.energy:g}/{'default' if self.orbital_gradient is None else format(self.orbital_gradient, 'g')}"


# The draft's checks' setting. Measured on naphthalene in cc-pVDZ (scf_tightness_gradient.py): within 3.5e-10 Eh/bohr of the
# gradient at 1e-9, in 19 SCF cycles against 12. Carried to other bases, not measured there.
ROWS_SCF = ScfTolerance(1e-10, 1e-8)
ACCEPTED_FACTOR = 3.0   # pyscf accepts the extra cycle after convergence up to three times conv_tol_grad (scf/hf.py, kernel)


def refuse_loose_orbitals(mf: Any, tolerance: ScfTolerance) -> None:
    """Refuse an SCF whose delivered orbital gradient is above what the tolerance — and so the record made with it — states. pyscf's extra cycle
    after convergence is accepted on the energy or on the gradient, so `converged` alone does not say it; the norm is taken as
    pyscf's own kernel takes it (scf/hf.py: numpy.linalg.norm(mf.get_grad(mo_coeff, mo_occ, fock)))."""
    if tolerance.orbital_gradient is None:
        return
    norm = float(np.linalg.norm(mf.get_grad(mf.mo_coeff, mf.mo_occ)))
    if norm > ACCEPTED_FACTOR * tolerance.orbital_gradient:
        raise SystemExit(f"the SCF ended with an orbital gradient of {norm:.1e}, above {ACCEPTED_FACTOR:g} x "
                         f"{tolerance.orbital_gradient:g} ({tolerance.text()})")


def converge(mf: Any, tolerance: ScfTolerance) -> None:
    """Run the SCF to this tolerance; an SCF that did not converge, or ended looser than the tolerance states, is refused."""
    mf.conv_tol = tolerance.energy
    if tolerance.orbital_gradient is not None:
        mf.conv_tol_grad = tolerance.orbital_gradient
    mf.kernel()
    if not mf.converged:
        raise SystemExit(f"the SCF did not converge to {tolerance.text()} in {mf.max_cycle} cycles")
    refuse_loose_orbitals(mf, tolerance)


def file_basis(path: str, symbols: Iterable[str]) -> dict[str, list]:
    """Return each element's set read from a basis file in NWChem format. An element the file lacks is refused: pyscf's
    gto.basis.load would hand back every element's shells for it without a word (28 Nov 2026: 72 shells for Xe from a file of
    H, C, N, O and S). The contractions are kept as the file gives them, as gto.basis.load keeps them by default."""
    from pyscf.gto.basis import parse_nwchem
    from pyscf.lib.exceptions import BasisNotFoundError

    try:
        return {symbol: parse_nwchem.load(path, symbol, optimize=False) for symbol in sorted(set(symbols))}
    except BasisNotFoundError as missing:
        raise SystemExit(f"{path} does not hold every element of {sorted(set(symbols))}: {missing}") from missing


def file_mark(path: str) -> str:
    """Return the twelve hex digits by which a record names the basis file that made it."""
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:12]
