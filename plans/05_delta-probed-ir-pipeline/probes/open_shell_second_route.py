"""Rule S1 of the open-shell anchor recipe: a second route to an anchor's frequencies that does not rest on the UHF reference.

pyscf has an analytic CCSD(T) gradient on UHF orbitals only, so an open-shell anchor's Hessian is UHF-based, and UHF's spin
contamination can bend force constants (GoalGathering/notes/PreRegistration_2026-12-01_Open_Shell_Anchor_Recipe.md, finding 2).
ROHF-CCSD(T) has no gradient here but it has an energy. For a few normal modes of the anchor's Hessian this script computes the
energy at the reference geometry and at ± a step along the mode, once on a stable UHF and once on ROHF orbitals, and turns each
triple into a harmonic frequency, ω² = (E₊ + E₋ − 2E₀)/δ² in mass-weighted coordinates. The two are compared like with like — the
same points, the same difference formula, so its error largely cancels. A diagonal check: it sees the curvature along each chosen
mode, not the couplings between modes.

What ties it to the anchor: the UHF energy at the reference must be the Hessian file's own (another UHF solution would be another
surface), and the frequency from UHF energies must be the Hessian's of that mode within the rule's line. What it does not check:
the ROHF solution is taken as it converges, without a stability analysis.

The modes are fixed by a rule, not by a look at the numbers: evenly spaced through the vibrational modes in order of frequency,
the lowest and the highest included. The step gives every mode the same harmonic energy change, capped so that no atom moves
further than a set distance (a very soft mode would otherwise be sampled far outside its harmonic region).

The (T) correction assumes semicanonical orbitals. pyscf rotates ROHF orbitals to them inside `UCCSD.kernel()` when it is given no
integrals (pull request 3651); the integrals are therefore built after the amplitudes, and a Fock matrix that is still not
block-diagonal — an older pyscf, or a changed default — is a refusal. Upstream calls: pyscf/cc/test/test_uccsd.py::
test_rohf_semicanonical (`cc.UCCSD(rohf)`, `kernel()`, `ccsd_t()`), and `open_shell_cc.stable_uhf` for the UHF.

Every energy is kept in <run dir>/second_route_energies.json as it arrives, so an interrupted run goes on where it stopped. Writes
<run dir>/second_route.json (every number) and puts the modes into <run dir>/open_shell_record.json, then prints the read rule's
findings.

    python probes/open_shell_second_route.py <geometry.json> <run dir> [--threads 8] [--max-memory 8000] [--modes 6]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import open_shell_anchor_gate as gate
import open_shell_cc
from qc_common import AMU2AU, HARTREE2CM, project_tr

HESSIAN_FILE, RECORD_FILE, RESULT_FILE, ENERGIES_FILE = "hessian_ccsd_t.npz", "open_shell_record.json", "second_route.json", "second_route_energies.json"
REFERENCE = "reference"
VIBRATION_MIN_CM = 1.0        # the projected Hessian's translations and rotations are zero to rounding; a real mode softer than this
#                               is not told from them, and a molecule that has one is refused by the count below
IMAGINARY_MAX_CM = 10.0       # e8_hessian_checks' IMAG_LIMIT_CM
SEMICANONICAL_TOL = 1e-6      # largest off-diagonal Fock element in an occupied or virtual block (pyscf's own tolerance for its warning)
SAME_SURFACE_TOL = 1e-7       # Eh: the UHF energy at the reference here against the Hessian file's
# tighter than a gradient run's: a second difference of energies divides their noise by δ²
ENERGY_TOLERANCES = open_shell_cc.Tolerances(scf=1e-12, cc=1e-10, cc_normt=1e-8, t_lambda=1e-8)
EnergyAt = Callable[[str, np.ndarray], dict[str, float]]


@dataclass(frozen=True)
class Settings:
    """How the second route is computed; the defaults are the registration's."""

    n_modes: int = gate.REGISTERED.rohf_modes_min
    energy_change: float = 3e-5                  # Eh: the harmonic energy at the displaced points; 1e-9 of noise is then 0.003 % of ω
    max_shift: float = 0.05                      # bohr: no atom moves further than this, whatever the mode's softness
    tolerances: open_shell_cc.Tolerances = ENERGY_TOLERANCES

    def __post_init__(self) -> None:
        if isinstance(self.n_modes, bool) or not isinstance(self.n_modes, int) or self.n_modes < 1:
            raise ValueError(f"the second route takes a whole number of modes, at least one: {self.n_modes!r}")
        if not 0 < self.energy_change < 1e-3:
            raise ValueError(f"the energy change of a displaced point must lie between 0 and 1e-3 Eh: {self.energy_change!r}")
        if not 0 < self.max_shift <= 0.2:
            raise ValueError(f"the largest shift of an atom must lie between 0 and 0.2 bohr: {self.max_shift!r}")


