# Evidence Index — UTD General Mobs Phase 1

**Task:** UTD GENERAL MOBS — PHASE 1 IMPLEMENTATION AND AUTOMATED VERIFICATION.
**Type:** implementation + pre-game automated verification. **No Minecraft client/server launched; no live gameplay validation.**
**Output directory:** `/home/lenovo/Git/new_world/validation/UTD_MOB_IMPLEMENTATION_PHASE_1/`
**Date (UTC):** 2026-11-17T21:53:49Z
**Baseline:** branch `main`, HEAD `6a997755b235f5bd84590bc8d583b8cd8560973e`; staged 10 / unstaged 180 / untracked 3077 (all preserved).

---

## 1. Evidence classes

**[SRC]** verified in source · **[TEST]** executed automated test · **[INFER]** architectural inference · **[RUNTIME-UNVERIFIED]** unproven runtime assumption. Every report uses these tags.

---

## 2. Deliverables (Section 13)

| # | File | Contents |
|---|---|---|
| 1 | `IMPLEMENTATION_REPORT.md` | what was implemented, species, APIs, gate summary |
| 2 | `ARCHITECTURE_CHANGE_REPORT.md` | baseline, audit-vs-source discrepancies, before/after, pinned-file integrity |
| 3 | `MOB_CONDITIONING_PROFILE_SPEC.md` | exact input semantics + output modifiers + caps + UUIDs |
| 4 | `HYSTERESIS_AND_RECOVERY_REPORT.md` | bands, thresholds, oscillation, recovery, lifecycle |
| 5 | `SPECIES_INTEGRATION_REPORT.md` | per-species mapping and permitted changes |
| 6 | `VANILLA_AI_COMPATIBILITY_REPORT.md` | nav policy, no target injection, disabled=vanilla |
| 7 | `PERFORMANCE_REPORT.md` | structural budget, instrumentation, unmeasured cost |
| 8 | `AUTOMATED_TEST_REPORT.md` | exact commands, exit codes, counts, failures, skips |
| 9 | `REGISTRATION_AND_EXECUTION_AUDIT.md` | exists/compiles/registered/called/executes |
| 10 | `EXPERIMENT_LEDGER.md` | chronological action log |
| 11 | `KNOWN_LIMITATIONS.md` | explicit limitations + overall verdict |
| 12 | `EVIDENCE_INDEX.md` | this file |
| 13 | `EVIDENCE_MANIFEST.sha256` | SHA-256 of every file in this directory except itself |

---

## 3. Source files created (12)

**Production (6)** — `src/main/java/com/utdmod/mob/`:
`ConditioningBand.java`, `SpeciesConditioning.java`, `MobConditioningEngine.java`, `MobConditioningConfig.java`, `MobConditioningMetrics.java`, `MobConditioningService.java`.

**Tests (6)** — `src/test/java/com/utdmod/mob/`:
`ConditioningBandTest.java`, `MobConditioningEngineTest.java`, `SpeciesConditioningTest.java`, `MobConditioningConfigTest.java`, `MobConditioningMetricsTest.java`, `MobConditioningServiceTest.java`.

## 4. Source files modified (3)

`src/main/java/com/utdmod/UTDMod.java`, `src/main/java/com/utdmod/field/MobBehaviorActuator.java`, `src/main/resources/utd-mod-config.properties`.
Diffstat: 3 files changed, 63 insertions(+), 173 deletions(-). No deletions.

## 5. Pinned files verified unmodified

`config/UTDConfig.java`, `interpretation/SubstrateSemantics.java`, `core/TensionServerTick.java` — SHA-256 identical to `simulation_lab/reference/contract/source_hashes.txt`.

---

## 6. Commands executed (reproducible)

```
git rev-parse HEAD
cd validation/UTD_MOB_ARCHITECTURE_AUDIT && sha256sum -c EVIDENCE_MANIFEST.sha256      # 11 OK
./gradlew compileJava compileTestJava                                                  # exit 0
./gradlew test --tests "com.utdmod.mob.*"                                              # 55 tests, 0 fail
./gradlew test                                                                         # 976 tests, 0 fail / 0 err / 0 skip
./gradlew clean test build                                                             # BUILD SUCCESSFUL, exit 0
cd validation/UTD_ROAD_ECOLOGY_CLOSURE && sha256sum -c EVIDENCE_MANIFEST.sha256        # 125 OK
```

---

## 7. Key facts

| Fact | Value | Class |
|---|---|---|
| Full test suite | 127 files, 976 tests, 0 fail / 0 err / 0 skip | [TEST] |
| Mob package tests | 55 tests, 0 fail | [TEST] |
| Build | BUILD SUCCESSFUL, exit 0 | [TEST] |
| Build artifact | `build/libs/utdmod-1.4.0-road-ecology.jar` = `71557fdd…` | [SRC] |
| Audit manifest | 11 `/ OK` | [SRC] |
| Closure manifest | 125 `/ OK` (prior evidence untouched) | [SRC] |
| Approved species | Cow, Sheep, Pig, Zombie, Skeleton, Villager | [SRC] [TEST] |
| Independent switch | `mob_conditioning_enabled` (default false) | [SRC] [TEST] |
| Gap found & repaired | `registerLifecycle` was imported-not-called → wired | [SRC] |

---

## 8. Acceptance-gate verdicts

A **PASS** · B **PASS** · C **PASS** · D **PASS** · E **PASS (implementation)/NOT EXERCISED (runtime)** · F **PASS**.
**Overall: INCONCLUSIVE** (weakest critical gate = E).

---

## 9. Integrity

`EVIDENCE_MANIFEST.sha256` lists the SHA-256 of every file in this directory except the manifest itself. Verify:

```
cd /home/lenovo/Git/new_world/validation/UTD_MOB_IMPLEMENTATION_PHASE_1
sha256sum -c EVIDENCE_MANIFEST.sha256
```

## 10. Non-fabrication statement

No API semantics, species mapping, threshold, performance number or compatibility claim is invented. Behavioral claims about a live world are marked **[RUNTIME-UNVERIFIED]** and were not executed. The pre-existing audit and closure evidence packages were neither regenerated nor replaced.
