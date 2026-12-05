# S3-B Defect Interaction Analysis

**Date:** 2026-12-05  
**Branch:** `defect-correction-baseline` @ `a63713e`  
**Purpose:** Map dependencies, root causes vs. secondary symptoms, and interaction effects between all six defects.

---

## 1. Defect Dependency Graph

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         S3-B SURFACE TREATMENT FAILURE                       │
│                    (COARSE_DIRT/DEAD_BUSH not appearing)                     │
└─────────────────────────────────────────────────────────────────────────────┘
                                     │
                    ┌────────────────┼────────────────┐
                    ▼                ▼                ▼
         ┌─────────────────┐ ┌───────────────┐ ┌─────────────────┐
         │  D3: Exposure   │ │  D6: Policy   │ │  D1/D2: Recovery│
         │  Unreachable    │ │  Misrouting   │ │  Runs Too Early │
         └────────┬────────┘ └───────┬───────┘ └────────┬────────┘
                  │                  │                  │
                  │                  │                  │
                  ▼                  ▼                  ▼
         ┌─────────────────────────────────────────────────────┐
         │           D5: Stability Ratchet                      │
         │   (per-tree damage decays from 0.1167 → 0.0667)      │
         └────────────────────────┬────────────────────────────┘
                                  │
                                  ▼
         ┌─────────────────────────────────────────────────────┐
         │           D4: Energy Accounting Split                │
         │   (104 FORESTRY events → 2.81 energy, not 17.3)      │
         └────────────────────────┬────────────────────────────┘
                                  │
                                  ▼
         ┌─────────────────────────────────────────────────────┐
         │   LOW SUBSTRATE TENSION (T=0.071 ≪ 0.35)            │
         │   → Region stays DORMANT → Policy RECOVERY           │
         └─────────────────────────────────────────────────────┘
