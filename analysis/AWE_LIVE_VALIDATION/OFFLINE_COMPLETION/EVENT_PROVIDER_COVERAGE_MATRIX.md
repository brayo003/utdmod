# Event Provider Coverage Matrix (Amendment F / G-06)

**Generated:** 2026-11-30 (UTC)
**Rule:** enumerate every actual `UTDEventProvider` event type from source, identify the production
trigger, and state exactly what must be verified live. Offline source inspection does not count as
event delivery.

There are **seven** event types. `DefaultUTDEventProvider.SUPPORTED = EnumSet.allOf(UTDEventType.class)`,
so every declared type is considered wired by the provider.

| Event Type | Production trigger | Payload fields (from `UTDEvent`) | Triggerable in campaign? | Live delivery verified? | Status |
|---|---|---|---|---|---|
| `SUCCESSION_CHANGED` | `RegionEcologyManager` local succession stage transition | `worldId`, `worldTick`, `chunkX`, `chunkZ`, `previousStage`, `newStage` | Yes (forestry cut → degradation/recovery) | No | ❌ NOT_EXERCISED |
| `SUBSTRATE_DISTURBED` | `SubstrateEventSink.apply` accepted impulse | `worldId`, `worldTick`, `chunkX`, `chunkZ`, `disturbanceMagnitude` | Yes (companion actuation or disturbance) | No | ❌ NOT_EXERCISED |
| `ACTUATOR_EXECUTED` | `FieldActuatorRegistry.actuateAll` / actuator dispatch outcome | `worldId`, `worldTick`, `chunkX`, `chunkZ`, `actuatorId`, `actuatorOutcome` | Yes (any actuator trigger) | No | ❌ NOT_EXERCISED |
| `REGION_CREATED` | `RegionManager.applyCommittedRegions` after atomic publication | `worldId`, `worldTick`, `regionIdentity`, `previousRegionState` (`NONE`), `newRegionState`, `regionAge`, `regionChunkCount` | Yes (first qualifying disturbance) | No | ❌ NOT_EXERCISED |
| `REGION_DESTROYED` | `RegionManager.applyCommittedRegions`, identity absent and not merged | `worldId`, `worldTick`, `regionIdentity`, `previousRegionState`, `newRegionState` (`NONE`), `regionAge`, `regionChunkCount` | Yes (region dissolves) | No | ❌ NOT_EXERCISED |
| `REGION_MERGED` | `RegionManager.applyCommittedRegions`, identity absorbed by one other region | all region fields plus `mergedIntoIdentity` | Yes (adjacent regions merge) | No | ❌ NOT_EXERCISED |
| `REGION_STATE_CHANGED` | `RegionManager.applyCommittedRegions`, surviving identity whose `Region.getState()` changed | `worldId`, `worldTick`, `regionIdentity`, `previousRegionState`, `newRegionState`, `regionAge`, `regionChunkCount` | Yes (state transition) | No | ❌ NOT_EXERCISED |

## Shared contract

- Emission is on the server thread only.
- `UTDEventProvider.subscribe(Set<UTDEventType>, Consumer<UTDEvent>)` returns a `Runnable`
  unsubscribe handle.
- A listener that throws `RuntimeException` is caught and silenced so a companion cannot disrupt the
  simulation tick.
- `SERVER_STOPPING` calls `UTDEventProvider.clearSubscriptions()`, so a same-JVM reload cannot keep
  stale registrations.
- Subscribing to an unsupported type is legal but never called. In this build all seven enum values
  are in the supported set.

## Live verification required (S5-G)

For each event type:

1. Register a listener through the public API.
2. Trigger the production condition without direct state injection.
3. Record event type, payload fields, world tick, chunk/region identity and listener thread.
4. Confirm the payload matches authoritative server state.
5. Confirm an unsubscribed listener receives nothing.
6. Restart and confirm cleared subscriptions do not leak.

## Status

- **Total event types:** 7
- **Source path mapped:** 7 of 7
- **Exercised live:** 0 of 7
- **Evidence bundle required:** `CAMPAIGN_EVIDENCE/S5-G/`

See `demo/slim/live_campaign` Amendment F for the exact specification.
