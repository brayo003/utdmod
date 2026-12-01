# S3-B Observational Instrumentation — Design

Status: IMPLEMENTED. This document describes *how* the §6 telemetry was added, why it is
observation-only, and what it deliberately does **not** touch.

Authoritative task: "S3-B Observational Instrumentation — Implementation and Verification Task"
(§5 Absolute semantic invariance, §6 Required instrumentation, §7 Logging architecture).

---

## 1. Design principle: observe, never influence

The instrumentation is implemented as a **pure observer** layered on the existing opt-in telemetry
subsystem. It reads values that the production decision path has already computed or is about to
consume. It never:

- mutates ecological state,
- consumes, resets or duplicates an accumulator,
- changes a branch condition or threshold,
- reorders execution,
- consumes a random number,
- changes scheduler cadence / ordering / selection,
- adds a world save or changes persistence timing.

Every carrier builder is reached only after the caller resolves the shared gate
`SuccessionTelemetry.enabled()` (identical to `UTDConfig.semanticTelemetryEnabled`). When telemetry
is disabled, no carrier is allocated and no extra world read occurs, so the production path is
byte-for-byte unchanged. This is asserted by `disabledPathAllocatesNothingAndEmitsNothing` and by the
two behavioural-equivalence tests.

---

## 2. Why extend `SemanticTelemetry` instead of a new telemetry system

§7 requires: "Extend the existing event architecture where practical rather than creating an
independent telemetry system." The pre-existing `com.utdmod.replay.SemanticTelemetry` already
provides everything §7 mandates:

| §7 requirement | Provided by (pre-existing) |
|---|---|
| Structured JSONL | `SemanticTelemetry.toJsonLine` / `maybePersist` |
| Explicit schema version | `SemanticTelemetrySchema.VERSION` |
| Deterministic serialization | insertion-ordered `LinkedHashMap` + deterministic serializer |
| Bounded memory | `ArrayDeque` cap `MAX_RECORDS = 50_000`, FIFO drop-oldest |
| Observable drops | `droppedCount()` |
| No blocking tick-thread writes / no unbounded queue | synchronous single-line flush, no queue/thread |
| No silent serialization failures | `persistIoFailures()` counter, exceptions swallowed |
| Shutdown / incomplete sessions | `flushAndClosePersist()` clears the session id |
| No secrets | header flags `contains_player_identity/chat/raw_input = false` |

The S3-B work therefore only **adds** seven event constants (`SemanticTelemetrySchema`) and one
builder host (`com.utdmod.ecology.SuccessionTelemetry`), and inserts call sites at the existing
decision points. `SemanticTelemetry` itself was touched only additively
(`openSessionIfPersisting` / `currentSessionId`, both pre-existing public read-only seams used by the
established Stage-5.1 actuator instrumentation pattern).

### 2.1 Persistence-optional, determinism-safe

The S3-B sink is silent unless `UTDConfig.semanticTelemetryEnabled`. Durable output additionally
requires `UTDConfig.semanticTelemetryPersist`. Both default off. Tests that enable the sink restore
the configuration in `@AfterEach`, and the durable-path tests use `setPersistRootOverride(@TempDir)`
so nothing is written under the repo working tree.

### 2.2 Session-id ordering contract

`openSessionIfPersisting()` is called at the top of the region step (before any record is built) so
the first emitted S3-B record carries the real durable `session_id` rather than `null`. This is the
same ordering contract the Stage-5.1 actuator instrumentation established.

---

## 3. Carrier objects (world-free, testable)

Two mutable carriers are used where the decision spans several statements, so that a record can
capture values at the exact moment they are consumed without capturing them late:

- `SuccessionTelemetry.GroundTrace` — one ground-restoration opportunity (§6.4). Obtained via
  `groundTraceOrNull()` (returns `null` when disabled → zero allocation on the production path).
  Fields include `branch`, `evaluated`, `eligible`, `rejectionReason`, `selectedAction`,
  `intendedBlock`, `attempted`, `accepted`, `preBlock`, `resultingBlock`.
- `SuccessionTelemetry.Awe5Trace` — one AWE-5 actuator invocation (§6.5). Obtained via
  `awe5TraceOrNull()`. Its gate fields are tri-state `Boolean` so `null` distinguishes
  "gate never reached" from a real `false`.

