# PHASE 6 EVIDENCE INDEX

Every claim used in the Phase 6 issue register is mapped to a concrete artifact. Evidence classes
are not mixed: CLASS A means headless reference execution with production defaults and no override;
LIVE means historical Minecraft telemetry; SOURCE means direct production source inspection.

---

## 1. Phase 5 evidence

| ID | Artifact | Used for | Class |
|---|---|---|---|
| E5-01 | `phase5/PHASE_5_FINAL_REPORT.md` | Consolidated verdicts, maturity statement | SOURCE |
| E5-02 | `phase5/F01_TARGETED_INVESTIGATION.md` | S gate reachability, centre-only 3×3 depth collapse, burst control | CLASS A |
| E5-03 | `phase5/F04_TARGETED_INVESTIGATION.md` | 1×1 vs pre-registered 3×3 deviation, dynamic capacity, erosion half-life | CLASS A |
| E5-04 | `phase5/F05_TARGETED_INVESTIGATION.md` | Persisted-unloaded ring gap `4.764e-05`, boundary semantics | CLASS A |
| E5-05 | `phase5/F11_TARGETED_INVESTIGATION.md` | Stable equilibrium, finite-horizon slow drift | CLASS A |
| E5-06 | `phase5/F12_TARGETED_INVESTIGATION.md` | Single forced attractor; no demonstrated bistability | CLASS A |
| E5-07 | `phase5/F13_TARGETED_INVESTIGATION.md` | Recovery half-lives, depth/activation asymmetry | CLASS A |
| E5-08 | `phase5/F14_TARGETED_INVESTIGATION.md` | `v2ActivationDecay` inert; missing `FACTOR_READ_SITES.md` | CLASS A + SOURCE |
| E5-09 | `phase5/ARCHITECTURE_FIDELITY_AUDIT.md` | Fidelity matrix, partial subsystems | SOURCE |
| E5-10 | `phase5/PRODUCTION_ORACLE_AUDIT.md` | Oracle reset semantics and parity scope | SOURCE |
| E5-11 | `phase5/EXECUTION_ORCHESTRATION_AUDIT.md` | Snapshot/double-buffer ordering | SOURCE |
| E5-12 | `phase5/MEASUREMENT_PROVENANCE_AUDIT.md` | Provenance and telemetry gaps | SOURCE |
| E5-13 | `phase5/analysis/TARGETED_EXPERIMENT_DESIGNS.md` | Binding pre-registered F01/F04 criteria | SOURCE |
| E5-14 | `phase5/INDEPENDENT_VERIFICATION_REPORT.md` | Independent audit of Phase 5 claims | SOURCE |
| E5-15 | `phase5/verification/` | Harness transcripts, contract checks | CLASS A |

## 2. Live-runtime evidence

| ID | Artifact | Verified content | Class |
|---|---|---|---|
| EL-01 | `validation/UTD_DYNAMICAL_VALIDATION_01_EVIDENCE.zip` → `telemetry/perturbations.jsonl` | 8,995 perturbations: 7,936 MOVEMENT / 760 MINING / 299 FORESTRY | LIVE |
| EL-02 | same → `telemetry/crystallisation.jsonl` | 76 placement records, 186 blocks placed | LIVE |
| EL-03 | same → `telemetry/wear_succeeded.jsonl` | 19 successful path-wear records | LIVE |
| EL-04 | `validation/UTD_DYNAMICAL_VALIDATION_01/independent_audit/STRUCTURAL_RESISTANCE_RECONSTRUCTION.jsonl` | 29,720 records; max `S=0.5`; stability timer 0; max `D=0.015253`; max `A=0.272052` | LIVE |
| EL-05 | `validation/UTD_DYNAMICAL_VALIDATION_01/reconciliation/phase6_grass_wear_evaluations.jsonl` | 75,677 Phase 6 evaluations; 0 eligible; max CS `3.288e-07`; max road `0.001541`; intents WANDER/EXPLORE only | LIVE |
| EL-06 | `validation/UTD_DYNAMICAL_VALIDATION_01/reconciliation/corrected_region_timeline.jsonl` | 18 refresh samples; region count/IDs; one region splits/merges | LIVE |
| EL-07 | `validation/UTD_DYNAMICAL_VALIDATION_01/reconciliation/rest_chunk_21_27_snapshots.jsonl` | Rest decay series used by independent audit | LIVE |
| EL-08 | `UTD_DYNAMICAL_VALIDATION_01_FORENSIC_RECONCILIATION.md` | Corrected counts and region timeline interpretation | LIVE (analysis) |
| EL-09 | `validation/UTD_DYNAMICAL_VALIDATION_01/independent_audit/BISTABILITY_HYSTERESIS_ASSESSMENT.md` | Memory half-life ≈271.2 s; no demonstrated bistability | LIVE (analysis) |

**Attribution caveat:** the forensic reconciliation §5 notes that Phase 7 path mutations cannot be
uniquely attributed to forestry; mining + forestry + movement all contributed. Phase 6 does not
reclassify that evidence as a forestry-only effect.

## 3. Production source inspection

