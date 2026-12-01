# A_MATHEMATICAL_SPECIFICATION.md
# Authoritative UTD Mathematical Specifications
# Frozen Python V0_PRODUCTION reference + Java production cross-reference
# Audit: simulation_lab/mathSim/JAVA_PYTHON_FIDELITY_AUDIT

## 1. STATE VARIABLES AND THEIR DEFINITIONS

### A — Activation
- **Symbol**: A
- **Python field**: ChunkState.A
- **Java field**: activation
- **Description**: Short-term excitation from player actions. Spikes on input, decays within seconds. Amplified by M and D when non-zero.
- **Units**: Dimensionless, bounded [0, 4.0]
- **Authoritative source**: PRODUCTION_EQUATIONS_EXTRACTED.md §5.2

### M — Memory
- **Symbol**: M
- **Python field**: ChunkState.M
- **Java field**: memory
- **Description**: Persistent record of SUSTAINED activation above threshold. Only forms when A > theta_M. Decays slowly; rate suppressed by D (retention). Represents medium-term history (minutes-hours).
- **Units**: Dimensionless, bounded [0, 2.0]
- **Authoritative source**: PRODUCTION_EQUATIONS_EXTRACTED.md §5.3

### D — Depth
- **Symbol**: D
- **Python field**: ChunkState.D
- **Java field**: fieldDepth
- **Description**: Long-term structural consolidation. Only grows when A is meaningfully active. Very slow to form, very slow to decay. Represents long-term history (hours-days of play).
- **Units**: Dimensionless, bounded [0, 4.0]
- **Authoritative source**: PRODUCTION_EQUATIONS_EXTRACTED.md §5.4

### B — Baseline
- **Symbol**: B
- **Python field**: ChunkState.B
- **Java field**: baseline
- **Description**: Slowly adapting equilibrium that D, M, A are drawn toward. Rises with activity, decays at rest.
- **Units**: Dimensionless, bounded [0, 4.0]
- **Authoritative source**: PRODUCTION_EQUATIONS_EXTRACTED.md §5.5

### S — Structural Resistance
- **Symbol**: S
- **Python field**: ChunkState.S
- **Java field**: structuralResistance
- **Description**: Resistance to new perturbation. Grows when both M and D are elevated (organised region). Attenuates external input. Represents a region that has consolidated against disturbance.
- **Units**: Dimensionless, bounded [0, 1]
- **Authoritative source**: PRODUCTION_EQUATIONS_EXTRACTED.md §5.6

## 2. PARAMETER TABLE (Frozen V0_PRODUCTION Values)

