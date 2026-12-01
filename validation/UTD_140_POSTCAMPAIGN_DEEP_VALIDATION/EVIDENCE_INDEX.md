# Evidence Index — UTD 1.4.0 Post-Campaign Deep Validation

**Campaign root:** `validation/UTD_140_POSTCAMPAIGN_DEEP_VALIDATION/`
**Candidate:** `utdmod-1.4.0-road-ecology.jar`
**Candidate SHA-256:** `1b5c695ebe678a3a47f06d97732cd055e9a3b7404d1175145174ac954846cd4e`
**Git HEAD:** `6a997755b235f5bd84590bc8d583b8cd8560973e`
**Evidence files:** 156 (46 MB) plus the manifest: 47 screenshots, 5 analysis charts, 47
measurement checkpoints, 6 pass ledgers, 2 analyses and 1 protection-fixture definition.
**Manifest:** `EVIDENCE_MANIFEST.sha256` (SHA-256 of every file under this root except itself).

All block/stage/region measurements are derived from the saved world under
`/tmp/opencode/utd140pc/server/world` via read-only readers (`tools/anvil.py`,
`tools/roadstate.py`). RCON was used for live queries and run control only. The world directory
is **not** copied into the evidence tree; the checkpoint JSON files contain the measured
per-column and per-region state.

---

## 1. Top-level deliverables

| File | SHA-256 | Purpose |
|---|---|---|
| `EXPERIMENT_LEDGER.md` | `36e22ea09573abd8…bfa35ee` | Every experiment with objective, hypothesis, actions, measurements, result, evidence, limitation, classification |
| `LIVE_VALIDATION_REPORT.md` | `a2ce6175f638ef01…3669218a` | Consolidated live-gameplay findings, acceptance matrix, recommendation |
| `IMPLEMENTATION_DIAGNOSIS.md` | `8ed38109fbf9b74c…71d8d2e` | D1–D5 candidate defects + A1 analyzer defect, with source/bytecode evidence |
| `INSTRUMENTATION_GAP_REPORT.md` | `736ebec7fcce1085…e21537` | IG1–IG8 observability gaps, priorities, recommended fixes |

## 2. Preflight

| File | Purpose |
|---|---|
| `00_PREFLIGHT/candidate_hashes.txt` | Build-output and client-copy SHA-256 |
| `00_PREFLIGHT/candidate_client_hash.txt` | Client copy hash (redundant confirmation) |
| `00_PREFLIGHT/git_head.txt` | HEAD at campaign start |
| `00_PREFLIGHT/git_status_before.txt` | Working-tree status before any experiment |
| `00_PREFLIGHT/admin_actions.txt` | Every RCON/admin action, reason, timestamp, log line |
| `00_PREFLIGHT/environment.txt` | Server/client/JVM/world/gamerule description |
| `00_PREFLIGHT/baseline_live_state.txt` | Pre-experiment `regions`, `chunkinfo`, gamerules, time |
| `00_PREFLIGHT/baseline_regions.txt` | Zero-region baseline |
| `00_PREFLIGHT/{java_version,uname,client_mods,mods_server}.txt` | Platform and mod inventory |

## 3. Road-quality evidence

| Path | Content |
|---|---|
| `10_ROAD_QUALITY/main_a_pass{00,01,02}.json` | Early straight-route checkpoints |
| `10_ROAD_QUALITY/main_b_pass{00,04,08,12,16,20}.json` | Cumulative series used for the formation curve |
| `10_ROAD_QUALITY/ANALYSIS/road_metrics.json` | Series, profiles, stage counts (see note on `blocked` below) |
| `10_ROAD_QUALITY/ANALYSIS/COMPOSITION_CHECK.json` | **Authoritative corrected composition audit** |
| `10_ROAD_QUALITY/ANALYSIS/ROAD_QUALITY_SUMMARY.md` | Straight-route analysis |
| `10_ROAD_QUALITY/ANALYSIS/formation_curve.png` | Worn/path/coarse vs passes |
| `10_ROAD_QUALITY/ANALYSIS/final_width_profile.png` | Per-x worn width at 22 passes |
| `logs/main_a_ledger.json`, `logs/main_b_ledger.json` | Per-pass timing/route ledgers |

**Checkpoint schema (all `*.json`):** `regions`, `local_units`, `boxes.<name>.summary`,
`boxes.<name>.columns[]` (`x, z, y, solid, exact, cell, stage, eff, expected, eligible,
status`), `boxes.<name>.cells[]`, plus `extra` (event, position, elapsed) and a screenshot path.

**Evidence caveat.** The `status` field inside checkpoint JSON was written by an earlier
analyzer that checked "eligible for wear" before "matches expectation"; consequently every
already-worn column is labelled `blocked:*`. Do not use that field for composition. Use
`COMPOSITION_CHECK.json`, which recomputes from `(x, z, stage, block)`. The tool
`tools/roadstate.py` has been corrected for future captures; the stored checkpoint fields are
left as recorded.

## 4. Geometry and protection evidence

| Path | Content |
|---|---|
| `20_ROAD_GEOMETRY/arc_run_pass{00,04,08,12}.json` | Curved-route series (16 passes) |
| `20_ROAD_GEOMETRY/arc_c_pass{00,04}.json` | Final arc checkpoints used for fidelity/composition |
| `20_ROAD_GEOMETRY/branch_run_pass{00,04,08,10}.json` | Branch series |
| `20_ROAD_GEOMETRY/protect_run_pass{00,04,08}.json` | Protection-lane series |
| `20_ROAD_GEOMETRY/protect_setup.json` | Exact fixture coordinates/blocks (19 columns + 3 water) |
| `20_ROAD_GEOMETRY/ANALYSIS/ROAD_GEOMETRY_SUMMARY.md` | Arc/branch/protection analysis |
| `20_ROAD_GEOMETRY/ANALYSIS/arc_deviation.png` | Polyline deviation histogram/profile |
| `20_ROAD_GEOMETRY/ANALYSIS/arc_formation.png` | Arc worn-column growth |
| `20_ROAD_GEOMETRY/ANALYSIS/branch_formation.png` | Branch formation chart |
| `logs/arc_c_ledger.json`, `logs/branch_run_ledger.json`, `logs/protect_run_ledger.json` | Route ledgers |

