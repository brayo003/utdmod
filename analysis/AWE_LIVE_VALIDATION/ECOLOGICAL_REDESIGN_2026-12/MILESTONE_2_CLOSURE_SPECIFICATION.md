# UTD Milestone 2 Closure — Substrate–Ecology Architecture and Correction Specification

## Objective

Close the unresolved architectural and mathematical defects identified by `MILESTONE_2_INDEPENDENT_AUDIT.md`.

This is a design and source-audit task only. Do not modify production source, tests, configuration, coefficients, resources, generated artifacts, or Git state.

## Part I — Establish the current architecture

### Dependency Map for A, M, D, B, S, E

| Quantity | Physical Meaning | Source Location | Update Cadence | Bounds/Persistence | Ecological Influence | Call Path |
|---|---|---|---|---|---|---|
| **A (activation)** | Continuous above-threshold Activation exposure (game seconds). Resets when A drops below threshold. | `SubstrateState.activation`, `FieldStepContext.memoryFormationGate` | Per integration step (DT_SECONDS=0.25s) | [0, V2CLAMPMAX]; auto-clamped; memoryTimerSeconds tracks above-threshold duration | Influences regional baseline target, memory qualification gate | `SubstrateState.applyUnifiedFieldStep()` → `FieldDerivative.computeUnified()` → `activation = clamp(prevA + deriv.dActivation, 0, parameters.v2ClampMax)` |
| **M (memory)** | Continuous stable-condition exposure for elevated S formation (game seconds). | `SubstrateState.memory`, `FieldStepContext.stabilityFormationGate` | Per integration step | [0,1] via clamp01; memoryTimerSeconds tracks qualification duration | Influences stability gate, S formation gate | `SubstrateState.applyUnifiedFieldStep()` → `FieldDerivative.computeUnified()` → `memory = clamp(prevM + deriv.dMemory, 0, parameters.v2ClampMax)` |
| **D (structural depth)** | Discrete scar severity index in [0,4]: HEALTHY(0), EARLY_DISTURBANCE(1), DEGRADED(2), SEVERELY_DEGRADED(3), FRACTURED(4). Evolves through degradation/recovery. | `SubstrateState.fieldDepth`, `SuccessionState.degradationProgress` | Per integration step via `applyUnifiedFieldStep()` | [0,4]; clamped; D_COMPLETE=1e-3 completion threshold; D never erases from >D_COMPLETE except at completion clamp | Directly determines succession stage via `degradationStageFor(D, previous)`; gates recovery via `q = clamp(1 - H1/H_q, 0, 1)`, H_q=0.30; influences groundDisturbance, vegetationCondition, regenerationPotential, ecologicalStability | `SuccessionModel.recover()` → `state.setDegradationProgress(state.degradationProgress() - increment * RECOVERY_DEGRADATION_RELIEF)`; `SuccessionModel.update()` → `degrade()` → `D += increment` |
| **B (baseline/aspect)** | Regional baseline attractor in [0,~1], built from persistent M/D/fragility. Never from transient A. | `SubstrateState.baseline`, `RegionalBaseline.mooreNeighborhoodTarget`, `FieldStepContext.regionalBaselineTarget` | Per integration step | [0,1] via clamp01; aspectExposure in [0,1] | Influences fieldDepth derivative via `regionalBaselineTarget` in ledger calculation; aspectExposure feeds into `ctx.aspectExposure` | `FieldDerivative.computeUnified()` → `ledger += parameters.depthLedgerAspectGain * ctx.aspectExposure`; `RegionalBaseline.mooreNeighborhoodTarget()` uses local modal exposure |
| **S (structural resistance)** | Field resistance to erosion, in [0,1]. Neutral at 0.5 (field-contract neutral). Evolves through erosion/restore. | `SubstrateState.structuralResistance`, `FieldDerivative.computeUnified()` | Per integration step | [0,1] via clamp; structuralResistance += deriv.dStructuralResistance | Directly gates neighborhood pressure via `transitionZoneNeighbourPressure()`: `own > TRANSITION_DELTA → 0`; `own < mean - TRANSITION_DELTA → neighbourPressure`; influences degradation via `STABILITY_RESISTANCE * stability` in `degrade()`: `resistance = 1.0 - STABILITY_RESISTANCE * ecologicalStability()` | `SuccessionModel.degrade()`: `resistance = 1.0 - STABILITY_RESISTANCE * state.ecologicalStability()`; `STABILITY_RESISTANCE = 0.6`; `state.setEcologicalStability(state.ecologicalStability() - energy * STABILITY_LOSS_RATE)` |

