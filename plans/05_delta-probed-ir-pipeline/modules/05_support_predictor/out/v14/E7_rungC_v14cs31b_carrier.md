# Rung C (equivariant ΔH, C1 from scratch) — out/v14/E7_rungC_v14cs31b_carrier (2026-12-08 03:02)

recipe: lr 0.000489 (cosine schedule), epochs 300, loss registered, aux weight 1.0, internal term both, output scale rms, inner validation 0.15, patience 300; pool layers A,A2,B,P3,P3c; sum aggregation; hybrid head + SQM α + rung B pair features + sign carrier (ΔF_pq = F_low,pq · h on sign pairs); pattern f; primitives canonical, dihedrals cos, linear reference molecule, sign-free pair features

| n | seed | hold-out | ring couplings | zero | ratio | corrected ω | zero ω | ΔH residual ratio | s |
|---|---|---|---|---|---|---|---|---|---|
| 1002 | 1 | (a) | 0.41 | 3.73 | 0.11 | 2.16 | 23.37 | 0.107 | 21354 |
| 1002 | 1 | (b) | 0.74 | 3.87 | 0.19 | 1.99 | 22.93 | 0.163 | 21354 |
| 1002 | 1 | (sel) | 1.54 | 4.19 | 0.37 | 2.84 | 23.55 | 0.204 | 21354 |

wall 21837 s; read-out keys: ['block_median_rule_rms', 'block_rms', 'corrected_freq_rms', 'corrected_freq_rms_zero_rule', 'coupling_ratio', 'coupling_rms', 'coupling_zero_rms', 'dH_residual_ratio', 'diag_rms', 'duschinsky_overlap_median', 'duschinsky_overlap_p10']
