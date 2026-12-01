# S3-A — Vegetation actuator block placement

**Stage:** 3 (Physical world effects)
**World:** `world_b` (new, seed `awe_live_stage3_20261122`, seed value `430983785`)
**Date:** 2026-11-23 (UTC)
**JAR:** `utdmod-1.4.0-road-ecology.jar`, SHA-256
`d586d92d4509e65f184c5130e5258e0bfda5127f241ac55977cd57d16b891278`,
build id `20261121_072857`.
**Raw evidence:**
- `runtime/S3A_scan_-20_-12.json` — pristine surface snapshot (231 columns air over grass)
- `runtime/S3A_summary.json` — machine-readable result
- `runtime/server/logs/utd_experiments/2026-11-23T14-48-21/experiment.jsonl` — actuator decisions
- `runtime/S3A_control.json` — precondition-not-met control

**Requirement:** prove the ecological vegetation actuator actually calls
`world.setBlockState`, that the placed block matches `VegetationEstablishment.decide()`,
that placement is bounded, that the cooldown is respected, and that nothing is placed when
the substrate precondition is not met.

---

## 1. Constants read from source (not assumed from the campaign document)

`src/main/java/com/utdmod/field/VegetationEstablishment.java`:

| Constant | Value | Meaning |
|---|---|---|
| `MIN_DEEP_HISTORY` | 0.10 | minimum interpreted `deepHistory` to act |
| `MIN_MEMORY` | 0.04 | minimum normalised memory `M/(1+M)` |
| `MAX_STRESS` | 0.65 | maximum `ecologicalStress` |
| `MIN_VEGETATION_CONDITION` | 0.35 | local vegetation condition floor |
| `MIN_ESTABLISHMENT_SCORE` | 0.18 | minimum score for any cover |
| `WOODY_DEEP_HISTORY` / `WOODY_MEMORY` / `WOODY_PROPAGULE_PRESSURE` | 0.55 / 0.12 / 0.02 | woody (sapling) gate |
| `MATURE_DEEP_HISTORY` / `MATURE_SOIL` | 0.70 / 0.30 | moss-carpet gate |
| `MAX_CANDIDATES` | 4 | columns inspected per evaluation |
| `MAX_PLACEMENTS_PER_EVALUATION` | 2 | writes per evaluation |
| `MIN_LIGHT` | 9 | vanilla light floor |
| `EVALUATION_INTERVAL_TICKS` | 200 | per-chunk cadence |
| `PLACEMENT_COOLDOWN_TICKS` | 1200 | post-placement quiet period |

`deepHistory = clamp(D / 1.0, 0, 1)` (`DepthNormalization`), so the substrate field
`D` printed by `/utdserver chunkinfo` is the same number.

---

## 2. Method

### 2.1 Target chunk selection

A forest region was located at `(-288, -160)`. A programmatic surface scan of the
surrounding chunks (RCON `execute if block`, the only block read available over the
console) selected **chunk `(-20, -12)`**, `minecraft:forest`, because 231 of its 256
columns carry **air directly above `minecraft:grass_block`** — the exact target shape the
actuator requires (`isPlantableSoil` = grass_block / dirt / coarse_dirt). The pristine
full-column surface snapshot is `runtime/S3A_scan_-20_-12.json`.

### 2.2 Substrate precondition

A pristine chunk has **no substrate state at all** (`[UTD-CHUNK-FIELD] absent`), so it
cannot be authorised and cannot even hold an ecological unit. The chunk therefore received
one documented synthetic substrate input:

```
/utdserver mineat -20 -12 "minecraft:stone" 2000      (COMPLETED, mined=2000)
```

This is the `SYNTHETIC_INTERVENTION` path (`ServerSideMiningRunner` →
`ResearchPerturbationBridge.applyMiningPerturbation` → `ChunkTensionManager.addMiningTension`,
the same substrate bridge as a real player break). It does **not** invoke the player block-break
event and does **not** call `RegionEcologyManager.recordHistory`; the ecological history
counters in the UTD ecology line stay at zero. The surface (grass and its supporting dirt) was
untouched: the runner searches from Y=60 downward and the surface is at Y=62–75.

