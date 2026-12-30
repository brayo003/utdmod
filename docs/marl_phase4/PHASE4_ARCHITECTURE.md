# Phase 4 Architecture

**Implementation version:** `utd-marl-phase4-v1`  
**Scope:** Headless Java-authoritative multi-agent UTD substrate experiment infrastructure for
Tasks A–E, plus reproducible training/evaluation/analysis tooling. No Minecraft client or
server is launched. No production UTD, Phase 1/2, or Phase 3 artifact was modified.

**Evidence labels used in this report**
- **Implemented:** code/config exists and compiles.
- **Tested:** exercised by automated tests.
- **Headless-validated:** verified only in the headless Java harness, not in live Minecraft.
- **Empirically supported:** meets pre-registered thresholds in executed experiments.
- **Not established:** evidence insufficient or does not meet pre-registered criteria.
- **Blocked:** cannot proceed without a production-semantics decision.
- **Requires live Minecraft validation:** true gameplay / server-world verification not performed.

## 1. System boundary and authority

| Component | Language / location | Authority | Role |
|---|---|---|---|
| Substrate state, integration, publication | Java production `ChunkTensionData`, `SubstrateState`, `FieldDerivative` | **Authoritative** | Evolves all substrate state via `integrateAllSubstrateStates`, publishes epoch snapshots |
| Contribution pathway | Java production `ZombieSubstrateContributionService.applyCounts` + `ZombieSubstrateContributionConfig` | **Authoritative** | Bounded impulses injected through `ChunkTensionData.addInstantaneousImpulse` |
| Production observation adapter | Java production `MinecraftObservationAdapter.sample` | **Authoritative** | Samples published view into 5 blocks × 6 features; Phase 4 compacts selected fields |
| Phase 4 headless harness | Java test source `Phase4SubstrateHarness` | Wrapper only | Constructor-bypassed fake `ServerWorld` + real production classes; test-scoped contribution config restored/isolated |
| Phase 4 task mechanics | Java test source `Phase4TaskEnvironment` | Authoritative task env | Deterministic synthetic task initial conditions, rewards, controls, telemetry; delegates every dynamic field step to the harness |
| Java↔Python bridge | Java `Phase4BridgeCli` + Python `phase4_core.JavaBridge` | Transport | Persistent JSON-lines over stdin/stdout (UTF-8); explicit versioned contract checks |
| Policy training/inference | Python/NumPy `train_phase4.py`, `phase4_core.py`; Java parity inferencer `Phase4PolicyInference` | Optimizer/consumer only | PPO optimization and inference only; **Python never evolves a UTD substrate** |
| Evaluation/analysis | Python `eval_phase4.py`, `analyze_phase4.py` | Consumer | Held-out evaluation, controls, paired statistics, probes |

**Implemented / Tested:** the Java bridge is exercised by `Phase4CausalPathwayTest` and
`simulation_lab/marl_phase4/tests/test_phase4.py`. **Headless-validated:** yes, only headless.
**Requires live Minecraft validation:** any claim about live mob/server behavior.

## 2. Real production causal path

The experiment path is exactly:

1. Task-designated producer (scripted A0 or active policy) selects/incurs a producer outcome.
2. `Phase4TaskEnvironment` calls `Phase4SubstrateHarness.applyContribution`, which invokes the
   real production seam `ZombieSubstrateContributionService.applyCounts(data, Map.of(pos, count), tick)`.
   The service calls `ChunkTensionData.addInstantaneousImpulse(pos, boundedAmount)`.
3. `Phase4SubstrateHarness.integrateStep` calls real
   `ChunkTensionData.integrateAllSubstrateStates(world, candidates)` (canonical 5-tick step) which
   integrates via production `SubstrateState.integrateCopy` / `FieldDerivative.computeUnified`
   and publishes epoch snapshots.
4. `Phase4SubstrateHarness.sampleCompactSubstrate` calls real
   `MinecraftObservationAdapter.sample(data, chunkX, chunkZ, entityX, entityZ, tick)` and
   compacts the returned 32-D production observation to the Phase 4 6-D substrate slice.
5. The independent receiver/policy observes only the versioned ordinary + compact substrate
   observation; it never receives hidden bits, private producer state, ground truth, or direct
   messages.

The harness does **not** reimplement UTD equations, coefficients, integration order, or
substrate semantics. Production defaults are untouched: the harness sets test-scoped
`ZombieSubstrateContributionConfig.perZombie=0.02`, `maxZombiesPerChunk=16`,
`maxImpulsePerChunk=0.32`, `cooldownTicks=0` per call and restores saved globals at CLI
shutdown; each `applyContribution` resets service cooldown state before use. `UTDConfig.modalEnabled`
is set false within the harness bootstrap and restored. This scoped configuration is a documented
Phase 4 test-harness choice; it does not change production defaults or equations.

