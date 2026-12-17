# Rung C (equivariant ΔH, C1 from scratch) — out/v14/E7_rungC_v14s3other29_c07 (2026-12-04 12:12)

recipe: lr 0.000489 (cosine schedule), epochs 300, loss registered, aux weight 1.0, internal term both, output scale rms, inner validation 0.15, patience 300; pool layers A,A2,B,P3,P3c; sum aggregation; hybrid head + SQM α + rung B pair features; pattern f; ls pattern target (λ_rel 0.001)

| n | seed | hold-out | ring couplings | zero | ratio | corrected ω | zero ω | ΔH residual ratio | s |
|---|---|---|---|---|---|---|---|---|---|
| 1022 | 0 | (a) | 0.67 | 3.73 | 0.18 | 2.48 | 23.37 | 0.124 | 21016 |
| 1022 | 0 | (b) | 0.97 | 3.87 | 0.25 | 2.59 | 22.93 | 0.196 | 21016 |
| 1022 | 0 | (sel) | 1.27 | 3.96 | 0.32 | 2.68 | 23.26 | 0.195 | 21016 |
| 1022 | 1 | (a) | 0.68 | 3.73 | 0.18 | 2.50 | 23.37 | 0.134 | 20931 |
| 1022 | 1 | (b) | 1.01 | 3.87 | 0.26 | 2.72 | 22.93 | 0.206 | 20931 |
| 1022 | 1 | (sel) | 1.19 | 3.96 | 0.30 | 2.73 | 23.26 | 0.186 | 20931 |
| 1022 | 2 | (a) | 0.97 | 3.73 | 0.26 | 2.50 | 23.37 | 0.152 | 21136 |
| 1022 | 2 | (b) | 1.57 | 3.87 | 0.41 | 2.88 | 22.93 | 0.296 | 21136 |
| 1022 | 2 | (sel) | 1.28 | 3.96 | 0.32 | 2.45 | 23.26 | 0.194 | 21136 |

wall 63658 s; read-out keys: ['block_median_rule_rms', 'block_rms', 'corrected_freq_rms', 'corrected_freq_rms_zero_rule', 'coupling_ratio', 'coupling_rms', 'coupling_zero_rms', 'dH_residual_ratio', 'diag_rms', 'duschinsky_overlap_median', 'duschinsky_overlap_p10']
