# Phase 13A — Mechanistic Attribution

This report explains the measured fixed-policy effect, or its absence, from trace dynamics and observation ablations. It does not replace the primary paired tests.

## 1. UTD memory formation and persistence

Attribution uses the pre-registered mechanistic subset: A1/A2/B/C on E2/E3, R2/R4, P2/P4, seeds 13001–13004, with per-step field trajectories.

| Backend | Env | Regen | Policy | Formation latency (steps) | Peak trace mass | Half-peak time | Mass at t=300 | Mass at t=600 |
|---|---|---|---|---:|---:|---:|---:|---:|
| A1 | E2_patchy | R2_slow | P2_depletion_aware | 1.8 | 35.476 | 172.5 | 32.193 | 4.309 |
| A1 | E2_patchy | R2_slow | P4_memory_revisitation | 1.8 | 31.852 | 217.0 | 17.862 | 26.445 |
| A1 | E2_patchy | R4_rapid | P2_depletion_aware | 1.8 | 34.615 | — | 23.636 | 24.354 |
| A1 | E2_patchy | R4_rapid | P4_memory_revisitation | 1.8 | 33.327 | — | 21.136 | 29.234 |
| A1 | E3_dynamic | R2_slow | P2_depletion_aware | 1.8 | 33.485 | 135.2 | 6.863 | 4.605 |
| A1 | E3_dynamic | R2_slow | P4_memory_revisitation | 1.8 | 25.019 | 108.0 | 8.094 | 4.082 |
| A1 | E3_dynamic | R4_rapid | P2_depletion_aware | 1.8 | 34.398 | 252.8 | 24.278 | 17.899 |
| A1 | E3_dynamic | R4_rapid | P4_memory_revisitation | 1.8 | 28.409 | 229.0 | 12.463 | 10.673 |
| C | E2_patchy | R2_slow | P2_depletion_aware | 43.8 | 0.045 | — | 0.043 | 0.038 |
| C | E2_patchy | R2_slow | P4_memory_revisitation | 43.8 | 0.034 | — | 0.031 | 0.031 |
| C | E2_patchy | R4_rapid | P2_depletion_aware | 43.8 | 0.265 | — | 0.115 | 0.265 |
| C | E2_patchy | R4_rapid | P4_memory_revisitation | 43.8 | 0.249 | — | 0.153 | 0.248 |
| C | E3_dynamic | R2_slow | P2_depletion_aware | 43.8 | 0.021 | — | 0.020 | 0.018 |
| C | E3_dynamic | R2_slow | P4_memory_revisitation | 43.8 | 0.022 | — | 0.020 | 0.018 |
| C | E3_dynamic | R4_rapid | P2_depletion_aware | 43.8 | 0.193 | — | 0.087 | 0.191 |
| C | E3_dynamic | R4_rapid | P4_memory_revisitation | 43.8 | 0.048 | — | 0.045 | 0.044 |

Across the C attribution episodes, the mean formation latency is 43.8 steps. C's memory is therefore not present at t=0: it forms after repeated harvest deposition, exactly the slow/threshold-gated behaviour under test.
- Peak A mass (mean over C groups): 1.020.
- Peak M mass (mean over C groups): 0.109.
- Peak D mass (mean over C groups): 0.419.
- Peak B mass (mean over C groups): 1.384.
- Peak S mass (mean over C groups): 511.989.
- Mean M second-moment radius: 10.672 cells.

## 2. Trace and revisitation behaviour

