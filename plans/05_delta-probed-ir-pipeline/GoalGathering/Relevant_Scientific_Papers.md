# Relevant scientific papers — Plan 05

**Rule.** Do not cite from recall in a scored document. Every identifier below is re-fetched
before it enters a Module 03–09 reference list. Statuses: **OK (date; how)** = landing page,
Crossref record, arXiv abstract or full text fetched on that date, with *how* stated;
**record (plan-02/03/04)** = identifier carried from an earlier bibliography, re-verify at first
scored use; **record (search 2026-09-03)** = seen only in web-search result snippets on that
date — *not* a cite; **NOT FETCHED** = named debt. A Crossref record verifies title, authors and
venue; it does **not** verify any number quoted from the paper — numbers are marked
separately below where they are used.

Items 1–22 are plan 04's bibliography, carried with their statuses; items 23 onward are new
to plan 05 (from [Research_Note_2026-09-03_Delta_Probing.md](notes/Research_Note_2026-09-03_Delta_Probing.md)).
Statuses of items 25–28, 30, 34, 36–38, 41 were upgraded on 2026-09-03 after Round-7 Pass A
issue 8 by fetching Crossref records and arXiv abstracts; items 42–47 were added the same day
after Round-7 Pass B (issues 2, 4, 7, 8, 9) and verified via Crossref/arXiv.