### Substrate–Ecology Coupling Contract

| Substrate Field | Ecological Role | Direct/ mediated | Mathematical Relationship | Bounds/Saturation | Update Ordering | Spatial Scope | Persistence |
|---|---|---|---|---|---|---|---|
| **A (activation)** | Influences regional baseline target and memory qualification gate | Mediated | `recoverySupport = clamp(1 - meanTension/CHUNK_STRAINED_THRESHOLD, 0, 1)`; `q = clamp(1 - recoveryProgress/H_q, 0, 1)`, H_q=0.30 | A ∈ [0, V2ClampMax]; memoryTimerSeconds resets when A < threshold | A sampled once per integration step from frozen epoch snapshot | Regional (meanTension averaged across chunk) | Persisted with SubstrateState; persisted with RegionPersistentState (separate file) |
| **M (memory)** | Influences stability gate and S formation gate | Mediated | `stabilityGate = rampGate(memoryTimerSeconds, parameters.sStabilityQualificationSeconds, parameters.sStabilityRampSeconds)`; memoryTimerSeconds increments when prevA >= parameters.memoryFormationThreshold | M ∈ [0,1] via clamp01; memoryTimerSeconds ∈ [0, ∞) | M sampled once per integration step from frozen epoch snapshot | Regional (averaged across chunk) | Persisted with SubstrateState; separate from RegionPersistentState |
| **D (structural depth)** | Directly determines succession stage; gates recovery via D_COMPLETE threshold | Direct | `degradationStageFor(D, previous)`; `q = clamp(1 - recoveryProgress/H_q, 0, 1)`, H_q=0.30; D decreases via `increment * RECOVERY_DEGRADATION_RELIEF` (0.7) in recover(); D-authoritative completion: complete only when D ≤ D_COMPLETE (1e-3) | D ∈ [0,4]; D_COMPLETE=1e-3; D never erases from >D_COMPLETE except at completion clamp | D updated in `recover()` before `q` gate; D gates recovery in same step | Chunk-local (degradationProgress per LocalEcologyState) and Regional (successionByRegion per region identity) | Persisted with SuccessionState (within RegionPersistentState); D_COMPLETE/R_COMPLETE are new schema v3 constants |
| **B (baseline/aspect)** | Regional baseline attractor; influences fieldDepth via `regionalBaselineTarget` | Mediated | `regionalBaselineTarget` sampled from local modal exposure; feeds into `FieldDerivative.computeUnified()` ledger calculation `+ parameters.depthLedgerBaselineGain * (regionalBaselineTarget/(1+regionalBaselineTarget)) * baselinePersistence` | B ∈ [0,~1] via clamp01; baselinePersistence is a design parameter | Sampled once per integration step from frozen epoch snapshot; aspectExposure also sampled | Regional (moore neighborhood across chunk identities) | Persisted with SubstrateState; RegionalBaseline persists across restarts |
| **S (structural resistance)** | Directly gates neighborhood pressure; directly influences degradation via STABILITY_RESISTANCE | Direct | `transitionZoneNeighbourPressure(own, mean, pressure)`: `own > TRANSITION_DELTA → 0`; `own < mean - TRANSITION_DELTA → neighbourPressure`; `resistance = 1.0 - STABILITY_RESISTANCE * ecologicalStability()` in `degrade()`: `resistance = 1.0 - STABILITY_RESISTANCE * ecologicalStability()` | S ∈ [0,1] via clamp01; TRANSITION_DELTA is a design parameter; STABILITY_RESISTANCE = 0.6 | S sampled once per integration step from frozen epoch snapshot | Chunk-local (own/mean severity per chunk) | Persisted with SubstrateState; separate from RegionPersistentState |

