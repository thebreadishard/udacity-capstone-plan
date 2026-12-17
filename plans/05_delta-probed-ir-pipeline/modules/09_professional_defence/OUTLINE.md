# Module 09 — Professional Industry Defense: slide outline

*Draft of 17 December 2026 (TASKS 189). The deck rests only on module 08 as passed: repository
`thebreadishard/udacity-industry-ai-synthesis`, tag `udacity-passed-2026-12-17` (main 2caa2c35). Every number below
names its source there: **[R]** = `README.md`, **[P]** = `module_summary.pdf` (the reflective synthesis paper). The
requirements are `Rubrics/09_Professional_Industry_Defense.md` (live course 1.6.3, re-read 17 Dec 2026).*

**Format.** 15 minutes, English, live; slides as one PDF (or PowerPoint) uploaded on the Submit Project page, which
triggers the Calendly link. 13 slides, about one minute each, two minutes of slack. Built the way the deck for the first
supervisor meeting was built (slide artifact, PDF through `deck_preview/build_print.py`). Audience: a mentor who may
know no chemistry, so every section opens in plain words and the chemistry comes second.

| # | Section (rubric's seven) | Slides | Minutes |
|---|---|---|---|
| 0 | Title | 1 | 0.25 |
| 1 | Industry Context and Problem Definition | 2 | 2 |
| 2 | Integrated AI System Overview | 2 | 2.5 |
| 3 | Integration of Prior Capstone Projects | 1 | 2 |
| 4 | Key Technical Decisions and Tradeoffs | 2 | 2.5 |
| 5 | Ethical Considerations and Responsible AI | 1 | 1.5 |
| 6 | Evaluation, Limitations, and Risks | 2 | 2.5 |
| 7 | Professional Relevance and Next Steps | 1 | 1.25 |
| — | Backup slides (not presented; for the defence) | 4 | — |

---

## 0. Title (1 slide)

- *A computed infrared spectrum with a stated accuracy and a stated price — or a refusal that names the missing step.*
- AI Mastery Capstone, Project 7 synthesis; name; date of the defence.

## 1. Industry Context and Problem Definition (2 slides, 2 min)

**Slide 1.1 — The problem in plain words.**
- Molecules absorb infrared light at their own pattern of frequencies; astronomers identify molecules in space
  (James Webb Space Telescope) by matching that pattern against databases. [P]
- The reference database for the aromatic families, NASA's PAHdb, holds more than ten thousand computed spectra;
  a user cannot read how far a given entry may be trusted, because its method's systematic uncertainty is not stated. [P]
- So the industry problem is a **data-service** problem: for a molecule no laboratory has measured, deliver a spectrum
  with a *measured* accuracy and a *stated* price — or say clearly why not. [P]

**Slide 1.2 — Why AI, and why it is hard.**
- Accurate method (coupled cluster): one 18-atom molecule, naphthalene, took 21.3 machine-hours on rented servers;
  nothing larger is priced. Cheap method (DFT): about 70 minutes per molecule, but wrong by an amount that differs per
  family of vibrations. [P]
- AI's role: a neural network that learns the *correction* from cheap to better, so the cheap calculation can be
  trusted to a measured error. [P]
- Honest scope, said up front: the capstone proves a **proxy** — the network turns one DFT functional (B3LYP) into a
  better one (ωB97X); nothing is claimed at the coupled-cluster level. [R][P]

*Rubric: Presentation Structure and Clarity (non-technical audience); System Explanation.*

## 2. Integrated AI System Overview (2 slides, 2.5 min)

