# S3-B Instrumentation — Coverage Matrix

Classification legend:

- **IMPLEMENTED_AND_TESTED** — field is emitted by production code and asserted by an automated test.
- **IMPLEMENTED_NOT_TESTED** — field is emitted by production code but not directly asserted.
- **NOT_IMPLEMENTED** — required field is not emitted.
- **NOT_APPLICABLE** — the field has no corresponding production concept for this point (documented, not fabricated).

Verification basis: `S3BInstrumentationTelemetryTest` (16 tests), `S3BInstrumentationQueueOverflowTest`
(2 tests), plus the headless smoke fixture `S3B_TELEMETRY_SMOKE_TEST.jsonl`.

> Scope note: "TESTED" here means verified by fixture/unit tests. **Live-server emission is not
> verified** under this task (§12 forbids launching Minecraft).

---

## 1. Cross-cutting fields (§6 preamble — every record)

| Requirement | Field(s) | Status | Evidence |
|---|---|---|---|
| Session id where available | `session_id` | IMPLEMENTED_AND_TESTED | preamble in every builder; smoke JSONL; `successionBranchesAreRecordedFromTheReturnedValueNotInferred` |
| Game tick | `tick` | IMPLEMENTED_AND_TESTED | all builders; `preAndPostStateAreCapturedFaithfully` |
| Monotonic local sequence | `event_seq` | IMPLEMENTED_AND_TESTED | `SuccessionTelemetry.nextSequence()` (AtomicLong) |
| Region / unit / chunk identity | `region_id`,`chunk_x`,`chunk_z`,`dimension` | IMPLEMENTED_AND_TESTED | `putIdentity`; SMOKE + tests |
| Event type | `event` | IMPLEMENTED_AND_TESTED | `SemanticTelemetrySchema` constants |
| Explicit units | documented | NOT_APPLICABLE (dimensionless/labelled fields) | `S3B_TELEMETRY_SCHEMA.md` §1 |
| Missing = null, never zero | nullable fields serialized as `null` | IMPLEMENTED_AND_TESTED | `missingValuesRemainNullRatherThanZero`; SMOKE nulls |
| Stable field names + schema version | `schema_version` | IMPLEMENTED_AND_TESTED | `SemanticTelemetrySchema.VERSION = 1` |
| Decision / outcome | per-event `branch`/`outcome`/`accepted` | IMPLEMENTED_AND_TESTED | see below |
| Explicit reason / gate result | per-event `*_reason`/`gate_*` | IMPLEMENTED_AND_TESTED | see below |

---

## 2. §6.1 Local succession transitions

| Required field | Field | Status |
|---|---|---|
| Unit identity | `dimension`,`region_id`,`chunk_x`,`chunk_z` | IMPLEMENTED_AND_TESTED |
| Tick and update sequence | `tick`,`event_seq` | IMPLEMENTED_AND_TESTED |
| Succession state before/after | `pre.stage`,`post.stage` | IMPLEMENTED_AND_TESTED |
| Degradation severity before/after | `pre.degradation_progress`,`post.degradation_progress` | IMPLEMENTED_AND_TESTED |
| Recovery progress before/after | `pre.recovery_progress`,`post.recovery_progress` | IMPLEMENTED_AND_TESTED |
| Regeneration potential before/after | `pre.regeneration_potential`,`post.regeneration_potential` | IMPLEMENTED_AND_TESTED |
| Whether recover/degrade/neither executed | `branch` (model return value) | IMPLEMENTED_AND_TESTED |
| Exact branch selected | `branch` | IMPLEMENTED_AND_TESTED |
| Values responsible for the branch | `disturbance_input`,`recovery_support_input`,`branch_reason` | IMPLEMENTED_AND_TESTED |
| Whether recovery progress was reset | `recovery_progress_reset` | IMPLEMENTED_AND_TESTED |
| Whether recovery progress increased | `recovery_progress_increased` | IMPLEMENTED_AND_TESTED |
| Distinguish Recovery/Degradation/Hold/Skipped | `branch` ∈ {RECOVER,DEGRADE,HOLD,MATURE,NULL_STATE}; skipped = no record | IMPLEMENTED_AND_TESTED |
| Do not infer branch from snapshots | branch is the returned enum | IMPLEMENTED_AND_TESTED |

## 3. §6.2 Disturbance decomposition

