"""The anharmonic step of a band position, ν = ω + Δ_anh (TASKS 211; PreRegistration_2026-11-14_Printed_Band_Position.md and the two
design decisions of 16 Nov 2026 in probes/results_m1/anharmonic_design_questions_2026-11-16/REPORT.md).

Δ_anh is the registered model x2*: kernel ridge on FX — family, ω, the hydrogen share h, the out-of-plane share o and the shift of
the matched GFN2-xTB mode — at the configuration S2b's nested read chose per family. Nothing is fitted or described here a second
time: the modes are described by `s2_read.mode_description`, matched to the xtb modes by `s2_xtb_read.attach_xtb`, and the shift is
`s3_read.predictors(<config>)["x2*"](<training table>, <the molecule's modes>)`, the very call the registered read made.

The artefact (`probes/anharmonic_step_fit.py` writes it; the design note of 14 Nov, section 5) is the pooled training table of
each reading window beside each family's configuration and its measured error bar, the training molecules by canonical SMILES
with their elements, and a dozen probe rows — inputs with the shift the fit gave them. A table that names no read, no commit or
no training molecule is refused, and so is one whose probe rows this machine's code does not reproduce: loading it runs the
model once, so a missing library or a changed feature shows before any force field is computed.

Three functions, none of which reads a file it was not handed:
- `load_artefact`: the artefact as a checked object;
- `bars`: each family's printed bar — the registered one, or the one a dated amendment of the registration put in its place;
- `mode_steps`: per B3LYP mode the step, or no step with its reason (the label-free rule of 16 Nov: a large-amplitude mode, a mode
  without an xtb partner, a mode whose xtb partner is outside VPT2's domain; and a mode in a family and range nothing was measured in),
  the family's bar — the rms of the step against its VPT2 label, not an error of a position — and whether that bar was measured
  for this kind of mode (family 'other' with o ≥ 0.8: it was not, and such a step carries none);
- `agree_on_family`: a step is withheld where a second family rule (the certificate's) names another family for the mode;
- `carry_to_bands`: the steps carried to the corrected bands by mode overlap, never by rank; a band whose partner — one B3LYP
  mode, or the near-degenerate set of them it lies in — overlaps below 0.5 gets no step.

Both matches, B3LYP mode to xtb mode and corrected band to B3LYP mode, are `s2_xtb_read.match_sets` (TASKS 255): one mode to one
mode where that overlap holds, and otherwise near-degenerate set to set, so that a degenerate pair is not refused for its basis.
"""
from __future__ import annotations

import json
import math
import os
import sys
from dataclasses import asdict, dataclass
from typing import Any

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "src"))
from s1_anharmonic_level import harmonic_modes  # noqa: E402
from s2_read import FAMILIES, XTB_KEY, in_window, load_molecule, mode_description  # noqa: E402
from s2_xtb_read import MIN_OVERLAP, SET_MAX_MODES, SET_MIN_OVERLAP, X2_GRID, SetMatch, attach_xtb, match_sets  # noqa: E402
from s3_read import predictors  # noqa: E402

from dpir.qff import MASS, harmonic  # noqa: E402

FORMAT = 3
MODEL = "x2*"
ARTEFACT = os.path.join(HERE, "anharmonic_step", "x2star_v3.json")
SUPERSEDED = {2: "its training table was built with the one-to-one match to the xtb field, which this code no longer uses "
                 "(TASKS 255: a degenerate pair was refused for its basis); refit with probes/anharmonic_step_fit.py"}
TABLE_KEYS = ("omega", "delta", "family", "h", "o", XTB_KEY)      # s2_read.concat's columns, in its order
REQUIRED = ("commit", "registration", "decisions", "scope", "training_molecules", "windows", "molecules", "targets", "elements",
            "compositions", "probes", "bars")
PROBE_TOLERANCE_CM = 1e-6         # a probe's shift on this machine against the fit's: BLAS and scikit-learn versions move the kernel
MIN_PROBES = 10                   # ridge's solve by about 1e-10 cm⁻¹; a wrong feature, configuration or table row moves it by whole cm⁻¹
FEW_MOLECULES = 5                 # a composition the training table holds fewer molecules of than this is named on the certificate
NOT_MEASURED_FAMILY = "other"     # decision 2 of 16 Nov: every mode a B3LYP label marked lies in this family with o ≥ 0.83, and only
NOT_MEASURED_O = 0.8              # two of the six are caught without the label; such a band keeps its step and loses its bar's claim
AMENDMENTS = "bar_amendments"     # a list in every artefact, empty where every printed bar is the registered one
AMENDMENT_KEYS = ("family", "registered_cm", "printed_cm", "molecules", "modes", "basis", "larger_on", "record",
                  "registration")

