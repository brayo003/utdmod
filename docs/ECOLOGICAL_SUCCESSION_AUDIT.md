# Ecological Succession Audit Report

**Date:** 2026-11-16
**Scope:** UTD mod ecology and succession implementation (v1.3.1-phase9.1)
**Method:** Source-code inspection, unit-test execution, structural analysis
**Constraint:** Evidence-gathering audit. No ecology code was modified.

---

## Central Question

**What actually happens to an ecosystem in UTD as it develops, experiences disturbance, changes state, and potentially recovers—and what evidence demonstrates each stage of that process?**

---

## 1. Succession Implementation Inventory

### 1.1 Core Components

| Component | File | LOC | Role |
|-----------|------|-----|------|
| `EcologyPolicy` | `ecology/EcologyPolicy.java` | 12 | 5-state enum: GROWING, STRAINED, FRACTURED, ANCIENT, RECOVERY |
| `RegionHistory` | `ecology/RegionHistory.java` | 93 | 6 counters: treesCut, blocksMined, firesStarted, structuresBuilt, animalsKilled, cropsHarvested + age |
| `RegionEcologyManager` | `ecology/RegionEcologyManager.java` | 600 | Central policy selection + actual world block modifications |
| `TensionSpawnEcology` | `ecology/TensionSpawnEcology.java` | 147 | Spawn-rate modifiers for STRAINED/FRACTURED regions |
| `RegionState` | `core/RegionState.java` | 9 | 5-state enum: DORMANT, GROWING, STRAINED, FRACTURED, ANCIENT |
| `Region` | `core/Region.java` | 219 | Region aggregate with `getState()` computed from meanTension, maturity, age, fracturedChunks |
| `RegionPersistentState` | `core/RegionPersistentState.java` | 485 | Durable NBT persistence of identity, age, maturity, state, history, stress, lowTensionTicks |
| `TensionThresholds` | `tension/TensionThresholds.java` | 127 | All threshold constants |
| `TensionEvents` | `event/TensionEvents.java` | 417 | Event handlers that feed perturbations into substrate and history counters |
| `ChunkTensionData` | `tension/ChunkTensionData.java` | 931 | Chunk-level state machine (STABLE, STRAINED, FRACTURED, DECOUPLED) |
| `ResourceRegenerationActuator` | `field/ResourceRegenerationActuator.java` | 786 | Ore crystallization, crop growth, surface recovery |
| `GrassWearActuator` | `field/GrassWearActuator.java` | 295 | Path formation from transport/traversal |
| `SettlementStructureActuator` | `field/SettlementStructureActuator.java` | 279 | Frontier/settlement markers |
| `FieldActuatorRegistry` | `field/FieldActuatorRegistry.java` | 71 | Actuator dispatch (iterates all registered actuators per interpreted chunk) |

### 1.2 Supporting Components

| Component | File | Role |
|-----------|------|------|
| `TensionServerTick` | `core/TensionServerTick.java` | Main tick handler: substrate integration (5t), region refresh (20t), diagnostics (200t) |
| `ResearchPerturbationBridge` | `research/ResearchPerturbationBridge.java` | Converts player events to substrate impulses |
| `SubstrateState` | `tension/SubstrateState.java` | Per-chunk A/M/D/B/S field state |
| `SubstrateObservationModel` | `tension/SubstrateObservationModel.java` | Derives T(x) from substrate state |
| `SubstrateSemantics` | `interpretation/SubstrateSemantics.java` | Read-only interpretation of substrate state (14 semantic metrics) |
| `RegionManager` | `core/RegionManager.java` | Region reconstruction, identity allocation, hydration |
| `RegionDiagnosticsManager` | `core/RegionDiagnosticsManager.java` | 8x8 chunk diagnostics regions (separate from ecology regions) |

### 1.3 Tests

| Test Class | File | What It Tests |
|------------|------|---------------|
| `EcologySuccessionTest` | `test/.../ecology/EcologySuccessionTest.java` | selectPolicy decision logic (13 tests) |
| `RegionHistoryCounterTest` | `test/.../ecology/RegionHistoryCounterTest.java` | Counter increment/isolation (7 tests) |
| `RegionEcologyManagerTest` | `test/.../ecology/RegionEcologyManagerTest.java` | selectPolicy boundary cases (2 tests) |
| `RegionEcologyCacheLifecycleTest` | `test/.../ecology/RegionEcologyCacheLifecycleTest.java` | Transient cache eviction (5 tests) |

### 1.4 Tick Cadence

| System | Tick Interval | Game Time (20 TPS) |
|--------|--------------|-------------------|
| Substrate integration | 5 ticks | 0.25 s |
| Ecology tick (`RegionEcologyManager.onEndServerTick`) | 4 ticks | 0.20 s |
| Region refresh | 20 ticks | 1.0 s |
| Region diagnostics refresh | 200 ticks | 10.0 s |
| Ecology diagnostic summary | 200 ticks | 10.0 s |

---

## 2. State-Transition Diagram

### 2.1 Region State Machine (`Region.getState()`)

Region state is derived from substrate aggregates, not stored as an evolving state:

```
Region.getState() decision tree:
┌─────────────────────────────────────────────────────────────┐
│ maturity > 2.25 AND age > 3200                                │ → ANCIENT
├─────────────────────────────────────────────────────────────┤
│ meanTension ≥ 0.60 (FRACTURED_THRESHOLD)                     │
│ AND chunkCount ≥ 6                                           │
│ AND fracturedChunks ≥ max(1, chunkCount/8)                    │ → FRACTURED
├─────────────────────────────────────────────────────────────┤
│ meanTension ≥ 0.35 (STRAINED_THRESHOLD)                      │
│ OR maturity > 0.5 OR age > 900                                │ → STRAINED
├─────────────────────────────────────────────────────────────┤
│ meanTension ≥ 0.35 OR maturity > 0.35                        │ → GROWING
├─────────────────────────────────────────────────────────────┤
│ (default)                                                     │ → DORMANT
└─────────────────────────────────────────────────────────────┘
```

### 2.2 Ecology Policy Selection (`selectPolicy`)

