# UTD 1.4.0 — Baseline Source Diagnosis (D1–D5)

**Campaign:** `UTD_ROAD_ECOLOGY_CLOSURE`
**Date:** 2026-11-17
**Repository:** `/home/lenovo/Git/new_world`
**Branch:** `main`
**HEAD:** `6a997755b235f5bd84590bc8d583b8cd8560973e`
**Phase:** Pre-repair. No source file was modified before this document and its hashes were written.

This document is the independent, pre-repair diagnosis required by Part II. It verifies the five
previously reported defects against the *current* source and the *current compiled candidate*,
establishes the exact call path and lifecycle of each affected subsystem, and states the repair
design that Part IX regression tests will be written against. It does not assume that the previous
campaign's conclusions are still true.

---

## 0. Preservation baseline

| Artefact | Value | Evidence |
|---|---|---|
| Repo root | `/home/lenovo/Git/new_world` | `raw/PRE_REPAIR_HASHES.txt` |
| Branch | `main` | same |
| HEAD | `6a997755b235f5bd84590bc8d583b8cd8560973e` | same |
| Working tree | dirty before this campaign (340 porcelain entries: 152 untracked, 123 modified, 56 deleted, 9 renamed) | `raw/PRE_REPAIR_GIT_STATUS.txt` |
| Repository candidate JAR | `build/libs/utdmod-1.4.0-road-ecology.jar` | same |
| Candidate SHA-256 | `1b5c695ebe678a3a47f06d97732cd055e9a3b7404d1175145174ac954846cd4e` | same |
| Installed client JAR | `/home/lenovo/.minecraft/instances/utd/mods/utdmod-1.4.0-road-ecology.jar` | same |
| Installed SHA-256 | `1b5c695ebe678a3a47f06d97732cd055e9a3b7404d1175145174ac954846cd4e` (matches) | same |

No `git reset`, `git clean`, `git stash`, checkout, restore, commit or push was run. Existing
validation evidence under `validation/UTD_140_POSTCAMPAIGN_DEEP_VALIDATION/` remains untouched and
is treated as a frozen input. All outputs of this campaign live under
`validation/UTD_ROAD_ECOLOGY_CLOSURE/`.

Pre-repair source hashes are recorded in `raw/PRE_REPAIR_SOURCE_HASHES.txt`. The analysis below is
valid for exactly those file contents.

---

## 1. D1 — Ecology manager registration (critical)

### 1.1 Source-level finding

`src/main/java/com/utdmod/UTDMod.java` lines 87–89 still contain:

```java
// Independent ecology/supplemental spawn systems are disabled in the deterministic substrate validation path.
// TensionSpawnEcology.register();
// RegionEcologyManager.register();
```

`RegionEcologyManager.register()` itself exists and is correct in isolation:

```java
public static void register() {
    ServerTickEvents.END_SERVER_TICK.register(RegionEcologyManager::onEndServerTick);
}
```

`RegionEcologyManager.onEndServerTick(...)` is the only consumer of:
`stressByRegion`, `successionByRegion`, `lowTensionTicksByRegion`, `previousStateByRegion`,
`localEcologyByChunk`, `LocalEcologyState`, and the block-mutating `applySuccessionAction(...)`
family. Its only production entry point is `register()`. A repository-wide search finds no other
call to `register()` or `onEndServerTick(...)` for this class:

```
src/main/java/com/utdmod/UTDMod.java:89:        // RegionEcologyManager.register();
```

(All other references to the class are to its *recording* API — `recordMiningHistory`,
`recordAnimalKilled`, `recordCropHarvested`, `recordFireStarted`, `recordStructureBuilt`,
`restoreFromPersistence`, `snapshotForPersistence`, `resetTransientCaches` — or read-only
diagnostics.)

### 1.2 Compiled-bytecode confirmation

The current candidate JAR was unzipped into `/tmp/opencode/utdjar` and `javap -p -c` was run on
`com/utdmod/UTDMod.class`. The disassembly is preserved at
`bytecode/UTDMod.javap.txt`; the targeted search is preserved at
`bytecode/registration_grep.txt`.

Result:

