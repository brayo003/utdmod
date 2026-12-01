# AWE-7 — Integrated Numerical Validation Architecture

**Code revision:** `6a997755b235f5bd84590bc8d583b8cd8560973e` (baseline HEAD; no commit created)
**Date:** 2026-11-19
**Stage:** AWE-7, `demo/slim/uul` §AWE-7 (lines 1041–1062)
**Status:** engineering-complete and headless-production-path complete; live Minecraft **NOT EXERCISED**

## 1. What AWE-7 adds and what it does not

AWE-7 is the integrated validation stage. It does **not** add a new simulation mechanism, a new state
store, a new ecology engine, a new substrate authority or a new coefficient. It drives the existing
production components in one causal sequence and records numerical evidence.

The eight required items map to existing production owners:

| Roadmap item | Production owner exercised |
|---|---|
| 1. Autonomous initialization | `EnvironmentalInitialization.initializedCopy` / `EnvironmentalInitializer` |
| 2. Environmental process evolution | `EnvironmentalProcess.step`, `SuccessionProcess.step` through `DormantEvolution.step` |
| 3. Endogenous substrate coupling | `RegionEcologyManager` provider, `EcologicalEndogenousCoupling`, `EndogenousCoupling`, `ChunkTensionData.integrateAllSubstrateStates`, `SubstrateState.integrateCopy`, `FieldDerivative.computeUnified` |
| 4. Spatial interaction | `RegionEcologyManager.captureSpatialSnapshot`, `neighbourPropagulePressure`, `planLitterExchanges`, `commitLitterExchanges`, `SpatialEcologyTransport` |
| 5. Field interpretation | `SubstrateInterpretationEngine.computeSemantics`, `ChunkInterpretation` |
| 6. Actuator evaluation | `FieldActuatorRegistry.initialize/actuateAll`, `EcologicalVegetationActuator` |
| 7. Persistence | `LocalEcologyState.toNbt/fromNbt`, `RegionPersistentState` local-unit contract |
| 8. Dormant evolution | `DormantEvolution.plan/step` |

No production source file was changed by AWE-7.

## 2. State ownership

There is still one authoritative local ecological state per chunk, owned by
`RegionEcologyManager.localEcologyByChunk`. The harness seeds and restores units through the
production `restoreLocalFromPersistence` and reads them through `peekLocal`. It does not create a
parallel ecological store.

There is still one authoritative substrate store, `ChunkTensionData`. The harness creates one
instance per scenario and calls the production integration entry point. It does not create a second
substrate authority.

The actuator reads the same local unit through `RegionEcologyManager.localEcologySnapshot` and the
same substrate through `ChunkInterpretation`.

## 3. Production call path per simulated step

For every simulated second (20 world ticks):

1. Capture a pre-step spatial snapshot with `captureSpatialSnapshot`.
2. For each chunk, compute bounded neighbour propagule pressure with
   `neighbourPropagulePressure` and advance the local unit with the production
   `DormantEvolution.plan` / `DormantEvolution.step` pair. The same operator is used by the AWE-6
   active and dormant paths; a 20-tick interval is the single-slice active-horizon path.
3. Apply the production regional stage hook `SuccessionModel.update` with zero player disturbance.
4. Plan and commit litter exchange exactly once per unordered pair with
   `planLitterExchanges` / `commitLitterExchanges`.
5. Advance the world clock and call `ChunkTensionData.integrateAllSubstrateStates`, which samples the
   installed production endogenous provider once per chunk and applies the combined substrate
   dynamics through `SubstrateState.integrateCopy`.
6. After the run, interpret each substrate state with `SubstrateInterpretationEngine.computeSemantics`
   and hand the resulting `ChunkInterpretation` to `FieldActuatorRegistry.actuateAll`.

This is the same order as the production region step for the subsystems involved. Region visual
block work, region selection and Fabric event dispatch are not simulated.

## 4. Two clocks

The experiment uses world-time ticks (`ServerWorld.getTime` semantics) as the ecological clock, not
the session tick counter. The base is `6_000` ticks and the run advances 60 simulated seconds. The
persisted timestamp `environmentLastStepTick` advances by exactly the processed interval.

## 5. Headless world adapter

`Awe7World` is a constructor-bypassed `ServerWorld`, following the established AWE-3/AWE-4/AWE-5
convention. It implements only:

- `isChunkLoaded` for the nine owned chunks;
- `getRegistryKey` = overworld;
- `getSeed`, `getTime`, `getBottomY`, `getTopY`;
- `getPersistentStateManager`.

`getTopPosition` returns `null`, `getBlockState` returns `null` and `getLightLevel` returns 15, so
`MinecraftEnvironmentContextSource.sample` defers rather than fabricating block data. The harness
supplies a deterministic `EnvironmentContext` directly to the production process operators. Real
context sampling, block placement and the live tick dispatcher are therefore **NOT EXERCISED**.

## 6. Controls

Three controls make the causal claim falsifiable:

- **Endogenous off/on**: identical local units and identical substrate seed, one integration step,
  provider cleared versus the production provider installed. Memory and Depth both increase only
  when the provider is present.
- **Spatial off/on**: identical initialization and substrate seed, 60 simulated seconds with and
  without AWE-4 litter/propagule transport. The final environmental trajectories differ.
- **No player input**: the harness contains no impulse, traversal, traffic or player API call; the
  pending-impulse ledger is empty; mining rate, traversal exposure and storm flags are zero; the
  ecological state still changes.

## 7. Invariants preserved

- UTD substrate remains authoritative; AWE contributes a bounded source term only.
- AWE-2 and AWE-2.5 remain the ecological operators; AWE-7 calls them, it does not replace them.
- AWE-3 remains the only endogenous coupling path; AWE-7 uses the installed provider.
- AWE-4 remains the only spatial transport path; AWE-7 uses its planner and commit.
- AWE-5 remains the only substrate-driven actuator path; AWE-7 invokes the registered actuator.
- AWE-6 remains the only dormant/persistence path; AWE-7 uses `DormantEvolution` and the local-unit NBT
  contract.
- No force-loading, no unloaded block access, no dormant block mutation.

## 8. Explicit non-claims

No new mathematical theorem is claimed. No physical validation of UTD is claimed. No live Minecraft
behaviour, player-visible result, chunk unload/reload, server restart, world-save continuation, real
block placement or TPS is claimed.

## 9. See also

- `AWE7_IMPLEMENTATION_REPORT.md`
- `AWE7_VALIDATION_REPORT.md`
- `AWE7_PERFORMANCE_REPORT.md`
- `AWE7_PERSISTENCE_REPORT.md`
- `AWE7_VALIDATION/SUMMARY.txt`
