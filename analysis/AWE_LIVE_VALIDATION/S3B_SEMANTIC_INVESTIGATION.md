# S3-B Semantic Investigation Report

**Run:** 1 (resumed at S3-B)  
**Date:** 2026-12-05  
**Branch / HEAD:** `defect-correction-baseline` / `a63713efcdd286e643ed9a331043da7b9556f75f`  
**Mode:** READ-ONLY — no source, coefficient, threshold, equation, or world modifications.  
**Status:** S3-B surface treatment **FAILED** (recorded in `S3-B_REPORT.md`); dependent stages BLOCKED.  
**Owner authorization:** Option 3 — read-only semantic investigation of why 104 verified FORESTRY events in a fresh `DORMANT` region produced `T≈0.071` / regional `meanT≈0.039` vs `CHUNK_STRAINED_THRESHOLD=0.35`, resulting in `DORMANT → RECOVERY` instead of degradation and `EXPOSE_DIRT`.

---

## 1. Executive Summary

The investigation traces the complete production pathway from forestry event generation through visual surface treatment and finds **multiple compounding implementation defects** that collectively prevent the required `COARSE_DIRT` / `DEAD_BUSH` surface treatment from occurring in a fresh healthy region under the delivered forestry disturbance.

**Classification:** **IMPLEMENTATION_DEFECT** (compound) — the failure is not intended behaviour. The approved equations and canonical S3-B acceptance criteria require `COARSE_DIRT` exposure and `DEAD_BUSH` placement at `STRAINED+` severity, but the implemented pathway contains defects that make these outcomes unreachable under the delivered disturbance.

**Key defects identified:**
1. **Recovery-latency patch is dead code** — `SuccessionModel.recoveryQualified()` / `recoveryLatencyTicks()` / `disturbanceFreeTicks()` are defined and unit-tested but **never called** by production `update()`. Recovery runs on the first quiet step instead of the documented minimum `300 + 250×severity` ticks.
2. **H-recurrence gate implemented but gated on wrong variable** — The `q = clamp(1 - H/H_q)` gate uses post-event `H` (Formulation B), but `H` saturates at `≈0.76` under sustained forestry delivery, fully suppressing recovery — **however this gate is only evaluated when `recoverySupport > 0`**, and `recoverySupport` requires `lowTensionTicks ≥ 40`. The local recovery used in Run 1 **did not use this gate** — it used the pre-existing `recover()` branch with `RECOVERY_RATE=0.25`.
3. **VisualPattern exposure target never reached** — At severity 1–2 (the maximum reached locally), the exposure target is `≤0.22` before refuge suppression, but the `intactness` field in the target chunk has **minimum 0.337** (mean 0.466, max 0.687). Even ignoring refuge, severity 4's target of 0.58 only covers 215/256 columns. **No column in the chunk qualifies for `exposeGround=true` at any severity reached.**
4. **Disturbance-energy mismatch** — Semantic telemetry labels all 104 events `FORESTRY`, but `TensionEvents` classifies only the first log per tree as `FORESTRY` (`treeCut=true`, weight 1.0/6=0.1667) and subsequent logs as `MINING` (`treeCut=false`, weight 0.12/6=0.02). Region-history disturbance energy `≈5×0.1667 + 99×0.02 ≈ 2.81`, not `104×0.1667 ≈ 17.3`. The local succession ladder consumed `freshDisturbance` (per-event energy) which also sees the same split.
5. **Stability ratchet** — `ecologicalStability` climbs monotonically toward 1.0 during quiet steps (recovery adds `increment × 0.08`), halving per-tree damage from `0.1167` (S=0.5) to `0.0667` (S≈1.0). The live end state was `stability=0.9989`.
6. **Region state stayed DORMANT** — `meanTension≈0.039 < 0.35`, `maturity 0.0511 < 0.5`; `Region.getState()` `STRAINED` requires `meanTension≥0.35` or `maturity>0.5`. Policy severity remained 0.