| Backend | Env | Regen | Policy | Revisits | Premature (50%) | Trace at revisit | Trace at non-revisit | Revisit–trace corr. |
|---|---|---|---|---:|---:|---:|---:|---:|
| A1 | E2_patchy | R2_slow | P2_depletion_aware | 121.8 | 121.8 | 0.2764 | 0.9471 | -0.272 |
| A1 | E2_patchy | R2_slow | P4_memory_revisitation | 183.0 | 183.0 | 0.0702 | 0.8515 | -0.396 |
| A1 | E2_patchy | R4_rapid | P2_depletion_aware | 400.2 | 396.2 | 0.3532 | 0.9071 | -0.528 |
| A1 | E2_patchy | R4_rapid | P4_memory_revisitation | 305.5 | 243.2 | 0.1799 | 1.1454 | -0.606 |
| A1 | E3_dynamic | R2_slow | P2_depletion_aware | 145.8 | 138.5 | 0.1625 | 0.2949 | -0.084 |
| A1 | E3_dynamic | R2_slow | P4_memory_revisitation | 237.0 | 222.8 | 0.0471 | 0.2813 | -0.202 |
| A1 | E3_dynamic | R4_rapid | P2_depletion_aware | 311.8 | 237.5 | 0.3057 | 0.8218 | -0.388 |
| A1 | E3_dynamic | R4_rapid | P4_memory_revisitation | 263.2 | 212.5 | 0.1083 | 0.6106 | -0.343 |
| A2 | E2_patchy | R2_slow | P2_depletion_aware | 115.8 | 115.8 | 0.2753 | 0.9626 | -0.268 |
| A2 | E2_patchy | R2_slow | P4_memory_revisitation | 183.8 | 183.8 | 0.0699 | 0.8512 | -0.396 |
| A2 | E2_patchy | R4_rapid | P2_depletion_aware | 400.2 | 396.2 | 0.3532 | 0.9071 | -0.528 |
| A2 | E2_patchy | R4_rapid | P4_memory_revisitation | 305.5 | 243.2 | 0.1799 | 1.1454 | -0.606 |
| A2 | E3_dynamic | R2_slow | P2_depletion_aware | 156.8 | 148.0 | 0.1578 | 0.2860 | -0.084 |
| A2 | E3_dynamic | R2_slow | P4_memory_revisitation | 241.2 | 224.2 | 0.0464 | 0.2800 | -0.203 |
| A2 | E3_dynamic | R4_rapid | P2_depletion_aware | 362.2 | 286.5 | 0.2864 | 0.8576 | -0.459 |
| A2 | E3_dynamic | R4_rapid | P4_memory_revisitation | 273.5 | 221.5 | 0.1086 | 0.6139 | -0.350 |
| B | E2_patchy | R2_slow | P2_depletion_aware | 121.8 | 121.8 | 0.2764 | 0.9471 | -0.272 |
| B | E2_patchy | R2_slow | P4_memory_revisitation | 183.0 | 183.0 | 0.0702 | 0.8515 | -0.396 |
| B | E2_patchy | R4_rapid | P2_depletion_aware | 400.2 | 396.2 | 0.3532 | 0.9071 | -0.528 |
| B | E2_patchy | R4_rapid | P4_memory_revisitation | 305.5 | 243.2 | 0.1799 | 1.1454 | -0.606 |
| B | E3_dynamic | R2_slow | P2_depletion_aware | 145.8 | 138.5 | 0.1625 | 0.2949 | -0.084 |
| B | E3_dynamic | R2_slow | P4_memory_revisitation | 237.0 | 222.8 | 0.0471 | 0.2813 | -0.202 |
| B | E3_dynamic | R4_rapid | P2_depletion_aware | 311.8 | 237.5 | 0.3057 | 0.8218 | -0.388 |
| B | E3_dynamic | R4_rapid | P4_memory_revisitation | 263.2 | 212.5 | 0.1083 | 0.6106 | -0.343 |
| C | E2_patchy | R2_slow | P2_depletion_aware | 57.2 | 57.2 | 0.0005 | 0.0002 | +0.210 |
| C | E2_patchy | R2_slow | P4_memory_revisitation | 254.0 | 254.0 | 0.0000 | 0.0000 | +0.083 |
| C | E2_patchy | R4_rapid | P2_depletion_aware | 93.5 | 4.5 | 0.0030 | 0.0022 | +0.085 |
| C | E2_patchy | R4_rapid | P4_memory_revisitation | 71.2 | 55.5 | 0.0011 | 0.0004 | +0.081 |
| C | E3_dynamic | R2_slow | P2_depletion_aware | 117.2 | 108.0 | 0.0004 | 0.0001 | +0.203 |
| C | E3_dynamic | R2_slow | P4_memory_revisitation | 166.8 | 158.2 | 0.0001 | 0.0001 | -0.002 |
| C | E3_dynamic | R4_rapid | P2_depletion_aware | 234.5 | 117.8 | 0.0019 | 0.0012 | +0.144 |
| C | E3_dynamic | R4_rapid | P4_memory_revisitation | 176.8 | 157.0 | 0.0001 | 0.0001 | +0.012 |

A positive correlation means revisits occur at higher trace; a negative correlation means revisits occur at lower trace. The sign is policy- and mechanism-dependent and is not by itself evidence of usefulness.

## 3. Observation ablations

The substrate still evolves in every arm. Only the policy-visible trace is zeroed, permuted, or flattened to its window mean. A large intact-minus-ablated difference means the policy's performance depends on the spatial trace.

