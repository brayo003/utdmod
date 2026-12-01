# GLOBAL_SCHEDULER_INTEGRATION.md

Programme: `PRODUCTION_EPOCH_SLICED_MIGRATION`
Evidence directory: `analysis/PRODUCTION_EPOCH_SLICED_MIGRATION/`

Tags: `[SRC]` verified in production source · `[TEST]` verified by automated test

---

## 1. Status

**COMPLETE.** `ProductionEpochScheduler` is wired into `TickBudget`. Integration, publication,
and interpretation costs are all recorded per tick. The `PUBLICATION` subsystem is new in this
programme. Existing subsystem caps and scheduling contracts are unchanged.

---

## 2. TickBudget subsystems after this programme

| Subsystem | Cap | Recording site | Notes |
|---|---|---|---|
| `SUBSTRATE_INTEGRATION` | UNBOUNDED | `ProductionEpochScheduler.runSlice` | O(N_staged) per slice |
| `PUBLICATION` | UNBOUNDED | `ChunkTensionData.publishEpochSnapshotFromScheduler` | O(N_staged) per commit — new this programme |
| `INTERPRETATION` | UNBOUNDED | `TensionServerTick.runInterpretationAndActuators` | O(N_positions) per commit |
| `GLOBAL_METRICS` | UNBOUNDED | Existing — unchanged |
| `REGION_DISCOVERY` | 4096+16384 | Existing — unchanged |
| `REGION_DIAGNOSTICS` | 512 | Existing — unchanged |
| `ECOLOGICAL_ACTUATORS` | UNBOUNDED | Existing — unchanged |
| `WRAITH_SPAWNING` | 256+128 | Existing — unchanged |
| `SERPENT_SPAWNING` | 1 | Existing — unchanged |
| `RETENTION_ARCHIVAL` | UNBOUNDED | Existing — wired separately |

Caps for `SUBSTRATE_INTEGRATION`, `PUBLICATION`, and `INTERPRETATION` are UNBOUNDED because:
- Enforcing a cap would require skipping candidates, which changes numerical output.
- The correct enforcement mechanism is the scheduler `divisor` (distributes work across ticks)
  rather than a hard per-tick cut-off.
- Setting a finite cap for observability-only purposes is deferred to after OD-01 is resolved.

---

## 3. What is now observable per tick

`[SRC]` `TickBudgetDiagnostics.maybeLog` logs all subsystem counters every N ticks.
After this programme, the following are observable that were not before:

- **Integration work units** — number of substrate chunks staged per slice.
- **Publication work units** — number of snapshot copies written per commit.
- **Interpretation work units** — number of positions interpreted per commit.
- **Slice duration nanos** — `TickBudget.recordDuration` called after each slice in
  `ProductionEpochScheduler.runSlice`.
- **Interpretation duration nanos** — `TickBudget.recordDuration` called after
  `InterpretationService.interpretWorld`.

---

## 4. Backlog observability

`[SRC]` `ProductionEpochScheduler` exposes:

| Metric | Method |
|---|---|
| Current backlog depth | `backlogDepth()` |
| Oldest pending age (ticks) | `oldestPendingAgeTicks()` |
| Total committed steps | `committedSteps()` |
| Max backlog depth ever | `maxBacklogDepth()` |
| Aborted epochs | `abortedEpochs()` |
| Slice invocations | `sliceInvocations()` |
| Total work units | `totalWorkUnits()` |
| Max work units/slice | `maxWorkUnitsPerSlice()` |
| Last slice duration (ns) | `lastSliceNanos()` |

These are accessible via `ChunkTensionData.getProductionScheduler()`. They are not yet
wired into telemetry output — that is a follow-on diagnostic step.

---

## 5. Scheduler lifecycle events

| Event | Handler |
|---|---|
| World load | `initProductionScheduler(world, 1)` per OVERWORLD/NETHER/END |
| Server stopping | `scheduler.abortForShutdown()` per world — clears backlog, aborts active epoch |
| Pre-scheduler ticks | `tickSubstrateSynchronous` fallback — identical to pre-migration behaviour |

---

## 6. What was not changed

- Existing subsystem caps and budgets for region discovery, diagnostics, wraith/serpent spawning.
- `WraithCandidateRebuild` resumable scan (256 positions/tick).
- `RegionDiagnosticsManager` resumable refresh (512 entries/tick).
- `RegionDiscoveryJob` wired into `RegionManager.refresh`.
- `SubstrateRetentionManager` infrastructure (still not wired into tick loop — out of scope).
- The aggregate budget window and `TickBudgetDiagnostics` logging cadence.
