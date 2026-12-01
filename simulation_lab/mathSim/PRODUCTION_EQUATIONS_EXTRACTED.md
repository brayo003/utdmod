# UTD Production Equations — Extracted from Java Source

**Source commit**: `6a99775`  
**Extraction date**: 2026-11-30  
**Key files**: `FieldDerivative.java`, `SubstrateState.java`, `SubstrateTransport.java`, `ParameterSet.java`, `SpatialStencil.java`, `ChunkTensionManager.java`, `TensionServerTick.java`

---

## 1. State Variables (per chunk)

| Symbol | Java Field | Description |
|--------|------------|-------------|
| **A** | `activation` | Short-term excitation from player actions |
| **M** | `memory` | Persistent record of sustained activation above threshold |
| **D** | `fieldDepth` | Long-term structural consolidation |
| **B** | `baseline` | Slowly adapting equilibrium |
| **S** | `structuralResistance` | Resistance to new perturbation; grows when M & D elevated |
| **T** | `transport` | Incoming transport (not stored; computed each step) |

**Auxiliary (history) variables**:
- `memoryTimerSeconds` — continuous time above threshold for M formation
- `stabilityTimerSeconds` — continuous time in stable conditions for S growth
- `burstEwma` — EWMA of discrete impulse magnitude per step
- `activationExposure` — low-pass filtered A (for Depth ledger)
- `flowExposure` — low-pass filtered absolute transport throughput (for Depth ledger)

---

## 2. Integration Timestep

```java
INTEGRATION_DT_SECONDS = 0.25  // Every 5 server ticks at 20 TPS
```

**Production path**: `ProductionEpochScheduler` with divisor=1 commits every boundary tick (numerically equivalent to synchronous Euler).

---

## 3. Impulse Sources (from `ChunkTensionManager.java`)

| Source | Magnitude | Notes |
|--------|-----------|-------|
| **Mining** | `baseAmount × (1 + currentRate × 0.12)` | Rate multiplier: +12% per recent break |
| ancient_debris | 0.14 | |
| diamond_ore / deepslate_diamond | 0.11 | |
| emerald_ore / deepslate_emerald | 0.09 | |
| deepslate ore (generic) | 0.078 | |
| coal_ore / coal_block | 0.056 | |
| generic ore (iron, gold, copper, etc.) | 0.052 | |
| deepslate (non-ore) | 0.048 | |
| stone / granite / diorite / andesite | 0.042 | **reference** |
| other blocks (dirt, wood) | 0.008 | |
| **Forestry** | mature: 0.025, sapling: 0.015 | +0.42× to 4 cardinal neighbors |
| **Combat** | | |
| ender_dragon / wither | 0.20 | |
| iron_golem | 0.08 | |
| villager | 0.06 | |
| zombie / skeleton / creeper / spider / enderman / passive | 0.015 | |
| **Special** | | |
| portal_ignition | 0.050 | |
| enchanting_table | 0.010 | |
| bulk_build (30 blocks/5s) | 0.010 | |
| sleep | -0.020 | **negative** |
| **Movement** (per tick, bypasses ResearchPerturbationBridge) | | |
| walk | 0.0015 | |
| sprint | 0.0022 | |
| swim | 0.0020 | |
| elytra | 0.0035 | |
| Nether multiplier | ×1.25 | |
| deep_mining (Y<20) | 0.0015 / 200 ticks | |
| session_fatigue | 0.000015 / 1200 ticks | |

---

## 4. Spatial Operators (`SpatialStencil.java`)

**Von Neumann 4-neighbor stencil** from cardinal chunk neighbors:

```
activationGradient = max|nA - A|          (max absolute difference)
activationLaplacian = mean(nA) - A         (average neighbor minus center)
activationCurvature = -activationLaplacian
```

Same for M, D, B. Missing neighbors are skipped (not treated as zero).

---

## 5. Field Derivatives (`FieldDerivative.computeUnified`)

### 5.1 Structural Resistance Attenuation (applies to external input only)

```
effectiveExternal = external × (1 - sResistanceRho × S)
sResistanceRho = 0.60  (attenuation factor)
```

---

### 5.2 Activation (A)