| Parameter | Value | Description | Source |
|-----------|-------|-------------|--------|
| memoryFormationThreshold | 0.02 | PRODUCTION VALUE (lowered from 0.05: 0.5 bps stone forms memory) | §5.3 |
| memoryFormationGain | 0.02 | Formation scale | §5.3 |
| memoryMaximum | 2.0 | Maximum memory value | §5.3 |
| memoryDecayRate | 0.0002 | PRODUCTION VALUE (5x slower than documented 0.001) | §5.3 |
| memoryDepthRetentionGain | 0.8 | D modulates memory decay rate | §5.3 |
| memoryDiffusionGain | 0.002 | Memory spatial diffusion gain | §5.3 |
| depthMaximum | 2.0 | Maximum depth value | §5.4 |
| depthCapacityFromMemory | 1.0 | Additional D capacity from M | §5.4 |
| depthGrowthGain | 0.04 | D growth gain coefficient | §5.4 |
| depthErosionGain | 0.03 | Erosion gain coefficient | §5.4 |
| depthDecay | 0.00002 | PRODUCTION VALUE (5x slower than documented 0.001) | §5.4 |
| depthSelfDamping | 0.0001 | PRODUCTION VALUE (80x weaker than hardcoded 0.008) | §5.4 |
| sResistanceRho | 0.60 | Attenuation factor on external input | §5.6 |
| sGrowthTimescale | 2000.0 | Deprecated: ticks to grow S from 0→1 when organised | §5.6 |
| sDamageTimescale | 50.0 | Deprecated: ticks to damage S per unit excess input | §5.6 |
| sDamageThreshold | 0.05 | Deprecated: external input below this does no damage | §5.6 |
| sDecayRate | 0.00005 | Passive S decay per tick | §5.6 |
| sBuildGain | 0.0015 | S organization build gain | §5.6 |
| sImpulseThreshold | 0.060 | Impulse damage threshold | §5.6 |
| sImpulseGain | 12.0 | Impulse damage gain: loss ∝ max(0, impulse − threshold)² | §5.6 |
| sBurstGain | 1.5 | Burst-rate EWMA damage gain (per step) | §5.6 |
| sBurstRateThreshold | 0.04 | EWMA threshold for burst damage | §5.6 |
| sRecenterRate | 1.0 / (6.0 × 3600.0 / 0.25) ≈ 1.16e-5 | ~6h game time to close gap | §5.6 |
| sNeutral | 0.5 | Neutral structural resistance (field contract) | §5.6 |
| baselineRelaxation | 0.0005 | B relaxation rate | §5.5 |
| baselineResting | 0.02 | B resting recovery gate parameter | §5.5 |
| transportGain | 0.08 | Transport gain coefficient | Transport |
| v3DistanceDecay | 1.0 | Exponential distance decay parameter | Transport |
| v3DepthGradientGain | 0.12 | Depth gradient boost | Transport |
| v3DepthTransportGain | 0.20 | Depth scaling on incoming transport | Transport |
| v3FieldDepthEffectK | 0.1 | Depth modulation constant | Transport |
| v3FieldDepthRadius | 0.0 | PRODUCTION: effectively no spatial spread | Transport |
| clampMax | 4.0 | Maximum clamping value for A,M,D,B | All |
| aspectSusceptibilityGain | 0.05 | Aspect susceptibility gain | Susceptibility |

## 2. MEMORY FORMATION SPECIFICATION

### 2.1 Formation Condition
- **Threshold**: A > memoryFormationThreshold (strictly greater, not ≥)
- **Value**: memoryFormationThreshold = 0.02
- **Provenance**: Lowered from documented 0.05; 0.5 bps stone now forms memory
- **Authoritative source**: PRODUCTION_EQUATIONS_EXTRACTED.md §5.3, line 136

### 2.2 Double-Buffer Semantics
- **Mechanism**: All five derivatives (dA, dM, dD, dB, dS) computed simultaneously from pre-step snapshot
- **Threshold evaluation**: Uses pre-step A value, not post-step A after epoch impulses
- **Provenance**: §8 Integration Order; critical for memory formation accessibility
- **Impact**: After 5 harvests, cumulative A = 0.021409 post-step, but pre-step A before 5th harvest = 0.01725 < 0.02, blocking M formation

### 2.3 Qualification and Ramp
- **Qualification**: memoryTimerSeconds accumulates when A ≥ memoryFormationThreshold
- **Qualification duration**: 10.0 game seconds continuous above threshold
- **Ramp duration**: 5.0 seconds to full gain
- **Ramp function**: rampGate(memoryTimerSeconds, 10.0s, 5.0s)
- **Provenance**: §5.3 "Gating" section
- **Authoritative source**: PRODUCTION_EQUATIONS_EXTRACTED.md §5.3

### 2.3 Forgetting (Decay)
- **Activity forgetting factor**: activityFF = 2.0 + 3.0 × (1 − clamp(A, 0, 1))
- **Decay shape factor**: decayShape = 0.3 + 0.7 × (1 − (M / memoryMaximum)²)
- **Memory decay rate**: memoryDecayRate / (1 + memoryDepthRetentionGain × max(0, D))
- **Effective decay rate**: Base rate modified by D (higher D → slower decay)
- **Forgetting term**: −0.4 × effectiveDecayRate × M × activityFF × decayShape
- **Provenance**: §5.3 "Forgetting" section
- **Authoritative source**: PRODUCTION_EQUATIONS_EXTRACTED.md §5.3

