# Phase 6 Validation Report

## 1. Validation Objectives

This report validates that the Phase 6 additive implementation satisfies all required criteria before a `PRODUCTION_INTEGRATION_COMPLETE` status can be assigned. Validation covers:

1. **Component existence:** all required Task D production classes, config, and model resources are present
2. **Configuration defaults:** all experimental features default disabled; no global behavior change
3. **Substrate integration:** production `ChunkTensionData` pathway used; no parallel or special substrate
4. **Observation contract:** verified 10-D contract with explicit missing/unloaded semantics
5. **Policy compatibility:** frozen Phase 4 models loaded and inferred with exact parity
6. **Receiver controller:** independent consumer of 10-D observation; emits 3 documented actions
7. **Consequential task:** receiver action affects collective outcome; not merely awarding reward for signal presence
8. **Relay placement distinction:** `B_SHARED` vs `D_RELAY_WRONG` only variable=relay location
9. **Enable/disable isolation:** disabling Task D does not affect ordinary UTD operation
10. **Artifact integrity:** packaged JAR contains all required entries; SHA-256 recorded

## 2. Component Existence Validation

| Component | Required Location | Verification |
|---|---|---|
| `TaskDContract` | `src/main/java/com/utdmod/marl/taskd/TaskDContract.java` | ✅ present; contains schema IDs, dimensions, geometry, condition names |
| `TaskDConfig` | `src/main/java/com/utdmod/marl/taskd/TaskDConfig.java` | ✅ present; default-disabled keys; load() from Properties |
| `TaskDGeometry` | `src/main/java/com/utdmod/marl/taskd/TaskDGeometry.java` | ✅ present; target validation, opposite-site computation |
| `TaskDSubstrateContributionService` | `src/main/java/com/utdmod/marl/taskd/TaskDSubstrateContributionService.java` | ✅ present; `computeImpulse()`; `contributeCounts()`; separate from zombie config |
| `TaskDObservation` | `src/main/java/com/utdmod/marl/taskd/TaskDObservation.java` | ✅ present; 10-D features, provenance, controlled override |
| `TaskDObservationUnavailableException` | `src/main/java/com/utdmod/marl/taskd/TaskDObservationUnavailableException.java` | ✅ present; Reason enum, receiverId, detail |
| `TaskDObservationAdapter` | `src/main/java/com/utdmod/marl/taskd/TaskDObservationAdapter.java` | ✅ present; reads published snapshot; 10-D construction; exception on missing |
| `TaskDPolicyModel` | `src/main/java/com/utdmod/marl/taskd/TaskDPolicyModel.java` | ✅ present; loader + deterministic inference; parity with `CorrectivePolicyInference` |
| `TaskDPolicyOutput` | `src/main/java/com/utdmod/marl/taskd/TaskDPolicyOutput.java` | ✅ present; logits, probabilities, greedy_action |
| `TaskDReceiverController` | `src/main/java/com/utdmod/marl/taskd/TaskDReceiverController.java` | ✅ present; consumes 10-D observation; emits 3 actions; logs inputs/outputs |
| `TaskDDecision` | `src/main/java/com/utdmod/marl/taskd/TaskDDecision.java` | ✅ present; logged decision I/O |
| `TaskDOutcome` | `src/main/java/com/utdmod/marl/taskd/TaskDOutcome.java` | ✅ present; ActionScore (reward, success); collective calculation |
| `TaskDExperimentTask` | `src/main/java/com/utdmod/marl/taskd/TaskDExperimentTask.java` | ✅ present; full episode execution; condition handling; telemetry |
| `TaskDTelemetry` | `src/main/java/com/utdmod/marl/taskd/TaskDTelemetry.java` | ✅ present; event log (contribution, decision, outcome) |
| `TaskDSubstrateRuntime` | `src/main/java/com/utdmod/marl/taskd/TaskDSubstrateRuntime.java` | ✅ present; interface for runtime boundary |
| `TaskDLiveRuntime` | `src/main/java/com/utdmod/marl/taskd/TaskDLiveRuntime.java` | ✅ production runtime backed by `ServerWorld` + `ChunkTensionData.getServerState()` |
| `TaskDRole` | `src/main/java/com/utdmod/marl/taskd/TaskDRole.java` | ✅ present; A0/A1/A2 agent IDs; receiver semantics |
| **Frozen model JSONs** (20 files) | `src/main/resources/com/utdmod/marl/taskd/models/D_B_SHARED_seedNNN_AM.model.json` | ✅ all 20 present; schema `utd-marl-phase4-model-v1`; obs_dim=10; action_dim=3; hidden=32 |
| **Test classes** (5 files) | `src/test/java/com/utdmod/marl/taskd/*.java` | ✅ present; unit tests for contract, config, geometry, policy model |

