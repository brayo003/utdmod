# 14 — Client visualization and API execution trace

## Client entry point and server data

Fabric metadata declares `com.utdmod.client.UTDModClient` as client entrypoint. It registers receivers for tension, research, presentation and substrate-overlay packets, installs HUD and research handlers, then subscribes to END_CLIENT_TICK (`src/main/java/com/utdmod/client/UTDModClient.java:onInitializeClient`). It also ticks client atmosphere, region presentation, overlay renderer, audio and research controllers. `UTDModClientInitializer` is a separate class whose methods only print/register an idempotence flag; metadata does not list it as entrypoint, so it is not established as the active initializer.

Server send/consumer paths observed:

| Payload | Server producer | Client consumer / use | Meaning |
|---|---|---|---|
| Tension and storm state | `TensionServerTick` every 20 ticks → `TensionSyncPacket.sendToAllPlayers` | receiver → `TensionSyncState`, HUD/smoothing | Aggregate tension plus local/regional and selected modal fields. |
| Substrate overlay tiers | `TensionServerTick` every 20 ticks → `SubstrateOverlayPacket.sendToPlayer` | receiver updates `CLIENT_OVERLAY`; renderer reads it | 5x5 around player. `getLocalTension` looks up the in-memory map and returns zero if absent (`ChunkTensionData.java:172-175`); it does not access chunk/world state or create substrate entries, so this path does not force-load chunks. |
| Regional presentation | `WorldPresentationState.update` every integration step, broadcasts when server ticks divisible by 40 | `PresentationSyncPacket` → `TensionSyncState.applyPresentationSnapshot` | Aggregated stress/stability/prosperity/recovery/corridor/settlement/transport bias over interpretations. |
| Research | `ResearchObserver` → `ResearchSyncPacket` | client research controller | Experiment/agent state. |

`SubstrateOverlayPacket` transmits only nonzero tiers and returns early if the map is empty. No clear/empty packet is sent in that case, and the inspected client disconnect callback does not clear `CLIENT_OVERLAY`; a stale overlay across a world/session transition is therefore a concrete state-lifecycle risk. Server packet size has a 5x5 upper bound (25 entries). Client receiver applies state on client thread.

## UTD environment API

`UTDEnvironmentApi.snapshot` is a read API. It checks `world.isChunkLoaded` before accessing `ChunkTensionData`; returns explicit availability status; provides field summary, region identity/state/age/maturity/size and activity counters. Region change listeners are a CopyOnWriteArrayList and `RegionManager` calls `notifyRegionChange` at create/state/destroy/merge transitions (source locations around `core/RegionManager.java:444-481`). This is a usable read/listener boundary in code.

The write boundary `SubstrateEventSink.apply` validates bounded disturbance and aspect inputs and applies them to per-chunk state; however `rg` found no production caller, only tests. It is therefore an implemented API contract with no shipped adapter wired in the current source tree. An external mod could technically call public static methods if class linkage and lifecycle are compatible, but no formal API artifact, versioned dependency contract, or consumer exists in this repository.

## Client/rendering caveats

- `SubstrateOverlayRenderer` is registered/ticked and receives overlay packet state, but this trace did not inspect its complete render method or visually verify outputs.
- Regional atmosphere and presentation are client ticks driven by presentation sync, but client-side runtime performance/correctness is unmeasured.
- Some client counters trigger a report every 200 world ticks and scan hostile entities within player bounding box expanded 36 blocks (`UTDModClient.java`); runtime cost remains unmeasured.
- No Minecraft process or world was started.