Ecology policy is a function of (RegionState, RegionHistory, RegionalSubstrateState, currentStress, lowTensionTicks):

```
                    ┌──────────────────────────────────────────────┐
                    │         Region State (from substrate)         │
                    └──────┬──────────┬──────────┬────────┬─────────┘
                           │          │          │        │
                     DORMANT    GROWING    STRAINED  FRACTURED  ANCIENT
                           │          │          │        │          │
                           ▼          ▼          ▼        ▼          ▼
                    ┌──────────┐ ┌──────────┐ ┌─────────┐ ┌────────┐ ┌────────┐
                    │ recovery?│ │ recovery?│ │stress≥8?│ │ always │ │ always │
                    │ yes→RECOV│ │ yes→RECOV│ │ or sub  │ │ FRACT  │ │ ANCIENT│
                    │ no:      │ │ no:     │ │ +hist?  │ └────────┘ └────────┘
                    │ tens≥0.35│ │ tens≥0.45│ │ yes→STR │    ↑          ↑
                    │ →GROWING │ │ →STR    │ │ no:     │    │          │
                    │ else    │ │ else    │ │ lowTens │  Terminal    Terminal
                    │ →GROWING│ │ →GROWING│ │ <4 &   │  (no escape) (no escape)
                    └──────────┘ └──────────┘ │ LT≥40? │
                                              │ →RECOV │
                                              │ else   │
                                              │ →GROWING│
                                              └─────────┘
```

### 2.3 Stress Counter Dynamics

The stress counter evolves per ecology tick:
- STRAINED state: +1 per tick (capped at MAX_STRESS=20)
- FRACTURED state: +2 per tick
- ANCIENT state: +1 per tick
- GROWING/DORMANT: -1 per tick (floored at 0)

When RECOVERY policy fires: stress decreases by 1 per recovery application.

### 2.4 Low-Tension Counter

- Increments when `substrateState.meanTension < CHUNK_STRAINED_THRESHOLD (0.35)`
- Resets to 0 when tension rises above threshold
- Recovery requires `lowTensionTicks >= 40` (40 region ticks = 160 server ticks ≈ 8 seconds)

---

## 3. Trigger and Threshold Table

### 3.1 Region State Triggers (from `Region.getState()`)

| Transition | Condition | Threshold Constant |
|------------|-----------|-------------------|
| Any → ANCIENT | maturity > 2.25 AND age > 3200 | Hardcoded |
| Any → FRACTURED | meanTension ≥ 0.60 AND chunkCount ≥ 6 AND fracturedChunks ≥ chunkCount/8 | `CHUNK_FRACTURED_THRESHOLD` |
| Any → STRAINED | meanTension ≥ 0.35 OR maturity > 0.5 OR age > 900 | `CHUNK_STRAINED_THRESHOLD` |
| Any → GROWING | meanTension ≥ 0.35 OR maturity > 0.35 | (duplicated threshold) |
| Default → DORMANT | (none of above) | - |

### 3.2 Ecology Policy Triggers (from `selectPolicy`)

| Region State | Policy | Trigger Condition |
|--------------|--------|-------------------|
| ANCIENT | ANCIENT | Always (terminal) |
| FRACTURED | FRACTURED | Always (terminal) |
| STRAINED | STRAINED | `currentStress ≥ 8` OR (`meanTension ≥ 0.42 AND treesCut ≥ 28`) |
| STRAINED | RECOVERY | `currentStress < 4 AND lowTensionTicks ≥ 40` |
| STRAINED | GROWING | (default, none of above) |
| GROWING | STRAINED | `treesCut ≥ 30 AND meanTension ≥ 0.78` OR `meanTension ≥ 0.45` |
| GROWING | RECOVERY | `(currentStress > 2 OR treesCut ≥ 55 OR blocksMined ≥ 140) AND lowTensionTicks ≥ 40 AND meanTension < 0.35` |
| GROWING | GROWING | (default) |
| DORMANT | RECOVERY | `(currentStress > 2 OR treesCut ≥ 16 OR blocksMined ≥ 80) AND lowTensionTicks ≥ 40 AND meanTension < 0.35` |
| DORMANT | GROWING | `meanTension ≥ 0.35` OR (default) |

### 3.3 Event-to-History Triggers (from `TensionEvents`)

| Event | Counter Incremented | Verification Method |
|-------|-------------------|-------------------|
| Log break (first of tree) | `treesCut` | 200-tick dedup window + 2-block adjacency |
| Log break (same tree) | `blocksMined` (not treesCut) | Dedup logic |
| Block break (non-log) | `blocksMined` | Direct from block-break event |
| Animal killed by player | `animalsKilled` | ServerLivingEntityEvents.AFTER_DEATH |
| Mature crop broken | `cropsHarvested` | CropBlock.isMature(state) check |
| Fire started (flint/steel) | `firesStarted` | Post-tick world verification (FIRE block confirmed) |
| Block placed | `structuresBuilt` | Post-tick world verification (block changed confirmed) |

---

## 4. Identified Succession Pathways

### Pathway 1: Undisturbed Ecological Development
**Classification: IMPLEMENTED BUT UNVERIFIED**

- Source: `selectPolicy` returns GROWING for DORMANT/GROWING states with low tension
- `applyGrowing` places tall_grass (18%), poppy (10%), oak_sapling (10% if treesCut≥25), converts dirt/coarse_dirt→grass_block
- No disturbance means stress stays at 0, lowTensionTicks stays at 0 (recovery not triggered)
- The region stays in GROWING policy indefinitely
- Test evidence: `untouchedControlRemainsGrowing` passes — verifies selectPolicy returns GROWING for zero substrate
- Gap: No test verifies actual block placement in a live world

### Pathway 2: Limited Tree Harvesting
**Classification: IMPLEMENTED BUT UNVERIFIED**

- Source: Tree-cut events increment `treesCut`; if < 30 and tension < 0.45, policy stays GROWING
- `applyGrowing` may place oak_saplings when `treesCut ≥ 25` (10% chance per eligible surface position)
- This is the only re-seeding mechanism: harvesting enough trees triggers sapling placement
- Test evidence: `moderateTreeCutsWithoutHighTensionStayGrowing` passes — verifies 6 cuts + low tension stays GROWING
- Gap: No test verifies the oak_sapling placement at treesCut≥25

