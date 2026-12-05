# HEADLESS EXPERIMENT PROTOCOL

Campaign: UTD substrate architecture correction, 2026-12-03.
Target: the production Java implementation (branch `defect-correction-baseline`,
post-implementation working tree; implementation on top of `a63713e` + preserved
in-flight A-1/succession owner changes).

## Governing constraints

- Minecraft is **never launched**. All experiments run as JUnit tests in the
  `src/test/java/com/utdmod/tension/experiments/` package against production
  classes (`SubstrateState.applyUnifiedFieldStep` with the extent-accrual
  overload, `FieldDerivative`, `ChunkTensionData` NBT, `SubstrateInterpretationEngine`,
  `VegetationEstablishment`).
- Deterministic, controlled disturbance sequences only (fixed seeds where
  stochastic arrival models are used — seed 4711).
- The Python simulator is used only for cross-language A/M parity; it never
  substitutes for Java verification (D-model limitation documented in
  `analysis/utd_independent_verification.py`).
- Every experiment writes machine-readable CSV under
  `analysis/SUBSTRATE_ARCHITECTURE_CORRECTION_2026-12/data/` (`phase2/`,
  `phase3/`, `phase7/`).

## Reproduction commands

```bash
# Phase 2 (pre-implementation measurement, unchanged code)
./gradlew test --tests "com.utdmod.tension.experiments.Phase2MemoryFormationExperiments"
./gradlew test --tests "com.utdmod.tension.experiments.Phase2IntermittentFormationExperiment"

# Phase 3 (depth decay sensitivity, extent distinguishability prototype)
./gradlew test --tests "com.utdmod.tension.experiments.Phase3DepthAndExtentExperiments"

# Phase 7 (independent verification of the corrected implementation)
./gradlew test --tests "com.utdmod.tension.experiments.Phase7FieldVerification"
./gradlew test --tests "com.utdmod.tension.experiments.Phase7PersistenceAndEcologyVerification"
./gradlew test --tests "com.utdmod.tension.experiments.Phase7BistabilitySweep"

# Full regression suite (Phase 7.7)
./gradlew test
```

## Units and conventions

- 1 integration step = 5 server ticks = 0.25 s game time.
- 1 in-game day = 20 min = 1,200 s = 4,800 steps = 24,000 world ticks.
- Stone mining impulse 0.042/block (production); rate escalation
  `1 + 0.12·recentRate` with the production 0.98/step decay.
- Walk (post-A-1) 0.003/tick; pre-A-1 Baritone-speed movement discarded
  (below the old 0.01 sq-displacement floor) — the campaign regime.

## Experiment register

| ID | Class / method | Phase | Question |
|----|----------------|-------|----------|
| EXP-2.1 | Phase2MemoryFormationExperiments.exp2_1 | pre | threshold scan, steady regimes |
| EXP-2.2 | .exp2_2 | pre | burst formation + relaxation |
| EXP-2.3 | .exp2_3 | pre | negative controls (no false formation) |
| EXP-2.4 | .exp2_4 | pre | decay under pinned D and activity |
| EXP-2.5 | Phase2IntermittentFormationExperiment | pre | campaign-realistic intermittent regime |
| EXP-3.1 | Phase3DepthAndExtentExperiments.exp3_1 | pre | D decay sensitivity |
| EXP-3.2 | .exp3_2 | pre | extent distinguishability (prototype E) |
| V-7.1.1 | Phase7FieldVerification.v7_1 | post | five-field boundedness/formation/decay + E |
| V-7.1.2 | .v7_1_longDurationZeroInputStability | post | 200-day zero-input stability |
| V-7.2 | .v7_2 | post | functional dynamical memory |
| V-7.3 | Phase7BistabilitySweep | post | bistability/hysteresis sweep |
| V-7.4 | .v7_4 | post | extent distinguishability on production E |
| V-7.5.1–4 | Phase7PersistenceAndEcologyVerification.v7_5_* | post | NBT round-trip, migration, world-time TTL, guards |
| V-7.6 | .v7_6 | post | ecological authorization matrix |
| V-7.7 | full `./gradlew test` | post | cross-system regression |

## Classification rules (Phase 8)

PASS / FAIL / INCONCLUSIVE / NOT EXERCISED / BLOCKED per experiment, judged
against the acceptance criteria stated with each experiment. A missing
measurement is never treated as zero; a compile is never treated as dynamical
correctness; a blocked experiment is never a pass.
