# Pre-registration: the recipe for an open-shell anchor (radical cations)

Written 1 Dec 2026, 21:2x, before any Hessian of a cation anchor exists. TASKS 357 (this note), 98 (the runner), 358 (the test
of the MP2 step), 354 (which cations). **A proposal until the user has read it: nothing below is computed on an anchor before
that.** The read rule is `probes/open_shell_anchor_gate.py`; its lines are the `Lines` of that file and are repeated here.

## Question

The composite reference (CCSD(T)/cc-pVDZ Hessian by finite differences of analytic gradients, plus an MP2 basis step; decision
62) was made and tested on closed shells. A radical cation can go wrong in three ways a closed shell cannot. What must be shown,
per anchor and once for the method, before a cation's Hessian is a reference?

## What the literature says (a DOI per paper; read as abstracts unless stated)

Searched 1 Dec 2026 by an independent agent; every DOI confirmed on Crossref.

1. **No published <S²> line exists.** Coupled cluster removes most spin contamination: for doublets with UHF <S²> of 0.76 to 1.18,
   the CCSD wave function's <S²> is within 0.015 of 0.75 (Stanton 1994, [10.1063/1.468144](https://doi.org/10.1063/1.468144)).
   What breaks force constants is the *nearness of an orbital instability*, not the size of the contamination: NO and PO fail
   with less contamination than radicals that behave (Szalay, Vázquez, Simmons & Stanton 2004,
   [10.1063/1.1795153](https://doi.org/10.1063/1.1795153)); force constants become singular inside 'instability volcanoes',
   narrow for coupled cluster, widened by (T), very wide for perturbation theory (Crawford, Stanton, Allen & Schaefer 1997,
   [10.1063/1.474178](https://doi.org/10.1063/1.474178)).
2. **The reference matters, and neither UHF nor ROHF is safe by itself.** On 59 open-shell diatomics, UHF-CCSD(T) harmonic
   frequencies have an RMSD of 41 cm⁻¹ against 8.5 on κ-OOMP2 or Kohn–Sham orbitals, the worst being NO (+178), C₂⁻, N₂⁺, CO⁺,
   CN; ROHF-CCSD(T) did worst of all there through spatial symmetry breaking (Bertels, Lee & Head-Gordon 2021,
   [10.1021/acs.jctc.0c00746](https://doi.org/10.1021/acs.jctc.0c00746); preprint text read). Others find ROHF-, Brueckner- or
   KS-based CCSD(T) better than UHF-based for frequencies (Tentscher & Arey 2012,
   [10.1021/ct300194x](https://doi.org/10.1021/ct300194x); Beran, Gwaltney & Head-Gordon 2003,
   [10.1039/b304542k](https://doi.org/10.1039/b304542k)), and Brueckner orbitals fail on their own cases (Crawford & Stanton
   2000, [10.1063/1.481424](https://doi.org/10.1063/1.481424)). Byrd, Sherrill & Head-Gordon 2001
   ([10.1021/jp011132x](https://doi.org/10.1021/jp011132x)): on 33 radicals HF and MP2 are 'too erratic', CCSD is good.
3. **Perturbation theory is the weak link.** The relaxed UMP2 density contains the inverse orbital Hessian, so UMP2 forces are
   discontinuous where a solution becomes unstable (Kurlancheek & Head-Gordon 2009,
   [10.1080/00268970902835637](https://doi.org/10.1080/00268970902835637)); orbital-optimised MP2 removes those singularities
   from frequencies (Bozkaya & Sherrill 2013, [10.1063/1.4803662](https://doi.org/10.1063/1.4803662)) and has DF gradients in
   psi4's DFOCC for UHF and ROHF references (Bozkaya 2014, [10.1021/ct500634s](https://doi.org/10.1021/ct500634s)). Composite
   thermochemistry for radicals takes its basis-set extension with restricted MP2, not UMP2 (G3-RAD: Henry, Sullivan & Radom
   2003, [10.1063/1.1544731](https://doi.org/10.1063/1.1544731); ROCBS-QB3: Wood et al. 2006,
   [10.1063/1.2335438](https://doi.org/10.1063/1.2335438)). **Not found:** any test of a (large basis − small basis) MP2
   *Hessian* increment on open shells.
4. **PAH cations.** SCF and MP2 fail for naphthalene⁺ through symmetry breaking, DFT does not (Bauschlicher & Langhoff 1997,
   [10.1016/s1386-1425(97)00022-x](https://doi.org/10.1016/s1386-1425(97)00022-x), from a search summary of the abstract). No
   CCSD(T) force field of any PAH cation was found; the field uses B3LYP (Langhoff 1996,
   [10.1021/jp952074g](https://doi.org/10.1021/jp952074g)). No table of UHF <S²> for PAH cations was found. Jahn–Teller cases
   are treated with vibronic Hamiltonians, and a harmonic Hessian at one minimum is qualitative there: benzene⁺ (Applegate &
   Miller 2002, [10.1063/1.1520531](https://doi.org/10.1063/1.1520531)), coronene⁺ (Kato et al. 1999,
   [10.1063/1.478100](https://doi.org/10.1063/1.478100)), triphenylene⁺ (Keszthelyi et al. 2000,
   [10.1021/jp000672b](https://doi.org/10.1021/jp000672b)), corannulene⁺ (Galué et al. 2011,
   [10.1063/1.3540661](https://doi.org/10.1063/1.3540661)).

## What our software can do (read 1 Dec 2026)

- pyscf's analytic UCCSD(T) gradient needs canonical UHF orbitals: `grad/uccsd.py::grad_elec` raises for a Fock matrix that is
  not diagonal ('does not support NHF'). So **an ROHF-, Kohn–Sham- or Brueckner-orbital CCSD(T) gradient does not exist in
  pyscf**; only their energies do (UCCSD on ROHF orbitals, semicanonical since pull request 3651).
- On pyscf's master (our build: 307b0c86b + the DF-MP2 gradient) the blocked open-shell (T) code runs by itself when the whole
  arrays do not fit. Measured there, 6-31G, through `probes/open_shell_cc.py` (`tests/test_open_shell_cc.py`, slow):

  | molecule | analytic dE/dz(O) | finite differences of the energy | difference | UHF <S²> | lowest orbital-Hessian eigenvalue |
  |---|---|---|---|---|---|
  | water⁺ | −0.03479337 | −0.03479337 (Richardson, 1e-3 and 2e-3) | below 1e-8 | 0.7553 | 0.1473 |
  | NO | −0.08998403 | −0.08998389 (Richardson, 1e-3 and 2e-3) | 1.4e-7 | 0.8646 | 0.0000 |
  | triplet water | −0.14823370 | −0.14823369 (Richardson) | 1e-8 | 2.0038 | 0.1201 |

  The blocked route equals the whole-array route on water⁺ to 1e-12 Eh/bohr or better (5e-14 to 3e-13 over runs). NO was
  1.5e-5 off on pyscf 2.14.0; NO's raw central difference at 1e-3 bohr is 1.1e-6 off through its h² term, hence the two
  steps. NO's eigenvalue of zero is its degenerate Π state — the case Szalay et al. name — and the diagnostic sees it.
- pyscf's orbital-response (CPHF) solve warns when its Krylov solver stops above the 1e-9 it asks, and does so on all three
  molecules (water⁺ 5.0e-9, triplet water 1.2e-8, NO 1.2e-7); its UCCSD gradient drops the solver's flag. `open_shell_cc`
  measures the residual itself with one more application of the operator (equal to pyscf's warned numbers) and keeps it per
  point (rule R4).
- The second route on water⁺/cc-pVDZ (1 Dec, 23:07; three modes, so the rule stays UNCHECKED): from UHF energies 1415.67,
  4030.55, 4082.22 cm⁻¹ against the Hessian's 1415.61, 4030.48, 4082.15 (the difference formula is good to 0.07 cm⁻¹);
  from ROHF energies 1415.63, 4030.50, 4082.20 — ROHF − UHF −0.04, −0.04, −0.02 cm⁻¹ for a doublet with an <S²> excess
  of 0.006. A first run of this script gave +0.86 cm⁻¹ on the third mode: an artefact — the (T) correction needs
  semicanonical orbitals, pyscf rotates ROHF orbitals to them only when `kernel()` is handed no integrals, and the script
  had handed it some (6e-7 Eh in the energy). An independent review found it; the script now builds the integrals after
  the amplitudes, refuses a Fock matrix that is not block-diagonal, and a test pins its energy to pyscf's plain call.
- The whole route on water⁺/cc-pVDZ through the runner on that build (1 Dec, 21:36): gate 1 passes on both paths (UHF gradient
  against finite differences 1.2e-7), 18 gradients, Hessian VALID, energy route 3.4e-6 Eh/bohr, and the record read as
  INCOMPLETE — R3 without a line, S1 not run — with every other rule passing.

## The recipe proposed

**Reference: UHF-CCSD(T)**, frozen core by the closed-shell rule, the run's thresholds unchanged (SCF 1e-11, CC 1e-9, (T) lambda
1e-8, explicit), at the cation's own DFT minimum. It is the only reference with an analytic gradient; what it risks is guarded
per anchor by the rules below, and a guard that fails means *not an anchor*, never a warning.

| rule | what is read | line | basis of the line |
|---|---|---|---|
| at the point | SCF converged, UHF internally stable (at most 3 re-starts along the instability), UCCSD and (T) lambda converged; no point-group symmetry in the calculation (it would hide a symmetry-breaking instability) and none in the differencing: every coordinate is displaced, the runner refuses `--symmetry` for an open shell (a UHF that breaks the symmetry makes equivalent displacements inequivalent, and a reconstruction would impose the symmetry on the Hessian) | all true | a refusal in the runner (`open_shell_cc`): the run stops, so a record holds only points that passed |
| R2 | UHF <S²> − S(S+1) at the reference | ≤ 0.10 | a screen, not a physical line (finding 1): benzene⁺ is at 0.075 (30 Sep), NO at 0.115 |
| R3 | lowest eigenvalue of the UHF orbital Hessian, over all points | **not registered** | finding 1; no number in the literature — set by amendment after the pilot (below); until then no record is ACCEPTED. Any positive line refuses every linear Π radical (NO: 0.0000), which is intended |
| R4 | the true residual of the orbital-response solve inside each gradient, over all points | ≤ 1e-6 | pyscf asks 1e-9 and only warns when its solver stops above it; measured 5.0e-9 (water⁺), 1.2e-8 (triplet water), 1.2e-7 (NO), with gradients right to 1.4e-7 or better; also a refusal at the point |
| D1 | \|<S²>(displaced) − <S²>(reference)\| | ≤ 0.01 | a jump is another UHF solution |
| D2 | the runner's energy route: max \|g0_k − (E(+h) − E(−h))/2h\| over every planned coordinate | ≤ 2e-5 Eh/bohr | the runner's existing `ENERGY_GRAD_LIMIT`; a point on another solution breaks it |
| H1 | the runner's own verdict on the assembled Hessian (`e8_hessian_checks`: asymmetry, translational sum rule, null space, imaginary modes, energy route to H_kk) | VALID | the closed-shell anchors' checks, unchanged |
| S1 | second route (`probes/open_shell_second_route.py`): CCSD(T) *energies* on ROHF orbitals at the reference and at ± a step along at least 6 distinct normal modes of the anchor's Hessian — fixed by a rule: evenly spaced through the modes in order of frequency, the lowest and the highest included; the step gives each mode 3e-5 Eh — turned into a frequency by the second difference (no atom moved further than 0.05 bohr), against the same from UHF energies at the same points (like with like). The script refuses when its UHF energy at the reference is not the Hessian file's (1e-7 Eh: another solution) or when a frequency from UHF energies is not the Hessian's within this line | ≤ 2.0 cm⁻¹ | the product's target; fewer than 6 modes is UNCHECKED. A diagonal check only |

The record states how many displaced pairs the run planned; R3, R4, D1 and D2 are UNCHECKED until all of them are in it (a
refusal already seen is not hidden by that).

The runner ends an open-shell run with exit code 7 at a refused point, and — after the Hessian's own verdict — with exit code
8 when the record cannot be built from the run folder or the rule refuses the anchor (its Hessian is then kept as
`hessian_ccsd_t_REFUSED.npz`, never under the name an anchor has); a sound run ends with 0 and a record
that reads INCOMPLETE until S1 is run and R3 has its line. The anchor registry takes a cation's anchor as an entry but does
not let it be *carried* yet (TASKS 363).

Verdicts: REFUSED on any refusal; INCOMPLETE while a rule is unchecked; ACCEPTED otherwise. A record the rule cannot read
(a missing or non-finite number) raises instead of judging.

**Left out up front:** cations whose neutral's point group has degenerate species (benzene⁺, triphenylene⁺, coronene⁺,
corannulene⁺ and their like, and linear molecules) — Jahn–Teller cases when the highest orbital is one of them, where a
harmonic Hessian at one minimum is not a reference. The screen (`probes/cation_anchor_selection.py`) reads the neutral's
computed geometry: an operation of order three or more, or linearity. It is wider than needed (a group with degenerate
species does not make the highest orbital degenerate) and it does not see a near-degeneracy without symmetry — R3 is the
guard for that. Benzene⁺ stays a *software* test molecule only.

**The MP2 basis step is not settled by this note.** By finding 3, UMP2 is the part most likely to fail. TASKS 358 measures, on one
small ring cation without a Jahn–Teller case and with a direct CCSD(T)/cc-pVTZ Hessian as the counterpart: the step by UMP2
(psi4 DFOCC), by DF-OMP2 (psi4 DFOCC, UHF and ROHF references), in cm⁻¹ per family. Lines for 358, proposed: a step is
**USABLE** when its composite is within 2.0 cm⁻¹ (mean absolute, every family) and 5.0 cm⁻¹ (worst mode) of the direct TZ
Hessian; **REFUSED** above 5.0 mean in any family; between is read with the families named. **Consequence for the software
work:** the open-shell DF-MP2 gradient for pyscf (TASKS 356) is built only if UMP2 is USABLE; if only OMP2 is, the step stays
in psi4 and 356 becomes a different task (an OMP2 gradient).

## Before any anchor: the pilot (needs the user's word; small)

1. UHF/cc-pVDZ at the DFT minimum for the candidate cations of TASKS 354 (a UHF with its stability analysis: minutes each): the
   table of <S²> and the lowest orbital-Hessian eigenvalue that the literature does not have. It sets R3's line by amendment and
   may move R2's.
2. One small ring cation through the whole recipe, S1 on all its modes: what UHF costs against ROHF, in cm⁻¹.

## What follows for the price and for the machines

- An open-shell anchor is 6·N gradients; the symmetry saving of the closed-shell anchors is not available to it.
- The runner's gate-1 stamp covers `open_shell_cc.py` (it computes the gradient) and not the read rule's file, so an
  amended line does not put the closed-shell lanes' stamps out of date; this change itself does, once, on every machine.
- The anchor servers' deploy list carries the two new files (`bootstrap_anchors_cpx62.sh`); a pyscf release without the
  blocked (T) code (2.15.1 and older) refuses an open shell at its reference point, exit code 7.

## What this registration does not show

- That 0.10 and 0.01 are the right lines: R2 is a screen by intent; R3 has none yet.
- That the ROHF solution of the second route is the right state: it is taken as it converges, without a stability analysis.
- That ROHF-CCSD(T) is the better of the two when S1 disagrees (finding 2 says it need not be). A disagreement means *not an
  anchor until understood*, not that UHF is wrong.
- That each displaced point is on the reference's solution by construction: a point starts its UHF from pyscf's own guess,
  not from the reference's density; D1 and D2 are what would see another solution.
- Stability beyond UHF → UHF (not UHF → GHF, not real → complex); pyscf's eigenvalue is converged to 1e-4 Eh.
- Whether a cation anchor's intensities are right: the route is there — the relaxed UCCSD(T) dipole at every point, from the
  gradient's own density (against the finite-field derivative of the energy: water⁺ 1.9e-8, triplet water 1.4e-8 a.u.; on
  water⁺/cc-pVDZ the polar tensor's sum over atoms equals the charge to 1.8e-6 e) — but no rule of this note reads it, and for
  an ion the dipole itself depends on the origin (its derivatives do not). TASKS 360.

## The read script on synthetic records

`tests/test_open_shell_anchor_gate.py` (1 Dec, after an independent review that found a fractional count of imaginary modes
and a record with one displaced pair accepted): every rule's switch and both sides of every line; a triplet; records with
missing pairs, a short energy route or too few S1 modes (UNCHECKED, INCOMPLETE, and a refusal still seen); no record ACCEPTED
while R3 has no line, through the command line too; malformed records raising — a wrong type, a non-integer count, a
duplicate label or mode, an unknown or misspelt entry, an <S²> below the exact value; the lines themselves checked when
built; and the record built from a run folder's point lines.