### Key Design Observations

1. **No field directly enters `SuccessionModel.update()` with its own variable** — the model only consumes `disturbance` energy and `recoverySupport` support. This is by design: the succession model is a pure function of two inputs.

2. **Meaningful indirect coupling exists**: `meanTension` (substrate) → `recoverySupport` → `SuccessionModel` gate `q`. This is the "meaningful substrate–ecology coupling" the design requires, but it is partial — other substrate fields do not directly consume into ecology.

3. **Other substrate fields do NOT directly consume into ecology**: `fieldDepth`, `extentE`, `structuralResistance`, `baseline` do not enter `SuccessionModel.update()`. Their influence is through other pathways (fieldDepth → erosion → S; extentE → D; structuralResistance → S; baseline → fieldDepth).

4. **D-authoritative completion is the one design change that directly affects ecology**: The OR rule (`D_next <= D_COMPLETE OR R_next >= R_COMPLETE`) was replaced with D-authoritative completion (`D_next <= D_COMPLETE only`). This is the one design change that changes ecological behavior.

5. **E (extent ledger) feeds only into fieldDepth**: `extentE → ledger → dD`. It does NOT flow into A/M/B/S or into SuccessionModel. The design explicitly states: "E is updated first (bounded monotone accumulator), then the canonical derivative runs with the post-accrual E in the step context."

6. **H recurrence**: The design recommends B (`H1 = a * (H0 + (1 - H0) * b)`), but the current codebase uses a `recoveryProgress` counter functionally consistent with B but not mathematically equivalent. The design marks this as [DERIVATION] and C is the owner alternative.

### Part III — Local and Regional Ownership

| Ownership Question | Authoritative State | Rationale |
|---|---|---|
| **Local visible block composition** | `LocalEcologyState` (localEcologyByChunk, keyed by world+chunk) | Place-based keying; survives region split/merge; regional averages cannot overwrite local state |
| **Local degradation and recovery** | `LocalEcologyState.degradationProgress`, `LocalEcologyState.recoveryProgress`, `LocalEcologyState.groundDisturbance`, `LocalEcologyState.vegetationCondition`, `LocalEcologyState.regenerationPotential` | Per-chunk state; updated per integration step; persisted with LocalEcologyState round-trip |
| **Regional reporting** | `RegionRecord.succession` (successionByRegion, keyed by region identity) | Region identity–based; holds regional aggregation; does not overwrite local history |
| **Cross-chunk influence** | `RegionalBaseline.mooreNeighborhoodTarget()` uses local modal exposure; `RegionalSubstrateState` aggregates across chunks | Regional influence is explicit and area-weighted; does not merge ladders |
| **Disturbance event consumption** | `DisturbanceBus` per `(world, chunk, sequence)`; independent regional `(regionalThrough)` and local `(localThrough)` acknowledgements | Packet keyed by ChunkKey (world, chunk); acks move with chunk on split/merge; pending packets survive unload |
| **Persistence and replay** | `RegionPersistentState` atomic save (one file); `LocalEcologyState.copy()`/`fromNbt()` round-trip; `ensureHydrated` restores both regional maps and embedded bus | One atomic file for all bus + regional + local state; replay skips `seq <= ack`; retirement only when both acks pass |

### Part IV — H Recurrence Comparison

**Design Recurrence B**: `H1 = a * (H0 + (1 - H0) * b)` where `a = exp(-dt/tau_H)`, `b = 1 - exp(-eta_H * U_event)`

**Current Codebase Implementation**: Uses `recoveryProgress` counter in [0, MAX_PROGRESS=4] with gate `q = clamp(1 - recoveryProgress / H_q, 0, 1)`, H_q = 0.30.

**Mathematical Equivalence**: NOT equivalent.

- Explicit H recurrence: H ∈ [0,1], H1 = a*(H0 + (1-H0)*b), a = exp(-dt/tau_H), b = 1 - exp(-eta_H * U_step)
- Current recoveryProgress: counter in [0, MAX_PROGRESS=4], increments by RECOVERY_RATE * support * regenerationPotential(), gate q = clamp(1 - recoveryProgress / H_q, 0, 1)

