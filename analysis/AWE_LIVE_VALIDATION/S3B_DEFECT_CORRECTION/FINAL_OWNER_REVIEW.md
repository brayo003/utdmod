# S3-B Defect Correction: Final Owner Review

**Date:** 2026-12-05  
**Branch:** `defect-correction-baseline` @ `a63713e`  
**Purpose:** Consolidate all decisions requiring explicit owner approval before implementation begins.

---

## Summary of Findings

The S3-B semantic investigation identified **six compounding implementation defects** that prevent the required surface treatment (COARSE_DIRT exposure, DEAD_BUSH placement) from activating in a fresh DORMANT region under delivered forestry disturbance:

| Defect | Classification | Root Cause |
|--------|----------------|------------|
| **D1** — Recovery latency not wired | Implementation defect | `recoveryQualified()` defined but zero call sites; `lastDisturbanceTick` written but never read |
| **D2** — H-recurrence not deployed | Implementation defect | Working tree has Formulation B + gate; deployed JAR predates this |
| **D3** — Exposure unreachable in dark forest | Implementation defect | `EXPOSURE_TARGET[1..2]` too low for dark forest intactness (0.337 min) even before refuge suppression |
| **D4** — Energy accounting/telemetry mismatch | Implementation defect | Felled logs classified as MINING (0.02 energy) but semantic telemetry labels all 104 as FORESTRY |
| **D5** — Stability ratchet | Implementation defect | `ecologicalStability` climbs to ~1.0 during quiet, halving per-tree damage (0.1167 → 0.0667) |
| **D6** — Policy misrouting (Rule R) | Implementation defect | Blended `effectiveStage` routes degraded units to recovery when neighbours are healthier |

**Classification:** `IMPLEMENTATION_DEFECT (COMPOUND)` — code does not match approved design (WP1–WP7, M1–M5, FINAL_DESIGN_DECISIONS).

**Run 1 S3-B verdict remains:** **FAIL** (surface treatment) — historical record preserved, not revised.

---

## Decisions Requiring Owner Approval

### Decision 1: Stability Fix Variant (D5)

**Context:** `ecologicalStability` ratchets to 1.0 during quiet periods, reducing per-tree damage by 57%. Two correction variants:

| Variant | Mechanism | Pros | Cons |
|---------|-----------|------|------|
| **Option A** (Preferred) | Stability couples to substrate S (structural resistance): `target = 0.3 + 0.7×S`; converges at 5%/step | Architecturally consistent; eliminates ratchet; stability reflects actual substrate state | Requires substrate S access in `SuccessionModel.recover()`; new dependency |
| **Option B** (Fallback) | Stability decays toward baseline (0.5) during quiet: `S += (0.5 - S) × 0.02` | Self-contained; no new dependencies; simpler to test | Less ecologically grounded; baseline 0.5 is arbitrary |

**Recommendation:** **Option A** — creates architectural unity between ecological stability and substrate structural resistance. Option B available if substrate coupling proves problematic.

**Owner Decision Required:** Select Option A or Option B.

---

### Decision 2: Biome Exposure Factors (D3)

**Context:** Dark forest intactness (0.337 min) exceeds severity 1–2 exposure targets even without refuge. Corrections needed:

| Parameter | Current | Proposed | Rationale |
|-----------|---------|----------|-----------|
| `EXPOSURE_TARGET[1]` | 0.06 | 0.15 | 2.5× increase |
| `EXPOSURE_TARGET[2]` | 0.22 | 0.40 | 1.8× increase |
| `REFUGE_EXPOSURE_SUPPRESSION` | 0.90 | 0.70 | Less absolute refuge protection |
| Biome factor (dark forest) | 1.0 | 1.3 | Moderate biome modulation |
| Biome factor (forest/taiga) | 1.0 | 1.1 | Slight increase |
| Biome factor (plains/savanna) | 1.0 | 1.0 | Baseline |
| Biome factor (desert/badlands) | 1.0 | 0.8 | Lower intactness |

**Combined effect at severity 2, dark forest, peak disturbance:** `exposureTarget ≈ 0.21` → ~10% columns eligible (vs 0% currently).

**Risk:** Over-correction could cause exposure in healthy regions. Mitigated by L1 test (healthy region must not expose) and L5 live validation.

**Owner Decision Required:** Confirm biome factor values or provide alternatives.

---

### Decision 3: AWE-7 Reference Regeneration

**Context:** Four corrections (D1, D2, D3, D5) change production equations → AWE-7 digest **will change**.

| Aspect | Impact |
|--------|--------|
| Headless test outputs (7 CSVs) | Will differ — recovery timing, degradation trajectories, visual counters, stability |
| Historical Run 1 evidence | **PRESERVED** — read-only, never modified |
| Deployed JAR (session-01) | **PRESERVED** as `.bak-pre-run1` |
| WP1–WP7 headless corpus | Must be regenerated as v2 |

**Regeneration procedure:** Single regeneration after all corrections deployed → capture 7 CSVs → new manifest → owner ratifies new digest.

**Owner Decision Required:** Authorize AWE-7 reference regeneration and adoption of v2 digest.

---

### Decision 4: S3-B Re-Run Strategy

