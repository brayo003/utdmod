# UTD Forensic Audit — Event Delivery, Live Semantic Telemetry, and Replay Integrity

**Date:** 2026-10-28  
**Branch:** `main` @ `71cdc8875e712b838ddfa55b88f0e2c9638e3411` (working tree dirty; pre-existing user changes preserved)  
**Scope:** Five hypotheses only. Production coefficients / field equations unchanged.

---

## Phase 0 — Evidence matrix (pre-fix)

| Hypothesis | Relevant production path | Existing tests | Evidence needed | Initial status |
|---|---|---|---|---|
| H1 Impulse stranded outside scheduler | `addInstantaneousImpulse` → `TensionServerTick.tickSubstrate` keys from `substrateStates` only; forestry neighbor enqueue without state | Sleep / modal impulse unit tests; no virgin-chunk scheduling test | Trace enqueue vs candidate set; virgin + neighbor cases | Suspected defect |
| H2 Snapshots without live perturbation records | `SemanticTelemetry.recordFieldSnapshot` in `ChunkTensionData`; `recordPerturbation` only in `OfflineFieldReplay` | `LiveSemanticTelemetryWiringTest` (snapshots only) | Production call sites of `recordPerturbation` | Suspected defect |
| H3 Mixed-phase snapshots | Snapshot inside substrate apply loop, before modal `integrateStep` | Offline fidelity; no phase assertion | Order in `integrateAllSubstrateStates` vs offline | Suspected defect |
| H4 Negative / malformed replay ticks | `OfflineFieldReplay` loop `tick=0..end` with `while tick==event.tick`; regex fixture loader | Determinism / fixtures; no negative-tick test | Negative tick + later valid event | Suspected defect |
| H5 Persistence + buffer cost | In-memory `ArrayList` + `remove(0)`; checklist claims export; no persist API | Overflow size check only | Persist path; overflow observability; deque cost | Suspected defect |

### Files inspected

- `TensionServerTick`, `ChunkTensionData`, `ChunkTensionManager`, `ResearchPerturbationBridge`, `AspectContributionTable`
- `SemanticTelemetry`, `SemanticFieldSnapshot`, `OfflineFieldReplay`, `SemanticReplayFixtureLoader`, `SemanticReplayEvent`, `EventProvenance`
- `TensionEvents`, `SubstrateEventSink`, `RitualBlock`, `ExperimentLogger`, `UTDConfig`
- Contracts: `UTD_LIVE_TELEMETRY_VALIDATION_CHECKLIST.md`, field Stage D/E reports, `CONTROLLED_EXPERIMENT_DESIGN.md`, post-audit implementation report

---

## Verdicts

| # | Hypothesis | Verdict | Severity |
|---|---|---|---|
| 1 | Impulses queued for chunks never integrated | **CONFIRMED DEFECT** (fixed) | High — silent field miss on virgin/neighbor chunks |
| 2 | Live telemetry snapshots without perturbation events | **CONFIRMED DEFECT** (fixed) | High — live stream uninterpretable |
| 3 | Snapshots mix substrate/modal phases | **CONFIRMED DEFECT** (fixed) | Medium — misleading aspect values vs A/M/D |
| 4 | Negative/malformed ticks stall or omit events | **CONFIRMED DEFECT** (fixed) | High — one negative tick blocked all later events |
| 5 | Telemetry not durable; `ArrayList.remove(0)` cost | **PARTIALLY CONFIRMED** (fixed where confirmed) | Medium — retrieval gap; overflow O(n) |

---

## H1 — Impulse delivery and chunk scheduling

### Evidence (source-proven)

1. `TensionServerTick.tickSubstrate` selected candidates exclusively from `getSubstrateStatesView().keySet()` (loaded only).
2. `addInstantaneousImpulse` only `merge`d into `instantaneousImpulses` — **no** substrate creation.
3. `ChunkTensionManager.addForestryTension` enqueued cardinal neighbors the same way.
4. `CONTROLLED_EXPERIMENT_DESIGN.md` already documented that virgin chunks miss `loadedSubstrateChunks` without `getOrCreateSubstrateState`.

### Root cause

Scheduler membership ≠ impulse map membership. Events could enqueue work that never entered `integrateAllSubstrateStates`, so impulses never consumed (stranded until prune or forever).

### Fix

- `ChunkTensionData.addInstantaneousImpulse` / `addModalContribution` call `getOrCreateSubstrateState(pos)` (lazy creation on event touch).
- `collectLoadedIntegrationCandidates` helper; `TensionServerTick` uses it.
- Pending impulses remain **transient** (not in NBT) — save between enqueue and integrate still drops them (documented limitation).

### Tests

`ImpulseSchedulingContractTest` (7): virgin chunk, forestry neighbors, accumulation, exactly-once, no spurious init, NBT lifecycle, unloaded predicate.

---

## H2 — Live semantic telemetry completeness

### Evidence

- `recordPerturbation` call sites: **only** `OfflineFieldReplay` (pre-fix).
- Live path recorded field snapshots when enabled, but production events went to `ExperimentLogger` / `PerturbationRecorder` only.
- Disabled path: boolean gate only (no meaningful work) — confirmed OK.

### Root cause

