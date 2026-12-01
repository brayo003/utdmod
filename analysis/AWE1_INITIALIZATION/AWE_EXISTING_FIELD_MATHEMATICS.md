# AWE-0 — Existing Field Mathematics (as implemented)

**Commit:** `6a997755b235f5bd84590bc8d583b8cd8560973e`
**Primary sources:** `FieldDerivative.java`, `SubstrateState.java`, `ChunkTensionData.java`,
`SpatialStencil.java`, `SubstrateTransport.java`, `RegionalBaseline.java`,
`FieldStepContext.java`, `ParameterSet.java`.
**Reference harness:** `simulation_lab/reference/java/com/utdmod/reference/ReferenceIntegrator.java`.

This document reproduces the **actual source equations**, including the gap between their names and
their numerical semantics. It is not a restatement of the design documentation.

---

## 1. The most important numerical fact

`FieldDerivative.computeUnified` returns a **per-integration-step increment**, not a per-second
rate. The state update in `SubstrateState.applyUnifiedFieldStep` is:

```
A_{n+1} = clamp(A_n + dA, 0, v2ClampMax)
M_{n+1} = clamp(M_n + dM, 0, v2ClampMax)
D_{n+1} = clamp(D_n + dD, 0, v2ClampMax)
B_{n+1} = clamp(B_n + dB, 0, v2ClampMax)
S_{n+1} = clamp(S_n + dS, 0, 1)
```

There is **no `× dt`** on the derivative terms. `ParameterSet.INTEGRATION_DT_SECONDS = 0.25` is used
only for:

- the burst EWMA update,
- the activation/flow exposure low-pass filters,
- the memory qualification timer,
- the stability qualification timer.

One integration step is 5 server ticks = 0.25 s of game time. Therefore the correct formal object is
a **map** `Φ` applied once per 0.25 s:

```
X_{n+1} = Φ(X_n),   Φ(X) = clamp(X + f(X), bounds)
```

Not `X(t+Δt) = X(t) + f(X)·Δt`.

This is why the prompt's warning against "derivative × elapsed time" applies directly: a dormant
integrator must apply `Φ` repeatedly on a 0.25 s substep grid, not scale a single increment.

---

## 2. State and context

### 2.1 Per-chunk state

| Symbol | Field | Range | Meaning |
|---|---|---|---|
| A | `activation` | [0, 4] clamped | Fast local excitation |
| M | `memory` | [0, 4] clamped, logistic ceiling 2.0 | Slow retained history |
| D | `fieldDepth` | [0, 4] clamped, capacity 2.0 + memory term | Slow structural/historical depth |
| B | `baseline` | [0, 4] clamped | Local adaptation target |
| S | `structuralResistance` | [0, 1] clamped, neutral 0.5 | Resistance to external input |

Auxiliary per-state history, persisted with the chunk:

- `memoryTimerSeconds` — continuous time with `A ≥ memoryFormationThreshold`.
- `stabilityTimerSeconds` — continuous time in the stable band.
- `burstEwma` — EWMA of the discrete impulse.
- `activationExposure`, `flowExposure` — low-pass histories used by the Depth ledger.
- `peakActivation`, `convergence`, `readiness`, `radius`, `capacity`, `externalInput`, `transport`.

### 2.2 `FieldStepContext`

Constructed each step from the auxiliary history:

| Field | Source |
|---|---|
| `memoryFormationGate` | `rampGate(memoryTimerSeconds, 10 s, 5 s)` |
| `stabilityFormationGate` | `rampGate(stabilityTimerSeconds, 120 s, 180 s)` |
| `burstEwma` | EWMA of impulse |
| `coherenceGate` | `1 / (1 + erosion)` |
| `discreteImpulse` | `max(0, externalInput)` |
| `activationExposure` | low-pass of A |
| `flowExposure` | low-pass of `absoluteThroughput` |
| `regionalBaselineTarget` | `max(0, regional target)` |
| `aspectExposure` | modal aspect exposure (0 when modal disabled) |

---

## 3. The five derivatives

Let:

```
M̂ = M/(1+M)      D̂ = D/(1+D)      B̂ = B/(1+B)
external_eff = external · (1 − sResistanceRho · S)
```

with `sResistanceRho = 0.60`.

