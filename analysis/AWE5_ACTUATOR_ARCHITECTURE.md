# AWE-5 Actuator Architecture

**Stage:** AWE-5 — Interpretation and Actuator Integration
**Baseline commit:** `6a997755b235f5bd84590bc8d583b8cd8560973e`
**Date:** 2026-11-19 (recheck; original AWE-5 record dated 2026-11-18)
**Scope:** additive completion of the production
`substrate → interpretation → actuator → Minecraft world` chain for the ecological vegetation
layer.

---

## 1. What already existed and what AWE-5 adds

Before AWE-5 the production tick already contained the causal chain

```
ChunkTensionData.integrateAllSubstrateStates(serverWorld, candidates)
        ↓
InterpretationService.interpretWorld(serverWorld, candidates)   → ChunkInterpretation
        ↓
FieldActuatorRegistry.actuateAll(serverWorld, interpretation)
        ↓
seven registered actuators (mob_behavior, village, weather, resource_regeneration,
particle_visual, grass_wear, settlement_structure)
```

The ecological visual layer (`RegionEcologyManager` + `VisualPattern`) also mutated blocks, but its
decision input was the coarse region state (`RegionState`, `SuccessionState`) sampled on its own
region cadence. No actuator turned a *specific interpreted substrate state* into a visible world
block for vegetation.

AWE-5 adds exactly one production actuator and one pure policy class:

| Added file | Role |
|---|---|
| `src/main/java/com/utdmod/field/VegetationEstablishment.java` | pure, world-free establishment policy: authorisation gates, continuous score, composition, site-safety predicate, deterministic candidate selection |
| `src/main/java/com/utdmod/field/EcologicalVegetationActuator.java` | the registered production actuator: cadence, cooldown, bounded world inspection, single guarded block write, observational counters |
| `src/main/java/com/utdmod/field/FieldActuatorRegistry.java` (modified) | registers the eighth actuator and exposes `registeredIds()` / `registeredCount()` for reachability evidence |
| `src/main/java/com/utdmod/core/TerrainMutationSafety.java` (modified) | adds `isPlantableSoil(GroundMaterial)` / `isPlantableSoil(Block)` to the existing shared mutation contract |
| `src/main/java/com/utdmod/ecology/RegionEcologyManager.java` (modified) | adds read-only `localEcologySnapshot(...)` and `localPropagulePressure(...)`; AWE-4 propagule logic is factored into a shared helper without behaviour change |

No new engine, registry, scheduler, state store or world owner was introduced. All substrate
mathematics, interpretation, chunk/region ownership, persistence and AWE-0/1/2/2.5/3/4 behaviour are
untouched.

---

## 2. Production call chain

```
TensionServerTick.tickSubstrate(server)
  └─ for each ServerWorld
       candidates = ChunkTensionData.collectLoadedIntegrationCandidates(isChunkLoaded)
       ChunkTensionData.integrateAllSubstrateStates(world, candidates)          [unchanged]
       interpretations = InterpretationService.interpretWorld(world, candidates) [unchanged]
       for pos in candidates:
           FieldActuatorRegistry.actuateAll(world, interpretations.get(pos))    [unchanged]
             ├─ mob_behavior             (existing)
             ├─ village                  (existing)
             ├─ weather                  (registered, skipped by actuateAll)
             ├─ resource_regeneration    (existing)
             ├─ particle_visual          (existing)
             ├─ grass_wear               (existing)
             ├─ settlement_structure     (existing)
             └─ ecological_vegetation    (AWE-5)
```

`actuateAll` performs the null/ownership guards and logs one `actuator_invocation` per actuator.
`ecological_vegetation` therefore inherits the existing invocation accounting and is visible to the
existing experiment logger without any new telemetry channel.

### 2.1 Decision inputs actually consumed

`EcologicalVegetationActuator` reads only already-interpreted values:

| Input | Source | Use |
|---|---|---|
| `semantics.activation` | `SubstrateInterpretationEngine` (normalised) | score, gating context |
| `semantics.memory` | `SubstrateInterpretationEngine` (normalised) | score |
| `semantics.deepHistory` | `SubstrateInterpretationEngine` (`clamp(D / D_REFERENCE)`) | authorisation, score, woody/mature composition |
| `semantics.ecologicalStress` | interpretation | hard suppression above `MAX_STRESS` |
| `semantics.recoveryState`, `prosperityPotential`, `localDensity` | interpretation | score context |
| `LocalEcologySnapshot` | `RegionEcologyManager` local unit | `vegetationCondition`, `regenerationPotential`, `soilMaturity`, stage, mature/recovering |
| `propagulePressure` | AWE-4 neighbour source, read via `localPropagulePressure` | bounded spatial seed term |
| world seed, chunk coordinates | world metadata | deterministic candidate columns |
| target block, soil block, 3×3×2 neighbourhood, light | bounded world reads | site safety only |

It consumes no raw field mathematics, no region history counters and no duplicated ecology state.

---

## 3. Actuator contract and lifecycle