```
grep 'RegionEcologyManager.register|TensionSpawnEcology.register' in UTDMod bytecode:
NO MATCH (0 occurrences)
```

The complete set of UTD `register*` calls present in `UTDMod.onInitialize` bytecode is:

```
ExperimentCommands.register, HarnessCommands.register, HeadlessTestCommands.register,
ResearchBotCommands.register, ResearchCommands.register, ServerConsoleTestCommands.register,
TensionServerTick.register, TensionEvents.registerEvents,
ExperimentHarnessManager.register, DebugSpikeTensionPacket.registerServerReceiver,
ExperimentClientReportPacket.registerServer, HarnessInterventionReportPacket.registerServer,
ResearchAgentRegisterPacket.registerServer, ResearchAgentStatusPacket.registerServer,
UseCrystalPacket.registerReceiver, ModBlockEntities.registerBlockEntities,
ModBlocks.registerModBlocks, ModEntityAttributes.registerAllAttributes,
ModItemGroups.registerItemGroups, ModItems.registerModItems
```

`RegionEcologyManager` and `TensionSpawnEcology` are therefore compiled into the candidate but
their tick handlers are never subscribed. This independently confirms the previous campaign's
bytecode finding.

### 1.3 What *is* active, and why it masked the defect

The recording side of the ecology system is live through `TensionEvents`:

| Event | Recording call | Counter |
|---|---|---|
| break a log / other block | `recordMiningHistory` | `treesCut` or `blocksMined` |
| kill a passive animal | `recordAnimalKilled` | `animalsKilled` |
| harvest a mature crop | `recordCropHarvested` | `cropsHarvested` |
| verified flint/steel fire | `recordFireStarted` | `firesStarted` |
| verified block placement | `recordStructureBuilt` | `structuresBuilt` |

Those calls create `RegionHistory` entries and `LocalEcologyState` disturbance stamps. They do not
advance succession, because only the disabled tick handler calls `SuccessionModel.update(...)`.
This is exactly why a live session can show nonzero raw counters while
`succession.updated = 0`: the *inputs* are recorded, the *model* never steps. The prior campaign
observed precisely this (`succession.updated=0`, `lowTensionTicks=0`).

### 1.4 Lifecycle and dependency analysis (required before re-enabling)

* **Instantiation:** the class is a private-constructor utility; no instance is required. All state
  is static.
* **Server tick events:** `ServerTickEvents.END_SERVER_TICK` is a server-level (not world-level)
  event. It must be registered exactly once per JVM. Registering it twice would double-step every
  region and is therefore guarded.
* **Tick ordering:** today `TensionServerTick.register()` is called later in `onInitialize` than the
  commented ecology lines. `TensionServerTick` increments its tick counter, integrates substrate
  every 5 ticks and refreshes `RegionManager` every 20 ticks. If ecology is registered *before*
  `TensionServerTick`, its handler observes the previous tick counter and the pre-refresh region
  list. The intended ordering is:
  `TensionServerTick` (integrate + refresh regions) → `RegionEcologyManager` (step succession and
  mutate) in the same server tick. The repair registers ecology **after**
  `TensionServerTick.register()`.
* **Worlds:** `onEndServerTick` processes at most one region per `REGION_STEP = 4` ticks, chosen
  round-robin from the global `RegionManager.getRegions()` list, and resolves the region's world via
  `server.getWorld(region.getWorldKey())`. It is therefore multi-world safe and does not depend on
  the currently ticking world; it does not need `END_WORLD_TICK`.
* **Server startup / world reload:** `RegionManager.ensureHydrated(server)` runs on the first
  refresh and calls `RegionEcologyManager.resetTransientCaches()` then
  `restoreFromPersistence(record)` / `restoreLocalFromPersistence(...)`. With registration enabled,
  the first ecology step after hydration uses restored history, succession, stress and
  low-tension counters. Without a registration guard, a second `register()` (e.g. a test harness or
  a future reload path) would duplicate the handler; the repair adds an idempotence guard.
* **Duplicate / multiple-world execution:** one static handler is correct; the region list is
  global and each region names its own world. No per-world registration is needed and none exists.
