"""The invariance gate before any training (TASKS 349, item 4 of `GoalGathering/notes/Design_2026-11-23_Presentation_Dependence_Repair.md`).

A fixed set of molecules is presented in other ways — rigid rotations, the mirror image, other atom listings (random and SMILES-like) and
explicit swaps of graph-equivalent atoms — by renumbering and turning the stored geometry and analytic B3LYP Hessian. For every
presentation the network's input tensors are built by the inference path (`rungC_infer.input_tensors_of`, the trainer's own functions)
and compared with the stored presentation's, and the carried networks' corrected band positions are compared mode for mode (sorted).

**The declared gauge.** Wilson's B, the internal force constants F_int and the odd primitives' sines `psin` may differ by the order of
the primitives and by one sign per primitive (B row p → s_p B_p, F_pq → s_p s_q F_pq, psin_p → s_p psin_p): they carry the projection.
A row may turn only where the head carries its sign back onto its output (`rungC_hybrid`): under `sign_carrier` a sign row's (dihedral,
out-of-plane, linear, other: `sign_rows`) pairs take F_low,pq's sign, under `parity_odd` an odd row's sine does; any other turned row
fails (`Head.carried_rows`; for a head that reads F_pq signed an odd row's turn shows only in its signed inputs, and where those vanish
by symmetry — the mirror image of a planar molecule — only the bands judge). Under the carrier the parities and sines are reported, not
judged: that head reads neither. Every other tensor the head reads — the pair list and its features, the low-level triple (F_pq, F_pp,
F_qq) in the orientation the head reads it (`head_low_inputs`: |F_pq| on a sign pair under `sign_carrier`, on a mixed pair under
`parity_odd`), the pair and pattern classes, the parities, the carried rows, the pooling — must be equal after the atom map and the
primitive map, within INPUT_RTOL: a head that reads a signed F_pq fails when a B row turns, as it must, since its output would then
need s_p s_q. The inputs are compared over the primitives matched on both sides, so an unmatched one does not hide the others. The
Cartesian inputs must transform with the frame. Every printed band, per seed and for the seed mean, must stay within BAND_TOL_CM. A
presentation passes only when all of this holds; the gate passes only when every presentation of every molecule passes, and it exits 1
otherwise.

**Symmetry images.** A presentation may give the inputs of the stored molecule with its atoms mapped by one of the molecule's own
symmetries: what an exactly symmetric atom gets is then what its partner got, and the network, built to follow atoms and frames, prints
the same bands. Such a presentation is called an image and passes: when the inputs differ under the listing's own atom map, they are
judged again under every symmetry of the stored geometry (`symmetry_images`: a permutation of like atoms that keeps every distance to
IMAGE_TOL_BOHR, with the orthogonal map that carries the molecule onto it), at the same INPUT_RTOL. Only a presentation whose inputs
differ under every one of them differs (the verdict `same`, `image` or `differs`). Under networks that read symmetrized molecules
the molecule judged is its symmetric copy and the images are that copy's symmetries (`judging_images`).

    python probes/invariance_gate.py [--molecules <id> ...] [--rotations 8] [--listings 12] [--ties 4] [--seed 0]
                                     [--kinds release measurement] --out <record.json> [--table <table.md>]
"""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np

PLAN = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(PLAN / "modules" / "08_industry_synthesis"), str(PLAN / "probes"), str(PLAN / "src")]
from m08 import pipeline as P  # noqa: E402
from molecular_symmetry import IMAGE_TOL_BOHR, distance_symmetries, symmetry_images  # noqa: E402,F401  (m05; the gate's names)

MS = P.MS   # module 05's molecular_symmetry, as the pipeline imported it (m05 is on the path only after that import)
from network_invariance_check import random_rotation, smiles_like_order, transformed  # noqa: E402
from rungC_hybrid import head_low_inputs, sign_rows  # noqa: E402  (on the path through m08.pipeline)
from rungC_intensities import mode_intensities  # noqa: E402  (on the path through m08.pipeline)

from dpir.provenance import provenance  # noqa: E402

