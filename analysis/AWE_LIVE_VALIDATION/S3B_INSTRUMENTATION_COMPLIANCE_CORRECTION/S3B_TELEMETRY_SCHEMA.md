# S3-B Observational Telemetry — Updated Schema Specification (Compliance Correction)

Status: IMPLEMENTED (unit-test + smoke-fixture verified; **live-server emission NOT verified**).
Schema version: **1** (`SemanticTelemetrySchema.VERSION` = 1 — additive fields keep version 1).
Sink: `com.utdmod.replay.SemanticTelemetry` (opt-in; disabled by default). Builders:
`com.utdmod.ecology.SuccessionTelemetry`.

This supersedes the earlier `S3B_INSTRUMENTATION_IMPLEMENTATION/S3B_TELEMETRY_SCHEMA.md` **only as an
additive correction document**; the earlier package is preserved unchanged. The changes below are
exactly the evidence required by §4 (async durability), §5 (ground-restoration branch accounting),
§6 (terrain persistence) and §7 (scheduler negative coverage).

---

## 1. Common conventions (unchanged)

| Convention | Rule |
|---|---|
| Encoding | One JSON object per line (JSONL), UTF-8, `\n`-terminated; deterministic (`LinkedHashMap` order). |
| `event`, `schema_version`, `session_id`, `event_seq` | Envelope on every record. `event_seq` is a monotonic per-JVM `AtomicLong`. |
| `persist_seq` | **NEW (Req-A):** a monotonic per-session sequence stamped by the async writer into every *accepted* persisted record. Makes ordering and missing records detectable on disk. |
| Missing values | JSON `null`; never substituted with `0`. |
| Gates | Tri-state: `null` = not reached; `true`/`false` = actual result. |
| Reasons | Decision-bearing records carry an explicit `*_reason`. `UNKNOWN_UNRESOLVED` (`SuccessionTelemetry.UNRESOLVED_REASON`) is used when the source cannot establish a reason — the instrumentation never invents one. |

---

## 2. Event types

Seven §6 event types (unchanged names) plus two session records:

| Event name | § | Builder |
|---|---|---|
| `semantic_succession_transition` | 6.1 | `recordSuccessionTransition` |
| `semantic_disturbance_decomposition` | 6.2 | `recordDisturbanceDecomposition` |
| `semantic_recovery_support` | 6.3 | `recordRecoverySupport` |
| `semantic_ground_restoration` | 6.4 | `recordGroundRestoration` |
| `semantic_vegetation_actuator` | 6.5 | `recordVegetationActuator` |
| `semantic_scheduler_selection` | 6.6 | `recordSchedulerSelection` |
| `semantic_terrain_persistence` | 6.7 | `recordTerrainPersistence` / `recordGroundMutationPersistence` / `recordTerrainPersistenceCapture` |
| `semantic_telemetry_accounting` | Req-A | writer, once at shutdown (`accountingLine`) |
| `semantic_provenance_integrity_warning` | pre-existing | emitted on effective-config drift |

---

## 3. Corrected field dictionaries

### 3.4 `semantic_ground_restoration` (§5 — branch accounting) — CHANGED

**A record is now emitted for every relevant local update, including when the restoration branch is
NOT evaluated.** New/explicit fields:

| Field | Type | Nullable | Meaning |
|---|---|---|---|
| `decision_state` | string | no | Trichotomy: `NOT_EVALUATED` / `EVALUATED_ELIGIBLE` / `EVALUATED_REJECTED`. |
| `evaluated` | boolean | no | Whether a restoration branch was evaluated. |
| `eligible` | boolean | yes | Eligibility result (null when not evaluated). |
| `non_evaluation_reason` | string | yes | Exact source-level reason the branch was not evaluated (null when evaluated): e.g. `degradation_route_restoration_not_evaluated`, `mature_stage_route_restoration_not_evaluated`, `ancient_policy_route_restoration_not_evaluated`. |
| `eligibility_inputs` | object | no | `{pre_block, selected_action}`. |
| `rejection_reason` | string | yes | Exact rejection reason (null if accepted / not evaluated). |
| `selected_action` | string | yes | Selected restoration action, if any. |
| `mutation_state` | string | no | `NOT_ATTEMPTED` / `ATTEMPTED_ACCEPTED` / `ATTEMPTED_REJECTED`. |
| `mutation_attempted` / `mutation_accepted` | boolean | yes | Raw mutation flags. |
| `pre_block`, `intended_block`, `resulting_block` | string | yes | Block identity before / intended / after. |
| `world_mutated` | boolean | no | `true` iff accepted. |

Routes that genuinely cannot reach the branch are classified by an exact source-level reason (not
mis-labelled `NOT_APPLICABLE` to avoid emitting), and the emission is tested.

### 3.6 `semantic_scheduler_selection` (§7 — negative coverage) — CHANGED

| Field | Type | Nullable | Meaning |
|---|---|---|---|
| `selection_outcome` | string | no | One of `SELECTED_EXECUTED` / `SELECTED_SKIPPED` / `NOT_SELECTED` / `NOT_IN_CANDIDATE_SET` / `UNOBSERVABLE`. |
| `candidate_count` | int | yes | Candidates considered this region step. |
| `selected_count` | int | yes | Chunks selected this region step. |
| `queue_position` | int | yes | Index within the selected list (null when never queued). |
| `selected` / `update_executed` / `skipped` | boolean | yes/no | Raw flags retained. |
| `skip_reason` | string | yes | Exact skip reason (e.g. `chunk_not_loaded`, `not_selected_this_step_region_budget`). |