After the single impulse the chunk developed **autonomously**. No player was online; the chunk
was force-loaded. The substrate evolved as:

| world tick | A | M | D |
|---|---|---|---|
| 7788 | 0.3499 | 0.0033 | 0.0291 |
| 8995 | 0.0028 | 0.0817 | 0.0577 |
| 12044 | 0.0000 | 0.1811 | 0.0728 |
| 17174 | 0.0000 | 0.3101 | 0.0997 |
| 17305 | ~0 | 0.3128 | **0.100431** |

`ecologicalStress` (authoritative `interpretation_snapshot` JSONL event) fell below
`MAX_STRESS = 0.65` at world tick 7640 (0.6432) and was **0.4023** at the first placement;
`vegetationCondition` was 1.0 throughout; `localGradient` was 0.0; `capacity` 1.0.

### 2.3 What was recorded

The exact placement record is the actuator's own `actuator_decision` event, which carries the
tick, the interpreted substrate inputs, the rationale, the block, and the block position. Each
recorded position was then re-read in-world with `execute if block`.

---

## 3. Result — block placement actually fired

| # | world tick | position | block | block below | `depth` | `memory` | score | rationale |
|---|---|---|---|---|---|---|---|---|
| 1 | 17305 | (-310, 64, -186) | `minecraft:short_grass` | `grass_block` | 0.100431 | 0.312799 | 0.3771 | colonising herbaceous cover |
| 2 | 17305 | (-309, 64, -183) | `minecraft:short_grass` | `grass_block` | 0.100431 | 0.312799 | 0.3771 | colonising herbaceous cover |
| 3 | 18505 | (-307, 64, -177) | `minecraft:short_grass` | `grass_block` | 0.106830 | 0.335377 | 0.3816 | colonising herbaceous cover |

In-world re-read after the run:

```
short_grass @ (-310,64,-186) = Test passed ; below = grass_block
short_grass @ (-309,64,-183) = Test passed ; below = grass_block
short_grass @ (-307,64,-177) = Test passed ; below = grass_block
```

Every one of the three positions was recorded in the **pristine** surface snapshot as
`{y: 64, soil: minecraft:grass_block}`, i.e. it was an air column above natural plantable
soil before any intervention:

```
(-310,-186) -> {'x': -310, 'y': 64, 'z': -186, 'soil': 'minecraft:grass_block'}
(-309,-183) -> {'x': -309, 'y': 64, 'z': -183, 'soil': 'minecraft:grass_block'}
(-307,-177) -> {'x': -307, 'y': 64, 'z': -177, 'soil': 'minecraft:grass_block'}
```

**The world write is real.** The block exists in the world at the logged position, on natural
grass, not on a player block.

---

## 4. Result — block type matches `decide()`

With `deepHistory = 0.1004 < WOODY_DEEP_HISTORY (0.55)`, `M-semantic = 0.3128/1.3128 = 0.238`,
and score 0.3771:

- not `ancient` (requires mature + deepHistory ≥ 0.70 + soil ≥ 0.30),
- not `woody` (requires deepHistory ≥ 0.55),
- score `0.3771 < 0.50`, so `decide()` falls through to
  `return new Decision(Cover.SHORT_GRASS, score, "colonising herbaceous cover: score=…")`.

The logged `effect` is `setBlockState(block.minecraft.short_grass)` and the logged rationale is
exactly `"colonising herbaceous cover: score=0.3771"`. **The placed block is the one the pure
decision function selected for this state.**

---

## 5. Result — placement is bounded

