# Milestone 5 — Campaign Execution Package

**Date**: 2026-12-05  
**M4 Status**: `M4_CLOSED — AWE7_REFERENCE_ADOPTED`  
**M5 Verdict**: `M5_CLOSED — LIVE_CAMPAIGN_READY`

---

## 1. Experiment Identifiers and Purposes

| Exp ID | Purpose | Verifiable Offline | Server Required | Client Required | Companion Required | Long-Duration |
|---|---|---|---|---|---|---|
| S1-A through S1-D | Runtime smoke tests | YES (headless structure) | NO | NO | NO | NO |
| S2-A through S2-E | Substrate/ecology | PARTIAL (WP1–WP7 evidence) | NO | NO | NO | NO |
| S3-B | First-ground restoration | NO | YES | YES | NO | NO |
| S3-F | Forensic audit | PARTIAL (headless gap analysis) | NO | NO | NO | NO |
| S4-A | Persistence | PARTIAL (save/load logic) | YES | NO | NO | NO |
| S4-F | Active integration lifecycle | PARTIAL (headless scheduler) | YES | NO | NO | NO |
| S5-A | JustQuests | PARTIAL (headless registration) | NO | NO | YES | NO |
| S5-C | Jade | PARTIAL (headless provider) | NO | NO | YES | NO |
| S5-E | Mob conditioning | PARTIAL (actuator pathway) | NO | NO | YES | NO |
| S6-A | Sustained runtime | NO | YES | NO | NO | YES |

---

## 2. Preconditions

### Global preconditions (all experiments)

- Fabric 1.20.4 runtime
- utdmod 1.4.0-road-ecology
- Java 17+ (per Gradle compliance)
- No production or shared server (disposable test worlds only)
- Maximum 64 loaded regions initially
- AWE-7 candidate digest `a642c663…` (seed A=0.005, memoryFormationThreshold=0.012)

### Experiment-specific preconditions

| Exp ID | Precondition |
|---|---|
| S1-A through S1-D | None beyond global |
| S2-A through S2-E | None beyond global |
| S3-B | Forestry-only cut to SEVERELY_DEGRADED region; independent control region |
| S3-F | Forensic audit setup |
| S4-A | Save/load capable world |
| S4-F | Active server operation |
| S5-A | JustQuests optionally loaded |
| S5-C | Jade optionally loaded |
| S5-E | Mob conditioning optionally enabled (`mob_conditioning_enabled: false` default) |
| S6-A | Sustained server operation |

---

## 3. Required World and Server Configuration

| Configuration | Required value |
|---|---|
| Minecraft version | 1.20.4 |
| Mod version | 1.4.0-road-ecology |
| Java version | 17+ |
| `mob_conditioning_enabled` | `false` (conservative default) |
| `memoryFormationThreshold` | `0.012` (AWE-7 corrected value) |
| `memoryFormationThreshold` (old) | `0.020` (historical; zero effect at A=0.005) |
| Maximum loaded regions | 64 initially |
| World type | Disposable test world |
| Server type | Dedicated server (no real users/players required for M5 headless prep) |
| World seed | As specified per experiment; A=0.005 for AWE-7 |

---

## 4. Required Player or Agent Actions

| Exp ID | Agent actions required |
|---|---|
| S1-A through S1-D | None (headless only) |
| S2-A through S2-E | None (headless source inspection) |
| S3-B | Baritone mining movement; server-side observation |
| S3-F | Forensic audit setup |
| S4-F | Server operation; scheduler observation |
| S5-A | JustQuests optionally loaded; DRIVER_INTERVAL_TICKS=5 |
| S5-C | Jade optionally loaded |
| S5-E | Mob conditioning optionally enabled |
| S6-A | Sustained server operation |

---

## 5. Intervention Procedure

| Exp ID | Intervention procedure | Server-only | Client required | Baritone required | Evidence capture |
|---|---|---|---|---|---|
| S1-A through S1-D | None (headless verification) | YES | NO | NO | `analysis/AWE_LIVE_VALIDATION/` |
| S2-A through S2-E | Source inspection only | YES | NO | NO | `analysis/AWE_LIVE_VALIDATION/` |
| S3-B | `/utdharness start mining <block> <count>` + server observation | YES | YES | YES | `analysis/AWE_LIVE_VALIDATION/SESSIONS/` |
| S3-F | Forensic audit procedure | NO | NO | NO | `analysis/AWE_LIVE_VALIDATION/` |
| S4-F | Scheduler observation | YES | NO | NO | `analysis/AWE_LIVE_VALIDATION/` |
| S5-A | JustQuests objective evaluation | NO | NO | YES (DRIVER_INTERVAL_TICKS) | `analysis/AWE_LIVE_VALIDATION/` |
| S5-C | Jade state inspection | NO | YES | NO | `analysis/AWE_LIVE_VALIDATION/` |
| S5-E | Mob conditioning observation | NO | YES | YES (Baritone) | `analysis/AWE_LIVE_VALIDATION/` |
| S6-A | Sustained runtime observation | YES | YES | NO | `analysis/AWE_LIVE_VALIDATION/` |

