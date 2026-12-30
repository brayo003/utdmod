# MARL Observation Contract

Two versioned contracts are defined; they share a 32-element wire shape but are **not** semantically interchangeable.

## Historical observation contract (`utd-marl-historical-obs-v1`)
Defined in `HistoricalObservationContract.java` and `observation_schema_historical_v1.json`.

Layout: 5 spatial blocks × 6 features + 2 position values = 32:
- blocks in order `SELF, N, S, W, E` at grid offsets `(0,0),(0,-1),(0,1),(-1,0),(1,0)`;
- features per block: `activation, memory, field_depth, baseline, structural_resistance, resource_norm`;
- indices 30,31: `x / max(1,width-1)`, `y / max(1,height-1)` on the historical 32×32 grid.

Condition B is identity over this full 32-D observation. `resource_norm` is the historical environment's resource field normalized by initial resource; there is no Java/Minecraft substrate field with those semantics. Position is historical grid position, not chunk-local position.

Validation: non-null, exact length 32, every element finite.

## Minecraft skeleton observation contract v1 (`utd-minecraft-skeleton-obs-v1`)
Defined in `MinecraftObservationContract.java`, `MinecraftObservation.java`, `MinecraftObservationAdapter.java`, and `observation_schema_minecraft_v1.json`.

Authoritative source: **only** `ChunkTensionData.getPublishedSubstrateView()` (which, per existing documented startup contract, falls back to the working boundary view before the first published epoch). Production sampling never reads mutable integration internals directly.

Layout: 32 values:
- blocks in chunk order `SELF, N, S, W, E` with chunk offsets `(0,0),(0,-1),(0,1),(-1,0),(1,0)`;
- features per block: `activation, memory, field_depth, baseline, structural_resistance, resource_norm`;
- indices 30,31: local in-chunk position `(entityX - chunkStartX)/16.0`, `(entityZ - chunkStartZ)/16.0`.

`resource_norm` is **unsupported** in Java/Minecraft. The wire value is the explicit sentinel `0.0` and metadata records `resource_supported=false`; a zero must not be interpreted as a depleted resource.

Missing/unpublished cardinal chunk: all six features are `0.0`, and the chunk's bit is clear in `chunk_presence_mask` (bit 0 SELF, 1 N, 2 S, 3 W, 4 E). Diagonal/distant chunks are not read.

Finite validation: non-finite substrate features or entity coordinates throw `ObservationContractException` with explicit reasons (`NULL_DATA`, `NULL_VIEW`, `NON_FINITE_SUBSTRATE`, `NON_FINITE_ENTITY_POSITION`). Controller observation checks also reject null, schema mismatch and non-finite observations, falling back to `HOLD`.

Metadata attached to each sample: schema id, published epoch id, published world tick, sampled server tick, chunk x/z, entity x/z, presence mask, resource-supported flag.

## Compatibility gate
The Minecraft contract explicitly declares `compatible_with_historical_policy=false`:
1. `resource_norm` is an unsupported sentinel (historical values were real normalized resources);
2. position semantics differ (local in-chunk coordinates vs 32×32 grid coordinates);
3. publication/authority differs (authoritative Java published snapshot).

Adapters must not silently substitute values to force compatibility.
