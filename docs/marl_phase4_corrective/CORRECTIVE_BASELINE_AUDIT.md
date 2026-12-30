# Corrective Baseline Audit

**Audit date:** 2026-12-30  
**Repository:** `/home/lenovo/Git/new_world`  
**Branch:** `defect-correction-baseline`  
**HEAD:** `541e884238c18cfcd396ae6df5f836440382a7b4`  
**Working tree at audit start:** pre-existing tracked modifications and untracked Phase 1/2/3/4 artifacts preserved; no commit, reset, merge, or deletion performed. The cumulative working-tree status is recorded in `simulation_lab/marl_phase4_corrective/results/baseline_working_tree_status.txt`.

## 1. Preserved Phase 4 baseline hashes verified before any change

| Artifact | SHA-256 |
|---|---|
| `docs/marl_phase4/PHASE4_IMPLEMENTATION_REPORT.md` | `9e5bc4343451ab3604a83e3702d2e1e9f5d58aa8ebfdcdcc1379592d6c5d7ab4` |
| `docs/marl_phase4/PHASE4_ARCHITECTURE.md` | `5b2c29852ac90e0c17bc4b67264489bea474ad8a1bb4fdf72d9b3aeddd3249d0` |
| `docs/marl_phase4/PHASE4_TASK_SPECIFICATIONS.md` | `9dea8cf2040733d392724b75f3e5dcdd7793db65c9abdb638b650749be3ea052` |
| `docs/marl_phase4/PHASE4_OBSERVATION_ACTION_CONTRACTS.md` | `c517fb84aedc96b5e98c0264b1e705e1e00bf9e86a5da86f34ecfdf0ed29122c` |
| `docs/marl_phase4/PHASE4_EXPERIMENT_PROTOCOL.md` | `9f494d6064010d9667fae441324349332aca841f4809952628f5c10c26ec5f35` |
| `docs/marl_phase4/PHASE4_TRAINING_REPORT.md` | `643db7073a0f4c281e453412c9beac5ab555b08d077f2f9fc6a2ceb79d87e02e` |
| `docs/marl_phase4/PHASE4_EVALUATION_REPORT.md` | `21183a61e67e3b4928d1aa4585db1cabe739c8ec8cf09c3d0d978deb36dc86d4` |
| `docs/marl_phase4/PHASE4_CAUSAL_ANALYSIS.md` | `e0adb6fcdd04ced34826233c6592d5375b6b4bedd973d5e3ee011a6344b07321` |
| `docs/marl_phase4/PHASE4_VALIDATION_REPORT.md` | `c39a94bff75854d25c843d37a83a700b6590f39499beabba64b12256aa80c7d4` |
| `docs/marl_phase4/PHASE4_DECISION_REPORT.md` | `bc32faf5151833ee1d3b776de3573b77d746d794d0a8448bee7c8fb27e97646b` |
| Frozen Phase 4 protocol | `38a1a8277b0fa165d0dbb5d96aa380c0b1b37434bbcbf44c4fdb7a635e417d08` |
| Frozen Phase 4 model manifest | `dfc535c6f8306e23bd97d3b0fa161e47f2b6582790f465e22978ec0129acf186` |
| Phase 4 analysis summary | `26f0ad8d823f1099f25c37473af06f603b5f97ea930235e3d520b9b36fdb3f01` |
| Phase 4 parity fixtures | `c4b6f009627d44ba0a94014245ebea32fc28271a915340b6015be21b30d7f05c` |
| Phase 4 normalization | `8a184cb294929903a66a71393bcdda7ffa889e85ab2096f2bfcc774d685bbe1b` |
| Phase 4 provenance | `76006e4bbe516326e06d47bd9cfffb6a6622e0a8a848abc9c342c30d3e32e586` |
| Phase 2 model / packaged copy | `cebe20a14325242481344796c37bc1852e7b26ae6b0d721d7a9e322b2f10d61e` |
| Phase 1 resource / packaged copy | `74fd9164d39583f51b0cd15d506c8898abb660c49d217c6ee1ab2158e659a65a` |
| Stage 5E NPZ | `0123eaf4dd9d0f62597ef48c448e398e695557e565cb73c3bd14888f9e6a7bdc` |

