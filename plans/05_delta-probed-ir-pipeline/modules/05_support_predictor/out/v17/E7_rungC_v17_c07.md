# Rung C (equivariant ΔH, C1 from scratch) — out/v17/E7_rungC_v17_c07 (2026-12-11 21:24)

recipe: lr 0.000489 (cosine schedule), epochs 300, loss registered, aux weight 1.0, internal term both, output scale rms, inner validation 0.15, patience 300; pool layers A,A2,B,P3,P3c; sum aggregation; hybrid head + SQM α + rung B pair features + sign carrier (ΔF_pq = F_low,pq · h on sign pairs); pattern f; primitives canonical_spatial, dihedrals cos, linear reference molecule, sign-free pair features

| n | seed | hold-out | ring couplings | zero | ratio | corrected ω | zero ω | ΔH residual ratio | s |
|---|---|---|---|---|---|---|---|---|---|
| 1196 | 0 | (a) | 0.31 | 3.73 | 0.08 | 2.24 | 23.37 | 0.107 | 27482 |
| 1196 | 0 | (b) | 0.67 | 3.87 | 0.17 | 1.97 | 22.93 | 0.153 | 27482 |
| 1196 | 1 | (a) | 0.38 | 3.73 | 0.10 | 3.40 | 23.37 | 0.112 | 27830 |
| 1196 | 1 | (b) | 0.71 | 3.87 | 0.18 | 1.98 | 22.93 | 0.155 | 27830 |
| 1196 | 2 | (a) | 0.33 | 3.73 | 0.09 | 2.10 | 23.37 | 0.103 | 27600 |
| 1196 | 2 | (b) | 0.68 | 3.87 | 0.18 | 2.06 | 22.93 | 0.159 | 27600 |

wall 83437 s; read-out keys: ['block_median_rule_rms', 'block_rms', 'corrected_freq_rms', 'corrected_freq_rms_zero_rule', 'coupling_ratio', 'coupling_rms', 'coupling_zero_rms', 'dH_residual_ratio', 'diag_rms', 'duschinsky_overlap_median', 'duschinsky_overlap_p10']
