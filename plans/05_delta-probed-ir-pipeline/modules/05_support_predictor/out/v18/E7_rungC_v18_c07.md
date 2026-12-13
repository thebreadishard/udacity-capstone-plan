# Rung C (equivariant ΔH, C1 from scratch) — out/v18/E7_rungC_v18_c07 (2026-12-12 21:05)

recipe: lr 0.000489 (cosine schedule), epochs 300, loss registered, aux weight 1.0, internal term both, output scale rms, inner validation 0.15, patience 300; pool layers A,A2,B,P3,P3c; sum aggregation; hybrid head + SQM α + rung B pair features + sign carrier (ΔF_pq = F_low,pq · h on sign pairs); pattern f; primitives canonical_spatial, dihedrals cos, linear reference molecule, sign-free pair features

| n | seed | hold-out | ring couplings | zero | ratio | corrected ω | zero ω | ΔH residual ratio | s |
|---|---|---|---|---|---|---|---|---|---|
| 1196 | 0 | (a) | 0.34 | 3.72 | 0.09 | 1.54 | 23.37 | 0.078 | 28091 |
| 1196 | 0 | (b) | 0.69 | 3.87 | 0.18 | 2.03 | 22.93 | 0.152 | 28091 |
| 1196 | 1 | (a) | 0.35 | 3.72 | 0.09 | 1.53 | 23.37 | 0.085 | 28672 |
| 1196 | 1 | (b) | 0.71 | 3.87 | 0.18 | 1.98 | 22.93 | 0.149 | 28672 |
| 1196 | 2 | (a) | 0.32 | 3.72 | 0.09 | 1.96 | 23.37 | 0.082 | 28330 |
| 1196 | 2 | (b) | 0.68 | 3.87 | 0.18 | 2.21 | 22.93 | 0.149 | 28330 |

wall 85701 s; read-out keys: ['block_median_rule_rms', 'block_rms', 'corrected_freq_rms', 'corrected_freq_rms_zero_rule', 'coupling_ratio', 'coupling_rms', 'coupling_zero_rms', 'dH_residual_ratio', 'diag_rms', 'duschinsky_overlap_median', 'duschinsky_overlap_p10']
