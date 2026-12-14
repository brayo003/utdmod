# Phase 13A — Generated Result Tables

**Conclusion code: C — SUBSTRATE EFFECT WITHOUT FUNCTIONAL ADVANTAGE**

### Primary kill tests

| Comparison | A mean | B mean | Paired diff | 95% CI | p (1-sided) | Practical threshold | Meaningful |
|---|---:|---:|---:|---|---:|---:|---|
| kill_1_C_vs_D_P2 | 31.696 | 31.699 | -0.003 | [-0.156, 0.133] | 0.5151 | 6.000 | no |
| kill_2_C_vs_A1_P2 | 31.696 | 43.372 | -11.675 | [-12.977, -10.269] | 1.0000 | 6.000 | no |
| kill_3_C_vs_timestamp_baseline_D_P4 | 38.615 | 35.973 | 2.642 | [1.698, 3.498] | 0.0005 | 6.000 | no |

### Global backend comparisons by policy (all E/R)

| Comparison | A mean | B mean | Paired diff | 95% CI | p (1-sided) | Practical threshold | Meaningful |
|---|---:|---:|---:|---|---:|---:|---|
| C vs D under P1_substrate_selection, all environments/regenerations | 33.121 | 33.667 | -0.546 | [-0.861, -0.226] | 0.9956 | 6.000 | no |
| C vs A1 under P1_substrate_selection, all environments/regenerations | 33.121 | 41.054 | -7.933 | [-8.394, -7.439] | 1.0000 | 6.000 | no |
| C vs A2 under P1_substrate_selection, all environments/regenerations | 33.121 | 41.286 | -8.166 | [-8.588, -7.686] | 1.0000 | 6.000 | no |
| C vs B under P1_substrate_selection, all environments/regenerations | 33.121 | 41.054 | -7.933 | [-8.394, -7.439] | 1.0000 | 6.000 | no |
| C vs D under P2_depletion_aware, all environments/regenerations | 31.696 | 31.699 | -0.003 | [-0.156, 0.133] | 0.5151 | 6.000 | no |
| C vs A1 under P2_depletion_aware, all environments/regenerations | 31.696 | 43.372 | -11.675 | [-12.977, -10.269] | 1.0000 | 6.000 | no |
| C vs A2 under P2_depletion_aware, all environments/regenerations | 31.696 | 43.424 | -11.728 | [-13.184, -10.234] | 1.0000 | 6.000 | no |
| C vs B under P2_depletion_aware, all environments/regenerations | 31.696 | 43.372 | -11.675 | [-12.977, -10.269] | 1.0000 | 6.000 | no |
| C vs D under P3_explore_revisit, all environments/regenerations | 43.517 | 37.369 | 6.148 | [5.514, 6.815] | 0.0002 | 6.000 | yes |
| C vs A1 under P3_explore_revisit, all environments/regenerations | 43.517 | 48.419 | -4.902 | [-6.138, -3.706] | 1.0000 | 6.000 | no |
| C vs A2 under P3_explore_revisit, all environments/regenerations | 43.517 | 47.866 | -4.349 | [-5.255, -3.196] | 0.9998 | 6.000 | no |
| C vs B under P3_explore_revisit, all environments/regenerations | 43.517 | 48.419 | -4.902 | [-6.138, -3.706] | 1.0000 | 6.000 | no |
| C vs D under P4_memory_revisitation, all environments/regenerations | 38.615 | 35.973 | 2.642 | [1.698, 3.498] | 0.0005 | 6.000 | no |
| C vs A1 under P4_memory_revisitation, all environments/regenerations | 38.615 | 40.920 | -2.305 | [-3.626, -1.212] | 0.9998 | 6.000 | no |
| C vs A2 under P4_memory_revisitation, all environments/regenerations | 38.615 | 41.979 | -3.364 | [-4.707, -2.347] | 1.0000 | 6.000 | no |
| C vs B under P4_memory_revisitation, all environments/regenerations | 38.615 | 40.920 | -2.305 | [-3.626, -1.212] | 0.9998 | 6.000 | no |

### P4 by environment

