# Draft: pyscf issue — point charges added before `density_fit()` lose their gradient

*Draft of 2 December 2026 (TASKS 367). Nothing is posted; the user posts and answers himself, under pyscf's AI policy.
Reproducer: `probes/results_m1/pyscf_dfmp2_pr_checks_2026-12-02/qmmm_before_density_fit_repro.py.txt` (run on pyscf master
`307b0c86b` and on release 2.14.0, same numbers). Searched on 2 Dec in pyscf's issues and pull requests ("qmmm density_fit",
"qmmm gradient", "mm_charge density fitting"): nothing names it; the nearest are #1775 and #2959 (gradients on the MM
charges), which are about something else.*

---

**Title:** QM/MM point charges added before `density_fit()` are silently dropped from the nuclear gradient

**Describe the bug**

The two orders of wrapping an SCF object with point charges and with density fitting give the same energy, but only one
gives the right gradient:

```python
mf_a = qmmm.add_mm_charges(scf.RHF(mol).density_fit(), coords, charges)   # QMMMDFRHF: gradient correct
mf_b = qmmm.add_mm_charges(scf.RHF(mol), coords, charges).density_fit()   # DFQMMMRHF: gradient wrong, no warning
```

For `mf_b` the class is `(_DFHF, QMMMRHF)`, so `_DFHF.nuc_grad_method` (`pyscf/df/df_jk.py`) is found first and returns
the plain `pyscf.df.grad.rhf.Gradients`. `QMMMSCF.nuc_grad_method` (`pyscf/qmmm/itrf.py`), which wraps the gradient object
with the point charges' contributions to the one-electron and to the nuclear part, is never called. The result is the
gradient of the molecule in the field of the charges with both of those terms missing.

**To reproduce** (water, 6-31G, one charge of −0.1 e at (0.5, 0.6, 0.1) Å; analytic gradient against central differences
of the energy, step 1e-3 Å):

| order | SCF class | E (Eh) | gradient class | max abs(analytic − numeric) (Eh/bohr) |
|---|---|---|---|---|
| `density_fit()` then `add_mm_charges` | `QMMMDFRHF` | −76.0081762987 | `QMMMGradients` | 5.3e-7 |
| `add_mm_charges` then `density_fit()` | `DFQMMMRHF` | −76.0081762987 | `pyscf.df.grad.rhf.Gradients` | 4.4e-2 |

The script is attached below. Post-SCF gradients built on `mf_b` inherit the error, since they take the one-electron
derivative and the nuclear part from `mf.nuc_grad_method()` (for example MP2: 4.6e-2).

**Expected behaviour**

Either the same gradient in both orders, or a refusal. `_DFHF.nuc_grad_method` and `_DFHF.Hessian` already refuse the
analogous case for solvent models:

```python
if self.istype('_Solvation'):
    raise NotImplementedError(
        'Gradients of solvent are not computed. '
        'Solvent must be applied after density fitting method, e.g.\n'
        'mf = mol.RKS().density_fit().PCM()')
```

The same check for a QM/MM-wrapped object (`self.istype('QMMM')`), with a message that names the working order, would turn
the silent wrong number into an error. I can open a pull request with that check and a test if that is the preferred fix.

**Environment**

pyscf master `307b0c86b` (2.15.0) and release 2.14.0; Linux (WSL 2), Python 3.12, numpy/scipy from pip.

**Not checked**

The unrestricted, restricted open-shell and Kohn–Sham classes (the same method resolution applies, so the same result is
expected), `_DFHF.Hessian`, and other wrappers that override `nuc_grad_method` and may be combined with `density_fit()`.

---

## Before the user posts

1. Paste the reproducer under "To reproduce" (41 lines; it prints the table's two rows).
2. His own wording of the AI note, as in #3687.
3. Decide: issue only, or issue with the offer of the small pull request (the refusal in `nuc_grad_method` and `Hessian`,
   one test per method; drafted by me on a new branch off master, reviewed, pushed on his word).
4. Before posting, one run each for UHF and RKS in the wrong order, so that "expected" in "Not checked" can become a number.
