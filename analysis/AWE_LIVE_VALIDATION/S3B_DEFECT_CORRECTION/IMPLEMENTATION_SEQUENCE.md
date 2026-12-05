# S3-B Defect Correction Implementation Sequence

**Date:** 2026-12-05  
**Branch:** `defect-correction-baseline` @ `a63713e`  
**Status:** Specification only — no implementation authorized  
**Prerequisites:** All seven specification documents complete; owner review complete

---

## 1. Implementation Principles

1. **Minimal changes** — Only modify what is necessary to correct the six defects.
2. **No coefficient tuning** — Approved constants unchanged; only wiring, logic, and parameters explicitly identified as defective.
3. **Preserve determinism** — All changes maintain fixed-seed reproducibility.
4. **Atomic commits** — Each defect correction committed separately with full test coverage.
5. **Rollback boundaries** — Each commit independently revertible without breaking other corrections.
6. **AWE-7 regeneration** — Single regeneration after all corrections deployed (cleaner audit).

---

## 2. Ordered Correction Sequence

### Phase 0: Pre-Implementation Validation (No Code Changes)

| Step | Action | Owner Decision Required |
|------|--------|------------------------|
| 0.1 | Verify working tree state matches `a63713e` + 91 dirty entries | No |
| 0.2 | Confirm deployed JAR `.bak-pre-run1` preserved | No |
| 0.3 | Run full test suite (`./gradlew test`) — baseline 1,659 tests pass | No |
| 0.4 | Run offline verification (`./gradlew runOfflineVerification`) — baseline 7 CSVs pass | No |
| 0.5 | Owner reviews and approves this implementation sequence | **YES** |
| 0.6 | Owner selects stability fix variant (Option A vs Option B) | **YES** |
| 0.7 | Owner confirms biome factor initial values | **YES** |
| 0.8 | Owner authorizes AWE-7 reference regeneration | **YES** |

---

### Phase 1: H-Recurrence Deployment (D2)

**Commit:** `feat(s3b): deploy Formulation B H-recurrence and recovery gate`

**Files Modified:**
- `SuccessionModel.java` — already contains correct implementation in working tree
- *No other files* — working tree already has the correct code

**Changes:** None — the working tree `SuccessionModel.update()` (lines 350–431) already contains:
- Formulation B recurrence (lines 363–394)
- `q = clamp(1 - H/H_q, 0, 1)` gate (line 394)
- Gate used in recovery logic (lines 409–421)

**Verification:** The deployed JAR lacks this; rebuilding from working tree deploys it.

**Tests Required (must pass before next phase):**
- D2-L1-01 through D2-L1-13 (H-recurrence math)
- D2-L2-01 through D2-L2-05 (integration with update)
- All existing SuccessionModel tests (1,659 total)

**Rollback:** `git revert <commit>` — restores pre-H-recurrence `update()` (but working tree has it; would need to revert the working tree changes too).

**Risk:** LOW — working tree code already reviewed in S3B_ARCHITECTURAL_REACHABILITY_AUDIT; only deployment was missing.

---

### Phase 2: Stability Ratchet Fix (D5)

**Commit:** `fix(s3b): eliminate ecological stability ratchet`

**Files Modified:**
- `SuccessionModel.java` — `recover()` method (lines 498–540)

**Option A (Preferred — Substrate-Coupled):**
```java
// In recover(), REPLACE lines 516:
double substrateS = getSubstrateStructuralResistance(state);  // NEW helper
double targetStability = 0.3 + 0.7 * substrateS;
double currentStability = state.ecologicalStability();
state.setEcologicalStability(currentStability + (targetStability - currentStability) * 0.05);
```

**Option B (Fallback — Decay to Baseline):**
```java
// In recover(), ADD after line 516:
if (support == 0.0 && energy == 0.0) {
    // Quiet period: decay toward baseline
    double baseline = DEFAULT_STABILITY;  // 0.5
    double current = state.ecologicalStability();
    state.setEcologicalStability(current + (baseline - current) * 0.02);
}
```

**Dependencies:** 
- Option A requires access to substrate S. Add parameter to `recover()` or read from `RegionEcologyManager` context.
- Option B is self-contained.

**Tests Required:**
- D5-L1-01 through D5-L1-07
- D5-L2-01
- All existing tests (no regression)