| Comparison | A mean | B mean | Paired diff | 95% CI | p (1-sided) | Practical threshold | Meaningful |
|---|---:|---:|---:|---|---:|---:|---|
| C vs D, P4, E1_uniform | 24.744 | 24.744 | 0.000 | [0.000, 0.000] | 1.0000 | 6.000 | no |
| C vs A1, P4, E1_uniform | 24.744 | 29.520 | -4.776 | [-7.236, -2.437] | 0.9990 | 6.000 | no |
| C vs A2, P4, E1_uniform | 24.744 | 33.640 | -8.897 | [-11.064, -6.646] | 1.0000 | 6.000 | no |
| C vs B, P4, E1_uniform | 24.744 | 29.520 | -4.776 | [-7.236, -2.437] | 0.9990 | 6.000 | no |
| C vs D, P4, E2_patchy | 48.546 | 53.179 | -4.633 | [-6.300, -2.658] | 0.9993 | 6.000 | no |
| C vs A1, P4, E2_patchy | 48.546 | 62.263 | -13.717 | [-15.523, -11.812] | 1.0000 | 6.226 | no |
| C vs A2, P4, E2_patchy | 48.546 | 62.154 | -13.608 | [-15.333, -11.792] | 1.0000 | 6.215 | no |
| C vs B, P4, E2_patchy | 48.546 | 62.263 | -13.717 | [-15.523, -11.812] | 1.0000 | 6.226 | no |
| C vs D, P4, E3_dynamic | 33.895 | 33.289 | 0.606 | [-2.301, 3.583] | 0.3494 | 6.000 | no |
| C vs A1, P4, E3_dynamic | 33.895 | 33.567 | 0.327 | [-3.281, 3.517] | 0.4290 | 6.000 | no |
| C vs A2, P4, E3_dynamic | 33.895 | 33.790 | 0.104 | [-3.446, 3.278] | 0.4775 | 6.000 | no |
| C vs B, P4, E3_dynamic | 33.895 | 33.567 | 0.327 | [-3.281, 3.517] | 0.4290 | 6.000 | no |
| C vs D, P4, E4_sparse | 47.275 | 32.681 | 14.594 | [13.890, 15.325] | 0.0002 | 6.000 | yes |
| C vs A1, P4, E4_sparse | 47.275 | 38.331 | 8.944 | [7.190, 10.948] | 0.0002 | 6.000 | yes |
| C vs A2, P4, E4_sparse | 47.275 | 38.331 | 8.944 | [7.190, 10.948] | 0.0002 | 6.000 | yes |
| C vs B, P4, E4_sparse | 47.275 | 38.331 | 8.944 | [7.190, 10.948] | 0.0002 | 6.000 | yes |

### P4 by regeneration regime

| Comparison | A mean | B mean | Paired diff | 95% CI | p (1-sided) | Practical threshold | Meaningful |
|---|---:|---:|---:|---|---:|---:|---|
| C vs D, P4, R1_none | 25.375 | 20.180 | 5.195 | [4.785, 5.624] | 0.0002 | 6.000 | no |
| C vs A1, P4, R1_none | 25.375 | 34.030 | -8.655 | [-9.417, -7.941] | 1.0000 | 6.000 | no |
| C vs A2, P4, R1_none | 25.375 | 34.788 | -9.413 | [-10.496, -8.304] | 1.0000 | 6.000 | no |
| C vs B, P4, R1_none | 25.375 | 34.030 | -8.655 | [-9.417, -7.941] | 1.0000 | 6.000 | no |
| C vs D, P4, R2_slow | 29.845 | 24.357 | 5.489 | [4.184, 6.742] | 0.0002 | 6.000 | no |
| C vs A1, P4, R2_slow | 29.845 | 36.009 | -6.163 | [-7.624, -4.651] | 1.0000 | 6.000 | no |
| C vs A2, P4, R2_slow | 29.845 | 37.340 | -7.495 | [-9.006, -5.940] | 1.0000 | 6.000 | no |
| C vs B, P4, R2_slow | 29.845 | 36.009 | -6.163 | [-7.624, -4.651] | 1.0000 | 6.000 | no |
| C vs D, P4, R3_intermediate | 44.006 | 35.594 | 8.412 | [6.096, 10.803] | 0.0002 | 6.000 | yes |
| C vs A1, P4, R3_intermediate | 44.006 | 41.367 | 2.638 | [0.034, 5.211] | 0.0420 | 6.000 | no |
| C vs A2, P4, R3_intermediate | 44.006 | 42.936 | 1.070 | [-1.277, 3.305] | 0.1929 | 6.000 | no |
| C vs B, P4, R3_intermediate | 44.006 | 41.367 | 2.638 | [0.034, 5.211] | 0.0420 | 6.000 | no |
| C vs D, P4, R4_rapid | 55.233 | 63.762 | -8.529 | [-10.969, -6.096] | 1.0000 | 6.376 | no |
| C vs A1, P4, R4_rapid | 55.233 | 52.275 | 2.958 | [-0.304, 6.175] | 0.0583 | 6.000 | no |
| C vs A2, P4, R4_rapid | 55.233 | 52.852 | 2.381 | [-0.796, 5.465] | 0.0920 | 6.000 | no |
| C vs B, P4, R4_rapid | 55.233 | 52.275 | 2.958 | [-0.304, 6.175] | 0.0583 | 6.000 | no |

