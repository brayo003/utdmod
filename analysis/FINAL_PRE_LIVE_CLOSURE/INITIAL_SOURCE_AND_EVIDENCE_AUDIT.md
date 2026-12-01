# INITIAL_SOURCE_AND_EVIDENCE_AUDIT

Programme: `POST_G_COMPLETION_PROGRAMME — Final Engineering Closure`
Evidence directory: `analysis/FINAL_PRE_LIVE_CLOSURE/`
Baseline HEAD: `6a997755b235f5bd84590bc8d583b8cd8560973e` (branch `main`), captured 2026-11-21.
Tag legend: `[SRC]` verified in current production source, `[TEST]` verified by an automated test,
`[MEASURED]` executed measurement, `[INFER]` architectural inference, `[BLOCKED]` dependent on an
owner decision, `[RUNTIME-UNVERIFIED]` requires the separate live campaign.

This audit reconstructs the **current** production architecture from source. Historical reports are
treated as historical evidence, not proof that a path is unchanged.

---

## 1. Preserved baseline (PRE-01)

`[SRC]` Captured before any change (`BASELINE_*.txt`): HEAD `6a99775`, branch `main`,
**10 staged** changes, **188 unstaged** changes, **9202 untracked** files — all pre-existing. No
`git reset/clean/stash/checkout/branch/commit/push` performed at any point.

---

## 2. Production per-tick execution flow

`[SRC]` Single server tick hook: `TensionServerTick.onEndServerTick`
(`src/main/java/com/utdmod/core/TensionServerTick.java:144`), registered at
`TensionServerTick.register()` (line 122-127) via `ServerTickEvents.END_SERVER_TICK`.

| Cadence | Work | Source |
|---------|------|--------|
| every 1 tick | player movement → substrate impulses; `TensionManager.recompute` (arithmetic only, no scan); wraith spawn; serpent spawn; `StormManager.tick`; `ResearchObserver.tick`; `ExperimentTelemetry.tick` | `TensionServerTick.java:152-262` |
| every 5 ticks | `tickSubstrate` → collect candidates, PDE integrate, `InterpretationService.interpretWorld`, per-chunk actuators, chunk-state transitions | `TensionServerTick.java:162-164, 276-318` |
| every 20 ticks | `RegionManager.refresh`; player region events; field summary; client sync | `TensionServerTick.java:167-169, 186-188, 228-252` |
| every 200 ticks | `RegionDiagnosticsManager.refresh` | `TensionServerTick.java:181-183` |
| every ~6000 ticks | `ChunkTensionData.pruneInactive(45min)` | `TensionServerTick.java:314-316` |
| every 4 ticks | `RegionEcologyManager` steps 1 region (separate hook) | `RegionEcologyManager.java:404,1325` |

---

## 3. Subsystem reconstruction — what exists vs. what is wired

### 3.1 Substrate state store — `ChunkTensionData` `[SRC]`
`src/main/java/com/utdmod/tension/ChunkTensionData.java`. Map key `ChunkPos` → `SubstrateState`
inside `SubstrateMutationBoundary` (`HashMap`). Exposed via `getSubstrateStatesView()` (unmodifiable
map) and `positionSnapshot()` (`new LinkedHashSet<>(states.keySet())`).
- **Retention today:** TTL pruning only — `pruneInactive(timeoutMs)` (lines ~877-921), default 45
  min, extended for high-tension/contaminated chunks, called every ~5 min.
- **No explicit active/dormant/expired/archived lifecycle, no cardinality cap, no archival.**
  → **A5 (PRE-02/03) is UNMET.**

### 3.2 Substrate integration — `TensionManager` + `tickSubstrate` `[SRC]`
`TensionManager.recompute()` is arithmetic aggregation over running sums (`TensionManager.java:126-153`)
— **bounded**. The real integration is `ChunkTensionData.integrateAllSubstrateStates(sw, candidates)`
driven by `collectLoadedIntegrationCandidates(...)` which iterates `positionSnapshot()` and filters
by loaded (`TensionServerTick.java:281-290`). **The candidate collection scans every retained state
each 5-tick epoch** — the A7 "per-tick work proportional to retained state count" pattern.

### 3.3 Dirty integration queue — `DirtyIntegrationQueue` `[SRC]`
`src/main/java/com/utdmod/tension/DirtyIntegrationQueue.java:34-141`. A complete, tested,
mutation-boundary-driven dirty set (`positions()`, `entries()`, `drain()`). **Its own class
documentation states it is "observability and design" and is NOT consumed by the production
integration path** (lines 23-27). → **B (PRE-12) is UNMET and `[BLOCKED]` pending OD-02.**