**Rollback:** Revert `recover()` to previous version.

**Risk:** MEDIUM — Stability affects degradation damage, recovery speed, and long-term dynamics. Option B lower risk.

---

### Phase 3: Recovery Latency Wiring + Clock Unification (D1)

**Commit:** `feat(s3b): wire recovery latency gate and unify clock base`

**Files Modified:**
1. `SuccessionModel.java` — `update()` method (lines 408–412)
2. `RegionEcologyManager.java` — region and local step call sites

**Changes in `SuccessionModel.update()`:**
```java
// Line ~408: CHANGE from:
} else if (support > 0.0 && state.degradationProgress() > 0.0) {
    if (q > 0.0) {
        recover(state, support);
        return Transition.RECOVER;
    }
// TO:
} else if (support > 0.0 && state.degradationProgress() > 0.0) {
    if (q > 0.0 && recoveryQualified(state, tick)) {  // ADD latency check
        recover(state, support);
        return Transition.RECOVER;
    }
```

**Changes in `RegionEcologyManager.java`:**
```java
// Line ~1622 (region step): CHANGE tick source
SuccessionModel.update(succession, disturbance, recoverySupport, world.getTime());

// Line ~1738 (local step): VERIFY already uses world.getTime()
SuccessionModel.update(local.succession(), activeDisturbance, localRecovery, simulationTick);
```

**Verify `disturbanceFreeTicks()` uses world time:**
```java
// SuccessionModel.java:238 — tick parameter MUST be world.getTime()
public static long disturbanceFreeTicks(SuccessionState state, long tick) {
    return Math.max(0L, tick - state.lastDisturbanceTick());
}
```

**Tests Required:**
- D1-L1-01 through D1-L1-10 (latency math)
- D1-L2-01 through D1-L2-04 (persistence)
- D1-L3-01 through D1-L3-03 (bus replay)
- Clock unification: verify `lastDisturbanceTick` comparable across region/local/restart

**Rollback:** Revert `update()` recovery branch and call site tick sources.

**Risk:** HIGH — Clock unification affects all succession timing. Must verify:
- Region step uses `world.getTime()` (not `TensionServerTick`)
- Local step already uses `world.getTime()` ✓
- `lastDisturbanceTick` persisted and restored correctly ✓ (already in working tree)

---

### Phase 4: VisualPattern Exposure Correction (D3)

**Commit:** `feat(s3b): biome-aware exposure targets for surface treatment reachability`

**Files Modified:**
- `VisualPattern.java` — constants and `degradationPlan()`

**Changes:**
```java
// Lines 87–93: ADJUST EXPOSURE_TARGET
private static final double[] EXPOSURE_TARGET = {0.00, 0.15, 0.40, 0.55, 0.58};

// Line 80: REDUCE refuge suppression
public static final double REFUGE_EXPOSURE_SUPPRESSION = 0.70;  // was 0.90

// Line 348: ADD biome parameter to degradationPlan
public static DegradationPlan degradationPlan(long seed, int x, int z, int severity,
                                              double groundDisturbance,
                                              double vegetationCondition, boolean mining,
                                              BiomeCategory biome) {  // NEW

    double biomeExposureFactor = switch (biome) {
        case DARK_FOREST, OLD_GROWTH -> 1.3;
        case FOREST, TAIGA -> 1.1;
        case PLAINS, SAVANNA -> 1.0;
        case DESERT, BADLANDS -> 0.8;
        default -> 1.0;
    };

    // Line 360: APPLY biome factor
    double exposure = exposureTarget(index, groundDisturbance, vegetationCondition)
        * refugeExposureFactor * biomeExposureFactor;
```

**Add BiomeCategory enum** (or use existing biome detection):
```java
// In VisualPattern or RegionEcologyManager
enum BiomeCategory { DARK_FOREST, OLD_GROWTH, FOREST, TAIGA, PLAINS, SAVANNA, DESERT, BADLANDS, OTHER }
```

