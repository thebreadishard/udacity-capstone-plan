# v1.4 final read

Winner c07 (projected) against the other target (ls), both trained with the selection split on one corpus (§15), on its selection set (29:0.15: 181 molecules of 24 scaffold cores, 0 of biphenylene; A_519351d19c not read, its twin trained in both arms (TASKS 129)): better on (sel) CH-stretch, (sel) other, worse on (sel) ring-ip, (sel) CH-oop, (sel) coupling_ratio — the choice stands

On the registered set (all 180 read; nothing is excluded, so it is the scored set): better on (sel) CH-stretch, (sel) other, worse on (sel) ring-ip, (sel) CH-oop, (sel) coupling_ratio — the same decision.

The winner's models below are c07 retrained on the whole pool, selection set included, without any hold-out molecule's twin of any charge (--holdout-twins drop-any-charge, TASKS 253; seeds 0, 1, 2; best epochs 197, 124, 199 / 300): the selection split had taken every derivative of biphenylene, a hold-out (a) molecule, out of the training pool, and the carried version, trained on the whole pool with the selection set (§14), trained on them. Their selection-set scores are not shown: they trained on that set.

The carried side is version 1.4 (chain v14_clean; out/v14/E7_rungC_v14s3clean_c00_control_model_n1082_seed0.pt, out/v14/E7_rungC_v14s3clean_c00_control_model_n1082_seed1.pt, out/v14/E7_rungC_v14s3clean_c00_control_model_n1082_seed2.pt), as the model registry carries it, read in its own chain's evals (eval_clean_seed0.json, eval_clean_seed1.json, eval_clean_seed2.json) — in place of the frozen list's carried models (out/E7_rungC_chain35_analytic_model_n750_seed0.pt, out/E7_rungC_chain35_analytic_model_n750_seed1.pt, out/E7_rungC_chain35_analytic_model_n750_seed2.pt), named when the search was registered and not rewritten (§14: the winner is read against the carried version, 1.4). Both sides trained on the whole pool without any hold-out molecule's twin of any charge, so §12's expectation, stated against the frozen list's carried models, no longer tests more data here; it is printed as before.

## The promotion: hold-out (a) on its eight clean molecules (a8), and hold-out (b)

| hold-out | quantity | v1.4 winner | carried | difference | beyond 2 SE |
|---|---|---|---|---|---|
| (a8) | ring-ip | 1.31 (1.19–1.40) | 1.55 (1.37–1.77) | -0.24 | no |
| (a8) | CH-stretch | 1.19 (0.89–1.75) | 1.15 (0.92–1.34) | +0.04 | no |
| (a8) | CH-oop | 1.50 (1.08–2.06) | 2.22 (2.10–2.35) | -0.73 | yes |
| (a8) | other | 3.30 (3.02–3.77) | 2.91 (2.79–3.10) | +0.39 | no |
| (a8) | coupling_ratio | 0.136 (0.132–0.142) | 0.147 (0.143–0.150) | -0.011 | yes |
| (b) | ring-ip | 1.52 (1.47–1.61) | 1.64 (1.49–1.89) | -0.12 | no |
| (b) | CH-stretch | 1.78 (1.55–2.09) | 2.02 (1.55–2.32) | -0.24 | no |
| (b) | CH-oop | 1.35 (1.23–1.44) | 1.72 (1.41–1.96) | -0.38 | yes |
| (b) | other | 2.52 (2.44–2.69) | 3.68 (3.20–4.15) | -1.16 | yes |
| (b) | coupling_ratio | 0.155 (0.152–0.157) | 0.170 (0.164–0.177) | -0.015 | yes |

**Promotion: promoted over version 1.4** (decision 57 as amended on 17 November: the composite below the carried version's beyond the Student-t line, and no read-out worse beyond two SE).

- Composite (each read-out over its line, mean over hold-outs × read-outs, per seed): 0.598 against 0.690, difference -0.092; the line is −0.063 (t 2.790 at 4.0 degrees of freedom × combined SE 0.0226): below it.
- Guard (no read-out worse beyond two SE): none.
- Beside them, deciding nothing — the rule of 26 Oct (none worse at the reported precision, one better): not promoted, worse on (a8) CH-stretch, (a8) other, better on 8.

## Beside it, deciding nothing: hold-out (a) on all ten molecules

The eight decide (§14's addition of 16 Nov). Version 1.4 and the winner both trained without any hold-out molecule's twin of any charge, so neither side trained on a twin of any of the ten; they are printed as before.

| hold-out | quantity | v1.4 winner | carried | difference | beyond 2 SE |
|---|---|---|---|---|---|
| (a) | ring-ip | 1.23 (1.12–1.30) | 1.46 (1.30–1.66) | -0.23 | no |
| (a) | CH-stretch | 1.11 (0.84–1.62) | 1.12 (0.95–1.25) | -0.01 | no |
| (a) | CH-oop | 1.42 (1.08–1.92) | 2.09 (1.99–2.13) | -0.67 | yes |
| (a) | other | 3.06 (2.81–3.49) | 2.76 (2.64–2.95) | +0.30 | no |
| (a) | coupling_ratio | 0.127 (0.123–0.132) | 0.139 (0.135–0.142) | -0.012 | yes |
| (b) | ring-ip | 1.52 (1.47–1.61) | 1.64 (1.49–1.89) | -0.12 | no |
| (b) | CH-stretch | 1.78 (1.55–2.09) | 2.02 (1.55–2.32) | -0.24 | no |
| (b) | CH-oop | 1.35 (1.23–1.44) | 1.72 (1.41–1.96) | -0.38 | yes |
| (b) | other | 2.52 (2.44–2.69) | 3.68 (3.20–4.15) | -1.16 | yes |
| (b) | coupling_ratio | 0.155 (0.152–0.157) | 0.170 (0.164–0.177) | -0.015 | yes |

On the ten the same rule would read: promoted.

- Composite (each read-out over its line, mean over hold-outs × read-outs, per seed): 0.579 against 0.673, difference -0.094; the line is −0.061 (t 2.777 at 4.0 degrees of freedom × combined SE 0.0219): below it.
- Guard (no read-out worse beyond two SE): none.
- Beside them, deciding nothing — the rule of 26 Oct (none worse at the reported precision, one better): not promoted, worse on (a) other, better on 9.

§12's expectation — corrected ω rms in cm⁻¹, mean of the seeds: hold-out (b) winner 1.85 against carried 2.05 (expected below: held); hold-out (a) winner 2.10 against carried 2.05 (expected not above: **did not hold** — (a) is looked at per molecule before the promotion is decided). The expectation decides nothing; the promotion rule does.

§12's prediction — biphenylene (A_72b86c2331) on hold-out (a), corrected ω rms in cm⁻¹ per seed: winner 1.67, 3.10, 1.51 (mean 2.09), carried 2.04, 2.89, 1.55 (mean 2.16); the winner's mean at most 4.7: **PASS**.
