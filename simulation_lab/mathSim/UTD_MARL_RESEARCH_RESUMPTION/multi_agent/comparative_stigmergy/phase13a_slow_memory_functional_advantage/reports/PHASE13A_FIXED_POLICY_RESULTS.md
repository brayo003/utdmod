# Phase 13A — Fixed-Policy Results

**Conclusion code: C — SUBSTRATE EFFECT WITHOUT FUNCTIONAL ADVANTAGE.**

Unit of analysis is one episode. All backend comparisons are paired within the same environment, regeneration regime, policy and seed; the 12 seed-level means are the independent units. The primary outcome is total harvested resource. The practical threshold is paired mean advantage must be >= max(6.0 resource units, 10% of D mean) and its 95% paired bootstrap CI must exclude zero.

## 1. Run integrity

- Episodes: **3840** (2879.7 s elapsed on the recorded host).
- Design: 5 backends × 4 environments × 4 regeneration regimes × 4 policies × 12 seeds.
- Validation checks all passed: **yes**.
- Config SHA-256: `f62ba52e4e424a5f6d3be9f8d4ff80bd175db4b16525030d145a075d016cb78d`; trace calibration `9616ecdeed672413d13aa0c34a002c31689bdd01f2224a5a4c944c422e208822`; decision rule `583102e20aab18597df02b963113eef7ea7eff0313813995f4326c694e9bb78c`.

## 2. Primary kill tests

| Comparison | A mean | B mean | Paired diff | 95% CI | p (1-sided) | Threshold | Meaningful |
|---|---:|---:|---:|---|---:|---:|---|
| kill_1_C_vs_D_P2 | 31.696 | 31.699 | -0.003 | [-0.156, 0.133] | 0.5151 | 6.000 | no |
| kill_2_C_vs_A1_P2 | 31.696 | 43.372 | -11.675 | [-12.977, -10.269] | 1.0000 | 6.000 | no |
| kill_3_C_vs_timestamp_baseline_D_P4 | 38.615 | 35.973 | +2.642 | [1.698, 3.498] | 0.0005 | 6.000 | no |

**kill_1_C_vs_D_P2 — FAIL.** Mean advantage -0.003 resource units (95% CI [-0.156, 0.133], one-sided sign-flip p=0.5151, Holm p=1.0000), threshold 6.000. Positive in 7/12 seeds.

**kill_2_C_vs_A1_P2 — FAIL.** Mean advantage -11.675 resource units (95% CI [-12.977, -10.269], one-sided sign-flip p=1.0000, Holm p=1.0000), threshold 6.000. Positive in 0/12 seeds.

**kill_3_C_vs_timestamp_baseline_D_P4 — FAIL.** Mean advantage +2.642 resource units (95% CI [1.698, 3.498], one-sided sign-flip p=0.0005, Holm p=0.0015), threshold 6.000. Positive in 11/12 seeds.

### 2.1 Per-seed paired differences

**kill_1_C_vs_D_P2**

| Seed | kill_1_C_vs_D_P2 paired difference |
|---:|---:|
| 13001 | -0.138 |
| 13002 | +0.178 |
| 13003 | +0.206 |
| 13004 | +0.293 |
| 13005 | -0.211 |
| 13006 | +0.115 |
| 13007 | +0.200 |
| 13008 | -0.558 |
| 13009 | -0.192 |
| 13010 | +0.222 |
| 13011 | +0.148 |
| 13012 | -0.294 |
| **mean** | **-0.003** |

**kill_2_C_vs_A1_P2**

| Seed | kill_2_C_vs_A1_P2 paired difference |
|---:|---:|
| 13001 | -12.027 |
| 13002 | -8.239 |
| 13003 | -13.327 |
| 13004 | -13.439 |
| 13005 | -11.416 |
| 13006 | -7.626 |
| 13007 | -11.691 |
| 13008 | -15.099 |
| 13009 | -11.084 |
| 13010 | -8.267 |
| 13011 | -13.969 |
| 13012 | -13.921 |
| **mean** | **-11.675** |

**kill_3_C_vs_timestamp_baseline_D_P4**

| Seed | kill_3_C_vs_timestamp_baseline_D_P4 paired difference |
|---:|---:|
| 13001 | +4.006 |
| 13002 | +2.823 |
| 13003 | +3.719 |
| 13004 | -1.041 |
| 13005 | +2.569 |
| 13006 | +4.686 |
| 13007 | +1.887 |
| 13008 | +1.442 |
| 13009 | +3.312 |
| 13010 | +4.743 |
| 13011 | +2.452 |
| 13012 | +1.099 |
| **mean** | **+2.642** |

## 3. All backend comparisons by policy

