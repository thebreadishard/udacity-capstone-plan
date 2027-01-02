# Analytic cubic and quartic force constants: what exists, what it costs, what is cheaper

2 January 2027, 18:4x. For TASKS 485 (the user: is writing the formulas for the third and fourth derivative not on our list
of PR candidates for pyscf?). Three searches by separate agents on the same evening: the theory, the packages, the cost and
the alternatives. Every DOI below was looked up at Crossref by script (45 of 45 resolve with the title, first author, journal
and year given here). **How far each source was read is stated**: *read* means the full text, *abstract* the abstract or
Crossref record only, *summary* a fetch tool's summary of the full text — a number from a summary is re-read before it goes
into a page for the supervisor.

## The question

aromir's anharmonic step takes the cubic and semi-diagonal quartic force constants from analytic B3LYP Hessians at
geometries displaced along each normal mode, about two per mode. Anharmonic labels for the network (TASKS 447) would cost
the same at each level of theory. Would an analytic third and fourth derivative in pyscf make this cheaper or better, and is
there a cheaper way altogether?

## 1. What exists

**Hartree–Fock, since the 1980s.** Analytic third derivatives for closed-shell SCF: Gaw, Yamaguchi & Schaefer 1984
([10.1063/1.447550](https://doi.org/10.1063/1.447550)); generalised by Gaw, Yamaguchi, Schaefer & Handy 1986
([10.1063/1.451707](https://doi.org/10.1063/1.451707)). The analytic fourth derivative: Maslen, Jayatilaka, Colwell, Amos &
Handy 1991 ([10.1063/1.461367](https://doi.org/10.1063/1.461367)), used on benzene's full HF quartic potential in 1992
([10.1063/1.463926](https://doi.org/10.1063/1.463926)). Force constants to sixth order for H2CO: Morgan et al. 2018
([10.1021/acs.jctc.7b01138](https://doi.org/10.1021/acs.jctc.7b01138), read). All abstracts unless marked.

**DFT: one implementation.** Ringholm, Jonsson, Bast, Gao, Thorvaldsen, Ekström, Helgaker & Ruud 2014, 'Analytic cubic and
quartic force fields using density-functional theory', J. Chem. Phys. 140, 034103
([10.1063/1.4861003](https://doi.org/10.1063/1.4861003), abstract): by its own words the first analytic implementation at the
Kohn–Sham level, GGA and hybrid functionals, molecules up to benzene and aniline. It rests on the open-ended response theory
of Thorvaldsen et al. 2008 ([10.1063/1.2996351](https://doi.org/10.1063/1.2996351)), the recursive code of Ringholm, Jonsson
& Ruud 2014 ([10.1002/jcc.23533](https://doi.org/10.1002/jcc.23533)) and XCFun's exchange–correlation derivatives of any
order by automatic differentiation (Ekström et al. 2010, [10.1021/ct100117s](https://doi.org/10.1021/ct100117s)); it lives in
Dalton/LSDalton with OpenRSP. Analytic anharmonic IR and Raman spectra followed (Cornaton et al. 2016,
[10.1039/c5cp06657c](https://doi.org/10.1039/c5cp06657c), abstract). Searches for a newer analytic DFT implementation,
2020–2026, found none; OpenRSP's own paper list ends in 2020. Whether the code handles range-separated hybrids (our ωB97X)
was not established.

**Correlated methods: none by hand.** CFOUR has analytic CCSD(T) second derivatives (Gauss & Stanton 1997,
[10.1016/s0009-2614(97)88036-0](https://doi.org/10.1016/s0009-2614(97)88036-0)) and takes cubic and semi-diagonal quartic
constants from them by numerical differentiation (Breidung et al. 1999,
[10.1063/1.478258](https://doi.org/10.1063/1.478258); the CFOUR overview, Matthews et al. 2020,
[10.1063/5.0004837](https://doi.org/10.1063/5.0004837), read). The one analytic route is automatic differentiation: Quax
(Abbott, Abbott, Turney & Schaefer 2021, [10.1021/acs.jpclett.1c00607](https://doi.org/10.1021/acs.jpclett.1c00607),
abstract; HF, MP2, CCSD(T), up to about 100 basis functions, no DFT, by its README an experimental proof of concept).

**Every other package differences.** From the current manuals: Gaussian 16 ('numerical differentiation of analytic second
derivatives', two displacements per coordinate, step 0.025 Å; gaussian.com/freq), ORCA 6.1 (a Hessian at two displaced
geometries per degree of freedom), Q-Chem 7.0 (finite differences of energies, gradients and Hessians), CFOUR
(`ANH_DERIVATIVES`: analytic gradients or Hessians), pyVPT2 (finite differences through psi4), Molpro, NWChem and GAMESS
(energies on grids). Not documented or not found: TURBOMOLE, AMS, deMon2k, OpenMolcas.

**pyscf.** No issue, pull request or discussion in pyscf/pyscf (2.15.1), pyscf/properties or pyscf/gpu4pyscf proposes or
starts third nuclear derivatives, cubic force constants or VPT2 (searched 2 Jan 2027; the user forum was not searched). What
is there: exchange–correlation derivatives to fifth order (pyscf PR 1930, merged), the third xc derivative on the GPU
(gpu4pyscf PR 529, merged), and three open PRs of 30 Dec 2026 in pyscf/properties for the third-order xc term of the static
hyperpolarizability. PySCFAD (Zhang & Chan 2022, [10.1063/5.0118200](https://doi.org/10.1063/5.0118200); repository
fishjojo/pyscfad, v0.3.5) claims derivatives of any order, but its DFT tests stop at the Hessian, its libxc wrapper raises
for a derivative order above two, it holds everything in core, and no example or issue shows a third nuclear derivative.

## 2. What the theory says about cost

- **A cubic force field needs no new response equations.** The first-order response of the orbitals, which the Hessian
  already solves for, suffices for derivatives up to third order (Pulay 1983,
  [10.1063/1.445372](https://doi.org/10.1063/1.445372); the 2n+1 rule, King & Komornicki 1986,
  [10.1063/1.449924](https://doi.org/10.1063/1.449924)).
- **A quartic force field needs the second-order response** (Lehtola 2026,
  [10.1063/5.0358101](https://doi.org/10.1063/5.0358101), read).
- **For DFT the new terms from third order on come from the exchange–correlation part**, and a geometric derivative adds
  differentiated basis functions and derivatives of the grid weights (Lehtola 2026; the grid weights already matter for the
  Hessian: Johnson & Frisch 1993, [10.1016/0009-2614(93)e1238-c](https://doi.org/10.1016/0009-2614(93)e1238-c)). Lehtola
  counts 130,566 terms for one fourth-order meta-GGA contraction and generates them by program.
- The review by Bac et al. 2022 ([10.1021/acs.jpca.2c05459](https://doi.org/10.1021/acs.jpca.2c05459), read): most work uses
  finite differences; correlated anharmonic work stays below about 15 atoms.

*Our inference, in no paper:* an analytic cubic field would cost about what one Hessian costs in response equations, plus
third-derivative integrals and the third xc kernel. But VPT2 also needs the semi-diagonal quartic constants. With analytic
cubics alone those still come from differences along every mode, so the displaced calculations stay; only an analytic
quartic, with of the order of (3N)²/2 second-order response solves, removes them. The saving in time is therefore not
obvious, and:

**Nobody has published a measured timing of analytic against displaced-Hessian cubic and quartic force fields.** Not found
for OpenRSP (Ringholm 2014's full text was not reachable), not for CFOUR, not in 2022–2026.

## 3. What the displaced-Hessian route costs in accuracy

Boese, Klopper & Martin 2005, Mol. Phys. 103, 863
([10.1080/00268970512331339369](https://doi.org/10.1080/00268970512331339369), read): with finite differences of analytic
Hessians a (99,590) grid leaves errors of more than 8 cm⁻¹ on some fundamentals, and (140,974) is needed for 1 cm⁻¹ on
first-row molecules; the CPKS grid can be coarser. The step matters as much: on CH2NH a fixed step of 0.02 bohr gives errors
of 50 and 30 cm⁻¹ on two modes, and the best of five step schemes leaves 1 cm⁻¹ at most. They name analytic third
derivatives as the only fundamental remedy. Practice since: (200,974) grids in Chen, Luo & Li 2019
([10.1051/0004-6361/201936310](https://doi.org/10.1051/0004-6361/201936310), summary) and Esposito et al. 2024
([10.1021/acsearthspacechem.4c00160](https://doi.org/10.1021/acsearthspacechem.4c00160), summary); Mackie et al. 2018
([10.1039/C7CP06546A](https://doi.org/10.1039/C7CP06546A), read) report an unstable quartic force field for PAHs with
B97-1/TZ2P and a CH-stretch error cut from 30 to 3 cm⁻¹ by changing to B3LYP/N07D.

**This touches our own step.** aromir's anharmonic step runs at grid 75/302 (TASKS 53, level G), and our own S1 measured its
shift against a reference at 0.19 / 0.35 cm⁻¹; the CH out-of-plane family then failed at 8.4 cm⁻¹ (S3). Whether grid and step
carry part of that failure is not known and was not tested on those modes.

## 4. What is cheaper than either

- **Two levels: the harmonic part high, the cubic and quartic part cheap.** This is what aromir does. Garrett, Davis &
  Fortenberry 2024 ([10.1021/acs.jctc.3c01179](https://doi.org/10.1021/acs.jctc.3c01179), read): DFT cubic and quartic under
  a CCSD(T)-F12 harmonic part takes slightly more than a quarter of the full calculation's time. Yang, Mendolicchio, Barone &
  Bloino 2021 ([10.3389/fspas.2021.665232](https://doi.org/10.3389/fspas.2021.665232), summary): a double hybrid harmonic
  part with B3PW91 anharmonic constants, mean error 9 cm⁻¹. No benchmark of GFN-xTB or DFTB anharmonic constants under a DFT
  harmonic part was found.
- **A learned potential supplies the cubic and quartic constants.** Käser, Boittier, Upadhyay & Meuwly 2021
  ([10.1021/acs.jctc.1c00249](https://doi.org/10.1021/acs.jctc.1c00249), read): VPT2 on a neural-network potential reproduces
  direct VPT2 to a mean error of 0.95–2.71 cm⁻¹, and 0.1–1.1 cm⁻¹ after transfer learning to CCSD(T), on molecules up to
  acetamide. Kotaru et al. 2026 ([10.1021/acs.jpclett.6c01186](https://doi.org/10.1021/acs.jpclett.6c01186), read): the
  quartic force field of a 21-atom molecule, 32,509 cubic constants, from a fitted potential in under a minute on one core;
  their preprint ([10.26434/chemrxiv.15005796/v1](https://doi.org/10.26434/chemrxiv.15005796/v1), abstract) does VPT2 on a
  general-purpose learned potential up to 74 atoms. Lam, Abdul-Al & Allouche 2020
  ([10.1021/acs.jctc.9b00964](https://doi.org/10.1021/acs.jctc.9b00964), read): 21 cm⁻¹ — the potential decides.
- **For PAHs, learned molecular dynamics instead of VPT2.** Mai et al. 2025, MNRAS 541, 3073
  ([10.1093/mnras/staf1156](https://doi.org/10.1093/mnras/staf1156), summary): 1,704 PAHs; VPT2 at B3LYP scales as about
  N_C^4.1 on their 26 PAHs up to 32 carbon atoms; their spectra are worse than VPT2 on the CH out-of-plane bands.
- **Fewer modes.** Fusè et al. 2024 ([10.1016/j.saa.2024.123969](https://doi.org/10.1016/j.saa.2024.123969), abstract) and
  Barone, Lazzari & Mendolicchio 2026 ([10.1021/acs.jctc.5c02123](https://doi.org/10.1021/acs.jctc.5c02123), abstract):
  anharmonic treatment only for the modes of the spectral region, couplings to the rest from gradient differences. Numbers
  not read.
- **Symmetry** cuts the distinct displacements (Mitoli, Maul & Erba 2023,
  [10.1021/acs.cgd.3c00104](https://doi.org/10.1021/acs.cgd.3c00104), abstract; in CRYSTAL). Our own S1 found the ± saving to
  hold and the pair saving to fail.
- **Not found:** a paper that predicts a PAH's cubic and quartic constants or its anharmonic shift per mode by a network; a
  transfer of anharmonic constants between PAHs; local-mode VPT2 with a measured saving on a PAH.

Stated cost elsewhere: Käser 2021 gives MP2 VPT2 at about ten times a harmonic calculation (acetamide 298 CPU hours); Mulas,
Falvo, Cassam-Chenaï & Joblin 2018 ([10.1063/1.5050087](https://doi.org/10.1063/1.5050087), summary) computed coronene's
quartic force field at 6-31G* because TZ2P was too expensive.

## 5. What this means for us

1. **An analytic cubic and quartic derivative for DFT in pyscf is not a PR to start on now.** One group has done it, in
   2014, on top of a response code built for it; it is new theory in code, its time saving has been measured by nobody, and
   without the quartic part the displaced calculations stay. Its certain gain is accuracy: no step, no difference noise.
2. **The accuracy question is ours to test cheaply**: the grid and the step of our anharmonic step on the modes where it
   fails (CH out-of-plane), against Boese 2005's numbers. A day on the laptop, no new code.
3. **Automatic differentiation is the short road to an analytic answer** if one is wanted: a third derivative through
   PySCFAD on water and benzene, HF first, timed and compared with our displaced Hessians. It is untested upstream for DFT
   and held in core, so it is an experiment, not a plan.
4. **For the compute proposal of 20 January (TASKS 447) the learned route belongs beside the brute-force one.** Anharmonic
   labels by displaced Hessians are priced at about a hundred harmonic labels per molecule. The literature's cheaper road
   is a network that supplies the anharmonic constants, which nobody has yet shown for PAHs — the place where this project
   already stands for the harmonic part.

## Not read, not found

Ringholm 2014 and Cornaton 2016 beyond their abstracts (publisher blocked); Barone 2005
([10.1063/1.1824881](https://doi.org/10.1063/1.1824881)) and Barone, Biczysko & Bloino 2014
([10.1039/C3CP53413H](https://doi.org/10.1039/C3CP53413H)), whose own grid and step advice is therefore not quoted (these two
DOIs were looked up by the searching agent, not by the script); the current Dalton, MidasCpp and GAMESS manuals; the pyscf
user forum.
