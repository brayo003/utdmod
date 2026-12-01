# Experiment Ledger — UTD General Mobs Phase 1

Chronological record of actions taken this phase. **[SRC]** denotes verified source/terminal facts; **[TEST]** denotes executed test results. No live Minecraft session was run.

| # | Step | Command / action | Result |
|---|---|---|---|
| 1 | Record baseline (Section 12) | `git rev-parse HEAD`; staged/unstaged/untracked counts | branch `main`, HEAD `6a997755…`; staged 10, unstaged 180, untracked 3077 |
| 2 | Verify audit manifest | `sha256sum -c UTD_MOB_ARCHITECTURE_AUDIT/EVIDENCE_MANIFEST.sha256` | 11 `/ OK`, exit 0 |
| 3 | Read audit deliverables + verify findings in source | read 12 audit `.md`; grepped source | discrepancies D1–D8 recorded (`ARCHITECTURE_CHANGE_REPORT.md` §2) |
| 4 | Implement hysteresis primitive | create `ConditioningBand.java` | [SRC] |
| 5 | Implement species table | create `SpeciesConditioning.java` | [SRC] |
| 6 | Implement engine | create `MobConditioningEngine.java` | [SRC] |
| 7 | Implement config switch | create `MobConditioningConfig.java` | [SRC] |
| 8 | Implement metrics | create `MobConditioningMetrics.java` | [SRC] |
| 9 | Implement runtime driver | create `MobConditioningService.java` | [SRC] |
| 10 | Repair actuator | rewrite `MobBehaviorActuator.java` to thin adapter | [SRC] |
| 11 | Wire config | edit `UTDMod.loadConfig()` → `MobConditioningConfig.load(props)` | [SRC] |
| 12 | Add config entry | append `mob_conditioning_enabled=false` to `utd-mod-config.properties` | [SRC] |
| 13 | Write tests | create 6 `com.utdmod.mob` test classes | [SRC] |
| 14 | Fix compile errors | `applyHostile` missing `ServerWorld`; `shouldWriteNavigation` qualification | [SRC] |
| 15 | Fix a test assertion | `stressMagnitudes_neverExceedTheirCaps` corrected to exact values 0.13/8.0/0.50 | [TEST] |
| 16 | Compile | `./gradlew compileJava compileTestJava` | exit 0 |
| 17 | Mob-package tests | `./gradlew test --tests "com.utdmod.mob.*"` | exit 0; 55 tests, 0 fail |
| 18 | Full suite | `./gradlew test` | exit 0; 127 files, 976 tests, 0 fail / 0 err / 0 skip |
| 19 | Build | `./gradlew clean test build` | exit 0; BUILD SUCCESSFUL |
| 20 | Verify pinned files | `sha256sum` vs `source_hashes.txt` | `UTDConfig`, `SubstrateSemantics`, `TensionServerTick` byte-identical [SRC] |
| 21 | Verify prior closure untouched | `sha256sum -c UTD_ROAD_ECOLOGY_CLOSURE/EVIDENCE_MANIFEST.sha256` | 125 `/ OK`, exit 0 |
| 22 | **Discover gap**: `registerLifecycle` imported-not-called | grep `registerLifecycle` across `src` | only the declaration found → gap |
| 23 | Repair gap | add `MobConditioningService.registerLifecycle();` in `UTDMod.onInitialize()` | [SRC] |
| 24 | Re-verify | `./gradlew test` | exit 0; BUILD SUCCESSFUL |
| 25 | Record changed files | `git status --porcelain` scoped | 3 modified, 2 untracked dirs |
| 26 | Write deliverables | 13 files under `UTD_MOB_IMPLEMENTATION_PHASE_1/` | this package |

---

## Non-fabrication statement

Every count, exit code and hash in this ledger was produced by the commands shown and can be reproduced. No live gameplay, MSPT, Baritone, test-world or entity-behaviour experiment was performed. World-touching behaviour is labelled **[RUNTIME-UNVERIFIED]** throughout.

## Integrity

Verify the package with:
```
cd /home/lenovo/Git/new_world/validation/UTD_MOB_IMPLEMENTATION_PHASE_1
sha256sum -c EVIDENCE_MANIFEST.sha256
```
