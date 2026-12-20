"""The ideal list of coupled-cluster anchors by the supervisor's criteria (TASKS 339; the user, 28 Nov 2026: 'laten we een lijst
van 600 maken, beredeneerd, de ideale lijst').

Scope: neutral closed-shell molecules of C, H, N, O, P and S (phosphorus since 29 Nov 2026, the user: as the other
elements the supervisor named; no corpus row holds it, so its classes are the named PHOSPHORUS_ENTRIES), one fragment,
no atom with a formal charge (nitro groups and N-oxides are left out with it), with an aromatic ring of five atoms or more
or a quinone ring; fluorine and chlorine are out (the supervisor, 25 Nov 2026). The fourteen rings of the
measured yardstick are never anchors: a test molecule is not trained on
(GoalGathering/notes/Draft_2026-11-28_Registration_Measured_Yardstick.md). Their substituted relatives are listed and counted
in the report — whether they may be trained on is a decision this tool does not take.

How a class is filled, in this order:
1. what we have or are making (the registry's carried anchors and the ids of --making), whatever its form;
2. depth: named molecules above the breadth limit, the cheapest first, a fixed number over all classes, up to the depth
   limit or the class's own (ListPlan.class_depth_limits: an aromatic hydrocarbon to 400 functions, so that the class's
   quota can be filled at all — few small ones exist; the user, 20 Dec 2026);
3. named molecules within the breadth limit — the corpus's named layers and NEW_ENTRIES, by structure and not by row, so a
   named molecule that the corpus holds under a generator's name counts as named;
4. generated molecules by size band — a share of the open places per band — the ring scaffolds taking turns inside a band, so
   that no scaffold fills a class; in a band the molecules of one kind (one hetero element, one kind of carbonyl) are placed
   first, mixed ones only in the places they leave. A generated molecule must have a finished or pending corpus row, no
   hydroxy or mercapto group ortho or para to a pyridine-type nitrogen of its own ring (its tautomer is a different
   molecule), and rings of five or six atoms only — which leaves the corpus's substituted azulenes and biphenylenes (about
   80 molecules, 28 Nov 2026) for later; their parents are named and listed.
Named molecules are taken plain first, then the cheaper first.
Places a class cannot fill go to the classes of ListPlan.overflow; with the named entries of 20 Dec 2026 every class
reaches its quota and nothing overflows. A named molecule above the breadth limit that the depth count leaves out is
reported, never dropped silently.

Prices are estimates. CC/DZ: anchor_plan.anchor_hours times 1.3, the median 1.27 of wave 1's measured hours over the rule's
on eight anchors (0.69 to 1.59), on sixteen cores. The MP2 basis step: 6 N ano-pVQZ gradients as four-thread psi4 jobs, a
power law in the ano-pVQZ functions through three wall times (thiazole 450 s at 369, four threads; pyridine 831 s at 480,
eight threads; naphthalene 2,108 s at 790, eight threads on the laptop: exponents 2.0 to 2.3, the highest taken). That
eight threads are no faster than four is assumed, from one pair on one machine: thiazole's row took 902 s with four
threads and 2,360 s with sixteen (anc2, 28 Nov 2026); if eight threads did help, the MP2 share, about a sixth of the total,
doubles. Its cc-pVDZ leg, minutes, is not counted. Both prices are extrapolations for the large molecules: the CC rule's
fifth power from about 190 to 396 cc-pVDZ functions (coronene), the MP2 law from 790 to 1,680 ano-pVQZ functions.

    python probes/anchor_ideal_list.py <out dir> [--making <file of ids, one per line>]
"""
from __future__ import annotations

import argparse
import csv
import dataclasses
import json
import os
import sys
from collections import defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from itertools import pairwise
from pathlib import Path

from rdkit import Chem, RDLogger
from rdkit.Chem.Scaffolds import MurckoScaffold

sys.path.insert(0, str(Path(__file__).resolve().parent))
import anchor_plan as AP

