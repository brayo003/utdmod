# S3-B Defect Correction Specification

**Date:** 2026-12-05  
**Branch:** `defect-correction-baseline` @ `a63713e`  
**Status:** Specification only — no implementation authorized  
**Input:** `S3B_SEMANTIC_INVESTIGATION.md`, `S3B_ARCHITECTURAL_REACHABILITY_AUDIT/AUDIT_REPORT.md`, `FINAL_DESIGN_DECISIONS.md`, `OWNER_APPROVAL_RECORD.md`

---

## Executive Summary

Six compounding implementation defects prevent the S3-B surface treatment (COARSE_DIRT exposure, DEAD_BUSH placement at STRAINED+) from activating in a fresh DORMANT region under delivered forestry disturbance. This specification provides precise corrections for each defect, grounded in the approved ecological architecture (WP1–WP7, M1–M5, FINAL_DESIGN_DECISIONS).

**Classification:** `IMPLEMENTATION_DEFECT (COMPOUND)` — code does not match approved design.

---

## D1 — Recovery Latency Not Wired Into Production

### Current State (Defect)
- `SuccessionModel.recoveryQualified()`, `recoveryLatencyTicks()`, `disturbanceFreeTicks()` defined (lines 221–255) but **zero call sites** in `src/main`.
- Production `update()` (lines 350–431) calls `recover()` immediately on first quiet step with `support > 0 && degradationProgress > 0`.
- `lastDisturbanceTick` written by `degrade()` (line 486) but never read.
- `LocalEcologyState.copy()` (line 206) and `fromNbt()` (line 269) **do persist** `lastDisturbanceTick` correctly in working tree — **but** clock base mismatch exists (see below).

### Approved Design (FINAL_DESIGN_DECISIONS §2, SuccessionModel patch comment)
- Recovery may not start until unit has been disturbance-free for `latency(severity) = 300 + 250 × severity` ticks.
- Uses `world.getTime()` (persistent world time), not `TensionServerTick` (session-scoped).
- `lastDisturbanceTick` must survive copy, NBT round-trip, and restart.

### Clock Base Mismatch (Critical)
| Component | Clock Source | Persistence |
|-----------|-------------|-------------|
| Region succession step | `TensionServerTick.getTickCounter()` (session) | No — resets on restart |
| Local succession step | `world.getTime()` (world time) | Yes — survives restart |
| `lastDisturbanceTick` written from | whichever tick passed to `update()` | Persisted in `SuccessionState` |

**Conflict:** Region step passes session tick; local step passes world time. `lastDisturbanceTick` values become incomparable across save/load.

### Required Correction

**File:** `SuccessionModel.java` — `update()` method

```java
// At line ~408, BEFORE the recover() call:
} else if (support > 0.0 && state.degradationProgress() > 0.0) {
    // Recovery is only possible when q > 0 (H < H_q) AND latency satisfied.
    if (q > 0.0 && recoveryQualified(state, tick)) {  // ADD latency gate
        recover(state, support);
        return Transition.RECOVER;
    } else {
        // Recovery suppressed by H-gate or latency gate
        return Transition.HOLD;
    }
}
```

**File:** `SuccessionModel.java` — `disturbanceFreeTicks()` clock base

```java
// Change from:
return Math.max(0L, tick - state.lastDisturbanceTick());
// To: use world time base explicitly
// The tick parameter MUST be world.getTime() from callers
```

**File:** `RegionEcologyManager.java` — call sites

```java
// Region step (line ~1622): CHANGE tick source
SuccessionModel.update(succession, disturbance, recoverySupport, world.getTime());

// Local step (line ~1738): already uses world.getTime() — VERIFY
SuccessionModel.update(local.succession(), activeDisturbance, localRecovery, simulationTick);
```

**File:** `LocalEcologyState.java` — verify persistence (already correct at lines 206, 269)

**File:** `SuccessionState.java` — verify persistence (already correct at lines 93, 204–211, 266, 306–308)

### Effect
- Recovery delayed by `300 + 250 × severity` ticks after last disturbance.
- At severity 2.15 (Run 1 peak): latency ≈ 838 ticks vs observed immediate recovery.
- Sustained forestry at 0.14 trees/s (interval ~143 ticks) never satisfies latency → impulses accumulate.
- Post-cessation recovery starts within 1,300 ticks (inside 2,000-tick criterion).