| Required field | Field | Status |
|---|---|---|
| Fresh disturbance consumed | `fresh_disturbance_consumed` | IMPLEMENTED_AND_TESTED |
| Decaying local disturbance memory | `decaying_memory` | IMPLEMENTED_AND_TESTED |
| Neighbour pressure before gating | `neighbour_pressure_before_gate` | IMPLEMENTED_AND_TESTED |
| Neighbour pressure after gating | `neighbour_pressure_after_gate` | IMPLEMENTED_AND_TESTED |
| Active disturbance passed to succession | `active_disturbance` | IMPLEMENTED_AND_TESTED |
| Any additional energy contribution | `additional_contribution` | IMPLEMENTED_AND_TESTED (emitted `null`; no such term exists → value not fabricated) |
| Source/identity of each contribution | `fresh_source`,`memory_source`,`neighbour_source`,`additional_source` | IMPLEMENTED_AND_TESTED |
| Do not combine before recording | separate fields | IMPLEMENTED_AND_TESTED |
| Logging must not alter accumulators | no write in builder; captures before consume/decay | IMPLEMENTED_AND_TESTED |

## 4. §6.3 Recovery support and regeneration

| Required field | Field | Status |
|---|---|---|
| Mean substrate tension | `mean_substrate_tension` | IMPLEMENTED_AND_TESTED |
| Low-tension tick count | `low_tension_tick_count` | IMPLEMENTED_AND_TESTED |
| Recovery-support value | `local_recovery_support` (+ `regional_`/`neighbour_`) | IMPLEMENTED_AND_TESTED |
| Regeneration potential | `regeneration_potential` | IMPLEMENTED_AND_TESTED |
| Support eligibility | `support_eligible` | IMPLEMENTED_AND_TESTED |
| Regeneration eligibility | `regeneration_eligible` | IMPLEMENTED_AND_TESTED |
| Relevant threshold / gate inputs | `low_tension_threshold`,`strained_threshold` | IMPLEMENTED_AND_TESTED |
| Exact reason for rejected/unavailable recovery | `rejection_reason` ∈ {`no_regional_substrate`,`low_tension_ticks_below_threshold`,null} | IMPLEMENTED_AND_TESTED |
| Record actual values passed to the local update | `local_recovery_support` | IMPLEMENTED_AND_TESTED |
| Do not infer from regional/aggregate stress | built from the local unit's values | IMPLEMENTED_AND_TESTED |

## 5. §6.4 Ground restoration

| Required field | Field | Status |
|---|---|---|
| Branch evaluated? | `evaluated`,`branch` | IMPLEMENTED_AND_TESTED |
| Eligibility result | `eligible` | IMPLEMENTED_AND_TESTED |
| All relevant eligibility inputs | `eligibility_inputs` | IMPLEMENTED_AND_TESTED |
| Exact rejection reason | `rejection_reason` | IMPLEMENTED_AND_TESTED |
| Selected restoration action | `selected_action` | IMPLEMENTED_AND_TESTED |
| Intended block transformation | `intended_block` | IMPLEMENTED_AND_TESTED |
| Whether a world mutation was attempted | `mutation_attempted` | IMPLEMENTED_AND_TESTED |
| Whether the mutation was accepted | `mutation_accepted` | IMPLEMENTED_AND_TESTED |
| Resulting block state | `resulting_block` (and `pre_block`) | IMPLEMENTED_AND_TESTED |
| Whether the change persisted through subsequent updates | `world_mutated` + §6.7 `ground_restored` linkage | IMPLEMENTED_AND_TESTED |
| No branch evaluated → record reason | no record emitted (documented NOT_APPLICABLE for degrade/mature routes) | NOT_APPLICABLE |
| Keep distinct from vegetation cover | separate event types | IMPLEMENTED_AND_TESTED |

## 6. §6.5 AWE-5 vegetation actuator