PLAN = Path(__file__).resolve().parents[1]
REGISTRY = PLAN / "modules" / "05_support_predictor" / "out" / "ANCHORS_STATUS.json"
ALLOWED_ELEMENTS = frozenset({"H", "C", "N", "O", "P", "S"})
HETERO = frozenset({"N", "O", "P", "S"})
# thiazole 369, pyridine 480 (psi4's counts, 28 Nov 2026); phosphorus is taken as sulfur, its neighbour in the row, and was
# not counted by a program
ANO_PVQZ_FUNCTIONS = {"H": 30, "C": 55, "N": 55, "O": 55, "P": 59, "S": 59}
SKIPPED_LAYERS = frozenset({"C", "P3c"})          # QM9; the cations
NAMED_LAYERS = frozenset({"A", "T", "D"})         # the corpus's molecules from the literature
UNUSABLE_STATUS = frozenset({"failed", "moved"})  # a corpus row whose DFT failed, or that left the corpus
PLAIN_RING_SIZES = frozenset({5, 6})
MIN_AROMATIC_RING = 5                             # rdkit calls cyclopropenone aromatic; it is not a ring we mean
ALDEHYDE = Chem.MolFromSmarts("[CX3H1](=O)[#6]")
ACID_LIKE = Chem.MolFromSmarts("[#6](=O)[#8,#7,#16]")        # acids, esters, amides, lactones, lactams, thioesters
CARBONYL = Chem.MolFromSmarts("[#6]=O")
RING_CARBONYL = Chem.MolFromSmarts("[#6;R]=O")
# lactim / lactam, thiol / thione: the hydrogen can move to a pyridine-type nitrogen ortho, or para in the same six-ring
MOBILE_H = [Chem.MolFromSmarts(s) for s in ("[OX2H,SX2H]c:[nX2]", "[OX2H,SX2H]c1:c:c:[nX2]:c:c:1")]
KETONE = Chem.MolFromSmarts("[#6][CX3](=O)[#6]")
YARDSTICK_RINGS = (   # probes/measured_rings_candidates.py's RINGS; a test pins the two as equal
    "c1ccoc1", "c1cc[nH]c1", "c1ccsc1", "c1cnccn1", "c1cncnc1", "c1ccnnc1", "c1ncncn1", "c1cocn1", "c1cnoc1", "c1cscn1",
    "c1c[nH]cn1", "c1cn[nH]c1", "c1nnn[nH]1", "c1nn[nH]n1")
QUOTAS = {   # 600 in all. The supervisor's weights: hydrocarbons and nitrogen first, carbonyl as its own question (aldehydes
             # and quinones), sulfur least; aromatic hydrocarbons and quinones are set by how many exist at this size.
             # Phosphorus: the fifty named entries, its places taken from nitrogen in ring (30), the aldehydes (10) and
             # the hydrocarbons with a side group (10)
    "aromatic hydrocarbon": 30, "hydrocarbon with side group": 65, "nitrogen in ring": 110, "nitrogen side group": 75,
    "carbonyl: aldehyde": 60, "carbonyl: quinone": 10, "carbonyl: ring ketone": 15, "carbonyl: ketone": 15,
    "carbonyl: other": 20, "oxygen in ring": 45, "oxygen side group": 45, "sulfur in ring": 40, "sulfur side group": 20,
    "phosphorus in ring": 30, "phosphorus side group": 20}