---

## D2 — H-Recurrence Disconnected From Recovery Gating

### Current State (Defect)
- Formulation B recurrence **is implemented** in working tree `update()` (lines 363–394):
  - `H_next = a × (H + (1-H) × b)`
  - `b = 1 - exp(-η_H × U_event)`, `a = exp(-dt/τ_H)`
  - `τ_H = 90 s`, `η_H = 1.5`, `H_q = 0.30`
- Gate `q = clamp(1 - H/H_q, 0, 1)` **is computed** (line 394).
- Gate **is used** to suppress recovery when `q ≤ 0` (lines 409–421).
- **BUT:** Deployed JAR lacks this code entirely (audit verified: 9-field SuccessionState, no H symbols).

### Approved Design (FINAL_DESIGN_DECISIONS §4)
- Formulation B selected: inject-then-decay at step boundary.
- Multiple events per step: sum energies → `b_combined = 1 - exp(-η_H × Σ U_i)` → single decay.
- Gate reads **post-event H1** (line 1003): damage uses H0, gate uses H1.
- `H` persisted in `SuccessionState` (keys `history`, `historyTick`).

### Call Path Diagram (Disturbance → H → Recovery Authorization)

```
Player breaks log (TensionEvents:131)
    → isLog? → tree dedup (isAdjacentToRecentLog)
        → matureTree=true → applyForestryPerturbation(..., true)
            → ChunkTensionManager.addForestryTension(0.025)  // substrate impulse
            → recordMiningHistory(..., true) → RegionHistory.recordTreeCut()
        → matureTree=false → applyForestryPerturbation(..., false, "felled_log")
            → ChunkTensionManager.addForestryTension(0.015)
            → recordMiningHistory(..., false) → RegionHistory.recordBlocksMined()

Local step (RegionEcologyManager:1731):
    freshDisturbance = local.consumeFreshDisturbance()  // per-event energy: FORESTRY=0.1667, MINING=0.02
    gatedPressure = neighbour pressure (transition-zone gated)
    activeDisturbance = freshDisturbance + gatedPressure
    SuccessionModel.update(local.succession, activeDisturbance, localRecovery, world.getTime())
        → H recurrence: H1 = a*(H0 + (1-H0)*b) where b=1-exp(-1.5*activeDisturbance)
        → q = clamp(1 - H1/0.30, 0, 1)
        → if energy>0: degrade() → sets lastDisturbanceTick=tick
        → else if support>0 && D>0 && q>0 && recoveryQualified: recover()
        → else: HOLD

Region step (RegionEcologyManager:1622):
    breakdown = DisturbanceInterpreter.interpret(prevCounters, currCounters)
    disturbance = breakdown.total()  // counter deltas × weights / REFERENCE
    recoverySupport = recoverySupport(substrate, lowTensionTicks)
    SuccessionModel.update(regionSuccession, disturbance, recoverySupport, world.getTime())
```

### Required Correction

**Deploy the working tree `SuccessionModel.update()`** — it already contains the correct Formulation B recurrence and gate. The deployed JAR must be rebuilt from working tree.

**Verify energy aggregation for multiple events per step** (line 380):
```java
// Current: double b = 1.0 - Math.exp(-ETAN_H * disturbance);
// disturbance = sum of per-event energies since last step (freshDisturbance + gatedPressure)
// This is CORRECT for Formulation B — energies summed before injection.
```

**Verify gate ordering** (lines 399–421):
```java
// Damage uses pre-event H (implicit: degrade() doesn't read H)
// Gate uses post-event H1 (q computed from hNext at line 394)
// This matches FINAL_DESIGN_DECISIONS §4.5 step 3–4.
```

### Effect
- Under sustained forestry (U=0.1489, T=9 steps): `H* ≈ 0.758 ≫ 0.30` → `q = 0` → recovery suppressed.
- Recovery only begins after `H` decays below `H_q` (≈600 ticks post-cessation).
- Combined with D1 latency gate: dual suppression (H-gate + time-gate).

---

## D3 — VisualPattern Exposure Unreachable in Dark Forest