**Call site update in `RegionEcologyManager.applySuccessionAction()`:**
```java
// Get biome at surfacePos
BiomeCategory biome = getBiomeCategory(world, surfacePos);
VisualPattern.DegradationPlan plan = VisualPattern.degradationPlan(
    seed, surfacePos.getX(), surfacePos.getZ(), severity,
    succession.groundDisturbance(), succession.vegetationCondition(),
    treatment == SurfaceTreatment.EXPOSE_GRAVEL, biome);
```

**Tests Required:**
- D3-L1-01 through D3-L1-10 (exposure math)
- D3-L5-01 through D3-L5-03 (live validation — requires authorization)
- Cross-biome: dark forest, plains, forest, desert

**Rollback:** Revert `EXPOSURE_TARGET`, `REFUGE_EXPOSURE_SUPPRESSION`, `degradationPlan()` signature.

**Risk:** MEDIUM — Biome detection adds complexity. Fallback: global target increase without biome factor (Option B in spec).

---

### Phase 5: Policy Routing Fix (D6)

**Commit:** `fix(s3b): Rule R respects authoritative local succession state`

**Files Modified:**
- `RegionEcologyManager.java` — `applySuccessionAction()` (lines 2256–2271)

**Changes:**
```java
// Line 2256: CHANGE from:
if (succession.isRecovering() || effectiveStage.isRecovery()) {
// TO:
if (succession.isRecovering()) {
    // Authoritative local state is recovering → recovery routing
    int recoveryIndex = succession.stage().index();
// ADD ELSE IF for blended recovery but local degraded:
} else if (effectiveStage.isRecovery() && !succession.isRecovering()) {
    // Blended stage is recovery but local is degraded → degradation routing
    int severity = Math.max(policySeverity(policy), succession.stage().index());
    // ... degradation routing (fall through to switch below)
    // Skip recovery routing entirely
}
```

**Tests Required:**
- D6-L1-01 through D6-L1-06
- D6-L2-01
- INT-04 (D1,D2,D5,D6 integration)

**Rollback:** Revert Rule R logic to previous version.

**Risk:** LOW — Localized logic change; well-tested by D6-L1-03/04.

---

### Phase 6: Telemetry Alignment (D4)

**Commit:** `fix(s3b): align semantic telemetry with disturbance energy accounting`

**Files Modified:**
- `ResearchPerturbationBridge.java` — `applyForestryPerturbation()` (line 260)

**Changes:**
```java
// Line 260: CHANGE telemetry type for felled logs
if (matureTree) {
    recordLiveSemanticPerturbation(chunkPos, PerturbationType.FORESTRY, "mature_tree", ...);
} else {
    recordLiveSemanticPerturbation(chunkPos, PerturbationType.MINING, "felled_log", ...);  // MINING type
}
```

**Tests Required:**
- D4-L1-01 through D4-L1-05
- D4-L2-01

**Rollback:** Revert telemetry type to FORESTRY for all.

**Risk:** VERY LOW — Observability only; no behavioral change.

---

## 3. Dependency and Rollback Matrix

| Phase | Depends On | Can Rollback Independently | Breaks If Rolled Back |
|-------|------------|---------------------------|----------------------|
| 1 (D2) | None | Yes | — |
| 2 (D5) | 1 | Yes | D1 latency uses stability |
| 3 (D1) | 1, 2 | Yes | D3/D6 use latency |
| 4 (D3) | 1, 2, 3 | Yes | — |
| 5 (D6) | 1, 2, 3 | Yes | — |
| 6 (D4) | None | Yes | — |

**Critical Path:** 1 → 2 → 3 → 4, 5 (parallel) → 6

---

## 4. Required Owner Decisions Before Implementation

| Decision | Options | Default Recommendation | Document Reference |
|----------|---------|------------------------|-------------------|
| Stability fix variant | Option A (substrate-coupled) vs Option B (decay to baseline) | Option A | DEFECT_CORRECTION_SPECIFICATION.md §D5 |
| Biome exposure factors | Exact multipliers per biome category | dark_forest=1.3, forest=1.1, plains=1.0, desert=0.8 | DEFECT_CORRECTION_SPECIFICATION.md §D3 |
| AWE-7 regeneration timing | Phased vs single | Single after all phases | AWE7_AND_REGRESSION_IMPACT.md §5.1 |
| Live validation authorization | After which phase | After all phases + L1–L4 pass | ACCEPTANCE_TEST_MATRIX.md |
| Pre-STRAINED baseline for S3-B | Provide pre-degraded world vs combined mechanics | Pre-degraded world | S3B_LIVE_OBSERVATION_ADDENDUM.md Option 3 |