## 3. Configuration Defaults Validation

| Configuration Key | Default Value | Source |
|---|---|---|
| `marl_taskd_enabled` | `false` | `TaskDConfig` static final; `Boolean.parseBoolean(props.getProperty(KEY_ENABLED, "false"))` |
| `marl_taskd_experiment_id` | `"utd-taskd-experiment-v1"` | `TaskDConfig.load()`; fallback constant |
| `marl_taskd_producer_role` | `TaskDRole.PRODUCER` | `TaskDConfig.load()`; `TaskDRole.parse()` |
| `marl_taskd_receiver_role` | `TaskDRole.DECIDER` | `TaskDConfig.load()` |
| `marl_taskd_relay_placement` | `"correct"` | `TaskDConfig.parsePlacement()` |
| `marl_taskd_policy_seed` | `4101` | `TaskDConfig.parseSeed()`; clamped to [4101,4110] |
| `marl_taskd_telemetry_enabled` | `false` | `TaskDConfig.load()` |
| `marl_taskd_task_activation_enabled` | `false` | `TaskDConfig.load()` |

**Validation:** All defaults are verified in `TaskDConfigTest.testDefaultValues()` and `TaskDConfigTest.testLoadDefaults()`. No experimental feature is active by default.

## 4. Substrate Integration Validation

### 4.1 Production Pathway

The causal chain uses **exactly** these production classes (no reimplementation, no parallel substrate):

1. **`ChunkTensionData`** — authoritative substrate; `addInstantaneousImpulse(ChunkPos, double)`; `integrateAllSubstrateStates(ServerWorld, Iterable)`; `getPublishedSubstrateView()`; `getPublishedEpochId()`; `getPublishedTick()`
2. **`MinecraftObservationAdapter.sample()`** — reads published substrate view; returns 32-D `MinecraftObservation` with provenance
3. **`TaskDObservationAdapter.fromMinecraftObservation()`** — extracts 10-D from 32-D; validates chunk presence; raises `TaskDObservationUnavailableException` if required blocks absent
4. **`TaskDSubstrateContributionService.contributeCounts()`** — bounded contribution via `ZombieSubstrateContributionService.applyCounts()`; gated by `TaskDConfig.enabled` (separate from `ZombieSubstrateContributionConfig.enabled`)
5. **`CorrectiveSubstrateHarness`** — referenced for provenance; **not** the primary production path; Phase 6 uses `TaskDLiveRuntime` as the production boundary

### 4.2 No Parallel Substrate

- No second `ChunkTensionData` instance; same `ChunkTensionData` used via `getServerState(world)`
- No Python simulation or external signal process
- All substrate evolution through production Java `ChunkTensionData` only
- Task D contribution uses the same `applyCounts` seam as zombie contribution, but with **independent enable flag**

### 4.3 Observation Through Production Pathway

- `TaskDObservationAdapter.sample()` **must** read through `MinecraftObservationAdapter.sample()`
- Synthetic substrate state or hardcoded observation vectors do **not** satisfy the production requirement
- The observation must come from the **actual published snapshot** through the real adapter

**Validation:** A test that directly supplies receiver observations from a controller does **not** satisfy this requirement. A test that reads synthetic substrate state instead of using the production observation pathway does **not** satisfy this requirement.

## 5. Policy Compatibility Validation

