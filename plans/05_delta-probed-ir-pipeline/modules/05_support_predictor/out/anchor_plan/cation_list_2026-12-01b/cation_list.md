# The cation list by kind

Rule: 30 cations per kind with those done counted in; at most 30 atoms and 16 GB, for the pure aromatic hydrocarbons 45 atoms and 32 GB; spread over the sizes within a kind.

**253 cations**, 9–44 atoms (median 23); 796 laptop hours at 6 threads = 4,774 core-hours (0.5–12.8 h a cation, median 3.1); largest peak with the margin 31.3 GB; 68 are pending rows of the manifest already.

Times and peaks: a power-law fit on 27 finished cation runs of at most 260 6-31G* functions; 40 cations of the list are larger — an extrapolation, marked in the list. Measured peaks lie up to 1.28 times above the fit, and the memory caps are held against the fit times that margin. Measured times lie between 0.05 and 9.02 times the fit, so the hours are an order of size.

Cations in the manifest whose parent the rule leaves out (pending / done):
- an element outside C, H, N, O, P, S: 100 / 14
- a formal charge in the notation (nitro, N-oxide) or more than one fragment: 18 / 6
- no kind of the list of 600: 0 / 0
- a ring that is not five- or six-membered, or a mobile hydrogen in its minor form: 20 / 2

| kind | neutral molecules computed | cations done | candidates | chosen | laptop hours |
|---|---|---|---|---|---|
| carbonyl: other | 156 | 11 | 145 | 19 | 65 |
| oxygen side group | 150 | 10 | 140 | 20 | 55 |
| nitrogen in ring | 118 | 3 | 115 | 27 | 74 |
| carbonyl: aldehyde | 97 | 1 | 96 | 29 | 88 |
| nitrogen side group | 95 | 3 | 92 | 27 | 79 |
| hydrocarbon with side group | 75 | 2 | 73 | 28 | 93 |
| sulfur side group | 70 | 2 | 68 | 28 | 79 |
| sulfur in ring | 36 | 0 | 36 | 30 | 80 |
| oxygen in ring | 34 | 0 | 34 | 30 | 73 |
| aromatic hydrocarbon | 23 | 6 | 17 | 13 | 105 |
| carbonyl: ketone | 2 | 0 | 2 | 2 | 5 |
