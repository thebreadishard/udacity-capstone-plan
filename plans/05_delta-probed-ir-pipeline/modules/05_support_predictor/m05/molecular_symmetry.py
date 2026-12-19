"""A molecule made exactly symmetric before the network reads it (TASKS 388).

The stored molecules are symmetric only to their computation's precision: a geometry to ~1e-3 bohr, a Hessian to ~3e-4 relative. A
tie between symmetric atoms is then broken either by the listing or by that noise, and both change the primitive set the network reads
(v1.6 seed 0: benzene's bands moved 0.454 cm⁻¹ with the decimals it was written in). Averaged over its symmetries, a molecule has
exact ties, so any writing of it gives the same inputs or a symmetry image of them (`probes/results_m1/x_low_2026-12-10/README.md`,
'Decimals').

A symmetry here is a permutation s of like atoms with an orthogonal map R, x[s] = x Rᵀ (centred coordinates), that keeps every
interatomic distance to a tolerance. A planar molecule has two maps per permutation, R and R σ with σ the reflection through its
plane, so both are taken, and the permutations found are completed to the group they generate (TASKS 426): the set is then a
group, which an average needs to be exactly invariant.

Two tolerances. A molecule is averaged over the symmetries within SYMMETRIZE_TOL_BOHR: wide enough for the asymmetry a converged
optimisation leaves (the invariance gate's 2-methylnaphthalene needs just over 1.5e-3 bohr) and no wider, since beyond it a molecule would be
averaged over a near-symmetry its computation did not have. The gate's search for candidate images keeps the wider
IMAGE_TOL_BOHR: there the inputs decide whether a candidate is an image.

`symmetrized_folder` writes a corpus folder's symmetric copy: the geometry, every Cartesian Hessian (raw and projected) and every atomic
polar tensor averaged over the same maps. The other arrays — energies, the stored frequencies that flag imaginary modes, intensities —
are the computation's and are copied as they are, so a symmetrized corpus drops the same molecules as the stored one.
"""
from __future__ import annotations

import json
import os
import shutil
import tempfile
from collections.abc import Callable, Sequence
from pathlib import Path

import numpy as np

IMAGE_TOL_BOHR = 1e-2   # the gate's candidate images: every distance kept to this
SYMMETRIZE_TOL_BOHR = 3e-3   # the symmetries a molecule is averaged over (1e-3 loses a mirror of one of the gate's eleven molecules)
MAX_IMAGES = 1024       # a molecule with more symmetries than this is refused rather than searched without end
CONVERGED_BOHR = 1e-12  # the averaging is repeated, the maps refitted each time, until no atom moves by more than this
MAX_SWEEPS = 500
EXACT_BOHR = 1e-9       # every map must carry the symmetrized geometry onto itself to this

MARK = "symmetrized"    # geometry.json's key of a symmetrized folder
HESSIAN_FILES = ("hessian_b3lyp.npz", "hessian_wb97x.npz", "hessian_b3lyp_analytic.npz", "hessian_wb97x_analytic.npz")
HESSIAN_ARRAYS = ("H_raw", "H_projected")
POLAR_FILES = ("dipole_b3lyp_cphf.npz", "dipole_b3lyp_fd.npz")
POLAR_ARRAYS = ("apt", "apt_h")
COPIED_FILES = ("result.json", "job.json", "analytic_check.json")
AS_COMPUTED = "as_computed"   # where `symmetrize_in_place` keeps the computed files

Map = tuple[np.ndarray, np.ndarray]


def distance_symmetries(symbols: Sequence[str], coords: np.ndarray, tol: float = IMAGE_TOL_BOHR) -> list[np.ndarray]:
    """Every permutation s of like atoms with |D[i, k] - D[s[i], s[k]]| <= tol for all atom pairs, the identity included (depth-first,
    each atom's candidates narrowed to like atoms whose sorted distances agree to tol)."""
    x = np.asarray(coords, float)
    n = len(x)
    D = np.linalg.norm(x[:, None] - x[None], axis=-1)
    rows = np.sort(D, axis=1)
    kinds = np.asarray([s.upper() for s in symbols])
    candidates = [np.flatnonzero((kinds == kinds[i]) & (np.abs(rows - rows[i]).max(axis=1) <= tol)) for i in range(n)]
    found: list[np.ndarray] = []
    perm, used = np.full(n, -1), np.zeros(n, dtype=bool)

    def extend(i: int) -> None:
        if i == n:
            if len(found) >= MAX_IMAGES:
                raise ValueError(f"more than {MAX_IMAGES} symmetries within {tol} bohr: the image search is refused")
            found.append(perm.copy())
            return
        for j in candidates[i]:
            if used[j] or (i and np.abs(D[i, :i] - D[j, perm[:i]]).max() > tol):
                continue
            perm[i], used[j] = j, True
            extend(i + 1)
            used[j] = False
        perm[i] = -1

    extend(0)
    return found