## 3. DYNAMIC EQUATIONS

### 3.1 A Dynamics (Activation)
```
dA = responseGain × inputDrive − dissipation

inputDrive = effectiveExternal × susceptibility

effectiveExternal = external × (1 − sResistanceRho × S)
sResistanceRho = 0.60

susceptibility = 0.15 + 0.35 × (M/(1+M)) + 0.20 × (D/(1+D)) + 0.20 × (B/(1+B)) + 0.05 × (aspectExposure/(1+aspectExposure))

responseGain = 0.70 + 0.20 × (M/(1+M)) + 0.15 × (D/(1+D))

dissipation = (0.015 + 0.025 × (M/(1+M)) + 0.020 × (D/(1+D))) × A + 0.04 × A²
```

- **Provenance**: §5.2 FieldDerivative.computeUnified
- **Authoritative source**: PRODUCTION_EQUATIONS_EXTRACTED.md §5.2

### 3.2 M Dynamics (Memory)
```
# Formation (only when A exceeds threshold)
activationDrive = max(0.0, A − p.memoryFormationThreshold)
if activationDrive > 0.0:
    depthMod = 1.0 + p.memoryDepthRetentionGain × min(1.0, D/(1+D))
    normDrive = activationDrive / (1.0 + activationDrive)
    formation = p.memoryFormationGain × normDrive × depthMod
    saturation = (1.0 − M / max(1e−9, p.memoryMaximum)) × formation
else:
    saturation = 0.0

# Decay
activityFF = 2.0 + 3.0 × (1.0 − min(1.0, max(0.0, A)))
decayShape = 0.3 + 0.7 × (1.0 − (M / max(1e−9, p.memoryMaximum))²)
forgetting = −0.4 × memory_decay_rate(D, p) × M × activityFF × decayShape

dM = saturation + forgetting
```

- **Provenance**: §5.3 FieldDerivative.computeUnified
- **Authoritative source**: PRODUCTION_EQUATIONS_EXTRACTED.md §5.3

### 3.3 D Dynamics (Depth)
```
# Activity gate
actGate = A / (1.0 + A)

# Memory gate
memGate = M / (1.0 + M)

# Dynamic maximum
dynDmax = p.depthMaximum + p.depthCapacityFromMemory × memGate
growthF = max(0.0, 1.0 − D / max(1e−9, dynDmax))

# Organisation (single-cell, no spatial stencil)
organisation = 0.75  # No neighbours: spatial coherence = 1, transport = 0

# Depth growth
depthGrowth = organisation × actGate × (p.v3FieldDepthGain + p.depthGrowthGain) × growthF

# Depth coupling terms
basePersistence = 0.2 × actGate + 0.8 × memGate
couplingD = (0.04 × actGate × growthF + 0.02 × memGate × actGate × growthF
            − p.depthSelfDamping × D + 0.01 × (B/(1+B)) × basePersistence × growthF)

# Depth decay
depthDecay = p.depthDecay × D

dD = couplingD + depthGrowth − depthDecay
```

- **Provenance**: §5.4 FieldDerivative.computeUnified
- **Authoritative source**: PRODUCTION_EQUATIONS_EXTRACTED.md §5.4

### 3.4 B Dynamics (Baseline)
```
# Coupling terms
couplingIn = 0.05 × (A/(1.0+A)) + 0.02 × (M/(1.0+M)) + 0.01 × (D/(1.0+D))

# Decay terms
decayB = −p.baselineRelaxation × B

# Resting recovery (V0_PRODUCTION only)
if p.variant == "V0_PRODUCTION":
    restingOrgGate = min(1.0, (mSusc + dSusc) × 0.5)
    restingRecovery = p.baselineResting × (1.0 − B) × restingOrgGate
else:
    restingRecovery = 0.0

dB = couplingIn − 0.03 × B + decayB + restingRecovery
```

