# Instrumentation Implementation Report
## Phase 2.2 Gate D

---

## Existing metrics architecture (unchanged)

`com.utdmod.mob.MobConditioningMetrics` — static atomic-counter class.
Provides `snapshot()` returning an immutable `MobConditioningMetrics.Snapshot` record.

Counters accumulated by `MobConditioningService`:
- `addEntitiesEvaluated(n)` — called per chunk scan
- `addEntitiesConditioned(n)` — called per chunk scan
- `addStateTransitions(n)` — called per chunk scan
- `addModifierApplications(n)` — called per attribute modifier application
- `addModifierRemovals(n)` — called per attribute modifier removal
- `addNavigationWrites(1)` — called per navigation write
- `addInterpretationLookups(1)` — called per semantic interpretation call
- `recordChunk(nanos)` — records per-chunk duration; updates total and max

`MobConditioningService.latchSize()` — returns current size of the hysteresis latch (number of entity UUIDs currently conditioned).

`MobConditioningMetrics.reset()` — zeroes all counters without touching the latch.

---

## New diagnostic read-out: MobConditioningDiagnostics

**File:** `src/main/java/com/utdmod/command/MobConditioningDiagnostics.java`
**Registration:** `UTDMod.java:72` — `com.utdmod.command.MobConditioningDiagnostics.register();`

### Command interface
```
/utdmobdiag              — full snapshot (default)
/utdmobdiag snapshot     — full snapshot
/utdmobdiag latency      — timing view (total, avg per chunk, max)
/utdmobdiag latch        — current latch size only
/utdmobdiag reset        — zero observational counters (latch untouched)
```

### Design constraints satisfied
1. Reads existing snapshot only — NO second accumulator introduced ✅
2. No per-tick logging ✅
3. No entity iteration — reads counters only ✅
4. Does not change conditioning decisions ✅
5. Does not change actuator cadence ✅
6. Does not change navigation policy ✅
7. Safe to call repeatedly — snapshot() returns immutable copy each time ✅
8. Server-side only — uses ServerCommandSource, no client entrypoint ✅

### Example output (snapshot command)
```
[UTD MobDiag] conditioning_enabled=true latch=12
[UTD MobDiag] chunks=48 entitiesEvaluated=312 entitiesConditioned=47
[UTD MobDiag] transitions=23 profileUpdates=0 modifierApps=47 modifierRemovals=5
[UTD MobDiag] navigationWrites=18 interpretationLookups=48
[UTD MobDiag] totalMillis=14 maxMillis=3
```

### Example output (latency command)
```
[UTD MobDiag] chunks=48 totalMillis=14 avgMicrosPerChunk=291 maxMillis=3
```

### Example output (latch command)
```
[UTD MobDiag] latchSize=12
```

### Example output (reset command)
```
[UTD MobDiag] counters reset (observational only; latch untouched)
```

---

## Metrics coverage

| Required metric | Source | Available? |
|---|---|---|
| Entities evaluated | MobConditioningMetrics.entitiesEvaluated() | YES |
| Entities conditioned | MobConditioningMetrics.entitiesConditioned() | YES |
| State transitions | MobConditioningMetrics.stateTransitions() | YES |
| Modifier applications | MobConditioningMetrics.modifierApplications() | YES |
| Modifier removals | MobConditioningMetrics.modifierRemovals() | YES |
| Navigation writes | MobConditioningMetrics.navigationWrites() | YES |
| Interpretation lookups | MobConditioningMetrics.interpretationLookups() | YES |
| Chunks evaluated | MobConditioningMetrics.chunksEvaluated() | YES |
| Total duration | MobConditioningMetrics.totalDurationNanos() | YES |
| Maximum duration | MobConditioningMetrics.maxDurationNanos() | YES |
| Current latch size | MobConditioningService.latchSize() | YES |
| Per-species counters | Not present in MobConditioningMetrics | NOT EXERCISED — not added; would require execution-path change |

All 11 required metrics exposed. Per-species counters are NOT present in the existing snapshot; they were not added, in compliance with Gate D rule 10.

---

## Performance considerations
- `snapshot()` copies 10 AtomicLong values — negligible cost.
- `latchSize()` reads a concurrent collection size — O(1) or O(n) depending on ConcurrentHashMap implementation, but called only on command invocation, never per-tick.
- Command is not registered on a timer or scheduler — fires only on explicit invocation.

## Known measurement limitations
- Counters are cumulative since last reset; they do not distinguish between multiple test runs without an explicit `/utdmobdiag reset`.
- `maxDurationNanos` is a running maximum — it reflects the worst observed chunk duration since last reset, not the current tick's performance.
- `latchSize` reflects the live state at the moment of the command call; it may change between command invocation and display.
- Per-species breakdowns are not available without adding a second accumulator, which is prohibited by Gate D rule 9.
- Runtime evidence cannot be collected until Phase 2.3 is separately authorized.

---

## Test coverage
Existing tests: `MobConditioningMetricsTest.java` and `MobConditioningServiceTest.java` exercise:
- Zero-state snapshot correctness
- Accumulation of all counters
- Negative/zero input rejection
- Reset behaviour
- Snapshot immutability (successive snapshots are independent)

The diagnostic command itself does not have dedicated unit tests (requires a live ServerCommandSource). Its correctness is verified by inspection: it reads the same snapshot methods exercised by the existing unit tests.

Build result: **PASS** — all tests executed, no failures.