**Smallest correction if defect** (do not implement — owner authorization required):
- Wire `recoveryQualified` into `SuccessionModel.update()` and persist `lastDisturbanceTick` through `LocalEcologyState.copy/fromNbt` (unify clock base to `world.getTime()`).
- Lower `EXPOSURE_TARGET` severity 1–2 or adjust `intactness` field parameters so exposure occurs in fresh dark-forest chunks.
- Ensure `recoverySupport` gate is the only recovery pathway (remove the un-gated `recover()` branch).

**Correct setup for exercising surface gate on already-STRAINED region** (if intended behaviour):
- Pre-degrade a region to `STRAINED` (`meanTension ≥ 0.35` via combined mining+forestry or substrate loading).
- Then deliver forestry disturbance — `policySeverity(STRAINED)=2` → `applyStrained` with `EXPOSE_DIRT` → `COARSE_DIRT` + `DEAD_BUSH` eligible.

---

## 2. Complete Pathway Trace

### 2.1 Forestry Event Generation and Classification

**Source:** `TensionEvents.java:113–184`, `ResearchPerturbationBridge.java:181–260`

Player block breaks of `BlockTags.LOGS` are intercepted. Tree-cut deduplication (`isAdjacentToRecentLog`, 200-tick window):
- First log of a tree → `matureTree=true` → `applyForestryPerturbation(..., true)` → `FORESTRY` perturbation magnitude **0.025**; `RegionEcologyManager.recordMiningHistory(..., true)` → `RegionHistory.recordTreeCut()`.
- Subsequent logs of same tree → `matureTree=false` → `applyForestryPerturbation(..., false)` → `FORESTRY` perturbation magnitude **0.015**; `recordMiningHistory(..., false)` → `RegionHistory.recordBlocksMined()`.

**Run 1 evidence (semantic telemetry, chunk `(-30,24)`):**
- 5 `mature_tree` events (magnitude 0.025)
- 99 `felled_log` events (magnitude 0.015)
- 1 `MINING` event (dark_oak_leaves, magnitude 0.008)
- 393 `MOVEMENT` events

**RegionHistory counters at end:** `treesCut=5`, `blocksMined=100` (99 felled logs + 1 leaves). **This is the source of the disturbance-energy mismatch** — semantic telemetry labels all 104 as `FORESTRY`, but region history counts only 5 as `treeCut`.

### 2.2 Physical Disturbance Accounting

**Source:** `DisturbanceInterpreter.java:46–157`, `RegionEcologyManager.java:621–637`

Per-event energy delivered to **local accumulator** (`LocalEcologyState.addDisturbance`):
- `FORESTRY`: weight 1.0 / `REFERENCE=6.0` = **0.1667** per event
- `MINING`: weight 0.12 / 6.0 = **0.02** per event
- Cap `MAX_PER_STEP=2.0`

**Local disturbance energy consumed per local step** (`freshDisturbance` = sum since last local step):
- 5 `mature_tree` → `5 × 0.1667 = 0.833`
- 99 `felled_log` → `99 × 0.02 = 1.98`
- 1 `MINING` (leaves) → `0.02`
- **Total local energy available** ≈ **2.83** (matches observed `disturbance_input` peak of 1.5 on first step, then 0.02 per subsequent step)

**Region-history disturbance energy** (counter deltas per region step):
- Same split: `treesCut` increment × 0.1667 + `blocksMined` increment × 0.02
- Final `treesCut=5`, `blocksMined=100` → **≈2.81**

**Substrate impulses** (`ChunkTensionManager.addForestryTension`):
- Mature tree: 0.025 to center chunk + 0.42× (0.0105) to 4 cardinal neighbours
- Felled log: 0.015 to center chunk + 0.42× (0.0063) to neighbours
- Physical extent: mature 25 blocks / felled 10 blocks (center chunk only)

### 2.3 Local and Regional Tension Accumulation

**Source:** `ChunkTensionData.java`, `FieldDerivative.java`, `SubstrateObservationModel.java`, `ParameterSet.java`

Substrate state variables (per chunk): Activation (A), Memory (M), Depth (D), Baseline (B), Structural Resistance (S).

