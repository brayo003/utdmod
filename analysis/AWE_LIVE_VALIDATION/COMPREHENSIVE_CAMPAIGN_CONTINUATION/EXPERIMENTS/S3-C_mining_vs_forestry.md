# S3-C — Mining disturbance vs forestry disturbance (visual distinction)

**Batch:** COMPREHENSIVE_CAMPAIGN_CONTINUATION (batch 3c — fresh-site continuation)
**Date:** 2026-12-05  (session `2026-12-05T15-36-51`)
**World:** `world_run1_s3b` (seed 20261205), region identity=10, chunks 187–190, z=186
**Site:** undisturbed forest at ~(3016,79,2984) … (3032,80,2984) — relocated away from vanilla spawn retention
**Experiments:** `utd-18-mining` (FORESTRY: oak_log×24 @ 188,186) · `utd-19-mining` (MINING: stone×16 @ 189,186)
**Evidence:**
- LIVE OBSERVED — `execute if block` per-column surface census of both treated chunks
- TELEMETRY CORROBORATED — harness `report.md` lifecycle, `[UTD-CHUNK-FIELD]`/`[UTD-CHUNK-ECO]` substrate state
- NOT VERIFIED — the expected GRAVEL / COARSE_DIRT surfaces (absent)
**Raw:** `RAW/s3c_mining_forestry.txt`, `RAW/s3c_census_188_186.json`, `RAW/s3c_census_189_186.json`

## Spec acceptance criteria (§7 S3-C)
1. Mining area shows GRAVEL; forestry area shows COARSE_DIRT.
2. The two areas are visually distinguishable.
3. No GRAVEL in the forestry area; no COARSE_DIRT dominating the mining area.

## Procedure (as executed)
1. Relocated `AWEAgent` to a fresh, undisturbed forest (region identity=10, `state=GROWING`) to
   avoid the spawn-chunk retention defect that had blocked S4-A.
2. Preconditioned two **adjacent** chunks so each has substrate state before its arm:
   `(188,186)` (forestry) and `(189,186)` (mining).
3. **Forestry arm:** `execute as AWEAgent at AWEAgent run utdharness start mining "minecraft:oak_log" 24`
   → `utd-18-mining` targeting the player's current chunk `(188,186)`.
4. **Mining arm:** `... start mining "minecraft:stone" 16` → `utd-19-mining` targeting `(189,186)`.
5. After each arm, ran the block-level surface census (`s3_surface_census.scan`, top=90 bottom=50)
   over the full 16×16 chunk, classifying each column by its topmost non-air, non-cover block.

## Interventions (harness-authoritative)
| id | disturbance | target chunk | result | blocks mined | failure reason |
|---|---|---|---|---|---|
| `utd-18-mining` | FORESTRY (oak_log) | 188,186 | **FAILED** | 8 / 24 | baritone stopped; only 8 of 24 removals observed |
| `utd-19-mining` | MINING (stone) | 189,186 | **FAILED** | **0** / 16 | intervention timed out (3600 t, `transport_state=RUNNING`) |

- `utd-18` did register disturbance: target `(188,186)` ΔA = +0.0123 (baseline 5e-6 → peak 0.0123),
  `localDisturbance=5.773`, `exposure=5.773`, and neighbour diffusion was visible
  ((187,186) ΔA=0.0075, (188,187) ΔA=0.0068, (188,185) ΔA=0.0073).
- `utd-19` registered **no** disturbance: `blocks_mined=0`, target ΔA ≈ +3.5e-5, `localDisturbance=0.000`.

## Surface census (LIVE OBSERVED)
| chunk | arm | grass_block | dirt | coarse_dirt | gravel | covers |
|---|---|---|---|---|---|---|
| 188,186 | FORESTRY | **238** | 4 | **0** | **0** | fern 11, short_grass 29 |
| 189,186 | MINING | **238** | 6 | **0** | **0** | short_grass 38, fern 7 |

Neither treated chunk shows the required bare-ground surface. Both remain `grass_block`-dominant.

