# Fidelity Matrix — Phase 5

> **Final deliverable.** Authoritative top-level copy; working copy at
> `architecture_audit/FIDELITY_MATRIX.md`. Classifications are unchanged by the final verification;
> no mechanism moved from its earlier class.

## 1. Objective

Record a mechanism-level classification of the production/reference chain. The matrix is the
authoritative summary of what is production-verified, what is partially reproduced, what exists
only in the reference, and what is missing.

## 2. Scope

Mechanisms required by F01–F14 plus the orchestration, measurement and provenance mechanisms
needed to interpret them. Each entry covers one mechanism, not one file.

## 3. Source and Configuration Provenance

- Production contract: `2f1ce0ed639a0d921ca08792f447d4d7e5c3bc83ac5ce9d611c096ada5e58725`
  (30 entries).
- Default parameter hash: `19c3e762c6807329891f37787b27dba0ca225f9fa139fe23f0073c575036ec97`.
- Phase 5 fixture evidence: `phase5/fixtures/results/parity.csv`,
  `state_isolation.csv`, `measurement_checks.csv`, `determinism.csv`, `order_invariance.csv`.
- Historical mechanism evidence (read-only): Phase 2 fidelity report and Phase 3 readiness report.

## 4. Method

Each mechanism is classified from executed evidence, not from file presence:

- **EXACT** — direct production execution, or independently demonstrated equivalence with
  sufficient numerical verification.
- **PARTIAL** — some relevant production behavior is reproduced; a documented boundary remains.
- **REFERENCE_ONLY** — exists in the reference architecture without verified production
  equivalence.
- **MISSING** — mechanism absent from the executed architecture.
- **NOT_VERIFIED** — mechanism exists but evidence does not establish correct behavior.
- **INVALID** — a demonstrated discrepancy makes the equivalence claim unreliable.

A passing fixture does not upgrade a mechanism beyond the regime it exercises.

## 5. Actual Execution Evidence

- 11 fixtures, 1,042 per-step cell-value comparisons, 2,288 metric comparisons, 52 final-state
  comparisons; all pass at `≤2.776e-17` absolute difference.
- Candidate-count parity at every integration tick.
- 3/3 isolation checks, 2/2 measurement checks, determinism byte-identical, insertion order
  zero difference.
- Historical Phase 3 evidence: regions 441 comparisons, paths 631, persistence 97, actuators 71,
  event pathways 311, all zero failures (separate harnesses, not the F01–F14 runner).

## 6. Quantitative Results

