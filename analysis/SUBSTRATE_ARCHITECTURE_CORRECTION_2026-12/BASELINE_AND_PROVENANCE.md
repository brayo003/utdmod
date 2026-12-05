# BASELINE AND PROVENANCE

Recorded: 2026-12-03
Campaign: UTD substrate architecture correction (Phases 0–9)
Status: Phase 0 complete. No production source modified by this campaign at the time of
this document. All numbers below were read from the working tree on this date.

---

## 1. Repository and working directory

- Repository: `/home/lenovo/Git/new_world` (local; GitHub remote is NOT assumed authoritative).
- Active working branch: `defect-correction-baseline`.
- HEAD commit at campaign start: `a63713e` ("Remove MARL_LEARNING from repository root").
- Campaign reference commit (historical live campaign): `6a997755b235f5bd84590bc8d583b8cd8560973e`
  (resolvable; abbreviated `6a997755`).
- No git worktrees besides the main checkout.
- No remote state was inspected; nothing was pushed, pulled, reset, cleaned or rebased.

## 2. Uncommitted changes present at campaign start (PRESERVED, not authored by this campaign)

`git status --short` shows modified:

| File | Content (from diff inspection) |
|---|---|
| `client/research/HarnessInterventionClient.java` | Baritone harness client fix |
| `core/TensionServerTick.java` | Amendment A-1: `MOVEMENT_IMPULSE_SCALE = 2.0` (walk 0.003, sprint 0.0044, swim 0.0040, elytra 0.0070) and `MOVEMENT_MIN_DISPLACEMENT_SQ = 0.0004` (0.4 m/s locomotion floor) |
| `ecology/RegionEcologyManager.java` | 1-line addition (succession recovery wiring) |
| `ecology/SuccessionModel.java` | +71 lines: recovery-latency branch |
| `ecology/SuccessionState.java` | +27 lines: new persisted scalar field (recovery latency clock) |
| `experiment/harness/ClientLinkedHarnessInterventionRunner.java` | 2-line harness fix |

Untracked (new, uncommitted): `analysis/AWE_LIVE_VALIDATION/AMENDMENT_A1_MOVEMENT_GAIN.md`,
`analysis/AWE_LIVE_VALIDATION/S3B_FORENSIC_AUDIT/`, `analysis/AWE_LIVE_VALIDATION/SESSIONS/session-00/*`,
`simulation_lab/mathSim/FOUNDATIONAL_DYNAMICAL_MEMORY_EXPERIMENT/`.

These are owner-authorized, documented in-repo (the amendment file and S3-B records
explicitly say "owner-authorized 2026-12-02"). They are treated as part of the active
implementation. They are not to be reverted or stashed.

## 3. Production implementation vs. auxiliaries

- **Production substrate (the code under correction):** `src/main/java/com/utdmod/tension/`
  — `FieldDerivative`, `SubstrateState`, `ParameterSet`, `ChunkTensionData`,
  `ChunkTensionManager`, `SubstrateTransport`, `SpatialStencil`, `FieldStepContext`,
  `TensionThresholds`, `RegionalBaseline`.
- **Interpretation layer:** `src/main/java/com/utdmod/interpretation/` —
  `SubstrateInterpretationEngine`, `DepthNormalization` (D→deepHistory, schema v1,
  `D_REFERENCE = 1.0`).
- **Ecological consumers:** `field/VegetationEstablishment` (pure policy),
  `field/EcologicalVegetationActuator`, `ecology/SuccessionModel`,
  `ecology/SuccessionState`, `ecology/RegionEcologyManager`.
- **Server tick / persistence:** `core/TensionServerTick` (integration every 5 ticks;
  `pruneInactive(45 min wall-clock)` at two call sites), `ChunkTensionData` NBT
  (`PersistentState`-derived).
- **Standalone Python simulators** (`simulation_lab/`) are NOT production. They are
  analysis aids only; the Java code is authoritative.
- **No separate "historical implementation" branch is active.** The campaign commit
  `6a997755` is an ancestor state on the same lineage; differences of interest are
  audited per-phase (e.g. the NBT load-time `touch()` behaviour, Phase 4).

## 4. Campaign evidence verified in-repo (Phase 2/3 input facts)

From `analysis/AWE_LIVE_VALIDATION/S3B_FORENSIC_AUDIT/TEMPORAL_PERSISTENCE_AUDIT/FINAL_ANSWERS.md`
(classified CONFIRMED there, and re-verified against current source by this campaign):

- Memory formation threshold: `ParameterSet.memoryFormationThreshold = 0.02`
  (source line: "lowered from 0.05: 0.5 bps stone now forms memory").
