# Aspect Vector Source Trace — UTD_DYNAMICAL_VALIDATION_01

**Session:** 2026-11-12T18-22-32 | **Method:** Read-only source code inspection | **Date:** 2026-11-12

---

## 1. Definition and Type Hierarchy

### 1.1 AspectType enum

**File:** `src/main/java/com/utdmod/tension/AspectType.java:1-75`

The aspect vector is a per-chunk, 6-channel qualitative activity classifier. Each channel has:
- `index` (0-5), `defaultDecayRate`, `contractId` (stable string), `nbtKey` (persistence key)

| Index | Enum | Contract ID | Decay Rate | NBT Key | Active? |
|-------|------|-------------|------------|---------|---------|
| 0 | EXTRACTIVE | industrial | 0.001/step | extractive | Yes |
| 1 | COMBATIVE | entropic | 0.002/step | combative | Yes |
| 2 | THERMAL | thermal | 0.0015/step | thermal | No (reserved) |
| 3 | ARCANE | arcane | 0.001/step | arcane | Yes |
| 4 | BIOLOGICAL | biological | 0.001/step | biological | Yes |
| 5 | HYDROLOGICAL | hydrological | 0.0012/step | hydrological | No (reserved) |

`COUNT = 6`, `NBT_VERSION = 2`

### 1.2 ModalState storage

**File:** `src/main/java/com/utdmod/tension/ModalState.java:11-163`

Each chunk stores a `ModalState` instance containing three arrays of length 6:
- `intensity[6]` — current aspect intensity per channel, clamped to [0, 1]
- `inputAccum[6]` — accumulated input since last integration step, reset each step
- `exposure[6]` — low-pass filtered intensity (τ = 25 seconds)

**Key methods:**
- `addInput(AspectType, double)` (line 22): accumulates contribution into `inputAccum`
- `integrateStep(ModalParams)` (line 31): Euler step for all 6 channels, then refreshes exposure
- `meanExposure()` (line 51): scalar average of `exposure[0..5]` — the main coupling output
- `meanIntensity()` (line 59): scalar average of `intensity[0..5]`

**Per-channel update equation** (`ModalState.java:38-46`):
```
σ(x) = x / (1 + x)                    // saturating input
dI = σ(x) × (1 - I) - λ × I           // Euler step
intensity = clamp01(I + dI)
exposure += (intensity - exposure) × min(1, dt/τ)    // low-pass, dt=0.25s, τ=25s
```

Where `x` is the accumulated input, `λ` is the per-channel decay rate, `dt = INTEGRATION_DT_SECONDS = 0.25`, `τ = exposureTauSeconds()`.

### 1.3 Per-chunk ownership

**File:** `src/main/java/com/utdmod/tension/ChunkTensionData.java:208-216`

`getOrCreateModalState(ChunkPos)` — each chunk gets its own ModalState. There is no inter-chunk transport of aspect intensity. The aspect vector is strictly local.

---

## 2. Perturbation → Aspect Mapping

### 2.1 Contribution table

**File:** `src/main/java/com/utdmod/research/AspectContributionTable.java:1-90`

Static lookup returning a length-6 vector per perturbation type:

| PerturbationType | EXTRACTIVE | COMBATIVE | THERMAL | ARCANE | BIOLOGICAL | HYDROLOGICAL |
|-----------------|-----------|-----------|---------|--------|------------|--------------|
| MINING | 0.08 | 0 | 0 | 0 | 0 | 0 |
| DEEP_MINING | 0.06 | 0 | 0 | 0 | 0 | 0 |
| FORESTRY | 0.05 | 0 | 0 | 0 | 0.03 | 0 |
| COMBAT | 0 | 0.10 | 0 | 0 | 0 | 0 |
| COMBAT (villager) | 0 | 0.20 | 0 | 0 | 0 | 0 |
| PORTAL | 0 | 0.03 | 0 | 0.02 | 0 | 0 |
| ENCHANT | 0 | 0 | 0 | 0.08 | 0 | 0 |
| RITUAL | 0 | 0 | 0 | 0.08 | 0 | 0 |
| SLEEP | 0 | 0 | 0 | 0 | 0.02 | 0 |
| BULK_BUILD | 0.04 | 0 | 0 | 0 | 0 | 0 |
| MOVEMENT | 0 | 0 | 0 | 0 | 0 | 0 |
| FATIGUE/BOT/SYNTHETIC | 0 | 0 | 0 | 0 | 0 | 0 |