def generated_group(perms: list[np.ndarray]) -> list[np.ndarray]:
    """The permutations with every composition of them added: the group they generate (TASKS 426). A search to a tolerance can keep
    s and t and lose their composition, whose distances may miss by more than the tolerance (up to the sum of its factors' misses).
    An average over a set that is not a group is not a projection: a Hessian averaged twice over it would change again. The geometry
    is averaged until it stops moving and lands on the group's symmetric geometry either way; the Hessian and the polar tensors are
    averaged once, and need the group. The given permutations come first, in their order, as int64; a closed set is returned as it
    is."""
    generators = [np.asarray(p, dtype=np.int64) for p in perms]
    if len(generators) > MAX_IMAGES:
        raise ValueError(f"{len(generators)} symmetries given, more than {MAX_IMAGES}: the average is refused")
    group = list(generators)
    seen = {p.tobytes() for p in group}
    for member in group:  # the list grows while it is read: each new member is composed in turn
        for generator in generators:
            product = member[generator]
            if product.tobytes() in seen:
                continue
            if len(group) >= MAX_IMAGES:
                raise ValueError(f"the symmetries generate more than {MAX_IMAGES} permutations: the average is refused")
            seen.add(product.tobytes())
            group.append(product)
    return group


def orthogonal_map(x: np.ndarray, s: np.ndarray) -> np.ndarray:
    """The least-squares orthogonal R with x[s] ≈ x Rᵀ (x centred)."""
    U, _sv, Vt = np.linalg.svd(x.T @ x[s])
    return (U @ Vt).T


def symmetry_images(symbols: Sequence[str], coords: np.ndarray, tol: float = IMAGE_TOL_BOHR) -> list[Map]:
    """(s, R) for every symmetry but the identity: x[s] = x Rᵀ to `tol` (centred coordinates, R orthogonal, proper or improper). A
    planar molecule's s has two maps, R and its reflection through the plane; one is given, so the invariance gate reports an image
    that needs the other as a difference — an error on the safe side."""
    x = np.asarray(coords, float) - np.mean(coords, axis=0)
    out = []
    for s in distance_symmetries(symbols, x, tol):
        if np.array_equal(s, np.arange(len(s))):
            continue
        R = orthogonal_map(x, s)
        if np.abs(x @ R.T - x[s]).max() > 10 * tol:
            raise ValueError("a distance-keeping permutation without an orthogonal map onto it: the geometry is not rigid")
        out.append((s, R))
    return out


def plane_reflection(x: np.ndarray, tol: float = SYMMETRIZE_TOL_BOHR) -> np.ndarray | None:
    """The reflection through the plane of a centred planar geometry (every atom within `tol` of it); None if it is not planar. A
    linear geometry is refused: its maps form a continuous group, which an average over a list cannot represent."""
    _U, sv, Vt = np.linalg.svd(x, full_matrices=True)
    sv = np.pad(sv, (0, 3 - len(sv)))
    if sv[1] <= tol:
        raise ValueError("a linear geometry has a continuous symmetry group: it is not symmetrized")
    if np.abs(x @ Vt[2]).max() > tol:
        return None
    return np.eye(3) - 2.0 * np.outer(Vt[2], Vt[2])


def group_maps(x: np.ndarray, perms: list[np.ndarray], tol: float = SYMMETRIZE_TOL_BOHR) -> list[Map]:
    """Every (s, R) of the permutations on the centred geometry x, both maps of each when x is planar."""
    sigma = plane_reflection(x, tol)
    maps = []
    for s in perms:
        R = orthogonal_map(x, s)
        maps.append((s, R))
        if sigma is not None:
            maps.append((s, R @ sigma))
    return maps


def symmetrized_geometry(symbols: Sequence[str], coords: np.ndarray, tol: float = SYMMETRIZE_TOL_BOHR) -> tuple[np.ndarray, list[Map]]:
    """(the geometry averaged over its symmetries, centroid kept; the maps on it). The permutations are found once, on the given
    geometry; the average is repeated with their orthogonal maps refitted on each result until it no longer moves, since maps fitted
    on a noisy geometry are not quite a group; the final maps must carry the result onto itself to EXACT_BOHR."""
    x = np.asarray(coords, float)
    centre = x.mean(axis=0)
    y = x - centre
    perms = generated_group(distance_symmetries(symbols, y, tol))
    for _sweep in range(MAX_SWEEPS):
        new = np.mean([y[s] @ R for s, R in group_maps(y, perms, tol)], axis=0)
        moved = float(np.abs(new - y).max())
        y = new
        if moved <= CONVERGED_BOHR:
            break
    else:
        raise ValueError(f"the symmetrization did not settle in {MAX_SWEEPS} sweeps (last step {moved:.1e} bohr)")
    maps = group_maps(y, perms, tol)
    worst = max(float(np.abs(y @ R.T - y[s]).max()) for s, R in maps)
    if worst > EXACT_BOHR:
        raise ValueError(f"the symmetrized geometry is not symmetric: a map misses it by {worst:.1e} bohr")
    return y + centre, maps