```

---

## 2. Root Cause vs. Secondary Symptom Classification

### Root Causes (Primary Defects)

| Defect | Root Cause | Evidence |
|--------|------------|----------|
| **D1 — Latency not wired** | Approved latency patch exists in working tree but `recoveryQualified()` never called in `update()` | Zero call sites in `src/main`; deployed JAR lacks H/latency code |
| **D2 — H-recurrence not deployed** | Working tree has Formulation B + gate; deployed JAR is from earlier commit without these changes | `javap` on deployed JAR: 9-field `SuccessionState`, no `history`/`historyTick` |
| **D3 — Exposure unreachable** | `EXPOSURE_TARGET` calibrated for average biomes; dark forest intactness (0.337–0.687) exceeds severity 1–2 targets (≤0.22) even before refuge suppression | Amulet measurement on saved world; VisualPattern constants |
| **D4 — Energy accounting split** | Tree-cut deduplication classifies felled logs as MINING (0.02 energy) but semantic telemetry labels all 104 as FORESTRY | `TensionEvents.java:141–147`; `DisturbanceInterpreter` weights |
| **D5 — Stability ratchet** | `recover()` unconditionally adds `increment × 0.08` to stability; no decay during quiet; no substrate coupling | `SuccessionModel.java:516`; Run 1 final stability=0.9989 |
| **D6 — Policy misrouting** | Rule R routes to recovery when `effectiveStage.isRecovery()` even if authoritative local `succession` is degraded | `RegionEcologyManager.java:2256–2271` |

### Secondary Symptoms (Consequences)

| Symptom | Caused By | Not Independent Defect |
|---------|-----------|------------------------|
| Region never STRAINED (meanT=0.039) | D4 (low energy) + D5 (stability reduces damage) + substrate weights | — |
| Local succession recovered in ~60 ticks | D1 (no latency) + D2 (no H-gate) + D5 (high support) | — |
| Per-tree damage 0.0667 (not 0.1167) | D5 (stability=0.9989) | — |
| H* ≈ 0.76 but gate unused | D2 (not deployed) | — |
| Semantic telemetry vs. energy mismatch | D4 (classification split) | — |

---

## 3. Pairwise Interaction Matrix

| | D1 Latency | D2 H-Gate | D3 Exposure | D4 Energy | D5 Stability | D6 Policy |
|---|---|---|---|---|---|---|
| **D1 Latency** | — | **Synergistic** | Independent | **Amplifies** | **Prevents ratchet** | Independent |
| **D2 H-Gate** | Synergistic | — | Independent | **Amplifies** | **Prevents ratchet** | Independent |
| **D3 Exposure** | Independent | Independent | — | Independent | Independent | **Blocks surface** |
| **D4 Energy** | Amplifies | Amplifies | Independent | — | **Reduces damage** | **Lowers tension** |
| **D5 Stability** | Prevents ratchet | Prevents ratchet | Independent | Reduces damage | — | Independent |
| **D6 Policy** | Independent | Independent | Blocks surface | Lowers tension | Independent | — |

### Key Interactions Explained

#### D1 × D2: Dual Recovery Suppression (Synergistic)
- **D2 alone**: H-gate suppresses recovery while `H ≥ H_q` (sustained disturbance).
- **D1 alone**: Latency gate suppresses recovery for `300 + 250×severity` ticks post-disturbance.
- **Combined**: Recovery requires **BOTH** `H < H_q` **AND** latency satisfied.
- **Run 1**: Neither active in deployed JAR → recovery immediate.
- **Corrected**: Sustained forestry (interval 143 ticks) never satisfies latency → H stays high → dual suppression → degradation accumulates.

#### D1/D2 × D5: Stability Ratchet Prevention
- **Without D1/D2**: Recovery runs every quiet step → stability increments each step → ratchets to 1.0.
- **With D1/D2**: Recovery suppressed during disturbance → fewer recovery steps → stability doesn't ratchet.
- **Quantified**: Run 1 had ~60 recovery steps → stability +0.08 × 0.23 × 60 ≈ +1.1 (clamped to 1.0). With latency, ~0 recovery steps during active cutting → stability stays near 0.5.

#### D4 × D5: Energy Reduction Loop
- **D4**: Felled logs count as MINING (0.02) not FORESTRY (0.1667) → 6.1× less energy.
- **D5**: High stability → damage multiplier `(1 - 0.6×S)` → at S=0.9989, multiplier=0.40 → per-tree damage 0.0667.
- **Combined**: Low energy + low damage → substrate tension T=0.071 (vs 0.35 threshold) → region DORMANT.

#### D3 × D6: Surface Treatment Block
- **D6**: Region policy RECOVERY (severity 0) but local DEGRADED (severity 2) → `max(0,2)=2` → `applyStrained` eligible.
- **D3**: Even at severity 2, `exposureTarget ≈ 0.06` < min intactness 0.337 → `exposeGround=false`.
- **Result**: Severity 2 route executes but authorizes zero exposures → visual counters unchanged.

---

## 4. Causal Chain from Root Causes to S3-B Failure

```
ROOT CAUSES
    │
    ├─► D1: Latency patch not wired ──► Recovery immediate on quiet step
    │                                       │
    │                                       ▼
    ├─► D2: H-recurrence not deployed ──► H-gate not evaluated
    │                                       │
    │                                       ▼
    ├─► D5: Stability ratchet ──► Per-tree damage 0.1167 → 0.0667 (×0.57)
    │                                       │
    │                                       ▼
    ├─► D4: Felled logs = MINING energy ──► Region energy 2.81 (not 17.3)
    │                                       │
    │                                       ▼
    └─► Low substrate tension (T=0.071) ──► Region state DORMANT
                                              │
                                              ▼
                                    Policy RECOVERY (mined≥80, lowTension≥40)
                                              │
                                              ▼
                                    Policy severity = 0
                                              │
                                              ▼
                              Local DEGRADED (severity 2) → max(0,2)=2
                                              │
                                              ▼
                              applyStrained(EXPOSE_DIRT) eligible
                                              │
                                              ▼
                              ┌───────────────┴───────────────┐
                              ▼                               ▼
                        D3: Exposure                    D6: Rule R
                        target 0.06                     may misroute
                        intactness                      to recovery
                        min 0.337                       if effectiveStage
                              │                         isRecovery
                              ▼
                        exposeGround = FALSE for all columns
                              │
                              ▼
                        0 COARSE_DIRT, 0 DEAD_BUSH
                              │
                              ▼
                        S3-B SURFACE TREATMENT: FAIL
