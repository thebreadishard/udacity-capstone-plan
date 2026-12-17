# Cation anchors: a proposal (TASKS 354)

32 cations, the 3 with the fewest cc-pVDZ functions of every kind, from a pool of 289. Left out: 0 — the same molecule twice; 22 — outside the list of 600's scope; 0 — no geometry of the neutral on this machine; 2 — a threefold or higher axis in the neutral's geometry, or linear (degenerate orbitals: a Jahn–Teller case).

Price of all: about 203,727 laptop hours on the blocked Python code, about 14,553 if the open-shell kernels gain the closed-shell factor 14 in C. One measured gradient (benzene⁺, 7,017 s) and a power law of 7: an order of magnitude, not a budget line. The MP2 basis step is not in it.

| kind | cation of | atoms | functions | gradients | h (Python) | h (C) |
|---|---|---|---|---|---|---|
| aromatic hydrocarbon | naphthalene | 18 | 180 | 108 | 5,150 | 368 |
| aromatic hydrocarbon | biphenyl | 22 | 218 | 132 | 24,059 | 1,719 |
| aromatic hydrocarbon | phenanthrene | 24 | 246 | 144 | 61,154 | 4,368 |
| carbonyl: aldehyde | oxazole+CHO | 10 | 113 | 60 | 110 | 8 |
| carbonyl: aldehyde | imidazole+CHO | 11 | 118 | 66 | 164 | 12 |
| carbonyl: aldehyde | benzene+NH2+CHO | 16 | 161 | 96 | 2,097 | 150 |
| carbonyl: ketone | pyridine+CHO+vinyl | 17 | 175 | 102 | 3,994 | 285 |
| carbonyl: ketone | benzophenone | 24 | 246 | 144 | 61,154 | 4,368 |
| carbonyl: other | oxazole+CONH2 | 12 | 132 | 72 | 392 | 28 |
| carbonyl: other | benzene+NH2+CONH2 | 18 | 180 | 108 | 5,150 | 368 |
| carbonyl: other | pyridine+COOH+vinyl | 18 | 189 | 108 | 7,247 | 518 |
| hydrocarbon with side group | phenylacetylene | 14 | 142 | 84 | 762 | 54 |
| hydrocarbon with side group | indene | 17 | 166 | 102 | 2,760 | 197 |
| hydrocarbon with side group | 1-methylnaphthalene | 21 | 204 | 126 | 14,431 | 1,031 |
| nitrogen in ring | pyridine | 11 | 109 | 66 | 94 | 7 |
| nitrogen in ring | imidazole+CH3 | 12 | 114 | 72 | 140 | 10 |
| nitrogen in ring | pyrimidine+NH2 | 12 | 123 | 72 | 239 | 17 |
| nitrogen side group | benzene+CN | 13 | 137 | 78 | 550 | 39 |
| nitrogen side group | benzene+CH3+NH2 | 17 | 157 | 102 | 1,868 | 133 |
| nitrogen side group | benzene+NH2+ethynyl | 16 | 161 | 96 | 2,097 | 150 |
| oxygen in ring | oxazole+CN | 9 | 108 | 54 | 72 | 5 |
| oxygen in ring | oxazole+CH3 | 11 | 109 | 66 | 94 | 7 |
| oxygen in ring | furan+CH3 | 12 | 114 | 72 | 140 | 10 |
| oxygen side group | pyrimidine+OH | 11 | 118 | 66 | 164 | 12 |
| oxygen side group | benzene+CH3+OH | 16 | 152 | 96 | 1,402 | 100 |
| oxygen side group | pyridine+CH3+OCH3 | 18 | 171 | 108 | 3,597 | 257 |
| sulfur in ring | thiazole+NH2 | 10 | 108 | 60 | 80 | 6 |
| sulfur in ring | thiazole+ethynyl | 10 | 117 | 60 | 140 | 10 |
| sulfur in ring | thiophene+CN | 10 | 117 | 60 | 140 | 10 |
| sulfur side group | pyrimidine+SH | 11 | 122 | 66 | 207 | 15 |
| sulfur side group | pyridine+SH+SH | 13 | 145 | 78 | 819 | 58 |
| sulfur side group | benzene+OCH3+SH | 17 | 170 | 102 | 3,260 | 233 |
