# Terrain System Integration — Evidence Index

**Project:** UTD — Minecraft Fabric 1.20.4
**Repository HEAD:** `6a997755b235f5bd84590bc8d583b8cd8560973e` (branch `main`)
**Candidate JAR:** `build/libs/utdmod-1.4.0-road-ecology.jar` — `1b5c695ebe678a3a47f06d97732cd055e9a3b7404d1175145174ac954846cd4e`

This directory holds **shared** integration evidence for the two coordinated workstreams. Each
subsystem keeps its own raw evidence in its own directory (spec PART IX B).

---

## 1. Primary documents

| Artefact | Path | Status |
|---|---|---|
| Consolidated integration report | `docs/UTD_TERRAIN_SYSTEM_INTEGRATION_REPORT.md` | COMPLETE |
| Road implementation report | `docs/ORGANIC_ROAD_IMPLEMENTATION_REPORT.md` | COMPLETE |
| Ecology implementation report | `docs/ECOLOGICAL_SUCCESSION_IMPLEMENTATION_REPORT.md` | COMPLETE |
| Machine-readable summary | `simulation_lab/reference/terrain_system_integration/SUMMARY.json` | COMPLETE (this directory) |

## 2. This directory

| Artefact | Path | Purpose |
|---|---|---|
| Consolidated summary | `SUMMARY.json` | machine-readable closure record (PART IX C) |
| Evidence index | `EVIDENCE_INDEX.md` | this file (PART IX D) |
| Phase 9.1 evidence correction | `PROVENANCE/PHASE9_1_EVIDENCE_CORRECTION.md` | records the disclosed `battery_smoke.*` overwrite |
| Pre-refresh contract manifest | `PROVENANCE/contract_source_hashes_before_refresh.txt` | pinned-contract state before refresh; SHA-256 `d8c696455799383d290c6b1ed93f7869a33267be7dde5d0180b3d3071a491b74` |

## 3. Road subsystem evidence

Directory: `simulation_lab/reference/organic_road_formation/` — see its own `EVIDENCE_INDEX.md`.

- Implementation report, spatial ledger report, wear-model doc, geometry validation,
  terrain-compatibility, decay/recovery, performance, persistence/migration,
  controlled-experiment, regression-test, remaining-gaps, `SUMMARY.json`.

## 4. Ecology subsystem evidence

Directory: `simulation_lab/reference/progressive_ecological_succession/` — see its own `EVIDENCE_INDEX.md`.

- Implementation report, architecture/progression docs, disturbance interpretation, spatial ecology,
  persistence/migration, performance, automated test results, controlled experiment results,
  remaining gaps, `SUMMARY.json`, `screenshots/NOTE.md`.

## 5. Test output and gate logs

| Item | Location / command | Observed |
|---|---|---|
| Full unit-test suite | `./gradlew test` → `build/test-results/test/*.xml` | 114 suites, 860 tests, 0 failures, 0 errors, 0 skipped |
| Reference self-test | `./gradlew verifyReference` | `passed=16 failed=0` |
| Phase 2 arithmetic | `./gradlew verifyPhase2Arithmetic` | `passed=14 failed=0` |
| Production parity | `./gradlew verifyProductionParity` | `entries=30`, `manifestSha256=390fdd18…`, `fixtures=28 status=PASS` |
| Phase 3 | `./gradlew verifyPhase3` | `failures=0` |
| Pinned contract | `simulation_lab/reference/contract/source_hashes.txt` | `390fdd1837803cc90509a4195114ffddbeba5b143ac7d6d70ecaa297643d31a1` |

## 6. Artifact hashes

| Artefact | SHA-256 |
|---|---|
| `build/libs/utdmod-1.4.0-road-ecology.jar` (candidate) | `1b5c695ebe678a3a47f06d97732cd055e9a3b7404d1175145174ac954846cd4e` |
| `build/libs/utdmod-1.4.0-road-ecology-sources.jar` | `0b98c60660bf0a5641c2260404391589d8c05a9d366fbbf48666458c56f0b279` |
| `build/libs/utdmod-1.3.jar` (Phase 9 baseline, untouched) | `afb539853c60a34df1ce1b0bdca074d9540f779d07749ee41993ac4edf31d57a` |
| `build/libs/utdmod-1.3.1-phase9.1.jar` (Phase 9.1 baseline, untouched) | `9fdde33e26747b4452ee6b7ff7d1fd29939e069de322db26dfc6e04f0089148d` |
| `simulation_lab/reference/contract/source_hashes.txt` (after refresh) | `390fdd1837803cc90509a4195114ffddbeba5b143ac7d6d70ecaa297643d31a1` |
| `PROVENANCE/contract_source_hashes_before_refresh.txt` | `d8c696455799383d290c6b1ed93f7869a33267be7dde5d0180b3d3071a491b74` |

## 7. Runtime / preliminary checks

- Bounded disposable Fabric server under `/tmp`; server log `Loading 43 mods: … - utdmod 1.4.0-road-ecology`;
  READY; command paths (`perf reset`, `perf`, `utdserver regions`, `utdheadless report`) responded.
- **Caveat:** that smoke run overwrote two Phase 9.1 raw-log files —
  see `PROVENANCE/PHASE9_1_EVIDENCE_CORRECTION.md`. Original contents are not recoverable.

## 8. Deferred

All final-gameplay validation is `NOT TESTED — FINAL GAMEPLAY DEFERRED` (spec PART VII). No
screenshots exist (`NOT PROVIDED`); fabrication is prohibited.

## 9. Earlier phase evidence (referenced, not copied)

- `simulation_lab/reference/phase9_release_hardening/`
- `simulation_lab/reference/phase9_1_release_closure/` (2 files disclosed as overwritten; rest intact)
- `simulation_lab/reference/phase8_live_validation/`
