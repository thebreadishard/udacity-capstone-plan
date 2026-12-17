"""Write v1.5's evaluation record for aromir, from the capstone's product-error read or from `aromir evaluate` (decision 66).

    python make_evaluation_record.py capstone <plan folder> <v1.4 evaluation.json> <out.json>
    python make_evaluation_record.py aromir <measured.json> <capstone record> <product_error.json> <a10 measured.json> <out.json>

`capstone`: v1.4's shipped record (format 3) with v1.5's version and the tables from
`modules/05_support_predictor/out/v14/E7_rungC_v14s3win_c07_product_error.json` (the measurement networks' product error, m08's
licence numbers). The hold-outs are v1.4's (holdouts.json equal, checked), so each family's molecule count is v1.4's. It is what
`aromir evaluate` needs to load the measurement folder (the licence line), and the counterpart of the second form.
`aromir`: the tables from what `aromir evaluate` measured with the measurement networks on the same hold-outs, in the atom order
aromir gives each molecule. Every cell must agree to TOL with product_error.py's read in that order (aromir's code on the corpus's
stored Hessians, a second route), and every molecule count with v1.4's record, or nothing is written; the capstone's read, in the
corpus's atom order, is printed beside it. Hold-out (a)'s description gives v1.5's read on all ten molecules (a10 measured.json),
which decides nothing. This is the record aromir ships.
The level, the line, the licence basis and the coupled-cluster sentence are v1.4's (the same proxy and rule).
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from aromir import families, release

TOL = 0.01                       # cm⁻¹: two decimals as recorded, against product_error.py in aromir's atom order
STEM = "E7_rungC_v14s3win_c07"
VERSION = "1.5"
HERE = Path(__file__).resolve().parent
V14_HOLDOUTS = HERE.parent / "aromir_v14_release_2026-11-18" / "holdouts.json"
REPO = "thebreadishard/udacity-capstone-plan (plan 05)"
SOURCES_CAPSTONE = ("every error in this record: the measurement networks' product-error read, "
                    f"modules/05_support_predictor/out/v14/{STEM}_product_error.json of {REPO}")
SOURCES_AROMIR = (
    "every error in this record: `aromir evaluate` with the measurement networks "
    f"({', '.join(f'{STEM}_model_n1203_seed{s}.pt' for s in range(3))}) on the two hold-outs as "
    f"probes/results_m1/aromir_audit_fixes_2026-11-16/holdouts_for_aromir.py of {REPO} writes them; counterpart, within "
    "0.01 cm⁻¹ in every cell: probes/results_m1/aromir_v15_release_2026-12-06/product_error.json (aromir's code on the stored "
    "Hessians, in aromir's atom order); the capstone's read in the corpus's atom order is "
    f"modules/05_support_predictor/out/v14/{STEM}_product_error.json",
    "the molecules with a band of each family: the same `aromir evaluate` (format 3); the hold-outs are v1.4's, and every count "
    "equals v1.4's record, whose counterpart is probes/results_m1/aromir_266_counts_2026-11-18/count_bands.py of "
    f"{REPO} (the molecules with a low-level mode of the family, which no network changes)",
    "hold-out (b)'s description: modules/05_support_predictor/corpus/holdout_b_frozen_2026-10-08.txt (41 molecules) and "
    f"probes/results_m1/aromir_audit_answers_2026-11-18/scaffolds.log of {REPO}; for v1.5's measurement networks "
    "probes/results_m1/aromir_v15_release_2026-12-06/holdout_facts.log; 9-nitrofluorene's imaginary mode and set b+: "
    "probes/results_m1/aromir_audit_v14_2026-11-18/AUDIT.md, K2",
    "hold-out (a) on ten, which decides nothing: probes/results_m1/aromir_v15_release_2026-12-06/a10_measured.json "
    "(`aromir evaluate` with the measurement networks on set 'a' of modules/05_support_predictor/out/v14/eval_winner_seed0.json) "
    f"of {REPO}; that none of the ten was trained on: holdout_facts.log beside it",
)
A_DESCRIPTION = (
    "eight of the ten molecules set aside on 19 September 2026, before any network was trained; the licence and the promotion "
    "are decided on these eight, the set of 30 October on which every version is clean. For v1.5 the other two, benzonitrile "
    "and 2-naphthoic acid, are clean as well: on all ten its measurement networks read {reads}, which decides nothing"
)


def write_json(path: Path, record: dict) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def rounded(value: float) -> float:
    return round(float(value), 2)


def capstone_tables(product: dict, names: dict[str, str], counts: dict) -> dict:
    """The tables of format 3 from the capstone's product-error record, by hold-out name ('a' is its set 'a8')."""
    band, seeds, means = {}, {}, {}
    for family in families.FAMILIES:
        band[family], seeds[family], means[family] = {}, {}, {}
        for name, key in names.items():
            entry = product["holdouts"][name]
            if entry["set"] != key:
                raise SystemExit(f"hold-out ({name}) of the product record is its set {entry['set']}, not {key}")
            read = entry["families"][family]
            band[family][name] = {"rms_cm": rounded(read["product"]["rms"]), "n_modes": read["product"]["n_modes"],
                                  "n_molecules": counts[family][name]["n_molecules"],
                                  "interval_cm": [rounded(v) for v in read["product"]["interval"]],
                                  "share_of_resamples_within_line": round(read["product"]["share_below_line"], 2)}
            per_seed = read["first_order_certificate_families"]["seeds"]
            seeds[family][name] = [rounded(v) for v in per_seed]
            means[family][name] = rounded(sum(per_seed) / len(per_seed))
    return {"band_error_seed_mean_cm": band, "first_order_error_per_seed_cm": seeds, "first_order_error_per_seed_mean_cm": means}