LARGE_AMPLITUDE = "large-amplitude"
NO_XTB_PARTNER = "no-xtb-partner"
XTB_PARTNER_MARKED = "xtb-partner-marked"
UNMEASURED = "unmeasured"
MIXED_BAND = "mixed-band"
MIXED_SET = "set-of-two-families"
FAMILY_MISMATCH = "family-mismatch"
SET_TEXT = f"a near-degenerate set of at most {SET_MAX_MODES} of them that holds {SET_MIN_OVERLAP} of it"
MODE_REASONS = (LARGE_AMPLITUDE, NO_XTB_PARTNER, XTB_PARTNER_MARKED)     # the label-free rule, in the order it is asked
REASON_TEXT = {
    LARGE_AMPLITUDE: "a large-amplitude mode (half or more of its hydrogen motion on an sp-carbon, N–H or O–H hydrogen): the model "
                     "was not trained on such modes",
    NO_XTB_PARTNER: f"no GFN2-xTB mode matches this B3LYP mode (overlap below {MIN_OVERLAP}) and neither does {SET_TEXT}, "
                    "so the model has no input for it",
    XTB_PARTNER_MARKED: "the matched GFN2-xTB mode is outside perturbation theory's domain, so its shift is not a number the "
                        "theory can state",
    UNMEASURED: "no model was measured for this family in this range",
    MIXED_BAND: f"the corrected band mixes B3LYP modes (its partner overlaps below {MIN_OVERLAP}, and it has no partner in "
                f"{SET_TEXT}), so no mode's step is its own",
    MIXED_SET: "the corrected band lies in a near-degenerate set of B3LYP modes of different families, so no family's step and "
               "bar are its own",
    FAMILY_MISMATCH: "the step's family rule and the certificate's name different families for this mode, so no family's model is its own",
}
NOT_MEASURED_TEXT = (f"the step's error is not measured for this kind of mode (family '{NOT_MEASURED_FAMILY}' with an out-of-plane "
                     f"share of {NOT_MEASURED_O} or more)")


@dataclass(frozen=True)
class FamilyModel:
    """One family's model in one window: S2b's configuration, the registered bar (the rms of the step against the targets' VPT2
    labels, read with the one-to-one match; what is printed is `bars`, which an amendment may replace), that read reproduced,
    the same rms with this artefact's table (the set-wise match,
    TASKS 255: the model that runs) and that rms on each target molecule; and how many rows the set-wise match added to the table."""
    config: str
    bar_cm: float
    bar_one_to_one_cm: float
    bar_refit_cm: float
    n_training_modes: int
    n_training_modes_one_to_one: int
    n_target_rows: int
    per_target_rms_cm: dict[str, float]


@dataclass(frozen=True)
class WindowModel:
    """A reading window's training table (the window modes of every training molecule) and its families' models."""
    name: str
    bounds: tuple[float, float]
    families: dict[str, FamilyModel]
    table: dict[str, np.ndarray]


@dataclass(frozen=True)
class Artefact:
    """The checked artefact: its windows, and the record's header (the reads, the commit, the training molecules)."""
    windows: tuple[WindowModel, ...]
    header: dict[str, Any]


@dataclass(frozen=True)
class Modes:
    """A molecule's harmonic modes as the training path has them (`dpir.qff.harmonic`): ω in cm⁻¹ ascending, mass-weighted q (3N × M)."""
    symbols: tuple[str, ...]
    coords_bohr: np.ndarray
    omega: np.ndarray
    q: np.ndarray

    @classmethod
    def from_hessian(cls, hessian: np.ndarray, symbols: list[str], coords_bohr: np.ndarray) -> Modes:
        """The modes of a Cartesian Hessian (hartree/bohr²) at its geometry; raises where that is not a minimum with 3N−6 modes."""
        coords = np.asarray(coords_bohr, float).reshape(-1, 3)
        h = harmonic(np.asarray(hessian, float), list(symbols), coords)
        return cls(tuple(symbols), coords, np.asarray(h.omega_cm), np.asarray(h.q))

    @classmethod
    def from_ref(cls, ref_json: str) -> Modes:
        """The modes of a stored reference record (a force field's ref.json), by the reads' own `harmonic_modes`."""
        with open(ref_json, encoding="utf-8") as fh:
            mol = json.load(fh)["molecule"]
        omega, q = harmonic_modes(ref_json)
        return cls(tuple(mol["symbols"]), np.array(mol["geometry"], float).reshape(-1, 3), omega, q)


