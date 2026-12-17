# Release checks (2026-12-11 21:11) — PASSED

Release networks: E7_rungC_v16_c07_release_model_n1253_seed0.pt, E7_rungC_v16_c07_release_model_n1253_seed1.pt, E7_rungC_v16_c07_release_model_n1253_seed2.pt. Measurement networks: E7_rungC_v16_c07_model_n1196_seed0.pt, E7_rungC_v16_c07_model_n1196_seed1.pt, E7_rungC_v16_c07_model_n1196_seed2.pt. Decision 66, design note of 17 Nov 2026, §4.

| check | passed | refusal |
|---|---|---|
| 1 same_recipe | yes |  |
| 2 pool_agreement | yes |  |
| 3 holdouts_learnt | yes |  |
| 4 early_stopping | yes |  |
| 5 benzene | yes |  |

## 2 Pool sample (40 of 1162 molecules; cm⁻¹)

| family | release − measurement, seed means | among the measurement seeds | bands |
|---|---|---|---|
| ring-ip | 0.496 | 1.056 | 813 |
| CH-stretch | 0.569 | 1.066 | 300 |
| CH-oop | 0.627 | 1.031 | 145 |
| other | 0.826 | 1.368 | 878 |

## 3 Hold-out (a8): 8 of 8 listed molecules (cm⁻¹)

| family | release, in-sample | measurement, held out | bands |
|---|---|---|---|
| ring-ip | 0.497 | 0.777 | 199 |
| CH-stretch | 0.379 | 0.648 | 73 |
| CH-oop | 0.837 | 0.924 | 46 |
| other | 0.933 | 2.057 | 156 |

## 3 Hold-out (b): 40 of 41 listed molecules (cm⁻¹)

| family | release, in-sample | measurement, held out | bands |
|---|---|---|---|
| ring-ip | 0.401 | 1.041 | 1194 |
| CH-stretch | 0.528 | 1.430 | 410 |
| CH-oop | 0.706 | 0.893 | 84 |
| other | 1.028 | 1.836 | 1258 |

## 5 Benzene (A_8448043181), cm⁻¹

Fitted by 3 of 3 release networks (the others stopped on it); previous version's release networks: none.

| B3LYP | family | ωB97X | measurement | release |
|---|---|---|---|---|
| 415.40 | other | 425.87 | 423.20 | 425.06 |
| 415.42 | other | 425.54 | 423.21 | 425.08 |
| 621.86 | other | 625.54 | 626.17 | 625.42 |
| 621.88 | other | 625.58 | 626.14 | 625.33 |
| 694.85 | CH-oop | 699.77 | 698.30 | 698.31 |
| 717.88 | other | 734.14 | 734.55 | 733.21 |
| 864.85 | CH-oop | 883.58 | 882.24 | 882.96 |
| 864.85 | CH-oop | 883.32 | 882.25 | 882.96 |
| 969.35 | CH-oop | 1001.50 | 999.70 | 1000.31 |
| 969.35 | CH-oop | 1001.70 | 999.71 | 1000.32 |
| 1010.99 | CH-oop | 1036.65 | 1036.61 | 1037.05 |
| 1019.81 | ring-ip | 1024.81 | 1024.24 | 1024.67 |
| 1019.96 | ring-ip | 1032.62 | 1032.99 | 1032.67 |
| 1068.79 | ring-ip | 1078.72 | 1078.71 | 1078.50 |
| 1068.84 | ring-ip | 1078.41 | 1078.61 | 1078.37 |
| 1185.54 | ring-ip | 1174.93 | 1175.71 | 1174.46 |
| 1207.69 | ring-ip | 1210.16 | 1210.27 | 1210.38 |
| 1207.72 | ring-ip | 1210.54 | 1210.28 | 1210.39 |
| 1355.60 | ring-ip | 1324.62 | 1325.60 | 1323.95 |
| 1387.15 | ring-ip | 1390.79 | 1388.31 | 1388.80 |
| 1531.04 | ring-ip | 1540.80 | 1542.08 | 1540.67 |
| 1531.08 | ring-ip | 1540.91 | 1541.85 | 1540.51 |
| 1655.29 | ring-ip | 1689.10 | 1688.44 | 1688.77 |
| 1655.33 | ring-ip | 1689.18 | 1688.60 | 1688.95 |
| 3174.02 | CH-stretch | 3217.19 | 3216.83 | 3216.48 |
| 3183.65 | CH-stretch | 3226.68 | 3226.02 | 3226.05 |
| 3183.65 | CH-stretch | 3226.69 | 3226.03 | 3226.06 |
| 3199.41 | CH-stretch | 3242.24 | 3241.56 | 3241.61 |
| 3199.42 | CH-stretch | 3242.25 | 3241.56 | 3241.60 |
| 3210.07 | CH-stretch | 3252.69 | 3251.99 | 3252.38 |
