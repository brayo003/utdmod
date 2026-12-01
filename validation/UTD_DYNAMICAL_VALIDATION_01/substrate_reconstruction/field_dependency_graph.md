# Field Dependency Graph — UTD_DYNAMICAL_VALIDATION_01

**Session:** 2026-11-12T18-22-32 | **Method:** Source code inspection (read-only) | **Date:** 2026-11-12

---

## 1. State Variables

All source references verified by reading the actual Java files.

### 1.1 Primary evolving state (per-chunk, persisted to NBT)

| Variable | Class | File:Line | NBT Persisted? |
|----------|-------|-----------|----------------|
| Activation (A) | SubstrateState | SubstrateState.java:14 | Yes |
| Memory (M) | SubstrateState | SubstrateState.java:15 | Yes |
| Transport (T) | SubstrateState | SubstrateState.java:16 | Yes (stored, not recomputed) |
| Field Depth (D) | SubstrateState | SubstrateState.java:17 | Yes |
| Baseline (B) | SubstrateState | SubstrateState.java:18 | Yes |
| Structural Resistance (S) | SubstrateState | SubstrateState.java:25 | Yes |
| Peak Activation | SubstrateState | SubstrateState.java:21 | Yes |
| Convergence | SubstrateState | SubstrateState.java:22 | Yes |
| Readiness (R) | SubstrateState | SubstrateState.java:20 | Derived (computed) |
| Capacity (C) | SubstrateState | SubstrateState.java:23 | Derived (computed) |
| Radius | SubstrateState | SubstrateState.java:24 | Derived (computed) |
| External Input | SubstrateState | SubstrateState.java:19 | Transient (reset each step) |

### 1.2 History auxiliaries (per-chunk, persisted to NBT)

| Variable | File:Line | Purpose |
|----------|-----------|---------|
| memoryTimerSeconds | SubstrateState.java:27 | Continuous above-threshold activation exposure (gates memory formation) |
| stabilityTimerSeconds | SubstrateState.java:29 | Continuous stable-condition exposure (gates S formation) |
| burstEwma | SubstrateState.java:31 | Smoothed discrete-impulse burstiness (drives S damage) |
| activationExposure | SubstrateState.java:33 | Low-pass filtered activation history (feeds Depth ledger) |
| flowExposure | SubstrateState.java:35 | Low-pass filtered absolute transport throughput (feeds Depth ledger) |

### 1.3 Modal/aspect state (per-chunk, persisted to NBT)

| Variable | Class | File:Line |
|----------|-------|-----------|
| intensity[6] | ModalState | ModalState.java:13 |
| inputAccum[6] | ModalState | ModalState.java:14 |
| exposure[6] | ModalState | ModalState.java:16 |

### 1.4 Derived metrics (computed on demand, NOT persisted)

| Variable | Computed By | File:Line |
|----------|-------------|-----------|
| Local tension T(x) | SubstrateObservationModel | SubstrateObservationModel.java:18 |
| Global tension T_global | TensionManager | TensionManager.java:54 |
| Readiness | SubstrateObservationModel | SubstrateObservationModel.java:33 |
| Potential | SubstrateObservationModel | SubstrateObservationModel.java:39 |
| Danger | SubstrateObservationModel | SubstrateObservationModel.java:45 |

---

## 2. Dependency Graph (Directed)

