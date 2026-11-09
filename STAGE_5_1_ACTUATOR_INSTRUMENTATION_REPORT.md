# STAGE 5.1 — UTD Actuator Telemetry Instrumentation

**Substrate-to-Actuator Causal Validation — implementation and verification report**

Scope: add the *minimum observational instrumentation* required to establish whether the UTD
five-field substrate state meaningfully conditions the diamond crystallisation actuator. No
substrate equation, coefficient, threshold, integration timestep, gameplay control, ore type,
Y-coordinate, cooldown, vein-size rule, or candidate-search behaviour was changed. Instrumentation
is observational: it records the decision, it does not participate in it.

Status of this report: **implementation complete, unit-verified; awaiting review before Stage 5.2.**
No Minecraft instance was launched and no gameplay experiment was run.

---

## 1. Original execution path (traced from current source)

The telescope from tick to actuator decision:

```
TensionServerTick.tickSubstrate()                        (server tick, ~every 5 ticks for integration)
  └─ ChunkTensionData.integrateAllSubstrateStates(sw, loadedSubstrateChunks)   [field integration]
  └─ InterpretationService.interpretWorld(sw, loadedSubstrateChunks)          [semantics + intent]
        └─ produces ChunkInterpretation { chunkPos, substrate, semantics, primaryIntent, modalSemantics }
  └─ RegionalWeatherCoordinator.applyWorldWeather(...)                        [weather, skipped by actuators]
  └─ for each loaded chunk:
        FieldActuatorRegistry.actuateAll(sw, interpretation)
          └─ for each actuator (skips "weather"):
                actuator.actuate(world, interpretation)
                  └─ ResourceRegenerationActuator.actuate(world, interpretation)
```

Inside `ResourceRegenerationActuator.actuate()` (current source):

1. Guard: `world/interpretation/semantics/substrate` non-null and chunk loaded → else
   `THRESHOLD_NOT_MET` (no telemetry record; the actuator was never really evaluated).
2. Cooldown-map cleanup (opportunistic, every `ORE_COOLDOWN_CLEANUP_TICKS = 1200`).
3. Read the exact decision inputs: `depth = substrate.getFieldDepth()`,
   `memory = substrate.getMemory()`, `activation = substrate.getActivation()`,
   `capacity = substrate.getCapacity()`, `intent = interpretation.primaryIntent.type`.
4. **Eligibility**: `eligible = (intent == CONTINUE_MINING) || miningPotential > ORE_DEPOSIT_THRESHOLD`,
   where `miningPotential = depth*0.35 + memory*0.40 + activation*0.25` and
   `ORE_DEPOSIT_THRESHOLD = 0.05`.
5. If eligible → `regenerateOres(...)`:
   a. **Cooldown clearance**: `canDepositOre(key, now)` with `key = "dimension:x,z"`,
      `ORE_DEPOSIT_COOLDOWN_TICKS = 600`. If blocked → `NO_CHANGE` (gate met but rate-limited).
   b. **Placement attempt**: iterate `ORE_SEARCH_OFFSETS` (20 bounded chunk-local offsets) at
      `computeOreTargetY(...) = 60`, select ore `Blocks.DIAMOND_ORE`, target vein
      `oreVeinSize(potential) = clamp(1 + floor((potential-0.05)/0.05), 1, 4)`.
   c. For each candidate whose current block is `STONE`/`DEEPSLATE`, call
      `world.setBlockState(pos, ore)`; count only accepted changes.
   d. If `placed > 0` → record deposit, log, notify, `CHANGED`; else → `NO_TARGET`.

The decision path is unchanged by Stage 5.1; the only additions are (a) a pre-extracted,
bit-identical gate helper, (b) a telemetry-carrier object filled *during* the existing path, and
(c) one record emitted *after* the path completes.

---

## 2. Files changed and why

Only four files were touched. All changes are additive/observational.

