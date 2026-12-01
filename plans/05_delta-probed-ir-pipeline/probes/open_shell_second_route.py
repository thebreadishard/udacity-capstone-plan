"""Rule S1 of the open-shell anchor recipe: a second route to an anchor's frequencies that does not rest on the UHF reference.

pyscf has an analytic CCSD(T) gradient on UHF orbitals only, so an open-shell anchor's Hessian is UHF-based, and UHF's spin
contamination can bend force constants (GoalGathering/notes/PreRegistration_2026-12-01_Open_Shell_Anchor_Recipe.md, finding 2).
ROHF-CCSD(T) has no gradient here but it has an energy. For a few normal modes of the anchor's Hessian this script computes the
energy at the reference geometry and at ± a step along the mode, once on a stable UHF and once on ROHF orbitals, and turns each
triple into a harmonic frequency, ω² = (E₊ + E₋ − 2E₀)/δ² in mass-weighted coordinates. The two are compared like with like — the
same points, the same difference formula, so its error cancels — and the UHF value is also set beside the Hessian's own frequency
of that mode, which checks the formula and the step. A diagonal check: it sees the curvature along each chosen mode, not the
couplings between modes.

The modes are fixed by a rule, not by a look at the numbers: evenly spaced through the vibrational modes in order of frequency,
the lowest and the highest included. The step gives every mode the same harmonic energy change.

Writes <run dir>/second_route.json (every number) and puts the modes into <run dir>/open_shell_record.json, then prints the read
rule's findings. Upstream calls: pyscf/cc/test/test_uccsd.py::test_rohf_semicanonical (`cc.UCCSD(rohf)` then `ccsd_t()`), and
`open_shell_cc.stable_uhf` for the UHF.

    python probes/open_shell_second_route.py <geometry.json> <run dir> [--threads 8] [--max-memory 8000] [--modes 6]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import open_shell_anchor_gate as gate
import open_shell_cc
from qc_common import AMU2AU, HARTREE2CM, project_tr

HESSIAN_FILE, RECORD_FILE, RESULT_FILE = "hessian_ccsd_t.npz", "open_shell_record.json", "second_route.json"
VIBRATION_MIN_CM = 10.0       # below this a mode of the projected Hessian is a translation or rotation (e8_hessian_checks' IMAG_LIMIT_CM)

# tighter than a gradient run's: a second difference of energies divides their noise by δ²
ENERGY_TOLERANCES = open_shell_cc.Tolerances(scf=1e-12, cc=1e-10, cc_normt=1e-8, t_lambda=1e-8)


@dataclass(frozen=True)
class Settings:
    """How the second route is computed; the defaults are the registration's."""

    n_modes: int = gate.REGISTERED.rohf_modes_min
    energy_change: float = 3e-5                  # Eh: the harmonic energy at the displaced points; 1e-9 of noise is then 0.01 % of ω
    tolerances: open_shell_cc.Tolerances = ENERGY_TOLERANCES

    def __post_init__(self) -> None:
        if isinstance(self.n_modes, bool) or not isinstance(self.n_modes, int) or self.n_modes < 1:
            raise ValueError(f"the second route takes a whole number of modes, at least one: {self.n_modes!r}")
        if not 0 < self.energy_change < 1e-3:
            raise ValueError(f"the energy change of a displaced point must lie between 0 and 1e-3 Eh: {self.energy_change!r}")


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
    translations and rotations projected out. A Hessian with an imaginary or missing vibration is refused: S1 reads a minimum."""
    projected, _ = project_tr(hessian, masses_amu, coords_bohr)
    root_mass = np.sqrt(np.repeat(masses_amu * AMU2AU, 3))
    values, vectors = np.linalg.eigh(projected / np.outer(root_mass, root_mass))
    cm = np.sign(values) * np.sqrt(np.abs(values)) * HARTREE2CM
    if cm.min() < -VIBRATION_MIN_CM:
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


def step(omega_cm: float, energy_change: float) -> float:
    """The mass-weighted displacement δ (atomic units) at which a harmonic mode of frequency ω holds `energy_change`: ½ω²δ²."""
    return float(np.sqrt(2 * energy_change) / (omega_cm / HARTREE2CM))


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


def energies(molecule: Molecule, coords_bohr: np.ndarray, settings: Settings, max_memory: int) -> dict[str, float]:
    """Return the CCSD(T) energy at one geometry on a stable UHF and on ROHF orbitals; an unconverged step is a refusal."""
    from pyscf import cc, gto, scf

    mol = gto.M(atom=list(zip(molecule.symbols, coords_bohr.tolist(), strict=True)), unit="Bohr", basis=molecule.basis,
                charge=molecule.charge, spin=molecule.two_s, symmetry=False, verbose=0, max_memory=max_memory)
    open_shell_cc.require_open_shell(mol)
    uhf, _, _ = open_shell_cc.stable_uhf(mol, settings.tolerances)
    rohf = scf.ROHF(mol)
    rohf.conv_tol = settings.tolerances.scf
    rohf.kernel()
    if not rohf.converged:
        raise open_shell_cc.OpenShellRefusal(f"ROHF not converged to {settings.tolerances.scf:.0e}")
    found = {}
    for name, mf in (("uhf", uhf), ("rohf", rohf)):
        mycc = cc.UCCSD(mf, frozen=molecule.frozen)
        mycc.conv_tol, mycc.conv_tol_normt = settings.tolerances.cc, settings.tolerances.cc_normt
        eris = mycc.ao2mo()
        correlation = mycc.kernel(eris=eris)[0]
        if not mycc.converged:
            raise open_shell_cc.OpenShellRefusal(f"UCCSD on {name.upper()} orbitals not converged to {settings.tolerances.cc:.0e}")
        found[name] = float(mf.e_tot + correlation + mycc.ccsd_t(eris=eris))
    return found


def second_route(molecule: Molecule, hessian: np.ndarray, settings: Settings, energy_at: Any) -> list[dict[str, float]]:
    """Return, per chosen mode: its index, the Hessian's frequency, the step, and the frequency from UHF and from ROHF energies.
    `energy_at(coords)` gives {'uhf': E, 'rohf': E}; it is asked once for the reference and twice per mode."""
    omegas, modes = vibrations(hessian, molecule.masses_amu, molecule.coords_bohr)
    zero = energy_at(molecule.coords_bohr)
    rows = []
    for index in chosen_modes(len(omegas), settings.n_modes):
        delta = step(omegas[index], settings.energy_change)
        plus, minus = (energy_at(x) for x in displaced(molecule.coords_bohr, molecule.masses_amu, modes[:, index], delta))
        rows.append({"mode": index, "omega_hessian": float(omegas[index]), "delta": delta,
                     **{f"omega_{name}": frequency(zero[name], plus[name], minus[name], delta) for name in ("uhf", "rohf")}})
    return rows


def write_atomic(path: Path, record: Any) -> None:
    """Write a JSON record to a temporary file beside the target and move it over."""
    handle, temporary = tempfile.mkstemp(dir=path.parent, prefix=path.name, suffix=".tmp")
    with os.fdopen(handle, "w", encoding="utf-8") as stream:
        stream.write(json.dumps(record, indent=1) + "\n")
    os.replace(temporary, path)


def into_record(record: dict[str, Any], rows: list[dict[str, float]]) -> dict[str, Any]:
    """The anchor's record with the second route's modes in the read rule's form."""
    return {**record, "rohf_modes": [{"mode": row["mode"], "omega_uhf": row["omega_uhf"], "omega_rohf": row["omega_rohf"]} for row in rows]}