INPUT_RTOL = 1e-4      # float32 inputs built from a turned geometry agree to about 1e-6; a convention changes them by order one
BAND_TOL_CM = 0.01     # the printed precision (the design note's 'every printed number to 0.01 cm⁻¹')
ROW_MATCH = 1e-5       # |cos| of two B rows above 1 - ROW_MATCH and their lengths within ROW_MATCH: the same primitive
MIRROR = np.diag([1.0, 1.0, -1.0])
RIGID_MOTIONS = 6       # translations and rotations of a non-linear molecule
# The candidate symmetries keep every distance to IMAGE_TOL_BOHR; the inputs then decide at INPUT_RTOL, so a near-symmetry above
# about 1e-4 bohr still differs. A symmetrized molecule's images are searched on its symmetric copy, at the symmetrization's tolerance.

# The registered set (TASKS 349): a linear group, out-of-plane coordinates, symmetric molecules, ties, and one control without graph ties.
MOLECULES = {
    "A_3100da3761": "benzonitrile", "A_014f8519af": "diphenylacetylene", "A_78896cfe24": "9-methylanthracene",
    "A_5a75c6c39e": "diphenyl ether", "B_00d49961e3": "2-F-benzotrifluoride", "A_fdc27f1bd1": "biphenyl",
    "A2_19eaf39036": "nitrophenanthrene", "A_69789470db": "2-methylnaphthalene", "A_ea73419366": "1-methylnaphthalene",
    "A_8448043181": "benzene", "B_0774d4b03f": "thiazole-5-carbaldehyde (control, no graph ties)",
}
ATOM_KEYS = ("Z", "masses", "hidx")                       # one value per atom, frame-free


@dataclass(frozen=True)
class Presentation:
    """Listed atom i is stored atom perm[i]; the listed coordinates are the stored ones turned by M (x' = M x, det M = ±1)."""

    kind: str
    perm: np.ndarray
    M: np.ndarray


@dataclass(frozen=True)
class PresentationCounts:
    rotations: int
    listings: int
    ties: int


def tie_classes(symbols: list[str], coords: np.ndarray) -> list[list[int]]:
    """Groups of graph-equivalent atoms (RDKit's canonical ranks without tie-breaking, bonds from the geometry), each of two or more."""
    from rdkit import Chem
    from rdkit.Chem import rdDetermineBonds

    xyz = coords * P.RI.T2.BOHR2ANG
    block = f"{len(symbols)}\n\n" + "\n".join(f"{s.capitalize()} {x:.8f} {y:.8f} {z:.8f}" for s, (x, y, z) in zip(symbols, xyz, strict=True))
    mol = Chem.MolFromXYZBlock(block)
    if mol is None:
        raise ValueError("RDKit cannot read the geometry")
    rdDetermineBonds.DetermineConnectivity(mol)
    groups: dict[int, list[int]] = {}
    for atom, rank in enumerate(Chem.CanonicalRankAtoms(mol, breakTies=False)):
        groups.setdefault(int(rank), []).append(atom)
    return [g for g in groups.values() if len(g) > 1]


def tie_swaps(classes: list[list[int]], n_atoms: int, count: int, rng: np.random.Generator) -> list[np.ndarray]:
    """Up to `count` listings that each swap two graph-equivalent atoms and keep every other atom in place."""
    swaps = [(g[a], g[b]) for g in classes for a in range(len(g)) for b in range(a + 1, len(g))]
    picked = rng.permutation(len(swaps))[:count]
    out = []
    for k in picked:
        perm = np.arange(n_atoms)
        i, j = swaps[k]
        perm[[i, j]] = perm[[j, i]]
        out.append(perm)
    return out


