# Rung C (equivariant ΔH, C1 from scratch) — out/v18/E7_rungC_v18_c07_release (2026-12-14 09:19)

recipe: lr 0.000489 (cosine schedule), epochs 300, loss registered, aux weight 1.0, internal term both, output scale rms, inner validation 0.15, patience 300; pool layers A,A2,B,P3,P3c; sum aggregation; hybrid head + SQM α + rung B pair features + sign carrier (ΔF_pq = F_low,pq · h on sign pairs); pattern f; primitives canonical_spatial, dihedrals cos, linear reference molecule, sign-free pair features; RELEASE networks (decision 66): trained on the hold-outs too, so this table has no hold-out row

| n | seed | hold-out | ring couplings | zero | ratio | corrected ω | zero ω | ΔH residual ratio | s |
|---|---|---|---|---|---|---|---|---|---|

wall 95377 s; no hold-out read (release networks, decision 66)