`NOT_IN_CANDIDATE_SET` and `UNOBSERVABLE` are defined; per §7 they are **offline-derived /
fixture-demonstrated only** because the current scheduler architecture cannot identify, without a
semantic change, why a specific target chunk was absent from the candidate set. This precise
limitation is documented rather than fabricated (see `S3B_SCHEDULER_COVERAGE_REPORT.md`).

### 3.7 `semantic_terrain_persistence` (§6 — actual persistence) — CHANGED

The previous `ground_restored` = `succession.isRecovering()` proxy is **REMOVED**. It is replaced by
explicitly separated dimensions so no single boolean can conflate them:

| Field | Type | Nullable | Meaning |
|---|---|---|---|
| `phase` | string | no | One of `persistence_capture` (state-layer snapshot), `mutation_capture` (immediately after a block mutation) or `subsequent_observation` (a later read of the same position). |
| `succession_stage` | string | yes | Persisted succession stage. |
| `succession_recovery` | boolean | yes | The unit's succession recovery state (its own dimension; **not** a persistence claim). |
| `degradation_progress`, `ground_disturbance`, `vegetation_condition` | double | yes | Persisted ecological values. |
| `environment_initialized` | boolean | yes | Persisted env-init flag. |
| `restoration_action_selected` | string | yes | The restoration action that was selected (separate dimension). |
| `mutation_attempted` / `block_mutation_accepted` | boolean | yes | Mutation attempt / result (separate dimension). |
| `pre_block` / `resulting_block` | string | yes | Block id before / after the mutation. |
| `surface_x`,`surface_y`,`surface_z` | int | yes | Block position. |
| `mutation_tick` | long | yes | Game tick of the mutation; identity carries chunk/region. |
| `subsequent_observed` | boolean | no | Whether a subsequent observation of the same position occurred. |
| `observed_block` | string | yes | Block observed at the subsequent read. |
| `block_remains_present` | boolean | yes | Whether the resulting block remains present at the subsequent observation. |
| `same_session_terrain_persistence` | boolean | yes | **Same-session** persistence only (= `block_remains_present`). |
| `disk_save_reload_persistence` | string | no | Always `NOT_TESTED` (`DISK_PERSISTENCE_NOT_TESTED`) — disk save/reload requires a live Minecraft save and is out of scope. |
| `persistence_boundary` | string | yes | Which boundary was crossed (`in_session_block_write`, `state_layer_snapshot`, …). |
| `not_observable_reason` | string | yes | Why the dimension is not observable (e.g. `persistence_hook_has_no_world_or_mutation_context`). |

**Distinct dimensions now recorded separately — no single boolean conflates them:**
(1) succession recovery; (2) restoration action selected; (3) block mutation accepted;
(4) same-session terrain persistence; (5) disk-save/reload persistence.

An in-memory block read returning the same block is stated as *same-session* persistence only; disk
persistence is marked `NOT_TESTED`. No Minecraft launch was performed to test it.

---

## 4. Bounded-memory / async-durability contract (§4) — CHANGED

- **Submission (server tick thread):** `maybePersist` performs **no disk I/O, no flush, no lock wait
  and no blocking queue op**. It stamps `persist_seq` and calls the non-blocking
  `ArrayBlockingQueue.offer(...)`.
- **Bounded capacity:** `SemanticTelemetry.PERSIST_QUEUE_CAPACITY = 16_384` (finite, fixed and
  documented). In-memory semantic buffer remains `MAX_RECORDS = 50_000` (FIFO drop-oldest,
  `droppedCount()`).
- **Writer thread:** a single **daemon** thread (`semantic-telemetry-writer`) drains the queue and
  performs all disk writes; order is preserved for accepted records.
- **Overflow:** observable via `persistDropped()`, `first_dropped_seq`, `last_dropped_seq`; no
  blocking, no unbounded accumulation.
- **Writer failure:** counted by `persistIoFailures()`, surfaced as `writer_failed=true`; never a
  silent discard.
- **Shutdown:** stop accepting new events, drain within `PERSIST_DRAIN_TIMEOUT_MILLIS = 5_000`, close
  resources, and report unpersisted records as `unpersisted = accepted - written`.
- **Accounting record:** `semantic_telemetry_accounting` with fields
  `accepted, written, dropped, unpersisted, io_failures, queue_capacity, first_dropped_seq,
  last_dropped_seq, writer_failed`.
- Pre-existing simulation-event semantics and ordering are unchanged.

---

## 5. Fixture vs live

Verified by unit tests and the isolated headless smoke fixture
(`S3B_TELEMETRY_SMOKE_TEST.jsonl`, 24 accepted records across all seven §6 types incl. two
`decision_state=NOT_EVALUATED` cases and all five `SELECTION_*` outcomes, ending with the
`semantic_telemetry_accounting` record). **No live Minecraft server emission has been verified**;
live-server telemetry verification remains deferred to a separately-authorized stage.
