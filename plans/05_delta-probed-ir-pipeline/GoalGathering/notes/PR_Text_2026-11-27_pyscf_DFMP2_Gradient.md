**Summary**
We compute MP2 Hessians of aromatic molecules in large basis sets by finite differences of gradients, and saw that `mf.density_fit().MP2()` has no gradient: `dfmp2.DFRMP2.nuc_grad_method` raises `NotImplementedError`. This PR adds analytic nuclear gradients for closed-shell DF-MP2 in a new module `pyscf/df/grad/mp2.py`, written after `pyscf/df/grad/ccsd.py` (#3426) and block-wise in the auxiliary index, so that it runs in the large basis sets density fitting is meant for.

**Motivation and context**
#3426 lists the MP2 case under "Not addressed". No issue exists for it.

`df/grad/mp2.py` mirrors `grad/mp2.py` with two substitutions:

1. The `int2e`/`int2e_ip1` loop becomes a DF contraction. The 2-PDM stays in its three-index form, `dfdm2[P,ia] = sum_jb (4 t2[i,j,a,b] - 2 t2[i,j,b,a]) (P|Q)^-1 (Q|jb)`. It is transformed to the AO basis one block of auxiliary shells at a time and contracted with `int3c2e_ip1`, `int3c2e_ip2` and `int2c2e_ip1`, returning the gradient term and `Imat` as the conventional loop does.
2. The `vhf1` term. For a conventional or `only_dfj` reference it goes through `mf_grad.get_jk`, as in #3426. For a density-fitted reference it is contracted in this module with `(naux,nocc,nao)` arrays (`_contract_dfvhf1`).

Why not `df.grad.ccsd._contract_dfdm2` and `get_jk` throughout: memory. `_contract_dfdm2` holds three `(naux, nao_pair)` arrays and reads a four-index AO 2-PDM. `df.grad.rhf.get_jk` with `(hf_dm1, dm1p)` keeps `(naux,nao,nao)` arrays because `dm1p` has full rank, while only the terms mixing the two matrices are needed. On benzene in a 510-function basis the peak was 10.5 GiB through `get_jk` and 3.5 GiB with the contraction here; the two routes agree to 2e-15 on the same input (a test pins this).

Differences from #3426, for discussion:
- A conventional SCF reference is accepted (exact ERIs in the reference, fitted ERIs in the correlation energy, which is what `DFMP2(mf)` computes today). #3426 refuses one for CCSD.
- A fitting basis on `mp.with_df` different from the reference's is supported; the gradient then has two auxiliary responses.
- `df.grad.mp2` imports `_auxmol` and `_pair_weights` from `df.grad.ccsd`, which imports `pyscf.cc`. They could move to `df/grad/rhf.py` if preferred.

Companion edits, as #3426 made them: `grad/mp2.py` warns when the reference is density fitted; `dfump2` and `dfgmp2` raise `NotImplementedError` with a message.

Not addressed:
- DF-UMP2 gradients.
- Amplitudes are needed in memory (`with_t2`); rebuilding them block by block from `ovL` would lift that.
- With a nearly singular fitting metric the energy and the gradient may drop different vectors, as in #3426.

This PR is based on #3687 (the scanner fix); without it the gradient scanner is wrong at a second geometry.

**How has this been tested?**
- Test files (new, changed, or exercised): new `pyscf/df/test/test_df_mp2_grad.py`, 12 tests in 4.5 s on a water molecule without symmetry: finite differences for a density-fitted reference, a frozen core plus a frozen virtual orbital, a separate RI basis, a conventional reference, an `only_dfj` reference and the smallest block size; the block-wise `vhf1` term against `get_jk`; the scanner at a second geometry; `auxbasis_response = False` changes the result; a non-converged reference is refused; dispatch; the DF-UMP2 guard. `test_df_ccsd_grad.py`, `test_dfmp2.py`, `test_dfump2.py` and `grad/test/test_mp2.py` still pass (49 with the new file). Checked by hand and not in the test file: `mol.symmetry`, Cartesian functions.

Against finite differences of PySCF's own DF-MP2 energy (water, cc-pVDZ, central differences, h = 1e-3 Bohr): max abs difference 1.7e-7 Eh/Bohr over five settings (DF or conventional reference, own or separate RI basis, with and without frozen core).

Against Psi4 1.10.2's DF-MP2 gradient, frozen core, the same fitting sets, 8 threads on a laptop, PySCF `max_memory` 7000 MB:

| molecule, basis | basis functions | max abs difference, Eh/Bohr | PySCF time, peak memory | Psi4 time |
|---|---|---|---|---|
| benzene, cc-pVTZ | 264 | 6.2e-08 | 22 s, 2.4 GiB | 9 s |
| benzene, ano-pVQZ | 510 | 4.4e-08 | 167 s, 3.5 GiB | 764 s |
| naphthalene, ano-pVQZ | 790 | 2.7e-07 | 830 s, 7.7 GiB | 2108 s |

Psi4's time is its whole gradient call; PySCF's is SCF, MP2 and gradient together. Psi4's memory was not measured.

**Notes**
Per the [AI policy](https://github.com/pyscf/pyscf/blob/master/AI_POLICY.md): developed with an AI coding assistant (Claude Code). The code, the tests, the benchmark runs and this description were drafted with it, and it was also used for review passes on correctness and style. I have read the derivation and the code and can explain them.

**Checklist**
- [ ] I have read the [CONTRIBUTING.md](https://github.com/pyscf/pyscf/blob/master/CONTRIBUTING.md)
- [ ] Changes and PR description checked against the [PR review template](https://github.com/pyscf/pyscf/blob/master/agent-recipes/skills/pyscf-pr-review.template.md)
- [ ] CI and lint pass for the changed code; unrelated failures can be ignored (raise a new issue or comment on a CI-failure-tracking issue if interested)
