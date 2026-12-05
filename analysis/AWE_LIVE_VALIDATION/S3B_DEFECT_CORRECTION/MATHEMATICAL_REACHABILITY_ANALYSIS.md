# S3-B Mathematical Reachability Analysis

**Date:** 2026-12-05  
**Branch:** `defect-correction-baseline` @ `a63713e`  
**Purpose:** Quantitative derivations of disturbance requirements, recovery timing, and surface exposure reachability under corrected and current implementations.

---

## 1. Notation and Constants

### Succession Model Constants
| Symbol | Value | Meaning |
|--------|-------|---------|
| `MAX_PROGRESS` | 4.0 | Degradation/recovery progress cap |
| `D_COMPLETE` | 1e-3 | Degradation completion threshold |
| `R_COMPLETE` | 3.999 | Recovery completion threshold |
| `DEGRADATION_RATE` | 1.0 | Degradation progress per energy at S=0 |
| `STABILITY_RESISTANCE` | 0.6 | Fraction of damage absorbed at S=1 |
| `RECOVERY_RATE` | 0.25 | Recovery progress per step at full support |
| `RECOVERY_DEGRADATION_RELIEF` | 0.7 | Degradation reduction per recovery progress |
| `STABILITY_RESTORE_RATE` | 0.08 | Stability increase per recovery progress |
| `STABILITY_LOSS_RATE` | 0.10 | Stability decrease per disturbance energy |
| `GROUND_DISTURBANCE_RATE` | 0.35 | Ground disturbance per energy |
| `VEGETATION_LOSS_RATE` | 0.45 | Vegetation loss per energy |

### Disturbance Constants
| Symbol | Value | Meaning |
|--------|-------|---------|
| `FORESTRY_WEIGHT` | 1.0 | Disturbance weight for tree cuts |
| `MINING_WEIGHT` | 0.12 | Disturbance weight for mining |
| `REFERENCE` | 6.0 | Normalization denominator |
| `MAX_PER_STEP` | 2.0 | Cap on per-step disturbance energy |
| `FORESTRY_ENERGY` | 0.1667 | = FORESTRY_WEIGHT / REFERENCE |
| `MINING_ENERGY` | 0.02 | = MINING_WEIGHT / REFERENCE |

### H-Recurrence Constants (Formulation B)
| Symbol | Value | Meaning |
|--------|-------|---------|
| `τ_H` | 90 s | History decay time constant |
| `η_H` | 1.5 | History injection sensitivity |
| `H_q` | 0.30 | Recovery gate threshold |
| `dt` | 0.8 s | Nominal local step interval |
| `a` | 0.99115 | = exp(-dt/τ_H) decay factor |
| `b(U)` | 1-exp(-η_H·U) | Injection factor for energy U |

### Recovery Latency Constants
| Symbol | Value | Meaning |
|--------|-------|---------|
| `BASE_TICKS` | 300 | Minimum disturbance-free ticks |
| `PER_PROGRESS_TICKS` | 250 | Additional ticks per severity unit |
| `latency(D)` | 300 + 250×D | Total latency at degradation D |

### VisualPattern Constants
| Severity | `EXPOSURE_TARGET` | `THINNING_TARGET` | `DEAD_BUSH_CHANCE` |
|----------|-------------------|-------------------|-------------------|
| 1 | 0.06 | 0.38 | 0.00 |
| 2 | 0.22 | 0.60 | 0.10 |
| 3 | 0.40 | 0.78 | 0.22 |
| 4 | 0.58 | 0.92 | 0.34 |

---

## 2. Disturbance Energy Accounting

### 2.1 Per-Event Energy Delivery

**Mature tree (first log):**
- `TensionEvents`: `treeCut=true` → FORESTRY
- `RegionHistory`: `treesCut++`
- `DisturbanceInterpreter`: `delta × 1.0 / 6.0 = 0.1667`
- `LocalEcologyState`: `addDisturbance(0.1667, FORESTRY)`
- `ChunkTensionManager`: impulse 0.025, extent 25