**Context:** Even with all corrections, 104 logs in fresh dark forest **cannot reach SEVERELY_DEGRADED** (mathematical limit: need ~378 logs). The canonical S3-B gate "continue cutting until SEVERELY_DEGRADED" requires:

| Option | Description | Pros | Cons |
|--------|-------------|------|------|
| **Option 3 (Recommended)** | Provide pre-degraded baseline world (region pre-STRAINED via combined mining+forestry), then deliver forestry disturbance | Exercises surface gate at severity 2+; matches canonical spec "DEAD_BUSH appears at STRAINED+" | Requires world preparation |
| **Combined Mechanics** | Deliver mining + forestry simultaneously in fresh region | No pre-prep; tests multi-mechanic interaction | More complex; harder to isolate forestry surface treatment |
| **Accept as Intended** | Amend S3-B to scope degradation to pre-STRAINED regions only | No code change needed | Contradicts canonical spec requiring forestry surface treatment demonstration |

**Recommendation:** **Option 3** — pre-degraded baseline world. This is what `S3B_LIVE_OBSERVATION_ADDENDUM.md` Option 3 proposed.

**Owner Decision Required:** Authorize pre-degraded baseline world preparation and S3-B re-run.

---

### Decision 5: Implementation Authorization Boundary

**Context:** All specifications complete. Implementation requires explicit authorization.

| Authorization | Scope |
|---------------|-------|
| **Phase 1–2** (D2, D5) | Deploy H-recurrence + stability fix |
| **Phase 3** (D1) | Wire latency gate + unify clock base |
| **Phase 4** (D3) | Biome-aware exposure correction |
| **Phase 5** (D6) | Rule R fix |
| **Phase 6** (D4) | Telemetry alignment |
| **AWE-7 Regeneration** | Single regeneration after all phases |
| **Live Validation (L5)** | S3-B re-run in fresh world with pre-STRAINED baseline |

**Owner Decision Required:** Explicit authorization for each phase (can be batched) and for live validation.

---

## Unresolved Uncertainties

| Uncertainty | Impact | Resolution Path |
|-------------|--------|-----------------|
| **Exact substrate S access in `SuccessionModel.recover()` (Option A)** | Medium — requires API change | If Option A chosen, design helper method in `RegionEcologyManager` to pass S; if problematic, fall back to Option B |
| **Biome detection for modded biomes** | Low | Default factor 1.0; log unknown biome |
| **Clock unification edge cases (region split/merge, time commands)** | Medium | L3 replay tests with time manipulation; `world.getTime()` is monotonic |
| **H-recurrence + latency double-suppression of recovery** | Low | L1 tests verify recovery still starts post-cessation within 2000 ticks |
| **Pre-STRAINED world preparation method** | Medium | Combined mining+forestry in separate session; verify region state before forestry cut |

---

## Recommended Choices Summary

| Decision | Recommendation |
|----------|----------------|
| Stability fix | **Option A** (substrate-coupled) — architecturally superior; Option B fallback |
| Biome factors | **dark_forest=1.3, forest/taiga=1.1, plains=1.0, desert=0.8** — conservative initial values |
| AWE-7 regeneration | **Authorized** — single regeneration after all corrections |
| S3-B re-run | **Option 3** — pre-degraded baseline world (combined mechanics prep) |
| Implementation | **Phased** — D2 → D5 → D1 → D3/D6 (parallel) → D4; AWE-7 single regeneration |

---

## Explicit Implementation Authorization Boundary

**NO IMPLEMENTATION MAY BEGIN UNTIL ALL FIVE DECISIONS ARE RECORDED:**

1. [ ] Stability fix variant selected (Option A / Option B)
2. [ ] Biome exposure factors confirmed
3. [ ] AWE-7 regeneration authorized
4. [ ] S3-B re-run strategy authorized (Option 3 / Combined Mechanics / Accept as Intended)
5. [ ] Implementation phases authorized (can be batched: Phases 1–2, Phase 3, Phases 4–5, Phase 6)

**After authorization:** Implementation proceeds per `IMPLEMENTATION_SEQUENCE.md`. No code changes before authorization recorded.

---

## Evidence Package for Owner Review

All specification documents available in `analysis/AWE_LIVE_VALIDATION/S3B_DEFECT_CORRECTION/`:

1. `DEFECT_CORRECTION_SPECIFICATION.md` — Complete proposed corrections with equations
2. `DEFECT_INTERACTION_ANALYSIS.md` — Dependency graph, root causes, interaction effects
3. `MATHEMATICAL_REACHABILITY_ANALYSIS.md` — Quantitative derivations, disturbance requirements, exposure reachability
4. `ACCEPTANCE_TEST_MATRIX.md` — 80+ test specifications across L1–L5 layers
5. `AWE7_AND_REGRESSION_IMPACT.md` — Digest implications, regression requirements
6. `IMPLEMENTATION_SEQUENCE.md` — Ordered phases, dependencies, rollback boundaries, timeline
7. `FINAL_OWNER_REVIEW.md` — This document

**All source traces, mathematical derivations, and test specifications are explicit and auditable.** No hidden assumptions or untraceable recommendations.

---

## Final Classification

**SPECIFICATION_READY_FOR_OWNER_APPROVAL**

All six defects traced to production code, contradictions resolved, proposed equations explicit, every correction has testable acceptance criteria. The specification is complete and ready for owner review and authorization.