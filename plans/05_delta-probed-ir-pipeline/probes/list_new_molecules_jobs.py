"""The molecules of the anchor list that the corpus lacks, as one host's batch of optimisation jobs (TASKS 342, 339).

Sixty-seven of the list of 600 have no manifest row: the fifty phosphorus molecules and seventeen named ones
(`probes/results_m1/anchor_ideal_2026-11-29/dft_owed/dft_owed_new.tsv`: name, smiles, class, atoms). They get the corpus's
own jobs (`corpus_opt_jobs.opt_job`: deck v1's B3LYP/6-31G* optimisation from the RDKit start geometry;
`probes/labels_batch_ccx53.sh` adds the analytic labels), layer "L", ids `L_<sha1(canonical SMILES)[:10]>` by the manifest's
rule, written by the rings' batch writer. As with the measured rings the manifest is left alone, so the results stay in their
batch folder until the step that gives these molecules their rows. A molecule whose canonical SMILES is a manifest row is
refused: it has a row already and belongs to the corpus queue.

    python probes/list_new_molecules_jobs.py --list probes/results_m1/anchor_ideal_2026-11-29/dft_owed/dft_owed_new.tsv \
        --host anc1 --server-root /root/dft3/molecules --threads 8 --memory-gb 6 --out probes/results_m1/list_new_dft_<date>
    … --only phosphinine --only phenylphosphine     a batch of the named molecules only (a smoke)
From Git Bash set MSYS_NO_PATHCONV=1: it rewrites an argument that starts with a slash, and --server-root is refused then.
"""
from __future__ import annotations

import argparse
import csv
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
import measured_rings_candidates as MR  # noqa: E402
from pool3_candidates import atom_counts, manifest_rows, sha  # noqa: E402
from rdkit import Chem  # noqa: E402

LAYER = "L"
LIST_NAME = "anchor list molecules without a manifest row (TASKS 342)"
COLUMNS = ("name", "smiles", "class", "atoms")


def listed(path: Path) -> list[dict]:
    """The list file's records; a file without the four columns is refused."""
    with path.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh, delimiter="\t")
        if tuple(reader.fieldnames or ()) != COLUMNS:
            raise SystemExit(f"{path}: columns {reader.fieldnames}, expected {list(COLUMNS)}")
        records = list(reader)
    short = [r for r in records if None in r.values() or None in r]
    if short:
        raise SystemExit(f"{path}: {len(short)} rows without exactly {len(COLUMNS)} columns, the first: {short[0]}")
    return records


def checked(record: dict, held: dict[str, str]) -> dict:
    """One record as a row for `corpus_opt_jobs.opt_job`; a record that is not a neutral closed-shell molecule outside the
    manifest with the atom count it states is refused."""
    name, smiles, atoms = record["name"], record["smiles"], record["atoms"]
    if not name or name != name.strip() or not smiles or not (atoms or "").isdigit():
        raise SystemExit(f"a record without a plain name, a SMILES and a whole number of atoms: {record}")
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        raise SystemExit(f"{name}: RDKit does not read the SMILES {smiles!r}")
    if Chem.GetFormalCharge(mol) != 0 or any(a.GetNumRadicalElectrons() for a in mol.GetAtoms()):
        raise SystemExit(f"{name} ({smiles}) is charged or a radical: layer {LAYER} is deck v1's neutral singlet")
    canonical = BM.canon(smiles)
    if canonical in held:
        raise SystemExit(f"{name} ({canonical}) is the manifest row {held[canonical]}: it belongs to the corpus queue")
    n_heavy, n_atoms = atom_counts(canonical)
    if n_atoms != int(atoms):
        raise SystemExit(f"{name}: the list says {atoms} atoms, its SMILES has {n_atoms}")
    return dict(id=f"{LAYER}_{sha(canonical)[:10]}", layer=LAYER, name=name, smiles=canonical, n_heavy=n_heavy, n_atoms=n_atoms)


def molecule_rows(records: list[dict], manifest: list[dict], only: list[str] | None = None) -> list[dict]:
    """The records as rows, smallest first. The whole list is checked before `only` keeps the named ones, so a batch of a
    few molecules is refused for a fault anywhere in the list."""
    held = {BM.canon(r["smiles"]): r["id"] for r in manifest if r["smiles"]}
    rows = [checked(record, held) for record in records]
    for key, what in (("name", "name"), ("id", "canonical SMILES")):
        if len({r[key] for r in rows}) != len(rows):
            raise SystemExit(f"two molecules of the list have one {what}")
    unknown = sorted(set(only or ()) - {r["name"] for r in rows})
    if unknown:
        raise SystemExit(f"--only names molecules the list does not hold: {unknown}")
    rows = [r for r in rows if not only or r["name"] in only]
    if not rows:
        raise SystemExit("the list holds no molecule: no batch is written")
    return sorted(rows, key=lambda r: (r["n_atoms"], r["id"]))


def refuse_folder(folder: str) -> None:
    """Refuse a workers' folder that is not an absolute POSIX path. The workers run on Linux, on a server or in the laptop's
    WSL; a drive path here is what Git Bash makes of a leading slash unless MSYS_NO_PATHCONV=1 is set."""
    if not folder.startswith("/") or folder.rstrip("/") == "":
        raise SystemExit(f"--server-root must be an absolute POSIX folder on the host, not {folder!r} "
                         "(from Git Bash, set MSYS_NO_PATHCONV=1 so that the path is not rewritten)")


def main(argv: list[str] | None = None) -> int:
    """Check the arguments, build the batch beside its place and move it there."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--list", required=True, type=Path, help="tab-separated: name, smiles, class, atoms")
    parser.add_argument("--host", required=True, help="the host's name; the batch goes to <out>/<host>")
    parser.add_argument("--server-root", required=True, help="absolute folder on the host that will hold <id>/")
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--threads", type=int, required=True)
    parser.add_argument("--memory-gb", type=int, required=True)
    parser.add_argument("--only", action="append", help="build this named molecule only; repeatable")
    parser.add_argument("--manifest", type=Path, default=M05 / "corpus" / "manifest.csv", help="read only")
    args = parser.parse_args(argv)
    refuse_folder(args.server_root)
    if not args.list.is_file():
        raise SystemExit(f"no list file {args.list}")
    if args.threads < 1 or args.memory_gb < 1:
        raise SystemExit("--threads and --memory-gb must be positive")
    staging = args.out.with_name(args.out.name + ".partial")
    if args.out.exists() or staging.exists():
        raise SystemExit(f"{args.out} or {staging} exists: a batch a host may be working on is not rewritten")
    rows = molecule_rows(listed(args.list), manifest_rows(args.manifest), args.only)
    deck = dict(json.loads(corpus_opt_jobs.DECK.read_text(encoding="utf-8")), threads=args.threads, memory_gb=args.memory_gb)
    MR.write_batch(staging / args.host, rows, deck, args.server_root.rstrip("/"), LIST_NAME)
    os.replace(staging, args.out)
    for row in rows:
        print(f"{row['id']}  {row['name']:<28} {row['smiles']:<30} {row['n_atoms']} atoms", flush=True)
    print(f"{len(rows)} jobs for {args.host} in {args.out / args.host}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