### 3.1 Activation

```
aspectGate      = aspectExposure / (1 + aspectExposure)
susceptibility  = 0.15 + 0.35·M̂ + 0.20·D̂ + 0.20·B̂ + 0.05·aspectGate
inputDrive      = external_eff · susceptibility
diffusionA      = 0.20 · activationLaplacian
transportDrive  = transport + 0.35·diffusionA
responseGain    = 0.70 + 0.20·M̂ + 0.15·D̂
dissipation     = (0.015 + 0.025·M̂ + 0.020·D̂)·A + 0.04·A²

dA = responseGain·inputDrive + 0.75·transportDrive − dissipation
```

At `external = 0`, `transport = 0`, and a flat neighborhood (`activationLaplacian = 0`), `dA = −dissipation ≤ 0`.
There is no positive autonomous term.

### 3.2 Memory

```
activationPeakStrength = max(0, −activationLaplacian) / (0.1 + |activationLaplacian|)
formationRaw = memoryFormationGain · normalizedDrive · depthModulation   (0 if A ≤ threshold)
formation    = formationRaw · (0.30 + 0.70·activationPeakStrength) · memoryFormationGate
saturation   = (1 − M/memoryMaximum) · formation
forgetFactor = 2 + 3·(1 − min(1, max(0, A)))
decayShape   = 0.3 + 0.7·(1 − (M/memoryMaximum)²)
forgetting   = −0.4 · decayRate(D) · M · forgetFactor · decayShape
antiDiffusion= −0.15 · memoryFormationGain · (A/(1+A)) · memoryLaplacian
diffusionM   = 0.25 · memoryDiffusionGain · memoryLaplacian

dM = saturation + forgetting + antiDiffusion + diffusionM
```

where

```
memoryFormationThreshold = 0.02
memoryFormationGain      = 0.02
memoryMaximum            = 2.0
memoryDepthRetentionGain = 0.8
memoryDecayRate          = 0.0002
memoryDiffusionGain      = 0.002

normalizedDrive  = drive/(1+drive),  drive = max(0, A − threshold)
depthModulation  = 1 + 0.8·min(1, D/(1+D))
decayRate(D)     = 0.0002/(1 + 0.8·max(0,D))
```

At `A = M = 0`, `formation = 0` and `forgetting = 0`, so `dM = 0`. M cannot appear from nothing.

### 3.3 Field depth

```
organization = clamp(0.30·spatialCoherence
                   + 0.25·transportEfficiency
                   + 0.20·flowAlignment
                   + 0.15·neighborhoodAgreement
                   + 0.10·structuralSmoothness, 0, 1)

spatialCoherence       = 1/(1 + |activationLaplacian|)
transportEfficiency    = transport/(1 + transport)
flowAlignment          = 1/(1 + |activationGradient − max(0,transport)|)
neighborhoodAgreement  = 1/(1 + |activationGradient|)
structuralSmoothness   = 1/(1 + |depthGradient|)

erosion = clamp(0.45·localDisorder + 0.35·fragmentation + 0.20·rapidFluctuation, 0, 1)
localDisorder    = min(1, |activationLaplacian| + |memoryLaplacian|)
fragmentation    = min(1, |activationGradient|  + |memoryGradient|)
rapidFluctuation = min(1, |activationCurvature| + |memoryCurvature|)

activityGate = A/(1+A)
memoryGate   = M/(1+M)
dynamicDmax  = depthMaximum + depthCapacityFromMemory·memoryGate
growthFactor = max(0, 1 − D/dynamicDmax)
baselinePersistence = 0.2·activityGate + 0.8·memoryGate

aExpSat   = aExp/(1+aExp)
flowNorm  = fExp/(fExp + 0.002)
flowSat   = flowNorm/(1+flowNorm)
aspectSat = aspectExposure/(1+aspectExposure)

ledger = 0.00020·aExpSat
       + 0.00005·memoryGate
       + 0.00010·flowSat
       + 0.00008·aspectSat
       + 0.00200·organization·activityGate
       + 0.00005·(regionalTarget/(1+regionalTarget))·baselinePersistence

depthDecay    = 0.00002·D + 0.0001·D + 0.03·erosion·(D/(0.25+D))
depthDiffusion= 0.0002·depthLaplacian

dD = ledger·growthFactor − depthDecay + depthDiffusion
```

