# Execution and Orchestration Audit — Phase 5

> **Final deliverable.** Authoritative top-level copy; working copy at
> `architecture_audit/EXECUTION_ORCHESTRATION_AUDIT.md`. The final independent checks additionally
> confirmed 84/84 trajectory hashes, record counts, CSV widths and deterministic arm groups
> (`verification/independent_checks.csv`).

## 1. Objective

Determine whether production and reference agree on integration cadence, timestep, update
ordering, snapshot semantics, input accumulation/consumption, decay, spatial contributions,
loaded/unloaded behavior, regional baseline, transport, modal integration, global recomputation,
persistence interactions and event ordering. The audit separates equation equivalence from
orchestration equivalence and runtime equivalence.

## 2. Scope

Production orchestration:

- `com.utdmod.core.TensionServerTick.onEndServerTick` (cadence and hook order)
- `com.utdmod.tension.ChunkTensionData.integrateAllSubstrateStates` (gather/apply)
- `ChunkTensionData.collectLoadedIntegrationCandidates`
- `TensionManager.recompute`
- `ChunkTensionManager.addMiningTension` / `addForestryTension` / `addSlaughterTension`
- `ResearchPerturbationBridge`
- `ModalState.integrateStep`

Reference orchestration:

- `ReferenceRunner`, `ReferenceIntegrator`, `SyntheticGrid`, `ReferenceTickLoop`
- `Phase5Run` (process-per-run wrapper)

## 3. Source and Configuration Provenance

| Item | Value |
|---|---|
| Contract | `2f1ce0ed…e58725`, 30 entries |
| Parameter hash | `19c3e762…ec97`, 110 parameters |
| Integration dt | `ParameterSet.INTEGRATION_DT_SECONDS = 0.25` s (5 ticks × 0.05 s) |
| Default integration cadence | every 5 server ticks |
| Reference base tree hash | `phase5/baseline/reference_source_hashes.txt` (49 files) |
| Phase 5 runner version | `phase5-runner-v1` |

## 4. Method

1. Traced the production tick order from `TensionServerTick` source.
2. Traced the reference tick loop and integrator step order.
3. Compared candidate selection, snapshot creation, derivative computation, apply order, modal
   pass and global recomputation.
4. Mapped each Phase 5 fixture to the orchestration property it exercises.
5. Checked that reported tick counts, integration steps, sim time and record counts are
   arithmetically consistent.
6. Checked process isolation and override scoping in the runner.

## 5. Actual Execution Evidence

Executed V01–V10 through both paths. All 11 fixtures matched integration-step counts and
candidate counts. Results: `phase5/fixtures/results/parity.csv`,
`state_isolation.csv`, `determinism.csv`, `order_invariance.csv`.

Representative arithmetic:

| Fixture | Declared ticks | Cadence | Expected steps | Observed steps | Records |
|---|---:|---:|---:|---:|---:|
| V02 | 120 | 5 | 24 | 24 | 25 (tick 0 + 24) |
| V03 | 200 | 5 | 40 | 40 | 369 cell records |
| V08 | 200 | 5 | 40 | 40 | 41 (tick 0 + 40) |
| V10 | 100 | 5 | 20 | 20 | 21 |

`sim_time_s = server_tick / 20.0`; `integration_step` increments only on integration ticks.
No fixture reported a duration/cadence/step mismatch.

## 6. Quantitative Results

### 6.1 Production order (inspected)

```
tickCounter++
TensionTraceClock.setServerTick(tickCounter)
1. event/gameplay inputs enqueue impulses (outside integration)
2. substrate integration if tickCounter % 5 == 0
   a. snapshot all substrate states
   b. decay recentMiningRate ×0.980, remove <0.01
   c. for each persisted+loaded candidate:
        stencil / incoming / absolute throughput / regional target / aspect exposure
        consume impulse once
        integrateCopy -> next state
   d. apply all next states
   e. modal integrateStep for loaded candidates (if modal enabled)
3. RegionManager.refresh if tickCounter % 20 == 0
4. TensionManager.recompute every tick
5. diagnostics every 200 ticks
```

### 6.2 Reference order (inspected and exercised)

```
for tick in 1..totalTicks:
  apply scheduled inputs (server-tick granularity)
  apply extra aspects
  if tick % integrationEvery == 0:
      decayMiningRates()
      snapshot = grid.snapshotStates()
      for each persisted+loaded candidate:
          stencil / incoming / absolute throughput / regional target / aspect exposure
          consume impulse once
          integrateCopy -> next state
      grid.apply(nextStates)
      modal integrateStep over candidates
      globalTension = grid.globalTension()
  count region/diagnostics hooks
```

Ordering is identical for the mechanisms that execute. Region refresh is counted but not
executed; diagnostics are counted but not executed.

### 6.3 Fidelity distinctions