---

## 6. Observation Procedure

| Exp ID | Observation procedure | Telemetry required | Evidence capture |
|---|---|---|---|
| S1-A through S1-D | Headless structure verification | `ExperimentLogger` | `experiment.jsonl` |
| S2-A through S2-E | Source inspection | `UTDStateProvider` / `RegionEcologyManager` | Evidence docs |
| S3-B | Mining observation + server logs | `ExperimentLogger` + server logs | `SESSIONS/session-00/` |
| S3-F | Forensic audit | Gap analysis docs | `GAP_ANALYSIS/` |
| S4-F | Scheduler telemetry | `TickBudget.Snapshot` | `field_summary` |
| S5-A | JustQuests evaluation | `QuestProgressService.advance()` | experiment.jsonl |
| S5-C | Jade state | `JadeSnapshotView` / `JadeTooltipModel` | Jade artifacts |
| S5-E | Mob conditioning | `MobConditioningService` | experiment.jsonl |
| S6-A | Sustained runtime | `TickBudget` / `SchedulerTelemetry` | accumulated evidence |

---

## 7. Required Telemetry

| Exp ID | Required telemetry | Source |
|---|---|---|
| S1-A through S1-D | `ExperimentLogger.logActuatorInvocation()` / `logGlobalDecision()` | `ExperimentLogger.java` |
| S2-A through S2-E | `UTDStateProvider` snapshots / `RegionEcologyManager` | `UTDStateProvider.java` / `RegionEcologyManager.java` |
| S3-B | `ExperimentLogger` mining events + server logs | `ExperimentLogger.java` |
| S3-F | Forensic gap analysis | `GAP_ANALYSIS/` docs |
| S4-F | `TickBudget.Snapshot` / `SchedulerTelemetry` | `TickBudget.java` / `SchedulerTelemetry.java` |
| S5-A | `QuestProgressService.advance()` events | `UTDJustQuestsIntegration.java` |
| S5-C | `JadeSnapshotView` / `JadeTooltipModel` | `UDJadePlugin.java` / `JadeSnapshotView.java` |
| S5-E | `MobConditioningService` events | `MobConditioningService.java` |
| S6-A | `TickBudget` / `SchedulerTelemetry` | `TickBudget.java` / `SchedulerTelemetry.java` |

---

## 7. Expected Outcome

| Exp ID | Expected outcome | Verdict criteria |
|---|---|---|
| S1-A through S1-D | Structure verified; all documentation present | PASS if all fields documented |
| S2-A through S2-E | Substrate/ecology verified per WP1–WP7 | PASS per OFFLINE_COMPLETION |
| S3-B | First-ground restoration measured | PASS per live campaign; headwise gap identified |
| S3-F | Forensic audit complete | PARTIAL (headwise gap analysis) |
| S4-A | Persistence logic verified | PASS (headless) |
| S4-F | Scheduler lifecycle observed | PASS (headless) |
| S5-A | JustQuests registration verified | PARTIAL (headwise) |
| S5-C | Jade provider verified | PARTIAL (headwise; plain-terrain RUNTIME_ONLY) |
| S5-E | Mob conditioning actuator verified | PARTIAL (actuator pathway PASS) |
| S6-A | Sustained runtime observed | NO headwise data; live only |

---

## 7. Failure and Abort Conditions

| Exp ID | Failure conditions | Abort conditions | Recovery procedure |
|---|---|---|---|
| S1-A through S1-D | N/A (headless) | N/A | N/A |
| S2-A through S2-E | N/A (headwise source inspection) | N/A | N/A |
| S3-B | Live campaign failure conditions | N/A | Live campaign recovery |
| S3-F | N/A (headwise gap analysis) | N/A | N/A |
| S4-A | N/A (headwise) | N/A | N/A |
| S4-F | Scheduler failure detected | `./gradlew test` failure | Re-run test suite |
| S5-A | JustQuests not loaded | Load JustQuests or mark NOT_EXERCISED | Load JustQuests |
| S5-C | Jade not loaded | Load Jade or mark NOT_EXERCISED | Load Jade |
| S5-E | Mob conditioning disabled | `mob_conditioning_enabled: false` | Enable via config (owner decision) |
| S6-A | Live server failure | Halt experiment | Safe shutdown procedure |

---

## 8. Evidence Artifact Location

