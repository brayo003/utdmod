# REGRESSION RESULTS — AUTHORITATIVE TEST SUMMARY

Campaign: UTD Nonlinear Historical Extent Ledger (E)  
Date: 2026-12-04

---

## Authoritative test command and result

```bash
./gradlew test
```

**Result: 1544 tests completed, 2 failed, 0 errors.**

This is the single definitive count. The two failures are both pre-existing,
in-flight owner changes that predate this campaign and are unrelated to the E ledger.

---

## Pre-existing failures (not caused by this campaign)

| Test | Failure message | Root cause | Owner |
|---|---|---|---|
| `client.research.HarnessInterventionClientTest.successfulStartupAcknowledgesAndStaysActive` | `expected: <1> but was: <2>` | Baritone harness client change altered acknowledge count | In-flight Baritone work |
| `ecology.SuccessionStateTest.serialisedFormIsBoundedScalarsOnly` | `expected: <9> but was: <10>` | Recovery-latency scalar added by succession fix; test not yet updated | In-flight succession recovery work |

These failures existed before this campaign began. They are recorded in
`BASELINE_AND_PROVENANCE.md` §6.

---

## New tests added by this campaign

8 new experiment tests in `NonlinearExtentLedgerExperiments.java` — all passing:

| Test | What it verifies |
|---|---|
| `exp1_mathematicalAccumulationValidation` | Equation correctness, 8 mathematical properties |
| `exp2_smallMiningSessions` | Ordinary mining does not saturate E |
| `exp3_progressiveExcavation` | Full disturbance scale; ordering; authorization threshold |
| `exp4_accumulationHistoryIndependence` | Session structure has no effect on final E |
| `exp5_miningVsForestry` | Documented block-equivalent weights applied exactly |
| `exp6_permanence` | E survives time, NBT round-trip, v4 migration |
| `exp7_dInteraction` | E contributes to D; does not corrupt A/M/B/S |
| `exp8_regressionInvariants` | Monotonicity, boundedness, finiteness |

---

## Test count reconciliation (addresses scrutiny item C)

The discrepancy noted in prior reports arose because different runs were conducted
at different points in the campaign timeline, with different numbers of test files
compiled. The counts below establish the definitive sequence:

| When | Tests | Failures | Notes |
|---|---|---|---|
| Baseline (pre-campaign, unmodified tree) | 1536 | 2 (pre-existing) | Measured at campaign start |
| After implementation (K=10000, test fixes) | 1536 | 2 (pre-existing) | No new tests yet added |
| Final (after adding 8 new experiment tests) | **1544** | **2 (pre-existing)** | **Authoritative final count** |

The prior campaign's REGRESSION_RESULTS.md cited 1,535; then the FINAL_ENGINEERING_VERDICT.md
cited 1,533 non-pre-existing passing tests (1,535 − 2 pre-existing) and separately
"1,536 tests" and "21 new tests". Those figures reflect intermediate states during
that campaign's own additions. The figure "1,536" at that campaign's close was the
correct count before this campaign's 8 new tests were added.

**The two pre-existing failures are not counted as passing tests anywhere in this report.**

---

## Areas confirmed green

- **Substrate core**: CrossLanguageParity (extentK=10000 re-locked), ZeroInputBaseline,
  MemoryThresholdScan, FieldContractDynamics, FieldDepthDynamics, FieldDerivativeParity,
  CoefficientSensitivity, StructuralResistance, SubstrateState — all pass.
- **Spatial/transport**: TransportConservation, TransportStability, SpatialRoadWear,
  TraversalLedger, SpatialSamplerCoverage — all pass.
- **Persistence**: ChunkTensionPersistence, ChunkTensionTtlPersistence,
  ChunkTensionSerializationRemediation, ModalPersistence — all pass, including v5
  round-trip with the nonlinear E.
- **Ecological**: EcologicalVegetationActuator, SuccessionModel, SuccessionProcess,
  SpatialEcology, RegionEcology — all pass (SuccessionState serialisation failure is
  the pre-existing owner change, not an E-related failure).
- **Stage E acceptance gates**: StageEAcceptanceGateTest — all 5 tests pass.
- **Phase 7 experiments**: Phase7FieldVerification (assertions updated for K=10000),
  Phase7PersistenceAndEcologyVerification (5000-block history for authorization),
  Phase7BistabilitySweep — all pass.
- **Mob/third-party**: MobConditioningEngine, SpeciesConditioning, Jade, JustQuests,
  Scriptor — all pass.
- **New nonlinear E experiments**: NonlinearExtentLedgerExperiments — 8/8 pass.