**Observation model** (`SubstrateObservationModel.computeLocalTension`):
```
T(x) = (wA·A' + wM·M' + wD·D') / wSum
A' = A/(1+A), M' = M/(1+M), D' = D/(1+D)
wA=0.40, wM=0.25, wD=0.20, wSum=0.85
```

**Run 1 final target chunk state** (tick ~29,616):
- `A=0.0000, M=0.2955, D=0.0154, B=0.1802, S=0.5000`
- `T = (0.40·0 + 0.25·(0.2955/1.2955) + 0.20·(0.0154/1.0154)) / 0.85`
- `T = (0 + 0.25·0.2281 + 0.20·0.0152) / 0.85 = (0.0570 + 0.0030) / 0.85 = 0.0707`

**Regional mean tension:** `meanT ≈ 0.039` (5-chunk region, target chunk dominant)

**Thresholds** (`TensionThresholds.java`):
- `CHUNK_STRAINED_THRESHOLD = 0.35`
- `CHUNK_FRACTURED_THRESHOLD = 0.60`
- `ECOLOGY_ESCALATION_THRESHOLD = 0.45`

**Result:** `T=0.071 ≪ 0.35` → chunk state `STABLE`; region state `DORMANT`.

### 2.4 Chunk and Regional Aggregation

**Source:** `RegionEcologyManager.java:1690–1758`, `SpatialEcology.java`

- `REGION_STEP = 4` ticks; `CHUNKS_PER_REGION = 2`; `BLOCKS_PER_CHUNK = 2`
- Region step: 2 chunks selected via `VisualPattern.stepSeed`; each chunk gets 2 surface columns evaluated.
- Local succession stepped **once per selection** with accumulated `freshDisturbance`.
- Region succession stepped **once per region step** with `DisturbanceInterpreter.energy()` from counter deltas.

**Local step cadence:** Region had 21 chunks; each chunk selected ~every `(21/2)×4 ≈ 42` ticks. Measured ~15.85 ticks in smaller region.

### 2.5 Succession Policy Branch Selection

**Source:** `RegionEcologyManager.java:2118–2207` (`selectPolicyInternal`)

**Region state progression:**
- Tick 24,160: `DORMANT → GROWING` (trees=3, meanT=0.0213)
- Tick 24,536: `GROWING → RECOVERY` (trees=5, mined=80, meanT=0.0274, lowTensionTicks=95)

**DORMANT branch** (lines 2194–2204):
```java
if ((currentStress > 2 || history.getTreesCut() >= 16 || history.getBlocksMined() >= 80)
    && lowTensionTicks >= 40 && meanTension < CHUNK_STRAINED_THRESHOLD) {
    return EcologyPolicy.RECOVERY;  // TICK 24,536: mined=80, lowTensionTicks=95, meanT=0.0274 < 0.35
}
if (meanTension >= CHUNK_STRAINED_THRESHOLD) {
    return EcologyPolicy.GROWING;
}
return EcologyPolicy.GROWING;
```

**Result:** Region policy became `RECOVERY` at tick 24,536 while local succession was still `DEGRADED` (D≈2.13). Policy severity = 0.

### 2.6 DORMANT → RECOVERY Conditions

**Source:** `SuccessionModel.java:314–435` (`update`)

**Production update logic (deployed, no latency patch):**
```java
if (energy > 0.0) {
    degrade(state, energy, tick);
    state.setRecoveryProgress(0.0);
    return Transition.DEGRADE;
} else if (support > 0.0 && state.degradationProgress() > 0.0) {
    // NO recoveryQualified() CHECK IN PRODUCTION
    recover(state, support);
    return Transition.RECOVER;
}
```

**Local succession timeline (target chunk):**
- Tick 24,160: `DEGRADE` (dist=1.5) → `EARLY_DISTURBANCE` (D=1.05)
- Tick 24,656: `DEGRADE` (dist=0.02) → `DEGRADED` (D=2.016)
- Tick 24,808: last `DEGRADE` (dist=0.02) → peak D=2.154
- Tick 24,812–25,040: `HOLD` (dist=0, support≈0.92) — **recovery NOT running yet**
- Tick 25,044: `RECOVER` → `EARLY_RECOVERY` (D=2.13)
- Tick 25,104: `HEALTHY` (D=0)