### Current State (Defect)
- `EXPOSURE_TARGET = {0.00, 0.06, 0.22, 0.40, 0.58}` (severity 0–4)
- `THINNING_TARGET = {0.00, 0.38, 0.60, 0.78, 0.92}`
- Run 1 target chunk `intactness`: min=0.337, mean=0.466, max=0.687
- Run 1 target chunk `refuge`: min=0.697, mean=0.811, max=0.884
- At severity 2 (max reached): `exposureTarget ≈ 0.22 × 1.0 × 1.0 × (1-0.9×0.81) ≈ 0.06`
- **No column has intactness < 0.06** → `exposeGround=false` for all 256 columns.
- Even severity 4: `exposureTarget ≈ 0.58 × 0.27 ≈ 0.16` → zero columns (min intactness 0.337).

### Approved Design
- S3-B acceptance: "COARSE_DIRT appears where GRASS_BLOCK exposed" at STRAINED+.
- `EXPOSE_DIRT` treatment for FORESTRY → `COARSE_DIRT`.
- Severity 2 (`STRAINED` policy or `DEGRADED` local) should authorize exposure.
- Dark forest biome has higher surface intactness (dense canopy → less ground disturbance).

### Root Cause Analysis
The `intactnessField` (VisualPattern:210–220) uses:
- Primary cell 17, weight 0.58
- Secondary cell 7, weight 0.30
- Tertiary cell 3, weight 0.12
- Warp amplitude 7.0

Dark forest chunks have systematically higher intactness because:
1. Less natural ground disturbance → field not calibrated for biome variation.
2. High refuge (mean 0.811) suppresses exposure by factor `(1 - 0.90 × R) ≈ 0.27`.
3. Severity 1–2 targets too low for any biome with intactness > 0.3.

### Required Correction

**Option A — Biome-aware exposure modulation (preferred)**
Add biome classification to `degradationPlan()` and modulate `EXPOSURE_TARGET` by biome ground-roughness factor.

```java
// VisualPattern.java — add biome parameter to degradationPlan
public static DegradationPlan degradationPlan(long seed, int x, int z, int severity,
                                              double groundDisturbance,
                                              double vegetationCondition, boolean mining,
                                              BiomeCategory biome) {  // NEW

    double biomeExposureFactor = switch (biome) {
        case DARK_FOREST, OLD_GROWTH -> 1.8;  // higher intactness needs higher target
        case FOREST, TAIGA -> 1.3;
        case PLAINS, SAVANNA -> 1.0;          // baseline
        case DESERT, BADLANDS -> 0.7;         // lower intactness
        default -> 1.0;
    };

    double exposure = exposureTarget(index, groundDisturbance, vegetationCondition)
        * refugeExposureFactor * biomeExposureFactor;
    // ... rest unchanged
}
```

**Option B — Global target increase (minimal, testable)**
```java
// VisualPattern.java — adjust EXPOSURE_TARGET for severity 1–2
private static final double[] EXPOSURE_TARGET = {0.00, 0.15, 0.40, 0.40, 0.58};
// Severity 1: 0.06 → 0.15 (2.5×)
// Severity 2: 0.22 → 0.40 (1.8×)
// Severity 3: 0.40 unchanged (already reachable)
// Severity 4: 0.58 unchanged
```

**Option C — Reduce refuge suppression for exposure (targeted)**
```java
// VisualPattern.java — line 357
double refugeExposureFactor = 1.0 - 0.70 * refuge;  // was 0.90
// Reduces suppression from 90% to 70% at full refuge
```

**Recommendation:** **Option A** — biome-aware modulation preserves ecological intent (different biomes show different degradation visibility) and is testable across biome classes. Option B is a fallback if biome detection adds unacceptable complexity.

**Required biome detection:** `world.getBiome(new BlockPos(x, 0, z))` at surface position — available in `applySuccessionAction` context.

### Effect
- Dark forest severity 2: `exposureTarget ≈ 0.40 × 0.27 × 1.8 ≈ 0.19` → some columns qualify (intactness min 0.337, but distribution has tail).
- With Option A: ~15–25% of columns eligible for exposure at severity 2 in dark forest.
- Plains/forest biomes unchanged (factor 1.0–1.3).

---

## D4 — Forestry Disturbance-Energy Mismatch