* **Dependencies:** `RegionManager.refresh` must have run at least once for `getRegions()` to be
  non-empty. Because ecology is registered after `TensionServerTick`, the first tick that satisfies
  `tick % 4 == 0` and `tick % 20 == 0` (tick 20) sees a refreshed region list. The earlier
  `tick % 4 == 0` steps (4, 8, 12, 16) simply see an empty list and return.
* **TensionSpawnEcology:** its `push`/`pop` calls are already invoked from `SpawnHelperMixin`, but
  without `register()` no `ENTITY_LOAD` handler consumes the context and no `END_WORLD_TICK`
  handler exists. Re-enabling it restores contextual spawn weighting; it does not feed succession.
  It is re-enabled together with the ecology manager because both were disabled by the same
  "deterministic substrate validation path" switch and both are part of the intended 1.4.0 runtime.

### 1.5 Verdict (pre-repair)

**RUNTIME DISABLED.** The source exists and is compiled, the recording path is active, but the
succession/recovery tick never executes. This is a critical defect; no gameplay ecology claim can
be made until it is corrected and proven with a nonzero, per-region succession update count.

### 1.6 Repair design

1. Register `RegionEcologyManager` after `TensionServerTick.register()`.
2. Add an idempotence guard (`registered` flag) in `RegionEcologyManager.register()`.
3. Re-enable `TensionSpawnEcology.register()` in the same lifecycle position.
4. Add observational counters (`regionSteps`, `successionUpdatesRegional`,
   `successionUpdatesLocal`, `regionsProcessed`, `lastProcessedTick/Identity`) with read-only
   getters, surfaced through `/utdserver ecology` and a periodic `[ECOLOGY-RUNTIME]` line.
5. Prove runtime activation by observing counters increase **and** a `SuccessionState` stage /
   progress change for a disturbed region — not merely the counter.

---

## 2. D2 — Spatial sampler coverage

### 2.1 Implementation

`SpatialTrafficLedger` divides a 16×16 chunk surface into a 4×4 grid of 4×4-block cells
(`GRID=4`, `CELLS=16`, `CELL_SIZE=4`). `GrassWearActuator.wearSpatialTraffic(...)` iterates every
cell, and for each wearable cell asks the **ledger** for a cursor:

```java
int cursor = ledger.nextSampleCursor(RoadWearModel.COLUMNS_PER_CELL);   // COLUMNS_PER_CELL = 2
for (int c = 0; c < COLUMNS_PER_CELL; c++) {
    int slotSize = CELL_SIZE * CELL_SIZE;                               // 16
    int slot = Math.floorMod(cursor + c, slotSize);
    int x = startX + gx * CELL_SIZE + (slot % CELL_SIZE);
    int z = startZ + gz * CELL_SIZE + (slot / CELL_SIZE);
    ...
}
```

`SpatialTrafficLedger.nextSampleCursor` is a **single shared** `int sampleCursor` advanced by
`advance` on every call:

```java
public int nextSampleCursor(int advance) {
    int current = sampleCursor;
    sampleCursor = Math.floorMod(sampleCursor + advance, GRID * GRID); // modulus 16
    return current;
}
```

### 2.2 Why this starves columns

The cursor is shared by all 16 cells, and its modulus is the slot count of **one** cell (16). With
`k` eligible cells, one pass advances the shared cursor by `2k` (mod 16). Each cell only ever sees
the two-slot window starting at the cursor value that happens to be current when that cell is
visited.

For the common straight-route case `k = 4` (one row of cells), one pass advances by 8. The cursor
therefore alternates between two values (period 2 because `gcd(8,16)=8`). Each cell sees exactly
two two-slot windows: `{0,1}` and `{8,9}` for cell 0, `{2,3}` / `{10,11}` for cell 1, etc. Over any
number of passes, each cell visits **4 of its 16 columns**; 12 columns per cell are never sampled.
The collective chunk view can still look covered because the four cells happen to occupy disjoint
slots in one pass, which is why the previous campaign reported "a chunk with E=4 only reaches four
of sixteen column slots per cell" and why the defect is easy to miss from a coarse screenshot.

A direct simulation of the production arithmetic is preserved at
`raw/sampler_coverage_simulation.txt`:

```
current shared-cursor implementation
  cell 0: slots reached over 8 passes = [0, 1, 8, 9]  (4/16)
  cell 1: slots reached over 8 passes = [2, 3, 10, 11]  (4/16)
  cell 2: slots reached over 8 passes = [4, 5, 12, 13]  (4/16)
  cell 3: slots reached over 8 passes = [6, 7, 14, 15]  (4/16)
total distinct (cell,slot) pairs: 16 of 64
```

### 2.3 Additional observations

* **Fairness:** the shared cursor makes coverage a function of how many cells are eligible and in
  which order they are visited. A change in traffic width changes which columns are reachable.
* **Boundedness:** the per-pass work is bounded (`COLUMNS_PER_CELL` per eligible cell), which is
  good and must be preserved.
* **Persistence:** the single cursor is persisted as `cursor` in the ledger NBT, so the starvation
  pattern also survives save/restart.
* **Exposure sensitivity:** the stage is computed per cell from `max(exposure, durableWear)` plus a
  bounded neighbour bonus, so exposure correctly controls *whether* a cell is worn; it does not
  control *which columns* within the cell can ever be reached.

### 2.4 Verdict (pre-repair)

**FAIL (coverage).** Sampling is bounded but not eventually exhaustive per cell. The geometry
defect is structural, not a tuning issue.

### 2.5 Repair design

* Replace the single cursor with one rotating cursor **per cell** (`int[CELLS]`), each advanced by
  `COLUMNS_PER_CELL` per wear pass for that cell.
* Keep the public single-argument `nextSampleCursor(int)` for compatibility (it operates on cell 0),
  and add `nextSampleCursor(int cellIndex, int advance)` used by the actuator.
* Persist all 16 cursors in an additive `cursors` int array; read legacy `cursor` as cell 0's
  cursor when the array is absent. No contract-version bump is required because the new key is
  additive and old readers ignore it.
* Preserve the bound: exactly `COLUMNS_PER_CELL` mutation attempts per eligible cell per pass.
* Regression test: for each cell, after `slotSize / COLUMNS_PER_CELL = 8` passes, all 16 slots are
  reached, with or without interleaved cells.

---

## 3. D3 — Terrain surface identification

### 3.1 Implementation

`SpatialBehaviorHelper.findSurfaceBlock(world, x, z)` scans from `world.getTopY()` downward and
returns the **first non-air block**:

```java
for (int y = world.getTopY(); y > world.getBottomY(); y--) {
    BlockPos pos = new BlockPos(x, y, z);
    if (!world.getBlockState(pos).isAir()) {
        return pos;
    }
}
```

`wearColumnTo(...)` then classifies that block through
`TerrainMutationSafety.canWearAsRoad` (only `GRASS_BLOCK` and `DIRT`):

```java
BlockPos surfacePos = findSurfaceBlock(world, x, z);
Block existing = world.getBlockState(surfacePos).getBlock();
if (!isPathEligibleBlock(existing)) return -1;   // canWearAsRoad => grass/dirt only
```

### 3.2 Failure cases

| Column top | `findSurfaceBlock` returns | `canWearAsRoad` | Result |
|---|---|---|---|
| grass block, air above | grass block | true | wears (correct) |
| short grass above grass block | **short grass** | false | no wear (defect) |
| tall grass above grass block | **tall grass** | false | no wear (defect) |
| flower above grass block | **flower** | false | no wear (defect) |
| leaves above grass block | **leaves** | false | no wear (defect) |
| leaves above air above grass | **leaves** | false | no wear (defect) |
| dirt under leaves | leaves | false | no wear (defect) |
| water column | water | false | no wear (correct: protected) |
| stone surface | stone | false | no wear (correct: not road soil) |
| player-placed planks over grass | planks | false | no wear (correct: protected) |
| existing dirt path | dirt path | false | idempotent (correct) |
| sapling / crop | sapling/crop | false | no wear (correct until cleared) |

The defect is not that ineligible blocks are protected — that part is correct. The defect is that
**decorative cover and canopy blocks are treated as the ground**, so valid soil underneath is never
identified. The same function is used by `wearColumnTo` and `wearPathAtY`, so the defect affects
both the spatial road path and the legacy corridor path.