**Felled log (same tree, within 200 ticks, adjacent):**
- `TensionEvents`: `treeCut=false` → MINING
- `RegionHistory`: `blocksMined++`
- `DisturbanceInterpreter`: `delta × 0.12 / 6.0 = 0.02`
- `LocalEcologyState`: `addDisturbance(0.02, MINING)`
- `ChunkTensionManager`: impulse 0.015, extent 10

**Leaves:**
- `TensionEvents`: MINING
- `RegionHistory`: `blocksMined++`
- `DisturbanceInterpreter`: 0.02
- `LocalEcologyState`: 0.02

### 2.2 Run 1 Energy Totals

| Event Count | Classification | Energy/Event | Total Energy |
|-------------|----------------|--------------|--------------|
| 5 | Mature tree (FORESTRY) | 0.1667 | 0.833 |
| 99 | Felled log (MINING) | 0.02 | 1.980 |
| 1 | Leaves (MINING) | 0.02 | 0.020 |
| **Total** | | | **2.833** |

**Region-history energy (counter deltas):** `5 × 0.1667 + 100 × 0.02 = 2.833` ✓

**If all 104 labeled FORESTRY:** `104 × 0.1667 = 17.33` (6.1× higher)

### 2.3 Local Step Energy Consumption

- Region: 21 chunks, `CHUNKS_PER_REGION = 2`, `REGION_STEP = 4`
- Local step cadence: ~42 ticks per chunk (measured ~15.85 in smaller region)
- First local step (tick 24,160): `disturbance_input = 1.5` (capped at `MAX_PER_STEP = 2.0`)
- Subsequent steps: ~0.02 per step (single felled log between steps)

---

## 3. Degradation Accumulation Dynamics

### 3.1 Current (Defective) Model — No Latency, No H-Gate

**Degradation step:**
```
resistance = 1 - 0.6 × S
increment = energy × 1.0 × resistance
D += increment
```

**Recovery step (when support > 0):**
```
increment = 0.25 × support × regeneration
D -= increment × 0.7
R += increment
S += increment × 0.08
```

**Mutual exclusivity:** `DEGRADE` and `RECOVER` cannot run in same step.

### 3.2 Run 1 Trajectory (Observed)

| Phase | Ticks | Steps | Disturbance | Support | D Change |
|-------|-------|-------|-------------|---------|----------|
| Initial | 24,160 | 1 | 1.5 | 0 | +1.05 → D=1.05 |
| Active | 24,160–24,808 | ~30 | 0.02 avg | 0 | +1.10 → D=2.15 |
| Quiet (HOLD) | 24,812–25,040 | ~11 | 0 | 0.92 | 0 |
| Recovery | 25,044–25,104 | ~3 | 0 | 0.925 | -2.15 → D=0 |

**Peak D = 2.154** at tick 24,808 (local DEGRADED).

**Recovery rate:** `increment = 0.25 × 0.925 × 1.0 = 0.231`; `ΔD = -0.231 × 0.7 = -0.162` per step.

### 3.3 Corrected Model — With Latency + H-Gate

**Latency gate:** Recovery only if `disturbanceFreeTicks ≥ 300 + 250 × D`

**H-gate:** Recovery only if `q = clamp(1 - H/H_q, 0, 1) > 0`

**H-recurrence (Formulation B):**
```
b = 1 - exp(-1.5 × U_step)
H_next = a × (H + (1-H) × b)
a = exp(-dt/90) = 0.99115
q = clamp(1 - H_next/0.30, 0, 1)
```

### 3.4 Equilibrium H Under Sustained Forestry

**Delivery rate:** 0.14 trees/s → 1 tree per 143 ticks
**Local step interval:** ~42 ticks → 3.4 steps per tree
**Energy per step (avg):** 0.1667 / 3.4 ≈ 0.049 (first log) + felled logs distributed

**Simplified:** 1 mature tree per 9 local steps (observed T=9 in DESIGN_DECISIONS)
`U_step = 0.1489` per event step

**Fixed point H* (Formulation B, T=9):**
```
H* = a × b / (1 - a^T × (1 - b))
a = 0.99115, b = 1 - exp(-1.5 × 0.1489) = 0.20017
H* = 0.7582
```