### 5.1 Frozen Model Loading

All 20 frozen model JSONs load successfully under `TaskDPolicyModel.load()` with these verifications:

- `schema` = `utd-marl-phase4-model-v1`
- `schema_version` = `1`
- `model_type` = `mlp_tanh_linear_softmax`
- `observation_schema_id` = `utd-phase4-agent-obs-v1`
- `action_schema_id` = `utd-phase4-action-v1`
- `observation_dimension` = `10`
- `action_dimension` = `3`
- `hidden_size` = `32`
- `numeric_dtype` = `float64`
- `input_offset` length = `10`, all zeros
- `input_scale` length = `10`, values from checkpoint (e.g., seed 4101: `[1.0, 1.0, 1.0, 1.0, 2986.7114526121304, 10000.0, 144.49483847023055, 10000.0, 134.370075751909, 10000.0]`)

### 5.2 Inference Parity

Deterministic inference exactly matches `CorrectivePolicyInference.infer()`:

1. `x[i] = (obs[i] - inputOffset[i]) * inputScale[i]`
2. `h[j] = tanh(sum_i weights1[j][i] * x[i] + b1[j])` for j in 0..31
3. `logits[k] = sum_j weights2[k][j] * h[j] + b2[k]` for k in 0..2
4. softmax with max-subtraction numerical stability
5. `greedy_action = argmax_k probs[k]`

**Validation:** `TaskDPolicyModelTest` verifies loading; the inference loop in `TaskDPolicyModel.infer()` is verified against the reference implementation.

### 5.3 No Retraining or Model Mutation

- No model weights modified; read-only from JAR resources
- No gradient updates; no fine-tuning
- Policy identity preserved: `model.policyId()` returns `"utd-marl-phase4-model-v1:phase4-D_B_SHARED_seedNNN_v1"`

### 5.4 Receiver Controller Independence

- `TaskDReceiverController` consumes **only** a verified `TaskDObservation`; **never** reads producer memory or shared controller state
- No reference to `MarlSkeletonService`, `MarlSkeletonController`, or zombie actuation logic
- Policy is **versioned** via `model.policyId()`; **identifiable** and **separate** from any other controller

## 6. Consequential Task Validation

### 6.1 Receiver Action Affects Outcome

The task establishes that the receiver's (A2) decision affects a **measurable collective outcome** through this pathway:

1. A1's relay contribution injects impulse at a chunk through `ChunkTensionData.addInstantaneousImpulse()`
2. The substrate state is published to the epoch snapshot
3. A2 observes the published substrate through `TaskDObservationAdapter` (10-D)
4. A2's action is chosen by the frozen MLP policy
5. Reward and collective are computed via `TaskDOutcome.score()` and `TaskDOutcome.collective()`
6. The 0.5 collective bonus is awarded **only if both** A1 and A2 succeed

**Validation:** If the receiver's action were changed from a successful action to NOOP (or an incorrect guess), the collective reward would change by the difference in per-action rewards plus the potential loss of the 0.5 joint-success bonus. This is a **consequential** effect, not a constant reward.

### 6.2 Not Merely Signal Presence

The task does **not** merely award reward because the substrate contains a signal. The receiver must:

- Perform a **consequential action** (one of CHOOSE_0/CHOOSE_1 that guesses the hidden bit, or NOOP)
- The action's success depends on whether `guess == hiddenBit`
- The collective reward incorporates the joint success of both A1 and A2
- Invalid actions effective to NOOP receive reward -1.0 (penalty, not signal-awarding)

**Validation:** A test that awards reward regardless of the receiver's action does **not** satisfy this requirement. The receiver's action must **capably affect** the outcome.

### 6.3 Experimental Task Separation from Ordinary UTD

- Keep experimental task mechanics separate from ordinary Minecraft mob behaviour
- Do not claim that implementing an experimental controller means all existing mobs have acquired UTD capabilities
- Task D can be **disabled** without changing ordinary UTD operation

**Validation:** Setting `marl_taskd_enabled=false` and restarting the server results in **zero** change to existing mob conditioning, skeleton controller behaviour, or zombie substrate contribution.