def presentations(symbols: list[str], coords: np.ndarray, counts: PresentationCounts, rng: np.random.Generator) -> list[Presentation]:
    """The rotations, the mirror image (alone and turned), the listings (half random, half SMILES-like) and the tie swaps of one molecule."""
    n = len(symbols)
    identity, unit = np.arange(n), np.eye(3)
    out = [Presentation("rotation", identity, random_rotation(rng)) for _ in range(counts.rotations)]
    out += [Presentation("mirror", identity, MIRROR), Presentation("mirror", identity, random_rotation(rng) @ MIRROR)]
    half = counts.listings // 2
    out += [Presentation("listing", rng.permutation(n), unit) for _ in range(counts.listings - half)]
    out += [Presentation("listing", smiles_like_order(symbols, coords, rng), unit) for _ in range(half)]
    out += [Presentation("tie", p, unit) for p in tie_swaps(tie_classes(symbols, coords), n, counts.ties, rng)]
    return out


def write_presented(src: Path, dst: Path, pres: Presentation) -> None:
    """A folder with the molecule as presented: geometry.json (symbols, coordinates, masses listed) and the turned, renumbered Hessian."""
    g = json.loads((src / "geometry.json").read_text(encoding="utf-8"))
    with np.load(src / P.RI.LOW_HESSIAN) as z:
        H = np.asarray(z["H_projected"], float)
    H2, x2 = transformed(H, np.asarray(g["coords_bohr"], float), pres.perm, pres.M)
    listed = dict(g, symbols=[g["symbols"][i] for i in pres.perm], coords_bohr=x2.tolist(),
                  masses_amu=[g["masses_amu"][i] for i in pres.perm])
    dst.mkdir(parents=True)
    (dst / "geometry.json").write_text(json.dumps(listed), encoding="utf-8")
    np.savez(dst / P.RI.LOW_HESSIAN, H_projected=H2)


def back_to_stored(dH: np.ndarray, pres: Presentation) -> np.ndarray:
    """A Cartesian matrix of the presented molecule in the stored listing and frame (the inverse of `transformed`)."""
    n = len(pres.perm)
    big = np.kron(np.eye(n), pres.M)
    listed = big.T @ dH @ big
    idx = (3 * pres.perm[:, None] + np.arange(3)[None, :]).ravel()
    out = np.empty_like(listed)
    out[np.ix_(idx, idx)] = listed
    return out


def stored_columns(B: np.ndarray, pres: Presentation) -> np.ndarray:
    """Rows of a stored B as the presented molecule sees them: columns renumbered to the listing and turned by M."""
    k, n = B.shape[0], len(pres.perm)
    rows = B.reshape(k, n, 3)[:, pres.perm, :] @ pres.M.T
    return rows.reshape(k, 3 * n)


def match_primitives(B_ref: np.ndarray, B_cur: np.ndarray, row_match: float = ROW_MATCH) -> tuple[np.ndarray, np.ndarray, int]:
    """(index of the presented primitive for each stored one or -1, its sign s_p, how many stored primitives share their presented row
    with another and are left unmatched): rows equal up to sign — direction and length, to `row_match` — are the same primitive."""
    norm_ref, norm_cur = np.linalg.norm(B_ref, axis=1), np.linalg.norm(B_cur, axis=1)
    a, b = B_ref / norm_ref[:, None], B_cur / norm_cur[:, None]
    cos = a @ b.T
    best = np.argmax(np.abs(cos), axis=1)
    value = cos[np.arange(len(best)), best]
    found = (np.abs(value) > 1 - row_match) & (np.abs(norm_cur[best] / norm_ref - 1.0) < row_match)
    rows, counts = np.unique(best[found], return_counts=True)
    shared = found & np.isin(best, rows[counts > 1])
    found &= ~shared
    return np.where(found, best, -1), np.where(found, np.sign(value), 0.0), int(shared.sum())


def relative_gap(a: np.ndarray, b: np.ndarray) -> float:
    """Largest |a - b| / max(1, |a|), 0 for empty arrays."""
    if a.size == 0:
        return 0.0
    return float(np.max(np.abs(a - b) / np.maximum(1.0, np.abs(a))))


def numpy_of(t: dict) -> dict:
    return {k: (v.numpy().astype(float) if hasattr(v, "numpy") else v) for k, v in t.items()}


