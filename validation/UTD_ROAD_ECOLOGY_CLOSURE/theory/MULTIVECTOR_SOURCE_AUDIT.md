# UTD 1.4.0 — Multi-Vector Disturbance Source Audit

**Campaign:** `UTD_ROAD_ECOLOGY_CLOSURE`
**Phase:** Pre-repair theory/source audit (no coefficients changed)
**Sources read:** current working tree at HEAD `6a997755…`, candidate JAR
`build/libs/utdmod-1.4.0-road-ecology.jar` (SHA-256 `1b5c695e…cd4e`), and the project's own theory
documents (`docs/ECOLOGICAL_SUCCESSION_AUDIT.md`,
`docs/ECOLOGICAL_SUCCESSION_IMPLEMENTATION_REPORT.md`, `docs/architecture_audit/EQUATIONS.md`).

This audit establishes what the *current* code defines. Where a historical document describes an
older build, the historical statement is quoted as history, not as current fact.

---

## 1. The six formal vectors

The project defines exactly six disturbance vectors in
`src/main/java/com/utdmod/ecology/DisturbanceInterpreter.java` as the enum `EventType`. Each vector
has a counter index, a weight in disturbance units per event, and a label:

| Vector | `EventType` | Counter index | Weight (disturbance units / event) | Source counter | Recording call site |
|---|---|---|---|---|---|
| Forestry | `FORESTRY` | 0 | **1.00** | `treesCut` | `TensionEvents.PlayerBlockBreakEvents.AFTER` → `recordMiningHistory(..., treeCut=true)` |
| Mining | `MINING` | 1 | **0.12** | `blocksMined` | same event, non-log or same-tree log → `recordMiningHistory(..., false)` |
| Fire | `FIRE` | 2 | **2.00** | `firesStarted` | post-tick verified `Blocks.FIRE` → `recordFireStarted` |
| Construction | `CONSTRUCTION` | 3 | **0.08** | `structuresBuilt` | post-tick verified placement → `recordStructureBuilt` |
| Hunting | `HUNTING` | 4 | **0.25** | `animalsKilled` | `ServerLivingEntityEvents.AFTER_DEATH`, player killer, `AnimalEntity` → `recordAnimalKilled` |
| Farming | `FARMING` | 5 | **0.08** | `cropsHarvested` | mature `CropBlock` broken by player → `recordCropHarvested` |

Shared normalization constants:

```java
public static final double REFERENCE = 6.0;       // weighted units = one "substantial" disturbance
public static final double MAX_PER_STEP = 2.0;    // cap on energy delivered in one region step
```

The per-step energy of one event is `countDelta * weight / REFERENCE`. The regional scalar is the
sum over the six vectors, clamped to `[0, MAX_PER_STEP]`. The local (chunk) accumulator receives
`weight / REFERENCE` per event, clamped to `[0, MAX_PER_STEP]`, and decays by
`LOCAL_DISTURBANCE_DECAY = 0.5` per local step.

### 1.1 Formal definition and interpretation

For a region step `t` with counter snapshot `c(t) = (c_F, c_M, c_B, c_C, c_H, c_A)` (forestry,
mining, fire, construction, hunting, agriculture):

```
Δ_i(t) = max(0, c_i(t) − c_i(t−1))                 (increment, never lifetime total)
E_i(t) = Δ_i(t) · w_i / REFERENCE                  (per-vector energy)
E(t)   = min( MAX_PER_STEP, Σ_i E_i(t) )           (regional disturbance energy)
d(t)   = argmax_i E_i(t), or null if E(t)=0        (dominant vector)
```

* **Physical/ecological interpretation:** `E` is a normalized "how much ecological disturbance
  arrived in this step" rate. It is not a physical energy; it is a unitless, weighted event rate.
  Using increments rather than lifetime totals is what makes recovery possible.
* **Weight meaning:** one felled mature tree (`w=1.0`) is defined as the reference disturbance. A
  fire start is twice as disturbing; a mined block is 12 %; a placed block and a harvested crop are
  8 %; a hunted animal is 25 %.
