# MUTATION_ARBITRATION_ANALYSIS.md — S3-G D1 Corrected Revalidation

> **Provenance banner (added during evidence-integrity repair).** This document reports
> statistics of the **corrected run only**: telemetry session `cmt-1797729201282`
> (`world_rc_s3g_d1_corrected_20261219_r2`, corrected JAR
> SHA-256 `6ad72c459f84da58cc7f2bc472fbedcc68b6c93631da9761992641ecd9f2d88c`).
> All counts below were recomputed directly from the raw session file.
> The **pre-fix attempt-2 failure** (126-cycle ROAD_WEAR ↔ GROUND_RESTORATION oscillation,
> window ticks 42950..47950, session `cmt-1797522271364`, world `world_rc_s3g_20261217_r2`)
> is preserved separately and unchanged in
> `analysis/AWE_LIVE_VALIDATION/RC_S3G_LIVE_VALIDATION/MUTATION_ARBITRATION_ANALYSIS.md`.
> Pre-fix statistics are **never** attributed to the corrected session anywhere in this file.

## Telemetry Scope

- **Source file:** `runtime/server/utd_logs/causal_mutations/cmt-1797729201282/mutations.jsonl`
- **Total records:** 35,007 — 480 `causal_mutation` events plus 34,527 `policy_evaluation` events (`RegionEcologyManager.selectPolicy`)
- **Experiment session:** `cmt-1797729201282`; `session.json` records `"interrupted":false`, started `2026-12-20T01:13:21.290Z`
- **Session tick range:** `12005..51780` (the session extends beyond the observation window; the raw causal log was appended until the final server shutdown at approximately 04:47 local time)
- **Earlier session:** `cmt-1797728255049` (ticks `2355..13840`) covers the pre-window durable-wear establishment phase and the post-build, pre-interruption period; it is preserved under `runtime/server/utd_logs/causal_mutations/` but is **not archived** inside this evidence directory
- **Analysis window:** inclusive ticks `23665..28671` (relative `0..5006`)

## Causal Mutation Counts by Category — Corrected Session (full session)

Recomputed from the raw file (session-wide, all 480 causal mutations):

| Category | Count | Distinct positions | Subsystem / class / method | Observed transitions |
|---|---:|---:|---|---|
| `ORE_PLACEMENT` | 356 | 356 | `research` / `ResourceRegenerationActuator` / `placeOre` | `deepslate → lapis_ore` 235, `deepslate → gold_ore` 65, `deepslate → iron_ore` 56 |
| `FRONTIER_MARKER` | 31 | 31 | `settlement` / `SettlementStructureActuator` / `placeFrontierMarker` | `air → torch` 31 |
| `COVER_PLACEMENT` | 63 | 63 | `ecology` / `RegionEcologyManager` / `placeCover` | `air → short_grass` 34, `fern` 14, `oxeye_daisy` 6, `moss_carpet` 4, `dandelion` 2, `poppy` 2, `cornflower` 1 |
| `ROAD_WEAR` | 30 | 18 | `road` / `SpatialBehaviorHelper` / `wearColumnTo` 27, `wearPathAtY` 3 | `grass_block → dirt_path` 12, `grass_block → dirt` 9, `dirt → coarse_dirt` 3, `dirt → dirt_path` 3, `dirt_path → coarse_dirt` 3 |
| `GROUND_RESTORATION` | **0** | 0 | — | — |
| **Total** | **480** | 468 | | |

Supporting raw-file facts:

- Distinct causal-mutation positions: **468**; **no position in the corrected session has more than one mutation category** (no same-position `ROAD_WEAR`/`GROUND_RESTORATION` overlap exists anywhere in the session, in-window or out).
- Chunk distribution of causal mutations: `-1,-3`: 141, `-1,-2`: 121, `-1,-1`: 95, `-1,-4`: 79, `0,-4`: 39, `0,-5`: 4, `0,-6`: 1.
- Events at the evidence position `(-12,66,-28)`: **0** in this session. (The only mutations ever recorded at that position in the corrected campaign are two monotone `ROAD_WEAR` events in the earlier session `cmt-1797728255049`: `grass_block → dirt` at tick 2645 and `dirt → coarse_dirt` at tick 3125 — wear progression only, no restoration.)
- Events at any of the 18 red-wool structure coordinates: **0**.

## In-Window Mutation Summary (ticks 23665..28671)

- **73 causal mutations** in the strict window (ticks `23735..28640`): `ORE_PLACEMENT` 64, `FRONTIER_MARKER` 4, `ROAD_WEAR` 4, `COVER_PLACEMENT` 1.
- In-window `ROAD_WEAR` events occurred at movement-adjacent columns (e.g. `(-6,65,-30)`, `(-15,67,-28)`, `(-8,65,-32)`, `(-8,69,-10)`), none at the evidence position and none paired with any restoration event.
- In-window `GROUND_RESTORATION`: **0**, as for the full session.

## Oscillation Check — Result