| # | Use in plan 05 | Working identifier | Verify |
|---|---|---|---|
| 1 | **Line A** — PAHdb computed library v4.00 | Ricca, Boersma, Maragkoudakis, Roser, Shannon, Allamandola, Bauschlicher, ApJS **282**, 7 (2026). DOI 10.3847/1538-4365/ae1c38 | **OK (2026-09-02; IOP full text)** |
| 2 | Line A scale-factor lineage (v3.00) | Bauschlicher, Ricca, Boersma, Allamandola, ApJS **234**, 32 (2018). DOI 10.3847/1538-4365/aaa019 | **OK (2026-09-02; PAHdb citations block)** |
| 3 | PAHdb v2.00 tools paper | Boersma et al., ApJS **211**, 8 (2014). DOI 10.1088/0067-0049/211/1/8 | **OK (2026-09-02)** |
| 4 | **Scoreboard** — PAHdb laboratory spectra | Mattioda et al., ApJS **251**, 22 (2020). DOI 10.3847/1538-4365/abc2c8 | **OK (2026-09-02)**; **Read in full 2026-09-06** (laboratory readings below): Ar matrix at 15 ± 3 K, 0.5 cm⁻¹, apex positions, A-values scaled to the computed sum over 500–1550 cm⁻¹ — the matrix intensities are not theory-independent |
| 5 | **Line C** — MLMD anharmonic to C₂₁₆ | Mai et al., MNRAS **541**, 3073 (2025); arXiv:2503.05120 | **OK (2026-09-02; arXiv)**; MNRAS landing NOT FETCHED (debt 3); **arXiv v3 full text + Zenodo record 10.5281/zenodo.14998197 read 2026-09-10** (B3LYP/4-31G teacher; 50/300/600 K; 102 MB data archive, CC BY-NC-SA) |
| 6 | **Line B** — anharmonic DFT-QFF pyrene/coronene (**B97-1**: TZ2P for pyrene, 6-31G* for coronene; cubic/quartic constants by differencing analytic Hessians along modes) | Mulas, Falvo, Cassam-Chenaï, Joblin, JCP **149**, 144102 (2018). DOI 10.1063/1.5050087; arXiv:1809.05669 | **record (plan-02)**; arXiv re-verified by the Round-6 Pass B reviewer 2026-09-02; full text read by the Round-7 Pass B reviewer 2026-09-03 (functional and method details from that reading) |
| 7 | **Cheap line** — ML-corrected DFT scaling | Bos et al., ACS Omega **10**(50), 62282 (2025). DOI 10.1021/acsomega.5c10225 | **OK (2026-09-02; Crossref)**; **full text read 2026-09-10 via Europe PMC PMC12750190**: MAE 5.07 / max 13.17 cm⁻¹ (SVR) vs 10.41 / 23.49 (conventional), Ar-matrix reference bands, 80/20 split by instance (debt 1 paid) |
| 8 | Matrix lab source (the 1998 species: naphthalene, anthracene, phenanthrene, benz[a]anthracene, chrysene, pyrene, tetracene, triphenylene) | Hudgins & Sandford, J. Phys. Chem. A **102**, 329 (1998). DOI 10.1021/jp9834816 | **PDF from the supervisor 2026-09-08; methods, abstract and conclusions read** (Readings of 2026-09-08): Ar matrix at 10 K, Ar:PAH 1200:1 (naphthalene), **0.9 cm⁻¹ resolution**, 0.23 cm⁻¹ sampling; matrix shifts "typically 0–15 cm⁻¹" vs gas; relative intensities only |
| 9 | IRMPD standard at R2 (cations, context only) | Tang et al., JCP **163**, 044304 (2025); arXiv:2504.11898 | **record (plan-02)** |
| 10 | Equivariant-attention precedent for M05 | Ji et al., DetaNet, arXiv:2510.04227 (2025) | **record (plan-02)** |
| 11 | Tier-1/2 emission template | Chen, Li & Li, A&A (2026); arXiv:2607.20015 | **record (plan-02)** |
| 12 | PAHdb Anharmonic v1.00 method papers — **specified 2026-09-08** from the reference list of Ricca et al. 2026 (ApJS 282, 7; Crossref deposit, 84 references), which is where the collective label "Mackie et al. 2015–2022; Esposito et al. 2024a–c" comes from | (1) Mackie, Candian, Huang, Maltseva, Petrignani, Oomens, Buma, Lee & Tielens, JCP **143**, 224314 (2015), DOI 10.1063/1.4936779 — naphthalene, anthracene, tetracene QFF; (2) Mackie et al. (+ Mattioda), JCP **145**, 084313 (2016), DOI 10.1063/1.4961438 — benz[a]anthracene, chrysene, phenanthrene, pyrene, triphenylene; (3) Mackie, Chen, Candian, Lee & Tielens, JCP **149**, 134302 (2018), DOI 10.1063/1.5038725 — fully anharmonic cascade spectra; (4) Mackie, Candian, Lee & Tielens, Theor. Chem. Acc. **140**, 124 (2021), DOI 10.1007/s00214-021-02807-z — 11.2 µm cascade; (5) Mackie, Candian, Lee & Tielens, JPCA **126**, 3198 (2022), DOI 10.1021/acs.jpca.2c01849 — anharmonicity and the emission spectrum; (6) Esposito, Allamandola, Boersma, Bregman, Fortenberry, Maragkoudakis & Temi, Mol. Phys. **122**, e2252936 (2024), DOI 10.1080/00268976.2023.2252936 — phenanthrene, pyrene, pentacene neutral and cation; (7) Esposito, Ferrari, Buma, Boersma, Mackie, Candian, Fortenberry & Tielens, Mol. Phys. **122**, e2261570 (2024), DOI 10.1080/00268976.2023.2261570 — phenylacetylene; (8) Esposito, Ferrari, Buma, Fortenberry, Boersma, Candian & Tielens, JCP **160**, 114312 (2024), DOI 10.1063/5.0191404 — phenylacetylene mid- to far-IR; (9) Esposito, Fortenberry, Boersma & Allamandola, JCP **160**, 211101 (2024), DOI 10.1063/5.0208597 (= item 45, held, read); (10) Esposito, Fortenberry, Boersma, Maragkoudakis & Allamandola, MNRAS Lett. **531**, L87 (2024), DOI 10.1093/mnrasl/slae037 (CC BY) — cyano-PAH CN stretch | **identifiers Crossref-verified 2026-09-08**; texts: (9) read in full; (10) held (user download 2026-09-08, CC BY) and its method section read: B3LYP/N07D in Gaussian16 with the 200 × 974 grid (vs 99 × 590 ultrafine), QFF → VPT2 in a modified SPECTRO with symmetry-based resonance polyad matrices (Martin et al. 1995), resonance window 200 cm⁻¹, modes below 300 cm⁻¹ excluded, stick spectrum convolved with a 1 cm⁻¹ FWHM Gaussian — the PAHdb-anharmonic protocol as this letter states it; (1)–(8) asked of the supervisor (request item 21, specified). Not in Ricca's list but on the same method line: Mackie et al., PCCP **20**, 1189 (2018), DOI 10.1039/c7cp06546a (hydrogenated/methylated PAHs) |
| 13 | Closest ML-anharmonic precedent and its warning | Lam, Abdul-Al, Allouche, JCTC (2020). DOI 10.1021/acs.jctc.9b00964 | **record (plan-02)**; arXiv PDF held since 2026-09-06; **read in full 2026-09-10** (arXiv:1909.12661v2): B2PLYP/def2tzvpp harmonic part kept, cubic and quartic constants from an n2p2 neural-network potential trained on 24N single points (3N × 8 displaced geometries), iGVPT2; 37 molecules incl. benzene and naphthalene, 407 experimental fundamentals; RMSD 21 cm⁻¹ vs full B2PLYP and 23 vs experiment, full B2PLYP itself 20 vs experiment — the network adds no error, the DFT level sets the floor; the two aromatics were not checked against full B2PLYP (cost, symmetry); the journal volume/page in the file name (16, 1681) still not verified |
| 14 | Origin of the hybrid split (harmonic anchor + cheap anharmonic) | Boese, Klopper, Martin, Mol. Phys. **103**, 863 (2005). DOI 10.1080/00268970512331339369 | **record (plan-02)** |
| 15 | DLPNO caveat on delocalised π (energies) | Sylvetsky, Banerjee, Alonso & Martin, JCTC **16**, 3641 (2020); arXiv:2001.08641 | **pinned 2026-09-02**; re-verify at scored use |
| 16 | Δ-learning precedent (~10² high-level points) | Käser, Boittier, Upadhyay & Meuwly (four authors on the held PDF's first page; "Käser & Meuwly" until 2026-09-06), arXiv:2103.05491; Käser et al., arXiv:2109.08407 | **record (plan-02)**; arXiv PDF held since 2026-09-06; **read in full 2026-09-10** (arXiv:2103.05491v2): PhysNet + VPT2 on 4–9-atom molecules (H₂CO … CH₃CONH₂); transfer learning from an MP2 model to CCSD(T)(-F12) with 188 points for H₂CO and 262 / 452 / 542 / 632 CCSD(T) geometries — energies, gradients and dipoles, ≈ 5 % of the MP2 set — for CH₃CHO / CH₃NO₂ / CH₃COOH / CH₃CONH₂; TL harmonic MAE 0.1–0.3 cm⁻¹ (1.1 for acetamide) vs explicit CCSD(T); VPT2 within 20 cm⁻¹ of experiment for ≈ 90 % of modes at the best level; no aromatic, gradients required, a global surface learned per molecule; the journal record (JCTC 17, 3687) still not verified **Journal record Crossref-verified 2026-09-13:** *J. Chem. Theory Comput.* **17**, 3687–3699 (2021), DOI 10.1021/acs.jctc.1c00249 (authors as on the PDF: Käser, S.; Boittier, E. D.; Upadhyay, M.; Meuwly, M.). |
| 17 | DLPNO-CCSD(T) method / ORCA citations | Neese group | **records verified 2026-09-10 (OpenAlex):** Riplinger & Neese 2013, "An efficient and near linear scaling pair natural orbital based local coupled cluster method", DOI 10.1063/1.4773581; Riplinger, Sandhoefer, Hansen & Neese 2013, "Natural triple excitations in local coupled cluster calculations with pair natural orbitals", DOI 10.1063/1.4821834; Riplinger, Pinski, Becker, Valeev & Neese 2016, "Sparse maps … II. Linear scaling domain based pair natural orbital coupled cluster theory", DOI 10.1063/1.4939030 — all closed, not read; cited only for ORCA as a candidate engine (the plan's engine is LNO-CCSD(T), Nagy & Kállay) |
| 18 | Boundary-edge codes (M02 atlas) | Hansen et al. 1996; Caporossi & Hansen 1998 | **record** — fetch at M02 |
| 19 | Rubric-required M03 methods citation | Huebner et al., PLOS ONE **19**(5): e0295726 (2024). DOI 10.1371/journal.pone.0295726 | **record (plan-03)** |
| 20 | Temperature-dependent PAH band shifts (tier-2 scoreboard) | Joblin-era measurements — now identified as items 52–53 for the u_band temperature term | **debt 4 paid 2026-09-06** — items 52 and 64 read in full (Readings below); the tier-2 emission-scoreboard use remains a separate, unpaid debt |
| 21 | M04 fallback dataset | NIST CCCBDB, SRD 101, Release 22 (2022). DOI 10.18434/T47C7Z | **OK (2026-09-02)** |
| 22 | M04 fallback dataset, second option | Zapata Trujillo & McKemmish, J. Phys. Chem. A **126**(25), 4100 (2022). DOI 10.1021/acs.jpca.2c01438 | **OK (2026-09-02; Crossref)** |
| **23** | **O(1)-gradient Hessian recovery (off-diagonal low rank)** — the pattern construction plan 05 adopts | Wang, Luo, Wang & Liu, "O1NumHess: A Fast and Accurate Seminumerical Hessian Algorithm Using Only O(1) Gradients", JCTC **21**(21), 10893–10909 (2025). DOI 10.1021/acs.jctc.5c01354; arXiv:2508.07544. Open-source Python (O1NumHess, O1NumHess_QC; ORCA + BDF interfaces) | **OK (2026-09-03; arXiv abstract + HTML full text; Crossref)**. Numbers quoted (~100–124 gradients; ~2× conventional error) are from the full text |
| **24** | **Compressed-sensing Hessian in a cheap-method eigenbasis; polyacenes** | Sanders, Andrade & Aspuru-Guzik, "Compressed Sensing for the Fast Computation of Matrices: Application to Molecular Vibrations", ACS Cent. Sci. **1**(1), 24–32 (2015). DOI 10.1021/oc5000404; arXiv:1410.4848; PMC4827532 | **OK (2026-09-03; PMC full text; Crossref)**. Numbers quoted (anthracene 30 % columns, <3 cm⁻¹; 1–15-ring polyacenes ~log growth) are from the full text |
| **25** | GPU DFT Hessians (the global part on GPU) | Wu et al., "Enhancing GPU-acceleration in the Python-based Simulations of Chemistry Framework", arXiv:2404.09452 (2024); docs pyscf.org/user/gpu.html | **OK (2026-09-03; arXiv abstract)** — the abstract states a 30× speed-up over a 32-core CPU node and does not mention Hessians; the **84-atom / ~30 min Hessian figure was seen in a search snippet only** and is not a cite; re-time before any budget use |
| **26** | GPU canonical CCSD(T) (licence reference at larger size) | Fajen, Kelly, Hohenstein & Martínez, "Accelerating CCSD(T) on Graphical Processing Units (GPUs)", J. Phys. Chem. A **130**(10), 2225–2237 (2026; online 2026-02-26); arXiv:2512.01055 (posted December 2025) | **OK (2026-09-03; arXiv abstract; Crossref)**. Numbers quoted (63 atoms, >1,000 bf, (T) ~8 h on one node) are from the abstract |
| **27** | Hybrid QFF: CC quadratic + DFT cubic/quartic (precedent for the harmonic-first allocation, with item 14) | Bégué, Carbonnière & Pouchan, "Calculations of Vibrational Energy Levels by Using a Hybrid ab Initio and DFT Quartic Force Field: Application to Acetonitrile", J. Phys. Chem. A **109**(20), 4611–4616 (2005). DOI 10.1021/jp0406114 | **OK (2026-09-03; Crossref)** — author list verified; the "<0.8 % mean deviation" figure seen in a search snippet is **not quoted in any frozen document** and is not a cite until the full text is read; **PDF from the supervisor 2026-09-08, read in full** (Readings below): CCSD(T)/cc-pVTZ quadratic + B3LYP/cc-pVTZ cubic/quartic expressed in the CCSD(T) normal coordinates, acetonitrile, 31 observed bands, mean absolute deviation < 0.8 %; hybrid and full-CCSD(T) quartic fields give "very similar" transitions; factor 10 cheaper |
| **28** | Reduced-dimensionality VPT2 for large molecules | Fusè, Mazzeo, Longhi, Abbate, Yang & Bloino, "Scaling-up VPT2: A feasible route to include anharmonic correction on large molecules", Spectrochim. Acta A **311**, 123969 (2024). DOI 10.1016/j.saa.2024.123969 | **OK (2026-09-03; Crossref)**; **read in full 2026-09-06** (Readings below) |
| **29** | Frozen domains for numerical local-correlation derivatives (`StoreDLPNOData`, `RefBaseName`; DLPNO-MP2 only) | ORCA 6.1.1 manual, §3.9 Perturbation Theory – MP2 | **OK (2026-09-03; manual page)** — documented for DLPNO-MP2, **not for DLPNO-CCSD(T)** |
| **30** | PNO domain discontinuities corrupt finite-difference properties | Madriaga & Crawford, "Occurrence and Impact of Electric-Field-Induced Discontinuities in Correlation Energies from Localized Pair-Natural-Orbital Methods", J. Phys. Chem. A **129**(43), 10014–10030 (2025). DOI 10.1021/acs.jpca.5c05210; PMC12581137 | **OK (2026-09-03; Crossref + PMC full text)** — discontinuities typically ~1 μE_h, largest 6.09 μE_h (water, cc-pVDZ) under field steps; fixing the per-pair PNO dimensions did **not** remove them ("large discontinuities and associated errors persist, especially for larger test cases"); no definitive remedy recommended. Cited in Q6's rationale as the named risk of frozen domains |
| **31** | Analytic gradient status in ORCA 6.x | ORCA 6.1 detailed change log; ORCA 6.0 "Single Point Energies and Gradients" page | **OK (2026-09-03; both pages)** — canonical CCSD(T) gradients listed in 6.1; DLPNO-MP2 (RHF) analytic gradients; **no DLPNO-CCSD(T) analytic gradient advertised** |
| **32** | Open-source DLPNO-CCSD(T) (single node; crambin-size) | Psi4 manual, "DLPNO-CCSD(T)" | **OK (2026-09-03; manual page)** — gradients not mentioned; domain freezing not documented |
| **33** | Local-CC gradients by automatic differentiation | Zhang, Li, Ye, Berkelbach & Chan, "Performant Automatic Differentiation of Local Coupled Cluster Theories: Response Properties and Ab Initio Molecular Dynamics", JCP **161**, 014109 (2024); arXiv:2404.03129 (PySCFAD, LNO-CCSD(T)) | **OK (2026-09-03; arXiv abstract)**; full text read by the Round-7 and Round-8 Pass B reviewers: LNO spaces held fixed in the derivative; localization differentiated implicitly; (T) backward pass on the fly; memory dominated by ⟨ov|vv⟩ with `jax.checkpoint` recomputation; **no GB figures, no gradient-vs-energy wall-clock**; validated against canonical CCSD(T) AD gradients on the Baker set (3–29 atoms, cc-pVDZ), never against finite differences of its own LNO energy **Read in full 2026-09-12 for the gradient/energy cost ratio: not printed** (only summed energy+gradient+dipole wall times, Fig. S1/S4; reverse-mode AD with recomputation; benzene named an outlier through LNO symmetry breaking — the discontinuity our frozen spaces remove); reading note `notes/Reading_Note_2026-09-12_Item33_PySCFAD_Gradient_Cost.md` Step 1b/1c (same note): the cheap-gradient bound read in Baydin et al., *JMLR* 18 (2018) 1–43 (full text, open): reverse-mode cost c·ops(f), "c < 6 and typically c ∼ [2, 3]" citing Griewank & Walther 2008 (SIAM, DOI 10.1137/1.9780898717761, unread) and Baur & Strassen 1983 (*TCS* 22, 317–330, DOI 10.1016/0304-3975(83)90110-X, unread); the name "cost ratio" attributed to Griewank & Walther by a secondary source only. Local-CC analytic gradients published at MP2 level only: Pinski & Neese, *JCP* 148, 031101 (2018), DOI 10.1063/1.5011204 and 150, 164102 (2019), DOI 10.1063/1.5086544; Dornbach & Werner, *Mol. Phys.* 117, 1252 (2019), DOI 10.1080/00268976.2018.1537529 — records verified, no cost ratio in the abstracts. |
| **34** | Wang, B., Luo, S., Wang, Z., & Liu, W. (2025). O1NumHess: A fast and accurate seminumerical Hessian algorithm using only O(1) gradients. *J. Chem. Theory Comput.* 21(21), 10893–10909. DOI 10.1021/acs.jctc.5c01354; arXiv:2508.07544 (open) | Crossref record verified 2026-09-13; **read in full the same day** (arXiv text; plan 06 `Reading_Note_2026-09-13_O1NumHess.md`) | **Direct prior art for the gradient route of plan 06's S5 / cost-ladder lever C:** a Hessian from O(1) gradients by finite differences at O(1) displaced geometries, resting on an *off-diagonal low-rank* (ODLR) property of Hessians (distant atom groups couple through low-rank blocks), which reduces the independent entries from O(N²) to O(N); reported errors ≈ 2× the conventional seminumerical Hessian, ≈ 100 gradients for large systems, open-source code. Different structural assumption from plan 06's (sparsity + symmetry, exact substitution) — plan 06's X14 gives 18 gradients at naphthalene *exactly* under the symmetry prior; ODLR would apply where symmetry does not. To be read in full before P25/M2 cite the gradient route; see plan 06's novelty note of 2026-09-13. |
| **34** | LNO-CCSD(T) at up to ~1,000 atoms (MRCC) | Nagy & Kállay, "Approaching the Basis Set Limit of CCSD(T) Energies for Large Molecules with Local Natural Orbital Coupled-Cluster Methods", JCTC **15**(10), 5275–5298 (2019). DOI 10.1021/acs.jctc.9b00511; Mester et al., J. Phys. Chem. A **129**, 2086 (2025) (MRCC overview) | **OK (2026-09-03; Crossref for Nagy & Kállay)**; Mester et al. record (search 2026-09-03) |
| **35** | Short-range Δ-ML: the CC−DFT correction is short-ranged (condensed phase, energies) | Mészáros, Szabó & Daru, JCTC **21**(11), 5372 (2025); arXiv:2502.16930 | **OK (2026-09-03; arXiv abstract)** |
| **36** | Small-to-large transfer of correlation energies (locality argument, energies) | Welborn, Cheng & Miller, "Transferability in Machine Learning for Electronic Structure via the Molecular Orbital Basis", JCTC **14**(9), 4772–4779 (2018). DOI 10.1021/acs.jctc.8b00636 | **OK (2026-09-03; Crossref)** |
| **37** | Δ-learning the (T) increment from few points | Ruth, Gerbig & Schreiner, "Machine Learning of Coupled Cluster (T)-Energy Corrections via Delta (Δ)-Learning", JCTC **18**(8), 4846–4855 (2022). DOI 10.1021/acs.jctc.2c00501 | **OK (2026-09-03; Crossref)**; PDF from the supervisor 2026-09-08, abstract and conclusions read: GNN Δ-learning of E[CCSD(T)] − E[CCSD] on small organic molecules, MAE 0.25–0.28 kcal mol⁻¹ — energies, not force constants |
| **38** | Compressive sensing of anharmonic force constants (solids) | Zhou, Nielson, Xia & Ozolins, "Compressive sensing lattice dynamics. I. General formalism", Phys. Rev. B **100**, 184308 (2019); arXiv:1805.08904 | **OK (2026-09-03; arXiv abstract)** |
| **39** | MLP-derived quartic force fields, VPT2 in seconds (context for the DFT anharmonic part) | Kotaru et al., J. Phys. Chem. Lett. **17**(24), 6580 (2026); arXiv:2604.20040 | **OK (2026-09-03; arXiv abstract)** |
| **40** | Δ-learning CC−DFT for lattice dynamics (energies only) | arXiv:2507.06929 (2025) | **OK (2026-09-03; arXiv abstract)** |
| **41** | Rust electronic-structure code (cited only to close the language question) | Li, Gao, Wang, Bi, Feng, Zhu, Zhao, Yan, Yu, Gao, Lin, Wu, Zhang & Xu, "REST: Embracing the rust programming language for modern electronic structure theory", Chin. J. Chem. Phys. **38**(6), 788–796 (2025). DOI 10.1063/1674-0068/cjcp2510156 | **OK (2026-09-03; Crossref)**; the statement that REST has no local coupled cluster rests on its abstract as seen in a search snippet (DFT-family methods listed; no CC) — not verified against the full text |

| **42** | **Prior art for the diagonal mode-E recovery**: high-level force constants in a low-level normal-mode basis from single-point energies (CMA) | Lahm, Kitzmiller, Mull, Allen & Schaefer, "Concordant Mode Approach for Molecular Vibrations", J. Am. Chem. Soc. **144**(51), 23271–23274 (2022). DOI 10.1021/jacs.2c11158 | **OK (2026-09-03; Crossref)**; abstract read by the Round-7 Pass B reviewer; **PDF from the supervisor 2026-09-08, read in full** (Readings below): CMA-0A(nc) MAD 0.16–0.23 cm⁻¹, SD < 0.5 over 1,581 CCSD(T)/cc-pVTZ frequencies; the > 2.5 cm⁻¹ outliers are aromatic-ring modes — benzene ω5(b1g) 1001.2 cm⁻¹ +4.6 with CCSD(T)/cc-pVDZ modes, ring puckering 674.7 +3.4 with B3LYP modes, pyridine, pyrrole, furan; one CMA-1A coupling repairs each; concordant modes are **internal-coordinate** normal modes, and the S choice matters once elements are dropped |
| **43** | **CMA-2**: diagnostic-selected off-diagonals; diagonal-only fails on aromatic ring modes (pyridine errors to ±28 cm⁻¹; benzene, pyrrole, furan flagged) | Kitzmiller, Lahm, Olive Dornshuld, Jin, Allen & Schaefer, "Convergent Concordant Mode Approach for Molecular Vibrations: CMA-2", JCTC **20**(24), 10886–10898 (2024). DOI 10.1021/acs.jctc.4c01240; PMC11673116 | **OK (2026-09-03; Crossref)**; full text read by the Round-7 Pass B reviewer (numbers quoted from that reading) |
| **44** | Local-approximation error grows with acene length; CPS extrapolation as remedy | Altun, Ghosh, Riplinger, Neese & Bistoni, "Addressing the System-Size Dependence of the Local Approximation Error in Coupled-Cluster Calculations", J. Phys. Chem. A **125**(45), 9932–9939 (2021). DOI 10.1021/acs.jpca.1c09106; PMC8607505 | **OK (2026-09-03; Crossref)**; full text read by the Round-7 Pass B reviewer and **by the author in full 2026-09-06** (Readings below) |
| **45** | B3LYP/N07D vs CCSD(T)-F12b/cc-pVTZ-F12 harmonic frequencies of **benzene only** (MAD 5.45 cm⁻¹, Table S1) and the PAHdb-anharmonic protocol (B3LYP/N07D, 200 × 974 grid, 2-quanta polyads, 20 cm⁻¹ Lorentzian); **not** a CC/DFT allocation precedent — its force field is DFT throughout, no coupled-cluster constant enters its spectra, nothing coupled-cluster is done on naphthalene (use corrected 2026-09-06 after the literature cold read) | Esposito, Fortenberry, Boersma & Allamandola, "Assigning the CH stretch overtone spectrum of benzene and naphthalene with extension to anthracene and tetracene using 2- and 3-quanta anharmonic quantum chemical computations", JCP **160**(21), 211101 (2024). DOI 10.1063/5.0208597 | **OK (2026-09-03; Crossref)**; **read in full 2026-09-06** (Readings below) |
| **46** | Mode-tracking: selected high-level modes from few gradients (prior art named in the novelty rewrite) | Reiher & Neugebauer, "A mode-selective quantum chemical method for tracking molecular vibrations applied to functionalized carbon nanotubes", JCP **118**, 1634–1641 (2003). DOI 10.1063/1.1523908 | **OK (2026-09-03; Crossref)**; **PDF from the supervisor 2026-09-08, read in full**: Davidson-type subspace iteration on the Hessian with numerical derivatives of analytic gradients along collective displacements; convergence hinges on the guess; the paper itself proposes a cheap-method guess refined at CCSD(T) — named in the novelty table 2026-09-08 |
| **47** | **M05 corpus**: public Hessian set for the DFT-vs-DFT Δ₂ corpus | Williams, Kabalan, Stojanovic, Zolyomi & Pyzer-Knapp, "Hessian QM9: A quantum chemistry database of molecular Hessians in implicit solvents", arXiv:2408.08006 (2024); 41,645 QM9 molecules, ωB97x/6-31G* | **OK (2026-09-03; arXiv abstract)**; the Sci. Data landing page NOT FETCHED |

| **48** | LNO-CC energy code the side project extends | pyscf-forge, `pyscf/lno/`: `domain.py, lno.py, lnoccsd.py, lnoccsd_t.py, make_lno_rdm1.py, tools.py, ulno.py, ulnoccsd.py, ulnoccsd_t.py, ulnoccsd_t_slow.py, test/`; CHANGELOG 1.1.0 (2026-02-20) "LNO-CCSD for molecules and PBC systems" is a summary line; github.com/pyscf/pyscf-forge | **OK (2026-09-04; directory listing fetched by the Round-8 Pass B reviewer and by the author)** — **LNO-CCSD(T) is present, closed- and open-shell**; behaviour with frozen spaces is probe M1's measurement; **API fact (Round-10 reviewer, `lno.py` opened 2026-09-04):** the LNO class takes the localized occupied orbitals as an input (`lo_coeff`) and rebuilds every fragment's LNO space on each call — arm B is free, arm A needs a small override, pinned by commit |
| **49** | PySCFAD repository and its LNO-CC code (automatic differentiation for PySCF; Apache-2.0; Python/JAX) | github.com/fishjojo/pyscfad; `pyscfad/lno/`: `__init__.py, _checkpointed.py, ccsd.py, ccsd_mpi.py, ccsd_t.py, ccsd_t_slow.py, lno_base.py, lno_base_mpi.py, mp2.py, mp2_mpi.py, mp2_rdm.py, tools.py, test/`; `examples/lno/` | **OK (2026-09-04; directory listing fetched by the Round-8 Pass B reviewer and by the author)** — the README does not mention it; the gradient is `jax.grad` of the differentiable energy, so no separate gradient file exists; commit hashes pinned at side-project item (a) |

| **50** | NIST/EPA Gas-Phase Infrared Database (SRD 35) description — the R2 gas scoreboard's provenance | nist.gov/document/35204jcmp-revisedpdf (JCAMP format description) | **record (search 2026-09-04)** — the Round-8 Pass B reviewer downloaded the PDF but could not text-extract it; the statements used (EPA spectra at 4 cm⁻¹; **all spectra converted to 8.0 cm⁻¹ resolution**; all GC/IR, concentrations unknown; 5,228 spectra) are **snippet grade**; the triphenylene species page and JCAMP (`##STATE=gas`, `##DELTAX=4.0`, no resolution or temperature line, "molar absorptivity values cannot be derived") were fetched by the reviewer. M03 re-reads the description before u_band is printed **Read in full 2026-09-12 (the 3-page JCAMP users' guide, text extracted; `Papers/NIST_SRD35_JCAMP_users_guide.pdf`, text in `Papers/_txt/`):** 5,228 spectra = 3,108 EPA (Sadtler Research Laboratories under EPA contract, Digilab instruments, originally 4 cm⁻¹, 450–4000) + 2,120 NIST (HP integrated capillary GC-MS-IR, IRD 5965, 8 cm⁻¹, 550–3846); "all have been converted to exact 8.0 cm⁻¹ resolution" (now read, not snippet); normalised absorbance, no molar values; **for the EPA spectra "a complete original set of header information has not been located, so analytical conditions are not given"; no temperature is stated for either subset.** Consequence: the GC-IRD source temperature cannot be documented from SRD 35; the u_band columns carry the Ladder's hot default (250 °C) as a labelled assumption per record origin (our naphthalene, anthracene and benzene GC-IRD records are EPA/Sadtler; pyrene, chrysene, triphenylene are NIST/HP) |
| **51** | PNO-space relaxation terms in local-correlation gradients (the term the side project's projection must carry) | Pinski & Neese, DLPNO-MP2 analytic gradient, JCP **148**, 031101 (2018) and JCP **150**, 164102 (2019) | **PDFs from the supervisor 2026-09-08; abstracts, Lagrangian sections and conclusions read** (Readings of 2026-09-08): PNO-relaxation constraints in the Lagrangian are critical; **continuously degenerate localised orbitals (benzene π in Pipek–Mezey) make the coupled-perturbed localisation equations singular — they modify the localisation constraint**; DLPNO-MP2 surfaces keep discontinuities "on a scale of several µE_h" at default thresholds, reducible with tighter ones; domain freezing/merging (Mata & Werner 2006) and residual smoothing (Subotnik & Head-Gordon 2005) named as the known remedies |
| **52** | PAH hot-band shift with temperature — the u_band temperature term's pinned reference (naphthalene, pyrene, coronene vs temperature) | Joblin, Boissel, Léger, d'Hendecourt, Défourneau, A&A **299**, 835 (1995), "Infrared spectroscopy of gas-phase PAH molecules. II. Role of the temperature" | **reference known, not opened** — cited from the Round-9 Pass B reviewer's search (a snippet quotes a C–C stretch shift of about −0.02 cm⁻¹ K⁻¹); the ADS abstract page returned 405 to the author on 2026-09-04 and no Crossref record exists for this 1995 A&A paper; **first paid debt**: obtain and read before M03 prints u_band; **Obtained (ADS scan) and read in full 2026-09-06** (laboratory readings below): Tables 1–2 (slopes χ′ and width slopes χ″) transcribed; the recalled χ_max = 0.03 cm⁻¹ K⁻¹ is exceeded by the coronene 6.2 µm band (−0.044); debt paid |
| **53** | Naphthalene hot-band spectroscopy and anharmonic parameters — second pinnable source for the R1 temperature correction | Pirali, Vervloet, Mulas, Malloci, Joblin, PCCP **11**, 3443 (2009), DOI 10.1039/b814037e, "High-resolution infrared absorption spectroscopy of thermally excited naphthalene. Measurements and calculations of anharmonic parameters and vibrational interactions" | **Crossref record verified 2026-09-04 (author)**; numbers not read — full text before any shift rate is quoted; **also a room-temperature source**: a high-resolution (0.005 cm⁻¹, snippet grade) room-temperature and heated cell study, so its CH-oop band centres are an R1 scoreboard column as well as the hot-band pin; **PDF from the supervisor 2026-09-08, read in full** (Readings below): 0.005 cm⁻¹, 300 K, 0.1 mbar, 8 m White cell; Table 1 gives 16 gas-phase fundamentals with the fundamental Q-branch head **resolved from its hot bands**; Table 2 effective anharmonic constants of the low modes; hot-band structure accounts for the low-resolution temperature shifts — **named as an R1 position source (Ladder dated note 2026-09-08); scored with u_T = 0 + 0.5 cm⁻¹ head-to-origin (decision 21, P11 a)**; **27 Sep: also the laboratory reference for the hot-band lines task (TASKS row 11; section of 27 September below)** |
| **54** | NIST WebBook, benzene (CAS 71-43-2), IR spectrum list — the R0 gas scoreboard's source record | webbook.nist.gov `cbook.cgi?ID=C71432&Mask=80` | **opened 2026-09-04 by the Round-9 reviewer and by the author**: a Coblentz gas spectrum (70 mmHg + N₂ to 600 mmHg, 2 cm⁻¹), a NIST MS Data Center gas entry, and **twenty NIST Quantitative Infrared Database gas-phase entries at 0.125–1.93 cm⁻¹** (Bruker IFS66V, five apodizations); **no entry states a temperature** — the series' documentation (item 56) supplies it |
| **55** | NIST WebBook, naphthalene (CAS 91-20-3), IR spectrum list — the R1 gas scoreboard's source record | webbook.nist.gov `cbook.cgi?ID=C91203&Mask=80` | **opened 2026-09-04 by the Round-9 reviewer and by the author**: a Coblentz solution spectrum; a Coblentz **vapour spectrum at 245 °C**, 4 cm⁻¹, digitised from hard copy; a NIST MS Data Center gas (GC-IRD) entry; **no room-temperature gas-phase spectrum** |
| **56** | The NIST Quantitative Infrared Database — measurement conditions (temperature, path, resolution) of the R0 cell spectra | Chu, Guenther, Rhoderick, Lafferty, J. Res. Natl. Inst. Stand. Technol. **104**, 59 (1999), DOI 10.6028/jres.104.004 | **Crossref record verified 2026-09-04 (author)**; the paper itself not read — M03 reads it before u_band is printed, because R0's "unconditional" rests on the temperature it states; **Read in full 2026-09-06** (laboratory readings below): 296 K, 760 Torr N₂, 0.12 cm⁻¹ boxcar, wavenumber scale ±0.0042 cm⁻¹ RMS on 158 water lines, benzene intensities 3.3 % (k = 2) and **not certified in 1325–1900 cm⁻¹** |
| **57** | A room-temperature, 0.1 cm⁻¹ quantitative vapour-phase naphthalene spectrum — the R1 gas scoreboard's source | Schneider, Baker, Scharko, Blake, Tonkyn, Forland, Johnson, J. Quant. Spectrosc. Radiat. Transfer **323**, 109045 (2024), DOI 10.1016/j.jqsrt.2024.109045, "A method for generating quantitative vapor-phase infrared spectra of solids: results for phenol, camphor, menthol, syringol, dicyclopentadiene and naphthalene" | **Crossref record verified 2026-09-04 (author)**; full text opened by the Round-10 reviewer (OSTI PDF): 760 Torr N₂-broadened composites, 600–6500 cm⁻¹, 0.1 cm⁻¹, White cell thermostatted at 25 °C (general procedure; naphthalene's own run to be confirmed in the paper's table), naphthalene already in the PNNL/NWIR database (item 59). **Author's own read owed before M03 prints u_band**; **Read in full 2026-09-06** (laboratory readings below): naphthalene from CS₂ solution only, disseminator-flow into an 8.05 m White cell, 0.112 cm⁻¹, composites at 1 ppm-m and 296 K, ±8 % (2σ); the cell temperature is stated as 25 °C in §2 and 50 °C in the Fig. 6 caption — 2a takes it from the record header |
| **58** | Jet-cooled 3 µm spectra of the R2 gas set — a cold gas-phase source for the C–H-stretch family | Maltseva, Petrignani, Candian, Mackie, Huang, Lee, Tielens, Oomens, Buma, ApJ **831**, 58 (2016), DOI 10.3847/0004-637x/831/1/58, "High-resolution IR absorption spectroscopy of polycyclic aromatic hydrocarbons in the 3 µm region: role of periphery" | **Crossref record verified 2026-09-04 (author)**; abstract read by the Round-10 reviewer (pyrene, chrysene, triphenylene among the species; band widths down to 1 cm⁻¹); the 6–15 µm region is not covered — the R2 C–C expectation stands |
| **59** | The PNNL/NWIR gas-phase quantitative IR database — conditions of the naphthalene record (5 / 25 / 50 °C, 760 Torr N₂) | Sharpe, Johnson, Sams, Chu, Rhoderick, Johnson, Appl. Spectrosc. **58**, 1452 (2004), DOI 10.1366/0003702042641281, "Gas-phase databases for quantitative infrared spectroscopy" | **Crossref record verified 2026-09-04 (author)**; not read; M03 reads it and the naphthalene record's own header before u_band is printed; **PDF from the supervisor 2026-09-08, read in full** (Readings below): PNNL 0.112 cm⁻¹ boxcar, 19.94/19.96 cm static cell backfilled to 760 ± 5 Torr N₂, sample temperatures 5 / 25 / 50 °C (± 1 °C), wavenumber RMS 0.0018 cm⁻¹, systematic 2.3 % (2σ), statistical < 2 % (1σ); every record ships a metadata PDF with the sample conditions — 2a reads it; NIST measured at 23 °C, corrected to 296 K |
| **60** | Gas-phase PAH hot-band slopes at second hand (pyrene 573–873 K: −0.025 cm⁻¹ K⁻¹ at 3.3 µm, −0.014 at 11.8 µm, quoted from item 52) and the sub-linear low-temperature behaviour | Chakraborty, Mulas, Rapacioli, Joblin, arXiv:2102.06582 (thermally excited pyrene) | **HTML full text opened by the Round-10 reviewer 2026-09-04**; the author's own read owed; supports χ_max = 0.03 as an upper bound and the conservative linear-from-296 K floor |
| **61** | Jet-cooled mid-IR (5–18 µm) band list of tetracene — the only cold gas-phase 6–15 µm datum for an R2 species | Lemmens, Rap, Thunnissen, Mackie, Candian, Tielens, Rijs, Buma, A&A **628**, A130 (2019), DOI 10.1051/0004-6361/201935631; arXiv:1907.09351 | **Crossref record verified 2026-09-05 (author)**; arXiv PDF opened by the 2026-09-05 scout (Table A.2, ≈ 30 bands 548–1970 cm⁻¹); FEL bandwidth ≈ 1 % of frequency — the u_band resolution term; author's own read owed before M03 uses it; **Read in full 2026-09-06** (laboratory readings below): FELIX bandwidth ≈ 1 % of the frequency is the resolution term |
| **62** | Jet-cooled 3–100 µm spectra of coronene and larger PAHs — six tabulated 6–15 µm bands ("five" until 2026-09-06), the first gas-phase datum for R3 | Lemmens, Rijs, Buma, ApJ **923**, 238 (2021), DOI 10.3847/1538-4357/ac2f9d (CC BY) | **Crossref record verified 2026-09-05 (author)**; IOP full text opened by the scout (Table A1: 854.6, 1132.1, 1208.1, 1306.4, 1607.1 cm⁻¹; T_rot ≈ 2 K; FEL bandwidth 0.5–1 %); author's own read owed; **Read in full 2026-09-06** (laboratory readings below): Table A1 transcribed (12 bands 121–1903 cm⁻¹); FELIX bandwidth 0.5–1 %; cross-checked against the hot and Ne columns of items 52/64 — the 7.7 and 8.8 µm bands disagree with the temperature model by 10–19 cm⁻¹ |
| **63** | One rotationally resolved cold band of pyrene near 8.5 µm (ν68) — a single-line check, not a scoreboard | Brumfield, Stewart, McCall, J. Phys. Chem. Lett. **3**, 1985 (2012), DOI 10.1021/jz300769k | **Crossref record verified 2026-09-05 (author)**; content at snippet grade (slit jet, T_rot ≈ 25 K); paywalled; band origin not read; **PDF from the supervisor 2026-09-08, read in full** (Readings below): ν68 (B3u, C–H in-plane bend) band origin **1184.035595(20) cm⁻¹**, T_rot ≈ 23 K, T_vib ≤ 111 K (3σ), Ar slit jet from a 420 K oven, calibration 0.00049 cm⁻¹ |
| **64** | Gas-phase PAH spectra in a heat-pipe oven, 3–20 µm, 500–800 K (pyrene, coronene) — hot points and the companion of item 52 | Joblin, d'Hendecourt, Léger, Défourneau, A&A **281**, 923 (1994) | **reference known, not opened** (ADS 405; no Crossref DOI for 1994 A&A); same debt as item 52; **Obtained (ADS scan) and read in full 2026-09-06** (laboratory readings below): Tables 1–3 (gas / solid / Ne positions) and 4–6 (integrated cross sections, ±20 %) transcribed for pyrene and coronene; 1 cm⁻¹ resolution, 200 Torr N₂, thermocouple ±0.5 K |
| **65** | Concordant Mode Approach extended to intermolecular vibrations — symmetry zeroing as standard CMA clean-up; the aug-cc-pVTZ 495i cm⁻¹ ring-puckering artefact; MP2 Level B reproduces 435 CCSD(T) frequencies to MAE 0.23 cm⁻¹ | Olive Dornshuld, Lahm, Kitzmiller, Allen & Schaefer, "Concordant Mode Approach (CMA): Vibrational Analysis of New and Upgraded Intermolecular Benchmarks for Noncovalent Bonding", J. Phys. Chem. A **130**, 3249 (2026). DOI 10.1021/acs.jpca.6c00689; CC-BY | **held (user download 2026-09-06) and read in full 2026-09-06** (Readings below); item added 2026-09-06 after the literature cold read — it had been cited in the proposal and the Ladder without a numbered item |
| **66** | The DLPNO-CCSD(T) method papers — thresholds and what the defaults recover (context for items 30, 44 and for the anchor's composite energy) | Riplinger & Neese, JCP **138**, 034106 (2013); Riplinger, Sandhoefer, Hansen & Neese, JCP **139**, 134101 (2013); Riplinger, Pinski, Becker, Valeev & Neese, JCP **144**, 024109 (2016) | **PDFs from the supervisor 2026-09-08; headers, threshold sections and conclusions read**: T_CutPNO 3.33 × 10⁻⁷, T_CutPairs 10⁻⁴, T_CutMKN 10⁻³ (defaults); ≈ 99.9 % of the correlation energy recovered; the triples are semicanonical (T0) with a TNO cut-off, and **at default PNO thresholds at most 96–97 % of the semicanonical triples (91–94 % of the canonical triples) is recoverable** — the (T) piece is the least converged part of a local CC energy; 2016: linear scaling, up to 7× faster |
| **67** | Domain freezing / merging along a potential-energy surface — **prior art for holding local-correlation domains fixed across geometries** (missed by the 2026-09-06 novelty search; found via item 51's text) | Mata & Werner, J. Chem. Phys. **125**, 184110 (2006) | **Crossref-verified 2026-09-10**: "Calculation of smooth potential energy surfaces using local electron correlation methods", DOI 10.1063/1.2364487; closed (AIP returns 403 to scripted access, no abstract via Semantic Scholar); **asked of the supervisor** (PDF request item 24); **not read** — Pinski & Neese describe it as "domain freezing or domain merging introduced by Werner and co-workers"; named in the proposal's novelty table 2026-09-08; read before the pilot note cites the frozen-space object as new |
| **68** | Discontinuities of local-correlation potential-energy surfaces — "a well-known problem" | Russ & Crawford, J. Chem. Phys. **121**, 691 (2004) | **Crossref-verified 2026-09-10**: "Potential energy surface discontinuities in local correlation methods", J. Chem. Phys. 121, 691–696, DOI 10.1063/1.1759322; closed; asked of the supervisor (item 25); **not read**; the problem statement behind item 30 and probe M1 |
| **69** | Smoothing functions in the residual equations against local-correlation discontinuities | Subotnik & Head-Gordon, J. Chem. Phys. **123**, 064108 (2005) | **Crossref-verified 2026-09-10**: "A local correlation model that yields intrinsically smooth potential-energy surfaces", DOI 10.1063/1.2000252; closed; asked of the supervisor (item 26); **not read**; an alternative remedy to freezing |
| **70** | Δ-learning with *local* CCSD(T) labels at 15 atoms (nearest cost logic to plan 05; found 13 September by the leads A–G literature check) | Qu, C.; Houston, P. L.; Conte, R.; Nandi, A.; Bowman, J. M., "Breaking the Coupled Cluster Barrier for Machine-Learned Potentials of Large Molecules: The Case of 15-Atom Acetylacetone", *J. Phys. Chem. Lett.* **12**, 4902–4909 (2021), DOI 10.1021/acs.jpclett.1c01142 | **record, Crossref-verified 2026-09-13; abstract only** (open access at the publisher): Δ-ML correction of an MP2 PES from a database of 2151 local CCSD(T) energies, trained with as few as 430; target barrier height and tunnelling splitting, not a Hessian; no aromatic. |
| **71** | Perspective on Δ-ML surfaces and force fields; names local CCSD(T) as the route to labels at 15 atoms | Bowman, J. M.; Qu, C.; Conte, R.; Nandi, A.; Houston, P. L.; Yu, Q., "Δ-Machine Learned Potential Energy Surfaces and Force Fields", *J. Chem. Theory Comput.* **19**, 1–17 (2022), DOI 10.1021/acs.jctc.2c01034 | **record, Crossref-verified 2026-09-13; abstract only** (open access at the publisher). |
| **72** | Naphthalene ν46 band origin, rotationally resolved, room temperature (Module 03 origin column) | Albert, S.; Albert, K. K.; Lerch, P.; Quack, M., "Synchrotron-based highest resolution Fourier transform infrared spectroscopy of naphthalene (C10H8) and indole (C8H7N) and its application to astrophysical problems", *Faraday Discuss.* **150**, 71 (2011), DOI 10.1039/c0fd00013b | **record, Crossref-verified 2026-09-13; abstract only** (closed): ν̃₀(ν46) = 782.330949 cm⁻¹ at 0.0008 cm⁻¹ resolution (SLS); PDF request item 32. |
| **73** | Naphthalene ν46 band origin, rotationally resolved, jet-cooled; ν47, ν48 far-IR (Module 03 origin column) | Pirali, O.; Goubet, M.; Huet, T. R.; Georges, R.; Soulard, P.; Asselin, P.; Courbe, J.; Roy, P.; Vervloet, M., "The far infrared spectrum of naphthalene characterized by high resolution synchrotron FTIR spectroscopy and anharmonic DFT calculations", *Phys. Chem. Chem. Phys.* **15**, 10141 (2013), DOI 10.1039/c3cp44305a | **record, Crossref-verified 2026-09-13; abstract only** (closed): ν46 under supersonic-jet conditions (Jet-AILES), ν47 (474) and ν48 (167 cm⁻¹) at room temperature; fitted origins in the full text; PDF request item 33. |
| **74** | Nearest existing "large PAH in, harmonic IR spectrum out" ML pipeline (software record; opponent line D candidate; mandate ledger obstacle 14) | `zwAstroChem/ML-DH-PAH-IR`, "Code for High-Throughput Computation of Infrared Spectra of Polycyclic Aromatic Hydrocarbons Using a Machine-Learning-Based Double-Harmonic Model", GitHub repository created 2026-07-23, no licence stated; components: Montes-Campos, H.; Carrete, J.; Bichelmaier, S.; Varela, L. M.; Madsen, G. K. H., *J. Chem. Inf. Model.* **62**, 88–101 (2021), DOI 10.1021/acs.jcim.1c01380 (NNFF); Metcalf, D. P.; Jiang, A.; Spronk, S. A.; Cheney, D. L.; Sherrill, C. D., *J. Chem. Inf. Model.* **61**, 115–122 (2020), DOI 10.1021/acs.jcim.0c01071 (EPNN) | **repository README read 2026-09-13 via the GitHub API; the paper itself NOT FOUND in Crossref/OpenAlex/arXiv that night** — re-check monthly; component DOIs Crossref-verified. |
| **75** | Composite double-harmonic IR spectra from semiempirical and ML potentials (prior art for the pipeline's shape step) | Pracht, P.; Pillai, Y.; Kapil, V.; Csányi, G.; Gönnheimer, N.; Vondrák, M.; Margraf, J. T.; Wales, D. J., "Efficient Composite Infrared Spectroscopy: Combining the Double-Harmonic Approximation with Machine Learning Potentials", *J. Chem. Theory Comput.* **20**, 10986–11004 (2024), DOI 10.1021/acs.jctc.4c01157 | **record, Crossref-verified 2026-09-13; abstract only.** |
| **76** | Learned exchange-correlation functionals, open implementation (lead A; mandate ledger obstacle 15) | Gao, N.; Eberhard, E.; Günnemann, S., "Learning Equivariant Non-Local Electron Density Functionals", arXiv:2410.07972 (2024; ICLR 2025 per the repository); Eberhard, E. S.; Thiede, L. A.; Aldossary, A.; Burger, A.; Gao, N.; Bhethanabotla, V.; Aspuru-Guzik, A.; Günnemann, S., "Derivative Informed Learning of Exchange-Correlation Functionals", arXiv:2606.04279 (2026; ICML 2026 per the repository); software `ESEberhard/ML4DFT` (MIT) | **arXiv records verified through OpenAlex 2026-09-13; abstracts not yet read; not installed.** |
| **77** | **Opponent line D candidate (ML, DFT-trained, charge-aware, to 150 C)** | He, J.; Mai, X.; Wang, Z., "Charge-aware machine learning for the infrared spectra of interstellar polycyclic aromatic hydrocarbons", *Astron. Astrophys.* **708**, A335 (2026), DOI 10.1051/0004-6361/202659248 | **record, Crossref-verified 2026-09-13; **read in full 2026-09-13 from the open-access HTML** (`Papers/_txt/He2026_AA708_A335_fullhtml.txt`; reading note `notes/Reading_Note_2026-09-13_LineD_ML_PAH_IR_Predictors.md`) — neural network on topological fingerprints with charge embeddings, 12,599 species, four charge states, up to 150 carbons, "near-DFT accuracy"; larger molecules limited by training data. Full text to fetch (open access) before any line-D number is frozen. |
| **78** | Opponent line D candidate (GNN, DFT-trained) | Tang, G.; He, J.; Wang, Z.; Qiu, D., "Graph neural network prediction of infrared spectra of interstellar polycyclic aromatic hydrocarbons", *Mon. Not. R. Astron. Soc.* **546**, stag283 (2026), DOI 10.1093/mnras/stag283 | **record, Crossref-verified 2026-09-13; **read in full 2026-09-13 from arXiv:2602.12560 v1** (`Papers/lineD/`, text in `Papers/_txt/`) — four GNN architectures, AFP best, Jensen–Shannon loss, best for 20–40 carbons. |
| **79** | Opponent line D candidate (LLM on molecular strings, DFT-trained) | Liu, Y.; Wang, Z.; Qiu, D., "AstroSpec-LLM: a large language model framework for high-throughput infrared spectral prediction of interstellar PAHs", *Mon. Not. R. Astron. Soc.* **549**, stag893 (2026), DOI 10.1093/mnras/stag893 | **record, Crossref-verified 2026-09-13; abstract read; open access** — transformer encoder fine-tuned on 24,146 PAH spectra, charge-sensitive. |
| **80** | ML dipole moments of non-equilibrium PAHs (same group; intensity side) | Xu, X.; Mai, X.; Wang, Z., "Multipole-enhanced machine-learning dipole moment predictions in non-equilibrium polycyclic aromatic hydrocarbons", *Phys. Scr.* **101**, 306004 (2026), DOI 10.1088/1402-4896/ae8c84 | **record, Crossref-verified 2026-09-13; abstract not fetched (API limit).** |
| **81** | Origin of opponent line D (ML prediction of PAH IR spectra from fingerprints) | Kovács, P.; Zhu, X.; Carrete, J.; Madsen, G. K. H.; Wang, Z., "Machine-learning Prediction of Infrared Spectra of Interstellar Polycyclic Aromatic Hydrocarbons", *Astrophys. J.* **902**, 100 (2020), DOI 10.3847/1538-4357/abb5b6 | **record, Crossref-verified 2026-09-13.** |
| **82** | Line D, the group's programmatic letter | Wang, Z., "Full-spectrum infrared fingerprinting: A transformative AI paradigm for interstellar polycyclic aromatic hydrocarbons", *Astron. Astrophys.* **710**, L17 (2026), DOI 10.1051/0004-6361/202659999 | **record, Crossref-verified 2026-09-13; not read.** |
| **83** | Open VPT2 for psi4 (positions; the Δ₂ = 0 null column's anharmonic step; obstacle 17) | Nelson, P. M.; Sherrill, C. D., "pyVPT2: Interoperable software for anharmonic vibrational frequency calculations", *J. Chem. Phys.* **162**, 032501 (2025), DOI 10.1063/5.0251445 | **record, Crossref-verified 2026-09-14; repository read through the GitHub API (BSD-3-Clause; harmonic intensities only); abstract read 2026-09-14 (OpenAlex): VPT2 frequencies from any QCEngine-interfaced program, energies/gradients/Hessians optionally distributed through QCFractal — frequencies only, intensities not mentioned; full text not read.** |
| **84** | VPT2 intensities, general formulation (idea I6's formulae) | Bloino, J.; Barone, V., "A second-order perturbation theory route to vibrational averages and transition properties of molecules: General formulation and application to infrared and vibrational circular dichroism spectroscopies", *J. Chem. Phys.* **136**, 124108 (2012), DOI 10.1063/1.3695210 | **record, Crossref-verified 2026-09-14; abstract read 2026-09-14 (OpenAlex, 397 citations): a general second-order formulation for any property expanded as a Taylor series to **third order** in the normal coordinates (so I6 needs the dipole's first, second and third derivatives for fundamentals; second for two-quantum bands), applied to IR and VCD; full text not read.** |
| **85** | Anharmonic intensities incl. overtones and combination bands, resonance treatment (idea I6) | Bloino, J.; Biczysko, M.; Barone, V., "Anharmonic Effects on Vibrational Spectra Intensities: Infrared, Raman, Vibrational Circular Dichroism, and Raman Optical Activity", *J. Phys. Chem. A* **119**, 11862–11874 (2015), DOI 10.1021/acs.jpca.5b10067 | **record, Crossref-verified 2026-09-14; abstract read 2026-09-14 (OpenAlex, 146 citations): GVPT2 with first- and second-order resonances included for both frequencies and intensities (IR, Raman, VCD, ROA), validated on methyloxirane and halogenated azetidinones; the resonance-thresholds paper for I6; full text not read.** |
| **86** | Composite CCSD(T)/CBS harmonic frequencies at double-ζ cost (idea I7 / probe M3 context) | Chan, B.; Ho, J., "Simple Composite Approach to Efficiently Estimate Basis Set Limit CCSD(T) Harmonic Frequencies and Reaction Thermochemistry", *J. Phys. Chem. A* **127**, 10026–10031 (2023), DOI 10.1021/acs.jpca.3c06027 | **record, Crossref-verified 2026-09-14; abstract read (OpenAlex): G3(MP2)-type terms + CCSD(T)-F12 give ≈ 2 cm⁻¹ of CBS CCSD(T) harmonic frequencies at double-ζ cost on 61 + 31 (HFREQ2014) small molecules — F12 not in the pipeline's open stack; full text not read.** |
| **87** | CCSD(T)/CBS harmonic-frequency benchmark set (small molecules; I8) | Howard, J. C.; Tschumper, G. S., "Benchmark Structures and Harmonic Vibrational Frequencies Near the CCSD(T) Complete Basis Set Limit for Small Water Clusters: (H₂O)n = 2, 3, 4, 5, 6", *J. Chem. Theory Comput.* **11**, 2126–2136 (2015), DOI 10.1021/acs.jctc.5b00225 | **record, Crossref-verified 2026-09-14; title only (water clusters — not aromatic); not read.** |
| **88** | Basis-set-limit CCSD(T) harmonic frequencies (small molecules; I8) | Tew, D. P.; Klopper, W.; Heckert, M.; Gauss, J., "Basis Set Limit CCSD(T) Harmonic Vibrational Frequencies", *J. Phys. Chem. A* **111**, 11242–11248 (2007), DOI 10.1021/jp070851u | **record, Crossref-verified 2026-09-14; not read.** |
| **89** | Benzene hot bands of ν₁₁ (Herzberg numbering; the 674 cm⁻¹ C–H out-of-plane fundamental) resolved and analysed — three measured hot-band origins, the benzene reference for the hot-band lines task (TASKS row 11) | Hollenstein, H.; Piccirillo, S.; Quack, M.; Snels, M., "High-resolution infrared spectrum and analysis of the ν₁₁, A₂ᵤ(B₂) fundamental band of ¹²C₆H₆ and ¹³C¹²C₅H₆", Mol. Phys. **71**, 759–768 (1990), DOI 10.1080/00268979000102091 | **Crossref record verified 2026-09-27 (author)**; abstract read: FTIR at 0.0024 cm⁻¹ and diode laser at 0.001 cm⁻¹, 640–710 cm⁻¹; fundamental 673.97465 cm⁻¹; hot bands ν₁₁+ν₆−ν₆ 673.50873, ν₁₁+ν₁₆−ν₁₆ 672.87601, 2ν₁₁−ν₁₁ 674.1021 cm⁻¹ (offsets −0.466, −1.099, +0.127 cm⁻¹ = the effective x₁₁,₆, x₁₁,₆₁ and 2x₁₁,₁₁ to 10⁻⁴ cm⁻¹); full text to ask of the supervisor or the library before any number is scored |
| **90** | Naphthalene far-infrared bands ν₄₆ (782), ν₄₇ (474), ν₄₈ (167 cm⁻¹) rotationally resolved (synchrotron FTIR; ν₄₆ jet-cooled, the others at room temperature) — the companion of item 53 for the lowest modes | Pirali, O.; Goubet, M.; Huet, T. R.; Georges, R.; Soulard, P.; Asselin, P.; Courbe, J.; Roy, P.; Vervloet, M., PCCP **15**, 10141–10150 (2013), DOI 10.1039/c3cp44305a | **Crossref record verified 2026-09-27 (author)**; not read; secondary source for the hot-band lines task if the ν₄₈ sequence of item 53 needs the ν₄₈ origin at rotational precision |
| **91** | Learned Hessian blocks from cheap features — prior art for module 05's object (per-pair blocks of the Hessian predicted by a network), at the DFT level and without a correction between two levels | Feldmann, G.; Steinbach, P.; Bannwarth, C., "A machine learning model for nuclear Hessians based on GFN2-xTB-derived atomistic features", ChemRxiv, 2 February 2026, DOI 10.26434/chemrxiv.10001864/v1; data Zenodo 17748908 (28 November 2025) | **abstract read 2026-09-27 (author; the ChemRxiv page refuses the fetch, the Zenodo record and the search snippet were read)**: block matrices of the Hessian predicted by a feed-forward network from GFN2-xTB features of one single-point; harmonic free energies within 1 kcal mol⁻¹; full text and the reference level of theory to read before any sentence in the proposal compares to it; **cited 2026-09-28 18:5x (the student: name them)** in §3.5 (dated note) and §14; **full text read 19:0x (author; `papers/Feldmann_2026_chemrxiv.10001864_Hessian_blocks_xTB.pdf`, fetched by the student, 45 pages; renamed to the folder's convention 19:1x)**: atom-pair 3 × 3 Cartesian Hessian blocks predicted in a rotated pair frame by one feed-forward network without element-specific parameters; features = geometry, pair dispersion coefficients, GFN2-xTB single-point quantities (Steinbach's atomistic features); target = semi-numerical GFN2-xTB Hessians; proof of principle on GDB-7 (7k structures, MAE 0.29 kcal mol⁻¹ on the TRV free energy), then a fit set of 19,039 equilibrium structures to radon; benchmarks GMTKN55 (MAE 0.57 kcal mol⁻¹), tmQM, S30L (23 of 30 host–guest ΔG within 1 kcal mol⁻¹); IR spectra of perylene–zinc-porphyrin (183 atoms) and a bis-zinc-porphyrin against GFN2-xTB and GFN-FF; weak on imaginary frequencies (equilibrium-only fit set); no cm⁻¹ frequency error, no DFT, no two-level correction; open-source `hessian_ml`. Related-work note of theirs: Domenichini & Dellago's earlier random-forest model was fitted on QM7 at B3LYP/cc-pVDZ. The §3.5 note was checked against the text and corrected the same hour |
| **92** | Hessian learned in internal coordinates, transferred from small to large — the same representational choice as decision 49 (local internal coordinates; small-to-large transfer), for peptides and at one level of theory | Domenichini, G., "Machine learning predictions of the Hessian matrix for peptides chains and small proteins", arXiv:2608.21322 (21 August 2026) | **abstract read 2026-09-27 (author)**: the Hessian learned in internal coordinates ("intrinsic invariance to rotations and translations"), trained on amino acids, predicted for chains of thousands of atoms, for harmonic thermochemistry; **full text read 2026-09-28 18:5x (author, arXiv PDF, 12 pages; on disk as `papers/Domenichini_2026_arXiv_2608.21322_Hessian_peptides.pdf`)**: reference = GFN2-xTB Hessians (no DFT); redundant internal coordinates built after Schlegel, the IC Hessian predicted element by element with local descriptors by a random-forest regressor (and a small network for the diagonal); training set = the 20 proteinogenic amino acids, capped (ACE/NME), conformers; tests = homopeptides of 2–8 residues and proteins to 7,400 atoms; Hessian norm error ≈ 10 % (Table I), ZPVE 1.7 % mean, Gibbs energy 2.2 % mean / 4.6 % max; worst on ring residues (histidine, proline) because in-ring couplings are dropped; no frequencies in cm⁻¹; outlook: a DFT-based set. **Cited 18:5x** in §3.5 and §14 |
| **93** | Quartic force field and VPT2 from a machine-learned potential in about a minute on a laptop (aspirin, 21 atoms, 32,509 cubic constants) — the cheap-anharmonic-step line, not PAH-specific | Kotaru, S.; Qu, C.; Nandi, A.; Houston, P. L.; Bowman, J. M., arXiv:2604.20040 (21 April 2026) | **abstract read 2026-09-27 (author)**: H₂O, protonated oxalate, aspirin; the MLP's training level not in the abstract; no cm⁻¹ numbers in the abstract; context for §7's anharmonic step (our VPT2 runs on analytic DFT Hessians, decision 46), no action |
| **94** | Measured infrared emission of UV-excited gas-phase PAHs (hot; neutral) — the first laboratory emission spectra behind the emission tier | Cook, D. J.; Schlemmer, S.; Balucani, N.; Wagner, D. R.; Steiner, B.; Saykally, R. J., Nature **380**, 227 (1996), DOI 10.1038/380227a0 | **Crossref record verified 2026-09-27 (author)**; not read; hot emission after UV excitation, positions red-shifted and broadened by the internal energy — a tier-1 emission datum, not a scoreboard column |
| **95** | Single-photon infrared emission spectroscopy of UV-laser-excited PAHs, 3–15 µm (hot; neutral; pyrene among them per the secondary sources, to verify) | Cook, D. J.; Schlemmer, S.; Balucani, N.; Wagner, D. R.; Steiner, B.; Saykally, R. J., J. Phys. Chem. A **102**, 1465 (1998), DOI 10.1021/jp9724434 | **Crossref record verified 2026-09-27 (author)**; not read; same role as item 94. (Cook & Saykally, ApJ 493, 793 (1998), opened today, is the *model* paper — simulated emission — not a measurement.) |
| **96** | Far-infrared emission of gaseous naphthalene, chrysene and pyrene (hot; neutral; mostly beyond 15 µm) | Zhang, K.; Guo, B.; Colarusso, P.; Bernath, P. F., Science **274**, 582 (1996), DOI 10.1126/science.274.5287.582 | **record 2026-09-27 (author; abstract read)**; the only gas-phase chrysene emission datum found; far-IR, hot — context for the far-IR bands, not the 6–15 µm scoreboard |
| **97** | Jet-cooled cavity ring-down spectra at 0.2 cm⁻¹, C–H-stretch region only (naphthalene, anthracene, phenanthrene, pyrene, perylene) — a second cold 3 µm column for pyrene beside item 58 | Huneycutt, A. J.; Casaes, R. N.; McCall, B. J.; Chung, C.-Y.; Lee, Y.-P.; Saykally, R. J., ChemPhysChem **5** (2004), DOI 10.1002/cphc.200300776 | **abstract read 2026-09-27 (author)**: heated slit jet; argon-matrix shifts ≤ 3.0 cm⁻¹ except anthracene −7.4; 3 µm only, nothing in 6–15 µm |
| **98** | IRMPD spectra of PAH cations at FELIX (pyrene⁺ among them) — the cation line's gas-phase source class; positions carry the multiphoton red shift | Oomens, J.; van Roij, A. J. A.; Meijer, G.; von Helden, G., ApJ **542**, 404 (2000), DOI 10.1086/309545; Oomens, J.; Tielens, A. G. G. M.; Sartakov, B. G.; von Helden, G.; Meijer, G., ApJ **591**, 968 (2003), DOI 10.1086/375515 | **Crossref records verified 2026-09-27 (author)**; not read; for obstacle 9 / §13 item 18 (which cation reference the supervisor trusts) |
| **99** | FELICE IRMPD of phenanthrene⁺, pyrene⁺ and perylene⁺, 100–1700 cm⁻¹ (mid- to far-IR) — the supervisor is a co-author | Wiersma, S. D.; Candian, A.; Bakker, J. M.; Petrignani, A., MNRAS **516**, 5216 (2022), DOI 10.1093/mnras/stac2627 | **Crossref record verified 2026-09-27 (author)**; not read; cation line, obstacle 9 / §13 item 18 — the natural first reference to ask her about |
| **100** | Ne-tagged infrared predissociation of pyrene⁺ (and C₁₆H₈⁺) in a cryogenic 22-pole ion trap (FELion) — vibrationally resolved cation positions without the multiphoton shift | Panchagnula, S.; Bouwman, J.; Rap, D. B.; Castellanos, P.; Candian, A.; Mackie, C.; Banhatti, S.; Brünken, S.; Linnartz, H.; Tielens, A. G. G. M., PCCP **22**, 21651 (2020), DOI 10.1039/D0CP02272A; arXiv:2007.16156 | **abstract read 2026-09-27 (author)**; the best position source for pyrene⁺ if the cation line is scored; the tagging technique needs an ion, so it is no route for the neutral rungs |
| **101** | Cryogenic electrostatic storage ring (DESIREE): photodissociation action spectroscopy of coronene⁺ versus storage time — hot bands quenched with a 200 ms time constant by infrared radiative cooling | Stockett, M. H. et al., Faraday Discuss. **217** (2019), DOI 10.1039/c8fd00161h | **record 2026-09-27 (author; abstract read)**; electronic bands, not infrared positions; context for the emission cascade tier (the cooling rate), nothing for the scoreboard |
| **102** | Long-wave mid-infrared (6.5–10 µm) cavity-enhanced frequency-comb spectroscopy of buffer-gas-cooled molecules — the instrument class that covers pyrene's 7.7 and 8.6 µm families cold | Baradaran, Charczun, Nambiar, Zou, Lee, Fermann, Weichman, arXiv 2512.04383 (v2, 3 Feb 2026) | **downloaded by the author 2026-09-29 (open access; 24 pp.)**; read: 4 K cell, molecules at 10–20 K, comb-FTS with 75 MHz nominal and sub-nominal resolution, line positions to 0.1–2 MHz (ethane ν₆, gauche-ethanol ν₁₀ near 7.2 µm); solid-sample introduction announced for a future report (their refs 17, 23, 24) — the moment to ask about pyrene; candidate for §6 item 2 of the proposal |
| **103** | Pyrene infrared spectrum from 14 to 723 K in KBr pellets — empirical anharmonic factors for band position and width against temperature | Chakraborty, Mulas, Demyk, Joblin, arXiv 1904.02899 (2019) | **downloaded by the author 2026-09-29 (open access; 42 pp.)**; solid (KBr), not gas; read: empirical temperature coefficients χ′ of the band positions (10⁻² cm⁻¹ K⁻¹, 150–723 K; gas-phase values of Joblin 1995 in brackets): 839.9 cm⁻¹ (11.9 µm) −1.1 (−1.4), 1184.8 (8.4 µm) −0.7 ± 0.15 (−0.9), 1433.6 (6.9 µm) −1.4 (−1.1), 749.4 (13.3 µm) −1.5 ± 0.15 (−1.1); i.e. a hot-vapour source at 500 K sits 3.5–7 cm⁻¹ below the cold position — the temperature term of u_band for pyrene, now with numbers per family |
| **104** | PhD thesis behind item 63: the QCL cavity ring-down slit-jet spectrometer and the pyrene ν68 analysis in full | Brumfield, B. E., PhD thesis, University of Illinois (2011) | **downloaded by the author 2026-09-29 (open access; 244 pp.)**; open at the McCall group site; the instrument description for a request to Stewart's group |
| **105** | Jet-cooled (T_rot ≈ 25 K) rotationally resolved QCL spectra of naphthalene, [1,5]-naphthyridine and biphenyl in the 975–1035 and 1580–1620 cm⁻¹ windows (SPIRALES). **Cold band origins of naphthalene: ν₃₅ = 1012.01379(4) cm⁻¹ (9.9 µm, in-plane C–H bend) and ν₁₉ = 1603.28695(5) cm⁻¹ (6.24 µm, the 6.2 µm family)**; [1,5]-naphthyridine ν₃₂ 1016.84235(3), ν₃₉ 1598.68667(3); biphenyl ν₁₉ 1604.87691(4) | Chawananon, Pirali, Goubet, Asselin, J. Chem. Phys. **157**, 064301 (2022), DOI 10.1063/5.0096777 (HAL hal-03774849, open) | **downloaded and read 2026-09-29 (author; 33 pp.)**; the first cold, resolved origins of naphthalene in the 6.2 and ≈ 10 µm families — R1 becomes decidable there at ≤ 0.001 cm⁻¹; added to module 03's band-origin column as item 105 on 20:0x (PDF grade, six origins with 1 σ) |
| **106** | Focal-point analysis: additive composite energies, each increment at its own basis | East, A. L. L.; Allen, W. D., "The heat of formation of NCO", *J. Chem. Phys.* **99**, 4638–4650 (1993), DOI 10.1063/1.466062 | **record, Crossref-verified 2026-10-07; cited in paper D (composite basis step)** |
| **107** | Focal-point analysis applied to conformational energies; the additivity of correlation and basis increments | Császár, A. G.; Allen, W. D.; Schaefer, H. F., "In pursuit of the ab initio limit for conformational energy prototypes", *J. Chem. Phys.* **108**, 9751–9764 (1998), DOI 10.1063/1.476449 | **record, Crossref-verified 2026-10-07; cited in paper D** |
| **108** | MP2 at the basis-set limit plus a ΔCCSD(T) correction in a smaller basis (the S22 benchmark) | Jurečka, P.; Šponer, J.; Černý, J.; Hobza, P., "Benchmark database of accurate (MP2 and CCSD(T) complete basis set limit) interaction energies of small model complexes, DNA base pairs, and amino acid pairs", *Phys. Chem. Chem. Phys.* **8**, 1985–1993 (2006), DOI 10.1039/B600027D | **record, Crossref-verified 2026-10-07; cited in paper D** |
| **109** | Composite schemes for structures and force fields in computational spectroscopy (review) | Puzzarini, C.; Bloino, J.; Tasinato, N.; Barone, V., "Accuracy and Interpretability: The Devil and the Holy Grail. New Routes across Old Boundaries in Computational Spectroscopy", *Chem. Rev.* **119**, 8131–8191 (2019), DOI 10.1021/acs.chemrev.9b00007 | **record, Crossref-verified 2026-10-07; cited in paper D** |
| **110** | Small-basis correlated methods predict benzene and arenes non-planar (intramolecular basis-set superposition) — anthracene's imaginary CCSD(T)/cc-pVDZ mode | Moran, D.; Simmonett, A. C.; Leach, F. E.; Allen, W. D.; Schleyer, P. v. R.; Schaefer, H. F., "Popular Theoretical Methods Predict Benzene and Arenes To Be Nonplanar", *J. Am. Chem. Soc.* **128**, 9342–9343 (2006), DOI 10.1021/ja0630285 | **record, Crossref-verified 2026-10-07; cited in paper D** |

## Named debts (identical to Frozen_Lines §7)

1. Bos 2025 full text → the actual MAE (item 7).
2. Mackie/Esposito anharmonic method papers (item 12).
3. MNRAS landing for Mai 2025 (item 5); Mulas 2018 landing re-fetch (item 6).
4. Joblin-era T-dependence references (item 20) — **paid 2026-09-06** (items 52 and 64 read in full).
5. Local-CC method and software citations — the DLPNO-CCSD(T) method papers (item 17, NOT
   FETCHED) and the Mester et al. 2025 MRCC overview (item 34, second identifier); items 32,
   33 and 34's Nagy & Kállay are OK; Sylvetsky pinned.
6. C₃₈₄H₄₈ per-species presence in PAHdb v4.00 — an M02 task.

## Method debts (plan 05 only; not in Frozen_Lines because they concern method, not opponents)

- Full texts of items 27 and 37 before any number from them is quoted anywhere (item 28 read in full 2026-09-06; item 30's
  full text was read by the Round-7 Pass B reviewer and its figures are quoted with that
  provenance; the author's own re-read is owed before a scored document quotes them).
- Item 46 (mode-tracking, snippet level) before it is cited as prior art in a scored
  document; item 44 re-read by the author — **done 2026-09-06**.
- The O1NumHess licence and code version, pinned before its pattern construction is used.
- Mester et al. 2025 (MRCC overview) landing page, if MRCC is the chosen code.
- The GPU4PySCF Hessian timing, re-measured (never quoted from the snippet).
- Side project item (a): pin the PySCFAD and pyscf-forge commit hashes actually used (items 48,
  49 — locations now fetched).
- **PAH hot-band shift references** for the u_band temperature term (items 52–53, now named):
  obtain and read before M03 prints u_band — **the first paid debt**, because a pinned per-family
  correction is the only route to decidable C–C families on the existing gas data at R2, and the
  only pin for the R1 hot columns and u_296;
  until then the term is the Ladder §2 floor (χ_max = 0.03 cm⁻¹ K⁻¹, recalled).
- **The M05 reading-2 fallback**: a public Hessian dataset other than Hessian QM9, searched and
  verified before Module 05 starts; none named from recall.
- **QM9's size range** (≤ 9 heavy atoms; no PAH beyond benzene — recalled by the Round-8
  reviewer): verify against the QM9 paper (item 1 of plan 01's bibliography, `Papers/01_…`)
  when the M05 corpus is built.
- Item 50's description PDF, text-extracted and read, before u_band is printed; the 250 °C
  lightpipe temperature used as its default is recalled until then.
- Item 56 (the NIST Quantitative IR database paper) read before u_band is printed: R0's
  "unconditional" rests on the measurement temperature it states.
- Items 57 and 59 (the PNNL/NWIR naphthalene record and its database paper) read, and the record's
  own header fetched, before u_band is printed: R1's "unconditional" rests on them.
- Item 60 read by the author (the Round-10 reviewer's reading is the only one so far).
- Items 61–62 read by the author before M03 builds the tetracene and coronene cold columns; item 63's band origin read before it is used as a one-line check; item 64 with item 52.
- The arm-A override of the pyscf-forge LNO-space construction (item 48 API fact), pinned by
  commit before M1 runs.
- Item 45's MAD figure — **read 2026-09-06**: benzene only, 5.45 cm⁻¹, Table S1; there is no naphthalene figure, so the expected-effect line cites none; item 47's journal landing page; the CMA code/paper details
  (items 42–43) re-read by the author, not only by the Pass B reviewer, before Q7's
  diagonal-only column is specified in a deck.

**Status.** Working bibliography after the 2026-09-03 search pass; readings of 2026-09-06 recorded below; the literature cold read of 2026-09-06 ([Cold_Read_2026-09-06_Literature.md](reviews/Cold_Read_2026-09-06_Literature.md)) addressed the same day; the 2026-09-03 sentence follows: working bibliography after the 2026-09-03 search pass and the same-day Crossref
upgrade. Not a claim that plan 05 is complete.

## Novelty search 2026-09-06 (author, web search; recorded so the proposal's "what is new" table is a measurement, not an assertion)

Eight queries, each read from the result list and, where open, the abstract or full text:

1. "coupled cluster correction to DFT Hessian normal mode displacements off-diagonal force constants sparse recovery 2025 2026" — nearest: Sanders et al. 2015 (bib 24); CMA-2 (bib 43); a 2025 JCTC paper on coupling force constants of metal carbonyls (compliance matrices from full Hessians, DFT benchmarked against CCSD(T); no correction of one level by another — read on PMC).
2. "concordant mode approach CCSD(T) 2025 OR 2026 new paper off-diagonal aromatic" — new: Lahm/Allen/Schaefer group, J. Phys. Chem. A 130, 3249 (2026): CMA extended to 17 intermolecular complexes with MP2 normal modes and CCSD(T)/aug-cc-pVTZ or h-aug-cc-pVTZ targets with MP2/h-aug-cc-pVTZ as Level B (CC-BY; read in full 2026-09-06; item 65). No multi-mode probing, no symmetry blocking, no local CC.
3. "delta-learning Hessian force constants coupled cluster minus DFT machine learning transferable correction vibrational frequencies" — nearest: Δ-ML of DFT-based potentials to CCSD(T) (search-result identifier "Bowman group, JCTC 20, 8807 (2024); ethanol" — unverified, not cited in any scored document; struck from the proposal 2026-09-06); ML Hessians for metastable structures (arXiv 1803.09827); transfer learning to CCSD(T) anharmonic frequencies (Käser & Meuwly, bib). All learn a surface or a Hessian per system or class; none probes a difference Hessian.
4. "frozen PNO OR LNO domains numerical Hessian displaced geometries local coupled cluster discontinuities" — nearest: Madriaga & Crawford 2025 (bib 30, the problem); Psi4 DLPNO manual (no domain freezing); ORCA fixed domains for DLPNO-MP2 (bib 29). Nothing on transported, semicanonicalised frozen fragment spaces measured against canonical CC. **Correction 2026-09-08:** the reading of item 51 surfaced prior art the query missed — domain freezing / merging along a surface (Mata & Werner 2006, item 67), the discontinuity problem (Russ & Crawford 2004, item 68) and residual smoothing (Subotnik & Head-Gordon 2005, item 69). Holding local-correlation domains fixed across geometries is therefore not new in itself (PAO domains, 2006); what remains unclaimed is the LNO-space object transported by projection and semicanonicalised, used for a Δ-recovery, with smoothness and bias measured against canonical CCSD(T). The proposal's table says so since 2026-09-08.
5. "Hessian reconstruction symmetry irreducible representations block sparse recovery vibrational normal modes compressed sensing point group" — nearest: Sanders 2015; symmetry-adapted finite-difference Hessians in AMS (irreps chosen by IR/Raman activity — a full-Hessian shortcut, not a recovery prior).
6. "local coupled cluster harmonic frequencies polycyclic aromatic hydrocarbons CCSD(T) corrected DFT anharmonic infrared 2025 2026" — nearest: Ethereal AI (bib 7); anharmonic PAH spectroscopy reviews; no local-CC harmonic corrections for PAHs found.
7. "Concordant Mode Approach intermolecular benchmarks 2026" — confirms item 2.
8. "normal mode displacements high-level correction low-level Hessian difference CCSD(T) DFT ... multi-mode displacements energies only" — nearest: normal-mode sampling for ML training sets; iGVPT2; Δ-ML as in 3.

**Result.** Every ingredient exists in print; the combination — a symmetry-blocked recovery of the CC−DFT difference Hessian from multi-mode energy patterns, computed in frozen local-correlation spaces transported across geometries, with the probe count and the locality measured per size — was not found. Re-run before the Module-08 paper is written; the 2026 CMA paper is item 65 (CC-BY; read in full 2026-09-06).

## PDFs held locally (2026-09-06; folder `Papers/` at the repository root, git-ignored; open-access sources only)

Fetched by the author with the user's consent; first page checked against the reference. **Held is not read**: each item's status above changes to "read" only when the author has read it and says so, dated.

| item | file | source |
|---|---|---|
| 5 | Mai_2025_MLMD_PAH_MNRAS541_3073.pdf (arXiv v3, 8 pp.) | arXiv:2503.05120 |
| 6 | Mulas_2018_anharmonic_pyrene_coronene_JCP149_144102.pdf (arXiv, 42 pp.) | arXiv:1809.05669 |
| 16 | Kaeser_Meuwly_2021_transfer_learning_CCSDT_JCTC17_3687.pdf (arXiv v2, 70 pp.; arXiv title "MP2 Is Not Good Enough: Transfer Learning ML Models for Accurate VPT2 Frequencies") | arXiv:2103.05491 |
| 30 | Madriaga_Crawford_2025_PNO_discontinuities_JPCA129_10014.pdf (17 pp.) | Europe PMC, PMC12581137 |
| 43 | Kitzmiller_2024_CMA2_JCTC20_10886.pdf (13 pp.) | Europe PMC, PMC11673116 |
| 47 | Williams_2024_Hessian_QM9.pdf (7 pp.) | arXiv:2408.08006 |
| 56 | Chu_1999_NIST_Quantitative_IR_JResNIST104_59.pdf (23 pp.) | nvlpubs.nist.gov |
| 61 | Lemmens_2019_tetracene_jetcooled_AA628_A130.pdf (arXiv v1, 10 pp.) | arXiv:1907.09351 |
| 62 | Lemmens_2021_coronene_jetcooled_ApJ923_238.pdf (11 pp., CC BY) | IOP |
| PySCFAD (side project, item 48's companion) | Zhang_2024_PySCFAD_local_CC_gradients.pdf (29 pp.) | arXiv:2404.03129 |
| 14 | Boese_Klopper_Martin_2005_anharmonic_DFT_MolPhys103_863.pdf (arXiv v1, 32 pp.) | arXiv:physics/0411065 |
| 13 | Lam_2020_QM_ML_anharmonic_JCTC16_1681.pdf (arXiv, 10 pp.) | arXiv:1909.12661 |
| 4 | Mattioda_2020_PAHdb_laboratory_ApJS251_22.pdf (16 pp.) | IOP (bronze OA) |
| 52 | Joblin_1995_gasphase_PAH_temperature_AA299_835.pdf (ADS scan, 12 pp.) | articles.adsabs.harvard.edu |
| 64 | Joblin_1994_gasphase_PAH_heatpipe_AA281_923.pdf (ADS scan, 14 pp.) | articles.adsabs.harvard.edu |
| 57 | Schneider_2024_quantitative_vapor_naphthalene_JQSRT323_109045.pdf (accepted manuscript, 13 pp.) | OSTI 2477598 (green OA) |

From the supervisor, 2026-09-08 (publisher PDFs, personal use; renamed by the author to the convention; texts extracted to `_txt/`):

| item | file | pages |
|---|---|---|
| 59 | Sharpe_2004_PNNL_NIST_quantitative_IR_databases_ApplSpectrosc58_1452.pdf | 10 |
| 53 | Pirali_2009_naphthalene_hot_bands_highres_PCCP11_3443.pdf | 12 |
| 63 | Brumfield_2012_pyrene_rotationally_resolved_JPCL3_1985.pdf | 4 |
| 42 | Lahm_2022_CMA_concordant_mode_JACS144_23271.pdf | 4 |
| 27 | Begue_2005_hybrid_QFF_acetonitrile_JPCA109_4611.pdf | 6 |
| 37 | Ruth_2022_delta_learning_T_corrections_JCTC18_4846.pdf | 10 |
| 46 | Reiher_Neugebauer_2003_mode_tracking_JCP118_1634.pdf | 9 |
| 51 | Pinski_Neese_2018_DLPNO_MP2_derivatives_JCP148_031101.pdf | 6 |
| 51 | Pinski_Neese_2019_DLPNO_MP2_gradient_JCP150_164102.pdf | 29 |
| 66 | Riplinger_Neese_2013_PNO_local_CC_JCP138_034106.pdf | 19 |
| 66 | Riplinger_2013_natural_triples_DLPNO_JCP139_134101.pdf | 14 |
| 66 | Riplinger_2016_sparse_maps_DLPNO_CCSD_JCP144_024109.pdf | 11 |
| 8 | Hudgins_Sandford_1998_matrix_PAH_2to4rings_JPCA102_329.pdf | 15 |
| 12 (10) | Esposito_2024_cyanoPAH_CN_stretch_MNRASL531_L87.pdf (published version, CC BY; downloaded by the user 2026-09-08 from Chapman University Digital Commons, sees_articles/761 — OUP and the repository both bot-block) | 9 |

Housekeeping (2026-09-06 cold read): `Papers/` also holds a byte-identical duplicate of the Käser PDF and a second (MNRAS-typeset) copy of Mai 2025 from plan 03's numbering, plus an untracked local `Papers/README.md` from that era; this table, not that file, is the index.

Checked with OpenAlex and Europe PMC on 2026-09-06: **open at the publisher but bot-blocked**, downloaded by the user the same day and now in `Papers/`: the 2026 CMA paper (CMA_2026_intermolecular_benchmarks_JPCA130_3249.pdf, 12 pp.), Altun 2021 (Altun_2021_local_error_acenes_CPS_JPCA125_9932.pdf, 8 pp.; item 44), Esposito 2024 (Esposito_2024_CH_overtone_benzene_naphthalene_JCP160_211101.pdf, 11 pp.; item 45), Fusè 2024 (Fuse_2024_scaling_up_VPT2_SpectrochimActaA311_123969.pdf, 18 pp.; item 28). **Closed, no author manuscript found** (2026-09-06): Sharpe 2004, Pirali 2009, Brumfield 2012, Lahm 2022, Bégué 2005, Ruth 2022, Reiher 2003, Pinski & Neese 2018 and 2019, Riplinger et al. 2013a, 2013b and 2016, Hudgins & Sandford 1998; the PAHdb-Anharmonic method papers were not looked up individually. These were asked of the supervisor, **and all thirteen arrived on 2026-09-08** (table above); only request item 21 (the PAHdb-Anharmonic method papers, Mackie et al. 2015–2022) is still outstanding. Wang 2025 (item 23) is not: its arXiv full text (HTML) was read 2026-09-03 and the arXiv PDF is fetchable; it was struck from the request on 2026-09-06.

## Readings of 2026-09-06 (author; full texts from `Papers/`; each line says what was taken and where it is used)

- **Olive Dornshuld, Lahm, Kitzmiller, Allen & Schaefer, J. Phys. Chem. A 130, 3249 (2026)** (CMA, intermolecular; CC-BY) — **read in full.** (i) CMA-0A/1A/2A applied to 17 dimers; MP2/haTZ Level B reproduces 435 CCSD(T)/(h)aTZ frequencies to MAE 0.23 cm⁻¹; CMA-2A with 3.0 % of off-diagonals → 0.08 cm⁻¹. (ii) **Symmetry zeroing is standard CMA practice**: "symmetry was rigorously applied ... by zeroing out numerical residuals of F_CMA force constants between coordinates belonging to differing irreducible representations", non-Abelian degenerate blocks averaged — as a clean-up of a *full* Level-A matrix, not as a prior for recovery. Consequence: the proposal's novelty table must not present symmetry blocking as new in itself (patched 2026-09-06). (iii) Their persistent benzene outliers are a **single coupling between ring deformations** (ω ≈ 1155 and 1331 cm⁻¹ at Level A, residuals ∓4 cm⁻¹, cured by one off-diagonal) — independent corroboration of the same-representation coupling our surrogate found at 1186/1357 cm⁻¹ (B3LYP/6-31G*). (iv) **Benzene basis warning**: CCSD(T)/aug-cc-pVTZ gives a spurious 495i cm⁻¹ b₂g puckering mode from near-linear dependence; h-aug-cc-pVTZ (diffuse on C only) is their fix — never use aug-cc-pVTZ for a PAH anchor. (v) Level B: basis quality matters more than correlation level; they recommend MP2/haTZ over CCSD(T)/DZ — supports a triple-ζ production DFT basis for our normal-mode basis. (vi) No multi-mode probing, no difference Hessian, no local CC.
- **Altun, Ghosh, Riplinger, Neese & Bistoni, J. Phys. Chem. A 125, 9932 (2021)** (item 44; open) — **read in full.** CPS(X/Y) extrapolation E = E_X + 1.5·(E_Y − E_X) with T_CutPNO = 10⁻ˣ, 10⁻ʸ, Y = X+1; DLPNO-CCSD(T)/TightPNO error on **acenes** (cc-pVDZ, absolute energies, vs canonical) grows linearly with ring count: at octacene 11.42 / 4.50 / 1.04 kcal/mol for 10⁻⁶ / 10⁻⁷ / CPS(6/7); error is positive (canonical approached from below); (T0) has its own size-dependent error, use iterative (T1); RI error negligible with a large /C basis; basis-set dependence of the local error small at 10⁻⁷ and CPS. **Use:** the threshold line's extrapolation form for our LNO code is the LNO-family analogue (Nagy & Kállay, JCTC 15, 5275 (2019), added to the reading list); the acene slope is the reason the threshold line is measured per rung; for the *difference* Δ₂ what matters is the geometry dependence of that error, which probe M1 measured directly (composite bias 0.03–0.36 cm⁻¹ at tight thresholds).
- **Esposito, Fortenberry, Boersma & Allamandola, J. Chem. Phys. 160, 211101 (2024)** (item 45; CC-BY) — **read in full.** (i) The "≈ 5 cm⁻¹" figure: **benzene only**, Table S1: B3LYP/N07D vs CCSD(T)-F12b/cc-pVTZ-F12 harmonic frequencies, MAD 5.45 cm⁻¹ (0.59 %). Not naphthalene; proposal Risk 4 corrected 2026-09-06. (ii) The PAHdb-Anharmonic method as practised: B3LYP/N07D, custom grid (200 radial, 974 angular), Gaussian 16 semi-diagonal quartic QFF by displacements along normal modes, VPT2 with 2-quanta resonance polyads in a modified SPECTRO; 3–20 µm accuracy vs experiment quoted as MAD 5–10 cm⁻¹ (their refs 21, 40–52); modes below 300 cm⁻¹ removed from the SPECTRO treatment; stick spectra convolved with a 20 cm⁻¹ FWHM Lorentzian. (iii) **Benzene is computed in D₂h** because the DFT code cannot use D₆h — degenerate modes split artificially. Consequence for decision 11: the symmetry prior must use the **full** point group from the deck's own analysis, not the Abelian labels a DFT code prints (patched in the Ladder and the proposal 2026-09-06). (iv) Overtone/combination region 1–3 µm needs 3-quanta states; not a plan-05 target.
- **Fusè, Mazzeo, Longhi, Abbate, Yang & Bloino, Spectrochim. Acta A 311, 123969 (2024)** (item 28; CC-BY) — **read in full (theory, protocol, template results).** Reduced-dimensionality VPT2: cubic and semi-diagonal quartic constants from numerical differentiation of analytic Hessians along a **subset of P active modes** (2P Hessians instead of 2N); a dimensionless indicator **ᾱ_i(j) = |f_iij / (4ω_j)|** ranks which modes must be added for the energy of state i; thresholds κ_E = 0.01 (close to full) and 0.005 (energies within 1 cm⁻¹ of the full treatment on their 75-mode template, fewer than 10 added modes per target state, up to 20 active modes for a fingerprint window); intensities converge less predictably — add the modes involved in 1-1 Darling–Dennison resonances (energy gap < 100 cm⁻¹, |C⁽²⁾| ≥ 0.3) as a second criterion; Fermi test gap < 200 cm⁻¹, energy 1 cm⁻¹, |C⁽¹⁾| ≥ 0.1; passive modes for large-amplitude motions; a full force field of their Ru complex would cost ≥ 445 harmonic Hessians. **Use:** this is the concrete route for the anharmonic DFT step at R3 and above (the largest R6 cost in the Budget): differentiate only along the scored modes and the ᾱ-selected partners, with the DDR test; the numbers κ_E and the resonance thresholds are candidates for the pilot note.

Reading list additions from these four: Nagy & Kállay, J. Chem. Theory Comput. 15, 5275 (2019) (LNO threshold extrapolation; DOI 10.1021/acs.jctc.9b00511 — **record verified and abstract read 2026-09-10**: "Approaching the Basis Set Limit of CCSD(T) Energies for Large Molecules with Local Natural Orbital Coupled-Cluster Methods"; the Loose / Normal / Tight threshold hierarchy; Normal within 0.2–0.3 (max 0.6–1.0) kcal/mol and Tight 0.1 (max 0.2–0.5) kcal/mol of CCSD(T) on reaction and interaction energies; CBS by extrapolation; ACS hybrid open access but bot-blocked to scripts — the user can download it (PDF request item 28)); Esselman et al., J. Am. Chem. Soc. 145, 21785 (2023) (benzene equilibrium structure and the ω₈ question; from CMA 2026 ref. 31 — **record verified and abstract read 2026-09-10**: Esselman, Zdanovskaia, Owen, Stanton, Woods & McMahon, "Precise Equilibrium Structure of Benzene", DOI 10.1021/jacs.3c03109; the abstract is about the r_e / r_e^SE structure from CCSD(T)/cc-pCV5Z with corrections, R_CC = 1.3913(1) Å, R_CH = 1.0809(1) Å; whether it carries the harmonic-frequency basis-set figure decision 26's input (ii) needs is not decidable from the abstract; closed; asked of the supervisor, item 27); Mackie et al., J. Chem. Phys. 143, 224314 (2015) (PAHdb anharmonic QFF spectra of naphthalene, anthracene, tetracene — the first of item 12's set; full reference from Esposito's ref. 21).


## Readings of 2026-09-06 — laboratory sources (module 03 preparation; author; full texts and scans from `Papers/`)

Purpose: before `m03_band_uncertainty.py` (probes README 2a) prints u_band, every laboratory
source it will quote has been read, and the numbers it will need are transcribed here with page
references so that 2a copies, not recalls. Every number below is transcribed from the paper
named; the few derived numbers are marked "author's arithmetic" and become binding only when 2a
prints them.

### R0 — Chu, Guenther, Rhoderick & Lafferty, J. Res. NIST 104, 59 (1999) (item 56)

- **Conditions.** Benzene-in-nitrogen samples, nine transmission spectra (three gravimetric
  concentrations × three path lengths); absorption coefficients corrected to **296 K and
  760.0 Torr** by the ideal-gas law (§2.3). Nominal resolution **0.12 cm⁻¹** (0.125 cm⁻¹),
  boxcar apodisation, zero-filling factor 2, detector-nonlinearity correction (§2.5).
- **Wavenumber scale.** Calibrated on 158 water-vapour lines against Toth's Kitt Peak list;
  RMS deviation after the linear correction **0.0042 cm⁻¹**, quoted by the authors as the standard
  uncertainty of the frequency (§2.4). This is the R0 position-calibration term.
- **Intensity.** Expanded relative uncertainty (k = 2) for benzene **3.3 %** for α > 10⁻⁴
  (Table 3; benzene has the largest B coefficient of the six compounds — "an effort is
  currently underway to improve the benzene results", §3.2). Detector nonlinearity contributes
  1 % (Table 4).
- **Not certified.** Absorption coefficients are **not certified where H₂O (1325–1900 and
  3550–3950 cm⁻¹), CO (2050–2225 cm⁻¹) and CO₂ (2295–2385 cm⁻¹) absorb** (§3.3).
  **Consequence for the R0 intensity scoreboard (decision 18):** the benzene e₁u C–C band near
  1480 cm⁻¹ lies in a non-certified region; its integrated intensity is scored only as a
  labelled non-certified column, the position is unaffected (the wavenumber calibration is
  global). The certified intensity families at benzene are therefore the C–H out-of-plane
  (≈ 673 cm⁻¹), the C–H in-plane (≈ 1038 cm⁻¹) and the C–H stretch (≈ 3050 cm⁻¹, outside
  the water region).

### R1 — Schneider et al., J. Quant. Spectrosc. Radiat. Transfer 323, 109045 (2024) (item 57)

- **Method.** Solids dissolved in a solvent and disseminated by a syringe pump into a metered N₂
  flow (disseminator-flow method), measured in a thermostatted **8.05 m White cell** at
  ambient pressure (748–766 Torr N₂), resolution **0.112 cm⁻¹**, 256 co-added scans; the
  solvent signature (CS₂ and/or CCl₄) is removed spectrally. **Naphthalene was analysed in CS₂
  only** (§3.2, Fig. 6 caption).
- **Units and temperature.** Composites are normalised to **1 ppm-m at 296 K, 1 atm**; the burden
  measured at the cell temperature is converted to 296 K by the temperature ratio (Eq. 3 and
  text). The cell temperature is stated as **25 °C** in the methods (§2.3, "White cell
  thermostatted at 25 °C"; dicyclopentadiene example "all at 25 °C") and as **50 °C** in the
  Fig. 6 caption ("Resultant composite spectra (50 °C)") and in the introduction ("quantitative
  50 °C gas-phase IR spectra for those compounds" — added 2026-09-06 after the cold read; it tilts the
  default towards 50 °C). The paper does not resolve this for
  naphthalene; **2a takes T_source from the header of the PNNL/HITRAN naphthalene record and
  prints which it found.** At 50 °C the temperature term is χ·27 K — with the pyrene 6–15 µm
  slopes of item 52 as the nearest measured stand-in (0.009–0.017 cm⁻¹ K⁻¹) that is
  0.25–0.5 cm⁻¹, well under τ; at 25 °C it is u_296 alone.
- **Intensity.** Systematic uncertainty **±8 % (2σ)** for the solids-flow composites (§3.3 and
  the conclusions; 7 % for the liquid disseminator alone). This is the R1 intensity-scoreboard
  uncertainty.
- **Naphthalene 6–15 µm temperature slopes are not measured anywhere in items 52/64** (Joblin
  1995 gives naphthalene at 3.3 µm only). The R1 hot WebBook columns therefore use pyrene's
  measured slopes as a labelled stand-in until item 53 (Pirali 2009) is read.

### R2/R3 hot gas — Joblin, d'Hendecourt, Léger & Défourneau, A&A 281, 923 (1994) (item 64)

- **Conditions.** Oven with diamond windows, **≈ 200 Torr N₂** bath, PAH working pressure
  ≈ 50 Torr, Bomem DA8, **1 cm⁻¹ resolution** (5 cm⁻¹ for gas-phase ovalene); pyrene at 570 K,
  coronene at 770 K, ovalene at 820 K; Ne matrix at 4.2 K (1:1000); solid in CsI pellets at
  300 K (§3.1). Purities: pyrene 99 %, coronene 97 %, ovalene 96 %. A contaminant band set
  (2947, 1265, 1080, 1021, 810 cm⁻¹) appears above 600 K and was subtracted (§3.2.1).
- **Positions (Table 2, coronene, cm⁻¹; gas 770 K / solid 300 K / Ne 4 K):**
  3.3 µm 3051, 3017 / 3050, 3018 / 3070, 3035; 5.3 µm 1894 / 1918, 1907, 1891 / 1926, 1913,
  1898; 5.6 µm 1790, 1770 / 1798, 1780 / 1810, 1800, 1787; 5.9 µm 1705, 1682, 1642 / 1715,
  1690, 1650 / 1720, 1697, 1658; 6.2 µm 1599 / 1615, 1608 / 1622, 1610, 1600; **7.6 µm 1308 /
  1314 / 1317**; **8.8 µm 1136 / 1136, 1125 / 1139, 1137**; **11.8 µm 848 / 848 / 857**;
  13.0 µm 767 / 770, 764 / 772, 769; 18.3 µm 545 / 550, 545, 543, 540 / 549.
  Pyrene (Table 1, gas 570 K / solid / Ne): 3.3 µm 3052 / 3048, 3030 / 3066, 3053; 6.2 µm
  1597 / 1597 / 1605; 7.0 µm 1432, 1305, 1240 / 1435, 1314, 1242 / 1437, 1311, 1244; 8.5 µm
  1183 / 1185 / 1185; 9.1 µm 1095 / 1096 / 1098; 11.9 µm 840 / 840 / 844; 13.5 µm 740 / 748 /
  745; 14.1 µm 710 / 710 / 712; 18.5 µm 541 / 542 / 542. The authors' summary (§3.2.2): shifts
  between the three phases vary band to band **but are below 1 %**; Ne is always blue of the
  hot gas, mostly a temperature effect (Paper II).
- **Integrated cross sections (Table 5, coronene gas 770 K, σΔλ in 10⁻²⁵ cm³; the only stated
  uncertainty is 20 % for the repeat of the 11.8 µm coronene band, §3.2.3):** 3.3 µm 29; 5.3 µm 7.2; 5.6 µm 5.3; 5.9 µm 7.3; 6.2 µm 8.8; 7.6 µm 29;
  8.8 µm 19; 11.8 µm 259; 13.0 µm 76; 18.3 µm 248. Pyrene gas 570 K (Table 4): 3.3 µm 22;
  6.2 µm 6.5; 7.0 µm 7.6; 8.5 µm 11; 9.1 µm 6.1; 11.9 µm 220; 13.5 µm 57; 14.1 µm 150;
  18.5 µm 22. Phase effects (§3.2.3): solid attenuates the C–H in-plane modes by ≈ 3, Ne
  attenuates the out-of-plane and C–C 16–18 µm modes by ≈ 5; the 6.2 and 7–8 µm C–C
  fundamentals are little affected. These are the only absolute gas-phase intensities at R2/R3;
  they are hot and ±20 %, so they enter as labelled columns, not as the intensity scoreboard of
  decision 18 (which stays R0/R1).

### R2/R3 temperature term — Joblin, Boissel, Léger, d'Hendecourt & Défourneau, A&A 299, 835 (1995) (item 52)

- **Conditions.** Same oven, 200 Torr N₂, type-K thermocouple **±0.5 K**, spectra every 50 K;
  Kirchhoff check (naphthalene absorption = emission at 420 K, Fig. 2). Positions read at the
  peak (P), at the half-maximum midpoint (H) or in the hole between two maxima (D).
- **Table 1 — linear fits ν(T) = ν_L(0) + χ′T (cm⁻¹, cm⁻¹ K⁻¹):**

  | molecule | band | ν_L(0) | χ′ |
  |---|---|---|---|
  | naphthalene | 3.3 µm (D) / (H) | 3066.9 / 3074.7 | −1.39e-2 / −2.01e-2 |
  | pyrene | 3.3 µm (P) / (H) | 3067.2 / 3062.9 | −2.84e-2 / −2.22e-2 |
  | pyrene | 8.5 µm (D) / (H) | 1187.5 / 1187.9 | −9.30e-3 / −1.00e-2 |
  | pyrene | 12 µm (P) / (H) | 846.5 / 847.6 | −1.43e-2 / −1.69e-2 |
  | coronene | 3.3 µm (P) / (H) | 3076.4 / 3077.2 | −3.28e-2 / −3.52e-2 |
  | coronene | 6.2 µm (P) / (H) | 1627.9 / 1635.1 | −3.82e-2 / −4.36e-2 |
  | coronene | 7.7 µm (P) / (H) | 1326.6 / 1325.9 | −2.24e-2 / −2.38e-2 |
  | coronene | 8.8 µm (H) | 1141.5 | −8.40e-3 |
  | coronene | 11.8 µm (P) / (H) | 860.3 / 865.0 | −1.61e-2 / −2.30e-2 |
  | ovalene | 3.3 µm (P) / (H) | 3081.9 / 3082.3 | −4.20e-2 / −4.90e-2 |

- **Table 2 — width fits Δν(T) = Δν_L(0) + χ″T:** naphthalene 3.3 µm 18.36, 3.53e-2; pyrene
  3.3 µm 5.30, 3.40e-2; pyrene 8.5 µm 7.92, 1.56e-2; coronene 3.3 µm −10.03, 4.18e-2; coronene
  7.7 µm 3.44, 1.22e-2; coronene 8.8 µm 5.77, 1.26e-2; ovalene 3.3 µm −7.69, 5.60e-2 (the
  6.2 µm coronene width is constant with T). Widths grow at least linearly; rotation
  contributes ∝ √T (§4.2). **These are the "drawn, not predicted" width inputs of decision 18
  for hot columns.**
- **Model (§4.1).** δ_i(T) = Σ_k X_ik n̄_k(T) with Bose occupations (Eqs. 3–5); for
  k_BT ≫ hcν_k this is linear, δ_i = (k_BT/hc) Σ X_ik/ν_k (Eq. 6), so the observed linearity
  means the shift is dominated by low-frequency modes (ν_k ≪ 700 cm⁻¹). Replacing the bath by one
  mean mode ν_m with constant X_im, the slope gives X_im/ν_m and the Ne position gives ν_i(0);
  **ν_m ≈ 303 cm⁻¹ for coronene and 221 cm⁻¹ for pyrene** (3.3 µm band). The linear intercept
  ν_L(0) is not the 0 K position: the Bose form saturates, so ν(0) lies below ν_L(0). Hot bands
  of the ν_i mode itself sit at 2X_ii ≈ −130 cm⁻¹·v_i for the C–H stretch (resolved), unresolved
  elsewhere.
- **Consequences for the Ladder's temperature term (recorded in the Ladder as a dated note
  of 2026-09-06):**
  1. The recalled χ_max = 0.03 cm⁻¹ K⁻¹ is **exceeded** by the coronene 6.2 µm band (−0.038 /
     −0.044) and by every 3.3 µm band of coronene and ovalene. Measured 6–15 µm slopes: 7.7 µm
     0.022–0.024; 8.5–8.8 µm 0.008–0.010; 11.8–12 µm 0.014–0.023; 6.2 µm 0.038–0.044. The
     pinned per-family χ_F replaces the single χ_max; where a family has no measured slope the
     largest measured slope in the 6–15 µm window (0.044) is the floor.
  2. **u_296 per family from the paper's own model (author's arithmetic, to be reprinted by
     2a):** with X_m = χ′·hcν_m/k_B and n̄_m(296 K), δ(296) − δ(0) = χ′·(hcν_m/k_B)·n̄_m(296):
     coronene (ν_m = 303 cm⁻¹ → 436 K, n̄ = 0.297) gives **130 K·|χ′|**: 6.2 µm 5.0–5.7,
     7.7 µm 2.9–3.1, 8.8 µm 1.1, 11.8 µm 2.1–3.0, 3.3 µm 4.3–4.6 cm⁻¹; pyrene (ν_m = 221 cm⁻¹
     → 318 K, n̄ = 0.519) gives **165 K·|χ′|**: 8.5 µm 1.5–1.7, 12 µm 2.4–2.8, 3.3 µm 3.7–4.7
     cm⁻¹. The linear bound |χ′|·296 K is 2–2.3× larger (coronene 6.2 µm 11–13 cm⁻¹). The
     recalled 5 cm⁻¹ at R2 covers the measured pyrene families; at R3 the 6.2 µm C–C family
     needs 5–6 (Bose) and the recalled value had no R3 entry. u_296 at naphthalene has no
     measured 6–15 µm input (only the 3.3 µm slope); 2a labels its stand-in.
  3. **Matrix residual, Ne minus ν_L(0)** (items 64/52): coronene 3.3 µm −6, 6.2 µm −6 (P),
     7.7 µm −10, 8.8 µm −2.5, 11.8 µm −3 to −8; pyrene 3.3 µm −1, 8.5 µm −2.5, 12 µm −2.5 to
     −3.6 cm⁻¹. Part of this is the Bose saturation (ν(0) below ν_L(0) by ≈ |χ′|·hcν_m/2k_B,
     ≈ 5 cm⁻¹ at coronene 7.7 µm), the rest is the Ne host. The PAHdb column is **Ar at 15 K**
     (item 4), a different host; the M03 matrix–gas gate measures |matrix − gas| on the PAHdb
     values directly, as written, and these Ne residuals are the expected order (2–10 cm⁻¹).

### R2/R3 cold gas — Lemmens et al., A&A 628, A130 (2019) (item 61) and Lemmens, Rijs & Buma, ApJ 923, 238 (2021) (item 62)

- **Method.** Laser-desorption jet, IR-UV ion-dip with FELIX (5–100 µm) and an OPO for
  2950–3150 cm⁻¹; **FELIX bandwidth 0.5–1 % of the IR frequency** (2021 §2; 2019 §2 quotes
  1 %), i.e. 6–13 cm⁻¹ at 1300 cm⁻¹ and 4–9 cm⁻¹ at 850 cm⁻¹; T_rot ≈ 2 K (2021).
  Predictions in the 2021 paper are convolved with a Gaussian of FWHM 1 % of the frequency.
- **Coronene, Table A1 (2021), exp cm⁻¹ (rel. int.):** 121.1 (0.004), 381.1 (0.03), 549.2
  (0.61), 770.1 (0.21), **854.6 (1.00)**, 1132.1 (0.19), 1208.1 (0.08), 1306.4 (0.35),
  1607.1 (0.23), 1694 (0.09), 1774.4 (0.09), 1902.8 (0.12). The 1694/1774/1903 bands are
  combination bands (their text). Tetracene (2019, Table A.2): ≈ 30 bands 548–1970 cm⁻¹, as
  recorded on 2026-09-05.
- **Cross-source check at coronene (cm⁻¹; hot = item 64 Table 2 at 770 K, Ne = item 64,
  cold = item 62, slope = item 52):**

  | band | hot 770 K | Ne 4 K | cold jet | cold − hot | linear thermal expectation (−χ′·770) | verdict |
  |---|---|---|---|---|---|---|
  | 18.3 µm | 545 | 549 | 549.2 | +4.2 | (no slope) | cold between hot and Ne |
  | 13.0 µm | 767 | 772 | 770.1 | +3.1 | (no slope) | cold between hot and Ne |
  | 11.8 µm | 848 | 857 | 854.6 | +6.6 | +12 to +18 | cold between hot and Ne |
  | 8.8 µm | 1136 | 1139 | 1132.1 | **−3.9** | +6.5 | **cold below hot** |
  | 7.7 µm | 1308 | 1317 | 1306.4 | **−1.6** | +17 to +18 | **cold below hot** |
  | 6.2 µm | 1599 | 1610 / 1622 | 1607.1 | +8.1 | +29 to +34 | cold between hot and Ne |

  The out-of-plane and low-frequency families behave as the temperature model says; the
  7.7 and 8.8 µm families do not — the cold value sits 10–19 cm⁻¹ from where the slope table
  puts a cold band, of the order of the FEL bandwidth there (6–13 cm⁻¹). **Consequence (as first
  written 2026-09-06):** the R3 cold column carries the larger of the FEL bandwidth and this
  disagreement as its resolution term and its 7.7 and 8.8 µm families are inconclusive by
  measurement. **Superseded 2026-09-08 (decision 24, P16)** after the proposal cold read's
  objection that a linear hot-band extrapolation over several hundred kelvin is the weaker
  witness: the jet-cooled band is the primary cold column with the FEL bandwidth as its
  uncertainty, the hot-extrapolated position a second labelled column, and a family is
  inconclusive only when the two columns disagree on the verdict; the disagreement itself is
  printed beside both.
- 2021 also reports that Gaussian's GVPT2 gave unrealistic C–H out-of-plane shifts for the
  larger PAHs of that paper (their §3): a known failure mode our resonance treatment at R3+
  must not reproduce; the 121 cm⁻¹ drumhead mode is 4 % off anharmonically and 1 % off
  harmonically (shallow potential).

### Matrix scoreboard — Mattioda et al., ApJS 251, 22 (2020) (item 4)

- **Conditions.** Ar:PAH > 1000:1 co-deposited on a CsI window at **15 ± 3 K** (Appendix A),
  10⁻⁷–10⁻⁸ Torr; FTIR at **0.5 cm⁻¹**, 250–500 scans; purity ≥ 99 % (§2.1). Detection limit
  ≈ 5 km mol⁻¹ (older instrument) and ≈ 2 km mol⁻¹ (since the early 2000s) (§2.2).
- **Positions.** Isolated bands at the apex; discernible members of complexes integrated
  separately; undiscernible complexes (often the C–H stretch region) integrated whole and
  reported at the strongest peak (§2.3) — so the C–H stretch column is a family centroid, not a
  mode.
- **Intensities are not theory-independent.** The column density is fixed by scaling the sum
  of measured integrated absorbances over **1550–500 cm⁻¹** to the sum of the computed
  A-values of the same molecule in PAHdb's computed library ("their sum is generally accurate
  to within 10–20 %", Eq. 8, §2.3); the C–H stretch (> 1550) and the far-IR (< 500) are excluded
  from the sum. Pre-2000 publications reported relative intensities only; the A-values now in
  the database were derived later and exist only there. **Consequence for decision 18:** the
  matrix column can score **relative** intensities within 500–1550 cm⁻¹ only, and never an
  absolute intensity; the absolute intensity scoreboard stays R0/R1 (items 56, 57), exactly as
  decided. The 15 cm⁻¹ emission red-shift convention is mentioned as customary and questioned
  (Mackie et al. 2018) — irrelevant to absorption scoring, recorded so it is never applied.
- Ion spectra (photolysis, 20 % conversion, anion/cation split 50–50 when both are seen) are
  outside the neutral scope of the Ladder.

### What this closes and what stays open

- Closed: the temperature term's pinned reference (items 52, 64) — the recalled χ_max and
  u_296 are replaced by the table above through the Ladder's dated note of 2026-09-06; the R0
  and R1 series conditions (items 56, 57) that R0/R1 "unconditional" rests on; the matrix
  column's intensity status (item 4).
- Open: item 53 (Pirali 2009, naphthalene hot bands) for a naphthalene 6–15 µm slope; item 59
  (Sharpe 2004) for the PNNL series documentation, which should settle the 25 °C / 50 °C
  question if the record header does not; item 63 (Brumfield 2012) for the single cold pyrene
  band origin. All three are on the supervisor's list.

## Readings of 2026-09-08 — the thirteen PDFs from the supervisor (author; texts extracted from the publisher PDFs in `Papers/`)

Requested on 2026-09-06 (`PDF_Request_2026-09-06.md`), received 2026-09-08, renamed to the
convention and read the same day. Five were read in full (Sharpe, Pirali, Brumfield, Lahm, Bégué);
the eight method and matrix papers were read for their abstracts, the sections the plan leans on,
and their conclusions, and the status cells say which. Per paper: what it says, and **whether it
changes the plan**.

### Changes the plan (two dated notes, one new proposal)

- **Pirali, Vervloet, Mulas, Malloci & Joblin, PCCP 11, 3443 (2009)** (item 53) — **read in full.**
  Gas-phase naphthalene at **300 K**, 0.1 mbar flowing through an 8 m White cell, Bruker IFS 125
  at **0.005 cm⁻¹**, 48 h acquisitions (50–500 cm⁻¹ with a bolometer, 500–3500 cm⁻¹ with MCT).
  Rotational structure is never resolved; positions are the **heads of the Q branches**. Table 1,
  experimental fundamentals (cm⁻¹): b1u ν20 1392.5, ν21 1268.0, ν22 1130, ν24 358.7; b2u ν29 3057,
  ν30 3042, ν31 1514.3, ν32 1361.1, ν33 1210.2, ν34 1135.5, ν35 1011.89, ν36 619.5; b3u ν45 959.04,
  ν46 782.33, ν47 473.33, ν48 166.4 (the calculated column is Cané et al.'s B971/TZ2P anharmonic
  set, e.g. 1388.4 / 1265.2 / 1130.5 / 358.7 / 3048.1 / 2989.9 / 1504.3 / 1357.9 / 1209.8 / 1144.2 /
  1012.1 / 623.7 / 958.9 / 783.4 / 473.2 / 166.4). The c-type (b3u, out-of-plane) bands show sharp Q
  branches in which **the fundamental is resolved from its hot-band sequences** (up to four quanta
  of ν48 at 166 cm⁻¹ and of the IR-inactive ν13 at ≈ 195 cm⁻¹ are populated at 300 K; sequence
  spacing 0.3 cm⁻¹ measured, 0.4 modelled for ν46 + nν48). Table 2, effective anharmonic constants
  from the spectrum (the extracted text lost the minus signs; values without an explicit plus are
  negative in the paper's convention, to be re-checked on the page before 2a copies them): x46,48
  0.3, x46,13 +0.58, x46,16 2.3, x45,48 0.29, x45,13 0.46, x45,16 2.3, x45,28 +0.4, x45,47 1.1, x47,47
  +0.9 cm⁻¹. Statements the plan uses: "typically a redshift of 2 × 10⁻² cm⁻¹ K⁻¹ is observed for
  the CH stretch modes" (their refs 9, 18); "the well-known temperature-dependent shifts seen in band
  positions measured at low resolution are accounted for by anharmonic hot-band structure"; the
  hot-band structure "accounts almost entirely for the apparent width of unresolved Q branches";
  Cané's anharmonic constants predict 1 ← 0 transitions "with an accuracy better than 5 cm⁻¹ in the
  full IR range"; the CH-stretch group is predicted ≈ 15 cm⁻¹ below experiment; the model's own
  accuracy for a single hot-band position is ≈ 0.5 cm⁻¹. A 373 K low-resolution (1 cm⁻¹) spectrum
  from Joblin's thesis is used for the overview figures. **Why it changes the plan:** the
  temperature term u_296 in the Ladder models the 0 → 296 K *shift of a band*; Pirali shows that at
  300 K the fundamental of a c-type band does not move — the envelope acquires hot-band satellites
  around a fundamental that stays put, and at 0.005 cm⁻¹ the fundamental's Q head is read directly.
  For the sixteen fundamentals of Table 1 there is therefore an R1 gas-phase position source whose
  temperature term is not a shift at all. Named today as an R1 column (Ladder dated note
  2026-09-08); **its u_T treatment is proposal P11** below, because it changes how a class of
  sources is scored.
- **Pinski & Neese, JCP 148, 031101 (2018) and JCP 150, 164102 (2019)** (item 51) — abstracts,
  Lagrangian sections, the localisation passage and the conclusions read. (i) The DLPNO-MP2
  gradient needs constraints for PNO relaxation; "omitting PNO-specific constraints can lead to
  dramatic errors for orbital-relaxed properties" (2018). (ii) **"Localized molecular orbitals of
  systems belonging to various symmetry groups may be subject to continuous degeneracies"** —
  benzene's π orbitals under Pipek–Mezey are the named case — which makes the coupled-perturbed
  localisation equations singular; they modify the localisation constraint in the Lagrangian, and
  note this "is of general relevance for derivatives of local correlation methods" (2019,
  conclusions; their §II cites Werner & Pflüger's domain merging for benzene and Toyota/Nakatsuji's
  minimum orbital-deformation mapping of reference orbitals onto perturbed geometries). (iii)
  "Discontinuities of the potential energy surface represent a well-known problem of local
  correlation methods" (ref. 136, Russ & Crawford 2004); remedies: **domain freezing or domain
  merging (Werner and co-workers, ref. 137: Mata & Werner 2006)** and smoothing functions in the
  residual equations (ref. 138, Subotnik & Head-Gordon 2005); with default thresholds "small
  discontinuities are still present … usually on a scale of several µE_h and can be systematically
  reduced with tighter thresholds"; a 14 µE_h discontinuity at a hydrogen-bond minimum came from
  auxiliary-domain reassignment, a 0.35 mE_h one from PAO-domain reassignment at loose thresholds.
  **Why it changes the plan:** (a) the novelty table's fourth row named ORCA's fixed domains and
  Madriaga & Crawford as the nearest work; **freezing domains along a surface is 2006 prior art**
  (item 67) and is now named there — the unclaimed part is the transported, semicanonicalised LNO
  object for a Δ-recovery, measured against canonical CC; (b) the side project's M2 gradient must
  handle the continuous PM degeneracy on the D₆h rungs explicitly (M1 §2.4 measured the arbitrary
  landing; Pinski & Neese give the remedy) — added to the side project's risks; (c) the
  "several µE_h" figure is the same class as M1's 7–11 µE_h (normal) and 0.05–3.4 µE_h (tight)
  for the re-selecting arms — a published anchor for what M1 measured.

### Confirms the plan, adds numbers (statuses updated; no rule changes)

- **Sharpe, Johnson, Sams, Chu, Rhoderick & Johnson, Appl. Spectrosc. 58, 1452 (2004)** (item 59)
  — **read in full.** PNNL: Bruker IFS 66v/S, **0.112 cm⁻¹** boxcar, 19.94 / 19.96 cm gold-plated
  thermostatted single-pass cell, sample 0.1–13 kPa backfilled with UHP N₂ to **760 ± 5 Torr**,
  sample temperatures **5, 25 and 50 °C (all ± 1 °C)**, typically twelve burdens at 25 °C and six
  each at 5 and 50 °C; wavenumber calibration on 165 CO / N₂O lines, RMS **0.0018 cm⁻¹**
  (NIST: 158 water lines, 0.0042 cm⁻¹); positional uncertainty ≤ 0.005 cm⁻¹; statistical 1σ
  < 2 %, systematic (Table III: path 0.5 %, temperature 0.2 %, pressure 0.1 %, baseline 0.2 %,
  MCT nonlinearity 1 %) **2.3 % at 2σ**; NIST–PNNL cross-comparison of 26 bands of 12 compounds,
  benzene among them, RMS 1.66 %, mean −0.63 %. NIST measured at **23 °C** (Table II), data
  corrected to 296 K and offered at 25 °C only; PNNL data offered at 5 / 25 / 50 °C "when chemical
  properties are amenable", **each record with a metadata PDF describing sample conditions**.
  Sample emission is not corrected in either library: below ≈ 1100 cm⁻¹ it raises apparent cross
  sections by 0.4 % (methanol) to 0.9 % (SO₂) at 25 °C and 1.0–1.8 % at 50 °C (their ref. 36).
  **Consequence:** 2a takes the naphthalene record's temperature from its own metadata PDF (the
  2004 static cell is not the 2024 solids-flow White cell, so the 2004 paper cannot settle
  Schneider's 25 / 50 °C); the PNNL wavenumber term is 0.0018 cm⁻¹; the R0 intensity rows below
  1100 cm⁻¹ (the 673 cm⁻¹ C–H out-of-plane band) carry the uncorrected-emission caveat as a
  labelled ≤ 1 % systematic.
- **Brumfield, Stewart & McCall, J. Phys. Chem. Lett. 3, 1985 (2012)** (item 63) — **read in
  full.** Pyrene ν68 (B3u; C–H in-plane bend with in-plane motion of the two central carbons),
  quantum-cascade-laser cavity ring-down, Ar slit-jet expansion from a 420 K oven, 6 mm downstream;
  1182.77–1185.06 cm⁻¹ recorded; calibration 0.00049 cm⁻¹ on SO₂; line width 0.0004 cm⁻¹; 694
  lines (2,222 transitions) fitted, residual SD 0.00053 cm⁻¹; **band origin ν₀ = 1184.035595(20)
  cm⁻¹**; ground-state A, B, C = 0.03372547(66), 0.01855623(43), 0.01197350(33) cm⁻¹, changing by
  −0.013 %, +0.0006 %, −0.015 % on excitation, no centrifugal-distortion constants needed;
  T_rot ≈ 23 K; Q_vib = 1.41 ± 0.17, i.e. **T_vib ≤ 111 K (3σ)**; matrix-vs-gas shifts "on the order
  of several wavenumbers" cited as the reason such data are needed. **Use:** exactly what the
  Ladder's 2026-09-05 note assigned — one cold band origin for the R2 pyrene C–H in-plane family,
  a one-line check; 2a scores it with u_band = 0.0005 cm⁻¹ and class "cold, resolved".
- **Lahm, Kitzmiller, Mull, Allen & Schaefer, J. Am. Chem. Soc. 144, 23271 (2022)** (item 42) —
  **read in full.** CMA: high-level force constants in the basis of **internal-coordinate**
  concordant normal modes from a lower level (nc = natural internal coordinates, dc = delocalised);
  1,581 CCSD(T)/cc-pVTZ frequencies of 122 G2 molecules; raw Level-B errors MAD 10–11 cm⁻¹, range
  −109 to +194; CMA-0A(nc) **MAD 0.16–0.23 cm⁻¹, SD < 0.5**, > 99 % of frequencies within 1.5 cm⁻¹;
  outliers > 2.5 cm⁻¹: seven (CCSD(T)/cc-pVDZ modes) and three (B3LYP/6-31G(2df,p) modes), "most …
  involving aromatic rings" — benzene ω5(b1g) ring deformation 1001.2 cm⁻¹ **+4.6**, pyridine,
  pyrrole, furan ring deformations 2.9–3.4, benzene ring puckering 674.7 **+3.4** (B3LYP modes) —
  each repaired to ≤ 1.1 cm⁻¹ by one CMA-1A(1) coupling; speed-up 7–10×; cyclopentene at
  CCSD(T)/cc-pV5Z every frequency within 1.0 cm⁻¹ at 1/7 the cost. Two remarks that matter to us:
  "a subtle dependence on the internal coordinates (S) chosen … arises whenever some elements of
  F_CMA are ultimately dropped" — our Δ₂ lives in the DFT Cartesian normal-mode basis and drops
  elements by the symmetry prior, so the same caveat applies and is what the dry run's ρ measures;
  and aromatic-ring deformations are "pathologically sensitive to the atomic-orbital basis set"
  (their ref. 10) — the same family the CMA 2026 paper and our rehearsal flagged. Confirms the
  diagonal-first premise and the ring-mode caveat; no rule changes.
- **Bégué, Carbonnière & Pouchan, J. Phys. Chem. A 109, 4611 (2005)** (item 27) — **read in
  full.** Acetonitrile: quadratic constants at CCSD(T)/cc-pVTZ (49-point grid in symmetry
  coordinates), cubic and quartic at B3LYP/cc-pVTZ **expressed in the CCSD(T) dimensionless normal
  coordinates** (117 B3LYP energy+gradient points, 358 parameters), variational vibrational
  treatment; 31 observed fundamentals and overtones in 300–3200 cm⁻¹, **mean absolute deviation
  < 0.8 %** (conclusions: "within an average error of 15 cm⁻¹"); a full CCSD(T) quartic field from
  717 energies gives "very similar" transitions; the hybrid is a factor 10 cheaper. The
  harmonic-first precedent is thus confirmed on a six-atom molecule; the proposal's "Bégué's full
  text is unread" is removed.
- **Hudgins & Sandford, J. Phys. Chem. A 102, 329 (1998)** (item 8) — abstract, methods,
  conclusions read. Ar matrix at **10 K**, Ar:PAH 1200:1 for naphthalene, **resolution 0.9 cm⁻¹**
  with 0.23 cm⁻¹ sampling, 5 × 200 scans; band strengths integrated with baseline choice as the
  stated uncertainty; relative intensities normalised to the 783.4 cm⁻¹ naphthalene band; matrix
  positions "typically undergo only small shifts in the 0–15 cm⁻¹ range relative to their gas-phase
  values"; against scaled B3LYP/4-31G (Langhoff 1996) positions "typically match to within 5 cm⁻¹,
  with the worst mismatches usually no more than 15 cm⁻¹", strong-band intensities to 35 %, weak
  bands to a factor 2–3, CH stretches computed 2× too strong. **Consequence:** the matrix
  scoreboard's resolution term is **per species from its original paper** — 0.9 cm⁻¹ for the eight
  1998 species (naphthalene, anthracene, phenanthrene, benz[a]anthracene, chrysene, pyrene,
  tetracene, triphenylene), 0.5 cm⁻¹ where item 4's later setup applies; the 0–15 cm⁻¹ statement is
  the published order of the matrix–gas gate, which M03 still measures.
- **Riplinger & Neese, JCP 138, 034106 (2013); Riplinger, Sandhoefer, Hansen & Neese, JCP 139,
  134101 (2013); Riplinger, Pinski, Becker, Valeev & Neese, JCP 144, 024109 (2016)** (item 66) —
  headers, threshold sections, conclusions read. Defaults T_CutPNO = 3.33 × 10⁻⁷, T_CutPairs = 10⁻⁴,
  T_CutMKN = 10⁻³; conservative PAO domains recovering > 99.9 % of the correlation energy;
  **(T) is semicanonical (T0) with a TNO cut-off, and at the default PNO thresholds at most 96–97 %
  of the semicanonical triples energy (91–94 % of the canonical triples) is recoverable**; the 2016
  sparse-map redesign is linear scaling and up to 7× faster. **Bearing on us:** the composite
  energy corrects the MP2-level truncation, not the triples truncation; a cheap diagnostic for the
  next M1 variant is to print arm A's bias split into its CCSD and (T) parts (pyscf-forge exposes
  both), which says whether the residual curvature bias sits in the triples. Not a plan change; a
  diagnostic worth adding when the xtight run is read.
- **Ruth, Gerbig & Schreiner, J. Chem. Theory Comput. 18, 4846 (2022)** (item 37) — abstract and
  conclusions read. Graph-neural-network Δ-learning of the (T) increment E[CCSD(T)] − E[CCSD] for
  small organic molecules at cc-pVDZ, aug-cc-pVDZ and cc-pVTZ: MAE 0.25 / 0.25 / 0.28 kcal mol⁻¹,
  R² ≈ 0.998; thermochemistry, no force constants or frequencies. Its place in the novelty table
  (learning a CC increment per system) is unchanged.
- **Reiher & Neugebauer, J. Chem. Phys. 118, 1634 (2003)** (item 46) — **read in full.**
  Mode-tracking: a Davidson-type subspace iteration on the mass-weighted Hessian in which each
  σ-vector is a numerical derivative of the analytic gradient along a collective displacement; a
  few pre-selected vibrations are converged without the full Hessian; convergence "strongly
  depends on the reliability of the initial guess" (they use semi-empirical guesses for DFT
  targets) — and the conclusions state the pattern our side project uses: a cheaper method's guess
  "for subsequent computer-resource-demanding ab initio correlation methods like the popular
  coupled cluster model CCSD(T)". **Bearing on us:** prior art for "selected high-level modes from
  gradients started from a cheap guess" — named as a sixth row of the novelty table; what differs is
  that we recover the *correction* to the whole force-constant matrix from energies, with a
  symmetry prior and a measured probe count, rather than converge selected eigenvectors.

### P11 (new, 2026-09-08, from Pirali 2009) — how a resolved room-temperature fundamental is scored

The Ladder's temperature term treats every room-temperature source alike: u_T ≥ u_296, the modelled
0 → 296 K shift of the band. Pirali's spectrum separates the fundamental Q head from its hot bands
at 0.005 cm⁻¹, so for those sixteen naphthalene fundamentals the quantity the pipeline predicts (the
0 → 1 transition) is read directly and does not shift with temperature; what remains is the offset
between a Q-branch head and the band origin, which Pirali's figures put inside a Q-branch width of a
few tenths of a wavenumber, and the fact that the fundamentals of a-/b-type bands were read at lower
signal-to-noise. **Proposal:** 2a adds a source class "gas, room temperature, **resolved
fundamental**" with u_T = 0 and a head-to-origin term of 0.5 cm⁻¹ (an upper bound read from
Pirali's Fig. 3–6 Q-branch widths, labelled as such until a digitised spectrum lets 2a measure it),
so that u_band(R1) on this column is ≈ 0.5 cm⁻¹ for the c-type family and the same, with a larger
centroid term, for the others; the PNNL column keeps the Ladder's floor. Options: (a) as proposed;
(b) keep u_T = u_296 for every room-temperature source (over-penalises a resolved fundamental by
the very quantity Pirali shows is absent); (c) score Pirali's column but only as a check, not as a
scoreboard. **Decided 2026-09-08 (user): (a) — decision 21**; written into the Ladder's dated note of
2026-09-08 and probes README 2a.


### Readings of 2026-09-10 — the PAHdb scale factors (Module 02 atlas)

- **Ricca et al. 2026, ApJS 282, 7 (item 1, v4.00), IOP full text re-read:** "all spectra were computed using
  the larger basis set 6-31G*"; "harmonic frequencies were scaled using three scaling factors, namely,
  0.964 for C–H stretches around 3 μm, 0.979 for bands between 4 and 9 μm, and 0.975 for bands beyond
  9 μm", "obtained by fitting the theoretical data to 25 bands obtained from gas-phase PAH laboratory
  experiments, which included 17 IR allowed bands and one A_u, one B_1g, two B_2g, and four A_g bands
  (Behlen & Rice 1981; Cané et al. 1996; Pirali et al. 2009)"; no uncertainties; v3.20 and the clusters
  at 4-31G with a single 0.958; §6: systematic uncertainties "currently unquantified".
- **Bauschlicher, Ricca, Boersma & Allamandola 2018, ApJS 234, 32 (v3.00), IOP full text read for
  Table 2:** regions 0–1111.1 / 1111.1–2500 / > 2500 cm⁻¹; B3LYP/4-31G 0.956 / 0.952 / 0.960;
  B3LYP/6-31G* 0.979 / 0.969 / 0.960; B3LYP/6-31G** 0.979 / 0.973 / 0.961; fitted to Pirali 2009's 17
  allowed bands, Behlen 1981's 4 A_g + 2 B_2g and Cané 1998's A_u + B_1g (gas-phase naphthalene).
- **Finding:** the served v4.00 XML stores the v3.00 factors at four decimals (0.9794 / 0.9691 / 0.9597;
  4-31G 0.9563 / 0.9523 / 0.9595) with the v3.00 regions — the v4.00 refit is described in the paper
  but not applied in the file (Frozen_Lines §2 dated note; atlas note §2; **P22**).

## Additions of 2026-09-19 (author; records only, nothing read)

- **Liu, R., Qu, E., Kreiman, T., Blau, S. M., Krishnapriyan, A. S. 2026, arXiv:2602.04861 (cs.LG; accepted at ICML 2026), "From Evaluation to Design: Using Potential Energy Surface Smoothness Metrics to Guide Machine Learning Interatomic Potential Architectures".** Found by the user on arXiv on 19 September while searching for the smoothness literature. **Not a source for the local-correlation smoothness question (L1 of the PI assessment of 19 September):** it concerns whether a *trained* potential reproduces the physical smoothness of the quantum surface, not the smoothness of a local-correlation surface itself. **Possibly relevant for pipeline A:** its smoothness metrics are a way to judge the network's output outside the training set, beside the per-family error against experiment. Status: abstract only; to be read when pipeline A's evaluation is designed (Module 05 RECIPE metrics). Not in the proposal's §14.
- **PDF request sent to the supervisor, 19 September (the user):** Mata & Werner 2006 (10.1063/1.2364487), Russ & Crawford 2004 (10.1063/1.1759322), Subotnik & Head-Gordon 2005 (10.1063/1.2000252), Mackie et al. 2015 (10.1063/1.4936779), Mackie et al. 2016 (10.1063/1.4961438). The first three are the named prerequisite of gate A (PI assessment §3); the two Mackie papers are opponent line B with the supervisor as co-author. Reading status of all five: not read; their verification status in this file is unchanged until the PDFs arrive.

## 20 September 2026 — five PDFs from the supervisor, filed in `Papers/` and read in full

Items **68** (Russ & Crawford 2004), **69** (Subotnik & Head-Gordon 2005), **67** (Mata & Werner 2006), **12** (Mackie et al. 2015 and 2016): PDFs received 20 September 18:05, read the same evening; reading note `notes/Reading_Note_2026-09-20_Supervisor_PDFs_L1_Smoothness_and_Mackie.md`. Consequences recorded there: (a) Mata & Werner 2006 §II names frozen domains for numerical Hessians as standard practice — gate A's claim is reworded to the transport of LNO-type spaces (no atom-list domain to freeze) with the projection term measured; (b) Russ & Crawford's step sizes (0.1–1 mE_h, near equilibrium in conjugated systems) are the reference scale for our 0.05–1.2 µE_h residuals; (c) Subotnik & Head-Gordon's threshold remark and 'smooth for the chemist' criterion become sentences in the communication; (d) Mackie's per-region accuracies (mid-IR averages 5.6–9.9 cm⁻¹; 0.41 % ± 0.63 % vs matrix, 0.53 % ± 0.95 % vs hot gas, −0.13 % ± 0.25 % C–H stretch vs jet) are line B's numbers from the source; their pipeline needs polyads in VPT2 (pyVPT2 to be checked); their closing hope for family-wide generalisation is the proposal's motivation sentence.

## 20 September 2026, 20:0x — six more PDFs from the supervisor: item 12 (3)–(8)

Mackie 2018 (JCP 149, 134302), Mackie 2021 (TCA 140, 124), Mackie 2022 (JPCA 126, 3198), Esposito 2024 (JCP 160, 114312; Mol. Phys. e2261570; Mol. Phys. e2252936) received 20 September, filed in `Papers/`, read (abstract, methods, conclusions, named passages) — reading note §6. Item 12 now: eight of ten held and read (the two 2024 open-access papers were held since 8 September); nothing outstanding from the request except the individual remaining Esposito 2024 letter if it exists beyond these. Consequences: cascade emission = 0 K peak + energy-dependent red wing (no blanket shift) for the profile step; large-PAH out-of-plane anharmonic instabilities (Mackie 2021) recorded as a risk for R3; **line B for cations** exists (Esposito 2024, Mol. Phys. e2252936: pyrene⁺, phenanthrene⁺, pentacene⁺ at B3LYP/N07D + SPECTRO) — obstacle 9's opponent row has a source; 3-quanta polyads needed for ethynyl-substituted species (Esposito 2024 ×2).

## 21 September 2026 — two PDFs to ask of the supervisor (experimental harmonic frequencies of benzene)

For the harmonic-against-harmonic closing of the three-band test (`probes/results_m1/BENZENE_THREE_BAND_TEST_2026-09-20.md` §6): (1) Goodman, Ozkabak & Thakur, "A benchmark vibrational potential surface: ground-state benzene", J. Phys. Chem. **95**, 9044–9058 (1991), DOI 10.1021/j100176a008; (2) Miani, Cané, Palmieri, Trombetti & Handy, "Experimental and theoretical anharmonicity for benzene using density functional theory", J. Chem. Phys. **112**, 248–259 (2000), DOI 10.1063/1.480577. **Both Crossref-verified 21 September 2026, 06:2x** (titles and pages corrected from the memory versions; the Crossref query also surfaced Thakur, Goodman & Ozkabak, JCP **84**, 6642 (1986) — the planar fundamentals — and Cané, Miani & Trombetti, J. Mol. Spectrosc. **183**, 204 (1997), anharmonic constants of C₆H₆, both possibly useful, not requested). Closed access; to be asked of the supervisor.
*22 September 07:2x:* **both received from the supervisor** (local copies `Papers/Goodman_Ozkabak_Thakur_1991_JPC_95_9044.pdf`, `Papers/Miani_2000_JCP_112_248.pdf`); Goodman Tables I–II and Miani Tables II and VII transcribed to `probes/data/benzene_benchmark_goodman1991_miani2000.json`; comparison in `probes/results_vpt2/benzene_benchmark_2026-09-22.md` (anharmonic shifts agree with Miani to a median 4.3 cm⁻¹; the residual of our bands is the 6-31G* harmonic). Miani's method: B3LYP/TZ2P harmonic and cubic/quartic force field by finite differences, VPT2 with Fermi and l-doubling treatment (ε = 0/50/100 cm⁻¹ windows).

## 27 September 2026, 17:1x — literature for the hot-band lines task (TASKS row 11; author, web search + the local copy of item 53)

The task: report 1→2 and other hot-band positions from the anharmonic constants the GVPT2 step computes, unscored, and test them against
resolved laboratory lines. What was found, and what each source gives:

- **Naphthalene — item 53 (Pirali et al. 2009, `Papers/Pirali_2009_naphthalene_hot_bands_highres_PCCP11_3443.pdf`, re-read today for the
  hot-band lines, §III.B).** 300 K, 0.1 mbar, 8 m White cell, 0.005 cm⁻¹. The Q branch of ν₄₆ (fundamental 782.3 cm⁻¹) carries resolved hot-band
  Q heads with assignments: ν₄₆+ν₁₆−ν₁₆ at 779.7 (−2.5 cm⁻¹ measured, −3 modelled; x₄₆,₁₆ ≈ −1.1 calculated); ν₄₆+ν₁₃−ν₁₃ at 782.9 (+0.6, on the
  *blue* side because ν₄₆+ν₁₃ is pushed up by a Fermi resonance with ν₄₃; x₄₆,₁₃ = −0.5 without it); the ν₄₈ sequence ν₄₆+nν₄₈−nν₄₈ spaced −0.3 cm⁻¹
  (measured) against −0.4 (model); the harmonically forbidden ν₄₃−ν₁₃ at 757.5 (model 757.7), allowed through the same Fermi resonance; diagonal
  x₄₈,₄₈ = −0.3 and x₁₃,₁₃ = −0.1 (Cané). The same analysis for ν₄₅ (959.5) and ν₄₇ (473.3). The paper says in so many words that its hot-band
  positions are sensitive to "very small errors in the harmonic frequencies" where resonances are close — the quantity this project corrects.
  Sufficient as the primary reference: a handful of lines at 0.005 cm⁻¹, with the modes named, on the anchor molecule.
- **Benzene — item 89 (Hollenstein, Piccirillo, Quack & Snels 1990).** Three hot-band origins of ν₁₁ to 10⁻⁴ cm⁻¹: −0.466 (with ν₆), −1.099 (with
  ν₁₆), +0.127 cm⁻¹ (2ν₁₁−ν₁₁). The cleanest possible test of three anharmonic constants on the smallest ring; full text not yet held.
- **Pyrene — items 60 and 64 (Chakraborty et al. 2021 against Joblin et al. 1994 at 573–873 K).** The arXiv PDF of item 60 opened today: the
  comparison is with the 1 cm⁻¹ heat-pipe spectra, hot bands unresolved, band positions and widths against temperature (Table 1 of that paper,
  e.g. the 3.3 µm band −2.5 cm⁻¹ per 100 K over 573–873 K). Slopes, not lines; the u_T term's source, not this task's.
- **Item 90 (Pirali et al. 2013)**: the far-infrared origins of ν₄₆–ν₄₈ at rotational precision, secondary.

Consequence: TASKS row 11 no longer says "the reference is to be found first"; the pre-registration can name items 53 and 89. Question for the
supervisor on Monday, if wanted: whether she holds the Hollenstein 1990 full text (ETH group) or prefers another benzene hot-band source.

## 27 September 2026, 17:1x — §13 item 15, the 300 cm⁻¹ exclusion (author; the local PDFs of items 12 and the 2024 Ames papers)

- **Where the rule is stated.** Esposito et al. 2024, J. Chem. Phys. 160, 211101 (C–H overtones of benzene and naphthalene): "Due to known trouble in
  accurately computing vibrational modes with frequencies below 300 cm⁻¹, these modes are removed from the SPECTRO VPT2 treatment." Esposito et al.
  2024, J. Chem. Phys. 160, 114312 (phenylacetylene): "Vibrational modes with frequencies below 300 cm⁻¹ are excluded from the SPECTRO VPT2
  calculation. This method has been described previously in greater detail" (refs 15–19, 21, 25 = Esposito 2023–2024 and Mackie 2015–2021).
  Esposito et al. 2024, MNRAS Lett. 531, L87 (cyano-PAHs): the 200 cm⁻¹ window "(Mackie et al. 2015b)"; modes below 300 cm⁻¹ "excluded from the
  VPT2 treatment due to known issues in accurately describing their potential energy surfaces."
- **Where it is not.** Mackie et al. 2015 (JCP 143, 224314) and 2016 (JCP 145, 084313) state the SPECTRO thresholds — energy separation Δ = 200 cm⁻¹,
  interaction strength W set to zero after missed resonances were found at W = 10 cm⁻¹, symmetry enforced by a separate subroutine — and no
  low-frequency cut; the 2015 naphthalene table lists mode 47 (a_u, two-ring torsion) at 183.92 cm⁻¹ among the anharmonic fundamentals. Mackie et al.
  2018 (JCP 149, 134302, the cascade paper) treats hindered methyl rotations at the harmonic level and lowers Δ to 25 cm⁻¹ below 2000 cm⁻¹ for the
  cascade; no 300 cm⁻¹ rule. Mulas et al. 2018 (AnharmoniCaOs) has no such cut.
- **What it can cost.** A fundamental's anharmonic shift is 2x_ii + ½ Σ_j x_ij; removing modes below 300 cm⁻¹ from the treatment removes their
  x_ij from every scored band if their cubic constants go with them. Naphthalene has two such modes, ν₄₈ (166 cm⁻¹) and ν₁₃ (195 cm⁻¹); Pirali et al.
  2009 (item 53) give x₄₆,₄₈ ≈ −0.3 to −0.4 (measured spacing / model) and x₄₆,₁₃ = −0.5 (model, before the ν₄₃ resonance), so the 782 cm⁻¹ band would
  lose about −0.4 cm⁻¹ — the same order as the line-B-versus-laboratory residuals the proposal quotes at R1. Whether SPECTRO drops the constants or
  only the bands is not stated in any of the five papers; that is the question that remains for the supervisor (§13 item 15, sharpened today).

## 27 September 2026, 17:1x — opponents and prior-art check, 2025–2026 (author, web search; the third literature topic of the day)

Six queries (Δ-learning of Hessians to CCSD(T); equivariant Hessian prediction; anharmonic PAH spectra 2025–2026; local coupled cluster harmonic
frequencies of aromatics; CCSD(T) PAH benchmarks; per-mode learned scaling). Already in the record and unchanged: Mai et al. 2025 (line C, item 5),
Tang et al. 2025 (item 9), Ethereal AI (item 7), the Δ-ML ethanol paper of the 6 September search, Hessian QM9. New, recorded as items 91–93: the
Bannwarth group's Hessian-block model from GFN2-xTB features (February 2026), Domenichini's Hessian in internal coordinates for peptides (August
2026), and the Bowman group's laptop VPT2 from a machine-learned potential (April 2026). None learns a correction between two levels of theory,
none is on aromatics, and none touches the transport of local-correlation spaces (§3.3); items 91 and 92 are nevertheless the nearest prior art for
module 05's object (Hessian blocks) and for decision 49's coordinates (internal, small-to-large), and a reviewer would expect them cited. No new
CCSD(T) harmonic benchmark on a PAH larger than benzene was found; the line-B comparison point stays Esposito et al. 2024's 5.45 cm⁻¹ at benzene.

## 27 September 2026, 17:5x — the supervisor's remark that gas-phase spectra of pyrene, chrysene and triphenylene exist: inventory by technique (author, web search + local PDFs)

The supervisor's answer to question (3) of the cover letter was that these spectra exist and are to be found in the literature. What the record holds
and what today's search added, for the three molecules in the 6–15 µm scoreboard range, by technique:

| technique | neutral pyrene / chrysene / triphenylene, 6–15 µm | precision for a band centre | items |
|---|---|---|---|
| argon-matrix isolation, 10–15 K | all three | matrix shift +3.3 to +5.9 cm⁻¹ per family against hot gas (module 03); neon matrix for pyrene in Joblin 1994 | 8, 64 |
| hot gas absorption, cell / heat pipe | all three (NIST/EPA, 8 cm⁻¹ conversion); pyrene at 1 cm⁻¹, 570 K (Joblin 1994) | u_band 8.6–16 cm⁻¹ per family (resolution + temperature term) | 50, 52, 64 |
| hot gas emission after UV excitation | pyrene (Cook et al. 1996, 1998); far-IR naphthalene, chrysene, pyrene (Zhang et al. 1996) | shifted and broadened by the internal energy; emission-tier data | 94–96 |
| cold molecular beam + FELIX, 5–100 µm | **none of the three**: the acenes (naphthalene, anthracene, tetracene, pentacene; Lemmens 2019) and the GrandPAHs (coronene, peropyrene, ovalene, HBC; Lemmens 2021) | bandwidth 0.5–1 % of the frequency (5–17 cm⁻¹) | 61, 62 |
| cold jet, rotationally resolved (QCL ring-down) | pyrene ν₆₈ only (8.5 µm) | 10⁻⁵ cm⁻¹ | 63 |
| cold jet, 3 µm only (IR–UV ion dip; ring-down) | all three at 3 µm (Maltseva 2016); pyrene at 3 µm (Huneycutt 2004) | ≈ 1 cm⁻¹, C–H stretch only | 58, 97 |
| synchrotron far-IR, rotationally resolved (SOLEIL) | none of the three (naphthalene, azulene, isoquinoline, quinoline) | — | 53, 90 |
| cations: IRMPD (FELIX, FELICE) | pyrene⁺ (Oomens 2000; Wiersma 2022, the supervisor co-author) | multiphoton red shift, tens of cm⁻¹ | 98, 99 |
| cations: Ne-tagged cryogenic ion trap (FELion) | pyrene⁺ | vibrationally resolved, no multiphoton shift | 100 |
| cations: cryogenic storage ring (DESIREE) | coronene⁺, electronic action spectra | radiative cooling rate, not IR positions | 101 |

Also checked: Mackie et al. 2016 (item 12) reports no new gas-phase mid-IR data — its 0.5 cm⁻¹ spectra are the argon-matrix ones (deposition
temperatures 13–95 °C), its high-temperature gas-phase column is NIST, and its own gas-phase measurement is the 3 µm molecular-beam work. The
search of 13 September (ask note, lead G) reached the same set.

**Reading.** The spectra exist and are in the record; §13 item 3 is a question of precision, not existence. Nothing found today gives a cold
6–15 µm band centre for pyrene, chrysene or triphenylene to better than about 5 cm⁻¹, except pyrene's ν₆₈. For Monday: ask which source she
means; if the hot cell and matrix spectra, the u_band numbers of module 03 are the answer and the item stands; if a molecular-beam spectrum of
these three exists that this search cannot find, ask for the reference; and ask whether the FELIX beam line that measured the acenes and the
GrandPAHs could take pyrene, chrysene and triphenylene — the instrument class the item names. For the cation line, her own FELICE work (item 99)
and the FELion tagging spectra of pyrene⁺ (item 100) are the references to put beside §13 item 18.

## 29 September 2026, 19:4x — second search for a cold, resolved pyrene measurement (the user's request; §6 item 2 of the short proposal; web search, no local PDF)

**Result: no new cold, resolved band of neutral pyrene beyond item 63.** Brumfield, Stewart & McCall 2012 (ν68 near 1184 cm⁻¹, 8.4 µm, jet 25 K,
QCL cavity ring-down, ≈ 10 MHz lines) remains the only rotationally resolved infrared band of pyrene. Checked and set aside: Chakraborty, Mulas,
Demyk & Joblin 2019 (arXiv 1904.02899) — pyrene in KBr pellets from 14 to 723 K, solid, not gas; the 2026 gas-phase study of hydrogenated and
methylated pyrenes (arXiv 2607.16018) — 373–673 K cells, hot; pyrene in para-H₂ (Bahou et al. 2013) — matrix; FELIX/FELICE work on pyrene — cations,
IRMPD bandwidth; the Jet-AILES CH-oop band under jet conditions is naphthalene (Pirali et al. 2013), not pyrene.

**Instrument classes that could take the request (for the supervisor's §6 item 2), each with a published reach that covers one or more of the
scored families:** (1) Stewart's QCL jet spectrometer at Connecticut College (the former McCall student; isoprene 2023, trans-1,3-pentadiene 2026) —
the same class as item 63, so 8.4–8.6 µm is demonstrated and 7.7 or 11–13 µm is a laser change; (2) Weichman's long-wave mid-infrared frequency comb
with buffer-gas cooling at Princeton (Baradaran et al., arXiv 2512.04383, 2026; 6.5–10 µm, cold ethane and ethanol so far) — covers the 7.7 and 8.6 µm
families in one instrument; (3) Jet-AILES at SOLEIL (Bruker IFS125, 10⁻³ cm⁻¹, jet 5–50 K) — demonstrated on naphthalene's far-infrared CH-oop band,
the natural home for pyrene's 11–13 µm family (844 cm⁻¹). None of the three has published pyrene in the mid-infrared fingerprint region; a request
would be a first. No action by the student beyond this note; the ask stays with the supervisor's network.

Downloaded by the author on 29 September 2026 (19:4x; the user: "Download"), open-access copies, into `Papers/` (items 102–105 above):

| item | file | pages |
|---|---|---|
| 102 | Baradaran_2026_LWIR_comb_buffer_gas_cold_molecules_arXiv2512.04383.pdf | 24 |
| 103 | Chakraborty_2019_pyrene_anharmonicity_14-723K_arXiv1904.02899.pdf | 42 |
| 104 | Brumfield_2011_thesis_pyrene_QCL_jet_CRDS.pdf | 244 |
| 105 | Chawananon_2022_two-ring_PAHs_jet_QCL_JCP157_064301.pdf | 33 |

References these four papers point to that the plan still lacks (checked against `Papers/`, 19:5x): Pirali, Goubet et al., PCCP **15**, 10141 (2013) — the far-IR naphthalene ν₄₆–ν₄₈ origins, jet and cell (paywalled; the plan quotes its numbers from item 53's line and from Albert 2011); Gruet, Goubet, Pirali, JCP **140**, 234308 (2014) — [1,5]- and [1,6]-naphthyridine high-resolution and the zero-point inertial defect rule (paywalled); Martin-Drumel et al. (Chawananon's ref 32) — gas-phase FTS of biphenyl; Joblin et al. 1995 (A&A 299, 835) is on disk. None blocks a measurement; the first two would sharpen R1's cold columns and are worth the user's university access.

## Literature search of 2026-10-03 (paper D's claim: published CC force fields / frequencies of our anchor molecules; web search, author's agent; records, not cites — re-fetch before use)

The claim under test: "the complete CCSD(T) force-constant matrix with its numerical checks is not deposited for any aromatic molecule; frequency tables
exist". Searched (3 Oct 2026, 21:0x–21:1x): benzene, naphthalene, pyridine, fluorobenzene, anthracene with "CCSD(T)" / "coupled cluster" / "harmonic".

| # | what | identifier | status |
|---|---|---|---|
| 102 | **Benzene CCSD(T) geometry and harmonic force field** (ANO and cc-pVTZ-class bases; the out-of-plane ring modes ω₄ and ω₅ "hypersensitive" to the basis, traced to intramolecular BSSE — the observation lever 2 tests tonight at cc-pVTZ) | Martin, J. M. L.; Taylor, P. R.; Lee, T. J., "The harmonic frequencies of benzene. A case for atomic natural orbital basis sets", Chem. Phys. Lett. 275, 414-422 (1997), DOI 10.1016/s0009-2614(97)00735-5 (Crossref 2026-10-03 23:5x) | **record (search 2026-10-03)**; cited in paper D; the paper itself to read (does it deposit the force field, or frequencies only?) |
| 103 | Benzene in-plane harmonic force field at CCSD, large cc-VTZ basis (318 functions) | Brenner, L. J.; Senekowitsch, J.; Wyatt, R. E., "Coupled cluster calculation of the in-plane harmonic force field of benzene", Chem. Phys. Lett. 215, 63-71 (1993), DOI 10.1016/0009-2614(93)89264-i (Crossref 2026-10-03 23:5x) | **record (search 2026-10-03)**; cited in paper D |
| 104 | Azabenzenes (pyridine … tetrazine): anharmonic force fields at B97-1/TZ2P, VPT2 — DFT, not CC | Boese, A. D.; Martin, J. M. L., J. Phys. Chem. A 108, 3085–3096 (2004), DOI 10.1021/jp0369589 | **record (search 2026-10-03)**; check whether CCSD(T) harmonics for pyridine are included |
| 105 | CCSD(T)-F12 and basis-set assessment for harmonic frequencies: cc-pVDZ MAE 32.0 cm⁻¹, cc-pVTZ 10.6 cm⁻¹ against the CCSD(T) limit — the size of our anchors' basis error | Martin, J. M. L.; Kesharwani, M. K., "Assessment of CCSD(T)-F12 Approximations and Basis Sets for Harmonic Vibrational Frequencies", J. Chem. Theory Comput. 10, 2085-2090 (2014), DOI 10.1021/ct500174q (Crossref 2026-10-03 23:5x) | **record (search 2026-10-03)**; cited in paper D for the qualitative statement only — the MAE numbers are from a search snippet and stay out of the manuscript until the PDF is read |
| 106 | Anthracene force field: HF/4-21G scaled with naphthalene's factors — no CC | J. Phys. Chem. (1996), DOI 10.1021/jp953694k | **record (search 2026-10-03)** |
| 107 | pyscf program package (the coupled-cluster engine of the anchors) | Sun, Q. et al., J. Chem. Phys. 153, 024109 (2020), DOI 10.1063/5.0006074 (Crossref 2026-10-03 23:5x) | software citation, paper D |
| 108 | Psi4 1.4 (the density-functional engine of the corpus) | Smith, D. G. A. et al., J. Chem. Phys. 152, 184108 (2020), DOI 10.1063/5.0006002 (Crossref 2026-10-03 23:5x) | software citation, paper D |

**Negative result of the search (Crossref bibliographic pass done 3 Oct 2026 23:5x — one query per molecule, 'CCSD(T) harmonic frequencies/force field' with naphthalene, pyridine, fluorobenzene, anthracene: only small-molecule benchmark sets and supplementary files came back, no entry for any of the four; a Scopus pass remains before submission):** no CCSD(T) harmonic force field or frequency table was
found for naphthalene, pyridine, fluorobenzene or anthracene; for benzene CCSD(T) harmonic frequencies exist since 1997 (item 102). The paper's claim
therefore reads: CC *frequencies* of benzene are published; the *matrices* with per-displacement gradients and numerical checks are not deposited for any
aromatic molecule to our knowledge. Item 105 fixes the caveat the paper must carry: at cc-pVDZ the anchors are a defined reference level with a basis
error of tens of cm⁻¹ against the CC limit, not experiment-grade frequencies — their value is as consistent training labels and as the quantity a
correction is learned against.

## 14 October 2026, 13:0x — TASKS 56: is there a published CCSD(T) quartic force field of benzene? (author, web search + Crossref)

Searched: two standard and one extended web search ('CCSD(T) quartic force field benzene', 'benzene anharmonic force field coupled cluster
VPT2', 'benzene CCSD(T) anharmonic frequencies VPT2 OR VCI …'), then Crossref for every candidate. **No full CCSD(T) cubic/quartic force field
of benzene was found**; the literature's standard for benzene is the hybrid (CC harmonic + DFT anharmonic), as item 14 says.

| # | what | identifier | status |
|---|---|---|---|
| 111 | Focal-point MP2/CCSD(T) for harmonic and VPT2 fundamental frequencies; MAE 7.3 cm⁻¹ vs experiment — **on 20 molecules of up to six atoms, so not benzene** (a search snippet had suggested benzene) | Nelson, P. M.; Glick, Z. L.; Sherrill, C. D., J. Chem. Phys. 159, 094104 (2023), DOI 10.1063/5.0168608 (Crossref abstract read 14 Oct) | **record**; Nelson is pyVPT2's maintainer (item 83) |
| 104 (addendum) | Boese & Martin 2004 (item 104) carry the benzene data a free check needs: Table I, benzene harmonics at B97-1/TZ2P, B3LYP/TZ2P and **CCSD(T)/spdf (item 102)** beside experimentally derived ω; Table II, computed fundamentals (B97-1/TZ2P, B3LYP/TZ2P, the **hybrid 'CCSD(T)/B97-1'**) against the **experimental fundamentals of GOT and of Miani et al. 2000 (MCP)**; the text names the Fermi resonances (ν3+ν16/ν15, ν13+ν16/ν12, ν16+ν13/ν5, ν2+ν18/ν16) and reports, without the C–H stretches, B3LYP/TZ2P fundamentals at MAE 3.7 / RMS 4.8 cm⁻¹ against MCP | arXiv:physics/0311069 (open; read 14 Oct). **The PDF's text extraction scrambles Table I's columns: numbers must be read from the rendered page** | **usable for TASKS 56's check** |
| 45 (note) | Esposito, Fortenberry, Boersma & Allamandola, J. Chem. Phys. 160, 211101 (2024) — the C–H stretch overtones of benzene → tetracene; the abstract names no CCSD(T) quartic force field | DOI 10.1063/5.0208597 (Crossref 14 Oct) | already item 45 |


## 25 October 2026, 07:5x — new work since the checks of 27 September and 14 October (author's agent, web search; the user: 'nieuwe relevante papers ... o.a. door de auteurs van de zes papers die het dichtst bij ons staan')

Authors followed (the nearest prior art of the 27 September check): Mai et al. (item 5), Bos et al. (item 7), Feldmann, Steinbach &
Bannwarth (item 91), Domenichini (item 92), the Bowman group (items 70, 93), and the PAHdb-anharmonic authors (Esposito, Mackie, Ricca,
Boersma; items 12, 45). Topic queries: Δ-learning of Hessians to CCSD(T); equivariant Hessian prediction for IR; CCSD(T) harmonic
benchmarks on PAHs; ML for PAH cation spectra; PANH anharmonic spectra. Each row says how much was read; records, not cites — re-fetch
before citing.

| # | what | identifier | status |
|---|---|---|---|
| 112 | **The newest and largest instance of the baseline this project replaces.** A machine-learning double-harmonic model (neural force field + dipole model, Hessian by automatic differentiation) gives 144,111 IR spectra of 48,037 closed-shell, even-carbon benzenoid PAHs (C6–C44; neutral, cation, anion). Teacher B3LYP/4-31G (a 200-molecule check at B3LYP/6-31G(d)); frequencies scaled with Bauschlicher et al. 2018's factors 0.960 / 0.952 / 0.956; harmonic only; trained on 651 PAHdb parents expanded to 16,275 conformations; agreement as Jensen–Shannon divergence: 0.051 vs its DFT, 0.107 vs PAHdb theory (4,579), 0.179 vs 59 PAHdb experimental spectra; no frequency MAE in cm⁻¹ given; no N, no substituents | Mai, X.; Lu, Z.-J.; Wang, Z., "A machine-learning-driven dataset of 144,111 polycyclic aromatic hydrocarbon infrared spectra for interpreting aromatic infrared bands", arXiv:2610.21205 (15 Oct 2026); journal DOI listed 10.1051/0004-6361/202662240; data 10.5281/zenodo.21506061 (**CC BY-NC-SA 4.0**; IR_COMPAS.zip, extended .xyz per molecule); code github.com/zwAstroChem/ML-DH-PAH-IR (no licence file) | **full text read 2026-10-25 08:0x** (`notes/Reading_Note_2026-10-25_Mai2026_ML-DH_Dataset.md`); local copy |
| 113 | Vibrational 'carbon character' of PAH modes: aromatic and aliphatic bands less separable than assumed | Mackie, Candian, Huang, Maltseva, Petrignani, Oomens, Lee, J. Chem. Phys. **165**, 034104 (21 Jul 2026) | **search snippet only** |
| 114 | Anharmonic IR of PAHs and PANHs at 2000–1650 cm⁻¹ against experiment; on naphthalene vs NIST 0.35 % in positions, 15.67 % in relative intensities (earlier anharmonic work 0.36 % / 17.38 %) | Vats, A.; Mattioda, A. L.; Ricca, A., "Theoretical and Experimental IR Spectra of Astronomical PAHs and PANHs in the 2000–1650 cm⁻¹ Range (∼5–6 µm)", ACS Earth Space Chem. **10**(7), 1685–1701 (26 Jun 2026), DOI 10.1021/acsearthspacechem.6c00033, PMC13383840, CC BY-NC-ND 4.0 (the morning's snippets named Esposito et al. — wrong; those were names in its reference list); Supporting Information (Tables S1–S14, band positions) held locally | **full text read 2026-10-25 08:2x** (`GoalGathering/notes/Reading_Note_2026-10-25_Vats2026_5-6um_CHoop_Overtones.md`); local copy (the user's download) |
| 115 | A web application that adds anharmonicity to simulated PAH spectra for astrophysics | de Bentzmann, L.; Joblin, C.; Demyk, K.; Mulas, G.; et al., "CosmicPAH-IRDB", arXiv:2609.01696 (1 Sep 2026) | **title only**; local copy |
| 116 | Benchmark of machine-learned interatomic potentials for molecular IR: equivariant SO3Net and MACE best on Hessian-derived properties; PaiNN has low force errors but high harmonic-frequency errors — force accuracy does not predict Hessian accuracy | Bhatia, N.; Krejci, O.; Rinke, P., arXiv:2605.22367 (21 May 2026) | **abstract, discussion, conclusions read 2026-10-25** (harmonic-frequency MAE 2.8 cm⁻¹ SO3Net – 7.6 cm⁻¹ PaiNN); local copy |
| 117 | A potential pre-trained on GFN2-xTB Hessian labels, then fine-tuned — cheap-Hessian pretraining as in our proxy step | Yin, B.; Ouyang, J.; ...; Cao, C., arXiv:2603.25373 (26 Mar 2026) | **search snippet only**; local copy |
| 118 | Projected Hessian learning: curvature supervision for interatomic potentials | Rodriguez, A.; Smith, J. S.; Matin, S.; Lubbers, N.; Barros, K.; Mendoza-Cortes, J. L., arXiv:2603.04523 (4 Mar 2026) | **title only**; local copy |
| 119 | MULTIMODE with machine-learned potentials (the Bowman group's spectroscopy line, after items 70 and 93) | Qu, Allison, Houston, Conte, Nandi, Bowman, J. Chem. Phys. **164**, 134116 (2026) | **cited in a search result; not opened** |
| 120 | DFT vibrational scaling factors following a power law rather than a constant | Spectrochim. Acta (2026), PubMed 42035662 (authors not seen) | **title only** |
| 121 | A classifier on the full IR spectrum for PAH size and charge (JWST band diagnostics) | Wang, Z. (the Mai/Wang group), arXiv:2602.12531 (13 Feb 2026) | **search snippet only**; local copy |

No new version or follow-up was found for items 7 (Bos), 91 (Bannwarth; still ChemRxiv v1) and 92 (Domenichini). **None of the new work
learns a correction between two levels of theory, none reaches CCSD(T) for a PAH larger than benzene, and none treats N-containing or
substituted PAHs with a learned model.** Item 112 matters most: it shows that the largest PAH spectral library of October 2026 still
rests on B3LYP/4-31G with the PAHdb scale factors — the gap our goal names (memory: the PAHdb scale factor is the baseline, never a
fallback) — and it offers 48,037 benzenoid geometries and their scaled-DFT spectra as an external evaluation set (TASKS 107).


## 25 December 2026, 09:3x — monthly literature scan

The scheduled monthly scan (author's agent; the arXiv API for authors, dates and identifiers, Crossref for journal data, web search).
Window: posted or published since the scan of 25 October (items 112–121), plus two 2026 papers that scan had missed (items 125, 130).
Authors followed: Mai / Wang (item 112), Bos (item 7), Feldmann / Bannwarth (item 91), Domenichini (item 92), the Bowman group
(items 70, 93, 119), the PAHdb and anharmonic authors (Esposito, Mackie, Ricca, Boersma, Candian, Maltseva, Lee), Bhatia / Rinke
(item 116). Topic queries: Δ-learning of Hessians to CCSD(T); equivariant Hessian prediction for IR; CCSD(T) harmonic frequencies of
PAHs larger than benzene; learned IR spectra of PAH cations and PANHs; local coupled-cluster analytic gradients and Hessians. Each
row says how much was read; records, not cites — re-fetch before citing.

| # | what | identifier | status |
|---|---|---|---|
| 122 | **Analytic nuclear gradients for local natural orbital CCSD(T), built as an extension of pyscf — the nearest thing this month to our anchor route.** Closed-shell RHF reference, density fitting, a Z-vector that carries the response of the localized orbitals, the MP2 amplitudes and the retained fragment spaces. Stated cost: energy and gradient for 2,000 atomic orbitals in a few hours and 4,000–5,000 in 1–2 days on one node (the timing node has 1.5 TB of memory). Water octamer, aug-cc-pVTZ, frozen core: harmonic frequencies from five-point finite differences of the analytic gradients (step 0.0025 bohr) lie within 4 cm⁻¹ rms of canonical CCSD(T) at every truncation threshold; the maximum error falls from 16 to 4 cm⁻¹ (tightest threshold) when a minimum occupation gap at the truncation boundary is enforced. The energy surface is not smooth where the dimensions of the retained spaces change, and the authors name smooth truncation as open work; open-shell references are future work; no aromatic molecule is tested. A 63-atom transition state (2,203 atomic orbitals) is optimized. The availability statement defers public release to publication | Jin, Y.; Hou, B.; Wang, Z.; Sun, J.; Zhang, X.; Sharma, S.; Chan, G. K.-L.; Zhai, H.; Berkelbach, T. C., "Local natural orbital coupled-cluster theory with gradients I: Analytical formalism and implementation", arXiv:2612.29382 (17 Dec 2026) | **full text read 2026-12-25 for the implementation, benchmarks and outlook (Secs. III–V); the derivation (Sec. II) skimmed**; local copy |
| 123 | Hessian heads on frozen foundation potentials (UMA, OrbMol): equivariant heads pretrained on 11 million Hessians made by automatic differentiation of the potentials themselves, then fine-tuned on a few thousand DFT Hessians; 83 elements, charged and open-shell species, up to 350 atoms; over 1,000 times faster than automatic differentiation at 350 atoms. The follow-up of the HIP paper (arXiv:2509.21624). One level of theory (DFT); no correction between levels, no coupled cluster | Burger, A.; Rønne, N.; Thiede, L.; Cheng, A. H.; Aldossary, A.; Vijaykumar, N.; Bernales, V.; Bhowmik, A.; Vegge, T.; Aspuru-Guzik, A., "Scaling Hessian Interatomic Potentials via Self-Distillation", arXiv:2612.36853 (22 Dec 2026) | **abstract read; the text searched for frequency accuracy and levels of theory, tables not read**; local copy |
| 124 | **New cold, rotationally resolved measurements of three-ring PAHs near 7 µm**: acenaphthene, acenaphthylene (a reference molecule of ours) and fluorene by cavity-enhanced frequency-comb spectroscopy with buffer-gas cooling; band centres to about 1·10⁻⁴ cm⁻¹. Their VPT2 puts the fundamentals within 0.4–14.1 cm⁻¹ of experiment at B3LYP/N07D and 0.2–13.6 cm⁻¹ at B3LYP/cc-pVTZ; combination bands miss by up to 15 and up to 51 cm⁻¹ | Baradaran, N.; Zou, M.; Nambiar, T.; Chang, A.; Charczun, D.; Lee, K. F.; Fermann, M. E.; Weichman, M. L., "High-resolution rovibrational structure of 3-ring polycyclic aromatic hydrocarbons in the long-wave mid-infrared: Acenaphthene, acenaphthylene, and fluorene", arXiv:2612.28632 (17 Dec 2026) | **abstract and the overview of the results read; Table 1 (the band centres) not read — read it from the rendered page before use**; local copy |
| 125 | **A second competing route to anharmonic PAH spectra without DFT force fields**: a reparameterized PM6 ('rPM6') quartic force field with VPT2 for 31 neutral PAHs from naphthalene to circumbiphenyl (C38H16), intensities from B3LYP/3-21G; the text says its frequencies differ from experiment by a few percent; parameter sets for cations are announced as future work. Missed by the 25 October scan | White, N.; Esposito, V. J.; Boersma, C.; Allamandola, L. J.; Bregman, J. D.; Maragkoudakis, A.; Temi, P.; Fortenberry, R. C., "Fully Anharmonic Infrared Spectra of Neutral Polycyclic Aromatic Hydrocarbons with Up to 38 Carbons", Astrophys. J. **1009**, 113 (22 Sep 2026), DOI 10.3847/1538-4357/ae9fed, CC BY 4.0 | **abstract (Crossref) read; the methods section searched, accuracy tables not read**; local copy |
| 126 | The same semiempirical anharmonic method on non-planar PAHs: [4]–[8]helicene and [4], [5], [7], [8]circulene, neutral, with aromaticity measures (NICS, HOMA). rPM6 quartic force field with VPT2 (MOPAC, pbqff); **only the C–H stretches use the reparameterized set, every other frequency comes from default PM6**; intensities from B3LYP/3-21G, combination-band intensities cut to 10 % or 5 % by hand. The accuracy it cites for the method is for C–H stretching fundamentals alone: within 3.0 cm⁻¹ (0.1 %) of experiment (its reference 45). Its own checks are by eye: against B3LYP/N07D VPT2 for the two smallest molecules and against a measured corannulene spectrum below 1800 cm⁻¹; no error in cm⁻¹ is given for the other mode families | Stoda, A.; White, N.; Esposito, V. J.; Fortenberry, R. C., "The infrared spectra and aromaticity of the polycyclic aromatic hydrocarbon (PAH) helicene and circulene families: considerations of non-planar PAHs", Phys. Chem. Chem. Phys., DOI 10.1039/d6cp04306b (published online 11 Dec 2026; Crossref gives the issue year 2027; the PDF says CC BY-NC 4.0) | **abstract, methods and the opening of the results read 2026-12-25; the aromaticity section and the tables not read**; local copy (the user's download) |
| 127 | Harmonic B3LYP/cc-pVTZ spectra of nitrogen-substituted corannulene, circumcorannulene and dicircumcorannulene cations (five-ring, N-containing, cationic: three of our axes at once), 3–15 µm; per a search snippet an empirical red shift stands in for anharmonicity. No learned model | Buragohain, M.; Pathak, A., "Infrared Spectroscopy of Nitrogenated Five-Membered Ring PAH Cations: Implications for the Aromatic Infrared Bands", arXiv:2611.41229 (30 Nov 2026) | **abstract read**; local copy |
| 128 | JWST NIRSpec, 4.1–5.1 µm: deuterated and cyano-PAH signatures along the low-mass stellar life cycle; anharmonic DFT absorption spectra support a broader, shifted aromatic C–D band and the revised 4.5 µm position of the CN stretch | Boersma, C.; Allamandola, L. J.; Esposito, V. J.; Bregman, J. D.; Fortenberry, R. C.; Maragkoudakis, A.; Temi, P.; Lee, T. J.; Peeters, E., arXiv:2612.29666 (17 Dec 2026), DOI 10.3847/1538-4357/aecb3c (Astrophys. J.) | **abstract read**; local copy |
| 129 | Phosphaethynyl (CP) derivatives of aromatics: an explicitly correlated coupled-cluster quartic force field with VPT2 for c-C3HCP only; CP-benzene and both CP-naphthalenes at DFT. Phosphorus on an aromatic ring, which our element list now carries | Willis, R. H. J.; Esposito, V. J.; Speak, T. H.; Cooke, I. R.; Fortenberry, R. C., arXiv:2610.30509 (21 Oct 2026) | **abstract read**; local copy |
| 130 | A foundation potential for molecular IR: a MACE ensemble with uncertainty estimates, trained on about 16 million geometries with DFT energies, forces and dipoles (QCML; about 80 elements). One level of theory. Now published; missed by the 25 October scan (the arXiv version is of August 2025) | Bhatia, N.; Krejčí, O.; Botti, S.; Rinke, P.; Marques, M. A. L., "MACE4IRmol: An Uncertainty-Aware Foundation Model for Molecular Infrared Spectroscopy", Adv. Sci. e78542 (22 Nov 2026), DOI 10.1002/advs.78542, CC BY 4.0; arXiv:2508.19118 | **abstract read**; local copy (the arXiv version) |
| 131 | The Bowman and Meuwly groups compare two fits of one data set (permutationally invariant polynomials and PhysNet) for protonated oxalate (7 atoms): energies, VSCF/VCI IR spectra, tunnelling splittings. Both surfaces are lifted from MP2/aug-cc-pVTZ to CCSD(T)/aug-cc-pVTZ — the polynomial fit by Δ-learning, PhysNet by transfer learning — on 2,688 coupled-cluster structures; harmonic frequencies then lie within 0.41 and 0.55 cm⁻¹ (PhysNet; minimum and transition state) and 0.47 and 0.85 cm⁻¹ (polynomial fit) mean absolute error of direct CCSD(T). A correction between two levels learned on the energy surface of one small molecule, not on the Hessian and not transferable to another molecule | Qu, C.; Houston, P. L.; Yu, Q.; Nandi, A.; Bowman, J. M.; Andreichev, V.; Käser, S.; Meuwly, M., "Fidelity of Machine-Learned Potentials: Quantitative Assessment for Protonated Oxalate", PRX Intelligence **1**, 023006 (21 Oct 2026), DOI 10.1103/jfjx-djk2, CC BY 4.0 | **abstract, the data and method sections and the first results (Table I, harmonic frequencies) read 2026-12-25; the spectra and tunnelling sections not read**; local copy (the user's download) |
| 132 | An equivariant transformer for Hessians, dipole derivatives and polarizability derivatives with a refinement stage and an NBO-informed prior ('SENK'); IR and Raman on QM9S and QMe14S against B3LYP/def2-TZVP. One level of theory | Li, Z.; Xie, Z.; Fan, H.; Yu, J.; Hua, Q.; Lu, Z.; Xu, L.; Wu, J.; Li, H., "Response-state Learning for Transferable Vibrational Spectroscopic Characterization with Electron Prior", arXiv:2609.28935 (v2 20 Oct 2026) | **abstract read**; local copy |
| 133 | Geometries of 13 azaphenalenes against CCSD(T)-quality references: B3LYP and MP2 keep high-symmetry structures where a pseudo-Jahn–Teller distortion lowers the symmetry; ωB97M-D4 reproduces the distortion. A caution for the minima of nitrogen-rich ring systems | Majumdar, A.; Samynathan, E. S.; Ramakrishnan, R., "When optimized geometries are not optimal: Implications for inverted singlet-triplet gap predictions", arXiv:2611.06871 (v2 11 Nov 2026) | **abstract read**; local copy |
| 112 (note) | Item 112 is published: Mai, X.; Lu, Z.-J.; Wang, Z., Astron. Astrophys. **714**, A502 (27 Oct 2026), CC BY 4.0 | DOI 10.1051/0004-6361/202662240 (Crossref 25 Dec) | already item 112 |
| 92 (note) | Item 92 has a second version (17 Dec 2026); the abstract still names amino acids, peptides and one level of theory | arXiv:2608.21322v2 | **abstract read**; the local copy is v1 |
| 119 (note) | Item 119 identified: Qu, C.; Allison, T.; Houston, P. L.; Conte, R.; Nandi, A.; Bowman, J. M., "Computational spectroscopy using MULTIMODE and machine-learned potentials", J. Chem. Phys. **164**, 134116 (7 Apr 2026) | DOI 10.1063/5.0320718 (Crossref 25 Dec) | **title only** |

No new version or follow-up was found for items 7 (Bos) and 91 (Feldmann, Steinbach & Bannwarth; still ChemRxiv v1), and nothing relevant
new on arXiv by Mai, Wang, Mackie, Ricca, Candian or Maltseva in the window. **None of the new work learns a correction of the Hessian
between DFT and coupled cluster, none reports CCSD(T) harmonic frequencies for a PAH larger than benzene, and none treats
N-containing or substituted PAHs with a learned model** (item 127 treats N-containing five-ring cations, at harmonic DFT). What moves
is the ground around the claim: item 122 gives pyscf an analytic local CCSD(T) gradient that reaches thousands of atomic orbitals, so
a reference Hessian for a PAH beyond our canonical reach becomes possible for others as well as for us once the code is out (closed
shells only, and with the stated discontinuities; TASKS 476); and items 125–126 are a second route to anharmonic spectra of large
PAHs that needs no scale factor, at semiempirical accuracy and for neutrals only. Item 124 adds measured cold band centres for
three-ring PAHs, one of them a reference molecule of ours (TASKS 477).
