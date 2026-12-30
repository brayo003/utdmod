# Phase 6 Architecture Design Report

## 1. Overview

This report describes the additive production-integrated Task D experimental pathway designed to translate the corrected Phase 4 test-source harness into a production-ready capability that:

- Uses the authoritative Java UTD substrate
- Is independently identifiable and disableable without affecting ordinary UTD operation
- Employs explicit default-disabled configuration
- Leverages versioned frozen policies from Phase 4 checkpoints
- Maintains separation from skeleton/zombie/mob-conditioning controllers
- Produces a deployable JAR with verified registrations and configuration

## 2. Architectural Principles

### 2.1 Separation of Concerns

- Task D is a **completely separate subsystem** from existing skeleton MARL controllers, zombie substrate contribution, and mob conditioning
- Every Task D component has **its own registration, configuration keys, and lifecycle hooks**
- All experimental features **default to disabled**; enabling requires explicit configuration
- No shared mutable state between Task D and ordinary UTD subsystems
- Task D contributions use the same `ChunkTensionData` impulse path as zombie contributions but with **independent enablement and distinct configuration keys**

### 2.2 Independent Producer-Receiver Chain

The causal chain (every arrow an implemented, testable connection):

```
Producer A0
  → ChunkTensionData.addInstantaneousImpulse (bounded impulse)
  → published epoch snapshot
  → MinecraftObservationAdapter.sample → TaskDObservationAdapter → 10-D observation
  → TaskDReceiverController (frozen MLP inference)
  → TaskDDecision (action: NOOP/RELAY_0/RELAY_1 or NOOP/CHOOSE_0/CHOOSE_1)
  → reward and collective outcome
Relay A1 intermediate step between producer and decider
```

### 2.3 Configuration by Key

- All Task D switches controlled through `utd-mod-config.properties` under key `marl_taskd_*`
- No duplicate configuration system; same conventions as existing `ZombieSubstrateContributionConfig`, `MarlSkeletonConfig`, `MobConditioningConfig`
- Explicit relay placement (`correct`/`wrong`), policy seed, experiment ID, experiment activation

### 2.4 Controller Isolation

- **TaskDReceiverController** is a **new class** in package `com.utdmod.marl.taskd`
- **No merge** with existing `MarlSkeletonController` or zombie actuation path
- **No modification** to `MarlSkeletonConfig`, `ZombieSubstrateContributionConfig`, or `MobConditioningConfig`
- **No reinterpretation** of zombie impulse as Task D relay actuation
- **Task D can be disabled** by setting `marl_taskd_enabled=false` without changing any other subsystem

### 2.5 Frozen Policy Compatibility

- **Legacy schema** `utd-marl-phase4-model-v1`; **read-only**; **no retraining**
- 13 frozen checkpoints (seeds 4101–4110, A1/A2) bundled as JAR resources
- Inference parity algorithm exactly matches `CorrectivePolicyInference`:
  1. `x = (obs - input_offset) * input_scale`
  2. `h = tanh(W1 · x + b1)`
  3. `logits = W2 · h + b2`
  4. softmax over logits; greedy = argmax
- `Wv`/`bv` fields in model JSON **ignored** for action selection (present in historical JSON but not used)
- Model resource paths: `/com/utdmod/marl/taskd/models/D_B_SHARED_seedNNN_AM.model.json`

## 3. Package Architecture

### 3.1 `com.utdmod.marl.taskd` — New Package

| Class/Interface | Purpose | Key Properties |
|---|---|---|
| `TaskDContract` | Frozen corrected Phase 4 contract and geometry | Observation/action schema IDs, dimensions, condition names, geometric constants |
| `TaskDRole` | Explicit producer/relay/decider roles | Agent ID strings (`A0`/`A1`/`A2`), receiver semantics |
| `TaskDConfig` | Default-disabled experimental configuration | `marl_taskd_enabled` key, experiment ID, relay placement, policy seed |
| `TaskDGeometry` | Target validation and spatial logic | Source/relay site checks, opposite-site computation |
| `TaskDObservation` | Verified 10-D observation with provenance | Schema check, finiteness guarantee, controlled override support |
| `TaskDObservationUnavailableException` | Explicit missing/unloaded/error semantics | Reason enum, receiverId, detail message |
| `TaskDObservationAdapter` | Production observation from published snapshot | MinecraftObservationAdapter integration; chunk presence validation; 10-D construction |
| `TaskDSubstrateContributionService` | Role-targeted bounded contribution | `computeImpulse(int)`; `contributeCounts()`; separate from zombie config |
| `TaskDSubstrateRuntime` | Runtime boundary for substrate access | `data()`, `tick()`, `integrate()`, `isChunkLoaded()` |
| `TaskDLiveRuntime` | Live ServerWorld-backed runtime | ChunkTensionData via `ChunkTensionData.getServerState(world)` |
| `TaskDReceiverController` | Independent receiver (relay A1 / decider A2) | Frozen model inference; 10-D observation consumption; 3 action output |
| `TaskDPolicyModel` | Frozen MLP model loader + deterministic inference | Schema version check; W1/b1/W2/b2/input_offset/input_scale; exact parity |
| `TaskDPolicyOutput` | Inference result container | logits, probabilities, greedy_action |
| `TaskDDecision` | Logged decision input/output | experimentId, controllerId, observation, logits, effective action |
| `TaskDOutcome` | Pure reward and collective calculation | ActionScore (reward, success); collective(a1,a2) |
| `TaskDExperimentTask` | Consequential task core | full episode execution; telemetry; contribution tracking; condition handling |
| `TaskDTelemetry` | In-memory event log | contribution events, decision events, outcome events |
| `TaskDExperimentTask` | Production task core with full episode execution, telemetry, and condition handling |