### 3.3 Verdict (pre-repair)

**FAIL (surface resolution).** The topmost-non-air rule conflates cover with ground. Leaves and
canopy blocks additionally let trees act as accidental road barriers.

### 3.4 Repair design

Introduce an explicit cover-resolution step in `findSurfaceBlock`:

1. Scan downward from the top.
2. Skip **air** and **passable decorative cover**: short/tall grass, ferns, dead bush, small/tall
   flowers, leaves/canopy, snow layers. These are never mutated and never treated as soil.
3. Stop at the first non-cover block. That block is the candidate ground/obstruction.
4. Apply the existing ownership rules to the candidate:
   * natural soil (`grass`, `dirt`) → wearable;
   * existing road materials → progression rules (D4);
   * stone/sand/gravel → not wearable by road (ecology only);
   * water/fluid → stop, never wear through;
   * logs, player blocks, functional/valuable blocks → stop, protected.
5. Never mutate the cover block itself. The actuator writes only the resolved ground block.
6. Keep the TOCTOU re-read immediately before writing.

This makes the rule "the intended ground surface is the first non-cover block", not "the first
non-air block". Regression tests must cover grass+short grass, grass+leaves, grass+flower,
water, stone, player block and existing path.

---

## 4. D4 — Material composition evolution

### 4.1 Implementation

`RoadWearModel.compositionFor(x, z, stage)` is a pure deterministic function of coordinate hash and
stage:

| Stage | Density roll | Material roll | Composition |
|---|---|---|---|
| `NATURAL` | — | — | `NONE` |
| `INITIAL_WEAR` | `< 0.30` | — | `EXPOSED_DIRT` (→ `DIRT`) |
| `ESTABLISHED_TRAIL` | `< 0.74` | `< 0.80` → `DIRT_PATH` else `EXPOSED_DIRT` | path / dirt |
| `ESTABLISHED_ROAD` | `< 0.93` | `< 0.65` → `DIRT_PATH` else `COARSE_DIRT` | path / coarse |

Integer part of the **material** hash selects the stage-3 composition. The prior composition audit
found a mismatch band at material hash `[0.65, 0.80)`: those columns are `DIRT_PATH` at
`ESTABLISHED_TRAIL` (`material < 0.80`) but must become `COARSE_DIRT` at `ESTABLISHED_ROAD`
(`material >= 0.65`).

### 4.2 The immutability proof

`wearColumnTo` writes only if `isPathEligibleBlock(existing)` is true, and that predicate is
`TerrainMutationSafety.canWearAsRoad`:

```java
public static boolean canWearAsRoad(GroundMaterial material) {
    return material == GRASS_BLOCK || material == DIRT;
}
```

Consequences for a column that already carries a road material:

| Existing | Target | Eligible? | Result |
|---|---|---|---|
| `DIRT_PATH` | `COARSE_DIRT` | no (`DIRT_PATH` not grass/dirt) | stays path — stage-3 mismatch band |
| `COARSE_DIRT` | `DIRT_PATH` | no | stays coarse |
| `DIRT` (stage-1) | `DIRT_PATH` | yes (dirt) | evolves correctly |
| `DIRT` | `COARSE_DIRT` | yes | evolves correctly |

So the composition lattice is one-way-capped at `DIRT_PATH`: once a column becomes a path it can
never become the later-stage coarse composition. The final road is therefore biased toward
`dirt_path` exactly where the stage-3 hash demands `coarse_dirt`. The previous campaign measured
12 mismatches out of 214 worn columns, **all** `dirt_path` where `coarse_dirt` was expected, in the
`[0.65,0.80)` band. That measurement is consistent with this source defect.

### 4.3 Additional constraints to preserve

* Composition must remain deterministic per coordinate and stage (no random flicker).
* A later wear pass must never downgrade a more advanced material (no path→dirt, no coarse→path).
* Ecology must not rewrite `DIRT_PATH` (already enforced by `isRoadSurface` / recovery rules).
* Player-placed blocks must never be replaced.

### 4.4 Verdict (pre-repair)

