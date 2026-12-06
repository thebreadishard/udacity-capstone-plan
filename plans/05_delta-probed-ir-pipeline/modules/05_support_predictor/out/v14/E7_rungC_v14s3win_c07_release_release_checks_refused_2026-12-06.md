# Release checks (2026-12-06 09:47) — REFUSED: the release networks are not shipped

Release networks: E7_rungC_v14s3win_c07_release_model_n1253_seed0.pt, E7_rungC_v14s3win_c07_release_model_n1253_seed1.pt, E7_rungC_v14s3win_c07_release_model_n1253_seed2.pt. Measurement networks: E7_rungC_v14s3win_c07_model_n1203_seed0.pt, E7_rungC_v14s3win_c07_model_n1203_seed1.pt, E7_rungC_v14s3win_c07_model_n1203_seed2.pt. Decision 66, design note of 17 Nov 2026, §4.

| check | passed | refusal |
|---|---|---|
| 1 same_recipe | yes |  |
| 2 pool_agreement | NO | the kinds differ by more than the measurement seeds do in 2 family(ies): ring-ip (19.870 against 16.241 cm⁻¹), other (11.401 against 9.315 cm⁻¹) |
| 3 holdouts_learnt | yes |  |
| 4 early_stopping | yes |  |
| 5 benzene | yes |  |

## 2 Pool sample (40 of 1162 molecules; cm⁻¹)

| family | release − measurement, seed means | among the measurement seeds | bands |
|---|---|---|---|
| ring-ip | 19.870 | 16.241 | 813 |
| CH-stretch | 0.609 | 1.013 | 300 |
| CH-oop | 0.718 | 1.002 | 145 |
| other | 11.401 | 9.315 | 878 |

## 3 Hold-out (a8): 8 of 8 listed molecules (cm⁻¹)

| family | release, in-sample | measurement, held out | bands |
|---|---|---|---|
| ring-ip | 0.508 | 1.109 | 199 |
| CH-stretch | 0.504 | 0.843 | 73 |
| CH-oop | 0.685 | 1.166 | 46 |
| other | 0.679 | 2.334 | 156 |

## 3 Hold-out (b): 40 of 41 listed molecules (cm⁻¹)

| family | release, in-sample | measurement, held out | bands |
|---|---|---|---|
| ring-ip | 0.337 | 1.358 | 1194 |
| CH-stretch | 0.639 | 1.596 | 410 |
| CH-oop | 0.640 | 0.997 | 84 |
| other | 0.799 | 1.740 | 1258 |

## 5 Benzene (A_8448043181), cm⁻¹

Fitted by 3 of 3 release networks (the others stopped on it); previous version's release networks: none.

| B3LYP | family | ωB97X | measurement | release |
|---|---|---|---|---|
| 415.40 | other | 425.87 | 425.71 | 425.18 |
| 415.42 | other | 425.54 | 425.63 | 425.22 |
| 621.86 | other | 625.54 | 625.48 | 625.65 |
| 621.88 | other | 625.58 | 625.50 | 625.67 |
| 694.85 | CH-oop | 699.77 | 701.78 | 700.00 |
| 717.88 | other | 734.14 | 736.69 | 733.48 |
| 864.85 | CH-oop | 883.58 | 885.31 | 883.59 |
| 864.85 | CH-oop | 883.32 | 888.13 | 883.35 |
| 969.35 | CH-oop | 1001.50 | 999.59 | 1000.79 |
| 969.35 | CH-oop | 1001.70 | 999.89 | 1001.07 |
| 1010.99 | CH-oop | 1036.65 | 1038.46 | 1036.28 |
| 1019.81 | ring-ip | 1024.81 | 1024.25 | 1024.78 |
| 1019.96 | ring-ip | 1032.62 | 1033.38 | 1032.71 |
| 1068.79 | ring-ip | 1078.72 | 1077.50 | 1078.65 |
| 1068.84 | ring-ip | 1078.41 | 1077.55 | 1078.69 |
| 1185.54 | ring-ip | 1174.93 | 1175.29 | 1175.21 |
| 1207.69 | ring-ip | 1210.16 | 1210.30 | 1210.50 |
| 1207.72 | ring-ip | 1210.54 | 1210.33 | 1210.53 |
| 1355.60 | ring-ip | 1324.62 | 1324.00 | 1325.08 |
| 1387.15 | ring-ip | 1390.79 | 1388.16 | 1390.75 |
| 1531.04 | ring-ip | 1540.80 | 1542.35 | 1541.02 |
| 1531.08 | ring-ip | 1540.91 | 1542.39 | 1541.05 |
| 1655.29 | ring-ip | 1689.10 | 1690.78 | 1689.16 |
| 1655.33 | ring-ip | 1689.18 | 1690.82 | 1689.20 |
| 3174.02 | CH-stretch | 3217.19 | 3215.94 | 3216.51 |
| 3183.65 | CH-stretch | 3226.68 | 3225.99 | 3226.00 |
| 3183.65 | CH-stretch | 3226.69 | 3225.99 | 3226.01 |
| 3199.41 | CH-stretch | 3242.24 | 3241.72 | 3241.68 |
| 3199.42 | CH-stretch | 3242.25 | 3241.73 | 3241.69 |
| 3210.07 | CH-stretch | 3252.69 | 3252.20 | 3252.42 |