---

## 5. Risk Register

| Risk ID | Phase | Description | Likelihood | Impact | Mitigation |
|---------|-------|-------------|------------|--------|------------|
| R1 | 1 | H-recurrence introduces numerical instability | Low | High | L1 tests for bounds [0,1]; Formulation B proven bounded |
| R2 | 2 | Stability fix Option A couples to substrate S incorrectly | Medium | High | Option B fallback; mock substrate in L1 tests |
| R3 | 3 | Clock unification breaks region/local sync | Medium | High | L3 replay tests with mixed scenarios; verify monotonic `world.getTime()` |
| R4 | 4 | Biome detection fails for modded/unknown biomes | Low | Low | Default factor 1.0; log warning |
| R5 | 4 | Over-exposure in healthy regions | Low | High | L1 test D3-L1-03; L5 test D3-L5-03 |
| R6 | 5 | Rule R change breaks legitimate recovery routing | Low | Medium | L1 test D6-L1-05 (recovering local still routes to recovery) |
| R7 | All | AWE-7 digest change breaks downstream | Medium | High | Document exact changes; provide migration; owner ratifies new digest |

---

## 6. Timeline Estimate (Engineering Days)

| Phase | Implementation | Testing (L1–L3) | Review | Total |
|-------|---------------|-----------------|--------|-------|
| 1 (D2) | 0.5 days | 1 day | 0.5 days | 2 days |
| 2 (D5) | 1 day | 1.5 days | 0.5 days | 3 days |
| 3 (D1) | 1 day | 1.5 days | 0.5 days | 3 days |
| 4 (D3) | 1.5 days | 2 days | 0.5 days | 4 days |
| 5 (D6) | 0.5 days | 1 day | 0.5 days | 2 days |
| 6 (D4) | 0.5 days | 0.5 days | 0.5 days | 1.5 days |
| **AWE-7 Regeneration** | **1 day** | **1 day** | **0.5 days** | **2.5 days** |
| **TOTAL** | | | | **~18 days** |

**Note:** Phases 4 and 5 can run in parallel after Phase 3.

---

## 6. Go/No-Go Criteria Per Phase

| Phase | Go Criteria |
|-------|-------------|
| 1 | All D2-L1/L2 tests pass; 1,659 existing tests pass |
| 2 | All D5-L1/L2 tests pass; stability ≤ 0.7 after 100 quiet steps (Option B) or substrate-coupled (Option A) |
| 3 | All D1-L1/L2/L3 tests pass; latency gate triggers at correct ticks; clock unification verified |
| 4 | All D3-L1 tests pass; dark forest severity 2 exposes ≥10 columns; healthy region exposes 0 |
| 5 | All D6-L1/L2 tests pass; local degraded in RECOVERY region routes to severity 2 |
| 6 | All D4-L1/L2 tests pass; semantic telemetry energy = RegionHistory energy |
| **All** | **Full test suite (1,659) passes; offline verification (7 CSVs) passes** |

---

## 7. Post-Implementation

1. **Regenerate AWE-7 reference** (single regeneration)
2. **Archive old reference** as `AWE7_REFERENCE_v1/`
3. **Install new reference** as `AWE7_REFERENCE_v2/`
4. **Update `AWE_LIVE_MANIFEST.sha256`**
5. **Owner ratifies new AWE-7 reference**
6. **Authorize live validation (L5)** for S3-B re-run
7. **Execute S3-B re-run** in fresh disposable world with pre-STRAINED baseline (or combined mechanics)
8. **Record results** in `CAMPAIGN_EVIDENCE/S3-B/RERUN/`

---

## 8. Final Authorization Boundary

**This specification is complete.** The following require explicit owner authorization before proceeding:

1. **Implementation authorization** for each phase (can be batched)
2. **Stability fix variant selection** (Option A vs B)
3. **Biome factor values** confirmation
4. **AWE-7 regeneration authorization**
5. **Live validation (L5) authorization** — separate from implementation

**No code changes, no Minecraft launches, no JAR replacements, no Git commits** until all five authorizations recorded.