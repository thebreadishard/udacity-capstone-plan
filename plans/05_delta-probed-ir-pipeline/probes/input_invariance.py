"""The invariance gate's input verdict without a network (TASKS 387, guards 1 and 2): does a training recipe build the same inputs for a
molecule however it is written?

The gate (`invariance_gate.py`) needs trained networks for its band check, but its input check needs only the recipe: the network's input
tensors depend on the tensor settings and the head's reading of the low level, both fixed by the trainer's arguments. v1.6 was trained for
23 h on inputs that moved with the atom listing (TASKS 382); this check would have refused it in a minute. Each training recipe of a
chain (`probes/runs/<name>.json`, the steps that run `rungC_train.py`) is read with the trainer's own parser, and the gate's molecules —
copied with the three files the inputs are built from into `tests/data/order_invariance_corpus` — are presented rotated, mirrored,
relisted and with graph-equivalent atoms swapped. A presentation whose inputs differ under every symmetry of the molecule
(`invariance_gate.judged_inputs`) fails the recipe.

Other decimals are presented only to a recipe that symmetrizes (`--symmetrize`, TASKS 388). Without it `canonical_spatial` breaks a
tie by the geometry's own noise, so a symmetric molecule written at 4-6 decimals (Å) can get another primitive set — v1.6's seed-0
network on such inputs moved benzene's bands by 0.45 cm⁻¹ (`probes/results_m1/x_low_2026-12-10/noise_band_gate.json`) — and such a
recipe is judged on the listing and the frame alone. A symmetrizing recipe is judged on the molecule it reads, the symmetric copy, and
on the stored molecule written at DECIMALS_ANGSTROM and with NOISE_BOHR of noise, whose inputs must agree with it to DECIMALS_RTOL:
the writing moves the geometry a little, another primitive set or a turned pair moves an input by order one.

A recipe with the phosphorus slot (`--phosphorus`, TASKS 457) is also judged on the phosphorus molecules of
`tests/data/order_invariance_corpus/phosphorus` (TASKS 459); a recipe without the slot refuses such a molecule and is not shown one.

Used by `tools/runspec.py` before a launch (a training whose recipe fails is not started), by CI and pre-commit on the declared
order-invariant angle choices, and by hand:

    python probes/input_invariance.py --chain probes/runs/v17_retrain.json [--molecules <id> ...] [--out <record.json>]
"""
from __future__ import annotations

import argparse
import contextlib
import json
import shutil
import sys
import tempfile
from pathlib import Path

import numpy as np

PLAN = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(PLAN / "probes"), str(PLAN / "modules" / "05_support_predictor" / "m05")]
import chain_runner  # noqa: E402
import invariance_gate as G  # noqa: E402
import rungC_config as RC  # noqa: E402
import torch  # noqa: E402

TensorSettings = G.P.RT.TensorSettings

ORDER_CORPUS = PLAN / "tests" / "data" / "order_invariance_corpus" / "molecules"
PHOSPHORUS_CORPUS = ORDER_CORPUS.parent / "phosphorus"
# training molecules of the split of 20 Dec 2026: phosphorus in a ring with graph ties, and in a linear group
PHOSPHORUS_MOLECULES = {"L_7492a05a77": "1,3,5-triphosphinine", "L_a564165bac": "phosphaethynylbenzene"}
NAMES = G.MOLECULES | PHOSPHORUS_MOLECULES
COUNTS = G.PresentationCounts(rotations=2, listings=6, ties=4)
SEED = 0
THREADS = 2          # it runs beside the laptop's trainings (a launch, a commit): two cores, not all of them
TRAINER = "rungC_train.py"
# the angle choices declared independent of the writing: every chain whose training uses one is checked in CI and pre-commit
ORDER_INVARIANT = ("canonical_spatial",)
DECIMALS_ANGSTROM = (4, 5, 6)   # as a molecule is written in an xyz file or a paper's table
NOISE_BOHR = 1e-5               # and two draws of noise below that
NOISE_DRAWS = 2
DECIMALS_RTOL = 1e-2            # 4 decimals move an atom by up to 1e-4 bohr; another primitive set changes an input by order one
DECIMALS_ROW_MATCH = 1e-3       # and a B row's length by about as much, so rows are matched to this (the gate's ROW_MATCH: 1e-5)


def training_steps(chain: Path) -> list[tuple[list[str], Path]]:
    """(the trainer's own arguments, the folder it runs in) of every step of a chain that runs `rungC_train.py`, as the chain runner
    expands them (its `rungc` steps included)."""
    steps = chain_runner.expand(json.loads(chain.read_text(encoding="utf-8")), sys.executable)
    out = []
    for step in steps:
        at = [i for i, a in enumerate(step["argv"]) if Path(a).name == TRAINER]
        if at:
            out.append((step["argv"][at[0] + 1:], Path(step["cwd"])))
    return out


def chain_recipes(chain: Path) -> list[RC.TrainConfig]:
    """The distinct training recipes of a chain, read with the trainer's parser in the step's folder, where its relative paths point (a
    recipe the trainer refuses is refused here too)."""
    recipes: dict[str, RC.TrainConfig] = {}
    for argv, cwd in training_steps(chain):
        with contextlib.chdir(cwd):
            cfg = RC.config_from_argv(argv)
        recipes.setdefault(recipe_key(cfg), cfg)
    return list(recipes.values())