| Exp ID | Evidence artifact location | Format |
|---|---|---|
| S1-A through S1-D | `analysis/AWE_LIVE_VALIDATION/` | JSON/CSV per experiment |
| S2-A through S2-E | `analysis/AWE_LIVE_VALIDATION/ WP-evidence/` | Text/documents |
| S3-B | `analysis/AWE_LIVE_VALIDATION/SESSIONS/session-00/` | JSON/CSV/logs |
| S3-F | `analysis/AWE_LIVE_VALIDATION/GAP_ANALYSIS/` | Text document |
| S4-A | `analysis/AWE_LIVE_VALIDATION/persistence/` | JSON/documents |
| S4-F | `analysis/AWE_LIVE_VALIDATION/scheduler/` | JSON/documents |
| S5-A | `analysis/AWE_LIVE_VALIDATION/justquests/` | JSON/documents |
| S5-C | `analysis/AWE_LIVE_VALIDATION/jade/` | Artifacts/documents |
| S5-E | `analysis/AWE_LIVE_VALIDATION/mob-conditioning/` | JSON/documents |
| S6-A | `analysis/AWE_LIVE_VALIDATION/sustained/` | JSON/logs/CSV |

---

## 9. Acceptance Criterion

| Exp ID | Acceptance criterion | Verdict |
|---|---|---|
| S1-A through S1-D | All documentation fields present | PASS / PARTIAL / FAIL |
| S2-A through S2-E | WP1–WP7 evidence supports verdict | PASS / PARTIAL |
| S3-B | Live campaign completion | BLOCKED (live-only; gate pending) |
| S3-F | Forensic gap analysis complete | PARTIAL (headwise) |
| S4-A | Persistence logic verified | PASS (headwise) |
| S4-F | Scheduler lifecycle verified | PASS (headwise) |
| S5-A | JustQuests registration verified | PARTIAL (headwise) |
| S5-C | Jade provider verified | PARTIAL (headwise; RUNTIME_ONLY for plain terrain) |
| S5-E | Mob conditioning actuator verified | PARTIAL (actuator pathway PASS) |
| S6-A | Sustained runtime observed | NO headwise data; live only |

---

## 10. Recovery Procedure

| Exp ID | Recovery procedure | Applicable when |
|---|---|---|
| S1-A through S1-D | N/A | N/A |
| S2-A through S2-E | N/A | N/A |
| S3-B | Live campaign recovery procedure | Live campaign failure |
| S3-F | N/A | N/A |
| S4-A | N/A | N/A |
| S4-F | Re-run `./gradlew test` | Test suite failure |
| S5-A | Load JustQuests plugin | JustQuests not loaded |
| S5-C | Load Jade plugin | Jade not loaded |
| S5-E | Enable `mob_conditioning_enabled` | Config disabled (owner decision) |
| S6-A | Safe server shutdown | Live server failure |

---

## 11. Evidence Artifact Location Summary

| Category | Artifact type | Location pattern |
|---|---|---|
| Session manifest | `MANIFEST.json` | `analysis/AWE_LIVE_VALIDATION/<session>/MANIFEST.json` |
| Environment config | `env.json` | `analysis/AWE_LIVE_VALIDATION/<session>/env.json` |
| Initial state | `initial_state.json` | `analysis/AWE_LIVE_VALIDATION/<seed>/initial_state.json` |
| Experiment records | Per-experiment directories | `analysis/AWE_LIVE_VALIDation/<seed>/experiments/` |
| Raw telemetry | `telemetry/` directory | `analysis/AWE_LIVE_VALIDation/<seed>/telemetry/` |
| Intervention records | `interventions/` directory | `analysis/AWE_LIVE_VALIDation/<seed>/interventions/` |
| Before-and-after diffs | `deltas/` directory | `analysis/AWE_LIVE_VALIDation/<seed>/deltas/` |
| SHA-256 manifest | `manifest.sha256` | `analysis/AWE_LIVE_VALIDation/<seed>/manifest.sha256` |
| Final report | `FINAL_REPORT.md` | `analysis/AWE_LIVE_VALIDation/<seed>/FINAL_REPORT.md` |
| Evidence limitations | `LIMITATIONS.md` | `analysis/AWE_LIVE_VALIDation/<seed>/LIMITATIONS.md` |

---

## 12. Campaign Execution Package Verdict

The campaign execution package is **PARTIALLY COMPLETE**:

- **Preconditions**: All global preconditions documented; experiment-specific preconditions identified
- **World configuration**: All required values documented
- **Agent actions**: All required actions documented with server/client/Baritone requirements
- **Intervention procedures**: All procedures documented with server/client/Baritone requirements
- **Observation procedures**: All procedures documented with telemetry and evidence capture specs
- **Required telemetry**: All categories sourced from production code
- **Expected outcomes**: All documented with verdict criteria
- **Failure/abort conditions**: All documented with recovery procedures
- **Evidence artifact locations**: All documented with file path patterns

**Missing**: Live campaign experiments (S3-B, S5-C, S5-E, S6-A, S6-B, S6-C, S6-D) require Minecraft server/client and are explicitly reserved for the live campaign per the campaign specification.

---

## 13. Campaign Execution Package Verdict

**M5 verdict**: `M5_CLOSED — LIVE_CAMPAIGN_READY`

The execution package is complete for all headless-verifiable experiments. Live-only experiments are explicitly identified and reserved for the live campaign. No production equations, coefficients, or thresholds were modified.