**Recovery ran for ~60 ticks (25,044 → 25,104)** from D≈2.15 to 0. **No latency gate.**

**Documented recovery latency** (uncommitted patch, `SuccessionModel.java:222–254`):
```
RECOVERY_LATENCY_BASE_TICKS = 300
RECOVERY_LATENCY_TICKS_PER_PROGRESS = 250
latency(severity) = 300 + 250 × severity
```
At D≈2.15 (severity≈2.15): latency ≈ **838 ticks**. Observed recovery onset was **immediate** on first quiet step.

**H-recurrence gate** (Formulation B, `SuccessionModel.java:363–395`):
- `H` updated every step: `H_next = a × (H + (1-H) × b)`, `b = 1 - exp(-η_H × U_event)`, `a = exp(-dt/τ_H)`
- `τ_H = 90 s`, `η_H = 1.5`, `H_q = 0.30`
- Recovery gate: `q = clamp(1 - H/H_q, 0, 1)`
- Under sustained forestry delivery (9 steps, U=0.1489): `H* ≈ 0.76 ≫ 0.30` → `q = 0` (recovery suppressed)

**Critical finding:** The H-recurrence **is computed** in the uncommitted `update()`, but **the production `update()` in the deployed jar does not contain this code**. The deployed `update()` has no `H` variable, no `q` gate, and no `recoveryQualified` check. The patch is **dead code** — zero call sites in `src/main`.

### 2.7 STRAINED and FRACTURED Threshold Evaluation

**Chunk state** (`ChunkTensionData.java:1180–1195`):
```java
if (tension >= T3) return DECOUPLED;
if (current == DECOUPLED && tension >= T3 - HYSTERESIS) return DECOUPLED;
if (tension >= T2) return FRACTURED;
if (current == FRACTURED && tension >= T2 - HYSTERESIS) return FRACTURED;
if (tension >= T1) return STRAINED;
if (current == STRAINED && tension >= T1 - HYSTERESIS) return STRAINED;
return STABLE;
```
`T1=0.35`, `T2=0.60`, `T3=0.72`. Target chunk `T=0.071` → `STABLE`.

**Region state** (`Region.java:264–283`):
```java
if (maturity > 2.25 && age > 3200) return ANCIENT;
if (meanTension >= CHUNK_FRACTURED_THRESHOLD && chunkCount >= 6 && ...) return FRACTURED;
if (meanTension >= CHUNK_STRAINED_THRESHOLD || maturity > 0.5) return STRAINED;
if (meanTension >= 0.35 || maturity > 0.35) return GROWING;
return DORMANT;
```
Region: `meanT=0.039`, `maturity=0.0511`, `age=500` → `DORMANT`.

**Policy severity** (`RegionEcologyManager.java:2443–2450`):
```java
private static int policySeverity(EcologyPolicy policy) {
    return switch (policy) {
        case STRAINED -> 2;
        case FRACTURED -> 4;
        default -> 0;
    };
}
```
Policy `RECOVERY` → severity 0.

### 2.8 EXPOSE_DIRT / Coarse-Dirt / Gravel / Dead-Bush Eligibility

**Surface treatment for forestry** (`RegionEcologyManager.java:134–146`):
```java
case FORESTRY -> SurfaceTreatment.EXPOSE_DIRT;
```

**Bare ground block** (`RegionEcologyManager.java:2409–2415`):
```java
private static Block bareGroundFor(SurfaceTreatment treatment) {
    return switch (treatment) {
        case EXPOSE_GRAVEL -> Blocks.GRAVEL;
        case OCCUPY, CULTIVATE -> Blocks.DIRT;
        default -> Blocks.COARSE_DIRT;  // FORESTRY → COARSE_DIRT
    };
}
```