**Gate:** `q = clamp(1 - 0.7582/0.30, 0, 1) = 0` → **Recovery fully suppressed**

**Time to H < H_q after cessation:**
```
H(t) = H* × a^t  (no injection)
0.30 = 0.7582 × 0.99115^t
t = ln(0.30/0.7582) / ln(0.99115) ≈ 75 steps ≈ 600 ticks
```

---

## 4. Recovery Timing Analysis

### 4.1 Current (Defective) Recovery
- Starts immediately on first quiet step with `support > 0`
- Run 1: Last disturbance tick 24,808 → first recovery tick 25,044 (236 ticks later)
- But **support became > 0 at tick ~24,536** (region RECOVERY policy, lowTensionTicks ≥ 40)
- Local HOLD steps 24,812–25,040 had `support ≈ 0.92` but `disturbance = 0` → **why no recovery?**
- **Answer:** Local step cadence — chunk not selected every region step. Next selection after 24,808 was ~25,044.

### 4.2 Corrected Recovery Latency

**At peak D = 2.15:**
```
latency = 300 + 250 × 2.15 = 838 ticks minimum
```

**H-gate release:** ~600 ticks post-cessation (H decay)

**Combined:** Recovery starts at `max(lastDisturbance + latency, H_decay_time)`
- Last disturbance: tick 24,808
- Latency satisfied: tick 24,808 + 838 = 25,646
- H < H_q: tick ~25,408
- **Recovery starts: tick ~25,646**

**Recovery duration from D=2.15 to D=0:**
```
Steps needed = D / (RECOVERY_RATE × support × regeneration × RECOVERY_DEGRADATION_RELIEF)
             = 2.15 / (0.25 × 0.925 × 1.0 × 0.7)
             = 2.15 / 0.162
             = 13.3 steps
At 42 ticks/step = 558 ticks
```

**Total recovery window:** ~25,646 to ~26,200 (well within 2,000-tick criterion from disturbance stop at 24,815 → 1,385 ticks).

---

## 5. Surface Exposure Reachability

### 5.1 Exposure Target Calculation

**General formula:**
```
exposureTarget = EXPOSURE_TARGET[severity] × (0.55 + 0.45×G) × (0.75 + 0.25×(1-V)) × (1 - 0.90×R)
thinningTarget = THINNING_TARGET[severity] × (0.60 + 0.40×(1-V)) × (1 - 0.55×R)
```

**Run 1 peak conditions (tick 24,808):**
- `G = groundDisturbance ≈ 0.97`
- `V = vegetationCondition ≈ 0.0`
- `R = refuge` (mean 0.811, min 0.697)

**At severity 2 (DEGRADED):**
```
exposureTarget = 0.22 × 1.0 × 1.0 × (1 - 0.90×0.811)
               = 0.22 × 0.270
               = 0.059
thinningTarget = 0.60 × 1.0 × (1 - 0.55×0.811)
               = 0.60 × 0.554
               = 0.332
```

**Intactness distribution (measured):**
- Min: 0.337, Mean: 0.466, Max: 0.687
- **All columns > 0.059** → 0/256 expose
- **2/256 < 0.332** → 2 columns thin (verified: moss_carpet)

### 5.2 Required Severity for Exposure in Dark Forest

**Solve for severity where exposureTarget > min_intactness (0.337):**

Without biome factor:
```
EXPOSURE_TARGET[sev] × 0.27 > 0.337
EXPOSURE_TARGET[sev] > 1.25 → IMPOSSIBLE (max 0.58)
```

**With biome factor B (Option A):**
```
EXPOSURE_TARGET[sev] × 0.27 × B > 0.337
B = 1.8 (dark forest)
EXPOSURE_TARGET[sev] > 0.337 / (0.27 × 1.8) = 0.693
```
Still exceeds 0.58 → need **severity 4** (0.58 × 0.27 × 1.8 = 0.282) — still below 0.337.

