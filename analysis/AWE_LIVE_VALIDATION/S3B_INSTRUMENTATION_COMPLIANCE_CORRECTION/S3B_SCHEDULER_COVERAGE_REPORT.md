# S3-B Instrumentation Compliance Correction — Corrective Requirement D

## Scheduler negative coverage

Scope: `check.txt` §7. Package: `analysis/AWE_LIVE_VALIDATION/S3B_INSTRUMENTATION_COMPLIANCE_CORRECTION/`.

---

## 1. Defect being corrected

The review flagged that "negative selection coverage needs scrutiny" (§4 table of `check.txt`). The
previous schema recorded only `selected`/`update_executed`/`skipped`/`skip_reason`; it did not name the
scheduler decision explicitly, and a target chunk the scheduler never chose could be confused with one
whose decision the instrumentation failed to capture.

## 2. What was changed

Exact source files modified:
- `src/main/java/com/utdmod/ecology/RegionEcologyManager.java` (the selection/execution boundary)
- `src/main/java/com/utdmod/ecology/SuccessionTelemetry.java` (record schema + decision constants)

`recordSchedulerSelection` now carries an explicit `selection_outcome`
(`SuccessionTelemetry.SELECTION_*`, `SuccessionTelemetry.java` L336-340) plus the selection context
`candidate_count` / `selected_count` (L352-372).

| Constant | Meaning |
|---|---|
| `SELECTED_EXECUTED` | Target chunk selected **and** executed (loaded ⇒ update path entered) |
| `SELECTED_SKIPPED` | Target chunk selected **but** skipped; exact `skip_reason` recorded |
| `NOT_SELECTED` | Chunk is a member of the candidate set but this step's budget did not select it |
| `NOT_IN_CANDIDATE_SET` | Target chunk is not a member of any processed region's candidate set |
| `UNOBSERVABLE` | The selection decision could not be observed / instrumented |

## 3. Production call site and decision boundary

Production decision boundary: `RegionEcologyManager.onEndServerTick`, the chunk-selection loop
(`RegionEcologyManager.java` L1459-1507). The scheduler itself
(`selectChunks`, cadence `REGION_STEP`, budget `CHUNKS_PER_REGION`, ranking/ordering) is **unchanged**;
`candidate_count` and `selected_count` are pure reads (L1465-1466).

| Production branch | Emitted `selection_outcome` | `skip_reason` | Source |
|---|---|---|---|
| Selected chunk, loaded | `SELECTED_EXECUTED` | `null` | L1476-1481 |
| Selected chunk, not loaded | `SELECTED_SKIPPED` | `chunk_not_loaded` | L1478-1480 |
| Region member not selected this step | `NOT_SELECTED` | `not_selected_this_step_region_budget` | L1502-1505 |

Each record carries the actual scheduler decision tick (`tick`), the target chunk identity
(`chunk_x`/`chunk_z`) and the selection context (`region_id`, `queue_position`, `candidate_count`,
`selected_count`). The record is emitted **at the selection boundary itself**, so selection is never
inferred from a later state record.

## 4. The `NOT_IN_CANDIDATE_SET` / `UNOBSERVABLE` limitation (recorded, not fabricated)

The scheduler architecture processes one region per step. `onEndServerTick` can enumerate only the
**members of the region currently being processed**; it has no global view of all regions at that tick.
Consequently:

- **`NOT_IN_CANDIDATE_SET` is defined but not emitted by the production loop.** A queried target chunk
  that appears in no record of a given step is classified `NOT_IN_CANDIDATE_SET` by the **offline**
  analysis (see the comment at `RegionEcologyManager.java` L1491-1495) — the reason is *derived*, not
  guessed, but it is not stamped by a production call site.
- **`UNOBSERVABLE` is defined but not emitted by the production loop.** It exists so that a consumer can
  mark a decision the instrumentation genuinely could not observe, rather than silently treating it as
  "not selected".

This follows §7's instruction: "If the scheduler architecture cannot identify why a target chunk was not
selected without semantic changes, document that precise limitation and stop short of fabricating a
reason." Producing a per-step global candidate set would require changing the scheduler (a semantic
change) and is therefore **out of scope**.

## 5. No scheduler policy change

- Cadence (`REGION_STEP`), candidate ranking, budget (`CHUNKS_PER_REGION`), ordering and selection
  policy are untouched.
- The negative-coverage loop (L1496-1507) is observational: it reads `region.getChunks()` and the
  already-computed `selectedChunks`; it does not alter selection.
- `S3BInstrumentationTelemetryTest.schedulerSelectionIsRecordedWithoutTouchingPolicy` asserts the
  schedule is unchanged.

## 6. Tests and fixture

- `src/test/java/com/utdmod/ecology/S3BInstrumentationTelemetryTest.java`
  - `schedulerSelectionIsRecordedWithoutTouchingPolicy`
  - `schedulerNegativeOutcomesAreDistinguishable` (new) — asserts the five `SELECTION_*` outcomes are
    distinct and that a `NOT_SELECTED` record is not confusable with a `SELECTED_SKIPPED` record.
- Smoke fixture (`S3B_TELEMETRY_SMOKE_TEST.jsonl`, event_seq 12-16) demonstrates all five outcomes:
  `SELECTED_EXECUTED`, `SELECTED_SKIPPED` (`chunk_not_loaded`), `NOT_SELECTED`
  (`not_selected_this_step_region_budget`), `NOT_IN_CANDIDATE_SET`
  (`not_in_any_processed_region_candidate_set`) and `UNOBSERVABLE`
  (`selection_decision_not_observable`). The last two are emitted by the fixture/consumer to
  demonstrate the full classification space; they are **not** emitted by the production loop (§4).

## 7. Verdict

Requirement D is **satisfied within the documented architectural limit**: the scheduler decision
(selected+executed / selected+skipped / not selected) is recorded at the real decision boundary with the
exact reason and context, with no policy change; the two outcomes the production architecture cannot
stamp (`NOT_IN_CANDIDATE_SET`, `UNOBSERVABLE`) are defined, documented as an architectural limitation,
and never fabricated.
