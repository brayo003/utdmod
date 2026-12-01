# 03 — Production execution flow

## Source-traced sequence

1. Fabric metadata declares `com.utdmod.UTDMod` main and `UTDModClient` client entrypoints.
2. `UTDMod.onInitialize()` registers content, event listeners, networking, commands, `FieldActuatorRegistry.initialize()`, `TensionServerTick.register()`, `TensionSpawnEcology.register()` and `RegionEcologyManager.register()` (`src/main/java/com/utdmod/UTDMod.java:43-119`).
3. `TensionServerTick.register()` subscribes to `END_SERVER_TICK` (`core/TensionServerTick.java:93-98`). It tracks players each tick, integrates every 5 ticks, refreshes regions every 20 ticks and performs telemetry/UI/spawn/weather work on separate cadences (`:120-239`).
4. Selected player movement becomes perturbations through `ResearchPerturbationBridge`; block-break callback is separately registered (`UTDMod.java:77-88`; `TensionServerTick.java`, movement methods). This is not a complete capture of vanilla world activity.
5. `tickSubstrate` gathers substrate-map keys that pass `ServerWorld.isChunkLoaded`; calls `integrateAllSubstrateStates` (`core/TensionServerTick.java:247-261`). The integrator snapshots state, computes stencil/transport/regional baseline and samples endogenous ecology before applying `SubstrateState.integrateCopy` (`tension/ChunkTensionData.java:459-463,520+`).
6. A second server-tick handler in `RegionEcologyManager` advances environmental/ecological state and installs the endogenous provider (`ecology/RegionEcologyManager.java:382+`). Its local environmental forcing feeds substrate M/D at later integration.
7. Interpretation computes semantics, intent and optional modal semantics, only for loaded candidate positions (`interpretation/InterpretationService.java:24-69`).
8. `RegionalWeatherCoordinator` and `WorldPresentationState` run; candidate interpretations go through actuator registry (`core/TensionServerTick.java:263-272`). Registry skips weather, verifies loaded chunk, calls other actuators and records outcomes (`field/FieldActuatorRegistry.java:25-58`).
9. Actuator return values distinguish success/no-change/no-target/threshold/failure, but each effect must be audited individually. Vegetation source contains guarded `setBlockState` writes. AWE-7 historical evidence reports actual Minecraft placement unexercised.
10. Server stop persists region state and closes telemetry (`UTDMod.java:103-108`); chunk and region state use vanilla `PersistentState` implementation.

## Transition status

| Transition | Status |
|---|---|
| Minecraft events → UTD input | PARTIAL: movement, block-break ledger, custom packets/actions; no complete event census. |
| Environment → process state | PARTIAL: scheduler/process types referenced by ecology manager; all process methods and cadence not exhaustively traced. |
| Ecology → substrate | VERIFIED IN SOURCE at provider sampling; M/D only. |
| Substrate → semantics/intent | VERIFIED IN SOURCE for candidate positions. |
| Intent → actuator dispatch | VERIFIED IN SOURCE; dispatch is not equivalent to effect. |
| Actuator → world change | PARTIAL: source writes exist, but actual game-world effect is not established by source inspection/headless harness alone. |
| World mutation → environmental feedback | PARTIAL: environment sampling exists; mutation-by-mutation feedback chain not completed. |

## Scan and unloaded-region qualification

The inspected candidate collector scans an in-memory map key set, not every Minecraft chunk. The integrator and interpretation nevertheless copy the entire retained substrate map each cadence. Central paths use `isChunkLoaded`; no global no-force-load claim is justified until the remaining 276 files are semantically reviewed. No AWE-8 measurement was run.
