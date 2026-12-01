# Design: the open-shell (T) lambda and densities in C

Written 1 Dec 2026, 23:0x. TASKS 359 (the user: 'liever direct C schrijven als dat beter is'). Nothing of it is built. It
follows the design note of 23 Oct (`Design_Note_2026-10-23_UHF_CCSD_T_Gradient_Memory.md`), which planned fused C kernels and
was built as blocked Python instead — upstream since pull request 3548 as `pyscf/cc/uccsd_t_blocked.py`, the code this design
replaces step by step and is checked against.

## Why

One UHF-CCSD(T) gradient of benzene⁺/cc-pVDZ is 7,017 s on the laptop, 6,848 s of it in the three (T) parts (26 Oct). The
profile of 1 Dec (benzene⁺/6-31G, 66 functions, 4 threads, blocked route forced, cProfile): 789 s, of which 742 s in
`uccsd_t_blocked._run` — γ1 536 s, the (T) lambda 113 s, γ2 about 90 s. By kind of work: numpy's `einsum` 291 s over 110,712
calls, `reshape` copies 131 s over 320,354 calls, forming w and v of the mixed-spin cases about 285 s. The time is not in a few
large contractions that BLAS already does well; it is in hundreds of thousands of small ones with their Python and copy
overhead. That is the case where the closed-shell kernels gained 16× and 14× (pull request 3470, benzene).

An anchor is 6·N such gradients (no symmetry saving for an open shell, TASKS 357). The proposal of TASKS 354 is about 204,000
laptop hours on the Python code.

## What is computed (read from `uccsd_t_blocked.py` at 307b0c86b)

Four spin cases: aaa, bbb, baa (I, A beta; j, k, b, c alpha), bba (i, a alpha; j, k, b, c beta). For each, two six-index
quantities w and v over (occupied³, virtual³):

- **w**: 2 terms for a same-spin case (one `t2 · ovvv` over a virtual, one `t2 · ovoo` over an occupied), 6 terms for a mixed
  case (three over a virtual, three over an occupied, with factors 2, 2, 1).
- **v**: 2 terms same-spin (`ovov ⊗ t1`, `t2 ⊗ fvo`/2), 4 terms mixed. Outer products, no contraction.
- **symmetrisation**: same spin — r6 (antisymmetriser over ijk) and p6 (the six joint permutations of (ijk, abc)); mixed — r4:
  u = f − f(j↔k), then u + u((j,b)↔(k,c)).
- **d3**: the orbital-energy denominator e_ia + e_jb + e_kc.
- **the pair (rw, wvd)** differs per target:

  | target | same spin | mixed |
  |---|---|---|
  | lambda, γ2 | rw = r6(p6(w))/d3, wvd = r6(p6(2w + v))/d3 | rw = r4(w)/d3, wvd = r4(2w + v)/d3 |
  | γ1 | rw = p6(r6(w))/d3, wvd = p6(w + v)/d3 | rw = r4(w)/d3, wvd = (w + v)/d3 (not symmetrised) |

- **accumulations** (`_lambda_terms`, `_gamma1_terms`, `_gamma2_terms`): per spin case 4 (same) or 10 (mixed) terms for the
  lambda intermediates (l1, the pre- and post-terms of l2), 3 or 8 for γ1 (goo, gvv, gvo and their beta partners), 3 or 8 for
  γ2 (dovov, dooov, dovvv and their spin partners). Every term contracts rw or wvd (or its conjugate) with a two- or four-index
  array; γ1's goo and gvv contract rw with wvd.

## The kernel's shape

One C function per target and spin kind — `uhf_t_lambda_{same,mixed}`, `uhf_t_gamma1_{same,mixed}`, `uhf_t_gamma2_{same,mixed}`
— each called twice (aaa/bbb, baa/bba) with the arrays of that case; six functions, not twelve, because bba is baa with the
spins' arrays exchanged (the Python tables show the same terms with letters swapped: check each term before relying on it).

Inside, the closed-shell kernels' pattern (`ccsd_t_rdm_kernel.c`: `wv_term`, `permute_into`, thread-private buffers):

1. **Loop over virtual triples**, the occupied indices inside the buffer: for a triple (a, b, c) the quantities w, v are o³
   arrays (o_b·o_a² for a mixed case). The Python code loops over blocks of virtuals and holds o³·B³; a triple is the block of
   size one, with nothing sliced or reshaped.
2. **w for one triple** is a sum of `dgemm` calls: `t2[i,j,a,:] · ovvv[k,c,:,b]` is an (o² × v)·(v × o) product; the occupied
   term `t2[m,k,b,c] · ovoo[i,a,j,m]` an (o² × o)·(o × o). Integrals are passed in the layout that makes these contiguous
   (ovvv as [c][k][b][e] etc.), transposed once before the loop — the copies `reshape` makes 320,000 times in Python.
