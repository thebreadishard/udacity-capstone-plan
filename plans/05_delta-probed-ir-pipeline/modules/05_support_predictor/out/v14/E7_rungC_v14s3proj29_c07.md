# Rung C (equivariant ΔH, C1 from scratch) — out/v14/E7_rungC_v14s3proj29_c07 (2026-12-03 18:08)

recipe: lr 0.000489 (cosine schedule), epochs 300, loss registered, aux weight 1.0, internal term both, output scale rms, inner validation 0.15, patience 300; pool layers A,A2,B,P3,P3c; sum aggregation; hybrid head + SQM α + rung B pair features; pattern f

| n | seed | hold-out | ring couplings | zero | ratio | corrected ω | zero ω | ΔH residual ratio | s |
|---|---|---|---|---|---|---|---|---|---|
| 1022 | 0 | (a) | 0.89 | 3.73 | 0.24 | 2.15 | 23.37 | 0.143 | 22387 |
| 1022 | 0 | (b) | 1.45 | 3.87 | 0.38 | 2.81 | 22.93 | 0.270 | 22387 |
| 1022 | 0 | (sel) | 1.15 | 3.96 | 0.29 | 2.42 | 23.26 | 0.183 | 22387 |
| 1022 | 1 | (a) | 0.55 | 3.73 | 0.15 | 2.24 | 23.37 | 0.109 | 21196 |
| 1022 | 1 | (b) | 0.93 | 3.87 | 0.24 | 2.39 | 22.93 | 0.191 | 21196 |
| 1022 | 1 | (sel) | 1.13 | 3.96 | 0.28 | 2.56 | 23.26 | 0.179 | 21196 |
| 1022 | 2 | (a) | 1.09 | 3.73 | 0.29 | 2.50 | 23.37 | 0.167 | 20886 |
| 1022 | 2 | (b) | 1.67 | 3.87 | 0.43 | 2.91 | 22.93 | 0.305 | 20886 |
| 1022 | 2 | (sel) | 1.20 | 3.96 | 0.30 | 2.58 | 23.26 | 0.187 | 20886 |

wall 65085 s; read-out keys: ['block_median_rule_rms', 'block_rms', 'corrected_freq_rms', 'corrected_freq_rms_zero_rule', 'coupling_ratio', 'coupling_rms', 'coupling_zero_rms', 'dH_residual_ratio', 'diag_rms', 'duschinsky_overlap_median', 'duschinsky_overlap_p10']