def capstone(plan: Path, v14: Path, out: Path) -> None:
    holdouts = read_json(HERE / "holdouts.json")
    if holdouts != read_json(V14_HOLDOUTS):
        raise SystemExit("v1.5's hold-outs are not v1.4's: the molecule counts cannot be taken from v1.4's record")
    product = read_json(plan / "modules" / "05_support_predictor" / "out" / "v14" / f"{STEM}_product_error.json")
    old = read_json(v14)
    if old["record_version"] != 3:
        raise SystemExit(f"{v14}: format {old['record_version']}, expected 3")
    record = old | {
        "network_version": VERSION,
        **capstone_tables(product, holdouts["sets"], old["band_error_seed_mean_cm"]),
        "sources": [SOURCES_CAPSTONE],
    }
    write_json(out, record)
    print(f"wrote {out} from the capstone's read", flush=True)


def cells(record: dict) -> dict[tuple, float]:
    """Every number of the tables, keyed by where it sits."""
    out = {}
    for family, per in record["band_error_seed_mean_cm"].items():
        for name, b in per.items():
            out[("band", family, name)] = b["rms_cm"]
            out[("low", family, name)], out[("high", family, name)] = b["interval_cm"]
            out[("modes", family, name)] = b["n_modes"]
            out[("molecules", family, name)] = b["n_molecules"]
    for family, per in record["first_order_error_per_seed_cm"].items():
        for name, values in per.items():
            for seed, v in enumerate(values):
                out[("seed", family, name, seed)] = v
    return out


def second_route(product: dict, names: dict[str, str]) -> dict[tuple, float]:
    """product_error.py's read in aromir's atom order, keyed as `cells` keys the tables."""
    out = {}
    for name, key in names.items():
        table = product["sets"][key]["aromir"]
        for family in families.FAMILIES:
            boot = table["mean_band_bootstrap"][family]
            out[("band", family, name)] = table["mean"][family]["band"]
            out[("low", family, name)], out[("high", family, name)] = boot["p2.5"], boot["p97.5"]
            for seed in range(3):
                out[("seed", family, name, seed)] = table[f"seed{seed}"][family]["first_order"]
    return out


