# AWE-4 Neighbourhood and Boundaries

This document defines who is a neighbour, when a neighbour may participate, and exactly what
happens at every boundary case. It is the authoritative reference for the checks implemented in
`RegionEcologyManager` and exercised by SP9 in `analysis/AWE4_VALIDATION/`.

## 1. Lattice and adjacency

- The unit is the chunk-local ecological unit, keyed by `(world, chunkX, chunkZ)`.
- Neighbours are the four cardinal chunk steps, in fixed order:

```text
(+1, 0), (-1, 0), (0, +1), (0, -1)
```

- The order is fixed so every sampler, planner and digest observes the same neighbourhood.
- Diagonal and corner contact are excluded. A corner-only contact has no shared edge over which
  material could move, and a diagonal kernel would be an unjustified modelling choice.
- The lattice is horizontal (chunk X/Z). There is no vertical transport between chunks or
  dimensions.
- The neighbourhood is bounded at four. There is no radius search, no spiral scan, no global scan
  and no iteration over unowned chunks.

## 2. Ownership

A chunk is owned when `RegionManager.getRegionForChunk(world, chunkPos) != null`. Ownership is
global to the live region set, not local to the region currently being serviced. Therefore:

- a selected chunk may exchange with an adjacent owned chunk that belongs to the same region or a
  different region;
- an unowned chunk is wilderness: it contributes no influence and no exchange;
- ownership never implies loading, and loading never implies ownership.

## 3. Participation rules

A unit can participate in an AWE-4 mechanism only if **all** of the following hold:

1. it is owned by a live region;
2. `world.isChunkLoaded(x, z)` is true at the time of the check;
3. a `LocalEcologyState` exists (`peekLocal != null`);
4. its `EnvironmentalState.isInitialized()` is true;
5. for litter exchange, its snapshot elapsed interval is positive.

The code never calls `getChunk`, never creates a chunk, never schedules a load and never mutates a
retained-but-unloaded state.

### 3.1 Case table

| Case | Influence (`neighbourSamples`) | Propagule pressure | Litter exchange | Notes |
| --- | --- | --- | --- | --- |
| Unowned wilderness | omitted | `0` | omitted | no ownership, no data |
| Owned, loaded, absent state | severity `0`, vegetation `1` | `0` | omitted | documented healthy-default convention for *condition* only |
| Owned, unloaded, retained state | severity `0`, vegetation `1` | `0` | omitted | retained state is never read or mutated |
| Owned, loaded, uninitialized | severity `0`, vegetation `1` | `0` | omitted | uninitialized is not a source |
| Owned, loaded, initialized, positive elapsed | actual severity/vegetation | actual source | participates | the only fully participating case |

The asymmetry between "condition" and "material/source" is deliberate:

- For **condition** influence, an owned-but-empty neighbour is treated as undisturbed vegetation
  (`severity 0`, `vegetation 1`). That is the existing AWE-2.5 convention and produces the outer
  edge of a transition zone.
- For **propagules and mass**, the same neighbour supplies nothing. A condition default must not
  fabricate seeds or litter. Treating an absent state as `L = 0` would create an artificial sink
  and violate conservation of the modelled field.

SP9 verifies all five cases, including that an unloaded neighbour's retained state is not mutated.

## 4. Snapshot capture and radius

Before any local unit is stepped, `captureSpatialSnapshot` copies:

1. every active (selected, loaded) unit for the current region step;
2. for each active unit, every cardinal neighbour that is owned, loaded and has a local state.

The snapshot therefore has radius one: active units plus their immediate cardinal partners. It
never grows with world size and never includes an unowned or unloaded neighbour. A unit that was
active earlier but is not in the current radius is not read.

The snapshot is the **only** input to:

- neighbour severity and vegetation samples;
- neighbour propagule pressure;
- litter-flux planning.

Live state is not read again for those decisions until the commit phase. This is the
double-buffer rule that makes the step order-independent.

## 5. Boundaries

### 5.1 Region boundary