@dataclass(frozen=True)
class Molecule:
    """What an energy needs: the anchor's geometry file and the level its Hessian file states."""

    symbols: list[str]
    coords_bohr: np.ndarray
    masses_amu: np.ndarray
    charge: int
    two_s: int
    basis: str
    frozen: int


def vibrations(hessian: np.ndarray, masses_amu: np.ndarray, coords_bohr: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Return the vibrational frequencies (cm⁻¹, ascending) and their mass-weighted unit vectors (columns) of a Cartesian Hessian,
    translations and rotations projected out. A Hessian with an imaginary frequency, or without its 3N − 6 (3N − 5) vibrations
    above 1 cm⁻¹, is refused: S1 reads a minimum whose every mode is told from a rigid motion."""
    projected, _ = project_tr(hessian, masses_amu, coords_bohr)
    root_mass = np.sqrt(np.repeat(masses_amu * AMU2AU, 3))
    values, vectors = np.linalg.eigh(projected / np.outer(root_mass, root_mass))
    cm = np.sign(values) * np.sqrt(np.abs(values)) * HARTREE2CM
    if cm.min() < -IMAGINARY_MAX_CM:
        raise ValueError(f"the Hessian has an imaginary frequency ({cm.min():.0f} cm⁻¹): not a minimum, no second route")
    keep = cm > VIBRATION_MIN_CM
    expected = (len(cm) - 6, len(cm) - 5)
    if keep.sum() not in expected:
        raise ValueError(f"{keep.sum()} vibrations above {VIBRATION_MIN_CM} cm⁻¹, {expected[0]} (or {expected[1]}, linear) expected")
    return cm[keep], vectors[:, keep]


def chosen_modes(n_vibrations: int, n_modes: int) -> list[int]:
    """The modes to check, as indices into the vibrations in order of frequency: evenly spaced, the first and the last included;
    all of them when there are no more than asked."""
    if n_vibrations <= n_modes:
        return list(range(n_vibrations))
    return sorted({round(i * (n_vibrations - 1) / (n_modes - 1)) for i in range(n_modes)}) if n_modes > 1 else [0]


def step(omega_cm: float, mode: np.ndarray, masses_amu: np.ndarray, settings: Settings) -> float:
    """The mass-weighted displacement δ (atomic units) along a unit mode vector: the one at which a harmonic mode of frequency ω
    holds the settings' energy change, ½ω²δ², or the smaller one at which the atom that moves most reaches the largest shift."""
    by_energy = np.sqrt(2 * settings.energy_change) / (omega_cm / HARTREE2CM)
    per_atom = np.linalg.norm((mode / np.sqrt(np.repeat(masses_amu * AMU2AU, 3))).reshape(-1, 3), axis=1)
    return float(min(by_energy, settings.max_shift / per_atom.max()))


def displaced(coords_bohr: np.ndarray, masses_amu: np.ndarray, mode: np.ndarray, delta: float) -> tuple[np.ndarray, np.ndarray]:
    """The geometries at +δ and −δ along a mass-weighted unit vector."""
    shift = (delta * mode / np.sqrt(np.repeat(masses_amu * AMU2AU, 3))).reshape(-1, 3)
    return coords_bohr + shift, coords_bohr - shift


def frequency(e_zero: float, e_plus: float, e_minus: float, delta: float) -> float:
    """The harmonic frequency (cm⁻¹) of the second difference of three energies along a mass-weighted step; a curvature that is
    not positive is refused, since a square root would hide it."""
    curvature = (e_plus + e_minus - 2 * e_zero) / delta ** 2
    if not curvature > 0:
        raise ValueError(f"the energies give a curvature of {curvature:.3e} along the mode: not a minimum on this surface")
    return float(np.sqrt(curvature) * HARTREE2CM)


def fock_off_diagonal(eris: Any, n_occupied: tuple[int, int]) -> float:
    """The largest off-diagonal element of the occupied–occupied and virtual–virtual Fock blocks of both spins: zero for the
    semicanonical orbitals the (T) correction assumes."""
    worst = 0.0
    for fock, nocc in zip((np.asarray(eris.focka), np.asarray(eris.fockb)), n_occupied, strict=True):
        for block in (fock[:nocc, :nocc], fock[nocc:, nocc:]):
            worst = max(worst, float(np.abs(block - np.diag(block.diagonal())).max(initial=0.0)))
    return worst


def ccsd_t_energy(mf: Any, frozen: int, tolerances: open_shell_cc.Tolerances, name: str) -> float:
    """Return the CCSD(T) energy on the given UHF or ROHF solution. The integrals for (T) are built after the amplitudes: pyscf
    rotates ROHF orbitals to semicanonical ones in `kernel()` only when it is handed none, and (T) needs the rotated ones."""
    from pyscf import cc

    mycc = cc.UCCSD(mf, frozen=frozen)
    mycc.conv_tol, mycc.conv_tol_normt = tolerances.cc, tolerances.cc_normt
    correlation = mycc.kernel()[0]
    if not mycc.converged:
        raise open_shell_cc.OpenShellRefusal(f"UCCSD on {name} orbitals not converged to {tolerances.cc:.0e}")
    eris = mycc.ao2mo()
    off = fock_off_diagonal(eris, mycc.nocc)
    if off > SEMICANONICAL_TOL:
        raise open_shell_cc.OpenShellRefusal(f"the {name} orbitals are not semicanonical for (T): a Fock block has an off-diagonal "
                                             f"element of {off:.1e} (this pyscf does not rotate them; pull request 3651 does)")
    return float(mf.e_tot + correlation + mycc.ccsd_t(eris=eris))


def energies(molecule: Molecule, coords_bohr: np.ndarray, settings: Settings, max_memory: int) -> dict[str, float]:
    """Return the CCSD(T) energy at one geometry on a stable UHF and on ROHF orbitals; an unconverged step is a refusal."""
    from pyscf import gto, scf

    mol = gto.M(atom=list(zip(molecule.symbols, coords_bohr.tolist(), strict=True)), unit="Bohr", basis=molecule.basis,
                charge=molecule.charge, spin=molecule.two_s, symmetry=False, verbose=0, max_memory=max_memory)
    open_shell_cc.require_open_shell(mol)
    uhf, _, _ = open_shell_cc.stable_uhf(mol, settings.tolerances)
    rohf = scf.ROHF(mol)
    rohf.conv_tol = settings.tolerances.scf
    rohf.kernel()
    if not rohf.converged:
        raise open_shell_cc.OpenShellRefusal(f"ROHF not converged to {settings.tolerances.scf:.0e}")
    return {"uhf": ccsd_t_energy(uhf, molecule.frozen, settings.tolerances, "UHF"),
            "rohf": ccsd_t_energy(rohf, molecule.frozen, settings.tolerances, "ROHF")}


def second_route(molecule: Molecule, hessian: np.ndarray, settings: Settings, energy_at: EnergyAt) -> list[dict[str, float]]:
    """Return, per chosen mode: its index, the Hessian's frequency, the step, the three energies of both references and the two
    frequencies. `energy_at(label, coords)` gives {'uhf': E, 'rohf': E}; it is asked once for the reference and twice per mode."""
    omegas, modes = vibrations(hessian, molecule.masses_amu, molecule.coords_bohr)
    zero = energy_at(REFERENCE, molecule.coords_bohr)
    rows = []
    for index in chosen_modes(len(omegas), settings.n_modes):
        delta = step(omegas[index], modes[:, index], molecule.masses_amu, settings)
        plus, minus = (energy_at(f"mode{index}_{sign}", x) for sign, x in
                       zip("pm", displaced(molecule.coords_bohr, molecule.masses_amu, modes[:, index], delta), strict=True))
        row = {"mode": index, "omega_hessian": float(omegas[index]), "delta": delta}
        for name in ("uhf", "rohf"):
            row |= {f"omega_{name}": frequency(zero[name], plus[name], minus[name], delta),
                    f"energies_{name}": [zero[name], plus[name], minus[name]]}
        rows.append(row)
    return rows


def require_the_anchors_surface(rows: list[dict[str, float]], reference_uhf: float, hessian_energy: float) -> None:
    """Refuse a second route that is not on the anchor's surface: the UHF energy at the reference must be the Hessian file's, and
    each frequency from UHF energies must be the Hessian's of that mode within the rule's line (which also checks the step)."""
    if abs(reference_uhf - hessian_energy) > SAME_SURFACE_TOL:
        raise ValueError(f"the UHF-CCSD(T) energy at the reference, {reference_uhf:.9f}, is not the Hessian file's {hessian_energy:.9f}: "
                         "another UHF solution, or another level")
    line = gate.REGISTERED.rohf_shift
    off = [(row["mode"], row["omega_uhf"] - row["omega_hessian"]) for row in rows if abs(row["omega_uhf"] - row["omega_hessian"]) > line]
    if off:
        raise ValueError("the frequency from UHF energies is not the Hessian's for mode " + ", ".join(f"{m} ({d:+.2f} cm⁻¹)" for m, d in off)
                         + f" (line {line} cm⁻¹): the difference formula or the step does not hold there")


def write_atomic(path: Path, record: Any) -> None:
    """Write a JSON record to a temporary file beside the target and move it over."""
    handle, temporary = tempfile.mkstemp(dir=path.parent, prefix=path.name, suffix=".tmp")
    with os.fdopen(handle, "w", encoding="utf-8") as stream:
        stream.write(json.dumps(record, indent=1) + "\n")
    os.replace(temporary, path)


def kept(path: Path, compute: Callable[[np.ndarray], dict[str, float]]) -> EnergyAt:
    """Wrap an energy function so that every point's energies are stored under its label as they arrive and read back on a later
    run; a stored point of another geometry is refused."""
    stored = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}

    def energy_at(label: str, coords: np.ndarray) -> dict[str, float]:
        if label in stored:
            if not np.allclose(stored[label]["coords_bohr"], coords, rtol=0.0, atol=1e-10):
                raise ValueError(f"{path.name} holds point {label} at another geometry: it is not this run's")
            return {name: stored[label][name] for name in ("uhf", "rohf")}
        found = compute(coords)
        stored[label] = {"coords_bohr": coords.tolist(), **found}
        write_atomic(path, stored)
        return found

    return energy_at