| Comparison | A mean | B mean | Diff | 95% CI | Meaningful |
|---|---:|---:|---:|---|---|
| C vs D under P1_substrate_selection, all environments/regenerations | 33.121 | 33.667 | -0.546 | [-0.861, -0.226] | no |
| C vs A1 under P1_substrate_selection, all environments/regenerations | 33.121 | 41.054 | -7.933 | [-8.394, -7.439] | no |
| C vs A2 under P1_substrate_selection, all environments/regenerations | 33.121 | 41.286 | -8.166 | [-8.588, -7.686] | no |
| C vs B under P1_substrate_selection, all environments/regenerations | 33.121 | 41.054 | -7.933 | [-8.394, -7.439] | no |
| C vs D under P2_depletion_aware, all environments/regenerations | 31.696 | 31.699 | -0.003 | [-0.156, 0.133] | no |
| C vs A1 under P2_depletion_aware, all environments/regenerations | 31.696 | 43.372 | -11.675 | [-12.977, -10.269] | no |
| C vs A2 under P2_depletion_aware, all environments/regenerations | 31.696 | 43.424 | -11.728 | [-13.184, -10.234] | no |
| C vs B under P2_depletion_aware, all environments/regenerations | 31.696 | 43.372 | -11.675 | [-12.977, -10.269] | no |
| C vs D under P3_explore_revisit, all environments/regenerations | 43.517 | 37.369 | +6.148 | [5.514, 6.815] | yes |
| C vs A1 under P3_explore_revisit, all environments/regenerations | 43.517 | 48.419 | -4.902 | [-6.138, -3.706] | no |
| C vs A2 under P3_explore_revisit, all environments/regenerations | 43.517 | 47.866 | -4.349 | [-5.255, -3.196] | no |
| C vs B under P3_explore_revisit, all environments/regenerations | 43.517 | 48.419 | -4.902 | [-6.138, -3.706] | no |
| C vs D under P4_memory_revisitation, all environments/regenerations | 38.615 | 35.973 | +2.642 | [1.698, 3.498] | no |
| C vs A1 under P4_memory_revisitation, all environments/regenerations | 38.615 | 40.920 | -2.305 | [-3.626, -1.212] | no |
| C vs A2 under P4_memory_revisitation, all environments/regenerations | 38.615 | 41.979 | -3.364 | [-4.707, -2.347] | no |
| C vs B under P4_memory_revisitation, all environments/regenerations | 38.615 | 40.920 | -2.305 | [-3.626, -1.212] | no |

## 4. Timestamp-baseline comparisons (P4) by environment and regeneration

### 4.1 C vs D (D+P4 is the timestamp baseline)

| Comparison | A mean | B mean | Diff | 95% CI | Meaningful |
|---|---:|---:|---:|---|---|
| C vs D, P4, E1_uniform | 24.744 | 24.744 | +0.000 | [0.000, 0.000] | no |
| C vs D, P4, E2_patchy | 48.546 | 53.179 | -4.633 | [-6.300, -2.658] | no |
| C vs D, P4, E3_dynamic | 33.895 | 33.289 | +0.606 | [-2.301, 3.583] | no |
| C vs D, P4, E4_sparse | 47.275 | 32.681 | +14.594 | [13.890, 15.325] | yes |
| C vs D, P4, R1_none | 25.375 | 20.180 | +5.195 | [4.785, 5.624] | no |
| C vs D, P4, R2_slow | 29.845 | 24.357 | +5.489 | [4.184, 6.742] | no |
| C vs D, P4, R3_intermediate | 44.006 | 35.594 | +8.412 | [6.096, 10.803] | yes |
| C vs D, P4, R4_rapid | 55.233 | 63.762 | -8.529 | [-10.969, -6.096] | no |

### 4.2 C vs A1 under P2, by environment and regeneration

| Comparison | A mean | B mean | Diff | 95% CI | Meaningful |
|---|---:|---:|---:|---|---|
| C vs A1, P2, E1_uniform | 24.851 | 56.374 | -31.523 | [-32.203, -30.871] | no |
| C vs A1, P2, E2_patchy | 54.746 | 56.094 | -1.348 | [-2.327, -0.313] | no |
| C vs A1, P2, E3_dynamic | 39.757 | 40.438 | -0.681 | [-1.811, 0.283] | no |
| C vs A1, P2, E4_sparse | 7.431 | 20.581 | -13.150 | [-17.800, -8.033] | no |
| C vs A1, P2, R1_none | 16.051 | 29.333 | -13.282 | [-14.243, -12.187] | no |
| C vs A1, P2, R2_slow | 19.483 | 40.422 | -20.939 | [-23.693, -17.857] | no |
| C vs A1, P2, R3_intermediate | 31.412 | 44.804 | -13.392 | [-15.770, -10.972] | no |
| C vs A1, P2, R4_rapid | 59.839 | 58.929 | +0.911 | [-0.567, 2.419] | no |

