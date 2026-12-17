# Release checks (2026-12-15 12:28) — PASSED

Release networks: E7_rungC_v18_c07_release_model_n1253_seed0.pt, E7_rungC_v18_c07_release_model_n1253_seed1.pt, E7_rungC_v18_c07_release_model_n1253_seed2.pt. Measurement networks: E7_rungC_v18_c07_model_n1196_seed0.pt, E7_rungC_v18_c07_model_n1196_seed1.pt, E7_rungC_v18_c07_model_n1196_seed2.pt. Decision 66, design note of 17 Nov 2026, §4.

| check | passed | refusal |
|---|---|---|
| 1 same_recipe | yes |  |
| 2 pool_agreement | yes |  |
| 3 holdouts_learnt | yes |  |
| 4 early_stopping | yes |  |
| 5 benzene | yes |  |

## 2 Pool sample (40 of 1162 molecules; cm⁻¹)

Molecules read: measurement networks symmetrized, release networks symmetrized.

| family | release − measurement, seed means | among the measurement seeds | bands |
|---|---|---|---|
| ring-ip | 0.544 | 0.976 | 813 |
| CH-stretch | 0.546 | 0.978 | 300 |
| CH-oop | 0.631 | 1.182 | 145 |
| other | 0.863 | 1.322 | 878 |

## 3 Hold-out (a8): 8 of 8 listed molecules (cm⁻¹)

Molecules read: measurement networks symmetrized, release networks symmetrized.

| family | release, in-sample | measurement, held out | bands |
|---|---|---|---|
| ring-ip | 0.454 | 0.763 | 199 |
| CH-stretch | 0.288 | 0.849 | 73 |
| CH-oop | 0.831 | 1.209 | 46 |
| other | 0.761 | 2.355 | 156 |

## 3 Hold-out (b): 40 of 41 listed molecules (cm⁻¹)

Molecules read: measurement networks symmetrized, release networks symmetrized.

| family | release, in-sample | measurement, held out | bands |
|---|---|---|---|
| ring-ip | 0.387 | 0.910 | 1194 |
| CH-stretch | 0.477 | 1.663 | 410 |
| CH-oop | 0.641 | 0.851 | 84 |
| other | 0.975 | 1.849 | 1258 |

## 5 Benzene (A_8448043181), cm⁻¹

Fitted by 3 of 3 release networks (the others stopped on it); previous version's release networks: none.

Molecules read: measurement networks symmetrized, release networks symmetrized. The B3LYP, family and ωB97X columns are of the molecule as the release networks read it; a column read another way is placed on those modes by overlap.

| B3LYP | family | ωB97X | measurement | release |
|---|---|---|---|---|
| 415.41 | other | 425.71 | 423.57 | 425.52 |
| 415.41 | other | 425.71 | 423.57 | 425.52 |
| 621.87 | other | 625.56 | 625.78 | 625.40 |
| 621.87 | other | 625.56 | 625.65 | 625.36 |
| 694.85 | CH-oop | 699.77 | 696.29 | 698.89 |
| 717.88 | other | 734.14 | 734.83 | 733.60 |
| 864.85 | CH-oop | 883.45 | 882.03 | 882.95 |
| 864.85 | CH-oop | 883.45 | 882.03 | 882.95 |
| 969.35 | CH-oop | 1001.60 | 1000.67 | 1000.61 |
| 969.35 | CH-oop | 1001.60 | 1000.67 | 1000.61 |
| 1010.99 | CH-oop | 1036.65 | 1039.07 | 1037.71 |
| 1019.81 | ring-ip | 1024.81 | 1024.82 | 1024.94 |
| 1019.96 | ring-ip | 1032.62 | 1031.50 | 1032.89 |
| 1068.82 | ring-ip | 1078.57 | 1079.58 | 1078.64 |
| 1068.82 | ring-ip | 1078.57 | 1079.34 | 1078.45 |
| 1185.54 | ring-ip | 1174.92 | 1174.75 | 1174.80 |
| 1207.70 | ring-ip | 1210.35 | 1210.51 | 1210.57 |
| 1207.70 | ring-ip | 1210.35 | 1210.87 | 1210.66 |
| 1355.60 | ring-ip | 1324.62 | 1323.26 | 1324.99 |
| 1387.15 | ring-ip | 1390.79 | 1388.99 | 1389.35 |
| 1531.06 | ring-ip | 1540.86 | 1542.29 | 1540.68 |
| 1531.06 | ring-ip | 1540.86 | 1542.61 | 1541.04 |
| 1655.31 | ring-ip | 1689.14 | 1689.55 | 1689.16 |
| 1655.31 | ring-ip | 1689.14 | 1689.57 | 1689.12 |
| 3174.02 | CH-stretch | 3217.19 | 3216.54 | 3217.19 |
| 3183.65 | CH-stretch | 3226.68 | 3226.14 | 3226.50 |
| 3183.65 | CH-stretch | 3226.68 | 3226.14 | 3226.50 |
| 3199.41 | CH-stretch | 3242.25 | 3241.81 | 3242.06 |
| 3199.41 | CH-stretch | 3242.25 | 3241.80 | 3242.06 |
| 3210.07 | CH-stretch | 3252.69 | 3251.87 | 3252.85 |
