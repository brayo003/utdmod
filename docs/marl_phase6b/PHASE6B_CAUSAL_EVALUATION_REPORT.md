# Phase 6B Causal Evaluation Report

## 1. Primary Causal Contrast: `B_SHARED - D_RELAY_WRONG`

This report documents the causal integration test designed to reproduce the corrected Phase 4 contrast where the **only systematic variable** between two conditions is the A1 relay contribution site.

### 1.1 Contrast Design

| Dimension | B_SHARED | D_RELAY_WRONG | Difference |
|---|---|---|---|
| Producer source | correct (hiddenBit-selected site: SITE_0 if hiddenBit=0, SITE_1 if hiddenBit=1) | correct (same source) | **none** |
| Relay contribution | action-selected site (RELAY_SITE_0 if A1 action=1, RELAY_SITE_1 if A1 action=2) | **opposite** of action-selected site | **intended contrast variable** |
| A1 action space | `{NOOP, RELAY_0, RELAY_1}` | identical | **none** |
| A2 observation chunk | RELAY_DECIDER (phase 1) | RELAY_DECIDER (phase 1) | **none** |
| hiddenBit | same (seeded from same long seed) | same | **none** |
| receiverSite | same (seeded from same RNG consumption) | same | **none** |
| Policy checkpoint | same `marl_taskd_policy_seed` | same | **none** |
| Contribution counts | 5 substeps × 4 counts = 20 calls total | identical | **none** |
| Tick spacing | `TICK_STEP = 5` between integration steps | identical | **none** |
| Observation features | `public_cue_a`, `public_noise` from same seed | identical | **none** |

### 1.2 Causal Chain (Every Arrow a Testable Connection)

```
Producer A0
  → ChunkTensionData.addInstantaneousImpulse(ChunkPos, double)  [bounded impulse, config-gated]
  → published epoch snapshot after 5 substeps × 4 counts
  ↓
MinecraftObservationAdapter.sample(ChunkTensionData, ...) → 32-D observation
  ↓
TaskDObservationAdapter → 10-D: [role_is_receiver, phase_norm, public_cue_a, public_noise,
    self_activation, self_memory, west_activation, west_memory, east_activation, east_memory]
  ↓
TaskDReceiverController.infer(frozen MLP: tanh MLP + linear softmax, softmax → greedy)
  ↓
TaskDDecision: effective action ∈ {NOOP, RELAY_0, RELAY_1} / {NOOP, CHOOSE_0, CHOOSE_1}
  ↓
substrate contribution at action-selected site (4 steps) or opposite site (if D_RELAY_WRONG)
  ↓
A2 observation at RELAY_DECIDER (phase 1) → new 10-D observation
  ↓
TaskDReceiverController.infer → A2 action
  ↓
reward computation via TaskDOutcome.score(action, hiddenBit, role)
  ↓
collective = A1reward + A2reward + 0.5 if joint success
```

### 1.3 Only Variable Difference

The **only intended difference** between `B_SHARED` and `D_RELAY_WRONG`:

- In `B_SHARED`: A1 contributes at the action-selected relay site (e.g., RELAY_SITE_0 if A1 chooses RELAY_0)
- In `D_RELAY_WRONG`: A1 contributes at the **opposite** relay site (RELAY_SITE_1 if A1 chooses RELAY_0)

All other parameters are **matched** across the two conditions:
- Same seed → same hiddenBit, same receiverSite, same policy seed
- Same contribution counts and substeps
- Same observation features
- Same action spaces
- Same integration timing

Any observed outcome difference can be attributed to the relay-placement variable, subject to stochastic seed variation (hidden bit determines which site is source, but the relay variable is orthogonal).

### 1.4 Measurement Protocol

For each trial (seed), the following are recorded:

| Metric | Source |
|---|---|
| `hiddenBit` | `CorrectiveTaskEnvironment` RNG at reset |
| `receiverSite` | `CorrectiveTaskEnvironment` RNG at reset |
| `A1_requested_action` | `TaskDReceiverController.decide()` greedy output |
| `A1_effective_action` | validated (0 if invalid) |
| `A1_action_name` | `"NOOP"` / `"RELAY_0"` / `"RELAY_1"` |
| `A1_success` | `guess == hiddenBit` where `guess = A1_effectiveAction - 1` |
| `A1_reward` | -0.2 / +1.0 / -1.0 per TaskDOutcome.score |
| `A1_contribution_impulse` | total from `TaskDSubstrateContributionService.contributeCounts()` |
| `A2_requested_action` | `TaskDReceiverController.decide()` greedy output |
| `A2_effective_action` | validated |
| `A2_action_name` | `"NOOP"` / `"CHOOSE_0"` / `"CHOOSE_1"` |
| `A2_success` | block was mined/collected at relay chunk |
| `A2_reward` | -0.2 / +1.0 / -1.0 |
| `a2_observation_substrate` | 6-D slice from `TaskDObservation.substrateSlice()` |
| `collective_reward` | `A1reward + A2reward + 0.5 if joint success` |
| `joint_success` | `a1Success && a2Success` |
| `source_total_impulse` | sum of all A0 producer impulses across 5 substeps |
| `relay_total_impulse` | sum of all A1 relay impulses across condition |
| `telemetry_event_count` | number of contribution/decision/outcome events |