## 5. Ecology evidence

| Path | Content |
|---|---|
| `30_ECOLOGY_FORESTRY/E1_baseline.json` | Pristine forest census and region state |
| `30_ECOLOGY_FORESTRY/E1_mine00/01.json` | Region bootstrap by real stone mining |
| `30_ECOLOGY_FORESTRY/E1_fell00/060/120/end.json` | Real felling series (245→230 logs) |
| `30_ECOLOGY_FORESTRY/E1_recovery_060/123.json` | Recovery observation |
| `30_ECOLOGY_FORESTRY/ECOLOGY_SUMMARY.md` | E1–E5 analysis and root cause |

## 6. Combined-system evidence

| Path | Content |
|---|---|
| `50_COMBINED_SYSTEMS/C1_mine00/01.json` | First bootstrap attempt (negative control, stalled) |
| `50_COMBINED_SYSTEMS/C1b_mine00/01.json` | Successful bootstrap, region identity 1, chunk `[-78,87]` |
| `50_COMBINED_SYSTEMS/C1b_pass{00,04,08,12}.json` | 12 real lane passes with live region |
| `50_COMBINED_SYSTEMS/C1b_recovery_{060,123,185,248}.json` | 248 s idle persistence window |
| `50_COMBINED_SYSTEMS/C1_C2_SUMMARY.md` | C1/C2 analysis |

## 7. Performance evidence

| Path | Content |
|---|---|
| `60_PERFORMANCE/P3_idle.json` | 26 `tick query` samples, 60 s idle |
| `60_PERFORMANCE/P3_loaded.json` | 26 samples during real `#mine spruce_log` |
| `60_PERFORMANCE/P3_SUMMARY.md` | Idle/loaded comparison |

## 8. Persistence evidence

| Path | Content |
|---|---|
| `70_PERSISTENCE/PS_before_restart.json` | Four boxes + regions + local units before stop |
| `70_PERSISTENCE/PS_after_restart.json` | Same capture after clean restart |
| `70_PERSISTENCE/P4_SUMMARY.md` | P4a fidelity PASS, P4b live-continuity FAIL |
| `logs/P4_server_pre_restart.log` | Server log up to the clean shutdown |

## 9. Regression and instrumentation

| Path | Content |
|---|---|
| `80_REGRESSION/RG1_LOG_REVIEW.md` | Log/exception/crash review |
| `90_INSTRUMENTATION/INSTRUMENTATION_GAPS.md` | Raw IG1–IG8 notes |
| `90_INSTRUMENTATION/` | (reference) |

## 10. Screenshots (47)

| Group | Files |
|---|---|
| Site overview | `01_spawn_overview.png`, `02_plains_arrival.png` |
| Straight road | `main_a_pass{00,01,02}.png`, `main_b_pass{00,04,08,12,16,20}.png` |
| Arc | `arc_run_pass{00,04,08,12}.png`, `arc_c_pass{00,04}.png` |
| Branch | `branch_run_pass{00,04,08,10}.png` |
| Protection | `protect_run_pass{00,04,08}.png` |
| Ecology | `E1_baseline.png`, `E1_mine{00,01}.png`, `E1_fell{00,060,120,end}.png`, `E1_recovery_{060,123}.png` |
| Combined | `C1_mine{00,01}.png`, `C1b_mine{00,01}.png`, `C1b_pass{00,04,08,12}.png`, `C1b_recovery_{060,123,185,248}.png` |
| Persistence | `PS_before_restart.png`, `PS_after_restart.png` |

## 11. Deterministic analysis

Re-run from the campaign root:

```bash
python3 tools/composition_check.py        # corrected composition audit
python3 tools/analyze_road_quality.py     # series, widths, charts (uses stored status; see caveat)
python3 tools/analyze_road.py             # legacy strip analysis
```

`tools/roadstate.py` reads `world/data/chunk_tension_data.dat` and
`world/data/utd_region_state.dat` plus the region files; it never writes to the world.
`tools/anvil.py` is the block reader.

## 12. External raw evidence (not copied into this tree)

| Path | Content |
|---|---|
| `/tmp/opencode/utd140pc/server_console.log` | Full server run 2/3 console (post-restart appended) |
| `/tmp/opencode/utd140pc/client_console2.log` | Client session before the clean restart |
| `/tmp/opencode/utd140pc/client_console_p4.log` | Client session after the restart |
| `/tmp/opencode/utd140pc/server/world` | Fresh world used for all measurements |
| `/tmp/opencode/utd140pc/client_cmd*.txt` | Exact reconstructed client command lines |

`logs/00_SERVER_RUN1_UNCLEAN_EXIT.log` preserves the pre-experiment server exit at tick 960
byte-for-byte, as required.

## 13. Integrity statement

- Candidate build and client copy: identical SHA-256 before and after the campaign.
- `src/`, `build.gradle`, `gradle.properties`: `git status` identical to
  `00_PREFLIGHT/git_status_before.txt`.
- No commit/reset/stash/clean; no source/config/threshold/JAR edit; no diagnostic build.
- No file in `validation/UTD_140_LIVE_BARITONE_20261117/` was written, moved or deleted.
- `EVIDENCE_MANIFEST.sha256` is the authoritative per-file integrity list for this campaign.
