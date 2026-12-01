# The cation list by kind

Rule: 30 cations per kind with those done counted in; at most 30 atoms and 16 GB, for the pure aromatic hydrocarbons 45 atoms and 32 GB; spread over the sizes within a kind.

**253 cations**, 9–44 atoms (median 23); about 910 laptop hours at 6 threads = about 5,500 core-hours by the fit, and 3,100 to 9,500 if every cation ran as far from the fit as the fastest or the slowest measured run (0.5–17.1 h a cation, median 3.5); largest peak with the margin 31.3 GB; 67 are pending rows of the manifest already.

Times and peaks: a power-law fit on 25 finished cation runs of at most 243 6-31G* functions; 66 cations of the list are larger — an extrapolation, marked in the list. Measured peaks lie up to 1.28 times above the fit, and the memory caps are held against the fit times that margin. Measured times lie between 0.57 and 1.75 times the fit. Set aside as no measurement of one calculation's time (more than 3 times from the fit of all runs): P3c_67a14c45e8, P3c_cce0ad25a5. **7 cations are extrapolations above 90% of their memory cap** (marked `near_cap`): they stay on the list and want more memory than the cap when they are run.
Computed neutral molecules: 1302 rows the manifest marks done and 72 more with a Hessian in a fetched shard.

Cations in the manifest whose parent the rule leaves out (pending / done):
- an element outside C, H, N, O, P, S: 100 / 14
- a formal charge in the notation (nitro, N-oxide), a radical, or more than one fragment: 18 / 6
- no kind of the list of 600: 0 / 0
- a ring that is not five- or six-membered, or a mobile hydrogen in its minor form: 20 / 2
- a hydroxy or mercapto group on a five-membered aromatic ring, or an enol: 2 / 0

| kind | neutral molecules computed | cations done | candidates | chosen | laptop hours |
|---|---|---|---|---|---|
| carbonyl: other | 156 | 11 | 145 | 19 | 73 |
| oxygen side group | 145 | 10 | 135 | 20 | 62 |
| nitrogen in ring | 118 | 3 | 115 | 27 | 82 |
| carbonyl: aldehyde | 97 | 1 | 96 | 29 | 98 |
| nitrogen side group | 95 | 3 | 92 | 27 | 88 |
| hydrocarbon with side group | 75 | 2 | 73 | 28 | 105 |
| sulfur side group | 69 | 2 | 67 | 28 | 88 |
| sulfur in ring | 33 | 0 | 33 | 30 | 93 |
| oxygen in ring | 32 | 0 | 32 | 30 | 83 |
| aromatic hydrocarbon | 23 | 6 | 17 | 13 | 133 |
| carbonyl: ketone | 2 | 0 | 2 | 2 | 5 |
| carbonyl: quinone | 0 | 0 | 0 | 0 | 0 |
| carbonyl: ring ketone | 0 | 0 | 0 | 0 | 0 |
| phosphorus in ring | 0 | 0 | 0 | 0 | 0 |
| phosphorus side group | 0 | 0 | 0 | 0 | 0 |
