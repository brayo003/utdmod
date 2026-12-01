# Instrumentation Gap Report — Phase 2.1

Read-only assessment of UTD's observability for a future MAT compatibility test. **No instrumentation was added and no source was modified.**

Classified into: (1) already available, (2) available through existing logs/commands, (3) requires additional instrumentation, (4) requires manual observation.

---

## 0. What exists today (source facts)

| Instrument | Location | Nature |
|---|---|---|
| `MobConditioningMetrics` (counters + `snapshot()`/`reset()`) | `.../mob/MobConditioningMetrics.java` | server-thread plain `long` counters; **populated** by `MobConditioningService` |
| `MobConditioningService.latchSize()` | `.../mob/MobConditioningService.java:79` | public test seam |
| `TickTimeProfiler` (`snapshot()`), exposed | `.../diag/TickTimeProfiler.java:102`; read-out in `.../command/ServerConsoleTestCommands.java:243` | server tick time |
| `InvocationProfiler` | `.../diag/InvocationProfiler.java:90` | per-invocation timing |
| `ExperimentLogger.logActuatorInvocation(...)` | `.../field/FieldActuatorRegistry.java:47-56` | per-actuator outcome + duration |
| `MobConditioningMetrics.snapshot()` read-out | **none found** | — |

> **Key gap:** `MobConditioningMetrics` is **captured in memory but never surfaced** — no command references it (grep for `MobConditioningMetrics` returns only the service and the metrics class itself). The counters therefore exist but are unreadable in a live session without a new command or console hook.

---

## 1. Already available (in-memory, implementation exists)

| Measurement requested (prompt §8) | Supported? | Evidence |
|---|---|---|
| Modifier add/remove counts | **Yes (aggregate)** | `MobConditioningMetrics.addModifierApplications/addModifierRemovals`; incremented at `MobConditioningService.java:260-261` |
| Conditioning transitions | **Yes (aggregate)** | `addStateTransitions`; `MobConditioningService.java:150` (also `profileUpdates`) |
| Navigation write counts | **Yes (aggregate)** | `addNavigationWrites`; `MobConditioningService.java:196,271` |
| Per-pass conditioning cost | **Yes** | `recordChunk(nanos)`; `totalDurationNanos`/`maxDurationNanos`/`chunksEvaluated` |
| Entities evaluated vs conditioned | **Yes** | `addEntitiesEvaluated/addEntitiesConditioned` |
| Entity unload cleanup | **Yes (code-level)** | `ENTITY_UNLOAD` removes latch (`MobConditioningService.java:64-69`); `latchSize()` seam |
| Tick-time impact of conditioning service | **Partial** | per-pass nanos exist; isolation of conditioning cost from total tick requires the profilers below |

---

## 2. Available through existing logs / commands

| Measurement | Path | Notes |
|---|---|---|
| Server tick time | `TickTimeProfiler.snapshot()` read-out via `ServerConsoleTestCommands` | usable for C7 (tick cost) at server granularity |
| Per-actuator invocation outcome + duration | `ExperimentLogger.logActuatorInvocation` (called for every actuator incl. `mob_behavior`) | gives `mob_behavior` outcome + duration per chunk |
| Resource-regeneration timing read-out | `ServerConsoleTestCommands` | unrelated to mobs; shows the pattern for a future mob read-out |
| Neighbourhood snapshots | `/utdexp diag add`, `/utdexp anchor` | area context |

**Gap:** there is **no command that prints `MobConditioningMetrics.snapshot()`**. The mob-specific counters are logged only implicitly (never). See §3.

---

## 3. Requires additional instrumentation (future authorized phase)

| Gap | Why needed | Suggested minimal addition |
|---|---|---|
| **Read-out of `MobConditioningMetrics`** | counters exist but are unreadable at runtime | a console/command hook that prints `MobConditioningMetrics.snapshot()` and `MobConditioningService.latchSize()` |
| **Navigation target changes / policy violations** | only a *count* of writes exists; no detection of a write while a path was active, nor target identity | count + assert `shouldWriteNavigation` precondition; optionally log target deltas |
| **Per-species conditioning counts** | aggregate only; cannot attribute to COW/SHEEP/PIG/ZOMBIE/SKELETON | per-species counters in `MobConditioningMetrics` |
| **Per-entity modifier attribution / leakage detection** | only net add/remove totals; no per-entity lifetime to detect a stuck modifier | per-entity modifier-presence audit at recovery/unload |
| **Band-flip / oscillation detection** | C6 (unexplained AI oscillation) needs transition *rate*, not just count | windowed transition-rate counter |
| **MAT-induced goal/movement change measurement** | UTD cannot see MAT's goals; there is no cross-mod probe | external observation or a MAT-side probe (out of UTD scope) |

These must be added only in a **future authorized implementation phase**; nothing was added here.

---

## 4. Requires manual gameplay observation

| Measurement | Why manual |
|---|---|
| MAT villager goal additions (`VillagerEatItemToHealGoal`, `VillagerSpecificRoleGoal`) | no UTD-visible signal; must be observed in-game |
| Passive flee quality vs L0 | behavioural judgement |
| AI oscillation (visual) | cross-mod behaviour not directly instrumented |
| MAT movement-control effects (`MoveControlMixin`) | ungated and internal to MAT |

---

## 5. Per-question verdict (prompt §8 checklist)

| Question | Verdict |
|---|---|
| Modifier add/remove counts measurable? | **Yes — aggregate, but no read-out surface** |
| Conditioning transitions measurable? | **Yes — aggregate, but no read-out surface** |
| Navigation write counts measurable? | **Yes — aggregate, but no read-out surface** |
| Navigation target changes measurable? | **No — not tracked** |
| Entity unload cleanup measurable? | **Yes — via `latchSize()` seam / code; not a runtime command** |
| Per-species conditioning counts measurable? | **No — not tracked** |
| MAT-induced goal/movement changes measurable? | **No — outside UTD observability** |
| Tick-time impact attributable to conditioning service? | **Partial — per-pass nanos present; proper attribution needs a read-out + isolation** |

---

## 6. Bottom line

UTD already **collects** the core conditioning counters (transitions, modifier add/remove, navigation writes, per-pass duration) but provides **no runtime surface** to read them, and lacks per-species and target-level granularity. A future authorized phase needs a **read-out hook** (minimum) before L0/L1/L2 comparisons can produce the metrics the test plan requires. No instrumentation was added in this phase.