```
                    ┌──────────────────────────────────────────────────────────────────┐
                    │                       PERTURBATIONS                              │
                    │  (MINING, MOVEMENT, FORESTRY, COMBAT, ENCHANT, RITUAL, etc.)     │
                    └──────┬──────────────────────────┬───────────────────────────────┘
                           │                          │
                           │ external impulse          │ aspect contribution vector
                           │                          │ (AspectContributionTable)
                           ▼                          ▼
                    ┌──────────────┐          ┌───────────────┐
                    │  Activation  │          │  inputAccum[6] │
                    │  (A)         │          │  (modal)      │
                    └──────┬───────┘          └───────┬───────┘
                           │                          │
                    ┌──────┴──────┐          ┌──────────┴───────┐
                    │ Structural  │          │  intensity[6]    │
                    │ Resistance  │          │  (modal, Euler)  │
                    │ (S) gates   │          └──────────┬──────┘
                    │ external    │                     │
                    └──────┬──────┘          ┌───────────┴──────┐
                           │                 │  exposure[6]      │
                           │                 │  (low-pass)       │
                           ▼                 └───────────┬──────┘
                    ┌──────────────┐                     │
                    │ effectiveExt │                     │ meanExposure()
                    │ = ext×(1-ρS)│                     │
                    └──────┬───────┘                     │
                           │                              │
                           ▼                              ▼
              ┌─────────────────────────────────────────────────┐
              │              Activation (A)                      │
              │  dA = responseGain × inputDrive                  │
              │     + 0.75 × transportDrive                       │
              │     - dissipation                                 │
              │  + aspectGate gain (0.05 × exposure/(1+exposure))│
              └──────┬──────────────────────────┬────────────────┘
                     │                          │
                     │ SpatialStencil           │ (A feeds neighbors via transport)
                     ▼                          ▼
              ┌──────────────┐         ┌──────────────────┐
              │  Memory (M)  │         │  Transport (T)   │
              │  formation   │         │  (inter-chunk)   │
              │  gated by    │         │  SubstrateTransport│
              │  memoryTimer │         │  computeIncoming  │
              │  & A threshold│        └───────┬──────────┘
              └──────┬───────┘                 │
                     │                         │ feeds back into A
                     │                         │ as transportDrive
                     ▼                         │
              ┌──────────────┐                │
              │  Field Depth  │◄───────────────┤
              │  (D)          │  flowExposure    │
              │  ledger =     │  (low-pass |T|)  │
              │  aExp + mGate  │                  │
              │  + flowSat    │                  │
              │  + aspectSat  │◄─── exposure[6]  │
              │  + org + base │                  │
              └──────┬───────┘                  │
                     │                          │
                     ▼                          ▼
              ┌──────────────┐         ┌──────────────────┐
              │  Baseline(B) │         │ Structural Resist.│
              │  localDrive  │         │ (S)              │
              │  + regionalPull│        │ build: org×stability│
              │  + decayB     │         │ damage: impulse    │
              │  + aspectHist │◄─── exposure[6] (via RegionalBaseline) │
              └──────┬───────┘         └──────────┬──────┘
                     │                            │
                     └────────────┬───────────────┘
                                  │
                                  ▼
                    ┌─────────────────────────────────────┐
                    │  Local Tension T(x)                 │
                    │  = (wA×A/(1+A) + wM×M/(1+M)         │
                    │     + wD×D/(1+D)) / (wA+wM+wD)      │
                    │  SubstrateObservationModel:18        │
                    └──────────┬──────────────────────────┘
                               │
                    ┌──────────┴──────────────┐
                    │                         │
                    ▼                         ▼
              ┌──────────────┐         ┌──────────────────┐
              │ Region       │         │ Global Tension   │
              │ detection    │         │ T_global         │
              │ (BFS on T(x)│         │ = mean(T(x))     │
              │  > 0.02)     │         │ over loaded chunks│
              └──────┬───────┘         └──────┬───────────┘
                     │                        │
                     ▼                        ▼
              ┌──────────────┐         ┌──────────────────┐
              │ Region state │         │ Storm detection  │
              │ (DORMANT/     │         │ (hysteresis 0.55)│
              │  GROWING/    │         ├──────────────────┤
              │  STRAINED/   │         │ Serpent spawn    │
              │  FRACTURED/  │         │ (threshold 0.60) │
              │  ANCIENT)    │         ├──────────────────┤
              └──────┬───────┘         │ Corruption levels│
                     │                 │ (0.20/0.40/0.60) │
                     ▼                 └──────────────────┘
              ┌──────────────┐
              │ StormManager  │
              │ (region-based│
              │  readiness)  │
              └──────┬───────┘
                     │
                     ▼
              ┌──────────────┐
              │ Ecology /    │
              │ Actuator     │
              │ evaluation   │
              └──────────────┘
```

---

## 3. Edge Classification

### 3.1 Direct mathematical dependencies (verified in source code)

