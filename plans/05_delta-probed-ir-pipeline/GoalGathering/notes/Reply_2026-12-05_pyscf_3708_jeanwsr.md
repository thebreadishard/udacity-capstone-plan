# Draft reply on pyscf/pyscf#3708 (lib.krylov) — to jeanwsr's comment of 3 Dec 2026

For the user to edit and post; nothing is posted from the session (pyscf's AI policy; TASKS 341).

His comment (3 Dec, 07:25 UTC): the PR partly covers the fix suggested in #3690; absorb its other fix and link it.

The facts behind the reply:
- The PR's first commit (b7c92062f) already tests the seed direction in `_per_rhs_refine` relative to the residual
  (`nsq > lindep * rnorm**2`). The second commit (a9011fdae, pushed 3 Dec 09:27 CET) tests the image direction relative to the
  image before the projection (`nsq > lindep * nsq_a1`) — the two lines #3690 suggests. Both are in the PR; its CI is green.
- #3690's own reproduction (VV10 Hessian, `conv_tol_cpscf = 1e-10`), run on 5 Dec 2026 with 4 threads beside another job:
  pyscf 2.15.1: 55.0 s, 231 response calls, 222 with a single right-hand side; the PR branch: 7.7 s, 10 response calls, none with
  a single right-hand side (script `issue3690_case.py`, his code with a version print).
- A comment does not close an issue; a PR description with "Fixes #3690" does, at the merge.

---

**Comment (on the PR's Conversation tab):**

Thanks, you're right, it's the same function. The second commit (a9011fd) takes the other half of your suggested fix from #3690:
the image direction in `_per_rhs_refine` is now tested for linear dependency relative to `|a1|**2` before the projection. The seed
test relative to `|rk|**2` was already in the first commit.

With your reproduction from #3690 (VV10 Hessian, `conv_tol_cpscf = 1e-10`): pyscf 2.15.1 makes 231 response calls, 222 of them
with a single right-hand side (55 s); this branch makes 10, none with a single right-hand side (7.7 s, on a busy machine).

I've added "Fixes #3690" to the description.

**The description's line 13, edited** (it reads 'Fixes #3707. Related: …'; each issue needs its own keyword):

Fixes #3707, fixes #3690. Related: #3384 (restart and per-root fallback), #3549 (overlap of the trial vectors).
