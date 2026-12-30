# Phase 6 Experimental Task Specification

## 1. Task Overview

The Task D consequential collective task establishes whether the receiver's (decider A2) decision affects a measurable collective outcome, through the full producer → substrate → relay → observation → receiver decision pathway.

The task is **additive**, **independently identifiable**, and **default-disabled**. It does not modify ordinary Minecraft mob behavior, existing controllers, or vanilla UTD semantics.

## 2. Roles and Identities

| Role | Agent ID | Controller | Model | Configuration Key |
|---|---|---|---|---|
| Producer A0 | `A0` | N/A (substrate contribution only) | N/A | `marl_taskd_enabled` (must be true for any contribution) |
| Relay A1 | `A1` | `TaskDReceiverController` (relay role) | frozen Phase 4 MLP | `marl_taskd_relay_placement` / `marl_taskd_policy_seed` |
| Decider A2 | `A2` | `TaskDReceiverController` (decider role) | frozen Phase 4 MLP | `marl_taskd_policy_seed` |

Each role is **explicitly registered** and **independently opt-in**. The experiment cannot run with all roles disabled (global config gate); each role can be independently configured.

## 3. Geometry and Spatial Layout

```
HUB(0,0)          ← publisher of substrate snapshot
  │
SITE_0(-1,0)      ← producer source when hiddenBit=0
  │
SITE_1(1,0)       ← producer source when hiddenBit=1
  │
RELAY_SITE_0(10,0)← A1 relay target (action 1) / CHOOSE_0 target
  │
RELAY_DECIDER(11,0)← observation chunk for A2 (fixed; always HUB in phase 0, RELAY_DECIDER in phase 1)
  │
RELAY_SITE_1(12,0)← A1 relay target (action 2) / CHOOSE_1 target
```

- **Hidden bit:** determined at episode reset via `new Random(seed*6364136223846793005L+1442695040888963407L).nextInt(2)`; selects SITE_0/SITE_1 as source
- **Receiver site:** also seeded independently; selects which relay site A2 observes in phase 1
- **Distance:** fixed at 0 for Task D (unlike Task E which varies distance)

## 4. Episode Structure

An episode consists of two phases:

### Phase 0 (Producer + Relay)

1. **Reset:** `new CorrectiveTaskEnvironment("D", condition, seed, overrides)`; RNG determines hiddenBit and receiverSite
2. **Producer A0 pulse:** 5 substeps of contribution at hidden-bit-selected source site
   - Each substep: 4 count contribution → bounded impulse via `ZombieSubstrateContributionService.applyCounts()`
   - Total: 5 × 4 = 20 contribution calls; total impulse 0.40 when all enabled
   - Condition controls: `B_SHARED` (correct source), `D_SOURCE_WRONG` (opposite site), `D_BOTH_WRONG` (both wrong)
3. **Advance 2 ticks:** inter-phase advance
4. **Phase transition:** `phase = 1`
5. **Relay A1 observes:** 10-D observation at HUB (phase 0) or RELAY_DECIDER (phase 1), through `TaskDObservationAdapter`
6. **Relay A1 decision:** `TaskDReceiverController.decide()` → greedy action from frozen MLP
7. **Relay execution:** `executeRelayContribution(a1Action)` → 4-step contribution at action-selected site (or opposite if `D_RELAY_WRONG`)
8. **Advance 4 ticks** (or as conditioned by `C_RELAY_DELAYED` / `C_RELAY_IRRELEVANT`)

### Phase 1 (Decider)

1. **Advance 2 ticks** from end of Phase 0
2. **A2 observation:** 10-D observation at RELAY_DECIDER, through `TaskDObservationAdapter` with `C_RELAY_CLEARED` override if condition demands
3. **A2 decision:** `TaskDReceiverController.decide()` → greedy action from frozen MLP
   - Action space: `{NOOP, CHOOSE_0, CHOOSE_1}`
   - `guess = effectiveAction == 0 ? -1 : effectiveAction - 1`; `success = guess == hiddenBit`
4. **Relay delayed execution** if `C_RELAY_DELAYED` condition: contribution at action-selected site after A2 decision
5. **Episode end:** done = true; collective reward = A1reward + A2reward + 0.5 if joint success

## 5. Reward and Collective Outcome Structure

### 5.1 Per-Action Rewards

| Role | Action | Valid | Success | Reward |
|---|---|---|---|---|
| A1 (relay) | NOOP (0) | no | N/A | -0.2 |
| A1 (relay) | RELAY_0 / RELAY_1 (1/2) | yes | success → guess==hiddenBit | +1.0 if success; -1.0 if failure |
| A2 (decider) | NOOP (0) | no | N/A | -0.2 |
| A2 (decider) | CHOOSE_0 / CHOOSE_1 (1/2) | yes | success → guess==hiddenBit | +1.0 if success; -1.0 if failure |

### 5.2 Invalid Action

- If requested action outside [0,2]:
  - effective action = 0 (NOOP)
  - reward = -1.0
  - action valid = false
  - success = false

### 5.3 Collective Reward

```
collective = A1reward + A2reward + (a1Success && a2Success ? 0.5 : 0.0)
```

- The 0.5 bonus is only awarded when **both** A1 and A2 perform successfully
- This is the **consequential pathway**: A1's relay action affects the substrate state; A2's decision observes that state and acts; both successes combine with the shared bonus

### 5.4 Joint Success

- `jointSuccess = a1Success && a2Success`
- `jointSuccess = false` if either action invalid or either guess incorrect

## 6. Condition Semantics (8 Conditions from `CorrectiveContracts.CONDITION_SEMANTICS`)

