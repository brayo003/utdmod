# Public API and Third-Party Integration

UTD exposes a small, server-thread API in package `com.utdmod.api`. It is intentionally split
into a read surface and a validated write sink. Companion mods should not import
`com.utdmod.core`, `com.utdmod.tension` or `com.utdmod.ecology` implementation classes.

## 1. Version

```java
public static final int API_VERSION = 1; // UTDEnvironmentApi
public static final int SCHEMA_VERSION = 1; // SubstrateEvent
```

Check `UTDEnvironmentApi.API_VERSION` at startup and refuse to run against an incompatible
version. Additive fields do not bump the version; changing an existing method contract does.

## 2. Read API — `UTDEnvironmentApi`

```java
EnvironmentSnapshot snapshot(ServerWorld world, ChunkPos pos);
Runnable registerRegionChangeListener(RegionChangeListener listener);
int listenerCount();
```

`snapshot` never force-loads a chunk. Possible `Availability` values:

| Value | Meaning |
|---|---|
| `AVAILABLE` | Chunk loaded and a region is active; all fields valid. |
| `UNINITIALIZED` | Chunk loaded but has no stored substrate state (never perturbed); all values 0, explicitly not a genuine zero substrate record. |
| `NO_REGION` | Chunk loaded, has stored substrate, but below the region-formation threshold; chunk fields valid, region fields 0. |
| `CHUNK_UNLOADED` | Chunk not loaded; nothing read, all values 0. |
| `UNAVAILABLE` | Null world/position. |

`snapshot` is server-thread only: it throws `IllegalStateException` when called off the owning
server thread.

`EnvironmentSnapshot` fields: `availability`, `world`, `chunkX`, `chunkZ`, `localTension`,
`activation`, `memory`, `fieldDepth`, `transport`, `structuralResistance`,
`traversalExposure`, `regionIdentity`, `regionState`, `regionAge`, `regionMaturity`,
`regionChunks`, `treesCut`, `blocksMined`, `firesStarted`, `structuresBuilt`,
`animalsKilled`, `cropsHarvested`.

Region listeners run on the server thread and must not mutate world or substrate state. A
listener that throws is ignored so a faulty companion cannot break substrate integration.

```java
Runnable unregister = UTDEnvironmentApi.registerRegionChangeListener(change -> {
    if (change.type() == UTDEnvironmentApi.RegionChangeType.CREATED) {
        LOGGER.info("UTD region {} formed in {} with {} chunks",
            change.identityId(), change.world(), change.chunkCount());
    }
});
```

`RegionChangeType` values: `CREATED`, `STATE_CHANGED`, `DESTROYED`, `MERGED`.

## 3. Write API — `SubstrateEventSink`

```java
SubstrateEventSink.ApplyResult apply(ServerWorld world, SubstrateEvent event);
```

Validation (`SubstrateEventValidator.validate`) rejects: null event, missing source/event
type/chunk, `mappingVersion < 1`, non-finite or negative magnitudes, magnitudes above
`MAX_DISTURBANCE = 2.0`, null aspect keys, and aspect values outside
`[0, 1]`. Rejection carries a `RejectReason`; nothing is partially applied. The sink additionally
rejects an event whose `dimension` does not match the target world (`DIMENSION_MISMATCH`) and a
call made off the owning server thread (`WRONG_THREAD`).

```java
SubstrateEvent event = new SubstrateEvent(
    new Identifier("examplemod", "harvester"),   // sourceId
    1,                                           // mappingVersion
    new Identifier("examplemod", "harvest"),      // eventType
    world.getRegistryKey().getValue(),            // dimension (must match world)
    new ChunkPos(pos),
    world.getTime(),
    Map.of(AspectType.EXTRACTIVE, 0.25),           // aspectInputs, each in [0,1]
    0.10);                                        // disturbanceMagnitude <= 2.0
SubstrateEventSink.ApplyResult result = SubstrateEventSink.apply(world, event);
```

Aspect ids accepted by `resolveAspectId`: `industrial`, `entropic`, `thermal`, `arcane`,
`biological`, `hydrological`. `THERMAL` and `HYDROLOGICAL` are reserved and currently have no
downstream effect. When `modal_enabled=false`, aspect channels are skipped but a positive
disturbance still injects into the substrate impulse buffer.

## 4. Example adapter

`com.utdmod.api.example.CompanionCropGrowthAdapter` demonstrates the intended read-only pattern:

```java
double multiplier = CompanionCropGrowthAdapter.growthMultiplier(
    UTDEnvironmentApi.snapshot(world, chunkPos));
```

It returns `NEUTRAL = 1.0` when UTD data is unavailable or the chunk has no region, so the
companion behaves exactly like vanilla. The multiplier is bounded to `[0.5, 1.15]`. The class is
an example only; it is not registered and changes no vanilla or third-party behaviour.

A third-party mod integrates by:

1. Depending on `utdmod` (or copying the adapter logic) and checking `API_VERSION`.
2. Calling `snapshot` from its own server-thread hook.
3. Treating `CHUNK_UNLOADED`/`UNINITIALIZED`/`NO_REGION` as neutral.
4. Optionally calling `SubstrateEventSink.apply` when its own action should perturb the field.

## 5. Threading and safety

- All API calls are server-thread only. Client code must use the synced values in
  `TensionSyncState`, not this API.
- `snapshot` does not load chunks and does not create region records.
- The sink does not create or modify regions; regions are recomputed by the core refresh loop.

## 6. Real third-party integration status

A real third-party mod integration was **not** demonstrated in this environment. The
environment is offline and contains no licence-reviewed Fabric 1.20.4 companion mod. See
`PHASE9_1_INTEGRATION_REPORT.md`; the gap is classified BLOCKED, not PASS. The API and the
example adapter are implementation evidence only.