At `A = M = D = 0`, `ledger = 0` (all gates are zero), `growthFactor = 1`, `depthDecay = 0`, so
`dD = 0`. The `organization` term is 0.75 even in a flat field, but it is multiplied by
`activityGate = 0`, so it contributes nothing.

### 3.4 Baseline

```
localDrive  = 0.02·(0.25·A/(1+A) + 0.45·M/(1+M) + 0.30·D/(1+D))
regionalPull= (regionalTarget − B)·0.002
decayB      = −0.0005·B − 0.01·B

dB = localDrive + regionalPull + decayB
```

At `A = M = D = B = 0`, all three terms are zero, so `dB = 0`. The baseline has no resting
attractor at zero input.

### 3.5 Structural resistance

```
organisation     = min(M/(1+M), D/(1+D))
impulseExcess    = max(0, impulse − 0.060)
impulseLoss      = 12.0·impulseExcess²
burstExcess      = max(0, burstEwma − 0.04)
rateLoss         = 1.5·burstExcess²
organizationBuild= 0.0015·organisation·stabilityGate·coherenceGate·(1−S)
recenter         = −(S − 0.5)·(1/(6·3600/0.25))

dS = organizationBuild + recenter − impulseLoss − rateLoss
```

At `S = 0.5`, `recenter = 0`. At `M = D = 0`, `organizationBuild = 0`. With `impulse = 0`,
`impulseLoss = rateLoss = 0`, so `dS = 0`. Neutral S is a fixed point under zero input.

---

## 4. Per-step auxiliary updates and gates

Executed before the derivative is computed:

```
α_burst = min(1, 0.25 / sBurstEwmaTauSeconds)          = min(1, 0.25/5) = 0.05
burstEwma += (impulse − burstEwma)·α_burst

α_A = min(1, 0.25/activationExposureTauSeconds)        = 0.25/30
activationExposure += (prevA − activationExposure)·α_A

α_F = min(1, 0.25/flowExposureTauSeconds)              = 0.25/20
flowExposure += (absFlow − flowExposure)·α_F

if prevA ≥ memoryFormationThreshold (0.02): memoryTimerSeconds += 0.25
else:                                      memoryTimerSeconds = 0
memoryFormationGate = rampGate(memoryTimerSeconds, 10, 5)

stable = prevA ∈ [0.08, 1.0]
      && prevM ≥ 0.03
      && prevD ≥ 0.05
      && burstEwma < 0.04
if stable: stabilityTimerSeconds += 0.25
else:      stabilityTimerSeconds = 0
stabilityFormationGate = rampGate(stabilityTimerSeconds, 120, 180)

erosion      = computeFieldErosion(prevA, prevB, prevD, stencil, external, transport)
coherenceGate= 1/(1 + erosion)

rampGate(t, q, r) = 0                       if t < q
                  = min(1, (t−q)/max(1e−6,r)) otherwise
```

After the state update:

```
transport = max(0, incomingTransport)
externalInput = externalInput
peakActivation = max(peakActivation, A)
convergence = 1/(1 + |A_new − A_old| + M + D)
readiness = f(M, D, parameters)
radius    = 1 + floor(v3FieldDepthRadius · D/(D + v3FieldDepthEffectK))
capacity  = g(A)
```

---

## 5. Spatial operators

### 5.1 Stencil (`SpatialStencil.fromChunkNeighbors`)

Von Neumann 4-neighbour, missing neighbours skipped (never zero-filled):

```
activationGradient  = max over present neighbours |A_neighbor − A_center|
activationLaplacian = mean(A_neighbor) − A_center      (0 if no neighbours)
activationCurvature = −activationLaplacian
```

The same form is used for M, D and B. Note that `gradient` is **unsigned max-abs**, while
`laplacian` is a **signed mean difference**. AWE extensions must respect this asymmetry rather than
assuming a textbook gradient.

### 5.2 Transport (`SubstrateTransport`)

Moore neighbourhood with `maxSearchRadius = 1 + floor(v3FieldDepthRadius) = 1`, i.e. 8 neighbours:

```
neighborStim = (nA/(1+nA))·(1 + v2MemoryInfluence·nM/(nM+v2MemoryEffectK))
localStim    = (A/(1+A))·(1 + v2MemoryInfluence·M/(M+v2MemoryEffectK))
weight       = exp(−distance/v3DistanceDecay)            (v3DistanceDecay = 1.0)
depthBoost   = 1 + v3DepthGradientGain·(|nD−D|)·0.5
stateCompat  = 1 + 0.20·tanh(neighborState − localState)
stateTerm    = clamp(0.20 + 0.20·σ(localState) + 0.20·σ(neighborState)
                     + 0.10·stateCompat − 0.08·depthFeedback, 0.10, 1.20)
k_ij         = neighborStim·weight·depthBoost·symStateModifier
k_ji         = localStim·weight·depthBoost·symStateModifier
conductance  = (k_ij + k_ji)/2
rawFlux      = conductance·(nA − A)
```

Incoming transport applies explicit non-conservative local modifiers:

```
net = rawNetFlux · v2TransportGain                       (0.08)
net *= (1 − A/(1+A))                                     (destination capacity sink)
net *= (1 + v3DepthTransportGain·D/(D+v3FieldDepthEffectK))   (depth scaling)
```

The source comments state that this breaks graph-sum conservation by design. AWE must not treat the
transport stage as a conserved resource budget.

`absoluteThroughput` is the sum of `|flux|` over the same edges, used only by the Depth ledger and
flow exposure.

### 5.3 Regional baseline (`RegionalBaseline`)

```
persistentContribution(state) =
  0.40·M/(1+M) + 0.40·D/(1+D) + 0.20·max(0, 0.5−S)·2
```

With modal aspect enabled, the contribution is blended:

```
contribution = (1−0.15)·base + 0.15·aspectMean
```

`mooreNeighborhoodTarget` averages this over a Chebyshev radius of 1 (3×3 including center), skipping
missing neighbours. The center is always included. Activation is deliberately excluded, so a
transient A spike cannot drag the regional target.

---

## 6. Parameter values at the audit commit

| Parameter | Value | Role |
|---|---|---|
| `INTEGRATION_DT_SECONDS` | 0.25 | Timer/filter substep; one integration step = 5 ticks |
| `v2ClampMax` | 4.0 | Safety clamp for A, M, D, B |
| `sNeutral` | 0.5 | S resting value |
| `sResistanceRho` | 0.60 | Fraction of external input blocked at S = 1 |
| `memoryFormationThreshold` | 0.02 | A threshold for memory qualification |
| `memoryMaximum` | 2.0 | Logistic ceiling for M |
| `depthMaximum` | 2.0 | Base carrying capacity for D |
| `depthCapacityFromMemory` | 1.0 | Extra D capacity from M |
| `v3FieldDepthRadius` | 0.0 | Transport search radius increment (→ 1) |
| `v3DistanceDecay` | 1.0 | `exp(−d/1)` edge weighting |
| `v2TransportGain` | 0.08 | Global transport gain |
| `v3DepthTransportGain` | 0.20 | Depth scaling of incoming transport |
| `baselineLocalDriveGain` | 0.02 | B local drive |
| `baselineRegionalPullRate` | 0.002 | B pull toward regional target |
| `v2BaselineRelaxation` | 0.0005 | B decay |
| `baselineSelfDamping` | 0.01 | Additional B decay |
| `sBuildGain` | 0.0015 | S organisation build |
| `sRecenterRate` | `1.157e-5` per step | ≈6 h S recenter |
| `sStabilityQualificationSeconds` | 120 | S build qualification |
| `sImpulseGain` / `sImpulseThreshold` | 12.0 / 0.060 | S impulse damage |
| `sBurstGain` / `sBurstRateThreshold` | 1.5 / 0.04 | S burst damage |
| `depthLedgerActivationGain` | 0.00020 | Depth ledger A exposure |
| `depthLedgerMemoryGain` | 0.00005 | Depth ledger M |
| `depthLedgerFlowGain` | 0.00010 | Depth ledger flow |
| `depthLedgerOrganizationGain` | 0.0020 | Depth ledger organisation |
| `depthLedgerBaselineGain` | 0.00005 | Depth ledger regional B |
| `v3FieldDepthDecay` | 0.00002 | Slow D decay |
| `depthSelfDamping` | 0.0001 | Additional D damping |
| `depthErosionGain` | 0.03 | Disorder-driven D erosion |
| `v3FieldDepthDiffusionGain` | 0.0002 | D diffusion |

