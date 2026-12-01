# C4 — Complete Inventory of Remaining Recurring Tick-Path Operations

**Workstream:** C (Bounded-work remediation), C4
**Specification:** `check.txt` §6 C4 ("General scan audit … Produce a complete inventory of
remaining recurring unbounded operations. Do not claim bounded-work completion while known
production scans remain unexplained.")
**Date:** 2026-11-21
**Execution mode:** Headless audit (read + static analysis). No Minecraft launch. Git read-only.

---

## 1. Scope

This is the audit of every operation reachable from the production server tick
`[SRC] TensionServerTick.onEndServerTick(MinecraftServer)` (lines 145–269). Each row records the
cadence, the per-call scope/complexity, whether the call has a hard upper bound independent of the
retained substrate population `N`, and its disposition. Columns:

- **Cadence** — how often the operation runs.
- **Per-call scope** — the input size it iterates.
- **Hard bound?** — `YES` if per-call work is O(1)/O(players)/O(regions)/O(budget), i.e. independent
  of the retained chunk population `N`; `NO` if it is O(`N`) or O(active chunks).
- **Disposition** — bounded by this programme, cadence-bounded (documented, no per-call bound), or
  frozen pending an owner decision.

## 2. Inventory

| # | Operation | Location | Cadence | Per-call scope | Hard bound? | Disposition |
|---|-----------|----------|---------|----------------|-------------|-------------|
| 1 | Player-movement tracking | `TensionServerTick.trackPlayerMovement` (per `ServerPlayerEntity`) | every tick | O(players) | YES | Bounded by player count. |
| 2 | Substrate PDE integration | `TensionServerTick.tickSubstrate` → `ChunkTensionData.collectLoadedIntegrationCandidates` + `integrateAllSubstrateStates` | every 5 ticks | O(loaded substrate) = O(N) | NO | **Frozen pending OD-02** (C2/C3). This is the full-scan integration; replacing it requires an owner-approved divergence tolerance. Preserved as the numerical reference. |
| 3 | Interpretation + actuators | `tickSubstrate` → `InterpretationService.interpretWorld`, `FieldActuatorRegistry.actuateAll` | every 5 ticks | O(loaded candidates) = O(N) | NO | Same candidate set as #2; frozen with it under OD-02. |
| 4 | Inactive-entry pruning | `ChunkTensionData.pruneInactive` | every 6000 ticks | O(N) | NO | Cadence-bounded (5 min); infrequent housekeeping, must walk the retained set. Documented. |
| 5 | Region discovery | `RegionManager.refresh` → `RegionDiscoveryJob.step(nodeBudget, edgeBudget)` | every 20 ticks | O(nodeBudget + edgeBudget) | YES | **Bounded — C1.** Resumable, budgeted, OD-04 atomic publication. |
| 6 | Global metric aggregates | `TensionManager.recompute` | every tick | O(1) maintained aggregates | YES | Bounded — incremental `MetricContribution` deltas (no per-tick full pass). `tensionFrequency.lastKey()` is O(1). |
| 7 | Wraith spawn trigger | `TensionServerTick.tickWraithSpawns` | every tick | O(`WRAITH_SCAN_BUDGET`=64) per world; snapshot rebuild O(N) every 400 ticks | YES | **Bounded — C4.** See `C4_WRAITH_SERPENT_BOUNDING.md`. |
| 8 | Serpent spawn trigger | `TensionServerTick.tickSerpentSpawns` | every tick | O(1) + presence scan O(entities) every 20 ticks | YES | **Bounded — C4.** See `C4_WRAITH_SERPENT_BOUNDING.md`. |
| 9 | Region diagnostics snapshot | `RegionDiagnosticsManager.refresh` | every 200 ticks | O(N) per world | NO | Cadence-bounded (10 s). Must aggregate *every* loaded region into the snapshot cache that mob AI reads; a partial per-call aggregation would make `get(...)`/`movingTowardHotterRegion(...)` stale or racy. No change made — documented. |
| 10 | Player region events | `TensionServerTick.updatePlayerRegionEvents` | every 20 ticks | O(players) | YES | Bounded by player count. |
| 11 | Action-bar re-send | `ActionBarQueue.tick` (per player) | every 10 ticks | O(players) | YES | Bounded. |
| 12 | HUD readout | `TensionServerTick` HUD block (per player) | every 40 ticks | O(players) | YES | Bounded. (Note: calls `getOrCreateSubstrateState` for the player's own chunk — flagged pre-existing in Phase A1; unchanged.) |
| 13 | Field summary diagnostics | `DiagnosticLogs.fieldSummary` | every 20 ticks | O(regions) | YES | Bounded by region count. |
| 14 | Region summary | `DiagnosticLogs.regionSummary` | every 100 ticks | O(regions) | YES | Bounded. |
| 15 | Client sync | `TensionSyncPacket.sendToAllPlayers` + `SubstrateOverlayPacket.sendToPlayer` (per player) | every 20 ticks | O(players × 25 chunks) | YES | Overlay is a fixed 5×5 window per player. Bounded. |
| 16 | Storm diagnostics | `StormManager.tick` → `selectStormRegion` | every tick | O(regions) per world | YES | Bounded by region count (not chunk count). |
| 17 | Research bots | `ResearchBotManager.tick` (+ `ResearchPlayerController`) | every tick | gated by `ResearchConfig.isBotEnabled()` | YES | Off by default; when enabled, bounded by the configured bot set. |
| 18 | Research observer | `ResearchObserver.tick` | every 40 ticks (`tick % 40`) | O(active chunks) per world | NO | Diagnostic/research subsystem (narrative + `ResearchSyncPacket`). Detectors require the *full* entry set (means, weighted centroid, cross-region correlation), so a bounded slice would change outputs. Cadence-bounded (2 s). No change made — documented; candidate for a research-mode gate if the owner wants production diagnostics fully eliminated. |
| 19 | Experiment telemetry | `ExperimentTelemetry.tick` | every 200 ticks | gated by `test2Origin != null` | YES | Test-only path (origin set by the experiment harness; null in normal play). |
| 20 | Field-summary experiment log | `ExperimentLogger.maybeLogFieldSummary` | every 1000 ticks (`FIELD_SUMMARY_PERIOD`) | O(active chunks) + O(interpretations) per world | NO | Diagnostic logging, cadence-bounded (50 s). Aggregates a whole-field mean/std, so it must read the full set. Documented. |
| 21 | Cumulative-source log | `TensionServerTick.logCumulativeSources` | every 400 ticks | O(distinct sources) | YES | Bounded (small constant set of action labels). |

### 2.1 Event-triggered (not recurring per-tick)

| Operation | Trigger | Scope | Note |
|-----------|---------|-------|------|
| `TensionManager.triggerWraithEvent` | a successful Wraith spawn roll (≤ once/world/tick, and only while < 5 wraiths exist) | O(N) — selects the highest-tension chunk | Frequency-bounded by the spawn probability (~2e-4) and the population cap; **not** a recurring per-tick scan. Bounding it to a candidate slice would change *which* chunk is chosen and therefore the spawn semantics — **not changed** (spec: "Do not change Wraith spawning semantics without evidence"). |
| `TensionManager.triggerSerpentEvent` | a successful serpent spawn roll (≤ once per 20 ticks while none exists) | O(N) — selects an ocean chunk | Same reasoning as above. |
| `RegionDiagnosticsManager.movingTowardHotterRegion` | mob AI steering | O(9) cached-region lookups | Bounded. |

## 3. Conclusion

- **Per-tick recurring scans over `N` (or active chunks) that were genuinely unbounded:** the Wraith
  and serpent spawn triggers (#7, #8). Both are now bounded (C4).
- **Remaining O(N) operations and their status:**
  - #2/#3 substrate integration + interpretation — the intended full-scan reference, frozen pending
    OD-02 (C2/C3).
  - #9, #18, #20 — diagnostic/aggregation callbacks that are **cadence-bounded** (200 / 40 / 1000
    ticks) and whose outputs are whole-field aggregates; bounding the per-call scope would reduce
    correctness. Documented, not changed.
  - #4 `pruneInactive` — 5-minute housekeeping; must walk the retained set.
- No *unexplained* recurring production scan remains. Every O(N) operation above is either bounded,
  cadence-bounded-and-justified, or explicitly frozen under an owner decision (OD-02).

## 4. Evidence tags

- `[SRC]` all locations and cadences are read from the production sources on this tree.
- `[INFER]` the "hard bound?" classification and the O(·) complexity arguments.
- `[TEST]` the C4 Wraith/serpent bounding is covered by tests (see
  `C4_WRAITH_SERPENT_BOUNDING.md` §3).
- `[RUNTIME-UNVERIFIED]` no live MSPT measurement (live validation prohibited in this programme).