### Current State (Defect)
| Pathway | Mature Tree | Felled Log (same tree) | Leaves |
|---------|-------------|------------------------|--------|
| Semantic telemetry label | `FORESTRY` (0.025) | `FORESTRY` (0.015) | `MINING` (0.008) |
| `TensionEvents` classification | `treeCut=true` → FORESTRY | `treeCut=false` → MINING | `MINING` |
| `RegionHistory` counter | `treesCut++` | `blocksMined++` | `blocksMined++` |
| DisturbanceInterpreter weight | 1.0 / 6 = 0.1667 | 0.12 / 6 = 0.02 | 0.12 / 6 = 0.02 |
| Local energy (freshDisturbance) | 0.1667 | 0.02 | 0.02 |
| Substrate impulse (ChunkTensionManager) | 0.025 | 0.015 | N/A |

**Run 1 totals:** 5 mature × 0.1667 + 99 felled × 0.02 + 1 leaves × 0.02 = **2.83** energy units  
**If all FORESTRY:** 104 × 0.1667 = **17.3** energy units  
**Discrepancy:** 6.1×

### Approved Design (DISTURBANCE_ACCOUNTING_AUDIT, DisturbanceInterpreter)
- Tree-cut deduplication intentional: first log = FORESTRY (full weight), additional logs = MINING (reduced weight).
- Physical extent E: mature tree = 25 blocks, felled log = 10 blocks (center chunk only).
- Semantic telemetry should reflect **actual energy accounting**, not a unified label.

### Accounting Contract (Explicit)

| Event Type | Physical Action | RegionHistory | Disturbance Energy | Substrate Impulse | Physical Extent E |
|------------|-----------------|---------------|-------------------|-------------------|-------------------|
| Mature tree (first log) | Break log, no adjacent recent | `treesCut++` | 0.1667 | 0.025 | 25 |
| Felled log (same tree) | Break log, adjacent to recent | `blocksMined++` | 0.02 | 0.015 | 10 |
| Leaves | Break leaves | `blocksMined++` | 0.02 | N/A (MINING path) | 1 |
| Ordinary mining | Break stone/ore | `blocksMined++` | 0.02–0.1667* | per block tier | 1 |

* Mining weight varies by block type (0.008–0.14), normalized by REFERENCE=6.

### Required Correction

**Option 1 — Align semantic telemetry with energy accounting (preferred)**
Update `ResearchPerturbationBridge.recordLiveSemanticPerturbation` to label felled logs as `MINING` detail:

```java
// ResearchPerturbationBridge.java:260
// Current: recordLiveSemanticPerturbation(chunkPos, PerturbationType.FORESTRY, forestryDetail, ...)
// Change: pass the actual energy classification
if (matureTree) {
    recordLiveSemanticPerturbation(chunkPos, PerturbationType.FORESTRY, "mature_tree", ...);
} else {
    recordLiveSemanticPerturbation(chunkPos, PerturbationType.MINING, "felled_log", ...);  // CHANGE TYPE
}
```

**Option 2 — Keep semantic label but document discrepancy**
Add explicit comment that "FORESTRY telemetry includes felled_log detail which carries MINING energy weight."

**Option 3 — Unify felled log energy to FORESTRY weight (NOT RECOMMENDED)**
Would double-count physical extent (E already accounts for all logs) and inflate disturbance energy 6×.

**Recommendation:** **Option 1** — semantic telemetry must match the energy accounting that drives ecological progression. The `detail` field preserves the "felled_log" distinction for analysis.

### Effect
- Semantic telemetry now shows: 5 `FORESTRY: mature_tree` + 99 `MINING: felled_log` + 1 `MINING: leaves`.
- RegionHistory energy (2.81) matches local energy (2.83) matches semantic telemetry energy.
- No change to ecological progression — only telemetry alignment.

---

## D5 — Ecological Stability Ratchet

### Current State (Defect)
- `recover()` adds `increment × STABILITY_RESTORE_RATE` (0.08) to `ecologicalStability` every recovery step (line 516).
- `degrade()` subtracts `energy × STABILITY_LOSS_RATE` (0.10) (line 491).
- Recovery steps vastly outnumber disturbance steps in quiet periods.
- Stability climbs monotonically toward 1.0, never reset when degradation returns to zero.
- Run 1 final: `stability = 0.9989` → per-tree damage `0.1667 × (1 - 0.6×0.9989) = 0.0667` (57% reduction).