```
actuate(world, interpretation)
  ├─ 1. null / ownership guards                        → THRESHOLD_NOT_MET
  ├─ 2. cheap substrate authorisation gate             → THRESHOLD_NOT_MET
  │      deepHistory ≥ 0.10, memory ≥ 0.04, stress ≤ 0.65
  ├─ 3. per-chunk jittered cadence (200 ticks)         → THRESHOLD_NOT_MET
  ├─ 4. read local ecology snapshot                    → NO_TARGET if absent
  ├─ 5. read AWE-4 propagule pressure                  (read-only)
  ├─ 6. VegetationEstablishment.decide(state)
  │      → Cover.NONE                                  → THRESHOLD_NOT_MET
  ├─ 7. up to 4 deterministic candidate columns
  │      ├─ chunk loaded?          no → count unsafe, next
  │      ├─ resolve air above soil  no → count occupied, next
  │      ├─ site predicate          no → count unsafe/occupied, next
  │      └─ TOCTOU air re-read + vanilla canPlaceAt + single setBlockState
  ├─ 8. 0 placements → NO_CHANGE / NO_TARGET
  └─ 9. ≥1 placement → SUCCESS, chunk cooldown 1200 ticks
```

Outcomes use the existing `ActuatorOutcome` vocabulary; no new outcome type was added.

### 3.1 Cadence and idempotence

- First sight of a chunk seeds a jittered schedule derived deterministically from the chunk
  coordinates and returns without evaluating (this spreads work across ticks).
- After the first evaluation the chunk is evaluated at most once per
  `EVALUATION_INTERVAL_TICKS = 200` ticks.
- After a successful placement the chunk is left alone for
  `PLACEMENT_COOLDOWN_TICKS = 1200` ticks.
- The cooldown map is transient and bounded: entries older than the cooldown plus a 2400-tick
  margin are removed on a 6000-tick cleanup pass.
- Idempotence is **structural**, not remembered: the target must be air, and a successful placement
  makes it non-air, so re-evaluating an unchanged chunk cannot place the same block twice. No
  persistent ledger is required (that belongs to AWE-6).

### 3.2 Determinism

`VegetationEstablishment` uses SplitMix64 mixing over
`(worldSeed, chunkX, chunkZ, discreteVariant, attempt)`. There is no `world.random`, no
`Math.random`, no collection iteration order and no time-of-day dependence. Candidate attempt
`k` uses `(base + k·stride) & 0xFF` with an odd stride, so attempts 0–3 always select distinct
columns of the same chunk.

---

## 4. Relationship to the existing ecological visual layer

The two layers are deliberately complementary and never compete for the same write:

| | `RegionEcologyManager` visual layer | `ecological_vegetation` actuator |
|---|---|---|
| Driver | region state + local succession + disturbance | interpreted substrate + local ecology + AWE-4 propagule |
| Cadence | region round-robin (4-tick gate, 2 chunks per step) | per-chunk 200-tick cadence, 1200-tick cooldown |
| Ground writes | can change ground (`DIRT`→`GRASS_BLOCK`, coarse dirt, dirt path rules) | none |
| Cover writes | can place/remove decorative cover and restore degraded ground | only places one plant into verified air |
| Removals | yes (thinning, exposure) | never |
| Decision class | regional ecology policy | pure `VegetationEstablishment` |

Because the actuator only writes an air position above plantable natural soil, and the visual layer
only treats columns the actuator has not filled, whichever layer reaches an air column first wins.
The other observes a non-air target and does nothing. This is composition without overwriting, and it
is why AWE-5 could be added without changing `VisualPattern` or the region scheduling.

---

## 5. Reachability

`FieldActuatorRegistry.registeredIds()` now reports eight ids:

`mob_behavior`, `village`, `weather`, `resource_regeneration`, `particle_visual`, `grass_wear`,
`settlement_structure`, `ecological_vegetation`.

Headless reachability evidence (`analysis/AWE5_VALIDATION/actuator_reachability.csv`) proves:

- all eight are registered;
- `actuateAll` invokes seven of them (weather is skipped by design and is `RUNTIME DISABLED` in this
  path);
- the real `EcologicalVegetationActuator` is reached through the exact production loop
  `FieldActuatorRegistry.actuateAll` (the call `TensionServerTick` makes), not a direct method call:
  the first call seeds its cadence without evaluating, the next interval reaches
  `RegionEcologyManager.localEcologySnapshot`, the propagule accessor and the bounded
  world-inspection path, writes no block, and an immediate repeat is blocked by cadence while the
  next interval evaluates again;
- a chunk without a local ecological unit is refused without creating one;
- no `FieldActuator` implementation is left unregistered.

The live block write and any player-visible result remain `NOT EXERCISED` because the Minecraft block
registry cannot be initialised in the headless reference source set.

---

## 6. Extension points and explicit non-goals

AWE-5 does not add:

- a replacement interpretation layer, a parallel semantics model, or a new tick scheduler;
- a second ecology/registry/state store;
- biome-specific palettes or hardcoded biome rules (site suitability is read from the real world:
  plantable soil, air, open neighbourhood, light);
- multi-block construction, tree building, terrain replacement, or removal of any existing block;
- forced chunk loading or global scans;
- player-dependent progression (no player proximity, inventory, score or permission input);
- persistence or dormant catch-up (AWE-6 owns those);
- live gameplay, TPS or visual claims (see the validation report).

The design leaves AWE-6 free to persist ecological state; the actuator needs no additional persisted
fields because its idempotence and safety are structural.