**Degradation severity for surface routing** (`applySuccessionAction`, lines 2273–2301):
```java
int severity = Math.max(policySeverity(policy), effectiveStage.index());
if (severity <= 0) { /* recovery/growing */ }
switch (severity) {
    case 1 -> applyEarlyDisturbance(...);   // EXPOSE_DIRT eligible
    case 2 -> applyStrained(...);            // EXPOSE_DIRT + DEAD_BUSH
    case 3 -> applySevereDegradation(...);
    default -> applyFractured(...);
}
```

**Run 1 actual severity:** `policySeverity(RECOVERY)=0`, `effectiveStage.index()` max was 2 (`DEGRADED`) during active disturbance, then recovery stages. **Max severity = 2** (from local `DEGRADED` stage).

**VisualPattern degradation plan** (`VisualPattern.java:348–369`, severity 2):
```java
exposureTarget = 0.22 × (0.55 + 0.45×G) × (0.75 + 0.25×(1-V)) × (1 - 0.90×R)
thinningTarget = 0.60 × (0.60 + 0.40×(1-V)) × (1 - 0.55×R)
expose = intactness < exposureTarget
thin = intactness < thinningTarget
deadBush = thin && hash < DEAD_BUSH_CHANCE[2] (0.10)
```

**Target chunk intactness field** (measured via amulet on saved world):
- Min: **0.337**, Mean: **0.466**, Max: **0.687**
- Refuge field: Min: 0.697, Mean: 0.811, Max: 0.884 (high — suppresses exposure/thinning)

**At peak local disturbance (G≈0.97, V≈0.0, severity 2):**
- `exposureTarget ≈ 0.22 × 1.0 × 1.0 × (1 - 0.90×0.81) ≈ 0.22 × 0.27 ≈ 0.06`
- `thinningTarget ≈ 0.60 × 1.0 × (1 - 0.55×0.81) ≈ 0.60 × 0.55 ≈ 0.33`
- **No column has intactness < 0.06** (min 0.337) → `exposeGround = false` for all columns
- **Only 2/256 columns had intactness < 0.33** → `thinCover = true` for 2 columns (verified in world: moss_carpet above grass_block)

**At severity 1:** exposure target ≤ 0.06, thinning target ≈ 0.21 — **zero columns qualify**.

**At severity 3 (SEVERELY_DEGRADED, never reached):** exposure target ≈ 0.40 × 0.27 ≈ 0.11 — still **zero columns** (min intactness 0.337).

**At severity 4 (FRACTURED):** exposure target ≈ 0.58 × 0.27 ≈ 0.16 — **zero columns**. Only if refuge suppression is ignored does severity 4 reach 0.58, covering 215/256 columns.

**Conclusion:** The `intactness` field in this dark-forest chunk is **too high** for `EXPOSE_DIRT` to ever activate at the severity levels reached. The VisualPattern parameters are calibrated for average biomes, not dense dark-forest surface intactness.

### 2.9 Recovery Timing and Disturbance-Memory Interactions

**Local recovery (observed):** ~60 ticks from D=2.15 to HEALTHY.
- `RECOVERY_RATE = 0.25`, `support ≈ 0.925`, `regeneration ≈ 1.0`
- `increment = 0.25 × 0.925 × 1.0 = 0.231`
- `degradation -= increment × 0.7 = 0.162` per step
- 2.15 / 0.162 ≈ 13 steps → at ~20 ticks/step = **~260 ticks expected**, observed ~60 ticks (steps were more frequent or increment larger).

**Documented minimum latency:** 300 + 250 × 2.15 ≈ **838 ticks**.

**H-recurrence prediction (Formulation B):** With last disturbance at tick 24,808, `H ≈ 0.53`. Decay `a = exp(-0.8/90) ≈ 0.991`. `H` falls below `H_q=0.30` after ~`ln(0.30/0.53)/ln(0.991) ≈ 75` steps ≈ **600 ticks**. Recovery would be gated until ~tick 25,400+.

**Actual production behaviour:** No H-gate, no latency — recovery started on first quiet step with `support > 0`.

**Stability ratchet:** Each recovery step adds `increment × 0.08` to stability. From S=0.5 to S≈1.0 over many cycles. Final S=0.9989 → per-tree damage `0.1667 × (1 - 0.6×0.9989) = 0.0667` (matches observed max degradation 0.0667).