**FAIL (composition evolution).** Deterministic composition is correct at first placement, but the
accumulated road cannot reach its own stage-3 specification. This is a state-lattice bug, not a
hash or probability bug.

### 4.5 Repair design

Add a monotone progression rule, expressed over the pure `RoadWearModel.Composition` lattice:

```
NONE(0) < EXPOSED_DIRT(1) < DIRT_PATH(2) < COARSE_DIRT(3)
```

* Natural soil (`GRASS_BLOCK`, `DIRT`) remains eligible for any target (initial formation).
* An existing road material may be replaced only when the target composition is **at the same or a
  later ladder position** than the existing composition.
* Equal target is idempotent (no write).
* Lower target is refused (no downgrade, no flicker).
* `COARSE_DIRT` produced by ecology remains non-wearable to a lower road stage, preserving the
  no-downgrade rule; it may still be claimed by ecology recovery (independent contract).
* Add pure regression tests for the lattice and the `[0.65,0.80)` band specifically.

---

## 5. D5 — Dormant-region restoration

### 5.1 Persistence path

`RegionPersistentState` stores, per stable `identityId`: world, chunk membership, age, maturity,
state name, history, succession, stress, low-tension ticks, previous state, last-seen stamps and a
`live` flag. `RegionManager.ensureHydrated(server)` restores every record into
`previousRegionByChunk` / `previousRegionsById` and calls `RegionEcologyManager.restoreFromPersistence(...)`.

Crucially, hydration does **not** put restored regions into the live `regions` list. The live list
is rebuilt exclusively from substrate during `RegionManager.refresh(...)`:

```java
for (Map.Entry<ChunkPos, SubstrateState> entry : substrateView.entrySet()) {
    ...
    double t = SubstrateObservationModel.computeLocalTension(entry.getValue());
    if (t > TensionThresholds.CHUNK_REGION_FORMATION_THRESHOLD) {   // 0.02
        activeChunks.put(pos, t);
    }
}
...
if (activeChunks.isEmpty()) continue;
```

A DORMANT region is, by definition (`Region.getState()` default branch), below the
`GROWING`/`STRAINED` tension and maturity conditions. After a restart its chunks usually also fall
below the 0.02 formation threshold (substrate decay, no recent activity). Then:

1. `activeChunks.isEmpty()` for that area → no component is discovered.
2. `nextRegions` does not contain the identity.
3. `regions` becomes empty (or omits it).
4. `RegionPersistentState.capture(...)` sees the identity as **non-live**, marks the record
   `live=false`, and starts the 7-day retention clock.
5. `RegionEcologyManager` (once registered) has no region to step; the restored history and
   succession state sit in static maps but are unreachable.
6. `/utdserver regions` reports `total=0` even though persisted records exist.

This is exactly the prior campaign's observed combination: persisted records present,
`live=0`, `total=0`, no succession updates.

The failure is not a serialization failure. It is a **region-discovery** failure: persistence is
used only for identity inheritance of *already-active* components, never as a source of live
regions.

### 5.2 What must be preserved

* Stable identity (`identityId`) across restart, with no duplicate identity.
* Age/maturity/history/succession/stress/low-tension counters.
* Chunk-local ecological units (already keyed by world+chunk and restored independently).
* No resurrection of genuinely retired identities: retention rules and the monotonic allocator
  remain authoritative.
* No duplicate region creation when a persisted identity is already represented by an active
  component.
* No overlapping chunk ownership between two live regions.
* DORMANT must remain a live, processable state, not be promoted to GROWING merely to pass a test.

### 5.3 Verdict (pre-repair)

**FAIL (restoration).** Persisted DORMANT regions are not restored to the live region set. The
system silently loses their ecological continuity on restart.

### 5.4 Repair design

After active-component discovery in `RegionManager.refresh`, add a deterministic restoration pass
over persisted records (sorted by `identityId`):

1. Skip records whose world is not loaded by this server.
2. Skip records with no currently loaded member chunk (do not materialise absent worlds/areas).
3. If the record's identity is **not** claimed by an active component:
   * build a `Region` with the record's identity, age, maturity and chunk membership;
   * derive its aggregate statistics from whatever substrate samples are actually present (missing
     chunks are excluded from the mean, never zero-filled);
   * claim the identity and register its chunks in `nextRegionByChunk`;
   * do not increment `totalRegionsCreated` (it is a restoration, not a creation).