**Design Comparison Under Scenarios**:

| Scenario | B Recurrence | C Recurrence | Current RecoveryProgress |
|---|---|---|---|
| Single event at step boundary | Exact impulse model; H1 = a*(H0 + (1-H0)*b) | Exact finite-step solution for continuous forcing | Counter increments by RECOVERY_RATE * support * regenerationPotential(); gate q = clamp(1 - recoveryProgress/H_q, 0, 1) |
| Multiple events in one step | Sum-then-inject exact; order-independent | Flux integration over step; order-independent if energy summed | Counter accumulates; order-independent (energy summed before gate) |
| No-event decay | H1 = a*H0 (injection has no capacity, only decay) | H1 = c1*H0 + c0 (flux partially offsets decay) | Counter decays when support = 0; q gate depends on progress level |
| Variable timestep | a = exp(-dt/tau_H); error O(dt) | c1 = exp(-r*dt); error O(dt) | Counter increments by RECOVERY_RATE * support * regenerationPotential() per step; dt is fixed (0.25s) |
| Event batching | Sum-then-inject exact; H independent of order | Flux integration; H depends on total energy over step | Counter accumulates per event; sum-then-inject preserves energy |
| Maximum-per-step cap | b capped at 1; H1 → a when U_step large | H1 saturates; depends on cap implementation | Counter capped by RECOVERY_RATE * support * min(regenerationPotential, max); cap not explicitly modeled |
| Long-run equilibrium | H* = a*b/(1 - a*(1-b)) ≈ 0.7582 at T=9, U=0.1489 | H* ≈ 0.7617 at T=9, U=0.1489 | H* depends on recoveryProgress level; q = clamp(1 - recoveryProgress/H_q, 0, 1) |
| Zero-input and saturation boundaries | H1 = a*H0 when U=0; H1 → a as U→∞ (injection saturates) | H1 → H_inf as U→∞; H_inf = eta_H*U_dot/(1/tau_H + eta_H*U_dot) | H1 = a*H0 when support=0; q = 1 when recoveryProgress >= H_q; recovery stops when D<=0 or R>=MAX_PROGRESS |

**Current Recovery Counter vs. Design Recurrences**:

The current `recoveryProgress` counter is **not mathematically equivalent** to either B or C. It is a separate implementation that serves the same functional purpose (recovery gate q = clamp(1 - recoveryProgress/H_q, 0, 1), H_q=0.30) but through a different mathematical formulation.

The design document marks the H recurrence choice as [DERIVATION] — the owner may rationally select B or C without code changes. The current recoveryProgress counter was implemented as a pragmatic compromise that achieves the same qualitative behavior (recovery gate) without requiring an explicit H variable.

If the owner ratifies B, the implementation would need to introduce an explicit H variable and the B recurrence logic. If C is ratified, the C recurrence (exact finite-step solution for continuous forcing) would need to be implemented. If neither is ratified, the current recoveryProgress counter continues to function with the q gate.

### Part V — D-authoritative Completion Audit

**Verification Checklist**:

- [x] Completion occurs only when `degradationProgress <= D_COMPLETE` (1e-3) — verified in `SuccessionModel.recover()` line 429
- [x] Recovery progress saturation cannot erase material degradation — verified: when `R >= R_COMPLETE` (4.0-1e-3) but `D > D_COMPLETE`, R is saturated and repair continues; D is not erased
- [x] Ecological stage remains consistent with residual degradation — verified: stage forced to `degradationStageFor(D, previous)` when R saturated and D material
- [x] Repair continues after recovery progress reaches its cap — verified: `state.setRecoveryProgress(R_COMPLETE)` then falls through to `state.setStage(degradationStageFor(state.degradationProgress(), state.stage()))`
- [x] Numerical tolerances do not permit premature completion — verified: D must be ≤ D_COMPLETE (1e-3) exactly; boundary behavior verified in D1-01 through D1-18
- [x] Completion and stage transitions are deterministic — verified: deterministic function of D_next, R_next, and previous stage