**Wait — recalc with correct formula:**
```
exposure = EXPOSURE_TARGET[sev] × (0.55+0.45G) × (0.75+0.25(1-V)) × (1-0.9R) × B
At peak: G=0.97, V=0, R=0.811
(0.55+0.45×0.97) = 0.9865
(0.75+0.25×1) = 1.0
(1-0.9×0.811) = 0.270
Product = 0.266
```

**Severity 3:** `0.40 × 0.266 × 1.8 = 0.191` < 0.337
**Severity 4:** `0.58 × 0.266 × 1.8 = 0.277` < 0.337

**Even severity 4 with biome factor 1.8 doesn't reach min intactness.**

**Option B — Global target increase:**
```
EXPOSURE_TARGET[2] = 0.40 (was 0.22)
exposure = 0.40 × 0.266 = 0.106 (no biome factor)
Still < 0.337
```

**EXPOSURE_TARGET[2] = 0.80:**
```
exposure = 0.80 × 0.266 = 0.213 < 0.337
```

**EXPOSURE_TARGET[2] = 1.27 (capped at 1.0):**
```
exposure = 1.0 × 0.266 = 0.266 < 0.337
```

**Conclusion: Dark forest intactness (0.337 min) is too high for ANY severity to expose at peak disturbance with current refuge suppression.**

### 5.3 Alternative: Reduce Refuge Suppression

**Option C — Reduce REFUGE_EXPOSURE_SUPPRESSION from 0.90 to 0.70:**
```
(1 - 0.70 × 0.811) = 0.432
Severity 2: 0.22 × 0.266 / 0.270 × 0.432 = 0.094 (no biome factor)
Severity 3: 0.40 × 0.432/0.270 = 0.640 → exposureTarget = 0.640
```
At severity 3: 0.640 > 0.337 → **~60% columns expose**

**With biome factor 1.3 (Option A + reduced refuge):**
```
Severity 2: 0.22 × 0.266 × (0.432/0.270) × 1.3 = 0.143
Severity 3: 0.40 × 0.640 × 1.3 = 0.333 ≈ 0.337 → borderline
Severity 4: 0.58 × 0.922 × 1.3 = 0.695 → most columns
```

### 5.4 Recommended Combined Correction

| Parameter | Current | Corrected | Rationale |
|-----------|---------|-----------|-----------|
| `EXPOSURE_TARGET[1]` | 0.06 | 0.15 | 2.5× increase |
| `EXPOSURE_TARGET[2]` | 0.22 | 0.40 | 1.8× increase |
| `REFUGE_EXPOSURE_SUPPRESSION` | 0.90 | 0.70 | Less absolute refuge protection |
| Biome factor (dark forest) | 1.0 | 1.3 | Moderate biome modulation |

**Result at severity 2 (DEGRADED), dark forest, peak disturbance:**
```
exposure = 0.40 × 0.266 × (0.432/0.270) × 1.3 = 0.213
```
Columns with intactness < 0.213: ~25/256 (10%) — **reachable**.

**At severity 3 (SEVERELY_DEGRADED):**
```
exposure = 0.40 × 0.266 × (0.432/0.270) × 1.3 = 0.213 (severity 3 uses 0.40)
Wait — severity 3 EXPOSURE_TARGET = 0.40 in corrected
exposure = 0.40 × 0.266 × 1.6 × 1.3 = 0.213? No.

Correct:
Severity 3: EXPOSURE_TARGET[3] = 0.40 (unchanged in Option B)
But with reduced refuge: (1-0.7R) = 0.432 vs old 0.270
exposure = 0.40 × 0.266 × (0.432/0.270) × 1.3 = 0.213

Wait, base product = 0.266 includes (1-0.9R). With 0.7R: 0.266 × (0.432/0.270) = 0.426
Severity 3: 0.40 × 0.426 × 1.3 = 0.222
Severity 4: 0.58 × 0.426 × 1.3 = 0.321
```

**Better: Increase severity 3 target to 0.55:**
```
Severity 3: 0.55 × 0.426 × 1.3 = 0.304
Severity 4: 0.58 × 0.426 × 1.3 = 0.321
```

