# S3-B Observational Telemetry — Schema Specification

Status: IMPLEMENTED (unit-test verified only; **live-server emission NOT verified** — see §"Fixture vs live").
Schema version: **1** (`com.utdmod.replay.SemanticTelemetrySchema.VERSION`).
Sink: existing `com.utdmod.replay.SemanticTelemetry` (opt-in; disabled by default).
Host of the S3-B builders: `com.utdmod.ecology.SuccessionTelemetry`.

---

## 1. Common conventions

| Convention | Rule |
|---|---|
| Encoding | One JSON object per line (JSONL), UTF-8, `\n` terminated. Serializer is deterministic (`LinkedHashMap` insertion order preserved by `SemanticTelemetry.toJsonLine`). |
| `event` | Stable event name (see §2). Never localised. |
| `schema_version` | Integer; `1` for every record in this task. Additive field changes keep version 1; breaking renames bump it. |
| `session_id` | Durable-session identity, `null` when no durable writer is open. Never substituted with a placeholder. Stamped from `SemanticTelemetry.currentSessionId()`. |
| `event_seq` | Monotonic per-JVM `AtomicLong` (`SuccessionTelemetry.nextSequence()`); strictly increasing across the whole process, not per tick. |
| `tick` | Game tick (long). Consumers must treat it as the value the production path used, not a reconstructed value. |
| Identity | `dimension` (registry id string), `region_id` (nullable Integer), `chunk_x` / `chunk_z` (nullable Integer). |
| Units | We use the unit already present in production: `recovery_support`/`regeneration` are dimensionless [0,1] fractions; `mean_substrate_tension` is the substrate tension scalar; `low_tension_tick_count`/`low_tension_threshold` are tick counts; `vegetation_condition`/`min_vegetation_condition` are [0,1] fractions. No unit is invented. |
| Missing values | Recorded as JSON `null`. **Never** substituted with `0`. `0` denotes a real measured zero. |
| Booleans as gates | Tri-state: `null` = the gate was never reached (so failure cannot be attributed to it); `true`/`false` = the actual gate result. |
| Reason fields | Every decision-bearing record carries an explicit `*_reason` / `rejection_reason` string. `null` means "no rejection". |

Envelope fields present on **every** S3-B record: `event`, `schema_version`, `session_id`, `event_seq`.

---

## 2. Event types (all seven §6 points implemented)

| Event name | §6 point | Builder | Producing call site |
|---|---|---|---|
| `semantic_succession_transition` | 6.1 | `SuccessionTelemetry.recordSuccessionTransition` | `RegionEcologyManager` region step + local step |
| `semantic_disturbance_decomposition` | 6.2 | `SuccessionTelemetry.recordDisturbanceDecomposition` | `RegionEcologyManager` local step |
| `semantic_recovery_support` | 6.3 | `SuccessionTelemetry.recordRecoverySupport` | `RegionEcologyManager` local step |
| `semantic_ground_restoration` | 6.4 | `SuccessionTelemetry.recordGroundRestoration` | `RegionEcologyManager.applySuccessionAction` routes |
| `semantic_vegetation_actuator` | 6.5 | `SuccessionTelemetry.recordVegetationActuator` | `EcologicalVegetationActuator.actuate` |
| `semantic_scheduler_selection` | 6.6 | `SuccessionTelemetry.recordSchedulerSelection` | `RegionEcologyManager` chunk selection loop |
| `semantic_terrain_persistence` | 6.7 | `SuccessionTelemetry.recordTerrainPersistence` | `RegionEcologyManager.localEcologySnapshot` |

`EVENT_RUN_META` (`semantic_run_meta`) and `EVENT_PROVENANCE` (`semantic_provenance`) are the pre-existing session header/attribution records written once when a durable session opens; they are unchanged.

---

## 3. Field dictionary

### 3.1 `semantic_succession_transition` (§6.1)

| Field | Type | Nullable | Meaning |
|---|---|---|---|
| `tick` | long | no | Update tick. |
| `dimension`,`region_id`,`chunk_x`,`chunk_z` | string/int | yes | Unit identity; `region` scope has `chunk_x`/`chunk_z` null. |
| `scope` | string | no | `"region"` or `"local"`. |
| `branch` | string | yes | The value **returned by** `SuccessionModel.update`: `NULL_STATE`/`MATURE`/`DEGRADE`/`RECOVER`/`HOLD`. Never inferred from the state delta. |
| `disturbance_input` | double | no | Active disturbance passed to the ladder. |
| `recovery_support_input` | double | no | Local recovery support passed to the ladder. |
| `branch_reason` | string | no | Exact reason derived from the branch + inputs (e.g. `disturbance_positive:<v>`, `no_disturbance_and_support_positive_and_degraded:<s>,degradation=<d>`, `no_disturbance_and_no_recovery_opportunity`, `stage_mature:<stage>`, `state_absent`, `unavailable`). |
| `recovery_progress_reset` | boolean | no | True iff branch == `DEGRADE` (the code path that resets `recoveryProgress`). This records the reset; it does not perform it. |
| `recovery_progress_increased` | boolean | no | `post.recovery_progress > pre.recovery_progress`. |
| `pre` | object | no | Pre-state view (see §3.1.1). |
| `post` | object | no | Post-state view (see §3.1.1). |