**MOVEMENT contributes zero to all aspect channels** — by design, not omission.

### 2.2 Wiring path

1. `ResearchPerturbationBridge.applyLocalPerturbation()` calls `AspectContributionTable.forPerturbationType(type)` to get the vector
2. Non-zero contributions are applied via `AspectContributionTable.applyAll(contributions, ModalState::addInput)`
3. The `ModalState.addInput()` accumulates into `inputAccum[aspect.index]`

---

## 3. Integration Cadence

**File:** `src/main/java/com/utdmod/core/TensionServerTick.java:98-103`

Modal integration runs on the same 5-tick cadence as substrate integration:
- `tickCounter % 5 == 0` → `tickSubstrate(server)` → `chunkData.integrateAllSubstrateStates()`
- Inside `integrateAllSubstrateStates`, the modal step runs immediately after the substrate Euler step for each chunk

---

## 4. Coupling to Substrate (Downstream Consumers)

### 4.1 Activation susceptibility

**File:** `src/main/java/com/utdmod/tension/FieldDerivative.java:62`

```java
double aspectGate = ctx.aspectExposure / (1.0 + ctx.aspectExposure);
double susceptibility = 0.15
    + 0.35 * memorySusceptibility
    + 0.20 * depthSusceptibility
    + 0.20 * baselineSusceptibility
    + parameters.aspectSusceptibilityGain * aspectGate;
```

`aspectExposure` is `ModalState.meanExposure()` — the scalar average of 6 exposure channels. The gain parameter `aspectSusceptibilityGain` (from `ParameterSet.runtime()`) multiplies the gated exposure into the activation susceptibility term.

**Dependency type:** Direct mathematical dependency — `meanExposure()` → `aspectGate` → `susceptibility` → `inputDrive` → `dA`.

### 4.2 Field depth ledger

**File:** `src/main/java/com/utdmod/tension/FieldDerivative.java:118-119`

```java
double aspectSat = ctx.aspectExposure / (1.0 + ctx.aspectExposure);
// ... in ledger sum:
+ parameters.depthLedgerAspectGain * aspectSat
```

`depthLedgerAspectGain` (from `ParameterSet.runtime()`) is a small coefficient adding `aspectSat` to the depth growth ledger.

**Dependency type:** Direct mathematical dependency — `meanExposure()` → `aspectSat` → `ledger` → `growthFactor × ledger` → `dD`.

### 4.3 Regional baseline

**File:** `src/main/java/com/utdmod/tension/RegionalBaseline.java:21-34`

```java
public static double persistentContribution(SubstrateState state, double aspectHistoryMean,
                                            double aspectHistoryWeight) {
    // ...
    double base = 0.40 * normM + 0.40 * normD + 0.20 * fragility;
    double w = Math.max(0.0, Math.min(1.0, aspectHistoryWeight));
    if (w <= 0.0) return base;
    double aspect = Math.max(0.0, Math.min(1.0, aspectHistoryMean));
    return (1.0 - w) * base + w * aspect;
}
```

When `aspectHistoryWeight > 0`, the regional baseline target blends aspect history into the target at the specified weight. The default weight in `mooreNeighborhoodTarget()` is 0.15 (15%).

**Dependency type:** Conditional mathematical dependency — `meanExposure()` → `persistentContribution` → `mooreNeighborhoodTarget` → `regionalBaselineTarget` → `dB` (via `regionalPull`).

