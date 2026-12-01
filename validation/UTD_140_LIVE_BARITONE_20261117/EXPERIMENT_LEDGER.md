# UTD 1.4.0 — Live Gameplay Acceptance Campaign: Experiment Ledger

Campaign date: 2026-11-17
Candidate: `utdmod-1.4.0-road-ecology.jar`
SHA-256: `1b5c695ebe678a3a47f06d97732cd055e9a3b7404d1175145174ac954846cd4e`

Status values: **PASS** / **FAIL** / **INCONCLUSIVE** / **NOT RUN** (with reason).

## Environment

| Item | Value |
|---|---|
| Server | Fabric 1.20.4, loader 0.15.10, Java 17.0.17, `localhost:25565`, RCON 25585 |
| Client | Minecraft 1.20.4, Fabric 0.18.1, Java 25, 58 mods |
| Motion driver | Baritone 1.10.7 (`#goto`, `#mine`) — real player movement and block breaking |
| World | dedicated fresh world, seed `utd140baritone` (actual seed `-761473072`), survival |
| Gamerules | doDaylightCycle=false, doWeatherCycle=false, time fixed 4000, keepInventory=false |

## Preflight

| ID | Check | Status | Evidence |
|---|---|---|---|
| P0 | Candidate SHA-256 matches frozen build | PASS | `00_PREFLIGHT/jar_hashes.txt` |
| P1 | Exactly one loadable `utdmod` JAR (server + client) | PASS | `00_PREFLIGHT/server_mods.txt`, `client_mods.txt` |
| P2 | Baritone operational and driving real movement | PASS | `logs/R2_ledger.json`, `logs/C1_ledger.json`, screenshots |
| P3 | Baseline: zero regions, zero road exposure at site | PASS | `00_PREFLIGHT/baseline_regions.txt`, `baseline_chunkinfo_route.txt` |

## Road experiments

| ID | Purpose | Status | Result | Evidence |
|---|---|---|---|---|
| R0 | Pilot pass at z=-352 (client chunk-load stalls) | INCONCLUSIVE (excluded) | failed exposure attribution in first chunks | `10_ROAD/PILOT_z352_baseline.json`, `logs/R1_single_ledger.json` |
| R1 | Single organic traversal, pristine z=-320 | INCONCLUSIVE | first pass ran, but client stall discarded most movement ticks | `10_ROAD/R1_baseline.json`, `R1_single_pass01.json` |
| R2 | Repeated traversals (17 real passes) | PASS | 0 → 69/145 columns, mean width 1.88, max 4, 130 `dirt_path` | `10_ROAD/R2_pass*.json`, `R2_summary.txt`, `logs/R2_ledger.json` |
| R3 | Curved route geometry | NOT RUN | time budget | — |
| R4 | Branch formation | NOT RUN | time budget | — |
| R5 | Width / irregularity analysis | PASS | width hist, centre SD 1.735, patchy runs and gaps | `10_ROAD/R2_summary.txt` |
| R6 | Terrain-aware composition / protection | INCONCLUSIVE | corridor had no water/stone crossing; protection not exercised | `10_ROAD/R2_baseline.json` census |
| R7 | Abandonment / decay | INCONCLUSIVE | only restart-time observation; no long abandonment window | `50_PERSISTENCE/PS1_SUMMARY.txt` |

## Ecology experiments

| ID | Purpose | Status | Result | Evidence |
|---|---|---|---|---|
| E1 | Pristine forest baseline | PASS | total=0 regions, all exposure 0 | `20_ECOLOGY/E1_baseline.txt`, `ECOLOGY_SUMMARY.txt` |
| E2 | Forestry batches (live felling) | PASS | 190 logs, 13 chunks, local T max 0.0086 < 0.02 → no region | `20_ECOLOGY/ECOLOGY_SUMMARY.txt`, `logs/E2b_oak_ledger.json` |
| E3 | Spatial distribution of felling | PASS | 192 log-break traces over 13 chunks | `20_ECOLOGY/E3_felling_distribution.txt` |
| E4 | Mining disturbance / region bootstrap | PASS | 224 stone → region 2→6 chunks, maturity 0.0768 | `logs/E4a_stone_ledger.json`, `ECOLOGY_SUMMARY.txt` |
| E4b | Forestry inside formed region | PASS | trees 0→2, mined 224→259; dispersed cuts outside region not attributed | `logs/E2c_forestry_in_region_ledger.json` |
| E5 | Recovery after cessation | INCONCLUSIVE | no active region on return; no ground recovery observed | `20_ECOLOGY/E5_after_return.txt` |
| E6 | Fire / hunting / construction / farming | NOT RUN | scope/time | report §F |

## Combined / cross-system

| ID | Purpose | Status | Result | Evidence |
|---|---|---|---|---|
| C1 | Road traffic + ecology in the same region | PASS | region identity=4 survived 16 passes; road formed inside it | `30_COMBINED/C1_C2_SUMMARY.txt`, `logs/C1_ledger.json` |
| C2 | Ecology recovery must not erase `dirt_path` | PASS | dirt_path 32→37, stable through 96 s recovery | `30_COMBINED/C1_recovery_*.json` |

## Performance / persistence / regression

| ID | Purpose | Status | Result | Evidence |
|---|---|---|---|---|
| PF1 | Idle baseline distributions | PASS | mean 12.25 ms, p99 71.1 ms, 1.68% overruns | `40_PERFORMANCE/PF1_idle.txt` |
| PF2 | Loaded gameplay distributions | PASS (caveat) | 20 TPS; mean 21.9 ms, median 11.2 ms, p90 51.2 ms | `40_PERFORMANCE/PF2_loaded_clean.txt` |
| PS1 | Save/restart persistence comparison | PASS | geometry identical; region/exposure rehydrated | `50_PERSISTENCE/PS1_SUMMARY.txt` |
| RG1 | Log review for exceptions/contract violations | PASS | no UTD runtime exceptions; benign startup datafixer warnings | `60_REGRESSION/RG1_log_review.txt` |

## Operational incidents (not mod defects)

| Incident | Impact | Mitigation |
|---|---|---|
| Client OOM-killed twice under 7.8 GB host memory | interrupted R2 pass 3 and C1 setup | closed memory-heavy app; render distance 4, heap 1800 MB, relaunched |
| Launcher script used `Main` instead of Fabric `KnotClient` | relaunched client had no mods/Baritone | fixed constructor; 58 mods verified |
| Player switched to survival at y=120 for an aerial shot | fall death, lost starting axe | documented; tools re-granted, no world rollback |
| `waypoints()` double-negated step on westbound passes | R2 crashed after pass 1 | fixed; resumed with pass offsets |
| Route at z≈-320 straddles chunk boundary cz=-20/-21 | exposure split across two chunk rows | checkpoints now record both rows; 4×4 cell wear unaffected |
