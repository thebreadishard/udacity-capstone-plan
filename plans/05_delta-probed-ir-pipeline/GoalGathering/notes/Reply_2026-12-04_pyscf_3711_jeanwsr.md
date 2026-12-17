# Draft reply on pyscf/pyscf#3711 (DF-MP2 gradient) — to jeanwsr's two comments of 4 Dec 2026

For the user to edit and post; nothing is posted from the session (pyscf's AI policy; TASKS 321).

The comments (4 Dec, 11:25 and 11:46 UTC):
- https://github.com/pyscf/pyscf/pull/3711#issuecomment-7410077074 — support the SCS-MP2 gradient? It needs `c_os`, `c_ss`
  in the gradient and a change to MP2Base, so it may be left to a later PR; pyscf-forge's DFDH gradient supports MP2 and SCS-MP2.
- https://github.com/pyscf/pyscf/pull/3711#issuecomment-7410537089 — expose the DF-MP2 relaxed density? The gradient already builds
  it; exposing it cleanly needs an API choice among dfmp2_native's, DFDH's and cc's.

What the facts behind the reply are:
- Our `grad_elec` (`pyscf/df/grad/mp2.py`, branch df-mp2-grad-v2) assembles the relaxed one-particle density `dm1` after the
  z-vector solve (lines ≈ 336–350), so exposing it is a matter of API, not of new physics.
- In pyscf 2.15.1, `mp/dfmp2_native.py` already has `make_rdm1(relaxed=False, ao_repr=False)`, `make_rdm1_relaxed` and
  `make_rdm1_unrelaxed`; `mp/dfmp2.py` (the class the PR hooks into) has no relaxed variant.

---

Thanks for looking at this!

**SCS-MP2:** I agree it would be useful. Because the `c_os`/`c_ss` scaling has to reach both the amplitudes' contribution and the
two-particle density, and that touches MP2Base, I would rather keep this PR to plain DF-MP2 and do SCS-MP2 as a follow-up, with the
DFDH gradient in pyscf-forge as the reference, as you suggest.

**Relaxed density:** yes, `grad_elec` already builds it after the z-vector solve, so it is cheap to expose. Since there are already
several conventions, I'd follow `dfmp2_native` (`make_rdm1(relaxed=..., ao_repr=...)` plus `make_rdm1_relaxed`) so the two DF-MP2
classes offer the same call, unless you prefer another one. Shall I add it in this PR, or keep it for a separate one together with
SCS-MP2?