def recipe_key(cfg: RC.TrainConfig) -> str:
    """What the inputs depend on: the tensor settings (`rungC_train.TensorSettings`, read field by field) and the head's reading."""
    tensor = tuple((f, getattr(cfg, f)) for f in TensorSettings.__dataclass_fields__)
    return repr((tensor, head_of(cfg), cfg.use_analytic))


def head_of(cfg: RC.TrainConfig) -> G.Head:
    """How a network trained on `cfg` reads the low level (the model is built with these flags: `rungC_train`)."""
    return G.Head(parity_odd=bool(cfg.parity_odd_mixed), sign_carrier=bool(cfg.sign_carrier))


def check_molecule(src: Path, cfg: RC.TrainConfig, rng: np.random.Generator) -> dict:
    """Every presentation of one molecule folder judged on its inputs: `same`, `image` or `differs`."""
    head = head_of(cfg)
    with tempfile.TemporaryDirectory() as tmp:
        judged = G.molecule_as_judged(src, cfg.symmetrize, Path(tmp))
        g = json.loads((judged / "geometry.json").read_text(encoding="utf-8"))
        symbols, coords = list(g["symbols"]), np.asarray(g["coords_bohr"], float)
        images = G.judging_images(symbols, coords, cfg.symmetrize)
        ref = G.head_inputs(judged, cfg, head)
        rows = [judged_row(judged, cfg, head, ref, images, pres) for pres in G.presentations(symbols, coords, COUNTS, rng)]
        if cfg.symmetrize:
            rows += [written_row(src, cfg, head, ref, images, x) for x in other_writings(src, rng)]
    return {"id": src.name, "name": NAMES.get(src.name, ""), "symmetries": len(images) + 1,
            "passed": all(r["verdict"] != "differs" for r in rows), "presentations": rows}


def judged_row(src: Path, cfg: RC.TrainConfig, head: G.Head, ref: dict, images: list, pres: G.Presentation) -> dict:
    """One presentation of the folder judged on its inputs."""
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp) / "presented"
        G.write_presented(src, d, pres)
        verdict, gaps, _image = G.judged_inputs(ref, G.head_inputs(d, cfg, head), pres, images)
    return {"kind": pres.kind, "verdict": verdict, "failing": G.failing_inputs(gaps) if verdict == "differs" else []}


def other_writings(src: Path, rng: np.random.Generator) -> list[np.ndarray]:
    """The stored geometry (bohr) as written at DECIMALS_ANGSTROM, and with NOISE_BOHR of noise NOISE_DRAWS times."""
    x = np.asarray(json.loads((src / "geometry.json").read_text(encoding="utf-8"))["coords_bohr"], float)
    bohr_to_angstrom = G.P.RI.T2.BOHR2ANG
    rounded = [np.round(x * bohr_to_angstrom, k) / bohr_to_angstrom for k in DECIMALS_ANGSTROM]
    return rounded + [x + rng.normal(scale=NOISE_BOHR, size=x.shape) for _ in range(NOISE_DRAWS)]


def written_row(src: Path, cfg: RC.TrainConfig, head: G.Head, ref: dict, images: list, coords: np.ndarray) -> dict:
    """The stored molecule written with `coords` (same listing and frame, its low-level Hessian as stored), judged against the
    symmetric copy's inputs at DECIMALS_RTOL, rows matched to DECIMALS_ROW_MATCH."""
    g = json.loads((src / "geometry.json").read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp) / "written"
        d.mkdir()
        (d / "geometry.json").write_text(json.dumps(dict(g, coords_bohr=coords.tolist())), encoding="utf-8")
        shutil.copy2(src / G.P.RI.LOW_HESSIAN, d / G.P.RI.LOW_HESSIAN)
        same = G.Presentation("decimals", np.arange(len(coords)), np.eye(3))
        verdict, gaps, _image = G.judged_inputs(ref, G.head_inputs(d, cfg, head), same, images, DECIMALS_RTOL, DECIMALS_ROW_MATCH)
    return {"kind": "decimals", "verdict": verdict, "failing": G.failing_inputs(gaps, DECIMALS_RTOL) if verdict == "differs" else []}


def check_recipe(cfg: RC.TrainConfig, molecules: list[Path]) -> dict:
    """One recipe over the molecules: passed when no presentation of any molecule differs."""
    rng = np.random.default_rng(SEED)
    threads = torch.get_num_threads()
    torch.set_num_threads(THREADS)
    try:
        results = [check_molecule(m, cfg, rng) for m in molecules]
    finally:
        torch.set_num_threads(threads)
    return {"primitives": repr(cfg.primitives), "head": repr(head_of(cfg)), "passed": all(m["passed"] for m in results),
            "molecules": results}


