# The six papers that arrived on 9 December 2026: measured gas-phase fundamentals of ten rings

Written 9 Dec 12:40. These are six of the seven closed papers the user asked the supervisor for on 28 Nov for the measured
yardstick (TASKS 303). The PDFs are in `Papers/` under the names below. One reader agent per paper took the final table of
fundamentals from the page images into `probes/data/<molecule>_fundamentals_klots<year>.json`. These files use the format of
`naphthalene_fundamentals_martin1996.json`, plus a `modes` list that gives each value's status, liquid value and table.

How the values were checked:
- **Indole, benzofuran and benzoxazole:** the assistant compared all 117 values and their footnote marks with the page image.
- **Furan and pyrrole:** compared with VIBFREQ1295, which compiles several sources.
- **Pyridine:** compared with VIBFREQ1295 (below).
- **Thiophene, benzothiophene, benzothiazole and indene:** checked only by their reader so far.

Still missing: **Chawananon et al. 2025** ([PCCP](https://doi.org/10.1039/D4CP04769A), the cold origins of quinoline,
isoquinoline, quinoxaline and quinazoline).

## What arrived

| paper | molecules | modes (3N−6) | vapour observed / from combination or difference bands / estimated from the liquid / none |
|---|---|---|---|
| [Klots, Chirico & Steele 1994, Spectrochim. Acta 50A, 765](https://doi.org/10.1016/0584-8539(94)80014-6) · `Klots_Chirico_Steele_1994_furan_pyrrole_thiophene_vapor_fundamentals_SAA50A_765.pdf` | furan, pyrrole, thiophene | 21, 24, 21 | 19/2/0/0, 20/4/0/0, 16/4/0/1 |
| [Klots & Collier 1995, Spectrochim. Acta A 51, 1273](https://doi.org/10.1016/S0584-8539(99)80001-4) · `Klots_Collier_1995_benzothiophene_benzothiazole_vibrational_spectra_SAA51_1273.pdf` | benzothiophene, benzothiazole | 39, 36 | 37/1/1/0, 31/1/3/1 |
| [Klots & Collier 1995, Spectrochim. Acta A 51, 1291](https://doi.org/10.1016/0584-8539(94)00220-7) · `Klots_Collier_1995_benzoxazole_benzofuran_indole_vibrational_spectra_SAA51_1291.pdf` | benzoxazole, benzofuran, indole | 36, 39, 42 | 34/1/1/0, 36/3/0/0, 37/1/3/1 |
| [Klots 1995, Spectrochim. Acta A 51, 2307](https://doi.org/10.1016/0584-8539(95)01431-4) · `Klots_1995_indene_vibrational_assignment_SAA51_2307.pdf` | indene | 45 | 42/3/0/0 |
| [Klots 1998, Spectrochim. Acta A 54, 1481](https://doi.org/10.1016/S1386-1425(98)00054-7) · `Klots_1998_pyridine_Raman_vapor_assignment_SAA54_1481.pdf` | pyridine | 27 | 21/5/1/0 |
| [Chawananon et al. 2022, J. Chem. Phys. 157, 064301](https://doi.org/10.1063/5.0096777) · `Chawananon_2022_two-ring_PAHs_jet_QCL_JCP157_064301_publisher.pdf` | naphthalene, [1,5]-naphthyridine, biphenyl | — | already read from the open HAL copy (item 105, module 03); all 17 band origins legible in the publisher's text are also in the HAL copy |

Notes on the table:
- The 1994 paper's printed pages run 765–795. The PDF was first renamed with 785, read from the damaged OCR of the header, and corrected the same hour.
- Benzothiazole ν5 (3060) was seen in no spectrum. The paper takes it from benzothiophene by analogy. Indole ν4 has only a liquid
  value.
- Indene's Table 4 prints ν2 as 2132. Table 6 and the paper's own vapour–liquid difference give 3121, which the file holds.

## What matters when computed fundamentals are compared with these values

- **Fermi-resonance values are deperturbed estimates, not band positions.** The papers mark them:
  - indole ν11, ν13, ν14, ν15, ν21;
  - benzofuran ν7, ν17, ν21;
  - benzoxazole ν10, ν11, ν15, ν21;
  - benzothiophene ν12, ν13, ν14, ν20; benzothiazole ν21;
  - indene ν21, ν26;
  - pyrrole ν4, ν5; thiophene ν4;
  - pyridine ν4, with ν2 in a three-way resonance (±20 cm⁻¹).

  A comparison pairs these with deperturbed VPT2 values, or leaves them out. It never pairs them with a resonance-shifted band.
- **The C–H stretches are the weakest part of every set.** Klots calls them uncertain in each paper. Of benzoxazole's five he
  writes that 'a reliable value for all five is doubtful'.
- **Vapour against liquid** (liquid minus vapour):
  - in-plane modes: −1 to −13 cm⁻¹;
  - out-of-plane modes: +2 to +6, and +10 to +20 for the two lowest butterfly modes of the bicyclics;
  - the N–H modes are extreme: indole's stretch −104 and its wag +100; pyrrole's stretch −123 and its wag about +90.

  So the few values estimated from the liquid carry several cm⁻¹ of uncertainty, most for out-of-plane modes. A 2 cm⁻¹ test
  uses only the 'vapour observed' status.
- **Strongly anharmonic modes:** indole ν40 and pyrrole ν24 (the N–H wags) have many hot bands. VPT2 is not expected to hold for
  them; they belong with TASKS 53's out-of-plane domain question.

## VIBFREQ1295's pyridine is not Klots 1998

VIBFREQ1295 cites Spectrochimica Acta for pyridine, and the 28 Nov source note took its 27 values for Klots's. They are not.
Seven of them are the earlier assignments that Klots revises:

| mode | VIBFREQ1295 | Klots 1998 | Klots's reason |
|---|---|---|---|
| ν2 | 3072.8 | 3067.2 | three equally strong Q branches |
| ν4 | 1583.9 | 1590 | deperturbed |
| ν12 | 880 | 875 | |
| ν18 | 1362.3 | 1355 | |
| ν21 | 1079 | 1052 | tentative |
| ν23 | 1007 | 991 | 1007 judged an impurity |
| ν19 | 1227 | 1224.9 | |

The other 20 agree within 3 cm⁻¹. This check is also the independent check of the pyridine extraction.

What the mismatch touches:
- the ceiling read `probes/vibfreq_ceiling.py` (28 Nov), whose six rings include pyridine;
- any pyridine comparison built on the dataset.

Pyrrole's three larger differences (ν near 1390, 1476 and 1540) are different assignments in the dataset's later sources
(Mellouki 2001, Hegelund 2008). They are not reading errors.

## For the project

1. The measured yardstick now has original tables for the ten rings of TASKS 303's group (1). Benzene and naphthalene were
   already in. Pyrazine, oxazole and pyrazole still rest on VIBFREQ1295 alone.
2. The registration of TASKS 303 sets the pairing rule and the status filter (above) before any number is read.
3. Furan, pyrrole and thiophene are three of TASKS 336's rings. Their DFT labels exist since 28 Nov, so their vapour sets are the
   first that compare the reference recipe with measurement on rings no network has seen.