def atom_gaps(ref: dict, cur: dict, pres: Presentation) -> dict:
    """The atom tensors: frame-free ones renumbered, the classes renumbered on both axes, positions and H_low turned too. `mw` is the
    loss's mass weight, not an input, and `masses` covers it."""
    p = pres.perm
    gaps = {k: relative_gap(ref[k][p], cur[k]) for k in ATOM_KEYS}
    gaps["cls"] = relative_gap(ref["cls"][np.ix_(p, p)], cur["cls"])
    centred = ref["pos"] - ref["pos"].mean(axis=0)
    gaps["pos"] = relative_gap(centred[p] @ pres.M.T, cur["pos"] - cur["pos"].mean(axis=0))
    n = len(p)
    big = np.kron(np.eye(n), pres.M)
    idx = (3 * p[:, None] + np.arange(3)[None, :]).ravel()
    gaps["H_low"] = relative_gap(big @ ref["H_low"][np.ix_(idx, idx)] @ big.T, cur["H_low"])
    return gaps


def pair_rows(t: dict, to_ref: np.ndarray | None) -> dict:
    """Each pair's (pcls, pfeat, x_low, reversed) by its primitives as an unordered key — x_low as the head reads it, so a pair that
    arrives reversed carries F_qq where the stored one has F_pp; `to_ref` renames presented primitives to stored ones (-1: unmatched,
    the pair is left out)."""
    rows = {}
    for r, (i, j) in enumerate(t["pairs"].astype(int)):
        a, b = (int(i), int(j)) if to_ref is None else (int(to_ref[i]), int(to_ref[j]))
        if a < 0 or b < 0:
            continue
        rows[(min(a, b), max(a, b))] = (t["pcls"][r], t["pfeat"][r], t["x_low"][r], a > b)
    return rows


def primitive_gaps(ref: dict, cur: dict, pres: Presentation, row_match: float = ROW_MATCH) -> dict:
    """The primitive tensors under the declared gauge, over the primitives matched on both sides: B, F_int and psin up to order and
    sign, every other head input up to order only."""
    B_ref = stored_columns(ref["B"], pres)
    pi, s, shared = match_primitives(B_ref, cur["B"], row_match)
    m = np.flatnonzero(pi >= 0)
    c, sm = pi[m], s[m]
    gaps = {"primitives_stored": len(pi), "primitives_presented": len(cur["B"]), "primitives_unmatched": int((pi < 0).sum()) - shared,
            "primitives_ambiguous": shared, "B_rows_flipped": int((sm < 0).sum()),
            "uncarried_rows_flipped": int(((sm < 0) & (ref["carried"][m] == 0)).sum()),
            "B_gauge": relative_gap(sm[:, None] * B_ref[m], cur["B"][c]),
            "F_int_gauge": relative_gap(np.outer(sm, sm) * ref["F_int"][np.ix_(m, m)], cur["F_int"][np.ix_(c, c)]),
            "F_int_raw": relative_gap(ref["F_int"][np.ix_(m, m)], cur["F_int"][np.ix_(c, c)]),
            "carried": relative_gap(ref["carried"][m], cur["carried"][c]),
            "pat_cls": relative_gap(ref["pat_cls"][np.ix_(m, m)], cur["pat_cls"][np.ix_(c, c)]),
            "prim_pool": relative_gap(ref["prim_pool"][m][:, pres.perm], cur["prim_pool"][c])}
    parity = {"psin_gauge": relative_gap(sm * ref["psin"][m], cur["psin"][c]), "podd": relative_gap(ref["podd"][m], cur["podd"][c])}
    gaps.update({f"{k}_unread": v for k, v in parity.items()} if ref["sign_carrier"] else parity)
    gaps.update(pair_gaps(ref, cur, pi))
    return gaps