| Distinction | Result | Evidence |
|---|---|---|
| Equation equivalence | EXACT for A/M/D/B/S, transport, baseline, modal | V01–V10 parity |
| Individual mechanism equivalence | EXACT for dynamics; PARTIAL for region/path/actuator | matrix |
| Integration orchestration equivalence | EXACT for snapshot/apply/decay/modal order | V03/V04/V09/V10 |
| Event-input equivalence | EXACT for inputs used by F01–F14 | mining/forestry/combat fixtures |
| State persistence equivalence | PARTIAL: `restoreFromPersistence` verified; real save I/O not | V08; Phase 3C |
| Complete runtime equivalence | **NOT VERIFIED** | no live server/world/event dispatch |

### 6.4 State isolation evidence

- Each Phase 4/5 arm ran in a separate JVM process (`Phase5Run`), so mutable static state cannot
  leak between arms.
- Within a process, `ParameterOverrideSession` copies the runtime parameter object, installs it
  for the scoped block, and restores the original on close.
- `state_isolation.csv`:
  - `override_session_restores_runtime PASS` (hash returns to `19c3e762…ec97`)
  - `class_a_override_rejected PASS`
  - `unknown_override_rejected PASS`
- V06a/V06b opposite insertion orders produce identical state (max diff `0.0`).
- Repeated initialization V07 uses the last declaration deterministically and matches production.
- Two independent V02 runs are byte-identical.

## 7. Acceptance Criteria

- Steps `= floor(totalTicks / integrationEvery)` for `totalTicks > 0`.
- Candidate set `= persisted ∧ loaded` at every integration tick.
- Snapshot must be taken before any state update; all neighbors must read the snapshot.
- Impulses must be consumed exactly once per integration step.
- Mining decay must be applied once per integration step.
- Modal integration must run after substrate apply over the same loaded candidates.
- Global metrics must be recomputed after integration.
- Independent runs must not share mutable state; override session must restore the parameter hash.
- Any unexecuted production hook must be declared MISSING, not counted as verified.

All criteria passed for the executed subset.

## 8. Findings

1. **Snapshot/apply semantics are exact.** The reference takes a snapshot before derivatives,
   computes all next states, then applies them. V04 confirms persisted-unloaded neighbors are
   visible to the snapshot but never integrated. V10 confirms out-of-grid halo states are
   materialized but never integrated.
2. **Input consumption is exact.** Impulses accumulate in a map keyed by chunk and are consumed
   once at integration. Mining rate is incremented per mining input and decayed once per
   integration step.
3. **Cadence is exact for the field runner.** 5-tick integration, 20-tick region hook count and
   200-tick diagnostics count match production source. Integration dt is 0.25 s.
4. **Modal order is exact.** The modal pass runs after substrate apply over loaded candidates;
   V09 matches to `8.674e-19`.
5. **Global metric semantics have a per-tick boundary.** Production recomputes every tick; the
   reference computes global tension after each integration step. Between integration ticks the
   state is unchanged, so values are consistent, but the reference does not expose per-tick
   global recomputation for analysis. Phase 4/5 analyses sample at integration steps.
6. **Region and diagnostics hooks are counted, not executed.** `ReferenceTickLoop` records
   `regionRefreshHooks` and `diagnosticsHooks`; it does not call `RegionManager.refresh` or
   `RegionDiagnosticsManager.refresh`. Region-dependent conclusions are therefore outside the
   runner's verified scope.
7. **Process isolation is stronger than in-process isolation.** Arms are separate JVMs. The only
   in-process mutable global is `ParameterSet.runtime()`, guarded by the override session.
8. **Unloaded and halo states have no per-step reference record.** This is an observability
   limitation, not a dynamics difference; final-state union comparison matches production.

## 9. Limitations

- Event ordering within a single server tick is only approximated by the config schedule order.
  Production Fabric callbacks can interleave with other mods; that ordering is not modelled.
- Region refresh, path decisions, actuators, contamination memory, chunk-state transitions and
  weather/presentation hooks are absent from the runner.
- Global metrics are not recorded at non-integration ticks in the reference.
- `TensionServerTick` uses `% 5`, not a configurable cadence; reference uses
  `integration.every`. Phase 4/5 configs use 5, so this is consistent, but a non-5 config would
  not be production-representative.
- Persistence interactions are limited to `restoreFromPersistence`; save/load cycles are not part
  of a run.

## 10. Verdict

**PARTIAL — EXACT for field-dynamics orchestration; bounded for region/path/actuator/event
composition and per-tick global observability.**

The runner is a faithful field-dynamics experiment harness. It is not a complete production
server simulator.

## 11. Outstanding Dependencies

- Stage 5 must restrict targeted families to field-dynamics dependencies or explicitly scope
  region/path claims.
- Non-5 integration cadence is not production-representative.
- Region refresh and actuator composition remain unverified in the experiment path.