### Pathway 3: Sustained Tree Harvesting
**Classification: IMPLEMENTED AND VERIFIED (policy selection); IMPLEMENTED BUT UNVERIFIED (world mutation)**

- Source: `treesCut ≥ 30 AND meanTension ≥ 0.78` → STRAINED policy from GROWING state
- OR `meanTension ≥ 0.45` (ECOLOGY_ESCALATION_THRESHOLD) → STRAINED from GROWING
- Stress counter begins accumulating (+1 per ecology tick in STRAINED)
- `applyStrained` converts grass_block→coarse_dirt, removes vegetation, places dead_bush
- Test evidence: `sustainedForestryPressureDrivesStrained` passes — 35 cuts + high tension → STRAINED
- Test evidence: `sustainedLoggingPushesGrowingRegionsTowardStrained` passes — same scenario
- Gap: World mutation (grass→coarse_dirt) not tested at runtime

### Pathway 4: Vegetation Removal (Non-Tree Blocks)
**Classification: PARTIALLY IMPLEMENTED**

- Source: Block mining increments `blocksMined` counter
- `blocksMined` is used in selectPolicy for recovery thresholds (≥140 for GROWING, ≥80 for DORMANT)
- However, `blocksMined` alone does not trigger escalation — it only contributes to recovery thresholds
- Escalation requires substrate tension, not just block count
- The pathway "vegetation removal causes ecological change" is indirect: mining blocks creates substrate tension, which raises region tension, which changes region state
- No test specifically covers vegetation-only removal (e.g., clearing tall grass without trees)

### Pathway 5: Fire Disturbance
**Classification: PARTIALLY IMPLEMENTED**

- `firesStarted` counter IS incremented (verified by post-tick fire-confirmation logic)
- BUT `firesStarted` is NOT used in `selectPolicy` — it has zero effect on ecology policy
- Fire has no ecological consequence in the current implementation
- The counter exists and is persisted, but it does not influence any policy decision
- Classification: counter IMPLEMENTED AND VERIFIED (increment), ecological consequence ABSENT

### Pathway 6: Recovery After Disturbance
**Classification: IMPLEMENTED AND VERIFIED (policy selection); IMPLEMENTED BUT UNVERIFIED (world mutation)**

- Recovery requires: `lowTensionTicks ≥ 40` (sustained low tension for ~8s) AND stress < threshold
- `applyRecovery` converts coarse_dirt/dirt→grass_block, removes dead_bush, places tall_grass (16.7%), poppy (10%), oak_sapling (5.6%)
- Stress counter decreases by 1 per recovery application
- Test evidence: `recoveryRequiresSustainedLowTension` passes — 20 ticks no recovery, 40 ticks recovery
- Test evidence: `recoveryTransitionsTowardGrowing` passes — low stress + sustained low tension → RECOVERY
- Gap: World mutation (coarse_dirt→grass_block) not tested at runtime

### Pathway 7: Repeated Disturbance During Incomplete Recovery
**Classification: IMPLEMENTED AND VERIFIED (policy selection)**

- If tension rises above CHUNK_STRAINED_THRESHOLD (0.35), `lowTensionTicks` resets to 0
- This interrupts recovery: the 40-tick counter must start over
- Test evidence: `renewedPressureInterruptsRecovery` passes — high tension resets counter, recovery stops
- The stress counter can also re-accumulate if the region returns to STRAINED/FRACTURED state

### Pathway 8: Player Construction and Land Occupation
**Classification: PARTIALLY IMPLEMENTED**

- `structuresBuilt` counter IS incremented (verified by post-tick block-change confirmation)
- BUT `structuresBuilt` is NOT used in `selectPolicy` — it has zero effect on ecology policy
- Construction perturbs the substrate (BULK_BUILD_TENSION = 0.01 per 30+ placements), which raises tension
- The ecological effect of construction is indirect: substrate tension → region state → ecology policy
- SettlementStructureActuator places frontier/settlement markers, but this is separate from ecology succession
- Classification: counter IMPLEMENTED AND VERIFIED, ecological consequence PARTIALLY IMPLEMENTED (indirect via substrate only)

### Pathway 9: Neighbouring Region Changes
**Classification: ABSENT**

- Ecology operates on one region at a time (round-robin)
- There is no mechanism for ecological state to propagate between regions
- Substrate transport (inter-chunk flux) can change tension in neighbouring chunks, potentially changing their region state
- But this is substrate propagation, not ecological propagation — the ecology mutations themselves do not spread
- No test covers inter-region ecological influence

---

## 5. Actual Progression Timelines

### 5.1 Timeline: Undisturbed Baseline

```
Time: 0 ticks ──────────────────────────────────────────> ∞
State: DORMANT/GROWING (depends on substrate activity)
Policy: GROWING (always, if no perturbation)
Actions: Occasional tall_grass/poppy placement on grass_block
         Dirt/coarse_dirt → grass_block conversion
Stress: 0 (stays at 0, decrements in GROWING/DORMANT)
Low-tension: 0 (stays at 0, never accumulates because recovery not needed)
```

Duration: Continuous; no measurable transition. The ecosystem remains in GROWING policy indefinitely.

### 5.2 Timeline: Sustained Tree Harvesting → Strained

```
Phase 1: Initial harvesting (treesCut 0-29)
  Duration: Until 30 trees cut (dedup applies: ~10-15 real trees for 30 counted logs)
  Substrate: Forestry impulse raises activation (A) and extractive modal intensity
  Region state: GROWING (if meanTension < 0.45)
  Ecology policy: GROWING
  Visible effect: At treesCut ≥ 25, oak_saplings may appear (10% per surface position)

Phase 2: Escalation threshold (treesCut ≥ 30 AND meanTension ≥ 0.78)
  Duration: Instantaneous when both conditions met
  Region state: GROWING (may remain GROWING if tension not high enough for STRAINED region state)
  Ecology policy: STRAINED (selectPolicy returns STRAINED from GROWING state)
  Visible effect: grass_block → coarse_dirt, vegetation removed, dead_bush placed

Phase 3: Stress accumulation (STRAINED region state)
  Duration: 8 ecology ticks to reach stress=8 (each tick adds +1)
  Real time: 8 × 4 ticks × N_regions × 20 TPS ≈ depends on number of regions
  At stress ≥ 8: STRAINED policy becomes self-sustaining (doesn't need substrate confirmation)
```

