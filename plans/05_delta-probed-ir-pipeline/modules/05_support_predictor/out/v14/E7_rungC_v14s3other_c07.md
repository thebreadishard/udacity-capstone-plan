# Rung C (equivariant ΔH, C1 from scratch) — out/v14/E7_rungC_v14s3other_c07 (2026-12-01 19:47)

recipe: lr 0.000489 (cosine schedule), epochs 300, loss registered, aux weight 1.0, internal term both, output scale rms, inner validation 0.15, patience 300; pool layers A,A2,B,P3,P3c; sum aggregation; hybrid head + SQM α + rung B pair features; pattern f; ls pattern target (λ_rel 0.001)

| n | seed | hold-out | ring couplings | zero | ratio | corrected ω | zero ω | ΔH residual ratio | s |
|---|---|---|---|---|---|---|---|---|---|
| 1009 | 0 | (a) | 0.53 | 3.73 | 0.14 | 2.25 | 23.37 | 0.114 | 24643 |
| 1009 | 0 | (b) | 0.82 | 3.87 | 0.21 | 2.23 | 22.93 | 0.173 | 24643 |
| 1009 | 0 | (sel) | 0.99 | 4.47 | 0.22 | 2.81 | 24.74 | 0.148 | 24643 |
| 1009 | 1 | (a) | 0.52 | 3.73 | 0.14 | 1.86 | 23.37 | 0.097 | 28068 |
| 1009 | 1 | (b) | 0.93 | 3.87 | 0.24 | 2.31 | 22.93 | 0.189 | 28068 |
| 1009 | 1 | (sel) | 1.00 | 4.47 | 0.22 | 2.77 | 24.74 | 0.149 | 28068 |
| 1009 | 2 | (a) | 0.57 | 3.73 | 0.15 | 2.39 | 23.37 | 0.120 | 24631 |
| 1009 | 2 | (b) | 0.78 | 3.87 | 0.20 | 2.17 | 22.93 | 0.167 | 24631 |
| 1009 | 2 | (sel) | 0.96 | 4.47 | 0.21 | 2.88 | 24.74 | 0.149 | 24631 |

wall 78007 s; read-out keys: ['block_median_rule_rms', 'block_rms', 'corrected_freq_rms', 'corrected_freq_rms_zero_rule', 'coupling_ratio', 'coupling_rms', 'coupling_zero_rms', 'dH_residual_ratio', 'diag_rms', 'duschinsky_overlap_median', 'duschinsky_overlap_p10']