Regions partition chunks. A region boundary is not a barrier by itself: if the neighbour chunk is
owned by another live region and is loaded, it participates normally. This is the intended
"neighbouring-region influence" behaviour.

The region service budget (`CHUNKS_PER_REGION = 2` per `REGION_STEP = 4` ticks) selects which
chunks take a full local step, but does not restrict which owned, loaded units can be transport
partners. A partner that did not step this tick can still donate or receive litter, using the
minimum of the two elapsed intervals.

### 5.2 Unowned boundary

An unowned neighbour is a **no-flux** boundary for material and a **no-source** boundary for
propagules. No zero value is invented, and no wilderness state is created. This is a deliberate
zero-gradient (Neumann-like) treatment, not a periodic boundary.

### 5.3 Unloaded boundary

An unloaded neighbour is also no-flux. The code checks `world.isChunkLoaded` before reading state
and before planning an exchange. A retained state may exist in `localEcologyByChunk`, but AWE-4
must not mutate a chunk that the server has unloaded. When the chunk reloads, its stored state is
used again; no flux is retroactively applied.

### 5.4 World boundary

Every key includes the world registry key. There is no cross-world exchange and no cross-world
propagule source.

### 5.5 Vertical and dimension boundary

The model is per chunk column. There is no transport between dimensions and no vertical neighbour
term. Substrate transport remains owned by the UTD substrate system.

## 6. Exactly-once pair semantics

For litter exchange:

- pairs are unordered; `(i, j)` and `(j, i)` are the same pair;
- the pair key is canonicalized by coordinate order;
- a `HashSet` deduplicates pairs discovered from both endpoints;
- the plan is sorted by `(first.x, first.z, second.x, second.z)`;
- each pair is committed once.

The plan includes a pair if **at least one** endpoint stepped this region step, and both endpoints
are owned, loaded, initialized and have a positive elapsed interval. The flux uses
`Δt = min(elapsed_i, elapsed_j)`, so an unstepped partner cannot contribute more time than the
stepping endpoint actually advanced.

A second pass at the same tick finds no endpoint with a positive elapsed interval (the local step
has advanced the per-chunk tick), so it plans nothing. SP17 verifies four unique pairs in a 2×2
grid, four commits, zero duplicates on a repeat pass, and snapshot immutability.

## 7. Retention and eviction

`MAX_LOCAL_UNITS = 32768` is unchanged. `localLastSeenTick` drives bounded retention of units no
longer owned by a live region. AWE-4 adds no second cache, no second registry and no unbounded map.

If a unit is evicted between planning and commit, the commit skips the pair rather than creating a
new state. The snapshot itself is local to one region step and is discarded afterwards.

## 8. Failure and deferral

- If the environment context cannot be sampled (chunk not loaded), `stepLocalEnvironment` returns
  `null`, the local process does not step, and `steppedChunks` does not include the unit.
- If no endpoint of a pair has a positive elapsed interval, the pair is not planned.
- If a state is uninitialized or absent at commit, the pair is skipped.
- No failure path fabricates a zero, creates a state, forces a load or mutates an unloaded chunk.

## 9. Boundary-related non-goals

Recorded as `NOT IMPLEMENTED` in `analysis/AWE4_VALIDATION/not_implemented.csv`:

- diagonal/corner transport;
- multi-chunk or unbounded dispersal kernels;
- periodic or wrapping boundaries;
- cross-world transport;
- forced chunk loading for neighbour reads;
- global mean-field coupling;
- player-dependent connectivity.

## 10. Evidence map

| Property | Experiment |
| --- | --- |
| Unowned neighbour ignored | SP9 |
| Owned absent state: condition default, no mass/seed | SP9 |
| Owned unloaded state neither read nor mutated | SP9 |
| Owned uninitialized state not a source | SP9 |
| Owned loaded initialized participates | SP9 |
| Exactly-once pair commit | SP17 |
| Order independence across chunk visit order | SP7 |
| Snapshot immutability | SP17 |
| No force-load / no global scan | SP9, SP18 |
| Persistence continuity at boundaries | SP16 |
