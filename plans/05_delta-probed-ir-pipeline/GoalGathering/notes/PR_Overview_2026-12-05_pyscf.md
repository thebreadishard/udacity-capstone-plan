# Open pyscf pull requests and issues — overview for the weekend session (5 Dec 2026)

Everything is posted by the user; replies below are drafts or points to decide. State read from GitHub on 5 Dec 2026, about 11:10.
Claims that something does not work are made on the latest official release only (pyscf 2.15.1).

## 1. PR 3711 — Analytic nuclear gradients for DF-MP2 (open, review required) — TASKS 321

- jeanwsr, 4 Dec 11:25: support the SCS-MP2 gradient? It needs `c_os`/`c_ss` in the gradient and a change to MP2Base; may be a
  later PR; pyscf-forge's DFDH gradient (MP2 and SCS-MP2) as the reference.
- jeanwsr, 4 Dec 11:46: expose the DF-MP2 relaxed density? The gradient builds it already; the API is a choice among
  `dfmp2_native`'s, DFDH's and cc's conventions.
- Draft reply ready: `GoalGathering/notes/Reply_2026-12-04_pyscf_3711_jeanwsr.md` — SCS-MP2 as a follow-up; the relaxed density in
  `dfmp2_native`'s convention (`make_rdm1(relaxed=..., ao_repr=...)`, `make_rdm1_relaxed`); asks him: in this PR or a separate one.
- To decide: post as drafted or edit; after his answer I draft the relaxed-density change on the branch (test against
  `dfmp2_native.make_rdm1_relaxed`), reviewed before a push.

## 2. PR 3708 — lib.krylov: a restart from a small residual is no longer stopped by lindep (open) — issue 3707, TASKS 341

- jeanwsr, 3 Dec 07:25: the PR partly covers the fix suggested in his issue #3690 ("krylov: the per-RHS fallback discards every
  seed when tol < sqrt(eps)"); he asks us to absorb its other fix and link it. **Not answered yet, and not on the board until today.**
- #3690's suggested fix: accept a direction only when the part outside the subspace exceeds a `sqrt(lindep)` fraction of the
  vector projected — `nsq > lindep * rnorm**2` for a seed (rnorm = |rk|), `nsq > lindep * nsq_a1` for an image (|a1|² before the
  projection). His minimal case: 10 converged roots, 3.8 s with the fix.
- To decide: absorb it in 3708 (my proposal: yes, he asked, and it is the same function); then I draft the change with his case as
  a test on the branch, reviewed, and a short reply for the user that links #3690.

## 3. PR 3710 — qmmm: `density_fit()` on a QM/MM object keeps the MM charges in the nuclear gradients (open) — issue 3709, TASKS 367

- No comment or review yet. Nothing to do but wait; a polite nudge after a week or two is the user's call.

## 4. Issues 3707 and 3709 (open)

- The bug reports behind PRs 3708 and 3710; no comments. They close with their PRs.

## 5. Candidate, not yet a PR: CCSD(T) gradient memory (branch cc-grad-memory) — TASKS 346

- Under a tight `max_memory` (2,500 MB, pyscf 2.15.1) the branch peaks at 3,232 MB where master was killed at 6,254 MB; gradient
  equal to 5.4e-9 (ledger 3 Dec). Before it becomes a PR: a fresh review of the branch since 03ac1877, then the upstream's own
  conventions (CONTRIBUTING, neighbouring code). To decide: whether to offer it now or after our own merge.

## 6. Later, on the board

- TASKS 202 — a CPU grid-response Hessian for pyscf: waits for the anchor track's runs.

## Merged since October (for reference)

3687 (DF-MP2 scanner mo_energy), 3548, 3547, 3546 (CC out-of-core blocks), 3545, 3531, 3507, 3477, 3470, 3469. Closed unmerged: 3508.