- **Same-position `ROAD_WEAR` ↔ `GROUND_RESTORATION` oscillation in the corrected run: none.** There are zero `GROUND_RESTORATION` events in the entire corrected session, and zero positions carry both categories.
- The pre-fix attempt-2 oscillation (126 cycles / 252 mutations / 251 alternations / 40-tick period at `(-12,66,-28)` in cell 5) **did not recur**. Those numbers belong exclusively to the pre-fix windowed analysis of session `cmt-1797522271364` and are documented in `RC_S3G_LIVE_VALIDATION/scenarios/r2_mutation_analysis.json` and `r2_oscillation_sequence.tsv` (252 data rows).
- No sequence rows from the corrected run exist for the evidence position; the archived `scenarios/s3g_d1_corrected_evidence_position_sequence.tsv` is intentionally header-only for exactly this reason (0 events matched the filter).

## Claim Status of the Evidence Column

- Chunk `(-1,-2)` spans world x `-16..-1`, z `-32..-17`; local coordinates of `(-12,-28)` are `lx=4, lz=4`; `SpatialTrafficLedger.cellIndexAt` maps this to cell index 5.
- Cell 5 was an actively claimed durable-wear cell before, during, and after the window: `5=ESTABLISHED_ROAD:827.961/827.961` pre-window and `5=ESTABLISHED_ROAD:1169.128/1169.128` post-window (cells 4–7 remained `ESTABLISHED_ROAD` throughout).
- World-state polling recorded the evidence block as `coarse_dirt` at all 25 in-window samples (window transcript `evidence_states`), and `grass_block` probes failed at every check.

## Causal Interpretation (mandated wording)

The corrected run did not reproduce the original oscillation. The evidence position remained coarse dirt while its durable-wear claim was active. However, no GROUND_RESTORATION events occurred anywhere in the corrected session, so the run does not establish whether the restoration pathway attempted recovery and was blocked, or never became eligible. The result is consistent with the correction working but does not conclusively demonstrate the arbitration behaviour.

In particular, the zero-event outcome must **not** be read as proof that `TerrainMutationSafety.isRoadClaimedAt` blocked restoration attempts: restoration never fired on any column, claimed or unclaimed, so actuator eligibility (`recoveryState > 0.5`) may simply never have been satisfied during the window. Discriminating blocked-versus-ineligible requires the paired controls (claimed-cell blocked restoration and unclaimed-cell successful restoration through the actuator's own entry point) specified in `../RC_S3G_D1_PAIRED_CONTROL_VALIDATION/PRE_LIVE_APPROVAL_REPORT.md`.

## Source-State Note (not a run observation)

Current source routes surface restoration through the arbitration gate:
`ResourceRegenerationActuator.regenerateSurfaceRecoveryImpl()` → `SurfaceRecoveryAccess.restoreGroundToGrass()` (`ServerWorldSurfaceRecoveryAccess`) → `TerrainMutationSafety.restoreGroundToGrass()` → `isRestorationAllowed()` (`isRecoverableGround && !isRoadClaimedAt`) → `SpatialTrafficLedger.cellIndexAt` / `getDurableWear(cell) > 0.0`, with a TOCTOU re-read before the write and audit emission only after a successful write. This is a static source observation; the corrected run's telemetry does not by itself demonstrate the gate's runtime behaviour.

## Expiry Analysis

- No durable-wear claim expired during the window; cells 4–7 remained `ESTABLISHED_ROAD` with changing wear values (e.g. cell 4 `98.444 → 261.514`, cell 5 `827.961 → 1169.128`).
- Documented decay half-life is multi-hour (~6 hours); the ~250 s window cannot produce natural expiry. Status: `NOT TESTED` / `INCONCLUSIVE`. No expiry-restoration behaviour is claimed.

## Evidence Paths

Local (this directory):

- `scenarios/s3g_d1_corrected_mutation_analysis.json` — script output for the observation window (73 in-window events; `ground_restoration_total: 0`; empty evidence-position sequence; `structure_coordinate_mutations: 0`)
- `scenarios/s3g_d1_corrected_mutation_analysis_summary.txt` — same data, text form
- `scenarios/s3g_d1_corrected_all_mutations.tsv` — 73 in-window mutation rows
- `scenarios/s3g_d1_corrected_evidence_position_sequence.tsv` — header-only (0 matched events)
- `telemetry/cmt-1797729201282_prewindow/mutations.jsonl` — **partial** copy: first 8,820 records of the 35,007-record session file (pre-window prefix); `telemetry/cmt-1797729201282_prewindow/session.json` is byte-identical to the runtime `session.json`
- `logs/s3g_d1_corrected_window_console.log`, `logs/s3g_d1_corrected_window_rcon.txt` — window transcript and RCON poll log

External (not copied into this directory):

- Raw full session: `runtime/server/utd_logs/causal_mutations/cmt-1797729201282/mutations.jsonl` (35,007 records) and `cmt-1797728255049/mutations.jsonl` (4,835 records; not archived here)
- Pre-fix failure evidence: `../RC_S3G_LIVE_VALIDATION/` (`MUTATION_ARBITRATION_ANALYSIS.md`, `scenarios/r2_mutation_analysis.json`, `scenarios/r2_oscillation_sequence.tsv`, attempt telemetry)
- Source: `src/main/java/com/utdmod/field/ResourceRegenerationActuator.java`, `src/main/java/com/utdmod/core/TerrainMutationSafety.java`, `src/main/java/com/utdmod/interpretation/SpatialBehaviorHelper.java`, `src/main/java/com/utdmod/tension/SpatialTrafficLedger.java`
