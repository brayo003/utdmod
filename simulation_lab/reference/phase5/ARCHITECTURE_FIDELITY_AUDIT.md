# Architecture Fidelity Audit — Phase 5

> **Final deliverable.** This is the authoritative top-level copy of the audit. The detailed
> working copy remains at `architecture_audit/ARCHITECTURE_FIDELITY_AUDIT.md`. A final independent
> re-execution of `Phase5Verification` on the frozen tree reproduced 11/11 PASS with identical
> per-fixture values (see `verification/phase5_verification_rerun.log` and
> `INDEPENDENT_VERIFICATION_REPORT.md`). No production or reference source was modified.

## 1. Objective

Determine whether the reference simulator, the production oracle, the experiment
orchestration and the measurement pipeline execute the same relevant production mechanisms,
and identify — at mechanism level — which parts of the Phase 4 evidence chain are trustworthy.
The audit is deliberately not limited to equation equality.

## 2. Scope

Audited components:

- Production sources pinned by `simulation_lab/reference/contract/source_hashes.txt` (30 entries).
- `ProductionOracle` and its Minecraft/Fabric bypass boundary.
- `ReferenceRunner`, `ReferenceIntegrator`, `SyntheticGrid`, `ReferenceTickLoop`, `Gates`.
- `ChunkTensionData`, `SubstrateState`, `FieldDerivative`, `SubstrateTransport`,
  `RegionalBaseline`, `ModalState`, `TensionManager`.
- `Phase4Run`/`Phase5Run`, `ParameterOverrideSession`, `StepRecord`/`StepCsvWriter`.
- Phase 5 fixtures V01–V10 and their executed results.

Out of scope by authorization: modifying production equations/defaults, live Minecraft
execution, CLASS D world mutation, and rewriting Phase 1–4 artifacts.

## 3. Source and Configuration Provenance

| Item | Value |
|---|---|
| Repository | `/home/lenovo/Git/new_world` |
| Branch / HEAD | `main` / `6a997755b235f5bd84590bc8d583b8cd8560973e` |
| Working-tree porcelain entries | 251 (unchanged at audit close) |
| Root `build.gradle` SHA-256 | `f7529a013e337a14337186e584864496562aa9621041e668bf258d1e8cdb9e50` |
| Contract manifest SHA-256 | `2f1ce0ed639a0d921ca08792f447d4d7e5c3bc83ac5ce9d611c096ada5e58725` |
| Contract entries | 30 |
| Default parameter hash | `19c3e762c6807329891f37787b27dba0ca225f9fa139fe23f0073c575036ec97` (110 parameters) |
| Base reference Java tree | 49 files, hashed in `phase5/baseline/reference_source_hashes.txt` |
| Phase 5 Java location | `simulation_lab/reference/phase5/java/` (outside base reference tree) |

Key pinned production sources:

| Source | SHA-256 |
|---|---|
| `SubstrateState.java` | `2c6a62f6df44363827e78c37e01f2911eb520327f2977aa1a00b6961433af6d5` |
| `FieldDerivative.java` | `d01fdb410620b2872ad8c7368376e557ef4dda42e660da28268281ad22703d05` |
| `ChunkTensionData.java` | `c657541ea1a831f7bf71906f4681a19eb504ca5d40d132673c0c90e51f8737aa` |
| `ParameterSet.java` | `b8d4ea1fdec622cbaf5276d9c947396bf96e4f0167e175ebab00c3c405e844af` |
| `TensionManager.java` | `a5400c9526678a38bf5634a6fad4e47d056f4a9a8545f3ae551ed7b698991597` |

Every executed Phase 5 run called `ContractVerifier.verify` before simulation; the executed log
records `CONTRACT OK entries=30 manifestSha256=2f1ce0ed…e58725`.

## 4. Method

1. Static inspection of every production and reference class on the execution path.
2. Diff of reference-side duplicated mechanisms against production source.
3. Six-dimension audit: source, execution, production oracle, orchestration,
   measurement/observability, evidence/provenance.
4. Independent execution of 11 fixtures (V01–V10) through both the reference runner and the
   production oracle, comparing every state, timer, exposure, aspect channel and global metric.
5. Auxiliary fixtures for parameter-override isolation, measurement serialization,
   determinism and insertion-order invariance.
6. Classification of every mechanism as EXACT, PARTIAL, REFERENCE_ONLY, MISSING, NOT_VERIFIED
   or INVALID. Detailed matrix: `FIDELITY_MATRIX.md`.

## 5. Actual Execution Evidence

Command:

```
java -cp "simulation_lab/reference/phase5/build/classes:$(cat /tmp/opencode/ref_cp.txt)" \
  com.utdmod.reference.phase5.Phase5Verification \
  --out simulation_lab/reference/phase5/fixtures
```

Executed log: `phase5/logs/phase5_verification.log`.