* **Units:** dimensionless. `REFERENCE` and the weights are *provisional gameplay targets*, stated
  as such in the class Javadoc ("provisional gameplay targets… controlled runtime measurement
  before final calibration"). They are **not** empirically calibrated and must not be treated as
  measured constants.

### 1.2 Where the vector identity survives

The design does **not** reduce everything to one anonymous scalar. There are three distinct places
where type identity is retained:

1. **Weighted energy** — each vector contributes a different amount per event.
2. **Regional dominant vector** — `Breakdown.dominant()` (ties broken by enum ordinal) selects a
   `SurfaceTreatment` for the region step:
   `FORESTRY→EXPOSE_DIRT`, `FIRE→BURN`, `MINING→EXPOSE_GRAVEL`,
   `CONSTRUCTION→OCCUPY`, `FARMING→CULTIVATE`, `HUNTING→TRAMPLE`.
3. **Local dominant vector** — `LocalEcologyState.addDisturbance(energy, type)` keeps the
   higher-weight type of a burst (ties keep the existing type) and uses it for the local
   treatment, unless the local unit has no dominant type, in which case the regional treatment is
   used.

What does **not** exist: per-vector ecological state variables. `SuccessionState` has one
`degradationProgress`, one `groundDisturbance`, one `vegetationCondition`, one
`regenerationPotential`, one `ecologicalStability`, one `recoveryProgress`, and one `stage`.
There is no "forestry degradation" or "fire degradation" accumulator. The vectors therefore share
one succession trajectory and differ in (a) how much energy they inject per event and (b) which
surface treatment is applied when they dominate.

### 1.3 Regional vs local scope

| Layer | State | Vector role |
|---|---|---|
| Region | `RegionHistory` six counters; `DisturbanceInterpreter.Breakdown` per step; `SuccessionState` via `SuccessionModel.update` | weighted sum sets regional energy; dominant sets regional treatment |
| Local chunk | `LocalEcologyState.localDisturbance` scalar; `dominantType`; own `SuccessionState` | event energy added at the event's chunk; dominant type sets local treatment; local disturbance decays |

The regional step is one region per `REGION_STEP = 4` server ticks, round-robin. The local step
runs for `CHUNKS_PER_REGION = 2` selected chunks per region step, with `BLOCKS_PER_CHUNK = 2`
surface mutations per chunk. This is a sparse sampler, not a full-region sweep.

### 1.4 Substrate coupling (a second, separate pathway)

The six ecology vectors are **not** the same as the substrate perturbation channels. The substrate
field (`A/M/D/B/S`) has its own input path in `ResearchPerturbationBridge`:

| Ecology vector | Substrate impulse? | Mechanism | Magnitude |
|---|---|---|---|
| Mining | **yes** | `ChunkTensionManager.addMiningTension` (block-dependent) | block-class dependent, mining-rate multiplier |
| Forestry | **yes** | `ChunkTensionManager.addForestryTension` | `0.0085` mature tree, `0.0055` sapling/same-tree log |
| Hunting | **yes, as COMBAT** | `addSlaughterTension` on any player kill | entity-dependent; passive kill also increments `animalsKilled` |
| Construction | **only in bulk** | `BULK_BUILD` impulse after ≥30 placements in 5 s | `0.01` per bulk event (not per block) |
| Fire | **no** | only the `firesStarted` counter | — |
| Farming | **no** | only the `cropsHarvested` counter | — |

This asymmetry is important for the equal-aggregate experiment: equalizing ecology energy does
**not** equalize substrate input. Mining, forestry and hunting also push `A/M/D` and therefore
`T(x)`; fire and farming do not. Any observed state difference between compositions may therefore
come from the substrate pathway rather than from the multi-vector ecology model. Both paths must be
measured.

---

## 2. Traceability table

Classification vocabulary: **Implemented and runtime-active**, **Implemented but
runtime-disabled**, **Recorded but not causally coupled**, **Theoretically defined but not
implemented**, **Not found in the available source**.

| Disturbance vector | Theoretical definition | Source implementation | State affected | Runtime activation (pre-repair) | Gameplay evidence |
|---|---|---|---|---|---|
| Forestry | Felling a mature tree is the reference disturbance (`w=1.0`); same-tree logs count as mining (`w=0.12`) and a reduced impulse | `TensionEvents` log branch; `RegionHistory.recordTreeCut`; `DisturbanceInterpreter.FORESTRY`; substrate `applyForestryPerturbation` | `treesCut`, regional/local energy, dominant type `EXPOSE_DIRT`, substrate A/M/D via impulse | **Recording and substrate active; ecology consumption RUNTIME DISABLED** (D1) | Prior campaigns observed tree cuts and tension; no succession consequence demonstrated |
| Mining | Removing any non-log block (`w=0.12`), with block-dependent substrate impulse | `TensionEvents` non-log branch; `RegionHistory.recordBlocksMined`; `DisturbanceInterpreter.MINING`; substrate `applyMiningPerturbation` | `blocksMined`, regional/local energy, dominant type `EXPOSE_GRAVEL`, substrate A/M/D | **Recording and substrate active; ecology RUNTIME DISABLED** | Prior campaigns observed mining tension; no succession consequence demonstrated |
| Fire | A player-created fire (`w=2.0`, highest) | verified post-tick `Blocks.FIRE`; `RegionHistory.recordFireStarted`; `DisturbanceInterpreter.FIRE`; `SurfaceTreatment.BURN` | `firesStarted`, regional/local energy, dominant type `BURN`, dead-bush/scorched coarse dirt composition | **Recording active; ecology RUNTIME DISABLED** | Counter exists; no ecological gameplay effect demonstrated |
| Construction | A verified player block placement (`w=0.08`) | post-tick placement verification; `RegionHistory.recordStructureBuilt`; `DisturbanceInterpreter.CONSTRUCTION`; `SurfaceTreatment.OCCUPY`; `BULK_BUILD` substrate impulse only in bulk | `structuresBuilt`, regional/local energy, dominant type `OCCUPY` (compacted dirt), occasional bulk substrate impulse | **Recording active; ecology RUNTIME DISABLED** | Counter exists; no ecological gameplay effect demonstrated |
| Hunting | A player kill of a passive animal (`w=0.25`) | `AFTER_DEATH` + `AnimalEntity`; `RegionHistory.recordAnimalKilled`; `DisturbanceInterpreter.HUNTING`; `SurfaceTreatment.TRAMPLE`; substrate `COMBAT` impulse | `animalsKilled`, regional/local energy, dominant type `TRAMPLE` (vegetation only, no durable ground change), substrate A/M/D | **Recording and substrate active; ecology RUNTIME DISABLED** | Prior combat/tension evidence; no succession consequence demonstrated |
| Farming | A mature crop harvested by a player (`w=0.08`) | mature `CropBlock` break; `RegionHistory.recordCropHarvested`; `DisturbanceInterpreter.FARMING`; `SurfaceTreatment.CULTIVATE` | `cropsHarvested`, regional/local energy, dominant type `CULTIVATE` (tilled dirt, clear of dead bush, regrowth-capable) | **Recording active; ecology RUNTIME DISABLED** | Counter exists; no ecological gameplay effect demonstrated |

### 2.1 Additional non-vector disturbance channels (for completeness)

These are substrate/interaction channels, not members of the six-vector ecology model:

| Channel | Source | Coupled to ecology? | Classification |
|---|---|---|---|
| Movement / traversal | per-tick player displacement → traversal ledger + substrate | indirectly via substrate tension; not a `DisturbanceInterpreter` vector | Implemented and runtime-active (substrate); **not** an ecology vector |
| Combat (generic) | any player kill | substrate `COMBAT`; only passive-animal kills also count as `HUNTING` | Implemented and runtime-active (substrate) |
| Portal / sleep / enchant / ritual / deep mining | `TensionEvents` | substrate only | Implemented and runtime-active (substrate) |
| Exploration / fatigue / bot / synthetic | enum values / research harness | not wired to production gameplay | **Theoretically defined but not implemented as gameplay vectors** |
| Thermal / hydrological aspects | `AspectType` API channels, zero gameplay sources | no | **Not found in the available source as gameplay sources** (explicitly documented as API-only) |

---

## 3. What the theory claims vs what the implementation can produce

### 3.1 Claims supported by source

* Disturbance is a **rate**, not a stock: only positive counter increments count, so a region left
  alone injects zero energy and can recover (`DisturbanceInterpreter` Javadoc and `interpret`).
* Vectors are **not equivalent**: the weight ratio from fire to construction is 25:1.
* A step is **bounded**: a single burst cannot exceed `MAX_PER_STEP = 2.0`, so it cannot jump the
  model straight to `FRACTURED` (which needs `degradationProgress ≥ 4.0`).
* The **dominant vector** selects a distinguishable surface treatment. This is the only mechanism
  by which two equal-energy compositions can produce different *visible* outcomes.
* The succession model is deterministic and world-free; it has no per-vector branches.

### 3.2 Claims not supported by source

* There is no per-vector ecological persistence. `RegionHistory` persists counts; `SuccessionState`
  persists only aggregate progression. After a restart the vector breakdown is reconstructed from
  counter *increments*, so the first post-restart step is zero by construction (the baseline is
  seeded from the persisted totals). Vector history therefore exists as counters, not as
  composition-resolved ecological state.
* There is no vector-specific recovery rate. Recovery is driven by substrate support and
  `regenerationPotential`, independent of which vector caused the damage.
* There is no empirical calibration of the weights. They are provisional by their own Javadoc.
* Fire and farming have **no substrate pathway**, so they cannot raise `T(x)` and cannot by
  themselves change a region's `RegionState`. Their only path to ecological effect is the ecology
  energy/dominant-treatment path — which was disabled pre-repair.

### 3.3 Consequence for the central multi-vector question

The central question is: *do two environments with comparable total disturbance but different
composition develop distinguishable ecological states?*

Source-supported prediction, stated **before** running the experiment:

1. If the two compositions deliver the **same total weighted energy per step**, the regional and
   local `SuccessionState` trajectories are **identical**, because the model consumes only the
   scalar sum and the scalar local accumulator. Stage, degradation, vegetation, regeneration and
   stability cannot differ.
2. If the **dominant vector differs**, the *surface composition* differs (e.g. `EXPOSE_GRAVEL`
   rubble vs `BURN` scorched ground vs `EXPOSE_DIRT` bare soil), even at identical stage.
3. If the compositions differ in **substrate impulse** (mining/forestry/hunting vs fire/farming),
   region `T(x)` and therefore `RegionState`/policy may differ. That is a substrate-path effect, not
   a multi-vector ecology effect, and must be attributed separately.
4. If the two compositions are equalized by **raw event count** rather than weighted energy, the
   weighted energies differ by up to 25× and the trajectories will differ — but that is a weight
   effect, not a composition effect.

Therefore "distinguishable ecological state" can mean either:
* **strong**: different `SuccessionState` stage/progress at equal weighted energy — **predicted
  false** by the current model; or
* **weak**: same stage but different surface treatment / block composition — **predicted true** if
  the dominant vector differs.

Both must be reported. A result of "same stage, different surface mark" is a genuine but limited
composition effect. A result of "identical in every respect" would indicate that dominant-vector
identity is not reaching the mutation path (a defect), not a theoretical result.

---

## 4. Equal-aggregate, different-composition experiment design

### 4.1 Treatments

Using the source weights, one "reference unit" of ecology energy (`1.0`) is:

| Arm | Composition | Events for 1.0 weighted unit | Dominant treatment | Substrate impulse |
|---|---|---|---|---|
| A | Forestry-only | 6 mature trees (`6×1.0/6`) | `EXPOSE_DIRT` | 6 × 0.0085 |
| B | Mining-only | 50 blocks (`50×0.12/6`) | `EXPOSE_GRAVEL` | ~50 × block impulse |
| C | Fire-only | 3 fire starts (`3×2.0/6`) | `BURN` | none |
| D | Mixed | e.g. 2 trees + 12 blocks + 1 fire = `(2.0+1.44+2.0)/6 = 0.907`; adjust to 1.0 | whichever has most energy (fire) | mixed |

The exact event counts will be chosen so the **weighted** sums match to within the measurement
resolution, and the raw counts will be recorded. The per-step cap must not bind: spread events
across multiple region steps.

### 4.2 Controls

* **Undisturbed control** in the same world, same biome/terrain class, same distance from spawn,
  no player activity.
* **Time control:** all arms observed for the same number of ticks after the intervention.
* **Region size / chunk distribution:** each arm confined to a known chunk set of the same shape and
  size; record exact chunk coordinates.
* **Initial state:** verify all arms start `HEALTHY`, `degradationProgress = 0`, no local
  disturbance, no persisted region record with prior stress.
* **Player activity:** no unrelated movement, mining, combat or placement inside the measurement
  chunks; teleport between arms rather than walking through them.
* **Substrate:** record `A/M/D/B/S` and `T(x)` per chunk before, during and after, so the substrate
  confound is measured rather than assumed away.

### 4.3 Measurements

Per arm, per step:
* raw counters (`treesCut`, `blocksMined`, `firesStarted`, `structuresBuilt`, `animalsKilled`,
  `cropsHarvested`);
* `Breakdown` per vector and `disturbance` energy;
* dominant regional and local vector;
* `SuccessionState` (stage, degradation, recovery, ground, vegetation, regeneration, stability);
* local `SuccessionState` per chunk and `localDisturbance`;
* substrate `A/M/D/B/S`, `T(x)`, region state, policy;
* actual block composition in a fixed transect (counts of grass, dirt, coarse dirt, gravel, dead
  bush, tall grass, flowers, path);
* succession update counters (D1 instrumentation).

### 4.4 Pre-registered interpretations

| Outcome | Interpretation |
|---|---|
| Same stage/progress, different surface composition | Composition effect via dominant treatment; consistent with source (weak distinguishability) |
| Different stage/progress at equal weighted energy | Either per-step timing/cap differences or a vector-specific branch not found in source; investigate before claiming theory support |
| Identical stage and identical surface | Dominant-vector identity lost (defect) or all arms dominated by the same vector (design failure) |
| Different stage/progress explained by different `T(x)`/policy | Substrate-path effect, not multi-vector ecology; report separately |
| No measurable effect in any arm | Insufficient sensitivity or runtime still disabled; mark INCONCLUSIVE, not PASS |

---

## 5. Pre-repair classification summary

| Capability | Classification |
|---|---|
| Six-vector counter recording | **Implemented and runtime-active** |
| Six-vector weighted interpretation | **Implemented but runtime-disabled** (only consumer is the unregistered ecology tick) |
| Per-vector dominant treatment selection | **Implemented but runtime-disabled** |
| Per-vector ecological state / vector-specific recovery | **Not found in the available source** (by design: shared succession state) |
| Substrate coupling for mining/forestry/hunting | **Implemented and runtime-active** |
| Substrate coupling for fire/farming/construction (per event) | **Not found in the available source** (construction only bulk) |
| Empirical calibration of vector weights | **Not found in the available source**; explicitly provisional |

No vector coefficient was changed during this audit. The planned repair (D1) activates the
existing interpretation; it does not redefine the vectors.

---

## 6. What must be demonstrated in gameplay

1. All six counters increment from the corresponding real player action (recording).
2. With D1 repaired, a controlled disturbance produces a nonzero succession update and a stage
   change.
3. Two arms with equal weighted energy and different dominant vectors produce the **same stage**
   but **different surface composition** (pre-registered prediction), or a documented deviation.
4. Substrate effects (`T(x)`, region state) are attributed separately from ecology energy.
5. If any vector cannot be exercised safely (e.g. uncontrolled fire), it is marked
   **NOT EXERCISED** rather than inferred from the counter.