The original Phase 4 final decision was **`PARTIAL`**.

## 2. Exact Task D source audit

### 2.1 Files and methods

- `src/test/java/com/utdmod/marl/phase4/Phase4TaskEnvironment.java`
  - `resetTimeline()` case `"D"`: producer pulses at `sourceChunk()` for `PRODUCER_SUBSTEPS = 5`
    steps, then `advance(2)`.
  - `sourceChunk()`: `hiddenBit == 0 ? SITE_0(-1,0) : SITE_1(1,0)`.
  - `producerPulse(ChunkPos target)`: calls
    `contribute(wrongControl() ? oppositeSite(target) : target, ...)`, then integrates one step.
  - `step(int)` phase 0 (`A1`): action `1=RELAY_0` maps to `RELAY_SITE_0(10,0)`,
    action `2=RELAY_1` maps to `RELAY_SITE_1(12,0)`; if `wrongControl()`, relay position is
    flipped by `oppositeSite(relayPos)`; executes 4 contribution calls with `advance(1)` each,
    then `advance(2)`, then exposes phase 1 observation at `RELAY_DECIDER(11,0)`.
  - `activeChunkForObservation()`: phase 0 samples `HUB(0,0)`; phase 1 samples
    `RELAY_DECIDER(11,0)`.
  - `substrateForObservation()`/`currentObservation()`: compact production observation
    (SELF/W/E activation+memory) unless a control overrides the slice.
  - `step(int)` final phase and `stateInfo()`: rewards, collective reward, joint success and
    contribution telemetry.
- `src/test/java/com/utdmod/marl/phase4/Phase4SubstrateHarness.java`
  - `applyContribution(...)`: calls production
    `ZombieSubstrateContributionService.applyCounts(...)` -> `ChunkTensionData.addInstantaneousImpulse`.
  - `integrateStep(...)`: calls production
    `ChunkTensionData.integrateAllSubstrateStates(...)` and publication.
  - `sampleCompactSubstrate(...)`: calls production `MinecraftObservationAdapter.sample(...)`
    and extracts SELF/W/E activation+memory.
- `src/main/java/com/utdmod/tension/ChunkTensionData.java`
  - `integrateAllSubstrateStates`, `beginIntegrationEpoch`, `publishEpochSnapshot`,
    `addInstantaneousImpulse`.
- `src/main/java/com/utdmod/tension/SubstrateTransport.java`
  - `computeIncoming`, `computePairwiseNetFlux`, `accumulateEdgeFlux`,
    `applyLocalIncomingModifiers`.
- `src/main/java/com/utdmod/marl/MinecraftObservationAdapter.java` +
  `MinecraftObservationContract.java`: directional 5-block sampling `SELF,N,S,W,E`.
- `src/test/java/com/utdmod/marl/phase4/Phase4Contracts.java`: condition semantics and
  `EVALUATION_CONDITIONS`.

### 2.2 Exact variables changed by the defective Task D control

`wrongControl()` is true only for `C_WRONG`. It simultaneously changes:

1. **A0 source contribution location**: `producerPulse()` applies
   `oppositeSite(sourceChunk())`, so `SITE_0 <-> SITE_1`.
2. **A1 relay contribution location**: phase-0 step applies
   `oppositeSite(action-selected relay site)`, so `RELAY_SITE_0(10,0) <-> RELAY_SITE_1(12,0)`.

Everything else in the episode (hidden bit, seed, A1 observation at HUB, A1 policy/action space,
contribution count 4, configuration `perZombie=0.02,maxImpulse=0.32`, timing 5 producer steps +
2 advance, 4 relay steps + 2 advance, A2 position/observation, rewards, collective reward,
joint success) is unchanged. Therefore the original `C_WRONG` effect cannot attribute the
outcome to relay placement alone. The delayed control additionally delays only the producer
pulse and, after the A2 decision, contributes the source chunk rather than the relay chunk,
so it is not an isolated relay-delayed control either.