Measured durations:
- selectPolicy transition: instantaneous (test verified)
- Stress accumulation to self-sustaining: 8 region-ecology ticks (32 server ticks ≈ 1.6s per region turn)
- Actual wall-clock time depends on number of active regions (round-robin)

### 5.3 Timeline: Recovery After Disturbance

```
Phase 1: Disturbance stops
  Substrate tension decays (activation half-life ~17s at 20 TPS)
  meanTension must drop below CHUNK_STRAINED_THRESHOLD (0.35)

Phase 2: Low-tension accumulation
  Duration: 40 region-ecology ticks (lowTensionTicks ≥ 40)
  Each region-ecology tick = 4 server ticks
  If only 1 region: 40 × 4 = 160 server ticks ≈ 8.0 seconds
  If N regions: 40 × 4 × N server ticks ≈ 8.0 × N seconds
  Interruptible: any tick where meanTension ≥ 0.35 resets counter to 0

Phase 3: Recovery policy active
  Each recovery application: stress -= 1 (from current stress)
  Duration to fully recover: stress × region-ecology-ticks
  Visible effect: coarse_dirt → grass_block, dead_bush removed, tall_grass/poppy/sapling placed

Phase 4: Return to GROWING
  When stress reaches 0 and region state transitions back to GROWING
  Recovery policy stops, GROWING policy resumes
```

Measured durations (from test evidence):
- Recovery threshold: 40 low-tension ticks (test: `recoveryRequiresSustainedLowTension`)
- Recovery interruption: immediate (test: `renewedPressureInterruptsRecovery`)
- Full recovery time: stress × (region-ecology-tick-interval) — not directly measured

### 5.4 Timeline: FRACTURED / ANCIENT (Terminal States)

```
Entry: Region state becomes FRACTURED (meanTension ≥ 0.60, ≥6 chunks, ≥1/8 fractured)
       OR ANCIENT (maturity > 2.25, age > 3200)

State: Terminal in ecology — selectPolicy always returns FRACTURED or ANCIENT
       regardless of substrate state, history, stress, or low-tension ticks
       No recovery pathway exists from these states through ecology

Exit: Only possible if region state changes (tension drops enough for region state
      to recompute as STRAINED or lower). But even then, the stress counter
      continues accumulating (+2 for FRACTURED, +1 for ANCIENT).
```

Duration: Indefinite (terminal in ecology policy selection).

---

## 6. Visible-World-Consequence Inventory

### 6.1 Ecology Block Modifications (RegionEcologyManager)

| Policy | Source Block | Target Block | Probability | Eligible Surface |
|--------|-------------|-------------|-------------|-----------------|
| GROWING | GRASS_BLOCK | TALL_GRASS (above) | 18% | Grass with air above |
| GROWING | GRASS_BLOCK | POPPY (above) | 10% | Grass with air above |
| GROWING | GRASS_BLOCK | OAK_SAPLING (above) | 10% (if treesCut≥25) | Grass with air above |
| GROWING | DIRT | GRASS_BLOCK | 100% | Dirt surface |
| GROWING | COARSE_DIRT | GRASS_BLOCK | 100% | Coarse dirt surface |
| STRAINED | GRASS_BLOCK | COARSE_DIRT | 100% | Grass surface |
| STRAINED | TALL_GRASS/DANDELION/POPPY | AIR | 100% | Vegetation above surface |
| STRAINED | AIR (above surface) | DEAD_BUSH | 33% | Air above surface |
| FRACTURED | GRASS_BLOCK/DIRT | COARSE_DIRT | 100% | Grass or dirt surface |
| FRACTURED | AIR (above surface) | DEAD_BUSH | 100% | Air above surface |
| FRACTURED | AIR (east of surface) | COBBLESTONE | 16.7% | Air east of surface |
| ANCIENT | AIR (above surface) | AMETHYST_CLUSTER | 12.5% | Air above surface |
| ANCIENT | COARSE_DIRT | MOSSY_COBBLESTONE | 10% | Coarse dirt surface |
| ANCIENT | AIR (above surface) | VINE | 8.3% | Air above surface |
| RECOVERY | COARSE_DIRT/DIRT | GRASS_BLOCK | 100% | Coarse dirt or dirt |
| RECOVERY | DEAD_BUSH | AIR | 100% | Dead bush above surface |
| RECOVERY | AIR (above surface) | TALL_GRASS | 16.7% | Air above surface |
| RECOVERY | AIR (above surface) | POPPY | 10% | Air above surface |
| RECOVERY | AIR (above surface) | OAK_SAPLING | 5.6% | Air above surface |

### 6.2 Terrain Safety

Only natural surface blocks are eligible for ecology mutation:
- Eligible: GRASS_BLOCK, DIRT, COARSE_DIRT, STONE, SAND, GRAVEL
- Excluded: all player-placed blocks, containers, functional blocks, valuable blocks

Limitation: Without block-placement provenance, player-placed GRASS_BLOCK cannot be distinguished from natural GRASS_BLOCK. The check is based on block type only.

### 6.3 Spawn Ecology (TensionSpawnEcology)

| EcoState | Passive Modifier | Hostile Modifier | Extra Spawns |
|----------|------------------|-----------------|-------------|
| CALM | 1.0 (normal) | 1.0 (normal) | None |
| STRAINED | 0.65 (35% reduction) | 1.40-1.55 (40-55% increase) | None |
| FRACTURED | 0.30 (70% reduction) | 2.20-2.45 (120-145% increase) | Witch/Enderman/Zombie packs |

### 6.4 Resource Regeneration Actuator (Separate from Ecology)

| Subsystem | Trigger | World Modification |
|-----------|---------|------------------|
| Ore crystallization | miningPotential > 0.05 | Stone/Deepslate → Iron/Gold/Lapis/Emerald/Diamond ore |
| Crop growth | RECOVER intent OR successionPotential > 0.42 | Crop age advancement (up to 5 steps) |
| Surface recovery | recoveryState ≥ 0.5 | Coarse dirt → grass block (single position per chunk) |

