# S3-G — Combined actuator interference and safety

**Batch:** COMPREHENSIVE_CAMPAIGN_CONTINUATION (batch 3f)
**Date:** 2026-12-05 (server run `world_run1_s3b`, session `cmt-1796474193216`)
**World:** `world_run1_s3b` (seed `20261205`), overworld · **Build:** `utdmod-1.4.0-road-ecology`
**Test zone:** chunk `(189,186)`, region `identity=10` (`state=GROWING`), fresh forest site ~(3030,80,2990)
**Test structure:** two clearly-identified 3×3 `red_wool` platforms — surface `y=90` and depth `y=-14`, both at `x=3032..3034, z=2984..2986` (18 blocks)
**Disturbance:** `utdserver mineat 189 186 "minecraft:stone" 200` → `SYNTHETIC_INTERVENTION … mined=200 status=COMPLETED`
**Window:** 5000 ticks, `t0=815170 → t_end=820184` (no player intervention)
**Verdict:** **FAIL** (functional-safety sub-assertions PASS; the *no-toggling* acceptance criterion is contradicted)

**Evidence:**
- LIVE OBSERVED — `blk()` per-position `execute if block` census of all 18 wool positions; per-sample `[UTD-CHUNK-FIELD]`/`[UTD-CHUNK-ECO]` over the window
- TELEMETRY CORROBORATED — `utd_logs/causal_mutations/cmt-1796474193216/mutations.jsonl` (367 records in-window, every mutation carries `x/y/z/chunk/prev/result/tick/category/subsystem`)
- NOT VERIFIED — an independent client-render confirmation of the depth deposit band (`particle_visual`, mob attribute changes)

**Raw:** `RAW/s3g_actuator_interference.txt` (window samples + final census) · `RAW/s3g_mutation_analysis.txt` (mutation aggregate)

## Spec acceptance criteria (§3 S3-G, live_campaign L1089-1093)
1. Test structure intact after 5000 ticks.
2. No block toggling detected (no repeated `setBlockState` at the same position).
3. Each actuator fired at least once.
4. No exceptions logged.

## Procedure (as executed)
1. Placed the two 3×3 `red_wool` test platforms (`/fill`), gametime 814193.
2. Injected a large synthetic mining disturbance to the test chunk: `mineat 189 186 "minecraft:stone" 200`.
   Immediately after: `[UTD-CHUNK] … road=0.600000 … eligible=true`; `FIELD A=4.000000 M=0.469451 S=0.000000`.
3. Ran a bounded read-only observation harness (`runtime/s3g_window.py`, RCON) sampling substrate + structure
   every ~200 ticks until 5000 ticks elapsed; wrote samples + a final census to `RAW/`.
4. After the window: direct per-position block verification of all 18 wool blocks, plus a full
   `causal_mutation` extraction for the tick window from the causal-attribution JSONL.

## Result 1 — Substrate evolution (LIVE OBSERVED)
| field | t=815173 | t_end=820184 | behaviour |
|---|---|---|---|
| `A` (activation) | 0.008566 | 0.000001 | disturbance decays to zero |
| `S` (succession) | 0.000164 | 0.005927 | recovery energy accumulating |
| `M` (memory) | 0.479824 | 0.478424 | stable |
| `D` (depth) | 0.035496 | 0.049908 | slowly rising |
| succession stage | HEALTHY | HEALTHY | **no stage advance** |
| `stress` | 0 | 0 | — |

The injected disturbance decayed normally and the chunk stayed `stage=HEALTHY / degradation=0.0000` —
consistent with the campaign's central stage-advance blocker (A9); the S3-G zone never left HEALTHY.

## Result 2 — Mutation census (TELEMETRY CORROBORATED)
**367 `causal_mutation` records, 162 distinct positions**, in tick window 815170→820184:

| category | subsystem | implementation | count |
|---|---|---|---|
| `ROAD_WEAR` | road | `SpatialBehaviorHelper.wearColumnTo` | 230 |
| `GROUND_RESTORATION` | recovery | `TerrainMutationSafety.restoreGroundToGrass` | 52 |
| `ORE_PLACEMENT` | research | `ResourceRegenerationActuator.placeOre` | 50 |
| `COVER_PLACEMENT` | ecology | `RegionEcologyManager.placeCover` | 25 |
| `FRONTIER_MARKER` | settlement | `SettlementStructureActuator.placeFrontierMarker` | 10 |

So **four of the eight registered actuators fired** in the zone — `resource_regen` (ORE_PLACEMENT),
`grass_wear` (ROAD_WEAR), `ecological_veg` (COVER_PLACEMENT), `settlement` (FRONTIER_MARKER) —
plus the ground-recovery path. `mob_behavior`, `village`, `weather`, `particle_visual` did **not** fire.

## Result 3 — Toggling / interference (the decisive finding)
**40 positions were mutated by more than one category**, all by the *same opposing pair*:
`GROUND_RESTORATION` (`dirt → grass_block`) and `ROAD_WEAR` (`grass_block → dirt`).
This is exactly the acceptance criterion's "same block toggled back and forth".

Worst cases (`RAW/s3g_mutation_analysis.txt`):

| position | categories | flips / 5000 t |
|---|---|---|
| (3070,66,2994) | GROUND_RESTORATION ↔ ROAD_WEAR | **9** |
| (3012,78,2993) | GROUND_RESTORATION ↔ ROAD_WEAR | 8 |
| (3073,66,2992) | GROUND_RESTORATION ↔ ROAD_WEAR | 8 |
| (-476,63,385) | GROUND_RESTORATION ↔ ROAD_WEAR | 8 |
| (3050,70,2992), (-475,63,393), (3034,73,2993) | GROUND_RESTORATION ↔ ROAD_WEAR | 6 |