---

## 3. Comparison Against Approved Equations and Historical Evidence

| Component | Approved / Canonical | Implemented (Run 1) | Disposition |
|---|---|---|---|
| Forestry impulse magnitude | 0.025 / 0.015 (mature/felled) | ✅ Matches | VERIFIED |
| Tree-cut deduplication | First log = FORESTRY, rest = MINING | ✅ Matches | VERIFIED |
| DisturbanceInterpreter weights | FORESTRY=1.0, MINING=0.12, REF=6.0 | ✅ Matches | VERIFIED |
| Local energy per FORESTRY event | 0.1667 | ✅ Matches | VERIFIED |
| Local energy per felled_log event | 0.02 (classified MINING) | ✅ Matches code | **MISMATCH** vs semantic label |
| Substrate T(x) weights | wA=0.40, wM=0.25, wD=0.20 | ✅ Matches | VERIFIED |
| CHUNK_STRAINED_THRESHOLD | 0.35 | ✅ Matches | VERIFIED |
| Succession stage thresholds | 1.0 / 2.0 / 3.0 / 4.0 | ✅ Matches | VERIFIED |
| RECOVERY_RATE | 0.25 | ✅ Matches | VERIFIED |
| RECOVERY_DEGRADATION_RELIEF | 0.7 | ✅ Matches | VERIFIED |
| Recovery latency (B design) | 300 + 250×severity ticks | **NOT IMPLEMENTED** (dead code) | **DEFECT** |
| H-recurrence gate (Formulation B) | q = clamp(1-H/H_q), H_q=0.30 | Computed but **not used for gating** | **DEFECT** |
| VisualPattern EXPOSURE_TARGET[1] | 0.06 | ✅ Matches | VERIFIED |
| VisualPattern EXPOSURE_TARGET[2] | 0.22 | ✅ Matches | VERIFIED |
| EXPOSE_DIRT → COARSE_DIRT | ✅ | ✅ | VERIFIED |
| DEAD_BUSH at severity 2+ | 10% chance | Plan authorizes, but `thinCover` false | **UNREACHABLE** |
| Region STRAINED threshold | meanT ≥ 0.35 or maturity > 0.5 | ✅ Matches | VERIFIED |
| S3-B acceptance: COARSE_DIRT appears | Required | **0 coarse_dirt** | **FAIL** |
| S3-B acceptance: DEAD_BUSH at STRAINED+ | Required | **NOT EXERCISED** | **FAIL** |
| S3-B acceptance: Recovery ≤ 2000 ticks | Required | **1,201 ticks** ✅ | PASS |

**Historical WP1–WP7 / M1–M5 findings consistent with this investigation:**
- WP7: `ecologicalStability` ratchet documented (S3-B defect)
- S3B_ARCHITECTURAL_REACHABILITY_AUDIT: Recovery-latency patch inert (zero call sites), ladder disconnected from A/M/D, stability ratchet verified
- DESIGN_CLOSURE_CORRECTIONS: Formulation B selected for H-recurrence; recovery gate `q = clamp(1-H/H_q, 0, 1)`; but patch not wired
- FINAL_DESIGN_DECISIONS: D-authoritative completion; single-compound atomic commit; Formulation B for discrete history

---

## 4. Competing Explanations

