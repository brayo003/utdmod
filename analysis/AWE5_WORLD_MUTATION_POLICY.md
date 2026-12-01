# AWE-5 World Mutation Policy

**Stage:** AWE-5 — Interpretation and Actuator Integration
**Date:** 2026-11-19 (recheck; original AWE-5 record dated 2026-11-18)
**Applies to:** `com.utdmod.field.EcologicalVegetationActuator`
**Machine-readable companion:** `analysis/AWE5_VALIDATION/world_mutations.csv`

This policy defines every condition under which the AWE-5 actuator may change the Minecraft world,
and every condition under which it must not. The implementation enforces the policy structurally, not
by convention: there is exactly one write site in the class and it is preceded by an air re-read and
a vanilla `canPlaceAt` survival check.

---

## 1. Authority and ownership

1. **Server-side only.** The actuator receives a `ServerWorld` from
   `FieldActuatorRegistry.actuateAll`, which is called from `TensionServerTick.tickSubstrate` on the
   server thread. No client path exists.
2. **Chunk ownership by the existing integration set.** The chunk being evaluated is a member of
   `ChunkTensionData.collectLoadedIntegrationCandidates(...)`, i.e. it already has substrate state and
   is loaded. AWE-5 does not invent a second ownership rule.
3. **No new state store.** The actuator reads `RegionEcologyManager`'s existing local ecological unit
   (`peekLocal` semantics through `localEcologySnapshot`) and the existing AWE-4 neighbour source
   through `localPropagulePressure`. Neither accessor creates or advances a unit.
4. **No player dependence.** No player position, inventory, permission, score, gamemode or proximity
   is an input. Progression cannot be gated or accelerated by a player.

---

## 2. Hard preconditions (checked before any world read)

| Precondition | Failure result |
|---|---|
| `world != null`, `interpretation != null` | `THRESHOLD_NOT_MET` |
| `interpretation.chunkPos != null`, `semantics != null`, `substrate != null` | `THRESHOLD_NOT_MET` |
| chunk is loaded (`SpatialBehaviorHelper.isChunkLoaded`) | `THRESHOLD_NOT_MET` |
| `deepHistory ≥ 0.10`, `memory ≥ 0.04`, `stress ≤ 0.65` (finite) | `THRESHOLD_NOT_MET` |
| cadence permits evaluation (200-tick interval, 1200-tick post-placement cooldown) | `THRESHOLD_NOT_MET` |
| local ecological unit exists | `NO_TARGET` (never created) |
| `VegetationEstablishment.decide` returns a cover | `THRESHOLD_NOT_MET` |

No world block is read or written unless all of these pass.

---

## 3. Target-site rules

The single write site is guarded by the following rules. Any failure rejects the candidate; the
actuator then tries its next deterministic candidate (at most four) and never broadens the search.

### 3.1 Loaded chunk only

```java
if (!SpatialBehaviorHelper.isChunkLoaded(world, x, z)) { skippedUnsafe++; continue; }
```

Candidate columns are selected inside the evaluated chunk, so this is normally true. It is checked
anyway and a false value rejects the candidate. **No chunk ticket is added, no chunk is generated and
no chunk manager is accessed.** Verified by V6 (`no_forceload`) and V9 (`unloaded_chunk_rejected`).

### 3.2 Target must be air, and must still be air immediately before the write

```java
BlockState current = world.getBlockState(target);
if (current == null || !current.isAir()) { skippedOccupied++; continue; }
world.setBlockState(target, cover.getDefaultState());
```

The second read is the TOCTOU guard. It makes replacing an existing block impossible even if the
world changed between planning and writing. This is the **only** `setBlockState` call in the class
(V6 `single_write_site`, `write_guarded_by_air`).

Immediately before that single write the chosen vanilla block must accept the site itself:

```java
if (!cover.getDefaultState().canPlaceAt(world, target)) { skippedUnsupported++; continue; }
world.setBlockState(target, cover.getDefaultState());
```

This is the final vanilla survival check, so the actuator never writes a plant that the game would
reject on the next neighbour update (V6 `vanilla_survival_checked`, V18 `vanilla_survival_checked`).

### 3.3 Surface must be plantable natural soil

`TerrainMutationSafety.isPlantableSoil(...)` accepts exactly `GRASS_BLOCK`, `DIRT`, `COARSE_DIRT`.
Everything else is rejected, including:

- `STONE`, `SAND`, `GRAVEL` (valid ecological substrate, not plantable cover support);
- `DIRT_PATH` (`ROAD_SURFACE`, road-owned and never a vegetation site);
- `OTHER`: planks, logs as placed blocks, glass, containers, functional blocks, fluids, farmland,
  player-placed support blocks, and any modded block not in the classification.

This is the primary player-structure protection: a player-built floor of planks/stone/cobble is not
plantable, so the actuator cannot decorate it.

### 3.4 Open neighbourhood (3×3×2)

For `dx,dz ∈ {-1,0,1}` and `dy ∈ {0,1}`, excluding the target itself, every position must be:

- in a loaded chunk; and
- air, or a recognised natural decorative cover
  (`SHORT_GRASS`, `TALL_GRASS`, `FERN`, `LARGE_FERN`, `DEAD_BUSH`, `SNOW`, `VINE`, or the
  `SMALL_FLOWERS` tag).