| Mechanism | Production source | Production method | Reference implementation | Verification method | Actual evidence | Known limitations | Classification |
|---|---|---|---|---|---|---|---|
| Field dynamics (coupled A/M/D/B/S) | `SubstrateState`, `FieldDerivative` | `integrateCopy` / `applyUnifiedFieldStep` / `computeUnified` | Direct production call; orchestration only | 11 fixtures vs production oracle | 1,042 cell comparisons, max abs `2.776e-17` | Unloaded/halo only final-state compared | **EXACT** |
| Activation | `SubstrateState` | `applyUnifiedFieldStep` | Direct production | Fixtures V02–V10 | Included above | Same | **EXACT** |
| Memory | `SubstrateState`, `FieldDerivative` | `applyUnifiedFieldStep` / `computeUnified` | Direct production | Fixtures V02–V10 | Included above | Same | **EXACT** |
| Depth | `SubstrateState`, `FieldDerivative` | `applyUnifiedFieldStep` / `computeUnified` | Direct production | Fixtures V02–V10 | Included above | Saturation regime not exhausted | **EXACT** |
| Structural resistance S | `SubstrateState`, `FieldDerivative` | `applyUnifiedFieldStep` / `computeUnified` | Direct production; decomposition mirrored for observation | Fixtures V02–V10; self-test | Included above; S decomposition observe-only | Gate reachability regime not covered by fixtures | **EXACT** |
| Transport | `SubstrateTransport` | `computeIncoming` / `computeAbsoluteThroughput` | Direct production on snapshot | V03/V05/V06 | 0 to `2.776e-17` | No live chunk-boundary transport | **EXACT** |
| Regional coupling (Moore baseline target) | `RegionalBaseline` | `mooreNeighborhoodTarget` | Direct production | V03/V04/V05 | Included above | Region refresh not executed | **EXACT** (local target) |
| Aspect contributions | `AspectContributionTable`, `ResearchPerturbationBridge` | `forPerturbationType` / `applyAspectContributions` | Production table through `InputType.aspectVector` | V09 modal | 378 cell values, max `8.674e-19` | Only scheduled aspects exercised | **EXACT** |
| Modal integration | `ModalState`, `ModalParams` | `integrateStep` | Direct production, same post-substrate order | V09 modal | 328 metrics, max `8.674e-19` | Modal-disabled paths produce no channels | **EXACT** |
| Global tension aggregation | `TensionManager` | `recompute` | `SyntheticGrid.globalTension` exact population formula | V01–V10 metrics | 2,288 comparisons, max `1.388e-17` | Sampled at integration steps only | **EXACT** (at sampled cadence) |
| Region formation | `RegionManager`, `Region` | `refresh` | `ReferenceRegionModel` | Phase 3A `RegionParityHarness` | 13 fixtures / 441 comparisons / 0 failures | Not executed in F01–F14 runner | **PARTIAL** |
| Region lifecycle (merge/split/disappear/reform) | `RegionManager` | `refresh` | `ReferenceRegionModel` | Phase 3A fixtures | 21 refreshes / 441 comparisons / 0 failures | Not executed in F01–F14 runner | **PARTIAL** |
| Path numerical decisions | `ReferencePathModel` vs production path helpers | threshold/gradient/wear/eligibility | `ReferencePathModel` | Phase 3B `PathParityHarness` | 16 fixtures / 631 comparisons / 0 failures | Not executed in F01–F14 runner | **PARTIAL** |
| Path persistence | path model / codec | serialization round-trip | `ReferencePathModel` | Phase 3C persistence fixtures | Included in 12 cases / 97 checks | Real save files not used | **PARTIAL** |
| Actuator decisions | actuator production oracle | decision helpers | `ActuatorDecisionModel` | Phase 3D `ActuatorParityHarness` | 4 fixtures / 71 comparisons / 0 failures; 9 catalogue entries | No world mutation | **PARTIAL** |
| Event input magnitudes | `ChunkTensionManager`, `ResearchPerturbationBridge`, `TensionEvents`, `TensionServerTick` | mining/forestry/combat/generic inputs | `InputType` + production tables | Phase 2 fixtures; V03/V09/V10 | Mining, forestry, combat, movement, aspects matched | Not every event pathway executed | **PARTIAL** |
| Event registration (Fabric callbacks) | `TensionEvents` | event registrations | Not registered in headless JVM | None | No live dispatch | Requires live Minecraft | **MISSING** |
| Persistence codecs (NBT) | `ChunkTensionData`, `SubstrateState`, `ModalState` | `writeNbt` / `fromNbt` | Production codec | Phase 3C fixtures | 12 cases / 97 checks / 0 failures | Not real save files | **PARTIAL** |
| Real save-file I/O | Minecraft `PersistentStateManager` | world save/load | Not exercised | None | Temp in-memory manager only | Requires world I/O | **MISSING** |
| World mutation (blocks/entities) | actuators / events | live mutation | Not executed | None | CLASS D excluded | Requires live Minecraft | **MISSING** |
| Production telemetry | `ExperimentLogger` | snapshot/event logging | Bypassed in oracle; CSV pipeline instead | None for production telemetry | Oracle clock held at tick 5 | No production telemetry files | **MISSING** (in oracle) |
| Experiment orchestration | `ReferenceRunner`, `Phase5Run` | config application, stepping, output | Reference runner | V01–V10 + isolation/determinism | 11/11 fixtures, 3/3 isolation, byte-identical repeats | Region/path/actuator hooks absent | **PARTIAL** |
| Measurement extraction | `StepRecord`, `StepCsvWriter`, production observation model | getters, `computeLocalTension`, aggregate formulas | Reference records + oracle capture | V01–V10 + measurement fixture | 75 columns, 25/25 records, 184 explicit empties | Region/path columns unavailable | **PARTIAL** |
| Initialization / state restoration | `SubstrateState.restoreFromPersistence` | restore activation/memory/depth/baseline/S/timers/exposures | `SyntheticGrid.materialize` / `setTimers` | V07/V08 | Exact parity | No real save load | **PARTIAL** |
| Parameter override isolation | `ParameterSet.runtime`, `ParameterOverrideSession` | scoped copy/install/restore | Same production session | `state_isolation.csv` | 3/3 PASS; hash restored | CLASS B only | **EXACT** |
| Determinism | runner + CSV writer | repeated runs | Same | `determinism.csv` | Byte-identical trajectory `37a5ca81…12d9` | Metadata timestamp differs | **EXACT** (trajectory) |
| Insertion-order invariance | `SyntheticGrid` ordering | sorted candidate order | Same | V06a/V06b | max diff `0.0` | Grid only | **EXACT** |
| Source contract enforcement | `ContractVerifier` | SHA-256 manifest check | Same | Every Phase 5 run | `CONTRACT OK entries=30` | Static only; no behavioral diff | **EXACT** |

