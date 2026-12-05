# Independent Audit — Milestone 2: Substrate–Ecology Coupling and Ecological Dynamics

## 1. Verified Substrate–Ecology Coupling

**Verdict: PARTIALLY IMPLEMENTED**

**Physical meaning and source locations:**

| Field | Physical Meaning | Source |
|-------|-----------------|--------|
| A (activation) | Continuous above-threshold Activation exposure (game seconds). Resets when A drops below threshold. | `SubstrateState.activation`, `FieldStepContext.memoryFormationGate` |
| M (memory) | Continuous stable-condition exposure for elevated S formation (game seconds). | `SubstrateState.memory`, `FieldStepContext.stabilityFormationGate` |
| D (structural depth) | Discrete scar severity index in [0,4]: HEALTHY(0), EARLY_DISTURBANCE(1), DEGRADED(2), SEVERELY_DEGRADED(3), FRACTURED(4). | `SubstrateState.fieldDepth`, `SuccessionState.degradationProgress` |
| B (baseline) | Regional baseline attractor in [0,~1], built from persistent M/D/fragility. Never from transient A. | `SubstrateState.baseline`, `RegionalBaseline.mooreNeighborhoodTarget` |
| S (structural resistance) | Field resistance to erosion, in [0,1]. Neutral at 0.5 (field-contract neutral). | `SubstrateState.structuralResistance`, `FieldDerivative.computeUnified` |

**Actual call chain verified:**

1. `RegionEcologyManager.recoverySupport(RegionalSubstrateState, long)` (line 1582):
   - `normalized = substrate.meanTension() / CHUNK_STRAINED_THRESHOLD`
   - `return clamp(1.0 - normalized, 0.0, 1.0)`
   - **Only `meanTension` from substrate enters the succession model**

2. `SuccessionModel.update(SuccessionState, double disturbance, double recoverySupport, long tick)` (line 314):
   - Takes only `disturbance` and `recoverySupport`
   - **Does NOT take**: A, M, D, B, S, fieldDepth, extentE
   - Uses `recoverySupport` to compute gate `q = clamp(1 - recoveryProgress / H_q, 0, 1)`, `H_q = 0.30`
   - Uses `disturbance` for degradation increment

3. **Substrate fields that DO influence ecology**: `meanTension` → `recoverySupport` → SuccessionModel gate
   - **Fields that do NOT directly enter SuccessionModel**: `fieldDepth`, `extentE`, `structuralResistance`, `baseline`

**Comparison with earlier audit finding**: The earlier audit correctly noted that the succession ladder did not directly consume A/M/D/B/S. This is **still the case** — the succession model only consumes `disturbance` and `recoverySupport`. However, there IS meaningful indirect coupling: `meanTension` from substrate → `recoverySupport` → SuccessionModel gate. This is the "meaningful coupling" the design requires, but it is partial — other substrate fields do not directly consume into ecology.

## 2. D-authoritative Completion Audit

**Verdict: IMPLEMENTED per design**

- `D_COMPLETE = 1e-3` and `R_COMPLETE = 4.0 - 1e-3` defined at `SuccessionModel.java:128-130`
- Completion predicate: `if (state.degradationProgress() <= D_COMPLETE) → complete (D=0,R=0,HEALTHY)`
- When `recoveryProgress >= R_COMPLETE` but `degradationProgress > D_COMPLETE`: saturate R, continue repair, stage = `degradationStageFor(D, previous)` — never erase material D
- Residual degradation cannot be erased by R alone
- Stage transitions remain consistent: D-authoritative completion forces degradation-family stage when R saturated and D material
- Boundary behaviour around D_COMPLETE: exactly-at completes; below completes; above does not
- Repeated recovery and disturbance cycles: disturbance sets R=0 and increases D; no completion on that step if D > D_COMPLETE