OVERFLOW = ("nitrogen in ring", "hydrocarbon with side group")   # the cheaper class first
NEW_ENTRIES = {   # named molecules that may be missing from the corpus: larger PAHs, quinones, the detected cyano-PAHs
    "anthracene": "c1ccc2cc3ccccc3cc2c1", "phenanthrene": "c1ccc2c(c1)ccc1ccccc12", "pyrene": "c1cc2ccc3cccc4ccc(c1)c2c34",
    "fluoranthene": "c1ccc2c(c1)-c1cccc3cccc-2c13", "acenaphthylene": "C1=Cc2cccc3cccc1c23",
    "tetracene": "c1ccc2cc3cc4ccccc4cc3cc2c1", "chrysene": "c1ccc2c(c1)ccc1c3ccccc3ccc21",
    "triphenylene": "c1ccc2c(c1)c1ccccc1c1ccccc21", "benz[a]anthracene": "c1ccc2cc3c(ccc4ccccc43)cc2c1",
    "indene": "C1C=Cc2ccccc12", "fluorene": "C1c2ccccc2-c2ccccc12", "acenaphthene": "C1Cc2cccc3cccc1c23",
    "1-methylnaphthalene": "Cc1cccc2ccccc12", "2-methylnaphthalene": "Cc1ccc2ccccc2c1",
    "1-ethynylnaphthalene": "C#Cc1cccc2ccccc12", "2-ethynylnaphthalene": "C#Cc1ccc2ccccc2c1",
    "p-benzoquinone": "O=C1C=CC(=O)C=C1", "o-benzoquinone": "O=C1C=CC=CC1=O", "1,4-naphthoquinone": "O=C1C=CC(=O)c2ccccc12",
    "1,2-naphthoquinone": "O=C1C=Cc2ccccc2C1=O", "9,10-anthraquinone": "O=C1c2ccccc2C(=O)c2ccccc12",
    "9,10-phenanthrenequinone": "O=C1C(=O)c2ccccc2-c2ccccc12", "acenaphthoquinone": "O=C1C(=O)c2cccc3cccc1c23",
    "fluorenone": "O=C1c2ccccc2-c2ccccc12", "phenalenone": "O=C1C=Cc2cccc3cccc1c23", "1-indanone": "O=C1CCc2ccccc12",
    "tropone": "O=c1cccccc1", "anthrone": "O=C1c2ccccc2Cc2ccccc12", "xanthone": "O=c1c2ccccc2oc2ccccc12",
    "chromone": "O=c1ccoc2ccccc12", "coumarin": "O=c1ccc2ccccc2o1", "benzaldehyde": "O=Cc1ccccc1",
    "1-naphthaldehyde": "O=Cc1cccc2ccccc12", "2-naphthaldehyde": "O=Cc1ccc2ccccc2c1",
    "9-anthracenecarbaldehyde": "O=Cc1c2ccccc2cc2ccccc12", "phthalaldehyde": "O=Cc1ccccc1C=O",
    "terephthalaldehyde": "O=Cc1ccc(C=O)cc1", "acetophenone": "CC(=O)c1ccccc1", "benzophenone": "O=C(c1ccccc1)c1ccccc1",
    "1-acetonaphthone": "CC(=O)c1cccc2ccccc12", "2-acetonaphthone": "CC(=O)c1ccc2ccccc2c1",
    "1-cyanonaphthalene": "N#Cc1cccc2ccccc12", "2-cyanonaphthalene": "N#Cc1ccc2ccccc2c1",
    "9-cyanoanthracene": "N#Cc1c2ccccc2cc2ccccc12", "9-cyanophenanthrene": "N#Cc1cc2ccccc2c2ccccc12",
    "2-cyanoindene": "N#CC1=Cc2ccccc2C1", "1-cyanopyrene": "N#Cc1ccc2ccc3cccc4ccc1c2c34",
    "1-aminonaphthalene": "Nc1cccc2ccccc12", "2-aminonaphthalene": "Nc1ccc2ccccc2c1",
    "carbazole": "c1ccc2c(c1)[nH]c1ccccc12", "acridine": "c1ccc2nc3ccccc3cc2c1", "phenanthridine": "c1ccc2c(c1)cnc1ccccc12",
    "phenazine": "c1ccc2nc3ccccc3nc2c1", "1,10-phenanthroline": "c1cnc2c(c1)ccc1cccnc12",
    "benzo[h]quinoline": "c1ccc2c(c1)ccc1cccnc12", "dibenzofuran": "c1ccc2c(c1)oc1ccccc12", "benzofuran": "c1ccc2occc2c1",
    "1-naphthol": "Oc1cccc2ccccc12", "2-naphthol": "Oc1ccc2ccccc2c1", "dibenzothiophene": "c1ccc2c(c1)sc1ccccc12",
    "benzothiophene": "c1ccc2sccc2c1", "thianthrene": "c1ccc2c(c1)Sc1ccccc1S2",
    # the entries that fill the aromatic hydrocarbons, the quinones and the ring ketones; each structure is the one a public
    # name resolver gives for the name (NIH CACTUS; 2,3-benzotropone as 5H-benzo[7]annulen-5-one; corannulene on PubChem)
    "benzo[c]phenanthrene": "c1ccc2c(c1)ccc1ccc3ccccc3c12", "benzo[ghi]fluoranthene": "c1cc2ccc3ccc4cccc5c4c3c2c5c1",
    "benzo[a]pyrene": "c1ccc2c(c1)cc1ccc3cccc4ccc2c1c34", "benzo[e]pyrene": "c1ccc2c(c1)c1cccc3ccc4cccc2c4c13",
    "perylene": "c1cc2cccc3c4cccc5cccc(c(c1)c23)c54", "benzo[b]fluoranthene": "c1ccc2c(c1)cc1c3ccccc3c3cccc2c13",
    "benzo[j]fluoranthene": "c1ccc2c(c1)ccc1c2-c2cccc3cccc-1c23", "benzo[k]fluoranthene": "c1ccc2cc3c(cc2c1)-c1cccc2cccc-3c12",
    "corannulene": "c1cc2ccc3ccc4ccc5ccc1c1c2c3c4c51", "benzo[ghi]perylene": "c1cc2ccc3ccc4ccc5cccc6c(c1)c2c3c4c56",
    "anthanthrene": "c1cc2ccc3cc4cccc5ccc6cc(c1)c2c3c6c54", "indeno[1,2,3-cd]pyrene": "c1ccc2c(c1)-c1ccc3ccc4cccc5cc-2c1c3c45",
    "pentacene": "c1ccc2cc3cc4cc5ccccc5cc4cc3cc2c1", "picene": "c1ccc2c(c1)ccc1c2ccc2c3ccccc3ccc21",
    "dibenz[a,h]anthracene": "c1ccc2c(c1)ccc1cc3c(ccc4ccccc43)cc21", "dibenz[a,c]anthracene": "c1ccc2cc3c4ccccc4c4ccccc4c3cc2c1",
    "coronene": "c1cc2ccc3ccc4ccc5ccc6ccc1c1c2c3c4c5c61",
    "1,4-anthraquinone": "O=C1C=CC(=O)c2cc3ccccc3cc12", "1,2-anthraquinone": "O=C1C=Cc2cc3ccccc3cc2C1=O",
    "pyrene-4,5-dione": "O=C1C(=O)c2cccc3ccc4cccc1c4c23",
    "1-indenone": "O=C1C=Cc2ccccc12", "2-indanone": "O=C1Cc2ccccc2C1", "1,3-indandione": "O=C1CC(=O)c2ccccc12",
    "1-tetralone": "O=C1CCCc2ccccc12", "4,5-benzotropone": "O=c1ccc2ccccc2cc1", "2,3-benzotropone": "O=c1ccccc2ccccc12",
    "1-acenaphthenone": "O=C1Cc2cccc3cccc1c23", "4H-cyclopenta[def]phenanthren-4-one": "O=C1c2cccc3ccc4cccc1c4c23",
    "dibenzosuberenone": "O=C1c2ccccc2C=Cc2ccccc12", "benzanthrone": "O=C1c2ccccc2-c2cccc3cccc1c23"}