- **Provenance**: §5.5 FieldDerivative.computeUnified
- **Authoritative source**: PRODUCTION_EQUATIONS_EXTRACTED.md §5.5

### 3.4 S Dynamics (Structural Resistance)
```
# Organisation
organisation = min(M/(1+M), D/(1+D))  # Requires both M and D to be elevated

# Impulse damage
impulseExcess = max(0.0, external − p.sImpulseThreshold)  # threshold = 0.060
impulseLoss = p.sImpulseGain × impulseExcess²  # gain = 12.0

# Burst EWMA damage
burstExcess = max(0.0, external − p.sBurstRateThreshold)  # threshold = 0.04
rateLoss = p.sBurstGain × burstExcess²  # gain = 1.5

# Organisation build (requires stability and coherence gates)
organisationBuild = p.sBuildGain × organisation × stabilityGate × coherenceGate × (1.0 − S)

# Stability gate (Python single-cell: hardcoded 1.0;
#  Java: A ∈ [0.08, 1.0] ∧ M ≥ 0.03 ∧ D ≥ 0.05 ∧ burstEwma < 0.04,
#        120s qualification + 180s ramp)
stabilityGate = 1.0  # Python; Java: rampGate(stabilityTimerSeconds, 120s, 180s)

# Coherence gate (Python single-cell: hardcoded 1.0;
#  Java: 1/(1+disorder) from spatial erosion)
coherenceGate = 1.0  # Python; Java: 1/(1+disorder)

# Recenter toward sNeutral (0.5): gap closes per step
recenter = −(S − sNeutral) × sRecenterRate
sNeutral = 0.5, sRecenterRate ≈ 1.16e-5 per tick (~6h to close 0.5 gap)

# Passive decay
sDecay = p.sDecayRate × S  # 0.00005

dS = organizationBuild + recenter − impulseLoss − rateLoss − sDecay
```

- **Provenance**: §5.6 FieldDerivative.computeUnified
- **Authoritative source**: PRODUCTION_EQUATIONS_EXTRACTED.md §5.6

## 4. SPATIAL TRANSPORT SPECIFICATION

### 4.1 Transport Topology
- **Neighbour definition**: von Neumann 4-neighbour stencil (N, S, E, W)
- **Production radius**: 1 (v3FieldDepthRadius = 0.0 → effective mutual radius = 1)
- **Java search**: Square loop dx,dz ∈ [−R..R] with hypot distance; mutual radius filter
- **At production**: Python explicit VN ≡ Java R=0 disk of radius 1 → hypot≤1 excludes diagonals → von Neumann

### 4.2 Flux Formulation
- **Neighbour stimulus**: nA/(1+nA) × (1 + v2MemoryInfluence × nM/(nM + v2MemoryEffectK))
v2MemoryInfluence = 2.0, v2MemoryEffectK = 0.1
- **Local stimulus**: A/(1+A) × (1 + v2MemoryInfluence × M/(M + v2MemoryEffectK))
- **Weight**: exp(−distance / v3DistanceDecay) with v3DistanceDecay = 1.0
- **Gradient boost**: 1 + v3DepthGradientGain × (max(0,nC−C) + max(0,C−nC)) × 0.5
v3DepthGradientGain = 0.12
- **State modifier**: computeTransportModifier(A,M,C,B, nA,nM,nC,nB)
- **Conductance**: (neighbourStim × weight × gradientBoost × symStateModifier + localStim × weight × gradientBoost × symStateModifier) / 2
- **SymStateModifier**: (stateModifier + stateModifierReverse) / 2
- **Flux**: conductance × (nA − A)
- **Authoritative source**: PRODUCTION_EQUATIONS_EXTRACTED.md §6