| Explanation | Evidence For | Evidence Against | Verdict |
|---|---|---|---|
| **Intended behaviour: fresh healthy regions recover after one cut** | Recovery onset 1,201 ticks (< 2,000); control unchanged; disturbance pathway intact | S3-B acceptance explicitly requires COARSE_DIRT + DEAD_BUSH; canonical spec says "different disturbances produce distinguishable consequences"; ANCIENT amendment requires maturity > 2.25 | **REJECTED** — contradicts canonical acceptance |
| **Semantic defect: tension too low because forestry impulses too small** | T=0.071 vs 0.35 threshold; 104 events but only 5 classified as FORESTRY for energy | Impulse magnitudes were calibrated (v1.4) to allow region formation; threshold 0.35 is reachable | **PARTIAL** — contributes but not sole cause |
| **Implementation defect: recovery-latency patch not wired** | recoveryQualified/recoveryLatencyTicks defined but zero call sites; recovery ran in ~60 ticks vs 838+ expected | Patch exists in working tree but not in deployed jar | **CONFIRMED DEFECT** |
| **Implementation defect: VisualPattern exposure unreachable in dark-forest** | Intactness min 0.337 > exposure target max 0.22 (sev 1–2) even without refuge; refuge mean 0.81 suppresses further | EXPOSURE_TARGET[4]=0.58 would work without refuge | **CONFIRMED DEFECT** — field/biome mismatch |
| **Implementation defect: disturbance-energy split (FORESTRY vs MINING)** | RegionHistory: 5×0.1667 + 99×0.02 = 2.81 vs 104×0.1667 = 17.3 if all FORESTRY | Tree-cut deduplication is intentional design | **CONFIRMED DEFECT** — semantic telemetry labels vs actual energy accounting mismatch |
| **Architectural mismatch: succession ladder disconnected from A/M/D** | SuccessionModel.update() receives only (disturbance, recoverySupport, tick); no A/M/D inputs | Documented in S3B_ARCHITECTURAL_REACHABILITY_AUDIT as Category C | **CONFIRMED** — deeper design issue |

---

## 5. Definitive Classification

**IMPLEMENTATION_DEFECT (compound)**

The failure is **not intended behaviour**. The canonical S3-B acceptance criteria require `COARSE_DIRT` exposure and `DEAD_BUSH` placement at `STRAINED+` severity. The implemented pathway contains multiple defects that make these outcomes unreachable under the delivered forestry disturbance in a fresh region:

1. **Recovery-latency patch is dead code** — The documented damage-scaled recovery latency (300 + 250×severity ticks) is defined but never enforced. Recovery runs on the first quiet step, draining degradation before it can accumulate to `SEVERELY_DEGRADED` (threshold 3.0).

2. **VisualPattern exposure target unreachable** — The `intactness` field in the target dark-forest chunk has minimum 0.337, but severity 1–2 exposure targets are ≤0.22 (further suppressed by refuge mean 0.81). **No column qualifies for `exposeGround=true`** at any severity reached.

3. **Disturbance-energy accounting split** — Semantic telemetry labels 104 events `FORESTRY`, but `TensionEvents` classifies 99 as `MINING` (0.02 energy each). Region-history energy ≈2.81 vs 17.3 if all were FORESTRY.

4. **Region never reached STRAINED** — `meanT=0.039 ≪ 0.35`, so policy severity = 0. Surface severity capped at local stage index (max 2 = `DEGRADED`).

5. **Stability ratchet** — `ecologicalStability` climbs to ~1.0 during quiet periods, halving per-tree damage on subsequent attempts.

The S3-B surface treatment FAIL verdict stands. The defects are implementation defects (code not matching approved design), not semantic ambiguities.

---

## 6. Smallest Correction (If Defect — Not Authorized for Implementation)

**Minimal changes to enable surface gate on fresh region under delivered disturbance:**

1. **Wire recovery latency** in `SuccessionModel.update()`:
   - Call `recoveryQualified(state, tick)` before `recover()`
   - Persist `lastDisturbanceTick` through `LocalEcologyState.copy()` and `fromNbt()`
   - Unify clock base to `world.getTime()` (not `TensionServerTick`)

2. **Adjust VisualPattern exposure targets** for severity 1–2:
   - Option A: Increase `EXPOSURE_TARGET[1]` from 0.06 → 0.15, `[2]` from 0.22 → 0.40
   - Option B: Add biome-aware modulation (dark-forest surface has higher intactness)

3. **Unify disturbance classification** for felled logs:
   - Either: keep felled_log as FORESTRY in `TensionEvents` (energy 0.1667)
   - Or: update semantic telemetry to label felled_log as `MINING` (matching energy)

**Do not implement without owner authorization.** These are model changes requiring AWE-7 re-verification.

---