| File | Change | Why |
|---|---|---|
| `src/main/java/com/utdmod/replay/SemanticTelemetrySchema.java` | Added constant `EVENT_ACTUATOR_EVALUATION = "semantic_actuator_evaluation"` | Gives the new record a clearly identifiable, additive event type; existing event types unchanged. |
| `src/main/java/com/utdmod/replay/SemanticTelemetry.java` | Added `currentSessionId()` (read-only) and `recordActuatorEvaluation(Map)` (guarded sink) | Lets the actuator stamp records with the authoritative live session id and route them through the *durable* semantic writer — not the defective `ExperimentLogger` writer. |
| `src/main/java/com/utdmod/field/ResourceRegenerationActuator.java` | Added `OreGateResult`, `OrePlacementTrace`, `evaluateOreGate(...)`, `buildActuatorEvaluationRecord(...)`, `deriveOutcomeStage(...)`, plus helpers `cooldownRemainingTicks(...)`, `clearOreCooldowns()`; `regenerateOres(...)` accepts a nullable `OrePlacementTrace`; one guarded emission after the decision path | Captures the exact inputs/decision/stages of one evaluation without modifying any decision. The gate arithmetic is extracted verbatim from the inline expression. |
| `src/test/java/com/utdmod/field/ActuatorEvaluationTelemetryTest.java` | **New** — 12 focused tests | Verifies the 10 required behaviours plus sink wiring and id uniqueness. |

Notes on scoping:

- `regenerateCrops(...)` and `regenerateSurfaceRecovery(...)` are untouched and are **not**
  separately traced (see Known limitations §9).
- The `[CAUSAL-CHAIN]` / `[UTD ORE DEPOSIT]` `LOGGER.info` lines are **pre-existing** (they are
  consumed by the INNA forensic scripts) and were deliberately not modified.

---

## 3. Telemetry architecture

- **Event type**: `semantic_actuator_evaluation` (one JSON object per line, appended to the same
  durable JSONL as the other semantic events).
- **Sink**: `SemanticTelemetry.recordActuatorEvaluation(Map)` → `record(...)` → bounded in-memory
  `ArrayDeque` (`MAX_RECORDS = 50_000`) and, when `UTDConfig.semanticTelemetryPersist` is true,
  the durable writer.
- **Correct writer**: the record goes through the *semantic* writer, **not** `ExperimentLogger`.
  The INNA investigation established that `ExperimentLogger` has a writer-lifecycle defect; the
  semantic writer is the one that survived and retained the INNA time series.
- **Failure isolation**: `recordActuatorEvaluation` is a no-op when `record == null` or telemetry
  is disabled; all persist I/O failures are swallowed and counted in
  `SemanticTelemetry.persistIoFailures()`. No exception can propagate into `actuate()`.
- **Gating**: the record is built and emitted only when `SemanticTelemetry.isEnabled()`; the
  `OrePlacementTrace` object is allocated only in that case, so the disabled path performs no
  allocation, no string construction and no writes.
- **No per-tick chatter beyond evaluations**: exactly one record per actuator evaluation. Nothing
  new is logged when neither eligibility nor placement is evaluated.

---

## 4. Exact telemetry schema

Machine-readable schema: [`STAGE_5_1_TELEMETRY_SCHEMA.json`](STAGE_5_1_TELEMETRY_SCHEMA.json)
(JSON Schema draft-07). Field summary:

**Identity / provenance (A)**
`event`, `schema_version`, `session_id`, `actuator_id`, `evaluation_id`, `evaluation_seq`, `tick`,
`dimension`, `chunk_x`, `chunk_z`.

`evaluation_id` = `"{dimension}:{chunk_x},{chunk_z}@{tick}#{evaluation_seq}"` — the stable
correlation key; also reused as `placement.attempt_id`.

**Substrate state consumed (B)**
`substrate.{activation, memory, field_depth, baseline, structural_resistance, transport, capacity}`
— read directly from `interpretation.substrate`, not reconstructed.

**Actuator calculation (C)**
`mining_potential`, `mining_potential_contributions.{depth, memory, activation}`,
`eligibility_threshold`, `intent`, `continue_mining_bypass`, `substrate_potential_pass`, `eligible`.

**Cooldown (D)**
`cooldown.{evaluated, blocked, remaining_ticks, proceeds_to_placement}`.

**Placement (E)**
`placement.{attempted, attempt_id, target_block_type, target_position, target_valid,
world_accepted, result, failure_reason, blocks_placed, target_vein_size, final_vein_size}`.

**Five distinct stages** are preserved and never collapsed into one boolean:
`outcome_stage ∈ { ELIGIBILITY_DENIED, ELIGIBILITY_GRANTED, COOLDOWN_BLOCKED,
NO_VALID_CANDIDATE, PLACEMENT_FAILED, PLACEMENT_SUCCEEDED }`.