Full runtime values are emitted by the reference runs in
`analysis/AWE_ZERO_INPUT/runs/*/parameters.txt`.

---

## 7. Numerical reproduction of zero-input behaviour

Harness: production `SubstrateState` / `FieldDerivative` / `SpatialStencil` /
`SubstrateTransport` / `RegionalBaseline` driven by `ReferenceIntegrator`. No Minecraft runtime.
Grid 5×5, all chunks loaded and materialized, 2000 ticks, integration every 5 ticks
(400 integration steps = 100 s), modal disabled, **no scheduled input**.

Configs: `analysis/AWE_ZERO_INPUT/configs/`.
Trajectories and `run_info.properties`: `analysis/AWE_ZERO_INPUT/runs/`.

### 7.1 Z1 — stationary zero state

Initial: `A=M=D=B=0`, `S=0.5`.

| Step | sim time | A | M | D | B | S | dA | dM | dD | dB | dS |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 0.00 | 0 | 0 | 0 | 0 | 0.5 | — | — | — | — | — |
| 1 | 0.25 | 0 | 0 | 0 | 0 | 0.5 | 0 | 0 | 0 | 0 | 0 |
| 100 | 25.0 | 0 | 0 | 0 | 0 | 0.5 | 0 | 0 | 0 | 0 | 0 |
| 400 | 100.0 | 0 | 0 | 0 | 0 | 0.5 | 0 | 0 | 0 | 0 | 0 |

Across all 25 chunks and all 400 steps: `A∈[0,0]`, `M∈[0,0]`, `D∈[0,0]`, `B∈[0,0]`,
`S∈[0.5,0.5]`. Global tension `0.000000000000`. Trajectory SHA-256:
`31aa07bb8ce118ef6f71158771405fee7f16299c94a7af568d433ee6375d1ef3`.

**Verdict: PASS (stationary fixed point reproduced exactly).**

### 7.2 Z2 — uniform relaxation (no input)

Initial: `A=0.5, M=0.5, D=0.2, B=0.1, S=0.5`.

Analytic first-step check, using the equations above with a flat stencil, `external = transport = 0`,
`memoryFormationGate = 0`, `regionalTarget = 0.85 × 0.2 = 0.17` (aspect blend with modal disabled):

| Quantity | Analytic | Trajectory |
|---|---|---|
| `dA` | `−0.02333333333333333` | `−0.02333333333333333` |
| `dM` | `−1.154094827586207e-4` | `−1.154094827586207e-4` |
| `dD` | `4.51353777926392e-4` | `4.51353777926392e-4` |
| `dB` | `4.75666…e-3` | `0.004756666666666667` |
| `dS` | `0.0` | `0.0` |

Long-run behaviour (center chunk, representative of all 25):

| Step | A | M | D | B | S | local tension |
|---|---|---|---|---|---|---|
| 0 | 0.500 | 0.500 | 0.200 | 0.100 | 0.5 | 0.2941 |
| 1 | 0.4767 | 0.49988 | 0.20045 | 0.10476 | 0.5 | 0.2892 |
| 50 | 0.0818 | 0.49389 | 0.21193 | 0.24621 | 0.5 | 0.1740 |
| 100 | 0.01925 | 0.49124 | 0.21488 | 0.30186 | 0.5 | 0.1474 |
| 200 | 0.001252 | 0.47548 | 0.21560 | 0.33528 | 0.5 | 0.1371 |
| 400 | 5.906e-6 | 0.44523 | 0.21421 | 0.33639 | 0.5 | 0.1321 |

Every variable decays or relaxes monotonically toward a low-activity state. `S` never leaves neutral
because the stability gate requires 120 s of continuous A ≥ 0.08, which this trajectory never
supplies. Global tension at the end: `0.132121724084` — residual memory, not renewed activity.

**Verdict: PASS (perturbation decays; no self-excitation).**

### 7.3 Z3 — spatial perturbation (no input)

Initial: all cells zero, centre cell `A=0.8, M=0.8, D=0.4, B=0.2, S=0.5`.