### 3.4 Interpretation — `InterpretationService` `[SRC]`
`src/main/java/com/utdmod/interpretation/InterpretationService.java:24-73`. `interpretWorld`
**iterates every retained substrate state** (`getSubstrateStatesView().entrySet()`, line 28) and
snapshot-copies each, then interprets only the loaded `positions`. Called every 5 ticks from
`TensionServerTick.java:293`. → **A7.2 (PRE-07) is UNMET.**

### 3.5 Region graph rebuild — `RegionManager.refresh` + `RegionDiscoveryJob` `[SRC]`
`RegionManager.refresh` (`RegionManager.java:390-415`) already holds an in-flight
`RegionDiscoveryJob` across ticks and steps it with `job.step(discoveryNodeBudget, discoveryEdgeBudget)`
(default 4096 nodes / 16384 edges), retaining the previous published snapshot on non-completion and
committing atomically when complete (`:399-414`). `runToCompletion()` exists in
`RegionDiscoveryJob` but **is not called by production**.
- **Finding:** Workstream D's *stated* target ("refresh currently invokes runToCompletion") is
  **STALE** — the bounded resumable wiring already exists (delivered by POST_G C1).
- **Residual unbounded scan:** `captureDiscoverySnapshot` (`RegionManager.java:478-514`) iterates
  **every retained substrate state** (`substrateView.entrySet()`, line 496) each time a new job
  starts. → the BFS is bounded but the snapshot capture is a full-state traversal.

### 3.6 Region diagnostics — `RegionDiagnosticsManager` `[SRC]`
`src/main/java/com/utdmod/core/RegionDiagnosticsManager.java:105-151`. `refresh` `CACHE.clear()` then
**iterates every retained substrate state** (line 114) to rebuild 8×8 aggregates synchronously.
Called every 200 ticks (`TensionServerTick.java:181-183`). → **A7.3 (PRE-08) is UNMET.**

### 3.7 Wraith spawning — `tickWraithSpawns` `[SRC]`
`TensionServerTick.java:481-559`. Per-tick evaluation is bounded to `WRAITH_SCAN_BUDGET = 64` via a
cursor (lines 509-530). **But the candidate list refresh every `WRAITH_CANDIDATE_REFRESH_TICKS = 400`
ticks calls `collectWraithCandidates` (line 548-559) which iterates every retained substrate state.**
→ **A7.1 (PRE-06) is PARTIALLY MET:** per-tick bounded; the 400-tick refresh remains a full-state
scan (the programme forbids declaring this "fixed" merely because it is infrequent).

### 3.8 Spatial ecology — `RegionEcologyManager` `[SRC]`
`RegionEcologyManager` steps one region per 4 ticks and selects a bounded `CHUNKS_PER_REGION = 2`
chunks per step via a cycle-equivalent `RegionSelectionCursor`. **Already bounded.**

### 3.9 Scheduler / budgets `[SRC]`
There is **no global scheduler-budget architecture.** Each subsystem carries its own local cadence
and (sometimes) local limit (wraith 64, region 4096/16384, ecology 1 region/4t). There is no unified
work-unit model, aggregate per-tick budget, backlog/deferral accounting, fairness/starvation policy,
or per-subsystem work observability. → **A6 (PRE-04/05) is UNMET.**

### 3.10 Endogenous coupling — `EndogenousCoupling` `[SRC]`
Applied inside `ChunkTensionData.computeNextSubstrateState` (~line 806) during integration; samples
ecology via a provider installed by `RegionEcologyManager`. Bounded (per integrated chunk).

### 3.11 Actuators — `FieldActuatorRegistry` / `MobBehaviorActuator` `[SRC]`
`FieldActuatorRegistry.actuateAll` is called per interpreted chunk (`TensionServerTick.java:297-301`),
iterating 8 registered actuators. `MobBehaviorActuator` forwards to a bounded `MobConditioningService`
(no full entity scan). Mob conditioning default remains OFF.

---

## 4. Unbounded-traversal inventory (A7 input)