def pair_gaps(ref: dict, cur: dict, pi: np.ndarray) -> dict:
    """Pairs of matched primitives present on one side only, how many arrive reversed, and the largest class, feature and low-level
    gaps of the pairs on both."""
    matched = np.flatnonzero(pi >= 0)
    to_ref = np.full(len(cur["B"]), -1, dtype=int)
    to_ref[pi[matched]] = matched
    on_both = np.zeros(len(pi), dtype=bool)
    on_both[matched] = True
    a = {k: v for k, v in pair_rows(ref, None).items() if on_both[k[0]] and on_both[k[1]]}
    b = pair_rows(cur, to_ref)
    common = sorted(a.keys() & b.keys())
    out = {"pairs_one_side": len(a.keys() ^ b.keys()), "pairs_reversed": int(sum(b[k][3] for k in common)),
           "pcls": 0.0, "pfeat": 0.0, "x_low": 0.0}
    for n, key in enumerate(("pcls", "pfeat", "x_low")):
        if common:
            out[key] = relative_gap(np.stack([a[k][n] for k in common]), np.stack([b[k][n] for k in common]))
    return out


# reported, not judged; a carrier head reads no parity and no sine
GAUGE_FREE = ("F_int_raw", "B_rows_flipped", "pairs_reversed", "primitives_stored", "primitives_presented", "psin_gauge_unread",
              "podd_unread")
# judged as counts; a turned row the head does not carry has nothing to put its sign back onto the output
COUNTED = ("primitives_unmatched", "primitives_ambiguous", "pairs_one_side", "uncarried_rows_flipped")


def failing_inputs(gaps: dict, rtol: float = INPUT_RTOL) -> list[str]:
    """The judged inputs of one presentation that break the gauge: a count above zero, a gap above `rtol`."""
    bad = [k for k in COUNTED if gaps.get(k, 0)]
    if gaps["primitives_stored"] != gaps["primitives_presented"]:
        bad.append("primitive_count")
    return bad + [k for k, v in gaps.items() if k not in GAUGE_FREE and k not in COUNTED and v > rtol]


def input_verdict(gaps: dict, rtol: float = INPUT_RTOL) -> bool:
    """True when every judged input agrees: no primitive or pair on one side only, none ambiguous, every gap within `rtol`."""
    return not failing_inputs(gaps, rtol)


def image_presentation(pres: Presentation, s: np.ndarray, R: np.ndarray) -> Presentation:
    """The same listed molecule read as the image of the stored one under (s, R): listed atom i is stored atom s[perm[i]], turned by M Rᵀ
    (x[perm] = x[s][perm] R, since x[s] = x Rᵀ)."""
    return Presentation(pres.kind, s[pres.perm], pres.M @ R.T)


def input_gaps(ref: dict, cur: dict, pres: Presentation, row_match: float = ROW_MATCH) -> dict:
    return {**atom_gaps(ref, cur, pres), **primitive_gaps(ref, cur, pres, row_match)}


def judged_inputs(ref: dict, cur: dict, pres: Presentation, images: list[tuple[np.ndarray, np.ndarray]],
                  rtol: float = INPUT_RTOL, row_match: float = ROW_MATCH) -> tuple[str, dict, list[int] | None]:
    """(`same`, `image` or `differs`; the gaps judged — the image's when one agrees; the image's atom map): the listing's own atom map
    first, then every symmetry of the stored molecule."""
    gaps = input_gaps(ref, cur, pres, row_match)
    if input_verdict(gaps, rtol):
        return "same", gaps, None
    for s, R in images:
        image = input_gaps(ref, cur, image_presentation(pres, s, R), row_match)
        if input_verdict(image, rtol):
            return "image", image, s.tolist()
    return "differs", gaps, None


def bands(H_low: np.ndarray, masses: np.ndarray, dH: np.ndarray) -> np.ndarray:
    """The 3N - 6 sorted signed wavenumbers (cm⁻¹) of the corrected Hessian left after the six of smallest size, the rigid motions
    (every molecule of the set is non-linear): a fixed count, so a soft mode crossing the printed 20 cm⁻¹ cut is a change of value,
    not of length, and the rigid modes' numerical noise is not read."""
    freq = mode_intensities(H_low + dH, masses, np.zeros((3, H_low.shape[0])), vib_min_cm=-1.0)[0]   # every value: the cut is |f| >
    return np.sort(freq[np.argsort(np.abs(freq))[RIGID_MOTIONS:]])