### 4.4 No coupling to transport, tension, corridor strength, or structural resistance

[SOURCE-VERIFIED] There are no references to `meanExposure()`, `getExposure()`, `getIntensity()`, or `ModalState` in:
- `SubstrateTransport.java` — transport computation does not read aspect state
- `SubstrateObservationModel.java` — local tension T(x) uses only A, M, D (not aspect)
- `TensionManager.java` — global tension uses only `computeLocalTension()` per chunk
- `RegionManager.java` — region formation uses `computeLocalTension()`
- `GrassWearActuator.java` — corridor strength uses transport values, not aspect

---

## 5. Serialization (NBT Persistence)

**File:** `src/main/java/com/utdmod/tension/ModalState.java:94-132`

`toNbt()`: writes NBT version byte, 6 intensity doubles, `modalInputAccum` compound (6 doubles), `modalExposure` compound (6 doubles).

`fromNbt(NbtCompound)`: migration-aware deserialization. Version 1 (extractive/combative only) loads into the same channels; missing channels default to 0. If `modalExposure` is absent, exposures are cold-started from intensities so Depth/B see history after reload.

---

## 6. Telemetry Emission

**File:** `src/main/java/com/utdmod/replay/SemanticTelemetry.java` and `SemanticFieldSnapshot.java`

All 583,542 field snapshots in the semantic telemetry contain:
- `aspect_intensities`: map of contract_id → intensity value (6 channels)
- `aspect_exposures`: map of contract_id → exposure value (6 channels)

Perturbation records contain `aspect_inputs` for events with non-zero contributions (626 of 8,995 perturbations; the remaining 8,369 are MOVEMENT with zero contributions).

---

## 7. Consumers Summary

| Consumer | File:Line | Input | Dependency Type | Runtime Observed? |
|----------|-----------|-------|-----------------|-------------------|
| Activation susceptibility | FieldDerivative.java:62 | `meanExposure()` | Direct math | Yes — aspect_intensities/exposures in snapshots |
| Depth ledger | FieldDerivative.java:118 | `meanExposure()` | Direct math | Yes — but effect too small to isolate |
| Regional baseline | RegionalBaseline.java:21 | `meanExposure()` per neighbor | Conditional (weight=0.15) | Yes — but effect blended with M/D |
| Transport | — | — | No connection | N/A |
| Local tension T(x) | SubstrateObservationModel.java:18 | A, M, D only | No connection | N/A |
| Global tension | TensionManager.java:54 | T(x) only | No connection | N/A |
| Region detection | RegionManager.java:80 | T(x) only | No connection | N/A |
| Corridor strength | GrassWearActuator.java | Transport only | No connection | N/A |
| Structural resistance | FieldDerivative.java:155 | M, D, stability gates | No connection | N/A |

---

## 8. Runtime Reconstructability

The aspect vector was **directly recorded** in all 583,542 field snapshots via `aspect_intensities` and `aspect_exposures` maps. No reconstruction is needed — the values are directly observed.

The `aspect_vector_runtime_analysis.jsonl` has been created from the existing field_evolution JSONL files, which already contain aspect data per snapshot.

---

## 9. Unresolved Questions

1. **What is the actual value of `aspectSusceptibilityGain`?** This parameter is in `ParameterSet.runtime()` and was not directly inspected. The ASPECT_VECTOR_ANALYSIS.md estimates the gain at 0.05 based on code comments, but the exact runtime value should be verified from `ParameterSet.java`.

2. **What is the actual value of `depthLedgerAspectGain`?** Same — needs verification from `ParameterSet.java`.

3. **Was the `aspectHistoryWeight` actually 0.15 during this run?** The RegionalBaseline API accepts a weight parameter, but the caller that passes it was not traced. If the weight was 0, the regional baseline coupling was inactive.
