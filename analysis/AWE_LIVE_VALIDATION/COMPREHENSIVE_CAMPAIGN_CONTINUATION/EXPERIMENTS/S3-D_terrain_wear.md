# S3-D — Terrain wear and path formation (live, client-driven)

**Batch:** COMPREHENSIVE_CAMPAIGN_CONTINUATION (batch 3b — fresh-site continuation)
**Date:** 2026-12-05  (session `2026-12-05T15-36-51`)
**World:** `world_run1_s3b` (seed 20261205), region identity=3, chunks 187–193
**Site:** undisturbed forest at (3000,3000) — chosen to avoid vanilla spawn-chunk retention
**Evidence:**
- LIVE OBSERVED — `execute if block` confirms `minecraft:dirt_path` / `minecraft:dirt` at the worn columns
- TELEMETRY CORROBORATED — `semantic.jsonl` `grass_wear` records (`worn_coordinates`, `outcome_stage`)
- CROSS-REFERENCED — `[UTD-CHUNK-SPATIAL]` per-cell ledger via `utdserver chunkinfo`
**Raw:** `RAW/s3d_wear_loop.txt`, `RAW/s3d_wear_verify.txt`

## Procedure (as executed)
Harness `/utdharness start movement 8` walks the research agent 8 chunks **east**; the driver
teleports the agent back to the origin `(3000.5, 79, 3000.5)` and repeats, so the SAME spatial
cells accumulate traversal exposure. **10 completed movement experiments** (`utd-8` … `utd-17`)
were run on route chunks 187→195 from start chunk `(188,187)` — satisfying the spec's "at least
10 round-trips".

## Thresholds (read from source)
| Constant | Class | Value | Effect |
|---|---|---|---|
| `GrassWearActuator.TRAVERSAL_WEAR_THRESHOLD` | chunk-level (sum of 16 cells) | **31.0** | grants chunk *eligibility* |
| `RoadWearModel.STAGE1_THRESHOLD` | per-cell | **20.0** | stage `INITIAL_WEAR` → produces **DIRT** |
| `RoadWearModel.STAGE2_THRESHOLD` | per-cell | **40.0** | stage `ESTABLISHED_TRAIL` → produces **DIRT_PATH** |
| `RoadWearModel.STAGE3_THRESHOLD` | per-cell | 72.0 | stage `ESTABLISHED_ROAD` → **DIRT_PATH + COARSE_DIRT** |

Sources: [GrassWearActuator.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/field/GrassWearActuator.java#L64-L78) ·
[RoadWearModel.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/field/RoadWearModel.java#L56-L68) ·
[SpatialTrafficLedger.hasWearableCells](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/tension/SpatialTrafficLedger.java#L170-L177)

## Trajectory (chunk 187,187)
| After pass | chunk exposure (sum) | peak cell exposure |
|---|---|---|
| start | 24.470 | 14.182 |
| +2 | 40.513 | 17.680 |
| +3 | 48.530 | 21.271  ← STAGE1 (DIRT) |
| +4 | 56.557 | 24.862 |
| +5 | 64.579 | 28.312 |
| +6 | 72.605 | 31.903  ← chunk `TRAVERSAL_WEAR_THRESHOLD` |
| +7 | 80.620 | 35.494 |
| +8 | 88.120 | 38.945 |
| +9 | **95.621** | **42.536**  ← STAGE2 (DIRT_PATH) |

Per pass the peak cell rises ≈ +3.5. The chunk-level figure is the **sum** of its 16 cells.

## Result
**DIRT_PATH and DIRT placed, spatially following the walked route.**
- 146 `WEAR_SUCCEEDED` records, 23 → 146 world-accepted placements in chunk (187,187).
- **11 distinct worn columns** at chunk (187,187); direct block inspection:
  **7 × `minecraft:dirt_path`**, **4 × `minecraft:dirt`** — the mixed `ESTABLISHED_TRAIL`
  composition (per-cell effective ≈ 42.5).
- Wear extended along the whole walked corridor: chunks 188–193 also worn
  (e.g. 188,187 = 28 columns / 409 placements; 190,187 = 24 / 521). Chunks 194–195 unworn.
- Wear is confined to the high-traffic cells (irregular, movement-following) — **not a grid**.
- Control chunks `(187,179)`, `(187,195)`, `(180,187)`: **zero** `grass_wear` records → **no wear**.

### Persistence after chunk reload
Unload (teleport ~600 blocks east) → reload (teleport back):
exposure stayed **95.621** throughout and the `dirt_path` blocks survived — ledger and surface
both persist in the save.

## Verdict: **PASS**
All four S3-D acceptance criteria met:
1. ✅ DIRT_PATH appears only where traversal threshold was met (per-cell STAGE2).
2. ✅ Pattern follows actual traversal (movement-attributed cells), not a uniform grid.
3. ✅ No wear in the control route.
4. ✅ Traversal exposure ledger persists after chunk reload.

## Anomaly / architectural finding (evidence-backed)
**Threshold granularity mismatch (`F` — DESIGN/SEMANTIC).** The documented
`TRAVERSAL_WEAR_THRESHOLD = 31.0` is a **chunk-sum** gate and only grants *eligibility*; it does
**not** produce visible wear on its own. Actual material placement is gated per-cell by
`STAGE1 = 20.0` (DIRT) and `STAGE2 = 40.0` (DIRT_PATH).

Live proof: at chunk sum **32.491** (≥ 31.0, `eligible=true`) the peak cell was only **14.182**,
so every eligible evaluation returned `outcome_stage=NO_VALID_SURFACE` (0 blocks worn). The first
`dirt_path` appeared only once a single cell crossed 40. Consequence: the campaign spec's phrase
"After traversal exposure ≥ TRAVERSAL_WEAR_THRESHOLD → verify DIRT_PATH appears" is
**not reachable at that gate**; DIRT_PATH needs a per-cell value ≈ 2.3× the chunk gate.

This is a **measurement/documentation** mismatch, not a code defect: the code behaves exactly as
`RoadWearModel` documents (exposed ground → dirt first, later stages → dirt path). It should be
flagged for the owner so the acceptance wording and the two thresholds are reconciled.

## Second anomaly (observation only — cause not determined)
The research agent consistently **ends each movement pass at Y=0.0**
(`pos=[3120.5d, 0.0d, 2992.5d]`, HP always 20.0f). It descends to y=0 at the east end of the route.
This did not affect wear (traffic is X/Z-attributed and the wear scan resolves the true surface at
Y=78), but it is recorded as a standing observation per the whole-run fidelity requirement.