PHOSPHORUS_ENTRIES = {   # the corpus holds no phosphorus (29 Nov 2026), so both classes are these structures and nothing else:
    # phosphinines and phospholes with the side groups of the hydrocarbon classes, their benzo-fused forms; aryl, benzyl and
    # styryl phosphines and two phosphaalkynes. Trivalent phosphorus only (a test holds it): a phosphine oxide or a
    # phosphonate also holds oxygen and is not listed. The phospholes are listed knowingly: RDKit calls their ring
    # aromatic, the real ones are pyramidal at phosphorus and weakly aromatic at most, and a 1H-phosphole can shift its
    # hydrogen to carbon — the anchor is the Hessian at the listed structure's minimum, as for every other entry. All
    # fifty lie within the breadth limit, so none depends on a depth place.
    "phosphinine": "c1ccpcc1", "2-methylphosphinine": "Cc1ccccp1", "3-methylphosphinine": "Cc1cccpc1",
    "4-methylphosphinine": "Cc1ccpcc1", "2,6-dimethylphosphinine": "Cc1cccc(C)p1", "2,4,6-trimethylphosphinine": "Cc1cc(C)pc(C)c1",
    "2-ethylphosphinine": "CCc1ccccp1", "2-vinylphosphinine": "C=Cc1ccccp1", "2-ethynylphosphinine": "C#Cc1ccccp1",
    "4-ethynylphosphinine": "C#Cc1ccpcc1", "1,3-diphosphinine": "c1cpcpc1", "1,4-diphosphinine": "c1cpccp1",
    "1,3,5-triphosphinine": "c1pcpcp1", "1H-phosphole": "c1cc[pH]c1", "1-methylphosphole": "Cp1cccc1",
    "2-methyl-1H-phosphole": "Cc1ccc[pH]1", "3-methyl-1H-phosphole": "Cc1cc[pH]c1", "2,5-dimethyl-1H-phosphole": "Cc1ccc(C)[pH]1",
    "3,4-dimethyl-1H-phosphole": "Cc1c[pH]cc1C", "1H-phosphindole": "c1ccc2[pH]ccc2c1", "1-methylphosphindole": "Cp1ccc2ccccc21",
    "2H-isophosphindole": "c1ccc2c[pH]cc2c1", "phosphinoline": "c1ccc2pcccc2c1", "isophosphinoline": "c1ccc2cpccc2c1",
    "2-methylphosphinoline": "Cc1ccc2ccccc2p1", "5H-benzo[b]phosphindole": "c1ccc2c(c1)[pH]c1ccccc12",
    "acridophosphine": "c1ccc2pc3ccccc3cc2c1", "2-phenylphosphinine": "c1ccc(-c2ccccp2)cc1",
    "4-phenylphosphinine": "c1ccc(-c2ccpcc2)cc1", "1-phenylphosphole": "c1ccc(-p2cccc2)cc1",
    "phenylphosphine": "Pc1ccccc1", "methylphenylphosphine": "CPc1ccccc1", "dimethylphenylphosphine": "CP(C)c1ccccc1",
    "benzylphosphine": "PCc1ccccc1", "2-tolylphosphine": "Cc1ccccc1P", "3-tolylphosphine": "Cc1cccc(P)c1",
    "4-tolylphosphine": "Cc1ccc(P)cc1", "1,2-phenylenediphosphine": "Pc1ccccc1P", "1,4-phenylenediphosphine": "Pc1ccc(P)cc1",
    "1-naphthylphosphine": "Pc1cccc2ccccc12", "2-naphthylphosphine": "Pc1ccc2ccccc2c1", "diphenylphosphine": "c1ccc(Pc2ccccc2)cc1",
    "phenylphosphaethyne": "P#Cc1ccccc1", "mesitylphosphaethyne": "Cc1cc(C)c(C#P)c(C)c1",
    "(E)-styrylphosphine": "P/C=C/c1ccccc1",
    "2,6-dimethylphenylphosphine": "Cc1cccc(C)c1P", "mesitylphosphine": "Cc1cc(C)c(P)c(C)c1",
    "ethylphenylphosphine": "CCPc1ccccc1", "4-ethylphenylphosphine": "CCc1ccc(P)cc1", "2-ethylphenylphosphine": "CCc1ccccc1P"}
NEW_ENTRIES.update(PHOSPHORUS_ENTRIES)