Anything else — a wall, ceiling, roof, fence, torch, container, sign, machine, crop, or an unloaded
neighbour — rejects the site. This is what prevents vegetation from appearing inside or against a
player structure. Verified by V6 (`unloaded_neighbour_refused`) and V17 (`structure_obstruction`).

### 3.5 Height and light

- The target must satisfy `bottomY ≤ y < topY`.
- Vanilla light at the target must be `≥ 9` (`MIN_LIGHT`). Darkness rejects the site.

### 3.6 Column resolution

`resolveTarget` reads the `MOTION_BLOCKING_NO_LEAVES` heightmap and walks down at most three steps
from the first position above the highest motion-blocking block. Only an air position directly above
plantable soil is accepted. Existing ground cover (grass, flowers, snow, crops), trunks, walls and
fluids therefore produce no target instead of being overwritten. This preserves existing vegetation
by construction.

---

## 4. What the actuator can never do

| Operation | Status |
|---|---|
| remove or replace any existing block | **impossible**: one write, air-only, TOCTOU re-read |
| write into a fluid, container, block entity or functional block | **impossible**: target must be air; surface must be plantable soil; neighbourhood must be open |
| write more than one block per placement | each placement is a single `setBlockState`; at most two placements per evaluation |
| write outside the evaluated chunk | candidate columns are intra-chunk; neighbour chunks are only read for the guard |
| force-load or generate a chunk | no ticket, no chunk-manager access |
| scan globally or across regions | at most four columns × three surface steps × 27 neighbour reads |
| persist a mutation ledger | none; no AWE-6 fields added |
| mutate based on wall-clock or world RNG | deterministic SplitMix64 on seed + chunk + state |
| spawn entities, build structures, change weather or gameplay rules | no such call exists |
| bypass Memory/Depth/interpretation | decision consumes only interpreted semantics + existing ecology state |

---

## 5. Rate bounds

| Bound | Value | Effect |
|---|---|---|
| candidate columns per evaluation | 4 | at most 4 columns inspected |
| placements per evaluation | 2 | at most 2 writes |
| per-chunk evaluation interval | 200 ticks | one evaluation per 10 s per chunk |
| post-placement cooldown | 1200 ticks | 60 s quiet period after a success |
| cooldown-map cleanup | every 6000 ticks, margin 2400 | transient memory bounded |
| surface scan depth | 3 | no deep column scan |

With the existing integration candidate set, this is a small constant per evaluated chunk and no
global work. Headless cost is reported in `AWE5_PERFORMANCE_REPORT.md`; live TPS is
`NOT EXERCISED`.

---

## 6. Idempotence and persistence

- A successful placement makes the target non-air. Re-evaluating the same chunk and state selects
  the same candidate columns and rejects them as `TARGET_NOT_AIR`. Idempotence is therefore
  **structural** and survives server restart with no persisted bookkeeping.
- The cooldown/evaluation maps are transient; losing them on restart only causes at most one early
  re-evaluation, which is a no-op for an unchanged world.
- No persistent field, schema version, NBT key or save-format change was added. AWE-6 owns
  persistence and dormant catch-up. Verified by V15.

---

## 7. Failure and logging behaviour

- Any unexpected `RuntimeException` reschedules the chunk and is rethrown, so the existing
  `actuateAll` accounting records a failure rather than silently swallowing it.
- A rejected candidate increments an observational counter (`skippedOccupied`, `skippedUnsafe`,
  `missingLocalState`) and continues.
- A successful write emits the existing causal log and `ExperimentLogger` decision record described
  in `AWE5_STATE_TO_WORLD_MAPPING.md` §5.
- Counters are observational only; no decision reads them.

---

## 8. Interaction with the existing mutation paths

- **Region visual layer:** the actuator never removes cover or restores ground; the visual layer
  never overwrites a placed plant because its own cover write also requires air. The two compose by
  first-writer-wins on an air column.
- **Road wear:** `DIRT_PATH` is excluded from plantable soil, so vegetation never grows on an
  established road and never undoes road wear.
- **Resource regeneration / settlement structure:** those actuators place on their own validated
  surfaces. AWE-5 adds no rule that selects or converts their blocks; the open-neighbourhood guard
  treats a placed campfire, hay or torch as an obstruction and rejects the column.
- **TerrainMutationSafety:** the new predicate is additive. Existing `isNaturalSoil`,
  `canWearAsRoad`, `isRoadSurface` and `canEcologicallyMutate` are unchanged.

---

## 9. Residual risk and limitations

1. Minecraft does not expose block-placement provenance. A player-placed grass/dirt block is
   indistinguishable from natural soil. Safety is therefore achieved by **air-only writes** plus the
   open-neighbourhood guard: the actuator cannot replace a player's block, but it can place a plant
   in an empty column above natural-looking soil that a player happened to leave open.
2. The heightmap scan is depth-limited to three blocks. A valid soil surface buried under more than
   three blocks is not found; this is a deliberate work bound, not a safety issue.
3. Live behaviour (block acceptance, client rendering, chunk unload/reload, multiplayer) is
   `NOT EXERCISED` in this environment. See `AWE5_VALIDATION_REPORT.md` for the exact verdicts.
4. The policy does not attempt to protect naturally generated structures by identity. It relies on
   their blocks being non-plantable surfaces or obstructions, which holds for walls, floors, roofs,
   torches, chests and similar structure blocks.
