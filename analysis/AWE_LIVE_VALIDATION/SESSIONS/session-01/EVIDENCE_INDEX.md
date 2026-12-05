# Session 01 — Evidence index

Session date: 2026-12-04
World: `world_s3b_fresh` (seed `1393577848007321342`)
Build: `utdmod-1.4.0-road-ecology.jar`,
SHA-256 `60873519aa1c04c5c63f4baf2dc82c82f1728cb45d4df59ea6235bdeeb80946e`
Repo: `defect-correction-baseline`, HEAD `a63713efcdd286e643ed9a331043da7b9556f75f`

This index keeps **interpretation** documents separate from **raw** evidence.
All hashes are in `SHA256SUMS` (this directory) and can be checked with
`sha256sum -c SHA256SUMS`.

## A. Interpretation documents

| file | role |
|---|---|
| `S3B_SESSION01.md` | S3-B live run: census, harness failure, fallback, criterion matrix |
| `S3F_WEATHER_ATTRIBUTION.md` | S3-F source trace, vanilla control, UTD isolation, 3 re-assertions, limitations |
| `FINAL_REPORT.md` | Run-1 final report (this session); historical top-level report preserved |

## B. Raw / measurement artefacts

### B.1 Surface censuses (JSON; produced by `s3b/scan_chunk.py`)

| file | chunk | gametime | note |
|---|---|---:|---|
| `s3b/census_T0_treatment.json` | `-33,-15` | 74971 | pre-disturbance |
| `s3b/census_post_treatment.json` | `-33,-15` | 92081 | post-disturbance |
| `s3b/census_post_mined32.json` | `-32,-15` | 93062 | mined, post only |
| `s3b/census_control_valid.json` | `-35,-15` | 93837 | valid control, post only |
| `s3b/census_T0_control.json` | `-33,-18` | 76096 | rejected (aquatic) |
| `s3b/census_post_control.json` | `-33,-18` | 87953 | rejected (aquatic) |
| `s3b/scan_chunk.py` | — | — | census classifier (reproducible) |

### B.2 Region / substrate state (RCON snapshots)

| file | contents |
|---|---|
| `s3b/pre_state.json` | field/chunk/region before mining |
| `s3b/post_mining_state.json` | region + per-chunk state after burst 1 |
| `s3b/final_state.json` | end-of-session region + ecology + gamerules |
| `s3b/mining_monitor_1.json` | 12 samples: trees/mined/field/eco |
| `s3b/burst2_monitor.json` | 88 samples: stage/degradation |

### B.3 Harness

| file | contents |
|---|---|
| `s3b/harness_start.txt` | acceptance line (`operator=client-linked baritone operator`) |
| `s3b/harness_status_polls.json` | status polling |
| `s3b/utd-1-mining_report.md` | final report: FAILED, 0 blocks |
| `s3b/utd-1-mining_record.json` | full record (`complete=false;verified=false`) |

### B.4 Weather probes

| file | contents |
|---|---|
| `s3b/weather_clear200_probe.json` | vanilla cycle transition (clearWeatherTime→0) |
| `s3b/weather_doWeatherCycle_false_probe.json` | UTD-only rain held, 12 samples |
| `s3b/weather_3_cycles.json` | 3 forced-clear onset re-assertions |

### B.5 Screenshots

| file | contents |
|---|---|
| `screenshots/prep_plains.png` | player prepared on plains |
| `screenshots/s3b_focus.png` | treatment/mining area |
| `screenshots/s3b_mining_after_start.png` | harness start, no movement |
| `screenshots/weather_rain_active.png` | rain during forced-clear cycle |
| `screenshots/weather_rain_open.png` | visible rain, open plains, `doWeatherCycle=false` |

### B.6 Session metadata

| file | contents |
|---|---|
| `player_prep.json` | exact prep commands and effects |
| `client_launch.log` | client mod list / connection |
| `chat.sh` | chat-drive helper used for Baritone |

## C. External raw references (NOT copied; outside this directory)

These live under `analysis/AWE_LIVE_VALIDATION/runtime/` and are large or
live-growing. They are referenced, not duplicated.

| path | contents | status |
|---|---|---|
| `runtime/server/logs/utd_experiments/2026-12-04T08-12-43/experiment.jsonl` | `interpretation_snapshot` + `weather_regional` decisions + actuator logs | **grows while server runs**; not frozen |
| `runtime/server/logs/utd_harness/utd-1-mining/report.md` | harness report (copy in B.3) | copied |
| `runtime/server/logs/utd_harness/utd-1-mining/record.json` | harness record (copy in B.3) | copied |
| `runtime/server/world_s3b_fresh/level.dat` | world weather/state at save | mutable |
| `runtime/server/logs/latest.log` | FIELD/REGION stream | grows |

Snapshot facts for `experiment.jsonl` at the time this index was written are in
`RAW_REFERENCES.txt`. Because the server remains running, its hash is a snapshot,
not a permanent binding.
