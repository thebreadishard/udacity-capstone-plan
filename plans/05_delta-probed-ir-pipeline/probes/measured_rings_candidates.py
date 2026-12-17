"""The single aromatic rings with measured gas-phase fundamentals that the corpus lacks, as one server's batch of optimisation
jobs (TASKS 336).

Fourteen five- and six-membered rings of C, H, N, O, S, 7 to 10 atoms, each with a published gas-phase set
(`GoalGathering/notes/Measured_Gas_Phase_Spectra_List_2026-11-28.md`): the molecules where a computed spectrum can be measured
against experiment mode by mode. No network of ours has seen them, and this script keeps it so by leaving the corpus alone:
the rings get **no manifest row**. Every route by which a molecule comes to train — the corpus queue, the batch merge, the anchor
plan, a release — starts from a manifest row, so without one the results stay in their batch folder. Whether a ring tests or
trains is fixed in TASKS 303's registration; entering the corpus is that step's, with its own guard.

The jobs are the corpus's own (`corpus_opt_jobs.opt_job`: deck v1's B3LYP/6-31G* optimisation from the RDKit start geometry;
`probes/labels_batch_ccx53.sh` adds the analytic labels), layer "M", ids `M_<sha1(canonical SMILES)[:10]>` by the manifest's
rule. A ring whose canonical SMILES is a manifest row is refused: it could sit in a training pool already. Tetrazole is in the
list as both tautomers: the measured set's source names 1H-tetrazole and gives the SMILES of 2H-tetrazole, so which one the
bands belong to is read from the source before either is compared.

    python probes/measured_rings_candidates.py --host anc2 --server-root /root/dft2/molecules --threads 4 --memory-gb 6 \
        --out probes/results_m1/measured_rings_dft_2026-11-28
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
M05 = HERE.parent / "modules" / "05_support_predictor"
sys.path.insert(0, str(M05 / "corpus"))
sys.path.insert(0, str(HERE))
import build_manifest as BM  # noqa: E402  (corpus scripts are not a package)
import corpus_opt_jobs  # noqa: E402
from pool3_candidates import atom_counts, manifest_rows, sha  # noqa: E402

LAYER = "M"
LIST_NAME = "measured single rings (TASKS 336)"
RINGS = {
    "furan": "c1ccoc1", "pyrrole": "c1cc[nH]c1", "thiophene": "c1ccsc1", "pyrazine": "c1cnccn1", "pyrimidine": "c1cncnc1",
    "pyridazine": "c1ccnnc1", "s-triazine": "c1ncncn1", "1,3-oxazole": "c1cocn1", "1,2-oxazole": "c1cnoc1",
    "thiazole": "c1cscn1", "imidazole": "c1c[nH]cn1", "pyrazole": "c1cn[nH]c1",
    "1H-tetrazole": "c1nnn[nH]1", "2H-tetrazole": "c1nn[nH]n1",
}


def ring_rows(manifest: list[dict]) -> list[dict]:
    """The rings as rows for `corpus_opt_jobs.opt_job`, smallest first; a ring the manifest holds is refused."""
    held = {BM.canon(r["smiles"]): r["id"] for r in manifest if r["smiles"]}
    rows = []
    for name, smiles in RINGS.items():
        canonical = BM.canon(smiles)
        if canonical in held:
            raise SystemExit(f"{name} ({canonical}) is the manifest row {held[canonical]}: it may train already")
        n_heavy, n_atoms = atom_counts(canonical)
        rows.append(dict(id=f"{LAYER}_{sha(canonical)[:10]}", layer=LAYER, name=name, smiles=canonical, n_heavy=n_heavy,
                         n_atoms=n_atoms))
    if len({r["id"] for r in rows}) != len(RINGS):
        raise SystemExit("two rings of the list have one canonical SMILES")
    return sorted(rows, key=lambda r: (r["n_atoms"], r["id"]))


def write_batch(folder: Path, rows: list[dict], deck: dict, server_root: str, list_name: str = LIST_NAME) -> None:
    """One host's batch as `probes/deploy_opt_batch.sh` takes it: molecules/<id>/job.json and ids.txt, smallest first."""
    (folder / "molecules").mkdir(parents=True)
    for row in rows:
        job = corpus_opt_jobs.opt_job(row, deck, f"{server_root}/{row['id']}",
                                      {"list": list_name, "name": row["name"], "smiles": row["smiles"]})
        if len(job["xyz_angstrom"]) != row["n_atoms"]:
            raise SystemExit(f"{row['name']}: {len(job['xyz_angstrom'])} atoms embedded, the SMILES has {row['n_atoms']}")
        (folder / "molecules" / row["id"]).mkdir()
        (folder / "molecules" / row["id"] / "job.json").write_text(json.dumps(job, indent=1), encoding="utf-8", newline="\n")
    (folder / "ids.txt").write_text(f"# {list_name}, smallest first\n" + "".join(r["id"] + "\n" for r in rows),
                                    encoding="utf-8", newline="\n")


def main(argv: list[str] | None = None) -> int:
    """Check the arguments, build the batch beside its place and move it there."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--host", required=True, help="the host name in tools/hosts.tsv; the batch goes to <out>/<host>")
    parser.add_argument("--server-root", required=True, help="absolute folder on the server that will hold <id>/")
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--threads", type=int, required=True)
    parser.add_argument("--memory-gb", type=int, required=True)
    parser.add_argument("--manifest", type=Path, default=M05 / "corpus" / "manifest.csv", help="read only")
    args = parser.parse_args(argv)
    if not args.server_root.startswith("/"):
        raise SystemExit(f"--server-root must be absolute on the server, not {args.server_root!r}")
    if args.threads < 1 or args.memory_gb < 1:
        raise SystemExit("--threads and --memory-gb must be positive")
    staging = args.out.with_name(args.out.name + ".partial")
    if args.out.exists() or staging.exists():
        raise SystemExit(f"{args.out} or {staging} exists: a batch a server may be working on is not rewritten")
    rows = ring_rows(manifest_rows(args.manifest))
    deck = dict(json.loads(corpus_opt_jobs.DECK.read_text(encoding="utf-8")), threads=args.threads, memory_gb=args.memory_gb)
    write_batch(staging / args.host, rows, deck, args.server_root)
    os.replace(staging, args.out)
    for row in rows:
        print(f"{row['id']}  {row['name']:<13} {row['smiles']:<12} {row['n_atoms']} atoms", flush=True)
    print(f"{len(rows)} jobs for {args.host} in {args.out / args.host}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
