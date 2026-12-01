# Aspect Vector Analysis — UTD_DYNAMICAL_VALIDATION_01

**Session:** 2026-11-12T18-22-32 | **Source:** Original full telemetry + production source code

---

## 1. Implementation Definition

[SOURCE-VERIFIED]

The aspect vector is a **per-chunk, 6-channel modal state** tracking the qualitative character of player activity. It is NOT a spatial vector — there is no inter-chunk transport of aspect intensity.

**File:** `src/main/java/com/utdmod/tension/AspectType.java`

| Channel | Contract ID | Decay rate | Active in this session? |
|---------|-------------|------------|------------------------|
| EXTRACTIVE | industrial | 0.001/step | Yes — MINING, FORESTRY |
| COMBATIVE | entropic | 0.002/step | No combat in session |
| THERMAL | thermal | 0.0015/step | Inactive (reserved) |
| ARCANE | arcane | 0.001/step | No enchant/ritual |
| BIOLOGICAL | biological | 0.001/step | Yes — FORESTRY |
| HYDROLOGICAL | hydrological | 0.0012/step | Inactive (reserved) |

**File:** `src/main/java/com/utdmod/tension/ModalState.java`

Each chunk stores three arrays of length 6:
- `intensity[6]` — current aspect intensity per channel, clamped to [0, 1]
- `inputAccum[6]` — accumulated input since last integration step, reset each step
- `exposure[6]` — low-pass filtered intensity (τ = 25 seconds)

**Update equation per channel (ModalState.java:25):**
```
σ(x) = x / (1 + x)            // saturating input
dI = σ(x) × (1 - I) - λ × I  // Euler step
intensity = clamp01(I + dI)
exposure += (intensity - exposure) × min(1, dt/τ)  // low-pass, dt=0.25s, τ=25s
```

**Perturbation → aspect mapping (AspectContributionTable.java):**

| Perturbation | EXTRACTIVE | BIOLOGICAL | Other |
|--------------|-----------|------------|-------|
| MINING | 0.08 | 0 | — |
| FORESTRY | 0.05 | 0.03 | — |
| MOVEMENT | 0 | 0 | All zero |
| COMBAT | 0 | 0 | 0.10 COMBATIVE |

Movement contributes zero to all aspect channels — it is substrate-only.

## 2. Coupling to Substrate

[SOURCE-VERIFIED]

The aspect vector feeds back into the substrate through three pathways, all using `meanExposure()` (average of 6 exposure channels):

1. **Activation susceptibility** (FieldDerivative.java:62): `+0.05 × aspectGate` where `aspectGate = exposure/(1+exposure)`. Gain = 0.05.
2. **Field depth ledger** (FieldDerivative.java:118): `+0.00008 × aspectSat`. Gain = 0.00008.
3. **Regional baseline** (RegionalBaseline.java:21): 15% weight blend of neighbor meanExposure into baseline target.

**No coupling to transport, tension, or structural resistance.**

## 3. Runtime Evidence

[DIRECTLY OBSERVED]

`modal_enabled=true` in config and provenance. All 583,542 snapshots contain `aspect_intensities` and `aspect_exposures` maps. Perturbation records contain `aspect_inputs` for events with non-zero contributions (626 of 8,995 perturbations; the remaining 8,369 are MOVEMENT with zero contributions).

### Phase 3 — Mining hotspot (chunk 3,23)

| Tick | industrial_I | industrial_E |
|------|-------------|-------------|
| 12000 | 0.7976 | 0.2569 |
| 13000 | 0.9664 | 0.8619 |
| 14000 | 0.9670 | 0.9516 |
| 15000 | 0.9369 | 0.9552 |
| 16000 | 0.9285 | 0.9208 |

Industrial intensity saturated near 0.97 within ~1000 ticks. Exposure lagged but converged to ~0.96. Only the EXTRACTIVE channel was active — mining contributes only to industrial.

### Phase 7 — Forestry (chunk 39,16)

| Tick | industrial_I | biological_I | biological_E |
|------|-------------|-------------|-------------|
| 62000 | 0.000 | 0.000 | 0.000 |
| 64000 | 0.386 | 0.233 | 0.206 |
| 66000 | 0.628 | 0.390 | 0.376 |
| 68000 | 0.640 | 0.381 | 0.418 |
| 70000 | 0.429 | 0.256 | 0.283 |
| 72000 | 0.288 | 0.171 | 0.190 |

Both EXTRACTIVE (0.05 per forestry event + mining) and BIOLOGICAL (0.03 per forestry event) channels activated. Industrial peaked at 0.640, biological at 0.390. Both decayed after activity ceased. The combined effect on `meanExposure()` was at most ~(0.640+0.390)/6 = 0.172, producing `aspectGate = 0.172/1.172 = 0.147`, contributing `0.05 × 0.147 = 0.0074` to activation susceptibility — a small but non-zero coupling.

### Phase 6 — Movement (chunk 30,12)

All aspect channels remained at 0.0 throughout Phase 6. MOVEMENT has zero aspect contributions. The aspect vector was not involved in Phase 6 path formation or its failure.

## 4. Classification

| Component | Status |
|-----------|--------|
| EXTRACTIVE channel | **Implemented and runtime-observed** |
| BIOLOGICAL channel | **Implemented and runtime-observed** |
| COMBATIVE channel | Implemented, not runtime-observed (no combat) |
| THERMAL channel | Implemented (reserved), not runtime-observed |
| ARCANE channel | Implemented, not runtime-observed (no enchant/ritual) |
| HYDROLOGICAL channel | Implemented (reserved), not runtime-observed |
| Coupling to activation | **Implemented and runtime-observed** (small gain) |
| Coupling to depth | **Implemented** (very small gain, not separately observable) |
| Coupling to baseline | **Implemented** (15% blend, not separately observable) |
| Coupling to transport | Not implemented |
| Coupling to tension | Not implemented |
| Coupling to corridor strength | Not implemented |

## 5. Functional Significance

The aspect vector modulates the substrate through three weak coupling terms (gains 0.05, 0.00008, 0.15). In this session:

- The maximum `meanExposure()` was ~0.16 (Phase 7), producing an activation susceptibility boost of ~0.007 — approximately 5% of the total susceptibility range.
- The depth ledger contribution was ~0.00008 × 0.15 = 1.2×10⁻⁵ per step — negligible compared to the activation-ledger gain of 0.0002.
- The baseline blend was 15% of a 0.16 exposure value = 0.024 — small compared to the 85% memory/depth contribution.

The aspect vector is a **real, active, but quantitatively weak** modulator. It does not drive any mechanism by itself; it adjusts the gain of existing substrate pathways. It cannot be credited with or blamed for any observed outcome in isolation.