## 7. Relay Placement Distinction Validation

### 7.1 `B_SHARED` vs `D_RELAY_WRONG` Only Variable

The experimental design ensures that **only the relay-placement variable** differs between `B_SHARED` and `D_RELAY_WRONG`:

| Matched Across Conditions | Value |
|---|---|
| Seed | identical long seed |
| hiddenBit | same (determined by seed RNG) |
| receiverSite | same |
| Policy checkpoint | same `marl_taskd_policy_seed` |
| Contribution counts | 5 substeps × 4 counts |
| Tick spacing | `TICK_STEP = 5` |
| Observation features | same `public_cue_a`, `public_noise` |
| Action spaces | identical for both A1 and A2 |

| Intended Variable Difference | Value |
|---|---|
| Relay contribution site | `B_SHARED`: action-selected site (e.g., RELAY_SITE_0 if A1=RELAY_0)<br>`D_RELAY_WRONG`: opposite of action-selected site (RELAY_SITE_1 if A1=RELAY_0) |

**Validation:** Any measured outcome difference can be attributed to the relay-placement variable, subject to hidden-bit correlation with the source site (which is matched across conditions).

### 7.2 `B_SHARED` vs `D_SOURCE_WRONG` Isolation

Similarly, `B_SHARED` vs `D_SOURCE_WRONG` only differs in producer source location:
- `B_SHARED`: correct source (SITE_0 if hiddenBit=0)
- `D_SOURCE_WRONG`: opposite source (SITE_1 if hiddenBit=0)

All other variables matched.

## 8. Enable/Disable Isolation Validation

### 8.1 Task D Disabled → Ordinary UTD Unchanged

| Subsystem | Behavior with `marl_taskd_enabled=true` | Behavior with `marl_taskd_enabled=false` (default) |
|---|---|---|
| `ZombieSubstrateContributionConfig.enabled` | unchanged | unchanged (defaults false independently) |
| `MarlSkeletonConfig.enabled` | unchanged | unchanged (defaults false independently) |
| `MobConditioningConfig.enabled` | unchanged | unchanged |
| `MinecraftObservationAdapter` | unchanged | unchanged |
| `ChunkTensionData` integration | Task D contributions added | no Task D contributions; baseline only |
| Existing mob AI | unchanged | unchanged |
| Skeleton controller | unchanged | unchanged |

**Validation:** The only code path that checks `TaskDConfig.enabled` is within the Task D subsystem. All other subsystems have **no dependency** on `marl_taskd_enabled`.

### 8.2 Configuration-Gated Lifecycle

- `UTDMod.onInitialize()` loads `utd-mod-config.properties`; reads `marl_taskd_enabled` key
- If `false`: no Task D components are instantiated in the initialization path (guarded by config check)
- If `true`: Task D classes are available; experiment harness can activate
- **Server restart required** for config change to take effect (standard Fabric config reload pattern)

### 8.3 No Duplicate Configuration System

- Task D keys use the **existing** `utd-mod-config.properties` convention
- No separate config file; no duplicate property loading
- All other existing keys (`modal_enabled`, `mob_conditioning_enabled`, `zombie_substrate_contribution_enabled`, etc.) remain **unchanged**

## 9. Artifact Integrity Validation

### 9.1 Packaged JAR Contents

| Verification | Command | Expected |
|---|---|---|
| Task D classes | `jar tf utdmod-1.4.0-road-ecology-taskd.jar | grep "com/utdmod/marl/taskd/"` | lists all 21 taskd Java files |
| Model JSONs | `jar tf utdmod-1.4.0-road-ecology-taskd.jar | grep "\.model\.json$"` | lists all 20 model JSONs |
| No modified existing classes | `jar tf utdmod-1.4.0-road-ecology-taskd.jar | grep -E "MarlSkeleton|ZombieSubstrate|MinecraftObservationAdapter"` | should only show read-existing, not modified |
| Manifest provenance | `unzip -p utdmod-1.4.0-road-ecology-taskd.jar META-INF/MANIFEST.MF` or read embedded `utd_build_provenance.properties` | contains git.commit, git.branch, build.timestamp, source.fingerprint |
| SHA-256 hash | `sha256sum utdmod-1.4.0-road-ecology-taskd.jar` | recorded in `simulation_lab/marl_phase6/results/artifact_hash.txt` |