@dataclass(frozen=True)
class Prices:
    """How an anchor is priced; every number is an estimate named in the module docstring."""
    cc_factor: float = 1.3
    cores: int = 16
    mp2_seconds: float = 450.0
    mp2_reference_functions: int = 369
    mp2_exponent: float = 2.3
    mp2_threads: int = 4

    def core_hours(self, atoms: int, functions: int, ano_functions: int) -> float:
        """Core-hours of one anchor: the CC/DZ Hessian on `cores` cores plus 6 N ano-pVQZ MP2 gradients."""
        cc = self.cores * self.cc_factor * AP.anchor_hours(atoms, functions)
        gradient = self.mp2_seconds * (ano_functions / self.mp2_reference_functions) ** self.mp2_exponent
        return cc + 6 * atoms * gradient * self.mp2_threads / 3600


@dataclass(frozen=True)
class ListPlan:
    """The list's shape. Bands are (largest cc-pVDZ function count, share of a class's generated places), smallest first."""
    quotas: Mapping[str, int] = field(default_factory=lambda: dict(QUOTAS))
    bands: tuple[tuple[int, float], ...] = ((150, 0.35), (200, 0.40), (250, 0.25))
    depth_limit: int = 315
    class_depth_limits: Mapping[str, int] = field(default_factory=lambda: {"aromatic hydrocarbon": 400})
    depth_count: int = 40   # 39 named molecules lie above the breadth limit and within reach (20 Dec 2026)
    overflow: tuple[str, ...] = OVERFLOW

    def __post_init__(self) -> None:
        limits = [limit for limit, _ in self.bands]
        if limits != sorted(set(limits)) or abs(sum(share for _, share in self.bands) - 1.0) > 1e-9:
            raise ValueError(f"bands must rise and their shares sum to one: {self.bands}")
        if self.depth_limit <= self.breadth_limit or self.depth_count < 0 or min(self.quotas.values()) < 0:
            raise ValueError(f"depth must lie above the breadth limit and counts be non-negative: {self}")
        if any(limit <= self.depth_limit for limit in self.class_depth_limits.values()):
            raise ValueError("a class's own depth must lie above the depth limit (the report's size buckets rise): "
                             f"{self.class_depth_limits}")
        unknown = (set(self.quotas) | set(self.overflow) | set(self.class_depth_limits)) - set(QUOTAS)
        if unknown or not set(self.overflow) <= set(self.quotas):
            raise ValueError(f"a class this tool does not know, or an overflow class without a quota: {sorted(unknown)}, {self.overflow}")

    @property
    def breadth_limit(self) -> int:
        return self.bands[-1][0]

    @property
    def total(self) -> int:
        return sum(self.quotas.values())

    def reach(self, kind: str) -> int:
        """The largest molecule of this class that may be listed, in cc-pVDZ functions."""
        return self.class_depth_limits.get(kind, self.depth_limit)


@dataclass(frozen=True)
class Candidate:
    """One molecule that may become an anchor. `plain`: one hetero element and one kind of carbonyl at most. `eligible`: may be
    chosen as a generated molecule (plain rings, a usable corpus row, no mobile hydrogen)."""
    mol_id: str
    name: str
    smiles: str
    canonical: str
    layer: str
    status: str
    kind: str
    atoms: int
    functions: int
    core_hours: float
    scaffold: str
    plain: bool
    eligible: bool
    named: bool = False

    @property
    def order(self) -> tuple[bool, float, str]:
        return (not self.plain, self.core_hours, self.mol_id)


def in_scope(mol: Chem.Mol) -> bool:
    """One neutral closed-shell fragment of the allowed elements without a charged atom."""
    atoms = mol.GetAtoms()
    return (len(Chem.GetMolFrags(mol)) == 1 and {a.GetSymbol() for a in atoms} <= ALLOWED_ELEMENTS
            and not any(a.GetFormalCharge() or a.GetNumRadicalElectrons() for a in atoms))


def quinone_rings(mol: Chem.Mol) -> list[tuple[int, ...]]:
    """The conjugated all-carbon rings of five atoms or more with two or more ring carbonyls: every ring atom is sp2, so a
    saturated diketone (cyclohexane-1,4-dione, indane-1,3-dione) is not one."""
    carbonyl = {match[0] for match in mol.GetSubstructMatches(RING_CARBONYL)}
    sp2 = Chem.HybridizationType.SP2
    return [ring for ring in mol.GetRingInfo().AtomRings()
            if len(ring) >= MIN_AROMATIC_RING and len(carbonyl & set(ring)) >= 2
            and all(mol.GetAtomWithIdx(i).GetSymbol() == "C" and mol.GetAtomWithIdx(i).GetHybridization() == sp2 for i in ring)]


def classify(mol: Chem.Mol) -> str | None:
    """Return the molecule's class, the most specific first, or None when it is out of scope."""
    if not in_scope(mol):
        return None
    aromatic = any(len(ring) >= MIN_AROMATIC_RING and all(mol.GetAtomWithIdx(i).GetIsAromatic() for i in ring)
                   for ring in mol.GetRingInfo().AtomRings())
    quinone = bool(quinone_rings(mol))
    if not aromatic and not quinone:
        return None
    if quinone:
        return "carbonyl: quinone"
    return _carbonyl_class(mol) or _element_class(mol)