| stage | meaning |
|---|---|
| Evaluation | a record exists (this is the evaluation itself) |
| Eligibility | `eligible` (and `outcome_stage = ELIGIBILITY_DENIED` when false) |
| Cooldown clearance | `cooldown.evaluated` / `cooldown.blocked` / `cooldown.remaining_ticks` |
| Placement attempt | `placement.attempted` (+ `proceeds_to_placement`) |
| Successful placement | `placement.world_accepted` + `blocks_placed > 0` |

---

## 5. Example records

Values below are representative production-shaped records (same key order and value shapes the
builder emits; `session_id` is illustrative).

### 5.1 Evaluation that is denied by the eligibility gate

```json
{"event":"semantic_actuator_evaluation","schema_version":1,"session_id":"2026-11-09T15-31-04","actuator_id":"resource_regeneration","evaluation_id":"minecraft:overworld:-14,-22@1200#17","evaluation_seq":17,"tick":1200,"dimension":"minecraft:overworld","chunk_x":-14,"chunk_z":-22,"substrate":{"activation":0.0,"memory":0.0,"field_depth":0.0,"baseline":0.0,"structural_resistance":0.0,"transport":0.0,"capacity":0.0},"mining_potential":0.0,"mining_potential_contributions":{"depth":0.0,"memory":0.0,"activation":0.0},"eligibility_threshold":0.05,"intent":"WANDER","continue_mining_bypass":false,"substrate_potential_pass":false,"eligible":false,"outcome_stage":"ELIGIBILITY_DENIED","cooldown":{"evaluated":false,"blocked":false,"remaining_ticks":-1,"proceeds_to_placement":false},"placement":{"attempted":false,"attempt_id":null,"target_block_type":null,"target_position":null,"target_valid":false,"world_accepted":false,"result":"NOT_ATTEMPTED","failure_reason":"eligibility_denied","blocks_placed":0,"target_vein_size":0,"final_vein_size":0}}
```

Gate denied vs. cooldown are unambiguous here: `eligible=false` and
`cooldown.evaluated=false` (the cooldown was never consulted).

### 5.2 Successful placement trace (substrate-conditioned, multi-block vein)

```json
{"event":"semantic_actuator_evaluation","schema_version":1,"session_id":"2026-11-09T15-31-04","actuator_id":"resource_regeneration","evaluation_id":"minecraft:overworld:0,-1@3140#512","evaluation_seq":512,"tick":3140,"dimension":"minecraft:overworld","chunk_x":0,"chunk_z":-1,"substrate":{"activation":0.10,"memory":0.30,"field_depth":0.20,"baseline":0.04,"structural_resistance":0.02,"transport":0.01,"capacity":0.15},"mining_potential":0.215,"mining_potential_contributions":{"depth":0.07,"memory":0.12,"activation":0.025},"eligibility_threshold":0.05,"intent":"WANDER","continue_mining_bypass":false,"substrate_potential_pass":true,"eligible":true,"outcome_stage":"PLACEMENT_SUCCEEDED","cooldown":{"evaluated":true,"blocked":false,"remaining_ticks":0,"proceeds_to_placement":true},"placement":{"attempted":true,"attempt_id":"minecraft:overworld:0,-1@3140#512","target_block_type":"block.minecraft.diamond_ore","target_position":"8,60,8","target_valid":true,"world_accepted":true,"result":"SUCCESS","failure_reason":null,"blocks_placed":4,"target_vein_size":4,"final_vein_size":4}}
```

`attempt_id == evaluation_id` links the placement to its originating evaluation; a 4-block vein is
one evaluation with `blocks_placed = 4` (no duplicate evaluation records).

### 5.3 Blocked trace (intent bypass granted, then cooldown-active)

```json
{"event":"semantic_actuator_evaluation","schema_version":1,"session_id":"2026-11-09T15-31-04","actuator_id":"resource_regeneration","evaluation_id":"minecraft:overworld:0,-1@3150#513","evaluation_seq":513,"tick":3150,"dimension":"minecraft:overworld","chunk_x":0,"chunk_z":-1,"substrate":{"activation":0.05,"memory":0.02,"field_depth":0.01,"baseline":0.0,"structural_resistance":0.0,"transport":0.0,"capacity":0.0},"mining_potential":0.024,"mining_potential_contributions":{"depth":0.0035,"memory":0.008,"activation":0.0125},"eligibility_threshold":0.05,"intent":"CONTINUE_MINING","continue_mining_bypass":true,"substrate_potential_pass":false,"eligible":true,"outcome_stage":"COOLDOWN_BLOCKED","cooldown":{"evaluated":true,"blocked":true,"remaining_ticks":590,"proceeds_to_placement":false},"placement":{"attempted":false,"attempt_id":null,"target_block_type":null,"target_position":null,"target_valid":false,"world_accepted":false,"result":"BLOCKED_COOLDOWN","failure_reason":"cooldown_active","blocks_placed":0,"target_vein_size":0,"final_vein_size":0}}
```

