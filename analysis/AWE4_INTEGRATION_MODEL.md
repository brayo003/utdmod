# AWE-4 Integration Model

This document describes how AWE-4 is wired into the existing production ecology path. It is the
reference for reviewers checking that AWE-4 does not create a second simulator, a second scheduler,
a second registry or a parallel state store.

## 1. Code inventory

| File | Role |
| --- | --- |
| `src/main/java/com/utdmod/ecology/SpatialEcologyTransport.java` | Pure, world-free transport and propagule operators |
| `src/main/java/com/utdmod/ecology/SuccessionProcess.java` | Existing AWE-2.5 process plus a 6-argument overload that accepts neighbour propagule pressure |
| `src/main/java/com/utdmod/ecology/RegionEcologyManager.java` | Single production owner: snapshot, local step, exchange planning/commit, counters |
| `src/test/java/com/utdmod/ecology/SpatialEcologyTransportTest.java` | Operator and zero-pressure unit tests |
| `simulation_lab/reference/java/com/utdmod/ecology/Awe4Evidence.java` | Headless SP1–SP18 / Controls A–E harness |
| `build.gradle` | `runAwe4Validation` task |

No new registry, manager, scheduler, world scan, persistent state class or block-placement path is
introduced.

## 2. Call path

```text
ServerTickEvents.END_SERVER_TICK
  -> RegionEcologyManager.onEndServerTick(server)
       gate: tick % REGION_STEP == 0           (REGION_STEP = 4)
       select one region round-robin from RegionManager.getRegions()
       select CHUNKS_PER_REGION chunks         (CHUNKS_PER_REGION = 2)
       AWE-4: create + initialize active units
       AWE-4: captureSpatialSnapshot(world, activeChunks)
       for each active chunk:
           neighbourSamples(world, chunkPos, snapshot)
           neighbourPropagulePressure(world, chunkPos, snapshot)
           SuccessionModel.update(...)          (existing progression ladder)
           stepLocalEcology(..., propagulePressure)
               stepLocalEnvironment(...)        (existing AWE-2 EnvironmentalProcess)
               SuccessionProcess.step(..., neighbourPropagulePressure)
           effectiveStage(...)                  (existing SpatialEcology)
           applySuccessionAction(...)           (existing surface treatment, bounded)
       AWE-4: commitLitterExchanges(planLitterExchanges(world, steppedChunks, snapshot, tick))
```

The only production call site for `SuccessionProcess.step` and `EnvironmentalProcess.step` remains
inside `RegionEcologyManager`. AWE-4 does not add another invocation.

## 3. Step order and double-buffer semantics

For one serviced region step:

1. **Select** the same chunks the existing implementation selects.
2. **Skip unloaded selected chunks.** Never force-load.
3. **Create/initialize** a local unit for each loaded selected chunk. Initialization is the
   existing AWE-1 seeding; AWE-4 does not reseed.
4. **Snapshot** the active units and their owned, loaded cardinal neighbours. This copy is the
   frozen pre-step view.
5. **Compute per-chunk influence** from the snapshot only:
   - neighbour severity (`SpatialEcology.neighbourDisturbance`);
   - neighbour recovery support (`SpatialEcology.neighbourRecoverySupport`);
   - neighbour woody propagule pressure (`SpatialEcologyTransport.propagulePressure`).
6. **Advance the local unit** exactly as before, plus the bounded propagule pressure.
7. **Record** the chunk in `steppedChunks` only if the environmental step actually advanced
   (`elapsed > 0`).
8. **Plan** litter exchanges from the snapshot after all local steps.
9. **Commit** each planned unordered pair once to live state.
10. **Expose** committed state to AWE-3 through the existing observational provider.

Consequences:

- no later chunk sees an earlier chunk's post-step state;
- chunk iteration order cannot change the result;
- a pair discovered from both endpoints is deduplicated;
- repeating the step at the same tick has no elapsed interval and moves nothing.

## 4. Local step

`stepLocalEcology` keeps its existing responsibilities and returns the applied elapsed seconds:

```text
lastTick = local.environmentLastStepTick()
context  = stepLocalEnvironment(...)
if context == null or lastTick <= 0: return 0
elapsed  = EnvironmentalScheduler.elapsedSeconds(lastTick, tick)
SuccessionProcess.step(environment, context, succession, disturbance, elapsed, pressure)
return elapsed
```

- `stepLocalEnvironment` owns the AWE-2 process, the per-chunk cadence, clamping and the tick
  update.
- `SuccessionProcess.step` owns establishment, competition, disturbance, litter production and soil
  formation.
- AWE-4 supplies only the scalar propagule pressure. It does not add a source, sink, diffusion term
  or second litter process to the local step.
- With `pressure == 0` the 6-argument path skips the composition block and is bit-identical to the
  5-argument AWE-2.5 path.

## 5. Exchange planning and commit

Planning is a pure read over the snapshot plus world ownership/loading checks. It produces records
`LitterExchange(a, b, deltaIntoA)` where `(a, b)` is canonical and `deltaIntoA` is signed into `a`.

- The plan is sorted by coordinate order.
- Each unordered pair appears once.
- The pair is skipped unless both endpoints are owned, loaded, initialized and have positive
  elapsed intervals.
