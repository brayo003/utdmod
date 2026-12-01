# S3-B Instrumentation Compliance Correction — Corrective Requirement C

## Actual terrain persistence (five distinct, never-conflated dimensions)

Scope: `check.txt` §6. Package: `analysis/AWE_LIVE_VALIDATION/S3B_INSTRUMENTATION_COMPLIANCE_CORRECTION/`.

---

## 1. Defect being corrected

The previous `semantic_terrain_persistence` schema carried a `ground_restored` boolean defined as
`succession.isRecovering()`. That is a **succession-state property**, not proof that a terrain block
was restored and persisted. The review (§2.C of `check.txt`) rejected it: the record captured an
immediate mutation result and a later local snapshot but never established that the *exact resulting
block* persisted across subsequent updates.

## 2. What was changed

Exact source files modified:
- `src/main/java/com/utdmod/ecology/SuccessionTelemetry.java` (schema + bounded expectation registry)
- `src/main/java/com/utdmod/ecology/RegionEcologyManager.java` (the production observation points)

Changes:
1. The `ground_restored` field is **removed** from the terrain-persistence record. The succession-state
   property is now recorded **separately** as `succession_recovery` and never reused as terrain evidence
   (`recordTerrainPersistence`, `SuccessionTelemetry.java` L435-478).
2. Five dimensions are recorded in five distinct fields that **cannot** be collapsed into one boolean.
3. A bounded registry correlates an accepted mutation with a later re-observation of the same position,
   establishing same-session (in-memory) persistence.
4. Disk-save/reload persistence is explicitly marked `NOT_TESTED` and never claimed.

## 3. The five distinct dimensions

Carrier: `SuccessionTelemetry.TerrainTrace` (L396-428). Emitter: `recordTerrainPersistence` (L440-478).

| # | Dimension | Field(s) | Notes |
|---|---|---|---|
| 1 | Local succession state | `succession_stage`, `degradation_progress`, `ground_disturbance`, `vegetation_condition`, `environment_initialized`, `succession_recovery` | Succession recovery is **state only** — never terrain evidence |
| 2 | Restoration action selected | `restoration_action_selected` | The action the branch selected |
| 3 | Block mutation accepted | `mutation_attempted`, `block_mutation_accepted`, `pre_block` | Actual attempt + acceptance |
| 4 | Same-session terrain persistence | `subsequent_observed`, `observed_block`, `block_remains_present`, `same_session_terrain_persistence` | Established **only** by a later in-memory re-observation of the same position |
| 5 | Disk-save/reload persistence | `disk_save_reload_persistence` (always `NOT_TESTED`), `persistence_boundary` | **Never** claimed by offline instrumentation |

`same_session_terrain_persistence` is emitted from `blockRemainsPresent` (L472), i.e. the equality of
the expected resulting block with the block observed later — not from any succession-state proxy.

## 4. Required record content (§6 items 1–10)

| §6 item | Field(s) | Source |
|---|---|---|
| 1. Local succession state | see dimension 1 | L449-455 |
| 2. Restoration branch decision | `restoration_action_selected` | L457 |
| 3. Actual mutation attempt | `mutation_attempted` | L459 |
| 4. Actual mutation result | `block_mutation_accepted` | L460 |
| 5. Resulting block identity/state | `resulting_block` (+ `pre_block`) | L461, L463 |
| 6. Position + owning chunk | `surface_x/y/z`, `chunk_x/z` | L447, L464-466 |
| 7. Game tick + local-update sequence | `tick`, `mutation_tick`, `event_seq` | L446, L467 |
| 8. Subsequent observation of same position | `phase="subsequent_observation"`, `subsequent_observed`, `observed_block` | L469-470, L591-623 |
| 9. Whether resulting block remains present | `block_remains_present` | L471 |
| 10. Persistence boundary actually crossed | `persistence_boundary`, `not_observable_reason` | L475-476 |

## 5. Three phases emitted from production

| Phase | Where | Boundary value | `not_observable_reason` |
|---|---|---|---|
| `persistence_capture` | `RegionEcologyManager.snapshotLocalForPersistence` (L825 → `recordTerrainPersistenceCapture`, L514-537) | `state_layer_snapshot` | `persistence_hook_has_no_world_or_mutation_context` (the hook has no world handle ⇒ restoration/mutation/block fields are `null`, never inferred) |
| `mutation_capture` | `recordGroundTrace` when a mutation was accepted (L2019-2024 → `recordGroundMutationPersistence`, L544-570) | `in_session_block_write` | `null` |
| `subsequent_observation` | `RegionEcologyManager` per-column loop re-observation (L1621 → `observeTerrainAfterMutation`, L591-623) | `in_session_subsequent_update` | `null` |

The state-layer capture deliberately leaves the fabrication-prone fields `null` with an explicit
reason, rather than inferring "restored" from the succession state.

## 6. Bounded memory

The correlation registry `terrainExpectations` is a `LinkedHashMap` bounded at
`TERRAIN_EXPECTATIONS_MAX = 8_192` with insertion-order eviction (L486-583), so it can never grow
without bound. It is purely observational: it is never read by a decision and performs no world I/O.
`terrainExpectationCount()` and `resetObservationState()` expose it for diagnostics/tests.

## 7. Tests

- `src/test/java/com/utdmod/ecology/S3BInstrumentationTelemetryTest.java`
  - `terrainMutationAndPersistenceOutcomesAreDistinguishable` — the five dimensions are separate fields;
    no single boolean conflates succession recovery with a persisted block.
  - `terrainMutationAndSubsequentObservationEstablishSameSessionPersistence` — a mutation capture plus a
    later observation sets `same_session_terrain_persistence=true` while
    `disk_save_reload_persistence` stays `NOT_TESTED`.
- Smoke fixture (`S3B_TELEMETRY_SMOKE_TEST.jsonl`): `persistence_capture` records (event_seq 17, 18),
  a `mutation_capture` record (event_seq 19, `resulting_block=minecraft:grass_block`), and a
  `subsequent_observation` record (event_seq 20, `observed_block=minecraft:grass_block`,
  `block_remains_present=true`, `same_session_terrain_persistence=true`,
  `disk_save_reload_persistence=NOT_TESTED`).

## 8. Honesty requirements (§6)

- Disk persistence is **never** claimed from an in-memory read: `disk_save_reload_persistence` is the
  constant `DISK_PERSISTENCE_NOT_TESTED` (`SuccessionTelemetry.java` L379, L474).
- The schema distinguishes all five dimensions; no single boolean conflates them.
- Where the production observation point cannot establish a field, it is left `null` with an explicit
  reason instead of being guessed.

## 9. Remaining limitations

- **Disk-save/reload persistence is NOT TESTED.** Proving it requires a live Minecraft save/reload,
  which §14 forbids. This dimension is explicitly and permanently marked `NOT_TESTED` for this task.
- Same-session persistence is demonstrated only where a later update re-observes the same position;
  the registry is insertion-bounded (8_192), so very old expectations are evicted (observationally,
  never a correctness issue).
- Live coverage of the `mutation_capture`/`subsequent_observation` phases requires a live server
  (out of scope); verified at fixture/unit scope and by source inspection in
  `S3B_PRODUCTION_CALLSITE_COVERAGE.md`.

## 10. Verdict

Requirement C is **satisfied**: the succession-recovery proxy is removed from every field that claims
terrain restoration; the five dimensions are recorded separately; same-session persistence is
established by an actual later re-observation of the same block; and disk-save/reload persistence is
explicitly marked NOT TESTED rather than claimed.
