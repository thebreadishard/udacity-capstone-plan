# Rung C (equivariant ΔH, C1 from scratch) — out/v14/E7_rungC_v14cs31a_inputs (2026-12-07 09:01)

recipe: lr 0.000489 (cosine schedule), epochs 300, loss registered, aux weight 1.0, internal term both, output scale rms, inner validation 0.15, patience 300; pool layers A,A2,B,P3,P3c; sum aggregation; hybrid head + SQM α + rung B pair features; pattern f; primitives canonical, dihedrals cos, linear reference molecule

| n | seed | hold-out | ring couplings | zero | ratio | corrected ω | zero ω | ΔH residual ratio | s |
|---|---|---|---|---|---|---|---|---|---|
| 1002 | 0 | (a) | 0.39 | 3.73 | 0.10 | 1.41 | 23.37 | 0.080 | 21012 |
| 1002 | 0 | (b) | 0.73 | 3.87 | 0.19 | 2.03 | 22.93 | 0.156 | 21012 |
| 1002 | 0 | (sel) | 1.55 | 4.19 | 0.37 | 2.92 | 23.55 | 0.206 | 21012 |

wall 21460 s; read-out keys: ['block_median_rule_rms', 'block_rms', 'corrected_freq_rms', 'corrected_freq_rms_zero_rule', 'coupling_ratio', 'coupling_rms', 'coupling_zero_rms', 'dH_residual_ratio', 'diag_rms', 'duschinsky_overlap_median', 'duschinsky_overlap_p10']