### 6.5 Grass Wear Actuator (Separate from Ecology)

| Trigger | World Modification |
|---------|------------------|
| corridorStrength ≥ 1e-6 OR roadFormationTendency ≥ 0.45 OR traversalExposure ≥ 31 | Grass block → dirt path (along corridor direction) |

### 6.6 Internal Counters vs. World Modifications

| Internal State | Persisted? | Drives World Changes? |
|---------------|-----------|---------------------|
| treesCut counter | Yes (NBT) | Yes — influences policy selection |
| blocksMined counter | Yes (NBT) | Yes — influences recovery threshold |
| firesStarted counter | Yes (NBT) | NO — not used in selectPolicy |
| structuresBuilt counter | Yes (NBT) | NO — not used in selectPolicy |
| animalsKilled counter | Yes (NBT) | NO — not used in selectPolicy |
| cropsHarvested counter | Yes (NBT) | NO — not used in selectPolicy |
| stress counter | Yes (NBT) | Yes — gates policy transitions |
| lowTensionTicks | Yes (NBT) | Yes — gates recovery |
| previousState | Yes (NBT) | Yes — transition diagnostics |
| Region age | Yes (NBT) | Yes — gates ANCIENT state |
| Region maturity | Yes (NBT) | Yes — gates region state |
| Region identity | Yes (NBT) | Yes — keys all ecology state |

---

## 7. Spatial Propagation Findings

### 7.1 Spatial Resolution

Ecology operates at **region level**, not block level or chunk level:

- The `RegionEcologyManager` selects one region per 4-tick cycle (round-robin by tick index)
- Within that region, it selects `CHUNKS_PER_REGION = 2` chunks randomly from all region chunks
- Within each chunk, it selects `BLOCKS_PER_CHUNK = 2` surface positions randomly
- Total: 4 block modifications per 4-tick cycle for the selected region
- With N regions, each region gets a turn every 4×N server ticks

### 7.2 No Spatial Propagation of Ecological State

Ecology does not spread between regions:
- Each region's ecology is independent
- There is no mechanism for ecological state to propagate to neighbouring regions
- The only spatial influence is through substrate transport (inter-chunk flux), which can change tension in neighbouring chunks and potentially change their region state — but this is substrate dynamics, not ecology propagation

### 7.3 No Ecological Mosaic Within a Region

All chunks within a region receive the same ecology policy:
- `selectPolicy` takes the region's state, not per-chunk state
- Within the region, selected chunks receive the same policy action
- There is no per-chunk ecological variation within a single region
- Different surface positions within the same chunk receive the same policy (but random probability applies per position)

### 7.4 No Ecological Boundaries or Transition Zones

- There are no transition zones between regions of different ecological states
- The boundary is sharp: one region is GROWING, its neighbour might be STRAINED, with no gradient
- The only "gradient" is the randomness of which chunks are selected within each region

### 7.5 Chunk-Level State vs. Region-Level Ecology

The chunk-level state machine (`ChunkTensionData.ChunkState`: STABLE, STRAINED, FRACTURED, DECOUPLED) operates independently from the ecology policy. Chunk states drive region formation and region state computation, but ecology policy is selected at the region level, not the chunk level.

---

## 8. Recovery and Reversibility Findings

### 8.1 Vegetation Regeneration After Harvesting

**Implemented:** `applyGrowing` places tall_grass (18%), poppy (10%), and oak_sapling (10% if treesCut≥25) on grass_block surfaces. `applyRecovery` does the same with different probabilities.

**Limitation:** No tree growth simulation. Saplings are placed but there is no mechanism for them to grow into trees through the ecology system. Vanilla Minecraft tree growth handles this independently.

### 8.2 Burned Area Recovery

**Absent:** There is no concept of "burned" blocks in the ecology system. Fire increments a counter (`firesStarted`) but this counter is not used in any policy decision. Burned areas would recover only through the generic GROWING/RECOVERY policies (which place vegetation on grass_block), not through any fire-specific recovery pathway.

### 8.3 Repeated Disturbance Effects

**Implemented:** Repeated disturbance has two effects:
1. The `lowTensionTicks` counter resets to 0 whenever tension rises above 0.35, interrupting recovery
2. The stress counter re-accumulates if the region returns to STRAINED/FRACTURED/ANCIENT state
3. Test evidence: `renewedPressureInterruptsRecovery` verifies the counter reset

### 8.4 Reversibility

**Partially reversible:**
- GROWING → STRAINED → RECOVERY → GROWING is reversible
- DORMANT → GROWING is reversible (via RECOVERY from DORMANT)
- FRACTURED is NOT reversible through ecology (selectPolicy always returns FRACTURED)
- ANCIENT is NOT reversible through ecology (selectPolicy always returns ANCIENT)
- Reversibility requires sustained low tension (40 region-ecology ticks ≈ 8s for one region)

### 8.5 Recovery Sequence

Recovery does NOT follow the original succession sequence in reverse:
- Original: GROWING (grass+tall_grass) → STRAINED (coarse_dirt+dead_bush) → recovery
- Recovery: STRAINED → RECOVERY (grass_block+tall_grass+poppy+sapling) → GROWING
- The recovery policy places similar vegetation to GROWING but with different probabilities
- Recovery is a single-step policy, not a multi-stage reverse succession

### 8.6 Recovered vs. Original State

The recovered environment may differ from the original:
- Recovery places oak_sapling at 5.6% (vs 10% in GROWING with treesCut≥25)
- Recovery places tall_grass at 16.7% (vs 18% in GROWING)
- The stress counter and lowTensionTicks are reset, but RegionHistory counters (treesCut, blocksMined) persist
- Persistent history counters mean the region "remembers" past disturbance even after recovery

### 8.7 Persistence of Recovery

Recovery progress survives world saves:
- `stress` counter: persisted via NBT in RegionPersistentState
- `lowTensionTicks`: persisted via NBT in RegionPersistentState
- `previousState`: persisted via NBT in RegionPersistentState
- `RegionHistory` (all 6 counters + age): persisted via NBT in RegionPersistentState
- Test evidence: `RegionPersistentStateTest.saveAndReloadPreservesIdentityAgeStateMembershipAndHistory` passes