3. **Symmetrisation needs the permuted triples**: same spin — the six permutations of (a, b, c), so the loop runs over
   a ≤ b ≤ c and forms the up to six buffers of that orbit together (the closed-shell kernel does this); mixed — (b, c) and
   (c, b) for a fixed A, so the loop runs over A and b ≤ c with two buffers. One orbit's results are then scattered to all its
   members, as `_orbit` does in Python.
4. **Accumulation per triple** into thread-private copies of the outputs, added together at the end (`omp critical` or a
   reduction over a private array). Outputs with all-occupied or mixed indices (l1, goo, dooov, the pre/post arrays) are
   small; they are private per thread.
5. **γ1's gvv is the exception**: `'ijkacd,ijkbcd->ab'` pairs two triples that share two virtuals. For a fixed (c, d) the kernel
   holds wvd and rw for all a — two arrays o³·v — and gvv[a, b] is one `dgemm` (v × o³)·(o³ × v). This is Python's 'paired
   sweep', the largest single share of the profile. goo needs no pairing: both factors are the same triple.
6. **OpenMP**: `parallel for schedule(dynamic)` over the outer virtual index, `default(none)`, every loop counter private —
   the race of 23 Oct (TASKS 100) came from counters left shared.

## Memory, stated before allocation

Per thread: the orbit's buffers — 6 × 3 arrays of o³ (w, v, and one work array) for same spin, 2 × 3 for mixed — plus, in γ1,
2·o³·v for the paired sweep; plus the private outputs. In numbers (8 bytes each):

| molecule (cc-pVDZ) | o | v | paired sweep per thread | 16 threads |
|---|---|---|---|---|
| benzene⁺ | 15 | 93 | 5 MB | 0.08 GB |
| naphthalene⁺ | 24 | 146 | 32 MB | 0.5 GB |
| pyrene⁺ | 37 | 221 | 180 MB | 2.9 GB |

The kernel computes this figure from o, v and the thread count and refuses when it exceeds the memory it is given — the
closed-shell C pass of TASKS 346 allocates o·v³ arrays without asking, which is how pyrene's gradient went past 31.5 GB. The
integrals themselves (ovvv unpacked: o·v³, 3.2 GB for pyrene⁺ per spin block) are the larger part and are pyscf's; whether the
kernel can read them packed is the same question as TASKS 346's.

## Validation, each kernel before the next

1. Each kernel's outputs against `uccsd_t_blocked` (the three functions `lambda_intermediates`, `gamma1_intermediates`,
   `add_gamma2`) on H₂O⁺, NO and triplet water, all-electron and frozen core, 6-31G: ≤ 1e-12 (the line of
   `tests/test_uhf_t_blocked.py`, which compared the Python blocks with the whole-array code).
2. The gradient through `open_shell_cc.uccsd_t_point` with the kernels installed against the same point without: ≤ 1e-10
   Eh/bohr; and against finite differences of the energy, as `tests/test_open_shell_cc.py` does (≤ 1e-6).
3. Thread safety: 1 thread against 8 threads, bit for bit on the small outputs, ≤ 1e-13 elsewhere; a run under
   `-fsanitize=thread` once.
4. Benzene⁺/6-31G: time by part beside the profile above (536 / 113 / 90 s), then benzene⁺/cc-pVDZ beside 7,017 s. The factor
   measured there replaces the assumed 14 in TASKS 354's price.

## Order

γ1 mixed (baa, then bba by exchange) — the largest share and the hardest loop (the paired sweep); γ1 same spin; the lambda;
γ2. After γ1 the gain is known and the rest can be weighed. The install is `open_shell_cc`'s business (a switch in its
settings, default off until gate 1 covers it), as `t_density_fast.install()` is for closed shells.

## Upstream

A pull-request candidate for pyscf once it has carried our own anchors: `lib/cc/uccsd_t_lambda.c` and `uccsd_t_rdm.c` beside the
closed-shell files of pull request 3470, called from `uccsd_t_blocked.py` where the block size is one triple. Nobody upstream
works on this (no open pull request on the UCCSD(T) gradient on 1 Dec; the feature tracker's 'Faster CCSD(T)' line carries no
name). The user opens pull requests and answers reviewers himself; nothing is pushed or posted without his word.

## Not decided here

- Whether a same-spin triple loop over a ≤ b ≤ c with six buffers, or a < b < c with the diagonal handled apart, is simpler to
  get right; the closed-shell kernel's choice is the starting point.
- Complex amplitudes: the Python code conjugates throughout; the C kernels would be real only, refused otherwise, as the
  closed-shell ones are.
- pytblis as a cheaper middle step was dropped (TASKS 136 closed, 359): it removes the copies, not the per-call overhead.