def order_corpus(ids: list[str] | None = None, phosphorus: bool = False) -> list[Path]:
    """The test copies of the gate's molecules, with the phosphorus molecules for a recipe that has the slot (all, or those named;
    an unknown one is refused, and so is a phosphorus molecule named for a recipe without the slot)."""
    corpora = (ORDER_CORPUS, PHOSPHORUS_CORPUS) if phosphorus else (ORDER_CORPUS,)
    folders = sorted(p for corpus in corpora for p in corpus.iterdir() if p.is_dir())
    if ids is None:
        return folders
    by_id = {p.name: p for p in folders}
    without_slot = [i for i in ids if i in PHOSPHORUS_MOLECULES and not phosphorus]
    if without_slot:
        raise ValueError(f"{without_slot}: phosphorus molecules, and this recipe has no slot for phosphorus (--phosphorus)")
    unknown = [i for i in ids if i not in by_id]
    if unknown:
        raise ValueError(f"not in {', '.join(str(c) for c in corpora)}: {unknown}")
    return [by_id[i] for i in ids]


def failures(record: dict) -> list[str]:
    """One line per molecule of a recipe's record that differs: which kinds of presentation, and the inputs that differ."""
    lines = []
    for m in record["molecules"]:
        bad = [r for r in m["presentations"] if r["verdict"] == "differs"]
        if bad:
            kinds = sorted({r["kind"] for r in bad})
            inputs = sorted({k for r in bad for k in r["failing"]})
            lines.append(f"{m['name'] or m['id']}: {len(bad)} presentation(s) differ ({', '.join(kinds)}; {', '.join(inputs)})")
    return lines


def chain_problems(chain: Path, molecules: list[Path] | None = None) -> list[str]:
    """Why the trainings of a chain would see a molecule differently by how it is written; empty when every recipe passes."""
    try:
        recipes = chain_recipes(chain)
    except (OSError, ValueError, SystemExit) as e:   # a missing chain; pydantic's ValidationError is a ValueError; argparse exits
        return [f"{chain.name}: its training recipe cannot be read for the input check ({str(e).splitlines()[0] if str(e) else e!r}) "
                "(probes/input_invariance.py, TASKS 387)"]
    problems = []
    for cfg in recipes:
        if not cfg.use_analytic:
            problems.append(f"{chain.name}: a training without --use-analytic; the input check builds the analytic path's inputs and "
                            "cannot judge it (probes/input_invariance.py, TASKS 387)")
            continue
        record = check_recipe(cfg, molecules or order_corpus(phosphorus=cfg.phosphorus))
        if not record["passed"]:
            problems.append(f"{chain.name}: the training recipe with {cfg.primitives} builds other inputs for another writing of a "
                            f"molecule — {'; '.join(failures(record))} (probes/input_invariance.py, TASKS 387)")
    return problems


def declared_angle_choices(chain: Path) -> set[str]:
    """The `--angle-choice` values a chain's trainings name, read without parsing them (an old chain may name files this checkout lacks)."""
    return {argv[i + 1] for argv, _cwd in training_steps(chain) for i, a in enumerate(argv[:-1]) if a == "--angle-choice"}


def guarded_chains(runs: Path = PLAN / "probes" / "runs") -> list[Path]:
    """The chains whose training declares an order-invariant angle choice: CI and pre-commit hold each of them to the check."""
    return [c for c in sorted(runs.glob("*.json")) if declared_angle_choices(c) & set(ORDER_INVARIANT)]


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    which = ap.add_mutually_exclusive_group(required=True)
    which.add_argument("--chain", nargs="+", type=Path, help="chains whose training recipes are checked")
    which.add_argument("--guarded", action="store_true", help="every chain under probes/runs that declares an order-invariant angle choice")
    ap.add_argument("--molecules", nargs="+", help="ids in the order corpus (default: all, and the phosphorus molecules for a "
                                                   "recipe with the slot)")
    ap.add_argument("--out", type=Path, help="write the records here")
    a = ap.parse_args(argv)
    missing = [str(c) for c in (a.chain or []) if not c.is_file()]
    if missing:
        ap.error(f"no chain {missing}")
    return a


def main(argv: list[str] | None = None) -> int:
    a = parse_args(argv)
    chains = guarded_chains() if a.guarded else a.chain
    order_corpus(a.molecules, phosphorus=True)   # an unknown id is refused before a chain is read
    records, seen = {}, {}
    for chain in chains:
        recipes = chain_recipes(chain)
        if not recipes:
            raise SystemExit(f"{chain}: no step runs {TRAINER}")
        records[chain.name] = []
        for cfg in recipes:
            key = recipe_key(cfg)
            if key not in seen:                      # one recipe in several chains (a retrain and its release) is checked once
                seen[key] = check_recipe(cfg, order_corpus(a.molecules, phosphorus=cfg.phosphorus))
            rec = seen[key]
            records[chain.name].append(rec)
            print(f"{chain.name} {rec['primitives']}: {'PASS' if rec['passed'] else 'FAIL'}", flush=True)
            for line in failures(rec):
                print(f"  {line}", flush=True)
    if a.out:
        G.write_atomic(a.out, json.dumps(records, indent=1))
    return 0 if all(r["passed"] for recs in records.values() for r in recs) else 1


if __name__ == "__main__":
    sys.exit(main())