## 3. Exact Task E source audit

### 3.1 Files and methods

- `Phase4TaskEnvironment.resetTimeline()` case `"E"`:
  - `present = hiddenBit == 1`.
  - For `i in 0..4`: if `present && !delayedControl()`, call
    `contribute(wrongControl() ? new ChunkPos(2,0) : HUB, ...)`; then `advance(1)`.
- `sourceChunk()` for E: `HUB = (0,0)`.
- `receiverChunk()` for E: `new ChunkPos(distance, 0)`.
- `candidatesFor("E", ...)`: `x = -1 .. distance + 1` at `z=0`.
- `substrateForObservation()`: samples compact production substrate at receiver chunk.
- `C_WRONG` in `producerPulse`/E case: contribution site `(2,0)`.
- `Phase4Contracts.usesContribution(condition)`: false only for `C_ABLATION`.

### 3.2 Exact variables changed by the defective Task E control and geometry

`C_WRONG` for Task E changes only the contribution target from `(0,0)` to `(2,0)`; however
the target `(2,0)` is not spatially matched to `(0,0)` for receivers at `(d,0)`:

- d0 receiver `(0,0)`: source distance 0, sham distance 2.
- d1 receiver `(1,0)`: source distance 1, sham distance 1 (but opposite directional side).
- d2 receiver `(2,0)`: source distance 2, sham distance 0 (sham inside receiver chunk).
- d3 receiver `(3,0)`: source distance 3, sham distance 1 (sham much closer).

Thus the sham is more accessible than the intended source at d2/d3, confounded with the
intended "wrong-location" semantic manipulation. Original candidate lists also extend only to
`distance + 1`, so adding a sham site at `(2d,0)` without a symmetric candidate window would
change integration boundary conditions between conditions.

## 4. Java production spatial behaviour established from source

- `ParameterSet` defaults / `UTDConfig` defaults: `substrateFieldDepthRadius = 0.0`,
  `substrateTransportGain = 0.08`, `substrateMemoryInfluence = 2.0`,
  `substrateMemoryEffectK = 0.1`, `substrateFieldDepthEffectK = 0.1`,
  `substrateTransportDistanceDecay` (loaded default in `UTDConfig`).
- `SubstrateTransport.accumulateEdgeFlux`: `maxSearchRadius = 1 + floor(v3FieldDepthRadius)`.
  With default radius 0, `maxSearchRadius = 1`; pairs with Euclidean distance > 1 are skipped,
  so transport is cardinal 4-neighbour per integration step. With `v3FieldDepthRadius=0`,
  `mutualRadius = 1` for all loaded neighbours.
- `ChunkTensionData.integrateAllSubstrateStates`: only candidate `ChunkPos` entries are staged
  and committed; tick-start snapshot is used for all neighbours; publication atomically copies
  the post-commit snapshot. A candidate chunk not included in the candidate list does not get
  its state evolved (and absent snapshot entries behave as defaults).
- `MinecraftObservationAdapter.sample`: reads the published snapshot only, sampling SELF,
  W and E blocks (compact contract extracts SELF/W/E activation+memory). It does not read
  hidden task labels or private agent state.
- Therefore accessibility is controlled by: candidate-window extent and symmetry, chunk
  adjacency/transport over integration steps, activation and memory dynamics, and directional
  W/E block ordering. Euclidean distance alone is insufficient to claim geometry matching.

## 5. Which existing findings remain valid independently of the defects

Remaining valid (subject to original Phase 4 caveats such as ceiling saturation, primary-seed
stochastic diagnostics, scripted producer roles):

- The Java-authoritative production callback/integration/publication/observation pathway
  exists and is exercised; no Python UTD evolution, no direct messaging, no private memory.