This is the exact distinction INNA could not previously make: the evaluation was **eligible via the
`CONTINUE_MINING` bypass** (`continue_mining_bypass=true`, `substrate_potential_pass=false`) yet did
**not** reach placement because the chunk's cooldown was active.

### 5.4 Failed placement (candidate host found but write not accepted)

```json
"...","outcome_stage":"PLACEMENT_FAILED","cooldown":{"evaluated":true,"blocked":false,"remaining_ticks":0,"proceeds_to_placement":true},"placement":{"attempted":true,"attempt_id":"minecraft:overworld:2,2@7#44","target_block_type":"block.minecraft.diamond_ore","target_position":"40,60,40","target_valid":true,"world_accepted":false,"result":"PLACEMENT_NOT_ACCEPTED","failure_reason":"placement_not_accepted","blocks_placed":0,"target_vein_size":2,"final_vein_size":0}}
```

---

## 6. Session lifecycle verification

- **Open**: `ensurePersistWriter()` opens the durable writer lazily on the first persisted record
  when `semanticTelemetryPersist` is true, assigning `session_id` from a wall-clock timestamp and
  writing a header then the immutable provenance record.
- **Stamp**: `currentSessionId()` is read-only and returns the live id; the record builder stamps
  `session_id` from it, so a record can never carry another session's id.
- **Close**: `UTDMod` registers `ServerLifecycleEvents.SERVER_STOPPING → SemanticTelemetry.flushAndClosePersist()`,
  which flushes/closes the writer and resets `persistSessionId`, `persistPath`, `provenanceFrozen`.
  The next session therefore receives a fresh id.
- **Verified by test 7** (`sessionIdentifierRemainsCorrectAcrossConsecutiveSessions`): no session
  before the first write → first write opens session 1 → close clears the id → second write opens a
  *distinct* session 2 → records carry their own live id.

Additionally, the Stage 5.1 test now deletes the session directories it creates, so it cannot
collide with `SessionProvenanceTest` (the pre-existing flake where a same-second directory plus
`StandardOpenOption.APPEND` produced a duplicate provenance line). No gameplay code was changed to
achieve this.

---

## 7. Test results

Command: `./gradlew test --offline --console=plain` (Gradle 8.6, JDK 17).

```
534 tests completed, 1 failed
ResourceRegenerationActuatorTest > targetDepthIsBoundedAndMonotonic() FAILED
    org.opentest4j.AssertionFailedError at ResourceRegenerationActuatorTest.java:97  (expected: <-32> but was: <60>)
```

| suite | tests | failures | notes |
|---|---|---|---|
| `ActuatorEvaluationTelemetryTest` (new) | 12 | 0 | all Stage 5.1 behaviours |
| `SessionProvenanceTest` | 15 | 0 | one provenance record per session |
| `SemanticTelemetryBufferTest` | 9 | 0 | durable reopen not corrupted |
| `ResourceRegenerationActuatorTest` | 11 | 1 | **pre-existing** (see below) |
| **full suite** | **534** | **1** | only the pre-existing failure |

The single failure is **not** caused by Stage 5.1 and is **already documented** in
`CRYSTALLIZATION_VALIDATION_REPAIR.md` §163: it asserts the legacy dynamic depth mapping
(`-32 + …`), while `computeOreTargetY()` intentionally returns the fixed experimental Y=60 control.
Resolving it would require either changing the Y=60 experimental coordinate (forbidden by this
task) or editing a stale test (out of scope for an instrumentation task), so it was left untouched.

### Required-test mapping

