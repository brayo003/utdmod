# Performance Report

Evidence classes: **[SRC]** · **[TEST]** · **[INFER]** · **[RUNTIME-UNVERIFIED]**.

> Task Section 8: *"Do not claim performance is acceptable merely because the implementation contains scheduling or caching."* This report therefore separates **structural guarantees** (provable from source) from **runtime cost** (unmeasured — the phase prohibits MSPT/entity-count measurement).

---

## 1. Structural budget (what the design guarantees) [SRC]

| Concern | Guarantee | Mechanism |
|---|---|---|
| Controlled update frequency | One pass per loaded candidate chunk per substrate tick (~every 5 t), inherited from `actuateAll` | the adapter is a registered `FieldActuator`; no additional scheduler |
| No full-world entity scan | The only query is a **chunk-scoped** AABB (`chunkPos.startX..+16`, bottom..topY) | `world.getEntitiesByClass(MobEntity, chunkArea, isAlive)` |
| No repeated interpretation calls per entity | The interpretation is **passed in** on the chunk; the service never calls `InterpretationService.get` | the engine consumes the cached `ChunkInterpretation` — `interpretationLookups` counts chunk passes, not entities |
| No unbounded work | Loop bounded by mobs in one chunk; mask arithmetic is O(1) | `MobConditioningEngine` |
| No unnecessary allocation in steady state | Latch values are 7-bit → boxed `Integer` is JVM-cached; the engine allocates nothing; the chunk box is one `Box` per chunk pass | `Map<UUID,Integer>` with 0..127 values |
| No client-only state | Server-side only | no client packets/classes |
| Modifiers update only on effective change | `setModifier` returns 0 when magnitude within `1e-6` | idempotent write |
| Disabled = zero work | first gate returns before any world access | [TEST] |

---

## 2. Instrumentation present (observational only) [SRC] [TEST]

`MobConditioningMetrics` exposes a snapshot with:

`chunksEvaluated`, `entitiesEvaluated`, `entitiesConditioned`, `profileUpdates`, `stateTransitions`, `modifierApplications`, `modifierRemovals`, `navigationWrites`, `interpretationLookups`, `totalDurationNanos`, `maxDurationNanos`.

These are plain server-thread `long`s (no locking, no allocation). `recordChunk(ns)` also tracks a per-chunk **max duration**. Incrementing a counter never changes conditioning behaviour (purely observational), preserving the project rule that telemetry must not alter field evolution. The accounting is exact and resettable — proven by 5 tests. **[TEST]**

This is precisely the "instrumentation to attribute navigation-recompute rate and per-actuator cost" the audit (Section M.8f) asked for before gameplay validation. It is **present**; it has **not** been read under load (prohibited this phase).

---

## 3. Expected cost shape (inference, not measurement) [INFER]

- Per pass: `O(mobs_in_chunk)` approved-mob checks; for each, `O(1)` mask arithmetic plus at most 3 attribute lookups and, on average, ~0 modifier writes (idempotent) and ~0 nav writes (edge/idle-gated).
- The dominant residual cost is the AABB query itself and per-mob attribute-instance lookups — same order as the previous implementation, but with **far fewer writes** because navigation is no longer written every pass.

---

## 4. What was NOT measured (and why) [RUNTIME-UNVERIFIED]

- **No MSPT / TPS / tick-time measurement.** The phase explicitly prohibits live performance measurement.
- **No entity-count scaling measurement.**
- **No `maxDurationNanos` observation under real substrate conditions.**
- The audit notes it never confirmed live mob-behaviour coupling either; this phase does not claim to have closed that.

Consequently, **performance is not claimed acceptable.** The strongest supportable statement is: *bounded by construction, instrumented, with the principal known churn source (per-pass navigation writes) removed.*

---

## 5. Gate E assessment

| Sub-requirement | Verdict | Basis |
|---|---|---|
| Bounded evaluation | **PASS** | [SRC] chunk-scoped, O(1) per mob |
| No accidental full-world scans | **PASS** | [SRC] only a chunk AABB exists |
| No redundant modifier updates | **PASS (structural)** / **NOT EXERCISED (runtime)** | [SRC] epsilon idempotence; no runtime write-count observed |
| Instrumentation present and meaningful | **PASS** | [SRC] [TEST] counters exist and are exact |
| "Performance is actually acceptable" | **NOT EXERCISED** | requires the prohibited live measurement |

**Gate E = PASS for the implementation-level safeguards, NOT EXERCISED for the runtime-cost claim.** Under the task's rule that a live-measurement-dependent claim cannot be closed in this phase, Gate E is the **weakest critical gate**, which caps the overall verdict at **INCONCLUSIVE** (see `IMPLEMENTATION_REPORT.md` §8 and `KNOWN_LIMITATIONS.md`).