- Observation/action schema, normalization, deterministic replay and Java/Python inference
  parity are valid as contracts.
- Tasks A, B, C findings do not depend on the Task D `C_WRONG` double manipulation nor on the
  Task E `(2,0)` sham geometry; their original records remain preserved.
- Task D evidence for `B_SHARED` versus baseline/ablation/cleared/delayed/irrelevant and the
  A1->relay->A2 production pathway is not caused by the `C_WRONG` defect, but any claim of
  **relay-location specificity** from `C_WRONG` is invalid.
- Task E near-distance d0/d1 accessibility and `B_SHARED` benefit over null/cleared controls
  do not depend on the sham geometry, but the overall spatial-separation interpretation and
  the claim that wrong-location sham is a fair control are not valid.

## 6. Which conclusions require revalidation

Task D:

- Relay-location-only effect (`B_SHARED` vs `D_RELAY_WRONG`).
- Independent source-wrong (`D_SOURCE_WRONG`), relay-wrong (`D_RELAY_WRONG`), both-wrong
  (`D_BOTH_WRONG`) decomposition.
- Isolated relay-cleared, relay-delayed, relay-irrelevant controls.
- Downstream A2 retrieval/decision/joint/collective consequences of correct relay placement,
  including per-seed robustness and confidence intervals.

Task E:

- Whether correct and matched sham sources are spatially equivalent under actual Java
  transport/sampling across d0–d3.
- Actual published receiver signal, substrate-only retrieval accuracy and balanced accuracy
  at each distance separately.
- Whether retrieved information changes receiver decisions/task success/reward, separately
  from probe accuracy.
- Whether correct source outperforms matched sham, and whether any effect survives new
  held-out scenarios and seeds.

## 7. Verification plan for the new experimental geometry

1. Implement separate corrective Java test-source package
   `com.utdmod.marl.phase4corrective` and additive Gradle tasks; do not modify Phase 4 files.
2. Task D corrective environment: preserve original B_SHARED mechanics exactly; factor source
   and relay manipulation into independent booleans; implement isolated relay controls.
   Verify in Java tests and via JSON-lines bridge telemetry: exact contribution positions,
   count/impulse, timing, same magnitude, A1 observation invariance, A2 observation
   difference through production publication, no private state in obs, rewards/action space.
3. Task E corrective geometry: source at `HUB(0,0)`, receiver at `(d,0)`, mirrored sham at
   `(2d,0)` with symmetric candidate window `x=-1..2d+1` at `z=0` for each distance. For
   d1–d3 this places correct and sham at equal distance `d` on opposite sides of the same
   receiver with mirror-symmetric candidate window. Source and sham use equal contribution
   count/magnitude/timing/integration/observation timing; receiver coordinates/initial state/
   labels/rewards/seeds are identical. d0 is explicitly documented as a co-located degenerate
   case (source and receiver in the same chunk, so no distinct location also has distance 0).
4. Verify against actual Java behaviour (not Euclidean distance alone) on a development cohort:
   for event-present matched seeds and each distance, compare published receiver SELF
   activation/memory, W/E block pattern, total impulse, published epochs and ticks between
   B_SHARED and E_WRONG_MATCHED; mirror symmetry should give equal SELF and W/E-swapped
   neighbor values under the symmetric candidate window. Record raw measurements in
   `simulation_lab/marl_phase4_corrective/geometry/geometry_verification_dev.json`.
5. Check validation cohort before protocol freeze; never select geometry/sham/policy using
   held-out scenarios.
6. Freeze corrective protocol with geometry definitions and hashes before training and final
   held-out evaluation; record protocol SHA-256 in provenance.
7. Preserve original models: reuse frozen Phase 4 Task D B_SHARED policies (unchanged
   observation/action contract and identical B_SHARED mechanics); for Task E train new
   corrective B_SHARED policies (10 independent seeds, same architecture/budget, new model
   schema and artifacts) because the corrected spatial window/mirror environment changes the
   observation distribution; evaluate controls with frozen policies only.