def _carbonyl_class(mol: Chem.Mol) -> str | None:
    ring_carbons = {match[0] for match in mol.GetSubstructMatches(RING_CARBONYL)}
    if ring_carbons:
        rings = [ring for ring in mol.GetRingInfo().AtomRings() if ring_carbons & set(ring)]
        hetero_ring = any(mol.GetAtomWithIdx(i).GetSymbol() != "C" for ring in rings for i in ring)
        return "carbonyl: other" if hetero_ring else "carbonyl: ring ketone"
    if mol.HasSubstructMatch(ALDEHYDE):
        return "carbonyl: aldehyde"
    if mol.HasSubstructMatch(ACID_LIKE):
        return "carbonyl: other"
    if mol.HasSubstructMatch(KETONE):
        return "carbonyl: ketone"
    return "carbonyl: other" if mol.HasSubstructMatch(CARBONYL) else None   # ketenes, isocyanates


def _element_class(mol: Chem.Mol) -> str:
    heavy = {a.GetSymbol() for a in mol.GetAtoms()} - {"H"}
    if heavy == {"C"}:
        return "aromatic hydrocarbon" if all(a.GetIsAromatic() for a in mol.GetAtoms()) else "hydrocarbon with side group"
    in_rings = {a.GetSymbol() for a in mol.GetAtoms() if a.IsInRing()}
    # the rarer element names the class: a molecule with phosphorus and sulfur fills a phosphorus place, as one with sulfur
    # and oxygen fills a sulfur place
    if "P" in heavy:
        return "phosphorus in ring" if "P" in in_rings else "phosphorus side group"
    if "S" in heavy:
        return "sulfur in ring" if "S" in in_rings else "sulfur side group"
    if "O" in heavy:
        return "oxygen in ring" if "O" in in_rings else "oxygen side group"
    return "nitrogen in ring" if "N" in in_rings else "nitrogen side group"


def is_plain(mol: Chem.Mol) -> bool:
    """One hetero element at most, and one kind of carbonyl at most (aldehyde, acid-like, ketone)."""
    carbonyl = {match[0] for match in mol.GetSubstructMatches(CARBONYL)}
    aldehyde = {match[0] for match in mol.GetSubstructMatches(ALDEHYDE)}
    acid_like = {match[0] for match in mol.GetSubstructMatches(ACID_LIKE)}
    kinds = [bool(aldehyde), bool(acid_like), bool(carbonyl - aldehyde - acid_like)]
    return len({a.GetSymbol() for a in mol.GetAtoms()} & HETERO) <= 1 and sum(kinds) <= 1


def eligible_structure(mol: Chem.Mol) -> bool:
    """Rings of five or six atoms only, and no mobile hydrogen written in its minor form (a hydroxy- or mercapto-azine).
    Shared with the cation list (probes/cation_list_by_kind.py): what the anchor list refuses, that list refuses too."""
    return ({len(ring) for ring in mol.GetRingInfo().AtomRings()} <= PLAIN_RING_SIZES
            and not any(mol.HasSubstructMatch(p) for p in MOBILE_H))


def candidate(row: Mapping[str, str], prices: Prices) -> Candidate | None:
    """Return the candidate of one manifest-like row (id, name, smiles, layer, status), or None when it is out of scope.
    An unreadable SMILES is an error, not a molecule to skip."""
    mol = Chem.MolFromSmiles(row["smiles"]) if row["smiles"] else None
    if mol is None:
        raise ValueError(f"{row['id']}: unreadable SMILES {row['smiles']!r}")
    kind = classify(mol)
    if kind is None:
        return None
    with_h = Chem.AddHs(mol)
    atoms, functions = with_h.GetNumAtoms(), AP.basis_functions(row["smiles"])
    ano = sum(ANO_PVQZ_FUNCTIONS[a.GetSymbol()] for a in with_h.GetAtoms())
    eligible = eligible_structure(mol) and row["status"] not in UNUSABLE_STATUS
    return Candidate(row["id"], row["name"], row["smiles"], Chem.MolToSmiles(mol), row["layer"], row["status"], kind, atoms,
                     functions, prices.core_hours(atoms, functions, ano), MurckoScaffold.MurckoScaffoldSmiles(mol=mol),
                     is_plain(mol), eligible)


def _rank(c: Candidate | None, have: frozenset[str]) -> tuple[int, int]:
    """Which of two rows of one molecule is kept: what we have, then a finished row, then a pending one, then a new entry;
    a named layer before a generated one."""
    if c is None:
        return (9, 9)
    state = 0 if c.mol_id in have else {"done": 1, "not in corpus": 3}.get(c.status, 2)
    return (state, 0 if c.layer in NAMED_LAYERS else 1)