def band_gaps(ref_bands: dict, H_low: np.ndarray, masses: np.ndarray, dH_by_net: dict, pres: Presentation) -> dict:
    """Largest band change per network kind, per seed and for the seed mean (the printed number), in the stored listing and frame."""
    out = {}
    for kind, per_seed in dH_by_net.items():
        mapped = [back_to_stored(dH, pres) for dH in per_seed]
        seeds = [float(np.max(np.abs(bands(H_low, masses, m) - r))) for m, r in zip(mapped, ref_bands[kind]["seeds"], strict=True)]
        mean = float(np.max(np.abs(bands(H_low, masses, np.mean(mapped, axis=0)) - ref_bands[kind]["mean"])))
        out[kind] = {"seed_max_cm": max(seeds), "seed_mean_cm": mean}
    return out


@dataclass(frozen=True)
class Head:
    """How the networks' head reads the low level: which pairs it reads unsigned, and which rows' turns it carries onto its output."""

    parity_odd: bool
    sign_carrier: bool

    def carried_rows(self, t: dict) -> np.ndarray:
        """(K,) 1 where a turned row is allowed: the sign rows under the carrier (their pairs take F_low,pq's sign), the odd rows
        otherwise — under parity_odd their sine carries the sign; a head that reads F_pq signed shows an odd row's turn in its signed
        inputs where they do not vanish, so only an even row's turn is counted for it, as before the carrier."""
        if self.sign_carrier:
            return sign_rows(t).numpy().astype(float)
        return t["podd"].numpy().astype(float)


def shared_head(models: list) -> Head:
    """The one head of these networks; networks whose heads read the low level apart are refused."""
    heads = {Head(bool(m.parity_odd), bool(m.sign_carrier)) for m in models}
    if len(heads) != 1:
        raise ValueError(f"the carried networks' heads read the low level in {len(heads)} ways; the gate judges one head")
    return heads.pop()


def checked_models(kind: str, named: tuple[Path, ...]) -> tuple[Path, ...]:
    """The checkpoints judged for one kind: those named, each refused unless it exists and was trained as that kind, or else the carried
    version's (a version is judged before it is carried, TASKS 349)."""
    if not named:
        return P.carried_models(kind)
    missing = [str(p) for p in named if not p.is_file()]
    if missing:
        raise SystemExit(f"no checkpoint {', '.join(missing)}")
    for p in named:
        stated = P.NK.kind_of_checkpoint(P.RT.load_hybrid_model(p)[1], p.name)
        if stated != kind:
            raise SystemExit(f"{p.name} was trained as a {stated} network, named as {kind}")
    return named


class Networks:
    """The networks of each kind asked for — named ones, or else the carried ones — loaded once."""

    def __init__(self, kinds: tuple[str, ...], named: dict[str, tuple[Path, ...]] | None = None) -> None:
        models = {k: checked_models(k, (named or {}).get(k, ())) for k in kinds}
        self.by_kind = {k: P.load_networks(paths) for k, paths in models.items()}
        self.names = {k: [str(p) for p in paths] for k, paths in models.items()}
        self.head = shared_head([m for nets in self.by_kind.values() for m, _cfg in nets])

    def corrections(self, d: Path) -> dict:
        return {k: P.seed_corrections(nets, d) for k, nets in self.by_kind.items()}

    @property
    def symmetrize(self) -> bool:
        """Whether the networks read symmetrized molecules (TASKS 388); networks of both kinds are refused."""
        kinds = {cfg.symmetrize for nets in self.by_kind.values() for _m, cfg in nets}
        if len(kinds) != 1:
            raise ValueError("the networks read molecules two ways (symmetrized and as they are); the gate compares one")
        return kinds.pop()

    def tensors(self, d: Path) -> dict:
        """One kind's first seed's input tensors (every carried seed of a version shares its tensor settings; checked at load)."""
        settings = {repr(cfg) for nets in self.by_kind.values() for _m, cfg in nets}
        if len(settings) != 1:
            raise ValueError(f"the carried networks build their inputs in {len(settings)} ways; the gate compares one")
        _model, cfg = next(iter(self.by_kind.values()))[0]
        return head_inputs(d, cfg, self.head)


