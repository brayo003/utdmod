# Phase 13A — Statistical Report

## 1. Design and unit of analysis

Pre-registered design: 3840 episodes; the independent unit is an episode, and backend comparisons are paired by seed. For a global comparison, each seed contributes the mean over all selected environment and regeneration strata; the 12 seed-level means are then resampled or sign-flipped.

- Primary outcome: `total_harvest`.
- Practical rule: paired mean advantage must be >= max(6.0 resource units, 10% of D mean) and its 95% paired bootstrap CI must exclude zero.
- Bootstrap resamples: 20000 per interval.
- Alpha: 0.05; exact paired sign-flip tests for 12 seeds.
- Holm correction within the three-test primary family.
- No optional stopping; no data-dependent exclusions.

## 2. Primary family

| Comparison | A mean | B mean | Paired diff | 95% CI | p (1-sided) | Threshold | Meaningful |
|---|---:|---:|---:|---|---:|---:|---|
| kill_1_C_vs_D_P2 | 31.696 | 31.699 | -0.003 | [-0.156, 0.133] | 0.5151 | 6.000 | no |
| kill_2_C_vs_A1_P2 | 31.696 | 43.372 | -11.675 | [-12.977, -10.269] | 1.0000 | 6.000 | no |
| kill_3_C_vs_timestamp_baseline_D_P4 | 38.615 | 35.973 | +2.642 | [1.698, 3.498] | 0.0005 | 6.000 | no |

## 3. Effect sizes and seed-level dispersion

| Comparison | Paired mean | Median | SD | SE | Relative to baseline |
|---|---:|---:|---:|---:|---:|
| kill_1_C_vs_D_P2 | -0.003 | +0.131 | 0.267 | 0.077 | -0.0001 |
| kill_2_C_vs_A1_P2 | -11.675 | -11.859 | 2.490 | 0.719 | -0.2692 |
| kill_3_C_vs_timestamp_baseline_D_P4 | +2.642 | +2.696 | 1.654 | 0.477 | 0.0734 |

## 4. Per-seed differences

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

## 5. Environment and regeneration sensitivity

The global comparison is a mean over strata. The pre-registered conclusion requires the direction to repeat in at least 3/4 environments and 3/4 regeneration regimes for an A classification.

### 5.1 Kill test 1 (C vs D, P2)

| Comparison | A mean | B mean | Diff | 95% CI | Meaningful |
|---|---:|---:|---:|---|---|
| C vs D, P2, E1_uniform | 24.851 | 24.851 | +0.000 | [0.000, 0.001] | no |
| C vs D, P2, E2_patchy | 54.746 | 54.375 | +0.371 | [0.225, 0.531] | no |
| C vs D, P2, E3_dynamic | 39.757 | 39.695 | +0.062 | [-0.565, 0.660] | no |
| C vs D, P2, E4_sparse | 7.431 | 7.875 | -0.444 | [-0.654, -0.225] | no |
| C vs D, P2, R1_none | 16.051 | 15.409 | +0.642 | [0.186, 1.164] | no |
| C vs D, P2, R2_slow | 19.483 | 18.927 | +0.556 | [0.178, 0.992] | no |
| C vs D, P2, R3_intermediate | 31.412 | 31.642 | -0.230 | [-0.337, -0.109] | no |
| C vs D, P2, R4_rapid | 59.839 | 60.818 | -0.979 | [-1.285, -0.638] | no |

### 5.2 Kill test 2 (C vs A1, P2)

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

### 5.3 Kill test 3 (C vs D, P4 timestamp baseline)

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

## 6. Multiplicity and interpretation

The three kill tests are the only confirmatory tests. Environment, regeneration, policy and secondary outcomes are exploratory and are reported with intervals, not as additional confirmatory claims. Holm-adjusted p-values are in the primary table.

A result is called practically meaningful only when both conditions hold: the paired mean reaches the threshold and the 95% interval excludes zero. Statistical significance without the threshold is not treated as a functional advantage.

## 7. Power and limitations

- Twelve paired seeds give limited power for small effects; the practical threshold is deliberately larger than a trivial difference.
- The episode is one fixed 600-step horizon; longer horizons could change revisit economics.
- Policies are deterministic diagnostics. Their parameters are fixed, but they are a small selected family, so conclusions are conditional on them.
- The policy-visible substrate is one scalar per cell. A positive result supports that channel, not all UTD fields.