### Secondary outcomes, C vs baseline under P4 (paired by seed, all E/R)

| Metric | C mean | Baseline mean | Paired diff | 95% CI |
|---|---:|---:|---:|---|
| total_harvest vs A1 | 38.615 | 40.920 | -2.305 | [-3.586, -1.200] |
| total_reward vs A1 | 50.615 | 52.920 | -2.305 | [-3.586, -1.200] |
| premature_revisits_025 vs A1 | 144.740 | 205.953 | -61.214 | [-69.948, -53.078] |
| premature_revisits_050 vs A1 | 158.849 | 227.182 | -68.333 | [-76.917, -60.568] |
| premature_revisits_075 vs A1 | 163.797 | 236.219 | -72.422 | [-80.651, -64.995] |
| premature_fraction_050 vs A1 | 0.907 | 0.924 | -0.017 | [-0.027, -0.008] |
| revisitation_count vs A1 | 177.208 | 249.651 | -72.443 | [-80.370, -65.198] |
| revisitation_mean_interval vs A1 | 83.600 | 86.424 | -2.825 | [-9.329, 3.472] |
| time_at_depleted_fraction vs A1 | 0.458 | 0.432 | 0.026 | [0.009, 0.045] |
| time_exploring_fraction vs A1 | 0.153 | 0.158 | -0.005 | [-0.010, -0.001] |
| yield_per_move vs A1 | 0.058 | 0.062 | -0.004 | [-0.008, -0.002] |
| yield_per_time vs A1 | 0.064 | 0.068 | -0.004 | [-0.006, -0.002] |
| coverage vs A1 | 0.156 | 0.171 | -0.015 | [-0.021, -0.008] |
| unique_harvested_cells vs A1 | 72.083 | 88.719 | -16.635 | [-21.193, -12.375] |
| discovery_rate_per_step vs A1 | 0.120 | 0.148 | -0.028 | [-0.035, -0.021] |
| resource_at_revisit_mean vs A1 | 0.149 | 0.126 | 0.023 | [0.012, 0.033] |
| final_resource_total vs A1 | 83.946 | 79.728 | 4.218 | [3.642, 4.757] |
| total_harvest vs D | 38.615 | 35.973 | 2.642 | [1.720, 3.479] |
| total_reward vs D | 50.615 | 47.973 | 2.642 | [1.720, 3.479] |
| premature_revisits_025 vs D | 144.740 | 181.073 | -36.333 | [-42.516, -30.271] |
| premature_revisits_050 vs D | 158.849 | 203.323 | -44.474 | [-51.531, -37.578] |
| premature_revisits_075 vs D | 163.797 | 209.609 | -45.812 | [-53.172, -38.552] |
| premature_fraction_050 vs D | 0.907 | 0.869 | 0.038 | [0.030, 0.045] |
| revisitation_count vs D | 177.208 | 229.031 | -51.823 | [-59.729, -43.984] |
| revisitation_mean_interval vs D | 83.600 | 87.823 | -4.223 | [-8.218, -0.903] |
| time_at_depleted_fraction vs D | 0.458 | 0.421 | 0.036 | [0.026, 0.047] |
| time_exploring_fraction vs D | 0.153 | 0.106 | 0.047 | [0.043, 0.051] |
| yield_per_move vs D | 0.058 | 0.080 | -0.022 | [-0.024, -0.020] |
| yield_per_time vs D | 0.064 | 0.060 | 0.004 | [0.003, 0.006] |
| coverage vs D | 0.156 | 0.097 | 0.059 | [0.055, 0.064] |
| unique_harvested_cells vs D | 72.083 | 56.703 | 15.380 | [13.323, 17.474] |
| discovery_rate_per_step vs D | 0.120 | 0.095 | 0.026 | [0.022, 0.029] |
| resource_at_revisit_mean vs D | 0.149 | 0.201 | -0.052 | [-0.059, -0.044] |
| final_resource_total vs D | 83.946 | 86.889 | -2.943 | [-3.530, -2.440] |