| Step | centre A | centre M | centre D | centre B | global tension |
|---|---|---|---|---|---|
| 0 | 0.800 | 0.800 | 0.400 | 0.200 | — |
| 1 | 0.69194 | 0.80055 | 0.38176 | 0.20549 | — |
| 10 | 0.24514 | 0.80194 | 0.23428 | 0.24319 | — |
| 50 | 0.02455 | 0.78322 | 0.01052 | 0.29740 | — |
| 100 | 0.005811 | 0.75197 | 0.000782 | 0.30841 | — |
| 400 | 4.020e-5 | 0.58247 | 3.038e-4 | 0.27947 | 0.005989 |

The bump spreads and dissipates. Neighbouring cells receive a small transient but never ignite.
No travelling wave, no stable pattern, no sustained hotspot. Trajectory SHA-256:
`4c07081c29abdab4d56a2f2bfcf7f6106ac8405ddbc14f89f1da17cdfa394a57`.

**Verdict: PASS (spatial perturbation is dissipative).**

### 7.4 What these three experiments prove

1. The zero state is an exact fixed point of the implemented map.
2. A nonzero state relaxes; it cannot sustain itself.
3. A spatial gradient diffuses; it cannot organize into a persistent structure.
4. Therefore the current field has **memory and hysteresis but no autonomous dynamics**. This is the
   precise gap AWE must fill — consistent with the conceptual argument in `demo/slim/blog`.

The existing JUnit test `ZeroInputBaselineTest` independently asserts the same fixed-point property
at the equation level (see `analysis/AWE_BASELINE_TEST_RESULTS.md`).

---

## 8. Where an endogenous term must enter

The only correct insertion point is inside `FieldDerivative.computeUnified`, because:

- it is the sole producer of `dA, dM, dD, dB, dS`;
- `SubstrateState.applyUnifiedFieldStep` applies those increments and nothing else;
- `ChunkTensionData.integrateAllSubstrateStates` is the only production caller and already
  constructs the per-step context;
- `ReferenceIntegrator` delegates to the same production path, so any term added there is
  automatically testable headlessly.

AWE-3 must therefore add a distinguishable endogenous term, conceptually:

```
dA = [existing activation terms] + G_A(E)
dM = [existing memory terms]     + G_M(E)
dD = [existing depth terms]      + G_D(E)
dB = [existing baseline terms]   + G_B(E)
dS = [existing resistance terms] + G_S(E)
```

Two constraints follow from the code:

1. **Attribution.** Because `external` is already scaled by `(1 − ρS)`, an endogenous term added to
   `external` would be indistinguishable from player forcing. AWE must pass endogenous forcing as a
   separate argument (or a separate `FieldStepContext` field) and expose the split in telemetry.
2. **Bounds.** Every term must be bounded and must not break the existing clamps or the zero-input
   fixed point when `E` is at its resting value. A resting `E` must yield `G = 0` exactly, so the
   Z1 regression continues to pass bit-for-bit.

---

## 9. Dormant evolution consequence

Because one step is `Φ` at 0.25 s, dormant evolution over `ΔT` game seconds requires:

```
n = floor(ΔT / 0.25)
X ← Φ(X) applied n times, with the same gates/timers advanced by 0.25 s each step
```

A single Euler application scaled by `ΔT` is mathematically wrong here: the map is nonlinear and
includes saturating gates and clamps. AWE-6 must use bounded substeps and cap `n` per activation so
an abandoned region cannot trigger an unbounded catch-up. This is also a performance requirement,
not only an accuracy one.

---

## 10. Verdicts

| Item | Verdict |
|---|---|
| Exact implemented equations documented | **PASS** |
| Zero-input fixed point reproduced numerically | **PASS** |
| Relaxation from nonzero state reproduced | **PASS** |
| Spatial dissipation reproduced | **PASS** |
| Analytic first-step parity (Z2) | **PASS** (agreement to printed precision) |
| Autonomous endogenous source present | **NOT IMPLEMENTED** |
| Source attribution present | **NOT IMPLEMENTED** |
| Dormant environmental integrator present | **NOT IMPLEMENTED** |
| Live Minecraft field behaviour observed | **NOT EXERCISED** |