| # | Required behaviour | Test |
|---|---|---|
| 1 | `CONTINUE_MINING` bypass recorded | `continueMiningBypassIsRecorded` |
| 2 | mining-potential value + threshold recorded | `miningPotentialValueAndThresholdAreRecorded` |
| 3 | eligibility denial distinguishable from cooldown block | `eligibilityDenialIsDistinguishableFromCooldownBlock` (+ `cooldownRemainingReflectsTheWindow`) |
| 4 | placement attempt distinguishable from success | `placementAttemptIsDistinguishableFromSuccessfulPlacement` |
| 5 | failed placement records its failure | `failedPlacementRecordsItsFailure` |
| 6 | multi-block vein keeps evaluation identity + count | `multiBlockVeinPreservesEvaluationIdentityAndPlacedCount` |
| 7 | session ids correct across consecutive sessions | `sessionIdentifierRemainsCorrectAcrossConsecutiveSessions` |
| 8 | telemetry write failure does not change decisions | `telemetryFailurePathDoesNotAlterActuatorDecision` |
| 9 | disabling telemetry does not change behaviour | `disablingTelemetryDoesNotChangeGateBehaviour` |
| 10 | records buffered with the actuator event type | `evaluationRecordIsBufferedWithActuatorEventType` (+ `evaluationIdsAreUniqueAcrossManyEvaluations`) |

---

## 8. Behavioural invariance assessment

Verdict: **invariant.** The instrumentation does not change the decision being observed.

- **Mining-potential calculation**: unchanged. `evaluateOreGate` reproduces the inline expression
  with the same operand order (`depth*0.35 + memory*0.40 + activation*0.25`).
- **Eligibility decisions**: unchanged (`continueMiningBypass || substratePotentialPass`).
- **Intent bypass behaviour**: unchanged (`intent == IntentType.CONTINUE_MINING`).
- **Cooldown decisions**: unchanged. The existing `canDepositOre` check runs first; the trace only
  records its outcome.
- **Candidate selection / placement coordinates**: unchanged. `ORE_SEARCH_OFFSETS`, bias,
  `computeOreTargetY() = 60` and `world.setBlockState` order are byte-for-byte the same.
- **Ore type / vein-size / cooldown**: unchanged (`DIAMOND_ORE`, `oreVeinSize`, `600` ticks).
- **Telemetry-disabled path**: no `OrePlacementTrace` allocation, no record build, no writes — the
  only branch order added is a boolean check that cannot alter any decision.
- **Failure isolation**: the sink cannot throw; persist errors are counted, never propagated.

Decision path before vs. after: the expected difference is additional observational records only.

---

## 9. Known limitations

1. **Block-write path is not unit-tested.** The actual `world.setBlockState` acceptance can only be
   exercised with a live `ServerWorld`; unit tests cover the world-free gate/record surface, and the
   placement fields are covered through the trace carrier. Live validation remains Stage 5.2 work.
2. **Only the ore-crystallisation path is instrumented.** `regenerateCrops` and
   `regenerateSurfaceRecovery` share the actuator evaluation but are not broken out; the record does
   not capture their sub-outcomes.
3. **No separate "evaluation" record when the actuator guard returns early** (null interpretation /
   chunk unloaded). Those are not evaluations of the ore gate and are intentionally not logged.
4. **`session_id` directory naming is second-resolution wall-clock** with `StandardOpenOption.APPEND`.
   Two world sessions opening within the same second would share a directory. Practical sessions last
   minutes, so this is not a live risk; it is the pre-existing flake class the new test now isolates.
5. **Pre-existing unconditional `[CAUSAL-CHAIN]` INFO logs** remain in the actuator. They are not part
   of Stage 5.1 and run regardless of telemetry; they were left unchanged to avoid unrelated edits.
6. **One pre-existing unit-test failure** (`targetDepthIsBoundedAndMonotonic`) remains, caused by the
   intentional Y=60 experimental override, not by this task (§7).
7. **Reader-side tooling for the new event is out of scope.** The record is designed to be parsed
   independently (flat JSONL, stable `evaluation_id`), but no comparison against a conventional
   mining-event counter has been built here.

---

## 10. Scientific framing (unchanged)

This instrumentation exists to let a later experiment answer: *does UTD's richer substrate state
produce measurable actuator behaviour that cannot be adequately explained by mining-event count and
recency alone?* Stage 5.1 supplies the missing per-evaluation readout (`mining_potential`,
contributions, `intent`, bypass/potential flags, cooldown, and the five outcome stages). It makes no
claim about UTD superiority.

**Not done (by instruction):** no Minecraft launch, no gameplay experiment, no substrate/coefficient
or threshold change. Awaiting review before authorising Stage 5.2 or the next INNA session.
