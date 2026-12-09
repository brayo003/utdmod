# S_REFERENCE_EQUATIONS.md

Equation reference reconstructed from source. Every equation cites the file and method
that defines it. No equation was invented; where a source lacks a derivation it is marked.

Constants are those of the current working tree (`ParameterSet.java`) and were verified
against the `effective_*` values echoed in the archived run configuration.

---

## 1. Structural resistance (S) — `FieldDerivative.computeUnified` (Java, lines 241–256)

```
organisation   = min( M/(1+M), D/(1+D) )

impulseExcess  = max(0, impulse − sImpulseThreshold)        # sImpulseThreshold = 0.060
impulseLoss    = sImpulseGain · impulseExcess²              # sImpulseGain = 12.0

burstExcess    = max(0, burstEwma − sBurstRateThreshold)    # sBurstRateThreshold = 0.04
rateLoss       = sBurstGain · burstExcess²                  # sBurstGain = 1.5

organizationBuild = sBuildGain · organisation
                    · stabilityFormationGate · coherenceGate · (1 − S)   # sBuildGain = 0.0015

recenter       = −(S − sNeutral) · sRecenterRate            # sNeutral = 0.5

dS             = organizationBuild + recenter − impulseLoss − rateLoss
S'             = clamp(S + dS, 0, 1)
```

- `impulse` = `ctx.discreteImpulse` = `max(0, externalInput)`.
- `P-SIM` (legacy) uses the same four-term structure **minus** the current gates (it
  hardcodes `stabilityGate = coherenceGate = 1.0`) and previously included an extra
  `−sDecayRate·1` term; the current Java dS has no `sDecayRate` term.

---

## 2. Stability qualification and ramp — `SubstrateState.applyUnifiedFieldStep` (lines 262–342)

```
dt        = 0.25                                  # INTEGRATION_DT_SECONDS

# burst EWMA is updated BEFORE the stability test (uses the post-update value)
α_burst   = min(1, dt / sBurstEwmaTauSeconds)     # = 0.05
burstEwma = burstEwma + (impulse − burstEwma)·α_burst

# memory qualification (uses pre-step A)
memTimer  = memTimer + dt   if prevA ≥ memoryFormationThreshold else 0
memoryGate = rampGate(memTimer, memoryQualificationSeconds, memoryFormationRampSeconds)

# stability qualification
stable ≡ (prevA ≥ 0.08) ∧ (prevA ≤ 1.0) ∧ (prevM ≥ 0.03) ∧ (prevD ≥ 0.05) ∧ (burstEwma < 0.04)
stabilityTimer = stabilityTimer + dt   if stable else 0
stabilityFormationGate = rampGate(stabilityTimer, 120.0, 180.0)

disorder       = computeFieldErosion(prevA, prevB, prevD, stencil, external, transport)
coherenceGate  = 1 / (1 + disorder)               # ∈ [0.5, 1]
```

### rampGate (`SubstrateState.rampGate`, lines 352–358)

```
rampGate(t, t_q, t_r) = 0                     if t < t_q
                      = min(1, (t − t_q)/t_r) otherwise
```

---

## 3. Coherence / disorder — `FieldDerivative.computeFieldErosion` (Java, lines 338–348)

```
disorder = clamp( 0.45·localDisorder + 0.35·fragmentation + 0.20·rapidFluctuation, 0, 1 )
coherenceGate = 1 / (1 + disorder)
```

For an isolated unit (no neighbours) every spatial term is zero ⇒ `disorder = 0`,
`coherenceGate = 1`. In the Python MARL env the same result is obtained via the
`if nbrs:` guard, which sets disorder = 0 when a chunk has no neighbours.

---

## 4. Activation (A) head — `FieldDerivative.computeUnified` (Java, lines 118–155)

```
effectiveExternal = external · (1 − sResistanceRho·S)          # sResistanceRho = 0.60
mS = M/(1+M);  dS_ = D/(1+D);  bS = B/(1+B)

susceptibility = 0.15 + 0.35·mS + 0.20·dS_ + 0.20·bS + aspectSusceptibilityGain·aspectGate
inputDrive     = effectiveExternal · susceptibility
transportDrive = transport + 0.35·diffusionA                    # 0 for isolated unit
responseGain   = 0.70 + 0.20·mS + 0.15·dS_
dissipation    = (0.015 + 0.025·mS + 0.020·dS_)·A + 0.04·A²

dA = responseGain·inputDrive + 0.75·transportDrive − dissipation
```

**S feedback:** S appears in dA only through `effectiveExternal`. Higher S ⇒ weaker
forcing of A (not of transport).

---

## 5. Memory (M) head — `FieldDerivative.computeMemoryFormation`

```
activationDrive = max(0, A − memoryFormationThreshold)             # threshold = 0.012 (Java)
depthMod        = 1 + memoryDepthRetentionGain·min(1, D/(1+D))
formation       = memoryFormationGain · (activationDrive/(1+activationDrive)) · depthMod
formation      *= (0.30 + 0.70·peakStrength) · memoryGate          # peakStrength = 0 for isolated unit
saturation      = (1 − M/memoryMaximum) · formation
forgetting      = −0.4·(memoryDecayRate·retention)·M·(2+3(1−min(1,A)))·(0.3+0.7(1−(M/Mmax)²))
dM              = saturation + forgetting
```