def cartesian_index(s: np.ndarray) -> np.ndarray:
    """The Cartesian coordinate indices of the atoms in the order s."""
    return (3 * s[:, None] + np.arange(3)[None, :]).ravel()


def symmetrized_hessian(H: np.ndarray, maps: list[Map]) -> np.ndarray:
    """A Cartesian Hessian (3N, 3N) averaged over the maps: each term is H read in the image's atom labels and turned back."""
    n = H.shape[0] // 3
    terms = []
    for s, R in maps:
        big = np.kron(np.eye(n), R)
        idx = cartesian_index(s)
        terms.append(big.T @ H[np.ix_(idx, idx)] @ big)
    return np.mean(terms, axis=0)


def symmetrized_polar(apt: np.ndarray, maps: list[Map]) -> np.ndarray:
    """An atomic polar tensor (3, 3N), dμ/dx, averaged over the maps: the dipole turns with R as a coordinate does."""
    n = apt.shape[1] // 3
    terms = []
    for s, R in maps:
        big = np.kron(np.eye(n), R)
        terms.append(R.T @ apt[:, cartesian_index(s)] @ big)
    return np.mean(terms, axis=0)


def carried_files(src: Path) -> list[str]:
    """The files of a molecule folder that its symmetric copy holds."""
    known = {"geometry.json", *HESSIAN_FILES, *POLAR_FILES, *COPIED_FILES}
    return sorted(p.name for p in Path(src).iterdir() if p.is_file() and p.name in known)


def tolerance_fault(d: Path) -> str | None:
    """Why a symmetrized folder cannot be read beside today's: it was made at another tolerance, so over another group. None for
    one made at today's and for a folder as computed."""
    geometry = json.loads((Path(d) / "geometry.json").read_text(encoding="utf-8"))
    if not (isinstance(geometry, dict) and MARK in geometry):
        return None
    mark = geometry[MARK]
    made = mark.get("tol_bohr") if isinstance(mark, dict) else None
    return None if made == SYMMETRIZE_TOL_BOHR else f"made at {made} bohr, today's tolerance is {SYMMETRIZE_TOL_BOHR}"


class HalfSymmetrized(ValueError):
    """A folder that a symmetrization in place left half-way: neither as computed nor symmetrized."""


def _has_mark(d: Path) -> bool:
    geometry = json.loads((Path(d) / "geometry.json").read_text(encoding="utf-8"))
    return isinstance(geometry, dict) and MARK in geometry


def is_symmetrized(d: Path) -> bool:
    """Whether the folder's geometry is a symmetrized one (`symmetrized_folder` wrote it). A folder whose computed files are set
    aside while its geometry is not marked is neither: a symmetrization in place stopped half-way, and it is refused."""
    d = Path(d)
    marked = _has_mark(d)
    if not marked and (d / AS_COMPUTED).exists():
        raise HalfSymmetrized(f"{d} holds {AS_COMPUTED} and its geometry is not marked symmetrized: a symmetrization in place "
                              f"stopped half-way, so some of its files may be averaged; copy the files of {AS_COMPUTED} back over "
                              "the folder's and remove it")
    return marked


def _check_masses(masses: np.ndarray, maps: list[Map]) -> None:
    for s, _R in maps:
        if not np.array_equal(masses[s], masses):
            raise ValueError("a symmetry exchanges atoms of different mass: the molecule is not symmetrized")


def _write_npz(src: Path, dst: Path, arrays: tuple[str, ...], average: Callable[[np.ndarray], np.ndarray]) -> list[str]:
    with np.load(src) as z:
        data = {k: z[k] for k in z.files}
    done = [k for k in arrays if k in data]
    for k in done:
        data[k] = average(np.asarray(data[k], float))
    np.savez(dst, **data)
    return done