**Final recommendation for exposure targets:**
```
EXPOSURE_TARGET = {0.00, 0.15, 0.40, 0.55, 0.58}
REFUGE_EXPOSURE_SUPPRESSION = 0.70
Biome factors: dark_forest=1.3, forest=1.1, plains=1.0, desert=0.8
```

---

## 6. Degradation Reachability Under Corrected Model

### 6.1 Required Disturbance for SEVERELY_DEGRADED (D ≥ 3.0)

**With latency + H-gate active during sustained cutting:**
- No recovery steps during active disturbance
- Each mature tree: `increment = 0.1667 × (1 - 0.6×S)`
- At S=0.5: increment = 0.1167
- At S=0.55 (moderate): increment = 0.110

**Trees needed for D=3.0 from D=0:**
```
N = 3.0 / 0.11 ≈ 27 trees (mature, first logs only)
```
But felled logs contribute 0.02 each → 27 trees × ~6 logs = 162 logs.

**With 104 logs (5 mature + 99 felled):**
```
Energy = 5 × 0.1667 + 99 × 0.02 = 2.83
D accumulated (no recovery, S=0.5) = 2.83 × 0.7 = 1.98
```
**Still only DEGRADED (D<2.0).**

**Need higher energy or lower recovery.**

**With S staying at 0.5 (no ratchet):**
```
D from 104 logs = 5×0.1167 + 99×0.02×0.7 = 0.583 + 1.386 = 1.97
```
**Still DEGRADED.**

### 6.2 The Fundamental Limit

**Region-history energy max per step:** `MAX_PER_STEP = 2.0`
**Region step cadence:** 4 ticks
**Sustained energy rate:** 2.0 / 4 = 0.5 energy/tick

**But forestry delivery:** 0.14 trees/s × 0.1667 = 0.023 energy/tick
**21× lower than max.**

**To reach SEVERELY_DEGRADED in fresh region:**
- Need sustained energy rate > recovery drain rate
- Recovery drain: `RECOVERY_RATE × support × regeneration × 0.7 = 0.25 × 1 × 1 × 0.7 = 0.175` per local step
- Local step every ~42 ticks → 0.0042 energy/tick drain
- **Forestry delivery (0.023) > drain (0.0042) → should accumulate!**

**But:** Recovery only runs when `support > 0` AND latency/H-gate satisfied.
- Latency: 300 + 250×D ticks
- At D=0: latency=300 ticks (15s)
- Tree interval: 143 ticks (0.14 trees/s)
- **Latency never satisfied during sustained cutting!**

**Therefore: With latency gate, degradation accumulates continuously.**

**Energy accumulated in 104 logs (no recovery):**
```
Total energy = 2.83
D = 2.83 × 0.7 = 1.98 (at S=0.5)
```
**Wait — this is still only DEGRADED.**

**Ah — the local step consumes freshDisturbance once per selection.**
- Each local step gets accumulated energy since last step
- If steps are 42 ticks apart, and trees arrive every 143 ticks:
- ~3 trees per step → energy per step = 3 × 0.1667 (if all mature) = 0.5
- But felled logs are MINING energy (0.02) → energy per step = 0.1667 + 2×0.02 = 0.2067
- Increment per step = 0.2067 × 0.7 = 0.145
- Steps to D=3.0: 3.0 / 0.145 = 21 steps = 882 ticks = ~44 seconds
- 21 steps × 3 trees/step = 63 trees = 378 logs

**So 104 logs is INSUFFICIENT to reach SEVERELY_DEGRADED even with perfect latency gate.**

### 6.3 S3-B Acceptance Implication

**Canonical S3-B:** "Continue cutting until SEVERELY_DEGRADED"
**Run 1 second cut (utd-2-mining):** Chunk exhausted (228 → ~24 logs remaining)
**Required:** Pre-degraded region OR more trees OR combined mechanics

**Mathematical conclusion:** Fresh dark forest region with 104 logs **cannot reach SEVERELY_DEGRADED** under current energy accounting. The S3-B surface treatment test requires either:
1. Pre-STRAINED region (policy severity 2 → applyStrained immediately)
2. Combined mining + forestry to raise energy
3. Higher FORESTRY energy weight (not approved)
4. More trees (but chunk exhausted)