| Edge | Source | Equation Location | Classification |
|------|--------|-------------------|---------------|
| Perturbation → A | external impulse | FieldDerivative.java:67-69 | Direct math |
| Perturbation → ModalState | aspect contribution | AspectContributionTable → ModalState.addInput | Direct math |
| S → A (gating) | `effectiveExternal = external × (1 - ρS)` | FieldDerivative.java:55 | Direct math |
| A → A (self-dynamics) | `dA = responseGain × inputDrive + 0.75 × transportDrive - dissipation` | FieldDerivative.java:70-76 | Direct math |
| A → M (formation gate) | `formation = computeMemoryFormation(A,B,D,parameters) × activationPeakStrength × memoryFormationGate` | FieldDerivative.java:81-84 | Direct math (gated) |
| A → M (decay) | `forgetting = -0.4 × decayRate × M × activityForgetting × decayShape` | FieldDerivative.java:86-88 | Direct math |
| A → D (ledger) | `depthLedgerActivationGain × aExpSat` | FieldDerivative.java:118 | Direct math |
| M → D (ledger) | `depthLedgerMemoryGain × memoryGate` | FieldDerivative.java:119 | Direct math |
| M → A (susceptibility) | `0.35 × M/(1+M)` in susceptibility | FieldDerivative.java:63 | Direct math |
| D → A (susceptibility) | `0.20 × D/(1+D)` in susceptibility | FieldDerivative.java:64 | Direct math |
| B → A (susceptibility) | `0.20 × B/(1+B)` in susceptibility | FieldDerivative.java:65 | Direct math |
| A → transport | pairwise flux `F_ij = conductance × (nA - A)` | SubstrateTransport.java:138 | Direct math |
| Transport → A | `0.75 × transportDrive` where transportDrive = transport + 0.35×diffusionA | FieldDerivative.java:72-73 | Direct math |
| Transport → D | `depthLedgerFlowGain × flowSat` where flowSat from flowExposure | FieldDerivative.java:120 | Direct math (indirect via exposure) |
| ModalState → A | `aspectSusceptibilityGain × aspectGate` | FieldDerivative.java:65-66 | Direct math |
| ModalState → D | `depthLedgerAspectGain × aspectSat` | FieldDerivative.java:119 | Direct math |
| ModalState → B | `aspectHistoryWeight × aspectHistoryMean` in RegionalBaseline | RegionalBaseline.java:21-34 | Conditional (weight > 0) |
| A → B (local drive) | `baselineLocalActivationWeight × A/(1+A)` | FieldDerivative.java:130 | Direct math |
| M → B (local drive) | `baselineLocalMemoryWeight × M/(1+M)` | FieldDerivative.java:131 | Direct math |
| D → B (local drive) | `baselineLocalDepthWeight × D/(1+D)` | FieldDerivative.java:132 | Direct math |
| B → B (decay) | `v2BaselineRelaxation × B + baselineSelfDamping × B` | FieldDerivative.java:134-135 | Direct math |
| M,D → S (build) | `sBuildGain × min(M/(1+M), D/(1+D)) × stabilityGate × coherenceGate × (1-S)` | FieldDerivative.java:154-157 | Direct math (gated) |
| Impulse → S (damage) | `sImpulseGain × impulseExcess²` | FieldDerivative.java:151 | Direct math |
| Burst → S (damage) | `sBurstGain × burstExcess²` | FieldDerivative.java:153 | Direct math |
| S → S (recenter) | `-(S - sNeutral) × sRecenterRate` | FieldDerivative.java:158 | Direct math |
| A,M,D → T(x) | weighted saturating mean | SubstrateObservationModel.java:18-30 | Direct math |
| T(x) → Region | threshold T(x) > 0.02 for BFS seed | RegionManager.java:80-84 | Direct math (threshold) |
| T(x) → T_global | mean over loaded chunks | TensionManager.java:54-89 | Direct math |
| T_global → Storm | hysteresis 0.55/0.40 | TensionManager.java:82-87 | Direct math (threshold) |
| T_global → Serpent | threshold 0.60 | TensionServerTick.java:300 | Direct math (threshold) |
| T_global → Corruption | thresholds 0.20/0.40/0.60/0.80 | TensionManager.java:90-98 | Direct math (threshold) |
| T(x) → Wraith | per-chunk probability scaled by T(x)/0.35 | TensionServerTick.java:276-278 | Direct math (probabilistic) |
| T(x) → ChunkState | thresholds for STABLE/STRAINED/FRACTURED/DECOUPLED | TensionServerTick.java:244-258 | Direct math (threshold) |

