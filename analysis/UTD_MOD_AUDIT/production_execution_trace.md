# UTD Mod Production Execution Trace

## Main server route

1. Fabric invokes `UTDMod.onInitialize`. It registers `TensionEvents`, networking, `FieldActuatorRegistry.initialize`, lifecycle handlers, `TensionServerTick.register`, `TensionSpawnEcology.register`, `RegionEcologyManager.register`, and experiment infrastructure (`src/main/java/com/utdmod/UTDMod.java:onInitialize`).
2. `TensionServerTick.register` attaches `onEndServerTick` to `ServerTickEvents.END_SERVER_TICK` and registers the tick profiler (`src/main/java/com/utdmod/core/TensionServerTick.java:register`).
3. On each tick the handler tracks real and registered research-player movement. Every 5 ticks, it calls `tickSubstrate`; every 20 ticks it refreshes regions; global metrics, diagnostics, storm, research and telemetry have additional cadences (`TensionServerTick.java:onEndServerTick`).
4. `tickSubstrate` loops server worlds, collects keys filtered through `ServerWorld.isChunkLoaded`, integrates via `ChunkTensionData.integrateAllSubstrateStates`, calls `InterpretationService.interpretWorld`, runs regional weather and presentation, then evaluates actuators and updates classification/contamination (`TensionServerTick.java:tickSubstrate`).
5. `FieldActuatorRegistry.actuateAll` rejects null/incomplete records and unloaded chunks, skips `weather`, catches actuator exceptions and records each invocation (`src/main/java/com/utdmod/field/FieldActuatorRegistry.java:actuateAll`).
6. Regional ecology has an independently registered end-tick handler and production environmental/succession/spatial/dormant implementation. Bootstrap calls it, but its outputs are not evidence of Minecraft block changes by themselves.
7. Region state is periodically refreshed/persisted and explicitly persisted on server shutdown (`UTDMod.java:onInitialize`; `RegionManager.java`). Chunk substrate data is persisted through its state container.

## Input transitions and confidence

| Input | Source | Connection | Confidence |
|---|---|---|---|
| Movement | `TensionServerTick.trackPlayerMovement` → `ResearchPerturbationBridge` | Called from registered server end tick | Source-connected; runtime not exercised |
| Mining/block break | `TensionEvents`; `InterventionBlockLedger` callback in bootstrap | Fabric player event registrations | Source-connected; actual campaign events not exercised |
| Sleep/entity damage/use events | `TensionEvents` registrations | Bootstrap calls `registerEvents` | Source-connected; per-event behavioural effect not independently traced here |
| Environment/ecology | `RegionEcologyManager` and ecological model classes | Manager registered at bootstrap | Source-connected; world-context sampling/effect not live tested |
| Companion event input | `SubstrateEventSink` and validator | API code exists; no companion mod source caller found | API available, external use unverified |

## Critical boundary

This trace reaches the world-interaction actuator call sites. It does not prove all registered actuators mutate blocks or entities in a live game. AWE-7 explicitly reports actual block placement NOT EXERCISED. No server or world was launched for this audit.
