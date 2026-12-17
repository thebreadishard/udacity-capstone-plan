# Rung C (equivariant ΔH, C1 from scratch) — out/v14/E7_rungC_v14cs31b_inputs (2026-12-07 21:02)

recipe: lr 0.000489 (cosine schedule), epochs 300, loss registered, aux weight 1.0, internal term both, output scale rms, inner validation 0.15, patience 300; pool layers A,A2,B,P3,P3c; sum aggregation; hybrid head + SQM α + rung B pair features; pattern f; primitives canonical, dihedrals cos, linear reference molecule

| n | seed | hold-out | ring couplings | zero | ratio | corrected ω | zero ω | ΔH residual ratio | s |
|---|---|---|---|---|---|---|---|---|---|
| 1002 | 1 | (a) | 0.38 | 3.73 | 0.10 | 1.53 | 23.37 | 0.079 | 21098 |
| 1002 | 1 | (b) | 0.73 | 3.87 | 0.19 | 2.06 | 22.93 | 0.155 | 21098 |
| 1002 | 1 | (sel) | 1.55 | 4.19 | 0.37 | 2.51 | 23.55 | 0.202 | 21098 |

wall 21608 s; read-out keys: ['block_median_rule_rms', 'block_rms', 'corrected_freq_rms', 'corrected_freq_rms_zero_rule', 'coupling_ratio', 'coupling_rms', 'coupling_zero_rms', 'dH_residual_ratio', 'diag_rms', 'duschinsky_overlap_median', 'duschinsky_overlap_p10']
