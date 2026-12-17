# Software changes made in this project — ledger for possible upstream contributions

*Started 2026-09-12 on the user's request: a list of every change we make to third-party software, of every piece of our own code that fills a gap
upstream, and of the findings worth reporting, so that we can decide which to offer as pull requests. One register line per change with a reviewed
status, and one section per line with the full record. Pull requests are submitted only on the user's word; the status column says where each item
stands. Earlier versions of this text are in the git history.*

## Register

One line per change; the numbered section below the register carries every original cell. Status words: **done** = complete, no action required; **pr-open** = submitted upstream, waiting for the maintainers; **waiting-upstream** = nothing to do until an upstream release, then a small action; **pr-candidate** = a pull request or report could be drafted, waits for the user's word; **planned** = decided, not started. Groups: A patch to third-party code · B own layer · C finding · D Lean 4 / Mathlib. (Reshaped 3 October 2026 by `tools/reshape_software_ledger.py`; every original cell is in the sections, verbatim.)

| # | date | group | software | title | status |
|---|---|---|---|---|---|
| 1 | 2026-09-10 | A | pyscf-forge 1.1.1 (`pyscf/lno/lnoccsd.py`), against pyscf 2.14.0 | the call into pyscf's DF vvvv routine updated to pyscf 2.14's seven-argument signature | done |
| 2 | 2026-09-12 | A | pyscf-forge 1.1.1 (`pyscf/lno/lnoccsd.py::_cp`) | np.array(a, copy=False, order='C') → np.asarray(a, order='C') | done |
| 3 | 2026-09-12 | B | pyscf-forge LNO-CCSD(T) | CheckpointedLNOCCSD_T | pr-candidate |
| 4 | 2026-09-10/12 | B | (shell) | probes/launch_detached.sh | done |
| 5 | 2026-09-09/10 | B | pyscf-forge LNO (semantics, not code) | frozen-space arms A/B/C and the composite energy in m1_frozen_spaces.py (holding LNO spa… | done |
| 6 | 2026-09-10 | C | PAHdb theoretical library v4.00 as served | the served XML carries the v3.00 scale factors (0.9794/0.9691/0.9597), not the three the… | pr-candidate |
| 7 | 2026-09-12 | C | Hessian QM9 (Williams et al. 2025) | fetch script's expected size was the whole figshare record, not the archive (6,281,831,4… | done |
| 8 | 2026-09-12 | D | Mathlib `v4.34.0-rc2` | exists_proper_on_finset + colorable_maxDegree_succ | pr-candidate |
| 9 | 2026-09-13 | A | PySCFAD 0.3.3 (PyPI 2026-06-29; jax ≥ 0.9.1 < 0.11, pyscfadlib ≥ 0.3.3… | pinned as the engine of milestone M2a (the gradient-to-energy cost ratio g), installed 2… | done |
| 10 | 2026-09-14 | C | pyVPT2 0.1.2 (conda-forge `pyhd8ed1ab_0`, tag 2024-09-10; BSD-3-Clause… | installed in its own environment | pr-candidate |
| 11 | 2026-09-14 | C | pyVPT2 0.1.2 → port to qcelemental 0.51 / pydantic 2 / psi4 1.11 (**co… | inventory of the 2,317-line package | pr-candidate |
| 12 | 2026-09-15 | C | pyscf-forge 1.1.1 `pyscf/lno/test/test_ulnoccsd.py` (the shipped unit … | the shipped test fails on this pyscf | done |
| 13 | 2026-09-15 | B | pyscf-forge 1.1.1 `pyscf/lno/ulnoccsd_t_slow.py` (NumPy/einsum (T) ref… | an unrestricted (T) kernel of the compiled kind for the LNO fragment partition, modelled… | planned |
| 14 | 2026-09-16 | B | pyVPT2 0.1.2 (`pyvpt2/task_base.py`, `AtomicComputer.compute`) | a checkpoint layer (probes/vpt2_checkpoint.py, ≈ 60 lines | pr-candidate |
| 15 | 2026-09-21/22 | B | own package `dpir` (tier 2 of `QUALITY_POLICY.md`) | src/dpir/qff.py (two-route QFF, degenerate-subspace alignment, fixed mode conventions, V… | done |
| 16 | 2026-09-22 | B | own tools | tools/modules_fresh_check.sh (fresh venv + pip install -r requirements.txt + notebook ex… | done |
| 17 | 2026-09-22 | B | own probes around the R0 deck | r0_diagonal_reading.py --harm/--exp (Goodman 1991 / Miani 2000 references from probes/da… | done |
| 18 | 2026-09-23 | B | own scripts of the E6/E7 day (module 05) | m05/e6_learning_curve.py (pre-registered curve, M1–M5, two hold-outs, --exclude-imaginar… | done |
| 19 | 2026-09-23 | B | corpus second route and guards | corpus/analytic_hessians.py (pyscf analytic Hessians beside the psi4 FD files), the sort… | done |
| 20 | 2026-09-30 | B | pyscf 2.14.0 `cc/uccsd_t_rdm.py::_gamma2_intermediates` (UCCSD(T) grad… | install_uccsd_t_dvvvv_fix() in probes/e8_cc_hessian_fd.py | waiting-upstream |
| 21 | 2026-09-29/30 | B | pyscf 2.14.0 `cc/ccsd_t_rdm.py` (T) densities and `cc/ccsd_t_lambda.py… | C kernels t_density_intermediates and t_lambda_intermediates (probes/t_density_kernel/),… | waiting-upstream |
| 22 | 2026-09-30 → 10-03 | A | upstream state of rows 1–2, 20, 21 | rows 1–2 merged upstream as pyscf-forge PR #212 (30 Sep, approved) | waiting-upstream |
| 23 | 2026-10-01 | B | own (module 05 trainer) | m05/rungC_targets.py | done |
| 24 | 2026-10-02 | B | own (E8 probe) | two-route-check {inline,separate,only} | done |
| 25 | 2026-10-02 | B | own (module 05) | m05/rungC_cc_transfer.py (leave-one-anchor-out transfer to CCSD(T) | done |
| 26 | 2026-10-02 | B | own (intensities) | probes/dipole_derivs_fd.py (APT by FD of analytic SCF dipoles, sum rule + two steps | done |
| 27 | 2026-10-03 | B | pyscf 2.14.0 `grad/ccsd.py::grad_elec` (semantics, no upstream file to… | gradient_with_dipole in the E8 probe and probes/cc_dipole_capture.py | waiting-upstream |
| 28 | 2026-10-03 | B | own (design input) | probes/cc_lambda_profile.py (cProfile of solve_lambda | done |
| 29 | 2026-10-02 | C | pyscf-properties 0.1.0 (`pyscf.prop`) | no infrared module in the installed release (magnetizability, nmr, nsr, polarizability, … | done |
| 30 | 2026-10-03 | C | pyscf 2.14.0 `pyscf/lib/CMakeLists.txt` (and forge's copy of the patte… | the pyscf lookup python3 -c "import pyscf | done |
| 31 | 2026-09-29/30 | B | pyscf 2.14.0 `grad/ccsd_t.py`, `grad/uccsd_t.py` (`Gradients.kernel` w… | our E8 probe solves the (T) lambda explicitly (ccsd_t_lambda.kernel) before calling the … | waiting-upstream |
| 32 | 2026-09-30 | B | optking (psi4's optimiser) `linear-bend` cycle handling | our corpus runner optimises molecules with a triple bond in Cartesian coordinates (RETRY… | done |
| 33 | 2026-09-21 → 09-30 | C | pyVPT2 (`philipmnel/pyvpt2`, `quartic.py`) | the two finite-difference routes to the semi-diagonal quartic constants disagree on psi4 FD Hessians | done |
| 34 | 2026-10-03 | C | pyscf (`cc/test/test_uccsdt_highm.py::test_zero_beta_electrons`, Windows CI) | the test fails intermittently on pyscf's Windows wheel job with a NaN in the first DIIS matrix; not reproducible outside that build | done |
| 36 | 2026-10-04 | C | pyscf (`grad/mp2.py::grad_elec`) | the MP2 gradient's AO block size can fall below a shell's size → empty block, ValueError | done |
| 35 | 2026-10-04 | C | pyscf (`cc/ccsd_t_rdm.py::_gamma2_outcore`, used by `grad/ccsd_t.py`) | the CCSD(T) gradient's 'outcore' two-particle density is an alias of the in-core one: a dense nvir⁴ dvvvv copied three times (28 GB each for benzene/cc-pVTZ) — our fast path now takes the CCSD part from `ccsd_rdm._gamma2_outcore`; PR candidate | waiting-upstream (merged 15 Nov 2026; not in a release yet) |
| 37 | 2026-10-09 | A | optking 0.5.0 as installed (`v3d.py`, `addIntcos.py`) | the #116 fix applied to the installs made after 30 Sep (pool 3 CPX62, laptop qc env); bootstraps apply it | waiting-upstream |
| 38 | 2026-10-09 | C | pyscf (`grad/ccsd_t.py` + #3477; issue #1272) | CO/cc-pVTZ relaxed CCSD(T) dipole: dip_moment() = finite field = 0.17029 D; Molpro's 0.2135 D is not that energy's field derivative | done |
| 39 | 2026-10-09 | C | optking docs (`devtools/conda-envs/docs.yaml`, Read the Docs) | the docs build fails importing qcelemental under the current pydantic (master's last build 1 June) | done |
| 40 | 2026-10-11 | C | pyscf-properties master 4eee5a43 (`prop/infrared/rhf.py`, `uhf.py`: `proc_hessian_`) | an explicit mo_energy, mo_coeff, mo_occ or h1ao_grad raises ValueError (`x if x else default` on an array) | pr-open |
| 41 | 2026-10-11 | C | pyscf-properties master 4eee5a43 (`prop/infrared/test/test_ir_inten.py`) | a reference-free check of the four infrared classes: analytic APT against finite differences of the dipole (UKS test 'a little bit loose') | pr-open |
| 42 | 2026-10-11 | C | pyscf-properties 0.1.0 on PyPI | the published release has no infrared module; master has had it since June 2022 (row 29) — an issue asking for a release | done |
| 43 | 2026-10-11 | C | pyscf master (`hessian/thermo.py::harmonic_analysis`) | the Hessian goes to `numpy.linalg.eigh` unsymmetrised; eigh reads one triangle, so an asymmetric analytic Hessian (UKS: 6.2e-5) shifts modes and heights | waiting-upstream |
| 44 | 2026-10-12 | C | pyscf 2.14.0 (`lib/linalg_helper.py::krylov`, via `scf/cphf.py solve_withs1` and the Hessian's `solve_mo1`) | the Krylov solver stops 7e-5 off its own system for DFT CPHF, whatever tol/max_cycle, without a warning; dipole derivatives from that solution are off by 1e-4 (benzene), the Hessian is insensitive; our #3508, upstream's #3384 solves it too (#3508 closed for it; #3384 approved 1 Nov, not merged) | waiting-upstream |
| 45 | 2026-10-13 | C | pyVPT2 main 2eae571 (`FD: HESSIAN`, `assemble_quartic_from_hessians`, `check_cubic` / `check_quartic`) | the consistency checks compare routes that were averaged before the check, so they always pass; one route per element, then the same symmetrisation — philipmnel/pyvpt2#59. *Status note (22 Oct 07:1x):* **merged 19 Oct 2026 07:48 UTC by philipmnel**; not in a release yet (latest v0.1.2, Sep 2024) — our runs use main | waiting-upstream |
| 46 | 2026-10-13 | C | pyscf 2.14.0 `dft/gen_grid.py` (`Grids.symmetry`, `get_partition`) | the molecular DFT grid is not invariant under the molecule's point group (one lab-frame Lebedev orientation for every atom); `Grids.symmetry` is documented 'whether to symmetrize mesh grids (TODO)' — a symmetry-adapted orientation per atom orbit would fill it | pr-candidate |
| 47 | 2026-10-14 | B | pyscf-properties master (`prop/infrared`: RHF/UHF/RKS/UKS only) | a CCSD(T) atomic polar tensor by finite field — central differences of the CCSD(T) gradient in ±F along x, y, z, with the field's core-Hamiltonian derivative in the gradient; our `probes/cc_apt_field.py` + `apt_field_route.field_hcore_generator` + `cc_dipole_capture` | pr-candidate |
| 48 | 2026-10-18 | C | pyVPT2 main 2eae571 (`fermi_solver.py`: `fermi_solver`, `Polyad.solve`) | GVPT2 on S2's molecules: an interaction that connects two polyads is added to both and never merged (7 of 14 molecules), and the eigenvalue-to-state map (argmax per eigenvector) raises KeyError when two eigenvectors peak on one state; merge the polyads, assign one-to-one by largest remaining overlap — issue philipmnel/pyvpt2#60, PR philipmnel/pyvpt2#61 (branch `polyad-assignment-and-merge`, eb353ab; our S2 GVPT2 labels run on it, solver sha256 recorded). **Merged 19 Oct 2026 07:38 UTC by philipmnel ('Fix looks good to me. Thanks!'), no change requested; upstream main 1ccd185; #60 closed; not in a release yet (latest v0.1.2, Sep 2024)** | waiting-upstream |
| 49 | 2026-10-18 | C | dxtb 0.4.0 / main 2070660 (`setup.cfg` exact pins tad-mctc==0.7.0, tad-dftd3==0.6.0, tad-dftd4==0.8.0, tad-multicharge==0.5.0) | the pins hold numpy < 2 (tad-mctc 0.7.0 requires it), so dxtb cannot share an environment with numpy 2 (our laptop Python: numpy 2.5, Python 3.14). The newer tad set agrees on tad-mctc 0.8.0 (no numpy pin): tad-dftd3 0.7.0, tad-multicharge 0.6.0, tad-dftd4 `main` (unreleased; PyPI 0.8.0 still pins tad-mctc 0.7.0). Trial env `dxtb-np2` (WSL, numpy 2.5.4, torch 2.14.1): one API break — tad-dftd3 0.7.0's `atomic_c6` takes no `chunk_size` (dxtb `classicals/dispersion/d3.py`); with that line changed, test_classical 441 passed, test_coulomb 210 passed, test_singlepoint 262 passed (one file over the 140 s window, no failure); the other test groups not run yet. PR = the four pins + the d3.py line, after a tad-dftd4 release on tad-mctc 0.8.0 (issue there first) | pr-candidate |
| 50 | 2026-10-18 | C | dxtb 0.4.0 / main 2070660 (`calculators/types/decorators.py`, `requires_positions_grad`) | a new positions tensor with equal values (after `energy()`, or a second `forces()`) reused the classical, interaction and integral caches built for another tensor or without a graph, so autograd forces missed their terms (water GFN2 z(O) +0.0755 against −0.0030, GFN1 too); clear those caches when the tensor changes — issue grimme-lab/dxtb#277, PR grimme-lab/dxtb#278 (fork thebreadishard/dxtb, branch `reset-caches-new-positions`, 3cda67e; regression test 6 cases fail on main, pass on the branch; 141 other tests pass). Our S2 xtb path never depended on it (a fresh calculator per quantity). **Merged 23 Oct 2026 18:12 by marvinfriede**, who closed #277 with it; his question of 18 Oct 17:50 ('Thanks! Can this be merged?') went unanswered for five days (TASKS 105); the only other commit is pre-commit.ci's formatting (`upstream_check.py backport`: nothing to take over) | waiting-upstream |
| 51 | 2026-10-19 | C | pyscf 2.14.0 / master 3d8a52be8 (`hessian/rhf.py`, `hessian/uhf.py`: `solve_mo1`, `gen_hop`) | the logger `solve_mo1` receives (and gen_hop's own) is not passed to `cphf.solve` / `ucphf.solve`, so the CPHF (Krylov) iterations of an analytic Hessian are never logged at any verbosity — the long silent stretch of our large Hessians (found switching on pyscf's own log, `probes/library_log.py`, TASKS 79); pass `verbose=log` — issue pyscf/pyscf#3530, PR pyscf/pyscf#3531 (fork thebreadishard/pyscf, branch `hessian-cphf-logger`, 3342c336c; two new tests fail on master and pass on the branch; test_rhf.py and test_uhf.py 12 passed). Until released our CPHF stretches stay silent; liveness from CPU time. **Corrected 19 Oct 11:5x:** 'never logged' holds for the Krylov residual lines only; on a real TZ Hessian (acenaphthylene) a 'vj and vk' timer appears once per CPHF iteration at level 5, so the stretch has a heartbeat but no convergence measure — the issue's second paragraph was edited to say so (the user's word). *Status note (22 Oct 07:1x):* **pyscf/pyscf#3531 approved and merged into master by sunqm, 22 Oct 00:34 UTC** (merge 143946e35); issue #3530 closed with it. Left: when a pyscf release carries it (our pin 2.14.0), the CPHF iterations of our analytic Hessians log their residuals at level 5 — then move the pin (the release watch in state.sh) and the corrected note above becomes history | waiting-upstream |
| 52 | 2026-10-23 | C | pyscf 2.14.0 / master 143946e35 (`cc/uccsd_t_lambda.py`, `cc/uccsd_t_rdm.py`, `cc/uccsd_rdm.py`) | the open-shell CCSD(T) gradient forms whole tensors: the (T) lambda and both (T) densities build o³v³ `ijkabc` arrays for four spin cases, and the UCCSD γ2 builds whole v⁴ blocks (the UHF `_gamma2_outcore` only calls the in-core function), so benzene⁺/cc-pVDZ (≈ 22 GB per array) is the largest cation it can run and acenaphthylene⁺ would need ≈ 830 GB per array; fix designed — fused blocked C kernels per spin case on the RHF kernels' pattern plus an out-of-core γ2 (`GoalGathering/notes/Design_Note_2026-10-23_UHF_CCSD_T_Gradient_Memory.md`; TASKS 98) | waiting-upstream (#3547 merged 15 Nov 2026 and #3548 merged 19 Nov 2026; neither in a release yet, TASKS 233) |
| 53 | 2026-11-01 | C | geomeTRIC 1.1.1 (`internal.py`, `PrimitiveInternalCoordinates.makePrimitives`); psi4's optking 0.5.0 (`addIntcos.py`) for comparison | at a planar three-neighbour centre geomeTRIC drops the angle of the two lowest-numbered neighbours for an out-of-plane coordinate, so the primitive set follows the atom numbers; optking keeps every bend | done |
| 54 | 2026-11-01 | C | uutils coreutils 0.8.0 `mkdir` (WSL Ubuntu 26.04) | two concurrent `mkdir` calls on one new path can both exit 0, so a `mkdir` lock admits two holders; bash's noclobber create is exclusive; fixed upstream in 0.11.0 (#13970), Ubuntu's backport is Launchpad #2171333 | done |
| 55 | 2026-11-04 | B | Psience 1.6.1 (McCoy group, MIT; VPT2 in Z-matrix internal coordinates) fed from our stored force fields; none of the packages we already use has it (pyscf/pyscf-forge: no VPT2; pyVPT2 0.1.2: rectilinear only) | VPT2 in curvilinear internal coordinates from a stored semi-numerical quartic force field — the methyl rotor report's option 1 (TASKS 173) | done |
| 56 | 2026-11-12 | C | pyscf 2.14.0 / 2.15.0 (`hessian/rks.py`, `hessian/uks.py`, `df/hessian/rks.py`, `uks.py`) | the CPU DFT Hessian has no XC grid-weight derivative (pyscf#3437; #3502 only refuses the flag); on our labels a rigid translation gets ±7–24 cm⁻¹ | pr-candidate |
| 57 | 2026-11-12 | A+C | pyscf 2.15.0 `grad/rks.py` (`get_vxc_full_response`, `grids_response_becke`); ours `corpus/grid_response_blocked.py` | the grid-response gradient evaluates each atom's whole grid at once and ignores max_memory; OOM above 12 GB at (150, 974) on 38 atoms; our blocked version equals pyscf's to 1e-10 | in use; pr-candidate |
| 58 | 2026-11-14 | C | pyscf 2.14.0 (`soscf/newton_ah.py`: `mf.newton()`, `SecondOrderSCF.kernel`) | the second-order solver inherits the caller's `conv_tol_grad` and spends its whole budget above its own stall floor | pr-candidate |
| 59 | 2026-11-17 | C | pyscf 2.15.1 source distribution (`pyscf/lib/libxcfun.patch`) | the sdist lacks the libxcfun patch file, so every build from it fails | pr-candidate |
| 60 | 2026-11-26 | B | pyscf master (`pyscf/df/grad/mp2.py`, new) | analytic nuclear gradients for restricted DF-MP2, with the relaxed density and dipole | pr-open (approved 16 Dec) |
| 61 | 2026-11-26 | C | Basis Set Exchange (`ano-pVTZ` for H, C, N) | the file served as ano-pVTZ holds the double-zeta set | pr-candidate |
| 62 | 2026-11-26 | C | pyscf 2.14.0 (`gto.M(basis=<file path>)`) | a basis file given by its path is used for an element it does not hold, without an error | pr-candidate |
| 63 | 2026-11-27 | C | pyscf master (`df/grad/rhf.py::get_jk`) | the DF-RHF gradient crashes for `only_dfj` with `auxbasis_response = False` | pr-candidate |
| 64 | 2026-11-27 | A+C | pyscf master (`mp/mp2.py::MP2_Scanner.__call__`) | the DF-MP2 scanner kept the first geometry's orbital energies | done |
| 65 | 2026-11-27 | A+C | pyscf master (`lib/linalg_helper.py::krylov`, via `scf/cphf.py`, `ucphf.py`) | `cphf.solve` ends above its default tolerance: the restart of #3384 is stopped by `lindep` when the residual is small | pr-open |
| 66 | 2026-12-01 | C | pyscf master 307b0c86b (`grad/uccsd.py`, `ucphf.solve(...)[0]`) | the UCCSD gradient drops its orbital-response solver's convergence | pr-candidate |
| 67 | 2026-12-01 | B | own layer on pyscf master (`probes/open_shell_cc.py`, `probes/open_shell_second_route.py`) | an open-shell UHF-CCSD(T) anchor point with refusals, a measured CPHF residual and a relaxed dipole; ROHF energies as the second route | done |
| 68 | 2026-12-01 | B | pyscf (`grad/` UHF DF-MP2, missing) | an open-shell (UHF) variant of our DF-MP2 gradient | planned |
| 69 | 2026-12-01 | B | own C kernels for pyscf's blocked open-shell (T) (`cc/uccsd_t_blocked.py`) | the open-shell (T) lambda and densities in C | planned |
| 70 | 2026-12-01 | A | own C pass `probes/t_density_kernel/t_density_fast.py` | the CCSD(T) gradient step holds far more memory than the limit it is given | planned |
| 71 | 2026-12-02 | B | pyscf (`grad/uccsd.py` refuses non-canonical orbitals) | an analytic ROHF-CCSD(T) gradient (the gap row 67 works around) | planned |
| 72 | 2026-12-02 | A+C | pyscf master (`qmmm/itrf.py`, `df/df_jk.py`) | QM/MM point charges added before `density_fit()` are dropped from the nuclear gradient | pr-open |
| 73 | 2026-12-02 | C | pyscf master (`qmmm/itrf.py`, `qmmm/pbc/itrf.py`, `hessian/`) | further QM/MM faults: newton ignores the charges, to_ks/to_hf drop them, the Hessian lacks them, three routes still lose the gradient | pr-candidate |
| 74 | 2026-12-02 | C | pyscf master (`cc/dfccsd.py`) | `cc.CCSD(mf.density_fit()).Gradients()` gives the conventional CCSD gradient until `pyscf.df.grad.ccsd` is imported | pr-candidate |

## Sections

### 1 — the call into pyscf's DF vvvv routine updated to pyscf 2.14's seven-argument signature

**Group:** A, patch to third-party code. **Date:** 2026-09-10. **Status:** done. *Status note (3 Oct 2026):* the cell still says 'PR candidate: yes'; it was merged upstream as pyscf-forge #212 on 30 Sep 2026 (row 22) — nothing left to do.

**Software:** pyscf-forge 1.1.1 (`pyscf/lno/lnoccsd.py`), against pyscf 2.14.0

**Change:** the call into pyscf's DF `vvvv` routine updated to pyscf 2.14's seven-argument signature

**Why:** pyscf 2.14 changed the signature; pyscf-forge 1.1.1 still calls the old one and crashes on every DF-LNO run

**Files:** `probes/patches/apply_pyscf_forge_dfvvvv_patch.py`, `pyscf_forge_1.1.1_lnoccsd_dfvvvv_pyscf2.14.patch`

**PR candidate:** **yes** — a plain compatibility fix; check first whether pyscf-forge `master` already has it (it may, if they track pyscf releases)

### 2 — np.array(a, copy=False, order='C') → np.asarray(a, order='C')

**Group:** A, patch to third-party code. **Date:** 2026-09-12. **Status:** done. *Status note (3 Oct 2026):* the cell still says 'PR candidate: yes'; merged upstream as pyscf-forge #212 on 30 Sep 2026 (row 22) — nothing left to do.

**Software:** pyscf-forge 1.1.1 (`pyscf/lno/lnoccsd.py::_cp`)

**Change:** `np.array(a, copy=False, order='C')` → `np.asarray(a, order='C')`

**Why:** under NumPy 2, `copy=False` raises when a copy is unavoidable — it is, when the fragment's Lov block is an h5py slice on disk (`max_memory` below its size); the out-of-core path was dead under NumPy 2

**Files:** `probes/patches/apply_pyscf_forge_numpy2_cp_patch.py`, `pyscf_forge_1.1.1_lnoccsd_numpy2_cp.patch`

**PR candidate:** **yes** — the NumPy migration guide's prescribed fix; one line; likely unknown upstream because it only triggers out of core

### 3 — CheckpointedLNOCCSD_T

**Group:** B, own layer around third-party code. **Date:** 2026-09-12. **Status:** pr-candidate. *Status note (3 Oct 2026):* a proposal upstream (a `chkfile` attribute on the LNO kernel) is possible and was never sent; it waits for the user's word.

**Software:** pyscf-forge LNO-CCSD(T)

**What we built:** `CheckpointedLNOCCSD_T`: per-fragment JSON checkpoint written after each fragment's solve; restored fragments are returned without solving on a resumed run; localised orbitals saved/reloaded so the fragments are identical

**Gap it fills:** upstream `lno.py` has "[ ] chkfile / restart" on its own TODO list (line 53); we lost a 3.5-hour run to a host crash

**Files:** `probes/lno_checkpoint.py`; used by `anchor_single_point_timing.py --resume` (tested exact on benzene cc-pVDZ, 2026-09-12 16:46) and, since the same evening, by `m1_frozen_spaces.py` (both arms; one checkpoint per point and arm under `fragments/`, per-point localisations cached; **built, untested** — smoke test on the benzene cc-pVDZ chain owed after the naphthalene timing)

**PR candidate:** **yes, as a proposal** — the natural upstream form is a `chkfile` attribute on the kernel; ours is a subclass, which upstream would rewrite; the value is the design and the test

### 4 — probes/launch_detached.sh

**Group:** B, own layer around third-party code. **Date:** 2026-09-10/12. **Status:** done.

**Software:** (shell)

**What we built:** `probes/launch_detached.sh`: setsid/nohup launcher with an hourly heartbeat line (elapsed, CPU, RSS, scratch size)

**Gap it fills:** none upstream; project tooling

**Files:** `probes/launch_detached.sh`

**PR candidate:** no

### 5 — frozen-space arms A/B/C and the composite energy in m1_frozen_spaces.py (holding LNO spa…

**Group:** B, own layer around third-party code. **Date:** 2026-09-09/10. **Status:** done. *Status note (3 Oct 2026):* no pull request intended; a paper or example later — nothing pending in this ledger.

**Software:** pyscf-forge LNO (semantics, not code)

**What we built:** frozen-space arms A/B/C and the composite energy in `m1_frozen_spaces.py` (holding LNO spaces fixed across geometries, semicanonicalisation at each geometry, transported orbital blocks)

**Gap it fills:** a research object of plan 05, not a fix

**Files:** `probes/m1_frozen_spaces.py`

**PR candidate:** not as a PR; possibly as a paper/example later

### 6 — the served XML carries the v3.00 scale factors (0.9794/0.9691/0.9597), not the three the…

**Group:** C, finding about third-party software. **Date:** 2026-09-10. **Status:** pr-candidate. *Status note (3 Oct 2026):* a question to the PAHdb maintainers is still to be asked (item on the user's list).

**Software:** PAHdb theoretical library v4.00 as served

**Finding:** the served XML carries the v3.00 scale factors (0.9794/0.9691/0.9597), not the three the v4.00 paper describes

**Where recorded:** `modules/02_opponent_atlas/REPORT.md`; plan 05 decision 30

**Action:** ask the PAHdb maintainers when the module is submitted (item on the user's list, not done)

### 7 — fetch script's expected size was the whole figshare record, not the archive (6,281,831,4…

**Group:** C, finding about third-party software. **Date:** 2026-09-12. **Status:** done.

**Software:** Hessian QM9 (Williams et al. 2025)

**Finding:** fetch script's expected size was the whole figshare record, not the archive (6,281,831,499 B); frequencies column 1 is the imaginary magnitude; translation/rotation modes not projected

**Where recorded:** `modules/05_support_predictor/out/HESSIAN_QM9_SUMMARY.md`

**Action:** none needed (documentation notes, not bugs)

### 8 — exists_proper_on_finset + colorable_maxDegree_succ

**Group:** D, Lean 4 / Mathlib. **Date:** 2026-09-12. **Status:** pr-candidate.

**Software:** Mathlib `v4.34.0-rc2`

**What we proved / built:** `exists_proper_on_finset` + `colorable_maxDegree_succ`: a finite simple graph with maximum degree Δ is (Δ+1)-colourable (greedy bound)

**Gap upstream:** Loogle on 2026-09-12: no declaration mentions both `SimpleGraph.Colorable` and `SimpleGraph.maxDegree`; `Coloring/Vertex.lean` has no degree bound, no greedy colouring, no Brooks

**Files:** `plans/06_…/lean/Plan06/T1/MeasurementAlgebra.lean`

**PR candidate:** **yes** — small, general, in Mathlib style already; would go to `Mathlib/Combinatorics/SimpleGraph/Coloring/` after re-checking `master` (Mathlib moves fast); the rest of T1 (patterns, probes, symmetric consistency) is project-specific and stays here

### 9 — pinned as the engine of milestone M2a (the gradient-to-energy cost ratio g), installed 2…

**Group:** A, patch to third-party code. **Date:** 2026-09-13. **Status:** done. *Status note (3 Oct 2026):* adopted as is; nothing to send unless our use needs a patch.

**Software:** PySCFAD 0.3.3 (PyPI 2026-06-29; jax ≥ 0.9.1 < 0.11, pyscfadlib ≥ 0.3.3, pyscf ≥ 2.3, pyscf-properties; Apache-2.0)

**Change:** **adopted, not changed**: pinned as the engine of milestone M2a (the gradient-to-energy cost ratio g), **installed 2026-09-13 ≈ 01:10 with the user's permission** in the separate WSL env `~/qcad` (Python 3.12.14 from qc05's base; `pip install --only-binary=:all:`, low priority, beside the running anchor job): jax 0.10.2, jaxlib 0.10.2, pyscf 2.14.0, pyscfad 0.3.3, pyscfadlib 0.3.3, ml_dtypes 0.6.0; `pyscf-properties 0.1.0` from its pure-Python sdist (79 kB, no wheel on PyPI); 894 MB; `qc05` untouched; `pyscfad.lno` exports `LNOMP2`, `LNOCCSD`, `LNOCCSD_T`

**Why:** the evidence ladder's step 4: no paper prints g; decision 34's substitution layer, X11 and mode G all hang on it

**Files:** `notes/PreRegistration_2026-09-13_M2a_Gradient_Cost_Ratio.md`, `probes/m2a_gradient_cost_ratio.py`

**PR candidate:** none yet; a PR candidate only if the LNO threshold convention or the checkpointing needs a patch for our use

### 10 — installed in its own environment

**Group:** C, finding about third-party software. **Date:** 2026-09-14. **Status:** pr-candidate.

**Software:** pyVPT2 0.1.2 (conda-forge `pyhd8ed1ab_0`, tag 2024-09-10; BSD-3-Clause; upstream `main` last commit 2026-05-16)

**What:** **not changed; installed in its own environment.** 0.1.2 and `main` use pydantic-1-era qcelemental API (`qcel.models.ProtoModel.Config`, `qcel.models.molecule.GEOMETRY_NOISE`, `@validator`, `conlist(min_items=)`), which qcelemental ≥ 0.50 (the pydantic-2 rewrite) no longer provides; the conda recipe pins nothing, so `conda install pyvpt2` into an environment with qcelemental 0.51 / psi4 1.11 installs cleanly and fails at import. A driver-side shim (presenting `qcelemental.models.v1` as `qcelemental.models`) breaks psi4 1.11's own import. Working route: environment `vpt2` = pyvpt2 0.1.2 + qcelemental 0.30.1 + qcengine 0.34.2 + psi4 1.10.2 + pydantic 2.13.5 (116 MB), **plus libxc-c pinned to 7.0.0**, because psi4 1.10.2's conda build fails at import with libxc-c 7.1.2 ("Could not find required LibXC functional", XC_GGA_XC_TH_FL) — a second conda-forge packaging fault. Self-test: water B3LYP/6-31G*, harmonic 1683.6 / 3871.0 / 3997.7 → VPT2 1631.6 / 3701.2 / 3809.5 cm⁻¹, no Fermi resonance, harmonic intensities returned (`probes/results_vpt2/`).

**Why:** the anharmonic step of plan 05 (ideas I6, I11, I13) needs VPT2 positions on psi4 Hessians

**Files / where:** conda environment `vpt2` (outside the repo); nothing in the repo changed

**Action:** **two upstream reports**: (a) pyVPT2 issue: incompatible with qcelemental ≥ 0.50 — pin `qcelemental <0.50` in the recipe or port the code; (b) conda-forge psi4 feedstock: the 1.10.2 build against libxc-c 7.1.2 lacks TH_FL

### 11 — inventory of the 2,317-line package

**Group:** C, finding about third-party software. **Date:** 2026-09-14. **Status:** pr-candidate.

**Software:** pyVPT2 0.1.2 → port to qcelemental 0.51 / pydantic 2 / psi4 1.11 (**cost estimate on the user's question of 16:4x; not done**)

**What:** inventory of the 2,317-line package: `schema.py` (VPTInput/VPTResult — `Field` fine; `conlist(min_items=1)` → `min_length=1`), `task_base.py` (`class Config(ProtoModel.Config)` ×2 → `model_config = ConfigDict(...)`; `@validator` ×3 → `@field_validator`; `.dict()` ×2 still work with a deprecation warning; `qcel.models.molecule.GEOMETRY_NOISE = 13` → set on `qcelemental.models.v1.molecule` and `.v2.molecule`; `qcng.compute(..., task_config=)` unchanged in 0.51), `quartic.py` (`@validator` ×2); the qcportal branches are optional imports and stay. Every imported name still exists in qcelemental 0.51 (`models.types.Array`, `basemodels.ProtoModel`, `procedures.QCInputSpecification`, `common_models.Model`). **Estimate: about 30 changed lines in three files; one desk-day including the shipped test suite (11 files: h2o, hcn, hf, h2co, Fermi solver, polyad, multilevel, cbs, qcng) and an acceptance test against the `vpt2` environment's water and benzene numbers to 0.01 cm⁻¹; risk: pydantic-1 behaviour hidden in the results dataclass (upstream issues 26 and 28 of 2023 touched it once).** Value: one environment — psi4 1.11 for the corpus and the anharmonic step alike, no 1.10.2 / 1.11 mixing — and a PR upstream (CI last ran 2025-08-04, green on the pins of that day; nothing open on pydantic; one open issue, #46 linear degeneracies).

**Why:** asked by the user 2026-09-14

**Files / where:** would touch `pyvpt2/schema.py`, `task_base.py`, `quartic.py` in a fork

**Action:** **yes, a clean PR candidate**; do it if the 1.10.2 / 1.11 split proves to matter for the anharmonic step, or if upstream does not answer the issue report

### 12 — the shipped test fails on this pyscf

**Group:** C, finding about third-party software. **Date:** 2026-09-15. **Status:** done. *Status note (3 Oct 2026):* fixed on upstream master on 26 Jul 2026 (forge #199, 'compatibility with PySCF v2.14.0': the tests now unpack `stability_jacobi(return_status=True)` in pyscf 2.14's order); the 1.1.1 release predates it — nothing to send.

**Software:** pyscf-forge 1.1.1 `pyscf/lno/test/test_ulnoccsd.py` (the shipped unit test of `ULNOCCSD_T`) against pyscf 2.14.0

**Finding:** **the shipped test fails on this pyscf** — it unpacks `PipekMezey.stability_jacobi()` as `(stable, mo_coeff)`, while pyscf 2.14's `pipek_stability_jacobi` returns `mo_coeff` (or `(mo_coeff, stable)` with `return_status=True`): `ValueError: too many values to unpack (expected 2)` after 3.8 s, before any LNO code runs; the `ULNOCCSD_T` class itself is unaffected (our own CH₃ check in `probes/m4_cation_timing.py` uses `return_status=True`). Same-day rule: found 13:55, recorded 14:0x

**Where recorded:** `probes/results_m4/smoke_2026-09-15_attempt1_failed.log`, `probes/m4_cation_timing.py` (comment at `pm_localise`)

**Action:** a two-line upstream fix in the test (and in the module's `__main__` example if it shares the idiom); **not sent** — the user decides on upstream reports; until then the test is not evidence for or against `ULNOCCSD_T`, our CH₃ comparison against canonical UCCSD(T) is

### 13 — an unrestricted (T) kernel of the compiled kind for the LNO fragment partition, modelled…

**Group:** B, own layer around third-party code. **Date:** 2026-09-15. **Status:** planned. *Status note (3 Oct 2026):* decided (decision 41) and not started; once built and passing it becomes a pr-candidate.

**Software:** pyscf-forge 1.1.1 `pyscf/lno/ulnoccsd_t_slow.py` (NumPy/einsum (T) reference kernel of `ULNOCCSD_T`)

**What we built:** **decided (decision 41), not started:** an unrestricted (T) kernel of the compiled kind for the LNO fragment partition, modelled on PySCF's compiled restricted kernel; acceptance: benzene⁺ energy equal to the slow kernel's to 1e-8 E_h on identical fragments, time ≤ 1.5 × the restricted compiled (T) of the neutral, CH₃ vs canonical UCCSD(T) unchanged

**Gap it fills:** measured 2026-09-15: the slow kernel is 3,832 s of the 5,096 s benzene⁺ energy (c = 31 → ≈ 8–9 with the port); without it no cation deck fits the laptop

**Files:** `probes/m4_cation_timing.py`, `probes/results_m4/`, P27 §5

**PR candidate:** yes, once it passes — the user decides whether and when to offer it upstream

### 14 — a checkpoint layer (probes/vpt2_checkpoint.py, ≈ 60 lines

**Group:** B, own layer around third-party code. **Date:** 2026-09-16. **Status:** pr-candidate.

**Software:** pyVPT2 0.1.2 (`pyvpt2/task_base.py`, `AtomicComputer.compute`)

**What we built:** **built and tested: a checkpoint layer** (`probes/vpt2_checkpoint.py`, ≈ 60 lines; installed at run time by `vpt2_benzene.py`, the package untouched): every QC task's AtomicInput (driver, model, keywords, molecule geometry rounded to 1e-6 bohr with −0.0 → 0.0) is hashed; a stored AtomicResult is reloaded (its untyped `extras["qcvars"]` lists restored to 2-D arrays, which psi4's `set_variable` needs) and the task skipped, otherwise the task runs and its result is written atomically; the optimised reference geometry is cached too so a rerun uses the same reference. **Tests (water, B3LYP/6-31G*, 7 tasks):** all-hits rerun bit-identical to the original table (twice: runs 7 and A2); 3 of 7 tasks deleted → exactly 4 hits + 3 computed; two bugs found on the way and fixed (keys unstable through −0.0 on symmetry-zero coordinates; lists instead of arrays after the JSON round trip). **Measured beside it:** psi4 1.10.2's own run-to-run noise of the finite-difference DFT Hessians is **0.1 cm⁻¹ on the VPT2 ν** at 4 threads (two fresh runs, same geometry, no cache) — the cache never adds to it, a recomputed task carries that noise as any run would

**Gap it fills:** a Windows Update restart on 16 Sep 02:32 lost a 9 h benzene run; pyVPT2 keeps results only in memory and offers restart only through a QCFractal server

**Files:** `probes/vpt2_checkpoint.py`, `probes/vpt2_benzene.py`, `probes/results_vpt2/water_*.log`

**PR candidate:** possible: a `cache_dir` option in `AtomicComputer.compute`; the user decides whether and when

### 15 — src/dpir/qff.py (two-route QFF, degenerate-subspace alignment, fixed mode conventions, V…

**Group:** B, own layer around third-party code. **Date:** 2026-09-21/22. **Status:** done.

**Software:** own package `dpir` (tier 2 of `QUALITY_POLICY.md`)

**What we built:** `src/dpir/qff.py` (two-route QFF, degenerate-subspace alignment, fixed mode conventions, VPT2) and `provenance.py`; 26 tests (`tests/`: model quartic potential, Morse, H₂, water vs pyVPT2 to 1e-5, benzene T2 pin), CI `.github/workflows/plan05-ci.yml`, pre-commit hooks; second-reader review recorded

**Gap it fills:** the probe's numbers become reproducible on any machine (Linux ≠ Windows mode conventions caught by the first CI run)

**Files:** `plans/05_delta-probed-ir-pipeline/src`, `tests`, `pyproject.toml`, `.pre-commit-config.yaml`

**PR candidate:** no (ours)

### 16 — tools/modules_fresh_check.sh (fresh venv + pip install -r requirements.txt + notebook ex…

**Group:** B, own layer around third-party code. **Date:** 2026-09-22. **Status:** done.

**Software:** own tools

**What we built:** `tools/modules_fresh_check.sh` (fresh venv + `pip install -r requirements.txt` + notebook executed per module; found module 02's missing 51 MB input), `tools/sync_architecture_md.py` (ARCHITECTURE.md fences = sheet files, `--check`), `tools/check_staged_paths.py` (pre-commit path guard), `tools/stamp.py`

**Gap it fills:** the guards of the incident table of `QUALITY_POLICY.md`

**Files:** `plans/05_delta-probed-ir-pipeline/tools/`

**PR candidate:** no (ours)

### 17 — r0_diagonal_reading.py --harm/--exp (Goodman 1991 / Miani 2000 references from probes/da…

**Group:** B, own layer around third-party code. **Date:** 2026-09-22. **Status:** done.

**Software:** own probes around the R0 deck

**What we built:** `r0_diagonal_reading.py --harm/--exp` (Goodman 1991 / Miani 2000 references from `probes/data/benzene_benchmark_goodman1991_miani2000.json`), `r0_convention_check.py`, `r0_geometry_check*.py` (the geometry term, decision 48), `r0_table_2026-09-28.py`, `benzene_benchmark_map.py`

**Gap it fills:** the reading of the deck validated independently; the geometry term found and predicted

**Files:** `probes/`

**PR candidate:** no (ours)

### 18 — m05/e6_learning_curve.py (pre-registered curve, M1–M5, two hold-outs, --exclude-imaginar…

**Group:** B, own layer around third-party code. **Date:** 2026-09-23. **Status:** done.

**Software:** own scripts of the E6/E7 day (module 05)

**What we built:** `m05/e6_learning_curve.py` (pre-registered curve, M1–M5, two hold-outs, `--exclude-imaginary`), `e7_t1_sign_test.py`, `e7_t2_sqm.py` (SQM scale factors in geomeTRIC primitives), `e7_t2_posthoc.py`, `e7_t2_ceilings.py` (parameter-free locality projections), `e7_rungB_pairs.py` (pairwise local target, MLP + GBT, `--use-analytic`), `e7_rungB_diag_a.py`, `e7_rungB_reread_analytic.py`

**Gap it fills:** the couplings learned once the target is local (decision 49); every number of the demonstration note and blog post 11

**Files:** `plans/05_delta-probed-ir-pipeline/modules/05_support_predictor/m05/`

**PR candidate:** no (ours)

### 19 — corpus/analytic_hessians.py (pyscf analytic Hessians beside the psi4 FD files), the sort…

**Group:** B, own layer around third-party code. **Date:** 2026-09-23. **Status:** done.

**Software:** corpus second route and guards

**What we built:** `corpus/analytic_hessians.py` (pyscf analytic Hessians beside the psi4 FD files), the sorted-pair shift screen in `corpus/check_results.py`, `corpus/fd_grid_test_benzene.py` (mechanism: psi4 default grid 75/302 × 0.005 bohr step), `m05/build_release.py --prefer-analytic`; E8 scripts `probes/e8_cc_hessian_fd.py` (checkpointed FD CCSD(T) Hessian) and `probes/e8_cc_locality.py`

**Gap it fills:** benzene's corrupted target found and replaced (decision 50); E8 running

**Files:** `modules/05_support_predictor/corpus/`, `probes/`

**PR candidate:** no (ours)

### 20 — install_uccsd_t_dvvvv_fix() in probes/e8_cc_hessian_fd.py

**Group:** B, own layer around third-party code. **Date:** 2026-09-30. **Status:** waiting-upstream. *Status note (3 Oct 2026):* the fix exists upstream (pyscf #3387); our wrapper is dropped when a release carries it — the only action left, and it waits for upstream.

**Software:** pyscf 2.14.0 `cc/uccsd_t_rdm.py::_gamma2_intermediates` (UCCSD(T) gradient)

**What we built:** `install_uccsd_t_dvvvv_fix()` in `probes/e8_cc_hessian_fd.py`: wraps the function, takes the uncompressed blocks and compresses vvvv/vvVV/VVVV itself with the ½

**Gap it fills:** v2.14.0 drops the ½ on the mixed-spin `dvvVV` block in the `compress_vvvv` branch → UCCSD(T) gradient 4.9e-3 a.u. off dE/dx (H2O⁺); after: 1.5e-7; found by gate 1

**Files:** `probes/e8_cc_hessian_fd.py`, `probes/results_m1/gate1_water_2026-09-30/`

**PR candidate:** **no — fixed upstream** (pyscf#3305, PR #3387, `aa2ad208`, 9 Aug 2026; test `grad/test/test_uccsd_t.py`); drop the wrapper once a release carries it

### 21 — C kernels t_density_intermediates and t_lambda_intermediates (probes/t_density_kernel/),…

**Group:** B, own layer around third-party code. **Date:** 2026-09-29/30. **Status:** waiting-upstream. *Status note (20:1x 9 Oct 2026):* **#3470 merged 6 Oct** (pyscf master); our `probes/t_density_kernel/` stays until the next pyscf release, then the rebuild drops it. *Status note (06:3x 23 Oct 2026):* the merged PR carries sunqm's 5b2633172 (i, j, k private in the lambda kernel); our local copy never received it and races in `t_lambda_intermediates` and `t_fused_intermediates` — TASKS 100. *Status note (06:4x 23 Oct 2026):* fixed locally in dc4aca42 (private counters + default(none)); the production builds kept the counters in registers, so no result changed (TASKS 100's audit).

**Software:** pyscf 2.14.0 `cc/ccsd_t_rdm.py` (T) densities and `cc/ccsd_t_lambda.py::make_intermediates`

**What we built:** C kernels `t_density_intermediates` and `t_lambda_intermediates` (`probes/t_density_kernel/`), swapped in by `t_density_fast.install()` / `install_lambda()`, each with a two-route check against pyscf's Python

**Gap it fills:** pyscf's (T) gradient spends its time in blocked `lib.einsum` over six-index blocks and keeps ≈ 3.4 of 16 cores busy; per-triple C with thread-private nocc³ buffers: density water 4e-18, lambda water 3e-18 / benzene 1e-16 and 44 s vs 373 s

**Files:** `probes/t_density_kernel/`, `tests/test_t_density_kernel.py`, `tests/test_e8_fast_t_*.py`

**PR candidate:** **submitted: pyscf/pyscf#3470** (30 Sep 2026; upstream master was unchanged in these files, no open PR)

### 22 — rows 1–2 merged upstream as pyscf-forge PR #212 (30 Sep, approved)

**Group:** A, patch to third-party code. **Date:** 2026-09-30 → 10-09. **Status:** waiting-upstream. *Status note (21:2x 13 Oct 2026):* optking #116 merged 13 Oct 21:07 (row 32); of the pull requests of this row only releases are awaited now. *Status note (20:1x 9 Oct 2026):* #212 merged 30 Sep, #3469 and #3470 merged 6 Oct; #3477 approved (row 27), forge #213 and optking #116 open (rows 30, 32). *Planned (3 Oct 2026):* at the next environment rebuild pin pyscf-forge to master ≥ 1f1b65f (rows 1–2 become upstream code) and install pyscf-properties from master for its `infrared` module as a second route beside our CPHF APT; pyscf-core stays on our kernel branch until #3469/#3470 are merged. *Status note (3 Oct 2026):* the state row: #212 merged, #213 (reworked 3 Oct, replied), pyscf #3469 and #3470, optking #116 open — all waiting for maintainers.

**Software:** upstream state of rows 1–2, 20, 21

**Change:** **rows 1–2 merged upstream** as pyscf-forge PR #212 (30 Sep, approved): on forge master ≥ 1f1b65f the two patches are no longer needed (our clone's `lno-pyscf214-compat` branch is upstream). Row 20's fix is pyscf #3305/#3387 (upstream after 2.14.0; our wrapper stays until the next release). Row 21's kernels: pyscf PR #3470 (opened 30 Sep, CI green on all platforms, no review yet); the lambda fallback fix: pyscf PR #3469 (same). forge PR #213 (build: pyscf lookup with the build interpreter) reworked 3 Oct along the maintainer's review and replied to on the user's word. optking PR #116 (linear-bend cycle guard, 30 Sep) open, no CI there.

**Why:** —

**Files:** `PR_Drafts_2026-09-21_Upstream_Fixes.md`, `PR_Draft_2026-09-30_optking_linear_bend_cycle_guard.md`

**PR candidate:** #212 merged (30 Sep); #3469, #3470 merged (6 Oct); #213 merged (9 Oct); #3477 merged (12 Oct); optking #116 approved twice by psi-rking, who pushed CI fixes to it (22:4x, 12 Oct), open

### 23 — m05/rungC_targets.py

**Group:** B, own layer around third-party code. **Date:** 2026-10-01. **Status:** done.

**Software:** own (module 05 trainer)

**What we built:** `m05/rungC_targets.py`: the ridge-anchored least-squares internal-coordinate target (Wilson G, Cholesky, `PINV_RCOND`, `SCALE_LIMIT` store guard, sha-keyed cache); patterns d/e/f (`PATTERN_REACH`) in the pair model; `--aux both`, `--kring-weight`, `--kdiag-weight` in `rungC_train.py`

**Gap it fills:** the 0.4 floor was the pattern term's target and support (investigation log 1 Oct)

**Files:** `m05/rungC_targets.py`, `m05/e7_rungB_pairs.py`, `m05/rungC_train.py`, tests `test_rungC_targets.py`, `test_rungB_target_switch.py`

**PR candidate:** no

### 24 — two-route-check {inline,separate,only}

**Group:** B, own layer around third-party code. **Date:** 2026-10-02. **Status:** done.

**Software:** own (E8 probe)

**What we built:** `--two-route-check {inline,separate,only}`: the (T)-kernel comparisons against pyscf's slow route run in a lane beside the production lanes; the assembly refuses an unchecked reference without a passing `two_route_check.json`

**Gap it fills:** anthracene's reference would otherwise have carried the slow route serially

**Files:** `probes/e8_cc_hessian_fd.py`, `probes/run_anchors_hel23_parallel.sh`, `tests/test_e8_two_route_separate.py`

**PR candidate:** no

### 25 — m05/rungC_cc_transfer.py (leave-one-anchor-out transfer to CCSD(T)

**Group:** B, own layer around third-party code. **Date:** 2026-10-02. **Status:** done.

**Software:** own (module 05)

**What we built:** `m05/rungC_cc_transfer.py` (leave-one-anchor-out transfer to CCSD(T): `substitute_cc`, α / head / L2-head / rank-r adapter fine-tunes, per-family ω), `rungC_train.py --save-model` + `load_hybrid_model` + `freeze_for_transfer` + `molecule_tensors` + `load_corpus` + `record_paths` + `--exclude-ids-file`; `probes/rungC_error_map.py`; `probes/rungC_eval_saved.py`

**Gap it fills:** T3, the error map, the coverage ablations

**Files:** the files named; tests `test_rungC_cc_transfer.py` (10)

**PR candidate:** no

### 26 — probes/dipole_derivs_fd.py (APT by FD of analytic SCF dipoles, sum rule + two steps

**Group:** B, own layer around third-party code. **Date:** 2026-10-02. **Status:** done. *Status note (3 Oct 2026):* pyscf-properties' upstream master carries an `infrared` module (rhf/rks/uhf/uks); the installed 0.1.0 predates it — nothing to offer; our CPHF APT is cross-checked against it (3 Oct, water B3LYP/6-31G*: max difference 7e-12 e, intensities identical to 0.01 km/mol) - a third route beside the FD APT and the sum rule.

**Software:** own (intensities)

**What we built:** `probes/dipole_derivs_fd.py` (APT by FD of analytic SCF dipoles, sum rule + two steps; `conv_tol_grad` 1e-8 after the seeded-SCF incident), `probes/dipole_derivs_cphf.py` (APT from `hessian.rhf` `make_h1`/`solve_mo1` + `int1e_irp`; water 1.3e-5 vs FD, 7 s vs 108 s; sum-rule limit 5e-4 set by benzene's two-route measurement), `m05/rungC_intensities.py` (double-harmonic intensities, Lorentzian spectra, overlap, weighted relative error) wired into the trainer's read-outs

**Gap it fills:** lever 5

**Files:** the files named; tests `test_rungC_intensities.py`

**PR candidate:** pyscf-properties lacks an `infrared` module in 0.1.0 — a CPHF APT could be offered there (not drafted)

### 27 — gradient_with_dipole in the E8 probe and probes/cc_dipole_capture.py

**Group:** B, own layer around third-party code. **Date:** 2026-10-03. **Status:** waiting-upstream — *status note (12 Oct 22:4x):* **#3477 merged into pyscf master by sunqm, 12 Oct 19:11 UTC.** Our capture (`gradient_with_dipole`) stays until a release carries `Gradients.dip_moment()`; the upgrade checklist then swaps it for the upstream call with a two-route check on water. *Status note (20:1x 9 Oct 2026):* **approved by sunqm 6 Oct**, CI green, awaiting merge; jeanwsr's question (does it fix #1272?) answered 9 Oct on the user's word (row 38). — **submitted 3 Oct 10:33 as pyscf/pyscf#3477** on the user's word ("Akkoord op PR-kandidaat 27, post maar"). *CI, 3 Oct 11:5x–12:0x:* the first run failed four builds (linux 3.8/3.12, macOS, windows wheel) on test order, not on the code: `test_ccsd_t_grad` moves the O atom of the module-level `mol` in place, so the (T) dipole test, run after it, built eris from a stale `mf` and tripped the canonical-HF check (reproduced locally: alone pass, whole file fail). Fix f092234 pushed 12:02: both dipole tests build their own molecule and RHF; the two files pass in full locally (10 tests, 185 s). *CI after the fix, 16:2x:* 8 of 9 checks green (both Linux builds, macOS, aarch64, multithread, three style checks). The Windows-wheel job fails on `pyscf/cc/test/test_uccsdt_highm.py::test_zero_beta_electrons` (ValueError: NaNs) — a test outside our four files that also failed on three other pull requests' Windows runs this week (runs 37070358945, 36986042296, 36868472041); our branch sits on current master. No action from our side; a maintainer can rerun the job. The CI note was posted on the PR at 16:36 on the user's word (issuecomment-5970157506). *Prepared 3 Oct 10:1x:* branch `ccsd-grad-relaxed-dm1` on the fork (commit 06468d3, on upstream master) — `cc_grad.rdm1_relaxed` kept by `grad_elec`, `Gradients.dip_moment()`, the (T) gradient calls `grad_elec` on the caller's object; tests water/6-31G against finite field (CCSD and CCSD(T), 4e-8); not opened, waits for the user's word.

**Software:** pyscf 2.14.0 `grad/ccsd.py::grad_elec` (semantics, no upstream file touched)

**What we built:** `gradient_with_dipole` in the E8 probe and `probes/cc_dipole_capture.py`: the fully relaxed CCSD(T) one-particle density is recorded from grad_elec's own `get_veff(mol, dm1 + dm1.T)` call (the last of its get_veff calls) and turned into the dipole; validated against the finite-field derivative on water (6.1e-8 / 1.0e-7 a.u.; gate 1 `check_dipole_capture`); the probe stores `dipole` with the reference and `dip_<k>_<sign>.npy` per displacement; `e8_symmetry.reconstruct_apt` / `apt_self_check` (vector ⊗ vector) and the assembly's `apt_ccsd_t.npz`

**Gap it fills:** CC-level intensities without extra compute

**Files:** `probes/e8_cc_hessian_fd.py`, `probes/e8_symmetry.py`, `probes/cc_dipole_capture.py`, tests `test_e8_symmetry_apt.py`, `test_acceptance_water.py`

**PR candidate:** **candidate:** pyscf's `grad_elec` could return or expose the relaxed dm1 (and `Gradients` a `dip_moment`), as the SCF gradient classes do — one line, saves every CC dipole derivative a second solve; not drafted

### 28 — probes/cc_lambda_profile.py (cProfile of solve_lambda

**Group:** B, own layer around third-party code. **Date:** 2026-10-03. **Status:** done.

**Software:** own (design input)

**What we built:** `probes/cc_lambda_profile.py` (cProfile of `solve_lambda`: BLAS-bound in blocks), `probes/lno_curvature_check.py` (LNO-CCSD(T) curvatures against a canonical anchor), `probes/cc_basis_oop_check.py` (cc-pVTZ vs cc-pVDZ curvatures)

**Gap it fills:** levers 3 and 2

**Files:** the files named

**PR candidate:** no

### 29 — no infrared module in the installed release (magnetizability, nmr, nsr, polarizability, …

**Group:** C, finding about third-party software. **Date:** 2026-10-02. **Status:** done. *Status note (3 Oct 2026):* the module exists on upstream master (last commit 7 Nov 2024); 0.1.0 is simply old — nothing to report; install from master when a third route is wanted. *Status note (3 Oct 2026):* a report to pyscf-properties ('no infrared module') was not filed; the CPHF APT of row 26 is our own answer — the report waits for the user's word.

**Software:** pyscf-properties 0.1.0 (`pyscf.prop`)

**Finding:** no `infrared` module in the installed release (magnetizability, nmr, nsr, polarizability, rotational_gtensor, ssc, trans_dip_moment, zfs only); IR intensities need an APT the package does not provide at this version

**Where recorded:** investigation log 2 Oct 06:5x

**Action:** our own CPHF APT (row 26); no report filed

### 30 — the pyscf lookup python3 -c "import pyscf

**Group:** C, finding about third-party software. **Date:** 2026-10-03. **Status:** done. *Status note (12 Oct 13:3x):* the user gave the
word for the second pull request ('Akkoord op forge #213'); checked first: pyscf-core's `pyscf/lib/CMakeLists.txt` has **no** pyscf lookup — it
builds pyscf itself (none in v2.8.0, v2.10.0, v2.14.0 or master 52f5737; only a commented-out numpy lookup). Of our checkouts only pyscf-forge
carried the pattern, and #213 fixed it there. No second pull request: the note below assumed a pattern that is not in core. *Status note (12 Oct 08:0x):* forge #213 was **merged on 9 Oct 2026 (17:53 UTC, MatthewRHermes)** — noticed only now; the forge half is done. The same lookup pattern in pyscf-core's CMakeLists is the second pull request the note below names, now due (waits for the user's word). *Status note (20:1x 9 Oct 2026):* forge #213 had changes requested on 6 Oct (cmake_minimum_required ≥ 3.15 for policy CMP0094; an unintended mode change on setup.py); pushed 84230da and replied 9 Oct on the user's word; open. *Status note (3 Oct 2026):* the same lookup pattern in pyscf-core's CMakeLists would be a second pull request once forge #213 is merged.

**Software:** pyscf 2.14.0 `pyscf/lib/CMakeLists.txt` (and forge's copy of the pattern)

**Finding:** the pyscf lookup `python3 -c "import pyscf; ..."` is PATH- and CWD-sensitive; from a checkout with a namespace-package `pyscf/`, an interpreter without pyscf answers with the checkout itself, silently

**Where recorded:** forge PR #213 (reworked); pyscf-core's own CMakeLists has the same pattern — a second PR once #213 is merged

**Action:** after #213

### 31 — our E8 probe solves the (T) lambda explicitly (ccsd_t_lambda.kernel) before calling the …

**Group:** B, own layer around third-party code. **Date:** 2026-09-29/30. **Status:** waiting-upstream. *Status note (20:1x 9 Oct 2026):* **#3469 merged 6 Oct**; our explicit (T)-lambda call stays until the next pyscf release. A branch that predates #3469 still takes the CCSD lambda by default: on CO/cc-pVTZ (row 38) it gives a dipole of 0.0851 D against the true 0.17029 D.

**Software:** pyscf 2.14.0 `grad/ccsd_t.py`, `grad/uccsd_t.py` (`Gradients.kernel` without l1/l2)

**What we built:** our E8 probe solves the (T) lambda explicitly (`ccsd_t_lambda.kernel`) before calling the gradient; upstream, `kernel()` without l1/l2 falls back to the CCSD lambda and returns a gradient that is not dE/dx of the CCSD(T) energy (the lambda incident of 29 Sep 2026: six days of invalid Hessians)

**Gap it fills:** correctness of every CCSD(T) gradient taken through the default path

**Files:** `probes/e8_cc_hessian_fd.py` (`gradient()`), tests `test_acceptance_water.py` (gate 1, gradient vs energy FD)

**PR candidate:** **submitted: pyscf/pyscf#3469** (30 Sep 2026; +104 −6; CI green; no review yet)

### 32 — our corpus runner optimises molecules with a triple bond in Cartesian coordinates (RETRY…

**Group:** B, own layer around third-party code. **Date:** 2026-09-30. **Status:** done. *Status note (21:2x 13 Oct 2026):* **psi-rking/optking#116 merged 13 Oct 21:07 (19:07 UTC)** by Rollin King, after he repaired the CI test environments and two one-atom tests on our branch himself (head 72abc97, all four Python builds green; Read the Docs still red, row 39); issue #115 closed with it. Codecov: patch coverage 80.5 %, six of our lines (the guard's outward walk from k) not reached by a test — the user: a second test only if the maintainer asks. The runner's Cartesian retry stays (defence in depth, no cost); the local patch is row 37. *Status note (20:1x 9 Oct 2026):* the maintainer (Rollin King) reviewed on 6 Oct, pushed d72bac0 to our branch himself (libxc in the CI test environments) and dismissed his review; the CI run waits for his approval; the Read the Docs failure is the docs environment, not this change (row 39) — noted on the PR 9 Oct on the user's word. Pull d72bac0 before any change to `~/optking-pr`.

**Software:** optking (psi4's optimiser) `linear-bend` cycle handling

**What we built:** our corpus runner optimises molecules with a triple bond in Cartesian coordinates (`RETRY_OPT_OPTIONS`, 30 Sep) because optking's internal coordinates stall in a silent infinite loop on a near-linear bend (B_4a601408a5, five hours without a line)

**Gap it fills:** the layer-B factory lost a server-day to it

**Files:** `modules/05_support_predictor/corpus/run_corpus.py` (`opt_options_for`), `PR_Draft_2026-09-30_optking_linear_bend_cycle_guard.md`

**PR candidate:** **submitted: psi-rking/optking#116** (30 Sep 2026; guard against the loop, near-0° angle treated as a reset; no CI on that project; no review yet)

### 33 — the two finite-difference routes to the semi-diagonal quartic constants disagree on psi4 FD Hessians

**Group:** C, finding about third-party software. **Date:** 2026-09-21 → 09-30. **Status:** done. *Status note (3 Oct 2026):* pyVPT2 PR #58 (https://github.com/philipmnel/pyvpt2/pull/58, 'quartic: report the disagreement between the two finite-difference routes to phi_iijj (Hessian route)') was opened on 21 Sep and closed by us on 30 Sep: a report in the output detects the problem but does not solve it — a warning still lets a user carry on with noisy constants; the remedy is on the input side (analytic Hessians, where the two routes agree), as our own benzene tests showed (blog post 9, 21 Sep). Nothing pending upstream.

**Software:** pyVPT2 (`philipmnel/pyvpt2`, `quartic.py`; the Hessian route to φ_iijj)

**Finding:** on psi4 finite-difference B3LYP Hessians at the default `DISP_SIZE`, the semi-diagonal quartic constants of benzene from the two FD routes differ by up to 1264 cm⁻¹; with analytic Hessians the routes agree. Recorded in `PR_Drafts_2026-09-21_Upstream_Fixes.md` §2 and in `probes/results_vpt2/`.

**Where recorded:** PR_Drafts §2; blog post 9 ('Two roads to the same number'); the obstacle ledger of 21 and 30 Sep.

**Action:** PR #58 closed by us (detection-only); our own QFF (`src/dpir/qff.py`) carries the two-route check; no upstream action pending.

### 34 — pyscf's flaky Windows test `test_zero_beta_electrons`: a NaN in the first DIIS matrix, not reproducible outside the CI's own build

**Group:** C, finding about third-party software. **Date:** 2026-10-03. **Status:** done — nothing pending on our side; pyscf's own issue #3245 lists the flaky tests. *Status note (3 Oct 2026):* found while our PR #3477's Windows job failed on it (twice; three other pull requests' Windows runs failed on it the same week); a CI note on #3477 was posted on the user's word at 16:36; a 35-minute timebox (the user's word, 16:3x) found no local reproduction.

**Software:** pyscf master, `pyscf/cc/uccsdt_highm.py` (UCCSDT for high multiplicity) under the `CI Windows` workflow: wheel built with msys2 ucrt64 gcc and its OpenBLAS DLL, Python 3.13, numpy 2.5.3, scipy 1.18.1, after ≈ 3,000 other tests in one pytest process.

**Finding:** the CI artifact (`windows-installed-wheel-evidence/pytest-results.xml`) places the error at `lib/diis.py:254` → `scipy.linalg.eigh` on the DIIS B-matrix `[[1, nan]]` in the helium zero-beta case (spin 2, no β electrons): the error vector already carries NaN at the first DIIS update. Reproduction attempts, all passing: the case on Windows (conda-forge pyscf 2.14.0, Python 3.11, OpenBLAS, 1 and 4 threads, 6/6, fresh process and heap poisoned with NaN blocks), the same with every `numpy.empty` / `empty_like` NaN-filled, on Windows and against master's code on Linux (qc05), and master's test file in order on Linux. Excluded as causes: uninitialised numpy allocations (the `empty_like` residual arrays are overwritten — the einsum wrapper does `out[:] = alpha * result` when beta = 0), and the empty contraction dimension (`NPdgemm` zeroes C when k = 0). Not testable here: the CI's own build (numpy 2.5.3 needs Python ≥ 3.12; no Windows pyscf build exists for it on PyPI or conda-forge, and the laptop has no C compiler). Remaining candidates: C-level buffers in `libcc`/`libccsdt`, or that msys2 OpenBLAS build. Blind probing through 50-minute CI runs is the case we agreed not to pursue.

**Where recorded:** obstacle ledger 3 Oct 16:5x; PR-drafts §7 (the CI note); the Windows conda env `pyscfwin` (`~/.conda/envs/pyscfwin`, pyscf 2.14.0) stays for a later attempt.

**Action:** none; a maintainer reruns the job. If pyscf publishes a Windows build for Python ≥ 3.12, the NaN-filled-allocation probe (`scratchpad/zbe/he_nanempty.py`, kept in the obstacle ledger's description) is the first thing to run.

### 35 — pyscf's CCSD(T) gradient has no out-of-core two-particle density: `ccsd_t_rdm._gamma2_outcore` is the in-core function under another name

**Group:** C, finding about third-party software, with a workaround in our code. **Date:** 2026-10-04. **Status:** waiting-upstream (merged 15 Nov 2026; not in a release yet). *Status note (15 Nov 20:1x):* pyscf/pyscf#3546 merged into master by sunqm on 15 Nov 2026 01:12 UTC (squash commit 3ac3bd1191; approved by jeanwsr on 5 Nov); the newest release is still 2.15.0 of 5 Nov, which does not carry it, so the workaround stays until an environment is rebuilt on a release that does (TASKS 233). *Status note (28 Oct 18:2x):* pyscf/pyscf#3546 (branch `ccsd-t-gamma2-outcore`), submitted by the user 27 Oct, awaiting review. Workaround done in
`probes/t_density_kernel/t_density_fast.py` (the fast path pyscf's gradient calls when installed); an upstream PR is a candidate for the user's word.

**Software:** pyscf 2.14.0, `pyscf/cc/ccsd_t_rdm.py` lines 296–330 (`_gamma2_intermediates` with `compress_vvvv`, `_gamma2_outcore` = one-line alias)
called by `pyscf/grad/ccsd_t.py::grad_elec` with an H5 temp file and `compress_vvvv=True`.

**Finding:** the (T) gradient takes the CCSD two-particle intermediates from the *in-core* `ccsd_rdm._gamma2_intermediates`, whose `dvvvv` is a
dense nvir⁴ array, and then symmetrises it twice (`dvvvv + dvvvv.transpose(...)`) before compressing — three nvir⁴ arrays. Benzene/cc-pVTZ
(nvir = 243): 28 GB each. On the laptop's 20 GB WSL the run of 3 Oct (19:32) died at 21:30:45 and its relaunch (23:02) at 00:48:11, both right
after the (T) lambda converged, both without a traceback (an OOM kill; the last `bash -c` command is exec'd, so no shell was left to print
'Killed'), with 11 GB free at the last one-minute memory sample. pyscf's CCSD gradient does not have this problem: `grad/ccsd.py` uses
`ccsd_rdm._gamma2_outcore`, which writes dvvvv blockwise into the H5 file, compressed.

**Workaround (ours):** `t_density_fast._gamma2_outcore` now calls `ccsd_rdm._gamma2_outcore(mycc, t1, t2, l1, l2, h5fobj, compress_vvvv)` for the
CCSD part and adds the (T) increments — which touch only dovov, dooov and dovvv — in memory; `dvvvv` stays an H5 dataset, which `grad/ccsd.py`'s
`_rdm2_mo2ao` already reads in blocks. Validated by gate 1 on water (dgrad_fast_kernel 7.1e-15; the production gradient through the new route against pyscf's
plain CCSD(T) gradient), stamp renewed, TZ run relaunched 00:58 (a first attempt at 00:56 died in 4 s: HOME expanded on the Windows side inside a nested bash -c; probes/tz_relaunch_1004.sh since).

**Where recorded:** obstacle ledger 4 Oct 01:0x; the lever-2 registration (rung C pre-registration, amendment 3 Oct 08:1x, dated note 4 Oct);
TASKS row 'Odds lever 2'.

**Action:** upstream, the same change in `ccsd_t_rdm._gamma2_outcore` (plus a test that the gradient is unchanged) — a small PR beside #3469/#3470;
the user decides whether and when (GitHub replies and PRs on the user's word).

### 36 — the MP2 gradient's AO block size can fall below a shell's size → empty block, ValueError

**Group:** C, finding about third-party software. **Date:** 2026-10-04. **Status:** done. *Status note (17 Dec 05:3x):* the fix is in pyscf's releases since 2.15.0; v2.15.1's `grad/mp2.py::_shell_prange` carries it (read on GitHub at tag v2.15.1), and our environments run 2.15.0/2.15.1. TASKS 193, which still planned an issue for it, is closed. *Status note (28 Oct 18:2x):* pyscf/pyscf#3545 approved and merged into master by MatthewRHermes, 28 Oct 17:23 UTC (309f15f9); no release carries it yet (pyscf 2.14.0 is the latest). At the first release with it, MP2 no longer needs a fresh process of its own. Before: pr-candidate (register cell of 4 Oct: 'workaround done; issue/PR on the user's word'; section added 9 Oct, the text was in the register only).

**Software:** pyscf (`grad/mp2.py::grad_elec`)

**Finding:** the MP2 gradient sizes its AO blocks from the memory left in the process (`max_memory − current_memory`), `blksize = max(1, …)`, and `_shell_prange` with a block smaller than a shell's function count yields an empty block → `ValueError: cannot reshape array of size 0` (benzene/cc-pVTZ after B3LYP work in the same process at max_memory 6000). Fix candidate: a floor of the largest shell size on `blksize`, or a clear error; our workaround: MP2 first in a fresh process, max_memory 12000 (`probes/cc_composite_basis_check.py`)

### 37 — the #116 fix applied to the installs made after 30 Sep (pool 3 CPX62, laptop qc env); bootstraps apply it

**Group:** A, patch to third-party code. **Date:** 2026-10-09. **Status:** waiting-upstream (drop at the first optking release that carries #116). *Status note (21:2x 13 Oct 2026):* #116 is merged; no release carries it yet (optking 0.5.0). At the first environment rebuild on a release with it: drop `probes/optking_patches/apply_optking_fix.py` from the bootstraps and keep the regression test's molecule as a check.

**Software:** optking 0.5.0 as installed in the psi4 environments (`v3d.py`, `addIntcos.py`)

**Change:** `probes/optking_patches/apply_optking_fix.py` (30 Sep, the user: 'los het issue op in onze versie van de code') had been applied to the
five installations of that day. `--check` on 20:1x 9 Oct said **NOT patched** on the two made since: the pool 3 CPX62 (4 ethynyl rows pending) and the
laptop's `qc` env (15 ethynyl rows in the five-ring pool, TASKS 38). Applied on both (atomic file replace, between molecules); `--check` now
'already patched' on both; laptop water smoke 50 s after it. `probes/bootstrap_pool3_cpx62.sh` and probes/bootstrap_nextpool_1002.sh (removed 11 Oct with the dated one-offs, 6ead213e) now apply the
fix and stop unless `--check` confirms both files.

**Why:** the stall guard (90 min) and the Cartesian retry (row 32) covered the hang; the patch removes the lost time.

**Files:** `probes/optking_patches/`, the two bootstrap scripts (commit 3c7a1a34)

### 38 — CO/cc-pVTZ relaxed CCSD(T) dipole: dip_moment() = finite field = 0.17029 D; Molpro's 0.2135 D is not that energy's field derivative

**Group:** C, finding about third-party software. **Date:** 2026-10-09. **Status:** done (reported on pyscf#3477, 9 Oct, the user's word).

**Software:** pyscf `grad/ccsd_t.py` with #3477 (`Gradients.dip_moment()`); issue pyscf#1272 (2022)

**Finding:** CO, cc-pVTZ, all electrons, R = 1.128 Å (the issue's input): relaxed CCSD(T) dipole from #3477 +0.17029 D after a gradient with the (T)
lambda; central differences of the CCSD(T) energy in a uniform field (h = 1e-3 and 2e-3 a.u., Richardson) +0.17029 D (difference < 1e-5 D). SCF,
CCSD and CCSD(T) energies equal the Molpro values quoted in the issue to 1e-8 Eh, so Molpro's 0.2135 D (`ccsd(t);core,0;cphf,1`) is not the field
derivative of that energy. The issue's unrelaxed (T) density gives 0.17674 D, unchanged. On the PR branch without #3469 the default `kernel()` takes
the CCSD lambda: 0.0851 D (row 31).

**Where recorded:** pyscf#3477 comment of 9 Oct; scratchpad scripts `co_dipole_1272.py`, `co_dipole_1272b.py` (61 s at 4 threads).

**Action:** none; it also confirms the route our CC APTs use (explicit (T) lambda, row 27) on a second molecule.

### 39 — the optking docs build fails importing qcelemental under the current pydantic

**Group:** C, finding about third-party software. **Date:** 2026-10-09. **Status:** done (noted on optking#116, 9 Oct, the user's word).

**Software:** optking documentation (`devtools/conda-envs/docs.yaml`, Read the Docs; sphinx-automodapi imports the package)

**Finding:** every docs build of #116 (30 Sep, 6 Oct) fails in `import qcelemental` → pydantic schema generation (`ValueError: not enough values to
unpack` in a NumPy-array annotation); #116 does not touch the docs environment; master's last docs build is from 1 June, so a fresh master build would
likely fail the same way.

**Action:** none unless the maintainer asks; a pin in `docs.yaml` would be a separate small PR (not drafted).

### 40 — an explicit argument to `proc_hessian_` raises ValueError

**Group:** C, finding about third-party software. **Date:** 2026-10-11. **Status:** pr-open. *Status note (11 Oct 15:4x):* opened as
pyscf/properties#16 on the user's word ('Dien ze maar in'); the repository's last commit is 7 Nov 2024 and pull requests #13 (Mar 2026) and
#15 (Jun 2026) have no maintainer reply, so review may not come.

**Software:** pyscf-properties master 4eee5a43 (`pyscf/prop/infrared/rhf.py` and `uhf.py`, `proc_hessian_`, lines 41–44 of rhf.py); upstream master
is the same commit (checked 11 Oct 2026), no open pull request on it.

**Finding:** `mo_energy = mo_energy if mo_energy else mf.mo_energy` (and the same for mo_coeff, mo_occ, h1ao_grad) takes the truth value of a NumPy
array; any explicit argument raises `ValueError: The truth value of an array with more than one element is ambiguous`. Only the default path works
(`kernel_dipderiv` passes no arguments). Measured 11 Oct on water/STO-3G RHF in qc05 (pyscf 2.14.0): explicit `mo_energy` → ValueError, defaults → ok.
Our route C (`corpus/apt.py`, `hessian_with_response`) follows this function's pattern with its own code.

**Action:** a two-line pull request (`is None` instead of the truth value, in rhf.py and uhf.py) with a test that passes explicit arrays.

### 41 — a reference-free test for the infrared module

**Group:** C, finding about third-party software. **Date:** 2026-10-11. **Status:** pr-open. *Status note (11 Oct 15:4x):* opened as
pyscf/properties#17 on the user's word. Measured for the PR (NH3/6-31G, step 1e-3 bohr): max |analytic − FD| RHF 5.1e-6, UHF 9.2e-6, RKS 8.0e-5,
UKS 2.8e-4 e; the DFT part equals the sum-rule residual (no grid response in the analytic DFT terms); tolerances 5e-5 (HF), 1e-3 (DFT); a response
term scaled by 1/2 makes it fail; 45 s.

**Software:** pyscf-properties master 4eee5a43 (`pyscf/prop/infrared/test/test_ir_inten.py`).

**Finding:** the four upstream tests compare intensities with Q-Chem at rtol 5e-4 (RHF, UHF, RKS) and 1e-3 (UKS, with the comment "this criteria is a
little bit loose … could be grid setting, grid response, atomic mass"). The APT can be checked without an external program: central finite
differences of the SCF dipole and the translation sum rule. Ours (`tests/test_apt_route_props.py`, 11 Oct): H2O⁺ UKS/B3LYP/6-31G against
upstream's UKS APT within 1e-4 e, sum rules < 5e-4 e, seconds; at the labels settings water 1.2e-5 e, benzene 4.4e-4 e against FD
(`probes/results_m1/apt_route_props_2026-10-11/`).

**Action:** a pull request adding the FD check for all four classes (small basis, small grid); it separates the APT from the masses and grids
that the Q-Chem comparison mixes.

### 42 — the PyPI release has no infrared module

**Group:** C, finding about third-party software. **Date:** 2026-10-11. **Status:** done. *Status note (11 Oct 15:4x):* not filed — issue #10
('Make new release?', 26 Apr 2025, no reply) already asks for it; a duplicate would add nothing.

**Software:** pyscf-properties 0.1.0 as installed by pip (row 29); the infrared module came with pull request #1 (merged June 2022); the repository
has no GitHub releases.

**Finding:** `pip install pyscf-properties` gives a package without `infrared`; users find the module only on master. Upstream's own tests of the
module pass on pyscf 2.14.0 (11 Oct, 4 of 4, through `probes/upstream_infrared.py`).

**Action:** an issue asking for a release from master.

### 43 — `harmonic_analysis` diagonalises the Hessian without symmetrising it

**Group:** C, finding about third-party software. **Date:** 2026-10-11. **Status:** waiting-upstream. *Status note (17 Oct 10:02):* **pyscf/pyscf#3507 approved and merged into master by sunqm, 16 Oct 23:24 UTC** (two commits: the symmetrisation, and a note-level log line with the largest |H − Hᵀ| after his review; the asymmetric-input test was removed at his request, `test_thermo.py` unchanged). Nothing to change on our side now — the labels route symmetrises before its own diagonalisation (`corpus/analytic_hessians.py`); with the first pyscf release after 2.14.0 (PyPI's newest on 17 Oct: 2.14.0, 18 Jul) `harmonic_analysis` does it too, and the upgrade checklist ('How to use') closes this row. *Earlier status note (12 Oct 22:4x):* sunqm reviewed (17:02 UTC): the test should catch meaningful errors, not cover code; and an enforced symmetrization should be logged with the discrepancy. Prepared locally, **not pushed** (aedb34b87 in ~/pyscf-wt-thermo): `lib.logger.note` with max |H − Hᵀ| in Eh/bohr² (water B3LYP/6-31G: 8.39e-08), the asymmetric-Hessian test removed; `test_thermo.py` passes, 5 tests. **Pushed and replied 22:4x on the user's word** ('Ja, push en plaats het antwoord maar'). *Status note (11 Oct 21:3x):* opened as
pyscf/pyscf#3507 on the user's word ('Ja, doe beide maar'): `h = (h + h.T) * .5` before the projection and eigh, and a test (water/STO-3G
RHF Hessian plus an antisymmetric part of 1e-3: frequencies and |modes| unchanged to 1e-8; fails without the change); the six thermo tests
pass against pyscf 2.14.0 with the branch's thermo.py; ruff as in lint.yml clean. Branch `thermo-symmetrize-hessian` in ~/pyscf-wt-thermo.

**Software:** pyscf 2.14.0 and master (`pyscf/hessian/thermo.py`, `harmonic_analysis`: `h = mass_hess.transpose(0,2,1,3).reshape(...)`, then
`numpy.linalg.eigh(bvec.T h bvec)`); used by pyscf-properties' infrared module for its normal modes.

**Finding:** the analytic UKS/B3LYP/6-31G* Hessian of 3-hydroxypyridine⁺ (12 atoms, grid 99/590) is asymmetric, max |H − Hᵀ| = 6.2e-5 Eh/bohr²;
`eigh` uses one triangle, so the modes depend on which. Heights from these modes differ from those on the symmetrised Hessian by 3.2e-3 relative and
the frequencies by 3.1e-2 cm⁻¹; on the symmetrised Hessian the two codes agree to 9e-8 (benzene, RKS: 1.5e-6). Measured in
`probes/results_m1/apt_route_props_2026-10-11/` (REGISTRATION.md, outcome 16:3x).

**Action:** a small pull request: symmetrise `hess` in `harmonic_analysis` (½(H + Hᵀ) over the (atom, atom, x, y) layout) with a test on an
asymmetric input; draft only on the user's word.

### 44 — pyscf's multi-root Krylov CPHF stops before its solution satisfies its equations

**Group:** C, finding about third-party software. **Date:** 2026-10-12. **Status:** waiting-upstream. *Status note (3 Nov 07:5x):* **pyscf/pyscf#3384 merged into master by sunqm, 1 Nov 22:52 UTC**, closing #2702; our pyscf/pyscf#3508 was closed on 12 Oct in its favour. No release carries it yet (pyscf 2.14.0 is the latest); whether our CPHF refinement can then go is TASKS 164. *Status note (1 Nov 08:3x):* **[pyscf/pyscf#3384](https://github.com/pyscf/pyscf/pull/3384) approved by sunqm (1 Nov 01:04 UTC), not merged yet** (open, mergeable; CI 8 passed, 1 failed). The approved version carries jeanwsr's commits of 31 Oct — 'per-rhs refine to tol, vectorized', a per-RHS fallback for every multi-root failure, shared-block reuse with bounded memory — which answers our 13 Oct point that the per-root solve stopped at `fallback_tol` = 1000·tol; sunqm added a logging commit and a lint commit at approval. Not yet measured by us on B_127dd8c4ed or the labels case. Next: when it is merged and released, measure it on those two cases (`pr3384_check`), then the upgrade checklist; `refine_response` stays as the guard until then. *Status note (13 Oct 21:2x):* two of 20 refined APTs missed the 1e-6 bound after three batched rounds (B_1194d7a42a 1.1e-6, B_127dd8c4ed 2.1e-6); the diagnosis read 'solver' — batched rounds flat at 1.7e-6 → 2.1e-6, scipy GMRES on each of the twelve worst columns alone 2e-12 to 1.2e-11 (`probes/results_m1/apt_refine_install_2026-10-12/floor_B_127dd8c4ed/diagnose_floor.log`). **Built:** `refine_response(per_column=True)`, a per-column GMRES fallback for the columns still above the bound (installed on the labels server 13 Oct 09:22); both pass (9.4e-7 with 1 single-column solve, 8.8e-7 with 5). #3384 measured on B_127: it detects the stall but ends at 8.1e-5 (2.14.0: 8.2e-5), because its per-root solve stops at `fallback_tol` = 1000·tol (`pr3384_check.log`); reported on #2702 on the user's word (issuecomment-6146230747), asking whether the per-root solve could run to `tol`. jeanwsr asked for the extra cost or a repro script: `repro_2702.py` (standalone, counts operator calls and vectors) — water B3LYP 1.5e-6 → 9.3e-11 at 50 vs 38 operator vectors, benzene PBE unchanged (no fallback) in `repro_2702_small.log`; the 22-atom case runs (`repro_2702_large.log`); the reply goes out on the user's word. *Status note (12 Oct 13:4x):* on the user's word ('Ja, plaats het antwoord en sluit #3508') the reply is posted on #2702 (https://github.com/pyscf/pyscf/issues/2702#issuecomment-6123530151) and #3508 is closed in favour of #3384. Next: when #3384 is merged and released, the upgrade checklist; `refine_response` stays as the guard. *Status note (12 Oct 13:3x):* **pull request [pyscf/pyscf#3508](https://github.com/pyscf/pyscf/pull/3508)** opened 12:5x on the user's word ('Je mag de PR indienen als je wilt'): `solve_withs1` checks the true residual with the induced potential it computes anyway and solves once more on it (defect correction), with `test_cphf_residual` (fails without the change). Measured on master 52f5737 → #3508: labels case (benzene PBE/6-31G* Cartesian, (99, 590)) 5.5e-5 → 5.8e-8 (solve_mo1 298 → 392 s), the #2702 reproduction 6.4e-7 → 3.2e-8, water B3LYP 5.7e-6 → 4.0e-9. On full master the reproduction is already 6.4e-7 (2.14.0: 9.2e-5; master's `lindep` change since 2.14.0) — the comment's 'master does not fix it' was measured on the labels case, which master still misses in full (5.5e-5). **jeanwsr asked on #2702 (09:16 UTC) whether their open PR #3384** (per-RHS fallback inside `lib.krylov`) solves our problem; merged locally onto master and measured: labels case 5.4e-8 at 313 s, reproduction 1.9e-8 at 58 s, water B3LYP 1.5e-6 (inside their relaxed fallback_tol), water HF 3.9e-9. It solves it, in the solver itself, for every caller and cheaper than #3508. Draft reply (yes, numbers, close #3508 in favour of #3384) in `probes/results_m1/krylov_report_2026-10-12/reply_3384_draft.md`, waits for the user's word. Our `refine_response` stays as the guard (decision c). *Status note (12 Oct 10:5x):* **reported on pyscf issue #2702** (open since 2025, no reply before ours; https://github.com/pyscf/pyscf/issues/2702#issuecomment-6121024352) on the user's word ('Ja, doe beide maar'): a standalone reproduction (benzene PBE/6-31G*, default grid: requested tol 1.2e-7, true residual 9.2e-5; ~100 s), the tol/max_cycle insensitivity, master's #3334 overlaid (5.6e-5, not fixed — as its description says), the exact pieces, the Hessian's insensitivity and the APT's sensitivity, and one round of batched defect correction as a cheap fix (7.8e-8, APT 3.8e-5, ≈ 120 s on a 780 s Hessian); a pull request offered. Files: `probes/results_m1/krylov_report_2026-10-12/`. *Status note (12 Oct 09:3x):* the cause is the Krylov solver, not the XC terms the first text below names — see the addendum of `probes/results_m1/uks_apt_margin_2026-10-11/REGISTRATION.md`: h1 and the response kernel are exact, pyscf's solution misses its own system by 7e-5, GMRES on the same system (7e-14) brings the APT to the field route (5.9e-6 from 1.6e-4).

**Software:** pyscf 2.14.0 and master — `lib/linalg_helper.py::krylov` with many right-hand sides, as `scf/cphf.py solve_withs1` calls it for
the analytic Hessian's `solve_mo1` (all 3N directions at once); used by our route C (`corpus/apt.py`) and by pyscf-properties' infrared module.

**Finding:** for DFT the returned response misses its own equations by 1e-5 to 1e-4 (benzene B3LYP/6-31G*, (99, 590): 1.3e-4), whatever
`tol` and `max_cycle` say, without a warning; the solver stops on the norm of its last trial vector. The Hessian is insensitive (benzene
0.06 cm⁻¹ against the frozen-grid FD of the gradient: the labels are not affected); dipole derivatives contracted from the response are
not (benzene 4.3e-4 e against the field route, heights ≤ 0.6 %). Proven by GMRES on the same system (route C onto the field route); an earlier
attribution to the XC part was withdrawn. Measured in `probes/results_m1/uks_apt_margin_2026-10-11/` (REGISTRATION.md with addendum) and
`probes/results_m1/krylov_report_2026-10-12/`.

**What we built:** `corpus/apt.py refine_response` (batched defect correction, bound 1e-6), installed on the labels server 12 Oct 11:51
(TASKS 44 a); the route-C APTs written before it are recomputed (b); it stays as a guard after an upstream fix (c).

### 45 — pyVPT2's FD: HESSIAN consistency checks compare averaged numbers, so they always pass

**Group:** C, finding about third-party software, with a fix submitted. **Date:** 2026-10-13. **Status:** waiting-upstream. *Status note (3 Nov 07:5x):* philipmnel/pyvpt2#59 merged 19 Oct 2026 07:48 UTC by philipmnel; no release carries it (pyVPT2 v0.1.2 of September 2024 is the latest).

**Software:** pyVPT2 main 2eae571 (`assemble_quartic_from_hessians`, `check_cubic`, `check_quartic`), the `FD: HESSIAN` route.

**Finding:** the assembly averages the finite-difference routes into every element before the checks run: φ_iijj from the displacements
along i and along j, φ_ijk from those along i, j and k. The compared elements are then equal by construction and the checks print "No
inconsistencies found" — also on benzene (B3LYP/6-31G*, psi4 FD Hessians), where the two quartic routes disagree by a median of 22 cm⁻¹ and up
to 1,265 cm⁻¹ (issue #57, row 33).

**Change:** one route per element (φ_ijk[i, j, k] from the displacement along i, φ_iijj[i, j] from the one along j), the checks on the
independent routes, then the same symmetrisation as before: returned constants unchanged up to rounding (≤ 1.2e-10 cm⁻¹ in the test, tolerance
1e-9). Three tests. Branch `check-routes-before-averaging` (7cba69c) in `~/pyvpt2-fork`; text in
`GoalGathering/notes/Draft_2026-10-13_pyVPT2_PR_check_routes.md`.

**PR:** **philipmnel/pyvpt2#59**, opened 13 Oct on the user's word ('Ja, push en open de PR maar'); refs #57, which stays open (this fixes the
check, not the noise; our own QFF `src/dpir/qff.py` carries the two-route check and refuses a noisy force field). Maintainer Philip Nelson, a
one-person project; polite follow-up ≈ 27 Oct (TASKS, the software tasks row).

### 46 — pyscf's DFT grid is not invariant under the molecule's point group; `Grids.symmetry` is an unimplemented TODO

**Group:** C, finding about third-party software, with a fix designed (TASKS 55). **Date:** 2026-10-13. **Status:** pr-candidate (nothing
built; the user wants to understand it first: 'We gaan het waarschijnlijk wel doen, maar eerst moet ik het beter begrijpen').

**Software:** pyscf 2.14.0 `dft/gen_grid.py`: `gen_atomic_grids` builds one atomic grid per element in the laboratory axes, `get_partition`
translates it onto every atom of that element; `Grids.symmetry` (set from `mol.symmetry`) is documented as 'whether to symmetrize mesh grids
(TODO)' and not used.

**Finding:** the molecular grid has at most the octahedral group's operations (signed permutations of the axes), not the molecule's group.
For a hexagonal molecule a C₆ or C₃ image of a computed Hessian is therefore not the Hessian at the image geometry. Measured on the 21 Sep
benzene B3LYP/6-31G* set (99/590, `probes/results_m1/qff_symmetry_rebuild_dev_2026-10-13/image_errors.json`): image against computed
Hessian 3.0e-3 of the displacement signal (median of 14) for grid-compatible operations, 2.4e-2 (median of 82) for the others. Consequence
here: the quartic force field's pair saving fails (Δ_anh 0.56 / 1.06 cm⁻¹ against the direct set), while the method is exact on symmetric
model data (`tests/test_qff_symmetry_rebuild.py`).

**Fix designed (not built):** orient each atom's grid so that the molecular grid is invariant under the point group — the atomic grid of
one atom per orbit aligned with the atom's stabiliser (for PAH atoms at most C₂v, contained in the octahedral grid), the others obtained by
the group's operations; the Becke partition depends only on positions. Same points, no extra cost. Cannot serve an atom on a C₆ axis.
Tests planned: energy invariance under every operation, Hessian covariance, image errors at the noise floor for all operations.

**PR candidate:** implementing the TODO in `Grids` (orientation per atom from `mol.symmetry`'s operations), with those tests — only after
our own version passes on benzene, and on the user's word. Before drafting: re-check pyscf master and open issues/PRs for symmetric grids.

### 47 — a CCSD(T) atomic polar tensor by finite field, for pyscf-properties' infrared module

**Group:** B, own layer around third-party code, offered upstream later. **Date:** 2026-10-14. **Status:** pr-candidate (the user, 14 Oct:
'Ja' to listing it; to be proposed after anchor set three's read, on the user's word).

**Software:** pyscf-properties master, `prop/infrared` — infrared intensities for RHF, UHF, RKS and UKS through the analytic CPHF APT (rows
29, 40–42); nothing for coupled cluster. pyscf itself has CCSD(T) gradients (`grad/ccsd_t.py`) but no CC dipole derivatives.

**What we built:** `probes/cc_apt_field.py` (12 Oct 2026, lever 6): P[t, 3A+x] = −∂g_Ax/∂F_t by central differences of the CCSD(T) gradient in
a uniform field ±F along x, y, z — six gradients instead of the 6N of finite differences of the dipole. The field enters the core
Hamiltonian (+F·r per electron, −Z_A F·R_A for the nuclei) and, through `apt_field_route.field_hcore_generator`, the gradient's
core-Hamiltonian derivative (`int1e_irp`); the CC chain is `cc_dipole_capture._cc_with_lambda` (RHF → CCSD → (T) → the explicit (T) lambda,
then `grad.ccsd_t.Gradients(mycc).kernel(t1, t2, l1, l2, eris)`, the call pyscf/grad/test/test_ccsd_t.py makes). Since 14 Oct each field's
gradient is cached and reused on a re-run, and the CCSD/lambda cycle limit is 200 at unchanged tolerances.

**Validation (numbers with their counterparts):** water/6-31G against central differences of the relaxed CCSD(T) dipole, 1.8e-5 e
(`tests/test_cc_apt_field.py`); benzene against the E8 run's FD APT, 1.0e-4 e (line 1e-3); translation sum rule ≤ 1e-10 e on every anchor
so far, against ≈ 3e-4 for the dipole route; quinoxaline field against FD dipole 1.6e-4 e (anchor set three).

**PR candidate:** a function in `prop/infrared` (or a small `prop/apt_cc` module) taking a CCSD or CCSD(T) object and returning the APT by
finite field, with the water test against FD of the relaxed dipole and the sum-rule check. Before drafting: re-check pyscf-properties and
pyscf master for a CC dipole-derivative route, read their contribution guide, and keep the (T) lambda explicit (the lambda incident of 29
Sep). Size: one module of ≈ 150 lines plus tests; decided by the user.

### 48 — pyVPT2's GVPT2 polyad solver: an eigenvalue assignment that can raise KeyError, and polyads an interaction connects are never merged

**Group:** C, finding about third-party software, fixed upstream. **Date:** 2026-10-18. **Status:** waiting-upstream (merged 19 Oct 2026; not in a release yet).

**What.** pyVPT2 (main 2eae571, `fermi_solver.py`) builds the Fermi polyads of GVPT2 and diagonalises each one. Two things went wrong on S2's molecules. First, `Polyad.solve` gives each eigenvector to the state where it has its largest component (`np.argmax`); in a strongly mixed polyad of three or more states two eigenvectors can peak on the same state, so that state gets two eigenvalues, another gets none, and building the frequencies raises `KeyError`. Second, `fermi_solver` adds an interaction to every polyad that holds one of its two states but never merges those polyads; each is then solved as an incomplete Hamiltonian and a shared state takes the value of whichever polyad is solved last, without any error (in the issue's second example an overtone comes out at 1009.8 instead of 1018.3 cm⁻¹).

**Evidence.** Among S2's molecules (12–20 atoms) 7 of 14 had an interaction that connects two polyads (`GoalGathering/notes/Draft_2026-10-18_pyVPT2_polyad_issue_and_PR.md`; the S2 registration, `PreRegistration_2026-10-14_S2_Anharmonic_Shift.md`). The fix: `fermi_solver` merges every polyad an interaction touches (a new `Polyad.merge`), so each polyad is one connected group of states, solved once; `Polyad.solve` assigns eigenvalues to states one-to-one, each time taking the largest remaining squared coefficient, which gives the old answer whenever the largest components are already distinct. Two new tests in `pyvpt2/tests/test_polyad.py` fail on main and pass on the branch; with them the existing `test_polyad.py`, `test_fermi_solver.py` and `test_h2co.py` gave 10 passed (psi4 1.10.2); the other molecule tests were not run. Our S2 GVPT2 labels run on the fixed solver and record the solver file's sha256; our path reproduces pyVPT2's own H₂CO deperturbed and GVPT2 fundamentals to 5e-13 cm⁻¹ (`probes/results_m1/s2_anharmonic_2026-10-18/gvpt2_validation/`).

**Upstream.** Issue philipmnel/pyvpt2#60 and PR #61 (branch `polyad-assignment-and-merge`, eb353ab). Merged on 19 Oct 2026 at 07:38 UTC by philipmnel ('Fix looks good to me. Thanks!'), with no change requested; #60 closed; upstream main 1ccd185. The backport survey of 23 Oct (`tools/upstream_check.py backport`) found no commits by others on #61, so there is nothing to take back. The newest release is still v0.1.2 of September 2024 (GitHub release list, 1 Nov 2026): until a release, the fix is on main only.

### 49 — dxtb's exact pins on the tad libraries keep it below numpy 2

**Group:** C, finding about third-party software. **Date:** 2026-10-18. **Status:** pr-candidate in the register; the work was dropped on 30 Oct 2026 on the user's word ('Ja, sluit 137 en laat dxtb numpy 2 vallen'), nothing posted.

**What.** dxtb 0.4.0 and main 2070660 pin four helper libraries exactly in `setup.cfg`: tad-mctc 0.7.0, tad-dftd3 0.6.0, tad-dftd4 0.8.0 and tad-multicharge 0.5.0. tad-mctc 0.7.0 requires numpy below 2, so dxtb cannot share an environment with numpy 2; our laptop's Python 3.14 has numpy 2.5, so dxtb lives in an environment of its own. The newer tad releases agree on tad-mctc 0.8.0, which has no numpy pin: tad-dftd3 0.7.0, tad-multicharge 0.6.0, and tad-dftd4 from its `main` branch, because tad-dftd4's PyPI release 0.8.0 still pins tad-mctc 0.7.0.

**Evidence.** A trial environment `dxtb-np2` in WSL (numpy 2.5.4, torch 2.14.1, dxtb main with the newer tad set) hit one API break: tad-dftd3 0.7.0's `atomic_c6` no longer takes `chunk_size`, which dxtb's `classicals/dispersion/d3.py` passes. With that one line changed: test_classical 441 passed, test_coulomb 210 passed, test_singlepoint 262 passed, 913 in all (one test_singlepoint file ran past the 140 s window, without a failure). dxtb's other test groups were never run. These counts stand in the register row (commit 3f439a8a) and in TASKS 137; the trial's pytest output was not kept in the repository, so they cannot be traced further.

**Upstream.** The intended change was one dxtb PR (the four pins and the d3.py line), after an issue at tad-dftd4 asking for a release on tad-mctc 0.8.0, since dxtb cannot pin an unreleased branch. Neither was opened. The port was dropped because it brings us nothing: our WSL env `dxtb` (dxtb 0.4.0, numpy 1.26) computes everything the xtb route needs (obstacle ledger, 30 Oct 15:0x). On 1 Nov 2026 tad-dftd4's newest release is still v0.8.0 of 24 Mar 2026 (GitHub release list). Whoever takes it up again starts with the remaining test groups.

### 50 — dxtb's forces are wrong when a calculator meets a new positions tensor with the same values

**Group:** C, finding about third-party software, fixed upstream. **Date:** 2026-10-18. **Status:** waiting-upstream (merged 23 Oct 2026; not in a release yet).

**What.** Found while checking dxtb's GFN2-xTB against the xtb 6.7.1 binary for S2's xtb route. dxtb keeps caches for the classical terms, the interactions and the integrals, and reuses them when the positions have the same values (the integral driver's `is_latest()` compares values). `forces()` gets a new positions tensor on every call, and `energy()` builds the caches without a gradient graph. So after an `energy()`, or on a second `forces()`, autograd cannot see how the reused caches depend on the new tensor, and those terms are missing from the forces. A `reset()` in between gives the right answer. GFN1 is affected the same way, with both integral drivers, on 0.4.0 and on main 2070660.

**Evidence.** Water, force on z(O) in E_h/bohr (`GoalGathering/notes/Issue_Draft_2026-10-18_dxtb_forces_second_call.md`): the xtb binary −0.002972; a fresh calculator −0.002972; `energy` then `forces` +0.075518; `forces` twice +0.075518; `energy`, `reset()`, then `forces` −0.002972, 1e-16 from the fresh calculator. The fix sits in the `requires_positions_grad` decorator (`calculators/types/decorators.py`): when a method behind it gets a different tensor, it first clears the classical, interaction and integral caches, the ones `reset()` clears apart from the result cache, which is already keyed on the tensor's id; calls with the same tensor keep their caches, so repeated derivatives of one graph are not slowed down. A new regression test (`test/test_calculator/test_cache/test_positions_graph.py`, 6 cases: GFN1 with the PyTorch driver, GFN1 and GFN2 with libcint) fails on main and passes on the branch; 141 other tests passed locally (the calculator tests, the GFN1 and GFN2 gradient tests, and the Hessian, vibration and dipole-derivative tests); the rest of the suite was not run. Our own S2 path never depended on the fix: it builds a fresh calculator for every quantity, and keeps doing so until a dxtb release carries it.

**Upstream.** Issue grimme-lab/dxtb#277 and PR #278 (fork thebreadishard/dxtb, branch `reset-caches-new-positions`, 3cda67e), posted on 18 Oct on the user's word. The maintainer, marvinfriede, asked on 18 Oct at 17:50 'Thanks! Can this be merged?'; nobody here saw it for five days (TASKS 105, which led to a watch for comments on our threads). He merged #278 on 23 Oct 2026 at 18:12 UTC and closed #277 with it. The only other commit on the PR is pre-commit.ci's formatting, so there is nothing to take back. The newest dxtb release is v0.4.0 of 26 Mar 2026 (GitHub release list, 1 Nov 2026): the fix is on main only.

### 51 — pyscf's analytic Hessian does not pass its logger to the CPHF solver

**Group:** C, finding about third-party software, fixed upstream. **Date:** 2026-10-19. **Status:** waiting-upstream (merged 22 Oct 2026; not in a release yet).

**What.** In pyscf 2.14.0 (master 3d8a52be8), `solve_mo1` in `hessian/rhf.py` and `hessian/uhf.py` receives a `verbose` argument (`HessianBase.kernel` passes its Logger) but does not hand it on to `cphf.solve` / `ucphf.solve`; `gen_hop` in the same two files has a logger and does not pass it on either. The solvers then run at their default warning level, and the Krylov solver's 'krylov cycle … r = …' lines never reach the output, even at `verbose = 5` or higher. The fix is one argument: `solve_mo1` builds the logger and passes `verbose=log`, and `gen_hop` passes the logger it already has. No number changes.

**Evidence.** Found after the user decided on 19 Oct to switch on the libraries' own log levels rather than change their code (`probes/library_log.py`, TASKS 79): an S1-TZ optimisation had run 12 h without one log line on 18–19 Oct, and a slow run looked the same as a stuck one. On water every SCF cycle and every Hessian step timer reached the log at level 5; the CPHF iterations did not (`GoalGathering/notes/Draft_2026-10-19_pyscf_cphf_logger_issue_and_PR.md`). The new test `test_cphf_iterations_are_logged` in `hessian/test/test_rhf.py` and `test_uhf.py`: 2 failed on master, 2 passed with the fix; both test files in full, 12 passed (4 deselected by their slow markers). **Corrected 19 Oct ≈ 11:5x:** on acenaphthylene's TZ Hessian a 'vj and vk' timer appears once per CPHF iteration at level 5, so the stretch has a heartbeat; what is missing is the residual per cycle, the measure of convergence. The issue's second paragraph was edited to say so before anyone replied (the user's word). The gap showed again on 25 Oct: the watch flagged a cation run (fluoranthene⁺) as quiet for two hours while its python ran at 509 % CPU; its pyscf.log ended on 'UKS partial hessian 3474 s', inside the CPHF response (obstacle ledger 25 Oct 08:1x, TASKS 109).

**Upstream.** Issue pyscf/pyscf#3530 and PR #3531 (fork thebreadishard/pyscf, branch `hessian-cphf-logger`, 3342c336c), posted on 19 Oct at 08:4x on the user's word. Approved and merged into master by sunqm on 22 Oct 2026 at 00:34 UTC (merge 143946e35); #3530 closed with it. pyscf's newest release is still v2.14.0 of 18 Jul 2026 (GitHub release list, 1 Nov 2026), which is also our pin. Until a release carries the fix, our CPHF stretches show the per-iteration timer but no residuals, and their liveness is read from CPU time. When it is released: move the pin (state.sh's release watch, TASKS 47), and the correction above becomes history.

### 52 — pyscf's open-shell CCSD(T) gradient builds whole o³v³ and v⁴ arrays

**Group:** C, finding about third-party software, with a fix built and offered upstream. **Date:** 2026-10-23. **Status:** waiting-upstream (pyscf/pyscf#3547 merged 15 Nov 2026 01:11 UTC by sunqm, squash commit c424e2736a; #3548, submitted by the user on 27 Oct, merged 19 Nov 2026 13:13 UTC by jeanwsr, commit 705cbdc45; neither is in a release yet — TASKS 233). *Build notes (moved here from the register, 07:5x):* building (26 Oct 18:5x: step 1 of 4 — the blocked (T) lambda — on branch `uhf-t-blocked`, 17666a83; PR branches `uccsd-gamma2-outcore` and `uccsd-t-blocked-intermediates` ready on the fork (TASKS 134, 26 Oct 20:5x); step 4 — install() and the gradient checks — 5a8f729d, 26 Oct 19:4x (all four steps built; next: benzene⁺'s memory and time, then the C version); step 3 — UCCSD's γ2 with the v⁴ blocks out of core (`uccsd_gamma2_outcore.py`, pyscf's function with three marked changes) — 3ea45a8d, 26 Oct 19:3x; step 2 — the (T) densities γ1 and γ2 — 75df0b08, 26 Oct 19:2x; pyscf master 44313dfb4 unchanged, no open PR or issue)

**What.** In pyscf 2.14.0 (master 143946e35) the CCSD(T) gradient on a UHF reference forms whole tensors. The (T) lambda (`cc/uccsd_t_lambda.py`, `make_intermediates`) and both (T) densities (`cc/uccsd_t_rdm.py`) build `ijkabc` arrays of size o³v³ for four spin cases, and the UCCSD two-particle density (`cc/uccsd_rdm.py`, `_gamma2_intermediates`) builds whole v⁴ blocks; the UHF `_gamma2_outcore` in `uccsd_t_rdm` only calls the in-core function. The closed-shell path has none of this: it loops over blocks of virtuals and writes its v⁴ density to a file. One o³v³ array is about 22 GB for benzene⁺/cc-pVDZ (against 0.6 GB for one v⁴ array) and about 830 GB for acenaphthylene⁺, and the code holds several at once (`GoalGathering/notes/Design_Note_2026-10-23_UHF_CCSD_T_Gradient_Memory.md`). Benzene⁺ ran out of memory at 31.5 GB on 30 Sep, so with the stock code benzene⁺ is the largest cation within reach of any machine we have.

**What we built.** Four steps, each checked against pyscf before the next (TASKS 98): the blocked (T) lambda, equal to pyscf's to 1e-12 on three open-shell molecules (26 Oct 18:5x); the (T) densities γ1 and γ2; UCCSD's γ2 with the v⁴ blocks out of core (pyscf's function with three marked changes); and the install, with the gradient checked against central differences on H₂O⁺ and triplet water. The design note planned fused C kernels; what was built loops over blocks in Python (`probes/t_density_kernel/uhf_t_blocked.py`), and speed is a later choice (TASKS 136: pytblis first, a C kernel only if needed). Benzene⁺/cc-pVDZ's gradient: 7,017 s at a 6.08 GB peak under a 12 GB cap ((T) lambda 1,591 s, γ1 3,908 s, γ2 1,349 s; obstacle ledger 26 Oct 22:2x), so a cation Hessian fits the laptop. The same finite-difference check showed that 2.14.0's Krylov CPHF stops early for open shells (NO's gradient 1.5e-5 off; the closed-shell anchors 1.2e-8), so open-shell CC gradients also need a pyscf with #3334 (TASKS 132, 98).

**Upstream.** Checked before building (the user's condition): nothing changed on master and nothing open. Two PRs from master 44313dfb4, each with tests that fail before and pass after: A, `uccsd-gamma2-outcore` (step 3 and the UCCSD(T) out-of-core γ2), as #3547, and D, `uccsd-t-blocked-intermediates` (stacked on A), as #3548, submitted by the user on 27 Oct (`GoalGathering/notes/PR_Drafts_2026-10-27_pyscf.md`). An independent review on 26 Oct found three defects, all fixed with tests before submission: a division by zero for a spin block without virtuals (A), Python 3.10 forms in a project whose CI runs 3.9 (D), and a memory rule four times short for γ1 (D). On 1 Nov 2026 both PRs are open, review required, no comments (gh). Nothing of ours waits on them: the cation anchors wait for July 2027 or a pyscf release with #3334 (TASKS 98).

### 53 — geomeTRIC's primitive set at a planar three-neighbour centre follows the atom numbers

**Group:** C, finding about third-party software. **Date:** 2026-11-01. **Status:** done (no upstream action; an issue to geomeTRIC only on the user's word).

**What.** `makePrimitives` (geomeTRIC 1.1.1) adds every angle a–b–c, then, for each centre b with neighbours a < c < d, walks the permutations of (a, c, d) in sorted order and, at the first planar one (i, j, k), deletes `Angle(i, b, j)` and adds `OutOfPlane(b, i, j, k)`. At a planar centre that is the angle between the two lowest-numbered neighbours, so two writings of one molecule get different primitive sets (phenanthrene: 2–3 angles; 4–10 primitives differ over random orders, `probes/results_m1/v15_feature_order_2026-11-01/`).

**Is it right?** Yes, for geomeTRIC's purpose. The three angles at a planar centre sum to 2π, so one is redundant, and an angle has no first-order change when the centre leaves the plane, so the out-of-plane motion needs a coordinate of its own; any two of the three angles span the in-plane bending, so which one goes is arbitrary. An optimisation's minimum does not depend on the coordinate set, only its path. It mattered to us because rung B/C read the primitives as a representation (one feature row per primitive): TASKS 149.

**psi4's optking 0.5.0** (read in the `qc` env, `optking/addIntcos.py`): `add_bend_from_connectivity` adds every bend i–j–k (i < k) from the connectivity; out-of-plane coordinates are off by default (`include_oofp: bool = False`, `v1/optparams.py:660`) and turned on by `check_if_oofp_needed` only when one atom is bonded to all others (BF₃, CH₄); the out-of-plane motion of a ring atom is carried by the torsions through it. Its set is redundant and does not depend on the atom order.

**Our handling.** `m05/internal_coords.py` (merged 1 Nov, aa4d1d51): the `canonical` angle choice builds the primitives on the atoms in RDKit's canonical order and maps B back, with the dihedrals as cos φ (a symmetry image's raw dihedral at ±π changes sign). The principled alternative, Pulay's natural internal coordinates (Pulay et al. 1979; Fogarasi et al. 1992: at a planar centre the symmetric combinations 2α₁−α₂−α₃ and α₂−α₃ plus one wag), is order-free and symmetry-adapted by construction; it would change ΔF's basis, so it is TASKS 159, after v1.5's read.

**Upstream.** geomeTRIC is not part of pyscf (pyscf's `geomopt` calls it), so this is no pyscf candidate. For geomeTRIC an order-independent choice would only make optimisation paths reproducible across atom orders; a weak case, at most an issue.

### 54 — uutils' `mkdir` is not exclusive under concurrency

**Group:** C, finding about third-party software. **Date:** 2026-11-01. **Status:** done for our scripts (TASKS 163, closed 1 Nov); an issue to uutils only on the user's word.

**What.** Ubuntu 26.04 in WSL ships uutils coreutils 0.8.0 as `/usr/lib/cargo/bin/coreutils/mkdir`. A second `mkdir` on an existing directory fails as it should (exit 1), but two processes that call `mkdir` on the same new path at the same moment can both exit 0. Measured with two background subshells per trial, 200 trials each: both claimed in 81 on tmpfs (/tmp) and in 7 on /mnt/c (v9fs); with bash's own O_EXCL create, `(set -C; : > path)`, in none on either. GNU's `mkdir` is a single mkdir(2), which the kernel makes exclusive, so `mkdir dir || skip` is the classic shell lock; with uutils it is not one.

**Where it bit.** The water smoke of `probes/holdout_a_apt_run.sh` (1 Nov): both lanes computed the same molecule. No result was wrong (the second write replaced an identical file), but a real run would have spent hours twice.

**Our handling.** Claims are noclobber files. The two other `mkdir` locks, checked 1 Nov 16:2x: `tools/resume_laptop_jobs.sh` runs in Git Bash (GNU coreutils 8.32) and stays; `probes/mp2_rows_queue_ccx53.sh` ran on the CCX53 (GNU coreutils 9.4, Ubuntu 24.04; its queue done 7 Oct) and now claims with noclobber, because a new server on Ubuntu 26.04 would bring uutils.

**Upstream.** Known and fixed: uutils/coreutils#13970 (16 Aug 2026), fixed by bf423f3 ('mkdir: do not ignore EEXIST on non-recursive creation', PR #13986), released in 0.11.0; 0.8.0 maps any creation error to success when the path is then a directory (`Err(_) if path.is_dir() => Ok(())`), 0.11.0 only under `-p`. My first search (1 Nov) missed the closed issue. Ubuntu 26.04 still ships the bug (installed here 0.8.0-0ubuntu3; the update offered, 0.10.0-1ubuntu2~26.04.1, has it too); Launchpad bug #2171333 (18 Oct, status New, one affected user) asks for the backport. So no uutils issue; at most the user's 'affects me too' on Launchpad with this comment (draft, posted only on the user's word, from the user's Launchpad account):

> Also seen on Ubuntu 26.04 LTS under WSL2 with rust-coreutils 0.8.0-0ubuntu3. Two background subshells ran plain `mkdir DIR` on one new path, 200 trials per filesystem: both exited 0 in 81 trials on tmpfs and in 7 on a 9p mount (/mnt/c). With bash's noclobber create (`(set -C; : > FILE)`) as the lock, none of 200 on either. We found it when a smoke test of a two-lane job queue ran one job in both lanes. The 0.10.0 update offered for 26.04 still has the bug, so the backport of bf423f3 is what fixes it.

The user marked the bug 'affects me' on 1 Nov (16:4x); the comment was not posted. Launchpad's API still counted one affected user right after (it may lag).

### 55 — VPT2 in curvilinear internal coordinates from a stored quartic force field

**Group:** B, own layer. **Date:** 2026-11-04 (07:0x). **Status:** planned (the user: 'bouw optie 1 eerst als eigen module'); upstream only on the user's word, a pyscf-forge issue first.

**Why.** In rectilinear normal coordinates a methyl torsion's cubic and quartic constants are huge (4-methylimidazole: φ_iiii ≈ 19,600 cm⁻¹) and mostly cancel in the coupled fundamentals; zeroing them moves the CH3 bends by up to 5.9 cm⁻¹ (TASKS 156 (c)). In curvilinear coordinates the same couplings shrink 10–100-fold while the CH3 fundamentals move 0–4 cm⁻¹ (acetic acid, MP2/junTZ, Mendolicchio, Bloino & Barone JCTC 2022, PMC9753597). Running VPT2 in curvilinear coordinates on our stored force field decides whether decoupling or the coupled value is right for a hindered rotor (`reports/Methylrotor in anharmonische IR.md`, option 1).

**What.** From the semi-numerical force field we already store (the reference Hessian and the ±q displaced Hessians; for 4-methylimidazole the 61 of `probes/results_m1/s2_anharmonic_2026-10-18/s2/B_151c8ce719/G/hess/`), re-express the potential in curvilinear internal coordinates (bonds, angles, dihedrals; geomeTRIC's primitives give first and second derivatives with respect to Cartesians, third derivatives are ours if the quartic terms need them), build the coordinate-dependent kinetic term (the G matrix and its expansion, with the pseudopotential term), and run VPT2/GVPT2 with the expressions of our existing code. No new electronic-structure calculations.

**Dated addition, 4 November 2026 07:1x — the engine is Psience (the user: 'Ja, pak het zo aan met Psience').** The upstream search before writing our own found Psience (`pip install mccoygroup-psience`, 1.6.1 of 2 Nov 2026, MIT, McCoy group): VPT2 with an `internals` option (a Z-matrix), explicit kinetic and pseudopotential terms, and a partial quartic expansion as input (a Gaussian fchk or tensors in dimensionless normal modes). Whether it transforms the derivatives and expands the G matrix itself is to be shown on water. Our code is then only the bridge (stored Hessians → Psience's input) and route B (the Mendolicchio, Bloino & Barone scheme: displaced Hessians along curvilinear normal coordinates, 61 for 4-methylimidazole, ≈ 2 h on the laptop) as the second route; the stored records hold energies and Hessians, no gradients — the displaced gradients follow from the force field. Steps: (1) Psience in its own environment, its own water example; (2) water from our force field, Psience Cartesian against `probes/qff_from_hessians.py`, then Z-matrix against Cartesian; (3) 4-methylimidazole Cartesian (reproduces the 5.9 cm⁻¹), then Z-matrix with the torsion a dihedral. Upstream: a pyscf input route to Psience may fit better than a VPT2 module in pyscf-forge.

**Dated addition, 4 November 2026 07:4x — built and read.** `probes/psience_vpt2_bridge.py` hands our stored Hessians to Psience as mixed derivatives along its own modes (T = A⁺ ∂x/∂Q′ must be diagonal or the script stops), with our projected Hessian and Psience's unprojected modes (its own trans/rot projection leaves a −2.4 cm⁻¹ 'mode' on water: a finding to report upstream on the user's word). Water and 4-methylimidazole reproduce our VPT2 (Coriolis aside: TASKS 174, our error); Z-matrix equals Cartesian within 0.01 cm⁻¹; the decoupling test (TASKS 173, ledger 4 Nov) does not decide. Environment: WSL `~/psience` (not yet in `tools/freeze_environments.py`).

**Checks before any read.** (1) A rigid molecule (water, then benzene) gives the same fundamentals in both coordinate sets within our route noise — the two-route rule; (2) the reference implementation's published acetic-acid numbers, where the force field can be rebuilt cheaply, or the closest case we can compute; (3) the existing rectilinear result of every molecule is reproduced when the curvilinear path is switched off. The upstream test or paper each formula follows is cited in the code.

**Upstream.** pyscf-forge would be the home (pyscf Hessians, new features go to forge); pyscf has no VPT2 yet, so a VPT2 module with this option is the offer. An issue drafted first, posted on the user's word. pyVPT2 (BSD-3, one maintainer, last release Sep 2024, rectilinear only) is the alternative.

### 56 — pyscf's CPU DFT Hessian has no XC grid response

**Group:** C, finding about third-party software; a port is a PR candidate (TASKS 202). **Date:** 2026-11-12. **Status:** pr-candidate; a question on pyscf#3437 first, only on the user's word.

**What.** pyscf's CPU RKS/UKS Hessians (and their density-fitted classes) leave out the derivative of the DFT quadrature weights in the XC terms. `Hessian.grid_response` was settable and never read (pyscf#3437, 7 Sep 2026). PR #3502 (merged 14 Oct, in 2.15.0) makes `grid_response=True` raise NotImplementedError; the term itself is still missing. Only the VV10 path in `hessian/rks.py` carries weight derivatives (`get_dweight_dA` on `libdft.VXCbecke_weight_derivative`). gpu4pyscf implements the whole term behind the same flag (PR #533, Nov 2025; water/B3LYP max|H t| 3.6e-11 at every grid level, gpu4pyscf#842).

**Where it bites us.** Every analytic label Hessian (pyscf 2.14.0, grid (99, 590) unpruned). Measured on `H_raw` (12 Nov): D_ac28161d06 B3LYP max|H t| 8.7e-5 Eh/bohr², rigid-translation curvature up to 10.9 cm⁻¹; ωB97X 7.0e-4, up to 24.2 cm⁻¹; benzene B3LYP 4.4e-5 (5.6 cm⁻¹), ωB97X 4.9e-4 (22.2 cm⁻¹). D_ac28161d06's B3LYP butterfly at −9.5 cm⁻¹ lies inside that noise (TASKS 49). The vibrational part of the error and the corpus-wide spread are not yet measured (TASKS 201).

**Our handling.** For a decisive curvature: finite differences of analytic gradients with `grid_response=True` (pyscf's own reference in `hessian/test/test_rks.py: finite_diff`; `tools/finite_diff.py` as hardened in 2.15.0 by #3428), on 2.15.0, which also fixes saturated grid-response derivatives (#3525). No change to existing labels before TASKS 201's measurement.

**Upstream.** A CPU port fits pyscf: the flag, the VV10 precedent and gpu4pyscf's implementation exist, and #3437 named the port its preferred fix. Shape in stages: a C kernel for the weights' second derivative; RKS LDA/GGA (energy second-derivative term and Fock first-derivative term), tested by translational invariance and against `finite_diff`; then meta-GGA, UKS, DF. Large (gpu4pyscf's: +2,950 lines). Before any code: CONTRIBUTING, the AI policy, and the maintainers' view on #3437.

### 57 — pyscf's grid-response gradient is not blocked over grid points

**Group:** A (our module) and C (finding about pyscf). **Date:** 2026-11-12. **Status:** in use in `probes/butterfly_fd.py`; a PR candidate beside row 56 (TASKS 202), only on the user's word.

**What.** pyscf 2.15.0 `grad/rks.py` `get_vxc_full_response` loops over `grids_response_cc(grids)`, one item per atom, and calls `eval_ao` (deriv 2 for a GGA) on all of that atom's grid points; `grids_response_becke` builds `dpbecke` (natm, natm, 3, ngrid) on the same points. Neither looks at max_memory. At an unpruned (150, 974) grid one atom has 146,100 points: for D_ac28161d06 (38 atoms, nao 388, 6-31G*) about 4.5 GB for the AO array and 5.1 GB for `dpbecke` (estimates from the shapes).

**Where it bit us.** TASKS 49's option 3, the grid-response gradients at (150, 974): the cgroup OOM killer at 9,216 MB (10:50) and at 12,288 MB (11:08) on 12 Nov, both at the first fine-grid gradient.

**Our change.** `modules/05_support_predictor/corpus/grid_response_blocked.py`: the same partition code (pyscf's, Apache-2.0, line for line) and the same sums, with each atom's grid split into blocks sized from max_memory (`block_size`); `blocked_grid_response()` swaps it in for pyscf's function inside a `with` block. LDA and GGA, closed shell, Becke and Stratmann partitions; anything else raises. `tests/test_grid_response_blocked.py` (6 passed, pyscf 2.15.0): the gradient against pyscf's on displaced water at (50, 194), B3LYP and LDA, with one block per atom and with blocks of BLKSIZE = 56, max difference < 1e-10 Eh/bohr; the weights and weight derivatives per atom against `grids_response_cc` within 1e-14.

**Upstream.** A small, self-contained PR: block the per-atom loop in `get_vxc_full_response` (and the UKS, MGGA and NLC variants) by max_memory, as `get_vxc` already does through `block_loop`. It belongs with row 56's port, which needs the same blocking.

### 58 — pyscf's second-order solver inherits a threshold it cannot reach

**Group:** C, finding about third-party software. **Date:** 2026-11-14. **Status:** pr-candidate (TASKS 217); a report draft, posted only on the user's word.

**What.** `mf.newton()` copies the caller's `conv_tol_grad`, and `SecondOrderSCF.kernel` passes it on. A tight value set for the DIIS run (ours: 1e-8) makes the solver spend its whole budget above its own stall floor: 50 macro iterations and 2.8 h on a 60-atom molecule, then a failure on a run converged to 4e-11 in energy.

**Our handling.** Fixed on our side (commit 3e9f546f). **Upstream.** The smallest honest offer is a note in the newton docstring and `examples/scf/22-newton.py`; a warning when `conv_tol_grad` is below sqrt(conv_tol) would be the larger one.

### 59 — pyscf 2.15.1's source distribution cannot be built

**Group:** C, finding about third-party software. **Date:** 2026-11-17. **Status:** pr-candidate (TASKS 256); an issue draft, posted only on the user's word.

**What.** `pyscf-2.15.1.tar.gz` lacks `pyscf/lib/libxcfun.patch`: pip clones libxcfun and then fails at the patch step (aromir's CI run 44060264945, all three macOS arm64 jobs, which have no wheel). Every build from the sdist fails; Linux, Windows and macOS x86_64 install a wheel and do not see it. No report found in pyscf's issues.

### 60 — analytic nuclear gradients for restricted DF-MP2

**Group:** B, own code filling a gap upstream. **Date:** 2026-11-26 (draft), 2026-12-02 (submitted). **Status:** pr-open, https://github.com/pyscf/pyscf/pull/3711 (opened by the user on 2 Dec, head `0b195a33f`, branch `df-mp2-grad-v2` of his fork). *Status note (16 Dec 20:0x):* **approved by jeanwsr, 16 Dec 10:45 UTC**; head `40160a218` (four commits, 9 files, +911/−2), its CI 9 of 9 green; waits for a maintainer's merge. On jeanwsr's two suggestions of 4 Dec: the relaxed density was added in this PR (5 Dec, `40160a218`: `make_rdm1_relaxed` and `dip_moment()` on the MP2 and DF-MP2 gradients; density against `dfmp2_native` 1.1e-8, dipole against finite fields ≤ 2.7e-8 a.u.), the SCS-MP2 gradient goes to a later PR (TASKS 373; the user's reply of 5 Dec, 11:56 UTC).

**What.** `DFMP2.nuc_grad_method()` and `DFMP2.Gradients()` raised `NotImplementedError`. New `pyscf/df/grad/mp2.py` in the shape of `df/grad/ccsd.py` (#3426): the three-index integral and metric derivatives instead of the four-index ERI derivatives, the two-particle density kept in three-index form and contracted per block of auxiliary functions; RHF reference, frozen orbitals, a separate fitting basis, DF or conventional SCF, `only_dfj`, the scanner, symmetry, Cartesian GTOs, ECPs and QM/MM charges. 17 tests (47 in the four neighbouring files) and an example.

**Validation.** Against central differences of pyscf's own energy, water, 1.5e-7 Eh/bohr at worst on every option; a second route inside pyscf 6.0e-14; against psi4 1.11's DF-MP2 gradient, full Hessians within 0.023 cm⁻¹ (pyridine, ano-pVQZ), 0.001 (thiazole), 0.005 and 0.004 (furan, ano-pVQZ and cc-pVTZ). Speed: equal to psi4 in cc-pVTZ, four times faster in ano-pVQZ through libcint. In production as our MP2 basis step (TASKS 340).

**Review.** Seven independent reviews in all, the last two on 2 Dec before submission: an upstream-style review found that `Gradients()` raised `TypeError` in a fresh interpreter (our runs and tests all used `nuc_grad_method()`), fixed in `0b195a33f`; the final review was green. TASKS 321.

### 61 — the Basis Set Exchange's ano-pVTZ holds the double-zeta set

**Group:** C, finding about third-party data. **Date:** 2026-11-26. **Status:** pr-candidate (TASKS 326); a report draft, posted only on the user's word.

**What.** The files served as ano-pVDZ and ano-pVTZ for H, C and N have the same content (H [2s1p], C and N [3s2p1d]); a triple-zeta member would be C [4s3p2d1f]. The ano-pV5Z file gives hydrogen the quadruple-zeta shape. Found with `probes/results_m1/cc_ideas_2026-11-26/basis_family_check.py`. Not checked: other elements, the Exchange's issue list.

### 62 — pyscf uses a basis file given by its path for an element it does not hold

**Group:** C, finding about third-party software. **Date:** 2026-11-26. **Status:** pr-candidate (TASKS 329).

**What.** `gto.M(atom=water, basis=<NWChem file with H, C, N>)` built 43 functions in pyscf 2.14.0 without an error; psi4 refused the same case. Not looked at yet: which functions oxygen got, whether master does the same, an existing issue.

### 63 — pyscf's DF-RHF gradient crashes for only_dfj without the auxiliary response

**Group:** C, finding about third-party software. **Date:** 2026-11-27 (found by the reviewer of row 60's draft). **Status:** pr-candidate (TASKS 323).

**What.** `df/grad/rhf.py::get_jk` reaches `numpy.zeros_like(vj.aux)` when no auxiliary response was computed: `AttributeError: 'numpy.ndarray' object has no attribute 'aux'` (water, 6-31G). The plain DF-RHF gradient fails the same way, so it is upstream's and older than row 60. Reproduced by the reviewer only.

### 64 — pyscf's DF-MP2 scanner kept the first geometry's orbital energies

**Group:** A (our fix) and C (finding). **Date:** 2026-11-27. **Status:** done — pyscf/pyscf#3687 merged on 30 Nov (approved by jeanwsr 28 Nov).

**What.** `MP2_Scanner.__call__` updated `mo_coeff` and `mo_occ` but not the DF classes' own `mo_energy`, so every geometry after the first used the first one's orbital energies (water, 6-31G: −6.3e-4 Eh; DF-UMP2 5.2e-4). Three lines and a test. Found while drafting row 60, whose scanner needs it. TASKS 322 (closed).

### 65 — cphf.solve ends above its default tolerance

**Group:** A (our fix) and C (finding). **Date:** 2026-11-27 (found), 2026-12-02 (fix and submission). **Status:** pr-open — issue https://github.com/pyscf/pyscf/issues/3707 and pull request https://github.com/pyscf/pyscf/pull/3708 (both opened by the user on 2 Dec; CI of 3708 green).

**What.** `cphf.py`/`ucphf.py` pass `lindep = max(tol**2, eps)` to `lib.krylov`, whose iteration stops when a trial vector's squared norm is below `lindep` — a norm of 1.5e-8, above the default tol 1e-9 — and the restart of #3384 met the same absolute thresholds at once, so it did nothing for a small residual. Every MP2 gradient printed the warning (water to naphthalene; all 42 of pyridine in ano-pVQZ).

**Our fix** (branch `cphf-krylov-lindep-floor`, `b7c92062f`): the restart solves for the residual scaled to unit norm; in the per-root fallback the first direction is tested relative to the residual, a singular projected system leaves the root to the fresh solve, and `innerprod` is cut to the trial vectors (a `ValueError` on master). Not the floor: lowering it to eps² was rejected by its reviewer (junk vectors, raises on multi-RHS problems). Measured: water RHF MP2 z-vector 1.2e-8 → 4.7e-10; 6720 synthetic cases within tolerance 3222 → 5612, exceptions 512 → 182, none new; molecules toward instability, RHF z-vectors above tol 68 → 15. It reduces, it does not guarantee; `restart=2` offered as the maintainers' choice. Four independent reviews. Related: row 44 (#3384). TASKS 341, 332.

### 66 — pyscf's UCCSD gradient drops its orbital-response solver's convergence

**Group:** C, finding about third-party software. **Date:** 2026-12-01 (found while building row 67). **Status:** pr-candidate (TASKS 361).

**What.** `grad/uccsd.py` takes `ucphf.solve(...)[0]`; when the Krylov solver stops above its tolerance it warns and the gradient goes on. Seen on master 307b0c86b, 6-31G: water⁺ 5.0e-9, triplet water 1.2e-8, NO 1.2e-7 against 1e-9 asked — harmless there (gradients right to 1.4e-7), not bounded in general. Row 65's fix lowers these residuals; whether the closed-shell `grad/ccsd.py` does the same is not read.

**Our handling.** `open_shell_cc.response_residuals` measures the residual with one more operator application and refuses above 1e-6.

### 67 — an open-shell UHF-CCSD(T) anchor point, with ROHF energies as the second route

**Group:** B, own layer around pyscf. **Date:** 2026-12-01. **Status:** done, on branch `open-shell-anchors` of our repository (nine independent reviews; merged after the training run `v14_final` ends).

**What.** `probes/open_shell_cc.py`: the UHF-CCSD(T) gradient and relaxed dipole for one point, with refusals (spin contamination, the lowest UHF orbital-Hessian eigenvalue, the measured CPHF residual of row 66); `probes/open_shell_second_route.py`: ROHF-CCSD(T) energies along the modes against the UHF Hessian. Validated: gradient against finite differences water⁺ < 1e-8, NO 1.4e-7; dipole against a finite field 1.9e-8; ROHF − UHF frequencies on water⁺ −0.04/−0.04/−0.02 cm⁻¹.

**pyscf behaviour found on the way** (not a bug report; documented in `reference-pyscf-open-shell-pitfalls`): `cc.UCCSD(rohf).kernel(eris=eris)` skips the rotation to semicanonical orbitals that `kernel()` without `eris` makes (#3651), so the (T) is computed on unrotated orbitals (water⁺ 6e-7 Eh, NO 7.5e-5 Eh), with a warning only at higher verbosity. Our seventh reviewer caught it in our first version.

### 68 — an open-shell (UHF) variant of our DF-MP2 gradient

**Group:** B. **Date:** 2026-12-01. **Status:** planned, held (TASKS 356): the literature shows UMP2 is the weak link for radicals, so it waits for TASKS 358's test of the MP2 step (UMP2 against OMP2) on cations. psi4 1.10.2 has DF-OMP2 gradients with a frozen core for UHF and ROHF references (water⁺ 4.3e-10 against its own finite differences).

### 69 — the open-shell (T) lambda and densities in C

**Group:** B, own C code for pyscf's blocked open-shell (T) (`cc/uccsd_t_blocked.py`, our #3546–3548). **Date:** 2026-12-01. **Status:** planned (TASKS 359): designed in `GoalGathering/notes/Design_2026-12-01_UHF_T_C_Kernels.md`, not written. Profile: benzene⁺/6-31G 789 s on the blocked route, γ1 68 % of it, einsum/reshape overhead dominant. Upstream candidate once written and measured.

### 70 — the CCSD(T) gradient step holds far more memory than its limit

**Group:** A, our own C pass around pyscf's CCSD(T) gradient. **Date:** 2026-12-01. **Status:** planned (TASKS 346): a code read, no change yet.

**What.** One CCSD(T)/cc-pVDZ gradient of pyrene (274 functions, `max_memory` 10000) needed more than 31.5 GB on anc3 (killed in the gradient contraction). In `t_density_fast.py`: `prepare` holds the unpacked `ovvv` and `vvop` together; `fused_kernel` keeps the (T) increment `dovvv` in a cache until the gradient ends; `_gamma2_outcore` reads pyscf's `dovvv` whole and adds the increment in memory — three o·v³ arrays at once. Where pyscf's own blocking is the cause it becomes a PR candidate.

### 71 — an analytic ROHF-CCSD(T) gradient

**Group:** B. **Date:** 2026-12-02. **Status:** planned (TASKS 366), after the open-shell pilot: a design note first, then the user's word on building it.

**What.** pyscf has no CC gradient on ROHF, Kohn–Sham or Brueckner orbitals (`grad/uccsd.py` refuses a non-canonical Fock); neither have psi4 nor Gaussian 16 for ROHF-CCSD(T) (energies only; note `Research_Note_2026-12-02_Open_Shell_Packages_And_Pilot_Word.md`). Needed: lambda and densities with the occupied–virtual Fock block, the semicanonical rotation's response, the orbital response in the ROHF parametrisation, a (T) density that holds for it. For the method: Watts, Gauss and Bartlett (1993, DOI to be looked up), psi4's ROHF-CCSD gradient without triples as the counterpart for the CCSD part.

### 72 — QM/MM point charges added before density_fit() are dropped from the gradient

**Group:** A (our fix) and C (finding). **Date:** 2026-12-02. **Status:** pr-open — issue https://github.com/pyscf/pyscf/issues/3709 and pull request https://github.com/pyscf/pyscf/pull/3710 (opened by the user on 2 Dec; CI green).

**What.** `qmmm.add_mm_charges(mf, ...).density_fit()` gives the class `(_DFHF, QMMM…)`, so `_DFHF.nuc_grad_method` answers and the charges' terms are lost: 4.0e-2 to 4.5e-2 Eh/bohr on water with one charge for RHF, UHF, ROHF, RKS and UKS, at an unchanged energy, also on release 2.14.0. Found when a test with point charges was added to row 60.

**Our fix** (branch `qmmm-density-fit-order`, `2957eef66`): `QMMMSCF.density_fit` undoes the QM/MM wrapper, fits, and wraps again, as the class's `to_gpu` does; two tests. A first version that also refused `QMMMSCF.Hessian` was dropped: it broke UKS-reference UCASCI gradients with charges. Two independent reviews.

### 73 — further faults in pyscf's QM/MM wrapper

**Group:** C. **Date:** 2026-12-02. **Status:** pr-candidate (TASKS 368, and the 'not fixed' list of #3709).

**What.** Seen once each on master 307b0c86b by the reviewers of row 72: `add_mm_charges(mf.newton())` ignores the charges in the SCF energy while its gradient contains them; `qmmm_mf.to_ks()`/`.to_hf()` drop the charges, `.to_ghf()` then `kernel()` raises; `mf.Hessian()` of any QM/MM SCF lacks the charges (1.3e-1 Eh/bohr² against 1.7e-6 without); `newton().density_fit()`, `df_jk.density_fit(mf)` called directly and `sgx_fit` still lose the gradient; the periodic `qmmm/pbc/itrf.py::QMMMSCF` behaves like row 72. Scripts in `probes/results_m1/pyscf_dfmp2_pr_checks_2026-12-02/review_qmmm_df/`.

### 74 — DF-CCSD's Gradients() alias points to the conventional gradient

**Group:** C. **Date:** 2026-12-02 (found by the reviewer of row 60's fixes). **Status:** pr-candidate (TASKS 369).

**What.** `cc/dfccsd.py` defines `nuc_grad_method` (the DF gradient) but not `Gradients`, which is inherited from `ccsd.CCSD` until `import pyscf.df.grad.ccsd` installs the DF class; before that the two differ by 3.9e-6 Eh/bohr on water/6-31G. The same mechanism as the one fixed in row 60; the fix is `Gradients = nuc_grad_method`. Script `probes/results_m1/pyscf_dfmp2_pr_checks_2026-12-02/review_style2/a5_dfccsd.py.txt`.

## How to use this ledger

- Add a row the day a change is made; never after the fact from memory.
- **Python versions (3 Oct 2026, the user: 'Zet die regel maar in het software-ledger'):** per environment the newest Python the heaviest dependency supports, pinned, and raised only at a rebuild of that environment — never mid-run, because the gate-1 stamps and the running jobs belong to the environment they were made in. Standing 3 Oct 2026: Windows system 3.14.6 (torch 2.14, rdkit; modules 05/06), `.venv` 3.13.9 (LangGraph; module 07), WSL `qc05` 3.12.14 (our pyscf branch, anchors, gate 1), conda `qc` on the servers 3.11/3.12 (psi4 1.11). Compatibility checked: psi4 1.11 has conda-forge builds for 3.10–3.14 on Linux; pyscf we build from our branch (its CI tests 3.14 on macOS); torch and rdkit run on 3.14 here; pyscf has no Windows build beyond conda-forge's 3.11, which does not matter (Windows is not a compute platform for us). At the next rebuild (new server or the PC) the chemistry environments go to 3.14, gate 1 on water after it; 3.14 is the newest series today (3.14.8).
- When upstream carries our fix (merged pull request, or master was ahead of us), the next environment rebuild moves to that upstream version and drops the
  local patch; the swap is recorded in the row. Never mid-run: the environments under running anchors and the gate-1 stamps stay as they are (3 Oct 2026).
- **Upgrade checklist (11 Oct 2026, the user: pyscf may publish releases during the project, some with our pull requests in them).** `state.sh`
  shows the newest PyPI release of pyscf and pyscf-forge against the pinned versions (`tools/upstream_releases.py`). A newer release:
  (1) read its changelog for our pull requests and for changes to the calls we use (Hessians, CPHF, grids, CC gradients, dip_moment);
  (2) build it in a new environment beside the old one — the running jobs and the corpus layer in progress stay on the old one;
  (3) in the new environment run upstream's tests of the modules we call and our own two-route checks against their saved numbers: gate 1 on
  water, route C on water and benzene (`probes/apt_route_c_probe.py`, limits in its file), the analytic Hessian against the saved one, and
  `tests/` in WSL; (4) for every waiting-upstream row the release closes, remove our patch or fallback and keep a test that upstream now
  behaves; (5) record the move in the row and in the environment listing (`tools/freeze_environments.py`). One corpus layer is computed with
  one version: a layer started on the old environment finishes on it.
- Before proposing any PR: re-check the upstream `master` (the fix may exist), write a minimal test, and
  follow the project's contribution guide. The user decides which to submit and when; nothing here commits
  us to anything.

**Dated note, 21 September 2026 (benzene run on hel1-14, `probes/results_vpt2/benzene_b3lyp_631gs_vpt2*.md`).** pyVPT2 0.1.2 gives unusable fundamentals for a symmetric top: exactly degenerate pairs split asymmetrically and an accidental near-degeneracy (a1g/b1u, 0.7 cm⁻¹) produces shifts of −217 cm⁻¹; a polyad rerun with `FERMI_K_THRESH 0` does not repair it. Required before benzene/coronene are scored: a degenerate-mode treatment (symmetric-top VPT2 formulas, or the Mills/Aliev–Watson degenerate case) or another VPT2 engine on the same quartic force field (the 61 Hessians are cached). Own change or replacement to be decided after 28 September; `vpt2_benzene.py` gained `--fermi-k-thresh`, `--fermi-omega-thresh`, `--tag` (21 Sep, no package change).

**Update 21 September 08:2x (the user, 07:5x: "Doe de kwaliteitscontrole op de PR's en dien ze dan in").** Row 15: #212 quality control passed (clean pyscf 2.14 environment, branch built from source, `pytest -q pyscf/lno/test` 5 passed in 183 s) → **ready for review**. Row 16: pyVPT2 branch pushed to the fork; upstream suite with the change 27 passed / 10 skipped; real-data replay prints the independent assembly's numbers (22.40 / 107.04 / 1264.46) → issue [philipmnel/pyvpt2#57](https://github.com/philipmnel/pyvpt2/issues/57), PR [philipmnel/pyvpt2#58](https://github.com/philipmnel/pyvpt2/pull/58), 09:3x. **Row 17 (new):** pyscf-forge `setup.py` — `-DPYSCF_SOURCE_DIR` passed from the build interpreter, because `pyscf/lib/CMakeLists.txt` otherwise asks the first `python3` on PATH and, from a non-activated environment, resolves the checkout's own `pyscf/` namespace directory (configure fails on `config.h.in`); four-case build check on hel1-14 → [pyscf/pyscf-forge#213](https://github.com/pyscf/pyscf-forge/pull/213). Row 12 closed: upstream's shipped LNO tests already call `stability_jacobi(return_status=True)` and pass on pyscf 2.14.

**Rows 15–16, 21 September 2026 (upstream, prepared; the user holds submission until the cover text and quality control are discussed).** 15: pyscf-forge `lno/lnoccsd.py`, our engine patches 1–2 as an upstream PR — pyscf/pyscf-forge#212, opened 07:2x, **converted to draft 07:3x**; patch archived as `probes/patches/pyscf_forge_lno_pyscf214_numpy2_compat_2026-09-21.patch`. 16: pyVPT2 `quartic.py` route-consistency report before averaging, docstring, tutorial DISP_SIZE guidance, three synthetic tests (pass) — local fork branch `quartic-route-consistency`, **not pushed**; patch archived as `probes/patches/pyvpt2_quartic_route_consistency_2026-09-21.patch`. Quality-control list and draft texts: `notes/PR_Drafts_2026-09-21_Upstream_Fixes.md`. Local correction pending: our `stability_jacobi()[1]` edit in the `__main__` block of `lnoccsd.py` is wrong for pyscf 2.14 (harmless, demo code) — revert.

**pyscf 2.15.0 released, 5 November 2026 (11:2x; GitHub release v2.15.0, 05:34 UTC, PyPI the same day) — upgrade checklist step 1.**
The release notes carry eight of our rows' upstream fixes: #3469 (the (T) lambda solved when no multipliers are given; row 31), #3470 (the C
kernels for the RCCSD(T) lambda and density intermediates; row 21), #3477 (relaxed CCSD/CCSD(T) dipoles from the gradient object; row 27), #3507
(the Hessian symmetrised in harmonic analysis; row 43), #3531 (the Hessian's logger passed to CPHF; row 51), #3545 (empty shell blocks in the MP2/CC
gradients; row 36), #3384 with #3549 and #3334 (the Krylov CPHF fixes; row 44, TASKS 164) and #3387 (the mixed-spin block of the UCCSD(T) response
density; row 20). Not in it: #3546 (row 35) and #3547/#3548 (row 52), still open; nothing for row 46 (the grid's symmetry). Two additions bear on
our routes: analytic gradients for DF-CCSD and DF-CCSD(T) with auxiliary-basis response (#3426), and the finite-difference Hessian's convergence
checks (#3428). Steps 2–5 are not started: the running jobs and the corpus layer in progress stay on 2.14.0 (anchor_oop_checks in WSL, the labels
and S2b servers), and the new environment is built beside the old one only on the user's word (TASKS 164). The rows keep their status until that
rebuild records the move.

**pyscf 2.15.0, step 2 done: `~/qc215` beside `~/qc05` (5 November 2026, 11:3x; the user: 'Bouw de 2.15.0-omgeving naast de oude').**
Built by the new `tools/build_env_beside.py` (20 tests): qc05's own interpreter (uv CPython 3.12.14, the symlink target of `~/qc05/bin/python`) and
qc05's live `pip freeze`, installed pin for pin with `--no-deps`; two changes only, so a difference in step 3 belongs to pyscf: pyscf 2.14.0 →
2.15.0, and pyscf-forge 1.1.1 left out (PyPI's 1.1.1 predates #212, so its LNO still calls the six-argument DF vvvv routine, row 1; it also brings
the MC-PDFT dipoles `pyscf/prop/dip_moment` and `trans_dip_moment`, which nothing of ours imports). Checks passed: `pip check`; the target's
`pip freeze` equals the 21-pin plan; pyscf, `pyscf.cc.ccsd_t_lambda_slow`, `pyscf.grad.ccsd_t`, `pyscf.hessian.rks`, `pyscf.hessian.thermo`,
pyscfad and geometric import. `pyscf.prop.infrared` is in neither environment: it comes from the `~/pyscf-properties-master` checkout
(`probes/upstream_infrared.py`). Listing `environments/wsl-qc215.txt`; qc05's listing was stale since its 3 Oct freeze (geometric 1.1.1,
networkx 3.7 and six 1.17.0 installed later without a refreeze) and is refrozen. qc05 was only read. For step 3: gate 1 writes the one stamp
`~/.dpir_gate1.json` (host, pyscf version, file hashes) that every e8 launch on qc05 checks, so a gate 1 on qc215 would make the next qc05 launch
refuse until gate 1 is re-run there; the stamp needs one per environment before step 3's gate 1.

**Rows 35 and 52, 5 November 2026 (15:2x): pyscf/pyscf#3546 and #3547 approved by jeanwsr** (14:10 and 14:16 UTC); #3548 (stacked on #3547)
still waits for review. One comment on #3547, at `_vvvv_to_h5`'s docstring in `pyscf/cc/uccsd_rdm.py`: 'comment can be simpler.' A shorter
docstring and a one-line reply are drafted in `PR_Drafts_2026-10-27_pyscf.md`; pushed and posted only on the user's word. Each PR has one red
check that its change does not touch: #3547 `linux-build (ubuntu-latest, 3.9)` fails in `pyscf/tools/test/test_finite_diff.py::
test_symmetry_is_pinned_under_displacement` (an upstream test from #3428; `Gradients_Scanner ... not converged`), #3546 the `windows-wheel` build.

**Rows 35 and 52, 15 November 2026 (20:1x): pyscf/pyscf#3546 and #3547 merged into master** by sunqm at 01:12 and 01:11 UTC (the user's
GitHub notifications of 02:12 NL), each as one squash commit: 3ac3bd1191 `ccsd_t_rdm._gamma2_outcore: keep dvvvv in h5fobj (#3546)`
(+47/−5, `cc/ccsd_t_rdm.py` and its test) and c424e2736a `UCCSD and UCCSD(T) gamma2: keep the vvvv blocks in h5fobj (#3547)` (+178/−63,
`cc/uccsd_rdm.py`, `cc/uccsd_t_rdm.py` and three test files). No comment came with either merge; both carried jeanwsr's approval of 5 Nov.
What follows, read from GitHub and from git on the day:

- **Not in a release.** PyPI's newest pyscf is 2.15.0 (5 Nov), cut before the merges. Rows 35 and 52 stay as they are in our code: the
  closed-shell workaround `probes/t_density_kernel/t_density_fast.py::_gamma2_outcore` and the open-shell
  `probes/t_density_kernel/uccsd_gamma2_outcore.py` keep running in the environments that have them. By this ledger's rule the swap is
  made at the next environment rebuild on a release that carries the fix, never mid-run, with a test that upstream then behaves
  (upgrade checklist, step 4; TASKS 233). Nothing runs on these routes now: no CC anchor is computed before July 2027 (decision 63).
- **#3548 is in conflict with master.** It was stacked on #3547's branch and holds that branch's commits unsquashed, without the
  docstring commit of 7 Nov (f7d7efe7e), while master holds #3547 as one squash commit. `git merge-tree origin/master
  fork/uccsd-t-blocked-intermediates` (master 2db72d6b0, branch 3a1452c68) reports conflicts in `pyscf/cc/uccsd_rdm.py` and
  `pyscf/cc/test/test_uccsd_t.py`; GitHub shows `mergeable: UNKNOWN`, review required, no comment since 27 Oct. Its own change, once
  master's #3547 is taken out, is six files, +729/−20 (`cc/uccsd_t_blocked.py` 549 lines new, `cc/uccsd_t_rdm.py`, `cc/uccsd_t_lambda.py`,
  `cc/uccsd_rdm.py` 8 lines, two test files) against the +899/−83 in eight files the PR page shows today. The branch has to be brought
  onto master before a reviewer can read it; prepared locally and pushed only on the user's word, with a line of the user's own for the
  PR (pyscf's AI policy) — TASKS 232.
- **Checks.** #3548's own checks of 27 Oct pass but for `windows-wheel`, the build that also failed on #3546 and is upstream's (5 Nov's
  note); they will run again after the push.

**Row 52, 22 November 2026 (20:1x): pyscf/pyscf#3548 merged into master** on 19 November at 13:13 UTC by jeanwsr (commit 705cbdc45;
the user's notification, read against `gh pr view 3548`). Its course after the note of 15 November: jeanwsr asked on 16 Nov 08:50 UTC
to resolve the conflicts; the branch was brought onto master as five commits and force-pushed on 17 Nov 22:56 UTC; sunqm approved on
19 Nov 07:41 UTC. With it all ten pull requests of ours on pyscf/pyscf are closed: nine merged, #3508 closed.

- **Not in a release.** 2.15.1 was tagged on 17 Nov, two days before the merge, so no release carries #3546, #3547 or #3548. Our own
  blocked open-shell (T) code and the two γ2 workarounds stay where they run; the swap to upstream is made at the next environment
  rebuild on a release that carries them, never mid-run, with a test that upstream then behaves (TASKS 233).
- **TASKS.** 186 (waits for its review) and 232 (the conflict with master) are closed by the merge.