### 4.3 Incoming Transport (Non-conservative Local Modifiers)
- **Pairwise net flux**: computed per neighbour
- **Incoming**: pairwise × v2TransportGain × (1 − A/(1+A)) × (1 + v3DepthTransportGain × depthModulation)
v2TransportGain = 0.08, v3DepthTransportGain = 0.20
depthModulation = min(1, D/(D + v3FieldDepthEffectK)), v3FieldDepthEffectK = 0.1
- **Absolute throughput**: Σ|flux| × v2TransportGain × (1 + v3DepthTransportGain × depthModulation)
- **Authoritative source**: PRODUCTION_EQUATIONS_EXTRACTED.md §6

## 5. REWARD AND ACTION MECHANISMS

### 5.1 Action: HARVEST
- **External input**: external_input += IMPULSE = 0.042 per HARVEST action
- **Resource yield**: min(harvest_yield, chunk.resource) removed
- **Provenance**: utd_marl_env.py §507-514
- **Authoritative source**: utd_marl_env.py

### 5.2 Resource Regeneration
- **Inhibition**: 1 / (1 + A + D) — higher A and D slow refill
- **Rate**: resource_regen_rate × inhibition, resource_regen_rate = 0.02
- **Cap**: min(initial_resource, chunk.resource + regen)
- **Provenance**: utd_marl_env.py §746-755
- **Authoritative source**: utd_marl_env.py

### 5.2 Degradation
- **Degradation penalty**: −0.5 × max(0, ΔD) where ΔD = D_after − D_before
- **Provenance**: utd_marl_env.py §563-570
- **Authoritative source**: utd_marl_env.py

### 5.3 Recovery Bonus
- **Condition**: A < 0.01 ∧ M > 0.1
- **Bonus**: 0.3 × M
- **Provenance**: utd_marl_env.py §582-584
- **Authoritative source**: utd_marl_env.py

### 5.4 Reward Composition
```
R = resource_reward + degradation_penalty + survival_bonus + recovery_bonus
resource_reward = 1.0 × harvest_yield  # Fixed, not actual yield
degradation_penalty = −0.5 × max(0, ΔD)
survival_bonus = 0.01 per step
recovery_bonus = 0.3 × M (if A < 0.01 ∧ M > 0.1)
```
- **Provenance**: utd_marl_env.py §587-592
- **Authoritative source**: utd_marl_env.py

## 6. THRESHOLDS AND GATES

### 6.1 Memory Formation Threshold
- **Condition**: A > 0.02 (strictly greater)
- **Double-buffer**: Check uses pre-step A value
- **Qualification**: 10s continuous above threshold
- **Ramp**: 5.0s to full gain
- **Provenance**: §5.3, §8

### 6.2 S Stability Gate (Java)
- **Condition**: A ∈ [0.08, 1.0] ∧ M ≥ 0.03 ∧ D ≥ 0.05 ∧ burstEwma < 0.04
- **Qualification**: 120s continuous
- **Ramp**: 180s to full gain
- **Provenance**: Java FieldDerivative (not actively checked in Python single-cell)
- **Authoritative source**: Java FieldDerivative.java

### 6.2 S Coherence Gate
- **Python single-cell**: hardcoded 1.0
- **Java**: 1/(1 + disorder) from spatial erosion
- **Provenance**: Java FieldDerivative.computeFieldErosion
- **Authoritative source**: Java SubStencil.java, Java FieldDerivative.java

## 7. UPDATE ORDER (Critical for Fidelity)

### 6.1 Python V0_PRODUCTION Integration Order
1. **Player activity** → substrate impulses (every tick)
2. **Substrate integration** (every 5 ticks = 0.25s):
   a. Capture epoch boundary (freeze inputs)
   b. Compute spatial stencils from frozen neighbor states
   c. Compute all 5 derivatives simultaneously from pre-step snapshot
   d. Euler step: X_next = clamp(X + dX × dt)
   e. Update derived observables
3. **Interpretation & actuators** (on committed epoch)
4. **Region refresh** (every 20 ticks)
5. **Global metric recompute** (every tick)
6. **Client sync** (every 20 ticks)

### 6.2 Key Property: Double-Buffer Semantics
- All five derivatives computed from identical pre-step snapshot
- No variable is updated before all derivatives are computed
- Threshold checks (e.g., A > 0.02 for M formation) use pre-step values
- This is the **primary reason** memory formation is inaccessible through consecutive harvests

