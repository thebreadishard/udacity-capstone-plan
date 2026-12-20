# Literature the supervisor's chat asked for: abundances, size, the 6.0 µm band (20 Dec 2026)

TASKS 308, points (a), (b) and (d). Point (c), the cold gas-phase and ion spectra, is the list of 28 November
(`Measured_Gas_Phase_Spectra_List_2026-11-28.md`); nothing was added to it today. Every DOI below was confirmed on Crossref
on 20 December. What was read first-hand and what was not is said per paper.

## (a) Elemental abundances, as weights per element

**Sources.**
- Asplund, Amarsi & Grevesse 2021, *The chemical make-up of the Sun: A 2020 vision*, A&A 653, A141,
  [doi.org/10.1051/0004-6361/202140445](https://doi.org/10.1051/0004-6361/202140445). Read: table 2's rows (arXiv 2105.01661).
- Jenkins 2009, *A unified representation of gas-phase element depletions in the interstellar medium*, ApJ 700, 1299,
  [doi.org/10.1088/0004-637X/700/2/1299](https://doi.org/10.1088/0004-637X/700/2/1299). Read: table 4 (arXiv 0905.3173); the
  rest of the paper was not read.

**Numbers** (`probes/results_m1/literature_2026-12-20/abundance_weights.{py,txt}`).

| Element | Solar log ε (H = 12) | Atoms per carbon atom | One atom per … carbon atoms |
|---|---|---|---|
| C | 8.46 ± 0.04 | 1 | 1 |
| O | 8.69 ± 0.04 | 1.70 | 0.6 |
| N | 7.83 ± 0.07 | 0.23 | 4 |
| S | 7.12 ± 0.03 | 0.046 | 22 |
| P | 5.41 ± 0.03 | 0.00089 | 1,100 |
| Cl | 5.31 ± 0.20 | 0.00071 | 1,400 |
| F | 4.40 ± 0.25 | 0.000087 | 11,500 |

In the interstellar gas (Jenkins, table 4) the share of an element that is missing from the gas, and so sits in grains or
large molecules, runs from the least depleted sight lines (F* = 0) to the ζ Oph kind (F* = 1): carbon 23 → 39 %, nitrogen 22 %
at both, oxygen 2 → 42 %, phosphorus 0 → 78 %, chlorine 0 → 84 %. Sulfur has no row in that table (its lines are saturated,
§4.3), fluorine is not among the 17 elements. The reference abundances Jenkins adopted are older than Asplund's (O 8.76, N
7.90, P 5.54), so the two tables are not to be mixed in one ratio.

**For us.** Per carbon atom the heteroatoms are O and N by far, then S; P is a thousand times rarer than C, and F and Cl
are rarer still — fluorine by four orders of magnitude. That is a reason from astronomy for the decision of 20 December to
leave F and Cl out, beside the one from the network. As weights for the list's classes these ratios say how often an element
is available, not how often it ends up in an aromatic molecule: no paper read here gives that. The supervisor's own ranking
(N and O first, S, then P) follows the same order.

## (b) Interstellar PAHs below 80 carbon atoms

- Maragkoudakis, Boersma, Peeters, Allamandola, Temi et al. 2026, *PDRs4All XVIII. The evolution of the PAH ionisation and
  PAH size distribution across the Orion Bar*, A&A 709, A38,
  [doi.org/10.1051/0004-6361/202556975](https://doi.org/10.1051/0004-6361/202556975). Read: abstract, sections 1–4 and
  table 1 of arXiv 2601.23282 v1; the journal version was not compared.
  - The average size across the Orion Bar is 60–74 carbon atoms; per zone 70 (H II), 71 (atomic PDR), 69, 63 and 62 (the
    three dissociation fronts); 67 over the whole mosaic.
  - How: pyPAHdb fits the 5–15 µm JWST spectrum with computed spectra of pure PAHs of 20 to 384 carbon atoms, neutral,
    cation and anion; the size is the weighted mean of the fit. Fit error typically 10–15 %.
  - A second estimate from the 3.3/11.2 µm ratio alone: 67, 64, 62, 55, 50 for the same five zones.
  - Their own caveats: the 3.3 µm band is not in the fit, anharmonic spectra are needed for it ('to be added to PAHdb in a
    forthcoming release'), extinction could shift the sizes lower, and everything holds 'within the limits' of the model.
  - The database's spectra are harmonic and scaled: the size is read through the very kind of calculation the product is
    meant to improve.
- The papers it names for sizes from the 3.3/11.2 ratio: Schutte 1993, Ricca 2012, Croiset 2016, Maragkoudakis 2020 and
  2023, Knight 2021. Not read, DOIs not looked up.
- Tielens 2026, *Aromatic species in the molecular universe*, ACS Earth and Space Chemistry 10, 942,
  [doi.org/10.1021/acsearthspacechem.5c00385](https://doi.org/10.1021/acsearthspacechem.5c00385): the current review; only
  its abstract was read, which gives no size.

**For us.** One recent paper with numbers supports '30–80 carbon atoms': a mean of 60–74, with a class above 70 atoms that
still carries about 30 % of the emission. It is a mean of a fit, not an upper limit. The list's largest molecule is coronene, 24 carbon atoms (the 400-function limit of TASKS 306), so the list stays below that range and the size
test at the DFT level (TASKS 49) is what says something about it.

## (d) The 6.0 µm satellite band and carbonyl

- Chown, Sidhu, Peeters, Tielens, Cami et al. 2024, *PDRs4All IV. An embarrassment of riches: Aromatic infrared bands in the
  Orion Bar*, A&A 685, A75, [doi.org/10.1051/0004-6361/202346662](https://doi.org/10.1051/0004-6361/202346662). Read: the
  sentences on the band in §3.3 and its row in the band table (arXiv 2308.16733 v2).
  - A distinct weaker band at 6.024 µm (1660 cm⁻¹) on the blue shoulder of the 6.2 µm band, symmetric, of constant width,
    varying in strength independently of the main band.
  - Too short a wavelength for an aromatic C–C stretch; the position is that of 'the C=O stretch in conjugated carbonyl
    groups', as quinones or attached to aromatic rings.
  - 'This band has not been the focus in many quantum chemical studies.'
  - Other weak bands in the same table: 5.878 µm (1701 cm⁻¹), 6.395 (1564), 6.850 and 6.943 (possibly aliphatic C–H
    deformation), 7.24 and 7.43.
- Peeters et al. 2002, *The rich 6 to 9 µm spectrum of interstellar PAHs*, A&A 390, 1089,
  [doi.org/10.1051/0004-6361:20020773](https://doi.org/10.1051/0004-6361:20020773): the first report of the 6.0 µm band
  in ISO spectra. Not read; cited through the above.
- Sarre 2019, *Graphene oxide nanoparticles in the interstellar medium*, MNRAS Letters 490, L17,
  [doi.org/10.1093/mnrasl/slz131](https://doi.org/10.1093/mnrasl/slz131): one of the two papers Chown cites for the carbonyl
  reading. Abstract only.
- Another reading exists — olefinic C=C or C=N in the same range (found in a search summary, arXiv 1607.07585; not read).

**For us.** The band lies at 1660 cm⁻¹, inside the ring in-plane range where the proof is read, and the observers say the
quantum chemistry is thin. A 2 cm⁻¹ network on quinones and ring ketones speaks to exactly that — if those molecules are in
its training. On 25 November the pool had one molecule with the carbonyl carbon in a ring; the list frozen today adds three
quinones and ten ring ketones (TASKS 306), and their DFT rows are in the server's second batch.

## Not done

- Abundances inside aromatic molecules (how much N, O or S the carriers hold) — no source found yet.
- The size papers before 2026 and Tielens' review beyond its abstract.
- The competing assignments of the 6.0 µm band, read first-hand.