def pool(rows: Iterable[Mapping[str, str]], prices: Prices, have: frozenset[str]) -> dict[str, Candidate]:
    """One candidate per canonical SMILES (see _rank), named by structure. Left out: the yardstick's rings, the skipped layers,
    and unusable corpus rows that we do not have."""
    kept_out = {Chem.MolToSmiles(Chem.MolFromSmiles(s)) for s in YARDSTICK_RINGS}
    new_rows = [{"id": f"NEW_{name}", "name": name, "smiles": smiles, "layer": "new", "status": "not in corpus"}
                for name, smiles in NEW_ENTRIES.items()]
    found: dict[str, Candidate] = {}
    names: dict[str, str] = {}
    for row in [r for r in rows if r["layer"] not in SKIPPED_LAYERS] + new_rows:
        c = candidate(row, prices)
        if c is None:
            if row["layer"] == "new":
                raise SystemExit(f"new entry {row['name']} is out of scope: {row['smiles']}")
            continue
        if c.layer == "new" or (c.layer in NAMED_LAYERS and c.canonical not in names):
            names[c.canonical] = c.name
        usable = c.status not in UNUSABLE_STATUS or c.mol_id in have
        if usable and c.canonical not in kept_out and _rank(c, have) < _rank(found.get(c.canonical), have):
            found[c.canonical] = c
    return {key: dataclasses.replace(c, named=True, name=names[key]) if key in names else c for key, c in found.items()}


def take_turns(members: list[Candidate], places: int) -> list[Candidate]:
    """Up to `places` members: the scaffolds, ordered by their first molecule, each give their next in turn (Candidate.order)."""
    by_scaffold: dict[str, list[Candidate]] = defaultdict(list)
    for c in sorted(members, key=lambda c: c.order):
        by_scaffold[c.scaffold].append(c)
    queues = sorted(by_scaffold.values(), key=lambda q: q[0].order)
    taken: list[Candidate] = []
    while len(taken) < places and any(queues):
        for q in queues:
            if q and len(taken) < places:
                taken.append(q.pop(0))
    return taken


def plain_first(members: list[Candidate], places: int) -> list[Candidate]:
    """Up to `places` members: the plain ones by turns of their scaffolds, mixed ones only in the places they leave."""
    taken = take_turns([c for c in members if c.plain], places)
    return taken + take_turns([c for c in members if not c.plain], places - len(taken))


def fill_class(members: list[Candidate], quota: int, plan: ListPlan, have: frozenset[str], depth: list[Candidate]) -> list[Candidate]:
    """The class's anchors in the docstring's order. What we have is kept whole; beyond it, never more than the quota."""
    chosen = [c for c in members if c.mol_id in have]
    chosen += [c for c in depth if c not in chosen][:max(0, quota - len(chosen))]
    rest = sorted((c for c in members if c not in chosen and c.functions <= plan.breadth_limit), key=lambda c: c.order)
    chosen += [c for c in rest if c.named][:max(0, quota - len(chosen))]
    generated = [c for c in rest if c.eligible and c not in chosen]
    open_places, lower = max(0, quota - len(chosen)), 0
    for limit, share in plan.bands:
        band = [c for c in generated if lower < c.functions <= limit and c not in chosen]
        chosen += plain_first(band, max(0, min(round(share * open_places), quota - len(chosen))))
        lower = limit
    return chosen + plain_first([c for c in generated if c not in chosen], max(0, quota - len(chosen)))   # a thin band's places


def deep_named(candidates: Mapping[str, Candidate], plan: ListPlan, have: frozenset[str]) -> list[Candidate]:
    """The named molecules above the breadth limit and within their class's reach that we do not have, the cheapest first.
    The first ListPlan.depth_count of them are the depth; the rest are left out and reported."""
    return sorted((c for c in candidates.values() if c.named and plan.breadth_limit < c.functions <= plan.reach(c.kind)
                   and c.mol_id not in have and c.kind in plan.quotas), key=lambda c: c.order)


def choose(candidates: Mapping[str, Candidate], plan: ListPlan, have: frozenset[str]) -> dict[str, list[Candidate]]:
    """Return the list per class: every class to its quota, then the places left open given to the overflow classes."""
    in_reach = [c for c in candidates.values() if c.functions <= plan.reach(c.kind) or c.mol_id in have]
    deep = deep_named(candidates, plan, have)[:plan.depth_count]
    members = {kind: [c for c in in_reach if c.kind == kind] for kind in plan.quotas}
    depth = {kind: [c for c in deep if c.kind == kind] for kind in plan.quotas}
    chosen = {kind: fill_class(members[kind], quota, plan, have, depth[kind]) for kind, quota in plan.quotas.items()}
    for kind in plan.overflow:
        short = plan.total - sum(len(listed) for listed in chosen.values())
        if short <= 0:
            break
        chosen[kind] = fill_class(members[kind], len(chosen[kind]) + short, plan, have, depth[kind])
    return chosen


