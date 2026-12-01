# S3-B Instrumentation Compliance Correction — Corrective Requirement B

## Explicit ground-restoration branch accounting

Scope: `check.txt` §5. Package: `analysis/AWE_LIVE_VALIDATION/S3B_INSTRUMENTATION_COMPLIANCE_CORRECTION/`.

---

## 1. Defect being corrected

The previous coverage matrix stated that when no restoration branch was evaluated **no record was
emitted**, and classified certain routes as `NOT_APPLICABLE`. The review (§2.B of `check.txt`)
rejected this: a later diagnostic must be able to distinguish "evaluated and rejected",
"never reached", "route inapplicable", and "instrumentation failed to capture the decision".
Dropping the not-evaluated case makes that distinction impossible — which is central to S3-B.

## 2. What was changed

The ground-restoration record is now emitted for **every relevant local update**, including the
routes that never evaluate restoration, with an explicit source-level non-evaluation reason.

Exact source files modified:
- `src/main/java/com/utdmod/ecology/RegionEcologyManager.java` (the production decision point and its routes)
- `src/main/java/com/utdmod/ecology/SuccessionTelemetry.java` (record schema + trichotomy helper)

## 3. Record shape (`semantic_ground_restoration`)

Emitted by `SuccessionTelemetry.recordGroundRestoration` (`SuccessionTelemetry.java` L274-303).

| Field | Meaning |
|---|---|
| `branch` | The actual dispatch route: `ancient_or_mature` / `recovery_stage` / `recovery_settled` / `growing` / `degradation` / `no_surface` |
| `evaluated` | Whether a restoration branch was evaluated at all |
| `eligible` | Eligibility result (null when not evaluated) |
| `decision_state` | Explicit trichotomy (L309-314): `NOT_EVALUATED` / `EVALUATED_ELIGIBLE` / `EVALUATED_REJECTED` |
| `eligibility_inputs` | `{pre_block, selected_action}` used by the decision |
| `rejection_reason` | Exact rejection reason (when evaluated and rejected) |
| `non_evaluation_reason` | Exact source-level reason restoration was not evaluated (when `evaluated=false`) |
| `selected_action` | Selected restoration/degradation action, if any |
| `intended_block` | Intended block transformation id |
| `mutation_attempted` / `mutation_accepted` | Whether a world mutation was attempted / accepted |
| `mutation_state` | `NOT_ATTEMPTED` / `ATTEMPTED_ACCEPTED` / `ATTEMPTED_REJECTED` (L316-321) |
| `pre_block` / `resulting_block` | Block id before / after mutation |
| `world_mutated` | `true` iff accepted |

`decision_state` and `mutation_state` are computed helpers, so no consumer can conflate the cases.

## 4. Production call site and branch coverage

Production decision point: `RegionEcologyManager.applySuccessionAction(...)`
(`RegionEcologyManager.java` L1934-2001), reached from the per-column loop
(`onEndServerTick`, L1598-1624). Every route builds a `GroundTrace` and passes it to
`recordGroundTrace` (L2010-2026), which emits the record (and, if the mutation was accepted, the Req-C
mutation/persistence observation).

| Route (source) | `branch` | `evaluated` | `non_evaluation_reason` | Emits? |
|---|---|---|---|---|
| No eligible surface column (L1608-1610) | `no_surface` | `false` | `no_eligible_surface_column` | **yes** |
| ANCIENT policy / mature stage (L1938-1951) | `ancient_or_mature` | `false` | `ancient_policy_route_restoration_not_evaluated` **or** `mature_stage_route_restoration_not_evaluated` | **yes** |
| Recovering unit (Rule R) (L1953-1968) | `recovery_stage` | `true` | — | **yes** |
| Healthy + RECOVERY policy (L1971-1982) | `recovery_settled` | `true` | — | **yes** |
| Healthy + GROWING policy (L1971-1982) | `growing` | `true` | — | **yes** |
| Degradation (`severity > 0`) (L1984-2000) | `degradation` | `false` | `degradation_route_restoration_not_evaluated` | **yes** |

Every route that reaches the decision point now emits a record. The distinct trichotomy values
(`EVALUATED_ELIGIBLE` / `EVALUATED_REJECTED` / `NOT_EVALUATED`) are demonstrated in the smoke fixture
(`S3B_TELEMETRY_SMOKE_TEST.jsonl`, records with `decision_state` `EVALUATED_ELIGIBLE` (event_seq 10),
`EVALUATED_REJECTED` (event_seq 11), and `NOT_EVALUATED` for both the degradation route and the
ancient/mature route).

## 5. Honesty requirements (§5)

- **No invented eligibility reason.** When the source cannot establish a reason the caller sets
  `SuccessionTelemetry.UNRESOLVED_REASON = "UNKNOWN_UNRESOLVED"` (L267). The record's
  `non_evaluation_reason` is a real source-level string, not a placeholder.
- **No `NOT_APPLICABLE` avoidance label.** The routes that genuinely cannot reach the restoration
  branch are classified with an explicit, source-derived reason (see the table) and the classification
  is exercised by the fixture and by `S3BInstrumentationTelemetryTest`.
- **Observational only.** The instrumentation reads the same decision inputs the production path
  already computed; it does not force a branch, and `applySuccessionAction` returns the same `applied`
  count regardless of whether telemetry is enabled.

## 6. Tests

- `src/test/java/com/utdmod/ecology/S3BInstrumentationTelemetryTest.java`
  `groundRestorationEligibilityAndRejectionAreCaptured` — covers eligible + rejected + the explicit
  not-evaluated reason field.
- The smoke fixture emits both not-evaluated routes (degradation and ancient/mature), so
  `decision_state=NOT_EVALUATED` with a non-null `non_evaluation_reason` is demonstrated against a
  genuine durable artifact.

## 7. Remaining limitations

- Full **live** coverage of every route requires a live `MinecraftServer`/`ServerWorld`, which is out
  of scope for this task (§14 forbids Minecraft launch). The route classification is verified at
  fixture/unit scope and by source inspection of the production decision point (see
  `S3B_PRODUCTION_CALLSITE_COVERAGE.md`).

## 8. Verdict

Requirement B is **satisfied**: a structured ground-restoration record is emitted for every relevant
local update, the record distinguishes evaluated-eligible / evaluated-rejected / not-evaluated and the
exact non-evaluation reason, and no reason is invented or hidden behind an inapplicable label.