def ten_reads(a10: dict) -> str:
    """Hold-out (a) on all ten, as v1.4's description gave it: per family the band error and its interval."""
    if set(a10) != {"a"} or a10["a"]["n_molecules"] != 10:
        raise SystemExit(f"a10 measured.json holds {sorted(a10)}, not set 'a' of ten molecules")
    band = a10["a"]["band_error_seed_mean"]
    reads = (f"{family} {band[family]['rms_cm']:.2f} [{band[family]['interval_cm'][0]:.2f}–{band[family]['interval_cm'][1]:.2f}]"
             for family in families.FAMILIES)
    return ", ".join(reads) + " cm⁻¹"


def checked_tables(measured: dict, base: dict, product: dict, names: dict[str, str]) -> dict:
    """aromir evaluate's tables, after the second route and v1.4's molecule counts agree with them."""
    tables = release.record_tables(measured)
    here, corpus, route = cells(base | tables), cells(base), second_route(product, names)
    worst = max(abs(here[k] - route[k]) for k in route)
    order_effect = max(abs(here[k] - corpus[k]) for k in here if k[0] not in ("modes", "molecules"))
    modes = {k: (here[k], corpus[k]) for k in here if k[0] in ("modes", "molecules") and here[k] != corpus[k]}
    for family in families.FAMILIES:
        for name in base["holdouts"]:
            print(f"{family:<11}({name}) band: aromir evaluate {here[('band', family, name)]:.2f}, product_error.py in aromir's "
                  f"order {route[('band', family, name)]:.3f}, the capstone in the corpus order {corpus[('band', family, name)]:.2f}"
                  f" | modes {here[('modes', family, name)]} / {corpus[('modes', family, name)]}, molecules "
                  f"{here[('molecules', family, name)]}", flush=True)
    print(f"largest difference to product_error.py in aromir's order, any cell: {worst:.4f} cm-1 (tolerance {TOL}); to the "
          f"capstone's corpus-order read: {order_effect:.3f} cm-1 (the atom order); mode or molecule counts that differ: {modes}",
          flush=True)
    if worst > TOL or modes:
        raise SystemExit(f"STOP: aromir's measurement differs from product_error.py by {worst:.4f} cm-1 (> {TOL}) or in counts")
    return tables


def from_aromir(measured_path: Path, capstone_path: Path, product_path: Path, a10_path: Path, out: Path) -> None:
    measured, base = read_json(measured_path), read_json(capstone_path)
    if set(measured) != set(base["holdouts"]):
        raise SystemExit(f"measured on {sorted(measured)}, the record has {sorted(base['holdouts'])}")
    for name, holdout in base["holdouts"].items():
        if measured[name]["n_molecules"] != holdout["n_molecules"]:
            raise SystemExit(f"hold-out ({name}): measured on {measured[name]['n_molecules']}, the record counts {holdout['n_molecules']}")
    names = read_json(HERE / "holdouts.json")["sets"]
    tables = checked_tables(measured, base, read_json(product_path), names)
    holdouts = json.loads(json.dumps(base["holdouts"]))
    holdouts["a"]["description"] = A_DESCRIPTION.format(reads=ten_reads(read_json(a10_path)))
    record = base | tables | {"holdouts": holdouts, "sources": list(SOURCES_AROMIR)}
    write_json(out, record)
    print(f"wrote {out} from aromir's measurement", flush=True)


def main() -> None:
    form = sys.argv[1]
    if form == "capstone":
        capstone(Path(sys.argv[2]).resolve(), Path(sys.argv[3]), Path(sys.argv[4]))
    elif form == "aromir":
        from_aromir(*(Path(a) for a in sys.argv[2:7]))
    else:
        raise SystemExit(f"{form}: the form is 'capstone' or 'aromir'")


if __name__ == "__main__":
    main()