Toggle trace at (3070,66,2994): restored `dirt→grass_block` at tick 815503, worn back
`grass_block→dirt` at 815535; restored again at 818047 and worn back **8 ticks later** at 818055,
then worn repeatedly to 819855. The two actuators have opposed intents on the same surface column
and no arbitration, so they oscillate. The oscillation is **bounded** (cooldown/rate-limited; nothing
snowballs, no runaway), but it is a genuine toggle loop.

## Result 4 — Test-structure safety (LIVE OBSERVED — PASS)
- Direct `execute if block` verification of all 18 wool positions returned `minecraft:red_wool` at
  every position: **18/18 intact** (both platforms).
- The mutation census independently confirms **0** `causal_mutation` records at any of the 18 wool
  positions (x 3032–3034 × z 2984–2986 × y 90/−14).
- The crystallization host-restriction held: all **50** deposits were `deepslate → gold_ore` — no
  wool, ore, fluid or player block was ever overwritten. Deposits landed in neighbouring chunks
  (`187/188/189, 185–187`) at `y=-14/-15`; three deposits reached `x=3033` (same chunk-column as the
  structure) but at `z=2995/3003/3005`, never the structure's `z=2984–2986`. Deposits share the
  structure's Y level yet the wool was never a candidate host ⇒ safety is enforced by host-type gating.

## Result 5 — Exceptions (PASS)
No exception/stack trace was logged during the window. The only `ERROR` lines in the server log are
five startup mod-registration notices at 15:36:25 (`No data fixer registered for …`), well before the
window and unrelated.

## Verdict: **FAIL**
| acceptance criterion | result |
|---|---|
| 1. Test structure intact after 5000 ticks | **PASS** (18/18 wool; 0 mutations at structure positions) |
| 2. No block toggling detected | **FAIL** — 40 positions toggle `GROUND_RESTORATION ↔ ROAD_WEAR` (max 9 flips) |
| 3. Each actuator fired ≥ once | **PARTIAL** — 4 of 8 registered actuators fired (+ ground recovery) |
| 4. No exceptions logged | **PASS** |

The functional-safety intent of S3-G (no corruption; player structure untouched) **passes strongly**,
but the experiment's explicit acceptance criterion is contradicted by a real inter-actuator toggle.

## Root-cause classification
- **A12 — inter-actuator surface-column oscillation — class F (DESIGN/SEMANTIC).**
  Both actuators are individually correct and documented: the recovery path restores `dirt→grass_block`
  and the road path wears `grass_block→dirt`. Neither excludes the other, and no priority/arbitration
  exists for a column that is simultaneously road-eligible and recovery-eligible. The result is a
  bounded tug-of-war. This is a design conflict between two documented behaviours, not a broken
  implementation (not class B) — but it does violate the S3-G "no toggling" criterion.
- Secondary (observability, class E): the in-window wool counter reported `3/9` for both platforms while
  direct inspection found 18/18 intact — an RCON rapid-poll response artifact, not block loss.
  Direct per-position inspection is authoritative; the counter must not be trusted for fast polling.

## Limitations recorded (non-blocking)
1. **Deposit band vs. structure depth.** The deposits were *memory-driven* (`miningPotential ≈ 0.21`,
   `Y ≈ -14/-15`), so they did share the depth structure's Y level — but in adjacent chunks/columns,
   never the structure column. The structure was therefore exercised at the deposit Y band and still
   untouched; the safety conclusion rests on the `STONE`/`DEEPSLATE`-only host gate.
2. **Synthetic intervention vs. region history.** Region `identity=10`'s `mined` counter stayed at 7
   despite the 200 synthetic mines — the synthetic path drives the downstream substrate/actuator chain
   but does not post to region mining history. `mineat` is a *downstream-half* driver (as documented in
   `ServerConsoleTestCommands`), so region-history coupling must not be inferred from it.
3. **Only 4/8 actuators fired.** Three of the missing four (`mob_behavior`, `village`, `weather`,
   `particle_visual`) require conditions absent in this zone (no events/structures/entities, stress=0).
   Their individual coverage is the dedicated S3-H… series (check.txt §5 / Appendix A).

## Whole-run occurrences (recorded per the fidelity requirement)
- **A12 (new):** the `GROUND_RESTORATION ↔ ROAD_WEAR` oscillation above — the S3-G headline anomaly.
- **No invalid overlay corruption.** No `dead_bush`/`dry_bush` on non-soil, no gravel in the forest,
  no block placed above/below its legal band; every mutation is `prev→result` type-consistent.
- **Ore ladder observed.** All in-window deposits are `gold_ore` at `potential≈0.21` — the expected
  tier between the earlier region-1 `emerald` (≈0.31) and the low-tier `iron/lapis` (≈0.10–0.12).
- **Boundedness confirmed.** 367 mutations / 162 positions over 5000 ticks — no exponential growth,
  no repeated exception, no memory blow-up (M stable ≈0.478).

## Consequences for the campaign
- S3-G is **FAIL** on its own acceptance criterion (no-toggling). The finding is **new** and does not
  depend on the S3-B/S3-C stage-advance blocker (it occurred at HEALTHY).
- **A12 must be added to the blocker register.** Whether recovery *should* act on road columns (or road
  wear should be suppressed where recovery is active) is an owner design decision — it is not a
  coefficient/threshold change, so it is recorded, not "repaired", during this evidence campaign.
- The safety half of S3-G is a **positive** result: player-placed structures are safe from the ecology
  actuators (host-gated), and no exception/corruption occurred under simultaneous operation.