def symmetrized_folder(src: Path, dst: Path) -> dict:
    """Write the symmetric copy of the molecule folder `src` as `dst` (a new folder, moved into place whole) and return its record,
    which geometry.json carries under MARK. Files this module does not know are not carried and are named in the record."""
    src, dst = Path(src), Path(dst)
    if dst.exists():
        raise FileExistsError(f"{dst} exists: a symmetrized folder is written once")
    if is_symmetrized(src):
        raise ValueError(f"{src} is symmetrized already")
    g = json.loads((src / "geometry.json").read_text(encoding="utf-8"))
    x = np.asarray(g["coords_bohr"], float)
    tol = SYMMETRIZE_TOL_BOHR                              # read once: the tolerance used is the one the record names
    y, maps = symmetrized_geometry(g["symbols"], x, tol)
    _check_masses(np.asarray(g["masses_amu"], float), maps)
    record = {"maps": len(maps), "planar": plane_reflection(y - y.mean(axis=0), tol) is not None, "tol_bohr": tol,
              "moved_bohr": float(np.abs(y - x).max()), "averaged": {}, "not_carried": []}
    tmp = Path(tempfile.mkdtemp(prefix=f".{dst.name}.", dir=dst.parent))
    try:
        for f in sorted(p.name for p in src.iterdir() if p.is_file()):
            if f in HESSIAN_FILES:
                record["averaged"][f] = _write_npz(src / f, tmp / f, HESSIAN_ARRAYS, lambda H: symmetrized_hessian(H, maps))
            elif f in POLAR_FILES:
                record["averaged"][f] = _write_npz(src / f, tmp / f, POLAR_ARRAYS, lambda A: symmetrized_polar(A, maps))
            elif f in COPIED_FILES:
                shutil.copy2(src / f, tmp / f)
            elif f != "geometry.json":
                record["not_carried"].append(f)
        (tmp / "geometry.json").write_text(json.dumps(dict(g, coords_bohr=y.tolist(), **{MARK: record}), indent=1), encoding="utf-8")
        os.replace(tmp, dst)
    except BaseException:
        shutil.rmtree(tmp, ignore_errors=True)
        raise
    return record


def _put_back(d: Path, kept: Path, files: list[str]) -> list[str]:
    """Undo a replacement that stopped before the mark: every file of `d` that is no longer its computed one in `kept` is moved
    back by rename (nothing is written onto a file a reader holds, and such a file was not changed). What is moved back is decided
    by content, not by a list of the replacements made: an interrupt can arrive after a rename and before it is noted. `kept` is
    removed once every file is back. Returns what could not be put back or removed; `kept` then stays, and with the geometry
    unmarked `is_symmetrized` refuses the folder."""
    left = []
    for f in files:
        try:
            if (d / f).read_bytes() != (kept / f).read_bytes():
                os.replace(kept / f, d / f)
        except OSError:
            left.append(f)
    if not left:
        try:
            shutil.rmtree(kept)
        except OSError:
            left.append(AS_COMPUTED)
    return left


def symmetrize_in_place(d: Path) -> dict:
    """Make the molecule folder `d` symmetric where it is (the m08 pipeline, before the network and the spectrum read it): its
    geometry, Hessians and polar tensors are replaced by the averaged ones, each computed file first copied into d/AS_COMPUTED.
    Returns the record geometry.json now carries."""
    d = Path(d)
    kept = d / AS_COMPUTED
    if kept.exists():
        raise FileExistsError(f"{kept} exists: the folder was symmetrized before, or a symmetrization stopped after it had set the "
                              "computed files aside; to redo it, copy its files back over the folder's and remove it")
    # One staging folder beside d, so every move is a rename on d's volume. A call killed before the computed files are set aside
    # leaves nothing but that folder; one killed after it leaves the state the refusal above names.
    work = Path(tempfile.mkdtemp(prefix=f".{d.name}.symmetrized.", dir=d.parent))
    try:
        record = symmetrized_folder(d, work / "copy")
        files = [*record["averaged"], "geometry.json"]
        aside = work / AS_COMPUTED
        aside.mkdir()
        for f in files:
            shutil.copy2(d / f, aside / f)
        os.replace(aside, kept)       # whole: AS_COMPUTED never holds a partly copied file; a call running beside this one fails here
        try:
            for f in files:           # the mark last: a marked folder holds only averaged arrays
                os.replace(work / "copy" / f, d / f)
        except BaseException as fault:      # a file held open by a reader, or an interrupt
            if not (work / "copy" / files[-1]).exists():    # the marked geometry was moved in, the last rename: the folder is
                raise                                       # complete. Asked of the staged file: the target may be unreadable
            if left := _put_back(d, kept, files[:-1]):
                state = (f"{d}: the symmetrization stopped ({fault!r}) and {left} could not be put back or removed; the computed "
                         f"files are in {kept}: copy them back over the folder's and remove it")
                if isinstance(fault, Exception):
                    raise RuntimeError(state) from fault
                fault.add_note(state)       # an interrupt stays an interrupt
            raise
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return record