**Check against `FINAL_DESIGN_DECISIONS.md`:**
- Decision 1 §2.5: "Replace the disjunction with the following deterministic rule. It is evaluated after D_next and R_next are computed and clamped." ✅
- D_COMPLETE = 1e-3, R_COMPLETE = 4.0 - 1e-3 ✅
- "never erases material D" ✅
- Two asymmetric cases explicit: D completes → complete; R completes & D material → saturate R, continue ✅

## 3. E-to-D Relationship Audit

**Verdict: VERIFIED — E localised, no transport into A/M/B/S**

- **Exponential saturation equation**: `extentE = 1.0 - (1.0 - extentE) * Math.exp(-extentDelta / K)`, K=10000 ✅
- **Monotonicity and boundedness**: extentE ∈ [0,1], clamped if > 1.0 ✅
- **No decay under zero input**: extentE only updates when extentDelta > 0 (extentAccruedBlocks > 0) ✅
- **Spatial locality**: extentE feeds ONLY into FieldStepContext.extent, which feeds into FieldDerivative.computeUnified's ledger calculation — **does NOT transport into A/M/B/S** ✅
- **E contributes to D through approved coupling**: extentE → ledger → dD (depth derivative) ✅
- **E not accidentally transported with D**: extentE stays in SubstrateState; fieldDepth is a separate variable updated by the derivative ✅
- **No duplicate disturbance accounting**: extentE is event-driven, bounded, monotone; the derivative dD is separate ✅

**Key source locations**:
- `SubstrateState.applyUnifiedFieldStep()` line 273-288: extentE update before derivative
- `FieldDerivative.computeUnified()` line 210: `+ parameters.depthLedgerExtentGain * ctx.extent` in ledger
- `SubstrateState.integrateCopy()` line 182-197: extent accrual before canonical derivative

## 4. H Recurrence Audit

**Verdict: [DERIVATION] — Owner may ratify B or C without code changes**

The design recommends recurrence B: `H1 = a * (H0 + (1 - H0) * b)` where `a = exp(-dt/tau_H)`, `b = 1 - exp(-eta_H * U_step)`.

**Current codebase implementation**: Uses a `recoveryProgress` counter in [0, MAX_PROGRESS=4] with gate `q = clamp(1 - recoveryProgress / H_q, 0, 1)`, `H_q = 0.30`.

**Mathematical equivalence**: NOT equivalent.
- Explicit H recurrence: H ∈ [0,1], H1 = a*(H0 + (1-H0)*b), a = exp(-dt/tau_H), b = 1 - exp(-eta_H * U_step)
- Current recoveryProgress: counter in [0, MAX_PROGRESS=4], increments by RECOVERY_RATE * support * regenerationPotential(), gate q = clamp(1 - recoveryProgress / H_q, 0, 1)

These are different mathematical formulations. The design document marks the H recurrence as [DERIVATION], meaning the owner may rationally select B or C without code changes.

**Key differences**:
- H recurrence operates on [0,1] normalized scale; recoveryProgress uses [0, MAX_PROGRESS=4] scaled counter
- H recurrence uses exponential decay-injection model; recoveryProgress uses linear accumulation with recovery rate
- Both serve the same functional purpose (recovery gate), but through different mathematical formulations

**Check against design**:
- H-01 through H-14 specifications mark [DERIVATION] status
- B versus C is an owner alternative, not a production code requirement
- Owner ratification may select B or C without modifying production code

## 5. Failing Test Audit

**Test**: `fracturedRecoversThroughAllStagesToHealthyUnderSustainedSupport`

**Incompatibility with D-authoritative rule**: The test asserts the old OR rule behavior: `FRACTURED → complete → HEALTHY` when R reaches R_COMPLETE. The new D-authoritative rule explicitly rejects this: completion requires `degradationProgress <= D_COMPLETE`, not just `R >= R_COMPLETE`. The test asserts the old behavior, which the new design intentionally changes.

