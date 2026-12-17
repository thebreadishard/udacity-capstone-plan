# Molecules with measured gas-phase band positions inside the product's domain — first list (28 Nov 2026)

For TASKS 303 (the product's printed spectrum against measured spectra) and TASKS 318 (measurements as a training signal). The
user, 28 Nov: 'Begin'. This is the list and the count; it reads no number of ours against any measurement, and it fixes no split.

**How it was made.** Our own catalogue first (`GoalGathering/Relevant_Scientific_Papers.md`, items 50–105 and the table of
27 Sep). Then three independent web searches on 28 Nov (neutral PAHs in cold beams; small aromatics with gas-phase fundamentals;
cations). Every DOI below was returned by Crossref with matching title and authors on 28 Nov unless marked UNCONFIRMED. **What is
weak: the band counts.** Most publishers refused the fetch, so a count marked (r) is the searcher's recollection of the paper and
a count marked 'not seen' was not opened; only counts marked (v) were read that day from an abstract, an open page or NIST.
Corpus membership is mechanical: RDKit canonical SMILES against `modules/05_support_predictor/corpus/manifest.csv` and the anchor
registry (script in the session scratchpad; the registered split gets a committed one). Not yet entered in the catalogue.

## What the list says

1. **Where 2 cm⁻¹ can be tested over a whole spectrum: about 13 small molecules, one or two rings.** Benzene, pyridine, furan,
   pyrrole, thiophene, pyrazine, oxazole, pyrazole (11 of 21), indole, benzofuran, benzothiophene, indene, benzonitrile, and
   naphthalene for its 20 infrared-active modes. Their band origins come from rotationally resolved or vapour work, good to
   1 cm⁻¹ or far better. Ten more have partial gas-phase sets (pyrimidine, pyridazine, s-triazine, thiazole, imidazole, phenol,
   benzaldehyde, aniline, toluene, styrene, p-benzoquinone).
2. **In the supervisor's range the measurements themselves are not good to 2 cm⁻¹ in the fingerprint region.** Above 22 carbon
   atoms four molecules have gas-phase band tables: coronene (C24, 20 bands), peropyrene (C26, 26), ovalene (C32, 34) and
   hexa-peri-benzocoronene (C42, 33), all from one paper (Lemmens, Rijs & Buma 2021). Their 100–2000 cm⁻¹ bands were taken with
   FELIX, whose bandwidth is 0.5–1 % of the frequency — 5 to 17 cm⁻¹. Only their C–H-stretch bands (6–9 each, OPO, about
   1 cm⁻¹) are sharp enough, and that region is the one ruled by resonances. The same holds for the acenes of Lemmens 2019
   (naphthalene, anthracene, tetracene, pentacene). So '2 cm⁻¹ against experiment on 30–80 C' cannot be tested with what exists,
   whatever we compute: this is the question for the supervisor on what the 2 cm⁻¹ must hold against (TASKS 318, point 5).
3. **The mid-size, non-linear PAHs have no cold fingerprint tables.** Phenanthrene, pyrene, chrysene, triphenylene, perylene,
   benz[a]anthracene: cold data only at 3 µm (Maltseva 2016) and, for some, 80–250 cm⁻¹ (Lemmens 2020); pyrene one resolved band.
4. **Exact single bands** (rotationally resolved origins, 10⁻³ cm⁻¹ or better) exist for two-ring N-heterocycles that are
   carried anchors: quinoline, isoquinoline, quinoxaline, quinazoline; also azulene, naphthalene, indole, biphenyl, pyrene ν68.
   A handful of numbers each, but they cannot be argued with.
5. **Carbonyl, the supervisor's satellite question: almost nothing.** p-Benzoquinone and benzaldehyde (partial vapour sets),
   xanthone (one jet paper, not opened), 2-pyridone (N–H/C–H stretches). Nothing cold for fluorenone, anthrone, anthraquinone.
6. **Cations:** cold, tagged spectra exist for about a dozen parent ions (benzene⁺, naphthalene⁺, phenanthrene⁺, pyrene⁺,
   aniline⁺, toluene⁺, phenol⁺, pyridine⁺, pyrrole⁺, indole⁺ and imidazole⁺ in the X–H stretches, 1-cyanonaphthalene⁺,
   2-cyanoindene⁺). Band tables were opened for two of them; the rest is 'not seen'. Everything else is multiphoton (IRMPD), a
   lower tier.
7. **For the third way (TASKS 318):** the count of molecules that could pin a correction and still leave a test is about 13
   full and 10 partial, all with at most two rings. That supports a correction with a few parameters per kind of vibration, not
   a retraining of the network on measurements, and its transfer to 30–80 C cannot be tested at 2 cm⁻¹ (point 2).
8. **Six of the best-measured molecules are not in the corpus:** furan, pyrrole, thiophene, pyrazine, oxazole, pyrazole (nor
   pyrimidine, pyridazine, s-triazine, thiazole, imidazole). They are five- and six-membered single rings of 8–10 atoms: cheap
   to label at every level we use, CCSD(T) included, and never seen by any network of ours.

## Neutral molecules

Kinds of data: **F** a broad set of gas-phase fundamentals (vapour or rotationally resolved); **J** cold-jet fingerprint bands
with FELIX (5–17 cm⁻¹ wide); **3** cold-jet C–H-stretch bands (0.1–1 cm⁻¹); **L** cold-jet far-infrared bands (80–250 cm⁻¹);
**R** single rotationally resolved band origins. Corpus: the manifest row's status; anchor: the registry's.

| molecule | C | data | bands (what is known) | corpus | anchor | sources |
|---|---|---|---|---|---|---|
| benzene | 6 | F R | 20 of 20 (r) | done | experimental | [Goodman 1991](https://doi.org/10.1021/j100176a008), [Miani 2000](https://doi.org/10.1063/1.480577), [Cané 1997](https://doi.org/10.1016/S0009-2614(97)00490-9) |
| pyridine | 5 | F | 27 gas-only in VIBFREQ1295 (v) | done | carried | [Klots 1998](https://doi.org/10.1016/S1386-1425(98)00054-7), [Johnson 2018](https://doi.org/10.1016/j.jqsrt.2017.11.023), [VIBFREQ1295](https://doi.org/10.1021/acs.jpca.2c01438) |
| furan | 4 | F R | 21 (v) | not in the manifest | no | [Klots 1994](https://doi.org/10.1016/0584-8539(94)80014-6), [Mellouki 2001](https://doi.org/10.1016/S0301-0104(01)00447-5), [Tokaryk 2011](https://doi.org/10.1016/j.jms.2011.08.010) |
| pyrrole | 4 | F R | 24 (v) | not in the manifest | no | [Klots 1994](https://doi.org/10.1016/0584-8539(94)80014-6), [Mellouki 2001](https://doi.org/10.1016/S0301-0104(01)00447-5), [Hegelund 2008](https://doi.org/10.1016/j.jms.2008.06.010) |
| thiophene | 4 | F R | 21 per the title of Klots 1994 (v); 14 gas in NIST (v) | not in the manifest | no | [Klots 1994](https://doi.org/10.1016/0584-8539(94)80014-6), [van Wijngaarden 2008](https://doi.org/10.1016/j.jms.2008.04.006) |
| pyrazine | 4 | F | 24 (v) | not in the manifest | no | [VIBFREQ1295](https://doi.org/10.1021/acs.jpca.2c01438), [Schmitt 2009](https://doi.org/10.1016/j.jms.2009.06.011) |
| oxazole | 3 | F R | 18 (v) | not in the manifest | no | [Hegelund 2007](https://doi.org/10.1016/j.jms.2006.10.013), [VIBFREQ1295](https://doi.org/10.1021/acs.jpca.2c01438) |
| pyrazole | 3 | R | 11 of 21 (v) | not in the manifest | no | [Esselman 2025](https://doi.org/10.1021/acs.jpca.5c06339) |
| pyrimidine | 4 | F R | 3 resolved (v); vapour set not counted | not in the manifest | no | [Albert 2007](https://doi.org/10.1016/j.jms.2007.04.009), [Sbrana 1966](https://doi.org/10.1016/0371-1951(66)80170-4) |
| pyridazine | 4 | R | 4 lowest states (v) | not in the manifest | no | [Esselman 2024](https://doi.org/10.1063/5.0205488) |
| s-triazine | 3 | F | active modes, gas (v) | not in the manifest | no | [Larkin 1999](https://doi.org/10.1016/S1386-1425(98)00244-3) |
| thiazole | 3 | R | bands in 600–1400 (v) | not in the manifest | no | [Hegelund 2007b](https://doi.org/10.1016/j.jms.2007.05.008) |
| imidazole | 3 | F | some jet bands; not counted | not in the manifest | no | [Forsting 2019](https://doi.org/10.1039/C9CP00399A) |
| indole | 8 | F R | 42 assigned, some estimated (v); 52 bands 700–4000 (v) | done | carried | [Klots & Collier 1995](https://doi.org/10.1016/0584-8539(94)00220-7), [Bejaoui 2025](https://doi.org/10.1093/mnras/staf1901), [Albert 2011](https://doi.org/10.1039/C0FD00013B) |
| benzofuran | 8 | F | as indole (r) | done | no | [Klots & Collier 1995](https://doi.org/10.1016/0584-8539(94)00220-7) |
| benzothiophene | 8 | F | as indole (r) | done | no | [Klots & Collier 1995, part 2](https://doi.org/10.1016/S0584-8539(99)80001-4) |
| indene | 9 | F | 45 assigned, vapour where observed (r) | done | carried | [Klots 1995](https://doi.org/10.1016/0584-8539(95)01431-4), [Esposito 2024](https://doi.org/10.1093/mnras/stae2588) |
| benzonitrile | 7 | F R | 33 rows with a value, part from ionisation work (v) | done | carried (CC Hessian not VALID) | [Xu & Biczysko 2024](https://doi.org/10.3389/fchem.2024.1439194), [Rajasekhar 2022](https://doi.org/10.1016/j.jqsrt.2022.108159) |
| phenol | 6 | F | not counted | done | no | [Bist 1967](https://doi.org/10.1016/0022-2852(67)90104-X) |
| benzaldehyde | 7 | F | out-of-plane modes, vapour; not counted | pending | no | [Zwarich 1971](https://doi.org/10.1016/0022-2852(71)90118-4) |
| aniline | 6 | F | not counted | pending | no | [Mukherjee 2012](https://doi.org/10.1007/s12648-012-0037-y) |
| toluene | 7 | F | 9 of 39 in vapour Raman (v) | pending | no | [Gardner & Wright 2011](https://doi.org/10.1063/1.3638266), [Bican 1995](https://doi.org/10.1002/jrs.1250260828) |
| styrene | 8 | F | phases not verified | done | no | [Condirston 1976](https://doi.org/10.1016/0022-2852(76)90308-8) |
| p-benzoquinone | 6 | F | gas share not verified | not in the manifest | no | [Becker 1965](https://doi.org/10.1063/1.1696085) |
| naphthalene | 10 | F J 3 L R | 20 infrared-active gas (r); about 25 FELIX; 23 at 3 µm (v); several resolved origins | done | carried | [Pirali 2009](https://doi.org/10.1039/B814037E), [Pirali 2013](https://doi.org/10.1039/C3CP44305A), [Lemmens 2019](https://doi.org/10.1051/0004-6361/201935631), [Maltseva 2015](https://doi.org/10.1088/0004-637X/814/1/23), [Chawananon 2022](https://doi.org/10.1063/5.0096777) |
| azulene | 10 | R | 2 origins | done | carried | [Albert 2013](https://doi.org/10.1002/cphc.201300623), [Goubet & Pirali 2014](https://doi.org/10.1063/1.4862828) |
| quinoline | 9 | R | 2 far-infrared, 5 mid-infrared states (v) | done | carried | [Pirali 2015](https://doi.org/10.1063/1.4913750), [Chawananon 2025](https://doi.org/10.1039/D4CP04769A) |
| isoquinoline | 9 | R | 1 far-infrared; mid-infrared perturbed | done | carried | [Goubet & Pirali 2014](https://doi.org/10.1063/1.4862828), [Chawananon 2025](https://doi.org/10.1039/D4CP04769A) |
| quinoxaline | 8 | R | 1 | done | carried | [Chawananon 2025](https://doi.org/10.1039/D4CP04769A) |
| quinazoline | 8 | R | perturbed bands, not seen | done | carried | [Chawananon 2025](https://doi.org/10.1039/D4CP04769A) |
| 1,5- and 1,6-naphthyridine | 8 | R | not seen | not in the manifest | no | [Gruet 2014](https://doi.org/10.1063/1.4882652), [Chawananon 2022](https://doi.org/10.1063/5.0096777) |
| biphenyl | 12 | R L | 2 origins; low modes | done | no | [Chawananon 2022](https://doi.org/10.1063/5.0096777), [Martin-Drumel 2014](https://doi.org/10.1039/C4CP03278K) |
| acenaphthene | 12 | 3 L | not seen | done | no | [Lemmens 2020](https://doi.org/10.1021/acs.jpclett.0c02714), [Lemmens 2021b](https://doi.org/10.1080/00268976.2020.1811908) |
| anthracene | 14 | J 3 L | about 30 FELIX | done | carried (plane frame, IMAGINARY source) | [Lemmens 2019](https://doi.org/10.1051/0004-6361/201935631), [Maltseva 2015](https://doi.org/10.1088/0004-637X/814/1/23) |
| phenanthrene | 14 | 3 L (J tagged) | 23 at 3 µm (v) | done | no | [Maltseva 2016](https://doi.org/10.3847/0004-637X/831/1/58), [Piest 2001](https://doi.org/10.1016/S1386-1425(00)00439-X) |
| pyrene | 16 | 3 L R | 14 at 3 µm (v); 1 resolved origin | done | no | [Maltseva 2016](https://doi.org/10.3847/0004-637X/831/1/58), [Brumfield 2012](https://doi.org/10.1021/jz300769k) |
| tetracene | 18 | J 3 | about 40 FELIX | pending | no | [Lemmens 2019](https://doi.org/10.1051/0004-6361/201935631) |
| chrysene | 18 | 3 L | 15 at 3 µm (v) | pending | no | [Maltseva 2016](https://doi.org/10.3847/0004-637X/831/1/58) |
| triphenylene | 18 | 3 | 16 (v) | pending | no | [Maltseva 2016](https://doi.org/10.3847/0004-637X/831/1/58) |
| benz[a]anthracene | 18 | 3 | 5 clear (v) | pending | no | [Maltseva 2016](https://doi.org/10.3847/0004-637X/831/1/58) |
| perylene | 20 | 3 | 9 (v) | done | no | [Maltseva 2016](https://doi.org/10.3847/0004-637X/831/1/58) |
| pentacene | 22 | J | about 45 FELIX | pending | no | [Lemmens 2019](https://doi.org/10.1051/0004-6361/201935631) |
| benzo[ghi]perylene | 22 | L | not seen | not found by name | no | [Lemmens 2020](https://doi.org/10.1021/acs.jpclett.0c02714) |
| coronene | 24 | J 3 | 12 FELIX + 8 at 3 µm (v) | done | no | [Lemmens 2021](https://doi.org/10.3847/1538-4357/ac2f9d) |
| peropyrene | 26 | J | 26 (v) | done | no | [Lemmens 2021](https://doi.org/10.3847/1538-4357/ac2f9d) |
| ovalene | 32 | J 3 | 28 + 6 (v) | done | no | [Lemmens 2021](https://doi.org/10.3847/1538-4357/ac2f9d) |
| hexa-peri-benzocoronene | 42 | J 3 | 24 + 9 (v) | not found by name | no | [Lemmens 2021](https://doi.org/10.3847/1538-4357/ac2f9d) |
| six hydrogenated or methylated PAHs (tetralin, 9,10-dihydroanthracene, 9,10-dihydrophenanthrene, hexahydropyrene, 9-methylanthracene, 9,10-dimethylanthracene) | 10–16 | 3 | 101 over the six (v) | 9-methylanthracene done; the others not in the manifest | no | [Maltseva 2018](https://doi.org/10.1051/0004-6361/201732102) |
| xanthone | 13 | jet, range not seen | not seen | not in the manifest | no | [Bartl 2009](https://doi.org/10.1002/cphc.200900097) |

The gas-only compilation **VIBFREQ1295** (Zapata Trujillo & McKemmish 2022, [doi.org/10.1021/acs.jpca.2c01438](https://doi.org/10.1021/acs.jpca.2c01438)):
1,295 fundamentals of 141 molecules of at most 14 atoms, liquid and matrix values excluded, with the original reference per
value. **28 Nov, 09:15:** VIBFREQ1295's data file is downloaded on the user's word ('1: ja') into `modules/05_support_predictor/data/external_vibfreq1295/` (git-ignored): Harvard Dataverse doi:10.7910/DVN/VLVNU7, the record confirmed (title VIBFREQ1295, Zapata Trujillo & McKemmish, version 1 of 3 June 2022, CC0 1.0); the original file's md5 18bd4efb… equals the record's, sha256 933cbcc9…; the tab-separated form sha256 28334e40…. Read for our domain (aromatic, C, H, N, O, S only; RDKit): **seven molecules, each with every fundamental and a symmetry label per mode — pyridine 27 of 27, pyrrole 24 of 24, pyrazine 24 of 24, furan 21 of 21, 1,3-oxazole 18 of 18, 1,2-oxazole 18 of 18, 1H-tetrazole 15 of 15: 147 gas-phase fundamentals.** Benzene and thiophene are not in it. Each row also carries a CCSD(T)-F12c harmonic frequency for the mode and the original reference of the measured value. One fault to handle in a reader: the A″ rows of the two oxazoles have a quoting error that merges the symmetry and description columns. So the counts marked (v) for pyridine, furan, pyrrole, pyrazine and oxazole in the table above are now read from the file itself, and 1,2-oxazole and 1H-tetrazole join the list (neither is in the corpus manifest by name; to be matched by structure).

## Cations with cold, tagged spectra (parent ions inside or near the domain)

| ion | tag, range | bands | source |
|---|---|---|---|
| benzene⁺ | Ar, Ne; not seen | not seen | [Satink 1999](https://doi.org/10.1063/1.480438), [Bakker 2002](https://doi.org/10.1039/b108221c) |
| naphthalene⁺ | Ar; 400–1600 | not seen | [Piest 1999](https://doi.org/10.1086/312143) |
| phenanthrene⁺ | Ar; not seen | not seen | [Piest 2001](https://doi.org/10.1016/S1386-1425(00)00439-X) |
| pyrene⁺ | Ne (FELion); not seen | not seen | [Panchagnula 2020](https://doi.org/10.1039/d0cp02272a) |
| aniline⁺, toluene⁺, phenol⁺ | Ar or Ne | not seen | [Piest 1999b](https://doi.org/10.1063/1.477866), [Satink 2003](https://doi.org/10.1016/s0009-2614(03)00307-5), [Zeh 2021](https://doi.org/10.1016/j.jms.2021.111453) |
| pyridine⁺ (and protonated) | tag not verified | not seen | [Rap 2020](https://doi.org/10.1016/j.jms.2020.111357) |
| pyrrole⁺, indole⁺, imidazole⁺ | Ar, N₂; X–H stretches | not seen | [Schütz 2017](https://doi.org/10.1039/c6cp07251h), [Solcà & Dopfer 2004](https://doi.org/10.1039/b313110f), [Andrei 2005](https://doi.org/10.1021/jp0441487) |
| 1-cyanonaphthalene⁺ | He; 2000–3200 | not seen | [Palotás 2024](https://doi.org/10.1039/d3cp05784d) |
| 2-cyanoindene⁺ | Ne 550–2400, He to 3200 | about 26 + 9 (v), ±2 and ±1 cm⁻¹ | [Douglas-Walker 2025](https://doi.org/10.1021/acsearthspacechem.4c00270) |
| benzylium, tropylium C₇H₇⁺ | Ne; 500–1650 | about 22 and 4 (v) | [Jusko 2018](https://doi.org/10.1002/cphc.201800744) |

Not found tagged: anthracene⁺, coronene⁺, fluorene⁺, quinoline⁺, benzonitrile⁺ (parent). Naphthalene, anthracene and phenanthrene
exist at FELion as dications only ([Banhatti 2021](https://doi.org/10.1051/0004-6361/202039744)). The multiphoton (IRMPD) tier —
some thirty ions up to dicoronylene⁺ (C48) — starts from [Oomens 2000](https://doi.org/10.1086/309545) and
[Oomens 2003](https://doi.org/10.1086/375515); its positions carry a red shift of tens of cm⁻¹.

## Searched for and not found

Cold or resolved neutral gas-phase infrared tables for: fluorenone, anthrone, anthraquinone, acridone; dibenzofuran,
dibenzothiophene; carbazole, fluorene; acridine, phenanthridine; biphenylene, acenaphthylene, fluoranthene, corannulene; a cold
550–2000 cm⁻¹ table for any non-linear PAH; a helium-droplet infrared spectrum of a bare neutral PAH; anything new for neutrals in
2022–2026 beyond Chawananon 2022 and 2025, Bejaoui 2025 and Esposito 2024. Naphthalene has no gas-phase source for its 28
infrared-inactive modes.

## What is not done

- The band tables themselves: most counts above are abstracts or recollection. Before a split is registered the tables are
  opened (the user's access, or the supervisor's) — first Lemmens 2019 and 2021, Maltseva 2015/2016, Klots 1994/1995/1998,
  Chawananon 2022/2025, and the VIBFREQ1295 data file.
- The split (which molecules choose, which are kept apart) and the pairing rule: a registration, before any number is read.
- hexa-peri-benzocoronene and benzo[ghi]perylene were looked up by name only; their manifest rows, if any, are to be found by
  structure.

## The first four papers' tables as data (28 Nov, 09:59)

The user fetched the first four papers (PDFs in `Papers/`), and their band tables are one data file: `probes/measured_spectra/cold_jet_bands_2026-11-28.csv`, 380 measured bands of 13 molecules, written by `probes/measured_bands_extract.py` (word positions from the PDFs; counts and the file's sha256 pinned; `tests/test_measured_bands_extract.py`, 14 tests). Lemmens 2019, 550–2000 cm⁻¹: naphthalene 21, anthracene 27, tetracene 34, pentacene 43, each with the paper's own calculated value on the row. Lemmens 2021: coronene 20, ovalene 32, hexa-peri-benzocoronene 33, peropyrene 28. Maltseva 2015, C–H stretch: naphthalene 23, anthracene 17, tetracene 19. Maltseva 2016, C–H stretch: phenanthrene 23, pyrene 14, chrysene 15, triphenylene 16, perylene 9, benz[a]anthracene 6. An independent reviewer compared the file with the pages by another row grouping and three rendered pages: every frequency, attribution and count right; one fault found and fixed (the tables' dots read as a symmetry label 'L' on five rows). Read first-hand: the FELIX line width is about 1 % of the frequency (2019) and 0.5–1 % (2021), the OPO's about 0.1 cm⁻¹; no paper states an uncertainty of a band centre. Two cautions for any read: a row is a band, not necessarily a fundamental (naphthalene has 23 C–H-stretch lines for four infrared-active fundamentals; 1600–2000 cm⁻¹ is combination bands), and the continued page of Lemmens 2021's table is headed 'Coronene' but is hexa-peri-benzocoronene (our reading, confirmed by the reviewer from the paper's text). The counts in the table above that differ from these (peropyrene 26, ovalene 28 + 6, the acenes' 'about') were the searchers' and are superseded by the data file.

## The rings the corpus lacks are being computed (28 Nov, 10:09)

TASKS 336: fourteen rings, not eleven: 1,2-oxazole and tetrazole were added from VIBFREQ1295, and tetrazole as both tautomers — the dataset names 1H-tetrazole and gives the SMILES of 2H-tetrazole (found by the independent reviewer), so which one the 15 measured bands belong to is read from the source before either is compared. The rings get **no manifest row**: the review of a first version with a new manifest layer named four routes by which such rows would come to train (the batch merge, the corpus queue, the default 'all layers' pool of the trainer and of a release, the anchor plan's selection), so the batch is built directly (`probes/measured_rings_candidates.py`, 14 tests, commit 1bc2b3f1) and its results stay in their batch folder. Deployed to anc2 (`/root/dft2`, both water smokes passed) and launched as run `anc2_dft_rings`: psi4 deck v1 optimisation, then analytic B3LYP and ωB97X labels, three lanes of four threads. Estimate about 3 h, not measured for these sizes. Not shown before: the analytic labels on a sulfur ring through this route. One correction to the table above: hexa-peri-benzocoronene is a corpus row (T_76dfc434db, done, under the name hexa-peri-hexabenzocoronene); and the VIBFREQ1295 entry named 1H-tetrazole carries the SMILES of the 2H tautomer.