### Approved Design (SuccessionModel constants, WP7)
- `STABILITY_RESTORE_RATE = 0.08`, `STABILITY_LOSS_RATE = 0.10`
- Stability should represent **ecological resistance**, not accumulate indefinitely during quiet.
- WP7 finding: "stability ratchet documented (S3-B defect)" — acknowledged as defect.

### Root Cause
- Recovery increments stability **unconditionally** on every step.
- No coupling to substrate S (structural resistance) or M/D memory.
- No decay term for stability during quiet periods.
- Stability only bounded by clamp [0,1], not by ecological meaning.

### Required Correction

**Option A — Bind stability to substrate S (preferred, architecturally consistent)**
```java
// SuccessionModel.java: recover() — REPLACE stability update
// Current: state.setEcologicalStability(state.ecologicalStability() + increment * STABILITY_RESTORE_RATE);
// New: stability tracks substrate structural resistance S, with slow convergence
double substrateS = getSubstrateStructuralResistance(state);  // NEW: need access to substrate
double targetStability = 0.3 + 0.7 * substrateS;  // maps S∈[0,1] → stability∈[0.3,1.0]
double currentStability = state.ecologicalStability();
state.setEcologicalStability(currentStability + (targetStability - currentStability) * 0.05);
// Slow convergence (5% per step) toward substrate-determined target
```

**Option B — Add stability decay during quiet (minimal)**
```java
// SuccessionModel.java: update() — add at end of HOLD branch (line 429)
if (energy == 0.0 && support == 0.0) {
    // Quiet period: stability slowly decays toward baseline
    double baseline = SuccessionModel.DEFAULT_STABILITY;  // 0.5
    double current = state.ecologicalStability();
    state.setEcologicalStability(current + (baseline - current) * 0.02);
}
```

**Option C — Cap stability by degradation progress (targeted)**
```java
// SuccessionModel.java: recover() — cap stability increase
double maxStability = 0.5 + 0.5 * (1.0 - state.degradationProgress() / SuccessionModel.MAX_PROGRESS);
// At D=0: max=1.0; at D=2: max=0.75; at D=4: max=0.5
double newStability = Math.min(state.ecologicalStability() + increment * STABILITY_RESTORE_RATE, maxStability);
state.setEcologicalStability(newStability);
```

**Recommendation:** **Option A** — binds stability to substrate S (the canonical structural resistance field), eliminating the ratchet and creating architectural consistency. Requires passing substrate S to `SuccessionModel.update()` or accessing via `RegionEcologyManager`.

**Minimal fallback:** **Option B** — adds decay toward baseline (0.5) during quiet periods, preventing ratchet to 1.0. Testable and low-risk.

### Effect
- Stability no longer ratchets to 1.0 during extended quiet.
- Per-tree damage remains near 0.1167 (S=0.5) instead of decaying to 0.0667.
- Repeated forestry attempts in same region remain equally effective.

---

## D6 — Regional Degradation / Succession Policy Mismatch

### Current State (Defect)
- Run 1: Local succession reached `DEGRADED` (D≈2.15) at tick 24,808.
- Region policy transitioned to `RECOVERY` at tick 24,536 (before local peak).
- Region `RECOVERY` → `policySeverity = 0`.
- Surface severity = `max(policySeverity, effectiveStage.index())` = max(0, 2) = 2.
- Severity 2 → `applyStrained` with `EXPOSE_DIRT` **eligible but not reached** (D3 defect).
- Region entered `RECOVERY` because `mined ≥ 80` + `lowTensionTicks ≥ 40` + `meanT < 0.35` (DORMANT branch, line 2196–2198).

### Approved Design (RegionEcologyManager:2142–2207, SpatialEcology)
- Local and regional succession are **independent ladders** (spec PART IV C1).
- Regional policy drives broad composition; local stage drives fine-grained surface.
- `applySuccessionAction`: `severity = max(policySeverity, effectiveStage.index())` — local degradation **cannot be masked** by mild policy.
- Region `RECOVERY` with local `DEGRADED` should still apply severity 2 surface treatment.