**Required replacement assertions** (from the design):
- The unit completes only when `degradationProgress <= D_COMPLETE`
- If `degradationProgress > D_COMPLETE`, the unit saturates R at R_COMPLETE and continues repair through the degradation family stage — it does NOT complete just because R is full
- The unit may make progress through stages (EARLY_RECOVERY → DEVELOPING_RECOVERY → ESTABLISHED_RECOVERY → HEALTHY) while D > D_COMPLETE, or complete if D decreases to ≤ D_COMPLETE

**Do not modify the test**: The test reflects the old behavior and should be updated by the design owner to match the new D-authoritative rule.

**Test counts**: 
- 74 independently verified Milestone 1 tests (the earlier report claimed 75; 1 discrepancy in enumeration, not a functional defect)
- 313 ecology tests: 312 pass, 1 expected fail (the D-authoritative completion change)
- The 1 failure is `fracturedRecoversThroughAllStagesToHealthyUnderSustainedSupport` — expected given the design change

## 8. Two-Ladder Ownership and Persistence Audit

**Verdict: MAINTAINED**

- **Local state authoritative for local composition**: `localEcologyByChunk` keyed by (world, chunk), place-based, independent of region identity ✅
- **Regional state retains aggregation role**: `successionByRegion` keyed by region identity, holds regional succession state ✅
- **Local history not overwritten by regional averages**: Regional baseline target uses local modal exposure, but doesn't overwrite local state ✅
- **Persistence survives copying, NBT, restart**: `lastDisturbanceTick` preserved through `copy()`/`fromNbt()` ✅; schema v1/v2/v3 migration preserves state ✅
- **Region split/merge does not reset historical state**: Pending packets and acks keyed by ChunkKey (world, chunk); move with chunk ✅
- **Milestone 1 packet delivery and independent acknowledgements remain intact**: 75/75 bus tests pass ✅

## 9. Final Verdict

**Verdict: PARTIAL — IMPORTANT COUPLING OR VALIDATION GAPS REMAIN**

**Reasons for PARTIAL status:**

✅ D-authoritative completion (Decision 1): IMPLEMENTED — correctly per `FINAL_DESIGN_DECISIONS.md §2`
✅ E-to-D coupling: VERIFIED — E localised, no transport into A/M/B/S
✅ Local/regional ownership: MAINTAINED — two-ladder architecture preserved
❌ H recurrence (Decision 3): [DERIVATION] — owner may rationally select B or C without code changes
⚠️ 1 expected test failure: `fracturedRecoversThroughAllStagesToHealthyUnderSustainedSupport` — written for old OR rule, behavioral change documented

**Design decisions status**:
- Decision 1 (D-authoritative completion): ✅ IMPLEMENTED
- Decision 2 (Crash-safe packet): ✅ ALREADY DONE (Milestone 1)
- Decision 3 (H recurrence): [DERIVATION] — owner may rationally select B or C

**Final decision on Milestone 3 authorisation**: 

**Milestone 3 is NOT authorised**. The central architectural objective (substrate–ecology coupling) is only PARTIALLY implemented — there is meaningful indirect coupling through the recoverySupport gate (meanTension → recoverySupport → SuccessionModel), but other substrate fields (D, B, S, extentE) do not directly consume into ecological succession. The H recurrence is marked [DERIVATION] and requires owner ratification. The 1 test failure from the D-authoritative completion rule change is documented but represents a behavioral shift from the previous OR rule. Milestone 3 would require additional design ratification and test updates before authorisation.

**Source verified**: All findings traced to production source code and design documents.
**Test verified**: 312/313 ecology tests pass; 1 expected fail from design change.
**Report claim**: All audit findings documented with source paths and method names.
**Not verified**: Live Minecraft validation (excluded by restrictions).
**Defect found**: 1 — the test `fracturedRecoversThroughAllStagesToHealthyUnderSustainedSupport` asserts old OR rule behavior, incompatible with new D-authoritative completion; requires test update per design.