### Attribution: trace dynamics

| Backend | Env | Regen | Policy | Formation latency | Peak mass | Half-peak time | Mass t=300 | Revisits | Premature (50%) | Trace corr. |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| A1 | E2_patchy | R2_slow | P2_depletion_aware | 1.750 | 35.476 | 172.500 | 32.193 | 121.8 | 121.8 | -0.272 |
| A1 | E2_patchy | R2_slow | P4_memory_revisitation | 1.750 | 31.852 | 217.000 | 17.862 | 183.0 | 183.0 | -0.396 |
| A1 | E2_patchy | R4_rapid | P2_depletion_aware | 1.750 | 34.615 | — | 23.636 | 400.2 | 396.2 | -0.528 |
| A1 | E2_patchy | R4_rapid | P4_memory_revisitation | 1.750 | 33.327 | — | 21.136 | 305.5 | 243.2 | -0.606 |
| A1 | E3_dynamic | R2_slow | P2_depletion_aware | 1.750 | 33.485 | 135.250 | 6.863 | 145.8 | 138.5 | -0.084 |
| A1 | E3_dynamic | R2_slow | P4_memory_revisitation | 1.750 | 25.019 | 108.000 | 8.094 | 237.0 | 222.8 | -0.202 |
| A1 | E3_dynamic | R4_rapid | P2_depletion_aware | 1.750 | 34.398 | 252.750 | 24.278 | 311.8 | 237.5 | -0.388 |
| A1 | E3_dynamic | R4_rapid | P4_memory_revisitation | 1.750 | 28.409 | 229.000 | 12.463 | 263.2 | 212.5 | -0.343 |
| A2 | E2_patchy | R2_slow | P2_depletion_aware | 1.750 | 35.503 | 171.250 | 31.286 | 115.8 | 115.8 | -0.268 |
| A2 | E2_patchy | R2_slow | P4_memory_revisitation | 1.750 | 31.857 | 121.750 | 17.862 | 183.8 | 183.8 | -0.396 |
| A2 | E2_patchy | R4_rapid | P2_depletion_aware | 1.750 | 34.615 | — | 23.636 | 400.2 | 396.2 | -0.528 |
| A2 | E2_patchy | R4_rapid | P4_memory_revisitation | 1.750 | 33.327 | — | 21.136 | 305.5 | 243.2 | -0.606 |
| A2 | E3_dynamic | R2_slow | P2_depletion_aware | 1.750 | 33.485 | 135.500 | 5.237 | 156.8 | 148.0 | -0.084 |
| A2 | E3_dynamic | R2_slow | P4_memory_revisitation | 1.750 | 25.004 | 107.500 | 8.421 | 241.2 | 224.2 | -0.203 |
| A2 | E3_dynamic | R4_rapid | P2_depletion_aware | 1.750 | 34.339 | 253.000 | 20.854 | 362.2 | 286.5 | -0.459 |
| A2 | E3_dynamic | R4_rapid | P4_memory_revisitation | 1.750 | 28.450 | 327.000 | 12.391 | 273.5 | 221.5 | -0.350 |
| B | E2_patchy | R2_slow | P2_depletion_aware | 1.750 | 35.476 | 172.500 | 32.193 | 121.8 | 121.8 | -0.272 |
| B | E2_patchy | R2_slow | P4_memory_revisitation | 1.750 | 31.852 | 217.000 | 17.862 | 183.0 | 183.0 | -0.396 |
| B | E2_patchy | R4_rapid | P2_depletion_aware | 1.750 | 34.615 | — | 23.636 | 400.2 | 396.2 | -0.528 |
| B | E2_patchy | R4_rapid | P4_memory_revisitation | 1.750 | 33.327 | — | 21.136 | 305.5 | 243.2 | -0.606 |
| B | E3_dynamic | R2_slow | P2_depletion_aware | 1.750 | 33.485 | 135.250 | 6.863 | 145.8 | 138.5 | -0.084 |
| B | E3_dynamic | R2_slow | P4_memory_revisitation | 1.750 | 25.019 | 108.000 | 8.094 | 237.0 | 222.8 | -0.202 |
| B | E3_dynamic | R4_rapid | P2_depletion_aware | 1.750 | 34.398 | 252.750 | 24.278 | 311.8 | 237.5 | -0.388 |
| B | E3_dynamic | R4_rapid | P4_memory_revisitation | 1.750 | 28.409 | 229.000 | 12.463 | 263.2 | 212.5 | -0.343 |
| C | E2_patchy | R2_slow | P2_depletion_aware | 43.750 | 0.045 | — | 0.043 | 57.2 | 57.2 | 0.210 |
| C | E2_patchy | R2_slow | P4_memory_revisitation | 43.750 | 0.034 | — | 0.031 | 254.0 | 254.0 | 0.083 |
| C | E2_patchy | R4_rapid | P2_depletion_aware | 43.750 | 0.265 | — | 0.115 | 93.5 | 4.5 | 0.085 |
| C | E2_patchy | R4_rapid | P4_memory_revisitation | 43.750 | 0.249 | — | 0.153 | 71.2 | 55.5 | 0.081 |
| C | E3_dynamic | R2_slow | P2_depletion_aware | 43.750 | 0.021 | — | 0.020 | 117.2 | 108.0 | 0.203 |
| C | E3_dynamic | R2_slow | P4_memory_revisitation | 43.750 | 0.022 | — | 0.020 | 166.8 | 158.2 | -0.002 |
| C | E3_dynamic | R4_rapid | P2_depletion_aware | 43.750 | 0.193 | — | 0.087 | 234.5 | 117.8 | 0.144 |
| C | E3_dynamic | R4_rapid | P4_memory_revisitation | 43.750 | 0.048 | — | 0.045 | 176.8 | 157.0 | 0.012 |