def into_record(record: dict[str, Any], rows: list[dict[str, float]]) -> dict[str, Any]:
    """The anchor's record with the second route's modes in the read rule's form."""
    return {**record, "rohf_modes": [{"mode": row["mode"], "omega_uhf": row["omega_uhf"], "omega_rohf": row["omega_rohf"]} for row in rows]}


def load(geometry: Path, run_dir: Path) -> tuple[Molecule, np.ndarray, float, dict[str, Any]]:
    """The molecule, its raw Hessian, the Hessian file's reference energy and the anchor's record; a run folder without a sound
    open-shell Hessian or with another geometry than the given file's is refused."""
    stored = json.loads(geometry.read_text(encoding="utf-8"))
    record = json.loads((run_dir / RECORD_FILE).read_text(encoding="utf-8"))
    with np.load(run_dir / HESSIAN_FILE) as held:
        if str(held["status"]) != "VALID" or int(held["spin"]) < 1:
            raise ValueError(f"{run_dir / HESSIAN_FILE} is not a VALID open-shell Hessian (status {held['status']}, 2S {held['spin']})")
        coords = np.array(stored["coords_bohr"], float)
        if held["coords_bohr"].shape != coords.shape or not np.allclose(held["coords_bohr"], coords, rtol=0.0, atol=1e-10):
            raise ValueError(f"{geometry} is not the geometry of {run_dir / HESSIAN_FILE}")
        molecule = Molecule(stored["symbols"], coords, np.array(stored["masses_amu"], float), int(held["charge"]), int(held["spin"]),
                            str(held["basis"]), int(held["frozen"]))
        return molecule, np.array(held["H_raw"]), float(held["energy"]), record


