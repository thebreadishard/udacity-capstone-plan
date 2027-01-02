# PR text — spin-component scaling for MP2 energies, densities and gradients (pyscf)

TASKS 373. Draft of 2 January 2027; the user opens the PR and posts. Branch `scs-mp2-grad` on the fork, one commit on
upstream master `23c4e3a15`. Design and review: `Design_2027-01-02_pyscf_SCS_MP2_Gradient.md`.

**Title:** mp: spin-component scaling factors `c_os`, `c_ss` for MP2 energies, densities and gradients

---

Follow-up to #3711, where an SCS-MP2 gradient was suggested ("`c_os c_ss` baked into grad, changing MP2base"). An
SCS-MP2 gradient was also asked for in #1503.

## What it does

`MP2Base` gets two attributes, `c_os` and `c_ss` (default 1). When one differs from 1, the object is the scaled method
`E_corr = c_os*E_os + c_ss*E_ss`: `e_corr`, `e_tot`, `make_rdm1`, `make_rdm2`, `make_fno` and the nuclear gradients all
belong to it.

```python
mp.MP2(mf).set(c_os=6/5, c_ss=1/3).nuc_grad_method().kernel()   # SCS-MP2
mp.MP2(mf).density_fit().set(c_os=1.3, c_ss=0).run()            # SOS-MP2
```

- Applied in RMP2, UMP2, DF-RMP2, DF-UMP2 (energy, densities; gradients for RMP2, UMP2, DF-RMP2) and in ROMP2 and
  DF-ROMP2 (energy; the singles are not scaled, as in `emp2_scs`).
- `t2`, `e_corr_ss`, `e_corr_os`, `emp2_scs` and `e_tot_scs` keep their meaning. With the default factors nothing
  changes.
- `density_fit()` carries the factors to the new object.

## Choices a reviewer may want to change

- **The factors live on the method object, not on the gradient.** A switch on the gradient alone would leave `e_tot`,
  the densities and the dipole of the same object at plain MP2. `dfmp2_native` already works this way with `ps`/`pt`.
- **Names.** `c_os`/`c_ss` match `e_corr_os`/`e_corr_ss` on the same object and pyscf-forge's double hybrids; core also
  has `ps`/`pt` (`dfmp2_native`) and `os_factor`/`ss_factor` (agf2). A rename is a small change if you prefer another.
- **A class applies the factors or raises `NotImplementedError`; it never returns plain MP2 for an object set up as a
  scaled method.** Refusing: GMP2, DF-GMP2, RPA, URPA, every class in `pbc/mp` (the Gamma-point RMP2/UMP2 too, although
  the inherited code would work — left out to keep this PR to what is tested), densities and gradients with non-zero
  first-order singles, a subclass whose energy carries no spin components, and `to_gpu()` (gpu4pyscf's MP2 has its own
  kernel and `lib.to_gpu` drops attributes the GPU class does not declare). Support is opt-in per class
  (`_scs_supported`), so a new subclass of `MP2Base` refuses by default.
- **No `__config__` default.** A global default would reach the MP2 objects other methods build internally (the `mbpt2`
  path of CCSD, FNO-CCSD).
- `KMP2` loses its own `to_gpu = lib.to_gpu` and inherits the base method, which is the same call with the refusal in
  front.
- `dfmp2_native` is not touched.

## Checks

New tests are in the existing test files of the modules touched; each runs in seconds.

| Check | Result |
|---|---|
| Gradient against central differences of `e_tot`, same factors (water/6-31G; SCS and SOS; with and without frozen core; step 5e-4 Bohr) | RMP2 3.7e-8, UMP2 9.7e-8, DF-RMP2 3.6e-8 Eh/Bohr; plain MP2 gives the same residuals |
| The same on NH3 and NH2/cc-pVDZ with Richardson differences, factors (0.7, 1.9), (1.3, 0), (1, 1), frozen lists | RMP2 2.5e-10 (no frozen), 6.8e-9 (frozen); DF-RMP2 6.9e-9; UMP2 1.4e-9 Eh/Bohr |
| Linearity of the gradient in the factors | 1.5e-10 |
| RMP2 against UMP2 on a closed shell | energy 4e-17, gradient 2.5e-10 |
| Energy from `make_rdm1`/`make_rdm2` against `e_tot` | 4e-13 |
| DF-RMP2 against `dfmp2_native.SCSDFRMP2`, same auxiliary basis | energy 1e-16, relaxed density 1e-9 |
| Dipole from the relaxed density against a finite field | 2.8e-8 a.u. (RMP2, DF-RMP2), 1.4e-9 (UMP2) |
| `density_fit()`, energy scanner, gradient scanner carry the factors | tested |
| Each refusal | tested, matched on the message |

The existing test files of `mp`, `grad`, `df` (MP2 gradient), `gw` (RPA) and `pbc/mp` pass unchanged; flake8 is clean on
the changed sources. Not run: anything with gpu4pyscf.

## Notes

This change was written with an AI assistant (Claude) and reviewed by me; the numbers above were measured on the branch.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