## 5. Secondary outcomes under P4

| C vs baseline | Metric | C mean | Baseline mean | Paired diff | 95% CI |
|---|---|---:|---:|---:|---|
| A1 | total_reward | 50.615 | 52.920 | -2.305 | [-3.586, -1.200] |
| A1 | premature_revisits_050 | 158.849 | 227.182 | -68.333 | [-76.917, -60.568] |
| A1 | premature_fraction_050 | 0.907 | 0.924 | -0.017 | [-0.027, -0.008] |
| A1 | revisitation_count | 177.208 | 249.651 | -72.443 | [-80.370, -65.198] |
| A1 | time_at_depleted_fraction | 0.458 | 0.432 | +0.026 | [0.009, 0.045] |
| A1 | yield_per_move | 0.058 | 0.062 | -0.004 | [-0.008, -0.002] |
| A1 | coverage | 0.156 | 0.171 | -0.015 | [-0.021, -0.008] |
| A1 | resource_at_revisit_mean | 0.149 | 0.126 | +0.023 | [0.012, 0.033] |
| A2 | total_reward | 50.615 | 53.979 | -3.364 | [-4.699, -2.337] |
| A2 | premature_revisits_050 | 158.849 | 226.234 | -67.385 | [-76.672, -58.677] |
| A2 | premature_fraction_050 | 0.907 | 0.920 | -0.013 | [-0.023, -0.004] |
| A2 | revisitation_count | 177.208 | 249.797 | -72.589 | [-81.344, -64.411] |
| A2 | time_at_depleted_fraction | 0.458 | 0.420 | +0.038 | [0.023, 0.055] |
| A2 | yield_per_move | 0.058 | 0.064 | -0.006 | [-0.010, -0.004] |
| A2 | coverage | 0.156 | 0.179 | -0.024 | [-0.031, -0.017] |
| A2 | resource_at_revisit_mean | 0.149 | 0.132 | +0.018 | [0.007, 0.026] |
| B | total_reward | 50.615 | 52.920 | -2.305 | [-3.586, -1.200] |
| B | premature_revisits_050 | 158.849 | 227.182 | -68.333 | [-76.917, -60.568] |
| B | premature_fraction_050 | 0.907 | 0.924 | -0.017 | [-0.027, -0.008] |
| B | revisitation_count | 177.208 | 249.651 | -72.443 | [-80.370, -65.198] |
| B | time_at_depleted_fraction | 0.458 | 0.432 | +0.026 | [0.009, 0.045] |
| B | yield_per_move | 0.058 | 0.062 | -0.004 | [-0.008, -0.002] |
| B | coverage | 0.156 | 0.171 | -0.015 | [-0.021, -0.008] |
| B | resource_at_revisit_mean | 0.149 | 0.126 | +0.023 | [0.012, 0.033] |
| D | total_reward | 50.615 | 47.973 | +2.642 | [1.720, 3.479] |
| D | premature_revisits_050 | 158.849 | 203.323 | -44.474 | [-51.531, -37.578] |
| D | premature_fraction_050 | 0.907 | 0.869 | +0.038 | [0.030, 0.045] |
| D | revisitation_count | 177.208 | 229.031 | -51.823 | [-59.729, -43.984] |
| D | time_at_depleted_fraction | 0.458 | 0.421 | +0.036 | [0.026, 0.047] |
| D | yield_per_move | 0.058 | 0.080 | -0.022 | [-0.024, -0.020] |
| D | coverage | 0.156 | 0.097 | +0.059 | [0.055, 0.064] |
| D | resource_at_revisit_mean | 0.149 | 0.201 | -0.052 | [-0.059, -0.044] |

## 6. Reading of the fixed-policy result

Substrate-dependent outcomes exist, but no primary comparison meets the pre-registered practical significance rule.

The decisive timestamp-baseline test is not met. A plain per-cell last-visit table is therefore sufficient for the observed behaviour; UTD's memory channel does not add a measured task benefit here.

The C-vs-A1 test under P2 is the durability test. Its outcome is reported above without reinterpretation: if it does not meet the practical rule, slow durable memory did not outperform volatile pheromone under that policy.

## 7. What this does not establish

- It does not establish a learned-policy advantage; no PPO training was run.
- It does not establish that all five UTD fields are useful; only the memory scalar was exposed to the policy.
- It is conditional on the pre-registered policy family and task economics.