---

## 9. Persistence Findings

### 9.1 What Is Persisted

| Field | Persisted | NBT Key | Default on Missing |
|-------|-----------|---------|-------------------|
| identityId | Yes | "identityId" | Required (rejects if ≤0) |
| worldKey | Yes | "world" | Required (rejects if unparseable) |
| chunks | Yes | "chunks" (list) | Required (rejects if missing x/z) |
| age | Yes | "age" | 1 (Math.max(1, ...)) |
| maturity | Yes | "maturity" | 0.0 |
| state | Yes | "state" | "" (empty string) |
| previousState | Yes | "previousState" | "" |
| stress | Yes | "stress" | 0 |
| lowTensionTicks | Yes | "lowTensionTicks" | 0 |
| lastSeenTick | Yes | "lastSeenTick" | 0 |
| lastSeenEpochMs | Yes | "lastSeenEpochMs" | 0 |
| live | Yes | "live" | false |
| treesCut | Yes (in history) | "treesCut" | 0 |
| blocksMined | Yes (in history) | "blocksMined" | 0 |
| firesStarted | Yes (in history) | "firesStarted" | 0 |
| structuresBuilt | Yes (in history) | "structuresBuilt" | 0 |
| animalsKilled | Yes (in history) | "animalsKilled" | 0 |
| cropsHarvested | Yes (in history) | "cropsHarvested" | 0 |
| history.age | Yes (in history) | "age" | 0 |

### 9.2 What Is NOT Persisted

- Transient per-identity caches (`lastSeenTickByIdentity`) are NOT persisted — they are rebuilt on hydration
- The `recentLogBreaks` set in `TensionEvents` is NOT persisted — tree-cut dedup resets on restart
- Pending placement/fire verification queues are NOT persisted — they clear on restart

### 9.3 Atomic Save

RegionPersistentState uses atomic save (write to .dat.tmp, force to disk, atomic move to .dat) to prevent corruption from hard kills during save.

### 9.4 Grace Window

Non-live identities are retained for 7 days (`RETENTION_GRACE_MS`), then pruned. Hard cap at 4096 records.

### 9.5 Test Evidence

- `RegionPersistentStateTest.saveAndReloadPreservesIdentityAgeStateMembershipAndHistory` passes
- `RegionPersistentStateTest.repeatedSaveLoadCyclesDoNotDrift` passes
- `RegionEcologyCacheLifecycleTest` verifies transient cache lifecycle (eviction after grace)

---

## 10. Controlled Experiment Results

### 10.1 Test Infrastructure Limitation

The existing unit tests test `selectPolicy` decision logic only. They do NOT instantiate a Minecraft `ServerWorld`, so the actual block modifications (`applyGrowing`, `applyStrained`, `applyRecovery`, etc.) cannot be tested at the unit level. The experiment harness mentioned in the README requires a live Minecraft server with optional Baritone integration, which is outside the scope of this source-code audit.

### 10.2 Experiments at the Policy-Selection Level

All 27 ecology tests pass. The following experiments were conducted via the test suite:

#### Experiment A: Undisturbed Baseline
- **Test:** `untouchedControlRemainsGrowing`
- **Setup:** Zero substrate activity, zero history, DORMANT and GROWING states
- **Result:** selectPolicy returns GROWING for both states
- **Classification:** VERIFIED at policy level

#### Experiment B: Limited Tree Harvesting
- **Test:** `moderateTreeCutsWithoutHighTensionStayGrowing`
- **Setup:** 6 tree cuts, low tension (0.15), GROWING state
- **Result:** selectPolicy returns GROWING
- **Classification:** VERIFIED at policy level

#### Experiment C: Sustained Tree Harvesting
- **Test:** `sustainedForestryPressureDrivesStrained`, `sustainedLoggingPushesGrowingRegionsTowardStrained`
- **Setup:** 35 tree cuts, high tension (1.25), GROWING state
- **Result:** selectPolicy returns STRAINED
- **Classification:** VERIFIED at policy level

#### Experiment D: Fire Disturbance
- **Not tested.** firesStarted counter is not used in selectPolicy, so no policy-level test exists.
- **Classification:** ABSENT

#### Experiment E: Recovery After Tree Harvesting
- **Test:** `recoveryRequiresSustainedLowTension`, `recoveryTransitionsTowardGrowing`
- **Setup:** 20-40 tree cuts, low tension (0.10), STRAINED state, varying lowTensionTicks
- **Result:** 20 ticks → no recovery; 40+ ticks → RECOVERY; 50+ ticks with low stress → not STRAINED
- **Classification:** VERIFIED at policy level

#### Experiment F: Recovery After Fire
- **Not tested.** Fire has no ecological consequence, so no recovery pathway exists.
- **Classification:** ABSENT

#### Experiment G: Repeated Disturbance During Recovery
- **Test:** `renewedPressureInterruptsRecovery`
- **Setup:** 40 tree cuts, STRAINED state, low tension for 50 ticks (→ recovery), then high tension (counter resets to 0)
- **Result:** Recovery is interrupted by renewed pressure
- **Classification:** VERIFIED at policy level

#### Experiment H: Disturbance in Adjacent Regions
- **Not tested.** No inter-region ecological propagation mechanism exists.
- **Classification:** ABSENT

#### Experiment I: Save, Unload, Restart, Reload During Incomplete Transition
- **Test:** `RegionPersistentStateTest.repeatedSaveLoadCyclesDoNotDrift`, `RegionEcologyCacheLifecycleTest.temporaryAbsenceRetainsCachesWithinGrace`
- **Result:** History, stress, lowTensionTicks, and previousState all survive save/load. Transient caches are retained within the grace window.
- **Classification:** VERIFIED for persistence; UNVERIFIED for live Minecraft save/reload

### 10.3 Additional Verified Behaviors