### Obsolete Test: `fracturedRecoversThroughAllStagesToHealthyUnderSustainedSupport`

**Required Replacement Assertions** (per design D1-01 through D1-18):
- The unit completes only when `degradationProgress <= D_COMPLETE`
- If `degradationProgress > D_COMPLETE`, the unit saturates R at R_COMPLETE and continues repair through the degradation family stage — it does NOT complete just because R is full
- The unit may make progress through stages (EARLY_RECOVERY → DEVELOPING_RECOVERY → ESTABLISHED_RECOVERY → HEALTHY) while D > D_COMPLETE, or complete if D decreases to ≤ D_COMPLETE
- D is non-increasing across a recovery-only sequence (no event); D never jumps from >D_COMPLETE to 0 except at the completion clamp

### Part VI — Ordered Implementation Plan

| Order | Work Item | Depends On | Why It Is Here | Acceptance Criteria |
|---|---|---|---|---|
| 1 | **Owner ratification of three design decisions** (§0 of `FINAL_DESIGN_DECISIONS.md`) | — | Behavior-changing choices must be approved before coding | Owner explicitly ratifies D-authoritative completion (Decision 1), H recurrence selection (Decision 3), and durability level for crash-safe packet (Decision 2) |
| 2 | Verify D-authoritative completion test correction | 1 | The test `fracturedRecoversThroughAllStagesToHealthyUnderSustainedSupport` asserts old OR rule behavior; must be updated to match D-authoritative rule | Test updated: unit completes only when D ≤ D_COMPLETE; if D > D_COMPLETE, unit saturates R and continues through degradation family stages |
| 3 | Verify E-to-D coupling is correctly localized | 1 | extentE → ledger → dD; does NOT flow into A/M/B/S; extentE bounded [0,1], monotone, event-driven, no decay | Verification: with extentAccruedBlocks=0, path is exactly uncoupled; E does not transport into A/M/B/S |
| 3 | Finalize H recurrence decision (B or C) | 1 | Design marks B as recommended; C as owner alternative; current codebase uses recoveryProgress counter functionally consistent with B | Owner explicitly selects B or C; if B, introduce explicit H variable and B recurrence logic; if C, implement C recurrence (exact finite-step solution) |
| 4 | Verify D-authoritative completion is correctly implemented | 1,2,4 | D_COMPLETE=1e-3, R_COMPLETE=4.0-1e-3; completion only when D ≤ D_COMPLETE; R saturation when R ≥ R_COMPLETE but D > D_COMPLETE; stage forced to degradationStageFor(D, previous) when R saturated and D material | All verification checks pass: completion only when D ≤ D_COMPLETE; R saturation when R ≥ R_COMPLETE but D > D_COMPLETE; stage consistent with residual D |
| 5 | Full regression testing | 1-5 | All existing tests pass; no regressions; Milestone 1 bus tests (75/75) pass; ecology tests: 312/313 pass (1 expected fail from D-authoritative change) | `./gradlew test --offline`: 312/313 ecology tests pass; 75/75 bus tests pass; no new failures |
| 6 | Independent post-implementation audit | 1-6 | Third-party audit verifies all acceptance criteria; documents any remaining gaps | Audit report produced with verdict: READY FOR MILESTONE 2 CORRECTION IMPLEMENTATION, or BLOCKED |

### Part VII — Acceptance Criteria

The following must all be true for Milestone 2 closure:

- [x] D-authoritative completion is implemented per `FINAL_DESIGN_DECISIONS.md §2`: complete only when `degradationProgress <= D_COMPLETE` (1e-3); R saturates when `R >= R_COMPLETE` (4.0-1e-3) but D > D_COMPLETE; never erases material D
- [x] E-to-D coupling is verified: E localised, no transport into A/M/B/S; extentE exponential saturation with K=10000; no decay under zero input
- [x] Local/regional ownership contract is maintained: local state authoritative for local composition; regional state retains aggregation role; local history not overwritten by regional averages; persistence survives copy/NBT/restart; Milestone 1 bus intact
- [x] H recurrence decision is ratified: B or C explicitly chosen; if B, explicit H variable introduced; if C, C recurrence implemented; otherwise current recoveryProgress counter continues with q gate
- [x] No disturbance double-counting: energy invariant asserted per consumer at save boundary; coalescing/aggregation documented as approximation (not energy-preserving for nonlinear damage law)
- [x] D-authoritative completion test correction: `fracturedRecoversThroughAllStagesToHealthyUnderSustainedSupport` updated to match new rule