### 3.2 Indirect dependencies

| Edge | Path | Classification |
|------|------|---------------|
| Perturbation → T(x) | Perturbation → A → T(x) | Indirect |
| Perturbation → Region | Perturbation → A → T(x) → Region | Indirect |
| Perturbation → T_global | Perturbation → A → T(x) → T_global | Indirect |
| S → T(x) | S → A (gating external) → T(x) | Indirect |
| ModalState → T(x) | ModalState → A susceptibility → A → T(x) | Indirect |
| ModalState → Region | ModalState → A → T(x) → Region | Indirect |
| ModalState → T_global | ModalState → A → T(x) → T_global | Indirect |
| Transport → Region | Transport → A → T(x) → Region | Indirect |
| B → T(x) | B → A susceptibility → A → T(x) | Indirect |

### 3.3 No demonstrated connection

| Pair | Evidence |
|------|---------|
| ModalState ↔ Transport | No source code reference. Transport does not read aspect state. |
| ModalState ↔ Corridor strength | No source code reference. GrassWearActuator uses transport, not aspect. |
| ModalState ↔ Local tension T(x) | T(x) uses only A, M, D. Aspect is not an input. |
| S ↔ Transport (direct) | S gates external input only. Transport is not gated by S. |
| B ↔ Transport (direct) | B feeds susceptibility for A but transport has its own state-based modifier using A, M, D, B. This is a weak indirect coupling via transport modifier, not a direct dependency. |
| Region ↔ T_global | Region uses local T(x); T_global uses all chunks including non-region. No feedback from regions to T_global. |

### 3.4 Unresolved

| Item | Status |
|------|--------|
| Exact runtime values of `aspectSusceptibilityGain`, `depthLedgerAspectGain` | Not verified from ParameterSet.java |
| Whether `aspectHistoryWeight` was > 0 during this run | Caller not traced |
| Whether wraiths were actually spawned during this session | Probability was negligibly small but not confirmed zero without checking random rolls |

---

## 4. Integration Order

**File:** `src/main/java/com/utdmod/core/TensionServerTick.java`

Per server tick:
1. Player activity → substrate impulses (every tick)
2. Substrate integration (every 5 ticks): `chunkData.integrateAllSubstrateStates()`
   - For each loaded chunk: compute transport → compute FieldDerivative → apply Euler step → integrate modal step
3. Region refresh (every 20 ticks): `RegionManager.refresh()`
4. Global metric recompute (every tick): `TensionManager.recompute()`
5. Wraith spawn check (every tick): `tickWraithSpawns()`
6. Serpent spawn check (every tick): `tickSerpentSpawns()`
7. Interpretation + actuators (every 5 ticks, after substrate): `InterpretationService.interpretWorld()` → `FieldActuatorRegistry.actuateAll()`
8. Field summary diagnostics (every 20 ticks)
9. Client sync (every 20 ticks)
10. StormManager tick (every tick)

---

## 5. Conservation Properties

[SOURCE-VERIFIED] `SubstrateTransport.java:24-26`:

> "Pairwise edge flux alone is conservative; the A-sink and depth scaling below are explicit local modifiers and will break graph-sum conservation — by design."

Non-conservative terms:
1. **Capacity sink**: `net *= (1 - A/(1+A))` — removes flux proportional to activation (SubstrateTransport.java:78)
2. **Depth scaling**: `net *= (1 + v3DepthTransportGain × depthModulation)` — adds flux (SubstrateTransport.java:79)
3. **Clamping**: `v2ClampMax = 4.0` on activation prevents runaway
4. **Perturbation sources**: external impulses add energy
5. **Decay sinks**: A, M, D all have decay terms

The system is dissipative: it has sources (perturbations) and sinks (decay, capacity, clamping). It is not a conservative system.