@dataclass(frozen=True)
class XtbField:
    """A molecule's GFN2-xTB force field as the step reads it: each xtb mode's GVPT2 shift, its VPT2-domain mark, and the modes."""
    delta: np.ndarray
    marked: np.ndarray
    q: np.ndarray

    @classmethod
    def from_folder(cls, x_dir: str, label_file: str) -> XtbField:
        """An X setting folder (ref.json, qff_report.npz) with its probes/gvpt2_labels.py file, through `s2_read.load_molecule`."""
        rec, why = load_molecule(x_dir, label_file)
        if rec is None:
            raise ValueError(f"{x_dir}: {why}")
        if not rec["vpt2_checked"]:
            raise ValueError(f"{label_file}: the label predates the VPT2-domain check; relabel with probes/gvpt2_labels.py")
        return cls(np.asarray(rec["delta"], float), np.asarray(rec["vpt2_marked"], bool), harmonic_modes(os.path.join(x_dir, "ref.json"))[1])


@dataclass(frozen=True)
class ModeStep:
    """One B3LYP mode's step: Δ_anh with the family's bar, or None with the reason. Where `error_not_measured` is set the family's
    bar is not this mode's, and `bar_cm` is None: a number that was not measured is not carried."""
    mode: int
    omega_cm: float
    family: str
    h: float
    o: float
    xtb_overlap: float
    delta_anh_cm: float | None
    reason: str | None
    bar_cm: float | None
    error_not_measured: bool
    window: str | None

    def as_record(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class BandStep:
    """A corrected band's step: its B3LYP partner (None below the overlap line), the overlap the match was read on, and what the
    partner carries — or, for a band matched as a set, what its near-degenerate set of B3LYP modes carries."""
    mode: int | None
    overlap: float
    delta_anh_cm: float | None
    reason: str | None
    bar_cm: float | None
    error_not_measured: bool
    set_wise: bool

    def as_record(self) -> dict[str, Any]:
        return asdict(self)


def _window(name: str, raw: dict[str, Any]) -> WindowModel:
    """One window of the artefact's record, checked: equal-length columns, known configurations, every modelled family in the table."""
    table = {k: np.asarray(raw["table"][k], str if k == "family" else float) for k in TABLE_KEYS}
    if len({len(v) for v in table.values()}) != 1 or not len(table["omega"]):
        raise ValueError(f"window {name}: the training table's columns are empty or differ in length")
    lo, hi = raw["window"]
    families = {fa: FamilyModel(**m) for fa, m in raw["families"].items()}
    known = {c.name for c in X2_GRID}
    for fa, m in families.items():
        if fa not in FAMILIES or m.config not in known:
            raise ValueError(f"window {name}: family {fa!r} with configuration {m.config!r} is not one of the read's")
        if int((table["family"] == fa).sum()) != m.n_training_modes or not m.n_training_modes:
            raise ValueError(f"window {name}: the table holds {int((table['family'] == fa).sum())} {fa} modes, the record says "
                             f"{m.n_training_modes}")
    return WindowModel(name, (float(lo), math.inf if hi is None else float(hi)), families, table)


def load_artefact(path: str = ARTEFACT) -> Artefact:
    """The artefact as a checked object. Refused: another format or model, a header that does not name the reads, the commit and the
    training molecules it came from, and two windows that hold the same family (a mode would have two steps)."""
    with open(path, encoding="utf-8") as fh:
        raw = json.load(fh)
    if raw.get("format") in SUPERSEDED:
        raise ValueError(f"{path}: format {raw['format']} is superseded — {SUPERSEDED[raw['format']]}")
    if raw.get("format") != FORMAT or raw.get("model") != MODEL:
        raise ValueError(f"{path}: format {raw.get('format')!r}, model {raw.get('model')!r}; this code reads format {FORMAT} of {MODEL}")
    missing = [k for k in REQUIRED if not raw.get(k)]
    untraced = [n for n, w in raw.get("windows", {}).items() if not all(w.get(k) for k in ("s2b_read", "s3_read", "route_rule"))]
    if missing or untraced:
        raise ValueError(f"{path}: cannot be traced to a read — missing {missing}, windows without their reads {untraced}")
    windows = tuple(_window(n, w) for n, w in raw["windows"].items())
    seen = [fa for w in windows for fa in w.families]
    if len(set(seen)) != len(seen):
        raise ValueError(f"{path}: a family has a model in two windows: {sorted(seen)}")
    check_probes(path, windows, raw["probes"])
    check_amendments(path, windows, raw)
    return Artefact(windows, {k: v for k, v in raw.items() if k != "windows"}
                    | {"window_sources": {n: {k: v for k, v in w.items() if k != "table"} for n, w in raw["windows"].items()}})


def check_probes(path: str, windows: tuple[WindowModel, ...], probes: list[dict[str, Any]]) -> None:
    """The artefact's probe rows through this machine's model: each stored shift reproduced to PROBE_TOLERANCE_CM, or the
    artefact is refused. This is the equivalence with the fit that holds where the force fields are absent, and it is the first
    prediction of a run: it imports the model's library before anything is computed."""
    by_name = {w.name: w for w in windows}
    covered = {(p["window"], p["family"]) for p in probes}
    modelled = {(w.name, fa) for w in windows for fa in w.families}
    if len(probes) < MIN_PROBES or covered != modelled:
        raise ValueError(f"{path}: {len(probes)} probe rows over {sorted(covered)}; at least {MIN_PROBES}, over every modelled family")
    for p in probes:
        window = by_name[p["window"]]
        row = {k: np.array([p[k]], str if k == "family" else float) for k in TABLE_KEYS}
        got = float(predictors(window.families[p["family"]].config)[MODEL](window.table, row)[0])
        if not abs(got - p["shift_cm"]) <= PROBE_TOLERANCE_CM:
            raise ValueError(f"{path}: the probe at {p['omega']:.1f} cm⁻¹ ({p['family']}) gives {got:.6f} cm⁻¹ here against the fit's "
                             f"{p['shift_cm']:.6f}: this code or its libraries are not the fit's")


def check_amendments(path: str, windows: tuple[WindowModel, ...], raw: dict[str, Any]) -> None:
    """The bars a dated amendment of the registration prints in place of the registered ones (TASKS 211, amendment 2). Refused:
    no list, an entry without its fields, a family that is not modelled or is named twice, a registered bar that is not the
    family's, a bar that is not a positive number, and a molecule named as faring worse on which the step did not fare worse.
    That the printed number is its record's is a test (`tests/test_anharmonic_step.py`): the record is a read's output, not
    something every machine that runs the step holds."""
    amendments = raw.get(AMENDMENTS)
    if not isinstance(amendments, list):
        raise ValueError(f"{path}: no list {AMENDMENTS!r}; an artefact whose printed bars are all registered states an empty one")
    models = {fa: m for w in windows for fa, m in w.families.items()}
    named = [a.get("family") for a in amendments]
    if len(set(named)) != len(named) or not set(named) <= set(models):
        raise ValueError(f"{path}: amendments name {named}; each must name one modelled family ({sorted(models)}) once")
    for a in amendments:
        missing = [k for k in AMENDMENT_KEYS if k not in a]
        if missing:
            raise ValueError(f"{path}: the {a['family']} amendment lacks {missing}")
        if a["registered_cm"] != models[a["family"]].bar_cm:
            raise ValueError(f"{path}: the {a['family']} amendment replaces {a['registered_cm']}, the registered bar is "
                             f"{models[a['family']].bar_cm}")
        if not (isinstance(a["printed_cm"], float) and a["printed_cm"] > 0):
            raise ValueError(f"{path}: the {a['family']} amendment prints {a['printed_cm']!r}, not a positive number")
        if not a["larger_on"]["rms_cm"] > a["printed_cm"]:
            raise ValueError(f"{path}: the {a['family']} amendment says the error can be larger on {a['larger_on']['molecule']}, "
                             f"whose rms {a['larger_on']['rms_cm']} is not larger than {a['printed_cm']}")


def elements(artefact: Artefact) -> frozenset[str]:
    """The elements of the training table's molecules: the model has seen no other."""
    return frozenset(artefact.header["elements"])


def composition(artefact: Artefact, symbols: list[str]) -> dict[str, Any]:
    """How many training molecules are made of exactly the elements of `symbols`, and whether that is few (FEW_MOLECULES)."""
    key = ",".join(sorted(set(symbols)))
    n = int(artefact.header["compositions"].get(key, 0))
    return {"elements": key, "training_molecules": n, "of": len(artefact.header["training_molecules"]), "few": n < FEW_MOLECULES,
            "targets": artefact.header["target_composition"]}


def seen(artefact: Artefact, canonical_smiles: str | None) -> dict[str, Any]:
    """Whether the model has seen a molecule (RDKit's canonical SMILES, as the fit stored them): in its training table, one of the
    targets its bars were measured on, or neither. Without a SMILES nothing can be said, and that is what is said."""
    if canonical_smiles is None:
        return {"role": "unknown", "id": None}
    for role, key in (("training", "molecules"), ("target", "targets")):
        for i, smiles in artefact.header[key].items():
            if smiles == canonical_smiles:
                return {"role": role, "id": i}
    return {"role": "unseen", "id": None}


def agree_on_family(steps: list[ModeStep], families: list[str]) -> list[ModeStep]:
    """The steps with every mode withheld whose family a second rule names differently (the certificate's
    `learning_curve_layerA.molecule_features` against the step's `e8_cc_locality.families`: two implementations of one rule)."""
    if len(families) != len(steps):
        raise ValueError(f"{len(families)} families for {len(steps)} steps")
    return [s if s.family == f or s.reason is not None else
            ModeStep(s.mode, s.omega_cm, s.family, s.h, s.o, s.xtb_overlap, None, FAMILY_MISMATCH, None, False, s.window)
            for s, f in zip(steps, families, strict=True)]


def registered_bars(artefact: Artefact) -> dict[str, float]:
    """Each modelled family's registered bar in cm⁻¹ — the step's rms on the two targets — whether or not it is printed."""
    return {fa: m.bar_cm for w in artefact.windows for fa, m in w.families.items()}


def registered_bars_of(artefact_record: dict[str, Any]) -> dict[str, float]:
    """The registered bars of a result's artefact record (`m08.anharmonic.artefact_record`): its printed bars with each amended
    one put back — what a read or a check registered against the targets' bars judges with. A record written before
    amendment 2 of the registration (17 Dec 2026) printed the registered bars and names no amendment."""
    printed, amendments = dict(artefact_record["bars_cm"]), artefact_record.get(AMENDMENTS, [])
    stray = [a["family"] for a in amendments if printed.get(a["family"]) != a["printed_cm"]]
    if stray:
        raise ValueError(f"the record's printed bars {printed} are not its amendments' for {stray}: a record not written by one artefact")
    return printed | {a["family"]: a["registered_cm"] for a in amendments}


def bars(artefact: Artefact) -> dict[str, float]:
    """Each modelled family's error bar in cm⁻¹ as the certificate prints it: the registered bar, or the amended one."""
    amended = {a["family"]: a["printed_cm"] for a in artefact.header[AMENDMENTS]}
    return {fa: amended.get(fa, bar) for fa, bar in registered_bars(artefact).items()}


def describe(modes: Modes, xtb: XtbField) -> dict[str, np.ndarray]:
    """The molecule's B3LYP modes as a read's record with their xtb partners (`attach_xtb`). The molecule has no B3LYP label, so no
    mode carries a mark of its own: the mark is its xtb partner's."""
    n = len(modes.omega)
    masses = np.array([MASS[s] for s in modes.symbols])
    rec = {"omega": modes.omega, "delta": np.zeros(n), **mode_description(modes.omega, modes.q, list(modes.symbols), modes.coords_bohr, masses),
           "vpt2_marked": np.zeros(n, bool), "vpt2_checked": True}
    return attach_xtb(rec, {"delta": xtb.delta, "vpt2_marked": xtb.marked, "vpt2_checked": True}, modes.q, xtb.q)


def predict_window(rec: dict[str, np.ndarray], usable: np.ndarray, window: WindowModel,
                   printed: dict[str, float]) -> tuple[np.ndarray, np.ndarray]:
    """x2*'s shift for the usable modes of one window (nan elsewhere), each family at its own configuration, and each mode's
    printed bar (`printed`, from `bars`)."""
    delta, bar = np.full(len(usable), np.nan), np.full(len(usable), np.nan)
    at = np.flatnonzero(usable & in_window(rec["omega"], window.bounds))
    if not len(at):
        return delta, bar
    test = {k: rec[k][at] for k in TABLE_KEYS}
    for fa, model in window.families.items():
        sel = test["family"] == fa
        if sel.any():
            delta[at[sel]] = np.asarray(predictors(model.config)[MODEL](window.table, test), float)[sel]
            bar[at[sel]] = printed[fa]
    return delta, bar


def mode_steps(modes: Modes, xtb: XtbField, artefact: Artefact) -> list[ModeStep]:
    """Per B3LYP mode, in the modes' order: the step with its family's bar, or no step with the reason."""
    rec = describe(modes, xtb)
    n = len(modes.omega)
    reason = np.full(n, None, object)
    for code, flag in zip(MODE_REASONS, (rec["large_amplitude"], rec["no_xtb"], rec["vpt2_marked"]), strict=True):
        reason[(reason == None) & flag] = code  # noqa: E711  an object array is compared element by element
    usable = reason == None  # noqa: E711
    delta, bar, name = np.full(n, np.nan), np.full(n, np.nan), np.full(n, None, object)
    printed = bars(artefact)
    for w in artefact.windows:
        d, b = predict_window(rec, usable, w, printed)
        got = np.isfinite(d)
        delta[got], bar[got], name[got] = d[got], b[got], w.name
    reason[usable & ~np.isfinite(delta)] = UNMEASURED
    out = []
    for i in range(n):
        stepped = reason[i] is None
        flagged = bool(stepped and rec["family"][i] == NOT_MEASURED_FAMILY and rec["o"][i] >= NOT_MEASURED_O)
        out.append(ModeStep(mode=i, omega_cm=float(rec["omega"][i]), family=str(rec["family"][i]), h=float(rec["h"][i]),
                            o=float(rec["o"][i]), xtb_overlap=float(rec["xtb_overlap"][i]),
                            delta_anh_cm=float(delta[i]) if stepped else None, reason=reason[i],
                            bar_cm=float(bar[i]) if stepped and not flagged else None, error_not_measured=flagged, window=name[i]))
    return out


def _set_band(match: SetMatch, k: int, steps: list[ModeStep]) -> BandStep:
    """The step of a band matched as a set: the overlap-weighted mean of its B3LYP modes' steps. One member without a step, at
    whatever weight, leaves the band without one (the heaviest such member's reason): what that member would have carried is
    not known, so no share of it is small. Members of different families leave it without one too (MIXED_SET): the band is
    printed with one family and one bar. One member whose error was not measured takes the bar's claim from the band."""
    members = [(float(match.weights[k, j]), steps[int(j)]) for j in np.flatnonzero(match.weights[k])]
    without = sorted(((w, s) for w, s in members if s.reason is not None), key=lambda m: -m[0])
    partner, overlap = int(match.partner[k]), float(match.overlap[k])
    if without:
        return BandStep(partner, overlap, None, without[0][1].reason, None, False, True)
    if len({s.family for _, s in members}) != 1:
        return BandStep(partner, overlap, None, MIXED_SET, None, False, True)
    delta = sum(w * s.delta_anh_cm for w, s in members) / sum(w for w, _ in members)
    flagged = any(s.error_not_measured for _, s in members)
    return BandStep(partner, overlap, float(delta), None, None if flagged else members[0][1].bar_cm, flagged, True)


def carry_to_bands(omega_bands: np.ndarray, q_bands: np.ndarray, q_modes: np.ndarray, steps: list[ModeStep],
                   min_overlap: float = MIN_OVERLAP) -> list[BandStep]:
    """Each corrected band's step, by `s2_xtb_read.match_sets` (the match the training uses), whatever the modes' ranks: that of
    the B3LYP mode the one-to-one assignment of largest total squared overlap gives it, and for a band that mode overlaps below
    `min_overlap`, that of its near-degenerate set of B3LYP modes (`_set_band`). A band neither matches is no B3LYP mode's and
    gets no step. `omega_bands` are the bands' harmonic positions, in the order of q_bands' columns."""
    if len(steps) != q_modes.shape[1]:
        raise ValueError(f"{len(steps)} steps for {q_modes.shape[1]} B3LYP modes")
    match = match_sets(omega_bands, q_bands, q_modes, min_overlap)
    out = []
    for k, partner in enumerate(match.partner):
        if partner < 0:
            out.append(BandStep(None, float(match.overlap[k]), None, MIXED_BAND, None, False, False))
        elif match.set_wise[k]:
            out.append(_set_band(match, k, steps))
        else:
            s = steps[int(partner)]
            out.append(BandStep(int(partner), float(match.overlap[k]), s.delta_anh_cm, s.reason, s.bar_cm, s.error_not_measured, False))
    return out