## 3. Java↔Python interface contract

- **Transport:** persistent child process, one JSON object per line on stdin/stdout, UTF-8,
  fail-closed error responses; stderr reserved for JVM diagnostics.
- **Lifecycle:** start JVM with test runtime classpath from `build/phase4-classpath.txt`
  (produced by Gradle task `writePhase4Classpath`) → `hello` handshake validates
  `implementation_version`, observation schema ID, action schema ID → `reset_batch` /
  `step_batch` / `infer` calls → `shutdown`; Python `close()` waits/kills process; JVM `finally`
  clears environments and restores globals.
- **Serialization:** Gson JSON for Java; Python stdlib `json`. Non-finite features, wrong
  schema IDs, wrong dimensions, wrong action names, and malformed batches are rejected at the
  bridge/Python validation boundary.
- **Commands:**
  - `hello` → contracts descriptor, transport, authoritative substrate description.
  - `reset_batch {task, condition, seeds[], overrides?}` → batch of reset results.
  - `step_batch {actions[]}` → one step for each active batch env; action `-1`/out-of-range is
    recorded as invalid/blocked, mapped to safe action 0, and never crashes the bridge.
  - `infer {model, obs}` → Java deterministic MLP logits/probabilities/greedy action.
  - `shutdown`.
- **Reproducibility:** deterministic task generation via Java `Random(seed * LCG + offset)`;
  deterministic Java integration/publication; deterministic NumPy seeds; greedy evaluation;
  parity fixtures generated by `generate_phase4_fixtures.py` under
  `simulation_lab/marl_phase4/fixtures/`.

## 4. Headless world and isolation

`Phase4SubstrateHarness` constructs a constructor-bypassed `ServerWorld` subclass (same
headless pattern as the frozen Phase 2 bridge), a fresh `ChunkTensionData` per environment,
and a `PersistentStateManager` in a per-JVM temp directory. It overrides only `isChunkLoaded`,
`getPersistentStateManager`, `getRegistryKey`, and `getTime`. Each `Phase4TaskEnvironment`
owns an independent harness/data store; `reset_batch` clears previous environments; batch
calls match by index. This was tested for deterministic replay and cross-environment state
isolation.

**Limitations:** headless only; no real Minecraft scheduler, chunk loading, entities, mobs,
or network. Persistent-state NBT save/load across JVM restarts is not exercised by the Phase 4
experiments (the production persistence code is untouched and covered by existing tests).

## 5. Versioned contracts and file map

| Artifact | Path |
|---|---|
| Contracts, condition semantics, schemas | `src/test/java/com/utdmod/marl/phase4/Phase4Contracts.java` |
| Real-substrate harness | `src/test/java/com/utdmod/marl/phase4/Phase4SubstrateHarness.java` |
| Tasks A–E mechanics/controls/telemetry | `src/test/java/com/utdmod/marl/phase4/Phase4TaskEnvironment.java` |
| JSON-lines bridge | `src/test/java/com/utdmod/marl/phase4/Phase4BridgeCli.java` |
| Java MLP inference parity | `src/test/java/com/utdmod/marl/phase4/Phase4PolicyInference.java` |
| Java causal/pathway tests | `src/test/java/com/utdmod/marl/phase4/Phase4CausalPathwayTest.java` |
| Python contracts/bridge/model | `simulation_lab/marl_phase4/scripts/phase4_core.py` |
| Trainer | `simulation_lab/marl_phase4/scripts/train_phase4.py` |
| Evaluator | `simulation_lab/marl_phase4/scripts/eval_phase4.py` |
| Analyzer | `simulation_lab/marl_phase4/scripts/analyze_phase4.py` |
| Fixture generator / Python tests | `scripts/generate_phase4_fixtures.py`, `tests/test_phase4.py` |
| Frozen protocol | `simulation_lab/marl_phase4/configs/phase4_protocol_frozen.json` |
| Additive Gradle tasks | `writePhase4Classpath`, `phase4Bridge` in `build.gradle` |

## 6. Architectural preservation and boundary

- Production UTD equations, coefficients, integration order, and substrate semantics were not
  changed. Only Phase 4 test-source classes and additive Gradle tasks were created.
- Phase 1 resources, Phase 2 frozen policies/checkpoints/provenance/Stage 5E NPZ, and Phase 3
  documents were not modified.
- **Not established / requires decision if extending:** live Minecraft multi-agent realization
  of these tasks (real mob spawning, chunk loading, scheduler/publication timing, persistence
  across server restart) requires a separate live-integration design and validation. The
  headless substrate path is real production Java code, but the task/control mechanics and
  observations are synthetic Phase 4 headless constructs.