```
CONTRACT OK entries=30 manifestSha256=2f1ce0ed639a0d921ca08792f447d4d7e5c3bc83ac5ce9d611c096ada5e58725
PASS V01_empty_initial cells=0 metrics=0 maxAbs=0.000e+00
PASS V02_single_active cells=26 metrics=200 maxAbs=0.000e+00
PASS V03_multi_active cells=378 metrics=328 maxAbs=1.388e-17
PASS V04_persisted_unloaded cells=80 metrics=200 maxAbs=2.776e-17
PASS V05_missing_neighbor cells=78 metrics=200 maxAbs=0.000e+00
PASS V06a_insertion_order cells=104 metrics=200 maxAbs=2.776e-17
PASS V06b_insertion_order cells=104 metrics=200 maxAbs=2.776e-17
PASS V07_repeat_init cells=22 metrics=168 maxAbs=0.000e+00
PASS V08_restoration cells=42 metrics=328 maxAbs=0.000e+00
PASS V09_modal cells=378 metrics=328 maxAbs=8.674e-19
PASS V10_forestry_halo cells=26 metrics=168 maxAbs=0.000e+00
PHASE5 VERIFY SUMMARY: fixtures=11 status=PASS
```

Auxiliary results:

- `state_isolation.csv`: override session restores runtime hash, CLASS_A override rejected,
  unknown field rejected — 3/3 PASS.
- `measurement_checks.csv`: unavailable values serialize as empty cells; record count preserved
  — 2/2 PASS.
- `determinism.csv`: two independent runs byte-identical
  (`37a5ca81…12d9`, 25 records).
- `order_invariance.csv`: opposite insertion order produces identical state
  (max diff `0.0`, 100 records).

Aggregate compared values: 1,042 per-step cell field comparisons plus 2,288 global metric
comparisons plus 52 final-state comparisons. Maximum absolute difference across all fixtures:
`2.776e-17`; maximum relative difference `1.012e-11` (on a near-zero variance value).

## 6. Quantitative Results

| Fixture | Steps | Cell values | Metric values | Unloaded-only values | Max abs | Verdict |
|---|---:|---:|---:|---:|---:|---|
| V01 empty initial | 4 | 0 | 0 | 0 | 0 | PASS |
| V02 single active | 24 | 26 | 200 | 0 | 0 | PASS |
| V03 multi active | 40 | 378 | 328 | 0 | 1.388e-17 | PASS |
| V04 persisted unloaded | 24 | 80 | 200 | 24 | 2.776e-17 | PASS |
| V05 missing neighbour | 24 | 78 | 200 | 0 | 0 | PASS |
| V06a/b insertion order | 24 each | 104 each | 200 each | 0 | 2.776e-17 | PASS |
| V07 repeated init | 20 | 22 | 168 | 0 | 0 | PASS |
| V08 timer restoration | 40 | 42 | 328 | 0 | 0 | PASS |
| V09 modal / aspects | 40 | 378 | 328 | 0 | 8.674e-19 | PASS |
| V10 forestry halo | 20 | 26 | 168 | 76 | 0 | PASS |

Candidate-set parity (persisted ∧ loaded) matched at every integration tick in every fixture.
Integration-step counts matched exactly in every fixture.

Duplicated (reference-side) mechanisms found:

| Duplicated mechanism | Production authority | Reference location | Equivalence evidence | Drift detection |
|---|---|---|---|---|
| Mining-rate decay `0.980`, drop `<0.01` | `ChunkTensionData.integrateAllSubstrateStates` | `ReferenceIntegrator.decayMiningRates` | Phase 2 fixture `p2_05` over 41 steps; V03 mining runs | Parity fixture (not reflective) |
| Mining multiplier `1 + rate·0.12` | `ChunkTensionManager.addMiningTension` | `ReferenceIntegrator.addMiningImpulse` | `ReferenceSelfTest` exact impulse check; V03 | Self-test + parity |
| Forestry centre + cardinal `0.42×` | `ChunkTensionManager.addForestryTension` | `ReferenceRunner.applyInput` | Phase 2 `p2_16`; V10 halo | Parity fixture |
| S build/recenter/loss decomposition | `FieldDerivative.computeUnified` | `ReferenceIntegrator` (`build`, `recenter`, `impulseLoss`, `burstLoss`) | dS itself comes from production; decomposed terms are observe-only | `ReferenceSelfTest` below-threshold checks |
| Gate/ramp/coherence mirrors | `SubstrateState` + `FieldDerivative` | `Gates` | Reflective comparison to package-private production helpers | Reflective self-test |
| Global mean tension | `TensionManager.recompute` | `SyntheticGrid.globalTension` | Metrics parity on every fixture | Parity fixture |
| Tick cadence 5/20/200 | `TensionServerTick` | `ReferenceTickLoop` | Source inspection + step-count parity | None automatic |

The audit does **not** claim direct production execution for any row above. The reference
orchestration duplicates them and validates them numerically.

## 7. Acceptance Criteria

Predefined for the architecture audit:

