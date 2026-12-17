# The user's word on the open-shell pilot, and what psi4 and Gaussian do that pyscf does not (2 Dec 2026)

*Written 02 Dec 2026, 07:3x, by a cloud session the user spoke to from the road while the laptop slept. For the session on
the laptop. Branch `claude/quirky-cori-mkhxcc` (this note and one commit on `TASKS.md`); nothing was computed or launched.*

## 1. What the user decided

On TASKS 357 (`PreRegistration_2026-12-01_Open_Shell_Anchor_Recipe.md`), in his words:
'Notitie gelezen. Akkoord voor de UHF/cc-pVDZ-ronde en een klein ringkation.'

So both parts of the pilot have his word:

1. the UHF/cc-pVDZ survey of the candidate cations of TASKS 354 (the table of <S²> and the lowest orbital-Hessian
   eigenvalue; it sets R3's line by amendment and may move R2's);
2. one small ring cation without a Jahn–Teller case through the whole recipe, S1 on all its modes.

Nothing is computed on an anchor before the amendment that follows the pilot.

**On the board (this branch, not yet on master):** row 357 went from `[User]` to `[Now]`, its `*Waits for:*` became the
user's word and a `*Next:*`, the track index moved 357 from 'user' to 'now', and its line was taken out of 'Waiting on the
user' by hand (the table's generator, TASKS 353, was not run). `tasks_board.py check` passed. To bring it home: merge
`origin/claude/quirky-cori-mkhxcc` into master, or redo the edit there if the board has moved on since 06:13 — the change
touches only `TASKS.md` and this note, so it needs no review record.

## 2. The user's question: does another package do what pyscf cannot?

**How far to trust this section.** psicode.org could not be reached from the cloud session. The psi4 lines are what a web
search returned of the manual's tables (versions 1.7 and 1.9), the Gaussian lines what it returned of the CCSD keyword page
(Gaussian 16, rev. C.01). Lines marked *memory* were not read anywhere. Nothing here is validated; before any of it enters
the registration or a decision, read the capabilities table of the psi4 version we run.

| What an open-shell anchor would want | pyscf | psi4 | Gaussian 16 |
|---|---|---|---|
| UHF-CCSD(T) analytic gradient | yes (≥ 2.15.0, with our blocked (T) density; the recipe's reference) | yes, per the 1.7 table; *memory:* all-electron only, no frozen core | no — CCSD(T) gradients are numerical, for every reference |
| ROHF-CCSD(T) analytic gradient (the real gap) | no (`grad/uccsd.py` refuses non-canonical orbitals) | no — ROHF-CCSD(T) is energy only | no — RO-CCSD(T) is energy only |
| ROHF-CCSD(T) energies (route S1) | yes | yes | yes |
| ROHF-CCSD analytic gradient, no triples | no | yes | not found |
| UHF DF-MP2 analytic gradient | no (ours is restricted only; TASKS 356) | yes, DFOCC — what `probes/dfmp2_rows.py --multiplicity` uses | *memory:* analytic UMP2 gradients and analytic UMP2 frequencies, conventional |
| Orbital-optimised MP2 with a gradient | no | yes — DF-OMP2 in DFOCC, UHF and ROHF references (`mp2_type df`) | *memory:* no |

What follows from it:

- **No package of the three closes the main gap.** For an ROHF reference all three give CCSD(T) energies only, so the second
  route stays what the registration says it is: energies along the modes. *Memory:* CFOUR has an analytic ROHF-CCSD(T)
  gradient — the one to read about if the pilot shows that UHF falls short.
- **psi4's contribution is the MP2 step**, and the registration already counts on it: TASKS 358 measures the step by UMP2
  and by DF-OMP2, both in psi4's DFOCC. Nothing new for the recipe.
- **psi4 is not a second implementation of our reference as it stands**, if the frozen-core limit holds (*memory*): our
  recipe freezes the core. Worth one read of the manual, because an all-electron UHF-CCSD(T) gradient of a small cation
  from psi4 against pyscf's would still be an independent check of our blocked (T) density.
- **Gaussian adds nothing the pilot needs.** Two modest uses, both behind a licence (possibly through the UvA) and closed
  source: an analytic UMP2 Hessian of one small cation as an independent counterpart (if the *memory* line holds), and
  one more counterpart for RO-CCSD(T) energies.

## 3. Left open, for the laptop session to decide

- Whether the two possible checks above deserve a TASKS row (psi4 all-electron UHF-CCSD(T) gradient against ours; a CFOUR
  read). No row was opened from the cloud session: both rest on unread lines.
- The pilot's run spec and its launch (`tools/runspec.py launch`), on the laptop.

## Sources

- psi4 manual 1.7, CC: Coupled Cluster Theory — https://psicode.org/psi4manual/1.7.x/cc.html (through a search result)
- psi4 manual 1.9, OCC and DFOCC — https://psicode.org/psi4manual/1.9.x/occ.html (through a search result)
- Gaussian 16, keyword CCSD (rev. C.01) — https://gaussian.com/?p=2144 (through a search result)