#### 3.1.1 state view object (`pre` / `post`)

`stage` (string), `family` (string), `stage_index` (int), `degradation_progress` (double),
`recovery_progress` (double), `regeneration_potential` (double), `ground_disturbance` (double),
`vegetation_condition` (double), `ecological_stability` (double).

Distinguishes Recovery / Degradation / Hold / (skipped = no record emitted) explicitly via `branch`.

### 3.2 `semantic_disturbance_decomposition` (§6.2)

Every contribution recorded **separately**; nothing summed before recording.

| Field | Type | Nullable | Meaning |
|---|---|---|---|
| `tick`, identity | | | As above. |
| `fresh_disturbance_consumed` | double | no | Fresh (active) disturbance consumed this step. |
| `decaying_memory` | double | yes | Decaying local disturbance memory (excluded from the active ladder). Null when unavailable. |
| `neighbour_pressure_before_gate` | double | yes | Ungated neighbour spread pressure. |
| `neighbour_pressure_after_gate` | double | yes | Post-gate (spread-only) neighbour pressure. |
| `active_disturbance` | double | yes | Active disturbance handed to succession = `fresh + gated`. |
| `additional_contribution` | double | yes | Any additional energy contribution (currently none; null). |
| `additional_source` | string | yes | Source identity of the additional contribution (currently null). |
| `own_severity` | double | yes | This unit's own severity (null when no neighbour mean exists). |
| `neighbour_mean_severity` | double | yes | Bounded neighbour mean severity (null when no neighbours). |
| `neighbour_gate_active` | boolean | no | Whether the gated pressure is positive. |
| `fresh_source` | string | no | `LocalEcologyState.consumeFreshDisturbance` (identity of the fresh contribution). |
| `memory_source` | string | no | `LocalEcologyState.localDisturbance`. |
| `neighbour_source` | string | no | `SpatialEcology.neighbourDisturbance`. |

Logging **does not** consume/reset/duplicate any accumulator: the caller passes the already-consumed values; the record is a pure read.

### 3.3 `semantic_recovery_support` (§6.3)

| Field | Type | Nullable | Meaning |
|---|---|---|---|
| `tick`, identity | | | As above. |
| `mean_substrate_tension` | double | yes | Regional mean substrate tension for the unit; null when no regional substrate state exists (never 0). |
| `low_tension_tick_count` | long | no | Sustained low-tension tick count. |
| `low_tension_threshold` | long | no | The gate threshold used (`RECOVERY_MIN_LOW_TENSION_TICKS`). |
| `strained_threshold` | double | no | `TensionThresholds.CHUNK_STRAINED_THRESHOLD`. |
| `regional_recovery_support` | double | yes | Regional recovery-support term. |
| `neighbour_recovery_support` | double | yes | Neighbour recovery-support term. |
| `local_recovery_support` | double | no | The local recovery-support value actually passed to the ladder. |
| `regeneration_potential` | double | yes | Regeneration potential at the pre-state. |
| `support_eligible` | boolean | no | `mean_substrate_tension != null && low_tension_tick_count >= low_tension_threshold`. |
| `regeneration_eligible` | boolean | no | `regeneration_potential != null && regeneration_potential > 0`. |
| `rejection_reason` | string | yes | `null` when eligible; else `no_regional_substrate` or `low_tension_ticks_below_threshold`. |

Recorded from the local unit's values, never inferred from regional aggregates.

### 3.4 `semantic_ground_restoration` (§6.4)

Kept strictly distinct from vegetation cover (that is §6.5).

| Field | Type | Nullable | Meaning |
|---|---|---|---|
| `tick`, identity | | | As above. |
| `surface_x`,`surface_y`,`surface_z` | int | no | Target surface block. |
| `branch` | string | yes | `recovery_stage` / `recovery_settled` / `growing` (the restoration dispatch route). |
| `evaluated` | boolean | no | Whether a restoration branch was evaluated. |
| `eligible` | boolean | yes | Eligibility result. |
| `eligibility_inputs` | object | no | `{pre_block, selected_action}` — the inputs used. |
| `rejection_reason` | string | yes | Exact rejection reason (null if accepted). |
| `selected_action` | string | yes | Selected restoration action. |
| `intended_block` | string | yes | Intended block transformation id. |
| `mutation_attempted` | boolean | yes | Whether a world mutation was attempted. |
| `mutation_accepted` | boolean | yes | Whether the attempt was accepted. |
| `pre_block` | string | yes | Block id before mutation. |
| `resulting_block` | string | yes | Block id after mutation. |
| `world_mutated` | boolean | no | `true` iff accepted. |