- Contract check must report `CONTRACT OK` with 30 entries and the frozen manifest hash.
- Every fixture must match production and reference integration-step counts exactly.
- Every compared dynamic value must satisfy absolute tolerance `1e-12` or relative tolerance
  `1e-12`.
- Candidate sets (persisted ∧ loaded) must match at every integration tick.
- Unloaded and halo states must be compared at least at final state.
- Determinism: two runs byte-identical.
- Insertion order: zero state difference.
- Override isolation: runtime parameter hash must be restored; CLASS A override must be refused.
- Missing measurements must serialize as empty, never zero.

## 8. Findings

1. **Core field dynamics are executed by production classes in both paths.** Activation,
   memory, depth, baseline, structural resistance, transport, regional baseline, modal
   dynamics and clamps all flow through `SubstrateState.integrateCopy` /
   `applyUnifiedFieldStep` / `FieldDerivative.computeUnified` / `SubstrateTransport` /
   `RegionalBaseline` / `ModalState`. `ReferenceIntegrator` only orchestrates.
2. **Equation fidelity is numerically demonstrated, not assumed.** 11 fixtures, 1,042 cell
   comparisons, 2,288 metric comparisons, max absolute difference `2.776e-17`.
3. **Reference-side duplication exists and is bounded.** The seven rows in §6 are the complete
   set found on the F01–F14 execution path. They are observation/orchestration copies, not
   equation copies, except the mining-rate decay and forestry spread constants, which are
   numerically verified but not reflectively pinned.
4. **The oracle boundary is real and documented.** `ProductionOracle` executes production
   `ChunkTensionData.integrateAllSubstrateStates`, `ChunkTensionManager` input methods,
   `ResearchPerturbationBridge` and `TensionManager.recompute`. It bypasses Minecraft
   `ServerWorld`/`MinecraftServer` construction with `Unsafe.allocateInstance` and marks
   `Bootstrap.initialized = true` after `SharedConstants.createGameVersion()`. It does not start
   a server, load a world, or run a tick loop. Details: `PRODUCTION_ORACLE_AUDIT.md`.
5. **Region lifecycle, path decisions, actuators and event registration are not executed by the
   experiment runner.** They were verified separately in Phase 3 (regions 441 comparisons,
   paths 631, persistence 97, actuators 71, event pathways 311, all zero failures) but are not
   part of F01–F14 runs. Any Phase 4/5 conclusion that depends on them must be downgraded.
6. **Measurement semantics are explicit about missingness.** `StepRecord` uses nullable
   `Double` fields and writes an empty cell for unavailable values. Region and path fields are
   marked `NOT_IMPLEMENTED`/unavailable in ordinary runs; they are never silently zero.
7. **The Phase 5 fixtures exposed an observability-boundary difference, not a dynamic one.**
   Production captures persisted-but-unloaded and out-of-grid halo states; the reference runner
   emits per-step records only for integration candidates. The harness now compares per-step on
   the shared domain and compares final states over the union. This is an important limitation
   of any per-step analysis of unloaded or halo cells, and it is recorded rather than hidden.
8. **The production contract did not drift** during the entire audit, and the working tree
   remained at 251 porcelain entries with only the pre-existing `build.gradle` tracked change.

## 9. Limitations

- The audit cannot verify real save-file I/O, Fabric event registration, live world mutation,
  or client-side presentation. These remain CLASS D / MISSING.
- The oracle uses a constructor-bypassed `ServerWorld` and `MinecraftServer`; methods not
  overridden could behave differently if invoked. The audit enumerates the overrides but cannot
  prove no unexercised virtual call would reach Minecraft internals.
- Region refresh and path/actuator hooks are absent from `ReferenceRunner`; Phase 3 harnesses
  verify them in isolation, not in composition with F01–F14 sweeps.
- Drift detection for the duplicated mining-decay and forestry constants is numerical
  (fixture-based), not reflective. A production change to those constants would be caught by the
  parity fixtures only if the fixtures exercise the changed regime.
- The 1,042/2,288 comparison counts cover the Phase 5 fixtures, not every possible input regime.

## 10. Verdict

**PARTIAL — core dynamics EXACT, orchestration and auxiliary mechanisms bounded.**

The reference simulator is trustworthy for field-dynamics claims that depend on
`SubstrateState`, `FieldDerivative`, `SubstrateTransport`, `RegionalBaseline`, `ModalState` and
the input magnitudes exercised by F01–F14. It is **not** a verified simulator of region
lifecycle, path formation, actuators, Fabric event registration, real save-file I/O or world
mutation. Phase 5 targeted experiments may proceed for the field-dynamics subset; claims
requiring the unverified mechanisms remain BLOCKED or must be explicitly scoped.

## 11. Outstanding Dependencies

- Stage 5 dependency assessment must map each targeted family to the mechanisms it actually uses.
- Region/path/actuator composition with the field runner remains unverified.
- Real save-file I/O and live event registration remain MISSING.
- Reflective drift checks for duplicated mining-decay and forestry constants are not implemented.