```
memorySusceptibility  = M / (1 + M)
depthSusceptibility   = D / (1 + D)
baselineSusceptibility = B / (1 + B)
aspectGate            = aspectExposure / (1 + aspectExposure)

susceptibility = 0.15
             + 0.35 × memorySusceptibility
             + 0.20 × depthSusceptibility
             + 0.20 × baselineSusceptibility
             + aspectSusceptibilityGain × aspectGate
aspectSusceptibilityGain = 0.05

inputDrive    = effectiveExternal × susceptibility
transportDrive = transport + 0.35 × diffusionA
diffusionA    = v3DepthTransportGain × stencil.activationLaplacian
v3DepthTransportGain = 0.20

responseGain = 0.70 + 0.20 × memorySusceptibility + 0.15 × depthSusceptibility

dissipation = (0.015 + 0.025 × memorySusceptibility + 0.020 × depthSusceptibility) × A
            + 0.04 × A²

dA = responseGain × inputDrive + 0.75 × transportDrive - dissipation
```

---

### 5.3 Memory (M)

**Formation** (requires sustained above-threshold A):

```
activationDrive = max(0, A - memoryFormationThreshold)
memoryFormationThreshold = 0.02  // PRODUCTION VALUE (lowered from 0.05)

if activationDrive > 0:
    depthModulation = 1 + memoryDepthRetentionGain × min(1, D / (1 + D))
    memoryDepthRetentionGain = 0.8
    normalizedDrive = activationDrive / (1 + activationDrive)
    formation = memoryFormationGain × normalizedDrive × depthModulation
    memoryFormationGain = 0.02
else:
    formation = 0

saturation = (1 - M / memoryMaximum) × formation
memoryMaximum = 2.0
```

**Gating** (sustained exposure required):
- `memoryTimerSeconds` accumulates when `A ≥ memoryFormationThreshold`
- `memoryFormationGate = rampGate(memoryTimerSeconds, 10.0s, 5.0s)`
  - `qualifySeconds = 10.0` (game seconds continuous above threshold)
  - `rampSeconds = 5.0` (smooth ramp to full gain)

**Forgetting**:

```
activityForgettingFactor = 2.0 + 3.0 × (1 - clamp(A, 0, 1))
decayShapeFactor = 0.3 + 0.7 × (1 - (M / memoryMaximum)²)

memoryDecayRate = 0.0002  // PRODUCTION VALUE (5× slower than documented 0.001)
effectiveDecayRate = memoryDecayRate / (1 + memoryDepthRetentionGain × max(0, D))

forgetting = -0.4 × effectiveDecayRate × M × activityForgettingFactor × decayShapeFactor
```

**Spatial**:

```
antiDiffusion = -0.15 × memoryFormationGain × activityGateForSpatialM × stencil.memoryLaplacian
activityGateForSpatialM = A / (1 + A)

diffusionM = 0.25 × memoryDiffusionGain × stencil.memoryLaplacian
memoryDiffusionGain = 0.002
```

**Full dM**:

```
dM = saturation × memoryFormationGate + forgetting + antiDiffusion + diffusionM + gM
```

`gM` = endogenous ecological contribution (AWE-3, zero in production unless enabled)

---

### 5.4 Field Depth (D)

**Organization** (spatial coherence measure):

```
spatialCoherence      = 1 / (1 + |stencil.activationLaplacian|)
transportEfficiency   = transport / (1 + transport)
flowAlignment         = 1 / (1 + |stencil.activationGradient - max(0, transport)|)
neighborhoodAgreement = 1 / (1 + |stencil.activationGradient|)
structuralSmoothness  = 1 / (1 + |stencil.depthGradient|)

organization = 0.30×spatialCoherence + 0.25×transportEfficiency
             + 0.20×flowAlignment + 0.15×neighborhoodAgreement
             + 0.10×structuralSmoothness
clamped to [0, 1]
```

**Erosion** (disorder measure):

```
localDisorder      = min(1, |stencil.activationLaplacian| + |stencil.memoryLaplacian|)
fragmentation      = min(1, |stencil.activationGradient| + |stencil.memoryGradient|)
rapidFluctuation   = min(1, |stencil.activationCurvature| + |stencil.memoryCurvature|)

erosion = 0.45×localDisorder + 0.35×fragmentation + 0.20×rapidFluctuation
clamped to [0, 1]
```