| Test | Behavior Verified |
|------|------------------|
| `concentratedPressureDiffersFromScattered` | Same tree-cut count with different substrate tension produces different policy |
| `policyRespondsToSubstrateState` | 10 cuts + low tension → GROWING; 10 cuts + high tension → STRAINED |
| `strainedStateWithHighTensionStaysStrained` | High tension + high stress → stays STRAINED |
| `highMemoryLowTensionAllowsRecovery` | Low tension with fading memory allows recovery |
| `fracturedStateAlwaysFractured` | FRACTURED is terminal regardless of substrate state |
| `ancientStateAlwaysAncient` | ANCIENT is terminal regardless of substrate state |
| `fireAndStructureCountersIncrementIndependently` | Counter isolation verified |
| `countersAreIndependentPerIdentity` | Per-identity isolation verified |
| `identityTransitionDoesNotTransferCountsToFreshSibling` | Split siblings get fresh history |
| `copyPreservesCountersForExplicitLineage` | Defensive copy preserves all counters |
| `temporaryAbsenceRetainsCachesWithinGrace` | Transient caches survive temporary absence |
| `permanentRetirementEvictsTransientCaches` | Caches evicted after grace window |
| `liveIdentitiesAreNeverEvicted` | Live identities always retained |
| `evictedStateIsNotReassignedToANewIdentity` | New identities get fresh state |
| `repeatedLifecycleTransitionsRemainBoundedAndSafe` | 50 cycles of absence/return remain safe |

---

## 11. Missing Mechanics and Implementation Gaps

### 11.1 Ecology Policy Gaps

| Gap | Severity | Description |
|-----|----------|-------------|
| FRACTURED is terminal | High | No recovery pathway from FRACTURED through ecology. selectPolicy always returns FRACTURED regardless of substrate recovery. The only escape is if the region state changes (tension drops enough), but the stress counter keeps accumulating (+2 per tick). |
| ANCIENT is terminal | High | Same as FRACTURED — no recovery pathway. Stress accumulates +1 per tick. |
| `firesStarted` unused | Medium | Counter is incremented and persisted but has zero effect on policy selection. Fire disturbance has no ecological consequence. |
| `structuresBuilt` unused | Medium | Counter is incremented and persisted but has zero effect on policy selection. Construction has no direct ecological consequence. |
| `animalsKilled` unused | Medium | Counter is incremented and persisted but has zero effect on policy selection. |
| `cropsHarvested` unused | Low | Counter is incremented and persisted but has zero effect on policy selection. |

### 11.2 Missing Ecological Mechanics

| Missing Mechanic | Severity | Description |
|-----------------|----------|-------------|
| Tree growth simulation | Medium | Saplings are placed but no mechanism grows them into trees through ecology. Relies on vanilla Minecraft. |
| Burned area recovery | Medium | No concept of burned blocks. Fire counter doesn't drive any ecological response. |
| Soil fertility | High | No soil or fertility system. The only "soil" change is grass_block ↔ coarse_dirt ↔ dirt transitions. |
| Podzol formation | Low | No podzol blocks in ecology. Only grass_block, dirt, coarse_dirt transitions. |
| Per-chunk ecological variation | Medium | All chunks in a region receive the same policy. No mosaic or per-chunk ecological variation. |
| Inter-region ecological propagation | Medium | No mechanism for ecological state to spread between regions. |
| Gradual progression | Medium | Transitions are abrupt (discrete enum). No intermediate or partial states. |
| Multi-stage recovery | Medium | Recovery is a single policy, not a sequence of intermediate recovery stages. |
| Fire-specific ecological response | Medium | Fire has no direct ecological consequence. Burned ground, charcoal, or ash blocks are not generated. |

### 11.3 Verification Gaps

| Gap | Description |
|-----|-------------|
| World mutation unverified | No test verifies actual block placement in a live Minecraft world. All tests cover selectPolicy only. |
| Live save/reload unverified | No live Minecraft save/reload test for ecology state. NBT round-trip tests exist but don't prove live behavior. |
| Block persistence unverified | No test verifies that ecology-placed blocks survive chunk save/reload. |
| Visual confirmation absent | No screenshots or visual evidence of ecological transitions in a running game. |

---

## 12. Recommended Development Sequence (Ranked by Importance)

### Priority 1: Close Terminal State Gap
**Problem:** FRACTURED and ANCIENT are terminal in ecology — no recovery pathway exists.
**Impact:** Once a region reaches FRACTURED or ANCIENT, the ecological state is permanent regardless of substrate recovery. This makes the system unable to model ecological recovery from severe disturbance.
**Recommendation:** Add recovery conditions for FRACTURED and ANCIENT in `selectPolicy` that require sustained very-low tension and extended low-tension tick counts (e.g., 200+ ticks). The region state machine already allows leaving FRACTURED/ANCIENT when tension drops; ecology policy should follow.

### Priority 2: Wire Unused Counters
**Problem:** 4 of 6 RegionHistory counters (firesStarted, structuresBuilt, animalsKilled, cropsHarvested) have no effect on policy selection.
**Impact:** Fire disturbance, construction, hunting, and farming have no ecological consequence beyond their substrate perturbation. The history counters create an expectation of ecological memory that the policy doesn't fulfill.
**Recommendation:** Integrate the unused counters into `selectPolicy` thresholds. For example, `firesStarted ≥ 5` could contribute to STRAINED escalation; `structuresBuilt ≥ 20` could indicate permanent occupation and lock the region into a modified GROWING state.

### Priority 3: Verify World Mutations at Runtime
**Problem:** All 27 ecology tests verify only `selectPolicy` decision logic. No test verifies actual block placement.
**Impact:** The policy→block-modification path is unverified. A bug in `applyGrowing`, `applyStrained`, etc. would not be caught by any test.
**Recommendation:** Create a mock `ServerWorld` or use a Fabric test harness that can verify `setBlockState` calls. At minimum, add integration tests that verify the apply* methods produce the expected block types.

### Priority 4: Add Inter-Region Ecological Influence
**Problem:** Ecology is entirely per-region with no spatial propagation.
**Impact:** Ecological boundaries are sharp with no transition zones. A pristine region adjacent to a FRACTURED region shows no ecological influence from its neighbour.
**Recommendation:** Add a neighbour-aware component to `selectPolicy` that considers the ecological state of adjacent regions, creating gradient effects at boundaries.