Both builders extract world-free record content and funnel through `SemanticTelemetry.record(...)`.
The decision is a pure function of primitives already in scope, which is what makes the behavioural
equivalence tests meaningful.

---

## 4. Insertion points (smallest practical patch)

| §6 | File | Location | Nature |
|---|---|---|---|
| 6.1 | `RegionEcologyManager.java` | region ladder step (~L1428–1450) and local ladder step (~L1516–1550) | capture `pre` before `SuccessionModel.update`, record the **returned** branch + `post` after |
| 6.2 | `RegionEcologyManager.java` | local step (L1519–1539) | capture own severity, decaying memory, ungated + gated neighbour pressure, active disturbance **before** `consumeFreshDisturbance()` and `decayDisturbance()` |
| 6.3 | `RegionEcologyManager.java` | local step (L1540–1546) | record the exact local support/regeneration values passed to the ladder |
| 6.4 | `RegionEcologyManager.java` | `applySuccessionAction` recovery/settled/growing routes (L1900–1920) + `recordGroundTrace` (L1935–1943) | carrier threaded through the existing restoration helpers; emitted after the mutation attempt |
| 6.5 | `EcologicalVegetationActuator.java` | `actuate` / `actuateInstrumented` (L98–117, L120–259) | carrier set at each gate; emitted in a `finally` so every invocation yields exactly one record |
| 6.6 | `RegionEcologyManager.java` | chunk-selection loop (L1465–1472) | observe `world.isChunkLoaded` result (the existing skip decision) |
| 6.7 | `RegionEcologyManager.java` | `localEcologySnapshot` (L808–832) | observe persisted local ecology state; no new save hook |

No decision expression was rewritten; the captures are adjacent reads.

### 4.1 Critical ordering guarantees

- §6.2: `ownSeverityForLog`, `decayingMemoryForLog`, `preView` are captured **before**
  `local.consumeFreshDisturbance()` and **before** `local.decayDisturbance(...)`, so the recorded
  memory is the pre-decay value and the recorded fresh value is exactly the consumed one.
- §6.1: `regionPre` / `preView` are captured before the model call; the branch is the model's return
  value, never inferred from the delta.
- §6.5: the record is emitted in `finally`, so an exception path still produces exactly one record
  and cannot change the returned `ActuatorOutcome`.

---

## 5. What is intentionally NOT instrumented (NOT_APPLICABLE)

- There is **no** "additional energy contribution" in the current ladder (the active disturbance is
  `fresh + gated`). The fields `additional_contribution` / `additional_source` exist for schema
  stability and are emitted as `null`; they are not fabricated.
- The degradation / mature restoration routes do not evaluate ground restoration, so §6.4 records
  are not emitted there (`NOT_APPLICABLE`), which is the honest representation.
- No async pipeline was introduced because synchronous per-line flush already satisfies §7 without a
  bounded-queue capacity/overflow/shutdown design; adding one would be unnecessary complexity.

---

## 6. Disabled-path / failure-path safety

- Disabled: builders return immediately (`!enabled()`), `groundTraceOrNull()`/`awe5TraceOrNull()`
  return `null`.
- Enabled + serialization/persist failure: `SemanticTelemetry` counts it in `persistIoFailures()` and
  swallows it; no exception reaches the decision path (verified by
  `loggingFailureDoesNotAlterEcologicalDecisions`).
- Overflow: FIFO drop-oldest with `droppedCount()` (verified by
  `S3BInstrumentationQueueOverflowTest`).
- Shutdown: `flushAndClosePersist()` flushes accepted records (verified by
  `shutdownPreservesEveryAcceptedRecord`).

---

## 7. Verdict

The instrumentation is isolated from Rules N/M/R decision semantics: it observes the values those
rules consume but never participates in a decision. Behavioural-equivalence tests reproduce identical
simulation outputs for instrumented vs uninstrumented runs. See
`S3B_INSTRUMENTATION_COVERAGE_MATRIX.md` and `S3B_BEHAVIOURAL_EQUIVALENCE_REPORT.md`.