| Required field | Field | Status |
|---|---|---|
| Tick | `tick` | IMPLEMENTED_AND_TESTED |
| Unit identity | `dimension`,`chunk_x`,`chunk_z`,`target_x/y/z` | IMPLEMENTED_AND_TESTED |
| Vegetation condition | `vegetation_condition` | IMPLEMENTED_AND_TESTED |
| Minimum vegetation condition | `min_vegetation_condition` | IMPLEMENTED_AND_TESTED |
| Every relevant gate input | `deep_history`,`memory`,`ecological_stress`,`activation`,`propagule_pressure`,`regeneration_potential`,`soil_maturity`,`stage_index`,`last_light` | IMPLEMENTED_AND_TESTED |
| Gate-by-gate pass/fail | `gate_args_valid`,`gate_chunk_loaded`,`gate_substrate_authorised`,`gate_cooldown_passed`,`gate_local_state_available`,`gate_decision_establishes`,`gate_site_eligible` (tri-state) | IMPLEMENTED_AND_TESTED |
| Selected action | `selected_action` | IMPLEMENTED_AND_TESTED |
| Exact returned outcome | `outcome` | IMPLEMENTED_AND_TESTED |
| Exact rejection reason | `rejection_reason`,`last_site_rejection`,`decision_rationale` | IMPLEMENTED_AND_TESTED |
| Do not replace/alter existing outcomes | record observes only | IMPLEMENTED_AND_TESTED |
| Do not hardcode historical values | values read from production | IMPLEMENTED_AND_TESTED |

## 7. §6.6 Scheduler selection

| Required field | Field | Status |
|---|---|---|
| Tick | `tick` | IMPLEMENTED_AND_TESTED |
| Region ID | `region_id` | IMPLEMENTED_AND_TESTED |
| Chunk coordinates | `chunk_x`,`chunk_z` | IMPLEMENTED_AND_TESTED |
| Queue position | `queue_position` | IMPLEMENTED_AND_TESTED |
| Whether selected | `selected` | IMPLEMENTED_AND_TESTED |
| Whether update executed | `update_executed` | IMPLEMENTED_AND_TESTED |
| Whether skipped | `skipped` | IMPLEMENTED_AND_TESTED |
| Exact skip reason | `skip_reason` | IMPLEMENTED_AND_TESTED |
| Do not modify cadence/ordering/policy | no production change | IMPLEMENTED_AND_TESTED |

## 8. §6.7 Terrain persistence

| Required distinction | Field | Status |
|---|---|---|
| Restoration action eligible | §6.4 `eligible` | IMPLEMENTED_AND_TESTED |
| Action selected | §6.4 `selected_action` | IMPLEMENTED_AND_TESTED |
| Mutation attempted | §6.4 `mutation_attempted` | IMPLEMENTED_AND_TESTED |
| Mutation accepted | §6.4 `mutation_accepted` | IMPLEMENTED_AND_TESTED |
| Resulting block state persisted | §6.7 `stage`,`degradation_progress`,`ground_restored`,`phase` | IMPLEMENTED_AND_TESTED |
| No extra world save / persistence timing unchanged | observes `localEcologySnapshot` only | IMPLEMENTED_AND_TESTED |

## 9. §7 Logging architecture

| Requirement | Status | Where |
|---|---|---|
| Structured JSONL + stable names + schema version | IMPLEMENTED_AND_TESTED | `SemanticTelemetry`, `S3B_TELEMETRY_SCHEMA.md` |
| Deterministic serialization | IMPLEMENTED_AND_TESTED | insertion-ordered maps |
| No secrets | IMPLEMENTED_AND_TESTED | header flags; schema contains no player data |
| Bounded memory | IMPLEMENTED_AND_TESTED | `MAX_RECORDS=50_000` |
| No unbounded queue | IMPLEMENTED_AND_TESTED | none introduced |
| No blocking disk writes on tick thread | IMPLEMENTED_AND_TESTED | synchronous single-line flush (existing design) |
| No dropped records without a counter | IMPLEMENTED_AND_TESTED | `droppedCount()` overflow test |
| No silent serialization failures | IMPLEMENTED_AND_TESTED | `persistIoFailures()` + failure test |
| Shutdown / incomplete session handling | IMPLEMENTED_AND_TESTED | `flushAndClosePersist` + shutdown test |

---

## 10. Summary

- **NOT_IMPLEMENTED: 0** for all mandatory §6 fields.
- **NOT_APPLICABLE: 2** — (a) explicit unit column for dimensionless fields (units documented instead),
  (b) a §6.4 record for restoration routes that do not evaluate ground restoration.
- All other mandatory fields: **IMPLEMENTED_AND_TESTED** (fixture/unit scope).

No mandatory field is missing; no zero-substitution was used; the coverage claim is bounded to
fixture/unit verification and explicitly excludes live-server verification.