- Historical campaign max activation: **A ≈ 0.0194 < 0.02** → **M never formed**
  (M = 0 for all 266 chunks over 88 in-game days). Raw evidence:
  `analysis/AWE_LIVE_VALIDATION/SESSIONS/session-00/pre_fix/harness_pre_fix/utd-1-mining/record.json`
  (`"activation": 0.01942899975193316`).
- Mining impulse (stone) 0.042, diamond 0.11; unbounded rate multiplier
  `1 + 0.12·recentRate` (observed escalation 0.008 → 0.052).
- Memory decay: `memoryDecayRate = 2.0E-4/step`, activity-forgetting factor
  `2.0 + 3.0·(1 − A)`, shape factor `0.3 + 0.7·(1 − (M/Mmax)²)`, D-retention
  `1/(1 + 0.8·D)` → effective half-life 7–16 min game time, D-dependent.
- Depth decay: `v3FieldDepthDecay = 2.0E-5` + `depthSelfDamping = 1.0E-4` per step
  (the in-source comment "~5 min half-life" is wrong by ~10³; effective 90% recovery
  5,375 s ≈ 4.5 in-game days, tail to ≈ 0 by ~30 in-game days).
- **Inverted ordering (central defect):** M ≥ 0.0417 (ecological gate) expires at
  ~3.8 in-game days while D ≥ 0.10 survives ~5.5 days; ecological establishment is
  M-gated (`VegetationEstablishment.MIN_MEMORY = 0.04`, `MIN_DEEP_HISTORY = 0.10`),
  so recovery becomes structurally impossible once M expires. 1.9 M vegetation
  evaluations → **zero establishments** in the campaign.
- **Extent not encoded:** 20%/50%/90% excavation all saturate M ≈ 1.99/2.0; the
  system encodes rate (blocks per 5-tick step), not volume/extent.
- **Wall-clock TTL:** `pruneInactive(45·60·1000 ms)` uses `System.currentTimeMillis()`
  against persisted `lastAccessMs`; a restart after > 45 min downtime erases every
  unvisited chunk (guards: 4 h for T ≥ 0.35, 5–6 h contaminated). Campaign-era code
  (`6a997755`) reportedly refreshed `lastAccess` on NBT load; current code restores
  the stored timestamp instead (verified in source, lines ~1263+ `touch()` audit
  pending in Phase 4).
- Unloaded chunks are not integrated (state freezes) — decay does not run while
  unloaded.

## 5. Test infrastructure and headless facilities

- JUnit 5 suite: **187 test files, 1,514 tests** under `src/test/java/com/utdmod/`.
  Relevant suites: `tension/` (SubstrateStateTest, FieldContractDynamicsTest,
  FieldDepthDynamicsTest, MemoryThresholdScanTest, ChunkTensionPersistenceTest,
  ChunkTensionTtlPersistenceTest, FieldDerivativeParityTest, CrossLanguageParityTest,
  ZeroInputBaselineTest, CoefficientSensitivityTest), `field/` (EcologicalVegetationActuatorTest),
  `ecology/` (SuccessionModelTest, RegionEcology*Test), `replay/`, `interpretation/`.
- The substrate core (`SubstrateState`, `FieldDerivative`, `ParameterSet`) is
  world-free and directly drivable headlessly from JUnit. ChunkTensionData NBT
  round-trips are testable with in-memory NBT compounds (existing
  `ChunkTensionPersistenceTest` proves the pattern).
- `./gradlew test` runs the full suite without launching Minecraft.

## 6. Regression baseline (working tree as-is, 2026-12-03)

`./gradlew test` → **1,514 tests, 2 FAILED**, both attributable to the in-flight
owner changes above (NOT to the substrate core, and NOT pre-dating those changes in
this working tree):

1. `com.utdmod.client.research.HarnessInterventionClientTest.successfulStartupAcknowledgesAndStaysActive`
   — `expected: <1> but was: <2>` (harness client fix altered acknowledge count).
2. `com.utdmod.ecology.SuccessionStateTest.serialisedFormIsBoundedScalarsOnly`
   — `expected: <9> but was: <10>` (new recovery-latency scalar added by the
   in-flight succession change; its serialisation test not yet updated).

These are recorded, not concealed, and not fixed silently by this campaign. They
are the responsibility of the in-flight A-1/succession work. If Phase 6 touches
`SuccessionState` serialisation, the test must be updated as part of that change
with an explicit note.

## 7. Safety constraints affirmed

- No reset/clean/rebase/force-push; no branch switch; uncommitted changes preserved.
- No historical evidence overwritten; campaign records and `live`/session data untouched.
- All new deliverables go to this directory (`analysis/SUBSTRATE_ARCHITECTURE_CORRECTION_2026-12/`).
- Minecraft is never launched; verification is JUnit-headless against production Java classes.
- Production coefficients are changed only with documented current values, evidence,
  and measured replacement values (Phase 2/3 experiments).
