"""The facts v1.5's hold-out descriptions state, read from its measurement networks' training record.

    python holdout_facts.py <plan folder>

(b): which trained molecules (neutral, or the neutral parent of a trained cation) contain fluorene's or fluoranthene's ring
system, as ../aromir_audit_answers_2026-11-18/scaffolds.py read them for v1.4. (a): whether any of the ten molecules of set 'a'
of the winner's evaluation record, or the neutral parent of a cation, is among the molecules the measurement networks trained on.
Read-only; run in WSL with aromir main on PYTHONPATH.
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

from aromir import admission
from rdkit import Chem

HERE = Path(__file__).resolve().parent
FLUORENE = Chem.MolFromSmarts("c1ccc2c(c1)Cc1ccccc1-2")
FLUORANTHENE = Chem.MolFromSmiles("c1ccc2c(c1)-c1cccc3cccc-2c13")


def main() -> None:
    plan = Path(sys.argv[1]).resolve()
    m05 = plan / "modules" / "05_support_predictor"
    record = json.loads((HERE / "release" / "measurement.json").read_text(encoding="utf-8"))
    trained = set(record["trained_smiles"])
    parents = set(record.get("cation_parent_smiles") or ())
    for label, ring in (("fluorene", FLUORENE), ("fluoranthene", FLUORANTHENE)):
        for name, pool in (("trained", trained), ("cation parents", parents)):
            hits = sorted(s for s in pool if Chem.MolFromSmiles(s).HasSubstructMatch(ring))
            print(f"(b) {label}: {len(hits)} {name}: {hits}", flush=True)
    with (m05 / "corpus" / "manifest.csv").open(newline="", encoding="utf-8") as handle:
        rows = {row["id"]: row for row in csv.DictReader(handle)}
    ten = list(json.loads((m05 / "out" / "v14" / "eval_winner_seed0.json").read_text(encoding="utf-8"))["a"]["per_molecule"])
    for molecule_id in ten:
        smiles = admission.standard_smiles(rows[molecule_id]["smiles"])
        print(f"(a) {molecule_id} {smiles}: trained {smiles in trained}, a trained cation's parent {smiles in parents}", flush=True)


if __name__ == "__main__":
    main()
