"""The training chemistry aromir derives from each bundled release's training list (charged sites, aromatic ring sizes).

    python training_chemistry.py <aromir checkout> v1.4 v1.5

aromir's own `domain._training_chemistry`, on each release's training.json, for the README's sentence on it. Read-only.
"""
import json
import sys
from pathlib import Path

from aromir import domain

checkout = Path(sys.argv[1])
for version in sys.argv[2:]:
    record = json.loads((checkout / "src" / "aromir" / "releases" / version / "training.json").read_text(encoding="utf-8"))
    sites, rings = domain._training_chemistry(tuple(record["trained_smiles"]))
    print(version, {str(site): str(shown) for site, shown in sites.items()}, "aromatic ring sizes", sorted(rings), flush=True)
