# Mutation and Arbitration Analysis — Attempt 2 (PRE-FIX RUN — historical failure evidence)

> **Provenance banner (added during evidence-integrity repair; original findings below are unchanged).**
> This document reports the **pre-fix attempt-2 run only**: telemetry session `cmt-1797522271364`
> (world `world_rc_s3g_20261217_r2`, pre-fix build, window ticks `42948..47955`). Its statistics —
> 380 in-window causal mutations including ROAD_WEAR 142 and GROUND_RESTORATION 126, and the
> 126-cycle same-position oscillation at `(-12,66,-28)` — belong exclusively to this pre-fix window
> and are preserved here as the historical D1 failure result.
> They must **not** be attributed to any later run. The subsequent corrected run
> (session `cmt-1797729201282`, corrected JAR `6ad72c45…d88c`) recorded **zero** GROUND_RESTORATION
> events session-wide and did not reproduce the oscillation; its statistics are reported separately in
> `analysis/AWE_LIVE_VALIDATION/RC_S3G_D1_CORRECTED_REVALIDATION/MUTATION_ARBITRATION_ANALYSIS.md`
> and the paired-control copy under
> `analysis/AWE_LIVE_VALIDATION/RC_S3G_D1_PAIRED_CONTROL_VALIDATION/MUTATION_ARBITRATION_ANALYSIS.md`.

## Telemetry scope

- Source: `analysis/AWE_LIVE_VALIDATION/RC_S3G_LIVE_VALIDATION/attempt2_quoted_mineat_d1_toggle_defect/telemetry/mutations.jsonl` (copy of `runtime/server/utd_logs/causal_mutations/cmt-1797522271364/mutations.jsonl`).
- Attempt-2 window: `t0=42948`; requested end `47948`; final observed gametime `47955` (`rel=5007`). Analysis window used inclusive `tick 42948..47955`.
- In-window records: **5,307** total.
  - `policy_evaluation`: 4,927
  - `causal_mutation`: **380**
- Mutation tick range: `42950..47950`.
- Causal telemetry session `cmt-1797522271364`: `"interrupted":false`.

## Causal mutation counts by category

| Category | Count | Distinct positions | Subsystem / class / method | Observed transitions |
|---|---:|---:|---|---|
| `ROAD_WEAR` | 142 | 10 | `road` / `SpatialBehaviorHelper` / `wearColumnTo` (139), `wearPathAtY` (3) | `grass_block -> coarse_dirt` 126; `grass_block -> dirt_path` 3; `grass_block -> dirt` 13 |
| `GROUND_RESTORATION` | 126 | 1 | `research` / `ResourceRegenerationActuator` / `regenerateSurfaceRecovery` | `coarse_dirt -> grass_block` 126 |
| `COVER_PLACEMENT` | 84 | 84 | `ecology` / `RegionEcologyManager` / `placeCover` | `air -> short_grass` 43, `fern` 16, `moss_carpet` 11, `oxeye_daisy` 4, `dandelion` 4, `cornflower` 4, `poppy` 2 |
| `ORE_PLACEMENT` | 24 | 24 | `research` / `ResourceRegenerationActuator` / `placeOre` | `deepslate -> iron_ore` 14, `deepslate -> lapis_ore` 10 |
| `FRONTIER_MARKER` | 4 | 4 | `settlement` / `SettlementStructureActuator` / `placeFrontierMarker` | `air -> torch` 4 |
| **Total** | **380** | **122** | | |

Mutation chunk distribution: chunk `-1,-2`: 268; chunk `-1,-1`: 55; chunk `0,-2`: 56; chunk `1,-2`: 1. y range `-9..75`. Zero mutations at any of the 18 red-wool structure coordinates.

## Same-position overlap and oscillation

Direct computation over all 380 in-window causal mutations:

- Positions with more than one mutation: several, but only **one position** had both `ROAD_WEAR` and `GROUND_RESTORATION`.
- Position: **`(-12, 66, -28)`** in chunk `(-1,-2)`.
- Ordered events at that position (by `seq`):
  - `ROAD_WEAR`: 126 events, `prev=block.minecraft.grass_block`, `result=block.minecraft.coarse_dirt`, method `SpatialBehaviorHelper.wearColumnTo`, subsystem `road`.
  - `GROUND_RESTORATION`: 126 events, `prev=block.minecraft.coarse_dirt`, `result=block.minecraft.grass_block`, method `ResourceRegenerationActuator.regenerateSurfaceRecovery`, subsystem `research`.
  - Sequence is strictly alternating `ROAD_WEAR, GROUND_RESTORATION, ROAD_WEAR, GROUND_RESTORATION, ...` = **126 full cycles (252 mutations)** and **251 alternations**.
  - Ticks: both events of each cycle occur on the same tick; cycles occur at ticks `42950, 42990, 43030, ..., 47910, 47950` (40-tick period). First event `seq 4935` at tick `42950`; last pair `seq 10234/10235` at tick `47950`.
  - Exact sample: tick `42950` `seq 4935 ROAD_WEAR` (grass→coarse_dirt) then `seq 4936 GROUND_RESTORATION` (coarse_dirt→grass); repeats identically through tick `47950`.
- Full ordered sequence: `.../scenarios/r2_oscillation_sequence.tsv` (columns `seq, tick, category, method, prev, result, triggerEventId`; 252 rows).
- Computed summary JSON: `.../scenarios/r2_mutation_analysis.json`.

### Claim status of the oscillating position

