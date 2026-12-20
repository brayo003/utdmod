# MUTATION_ARBITRATION_ANALYSIS.md — S3-G D1 Corrected Revalidation (Paired-Control Version)

> **Scope.** This document reports statistics of the **corrected run only**: telemetry session
> `cmt-1797729201282` (world `world_rc_s3g_d1_corrected_20261219_r2`, corrected JAR
> SHA-256 `6ad72c459f84da58cc7f2bc472fbedcc68b6c93631da9761992641ecd9f2d88c`). All counts were
> recomputed directly from the raw session file during the evidence-integrity repair.
> The **pre-fix attempt-2 failure** is preserved unchanged in
> `analysis/AWE_LIVE_VALIDATION/RC_S3G_LIVE_VALIDATION/MUTATION_ARBITRATION_ANALYSIS.md`
> (126-cycle oscillation, window ticks 42950..47950, session `cmt-1797522271364`).
> Pre-fix statistics are never attributed to the corrected session in this file.

## Telemetry Scope

- **Source file (external, not copied into this directory):** `runtime/server/utd_logs/causal_mutations/cmt-1797729201282/mutations.jsonl`
- **Total records:** 35,007 — 480 `causal_mutation` events plus 34,527 `policy_evaluation` events (`RegionEcologyManager.selectPolicy`)
- **Session:** `cmt-1797729201282`; `"interrupted":false`; started `2026-12-20T01:13:21.290Z`
- **Session tick range:** `12005..51780` (causal log appended until final shutdown, ~04:47 local)
- **Earlier session:** `cmt-1797728255049` (ticks `2355..13840`; pre-window establishment and post-build, pre-interruption phase); preserved under `runtime/server/utd_logs/causal_mutations/`, not archived in the corrected-run evidence directory
- **Analysis window:** inclusive ticks `23665..28671` (relative `0..5006`)

## Causal Mutation Counts by Category — Corrected Session (full session)

| Category | Count | Distinct positions | Subsystem / class / method | Observed transitions |
|---|---:|---:|---|---|
| `ORE_PLACEMENT` | 356 | 356 | `research` / `ResourceRegenerationActuator` / `placeOre` | `deepslate → lapis_ore` 235, `deepslate → gold_ore` 65, `deepslate → iron_ore` 56 |
| `FRONTIER_MARKER` | 31 | 31 | `settlement` / `SettlementStructureActuator` / `placeFrontierMarker` | `air → torch` 31 |
| `COVER_PLACEMENT` | 63 | 63 | `ecology` / `RegionEcologyManager` / `placeCover` | `air → short_grass` 34, `fern` 14, `oxeye_daisy` 6, `moss_carpet` 4, `dandelion` 2, `poppy` 2, `cornflower` 1 |
| `ROAD_WEAR` | 30 | 18 | `road` / `SpatialBehaviorHelper` / `wearColumnTo` 27, `wearPathAtY` 3 | `grass_block → dirt_path` 12, `grass_block → dirt` 9, `dirt → coarse_dirt` 3, `dirt → dirt_path` 3, `dirt_path → coarse_dirt` 3 |
| `GROUND_RESTORATION` | **0** | 0 | — | — |
| **Total** | **480** | 468 | | |

Raw-file facts supporting the table:

- Distinct causal-mutation positions: 468; **no position carries more than one category** — no same-position `ROAD_WEAR`/`GROUND_RESTORATION` overlap exists anywhere in the corrected session.
- Chunk distribution: `-1,-3`: 141, `-1,-2`: 121, `-1,-1`: 95, `-1,-4`: 79, `0,-4`: 39, `0,-5`: 4, `0,-6`: 1.
- Events at `(-12,66,-28)`: **0**. The only mutations at that position in the corrected campaign are two monotone `ROAD_WEAR` events in session `cmt-1797728255049` (`grass_block → dirt`, tick 2645; `dirt → coarse_dirt`, tick 3125).
- Events at the 18 red-wool structure coordinates: **0**.

## In-Window Mutation Summary (ticks 23665..28671)

- **73 causal mutations** (ticks `23735..28640`): `ORE_PLACEMENT` 64, `FRONTIER_MARKER` 4, `ROAD_WEAR` 4, `COVER_PLACEMENT` 1.
- In-window `ROAD_WEAR` events occurred at movement-adjacent columns, none at the evidence position, none paired with any restoration event.
- In-window `GROUND_RESTORATION`: **0**.

## Oscillation Check — Result

- Same-position `ROAD_WEAR` ↔ `GROUND_RESTORATION` oscillation in the corrected run: **none**. Zero `GROUND_RESTORATION` events exist in the entire corrected session, and no position carries both categories.
- The pre-fix attempt-2 oscillation (126 cycles / 252 mutations / 251 alternations / 40-tick period at `(-12,66,-28)`, cell 5) did not recur. Those figures belong exclusively to the pre-fix windowed analysis (`RC_S3G_LIVE_VALIDATION/scenarios/r2_mutation_analysis.json`; sequence rows in `r2_oscillation_sequence.tsv`, 252 data rows).
- No evidence-position sequence rows exist for the corrected run; the corrected-run TSV (`RC_S3G_D1_CORRECTED_REVALIDATION/scenarios/s3g_d1_corrected_evidence_position_sequence.tsv`) is header-only because 0 events matched.

## Claim Status of the Evidence Column

- `(-12,-28)` is local `(lx=4, lz=4)` in chunk `(-1,-2)`; `SpatialTrafficLedger.cellIndexAt` maps it to cell index 5.
- Cell 5 was actively claimed before, during, and after the window (`ESTABLISHED_ROAD`, wear `827.961` pre-window → `1169.128` post-window; cells 4–7 `ESTABLISHED_ROAD` throughout).
- World-state polling recorded `coarse_dirt` at the evidence position at all 25 in-window samples; `grass_block` probes failed at every check.