| # | Location | Frequency | Cardinality | Bound | Class |
|---|----------|-----------|-------------|-------|-------|
| 1 | `InterpretationService.interpretWorld` `:28` | 5t | all retained states | none | recurring |
| 2 | `RegionDiagnosticsManager.refresh` `:114` | 200t | all retained states | none | recurring |
| 3 | `collectWraithCandidates` `TensionServerTick:548-559` | 400t | all retained states | none | recurring |
| 4 | `RegionManager.captureDiscoverySnapshot` `:496` | on job start (~20t) | all retained states | none | recurring |
| 5 | `collectLoadedIntegrationCandidates` (integration candidate set) | 5t | all retained states | none | recurring |
| 6 | `TensionManager.triggerWraith/SerpentEvent` `:222,254` | rare spawn | all retained states | none | event |
| 7 | `ChunkTensionData.pruneInactive` `:877` | 5 min | all retained states | cadence only | periodic |
| 8 | `ResearchObserver.tick` / `ExperimentTelemetry.tick` | 1t | active positions | none | recurring |

No production path force-loads chunks (`[SRC]`, `isChunkLoaded` guards throughout).

---

## 5. Owner decisions still unresolved

| OD | Subject | Status in tree |
|----|---------|----------------|
| OD-01 | MSPT threshold at a loaded-region count | **UNRESOLVED** — no authoritative decision record; historical "2 ms @256" must NOT be adopted unapproved. `[BLOCKED]` |
| OD-02 | Dirty-integration divergence tolerance | **UNRESOLVED** — production switch must not happen without approval. `[BLOCKED]` |
| OD-04 | Region atomic publication | DECIDED + implemented (published snapshot retained until commit). `[SRC]` |
| OD-06 | Mob conditioning exposure | OPEN; default remains off. |
| OD-09 | AWE-3 historical guard | disposition required (proposal only). |
| OD-10 | AWE-8 preservation anomaly | investigation required (proposal only). |
| OD-01 / OD-10 records | authoritative definitions | **NOT RECOVERED** — require owner clarification; must not be reconstructed. |

---

## 6. Stale historical findings (corrected by this audit)

1. "`RegionManager.refresh()` invokes `runToCompletion()` synchronously" — **STALE**. Production
   already uses the resumable bounded `RegionDiscoveryJob.step()`. `[SRC]`
2. "Wraith spawning iterates all substrate states every tick" — **partially stale**. The per-tick
   path is bounded to 64; only the 400-tick candidate refresh is a full-state scan. `[SRC]`
3. `DirtyIntegrationQueue` exists but is **not** consumed by production — confirmed. `[SRC]`

---

## 7. Test coverage of the audited paths

`[TEST]` Existing relevant suites (under `src/test/java/com/utdmod/...`):
`RegionDiscoveryBoundedWorkTest`, `RegionDiscoveryJobTest`, `RegionIdentityTest`,
`RegionRestorationTest`, `RegionPersistentStateTest`, `DirtyIntegrationQueueTest`,
`InterpretationEngineTest`, `ModalInterpretationEngineTest`, `WraithSpawnBoundingTest`,
`SpawnProbabilityTest`, `RegionEcologyManagerTest`, `RegionEcologyLocalLifecycleTest`,
`EcologicalEndogenousCouplingTest`, `RegionEcologyPersistentRetentionTest`,
`MobBehaviorActuatorTest`, `EcologicalVegetationActuatorTest`, `ResourceRegenerationActuatorTest`,
`EndogenousCouplingTest`, `SubstrateStateEndogenousTest`, `ChunkTensionPersistenceTest`,
`ChunkTensionTtlPersistenceTest`, `IncrementalGlobalMetricsTest`.

**Gaps:** no dedicated test asserts that interpretation, diagnostics or the wraith candidate refresh
are *bounded*; no scheduler-budget test exists; no retention-lifecycle test exists.

---

## 8. Audit verdict

| Area | Status |
|------|--------|
| Substrate state lifecycle / cardinality (A5) | NotImplemented — retention TTL only |
| Global scheduler budgets (A6) | NotImplemented |
| Wraith full-state scan (A7.1) | Partial — per-tick bounded; 400t refresh unbounded |
| Interpretation full-state scan (A7.2) | NotImplemented — `[BLOCKED]` on B/C |
| Diagnostics full-state scan (A7.3) | NotImplemented |
| Dirty-queue production wiring (B) | NotImplemented — `[BLOCKED]` on OD-02 |
| Completed-epoch interpretation (C) | NotImplemented — depends on B |
| Resumable region rebuild wiring (D) | **Already implemented** — differential verification outstanding |
| Execution contracts (A8) | Documentation outstanding |
| AWE-8 scale campaign (P) | Re-run outstanding |

**Do not implement a subsystem that already satisfies its requirement.** D is already wired;
everything else except D requires implementation, evidence, or an owner decision.