- Chunk `(-1,-2)` spans world x `-16..-1`, z `-32..-17`; local coordinates of `(-12,-28)` are `lx=4, lz=4`.
- `SpatialTrafficLedger.cellIndexAt` computes `(lz/4)*4 + (lx/4)` with 4×4 cells of size 4: `(4/4)*4 + (4/4) = 5`.
- Cell `5` was an actively claimed durable-wear cell before, during, and after the window:
  - Pre-window (tick `42948`): `5=ESTABLISHED_ROAD:827.961/827.961`.
  - Post-window (tick `47955`): `5=ESTABLISHED_ROAD:1169.128/1169.128`.
- Therefore the 126 `GROUND_RESTORATION` events removed road material on an **actively claimed** column, and the road-wear side recreated it on the next opportunity, producing the observed toggling.
- Claimed vs unclaimed: all 126 `GROUND_RESTORATION` events occurred on this one claimed cell; no unclaimed-cell restoration event was observed in the window. Unclaimed-cell restoration behavior is `NOT TESTED` / `INCONCLUSIVE`.

## Other mutation observations

- `ROAD_WEAR` outside the oscillating position: 16 events across 9 other positions (e.g. `(4,66,-28)`, `(4,66,-26)`, `(4,66,-25)`, `(5,66,-28)`, `(5,66,-25)`, `(6,66,-27)`, `(-8,69,-10)`, `(-8,70,-8)`, `(-8,70,-6)`), all single or few transitions and not paired with `GROUND_RESTORATION`.
- No mutation was recorded at the structure coordinate set `{(x,90,z),(x,-14,z) : x∈{-16,-15,-14}, z∈{-32,-31,-30}}`.
- `COVER_PLACEMENT` occurred only in air columns; `ORE_PLACEMENT` changed deepslate at negative y; `FRONTIER_MARKER` placed 4 torches in air.

## Source-cause attribution (interpretation)

Production methods involved in the same-position toggle:

1. **Road wear** — `SpatialBehaviorHelper.wearColumnTo` (`src/main/java/com/utdmod/interpretation/SpatialBehaviorHelper.java:212-241`): finds surface column, checks composition progress, re-reads block, and writes target wear state; emits `WorldMutationAudit` category `ROAD_WEAR` via `SpatialBehaviorHelper.wearColumnTo`.
2. **Ground restoration** — `ResourceRegenerationActuator.regenerateSurfaceRecovery` / `regenerateSurfaceRecoveryImpl` (`src/main/java/com/utdmod/field/ResourceRegenerationActuator.java:750-781`): runs when intent is `RECOVER` or `successionPotential > 0.42` (call site lines ~485-493). It fixes `x = chunkPos.getStartX()+4`, `z = chunkPos.getStartZ()+4` (for chunk `-1,-2` = `(-12,-28)`), loops `y=60..99`, and if the block is `Blocks.COARSE_DIRT` writes `Blocks.GRASS_BLOCK` and emits `GROUND_RESTORATION`. **It does not check durable-wear claims or call the arbitration helpers.**
3. **Arbitration helpers that exist but are bypassed by this path** — `TerrainMutationSafety.isRoadClaimedAt(...)`, `isRestorationAllowed(...)` (`src/main/java/com/utdmod/core/TerrainMutationSafety.java:156-192`), and `TerrainMutationSafety.restoreGroundToGrass(...)` (lines `231-250`). The class documentation states road claims should take priority and restoration should skip claimed columns, but `ResourceRegenerationActuator`'s surface recovery path does not invoke them.
4. **Why 40-tick periodicity / same tick:** movement-driven wear and the restoration actuator operate on the same fixed column; every observed cycle has `ROAD_WEAR` immediately followed by `GROUND_RESTORATION` at the same tick, restoring grass, which allows the next wear event to convert it again to coarse dirt.

Classification: **production defect in the RC artifact's D1 arbitration integration** (the surface-restoration actuator bypasses the durable-wear claim gate), observed under live movement with a claimed cell. It is distinct from the test-harness issues (attempt-1 unquoted command parsing; attempt-2 `mineat` y-range returning `mined=0`). No source fix or rebuild was performed.

## Expiry analysis

- Durable-wear claims did not expire during the observation window; cells 4–7 all remained `ESTABLISHED_ROAD` with increasing wear values (`98.444→223.629`, `827.961→1169.128`, `911.505→1250.727`, `387.338→573.733`).
- The ledger's wear decay has a multi-hour half-life (documented about 6 hours); 5,000 ticks (~250 s wall time at observed timing) is far too short for natural expiry to zero.
- No expiry observation, no restoration behavior after expiry, and no expiry timing could be tested. Status: `NOT TESTED` / `INCONCLUSIVE`; no success is inferred.

## Evidence paths

- Raw telemetry: `.../attempt2_quoted_mineat_d1_toggle_defect/telemetry/mutations.jsonl`
- Session: `.../attempt2_quoted_mineat_d1_toggle_defect/telemetry/session.json`
- Sequence TSV: `.../scenarios/r2_oscillation_sequence.tsv` and archive copy
- Summary JSON: `.../scenarios/r2_mutation_analysis.json` and archive copy
- Window transcript with chunkinfo/claim values: `.../scenarios/s3g_r2_observation_window.txt`
- Source paths:
  - `src/main/java/com/utdmod/field/ResourceRegenerationActuator.java`
  - `src/main/java/com/utdmod/interpretation/SpatialBehaviorHelper.java`
  - `src/main/java/com/utdmod/core/TerrainMutationSafety.java`
  - `src/main/java/com/utdmod/tension/SpatialTrafficLedger.java`
