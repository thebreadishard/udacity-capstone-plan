# PR text — spin-component scaling for MP2 energies, densities and gradients (pyscf)

TASKS 373. Second draft, 2 January 2027 20:5x, after two reviews of the writing; the user opens the PR and posts. Branch
`scs-mp2-grad` on the fork, one commit `52db63e84` on upstream master `23c4e3a15` (20 files, +317/−34: 116 source
lines, 145 test lines, a 56-line example). Design, reviews and numbers: `Design_2027-01-02_pyscf_SCS_MP2_Gradient.md`.

**Still to fill in before it is opened:** the comparison with pyscf-forge's DFDH SCS-MP2 gradient (measured after the
laptop run; the line is marked below).

**Title:** mp: spin-component scaling factors `c_os`, `c_ss` for MP2 energies, densities and gradients

---

## Motivation

Related to #3711, where an SCS-MP2 gradient was suggested ("`c_os c_ss` baked into grad, changing MP2base"), and to
#1503, where one was asked for.

## What it does

`MP2Base` gets two attributes, `c_os` and `c_ss` (default 1). When one differs from 1 the object is the scaled method
`E_corr = c_os*E_os + c_ss*E_ss`: `e_corr`, `e_tot`, `make_rdm1`, `make_rdm2` and the nuclear gradients belong to it.

```python
mp.MP2(mf).set(c_os=6/5, c_ss=1/3).nuc_grad_method().kernel()   # SCS-MP2
mp.MP2(mf).density_fit().set(c_os=1.3, c_ss=0).run()            # SOS-MP2
```

- Applied in RMP2, UMP2, DF-RMP2, DF-UMP2 (gradients: RMP2, UMP2, DF-RMP2), in ROMP2 and DF-ROMP2 (energy; the singles
  are not scaled, as in `emp2_scs`), and in the Gamma-point `pbc.mp` RMP2/UMP2, which run the same kernel.
- `t2`, `e_corr_ss`, `e_corr_os`, `emp2_scs`, `e_tot_scs` keep their meaning; with the default factors nothing changes.
- `density_fit()` carries the factors.
- Not supported, raising `NotImplementedError`: GMP2 and DF-GMP2 (no spin components), RPA, the k-point classes,
  densities and gradients with non-zero first-order singles, and `to_gpu()` (gpu4pyscf's MP2 has its own kernel).

## Choices you may want changed

- The factors are on the method object, not on the gradient, so that energy, densities and gradient of one object
  describe one method. `dfmp2_native` does the same with `ps`/`pt`.
- Names: `c_os`/`c_ss` follow `e_corr_os`/`e_corr_ss` and pyscf-forge's double hybrids; core also has `ps`/`pt` and
  agf2's `os_factor`/`ss_factor`. A rename is a small change.
- No `__config__` default: it would reach the MP2 objects other methods build internally (the `mbpt2` path of CCSD).
- `KMP2` drops its own `to_gpu = lib.to_gpu` and inherits the base method, which refuses the factors first.

## Checks

| Check | Result |
|---|---|
| Gradient, all components, against Richardson finite differences of the energy with the same factors (H2O, H2O+, CH2, NH, HCN; six factor pairs including (0.7, 1.9) and (−0.5, 2); frozen lists; symmetry on and off) | RMP2 5.1e-9, DF-RMP2 5.4e-9, UMP2 2.8e-8 Eh/Bohr; plain MP2: 4e-10 to 1.8e-8 |
| Benzene (distorted, cc-pVDZ, frozen core), RMP2 and DF-RMP2: the same comparison; and the gradient with `max_memory = 0`, every block loop one item per block, against the normal one | 2.3e-8 Eh/Bohr (plain MP2 1.9e-8); 3e-14 |
| Relaxed dipole against a finite field | RMP2, DF-RMP2 1.4e-9; UMP2 2.1e-8 a.u. |
| DF-RMP2 energy and relaxed density against `dfmp2_native.SCSDFRMP2` | 1e-16 and 1e-9 |
| psi4 1.11, H2O/cc-pVDZ, frozen core: SCS-MP2 energy, and psi4's finite-difference SCS-MP2 gradient | 1.6e-12 Eh; 1.8e-10 Eh/Bohr |
| SCS-MP2 gradient against pyscf-forge's DFDH gradient | *to be measured* |

The tests added run in seconds; the existing test files of `mp`, `grad`, `df` (MP2 gradient), `gw` (RPA) and `pbc/mp`
pass. Nothing was run with gpu4pyscf.

## Notes

The implementation, its tests and this text were drafted with Claude Code (Anthropic), which also ran the tests and the
finite-difference comparisons.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