## Causal Interpretation (mandated wording)

The corrected run did not reproduce the original oscillation. The evidence position remained coarse dirt while its durable-wear claim was active. However, no GROUND_RESTORATION events occurred anywhere in the corrected session, so the run does not establish whether the restoration pathway attempted recovery and was blocked, or never became eligible. The result is consistent with the correction working but does not conclusively demonstrate the arbitration behaviour.

The zero-event outcome must **not** be read as proof that `TerrainMutationSafety.isRoadClaimedAt` blocked attempts: restoration never fired on any column, claimed or unclaimed, so actuator eligibility (`recoveryState > 0.5`) may never have been satisfied. Discriminating blocked-versus-ineligible is the purpose of the paired controls defined in this directory's `PRE_LIVE_APPROVAL_REPORT.md`, which drive the production actuator entry point on claimed and unclaimed cells and require a successful unclaimed-cell restoration (positive control) alongside a blocked claimed-cell attempt.

## Source-State Note (static observation only)

Current source routes surface restoration through the arbitration gate:
`ResourceRegenerationActuator.regenerateSurfaceRecoveryImpl()` → `SurfaceRecoveryAccess.restoreGroundToGrass()` (`ServerWorldSurfaceRecoveryAccess`) → `TerrainMutationSafety.restoreGroundToGrass()` → `isRestorationAllowed()` (`isRecoverableGround && !isRoadClaimedAt`) → `SpatialTrafficLedger.cellIndexAt` / `getDurableWear(cell) > 0.0`, with a TOCTOU re-read before the write and audit emission only after a successful write. This is a source-level observation, not a runtime demonstration.

## Expiry Analysis

No durable-wear claim expired during the window; cells 4–7 remained `ESTABLISHED_ROAD` with changing wear values; the documented decay half-life is multi-hour (~6 hours) against a ~250 s window. Status: `NOT TESTED` / `INCONCLUSIVE`. No expiry-restoration behaviour is claimed.

## Paired-Control Execution Session (post-gate; verified during offline reconciliation)

Telemetry session `cmt-1797733866768` (`startedAt 2026-12-20T02:31:06.776Z`, `"interrupted":false`) covers the authorized paired-control execution on world `world_rc_s3g_d1_corrected_20261219_r2`. Statistics at archive-capture time (2026-12-20 06:00:30; the runtime file was still growing — see `live/deployment/control_execution_record.md`):

- Records: 23,284 = 545 causal mutations + 22,739 `policy_evaluation`.
- Causal categories: `ORE_PLACEMENT` 510, `FRONTIER_MARKER` 35; `GROUND_RESTORATION` **0**; `ROAD_WEAR` **0**; events at `(-12,66,-28)`: **0**; structure-coordinate events: **0**; ticks `48005..82820`.

Control conclusions from this session: `CONTROL A: INCONCLUSIVE — NO ELIGIBLE-ATTEMPT EVIDENCE RECORDED.` (no eligible restoration attempt, gate rejection, at-attempt claim snapshot, or target block-state observation exists; zero events cannot establish blocking) and `CONTROL B: INCONCLUSIVE — NO ELIGIBLE UNCLAIMED TARGET ESTABLISHED.` (probe sweep occurred — archived client log shows ~59 `utdserver chunkinfo` probes 05:36:56–05:43:31 including target chunk `(-1,-2)` and chunk `0,0`, and one successful block placement at `5,66,5` at 05:42:15 — but no record of any site satisfying the combined eligibility conditions, and zero `GROUND_RESTORATION` events). The corrected-run statistics in the tables above are untouched by this section, and the pre-fix oscillation remains exclusively a `cmt-1797522271364` result.

## Evidence Paths

INHERITED EVIDENCE — original artifacts remain in `analysis/AWE_LIVE_VALIDATION/RC_S3G_D1_CORRECTED_REVALIDATION/`:

- `scenarios/s3g_d1_corrected_mutation_analysis.json` / `_summary.txt` — window analysis output (73 in-window events; `ground_restoration_total: 0`; empty evidence-position sequence; `structure_coordinate_mutations: 0`)
- `scenarios/s3g_d1_corrected_all_mutations.tsv` — 73 in-window rows; `scenarios/s3g_d1_corrected_evidence_position_sequence.tsv` — header-only
- `telemetry/cmt-1797729201282_prewindow/` — partial (8,820-record prefix) telemetry copy; byte-identical `session.json`
- `logs/s3g_d1_corrected_window_console.log` / `_rcon.txt` — window transcript and polls

External raw evidence (not archived in either report directory):

- `runtime/server/utd_logs/causal_mutations/cmt-1797729201282/mutations.jsonl` (35,007 records) and `cmt-1797728255049/mutations.jsonl` (4,835 records)
- Pre-fix failure set: `analysis/AWE_LIVE_VALIDATION/RC_S3G_LIVE_VALIDATION/` (`MUTATION_ARBITRATION_ANALYSIS.md`, `scenarios/r2_mutation_analysis.json`, `scenarios/r2_oscillation_sequence.tsv`)
- Source: `src/main/java/com/utdmod/field/ResourceRegenerationActuator.java`, `src/main/java/com/utdmod/core/TerrainMutationSafety.java`, `src/main/java/com/utdmod/interpretation/SpatialBehaviorHelper.java`, `src/main/java/com/utdmod/tension/SpatialTrafficLedger.java`; unit test `src/test/java/com/utdmod/field/ResourceRegenerationSurfaceRecoveryTest.java`