**Ledger** (exposure-driven growth):

```
activityGate      = A / (1 + A)
memoryGate        = M / (1 + M)
dynamicDmax       = depthMaximum + depthCapacityFromMemory × memoryGate
depthMaximum = 2.0, depthCapacityFromMemory = 1.0
growthFactor      = max(0, 1 - D / dynamicDmax)

aExpSat    = activationExposure / (1 + activationExposure)
flowSat    = (flowExposure / (flowExposure + 0.002)) / (1 + flowExposure / (flowExposure + 0.002))
aspectSat  = aspectExposure / (1 + aspectExposure)
baselinePersistence = 0.2 × activityGate + 0.8 × memoryGate
regionalBaselineTerm = regionalBaselineTarget / (1 + regionalBaselineTarget)

ledger = depthLedgerActivationGain × aExpSat
       + depthLedgerMemoryGain × memoryGate
       + depthLedgerFlowGain × flowSat
       + depthLedgerAspectGain × aspectSat
       + depthLedgerOrganizationGain × organization × activityGate
       + depthLedgerBaselineGain × regionalBaselineTerm × baselinePersistence

// Parameter values (production):
depthLedgerActivationGain = 0.00020
depthLedgerMemoryGain     = 0.00005
depthLedgerFlowGain       = 0.00010
depthLedgerAspectGain     = 0.00008
depthLedgerOrganizationGain = 0.0020
depthLedgerBaselineGain   = 0.00005
```

**Decay**:

```
depthDecay = v3FieldDepthDecay × D + depthSelfDamping × D
           + depthErosionGain × erosion × (D / (0.25 + D))

v3FieldDepthDecay = 0.00002  // PRODUCTION (5× slower than 0.0001)
depthSelfDamping = 0.0001    // tuned: was hardcoded 0.008 (80× stronger)
depthErosionGain = 0.03
```

**Diffusion**:

```
depthDiffusion = v3FieldDepthDiffusionGain × stencil.depthLaplacian
v3FieldDepthDiffusionGain = 0.0002
```

**Full dD**:

```
dD = ledger × growthFactor - depthDecay + depthDiffusion + gD
```

`gD` = endogenous ecological contribution (AWE-3)

---

### 5.5 Baseline (B)

```
localDrive = baselineLocalDriveGain × (
    baselineLocalActivationWeight × activityGate
  + baselineLocalMemoryWeight × memoryGate
  + baselineLocalDepthWeight × (D / (1 + D))
)

baselineLocalDriveGain = 0.02
baselineLocalActivationWeight = 0.25
baselineLocalMemoryWeight = 0.45
baselineLocalDepthWeight = 0.30

regionalPull = (regionalBaselineTarget - B) × baselineRegionalPullRate
baselineRegionalPullRate = 0.002

decayB = -v2BaselineRelaxation × B - baselineSelfDamping × B
v2BaselineRelaxation = 0.0005
baselineSelfDamping = 0.01

dB = localDrive + regionalPull + decayB
```

---

### 5.6 Structural Resistance (S)

```
organisation = min( M/(1+M), D/(1+D) )

impulseExcess = max(0, impulse - sImpulseThreshold)
sImpulseThreshold = 0.060
impulseLoss = sImpulseGain × impulseExcess²
sImpulseGain = 12.0

burstExcess = max(0, burstEwma - sBurstRateThreshold)
sBurstRateThreshold = 0.04
rateLoss = sBurstGain × burstExcess²
sBurstGain = 1.5

organizationBuild = sBuildGain × organisation × stabilityFormationGate × coherenceGate × (1 - S)
sBuildGain = 0.0015

recenter = -(S - sNeutral) × sRecenterRate
sNeutral = 0.5
sRecenterRate = 1 / (6h / 0.25s) ≈ 1.16e-5  // ~6h game time to close gap

dS = organizationBuild + recenter - impulseLoss - rateLoss + gS
```

`gS` = optional ecological reinforcement (disabled by default)