At world tick **17305** the actuator placed **exactly two** blocks in one evaluation, which is
`MAX_PLACEMENTS_PER_EVALUATION = 2`. It did not place a third at that tick. This is the bound
being enforced, not a coincidence: `EcologicalVegetationActuator.actuate` loops with
`attempt < MAX_CANDIDATES && placed < MAX_PLACEMENTS_PER_EVALUATION`.

(The field-summary event reports `actuator_success_counts.ecological_vegetation = 2` — two
successful *evaluations*, at 17305 and 18505; the decision events record the individual
writes.)

---

## 6. Result — cooldown respected

```
tick 17305 : placement (2 blocks)  -> nextEvaluationTick = 17305 + 1200
tick 18505 : next placement (1 block)
```

The gap is exactly **1200 ticks = `PLACEMENT_COOLDOWN_TICKS`**. There is no decision event for
this chunk between 17305 and 18505, and no further decision after 18505 (the four deterministic
candidate columns for this state variant are exhausted/obstructed, so the actuator is
idempotent by construction).

---

## 7. Result — no placement when the precondition is not met

Control: chunk **`(-24, -12)`**, same `minecraft:forest` biome, force-loaded for **500 ticks**
(gt 24208 → 24708), three chunks away from the developed region so no transport reaches it.

```
[UTD-CHUNK] chunk=-24,-12 ... regionIdentity=none
[UTD-CHUNK-FIELD] absent (no substrate state for this chunk)
```

- `ecological_vegetation` decisions for the control chunk in the JSONL: **0**
- block changes of any kind: none (no region, no ecological unit, no actuator input)

The same bootstrapping requirement is visible in the target chunk: before the mining impulse it
had no substrate state, and the actuator produced no decision for it either. **A chunk that does
not meet the substrate precondition places nothing.**

---

## 8. Result — no player-placed block was overwritten

The actuator's write path is air-only by construction:

- `resolveTarget` returns the first **air** position above plantable natural soil,
- `checkSite` rejects `TARGET_NOT_AIR` and `SURFACE_NOT_PLANTABLE`,
- the target is re-read immediately before the single write and the write is skipped if it is
  no longer air (`EcologicalVegetationActuator`, TOCTOU guard).

All three targets were verified air-over-`grass_block` in the pristine snapshot, and each write
produced a plant. No block was replaced; no player structure exists in the test chunk.

---

## 9. Acceptance

| Acceptance item | Result | Evidence |
|---|---|---|
| At least one block appears that was not there before | **PASS** | 3 `short_grass` placements at ticks 17305 (×2) and 18505; verified in-world |
| Block type corresponds to the ecological state (`decide()`) | **PASS** | score 0.377/0.382 `< 0.50`, deepHistory 0.100/0.107 `< 0.55` → `SHORT_GRASS`; logged rationale matches the source string |
| Placement is bounded (`MAX_PLACEMENTS_PER_EVALUATION`) | **PASS** | exactly 2 placements at tick 17305 |
| Cooldown respected (no re-placement within `PLACEMENT_COOLDOWN_TICKS`) | **PASS** | 17305 → 18505 = 1200 ticks |
| No block placed when substrate precondition is not met | **PASS** | control `(-24,-12)`: no substrate, no region, 0 decisions, 500-tick window |
| No player-placed block was overwritten | **PASS** | air-only write path; all targets air-over-natural-grass |

No exception, no invariant violation and no out-of-range value occurred.

---

## 10. Notes / limitations

- The substrate was established by one documented synthetic mining intervention because a
  pristine chunk has no substrate state (and therefore no ecological unit) and would never be
  authorised. This is the same bootstrap used in Stage 2 S2-E and is not part of the behaviour
  under test; the behaviour under test begins once the chunk satisfies the source-precondition.
- The chunk was not developed by a player. Stage 3's client/Baritone actions begin at S3-B.
- The mod's regional weather coordinator had already transitioned the world to rain at tick 7585
  (logged `weather_regional START_RAIN`); daylight was permanently pinned at 1000 and the light
  at every target was far above `MIN_LIGHT`. Weather is examined in S3-F.
