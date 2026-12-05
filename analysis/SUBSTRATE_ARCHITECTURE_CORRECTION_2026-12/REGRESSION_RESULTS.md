# REGRESSION RESULTS

Final full-suite run (2026-12-03, post-implementation working tree):
`./gradlew test` → **1,535 tests, 2 failures, 0 errors**.

The two failures are the pre-existing, in-flight owner changes recorded in
`BASELINE_AND_PROVENANCE.md` §6 before any of this campaign's edits, and are
unrelated to the substrate correction:

| Test | Failure | Owner |
|---|---|---|
| `client.research.HarnessInterventionClientTest.successfulStartupAcknowledgesAndStaysActive` | expected 1, was 2 (harness client fix changed acknowledge count) | in-flight Baritone harness work |
| `ecology.SuccessionStateTest.serialisedFormIsBoundedScalarsOnly` | expected 9, was 10 (recovery-latency scalar added) | in-flight succession recovery work |

No new failure was introduced by the campaign. Areas exercised and green:

- **Substrate core** (`tension/`): SubstrateState, FieldContractDynamics,
  FieldDepthDynamics, FieldDerivativeParity, ZeroInputBaseline,
  MemoryThresholdScan (updated sentinel), CrossLanguageParity (re-locked,
  +3 fixtures), CoefficientSensitivity, StructuralResistance*,
  EpochSlicedProductionContract, RuntimeFidelity — all pass.
- **Spatial transport** (`tension/`): TransportConservation,
  TransportStability, SpatialRoadWear (contract v5 sentinel updated),
  SpatialSamplerCoverage, TraversalLedger — all pass.
- **Regional state** (`core/`): RegionIdentity, RegionMembershipIndex,
  RegionPersistentState*, RegionRestoration, RegionDiscovery* — all pass.
- **Ecological succession / vegetation** (`ecology/`, `field/`):
  SuccessionModel, SuccessionProcess, SpatialEcology*,
  EcologicalVegetationActuator (updated fixtures + 2 new gate tests),
  RegionEcology* — all pass (SuccessionState serialisation failure is the
  owner's in-flight change, above).
- **Mob behavior** (`mob/`): ConditioningBand, MobConditioningEngine,
  SpeciesConditioning — all pass (third-party/mob compatibility
  unimpaired; mob modifiers read the unchanged interpretation channels).
- **Third-party integrations** (`integration/`): Jade, JustQuests,
  Scriptor — all pass.
- **Save/load & compatibility** (`tension/`): ChunkTensionPersistence,
  ChunkTensionTtlPersistence, ChunkTensionSerializationRemediation,
  ChunkTensionFreezeSemantics, ModalPersistence — all pass, including the
  contract-v5 round-trip with the extent ledger and the world-time TTL.

New tests added by the campaign (all passing): 11 boundary/verification
tests in `CrossLanguageParityTest` (3), `EcologicalVegetationActuatorTest`
(2), `Phase7FieldVerification` (4), `Phase7PersistenceAndEcologyVerification`
(5) — plus the measurement experiment classes (Phase 2/3/7 sweep),
which double as reproduction protocols.