Missing semantic event boundary on the production bridge.

### Fix

- Single boundary: `ResearchPerturbationBridge.recordLiveSemanticPerturbation` after successful apply in local/mining/forestry/combat paths.
- Provenance `LIVE_UTD`; aspects included only when `modalEnabled`.
- Forestry: **one** origin-chunk semantic event (neighbors are field effects, not duplicate observed events).
- Correlation: same `TensionTraceClock` tick + `chunk_x/z` + `event_type`/`source_id`. **Not** a causal event-id graph; same-tick multi-event ambiguity remains.

### Tests

`LiveSemanticTelemetryCompletenessTest` (5).

---

## H3 — Snapshot timing / phase consistency

### Evidence

Pre-fix live order: write next substrate → **snapshot (modal pre-step)** → modal `integrateStep`.  
Offline order: substrate step → modal step → snapshot. Mixed-phase live snapshots were accidental relative to offline contract.

### Fix

Move semantic snapshot after modal pass. Emit `integration_phase=post_substrate_post_modal` on every snapshot map. Legacy label `post_substrate_pre_modal` retained for tests/diagnostics only.

### Tests

`SemanticSnapshotPhaseTest` (3).

---

## H4 — Offline replay event processing

### Evidence

Loop started at `tick=0`. Sorted negative-tick events kept `eventIdx` stuck: `while (sorted[eventIdx].tick == tick)` never advanced → **all later events skipped**. Beyond-horizon and out-of-grid events left unaccounted while `Result` still looked “successful”.

### Fix

- Partition: reject negative tick / non-finite magnitude; exclude `tick > totalTicks`; spatial out-of-grid → rejected with reason.
- `Result` fields: `inputEventCount`, `processedEventCount`, `rejectedEventCount`, `excludedBeyondHorizonCount`, `rejectionReasons`, `allEventsAccountedFor()`.
- Fixture loader: require `tick`; reject non-finite magnitudes/aspects at parse.

### Tests

`OfflineReplayEventAccountingTest` (10). Existing valid fixtures / fidelity tests preserved.

---

## H5 — Persistence and buffer performance

### Evidence

- Buffer was `ArrayList` + `remove(0)` (O(n) per overflow).
- No durable semantic JSONL; checklist “export SemanticTelemetry snapshot” had no production export path (only in-memory `snapshot()`).
- ExperimentLogger JSONL is a separate system of truth.

### Fix

- `ArrayDeque` + `pollFirst`; `droppedCount()` observable.
- Opt-in `semantic_telemetry_persist=true` → `utd_logs/semantic_telemetry/<session>/semantic.jsonl`.
- Flush/close on server stop; I/O failures counted, never abort simulation.
- Bounded stress: 5k appends in unit test (not a live TPS claim).

### Tests

`SemanticTelemetryBufferTest` (4).

---

## Changed production files (why)

| File | Why |
|---|---|
| `ChunkTensionData.java` | Lazy state on impulse/modal; snapshot after modal; candidate helper |
| `TensionServerTick.java` | Use candidate helper |
| `ResearchPerturbationBridge.java` | Live semantic perturbation boundary |
| `SemanticTelemetry.java` | Deque, overflow count, optional JSONL persist |
| `SemanticFieldSnapshot.java` | `integration_phase` |
| `OfflineFieldReplay.java` | Event accounting / rejection policy |
| `SemanticReplayFixtureLoader.java` | Stricter parse validation |
| `UTDConfig.java` / `utd-mod-config.properties` / `UTDMod.java` | Persist flag + shutdown flush |

**No coefficient / equation / threshold changes.**

---

## Remaining limitations

- Full `integrateAllSubstrateStates` still needs live `ServerWorld` (`isChunkLoaded`); offline tests prove scheduling preconditions + equations separately.
- Pending impulses not persisted across save/reload (documented as intentional; survive chunk save/load, lost only on server shutdown).
- Live Minecraft session not executed in this audit.
- Semantic ↔ ExperimentLogger dual streams remain; correlate by tick/chunk/eventId, not shared event UUID or causality graph.
- Persist path does sync flush on record (opt-in only); not claimed zero-cost under region load.
- THERMAL/HYDROLOGICAL still inactive.

---

## Post-Finalization Updates (2026-10-28)

After the finalization pass, one additional correctness gap was resolved:

### Event Identity Disambiguation

**Issue:** Same-tick same-chunk events could not be distinguished in SemanticTelemetry (only tick/chunk/type/source_id correlation).

**Fix:** Added `eventId` field (UUID) to `SemanticReplayEvent` and propagated from `SubstratePerturbation` through production paths. Updated `SemanticTelemetry.recordPerturbation` to include `event_id` in output.

**Files:** `SemanticReplayEvent.java`, `SemanticTelemetry.java`, `ResearchPerturbationBridge.java`, `ScenarioCatalog.java`

**Tests:** `EventIdentityDisambiguationTest` (9 tests)

**Status:** **RESOLVED** — event identity now unambiguous.

---

## Related docs

- `UTD_LIVE_TELEMETRY_VALIDATION_CHECKLIST.md` (updated workflow)
- `UTD_FORENSIC_AUDIT_TEST_RESULTS.md` (commands + counts)