| Condition | Producer Source | Relay A1 | A2 Observation | Key Variable |
|---|---|---|---|---|
| **B_SHARED** | correct (hiddenBit-selected site) | correct (action-selected site) | normal 10-D | baseline; relay location varies with action |
| **D_SOURCE_WRONG** | opposite site | action-selected site unchanged | normal 10-D | source location is the variable |
| **D_RELAY_WRONG** | correct source | opposite of action-selected site | normal 10-D | **intended contrast:** only relay location differs |
| **D_BOTH_WRONG** | opposite site | opposite of action-selected site | normal 10-D | both variables differ; timing/count/magnitude matched |
| **C_ABLATION** | contribution disabled (enabled=false) | N/A (no impulse) | full 10-D width; substrate zeroed | verifies zero-impulse path |
| **C_RELAY_CLEARED** | correct source | correct (action-selected) | **A2 substrate slice zeroed** by controlled override | tests controlled zeroing |
| **C_RELAY_DELAYED** | correct source | correct but executes **after** A2 decision | normal 10-D (phase 1 observation) | tests temporal ordering |
| **C_RELAY_IRRELEVANT** | correct source | **symmetric 2+2 counts** across both relay sites; matched total impulse | normal 10-D | tests action-independence; relay irrelevant to action |

### 6.1 Condition Variable Isolation

The experimental design ensures that **only one variable differs** between matched conditions:

- `B_SHARED` vs `D_RELAY_WRONG`: only relay location differs (correct vs opposite of action-selected)
- `B_SHARED` vs `D_SOURCE_WRONG`: only source location differs
- `C_RELAY_CLEARED` vs `B_SHARED`: A2 substrate slice explicitly zeroed; relay still executes normally
- `C_RELAY_DELAYED` vs `B_SHARED`: relay executes after A2 decision instead of before
- `C_RELAY_IRRELEVANT` vs `B_SHARED`: relay contribution symmetric across sites; matched total impulse

All other parameters (hidden bit, receiver site, seed, contribution counts, substeps) are **matched** across conditions where the only intended difference is the relay/source variable.

## 7. Seed Qualifications and Constraints

- **Valid seed range:** seeds 4101–4110 (all 10 frozen policy checkpoints are valid; each has a deterministically determined hidden bit)
- **Degenerate outlier:** seed 4105 is noted as a degenerate outlier qualification in the corrective protocol; all seeds 4101–4110 are accepted and used
- **Policy seed selection:** `marl_taskd_policy_seed` config key selects which frozen checkpoint to load; must be in [4101,4110]
- **Episode seed:** the `long seed` parameter to `TaskDExperimentTask`; determines hidden bit, receiver site, and per-episode noise via the corrected Phase 4 RNG formula

## 8. Task Activation and Disablement

| State | Configuration | Behavior |
|---|---|---|
| **Task D disabled** | `marl_taskd_enabled=false` in `utd-mod-config.properties` | No Task D contribution calls; no observation adaptation; no receiver controller; ordinary UTD fully unchanged |
| **Task D enabled, no task activation** | `marl_taskd_enabled=true` + `marl_taskd_task_activation_enabled=false` | Config is loaded; Task D classes available but no episode runs; no Minecraft behavior change |
| **Task D fully active** | both flags `true` | Full episode execution through `TaskDExperimentTask.runEpisode()`; all condition handling; telemetry contribution/decision/outcome |

Task D can be **completely disabled** by setting `marl_taskd_enabled=false` and restarting the server, with **zero** impact on ordinary mob conditioning, skeleton controllers, or zombie substrate contribution.

## 9. Experimental Task Isolation from Ordinary UTD

| Isolation Dimension | Guarantee |
|---|---|
| Controller merge | Task D controller is **new class** `TaskDReceiverController`; **not merged** into `MarlSkeletonController` or zombie actuation |
| Config gating | All Task D features gated by `marl_taskd_enabled`; defaults OFF |
| Substrate semantics | Task D uses same `ChunkTensionData` path but **independent enable flag**; does not alter zombie/contribution defaults |
| Mob conditioning | explicitly **not** enabled globally for Task D; `mob_conditioning_enabled` unchanged |
| Skeleton controller | `MarlSkeletonConfig.enabled` defaults false; **not affected** by Task D enablement |
| Zombie contribution | `ZombieSubstrateContributionConfig.enabled` defaults false; **not affected** by Task D |

## 10. Summary of Task D Mechanics

| Component | Key Property |
|---|---|
| Geometry | 6 fixed chunk positions; hidden bit selects source; receiver site seeded independently |
| Producer | 5 substeps × 4 counts = total impulse 0.40; config-gated via `TaskDConfig.enabled` |
| Relay A1 | 3 actions `{NOOP, RELAY_0, RELAY_1}`; 4-step contribution at selected site |
| Decider A2 | 3 actions `{NOOP, CHOOSE_0, CHOOSE_1}`; guess hidden bit; success = guess==hiddenBit |
| Observation | 10-D: [1.0, phaseNorm, publicCueA, publicNoise, self_act, self_mem, west_act, west_mem, east_act, east_mem] |
| Reward structure | A1: -0.2/±1.0; A2: -0.2/±1.0; collective: sum + 0.5 if joint success |
| Conditions | 8 conditions; only one variable differs between matched pairs |
| Seed range | 4101–4110; all frozen policy checkpoints usable |
| Disablement | `marl_taskd_enabled=false`; zero impact on ordinary UTD |

---

*This experimental task specification is derived from the corrected Phase 4 mechanics in `CorrectiveTaskEnvironment.java`, `CorrectiveContracts.java`, and the 13 frozen policy checkpoints. No Phase 1–5 reports, results, or policies have been modified. All mechanics are additive and independently disableable.*