**Stability gate**: requires continuous stable conditions:
- `A ∈ [0.08, 1.0]`, `M ≥ 0.03`, `D ≥ 0.05`, `burstEwma < 0.04`
- `stabilityTimerSeconds` accumulates when stable
- `stabilityFormationGate = rampGate(stabilityTimerSeconds, 120.0s, 180.0s)`

**Coherence gate**: `1 / (1 + disorder)` where `disorder = FieldDerivative.computeFieldErosion(...)`

**Burst EWMA**: `alpha = min(1, dt / sBurstEwmaTauSeconds)`, `sBurstEwmaTauSeconds = 5.0`

---

## 6. Transport (`SubstrateTransport.java`)

### 6.1 Pairwise Net Flux (conservative core)

For each neighbor within mutual radius:

```
neighborStim = nA/(1+nA) × (1 + v2MemoryInfluence × nM/(nM + v2MemoryEffectK))
localStim    = A/(1+A)   × (1 + v2MemoryInfluence × M/(M + v2MemoryEffectK))

v2MemoryInfluence = 2.0, v2MemoryEffectK = 0.1

weight = exp(-distance / v3DistanceDecay)  if v3DistanceDecay > 0
       = 1 / (1 + distance)                otherwise
v3DistanceDecay = 1.0

gradientBoost = 1 + v3DepthGradientGain × (max(0,nC-C) + max(0,C-nC)) × 0.5
v3DepthGradientGain = 0.12

stateModifier = computeTransportModifier(A,M,C,B, nA,nM,nC,nB)
stateModifierReverse = computeTransportModifier(nA,nM,nC,nB, A,M,C,B)
symStateModifier = (stateModifier + stateModifierReverse) / 2

conductance = (neighborStim × weight × gradientBoost × symStateModifier
             + localStim    × weight × gradientBoost × symStateModifier) / 2

flux = conductance × (nA - A)
```

**Transport modifier**:

```
localState = A + 0.35×M + 0.20×C + 0.15×B
neighborState = nA + 0.35×nM + 0.20×nC + 0.15×nB
stateCompatibility = 1 + 0.20 × tanh(neighborState - localState)
localEnergy = sigmoid(localState)
neighborEnergy = sigmoid(neighborState)
depthFeedback = min(1, C / (C + v3FieldDepthEffectK))
v3FieldDepthEffectK = 0.1

stateTerm = 0.20 + 0.20×localEnergy + 0.20×neighborEnergy
          + 0.10×stateCompatibility - 0.08×depthFeedback
clamped to [0.10, 1.20]
```

### 6.2 Incoming Transport (non-conservative local modifiers)

```
pairwise = computePairwiseNetFlux(...)
incoming = pairwise × v2TransportGain
         × (1 - A/(1+A))
         × (1 + v3DepthTransportGain × depthModulation)
v2TransportGain = 0.08
v3DepthTransportGain = 0.20
depthModulation = min(1, D / (D + v3FieldDepthEffectK))
```

### 6.3 Absolute Throughput (for Depth ledger)

```
absFlux = sum |flux| over neighbors
absFlux ×= v2TransportGain × (1 + v3DepthTransportGain × depthModulation)
```

### 6.4 Transport Radius

```
radius = 1 + floor(v3FieldDepthRadius × D / (D + v3FieldDepthEffectK))
v3FieldDepthRadius = 0.0  // PRODUCTION: effectively no spatial spread
```

---

## 7. Derived Metrics

### 7.1 Local Tension `T(x)` (`SubstrateObservationModel.computeLocalTension`)

```
T(x) = wA×A' + wM×M' + wD×D'  (normalized by active weights)
Weights (production):
  tensionActivationWeight = 0.40
  tensionMemoryWeight     = 0.25
  tensionDepthWeight      = 0.20
  tensionReadinessWeight  = 0.10
  tensionCapacityWeight   = 0.05
```

### 7.2 Readiness

```
readiness = exp(-max(0, M) / readinessMemoryScale)
readinessMemoryScale = 1.0  // PRODUCTION
```

### 7.3 Evidence (substrate history signal)

```
magnitude = max(0,A) + max(0,M) + max(0,D) + max(0,transport) + |B|
evidence = 1 - exp(-magnitude / EVIDENCE_REFERENCE)
EVIDENCE_REFERENCE = 0.05
```