## Substrate state at observation
| chunk | regionalIdentity | state | degradation | succession stage | severity route |
|---|---|---|---|---|---|
| 188,186 | 10 | GROWING | 0.0000 | HEALTHY | growing (severity≤0) |
| 189,186 | 10 | GROWING | 0.0000 | HEALTHY | growing (severity≤0) |

## Source-level mechanism (read-only)
`RegionEcologyManager.applySurface...` computes `int severity = Math.max(policySeverity(policy),
effectiveStage.index())` and only reaches the treatment switch when **`severity >= 1`**:

- `severity <= 0` (HEALTHY) → `applyGrowing` / `applyRecovery` — **no surface treatment**.
- `severity == 1` → `applyEarlyDisturbance` (GRASS_BLOCK → `bareGroundFor(treatment)`; FORESTRY→COARSE_DIRT, MINING→GRAVEL).
- `severity ≥ 2` → strained / severe / fractured.

Sources: [RegionEcologyManager.java L2273-L2301](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/ecology/RegionEcologyManager.java#L2273-L2301) ·
[treatmentFor / bareGroundFor L115-L145, L2409](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/ecology/RegionEcologyManager.java#L115-L145)

Both target chunks stayed `stage=HEALTHY` ⇒ `severity=0` ⇒ the growing route ran and **the
surface-treatment mechanism was never entered** for either arm within the experiment window.

## Verdict: **FAIL**
None of the three acceptance criteria are met: no GRAVEL, no COARSE_DIRT, and the two areas are
not distinguishable (both `grass_block`-dominant, 238 columns each).

## Root-cause classification (two distinct failure classes)
1. **MINING arm — class D (REACHABILITY).** `minecraft:stone` at the forest site is deep and
   buried; Baritone blacklists unreachable/buried targets, so the task ran the full 3600-tick
   intervention with **0** blocks removed. A MINING arm must target **surface-exposed** stone/ore
   (e.g. a mountain outcrop) — a spec/harness precondition, not a code defect.
2. **FORESTRY arm — class F (DESIGN/SEMANTIC, scale).** 8 tree-cuts *did* register disturbance
   (`localDisturbance=5.773`) but were **insufficient to advance the chunk off `HEALTHY`** to
   `EARLY_DISTURBANCE` within the intervention window. With `severity=0`, the treatment switch is
   never reached, so even a correctly-read disturbance cannot produce the surface swap.
   This is the **same scale mismatch** recorded for the Run-1 S3-B FAIL (a single bounded
   single-player disturbance does not move an established `GROWING` chunk up the degradation
   ladder). §S3-B of this same spec already assumes the disturbance reaches `SEVERELY_DEGRADED`.

## Whole-run occurrences (recorded per the fidelity requirement)
- **Observability gap (class E).** `utd-18`: 755 invalid observations, `utd-19`: 2886 invalid
  observations, all reason `no substrate state at chunk`. The default control chunk
  (`target+(4,0)`) frequently has no local ecological unit, so `comparison_valid=false`
  (`experiment_classification=FAILED_INTERVENTION`). Control selection needs a substrate-bearing
  neighbour.
- **Neighbour diffusion present.** The forestry arm's disturbance propagated to the four-ring
  neighbours (ΔA 0.0068–0.0075), consistent with the diffusion-only neighbourhood model.
- **Economy of effect.** Forestry disturbance raised chunk `M` (memory field) to ≈0.37–0.48 across
  the ring but left `state=GROWING`/`degradation=0.0000`; memory accumulated without stage advance.

## Consequences for the campaign
- S3-C is **FAIL (both arms)** and, more importantly, it **reproduces the S3-B stage-advance
  blocker at the lowest severity level (EARLY_DISTURBANCE)** — the treatment mechanism is not
  reachable by realistic single-player disturbance on a GROWING region. This is the campaign's
  central semantic defect and remains open (failure class F).
- A re-run of S3-C would need (a) MINING against surface-exposed stone, and (b) either a much
  larger/longer forestry disturbance or an authorized threshold change (not permitted during
  evidence collection).