def main(argv: list[str] | None = None) -> int:
    """Run the second route on one anchor's folder; exit code 1 when the read rule then refuses the anchor, else 0."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("geometry", type=Path, help="the anchor's geometry.json (symbols, coords_bohr, masses_amu)")
    parser.add_argument("run_dir", type=Path, help="the anchor's run folder, with hessian_ccsd_t.npz and open_shell_record.json")
    parser.add_argument("--threads", type=int, default=8)
    parser.add_argument("--max-memory", type=int, default=8000, help="pyscf max_memory in MB")
    parser.add_argument("--modes", type=int, default=Settings.n_modes, help="how many modes to check (the registration's number by default)")
    args = parser.parse_args(argv)
    from pyscf import lib

    lib.num_threads(args.threads)
    settings = Settings(n_modes=args.modes)
    molecule, hessian, hessian_energy, record = load(args.geometry, args.run_dir)
    energy_at = kept(args.run_dir / ENERGIES_FILE, lambda coords: energies(molecule, coords, settings, args.max_memory))
    rows = second_route(molecule, hessian, settings, energy_at)
    for row in rows:
        print(f"mode {row['mode']:3d}: Hessian {row['omega_hessian']:8.2f}, UHF energies {row['omega_uhf']:8.2f}, ROHF energies "
              f"{row['omega_rohf']:8.2f} cm⁻¹ (ROHF − UHF {row['omega_rohf'] - row['omega_uhf']:+.2f})", flush=True)
    write_atomic(args.run_dir / RESULT_FILE, {"energy_change": settings.energy_change, "max_shift": settings.max_shift, "modes": rows})
    require_the_anchors_surface(rows, rows[0]["energies_uhf"][0], hessian_energy)
    updated = into_record(record, rows)
    write_atomic(args.run_dir / RECORD_FILE, updated)
    findings = gate.read(updated)
    print(gate.report(RECORD_FILE, findings))
    return 0 if gate.REFUSE not in {finding.verdict for finding in findings} else 1


if __name__ == "__main__":
    sys.exit(main())