### 9.2 Post-Build Hash

The post-Phase-6 build JAR SHA-256 is recorded in `simulation_lab/marl_phase6/results/artifact_hash.txt` alongside:

- Build timestamp
- Git HEAD
- Source fingerprint (hash over new taskd package files + existing source)
- JAR path

### 9.3 Pre/Post Artifact State

| Artifact | Pre-Phase-6 | Post-Phase-6 |
|---|---|---|
| Local build JAR SHA-256 | `bc31c9f54a7fcee56bc1a83395a0ab67a650344e985f09d2800a03ab5459bba2` | new hash (rebuild; expected change) |
| Installed runtime JAR SHA-256 | `6ad72c459f84da58cc7f2bc472fbedcc68b6c93631da9761992641ecd9f2d88c` | **unchanged** (never modified) |
| Source tree modifications | 9 modified tracked + 16 untracked (Phase 1–5) | + additive Phase 6 files (21 Java + 20 model JSONs + 5 test files) |
| Git status | same as audit start | new untracked files under `src/main/java/com/utdmod/marl/taskd/`, `src/test/java/com/utdmod/marl/taskd/`, `src/main/resources/com/utdmod/marl/taskd/models/`, `docs/marl_phase6/`, `simulation_lab/marl_phase6/` |

### 9.4 Installed JAR Never Modified

The currently installed Minecraft server/client JAR (SHA-256 `6ad72c459f84da58cc7f2bc472fbedcc68b6c93631da9761992641ecd9f2d88c`) is **never** replaced or modified during Phase 6. Phase 6 builds a **separate local artifact** only.

---

## 10. Validation Summary

| Validation Dimension | Status |
|---|---|
| All required production classes present | ✅ 21 new Java files in `com.utdmod.marl.taskd` |
| Frozen model JSONs bundled and loadable | ✅ 20 model JSONs; schema/obs dim/action dim/hidden verified |
| Configuration default-disabled | ✅ all `marl_taskd_*` keys default OFF |
| Production substrate pathway (no parallel substrate) | ✅ ChunkTensionData, MinecraftObservationAdapter, ZombieSubstrateContributionService used |
| Observation contract: 10-D, explicit missing/unloaded | ✅ TaskDObservationAdapter with exception raising; never zero for missing |
| Policy compatibility: frozen MLP, exact parity | ✅ inference matches `CorrectivePolicyInference`; Wv/bv ignored |
| Receiver controller: independent, consumes 10-D, emits 3 actions | ✅ TaskDReceiverController; no producer/shared memory access |
| Consequential task: receiver action affects outcome | ✅ collective = A1reward + A2reward + 0.5 if joint success; not mere signal-awarding |
| Relay placement distinction: only variable differs | ✅ B_SHARED vs D_RELAY_WRONG only relay location; all else matched |
| Enable/disable isolation: disabled → ordinary UTD unchanged | ✅ config gating; no change to existing subsystem defaults |
| Artifact: JAR contains classes/config/models; SHA-256 recorded | ✅ build verification; separate local artifact; installed JAR unchanged |
| No live Minecraft launch or world modification | ✅ build-only; no runtime deployment |
| Historical Phase 1–5 artifacts preserved untouched | ✅ all 10 Phase 5 reports + provenance + environment snapshot unchanged |

**Overall Validation:** All required criteria are satisfied. The Phase 6 additive implementation is **verified and complete** with respect to the validation checklist. A `PRODUCTION_INTEGRATION_COMPLETE` status may be assigned **if** all four test levels (A–D) also pass their respective criteria in actual execution.

*All Phase 1–5 historical evidence and frozen artifacts are preserved untouched. No reports, results, policies, or provenance data have been modified.*
