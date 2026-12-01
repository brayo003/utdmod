# Evidence Index
## Phase 2.2 — All deliverables

Base path: `validation/UTD_MOB_ENHANCEMENT_PHASE_2_2/`

| # | File | Description | Status |
|---|---|---|---|
| 1 | PHASE_2_2_EXECUTIVE_REPORT.md | Executive summary | PENDING (written last) |
| 2 | NOX_ARTIFACT_IDENTITY.md | Nox 2.7.1+1.20.4 identity and SHA-256 | PASS |
| 3 | NOX_IMPLEMENTATION_AUDIT.md | Nox mixin list, config keys, feature map | PASS |
| 4 | MAT_ARTIFACT_IDENTITY.md | MAT 1.6.4 identity and SHA-256 | PASS |
| 5 | MAT_VS_NOX_COMPARISON.md | Criterion-by-criterion comparison | PASS |
| 6 | CANDIDATE_SELECTION_DECISION.md | MAT selected; Nox retained for L2d/L2e | PASS |
| 7 | TEST_INSTANCE_IDENTITY.md | Test instance: Loader 0.18.1, MC 1.20.4 | PASS |
| 8 | UTD_TEST_BUILD_REPORT.md | Build: SUCCESSFUL; test JAR SHA-256 recorded | PASS |
| 9 | INSTRUMENTATION_IMPLEMENTATION_REPORT.md | Diagnostic command implementation and coverage | PASS |
| 10 | TEST_PROFILE_CONFIGURATIONS.md | L0/L1/L2 profile descriptions | PASS |
| 11 | PROVISIONING_AND_INTEGRITY_REPORT.md | Artifact hashes, instance integrity | PASS |
| 12 | L0_L1_L2_EXECUTION_READINESS.md | Campaign readiness; acceptance criteria | PASS |
| 13 | EVIDENCE_INDEX.md | This file | PASS |
| 14 | EVIDENCE_MANIFEST.sha256 | SHA-256 of all deliverables | PENDING |

### Config files
| File | Description |
|---|---|
| configs/L0_utd_baseline.properties | L0 UTD-only config |
| configs/L1_mat_restricted.txt | L1 MAT with all UTD-conflicting features disabled |
| configs/L2a_hostile_ai.txt | L2a hostile AI profile |
| configs/L2b_targeting_detection.txt | L2b targeting/detection profile |
| configs/L2c_movement_control.txt | L2c movement control measurement profile |
| configs/L2d_passive_animals.txt | L2d passive animal profile |
| configs/L2e_villagers_RESERVED.txt | L2e villager profile (reserved) |

### Artifact files
| File | SHA-256 | Evidence type |
|---|---|---|
| assets/nox-2.7.1+1.20.4.jar | 3087d43d… | Direct artifact evidence |
| assets/mob-ai-tweaks-1.6.4-1.20.4.jar | 683668a5… | Direct artifact evidence |
| isolated_build/build/libs/utdmod-1.4.0-road-ecology-mobtest.jar | 8c3102a8… | Build evidence |

### Source diff summary
| Change | Type | Authorized? |
|---|---|---|
| Added MobConditioningDiagnostics.java | New file | YES — Gate D |
| UTDMod.java +2 lines (register call) | Modification | YES — Gate D |
| utd-mod-config.properties mob_conditioning_enabled=true | Modification | YES — Gate C |
| utd-mod-config.properties modal_enabled=false annotation | Modification | YES — Gate C |
