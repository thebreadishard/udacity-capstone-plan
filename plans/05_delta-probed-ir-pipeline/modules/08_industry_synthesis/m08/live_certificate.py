"""The certificate of a live pipeline result (`m08/pipeline.py`; build step 4 of TASKS 146): the network's spectrum band by band — each
band at its best estimate, the anharmonic position ν where the pipeline's step 6 gave one and the harmonic ω beside it, with the
sentence that says which it is and that ν carries no licence (`m08/positions.py`, TASKS 211) — with the
seeds' spread, the measured error of the network version that ran — per mode family and hold-out, the error of what the pipeline
delivers from its product-error record (the licence's quantity) and the first-order read-outs of its evaluation records, each under
its name and set against the registered target — the B3LYP level and the scaled-B3LYP baseline beside it, the laboratory tolerance of each band's region,
the run's hours and the provenance. Every number names its source. `certify.py` certifies the corpus's recorded molecules from the website
export; this module certifies a molecule the pipeline computed, from the files in its result folder alone (no network is re-run).
A band's licence follows the molecule's own spread (`m08/own_spread.py`, aromir's rule at bb8eb62): how far its position lay from the
printed one when the networks corrected the molecule again turned, mirrored and listed in other atom orders — measured by the pipeline
beside the correction (`own_spread.json`) and read here; the certificate keeps every presentation tried.
Written beside the result as certificate.json and certificate.md.

    python -m m08.live_certificate <pipeline result folder>
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from dataclasses import dataclass
from pathlib import Path, PureWindowsPath

import numpy as np

from . import accuracy as A
from . import domain as DOMAIN
from . import own_spread as OS
from . import paths
from . import pipeline as P
from . import positions as POS
from . import prices
from . import seen as S
from .catalog import FAMILY_SOURCE, Catalog
from .catalog import family as lab_region
from .certify import commit_hash
from .licence import OWN_SPREAD_CONDITION, caveat_sentence
from .licence import state as licence_state
from .spectrum import cheap_apt, vib_min_cm

# isort: split
# module 05's code and probes/, on the path through m08.pipeline
import rungC_intensities as RINT
from anharmonic_step import NOT_MEASURED_TEXT, REASON_TEXT
from learning_curve_layerA import molecule_features, normal_modes
from promotion_read import QUANTITIES

STICK_TOL_CM = 0.051                   # the record rounds positions to 0.1 cm⁻¹
SAME_MODE_CM = 1e-6                    # two diagonalisations of one Hessian

# aromir's certificate.py at bb8eb62, word for word: a band's licence note where its own spread was not measured, and what stays true
UNCHECKED = "how far this band moves when the molecule is turned, mirrored or listed in another order could not be measured"
FLAT_COORDINATE = "a flat coordinate: its low-level mode is imaginary, so this is no band position"
IMAGINARY = "imaginary position"
IMAGINARY_FOR_A_SEED = "imaginary for at least one seed"
STILL_PRINTED = "the corrected positions are still printed"
UNMEASURED = ("how far this molecule's bands move when it is turned, mirrored or listed in another order could not be measured "
              "({refusal}), so no band is licensed; " + STILL_PRINTED)
"""aromir's sentence for a molecule whose own spread could not be measured, as the licence block's reason: `_sentence` gives it its
capital and its full stop."""


@dataclass(frozen=True)
class Result:
    """A pipeline result folder's record and arrays: the B3LYP Hessian and APT, and the network's ΔH (seed mean and each seed's)."""
    folder: Path
    record: dict
    symbols: tuple[str, ...]
    coords_bohr: np.ndarray
    masses: np.ndarray
    H_low: np.ndarray
    apt: np.ndarray
    dH: np.ndarray
    models: tuple[str, ...]


def load_result(folder: Path) -> Result:
    rec = json.loads((folder / "pipeline.json").read_text(encoding="utf-8"))
    geometry = json.loads((folder / "geometry.json").read_text(encoding="utf-8"))
    masses = np.asarray(geometry["masses_amu"], float)
    apt_file = cheap_apt(folder)
    if apt_file is None:
        raise RuntimeError(f"{folder}: no passed B3LYP APT")
    with np.load(folder / P.RI.LOW_HESSIAN) as z:
        H_low = z["H_projected"]
    with np.load(apt_file) as z:
        apt = np.asarray(z["apt"], float)
    with np.load(folder / P.CORRECTION) as z:
        dH, models = z["dH"], tuple(str(m) for m in z["models"])
    # the recorded paths are the laptop's (Windows); PureWindowsPath splits on both separators, so the names read alike on Linux (CI)
    if models != tuple(PureWindowsPath(m["path"]).name for m in rec["admission"]["models"]):
        raise RuntimeError(f"{folder}: {P.CORRECTION} names other models than pipeline.json")
    return Result(folder, rec, tuple(geometry["symbols"]), np.asarray(geometry["coords_bohr"], float), masses, H_low, apt, dH, models)


def rule_modes(r: Result, w_low: np.ndarray) -> tuple[np.ndarray, np.ndarray, list[str], np.ndarray]:
    """The B3LYP vibrational modes of the rule the network's error is measured in (`normal_modes`: all but the six of smallest |ω|) —
    positions, mass-weighted shapes, each one's family (`molecule_features`, which also reads the folder's geometry) — and which of them the
    spectrum lists (above the line of `mode_intensities`); those must be the spectrum's modes `w_low`."""
    _, w_rule, V_rule, _ = normal_modes(r.H_low, r.masses)
    feats = molecule_features(r.folder, lo=r.H_low, hi=r.H_low)
    if np.abs(np.asarray(feats["freq"]) - w_rule).max() > 1e-6:
        raise RuntimeError(f"{r.folder.name}: the family rule's modes are not its normal modes")
    above = np.abs(w_rule) > vib_min_cm()
    if above.sum() != len(w_low) or np.abs(w_rule[above] - w_low).max() > 1e-6:
        raise RuntimeError(f"{r.folder.name}: the family rule's modes above the line are not the spectrum's")
    return w_rule, V_rule, list(feats["family"]), above


def mode_families(r: Result, w_low: np.ndarray) -> list[str]:
    """The family of each listed B3LYP mode `w_low` by the rule the network's error is measured in."""
    _, _, families, above = rule_modes(r, w_low)
    return [f for f, a in zip(families, above, strict=True) if a]


def moved_note(spread_cm: float | None, change: str, line: float) -> str:
    """Say that a band's own spread, unrounded, is beyond the licence line; "" when it is not (aromir's `_moved_note`, word for word)."""
    if spread_cm is None or spread_cm <= line:
        return ""
    return f"its position moved by {OS.stated(spread_cm, line)} cm⁻¹ under {change} of this molecule, more than the licence line"


@dataclass(frozen=True)
class BandState:
    """What a band's licence note is read from, as aromir's `certificate.Mode` holds it: the signed positions of its B3LYP partner, of
    the band itself and of its lowest seed, cm⁻¹, and its own spread, unrounded (None: not measured), with the presentation that gave it."""

    low_level_cm: float
    position_cm: float
    lowest_seed_cm: float
    spread_cm: float | None
    spread_change: str


def licence_note(band: BandState, outside_domain: str) -> str:
    """The first condition of the licence a band fails beside its family's, in aromir's order (`certificate.licence_note`): its low-level
    mode imaginary (a flat coordinate, never licensable), its own position imaginary, imaginary for a seed, its own spread not measured,
    its own spread beyond the line, the molecule outside the training domain; "" when it passes all."""
    moved = moved_note(band.spread_cm, band.spread_change, A.LICENCE_LINE_CM)
    conditions = (
        (band.low_level_cm < 0, FLAT_COORDINATE),
        (band.position_cm < 0, IMAGINARY),
        (band.lowest_seed_cm < 0, IMAGINARY_FOR_A_SEED),
        (band.spread_cm is None, UNCHECKED),
        (bool(moved), moved),
        (bool(outside_domain), outside_domain),
    )
    return next((note for failed, note in conditions if failed), "")


@dataclass(frozen=True)
class Spreads:
    """A molecule's own spread as the certificate reads it: the measurement, and its modes sorted into the bands the spectrum lists and
    the modes under the spectrum's line. `listed` holds each listed band's spread, unrounded, with the presentation that gave it, in
    the spectrum's order — (None, "") for every band where the check did not run; `unlisted` the same for the modes that are no bands."""

    measured: OS.Measurement
    listed: tuple[tuple[float | None, str], ...]
    unlisted: tuple[tuple[float, str], ...] = ()


def spreads_of(r: Result, measured: OS.Measurement) -> Spreads:
    """A result's measurement sorted into listed bands and other modes. The check measures all 3N−6 modes of H_low + ΔH
    (`own_spread.modes_of`); the spectrum lists those above the line of `mode_intensities`."""
    w_net = RINT.mode_intensities(r.H_low + r.dH, r.masses, r.apt)[0]
    if not measured.spread_cm:
        return Spreads(measured, ((None, ""),) * len(w_net))
    w_all = OS.modes_of(r.H_low + r.dH, r.masses).wavenumbers
    above = np.abs(w_all) > vib_min_cm()
    if above.sum() != len(w_net) or np.abs(w_all[above] - w_net).max() > SAME_MODE_CM:
        raise RuntimeError(f"{r.folder.name}: the modes the own spread was measured on are not the spectrum's")
    pairs = list(zip(measured.spread_cm, measured.change, strict=True))
    return Spreads(measured, tuple(pairs[k] for k in np.flatnonzero(above)), tuple(pairs[k] for k in np.flatnonzero(~above)))


def licence_words(n_licensed: int, n_bands: int) -> str:
    """How a page says the licence of a family's bands on one molecule: all, none, or how many of them."""
    if n_licensed == n_bands:
        return "licensed"
    return "not licensed" if n_licensed == 0 else f"{n_licensed} of {n_bands} licensed"


def bands(r: Result, accuracy: dict, tolerance: dict[str, dict], licensed: list[str], spread: Spreads, *,
          outside_domain: str = "") -> list[dict]:
    """One row per corrected mode, sorted by position, paired with the B3LYP mode of largest overlap among all its modes
    (`rungC_intensities.match_modes`, the evaluation's pairing): its family, the B3LYP, baseline and network positions, the height, the seeds'
    range as the record holds it, the error of its family on both hold-outs in the quantity the licence reads (`A.stated_errors`), whether
    that family is licensed — a statement about the harmonic position ω — the position the band is printed at with the anharmonic
    step's Δ_anh and bar where it has one (`POS.band`, from the record's stick), and the laboratory
    tolerance of the printed position's region. A band whose own spread (`spread`, `spreads_of`) lies beyond the licence line, unrounded,
    is not licensed and carries the reason as its `licence_note`, and so does every band where the spread could not be measured; the
    positions do not change, and each row keeps its spread as it is printed (`own_spread.stated`) with the presentation that gave it.
    A molecule outside the training sizes or
    chemistry (`outside_domain`, `domain.domain_note`; aromir's order: after the spread) is not licensed either. The B3LYP partner is sought among the
    family rule's modes (`rule_modes`), so a corrected mode whose partner lies
    under the line of `mode_intensities` (a near-free rotor the network stiffens) keeps its family; it has no baseline, which lists the B3LYP
    spectrum's bands."""
    w_low = RINT.mode_intensities(r.H_low, r.masses, r.apt)[0]
    w_rule, V_rule, families, above = rule_modes(r, w_low)
    listed = np.cumsum(above) - 1                                  # a mode's index among the listed B3LYP modes, where it is one
    w_net, k_net, L_net = RINT.mode_intensities(r.H_low + r.dH, r.masses, r.apt, return_modes=True)
    sticks = r.record["spectra"]["network"]["sticks"]
    if len(sticks) != len(w_net) or max(abs(s["omega_cm"] - w) for s, w in zip(sticks, np.sort(w_net), strict=True)) > STICK_TOL_CM:
        raise RuntimeError(f"{r.folder.name}: the recorded network spectrum is not the one H_low + ΔH gives")
    baseline = r.record["spectra"]["baseline"]["sticks"]           # in the B3LYP modes' order (ascending), as the pipeline scaled them
    if len(baseline) != len(w_low):
        raise RuntimeError(f"{r.folder.name}: the recorded baseline has {len(baseline)} bands, the B3LYP Hessian {len(w_low)}")
    rank = np.argsort(np.argsort(w_net))
    _, errors = A.stated_errors(accuracy)
    summary = POS.summary_of(r.record["spectra"])
    spreads = spread.listed
    if len(spreads) != len(w_net):
        raise RuntimeError(f"{r.folder.name}: {len(spreads)} own spreads for the spectrum's {len(w_net)} bands")
    rows = []
    for j, k in enumerate(RINT.match_modes(L_net, V_rule)):
        own, change = spreads[j]
        lowest_seed = float(sticks[rank[j]]["seed_range_cm"][0])
        note = licence_note(BandState(float(w_rule[k]), float(w_net[j]), lowest_seed, own, change), outside_domain)
        position = POS.band(sticks[rank[j]], summary, REASON_TEXT, NOT_MEASURED_TEXT)
        fam, region = families[k], lab_region(float(w_net[j]) if position["nu_cm"] is None else position["nu_cm"])
        rows.append(dict(network_cm=round(float(w_net[j]), 1), km_mol=round(float(k_net[j]), 2), seed_range_cm=sticks[rank[j]]["seed_range_cm"],
                         b3lyp_cm=round(float(w_rule[k]), 1), baseline_cm=baseline[int(listed[k])]["omega_cm"] if above[k] else None,
                         family=fam, licensed=fam in licensed and not note, error_cm=dict(errors[fam]), lab_region=region,
                         u_band_cm=tolerance.get(region, {}).get("u_band"),
                         own_spread_cm=None if own is None else float(OS.stated(own, A.LICENCE_LINE_CM)), own_spread_change=change, **position)
                    | ({"licence_note": note} if note else {}))
    return [row for _, row in sorted(zip(rank, rows, strict=True), key=lambda t: t[0])]      # the record's stick order


def _max_abs_diff(a: list[float], b: list[float]) -> float | None:
    """The largest difference between two position lists paired by rank; None when their lengths differ."""
    if len(a) != len(b):
        return None
    return round(max(abs(x - y) for x, y in zip(sorted(a), sorted(b), strict=True)), 1)


def export_b3lyp_source(mol: dict) -> str:
    """Where the export's B3LYP positions come from, as its molecule record says: the corpus deck's engine and Hessian file (for
    benzene the psi4 Hessian, whose positions differ from the analytic route's by up to 22.9 cm⁻¹: its `second_route`)."""
    said = [x for x in ((mol.get("deck") or {}).get("engine"), (mol.get("shape") or {}).get("hessian_source")) if x]
    return ", ".join(said) or "the export does not say"


def corpus_analytic_positions(corpus_id: str) -> tuple[list[float], str] | None:
    """The positions above the spectrum's line of the corpus folder's analytic B3LYP Hessian — the label route, which step 3 computes
    — and its file; None where the folder has none."""
    d = P.CORPUS / corpus_id
    if not (d / P.RI.LOW_HESSIAN).is_file():
        return None
    masses = np.asarray(json.loads((d / "geometry.json").read_text(encoding="utf-8"))["masses_amu"], float)
    with np.load(d / P.RI.LOW_HESSIAN) as z:
        H = z["H_projected"]
    w = RINT.mode_intensities(H, masses, np.zeros((3, H.shape[0])))[0]
    return [float(x) for x in w], f"corpus/molecules/{corpus_id}/{P.RI.LOW_HESSIAN}"


def listing(smiles: str, b3lyp_cm: list[float], catalog: Catalog) -> dict | None:
    """The catalogue's row of the same molecule (canonical SMILES), with how far the B3LYP positions its export lists lie from this run's
    and what they were computed with, and — where the corpus folder has one — how far its analytic B3LYP Hessian's lie."""
    row = catalog.find(smiles)
    if row is None:
        return None
    mol = catalog.molecule(row["id"])
    out = dict(id=row["id"], name=row["name"], rung=int(row["rung"]), source=f"website export catalog.json, molecules/{row['id']}.json")
    if mol:
        out["export_b3lyp_source"] = export_b3lyp_source(mol)
    diff = _max_abs_diff([float(v) for v in mol["frequencies_cm"]["b3lyp"]["vibrational"]] if mol else [], b3lyp_cm)
    if diff is not None:
        out["b3lyp_max_abs_diff_cm"] = diff
    if (analytic := corpus_analytic_positions(row["id"])) is not None:
        positions, source = analytic
        if (diff := _max_abs_diff(positions, b3lyp_cm)) is not None:
            out |= {"analytic_b3lyp_max_abs_diff_cm": diff, "analytic_b3lyp_source": source}
    return out


def _catalogue_line(listed: dict | None) -> str:
    """The certificate's catalogue line: the row, the export's B3LYP positions against this run's with their source named, and the
    corpus's analytic row against them where it exists (a certificate written before the analytic row says what it held)."""
    if not listed:
        return "- catalogue: not listed"
    parts = [f"listed as {listed['id']} ({listed['name']}, rung {listed['rung']}; {listed['source']})"]
    if "b3lyp_max_abs_diff_cm" in listed:
        parts.append(f"the export's B3LYP positions ({listed.get('export_b3lyp_source', 'source not recorded in this certificate')}) "
                     f"lie within {listed['b3lyp_max_abs_diff_cm']} cm⁻¹ of this run's")
    if "analytic_b3lyp_max_abs_diff_cm" in listed:
        parts.append(f"the corpus's analytic B3LYP Hessian ({listed['analytic_b3lyp_source']}), the route step 3 computes, within "
                     f"{listed['analytic_b3lyp_max_abs_diff_cm']} cm⁻¹")
    return "- catalogue: " + "; ".join(parts)


def _duration(seconds: float) -> str:
    """A run's seconds, with minutes or hours beside them where those read better."""
    if seconds < 60:
        return f"{seconds:.1f} s"
    if seconds < 3600:
        return f"{seconds:.0f} s = {seconds / 60:.0f} min"
    return f"{seconds:.0f} s = {seconds / 3600:.2f} h"


def _cost_line(k: dict) -> str:
    """The run's machine, time and price; a host missing from the price table is said to be unpriced, not refused after the run."""
    price = f"€ {k['eur_ex_vat']:.2f} ex VAT ({k['source']})" if k["eur_ex_vat"] is not None else f"not priced ({k['source']})"
    return (f"- {k['machine']} ({k['machine_class']}): {_duration(k['seconds'])}, {price}; steps "
            + ", ".join(f"{s} {v} s" for s, v in k["steps_s"].items()))


WITHHOLDING = ("withheld", "outside_training_sizes", "outside_training_chemistry")
"""The licence block's entries that withhold every band, in aromir's order: an own spread that could not be measured, the training
sizes, the chemistry. (A certificate of pipeline 0.14 holds under 'withheld' the rule by the molecule's group, TASKS 288.)"""


def _unlisted_text(unlisted: tuple[tuple[float, str], ...], line: float) -> str:
    """Say that a mode the spectrum does not list moved by more than the line; "" when none did. Such a mode is no band of the table,
    so it is counted apart from the bands (aromir lists every mode and has no such sentence)."""
    beyond = [pair for pair in unlisted if pair[0] > line]
    if not beyond:
        return ""
    largest, change = max(beyond, key=lambda pair: pair[0])
    return (f" {len(beyond)} mode(s) under the spectrum's line of {vib_min_cm():g} cm⁻¹, which the table does not list as bands, moved "
            f"by more than the licence line: by up to {OS.stated(largest, line)} cm⁻¹, under {change}.")


def own_spread_text(spreads: Spreads, line: float) -> str:
    """Say how the licence read the molecule's own spread, and what it found (aromir's `_own_spread_text`, word for word), over the
    bands the table lists; a mode under the spectrum's line that moved beyond the licence line gets a sentence of its own."""
    spread = spreads.measured
    if not spread.spread_cm:
        return _sentence(UNMEASURED.format(refusal=spread.refusal))
    largest, change = max(spreads.listed, key=lambda pair: pair[0])
    n_beyond = sum(value > line for value, _ in spreads.listed)
    verdict = (f"{n_beyond} band(s) moved by more than the licence line, so none of them is licensed; {STILL_PRINTED}"
               if n_beyond else "no band moved by more than the licence line")
    return ("Each band's own spread was measured for this molecule: the networks corrected it "
            f"again in {spread.n_tried} other presentations "
            f"({OS.describe(spread.record['counts'])}), and a band's spread is the furthest its "
            "position lay from the printed one in any of them: its distance from the printed "
            "presentation, not the range between presentations. The largest is "
            f"{OS.stated(largest, line)} cm⁻¹, under {change}, and {verdict}.{_unlisted_text(spreads.unlisted, line)}")


def licence_block(lic: dict, spreads: Spreads, n_bands: int = 0, outside: tuple[str, ...] = (), *,
                  inside_training_sizes: bool = True) -> dict:
    """What a certificate keeps of the licence (`licence.state`): the statement, the rule's source, the licensed families, the quantity
    it is read on and its caveats; how the licence read this molecule's own spread (`own_spread_text`) and in how many presentations;
    where that spread could not be measured, that no band is licensed, why, and how many bands that withholds; where the molecule is
    outside the training sizes, aromir's sentence; and where it is outside
    the training chemistry (`outside`, `domain`), the sentences that say so, and again the bands."""
    kept = {k: lic[k] for k in ("statement", "rule_source", "licensed_families", "quantity", "quantity_name", "caveats")}
    spread = spreads.measured
    kept |= {"own_spread": dict(n_presentations=spread.n_tried, text=own_spread_text(spreads, A.LICENCE_LINE_CM))}
    if spread.refusal:
        kept |= {"withheld": dict(note=UNCHECKED, reason=UNMEASURED.format(refusal=spread.refusal), n_bands=n_bands)}
    if not inside_training_sizes:
        kept |= {"outside_training_sizes": dict(note=DOMAIN.OUTSIDE_SIZES, n_bands=n_bands, reason=DOMAIN.OUTSIDE_SIZES)}
    if outside:
        kept |= {"outside_training_chemistry": dict(note=DOMAIN.OUTSIDE_CHEMISTRY, caveats=list(outside), n_bands=n_bands,
                                                    reason=f"{DOMAIN.OUTSIDE_CHEMISTRY}: {'; '.join(outside)}")}
    return kept


def withheld_reason(licence: dict) -> str | None:
    """Why no band of the molecule is licensed, as the certificate's licence block says it (`licence_block`): an own spread that could
    not be measured first, then the training sizes, as in the bands' notes (`WITHHOLDING`); None when its bands may be licensed."""
    for key in WITHHOLDING:
        if key in licence:
            return licence[key]["reason"]
    return None


# design note of 17 Nov 2026, §3, as amended on 18 Nov (TASKS 268: N counts the training pool's entries, and labelled molecules
# outside the pool exist), word for word: what made the spectrum, how each network used the molecules (`NK.fitting_sentence`, its
# numbers from the seed count and the inner-validation share), whose error is stated
RELEASE_MADE = ("The spectrum is made by the release networks of version {version}, trained on the {n} labelled entries of their "
                "training pool, hold-outs (a) and (b) included")
RELEASE_MEASURED = (". Its error bars were measured on the measurement networks of the same version — the same recipe trained without the "
                    "hold-out molecules — on molecules those networks never saw; the release networks themselves have seen the molecules "
                    "of hold-outs (a) and (b), so they have no held-out error of their own.")
HELD_BACK_SENTENCE = ("Version {version} has release networks, and they did not make this spectrum: {reason}. It is made by the "
                      "measurement networks, whose error was measured on molecules they never saw.")


@dataclass(frozen=True)
class MadeBy:
    """Decision 66's part of a certificate: the number of training-pool entries the release networks that made the spectrum trained
    on, or why the version's release networks did not make it. Neither: measurement networks made it and the version has no other."""

    release_trained_on: int | None = None
    held_back: str | None = None
    inner_validation: float = 0.0          # the share of the entries each release network was stopped on, not fitted on


NO_RELEASE = MadeBy()


def release_sentence(version: str, n_seeds: int, made_by: MadeBy) -> str:
    """Design note §3's sentence for a spectrum the release networks made. 'Trained on the N labelled entries' is said with what
    each network did with them: under inner validation it is fitted on a part and stopped on the rest."""
    fitted = f": {P.NK.fitting_sentence(n_seeds, made_by.inner_validation)}" if made_by.inner_validation else ""
    return RELEASE_MADE.format(version=version, n=made_by.release_trained_on) + fitted + RELEASE_MEASURED


def statement(name: str, version: str, n_seeds: int, lic: dict, seen_text: str, made_by: MadeBy = NO_RELEASE) -> str:
    """The certificate's opening sentence; it names the licensed families, whose caveat the band table carries once. It says what the
    licence is a statement about — the harmonic position ω; which position each band is printed at is the paragraph after it
    (`positions.note`). When release networks made the spectrum, design note §3's sentence stands in place of 'with the error
    measured on molecules the network never saw', and the error is named as the measurement networks'. `lic` is the certificate's
    licence block (`licence_block`): the licence's condition on a band's own spread is said in aromir's words, with the number of
    presentations tried, and what the measurement found follows the licence sentence.
    Where the block says the molecule's licence is withheld (its spread not measured, the training sizes or chemistry), the opening says
    that none of its bands is licensed and why."""
    opening = f"{name}: the infrared spectrum of {P.NETWORK} v{version} ({n_seeds} seeds) — B3LYP/6-31G* corrected toward {A.HIGHER_LEVEL_NAME}"
    if made_by.release_trained_on is None:
        measured = f" — with the {lic['quantity_name']} measured on molecules the network never saw; "
    else:
        measured = (f". {release_sentence(version, n_seeds, made_by)} The error stated is the measurement networks' "
                    f"{lic['quantity_name']}; ")
    families = ", ".join(lic["licensed_families"]) or "no family"
    own = lic["own_spread"]
    tried = f"{own['n_presentations']} " if own["n_presentations"] else ""
    condition = f"where a band's {OWN_SPREAD_CONDITION.format(tried=tried)}"
    licensed = f"the harmonic positions ω are licensed for {families} (decision 65) {condition}, each band marked"
    if (reason := withheld_reason(lic)) is not None:
        held = next(lic[key] for key in WITHHOLDING if key in lic)
        licensed = (f"0 of {held['n_bands']} bands are licensed: the version's harmonic positions ω are licensed for {families} "
                    f"(decision 65) {condition}, and for this molecule that licence is withheld — {reason} — each band marked")
    found = "" if "withheld" in lic else f" {own['text']}"        # a spread that could not be measured is the reason above
    return " ".join(filter(None, [
        f"{opening}{measured}{licensed}; at "
        f"the coupled-cluster level {A.CC_NOTE}.{found} The scaled B3LYP spectrum is shown as the baseline only. This molecule and the "
        f"ΔH network: {seen_text}.",
        HELD_BACK_SENTENCE.format(version=version, reason=made_by.held_back) if made_by.held_back else None]))


def error_bar_models(adm: dict) -> list[dict]:
    """The registry entries of the networks whose records give the error: the measurement networks beside release networks that ran
    (decision 66), else the models that ran — every record written before the decision, and every run of measurement networks."""
    return adm.get("measurement_models") or adm["models"]


def quoted(entries: list[dict]) -> list[dict]:
    """Registry entries as a certificate quotes them: a checkpoint under the plan by its plan-relative path, so that a published
    record names no folder of the machine it ran on."""
    return [entry | {"path": paths.relative_to_plan(Path(entry["path"]))} for entry in entries]


def certificate(folder: Path, catalog: Catalog) -> dict:
    r = load_result(folder)
    rec, adm = r.record, r.record["admission"]
    measured = error_bar_models(adm)
    released = bool(adm.get("measurement_models"))
    ran = tuple(Path(m["path"]) for m in adm["models"])
    sha16 = {PureWindowsPath(m["path"]).name: m["sha16"] for m in measured}
    accuracy = A.accuracy_of(tuple(A.model_key(m["path"]) for m in measured), sha16)
    w_low = RINT.mode_intensities(r.H_low, r.masses, r.apt)[0]
    listed = listing(adm["smiles"], [float(w) for w in w_low], catalog)
    tolerance = catalog.u_band(listed["name"] if listed else rec["name"])
    version = {m["version"] for m in adm["models"]}.pop()
    lic = licence_state(accuracy)
    spread = spreads_of(r, OS.of_result(folder))
    seen = S.status(adm["smiles"], S.load(tuple(Path(m["path"]) for m in measured)), listed["id"] if listed else None,
                    S.release_index(ran) if released else None)
    made_by = MadeBy(len(P.train_ids(ran)) if released else None, adm.get("release_held_back"),
                     P.inner_validation_share(ran) if released else 0.0)
    outside = tuple(adm.get("outside_training_chemistry", ()))       # a record written before TASKS 279 has none
    inside = adm["inside_training_sizes"]
    rows = bands(r, accuracy, tolerance, lic["licensed_families"], spread,
                 outside_domain=DOMAIN.domain_note(inside_training_sizes=inside, outside_chemistry=outside))
    block = licence_block(lic, spread, len(rows), outside, inside_training_sizes=inside)
    truth = S.truth_beside(listed["id"], rec["spectra"]["network"]["sticks"]) if listed else None
    summary = POS.summary_of(rec["spectra"])
    return dict(
        kind="live certificate", date=time.strftime("%Y-%m-%d %H:%M"), pipeline_version=rec["pipeline_version"],
        molecule=dict(name=rec["name"], smiles=adm["smiles"], formula=adm["formula"], n_atoms=adm["n_atoms"], elements=adm["elements"],
                      training_atoms=adm["training_atoms"], inside_training_sizes=adm["inside_training_sizes"], listed=listed,
                      seen=seen, truth=truth),
        network=dict(name=P.NETWORK, version=version, models=quoted(adm["models"]), predicts=A.HIGHER_LEVEL)
        | ({"kind": P.NK.RELEASE, "trained_on_molecules": made_by.release_trained_on, "inner_validation": made_by.inner_validation,
            "measurement_models": quoted(measured)} if released else {})
        | ({"release_held_back": made_by.held_back} if made_by.held_back else {}),
        accuracy=accuracy, bands=rows,
        tolerance=dict(per_region=tolerance, rule=FAMILY_SOURCE),
        licence=block | {"concerns": POS.LICENCE_SCOPE}, own_spread=dict(spread.measured.record),
        positions=dict(note=POS.note(summary), cautions=POS.cautions(summary), anharmonic=summary, drawn=POS.DRAWN),
        deliveries=rec.get("deliveries", []), delivery=len(rec.get("deliveries", [])) or None,
        cost=dict(steps_s=rec["seconds"], **prices.price_of_run(sum(rec["seconds"].values()), rec["provenance"]["host"])),
        provenance=dict(result=paths.relative_to_plan(folder.resolve()), run_commit=rec["provenance"]["commit"], run_dirty=rec["provenance"]["dirty"],
                        certificate_commit=commit_hash(), deck_sha16=rec["deck"]["sha16"], low_level_software=rec["low_level"]["b3lyp"].get("software"),
                        host=rec["provenance"]["host"], note=POS.note(summary),
                        reused_from=paths.relative_to_plan(Path(rec["reuse"]["source"])) if "reuse" in rec and rec["reuse"]["reused"] else None),
        statement=statement(rec["name"], version, len(r.models), block, seen["text"], made_by))


def _position_lines(bands: list[dict]) -> list[str]:
    """Which position each band is printed at, one line per kind — an anharmonic estimate with its family's bar, one without a
    bar, a harmonic position with its reason — naming the bands by their printed positions."""
    kinds: dict[str, list[str]] = {}
    for b in bands:
        kinds.setdefault(b["position_note"], []).append(str(b["printed_cm"]))
    return [f"- {note} — {len(at)} band(s): {', '.join(at)} cm⁻¹" for note, at in kinds.items()]


def _band_lines(c: dict) -> list[str]:
    """The band table: the printed position first, named ν or ω, the harmonic ω and the step beside it; 'ω licensed' is the
    licence of the harmonic position, never of ν. A certificate without the step keeps one sentence instead of a line per kind."""
    L = [f"| best estimate (cm⁻¹) | printed | harmonic ω, network | Δ_anh | {POS.BAR_HEADER} | height (km/mol) | "
         f"seeds' range of ω | B3LYP ω | baseline ω | family | ω licensed | own spread of ω (cm⁻¹), under | "
         f"{c['licence']['quantity_name']} of ω on (a) / (b), cm⁻¹ | "
         "laboratory region | u_band (cm⁻¹) |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for b in c["bands"]:
        lo, hi = b["seed_range_cm"]
        baseline = b["baseline_cm"] if b["baseline_cm"] is not None else f"— (B3LYP under {vib_min_cm():g} cm⁻¹)"
        step = "—" if b["delta_anh_cm"] is None else f"{b['delta_anh_cm']:+}"
        bar = "—" if b["delta_anh_cm"] is None else ("not measured" if b["step_bar_cm"] is None else b["step_bar_cm"])
        L.append(f"| {b['printed_cm']} | {b['printed']} | {b['network_cm']} | {step} | {bar} | {b['km_mol']} | {lo}–{hi} | {b['b3lyp_cm']} | "
                 f"{baseline} | {b['family']} | {_licence_cell(b)} | {_spread_cell(b)} | {b['error_cm']['a']} / {b['error_cm']['b']} | "
                 f"{b['lab_region']} | {b['u_band_cm'] if b['u_band_cm'] is not None else '—'} |")
    caveat = caveat_sentence(c["licence"])
    L += ["", f"*{caveat}*"] if caveat else []
    if c["positions"]["anharmonic"]["status"] == POS.APPLIED:
        L += ["", f"Which position each band is printed at ({POS.LICENCE_SCOPE}):", "", *_position_lines(c["bands"])]
    return L


def _licence_line(licence: dict) -> str:
    """The version's licence with its source, and where it is withheld for this molecule, that and why."""
    line = f"*Licence:* {licence['statement']} ({licence['rule_source']})."
    if (reason := withheld_reason(licence)) is not None:
        line += f" For this molecule it is withheld: {_sentence(reason)}"
    return line


def _licence_cell(band: dict) -> str:
    """A band's 'ω licensed' cell: yes or no, and where its licence is withheld for its own spread or the molecule's training
    chemistry, why."""
    if band["licensed"]:
        return "yes"
    return f"no: {band['licence_note']}" if "licence_note" in band else "no"


def _spread_cell(band: dict) -> str:
    """A band's own spread as it is printed, with the presentation that gave it (aromir's cell)."""
    if band["own_spread_cm"] is None:
        return "not measured"
    return f"{OS.stated(band['own_spread_cm'], A.LICENCE_LINE_CM)}, {band['own_spread_change']}"


def _own_spread_line(made: dict) -> str:
    """The provenance of the own-spread check: what was drawn and with what, or why it was not measured."""
    if made["not_measured_because"]:
        return f"- own spread: not measured — {made['not_measured_because']}"
    return (f"- own spread: {OS.describe(made['counts'])}, drawn with the seed {made['seed']} under RDKit {made['rdkit']}; "
            f"each presentation is in certificate.json (own_spread: a rotation's matrix, a swap's or a listing's atom order)")


def _product_lines(a: dict) -> list[str]:
    """The quantity the licence reads, per family and hold-out, with what each value rests on."""
    hs = a["holdouts"]
    L = [f"The licence reads the {a['quantities'][A.PRODUCT]} ({a['definitions'][A.PRODUCT]}).", "",
         "| family | " + " | ".join(f"({h}), {v['n_molecules']} molecules" for h, v in hs.items()) + " | line |", "|---|---|---|---|"]
    for f in A.FAMILIES:
        cells = [f"{p['rms']} (95 % interval over molecules {p['interval'][0]}–{p['interval'][1]}; {p['n_modes']} bands)"
                 for p in (v[A.PRODUCT][f] for v in hs.values())]
        L.append(f"| {f} | " + " | ".join(cells) + f" | {A.LICENCE_LINE_CM:g} |")
    return L


def _accuracy_lines(a: dict) -> list[str]:
    hs = a["holdouts"]
    L = [f"Against {a['higher_level']}; two quantities, each under its name.", "", *_product_lines(a), "",
         f"Beside it the evaluation records' read-outs — the {a['quantities']['readouts']} (each seed's value in brackets), which the "
         f"licence read until {A.AMENDED} — and the coupling ratio; targets: {a['target_source']}.", "",
         "| read-out | " + " | ".join(f"({h}), {v['n_molecules']} molecules" for h, v in hs.items()) + " | target |", "|---|---|---|---|"]
    for q in QUANTITIES:
        cells = [f"{v['readouts'][q]['mean']} ({', '.join(str(x) for x in v['readouts'][q]['seeds'])})" for v in hs.values()]
        target = next(iter(hs.values()))["readouts"][q]["target"]
        L.append(f"| {q} | " + " | ".join(cells) + f" | {target if target is not None else '—'} |")
    L += ["", "| spectral shape | " + " | ".join(f"({h}), {v['shape']['n_molecules']} with an APT" for h, v in hs.items()) + " |", "|---|---|---|"]
    for k, label in (("spectrum_overlap", "overlap, uncorrected → corrected"), ("intensity_error", "height error, uncorrected → corrected")):
        L.append(f"| {label} | " + " | ".join(f"{v['shape']['cheap'][k]} → {v['shape']['corrected'][k]}" for v in hs.values()) + " |")
    return [*L, "", f"*Read-outs:* {a['definitions']['family']}.",
            f"*Hold-outs:* {hs['a']['description']}; {hs['b']['description']}. *Coupled cluster:* {a['coupled_cluster']}.",
            f"*Sources:* {'; '.join(a['sources'])}."]


def _truth_lines(t: dict | None) -> list[str]:
    if t is None:
        return []
    rank = f"positions paired by rank, rms {t['rms_by_rank_cm']} cm⁻¹" if t["rms_by_rank_cm"] is not None else "band counts differ, no rank pairing"
    shape = f"spectrum overlap {t['overlap']}" if t["overlap"] is not None else "no APT in the corpus folder, no overlap"
    return [f"- the ωB97X truth is in the corpus ({t['source']}, {t['n_bands']} bands): the network against it, {shape}; {rank} "
            "(both independent of the atom order)"]


CAUTION_LABELS = (("nu_error", "What the bar is, and what ν's error is"), ("targets", "What the bars rest on"),
                  ("composition", "This molecule's elements in the anharmonic model's table"))


def _sentence(text: str) -> str:
    return f"{text[0].upper()}{text[1:]}."


def _position_paragraphs(c: dict) -> list[str]:
    """Under the statement: the positions sentence, then — once per certificate with the step — what the bar is and what ν's
    error is, what the bars rest on, and where it applies how few molecules of these elements the model's table holds."""
    said = c["positions"].get("cautions") or {}
    L = [f"**Positions.** {_sentence(c['positions']['note'])}", ""]
    for key, label in CAUTION_LABELS:
        if said.get(key):
            L += [f"**{label}.** {_sentence(said[key])}", ""]
    return L


def _delivery_lines(c: dict) -> list[str]:
    """The pipeline's deliveries of this result with their times, the first with its deadline; a certificate of an older record
    has none to list."""
    return [f"- delivery {x.get('number', i)} — {x['delivery']}: {x['at']}, {x['seconds_since_start']} s after the start"
            + (f"; final by {x['final_by']}, and if no later delivery stands here by then, this one is final" if x.get("final_by") else "")
            for i, x in enumerate(c.get("deliveries", []), 1)]


DELIVERY_MARK = "<!-- delivery {} -->"          # in certificate.md; certificate.json holds the same number under 'delivery'


class MismatchedPair(ValueError):
    """certificate.json and certificate.md of a folder are not of the same delivery."""


def read_certificate(folder: Path) -> dict:
    """A result folder's certificate record, refused where certificate.md beside it is of another delivery: the two files are
    replaced one after the other, and a page must not show one delivery's numbers beside a link to the other's text. A record
    written before the deliveries were numbered has no number to compare."""
    c = json.loads((folder / "certificate.json").read_text(encoding="utf-8"))
    number = c.get("delivery")
    if number is not None:
        page = folder / "certificate.md"
        if not page.is_file() or DELIVERY_MARK.format(number) not in page.read_text(encoding="utf-8"):
            raise MismatchedPair(f"{folder}: certificate.json is delivery {number} and certificate.md is not; a delivery was "
                                 "interrupted between the two files — write the pair again with python -m m08.live_certificate")
    return c


def to_markdown(c: dict) -> str:
    m, n, p = c["molecule"], c["network"], c["provenance"]
    listed = m["listed"]
    model_seen = (c["positions"].get("cautions") or {}).get("seen")
    mark = [DELIVERY_MARK.format(c["delivery"]), ""] if c.get("delivery") else []
    L = [f"# Certificate — {m['name']} · pipeline {c['pipeline_version']} · {c['date']}", "", *mark, c["statement"], "",
         *_position_paragraphs(c), "## Molecule", "",
         f"- {m['smiles']}, {m['formula']}, {m['n_atoms']} atoms ({', '.join(m['elements'])}); the network's training set spans "
         f"{m['training_atoms'][0]}–{m['training_atoms'][1]} atoms: {'inside' if m['inside_training_sizes'] else 'OUTSIDE: no band is licensed'}",
         *(f"- Outside the training chemistry: {caveat}: no band is licensed."              # aromir's line
           for caveat in c["licence"].get("outside_training_chemistry", {}).get("caveats", [])),
         _catalogue_line(listed),
         f"- the ΔH network: {m['seen']['text']}", *([f"- {model_seen}"] if model_seen else []), *_truth_lines(m["truth"]),
         *_delivery_lines(c),
         "", f"## Spectrum, band by band ({n['name']} v{n['version']}, {len(n['models'])} seeds)", "", *_band_lines(c), "",
         f"*Laboratory region and u_band:* {c['tolerance']['rule']}, read at the printed position.", "",
         "## How well the network is known (its product-error record and its evaluation records)", "", *_accuracy_lines(c["accuracy"]), "",
         _licence_line(c["licence"]), "", "## Cost", "",
         _cost_line(c["cost"]), "", "## Provenance", "",
         f"- result {p['result']}; run at commit {p['run_commit'][:8]} (uncommitted changes: {p['run_dirty']}); certificate at {p['certificate_commit']}",
         *([f"- steps 2–3 taken from the corpus folder {p['reused_from']}"] if p.get("reused_from") else []),
         f"- deck {p['deck_sha16']}; low level {json.dumps(p['low_level_software'], ensure_ascii=False)}; host {p['host']}",
         "- models: " + "; ".join(f"{Path(x['path']).name} ({x['status']}, sha16 {x['sha16']})" for x in n["models"]),
         _own_spread_line(c["own_spread"]),
         *_measurement_lines(n), ""]
    return "\n".join(L)


def _measurement_lines(network: dict) -> list[str]:
    """Under release networks: the measurement networks whose records give the error bars; nothing otherwise."""
    if "measurement_models" not in network:
        return []
    return [f"- the models above are release networks, trained on the {network['trained_on_molecules']} labelled entries of their training pool: "
            f"{P.NK.fitting_sentence(len(network['models']), network['inner_validation'])}; the error bars are those of the "
            "measurement networks: " + "; ".join(f"{Path(x['path']).name} (sha16 {x['sha16']})" for x in network["measurement_models"])]


def write(c: dict, folder: Path) -> tuple[Path, Path]:
    """The certificate's two files as a pair: both written whole to temp files first, then moved over the old ones, the record
    before the page. Each carries the delivery's number, so a pair cut between the two moves is detectable (`read_certificate`)."""
    pj, pm = folder / "certificate.json", folder / "certificate.md"
    tj, tm = pj.with_suffix(".json.tmp"), pm.with_suffix(".md.tmp")
    tj.write_text(json.dumps(c, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
    tm.write_text(to_markdown(c), encoding="utf-8", newline="\n")
    os.replace(tj, pj)
    os.replace(tm, pm)
    return pj, pm


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("result", type=Path, help="a pipeline result folder (pipeline.json, correction.npz, the B3LYP Hessian and APT)")
    folder = ap.parse_args(argv).result.resolve()
    _, pm = write(certificate(folder, Catalog()), folder)
    print(f"[certificate] {pm}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