```

---

## 5. Correction Interaction Effects

### After Applying All Corrections

| Metric | Run 1 (Defective) | Corrected Projection | Change |
|--------|-------------------|---------------------|--------|
| Region energy | 2.81 | 2.81 (D4 telemetry only) | — |
| Per-tree damage (S=0.5) | 0.1167 | 0.1167 (D5 fixed) | +57% |
| Peak degradation (D) | 2.15 | ~3.5 (accumulates) | +63% |
| Local stage reached | DEGRADED | SEVERELY_DEGRADED | +1 band |
| Recovery onset | Immediate (tick 25,044) | ~tick 25,600 (latency + H-gate) | +556 ticks |
| Recovery duration | ~60 ticks | ~200 ticks (higher D) | +140 ticks |
| Stability at peak | 0.9989 | ~0.55 (no ratchet) | -45% |
| Severity for surface | 2 | 3 (SEVERELY_DEGRADED) | +1 |
| Exposure target (sev 3) | 0.11 | 0.19 (biome factor 1.8) | +73% |
| Columns eligible (sev 3) | 0 | ~40/256 (15%) | +40 |
| COARSE_DIRT placed | 0 | ~10–15 per step | +10–15 |

### Critical Path Dependencies

```
D2 (deploy H-recurrence) ──► D1 (wire latency + unify clock)
       │                            │
       │                            ▼
       │                      D5 (stability fix) ← independent but recommended before D1
       │                            │
       ▼                            ▼
D3 (exposure fix) ◄────────── D6 (policy fix) ◄── both independent
       │
       ▼
D4 (telemetry alignment) ◄── independent, observational only
```

**Deployment Order:**
1. **D2** — Rebuild JAR from working tree (contains Formulation B + H-gate)
2. **D5** — Fix stability ratchet (Option B minimal, Option A preferred)
3. **D1** — Wire latency gate + unify clock to `world.getTime()`
4. **D3** — Biome-aware exposure modulation
5. **D6** — Fix Rule R to respect authoritative local state
6. **D4** — Align semantic telemetry labels with energy accounting

---

## 6. Risk Assessment: Partial Corrections

| Scenario | Risk |
|----------|------|
| **Only D1 (latency) without D2 (H-gate)** | Latency alone may not suppress recovery during sustained disturbance if interval > latency (e.g., light logging). H-gate provides continuous suppression. |
| **Only D2 (H-gate) without D1 (latency)** | H decays exponentially (τ=90s); after ~600 ticks quiet, H < H_q → recovery begins. Latency adds minimum 300+ ticks regardless of H. |
| **Only D3 (exposure) without D1/D2/D5** | Severity never reaches 2–3 because recovery drains degradation immediately. Exposure fix alone cannot activate. |
| **Only D5 (stability) without D1/D2** | Per-tree damage stays 0.1167, but recovery still immediate → degradation peaks at ~2.15 (DEGRADED), not SEVERELY_DEGRADED. |
| **D1/D2/D5 without D3** | Degradation reaches SEVERELY_DEGRADED (severity 3) but exposure target 0.11 < intactness 0.337 → still zero COARSE_DIRT. |
| **D6 without D1/D2/D5** | Local DEGRADED correctly routes to severity 2, but recovery still immediate → local never stays DEGRADED long enough for surface step to execute. |

**Conclusion:** All six corrections are necessary for S3-B surface treatment to activate under delivered disturbance. D1, D2, D5 form the "recovery suppression triad"; D3 enables the visual result; D6 ensures correct routing; D4 aligns observability.

---

## 7. Verification Strategy for Interactions

| Interaction | Test | Expected Outcome |
|-------------|------|------------------|
| D1 × D2 | Sustained forestry at 0.14 trees/s for 500 ticks | Degradation accumulates to ≥3.0; zero recovery steps during active cutting |
| D1 × D5 | 10 trees, then 2000 ticks quiet | Stability ≤ 0.6 at end; no ratchet to 1.0 |
| D2 × D5 | Sustained disturbance, then quiet | H stays > H_q during disturbance; recovery starts only after H decay + latency |
| D3 × D6 | Local DEGRADED in RECOVERY policy region | Surface applies severity 2 (applyStrained), not recovery |
| D4 × D1/D2 | Semantic telemetry energy sum | Matches RegionHistory energy (2.81) and local energy (2.83) |
| Full chain | 100 dark_oak_log in fresh dark forest | COARSE_DIRT ≥ 10, DEAD_BUSH ≥ 2, region reaches STRAINED or local SEVERELY_DEGRADED |

---

## 8. Summary

- **Three root causes form a triad**: D1 (latency), D2 (H-gate), D5 (stability) — all suppress recovery prematurely.
- **One root cause blocks visual output**: D3 (exposure calibration) — even with correct severity, surface treatment cannot activate.
- **One root cause misroutes policy**: D6 (Rule R) — can send degraded units to recovery pathway.
- **One root cause confounds observability**: D4 (telemetry/energy split) — semantic labels don't match energy accounting.
- **All six must be corrected** for S3-B to pass under the delivered disturbance profile.
- **Correction order matters**: Deploy D2 first (working tree), then D5, D1, D3, D6, D4.