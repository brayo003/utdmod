# PHASE 9.1 — EVIDENCE INDEX

**Verdict: CONDITIONAL** · Source commit `6a997755b235f5bd84590bc8d583b8cd8560973e` ·
Candidate JAR `build/libs/utdmod-1.3.1-phase9.1.jar` SHA-256
`9fdde33e26747b4452ee6b7ff7d1fd29939e069de322db26dfc6e04f0089148d`.

## Reports (this directory)

| Document | Contents |
|---|---|
| `PHASE9_1_EXECUTION_SUMMARY.md` | Verdict, provenance, what changed, what was demonstrated, test/perf summary, why CONDITIONAL |
| `PHASE9_1_GAP_CLOSURE_MATRIX.md` | G-01 … G-25 status matrix + counts |
| `PHASE9_1_IMPLEMENTATION_CHANGES.md` | Source-level change list (implementation presence vs acceptance) |
| `PHASE9_1_TEST_RESULTS.md` | 725 tests / 104 classes; Phase 1–3 gates; resource validation |
| `PHASE9_1_LIVE_VALIDATION.md` | G-02, G-03, G-04, G-13, G-14 live experiments |
| `PHASE9_1_PERFORMANCE_REPORT.md` | G-08, G-09, G-10, G-12, G-23 distributions |
| `PHASE9_1_PERSISTENCE_AND_RECOVERY.md` | G-02, G-03, G-15, G-16, G-24, G-25 |
| `PHASE9_1_INTEGRATION_REPORT.md` | G-01, G-17, G-22 |
| `PHASE9_1_DOCUMENTATION_REVIEW.md` | G-07, G-18, G-20, G-21, G-24 |
| `PHASE9_1_REMAINING_GAPS.md` | Per-gap what/why/type/how-to-close |
| `SUMMARY.json` | Machine-readable verdict + counts |
| `ARTIFACT_MANIFEST.json` | Artifact + raw-log hashes, verdict |

## Raw evidence — `raw_logs/`

| File | Experiment | Gap(s) |
|---|---|---|
| `persist_transcript.log` / `persist_g02_g25.json` | Clean stop/restart persistence | G-02, G-25 |
| `g03_lifecycle_transcript.log` / `g03_lifecycle_series.json` | Runtime split/merge | G-03 |
| `battery_movement.log` / `battery_movement_dat_hashes.json` | Movement corridors + natural terrain | G-04, G-14 |
| `g13_gait_transcript.log` / `g13_gait.json` / `g13_gait_chunkquery.json` | Walk vs sprint gait | G-13 |
| `battery_perf.log` | MSPT + invocation distributions | G-08, G-09 |
| `g10_crop_probe.json` / `g10_crop_probe.log` | Crop-regeneration probe | G-10 |
| `soak_samples.json` / `soak_gc.json` / `soak_transcript.log` | 420 s memory/GC soak | G-12, G-23 |
| `battery_crash.log` / `battery_crash_dat_hashes.json` | SIGKILL during save | G-16 |
| `battery_dimensions.log` / `battery_dimensions_dat_hashes.json` | Dimension persistence | G-25 |
| `battery_regions.log` / `battery_regions_dat_hashes.json` | Region persistence battery | G-02 |
| `battery_smoke.log` / `battery_smoke_dat_hashes.json` | Server smoke | — |
| `gradle_test_build_gates.log` | Test suite + Phase 1–3 gates | all automated |

## Derived — `timing/`

| File | Contents |
|---|---|
| `PERF_DISTRIBUTIONS.json` | Extracted MSPT + invocation + soak distributions (exact measured values) |

## Hashes — `hashes/`

| File | Contents |
|---|---|
| `EVIDENCE_SHA256.txt` | SHA-256 of candidate/baseline artifacts and every raw log |

## Screenshots — `screenshots/`

| File | Contents |
|---|---|
| `NOTE.md` | Documents that **no** screenshots exist (no graphical client launched) and why |

## Experiment → required metadata map

Every experiment identifies experiment ID, date/time, source commit, source-tree state, JAR hash,
MC/Fabric versions, Java version, world identifier, configuration, result and evidence location in
the header of the corresponding report and/or in the raw log filenames above.