| ID | File / method | Read path established |
|---|---|---|
| ES-01 | `core/RegionManager.refresh` | `nextId=1` per refresh; IDs assigned in traversal order; `previousRegionsById` keyed by ephemeral ID; `nextIdentityId` absent before Phase 6 |
| ES-02 | `core/Region` constructor/getters | `id` is the only identity field before Phase 6 |
| ES-03 | `core/TensionServerTick.updatePlayerRegionEvents` | player enter/exit keyed by `region.getId()` |
| ES-04 | `ecology/RegionEcologyManager` | `stressByRegion`, `historyByRegion`, `previousStateByRegion`, `lowTensionTicksByRegion` keyed by `region.getId()` |
| ES-05 | `experiment/ExperimentLogger.logActuatorInvocation` | increments count/success/failure and timing |
| ES-06 | `experiment/ExperimentLogger.logActuatorDecision` | before Phase 6 also incremented count/success/failure and timing for the same invocation |
| ES-07 | `field/FieldActuatorRegistry.actuateAll` | calls `logActuatorInvocation` exactly once in `finally` |
| ES-08 | `experiment/ExperimentLogger.exportBuildInfo`, `exportManifest`, `initialize` | read `System.getProperty("git.commit.id"/"utd.version")`, never set by Gradle |
| ES-09 | `provenance/SessionProvenance.readManifest` | public manifest reader; embedded `utd_build_provenance.properties` contains `git.commit`/`utd.version` |
| ES-10 | `experiment/ExperimentLogger.exportCoverSheet` | `Regions formed` = current list size; `Peak activation` = end-of-run snapshot over active chunks |
| ES-11 | `tension/ParameterSet.applyConfigOverrides` | memory keys wrote only inert `v2MemoryGain`/`v2MemoryDecay`; live equation reads `memoryFormationGain`/`memoryDecayRate` |
| ES-12 | `tension/FieldDerivative.computeUnified` | Activation dissipation is a literal expression; no parameterized decay term |
| ES-13 | `tension/SubstrateState.applyUnifiedFieldStep` | state clamp is `v2ClampMax=4.0` after integration; depth growth factor uses dynamic capacity `depthMaximum + M/(1+M)` |
| ES-14 | `tension/ChunkTensionData.integrateAllSubstrateStates` | snapshot includes all persisted states; only scheduled positions are integrated |
| ES-15 | `tension/RegionalBaseline.mooreNeighborhoodTarget` | absent neighbours skipped, not zero-filled |
| ES-16 | `field/GrassWearActuator` | `CORRIDOR_STRENGTH_THRESHOLD=1e-6`; calibrated to walking `A≈0.033–0.043`; no read of world mutation success |
| ES-17 | `interpretation/SubstrateInterpretationEngine` | corridor/road tendencies derive from substrate; no path counter |

## 4. Phase 6 new evidence

| ID | Artifact | Content | Class |
|---|---|---|---|
| E6-01 | `phase6/runs/F04/P6_growth_long_3x3/` | corrected 3×3 growth arm | CLASS A |
| E6-02 | `phase6/runs/F04/P6_growth_continuous_3x3/` | corrected 3×3 continuous arm | CLASS A |
| E6-03 | `phase6/runs/F04/P6_saturation_strong_3x3/` | corrected 3×3 designated saturation arm | CLASS A |
| E6-04 | `phase6/runs/F04/P6_erosion_long_3x3/` | corrected 3×3 erosion arm | CLASS A |
| E6-05 | `phase6/runs/F04/P6_custom_0p042_3x3/` | single-variable magnitude companion | CLASS A |
| E6-06 | `phase6/runs/F01/P6_*` | realistic live-like input arms + mathematical reachability arm | CLASS A |
| E6-07 | `phase6/analysis/P6_F01_REACHABILITY_METRICS.csv` | per-arm maxima and timer/gate | CLASS A (derived) |
| E6-08 | `phase6/analysis/P6_F04_3x3_METRICS.csv` | per-arm depth maxima and bound | CLASS A (derived) |
| E6-09 | `phase6/analysis/P6_F04_EROSION_FIT.txt` | erosion half-life `1443.97 s`, `r²=1.0` | CLASS A (derived) |
| E6-10 | `phase6/runs/determinism/` | byte-identical repeat trajectories | CLASS A |
| E6-11 | `phase6/contracts/SOURCE_HASH_UPDATE.md` | explicit contract refresh record | SOURCE |
| E6-12 | `phase6/baseline/source_hashes_before_phase6.txt` | preserved old contract | SOURCE |

## 5. Claims explicitly **not** supported by this evidence set

- That S formation is reachable in ordinary live play. Live evidence shows it was not; CLASS A
  shows only that a synthetic all-cell sub-burst schedule can reach it.
- That path wear produces correct persistent world geometry from eligibility alone. No world
  mutation was executed in Phase 6.
- That forestry alone caused the Phase 7 path mutations. Live attribution is mixed.
- That bistability does not exist anywhere. Phase 5/6 show it was not demonstrated in the tested
  loop; absence of demonstration is not proof of absence.
- That region identity changes alter field dynamics. They do not; identity is orchestration metadata.