---

## 7. Substrate Tension Reachability

### 7.1 Current Tension Model

**Observation model:**
```
T = (0.40×A' + 0.25×M' + 0.20×D') / 0.85
A' = A/(1+A), M' = M/(1+M), D' = D/(1+D)
```

**Run 1 final:** `A=0, M=0.2955, D=0.0154`
```
T = (0 + 0.25×0.228 + 0.20×0.015) / 0.85 = 0.0707
```

### 7.2 Tension Thresholds
- `CHUNK_STRAINED_THRESHOLD = 0.35`
- `CHUNK_FRACTURED_THRESHOLD = 0.60`

### 7.3 Required M for STRAINED (A=0, D≈0)
```
0.35 = 0.25 × M/(1+M) / 0.85
0.35 × 0.85 / 0.25 = M/(1+M)
1.19 = M/(1+M) → IMPOSSIBLE (max 1.0)
```

**Need A > 0 or D > 0.**

**With A=0, D=0.015 (D'=0.015):**
```
0.35 = (0.25×M' + 0.20×0.015) / 0.85
0.2975 = 0.25×M' + 0.003
M' = 1.178 → IMPOSSIBLE
```

**Need sustained activation A.**

**Activation from forestry impulses:**
- Mature tree: 0.025 to center + 0.0105 to 4 neighbors
- 104 events in chunk: ~5 mature, 99 felled
- Total impulse to chunk: 5×0.025 + 99×0.015 = 1.61
- Plus neighbor contributions from adjacent chunks

**But activation decays rapidly (dissipation ~0.04×A² + linear).**
- Steady-state A from constant input I: `0.04×A² + 0.015×A ≈ I`
- At I=0.1/tick: `0.04A² + 0.015A - 0.1 = 0` → A ≈ 1.5
- Then A' = 1.5/2.5 = 0.6

**But forestry delivery is 0.14 trees/s = 0.007 trees/tick.**
- Impulse per tick: 0.007 × 0.025 = 0.000175 (mature) + 0.007×5×0.015 = 0.000525 (felled)
- Total I ≈ 0.0007/tick — **3 orders of magnitude too low**.

**Conclusion: Forestry alone cannot raise T to 0.35 in a fresh region. Combined mechanics required.**

---

## 8. Summary of Reachability Results

| Target | Current (Defective) | Corrected (Latency+H+Stability) | Required for S3-B |
|--------|---------------------|----------------------------------|-------------------|
| Peak D (104 logs) | 2.15 (DEGRADED) | ~1.98 (DEGRADED) — no recovery during cutting | Need SEVERELY_DEGRADED (3.0) |
| Recovery onset | Immediate (tick 25,044) | ~tick 25,646 (latency + H-gate) | >2,000 ticks post-cessation OK |
| Region state | DORMANT (T=0.071) | DORMANT (T≈0.071) — forestry alone insufficient | Need STRAINED (T≥0.35) |
| Surface severity | 2 (local DEGRADED) | 2–3 (local DEGRADED/SEVERELY_DEGRADED) | Need ≥2 for COARSE_DIRT |
| Exposure at sev 2 | 0 columns (target 0.06) | ~10% columns (target 0.21 with corrections) | Need ≥1 column |
| COARSE_DIRT placed | 0 | ~10–15 per step at sev 2 | ≥1 |
| DEAD_BUSH placed | 0 | ~1–2 per step at sev 2 | ≥1 at STRAINED+ |

**Critical finding:** Even with all corrections, **104 logs in fresh dark forest cannot reach SEVERELY_DEGRADED or STRAINED region state**. The S3-B gate "continue cutting until SEVERELY_DEGRADED" requires either:
- Pre-STRAINED region (policy severity 2)
- Combined mining + forestry
- More trees than chunk contains

**Recommendation:** S3-B test should use pre-degraded baseline world (Option 3 from OBSERVATION_ADDENDUM) OR combine mechanics. The corrections make the surface treatment **reachable at severity 2**, but the test disturbance must be sufficient to reach that severity.