def summary(chosen: Mapping[str, list[Candidate]], plan: ListPlan, have: frozenset[str], out_of_scope: int) -> list[str]:
    """The report's lines: per class the counts and the price of what is still to make, then the totals."""
    lines = ["| class | quota | chosen | have or making | named | mixed | DFT done | not in corpus | scaffolds | core-hours to make |",
             "|" + "---|" * 10]
    everything = [c for members in chosen.values() for c in members]
    for kind, members in chosen.items():
        to_make = [c for c in members if c.mol_id not in have]
        lines.append(f"| {kind} | {plan.quotas[kind]} | {len(members)} | {len(members) - len(to_make)} | "
                     f"{sum(c.named for c in members)} | {sum(not c.plain for c in members)} | "
                     f"{sum(c.status == 'done' for c in to_make)} | {sum(c.status == 'not in corpus' for c in to_make)} | "
                     f"{len({c.scaffold for c in members})} | {sum(c.core_hours for c in to_make):,.0f} |")
    to_make = [c for c in everything if c.mol_id not in have]
    depth = [c for c in to_make if c.functions > plan.breadth_limit]
    limits = [*(limit for limit, _ in plan.bands), plan.depth_limit, *sorted(set(plan.class_depth_limits.values()))]
    own = "".join(f", {kind} up to {limit}" for kind, limit in sorted(plan.class_depth_limits.items(), key=lambda kv: kv[1]))
    yardstick = {Chem.MolToSmiles(Chem.MolFromSmiles(s)) for s in YARDSTICK_RINGS}
    lines += ["", f"Chosen {len(everything)} of {plan.total}; we have or are making {len(everything) - len(to_make)} in scope "
                  f"({out_of_scope} more are not listed: out of scope, as a halogen molecule is); to make {len(to_make)}.",
              f"Breadth (up to {plan.breadth_limit} cc-pVDZ functions): {len(to_make) - len(depth)} molecules, "
              f"{sum(c.core_hours for c in to_make) - sum(c.core_hours for c in depth):,.0f} core-hours.",
              f"Depth (up to {plan.depth_limit}{own}; {plan.depth_count} places, the named molecules of that size): {len(depth)} "
              f"molecules, {sum(c.core_hours for c in depth):,.0f} core-hours.",
              "By size, to make: " + ", ".join(f"up to {limit}: {sum(lower < c.functions <= limit for c in to_make)}"
                                               for lower, limit in pairwise([0, *limits])),
              f"Substituted relatives of a yardstick ring (its ring is the molecule's whole scaffold): "
              f"{sum(c.scaffold in yardstick for c in everything)} — whether they may be trained on is to be decided."]
    return lines


def write_text(path: Path, text: str) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8", newline="\n")
    os.replace(tmp, path)


def table(chosen: Mapping[str, list[Candidate]], have: frozenset[str]) -> str:
    """The list as tab-separated text, one molecule per line."""
    rows = ["class\tid\tname\tsmiles\tatoms\tccpvdz_functions\tcore_hours\tnamed\tplain\tstate"]
    rows += [f"{kind}\t{c.mol_id}\t{c.name}\t{c.smiles}\t{c.atoms}\t{c.functions}\t{c.core_hours:.0f}\t{'named' if c.named else ''}\t"
             f"{'' if c.plain else 'mixed'}\t{'have or making' if c.mol_id in have else c.status}"
             for kind, members in chosen.items() for c in members]
    return "\n".join(rows) + "\n"


def what_we_have(registry: list[dict], making: list[str], manifest_ids: set[str]) -> frozenset[str]:
    """The carried anchors and the ids being made; an id the manifest does not know is refused."""
    have = frozenset(e["mol_id"] for e in registry if e["status"] == "carried") | frozenset(making)
    unknown = sorted(have - manifest_ids)
    if unknown:
        raise SystemExit(f"not in the manifest: {unknown}")
    return have


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("out", type=Path)
    ap.add_argument("--making", type=Path, default=None, help="ids of anchors being computed now, one per line")
    args = ap.parse_args(argv)
    RDLogger.DisableLog("rdApp.*")
    plan, prices = ListPlan(), Prices()
    with open(AP.MANIFEST, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    have = what_we_have(json.loads(REGISTRY.read_text(encoding="utf-8"))["anchors"],
                        args.making.read_text(encoding="utf-8").split() if args.making else [], {r["id"] for r in rows})
    candidates = pool(rows, prices, have)
    chosen = choose(candidates, plan, have)
    in_scope_have = {c.mol_id for members in chosen.values() for c in members} & have
    lines = summary(chosen, plan, have, len(have) - len(in_scope_have))
    left_out = deep_named(candidates, plan, have)[plan.depth_count:]
    if left_out:
        lines.append(f"Left out by the depth count of {plan.depth_count}: " + ", ".join(c.name for c in left_out))
    args.out.mkdir(parents=True, exist_ok=True)
    write_text(args.out / "ideal_list.tsv", table(chosen, have))
    write_text(args.out / "ideal_list.md", "\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