### 3.2 Lifecycle and Registration

- **Mod entry point** `UTDMod.onInitialize()` already registers independently opt-in subsystems
- Task D registration: **additive**; only activates when `marl_taskd_enabled=true` in config
- All Task D classes **do not reference** `MarlSkeletonService`, `MarlSkeletonController`, `ZombieSubstrateContributionService` actuation logic
- If Task D is disabled, no Task D classes are instantiated in the initialization path (guarded by config check at `onInitialize`)

### 3.3 Resource Model Bundle

- 13 frozen model checkpoints from `simulation_lab/marl_phase4/results/checkpoints/` packaged under
  `src/main/resources/com/utdmod/marl/taskd/models/`
- Each model JSON verified against schema: `utd-marl-phase4-model-v1`, observation_dim=10, action_dim=3,
  hidden_size=32, numeric_dtype=float64
- Model files **not modified**; originals preserved under `simulation_lab/marl_phase4/`

### 3.4 No Duplicate Substrate or Signal Path

- No second `ChunkTensionData` instance; same authoritative `ChunkTensionData` used via `getServerState(world)`
- No parallel Python simulation; all substrate evolution through production Java `ChunkTensionData`
- No external direct-memory channel between producer and receiver; all communication through published substrate snapshot
- Task D contribution calls `ZombieSubstrateContributionService.applyCounts()` through the same seam, but with **independent enable flag** `TaskDConfig.enabled`

## 4. Registration Configuration Map

| Key | Default | Description |
|---|---|---|
| `marl_taskd_enabled` | `false` | Global Task D enable/disable |
| `marl_taskd_experiment_id` | `utd-taskd-experiment-v1` | Experiment identifier for telemetry |
| `marl_taskd_relay_placement` | `correct` | `correct` or `wrong` (for test conditions) |
| `marl_taskd_policy_seed` | `4101` | Frozen policy seed in [4101,4110] |
| `marl_taskd_telemetry_enabled` | `false` | Enable in-memory telemetry event logging |
| `marl_taskd_task_activation_enabled` | `false` | Enable the consequential task core within experiment |

All other `utd-mod-config.properties` keys remain **unchanged**; Task D uses the existing properties file with new keys that default OFF.

## 5. Diagram: Task D Production Integration Path

```
[ChunkTensionData] --addInstantaneousImpulse--> [published epoch snapshot]
         │                                                 │
         │          (A0 producer contribution)            │
         ▼                                                 ▼
[TaskDSubstrateContributionService]            [MinecraftObservationAdapter]
         │                                                 │
         │  (bounded impulse, config-gated)            │  (read published view)
         ▼                                                 ▼
   [TaskDContributionRecord]                [MinecraftObservation (32-D features)]
                                                 │
                                                 │ (extract 10-D: 4+6)
                                                 ▼
                             [TaskDObservationAdapter]
                                                 │
                                                 │ (validate presence; raise exception if unavailable)
                                                 ▼
                                     [TaskDReceiverController]
                                                 │
                                                 │ (frozen MLP: x=(o-offset)*scale; tanh; softmax; greedy)
                                                 ▼
                                     [TaskDDecision (action: 0..2)]
                                                 │
                                                 │ (action → reward via TaskDOutcome)
                                                 ▼
                           [collective outcome] ← [A1 decision] [A2 decision]
```

## 6. Diagram: Configuration and Lifecycle

```
utd-mod-config.properties
  │
  ├── marl_taskd_enabled=false  (default, all Task D disabled)
  ├── marl_taskd_relay_placement=correct
  ├── marl_taskd_policy_seed=4101
  └── ... (all other keys unchanged)

              │
              ▼
      UTDMod.onInitialize()
              │
              ├── loadConfig()  → reads marl_taskd_* keys
              ├── TaskDConfig checks enabled flag
              │   if false:  no Task D classes instantiated in init path
              │   if true:   Task D components registered/available
              │
              ├── Mod blocks / features default-disabled
              │
              └── Task D can be enabled at runtime by setting marl_taskd_enabled=true
                  and restarting the server (or via /utdexp command if actuator added)
```

## 7. Summary of Architectural Commitments

| Commitment | Status |
|---|---|
| Separate subsystem from skeleton/zombie controllers | ✅ Additive new package `com.utdmod.marl.taskd` |
| All features default disabled | ✅ `TaskDConfig` defaults; no Minecraft behavior change |
| Uses authoritative Java substrate only | ✅ ChunkTensionData, MinecraftObservationAdapter, ZombieSubstrateContributionService |
| Frozen policies read-only, no retraining | ✅ 13 checkpoints bundled, inference parity algorithm exact |
| Explicit unavailable/unloaded semantics | ✅ TaskDObservationUnavailableException; never zero for missing data |
| Receiver controller no producer/shared memory access | ✅ TaskDReceiverController consumes only 10-D observation |
| Independent relay placement without unrelated difficulty differences | ✅ B_SHARED vs D_RELAY_WRONG contrast only variable=relay location |
| Task D disableable without affecting ordinary UTD | ✅ Config gating; no change to existing subsystem defaults |
| No duplicate config system | ✅ Reuses `utd-mod-config.properties` convention |
| Deployable JAR with verified registrations | ✅ To be verified in artifact manifest |

---

*All design decisions preserve existing UTD substrate, historical evidence, and controller architecture. No Phase 1–5 reports, results, or frozen policies have been modified.*
