"""The anharmonic step's error pooled per family over the two wider measurements of it (TASKS 211, amendment 2 of
`GoalGathering/notes/PreRegistration_2026-11-14_Printed_Band_Position.md`).

The printed bars are the step's rms on two target molecules, coronene and tetracene. Two later reads measured the same step on more
molecules: the scaffold-left-out read of the training molecules (x2* fitted without the molecule's scaffold; 31 unsubstituted
molecules and 7 substituted ones, `anharmonic_step_substituted_2026-11-20/prior`) and benzonitrile's own GVPT2 label
(`anharmonic_step_substituted_2026-11-20/read`). Coronene, a target, is in the unsubstituted group with x2* fitted on every
training molecule; tetracene, the other target, is in neither read (it has no corpus row). Each group's record holds its rms
over every mode of the family and the number of modes, so the rms over all modes together is exact from them:
sqrt(Σ nᵢ rmsᵢ² / Σ nᵢ).

Usage: python probes/anharmonic_pooled_bar.py [--out DIR]
"""
from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLAN = HERE.parent
SOURCE = Path("probes/results_m1/anharmonic_step_substituted_2026-11-20")
PRIOR = SOURCE / "prior" / "prior.json"
READ = SOURCE / "read" / "label_read.json"
OUT = Path("probes/results_m1/anharmonic_pooled_bar_2026-12-17")
FAMILIES = ("ring-ip", "other", "CH-oop", "CH-stretch")


@dataclass(frozen=True)
class Part:
    """One group's measurement of a family: how many molecules and modes, and the rms over those modes."""
    source: str
    molecules: int
    modes: int
    rms_cm: float


def pooled_rms(parts: list[Part]) -> float:
    """The rms over every mode of the parts together."""
    modes = sum(p.modes for p in parts)
    if not modes:
        raise ValueError("no modes to pool")
    return math.sqrt(sum(p.modes * p.rms_cm ** 2 for p in parts) / modes)


def parts_of(prior: dict, read: dict, family: str) -> list[Part]:
    """The family's measurements: each group of the scaffold-left-out read, and benzonitrile's label read."""
    molecules_with = {"substituted": sum(1 for m in prior["molecules"].values() if m["families"].get(family, {}).get("n")),
                      "unsubstituted": prior["groups"]["unsubstituted"]["molecules"]}
    out = [Part(f"scaffold-left-out read, {group}", molecules_with[group], rec[family]["modes"], rec[family]["pooled_rms_cm"])
           for group, rec in prior["groups"].items()]
    own = read["families"][family]
    out.append(Part("benzonitrile, its own GVPT2 label", 1, own["n"], own["rms_cm"]))
    return out


def pooled_record(prior: dict, read: dict) -> dict:
    """Per family: the parts, the pooled rms, the molecules and modes it rests on, and the bar printed until now."""
    families = {}
    for fa in FAMILIES:
        parts = parts_of(prior, read, fa)
        families[fa] = {"parts": [asdict(p) for p in parts], "pooled_cm": pooled_rms(parts),
                        "molecules": sum(p.molecules for p in parts), "modes": sum(p.modes for p in parts),
                        "printed_until_now_cm": prior["bars_cm"][fa]}
    return {"families": families}


def write(out: Path) -> dict:
    """Read the two records, write pooled_bar.json and RESULT.md into `out` (a temp file moved over each)."""
    prior = json.loads((PLAN / PRIOR).read_text(encoding="utf-8"))
    read = json.loads((PLAN / READ).read_text(encoding="utf-8"))
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=PLAN, capture_output=True, text=True, check=True).stdout.strip()
    record = {"written": datetime.now().strftime("%Y-%m-%d %H:%M"), "commit": commit, "script": "probes/anharmonic_pooled_bar.py",
              "sources": [PRIOR.as_posix(), READ.as_posix()]} | pooled_record(prior, read)
    out.mkdir(parents=True, exist_ok=True)
    lines = ["# The anharmonic step's error pooled per family", "",
             f"Written {record['written']} at {commit[:8]} by `probes/anharmonic_pooled_bar.py` from `{PRIOR.as_posix()}` and "
             f"`{READ.as_posix()}`. rms over every mode of the parts together, cm⁻¹.", "",
             "Molecules: the substituted ones holding a mode of the family, the whole unsubstituted group (31; a molecule of it may "
             "hold none of a family's modes — the record says how many held four or more, not how many held one), and benzonitrile.",
             "", "| family | pooled | molecules | modes | printed until now | parts (molecules / modes / rms) |", "|---|---|---|---|---|---|"]
    for fa, f in record["families"].items():
        parts = "; ".join(f"{p['source']}: {p['molecules']} / {p['modes']} / {p['rms_cm']:.2f}" for p in f["parts"])
        lines.append(f"| {fa} | {f['pooled_cm']:.2f} | {f['molecules']} | {f['modes']} | {f['printed_until_now_cm']} | {parts} |")
    for name, text in (("pooled_bar.json", json.dumps(record, indent=1) + "\n"), ("RESULT.md", "\n".join(lines) + "\n")):
        tmp = out / (name + ".tmp")
        tmp.write_text(text, encoding="utf-8")
        os.replace(tmp, out / name)
    return record


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", type=Path, default=PLAN / OUT, help="folder for pooled_bar.json and RESULT.md")
    record = write(ap.parse_args().out)
    for fa, f in record["families"].items():
        print(f"{fa}: pooled {f['pooled_cm']:.2f} cm-1 on {f['molecules']} molecules, {f['modes']} modes "
              f"(printed until now {f['printed_until_now_cm']})", flush=True)


if __name__ == "__main__":
    main()
