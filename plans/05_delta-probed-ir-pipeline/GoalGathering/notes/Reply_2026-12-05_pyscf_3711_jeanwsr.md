# Draft reply on pyscf/pyscf#3711 (DF-MP2 gradient) — after the relaxed-density commit, 5 Dec 2026

For the user to edit and post after the push of commit b039ad1de (branch df-mp2-grad-v2); nothing is posted from the session
(pyscf's AI policy; TASKS 321). Replaces the draft of 4 Dec (Reply_2026-12-04_pyscf_3711_jeanwsr.md), written before the code.

The facts behind it:
- Commit b039ad1de: the MP2, DF-MP2 and UMP2 gradients keep the relaxed density they form (`rdm1_relaxed`, AO, SCF part included, as
  grad/ccsd.py); `make_rdm1_relaxed(ao_repr=False)` with dfmp2_native's name and signature (pyscf-forge's DFDH gradient uses the
  same); `dip_moment()` as the SCF and CCSD objects. They live on `grad.mp2.Gradients`, so the conventional MP2 gradient has them
  too; the UMP2 gradient keeps the alpha and beta densities. Tests: the density against `dfmp2_native.make_rdm1_relaxed` (1.1e-8, frozen
  core 7.9e-9), the dipole against finite fields for DF-MP2 (all three components, ≤ 2.7e-8 a.u.), conventional MP2 and UMP2; the
  example shows `dip_moment()`.
- SCS-MP2: `MP2Base` exposes SCS only as `emp2_scs`/`e_tot_scs` with fixed factors; `e_tot` is plain MP2, and the gradient
  scanner returns `e_tot` (grad/mp2.py, MP2_GradScanner). An SCS gradient without an SCS energy on the object would pair the MP2
  energy with the SCS gradient in a geometry optimization.

---

Thanks for both suggestions.

**Relaxed density:** added in a separate commit (b039ad1). The gradient keeps the relaxed density it already forms, and
`make_rdm1_relaxed(ao_repr=False)` uses the same name and signature as `dfmp2_native` (and the DFDH gradient in pyscf-forge),
with `dip_moment()` as on the SCF and CCSD objects. I put both on `grad.mp2.Gradients`, so the conventional MP2 gradient gets
them too, and UMP2 keeps the alpha and beta densities. The density agrees with `dfmp2_native.make_rdm1_relaxed` to 1e-8, and the
dipole with finite fields. Unlike in `dfmp2_native`, it is only available after `kernel()`. Happy to change the naming or
placement if you prefer another of the existing designs.

**SCS-MP2:** I'd do this in a follow-up PR. The MP2 object reports the plain MP2 energy as `e_tot` (SCS only as `e_tot_scs`
with fixed factors), and the gradient scanner returns `e_tot`, so an SCS gradient needs a way to make the object's energy SCS
first. That touches `MP2Base` and the other MP2 classes. How would you like SCS to be selected there?
