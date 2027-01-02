# PR text — spin-component scaling for MP2 energies, densities and gradients (pyscf)

TASKS 373. Third draft, 2 January 2027 22:2x: in the headings of pyscf's PR template, and after a cold reader laid
every sentence beside the code. The user opens the PR and posts. Branch `scs-mp2-grad` on the fork, one commit
`a07008f2d` on upstream master `23c4e3a15` (20 files, +319/−34). Design, reviews and numbers:
`Design_2027-01-02_pyscf_SCS_MP2_Gradient.md`.

**Still to do before it is opened:** the three checklist boxes, which are the user's to tick. The forge comparison is
in (2 January 22:3x).

**Title:** mp: spin-component scaling factors `c_os`, `c_ss` for MP2 energies, densities and gradients

---

**Summary**
`MP2Base` gets two attributes, `c_os` and `c_ss` (default 1). When one differs from 1 the object is the scaled method
`E_corr = c_os*E_os + c_ss*E_ss`, and `e_corr`, `e_tot`, `make_rdm1`, `make_rdm2` and the nuclear gradients belong to
it. This gives SCS-MP2 and SOS-MP2 gradients for RMP2, UMP2 and DF-RMP2.

```python
mp.MP2(mf).set(c_os=6/5, c_ss=1/3).nuc_grad_method().kernel()   # SCS-MP2
mp.MP2(mf).density_fit().set(c_os=1.3, c_ss=0).run()            # SOS-MP2
```

**Motivation and context**
Related to #3711, where an SCS-MP2 gradient was suggested ("`c_os c_ss` baked into grad, changing MP2base"), and to
#1503, where one was asked for.

- The factors are applied in RMP2, UMP2, DF-RMP2, DF-UMP2 and in the Gamma-point `pbc.mp` RMP2/UMP2, which run the same
  kernel; in ROMP2 and DF-ROMP2 for the energy, with the singles not scaled, as in `emp2_scs`. No gradient class is
  added: the gradients are those that exist (RMP2, UMP2, DF-RMP2).
- `t2`, `e_corr_ss`, `e_corr_os`, `emp2_scs`, `e_tot_scs`, `energy()` and `init_amps()` stay unscaled. With the default
  factors nothing changes, the log included. With other factors the log prints `c_os` and `c_ss` in place of the
  `E(SCS-...)` line.
- `density_fit()` carries the factors.
- `NotImplementedError` at the start of `kernel()` in GMP2, DF-GMP2, RPA, URPA and the k-point classes; in the density
  matrices and gradients when the first-order singles are not zero (ROMP2, non-HF orbitals); and in `to_gpu()` of the
  MP2 object, as gpu4pyscf's MP2 has its own kernel.
- As for other attributes, the factors are read when a quantity is computed: changed after `kernel()`, the densities
  and the gradient follow the new values and `e_corr` keeps the old one.

Choices you may want changed:
- The factors are on the method object, not on the gradient, so that energy, densities and gradient of one object
  describe one method. `dfmp2_native` does the same with `ps`/`pt`.
- Names: `c_os`/`c_ss` follow `e_corr_os`/`e_corr_ss` and pyscf-forge's double hybrids; core also has `ps`/`pt` and
  agf2's `os_factor`/`ss_factor`. A rename is a small change.
- No `__config__` default: it would reach the MP2 objects other methods build internally (the `mbpt2` path of CCSD).
- `KMP2` drops its own `to_gpu = lib.to_gpu` line and inherits the base method.

**Tests and benchmarks**
New tests in `mp/test/test_mp2.py`, `test_ump2.py`, `test_gmp2.py`, `grad/test/test_mp2.py`, `test_ump2.py`,
`df/test/test_df_mp2_grad.py`, `gw/test/test_gw.py` and `pbc/mp/test/test_scs.py` (about 18 s together): a
finite-difference gradient for each of the three gradient classes, linearity in the factors, RMP2 against UMP2 on a
closed shell, the energy from the density matrices, DF-RMP2 against `dfmp2_native.SCSDFRMP2`, a dipole against a finite
field, the factors through `density_fit()` and the scanner, and the refusals. `examples/mp/15-scs_mp2_grad.py` is new.

Beyond the test suite, in Eh/Bohr unless stated:

| Check | Result |
|---|---|
| Gradient, all components, against Richardson differences (0.004 and 0.008 Bohr) of the energy with the same factors. H2O, CH2 triplet (cc-pVDZ), H2O+, HCN (6-31G*), NH triplet; six factor pairs including (0.7, 1.9) and (−0.5, 2); frozen lists; symmetry on and off | RMP2 5.1e-9, DF-RMP2 5.4e-9, UMP2 2.8e-8; plain MP2 on the same systems 4e-10 to 1.8e-8 |
| The same on benzene moved off its symmetric geometry, cc-pVDZ, frozen core, four components, RMP2 and DF-RMP2 | 2.3e-8; plain MP2 1.9e-8 |
| Benzene gradient with `max_memory = 0` (one item per block in every loop) against the normal one | 3e-14 |
| Relaxed dipole against a finite field, H2O cc-pVDZ | RMP2, DF-RMP2 1.4e-9 a.u.; UMP2 (H2O+) 2.1e-8 a.u. |
| DF-RMP2 energy and relaxed density against `dfmp2_native.SCSDFRMP2` | 1e-16 Eh and 1e-9 |
| psi4 1.11, H2O cc-pVDZ, frozen core, conventional integrals: SCS-MP2 energy, and psi4's SCS-MP2 gradient, which is a five-point finite difference | 1.6e-12 Eh; 1.8e-10 |
| pyscf-forge `5eb2e8c`, DFDH run as HF + scaled MP2 (`['HF', 'HF', 1, c_os, c_ss]`), NH3 cc-pVDZ, cc-pvdz-jkfit and cc-pvdz-ri, SCF converged to 1e-12 on both sides; three factor pairs and plain MP2: energy and analytic gradient | 8.5e-14 Eh; 9.6e-10 |

Nothing was run with gpu4pyscf.

**Notes**
Per the [AI policy](https://github.com/pyscf/pyscf/blob/master/AI_POLICY.md): the implementation, its tests and this
text were drafted with Claude Code (Anthropic), which also ran the tests and the comparisons listed above.

**Checklist**
- [ ] I have read the [CONTRIBUTING.md](https://github.com/pyscf/pyscf/blob/master/CONTRIBUTING.md)
- [ ] Changes and PR description checked against the [PR review template](https://github.com/pyscf/pyscf/blob/master/agent-recipes/skills/pyscf-pr-review.template.md)
- [ ] CI and lint pass for the changed code; unrelated failures can be ignored (raise a new issue or comment on a CI-failure-tracking issue if interested)

🤖 Generated with [Claude Code](https://claude.com/claude-code)