### Observation ablations (intact minus ablated, total harvest)

| Backend | Env | Regen | Policy | Ablation | Intact | Ablated | Diff | 95% CI |
|---|---|---|---|---|---:|---:|---:|---|
| A1 | E2_patchy | R2_slow | P2_depletion_aware | zero | 56.800 | 31.850 | 24.950 | [12.267, 37.567] |
| A1 | E2_patchy | R2_slow | P2_depletion_aware | permute | 56.800 | 31.950 | 24.850 | [12.300, 37.133] |
| A1 | E2_patchy | R2_slow | P2_depletion_aware | uniform | 56.800 | 31.850 | 24.950 | [12.267, 37.567] |
| A1 | E2_patchy | R2_slow | P4_memory_revisitation | zero | 59.900 | 32.600 | 27.300 | [24.950, 29.850] |
| A1 | E2_patchy | R2_slow | P4_memory_revisitation | permute | 59.900 | 36.267 | 23.633 | [16.667, 30.600] |
| A1 | E2_patchy | R2_slow | P4_memory_revisitation | uniform | 59.900 | 22.667 | 37.233 | [34.333, 40.317] |
| A1 | E2_patchy | R4_rapid | P2_depletion_aware | zero | 84.750 | 104.367 | -19.617 | [-26.333, -12.900] |
| A1 | E2_patchy | R4_rapid | P2_depletion_aware | permute | 84.750 | 103.850 | -19.100 | [-26.550, -11.050] |
| A1 | E2_patchy | R4_rapid | P2_depletion_aware | uniform | 84.750 | 104.367 | -19.617 | [-26.333, -12.900] |
| A1 | E2_patchy | R4_rapid | P4_memory_revisitation | zero | 73.283 | 104.183 | -30.900 | [-31.850, -29.950] |
| A1 | E2_patchy | R4_rapid | P4_memory_revisitation | permute | 73.283 | 44.400 | 28.883 | [18.517, 36.917] |
| A1 | E2_patchy | R4_rapid | P4_memory_revisitation | uniform | 73.283 | 22.433 | 50.850 | [49.767, 51.817] |
| A1 | E3_dynamic | R2_slow | P2_depletion_aware | zero | 27.014 | 24.113 | 2.901 | [0.692, 5.920] |
| A1 | E3_dynamic | R2_slow | P2_depletion_aware | permute | 27.014 | 26.532 | 0.482 | [-2.691, 3.600] |
| A1 | E3_dynamic | R2_slow | P2_depletion_aware | uniform | 27.014 | 24.113 | 2.901 | [0.692, 5.920] |
| A1 | E3_dynamic | R2_slow | P4_memory_revisitation | zero | 27.395 | 23.480 | 3.915 | [1.485, 6.023] |
| A1 | E3_dynamic | R2_slow | P4_memory_revisitation | permute | 27.395 | 19.313 | 8.082 | [4.225, 12.204] |
| A1 | E3_dynamic | R2_slow | P4_memory_revisitation | uniform | 27.395 | 10.809 | 16.586 | [13.484, 19.895] |
| A1 | E3_dynamic | R4_rapid | P2_depletion_aware | zero | 69.617 | 75.871 | -6.254 | [-10.077, -2.609] |
| A1 | E3_dynamic | R4_rapid | P2_depletion_aware | permute | 69.617 | 71.832 | -2.215 | [-6.453, 1.409] |
| A1 | E3_dynamic | R4_rapid | P2_depletion_aware | uniform | 69.617 | 75.871 | -6.254 | [-10.077, -2.609] |
| A1 | E3_dynamic | R4_rapid | P4_memory_revisitation | zero | 47.542 | 53.215 | -5.673 | [-14.003, 2.216] |
| A1 | E3_dynamic | R4_rapid | P4_memory_revisitation | permute | 47.542 | 25.276 | 22.267 | [14.098, 29.340] |
| A1 | E3_dynamic | R4_rapid | P4_memory_revisitation | uniform | 47.542 | 21.904 | 25.638 | [22.441, 29.092] |
| A2 | E2_patchy | R2_slow | P2_depletion_aware | zero | 56.883 | 31.850 | 25.033 | [12.300, 37.767] |
| A2 | E2_patchy | R2_slow | P2_depletion_aware | permute | 56.883 | 31.867 | 25.017 | [12.600, 37.233] |
| A2 | E2_patchy | R2_slow | P2_depletion_aware | uniform | 56.883 | 31.850 | 25.033 | [12.300, 37.767] |
| A2 | E2_patchy | R2_slow | P4_memory_revisitation | zero | 59.850 | 32.600 | 27.250 | [24.900, 29.833] |
| A2 | E2_patchy | R2_slow | P4_memory_revisitation | permute | 59.850 | 33.967 | 25.883 | [20.067, 31.267] |
| A2 | E2_patchy | R2_slow | P4_memory_revisitation | uniform | 59.850 | 22.983 | 36.867 | [33.567, 40.233] |
| A2 | E2_patchy | R4_rapid | P2_depletion_aware | zero | 84.750 | 104.367 | -19.617 | [-26.333, -12.900] |
| A2 | E2_patchy | R4_rapid | P2_depletion_aware | permute | 84.750 | 103.567 | -18.817 | [-26.550, -10.200] |
| A2 | E2_patchy | R4_rapid | P2_depletion_aware | uniform | 84.750 | 104.367 | -19.617 | [-26.333, -12.900] |
| A2 | E2_patchy | R4_rapid | P4_memory_revisitation | zero | 73.250 | 104.183 | -30.933 | [-31.917, -29.950] |
| A2 | E2_patchy | R4_rapid | P4_memory_revisitation | permute | 73.250 | 44.400 | 28.850 | [17.333, 37.883] |
| A2 | E2_patchy | R4_rapid | P4_memory_revisitation | uniform | 73.250 | 22.433 | 50.817 | [49.700, 51.817] |
| A2 | E3_dynamic | R2_slow | P2_depletion_aware | zero | 26.277 | 24.113 | 2.165 | [-0.979, 6.168] |
| A2 | E3_dynamic | R2_slow | P2_depletion_aware | permute | 26.277 | 26.101 | 0.176 | [-3.504, 4.127] |
| A2 | E3_dynamic | R2_slow | P2_depletion_aware | uniform | 26.277 | 24.113 | 2.165 | [-0.979, 6.168] |
| A2 | E3_dynamic | R2_slow | P4_memory_revisitation | zero | 27.400 | 23.480 | 3.920 | [1.479, 6.074] |
| A2 | E3_dynamic | R2_slow | P4_memory_revisitation | permute | 27.400 | 20.412 | 6.987 | [2.984, 11.213] |
| A2 | E3_dynamic | R2_slow | P4_memory_revisitation | uniform | 27.400 | 11.560 | 15.839 | [13.186, 19.104] |
| A2 | E3_dynamic | R4_rapid | P2_depletion_aware | zero | 68.584 | 75.871 | -7.287 | [-10.807, -4.762] |
| A2 | E3_dynamic | R4_rapid | P2_depletion_aware | permute | 68.584 | 71.842 | -3.258 | [-6.815, -0.302] |
| A2 | E3_dynamic | R4_rapid | P2_depletion_aware | uniform | 68.584 | 75.871 | -7.287 | [-10.807, -4.762] |
| A2 | E3_dynamic | R4_rapid | P4_memory_revisitation | zero | 47.594 | 53.215 | -5.621 | [-14.017, 2.358] |
| A2 | E3_dynamic | R4_rapid | P4_memory_revisitation | permute | 47.594 | 27.182 | 20.412 | [12.324, 27.055] |
| A2 | E3_dynamic | R4_rapid | P4_memory_revisitation | uniform | 47.594 | 22.705 | 24.890 | [21.319, 28.792] |
| B | E2_patchy | R2_slow | P2_depletion_aware | zero | 56.800 | 31.850 | 24.950 | [12.267, 37.567] |
| B | E2_patchy | R2_slow | P2_depletion_aware | permute | 56.800 | 31.950 | 24.850 | [12.300, 37.133] |
| B | E2_patchy | R2_slow | P2_depletion_aware | uniform | 56.800 | 31.850 | 24.950 | [12.267, 37.567] |
| B | E2_patchy | R2_slow | P4_memory_revisitation | zero | 59.900 | 32.600 | 27.300 | [24.950, 29.850] |
| B | E2_patchy | R2_slow | P4_memory_revisitation | permute | 59.900 | 36.267 | 23.633 | [16.667, 30.600] |
| B | E2_patchy | R2_slow | P4_memory_revisitation | uniform | 59.900 | 22.667 | 37.233 | [34.333, 40.317] |
| B | E2_patchy | R4_rapid | P2_depletion_aware | zero | 84.750 | 104.367 | -19.617 | [-26.333, -12.900] |
| B | E2_patchy | R4_rapid | P2_depletion_aware | permute | 84.750 | 103.850 | -19.100 | [-26.550, -11.050] |
| B | E2_patchy | R4_rapid | P2_depletion_aware | uniform | 84.750 | 104.367 | -19.617 | [-26.333, -12.900] |
| B | E2_patchy | R4_rapid | P4_memory_revisitation | zero | 73.283 | 104.183 | -30.900 | [-31.850, -29.950] |
| B | E2_patchy | R4_rapid | P4_memory_revisitation | permute | 73.283 | 44.400 | 28.883 | [18.517, 36.917] |
| B | E2_patchy | R4_rapid | P4_memory_revisitation | uniform | 73.283 | 22.433 | 50.850 | [49.767, 51.817] |
| B | E3_dynamic | R2_slow | P2_depletion_aware | zero | 27.014 | 24.113 | 2.901 | [0.692, 5.920] |
| B | E3_dynamic | R2_slow | P2_depletion_aware | permute | 27.014 | 26.532 | 0.482 | [-2.691, 3.600] |
| B | E3_dynamic | R2_slow | P2_depletion_aware | uniform | 27.014 | 24.113 | 2.901 | [0.692, 5.920] |
| B | E3_dynamic | R2_slow | P4_memory_revisitation | zero | 27.395 | 23.480 | 3.915 | [1.485, 6.023] |
| B | E3_dynamic | R2_slow | P4_memory_revisitation | permute | 27.395 | 19.313 | 8.082 | [4.225, 12.204] |
| B | E3_dynamic | R2_slow | P4_memory_revisitation | uniform | 27.395 | 10.809 | 16.586 | [13.484, 19.895] |
| B | E3_dynamic | R4_rapid | P2_depletion_aware | zero | 69.617 | 75.871 | -6.254 | [-10.077, -2.609] |
| B | E3_dynamic | R4_rapid | P2_depletion_aware | permute | 69.617 | 71.832 | -2.215 | [-6.453, 1.409] |
| B | E3_dynamic | R4_rapid | P2_depletion_aware | uniform | 69.617 | 75.871 | -6.254 | [-10.077, -2.609] |
| B | E3_dynamic | R4_rapid | P4_memory_revisitation | zero | 47.542 | 53.215 | -5.673 | [-14.003, 2.216] |
| B | E3_dynamic | R4_rapid | P4_memory_revisitation | permute | 47.542 | 25.276 | 22.267 | [14.098, 29.340] |
| B | E3_dynamic | R4_rapid | P4_memory_revisitation | uniform | 47.542 | 21.904 | 25.638 | [22.441, 29.092] |
| C | E2_patchy | R2_slow | P2_depletion_aware | zero | 31.700 | 31.850 | -0.150 | [-0.483, 0.133] |
| C | E2_patchy | R2_slow | P2_depletion_aware | permute | 31.700 | 30.900 | 0.800 | [0.283, 1.133] |
| C | E2_patchy | R2_slow | P2_depletion_aware | uniform | 31.700 | 31.850 | -0.150 | [-0.483, 0.133] |
| C | E2_patchy | R2_slow | P4_memory_revisitation | zero | 29.867 | 32.600 | -2.733 | [-5.950, 2.083] |
| C | E2_patchy | R2_slow | P4_memory_revisitation | permute | 29.867 | 38.167 | -8.300 | [-12.453, -2.850] |
| C | E2_patchy | R2_slow | P4_memory_revisitation | uniform | 29.867 | 28.117 | 1.750 | [-1.333, 6.567] |
| C | E2_patchy | R4_rapid | P2_depletion_aware | zero | 107.467 | 104.367 | 3.100 | [2.833, 3.350] |
| C | E2_patchy | R4_rapid | P2_depletion_aware | permute | 107.467 | 98.267 | 9.200 | [8.483, 9.917] |
| C | E2_patchy | R4_rapid | P2_depletion_aware | uniform | 107.467 | 104.367 | 3.100 | [2.833, 3.350] |
| C | E2_patchy | R4_rapid | P4_memory_revisitation | zero | 75.833 | 104.183 | -28.350 | [-33.351, -23.300] |
| C | E2_patchy | R4_rapid | P4_memory_revisitation | permute | 75.833 | 96.550 | -20.717 | [-26.450, -14.700] |
| C | E2_patchy | R4_rapid | P4_memory_revisitation | uniform | 75.833 | 40.500 | 35.333 | [28.983, 40.633] |
| C | E3_dynamic | R2_slow | P2_depletion_aware | zero | 25.577 | 24.113 | 1.465 | [0.436, 2.911] |
| C | E3_dynamic | R2_slow | P2_depletion_aware | permute | 25.577 | 28.718 | -3.140 | [-6.190, 0.587] |
| C | E3_dynamic | R2_slow | P2_depletion_aware | uniform | 25.577 | 24.113 | 1.465 | [0.436, 2.911] |
| C | E3_dynamic | R2_slow | P4_memory_revisitation | zero | 25.899 | 23.480 | 2.419 | [-1.631, 6.970] |
| C | E3_dynamic | R2_slow | P4_memory_revisitation | permute | 25.899 | 24.183 | 1.716 | [-2.160, 6.233] |
| C | E3_dynamic | R2_slow | P4_memory_revisitation | uniform | 25.899 | 22.516 | 3.383 | [-0.474, 7.549] |
| C | E3_dynamic | R4_rapid | P2_depletion_aware | zero | 70.642 | 75.871 | -5.229 | [-6.855, -3.716] |
| C | E3_dynamic | R4_rapid | P2_depletion_aware | permute | 70.642 | 55.297 | 15.345 | [11.274, 19.910] |
| C | E3_dynamic | R4_rapid | P2_depletion_aware | uniform | 70.642 | 75.871 | -5.229 | [-6.855, -3.716] |
| C | E3_dynamic | R4_rapid | P4_memory_revisitation | zero | 44.446 | 53.215 | -8.770 | [-20.532, 2.645] |
| C | E3_dynamic | R4_rapid | P4_memory_revisitation | permute | 44.446 | 55.085 | -10.639 | [-23.641, 3.260] |
| C | E3_dynamic | R4_rapid | P4_memory_revisitation | uniform | 44.446 | 30.401 | 14.045 | [1.412, 26.878] |
