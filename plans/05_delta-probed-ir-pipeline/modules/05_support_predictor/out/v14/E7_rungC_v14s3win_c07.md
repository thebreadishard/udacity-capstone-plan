# Rung C (equivariant ΔH, C1 from scratch) — out/v14/E7_rungC_v14s3win_c07 (2026-12-02 17:26)

recipe: lr 0.000489 (cosine schedule), epochs 300, loss registered, aux weight 1.0, internal term both, output scale rms, inner validation 0.15, patience 300; pool layers A,A2,B,P3,P3c; sum aggregation; hybrid head + SQM α + rung B pair features; pattern f

| n | seed | hold-out | ring couplings | zero | ratio | corrected ω | zero ω | ΔH residual ratio | s |
|---|---|---|---|---|---|---|---|---|---|
| 1203 | 0 | (a) | 0.47 | 3.73 | 0.13 | 1.81 | 23.37 | 0.092 | 28491 |
| 1203 | 0 | (b) | 0.73 | 3.87 | 0.19 | 2.05 | 22.93 | 0.157 | 28491 |
| 1203 | 1 | (a) | 0.46 | 3.73 | 0.12 | 1.94 | 23.37 | 0.095 | 28296 |
| 1203 | 1 | (b) | 0.73 | 3.87 | 0.19 | 2.00 | 22.93 | 0.154 | 28296 |
| 1203 | 2 | (a) | 0.49 | 3.73 | 0.13 | 2.11 | 23.37 | 0.108 | 29206 |
| 1203 | 2 | (b) | 0.73 | 3.87 | 0.19 | 1.93 | 22.93 | 0.153 | 29206 |

wall 86524 s; read-out keys: ['block_median_rule_rms', 'block_rms', 'corrected_freq_rms', 'corrected_freq_rms_zero_rule', 'coupling_ratio', 'coupling_rms', 'coupling_zero_rms', 'dH_residual_ratio', 'diag_rms', 'duschinsky_overlap_median', 'duschinsky_overlap_p10']