## 7. Acceptance Criteria

- Every mechanism required by a Phase 5 claim must appear in this matrix.
- Classification must be supported by executed evidence, not by source presence.
- A mechanism exercised only in a separate harness cannot be marked EXACT for a field-run claim.
- A mechanism with no executed production equivalence must be MISSING, REFERENCE_ONLY or
  NOT_VERIFIED.
- Numerical tolerances: absolute `1e-12`, relative `1e-12`.
- Any mechanism used outside its verified regime must be downgraded in the report that uses it.

## 8. Findings

1. **The field-dynamics core is EXACT.** Every state equation, spatial operator, gate and clamp
   on the F01–F14 path is executed by production code and numerically matched.
2. **Regional baseline coupling is EXACT; region lifecycle is PARTIAL.** The Moore target used
   inside each step is production-executed. Region formation/lifecycle is verified only in an
   independent harness and is absent from the field runner.
3. **Path and actuator mechanisms are PARTIAL.** They have strong Phase 3 evidence, but they are
   not composed with field dynamics in the runner.
4. **Persistence is split.** The NBT codec is PARTIAL (round-trip verified); real save-file I/O
   is MISSING.
5. **Event inputs are PARTIAL overall.** The magnitudes and spread for the exercised pathways are
   production-executed, but Fabric registration and live dispatch are MISSING.
6. **Orchestration and measurement are PARTIAL.** They are exact for the field subset and
   explicit about unavailable region/path columns.
7. **No mechanism is INVALID at this stage.** No demonstrated discrepancy makes a current
   equivalence claim unreliable. The observed V04/V10 presence difference was an observability
   boundary and was resolved by comparing the correct domains.

## 9. Limitations

- The matrix cannot certify regimes not exercised by fixtures (extreme values, saturation,
   long-horizon drift, non-5 cadence).
- Phase 3 evidence is from separate harnesses and does not compose with the field runner.
- Live Minecraft, save-file I/O and world mutation are outside the architecture.
- Classification of "event inputs" is a summary; individual pathways have different evidence
  levels.

## 10. Verdict

**Core dynamics EXACT; orchestration and auxiliary mechanisms PARTIAL; live-server mechanisms
MISSING.**

The matrix authorizes field-dynamics experiments and blocks claims that depend on region
lifecycle composition, live event registration, real save I/O or world mutation.

## 11. Outstanding Dependencies

- Stage 5 dependency assessment must cite this matrix per family.
- Region/path/actuator composition remains a future verification task.
- Real save-file I/O and live event registration remain CLASS D / MISSING.