4. If the identity **is** already live:
   * merge any loaded record chunks not already owned into that region (preserving identity and
     membership); never create a second region with the same identity.
5. Exclude chunks already owned by a different active region to prevent overlapping ownership.
6. Keep age/maturity rather than re-aging on restoration; the next active refresh resumes the
   normal age/maturity update.
7. Emit no spurious `CREATED` lifecycle event for a restored identity (its predecessor is the
   same identity).

Pure, world-free helpers will be extracted so restoration can be regression-tested without a live
server. Runtime proof requires save → stop → restart → reload → observe the same identity with a
DORMANT/GROWING state, `live=true` persistence, and continued succession updates.

---

## 6. Cross-cutting findings relevant to later parts

### 6.1 Multi-vector inputs are live but ecologically disabled

All six `RegionHistory` counters receive events (section 1.3). `DisturbanceInterpreter` defines six
weighted vectors and a per-step `Breakdown`. But `DisturbanceInterpreter.interpret(...)` is called
only from `RegionEcologyManager.disturbanceBreakdown(...)`, which is called only from the disabled
`onEndServerTick`. Therefore, pre-repair, the multi-vector model is **implemented but
runtime-disabled** and cannot affect ecological state. This is the baseline for Part III; the
theory audit is in `theory/MULTIVECTOR_SOURCE_AUDIT.md`.

### 6.2 `S` and baseline are substrate variables, not ecology variables

`S` is `SubstrateState.structuralResistance` (neutral 0.5, range [0,1]) with the derivative in
`FieldDerivative.computeUnified(...)`. `B` is `SubstrateState.baseline` with local drive, regional
pull and damping. Both are integrated every 5 ticks by `ChunkTensionData` and are already active in
the candidate. They are *not* defined inside the succession model; ecology sees them only via
`RegionalSubstrateState` (`meanTension`, `meanDepth`, `meanMemory`, `meanActivation`) and via
`RegionalBaseline.persistentContribution(...)`. The exact source definitions and causal paths are
audited in `theory/S_AND_BASELINE_SOURCE_AUDIT.md`.

### 6.3 Prior positive road results remain valid inputs

Stage progression, curved geometry, terrain protection and idle persistence were demonstrated by
the previous campaign. This campaign must not discard them; R1–R7 will re-measure after D2–D4 are
repaired. Continuity and branch connectivity remain unproven until then.

---

## 7. Pre-repair D1–D5 summary

| Defect | Source status | Runtime status in candidate | Evidence | Planned repair |
|---|---|---|---|---|
| D1 registration | call commented out | **RUNTIME DISABLED** | source line 89; bytecode 0 matches; prior live counters | register after substrate tick, idempotent guard, counters |
| D2 sampler coverage | shared cursor, modulus 16 | active but **FAIL** coverage (4/16 slots per cell at k=4) | `SpatialTrafficLedger.nextSampleCursor`; simulation 16/64 pairs | per-cell cursors, additive NBT, bounded work |
| D3 surface resolution | topmost non-air | active but **FAIL** on cover/canopy | `SpatialBehaviorHelper.findSurfaceBlock` | skip decorative cover/leaves, stop at ground/obstruction |
| D4 composition evolution | `canWearAsRoad` grass/dirt only | active but **FAIL** stage-3 coarse band | composition table + prior 12/214 mismatch | monotone composition lattice |
| D5 dormant restoration | records not seeded into live set | **FAIL** after restart | refresh builds only from T>0.02; prior total=0 | deterministic persisted-region restoration pass |

**Overall pre-repair engineering verdict:** the candidate contains the intended architecture, but
the ecological succession runtime is unregistered and three of the four active spatial mechanisms
have structural defects. No multi-vector, `S`/baseline or gameplay acceptance claim is currently
supported. Repairs proceed in the order D1 → D2 → D3 → D4 → D5, followed by regression tests and a
new candidate build before any gameplay experiment.