- `deltaIntoA` is `SpatialEcologyTransport.litterFluxIntoI(L_a, L_b, min(dt_a, dt_b))`, negated if
  the canonical order was swapped.

Commit applies `SpatialEcologyTransport.applyLitterExchange` to the live states. If a state was
evicted or became invalid, the pair is skipped. Counters are updated only at commit.

## 6. Interaction with AWE-3

AWE-3 samples the currently committed ecological state through the existing
`EndogenousCoupling` provider:

```text
ChunkTensionData.integrateCopy(...)
  -> EndogenousCoupling.sample(world, pos)
       -> RegionEcologyManager.ENDOGENOUS_PROVIDER
            -> peekLocal(world, pos)
            -> EcologicalEndogenousCoupling.signal(environment, succession)
```

AWE-4 changes only the state that the provider observes. It does not change:

- the provider interface;
- the signal mapping (`EcologicalEndogenousCoupling`);
- the substrate source equations (`EndogenousCoupling`);
- the integration step or the derivative order;
- the observation instant: the provider sees the fully committed pre-step or post-step ecological
  state, never a half-committed exchange.

Control E verifies that a committed litter exchange changes the next sampled AWE-3 source, and that
two identical ecological trajectories produce identical forcing.

## 7. Persistence

No new NBT keys are required for the committed state:

- litter is already part of `EnvironmentalState` and its NBT encoding;
- succession fields and `environmentLastStepTick` are already persisted by
  `LocalEcologyState.toNbt/fromNbt`;
- the snapshot and the exchange plan are transient, per-region-step values and are not persisted.

An interrupted region step therefore never exposes a partially committed exchange: the exchange is
either planned and committed in the same server tick, or not at all. After a reload, the next step
plans from the restored committed state. SP16 verifies:

- NBT round-trip;
- legacy empty compound loading as an uninitialized healthy default;
- copy and reset;
- 10 steps + serialize + restore + 10 steps equals 20 uninterrupted steps;
- no duplicate flux after restore.

## 8. Observability

Existing counters are unchanged. AWE-4 adds four observational counters, reset by
`resetTransientCaches()` and exposed through `runtimeSnapshot()`:

| Key | Type | Meaning |
| --- | --- | --- |
| `spatial_exchange_pairs` | `long` | unordered pairs committed |
| `spatial_exchange_events` | `long` | commits that moved a non-zero amount |
| `spatial_litter_moved` | `double` | total absolute litter moved |
| `spatial_propagule_steps` | `long` | chunk steps with non-zero neighbour pressure |

They are never read by a decision path. Public getters:

```text
getSpatialExchangePairs()
getSpatialExchangeEvents()
getSpatialLitterMoved()
getSpatialPropaguleSteps()
```

## 9. Ownership, chunk and region invariants preserved

- `RegionManager` still owns region membership; AWE-4 only queries it.
- `localEcologyByChunk` remains the single local state store, keyed by `(world, chunk)`.
- `MAX_LOCAL_UNITS = 32768`, `localLastSeenTick` retention and eviction are unchanged.
- `CHUNKS_PER_REGION = 2`, `REGION_STEP = 4` and the round-robin selection are unchanged.
- Player actions still reach ecology only through the existing history/interpreter path.
- No block is placed, broken or force-loaded by AWE-4.
- No second ecological simulator or registry exists.

## 10. Scheduler and time

AWE-4 reuses:

- `REGION_STEP = 4` ticks for region servicing;
- `EnvironmentalScheduler.MIN_INTERVAL_TICKS = 20`;
- `EnvironmentalScheduler.SECONDS_PER_TICK = 0.05`;
- `EnvironmentalScheduler.MAX_ELAPSED_SECONDS = 30`.

There is no new clock, no new cadence and no unbounded catch-up. AWE-6 dormant catch-up remains out
of scope.

## 11. Failure behaviour

| Failure | Behaviour |
| --- | --- |
| Selected chunk unloaded | skipped, not force-loaded |
| Context sampling returns null | local step deferred, no exchange for that endpoint |
| No neighbour owned/loaded/initialized | zero influence, zero pressure, no exchange |
| State evicted before commit | pair skipped, no state created |
| Invalid/NaN elapsed | `mixingFraction` returns zero |
| Non-finite pressure | sanitized to `[0,1]`, zero if invalid |
| Zero pressure | exact AWE-2.5 path |

## 12. Test and evidence integration

| Layer | What it proves |
| --- | --- |
| `SpatialEcologyTransportTest` | operator algebra, conservation, bounds, zero-pressure identity |
| `RegionEcologyLocalLifecycleTest` | existing local lifecycle still passes |
| `RegionEcologyEnvironmentStepTest` | AWE-2 step contract still passes |
| Full `./gradlew test` | 1095 tests, 0 failures |
| `runAwe4Validation` | 59 checks, 53 experiments, 6 controls, all PASS |
| `verifyReference` | 16/16, including no Minecraft runtime startup |
| `verifyPhase2Arithmetic` | 14/14 |
| `verifyProductionParity` | 28 fixtures PASS, contract 35 entries |