If no restoration branch is evaluated (degradation/mature routes) the reason is that those routes are
`NOT_APPLICABLE` for ground restoration and no record is emitted (`recordGroundTrace` returns early
when `!trace.evaluated`).

### 3.5 `semantic_vegetation_actuator` (§6.5)

| Field | Type | Nullable | Meaning |
|---|---|---|---|
| `actuator_id` | string | no | `ecological_vegetation`. |
| `tick`,`dimension`,`chunk_x`,`chunk_z` | | yes | Invocation identity. |
| `target_x`,`target_y`,`target_z` | int | yes | Target block if reached. |
| `vegetation_condition` | double | yes | Observed vegetation condition. |
| `min_vegetation_condition` | double | yes | `VegetationEstablishment.MIN_VEGETATION_CONDITION`. |
| `deep_history`,`memory`,`ecological_stress`,`activation` | double | yes | Substrate semantics inputs. |
| `propagule_pressure` | double | yes | Local propagule pressure. |
| `regeneration_potential`,`soil_maturity`,`stage_index` | | yes | Local state inputs. |
| `last_light` | int | yes | Light level from the site scan. |
| `last_site_rejection` | string | yes | Last site-scan rejection (e.g. `NEIGHBOUR_NOT_LOADED`). |
| `gate_args_valid` | boolean | yes | Gate 1. |
| `gate_chunk_loaded` | boolean | yes | Gate 2. |
| `gate_substrate_authorised` | boolean | yes | Gate 3. |
| `gate_cooldown_passed` | boolean | yes | Gate 4. |
| `gate_local_state_available` | boolean | yes | Gate 5. |
| `gate_decision_establishes` | boolean | yes | Gate 6. |
| `gate_site_eligible` | boolean | yes | Gate 7. |
| `decision_rationale` | string | yes | Rationale from `VegetationEstablishment.decide`. |
| `selected_action` | string | yes | e.g. `place:<cover>`. |
| `outcome` | string | yes | The exact `ActuatorOutcome` name returned (or `EXCEPTION`). |
| `rejection_reason` | string | yes | Exact rejecting gate reason. |

Gate flags are tri-state so the exact rejecting gate is identifiable. Existing actuator outcomes and
counters are **not** replaced or changed.

### 3.6 `semantic_scheduler_selection` (§6.6)

| Field | Type | Nullable | Meaning |
|---|---|---|---|
| `tick`, identity | | | As above. |
| `queue_position` | int | yes | Index of the chunk within the selected list (null when never queued). |
| `selected` | boolean | yes | Whether the chunk was selected. |
| `update_executed` | boolean | no | Whether the chunk was loaded (update path entered). |
| `skipped` | boolean | no | Whether the chunk was skipped. |
| `skip_reason` | string | yes | Exact skip reason (e.g. `chunk_not_loaded`), null otherwise. |

Cadence, ordering and selection policy are unchanged; the record observes the existing loop.

### 3.7 `semantic_terrain_persistence` (§6.7)

| Field | Type | Nullable | Meaning |
|---|---|---|---|
| `tick`, identity | | | As above. `region_id` is null (persistence capture is region-agnostic). |
| `phase` | string | no | `persistence_capture`. |
| `stage` | string | yes | Persisted succession stage. |
| `degradation_progress` | double | yes | Persisted degradation progress. |
| `ground_disturbance` | double | yes | Persisted ground disturbance. |
| `vegetation_condition` | double | yes | Persisted vegetation condition. |
| `environment_initialized` | boolean | yes | Persisted env-init flag. |
| `ground_restored` | boolean | yes | `succession.isRecovering()` — distinguishes a restored/persisted unit from a degraded one. |

No additional world save is introduced; the record observes `localEcologySnapshot`, an existing hook.

---

## 4. Bounded-memory / durability contract

- In-memory buffer: bounded `ArrayDeque`, capacity `SemanticTelemetry.MAX_RECORDS = 50_000`, FIFO
  drop-oldest, overflow counter `SemanticTelemetry.droppedCount()`.
- Durable output: `utd_logs/semantic_telemetry/<sessionId>/semantic.jsonl`, one flush per line
  (short sessions recoverable; no unbounded queue and no background thread).
- I/O failures: counted by `SemanticTelemetry.persistIoFailures()` and swallowed — never propagate
  into a decision.
- Shutdown: `SemanticTelemetry.flushAndClosePersist()` flushes+closes and resets the session id.
- No secrets: the S3-B schema contains no player identity, chat or raw input. The header record
  asserts `contains_player_identity=false`, `contains_chat=false`, `contains_raw_input=false`.

---

## 5. Fixture vs live

This schema is verified by unit tests and by an isolated headless smoke fixture
(`S3B_TELEMETRY_SMOKE_TEST.jsonl`). **No live Minecraft server emission has been verified under this
task** (§12 forbids launching Minecraft). Live-server telemetry verification is explicitly deferred
to a separately-authorized stage.
