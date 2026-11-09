# Phase 3 — Equation Verification
## Run 2026-10-24T23-47-31

Source: `FieldDerivative.computeUnified()`, `SubstrateState.applyUnifiedFieldStep()`, `ParameterSet.java`

---

## State Variables

| Variable | Symbol | Bounds | Initial | Purpose |
|---|---|---|---|---|
| Activation | A | [0, 4.0] | 0.0 | Short-term excitation from player activity |
| Memory | M | [0, 4.0] | 0.0 | Persistent history; formation threshold A>0.02 |
| Field Depth | D | [0, 4.0] | 0.0 | Long-term structural consolidation |
| Baseline | B | [0, 4.0] | 0.0 | Slowly adapting equilibrium |
| Structural Resistance | S | [0, 1.0] | 0.0 | Attenuates external input when organized |

Integration: **Forward Euler**, one step every 5 server ticks (0.25 s nominal at 20 TPS).

---

## Activation Equation

```
effectiveExternal = external · (1 − ρ·S)          [ρ = 0.60]
susceptibility    = 0.15 + 0.35·M/(1+M) + 0.20·D/(1+D) + 0.20·B/(1+B)
inputDrive        = effectiveExternal · susceptibility
transportDrive    = transport + 0.35 · v3DepthTransportGain · ∇²A
responseGain      = 0.70 + 0.20·M/(1+M) + 0.15·D/(1+D)
dissipation       = (0.015 + 0.025·M/(1+M) + 0.020·D/(1+D)) · A  +  0.04·A²

dA = responseGain · inputDrive + 0.75 · transportDrive − dissipation
```

**Key finding:** `v2ActivationDecay = 0.45` (config) is **not referenced here**. The effective decay rate is the nonlinear dissipation expression above, which depends on M and D and ranges roughly from 0.015·A + 0.04·A² at rest to larger values when memory/depth are high.

---

## Memory Equation

```
formationDrive    = max(0, A − 0.02) / (1 + max(0, A − 0.02))
depthMod          = 1 + 0.8 · min(1, D/(1+D))
formation         = 0.02 · formationDrive · depthMod · (0.30 + 0.70·peakStrength)
saturation        = (1 − M/2.0) · formation                    [ceiling at memoryMaximum=2.0]
activityForgetting = 2 + 3 · (1 − clamp(A, 0, 1))
decayShape        = 0.3 + 0.7 · (1 − (M/2.0)²)
retention         = 1 / (1 + 0.8·D)
forgetting        = −0.4 · 0.0002 · retention · M · activityForgetting · decayShape
antiDiffusion     = −0.15 · 0.02 · A/(1+A) · ∇²M              [sharpening, activity-gated]
diffusion         = +0.25 · 0.002 · ∇²M                        [smoothing, always active]

dM = saturation + forgetting + antiDiffusion + diffusion
```

Memory formation requires A > 0.02. Formation rate is slow (gain=0.02). Decay is very slow (0.0002 × retention). Memory persists long after activation declines.

---

## Field Depth Equation

```
dynamicDmax = 2.0 + 1.0 · M/(1+M)                              [capacity grows with memory]
growthFactor = max(0, 1 − D/dynamicDmax)                       [asymptotic saturation]
organization = f(stencil, transport)                            [0–1, spatial coherence]
erosion      = g(stencil)                                       [0–1, disorder measure]
actGate      = A/(1+A)
memGate      = M/(1+M)

depthGrowth  = organization · actGate · (0.005 + 0.04) · growthFactor
couplingD    = 0.04·A/(1+A)·gF + 0.02·M/(1+M)·actGate·gF
               − 0.0001·D
               + 0.01·B/(1+B)·(0.2·actGate+0.8·memGate)·gF
depthDecay   = 0.00002·D + 0.03·erosion
depthDiff    = 0.0002·∇²D

dD = couplingD + depthGrowth − depthDecay + depthDiff
```

D grows when A is present and organization is high; decays very slowly (half-life ~5 min at rest).

---

## Baseline Equation

```
couplingIn  = 0.05·A/(1+A) + 0.02·M/(1+M) + 0.01·D/(1+D)
restOrgGate = min(1, (M/(1+M) + D/(1+D)) · 0.5)
restRecovery = 0.02 · (1−B) · restOrgGate
dB = couplingIn − 0.03·B − 0.0005·B + restRecovery
```

B tracks the sustained level of the other variables with saturating coupling.

---

## Independent Equation Fixtures

All 8 fixtures implemented in Python (independent of Java source) and run against the Python reimplementation. **8/8 PASS.**

| Fixture | Description | Result |
|---|---|---|
| F1: zero-input at rest | All variables 0, input 0 → all derivatives 0 | PASS |
| F2: single perturbation from rest | input=0.05 → dA>0, dM=0 (A<threshold) | PASS |
| F3: decay from A=0.3, no input | dA<0 (dissipation dominates) | PASS |
| F4: memory formation A=0.1>threshold | dM>0 | PASS |
| F5: memory blocked A=0.01<threshold | dM=0 | PASS |
| F6: saturation at A=3, M=1.5 | dA<<0 (strong dissipation) | PASS |
| F7: structural resistance (S=0.8 vs S=0) | dA_highS < dA_noS | PASS |
| F8: depth slows memory decay | |dM|_highD < |dM|_lowD | PASS |

See `03_equation_verification.json` for exact fixture values.

---

## Parameter Discrepancies

| Parameter | Config value | Operative value | Effect |
|---|---|---|---|
| `substrate_clamp_max` (UTDConfig) | 1.5 | **4.0** (ParameterSet default, tuning disabled) | States can reach 4.0, not 1.5. Depth reached 2.56 this run. |
| `v2ActivationDecay` | 0.45 | **UNUSED** in production equations | Config setting has no effect on dissipation |
| `substrate_memory_decay` | 2×10⁻⁴ | 2×10⁻⁴ (same) | Consistent |
| `substrate_field_depth_decay` | 1×10⁻⁴ | **2×10⁻⁵** (ParameterSet) | Config value ≠ ParameterSet default; tuning disabled so 2×10⁻⁵ applies |

**`substrate_field_depth_decay` mismatch confirmed:** configuration.json shows `substrate_field_depth_decay: 1.0E-4` but `ParameterSet.v3FieldDepthDecay = 0.00002` (5× slower). Since gameplay tuning is disabled, the slower value (0.00002) applies.

---

## Integration Method Assessment

Forward Euler is conditionally stable. For the activation equation the 0.04·A² nonlinear dissipation provides natural boundedness — at A=4 (clamp), the dissipation alone is 0.64 per step, far exceeding typical input drives (~0.01). The system is unlikely to exhibit numerical instability under normal operation. The depth of 2.56 observed in this run is below the clamp ceiling (4.0) and within the expected operating range.