---

## 6. Depth (D) head — `FieldDerivative.computeUnified` (Java, ledger form)

```
organization = computeFieldOrganization(...)          # = 0.75 for an isolated unit
actGate = A/(1+A); memGate = M/(1+M)
dynamicDmax   = depthMaximum + depthCapacityFromMemory·memGate
growthFactor  = max(0, 1 − D/dynamicDmax)
baselinePers  = 0.2·actGate + 0.8·memGate
ledger = depthLedgerActivationGain·aExpSat
       + depthLedgerMemoryGain·memGate
       + depthLedgerFlowGain·flowSat
       + depthLedgerAspectGain·aspectSat
       + depthLedgerExtentGain·extent
       + depthLedgerOrganizationGain·organization·actGate
       + depthLedgerBaselineGain·(regTarget/(1+regTarget))·baselinePers
depthDecay = v3FieldDepthDecay·D + depthSelfDamping·D + depthErosionGain·erosion·(D/(0.25+D))
dD = ledger·growthFactor − depthDecay + depthDiffusion
```

> **Note (parity):** the Python MARL env does **not** use this ledger; it uses the legacy
> `depth_growth = organization·actGate·(v3FieldDepthGain+depthGrowthGain)·growthFactor`
> plus a `coupling_d` term. This is the largest Java/Python divergence (see parity report).

---

## 7. Baseline (B) head — `FieldDerivative.computeUnified`

```
localDrive   = baselineLocalDriveGain·(0.25·A/(1+A) + 0.45·M/(1+M) + 0.30·D/(1+D))
regionalPull = (regionalTarget − B)·baselineRegionalPullRate
decayB       = −v2BaselineRelaxation·B − baselineSelfDamping·B
dB = localDrive + regionalPull + decayB
```

(Python MARL uses `coupling_in − 0.03·B − baselineRelaxation·B + resting_recovery`; the
coefficients differ — parity report.)

---

## 8. Parameter table used by the harness (verbatim from `ParameterSet.java`)

```
dt=0.25  v2ClampMax=4.0  sResistanceRho=0.60  aspectSusceptibilityGain=0.05
memoryFormationGain=0.02  memoryMaximum=2.0  memoryFormationThreshold=0.012
memoryDepthRetentionGain=0.8  memoryDecayRate=0.0002
memoryQualificationSeconds=10.0  memoryFormationRampSeconds=5.0
depthMaximum=2.0  depthCapacityFromMemory=1.0  v3FieldDepthGain=0.005  depthGrowthGain=0.04
depthErosionGain=0.03  v3FieldDepthDecay=0.00002  depthSelfDamping=0.0001
v3FieldDepthDiffusionGain=0.0002  depthLedgerActivationGain=0.00020  depthLedgerMemoryGain=0.00005
depthLedgerFlowGain=0.00010  depthLedgerOrganizationGain=0.0020  depthLedgerBaselineGain=0.00005
depthLedgerAspectGain=0.00008  depthLedgerExtentGain=1.5e-4  activationExposureTauSeconds=30.0
flowExposureTauSeconds=20.0  baselineLocalDriveGain=0.02  baselineRegionalPullRate=0.002
baselineSelfDamping=0.01  v2BaselineRelaxation=0.0005
sNeutral=0.5  sBuildGain=0.0015  sImpulseGain=12.0  sImpulseThreshold=0.060
sBurstGain=1.5  sBurstRateThreshold=0.04  sBurstEwmaTauSeconds=5.0
sRecenterRate=1/(6*3600/0.25)  sStabilityQualificationSeconds=120.0  sStabilityRampSeconds=180.0
sStableActivationMin=0.08  sStableActivationMax=1.0  sStableMemoryMin=0.03  sStableDepthMin=0.05
```

### Python MARL env constants that differ (`utd_substrate_sim.Params`, `P-ENV`)
```
memoryFormationThreshold = 0.02   (Java = 0.012)
D head = legacy coupling_d form   (Java = depth ledger)
B head = coupling_in form         (Java = localDrive + regionalPull)
init_structural / S default = 0.0 (Java = 0.5)
```

---

## 9. Update ordering (must be preserved by any faithful harness)

```
1. impulse      = max(0, external)
2. burstEwma    ← EWMA(impulse)                      # updated first
3. actExp/flowExp ← EWMA
4. memTimer     ← from prevA
5. stable       ← prevA,prevM,prevD, burstEwma(new)
6. stabilityTimer ← from stable; stabilityFormationGate ← rampGate
7. disorder / coherenceGate
8. derivatives dA,dM,dD,dB,dS from pre-step state
9. integrate & clamp: A,M,D,B ∈ [0,4], S ∈ [0,1]
```

The harness `S_REFERENCE_TESTS.py` reproduces this order exactly for the Java model and
mirrors `utd_marl_env._integrate_chunk` for the Python model.

---

*End of S_REFERENCE_EQUATIONS.md*
