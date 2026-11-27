**Summary**
While working on analytic nuclear gradients for DF-MP2, we compared the DF-MP2 scanner against fresh calculations and saw that it returns a wrong energy at every geometry after the first one. `MP2_Scanner.__call__` updates `mo_coeff` and `mo_occ` after the SCF at the new geometry, but the DF-MP2 classes keep their own `mo_energy` from construction, so the orbital energies of the first geometry are used everywhere else. This PR refreshes `mo_energy` in the scanner as well.

**Motivation and context**
No issue exists yet; the bug is described here. To reproduce (water, 6-31G, `scf.RHF(mol).density_fit()`):

```python
from pyscf import gto, scf, mp
mol0 = gto.M(atom='O 0 0 0; H 0 -0.757 0.587; H 0 0.757 0.587', basis='6-31g', verbose=0)
mol1 = gto.M(atom='O 0 0 0; H 0 -0.8 0.55; H 0 0.7 0.6', basis='6-31g', verbose=0)
ref = mp.dfmp2.DFMP2(scf.RHF(mol1).density_fit().run(conv_tol=1e-12)).run().e_tot
pt_scanner = mp.dfmp2.DFMP2(scf.RHF(mol0).density_fit().run(conv_tol=1e-12)).as_scanner()
pt_scanner(mol0)
print(pt_scanner(mol1) - ref)  # -6.3e-4 Eh on master, -6e-11 with this PR
```

There is no warning or error. DF-UMP2 is affected in the same way (5.2e-4 Eh in the same setup), and a gradient scanner built on the DF-MP2 scanner inherits the stale energies.

The fix is three lines in `MP2_Scanner.__call__`: `mo_energy` is taken from the SCF scanner when the object keeps one. The conventional RMP2, UMP2 and GMP2 objects keep none and are unchanged.

One behaviour change: a `mo_energy` passed by the user to `DFMP2(mf, mo_energy=...)` is now replaced by the scanner, as `mo_coeff` and `mo_occ` already are. Outside the scanner that argument works as before.

**How has this been tested?**
- Test files (new, changed, or exercised): one new test, `test_dfmp2_scanner` in `pyscf/mp/test/test_dfmp2.py` (the scanner at a second geometry against a fresh calculation, 7 places). `pyscf/mp/test/test_dfmp2.py`, `test_mp2.py` and `test_dfump2.py` pass (37 tests). In addition, checked by hand that the RMP2, UMP2, GMP2, ROMP2, DF-RMP2 and DF-UMP2 scanners agree with a fresh calculation at a second geometry.

**Notes**
Per the [AI policy](https://github.com/pyscf/pyscf/blob/master/AI_POLICY.md): the bug was found, and the fix and its test were drafted, with an AI coding assistant (Claude Code), which also ran the tests. I have read and checked the change and can explain it.

**Checklist**
- [ ] I have read the [CONTRIBUTING.md](https://github.com/pyscf/pyscf/blob/master/CONTRIBUTING.md)
- [ ] Changes and PR description checked against the [PR review template](https://github.com/pyscf/pyscf/blob/master/agent-recipes/skills/pyscf-pr-review.template.md)
- [ ] CI and lint pass for the changed code; unrelated failures can be ignored (raise a new issue or comment on a CI-failure-tracking issue if interested)