---

## 8. Key Parameter Differences: Production vs. Documented

| Parameter | Documented/SimLab | Production (Java) | Note |
|-----------|-------------------|-------------------|------|
| `memoryFormationThreshold` | 0.05 | **0.02** | Lowered: 0.5 bps stone forms memory |
| `memoryDecayRate` | 0.001 | **0.0002** | 5× slower; half-life ~12 min at rest |
| `v3FieldDepthDecay` | 0.0001 | **0.00002** | 5× slower; half-life ~5 min at rest |
| `depthSelfDamping` | 0.008 | **0.0001** | 80× weaker (was hardcoded) |
| `v3FieldDepthRadius` | (varies) | **0.0** | No spatial spread in production |
| `memoryFormationGain` | 0.02 | 0.02 | Same |
| `memoryMaximum` | 2.0 | 2.0 | Same |
| `depthMaximum` | 2.0 | 2.0 | Same |
| `v2ClampMax` | 4.0 | 4.0 | Safety valve only |
| `sResistanceRho` | 0.60 | 0.60 | Same |
| `sNeutral` | 0.5 | 0.5 | Same |

---

## 9. Integration Order (Critical for Fidelity)

1. **Player activity** → substrate impulses (every tick)
2. **Substrate integration** (every 5 ticks = 0.25s):
   - Capture epoch boundary (freeze inputs)
   - Compute spatial stencils from frozen neighbor states
   - Compute all 5 derivatives **simultaneously** from pre-step snapshot
   - Euler step: `X_next = clamp(X + dX × dt)`
   - Update derived observables (readiness, radius, capacity)
3. **Interpretation & actuators** (on committed epoch)
4. **Region refresh** (every 20 ticks)
5. **Global metric recompute** (every tick)
6. **Client sync** (every 20 ticks)

---

## 10. Endogenous Coupling (AWE-3)

- `EndogenousSource` provides per-step additive increments to M, D, S
- Zero in production unless `substrateEcologicalStructuralResistanceEnabled = true`
- `gM = EndogenousCoupling.memorySource(M, memoryMaximum, endogenous)`
- `gD = EndogenousCoupling.depthSource(D, dynamicDmax, endogenous)`
- `gS = EndogenousCoupling.structuralResistanceSource(S, endogenous, gain)` (opt-in)

---

## 11. Validation Checklist for Simulator Fidelity

When porting to Python simulator, verify:

- [ ] **Impulse catalogue** matches `ChunkTensionManager.java` exactly
- [ ] **Integration timestep** = 0.25s (every 5 ticks)
- [ ] **Production parameter values** (threshold 0.02, decay 0.0002, etc.)
- [ ] **Spatial stencil**: 4-neighbor Von Neumann, missing neighbors skipped
- [ ] **Transport**: mutual radius gating, gradient boost, state modifier
- [ ] **Incoming transport** applies non-conservative modifiers (A-sink, depth scaling)
- [ ] **Absolute throughput** uses |flux| sum with gain but no A-sink
- [ ] **Memory formation gate**: 10s qualification + 5s ramp
- [ ] **S gate**: 120s qualification + 180s ramp, requires stable A/M/D/burst
- [ ] **Burst EWMA**: tau = 5.0s
- [ ] **Exposure filters**: activation tau=30s, flow tau=20s
- [ ] **Depth ledger** gains match production
- [ ] **S equation**: impulse² loss, burst² loss, organization build, recenter to 0.5
- [ ] **Simultaneous derivative computation** (double-buffer semantics)
- [ ] **Clamping**: A,M,D,B ≤ 4.0; S ∈ [0, 1]

---

## 12. Files Not Yet Examined (for completeness)

- `ChunkTensionData.java` — storage, epoch scheduler integration
- `ProductionEpochScheduler.java` — bounded slice execution
- `RegionalBaseline.java` — B_region computation
- `EndogenousCoupling.java` — ecological source terms
- `SubstrateObservationModel.java` — T(x) computation details
- `TensionManager.java` — global tension aggregation
- `FieldAttribution.java` — term-level attribution (diagnostics only)

---

*This extraction is the authoritative reference for simulation fidelity correction (Phase 2 of roadmap).*