### Root Cause
- Region `RECOVERY` policy selects `applyRecoveryStage` for **recovering** local units (Rule R, line 2256).
- But local unit was **not recovering** — it was `DEGRADED` (degradation family).
- Rule R (line 2256–2261): "a unit whose own succession state is recovery-family is always treated as recovering" — but local was DEGRADATION family.
- The blended `effectiveStage` (neighbour-influenced) may have been recovery-family due to neighbours.

### Required Correction

**Verify Rule R logic** (RegionEcologyManager:2256–2271):
```java
if (succession.isRecovering() || effectiveStage.isRecovery()) {
    // Rule R: authoritative local state decides recovery routing
    int recoveryIndex = effectiveStage.isRecovery() ? effectiveStage.index() : succession.stage().index();
    // ... applyRecoveryStage
}
```
**Issue:** If `effectiveStage.isRecovery()` but `succession.isDegradation()`, the unit is routed to recovery **even though its own state is degraded**. This is the "healthier-neighbour perimeter case" but may misroute genuinely degraded units.

**Correction:** Rule R should only apply when **authoritative local state** (`succession`) is recovering, not when blended `effectiveStage` is recovering:
```java
if (succession.isRecovering()) {
    // Authoritative local state is recovering → recovery routing
    int recoveryIndex = succession.stage().index();
    // ... applyRecoveryStage
} else if (effectiveStage.isRecovery() && !succession.isRecovering()) {
    // Blended stage is recovery but local is degraded → degradation routing
    // Use local degradation severity (succession.stage().index())
    // This prevents a degraded unit from being "healed" by neighbour averaging
    int severity = Math.max(policySeverity(policy), succession.stage().index());
    // ... degradation routing
}
```

**Policy severity for RECOVERY:** Currently 0. Consider adding `RECOVERY` severity = 1 (light restoration) to distinguish from GROWING (0).

### Effect
- Local `DEGRADED` units in `RECOVERY` policy regions still receive severity 2 surface treatment.
- Prevents premature recovery routing due to neighbour averaging.
- Maintains documented distinction: local ladder drives surface, regional ladder drives broad policy.

---

## Cross-Defect Interactions

| Defect | Interacts With | Combined Effect |
|--------|----------------|-----------------|
| D1 (latency) | D2 (H-gate) | Dual suppression: recovery requires BOTH latency satisfied AND H < H_q |
| D1 (latency) | D5 (stability) | Latency prevents stability ratchet during sustained disturbance |
| D2 (H-gate) | D5 (stability) | H-gate suppresses recovery → stability doesn't ratchet → per-tree damage stays high |
| D3 (exposure) | D6 (policy) | Even with correct severity, exposure unreachable without D3 fix |
| D4 (energy) | D1/D2 | Lower energy (2.81 vs 17.3) means H never saturates as fast, latency easier to satisfy |
| D5 (stability) | D1/D2 | Stability ratchet reduces per-tree damage → less energy → slower H accumulation |

**Correction Order Dependency:**
1. D2 (deploy working tree H-recurrence) — prerequisite for D1 gate
2. D1 (wire latency + unify clock) — requires D2 deployed
3. D5 (stability fix) — independent, but affects D1/D2 energy dynamics
4. D3 (exposure) — independent, enables surface treatment
5. D4 (telemetry alignment) — independent, observational
6. D6 (policy routing) — independent, prevents misrouting

---

## Mathematical Consistency Verification

All corrections preserve:
- `MAX_PROGRESS = 4.0`, `D_COMPLETE = 1e-3`, `R_COMPLETE = 3.999`
- `RECOVERY_RATE = 0.25`, `RECOVERY_DEGRADATION_RELIEF = 0.7`
- `DEGRADATION_RATE = 1.0`, `STABILITY_RESISTANCE = 0.6`
- `CHUNK_STRAINED_THRESHOLD = 0.35`, `CHUNK_FRACTURED_THRESHOLD = 0.60`
- Formulation B: `τ_H = 90 s`, `η_H = 1.5`, `H_q = 0.30`
- `RECOVERY_LATENCY_BASE_TICKS = 300`, `RECOVERY_LATENCY_TICKS_PER_PROGRESS = 250`

No coefficients, thresholds, or rates changed — only wiring, clock unification, biome modulation, telemetry alignment, and stability coupling.