## 7. NUMICAL PRECISION AND BOUNDS

### 7.1 Clamping
- A, M, D, B clamped to [0, clampMax=4.0]
- S clamped to [0, 1.0]

### 7.2 Float Precision
- All state variables stored as float32 in MARL environment observations
- Python step() uses Python float (float64-like precision internally)
- MARL observations: float32 dtype
- Detection threshold: 0.0001 (verified against float32 precision floor and observed noise floor)

### 7.3 State Persistence
- State persisted between epochs via chunk serialization
- External input consumed each substrate step (reset to 0.0 after step)
- Resource persists but inhibited by A and D

## 8. CHANGE HISTORY (from PRODUCTION_EQUATIONS_EXTRACTED.md)

| Parameter | Documented/SimLab | Python V0_PRODUCTION | Java V0_PRODUCTION | Note |
|-----------|-------------------|----------------------|--------------------|------|
| memoryFormationThreshold | 0.05 | **0.02** | 0.02 | Lowered: 0.5 bps stone forms memory |
| memoryDecayRate | 0.001 | **0.0002** | 0.0002 | 5x slower; half-life ~12 min at rest |
| v3FieldDepthDecay | 0.0001 | **0.00002** | 0.00002 | 5x slower; half-life ~5 min at rest |
| depthSelfDamping | 0.008 | **0.0001** | 0.0001 | 80x weaker (was hardcoded) |
| v3FieldDepthRadius | (varies) | **0.0** | 0.0 | No spatial spread in production |
| memoryFormationGain | 0.02 | 0.02 | 0.02 | Same |
| memoryMaximum | 2.0 | 2.0 | 2.0 | Same |
| depthMaximum | 2.0 | 2.0 | 2.0 | Same |
| sResistanceRho | 0.60 | 0.60 | 0.60 | Same |
| sNeutral | 0.5 | 0.5 | 0.5 | Same |

## 8. IMPLEMENTATIONNOTES

### 7.1 Python V0_PRODUCTION Specifics
- Single Euler step; double-buffer (all RHS from tick-start snapshot)
- No spatial transport inside step() — transport applied by env wrapper after step()
- stabilityGate = 1.0 always (hardcoded; Java has active gate)
- coherenceGate = 1.0 always (hardcoded; Java has active gate)
- burstEwma: per-step proxy from current external only (no persistent EWMA state in Python)
- sDecayRate term in dS: subtracted (Java has this term deprecated)
- gS endogenous: absent from Python (present in Java, disabled by default)
- Memory qualification: immediate if A > 0.02 (Java has 10s+5s ramp gate)
- Memory formation ramp: absent from Python (Java has 5s ramp)

### 7.2 Java Production Specifics
- Active stability and coherence gates (Python hardcodes these to 1.0)
- Persistent burstEwma state with τ = 5.0s
- sDecayRate term absent from dS (deprecated in Java)
- gS endogenous: optional, disabled by default
- Memory qualification: 10s + 5s ramp gate (Python: immediate)
- Spatial transport: square neighbourhood with hypot distance filter
- Tick timing: 0.25s per integration step (20 TPS)

--- 

# AUDIT METADATA

**Recorded**: 2026-12-01T16:12:29Z
**Git commit**: 78c0776fe36ce736ce27bc8e64c326c9a2dda605
**Working tree**: Clean (no modifications to production files)
**Authority**: Frozen Python V0_PRODUCTION reference + Java production source inspection
**Scope**: Mathematical specifications only — no code modification, no experiment execution
**Derived from**: 
- PRODUCTION_EQUATIONS_EXTRACTED.md (authoritative equation extraction)
- Milestone 9 deliverables (MECHANISM_DIAGNOSIS, DESIGN_SPACE, etc.)
- Java source inspection (FieldDerivative.java, SubstrateTransport.java, SubstrateState.java, ParameterSet.java)
