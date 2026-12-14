# Phase 13A — Final Report

## Conclusion: C — SUBSTRATE EFFECT WITHOUT FUNCTIONAL ADVANTAGE

**Substrate-dependent outcomes exist, but no primary comparison meets the pre-registered practical significance rule.**

## 1. What was tested

A controlled fixed-policy experiment asked whether UTD's slow, threshold-gated memory produces a task-functional advantage in patchy, regenerating resource foraging, compared with A1/A2 pheromone, B environmental stigmergy, no substrate D, and a cheap explicit per-cell timestamp baseline (D+P4). All backends shared identical task economics; substrate effects could enter only through observations and decisions.

## 2. Primary kill tests

| Comparison | A mean | B mean | Paired diff | 95% CI | p (1-sided) | Threshold | Meaningful |
|---|---:|---:|---:|---|---:|---:|---|
| kill_1_C_vs_D_P2 | 31.696 | 31.699 | -0.003 | [-0.156, 0.133] | 0.5151 | 6.000 | no |
| kill_2_C_vs_A1_P2 | 31.696 | 43.372 | -11.675 | [-12.977, -10.269] | 1.0000 | 6.000 | no |
| kill_3_C_vs_timestamp_baseline_D_P4 | 38.615 | 35.973 | +2.642 | [1.698, 3.498] | 0.0005 | 6.000 | no |

- **kill_1_C_vs_D_P2:** not met; paired advantage -0.003 (95% CI [-0.156, 0.133]), threshold 6.000.
- **kill_2_C_vs_A1_P2:** not met; paired advantage -11.675 (95% CI [-12.977, -10.269]), threshold 6.000.
- **kill_3_C_vs_timestamp_baseline_D_P4:** not met; paired advantage +2.642 (95% CI [1.698, 3.498]), threshold 6.000.

## 3. Mechanistic verdict

C's memory forms with a measurable latency; the trajectory and ablation analyses are reported in `PHASE13A_MECHANISTIC_ATTRIBUTION.md`. The direct ablation test is whether scrambling or zeroing the policy-visible trace reduces C's harvest. Across the C ablation cells, intact minus zeroed harvest averaged -4.781 resource units.

## 4. PPO gate

Phase 13A did **not** run PPO. The fixed-policy gate conditions were:

1. A substrate-aware policy shows a measurable task effect: **no**.
2. The effect repeats across seeds: **no** (defined as a practically meaningful test with at least 10/12 positive seed differences).
3. A trace-dependent mechanism is supported by ablation: **no**.
4. Reward leakage and observation asymmetry are excluded: **yes** (see the validation report).
5. The pre-registered practical-significance rule is met: **no**.
6. The repaired PPO module passes interface/checkpoint tests: required by any future PPO phase; not exercised here.

**PPO authorized: no.** PPO is not authorized in Phase 13A regardless of A-E; a positive gate would require a separate PPO experiment specification.

## 5. Integrity

- No production UTD equations, coefficients, reward equations, adapters, or frozen sources were modified.
- No Phase 12A or Phase 12B artifact was modified; all manifest hashes were reverified.
- No commits, pushes, Minecraft, installs, or PPO training were performed.
- All Phase 13A artifacts are isolated under `phase13a_slow_memory_functional_advantage/`.

## 6. Honest limitations

- The conclusion is conditional on the four pre-registered diagnostic policies and the 600-step task.
- Only UTD's M field was policy-visible, so the result concerns the memory channel, not the full five-field architecture.
- A conditional or negative result is a real result and is not reframed as a general superiority claim.

