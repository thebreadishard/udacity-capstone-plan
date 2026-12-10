# Rung C (equivariant ΔH, C1 from scratch) — out/v16/E7_rungC_v16_c07 (2026-12-09 08:28)

recipe: lr 0.000489 (cosine schedule), epochs 300, loss registered, aux weight 1.0, internal term both, output scale rms, inner validation 0.15, patience 300; pool layers A,A2,B,P3,P3c; sum aggregation; hybrid head + SQM α + rung B pair features + sign carrier (ΔF_pq = F_low,pq · h on sign pairs); pattern f; primitives canonical, dihedrals cos, linear reference molecule, sign-free pair features

| n | seed | hold-out | ring couplings | zero | ratio | corrected ω | zero ω | ΔH residual ratio | s |
|---|---|---|---|---|---|---|---|---|---|
| 1196 | 0 | (a) | 0.34 | 3.73 | 0.09 | 1.30 | 23.37 | 0.074 | 27179 |
| 1196 | 0 | (b) | 0.69 | 3.87 | 0.18 | 1.82 | 22.93 | 0.151 | 27179 |
| 1196 | 1 | (a) | 0.34 | 3.73 | 0.09 | 2.46 | 23.37 | 0.094 | 27094 |
| 1196 | 1 | (b) | 0.70 | 3.87 | 0.18 | 2.06 | 22.93 | 0.157 | 27094 |
| 1196 | 2 | (a) | 0.34 | 3.73 | 0.09 | 1.74 | 23.37 | 0.081 | 27322 |
| 1196 | 2 | (b) | 0.72 | 3.87 | 0.19 | 2.00 | 22.93 | 0.156 | 27322 |

wall 82132 s; read-out keys: ['block_median_rule_rms', 'block_rms', 'corrected_freq_rms', 'corrected_freq_rms_zero_rule', 'coupling_ratio', 'coupling_rms', 'coupling_zero_rms', 'dH_residual_ratio', 'diag_rms', 'duschinsky_overlap_median', 'duschinsky_overlap_p10']