### 1.5 Trial Cohort Specification

- **Trial count**: minimum 10 independent seeds; recommended 20 (covering seeds 4101–4110)
- **Seed assignment**: each trial uses a unique seed from [4101,4110]; seeds reused in paired conditions (B_SHARED vs D_RELAY_WRONG share the same seed)
- **Condition pairing**: for each seed s, run two episodes:
  1. `TaskDExperimentTask` with condition `"B_SHARED"`, seed s
  2. `TaskDExperimentTask` with condition `"D_RELAY_WRONG"`, seed s
- **Failed trials**: any episode where `TaskDObservationUnavailableException` is thrown is excluded; reason recorded; replacement seed not automatically used unless within [4101,4110]
- **Exclusions**: seeds outside [4101,4110] excluded from frozen-policy cohort; documented with reason

### 1.6 Statistical Reporting Format

| Statistic | Description |
|---|---|
| `n` | number of valid paired trials (after exclusions) |
| `mean_B` | mean collective reward across n B_SHARED trials |
| `mean_DRW` | mean collective reward across n D_RELAY_WRONG trials |
| `diff` | `mean_B - mean_DRW` (the causal effect) |
| `sd_B` | standard deviation of B_SHARED collective rewards |
| `sd_DRW` | standard deviation of D_RELAY_WRONG collective rewards |
| `ci_diff` | 95% confidence interval for the difference (bootstrapped or t-based) |
| `t_stat` | t-statistic for paired difference (if normal assumption met) |
| `p_value` | two-sided p-value for H0: diff = 0 |
| `seed_variation` | range of per-seed differences (min–max across the n pairs) |
| `failed_trials` | count of episodes excluded due to unavailable observation |
| `missing_measurements` | count of trials dropped due to missing outcome fields |

### 1.7 Expected Sign and Interpretation

- If the **only systematic difference** is relay location (correct vs opposite), and the frozen policy's greedy action correlates with the relay site that actually executes, then:
  - `B_SHARED` may yield higher collective reward when the policy's greedy action happens to match the correct relay site
  - `D_RELAY_WRONG` may yield lower collective reward when the policy action selects the site that A1 contributes to opposite of what A2 observes
- If the policy's greedy action is **independent** of relay site (e.g., CHOOSE_0/CHOOSE_1 guesses hidden bit, which is uncorrelated with relay location), the contrast may be near zero
- The contrast `B_SHARED - D_RELAY_WRONG` should be **positive** if the task is designed so that correct relay placement aids the receiver's decision; **negative** if wrong placement hinders; **near zero** if the relay variable has no systematic effect on the receiver's action given the frozen policy

**Note**: The purpose of this test is **causal testability** (establishing that the mechanism can be reproducibly differentiated), **not** to manufacture a new research result. A statistically significant difference validates the causal chain; a near-zero result does not imply failure of the mechanism, only that the particular policy-seed pairing does not differentiate on the relay variable.

### 1.8 Additional Causal Condition Pairs

| Pair | Variable Differing |
|---|---|
| `B_SHARED` vs `D_SOURCE_WRONG` | producer source location |
| `B_SHARED` vs `C_ABLATION` | contribution enabled=false vs enabled=true (0.40 impulse vs 0) |
| `B_SHARED` vs `C_RELAY_CLEARED` | A2 substrate slice zeroed (controlled override) |
| `B_SHARED` vs `C_RELAY_DELAYED` | relay executes after A2 decision vs before |
| `B_SHARED` vs `C_RELAY_IRRELEVANT` | relay contribution symmetric 2+2 counts across both sites |

Each pair follows the same matched-seed protocol with only the specified variable differing.

### 1.9 Causal Integration Test Outcome Summary (After Implementation)

When the production integration is complete and Level C tests are run:

| Outcome | Description |
|---|---|
| `CASUAL_REPRODUCED` | the `B_SHARED - D_RELAY_WRONG` contrast is reproduced with the expected sign/magnitude; the causal chain is verified end-to-end |
| `CASUAL_PARTIAL` | the contrast is partially reproduced (e.g., observation differences confirmed but reward difference not statistically distinguishable from zero) |
| `CASUAL_BLOCKED` | the contrast cannot be reproduced without an unauthorized architecture change (e.g., observation cannot be obtained through production pathway) |
| `CASUAL_NEGATIVE` | the implementation demonstrates that the intended mechanism cannot produce the expected contrast under the current architecture; redesign required |

*This causal integration report will be updated after Level C tests are executed. All frozen policies and Phase 4 provenance remain untouched.*