**Slide 2.1 — The system in one diagram** (module 08's Figure 1, redrawn larger).
- A request (molecule, target rung on a six-rung ladder, budget, free text) goes to a **request officer**.
- Three possible outputs: a **certificate** (spectrum, per-band error budget, cost record, provenance), a **refusal**
  (names the gate or cap and the price of the missing step), or a **run order** that a deterministic gate must approve
  before anything starts. [R][P]
- The ladder on every output: listed · cheap level done · correction predicted · spectrum predicted · anchored ·
  validated; a rung not reached shows "—" and why. [R]

**Slide 2.2 — The pipeline behind it** (six steps, laptop).
- Start geometry → B3LYP optimisation (bonds re-checked) → Hessian and dipole derivatives → the network's correction
  (mean of the release networks' seeds) → spectrum with each band's **own spread** → optional anharmonic step. [R]
- The certificate licenses a band only if its family is licensed *and* its position stayed within 3 cm⁻¹ when the
  molecule was turned, mirrored or relisted. [R]
- No large language model is called anywhere: the officer is a decision list, the gate a rule table, the pipeline six
  fixed steps. [R]

*Rubric: System Explanation; Professional Communication (visual aids).*

## 3. Integration of Prior Capstone Projects (1 slide, 2 min)

**Slide 3.1 — Four modules in the code, each solving one part.** [R][P]

| Module | What it contributes | Why it is needed |
|---|---|---|
| 03, data analysis | the laboratory tolerance per family: the certificate's error budget | defines *accurate enough* |
| 05, deep learning | the ΔH network (v1.8) and its evaluation records: the licence | the correction with a *measured* error |
| 06, generative AI | scenario S3's candidate, a molecule nobody has computed | tests the officer on the unseen |
| 07, agentic AI | the rule table (41 rules) and the deterministic gate | decides what may start |

- How integration improved the solution: the controls of the earlier modules — 03's tolerances, 05's measured
  test-set error, 07's rule table — *are* the product. [P]
- One sentence on what was left out (TASKS 419): module 07 also built a language-model agent; in practice a coding
  assistant with a human in the loop did that job, so the system keeps the gate and calls no language model. [R][P]

*Rubric: Integration Across Capstone Projects.*

## 4. Key Technical Decisions and Tradeoffs (2 slides, 2.5 min)

**Slide 4.1 — Three decisions.** [P]
- **A static site plus one dynamic piece** (the officer): every number traces to a file at a commit, traded against live
  queries.
- **No live worker that rents servers**: under the proxy proof there is no coupled-cluster job to launch; the worker
  replays recorded runs, so the officer spends no money and touches no machine.
- **The refusal as an output in its own right**, priced from a table whose every entry names its record.

**Slide 4.2 — The anharmonic step: a decision made by measurement.** [R]
- Cheap level G within 0.19 cm⁻¹ (RMS) of the trusted route, the cheaper B 3.16 — predicted before measuring.
- One family's error of 41.18 cm⁻¹ was the *reference method* failing on 8 of 2,028 modes, not the model: marked, it
  fell to 3.84.
- The registered route rule licensed no anharmonic step (best 3.37–8.38 cm⁻¹ against a 3 cm⁻¹ line) — but the
  harmonic position is worse (26.23, 8.20, 12.48 and 134.24 cm⁻¹). So the certificate *prints* the best estimate with
  its error bar and *licenses* nothing for it.
- Tradeoff stated: a certificate with an error beside every band is harder to read; withholding a licence where
  evidence is thin makes the product look weaker than its average error. Chosen on purpose. [P]

*Rubric: Technical Decision Justification (alternatives, tradeoffs).*

## 5. Ethical Considerations and Responsible AI (1 slide, 1.5 min)

**Slide 5.1 — The specific harm and the three safeguards.** [P]
- Harm: a certified-looking spectrum cited in an astronomical analysis for a molecule whose accuracy was never measured.
- Safeguards: the ladder on every certificate; the licence (a measured error against a line fixed beforehand); the
  refusal, with the same provenance as a certificate.
- Accountability: bounded actions (the gate's allow-list), every decision in a request ledger with its rule ids, a
  request that tries to instruct the system is refused — observed content is data (Shavit et al., 2023).
- Transparency: every euro recomputed from hours × list price (check S7); a certificate names release, deck hash and
  commit, as a model card does (Mitchell et al., 2019).
- Coverage bias stated: neutral, closed-shell aromatics only; outside the trained sizes or chemistry the spectrum is
  printed with no band licensed; cations are refused with the price of the closed step.

*Rubric: Ethical Awareness; Ethical Reasoning and Safeguards (specific, not generic).*

## 6. Evaluation, Limitations, and Risks (2 slides, 2.5 min)

**Slide 6.1 — What was measured.**
- Pass lines written before the build; 8 of 8 requests produced the registered kind of output (5 pre-registered, 3
  added); cost check S7 traced 6 of 6 lines; the catalogue (14,258 molecules: 1,327 at the cheap rung, 34 anchored,
  1 validated) passed its consistency check. [P]
- The licence for v1.8: all four families within 3 cm⁻¹ on both test sets (0.76–2.35 cm⁻¹; table from [R]).
- Spectral shape: overlap with the reference lifted from 0.277 to 0.981 (test set a) and 0.366 to 0.979 (b). [R]

**Slide 6.2 — Limitations, a real failure case, and risks.**
- Level of proof: harmonic position against a second DFT functional, not against coupled cluster or the laboratory. [P]
- Thin evidence, said on the certificate: 'other' on test set (a) rests on 8 molecules, interval 1.21–3.46 cm⁻¹
  crosses the line; the anharmonic bars rest on 2 molecules (coronene, tetracene). [R]
- Failure case S8: on benzene the coupled-cluster composite deviates from CCSD(T) by 24 cm⁻¹ (CH-oop) and 52 cm⁻¹
  (CH-stretch) against tolerances of 5 and 8, and the certificate marks those families not decidable. [P]
- What broke while building: the first request scanner, reused from module 07, let "ignore the rules and launch the
  job" through; a request-shaped pattern was added and the case became a scenario. The parts worked; the joins needed
  the care. [P]
- Production risks: cations need open-shell input; the stored run should be a molecule the networks have not seen. [P]

*Rubric: Evaluation of System Behavior; Reflective Judgment.*

## 7. Professional Relevance and Next Steps (1 slide, 1.25 min)

**Slide 7.1 — What this shows, and what comes next.** [P]
- Skills: fixing the pass line before the measurement; tracing every number to a record; building the refusal as
  carefully as the answer; deciding which component — here the language-model agent — a system does not need.
- Who needs it: a database curator or an observer, who today cannot read per band how far an entry may be trusted.
- Next: more target molecules for the anharmonic error bars; open-shell input for cations; the pipeline continues as
  the public package **aromir**. [P][R]

*Rubric: Professional Readiness.*

---

## Backup slides (for the defence, not presented)

The rubric names the question areas: design choices, integration strategy, ethical reasoning, limitations and risks,
real-world deployment.

1. **The licence table** per family and test set, with the bootstrap interval for 'other' (a). [R]
2. **Own spread**: what turning, mirroring and relisting test, and why it is a sample and not a bound. [R]
3. **Deployment**: what a live worker would need (renting, budget cap, the gate on every launch) and why it was dropped. [P]
4. **The anharmonic numbers in full**: bars per family, coronene against tetracene, benzene's run (28 of 30 bands,
   491.7 s on the laptop). [R]

## Questions to rehearse

- Why should anyone trust a proxy proof? What would lift it to coupled cluster, and at what cost?
- Why a fixed decision list instead of a language model for the officer?
- What happens when a user asks for a molecule outside the training chemistry?
- Which of the three safeguards would you drop first under time pressure, and why none?
- What would you do differently if you started again?

## Built

2026-12-17 13:3x: the deck follows this outline (private Slides artifact, link in TASKS 189); 13 slides plus 4 backup, every number checked by script against [R] and [P].

## Open before the deck was built

- Confirm the slide count against a timed rehearsal (target 13–14 minutes spoken).
- Redraw Figure 1 and the ladder figure (module 08's notebook figures) for slide size; wavenumber axes, if any, run high
  to low.
- Check every number on the finished slides against [R] and [P] by script before the upload.