def load(geometry: Path, run_dir: Path) -> tuple[Molecule, np.ndarray, dict[str, Any]]:
    """The molecule, its raw Hessian and its record from the anchor's files; a run folder without a sound open-shell Hessian or
    with another geometry than the given file's is refused."""
    stored = json.loads(geometry.read_text(encoding="utf-8"))
    record = json.loads((run_dir / RECORD_FILE).read_text(encoding="utf-8"))
    with np.load(run_dir / HESSIAN_FILE) as kept:
        if str(kept["status"]) != "VALID" or int(kept["spin"]) < 1:
            raise ValueError(f"{run_dir / HESSIAN_FILE} is not a VALID open-shell Hessian (status {kept['status']}, 2S {kept['spin']})")
        coords = np.array(stored["coords_bohr"], float)
        if kept["coords_bohr"].shape != coords.shape or not np.allclose(kept["coords_bohr"], coords, rtol=0.0, atol=1e-10):
            raise ValueError(f"{geometry} is not the geometry of {run_dir / HESSIAN_FILE}")
        molecule = Molecule(stored["symbols"], coords, np.array(stored["masses_amu"], float), int(kept["charge"]), int(kept["spin"]),
                            str(kept["basis"]), int(kept["frozen"]))
        return molecule, np.array(kept["H_raw"]), record


def main(argv: list[str] | None = None) -> int:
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
    molecule, hessian, record = load(args.geometry, args.run_dir)
    rows = second_route(molecule, hessian, settings, lambda coords: energies(molecule, coords, settings, args.max_memory))
    for row in rows:
        print(f"mode {row['mode']:3d}: Hessian {row['omega_hessian']:8.2f}, UHF energies {row['omega_uhf']:8.2f}, ROHF energies "
              f"{row['omega_rohf']:8.2f} cm⁻¹ (ROHF − UHF {row['omega_rohf'] - row['omega_uhf']:+.2f})", flush=True)
    write_atomic(args.run_dir / RESULT_FILE, {"energy_change": settings.energy_change, "modes": rows})
    updated = into_record(record, rows)
    write_atomic(args.run_dir / RECORD_FILE, updated)
    findings = gate.read(updated)
    print(gate.report(RECORD_FILE, findings))
    return 0 if gate.REFUSE not in {finding.verdict for finding in findings} else 1


if __name__ == "__main__":
    sys.exit(main())