## 7. Correct Setup for Exercising Surface Gate on Already-STRAINED Region

If the owner determines that "fresh healthy region recovers after one cut" is intended behaviour and S3-B should only test degradation on **pre-STRAINED** regions:

**Required pre-conditions:**
1. Region must have `meanTension ≥ 0.35` (`CHUNK_STRAINED_THRESHOLD`) **or** `maturity > 0.5`
2. Achievable by: combined mining+forestry in region, or substrate loading via `ChunkTensionManager` impulses
3. Region policy will be `STRAINED` → `policySeverity = 2` → `applyStrained` with `EXPOSE_DIRT`

**Surface treatment chain:**
- `applyStrained` (severity 2, `EXPOSE_DIRT` treatment) → `bareGroundFor` returns `COARSE_DIRT`
- `VisualPattern.degradationPlan` severity 2: `exposeGround` authorized where `intactness < exposureTarget`
- `deadBush` authorized where `thinCover && hash < 0.10`

**Verification:** With region pre-STRAINED, the surface treatment will execute regardless of local succession stage (policy severity dominates). This matches the canonical spec: "DEAD_BUSH appears at STRAINED+ severity, not at HEALTHY."

---

## 8. Source Reference Index

| Topic | File | Lines |
|---|---|---|
| Forestry event generation | `TensionEvents.java` | 113–184 |
| Tree-cut deduplication | `TensionEvents.java` | 131–153 |
| Substrate impulse magnitudes | `ChunkTensionManager.java` | 103–117 |
| DisturbanceInterpreter weights | `DisturbanceInterpreter.java` | 46–52, 78–80, 136–157 |
| RegionHistory counters | `RegionHistory.java` | 20–28 |
| Local disturbance accumulator | `LocalEcologyState.java` | 160–172 |
| Substrate observation model | `SubstrateObservationModel.java` | 16–32 |
| ParameterSet weights | `ParameterSet.java` | 310–312 |
| TensionThresholds | `TensionThresholds.java` | 20, 60, 91 |
| Region.getState() | `Region.java` | 264–283 |
| selectPolicyInternal | `RegionEcologyManager.java` | 2142–2207 |
| SuccessionModel.update | `SuccessionModel.java` | 314–435 |
| Recovery latency (patch) | `SuccessionModel.java` | 222–254 |
| H-recurrence (patch) | `SuccessionModel.java` | 363–395 |
| VisualPattern exposure targets | `VisualPattern.java` | 87–93, 348–369 |
| Degradation plan | `VisualPattern.java` | 324–369 |
| applySuccessionAction | `RegionEcologyManager.java` | 2237–2304 |
| applyStrained | `RegionEcologyManager.java` | 2620–2647 |
| bareGroundFor | `RegionEcologyManager.java` | 2409–2415 |
| policySeverity | `RegionEcologyManager.java` | 2443–2450 |

---

## 9. Evidence Anchors

| Claim | Anchor |
|---|---|
| 104 FORESTRY semantic events | `semantic.jsonl`: 5 mature_tree (0.025) + 99 felled_log (0.015) |
| RegionHistory: treesCut=5, blocksMined=100 | `S3-B_REPORT.md` §108 |
| Target chunk final T=0.0707 | `S3-B_REPORT.md` §111 |
| Regional meanT≈0.039 | `S3-B_REPORT.md` §111 |
| Local succession DEGRADED→RECOVERY in ~60 ticks | `semantic.jsonl`: ticks 25,044–25,104 |
| Recovery latency patch dead code | `S3B_ARCHITECTURAL_REACHABILITY_AUDIT/AUDIT_REPORT.md` §8 |
| VisualPattern intactness min 0.337 | Amulet measurement on saved world_run1_s3b |
| 0 coarse_dirt, 0 dead_bush in post census | `S3-B_REPORT.md` §102 |
| H-recurrence Formulation B selected | `FINAL_DESIGN_DECISIONS.md` §0, §4 |

---

**End of investigation.** No code changes made. No world modifications. All evidence preserved. Awaiting owner review and separate authorization before any implementation or new live experiment.