| Backend | Ablation | Mean intact − ablated harvest |
|---|---|---:|
| A1 | permute | +10.860 |
| A1 | uniform | +16.536 |
| A1 | zero | -0.422 |
| A2 | permute | +10.656 |
| A2 | uniform | +16.088 |
| A2 | zero | -0.636 |
| B | permute | +10.860 |
| B | uniform | +16.536 |
| B | zero | -0.422 |
| C | permute | -1.967 |
| C | uniform | +6.712 |
| C | zero | -4.781 |

### 3.1 C-specific ablation cells

| Env | Regen | Policy | Ablation | Intact | Ablated | Diff | 95% CI |
|---|---|---|---|---:|---:|---:|---|
| E2_patchy | R2_slow | P2_depletion_aware | zero | 31.700 | 31.850 | -0.150 | [-0.483, 0.133] |
| E2_patchy | R2_slow | P2_depletion_aware | permute | 31.700 | 30.900 | +0.800 | [0.283, 1.133] |
| E2_patchy | R2_slow | P2_depletion_aware | uniform | 31.700 | 31.850 | -0.150 | [-0.483, 0.133] |
| E2_patchy | R2_slow | P4_memory_revisitation | zero | 29.867 | 32.600 | -2.733 | [-5.950, 2.083] |
| E2_patchy | R2_slow | P4_memory_revisitation | permute | 29.867 | 38.167 | -8.300 | [-12.453, -2.850] |
| E2_patchy | R2_slow | P4_memory_revisitation | uniform | 29.867 | 28.117 | +1.750 | [-1.333, 6.567] |
| E2_patchy | R4_rapid | P2_depletion_aware | zero | 107.467 | 104.367 | +3.100 | [2.833, 3.350] |
| E2_patchy | R4_rapid | P2_depletion_aware | permute | 107.467 | 98.267 | +9.200 | [8.483, 9.917] |
| E2_patchy | R4_rapid | P2_depletion_aware | uniform | 107.467 | 104.367 | +3.100 | [2.833, 3.350] |
| E2_patchy | R4_rapid | P4_memory_revisitation | zero | 75.833 | 104.183 | -28.350 | [-33.351, -23.300] |
| E2_patchy | R4_rapid | P4_memory_revisitation | permute | 75.833 | 96.550 | -20.717 | [-26.450, -14.700] |
| E2_patchy | R4_rapid | P4_memory_revisitation | uniform | 75.833 | 40.500 | +35.333 | [28.983, 40.633] |
| E3_dynamic | R2_slow | P2_depletion_aware | zero | 25.577 | 24.113 | +1.465 | [0.436, 2.911] |
| E3_dynamic | R2_slow | P2_depletion_aware | permute | 25.577 | 28.718 | -3.140 | [-6.190, 0.587] |
| E3_dynamic | R2_slow | P2_depletion_aware | uniform | 25.577 | 24.113 | +1.465 | [0.436, 2.911] |
| E3_dynamic | R2_slow | P4_memory_revisitation | zero | 25.899 | 23.480 | +2.419 | [-1.631, 6.970] |
| E3_dynamic | R2_slow | P4_memory_revisitation | permute | 25.899 | 24.183 | +1.716 | [-2.160, 6.233] |
| E3_dynamic | R2_slow | P4_memory_revisitation | uniform | 25.899 | 22.516 | +3.383 | [-0.474, 7.549] |
| E3_dynamic | R4_rapid | P2_depletion_aware | zero | 70.642 | 75.871 | -5.229 | [-6.855, -3.716] |
| E3_dynamic | R4_rapid | P2_depletion_aware | permute | 70.642 | 55.297 | +15.345 | [11.274, 19.910] |
| E3_dynamic | R4_rapid | P2_depletion_aware | uniform | 70.642 | 75.871 | -5.229 | [-6.855, -3.716] |
| E3_dynamic | R4_rapid | P4_memory_revisitation | zero | 44.446 | 53.215 | -8.770 | [-20.532, 2.645] |
| E3_dynamic | R4_rapid | P4_memory_revisitation | permute | 44.446 | 55.085 | -10.639 | [-23.641, 3.260] |
| E3_dynamic | R4_rapid | P4_memory_revisitation | uniform | 44.446 | 30.401 | +14.045 | [1.412, 26.878] |

For C, the mean intact-minus-zero effect is -4.781 resource units across the 8 ablation cells. This is the direct measure of whether C's policy-visible memory channel drives the observed harvest.

## 4. Interpretation

The attribution supports a memory-channel mechanism only to the extent that (a) C's M field forms after a measurable latency, (b) C trajectories differ with the memory observable, and (c) removing or scrambling that observable reduces C performance. Field existence alone is not a functional advantage.