### Priority 5: Add Fire-Specific Ecological Response
**Problem:** Fire has no ecological consequence despite having a counter.
**Impact:** Fire disturbance is ecologically invisible. Burned areas do not recover differently from harvested areas.
**Recommendation:** Add a "burned" ecology policy or integrate fire into the STRAINED/FRACTURED escalation path. Consider placing charcoal, ash, or scorched blocks as visible fire consequences.

### Priority 6: Add Per-Chunk Ecological Variation
**Problem:** All chunks in a region receive the same ecology policy.
**Impact:** No ecological mosaic. A 20-chunk region is ecologically uniform.
**Recommendation:** Use per-chunk substrate state (already available) to add local variation within a region's overall policy framework.

### Priority 7: Add Multi-Stage Recovery
**Problem:** Recovery is a single policy with no intermediate stages.
**Impact:** The recovery process is instantaneous in policy terms — there is no "pioneer species → intermediate → climax" progression.
**Recommendation:** Split RECOVERY into multiple sub-policies (e.g., RECOVERY_EARLY, RECOVERY_MID, RECOVERY_LATE) with different block placements and transition thresholds.

---

## Evidence Classification Summary

| Finding | Classification | Evidence |
|---------|---------------|---------|
| 5 ecology policies exist (GROWING, STRAINED, FRACTURED, ANCIENT, RECOVERY) | IMPLEMENTED AND VERIFIED | Source: EcologyPolicy.java; Test: all 13 EcologySuccessionTest tests pass |
| Policy selection is substrate-mediated (requires both substrate state and history) | IMPLEMENTED AND VERIFIED | Source: selectPolicy(); Test: concentratedPressureDiffersFromScattered, policyRespondsToSubstrateState |
| Recovery requires sustained low tension (40 ticks) | IMPLEMENTED AND VERIFIED | Source: selectPolicy(); Test: recoveryRequiresSustainedLowTension |
| Recovery is interruptible by renewed pressure | IMPLEMENTED AND VERIFIED | Source: selectPolicy(), lowTensionTicks counter; Test: renewedPressureInterruptsRecovery |
| FRACTURED is terminal (no recovery) | IMPLEMENTED AND VERIFIED | Source: selectPolicy(); Test: fracturedStateAlwaysFractured |
| ANCIENT is terminal (no recovery) | IMPLEMENTED AND VERIFIED | Source: selectPolicy(); Test: ancientStateAlwaysAncient |
| 14 distinct block modifications across 5 policies | IMPLEMENTED BUT UNVERIFIED | Source: applyGrowing/applyStrained/applyFractured/applyAncient/applyRecovery; No runtime test |
| treesCut counter increments with dedup | IMPLEMENTED AND VERIFIED | Source: TensionEvents.isAdjacentToRecentLog; Test: RegionHistoryCounterTest |
| firesStarted counter increments | IMPLEMENTED AND VERIFIED | Source: TensionEvents pending fire verification; Test: RegionHistoryCounterTest |
| firesStarted has no ecological consequence | ABSENT | Source: selectPolicy does not reference firesStarted |
| structuresBuilt has no ecological consequence | ABSENT | Source: selectPolicy does not reference structuresBuilt |
| animalsKilled has no ecological consequence | ABSENT | Source: selectPolicy does not reference animalsKilled |
| cropsHarvested has no ecological consequence | ABSENT | Source: selectPolicy does not reference cropsHarvested |
| Spawn rate modification (STRAINED/FRACTURED) | IMPLEMENTED BUT UNVERIFIED | Source: TensionSpawnEcology; No unit test |
| Ecology state persists across save/load | IMPLEMENTED AND VERIFIED | Source: RegionPersistentState; Test: RegionPersistentStateTest |
| Transient cache lifecycle (grace window eviction) | IMPLEMENTED AND VERIFIED | Source: pruneRetiredIdentityCaches; Test: RegionEcologyCacheLifecycleTest |
| Spatial propagation of ecology | ABSENT | No mechanism in source |
| Per-chunk ecological variation within region | ABSENT | selectPolicy takes region state, not per-chunk |
| Burned area recovery | ABSENT | No fire-specific ecology |
| Tree growth simulation | ABSENT (in ecology) | Saplings placed but no growth mechanism |
| Soil fertility system | ABSENT | Only grass/dirt/coarse_dirt transitions |
| Live Minecraft world mutation verification | INCONCLUSIVE | Tests cover policy only; no runtime verification |

---

## Appendix A: File Cross-Reference

All ecology-relevant source files inspected:

```
src/main/java/com/utdmod/ecology/
├── EcologyPolicy.java          — 5-state enum
├── RegionEcologyManager.java   — Central policy + world mutations (600 LOC)
├── RegionHistory.java          — 6 counters + age
└── TensionSpawnEcology.java     — Spawn rate modifiers

src/main/java/com/utdmod/core/
├── Region.java                  — Region aggregate, getState()
├── RegionDiagnosticsManager.java — 8x8 diagnostics regions
├── RegionPersistentState.java   — Durable NBT persistence
├── RegionState.java             — 5-state enum
├── RegionManager.java            — Region reconstruction
└── TensionServerTick.java        — Main tick handler

src/main/java/com/utdmod/event/
└── TensionEvents.java            — Event → perturbation + history

src/main/java/com/utdmod/field/
├── FieldActuatorRegistry.java    — Actuator dispatch
├── GrassWearActuator.java        — Path formation
├── ResourceRegenerationActuator.java — Ore/crop/surface regen
└── SettlementStructureActuator.java — Settlement markers

src/main/java/com/utdmod/tension/
├── ChunkTensionData.java         — Chunk state machine
├── SubstrateState.java           — A/M/D/B/S field
├── SubstrateObservationModel.java — T(x) derivation
└── TensionThresholds.java        — All thresholds

src/test/java/com/utdmod/ecology/
├── EcologySuccessionTest.java    — 13 policy tests
├── RegionHistoryCounterTest.java — 7 counter tests
├── RegionEcologyManagerTest.java — 2 boundary tests
└── RegionEcologyCacheLifecycleTest.java — 5 cache tests
```