def head_inputs(d: Path, cfg: object, head: Head) -> dict:
    """The input tensors of one folder under tensor settings `cfg` (a TensorSettings or a TrainConfig), with the low-level triple as `head`
    reads it and the rows whose turn it carries."""
    t = P.RI.input_tensors_of(d, cfg)
    x_low = head_low_inputs(t, head.parity_odd, head.sign_carrier)
    return {**numpy_of(t), "x_low": x_low.numpy().astype(float), "carried": head.carried_rows(t), "sign_carrier": head.sign_carrier}


def molecule_as_judged(src: Path, symmetrize: bool, tmp: Path) -> Path:
    """The folder a check presents: `src`, or under networks that read symmetrized molecules (TASKS 388) its symmetric copy in `tmp` —
    the molecule those networks read, whose presentations stay exactly symmetric (geometry.json keeps the mark)."""
    if not symmetrize:
        return src
    MS.symmetrized_folder(src, tmp / src.name)
    return tmp / src.name


def image_tolerance(symmetrized: bool) -> float:
    """The tolerance `judging_images` found its images at, for the record."""
    return MS.SYMMETRIZE_TOL_BOHR if symmetrized else IMAGE_TOL_BOHR


def judging_images(symbols: list[str], coords: np.ndarray, symmetrized: bool) -> list[tuple[np.ndarray, np.ndarray]]:
    """The symmetries a presentation's inputs may be an image under: those of the stored geometry, or for a symmetrized molecule every
    map of its group but the identity (both maps of a planar one, the plane's reflection alone included), which carry it onto itself
    exactly."""
    if not symmetrized:
        return symmetry_images(symbols, coords)
    _y, maps = MS.symmetrized_geometry(symbols, coords)
    n = len(symbols)
    return [(s, R) for s, R in maps if not (np.array_equal(s, np.arange(n)) and np.allclose(R, np.eye(3), atol=MS.EXACT_BOHR))]


def check_molecule(mol_id: str, nets: Networks, counts: PresentationCounts, rng: np.random.Generator) -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        return judged_molecule(mol_id, molecule_as_judged(P.CORPUS / mol_id, nets.symmetrize, Path(tmp)), nets, counts, rng)


def judged_molecule(mol_id: str, src: Path, nets: Networks, counts: PresentationCounts, rng: np.random.Generator) -> dict:
    g = json.loads((src / "geometry.json").read_text(encoding="utf-8"))
    symbols, coords = list(g["symbols"]), np.asarray(g["coords_bohr"], float)
    masses = np.asarray(g["masses_amu"], float)
    with np.load(src / P.RI.LOW_HESSIAN) as z:
        H_low = np.asarray(z["H_projected"], float)
    ref_t = nets.tensors(src)
    ref_dH = nets.corrections(src)
    ref_bands = {k: {"seeds": [bands(H_low, masses, d) for d in v], "mean": bands(H_low, masses, np.mean(v, axis=0))} for k, v in ref_dH.items()}
    images = judging_images(symbols, coords, nets.symmetrize)
    rows = []
    for pres in presentations(symbols, coords, counts, rng):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp) / "presented"
            write_presented(src, d, pres)
            verdict, inputs, image = judged_inputs(ref_t, nets.tensors(d), pres, images)
            out = band_gaps(ref_bands, H_low, masses, nets.corrections(d), pres)
        passed = verdict != "differs" and all(v["seed_max_cm"] <= BAND_TOL_CM and v["seed_mean_cm"] <= BAND_TOL_CM for v in out.values())
        rows.append({"kind": pres.kind, "perm": pres.perm.tolist(), "det": round(float(np.linalg.det(pres.M))), "input_verdict": verdict,
                     "image": image, "inputs": inputs, "bands": out, "passed": passed})
    return {"id": mol_id, "name": MOLECULES.get(mol_id, ""), "atoms": len(symbols), "symmetries": len(images) + 1,
            "passed": all(r["passed"] for r in rows), "presentations": rows}


