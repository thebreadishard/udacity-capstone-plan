# The band table of measured fundamentals — sources, access and the group-theory counts (28 Nov 2026)

TASKS 337, section 3 of `Draft_2026-11-28_Registration_Measured_Yardstick.md`. The user, 28 Nov: 'Werk intussen aan de
bandentabel uit de open artikelen.' This note is the first step: which original paper holds each ring's measured values, which
of them can be read without a subscription, and how many fundamentals each ring must have per irreducible representation. No
band value is entered here yet, and no number of ours.

## 1. The original sources behind the compilation

Read from VIBFREQ1295's own reference columns for its six rings and tetrazole (`vibfreq_sources.py` in the session scratchpad;
rows with the dataset's quoting fault shift their reference columns, so the pairing of a single mode with a single paper is to be
re-read from the papers, not from the file). Access by OpenAlex (public record, 28 Nov; 'closed' means no open copy is listed,
not that none exists).

| ring | role | original sources | access |
|---|---|---|---|
| pyridine | anchor | [Klots 1998](https://doi.org/10.1016/S1386-1425(98)00054-7) — the compilation's 27 values are not his: seven are the earlier assignments he revises (9 Dec, TASKS 376) | in `Papers/` since 9 Dec |
| | | [Johnson et al. 2018](https://doi.org/10.1016/j.jqsrt.2017.11.023), quantitative gas FTIR, some modes reassigned | **open** (bronze) |
| pyrrole | test | [Mellouki, Liévin & Herman 2001](https://doi.org/10.1016/S0301-0104(01)00447-5) (most values) | closed |
| | | [Hegelund, Wugt Larsen & Palmer 2008](https://doi.org/10.1016/j.jms.2008.06.010), [Held & Herman 1995](https://doi.org/10.1016/0301-0104(94)00377-M), [Tokaryk & van Wijngaarden 2009](https://doi.org/10.1139/P09-013), [Mellouki et al. 1999](https://doi.org/10.1006/jmsp.1998.7724) (rotationally resolved bands) | closed |
| | | [Klots, Chirico & Steele 1994](https://doi.org/10.1016/0584-8539(94)80014-6) | closed — asked for on 28 Nov |
| furan | test | [Mellouki 2001](https://doi.org/10.1016/S0301-0104(01)00447-5), [Klots 1994](https://doi.org/10.1016/0584-8539(94)80014-6), [Tokaryk et al. 2011](https://doi.org/10.1016/j.jms.2011.08.010), [Mellouki et al. 1999](https://doi.org/10.1006/jmsp.1999.7955), [Mellouki et al. 2001b](https://doi.org/10.1006/jmsp.2001.8393) | closed |
| | | [Pankoke, Yamada & Winnewisser 1993](https://doi.org/10.1515/zna-1993-1207), high-resolution bands of furan and thiophene | **open** |
| thiophene | test | [Klots 1994](https://doi.org/10.1016/0584-8539(94)80014-6), [van Wijngaarden & Tokaryk 2008](https://doi.org/10.1016/j.jms.2008.04.006), [van Wijngaarden et al. 2010](https://doi.org/10.1016/j.jms.2009.10.001) | closed |
| | | [Pankoke 1993](https://doi.org/10.1515/zna-1993-1207) | **open** |
| pyrazine | test | [Hewett et al. 1994](https://doi.org/10.1063/1.466345) is named for all 24 values, but it is a molecular-beam study of the C–H stretches: the other values must come from the earlier literature it tabulates — to be traced | closed |
| 1,3-oxazole | test | [Hegelund, Wugt Larsen & Palmer 2007](https://doi.org/10.1016/j.jms.2006.10.013) (11 resolved bands), [Mille et al. 1975](https://doi.org/10.1051/jcp/1975720037) (7 values) | closed |
| 1,2-oxazole | test | [Robertson 2005](https://doi.org/10.1016/j.jms.2005.01.002) (all 18; 'aided by rovibrational data and density functional theory') | closed |
| pyrimidine | test | [Albert & Quack 2007](https://doi.org/10.1016/j.jms.2007.04.009), [Sbrana, Adembri & Califano 1966](https://doi.org/10.1016/0371-1951(66)80170-4) | closed |
| s-triazine | test | [Larkin, Makowski & Colthup 1999](https://doi.org/10.1016/S1386-1425(98)00244-3), [Daunt & Shurvell 1976](https://doi.org/10.1016/0022-2852(76)90277-0) | closed |
| | | [Bodenmüller et al. 1998](https://doi.org/10.1515/zna-1998-1-202), two resolved bands | **open** |
| thiazole | test | [Hegelund, Wugt Larsen & Palmer 2007b](https://doi.org/10.1016/j.jms.2007.05.008) | closed |
| pyrazole | test | [Esselman et al. 2025](https://doi.org/10.1021/acs.jpca.5c06339), 11 of 21 band origins | **open** |
| pyridazine | choose | [Esselman et al. 2024](https://doi.org/10.1063/5.0205488) | closed |
| imidazole | choose | [Forsting et al. 2019](https://doi.org/10.1039/C9CP00399A) | **open** |
| tetrazole | excluded | [Billes, Endrédi & Keresztury 2000](https://doi.org/10.1016/S0166-1280(00)00340-7) | closed |
| benzonitrile | anchor | [Xu & Biczysko 2024](https://doi.org/10.3389/fchem.2024.1439194), Table 4 | **open** |
| indole | anchor | [Bejaoui et al. 2025](https://doi.org/10.1093/mnras/staf1901), 52 bands | **open** |
| azines and benzene | — | [Boese & Martin 2004](https://doi.org/10.1021/jp0369589) ([arXiv physics/0311069](https://arxiv.org/abs/physics/0311069)): tables of experimental fundamentals with their sources — a lead to the originals, not a source | **open** (arXiv) |
| all | — | the compilation's own paper, [Zapata Trujillo & McKemmish 2022](https://doi.org/10.1021/acs.jpca.2c01438) ([arXiv 2302.03824](https://arxiv.org/abs/2302.03824)): the level and geometry of its CCSD(T)-F12c harmonic values | **open** (arXiv) |

**What this means.** For the ten test rings the primary sources are almost all behind a subscription: only pyrazole has an
open primary source, and furan, thiophene and s-triazine have one open paper with a few resolved bands each. The band table
of the test side therefore waits for the papers already asked for (Klots 1994) and for a second request: Mellouki 2001,
Hegelund 2007, 2007b and 2008, Robertson 2005, Tokaryk 2011, van Wijngaarden 2008 and 2010, Albert & Quack 2007, Larkin 1999,
Esselman 2024. What can be done from open papers now: pyridine (Johnson 2018), pyrazole, imidazole, benzonitrile, indole, the
resolved bands of Pankoke 1993 and Bodenmüller 1998, and the leads in Boese & Martin's tables.

## 2. How many fundamentals per irreducible representation

One axis convention for every ring, as the draft registration fixes it: the molecule lies in the yz plane, z is the principal
axis. In C2v, with m atoms on the C2 axis and p symmetry-related pairs off it (N = m + 2p): an atom on the axis moves as
A1 + B1 + B2, a pair as 2 A1 + A2 + B1 + 2 B2; less the translations (A1 + B1 + B2) and rotations (A2 + B1 + B2) this gives
A1 = m + 2p − 1, A2 = p − 1, B1 = m + p − 2, B2 = m + 2p − 2, with A2 and B1 out of plane. In Cs: A′ = 2N − 3 in plane,
A″ = N − 3 out of plane. Derived by hand here; a script that reduces the representation from each ring's geometry confirms
the table before a molecule is admitted (the registration's audit).

| ring | group | N | in plane | out of plane | total |
|---|---|---|---|---|---|
| pyridine (m = 3, p = 4) | C2v | 11 | 10 A1 + 9 B2 | 3 A2 + 5 B1 | 27 |
| pyrrole (m = 2, p = 4) | C2v | 10 | 9 A1 + 8 B2 | 3 A2 + 4 B1 | 24 |
| furan, thiophene (m = 1, p = 4) | C2v | 9 | 8 A1 + 7 B2 | 3 A2 + 3 B1 | 21 |
| pyrimidine (m = 4, p = 3) | C2v | 10 | 9 A1 + 8 B2 | 2 A2 + 5 B1 | 24 |
| pyridazine (m = 0, p = 5) | C2v | 10 | 9 A1 + 8 B2 | 4 A2 + 3 B1 | 24 |
| pyrazine | D2h | 10 | 5 Ag + 4 B3g + 4 B1u + 4 B2u | 1 B1g + 2 B2g + 2 Au + 2 B3u | 24 |
| s-triazine | D3h | 9 | 3 A1′ + 2 A2′ + 5 E′ | 2 A2″ + 2 E″ | 21 |
| 1,3-oxazole, 1,2-oxazole, thiazole | Cs | 8 | 13 A′ | 5 A″ | 18 |
| imidazole, pyrazole | Cs | 9 | 15 A′ | 6 A″ | 21 |

Pyrazine's labels are in the compilation's convention (x perpendicular to the plane, z through the nitrogen atoms), which the
review of `probes/vibfreq_ceiling.py` found consistent with these counts; it is converted to the one convention when the table
is built. Against these counts the compilation's pyridine (10 / 3 / 5 / 9) and pyrrole (9 / 3 / 4 / 8) fit, and its furan
(9 A1, 3 A2, 6 B1, 3 B2) does not: three in-plane B2 modes carry the label B1 and one out-of-plane mode the label A1.

## 3. Not done

The band values themselves, their uncertainties and tiers; the trace of pyrazine's 24 values to their first sources; the
mechanical confirmation of section 2; tetrazole's species.

## 4. The open papers: three downloaded and read, six refused automatic access (28 Nov, 11:54)

On the user's word ('Ja, download'), into the new folder `Papers/open_2026-11-28/` (each file checked to begin with the PDF
signature): `Boese_Martin_2004_JPCA_108_3085_arXiv.pdf` (309,187 bytes, arxiv.org/pdf/physics/0311069),
`ZapataTrujillo_McKemmish_2022_VIBFREQ1295_arXiv.pdf` (2,943,704 bytes, arxiv.org/pdf/2302.03824) and
`Xu_Biczysko_2024_FrontChem_12_1439194.pdf` (1,577,022 bytes, frontiersin.org). **Refused to a script (HTTP 403 or a page
instead of the PDF) and not worked around:** Bejaoui 2025 (OUP), Pankoke 1993 and Bodenmüller 1998 (De Gruyter and the ZfN
archive), Esselman 2025 (ACS and PMC), Forsting 2019 (RSC), Johnson 2018 (Elsevier). They are open in a browser: the user's
to fetch.

**The compilation's harmonic values** (Zapata Trujillo & McKemmish, read in the text): CCSD(T)(F12*)/cc-pVDZ-F12, each
molecule at its own optimised geometry (tight criteria), Molpro 2020; the authors cite errors of 3–4 cm⁻¹ against the CCSD(T)
limit for this model chemistry. That is the stated floor of 'difference b' in the draft registration, and it is the level
`probes/vibfreq_ceiling.py` calls 'the dataset's harmonic value'. The selection rule is as the list of 28 Nov has it: at most
14 atoms, gas phase, liquid and matrix values left out.

**Boese & Martin 2004** (read in the text; Tables II–VIII give computed and observed fundamentals of benzene, pyridine,
pyridazine, pyrimidine, pyrazine and s-triazine, with B97-1/TZ2P quartic force fields and the Fermi resonances they had to
treat). What it says about the measured sets, in the authors' own judgement:

- **benzene** — the compilation of Goodman, Ozkabak & Thakur and newer gas-phase measurements 'agree very well', except two
  modes in strong Fermi resonance;
- **pyridine** — the latest assignments are Klots's; the C–H stretches are heavily perturbed, one by 70 cm⁻¹ against their
  calculation, attributed to a Fermi resonance;
- **pyridazine** — gas data had to be completed from liquid or solid; all assignments were made with scaled small-basis force
  fields; 'huge discrepancies' between sources, the out-of-plane values 'almost arbitrary' (one mode ranges from 765 to
  949 cm⁻¹ between papers);
- **pyrimidine** — few studies; two out-of-plane modes disputed, one in-plane mode reassigned by them; two modes in strong
  Fermi resonance where 'the assignment of the two resonating modes appears to be purely arbitrary';
- **pyrazine** — gas phase for the infrared-active modes, a melt for the Raman-active ones; every C–H stretch perturbed;
- **s-triazine** — the two a2′ modes are inactive in infrared and Raman and known only from neutron scattering, which the
  authors judge unreliable throughout (one such value is 124 cm⁻¹ off).

**What this changes in the draft registration's section 2.** The reasons for the designed split rested on the list of 28 Nov,
which took the azines' sets as 'complete or nearly so'. By this source they are not: pyrazine has gas-phase values for its
infrared-active modes only (12 of 24 by symmetry: the u species), s-triazine lacks its two a2′ modes in any gas-phase form,
pyrimidine has disputed modes, and pyridazine — on the choose side — is the worst documented of all, which fits its role.
The split itself stands (a ring never changes sides), but the test side's admitted bands will be fewer than its mode count,
and tier C will not be empty. The five-membered rings (furan, pyrrole, thiophene, the oxazoles, thiazole, pyrazole), whose
sources are high-resolution gas-phase work, carry the 2 cm⁻¹ scoreboard; the azines carry mostly their infrared-active modes.
The paper is also the first 'higher-level anharmonic shift' of the registration's difference c for the azines and benzene.

**Xu & Biczysko 2024, Table 4** (benzonitrile: experimental values from a gas FTIR study and a threshold-ionisation study
beside GVPT2 values) is in hand for the benzonitrile rows; not transcribed yet.