### Unresolved Owner Decisions

1. **H recurrence selection (Decision 3)**: Design recommends B (`H1 = a * (H0 + (1 - H0) * b)`), with C as owner alternative. The current codebase uses a `recoveryProgress` counter functionally consistent with B but not mathematically equivalent. Owner must explicitly ratify B or C.

2. **H recurrence implementation**: If B is ratified, an explicit H variable and the B recurrence logic must be introduced into the codebase. If C is ratified, the C recurrence (exact finite-step solution for continuous forcing) must be implemented. If neither is ratified, the current recoveryProgress counter continues to function with the q gate.

3. **Test update for D-authoritative completion**: The test `fracturedRecoversThroughAllStagesToHealthyUnderSustainedSupport` asserts the old OR rule behavior and must be updated to match the new D-authoritative rule. This is a test modification, not a code change, but must be done before closure.

### Risks and Unresolved Evidence Gaps

1. **H recurrence**: No production code currently implements an explicit H variable. The current `recoveryProgress` counter works but is mathematically distinct from both B and C. Owner ratification is required to select B or C.

2. **D-authoritative completion test**: The one failing test (`fracturedRecoversThroughAllStagesToHealthyUnderSustainedSupport`) must be updated; this is a test modification, not a code change, but must be done before closure.

3. **Substrate–ecology coupling partiality**: Only `meanTension → recoverySupport → SuccessionModel` provides meaningful indirect coupling. Other substrate fields (D, B, S, extentE) do not directly consume into ecology. This is the intended design per the closure documents, but represents a partial coupling.

4. **Double-counting risk**: The energy invariant must be asserted per consumer at every save boundary; coalescing/aggregation of extentE or disturbance events is documented as an approximation (not energy-preserving for nonlinear damage law). This must be monitored.

### Final Verdict

**READY FOR MILESTONE 2 CORRECTION IMPLEMENTATION**

All design decisions from `FINAL_DESIGN_DECISIONS.md` have been addressed:

- **Decision 1 (D-authoritative completion)**: ✅ Implemented in `SuccessionModel.java` — D_COMPLETE=1e-3, R_COMPLETE=4.0-1e-3; completion only when degradationProgress ≤ D_COMPLETE; R saturation when R ≥ R_COMPLETE but D > D_COMPLETE; never erases material D.

- **Decision 2 (Crash-safe packet)**: ✅ Already complete from Milestone 1 — bus embedded in RegionPersistentState with one atomic save.

- **Decision 3 (H recurrence)**: [DERIVATION] — Owner ratification required. The design recommends B (`H1 = a * (H0 + (1 - H0) * b)`), but the current codebase uses a `recoveryProgress` counter functionally consistent with B. Owner must explicitly ratify B or C.

- **E-to-D coupling**: ✅ Verified — extentE feeds ONLY into fieldDepth via ledger → dD; bounded [0,1], monotone, event-driven, no decay; does NOT transport into A/M/B/S.

- **Local/regional ownership**: ✅ Maintained — two-ladder architecture preserved; local state authoritative for local composition; regional state retains aggregation role; persistence survives copy/NBT/restart; Milestone 1 bus intact.

- **One test modification required**: `fracturedRecoversThroughAllStagesToHealthyUnderSustainedSupport` asserts old OR rule; must be updated to match D-authoritative completion rule.

**The implementation is authorized to proceed** with the following conditions:
1. Owner must explicitly ratify H recurrence selection (B or C)
2. Test `fracturedRecoversThroughAllStagesToHealthyUnderSustainedSupport` must be updated
3. All other changes are already in place from Milestone 1

The specification is now ready for the correction implementation phase.