def summary_rows(record: dict) -> list[str]:
    """One table line per molecule and kind of presentation: passed/total, the largest printed band change and the first failing input."""
    lines = ["| molecule | presentation | passed | printed band, release seed mean (cm⁻¹) | largest per seed, any kind | inputs that differ |",
             "|---|---|---|---|---|---|"]
    for m in record["molecules"]:
        for kind in ("rotation", "mirror", "listing", "tie"):
            rows = [r for r in m["presentations"] if r["kind"] == kind]
            if not rows:
                continue
            mean = max(r["bands"].get(P.NK.RELEASE, {}).get("seed_mean_cm", float("nan")) for r in rows)
            seed = max(v["seed_max_cm"] for r in rows for v in r["bands"].values())
            bad = sorted({k for r in rows if r["input_verdict"] == "differs" for k in failing_inputs(r["inputs"])})
            images = sum(r["input_verdict"] == "image" for r in rows)
            passed = f"{sum(r['passed'] for r in rows)}/{len(rows)}" + (f" ({images} as image)" if images else "")
            lines.append(f"| {m['name']} ({m['id']}) | {kind} | {passed} | {mean:.3f} | {seed:.3f} | {', '.join(bad) or '—'} |")
    return lines


def write_atomic(path: Path, text: str) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(path)


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--molecules", nargs="+", default=list(MOLECULES))
    ap.add_argument("--rotations", type=int, default=8)
    ap.add_argument("--listings", type=int, default=12)
    ap.add_argument("--ties", type=int, default=4)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--kinds", nargs="+", choices=(P.NK.RELEASE, P.NK.MEASUREMENT), default=[P.NK.RELEASE, P.NK.MEASUREMENT])
    ap.add_argument("--measurement-models", nargs="+", type=Path, default=[], help="judge these instead of the carried measurement networks")
    ap.add_argument("--release-models", nargs="+", type=Path, default=[], help="judge these instead of the carried release networks")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--table", type=Path)
    a = ap.parse_args(argv)
    if a.rotations < 1 or a.listings < 2 or a.ties < 0:
        ap.error("--rotations ≥ 1, --listings ≥ 2 (one random and one SMILES-like), --ties ≥ 0")
    named = {k for k, paths in ((P.NK.MEASUREMENT, a.measurement_models), (P.NK.RELEASE, a.release_models)) if paths}
    if named and named != set(a.kinds):
        ap.error(f"models named for {sorted(named)} and --kinds {a.kinds}: name the models of every kind judged, so one record judges one "
                 "version")
    missing = [str(p.parent) for p in (a.out, a.table) if p is not None and not p.parent.is_dir()]
    if missing:
        ap.error(f"no folder {missing} for the record")
    unknown = [m for m in a.molecules if not (P.CORPUS / m / P.RI.LOW_HESSIAN).exists()]
    if unknown:
        ap.error(f"no {P.RI.LOW_HESSIAN} in the corpus for {unknown}")
    return a


def main(argv: list[str] | None = None) -> int:
    a = parse_args(argv)
    nets = Networks(tuple(a.kinds), {P.NK.MEASUREMENT: tuple(a.measurement_models), P.NK.RELEASE: tuple(a.release_models)})
    counts = PresentationCounts(a.rotations, a.listings, a.ties)
    rng = np.random.default_rng(a.seed)
    molecules = []
    for mol_id in a.molecules:
        molecules.append(check_molecule(mol_id, nets, counts, rng))
        print(f"{mol_id} {MOLECULES.get(mol_id, '')}: {'PASS' if molecules[-1]['passed'] else 'FAIL'}", flush=True)
    record = {"passed": all(m["passed"] for m in molecules), "input_rtol": INPUT_RTOL, "band_tol_cm": BAND_TOL_CM,
              "image_tol_bohr": image_tolerance(nets.symmetrize),
              "counts": vars(counts), "seed": a.seed, "networks": nets.names, "molecules": molecules, "provenance": provenance()}
    write_atomic(a.out, json.dumps(record, indent=1, default=str))
    table = "\n".join(summary_rows(record)) + "\n"
    if a.table:
        write_atomic(a.table, table)
    print(table + f"gate: {'PASS' if record['passed'] else 'FAIL'}", flush=True)
    return 0 if record["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
