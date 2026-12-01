# PHASE A: SOURCE AND MATHEMATICAL AUTHORITY

## 1. EXECUTION AUTHORITY VERIFICATION

### 1.1 Git and Working Tree Status
- **Git commit**: `78c0776fe36ce736ce27bc8e64c326c9a2dda605`
- **Branch**: `defect-correction-baseline`
- **Working tree status**: Clean — no modifications to production files
- **Modification prohibition**: All production Python/Java source files are read-only

### 1.2 Python V0_PRODUCTION Implementation Location
- **Primary file**: `simulation_lab/utd_substrate_sim.py`
- **MARL environment**: `simulation_lab/mathSim/utd_marl_env.py`
- **Milestone 9 documents**: `simulation_lab/mathSim/MILESTONE_9/`
- **Production equations**: `simulation_lab/mathSim/PRODUCTION_EQUATIONS_EXTRACTED.md`

### 1.3 Import Verification
The Python V0_PRODUCTION implementation can be imported and executed independently:

```python
from simulation_lab.utd_substrate_sim import make_params, step
from simulation_lab.mathSim.utd_marl_env import UTDParallelEnv, Params, make_utd_env, Action, ChunkState
```

Both imports succeed without modifying any production files.

### 1.4 Authoritative Mathematical Specification
The authoritative specification is derived from `PRODUCTION_EQUATIONS_EXTRACTED.md` with cross-reference to Milestone 9 documents. Key specifications:

### 1.5 Five State Variables

| Symbol | Python Field | Description | Typical Range |
|--------|--------------|-------------|---------------|
| **A** | `ChunkState.A` | Short-term excitation from player actions. Spikes on input, decays within seconds. | [0, ~0.05] |
| **M** | `ChunkState.M` | Persistent record of SUSTAINED activation above threshold. Only forms when A > theta_M. | [0, ~0.03] |
| **D** | `ChunkState.D` | Long-term structural consolidation. Only grows when A is meaningfully active. | [0, ~0.05] |
| **B** | `ChunkState.B` | Slowly adapting equilibrium that D, M, A are drawn toward. | [0, ~0.05] |
| **S** | `ChunkState.S` | Resistance to new perturbation. Grows when both M and D are elevated. | [0, ~1.0] |

### 1.6 Parameter Table (Frozen V0_PRODUCTION defaults)

| Parameter | Value | Description | Source |
|-----------|-------|-------------|--------|
| `memoryFormationThreshold` | 0.02 | PRODUCTION VALUE (lowered from 0.05: 0.5 bps stone forms memory) | §5.3 |
| `memoryFormationGain` | 0.02 | Formation scale | §5.3 |
| `memoryMaximum` | 2.0 | Maximum memory value | §5.3 |
| `memoryDecayRate` | 0.0002 | PRODUCTION VALUE (5x slower than documented: half-life ~12 min at rest) | §5.3 |
| `memoryDepthRetentionGain` | 0.8 | D modulates memory decay rate | §5.3 |
| `memoryDiffusionGain` | 0.002 | Memory spatial diffusion gain | §5.3 |
| `depthMaximum` | 2.0 | Maximum depth value | §5.4 |
| `depthCapacityFromMemory` | 1.0 | Additional D capacity from M | §5.4 |
| `depthGrowthGain` | 0.04 | D growth gain coefficient | §5.4 |
| `depthErosionGain` | 0.03 | Erosion gain coefficient | §5.4 |
| `depthDecay` | 0.00002 | PRODUCTION VALUE (5x slower than documented: half-life ~5 min at rest) | §5.4 |
| `depthSelfDamping` | 0.0001 | PRODUCTION VALUE (80x weaker than hardcoded 0.008) | §5.4 |
| `sResistanceRho` | 0.60 | Attenuation factor on external input | §5.6 |
| `sBuildGain` | 0.0015 | S organization build gain | §5.6 |
| `sImpulseThreshold` | 0.060 | Impulse damage threshold | §5.6 |
| `sImpulseGain` | 12.0 | Impulse damage gain: loss ∝ max(0, impulse − threshold)² | §5.6 |
| `sBurstRateThreshold` | 0.04 | EWMA threshold for burst damage | §5.6 |
| `sBurstGain` | 1.5 | Burst-rate EWMA damage gain (per step) | §5.6 |
| `sDecayRate` | 0.00005 | Passive S decay per tick | §5.6 |
| `sNeutral` | 0.5 | Neutral structural resistance (field contract) | §5.6 |
| `sRecenterRate` | 1.0 / (6.0 × 3600.0 / 0.25) ≈ 1.16e-5 | ~6h game time to close gap | §5.6 |
| `baselineRelaxation` | 0.0005 | B relaxation rate | §5.5 |
| `baselineResting` | 0.02 | B resting recovery gate parameter | §5.5 |
| `transportGain` | 0.08 | Used by env transport wrapper | Transport |
| `v3DistanceDecay` | 1.0 | Exponential distance decay parameter | Transport |
| `v3DepthGradientGain` | 0.12 | Depth gradient boost | Transport |
| `v3DepthTransportGain` | 0.20 | Depth scaling on incoming transport | Transport |
| `v3FieldDepthEffectK` | 0.1 | Depth modulation constant | Transport |
| `v3FieldDepthRadius` | 0.0 | PRODUCTION: effectively no spatial spread | Transport |
| `clampMax` | 4.0 | Maximum clamping value for A,M,D,B | All |
| `aspectSusceptibilityGain` | 0.05 | Aspect susceptibility gain | Susceptibility |

### 1.7 Complete Transition Function (step)

**File**: `simulation_lab/utd_substrate_sim.py` L208–338

**Semantics**: Single Euler step; double-buffer (all RHS from tick-start snapshot).

#### 1.7.1 Ordering inside `step()`

1. `eff_ext = external * (1 − sResistanceRho * S)` with `sResistanceRho = 0.60`
2. Susceptibilities: `mSusc = M / (1 + M)`, `dSusc = D / (1 + D)`, `bSusc = B / (1 + B)`
3. `susceptibility = 0.15 + 0.35 × mSusc + 0.20 × dSusc + 0.20 × bSusc + 0.05 × (aspectExposure / (1 + aspectExposure))`
4. `responseGain = 0.70 + 0.20 × mSusc + 0.15 × dSusc`
5. `inputDrive = eff_ext × susceptibility`
6. `dissipation = (0.015 + 0.025 × mSusc + 0.020 × dSusc) × A + 0.04 × A²`
7. `dA = responseGain × inputDrive − dissipation`
7. **dM formation**: 
   - `activationDrive = max(0.0, A − p.memoryFormationThreshold)`
   - If `activationDrive > 0.0`:
     - `depthMod = 1.0 + p.memoryDepthRetentionGain × min(1.0, D / (1 + D))`
     - `normDrive = activationDrive / (1.0 + activationDrive)`
     - `formation = p.memoryFormationGain × normDrive × depthMod`
     - `saturation = (1.0 − M / max(1e−9, p.memoryMaximum)) × formation`
   - Else: `saturation = 0.0`
8. **dM decay**:
   - `activityFF = 2.0 + 3.0 × (1.0 − min(1.0, max(0.0, A)))`
   - `decayShape = 0.3 + 0.7 × (1.0 − (M / max(1e−9, p.memoryMaximum))²)`
   - `forgetting = −0.4 × memory_decay_rate(D, p) × M × activityFF × decayShape`
   - `dM = saturation + forgetting`
9. **dD**:
   - `actGate = A / (1.0 + A)`
   - `memGate = M / (1.0 + M)`
   - `dynDmax = p.depthMaximum + p.depthCapacityFromMemory × memGate`
   - `growthF = max(0.0, 1.0 − D / max(1e−9, dynDmax))`
   - `organisation = 0.75` (single-cell, no neighbours)
   - `depthGrowth = organisation × actGate × (p.v3FieldDepthGain + p.depthGrowthGain) × growthF`
   - `basePersistence = 0.2 × actGate + 0.8 × memGate`
   - `couplingD = (0.04 × actGate × growthF + 0.02 × memGate × actGate × growthF − p.depthSelfDamping × D + 0.01 × (B/(1+B)) × basePersistence × growthF)`
   - `depthDecay = p.depthDecay × D`
   - `dD = couplingD + depthGrowth − depthDecay`
10. **dB**:
    - `couplingIn = 0.05 × (A/(1.0+A)) + 0.02 × mSusc + 0.01 × dSusc`
    - `decayB = −p.baselineRelaxation × B`
    - `if p.variant == "V0_PRODUCTION"`:
      - `restingOrgGate = min(1.0, (mSusc + dSusc) × 0.5)`
      - `restingRecovery = p.baselineResting × (1.0 − B) × restingOrgGate`
    - `else: restingRecovery = 0.0`
    - `dB = couplingIn − 0.03 × B + decayB + restingRecovery`
11. **dS**:
    - `organisation = min(mSusc, dSusc)` (requires both M and D to be elevated)
    - `impulseExcess = max(0.0, external − p.sImpulseThreshold)` (threshold = 0.060)
    - `impulseLoss = p.sImpulseGain × impulseExcess²` (gain = 12.0)
    - `burstExcess = max(0.0, external − p.sBurstRateThreshold)` (threshold = 0.04)
    - `rateLoss = p.sBurstGain × burstExcess²` (gain = 1.5)
    - `stabilityGate = 1.0` (Python single-cell; Java has active gate)
    - `coherenceGate = 1.0` (Python single-cell; Java has 1/(1+disorder))
    - `organizationBuild = p.sBuildGain × organisation × stabilityGate × coherenceGate × (1.0 − S)`
    - `recenter = −(S − p.sNeutral) × p.sRecenterRate` (sNeutral = 0.5, sRecenterRate ≈ 1.16e-5)
    - `sDecay = p.sDecayRate × S`
    - `dS = organizationBuild + recenter − impulseLoss − rateLoss − sDecay`
12. **Euler integration with clamp**:
    - `def clamp(v, lo=0.0, hi=None): hi = hi or p.clampMax; return max(lo, min(hi, v))`
    - Return `(clamp(A + dA), clamp(M + dM), clamp(D + dD), clamp(B + dB), clamp(S + dS, hi=1.0))`

### 1.7.2 Key Properties

- **Double-buffer**: all five state variables evolve simultaneously from pre-step snapshot
- **No spatial transport inside `step()`** — transport is applied by the env wrapper after `step()`
- **Clamping**: A/M/D/B to `[0, clampMax=4]`, S to `[0, 1]`
- **V0-only `restingRecovery`**: included to faithfully reproduce production behaviour
- **Deterministic**: identical initial conditions and inputs produce identical results

### 1.6 Java-Specific Mechanisms Absent from Python

The following Java-specific mechanisms are absent from the Python V0_PRODUCTION implementation:

1. **Stability gate**: Java requires `A ∈ [0.08, 1.0] ∧ M ≥ 0.03 ∧ D ≥ 0.05 ∧ burstEwma < 0.04` with 120s qualification + 180s ramp. Python hardcodes `stabilityGate = 1.0`.

2. **Coherence gate**: Java computes `1/(1+disorder)` from spatial erosion. Python hardcodes `coherenceGate = 1.0`.

3. **Burst EWMA**: Java maintains a persistent EWMA state with τ = 5.0s. Python uses a per-step proxy from current external input only.

4. **Memory qualification**: Java has 10s qualification + 5s ramp gate. Python has immediate qualification if `A > 0.02`.

5. **S decay in dS**: Python includes `sDecayRate × S`. Java has this term deprecated (absent from `FieldDerivative.dS`).

6. **gS endogenous**: Java has optional `gS` (endogenous contribution), disabled by default. Python has absent.

7. **Spatial transport topology**: Java uses square neighbourhood with hypot distance filter. Python uses explicit von Neumann 4-neighbour stencil.

### 1.7 Complete Mathematical Specification (Condensed)

**A Dynamics**:
```
dA = responseGain × inputDrive − dissipation
inputDrive = effectiveExternal × susceptibility
effectiveExternal = external × (1 − sResistanceRho × S), sResistanceRho = 0.60
susceptibility = 0.15 + 0.35 × (M/(1+M)) + 0.20 × (D/(1+D)) + 0.20 × (B/(1+B)) + 0.05 × (aspectExposure/(1+aspectExposure))
responseGain = 0.70 + 0.20 × (M/(1+M)) + 0.15 × (D/(1+D))
dissipation = (0.015 + 0.025 × (M/(1+M)) + 0.020 × (D/(1+D))) × A + 0.04 × A²
```

**M Dynamics**:
- Formation: `activationDrive = max(0.0, A − 0.02)` (strict > threshold)
- If `activationDrive > 0.0`: `formation = 0.02 × normDrive × depthMod × saturation`
- Decay: `forgetting = −0.4 × memory_decay_rate(D) × M × activityFF × decayShape`
- `dM = saturation + forgetting`

**D Dynamics**:
- `actGate = A / (1 + A)`, `memGate = M / (1 + M)`
- `dynDmax = 2.0 + 1.0 × memGate`, `growthF = max(0, 1 − D / dynDmax)`
- `organisation = 0.75` (single-cell)
- `depthGrowth = organisation × actGate × (0.04 + 0.04) × growthF`
- `depthDecay = 0.00002 × D`
- `dD = couplingD + depthGrowth − depthDecay`

**B Dynamics**:
- `couplingIn = 0.05 × (A/(1+A)) + 0.02 × (M/(1+M)) + 0.01 × (D/(1+D))`
- `decayB = −0.0005 × B`
- `if V0_PRODUCTION: restingRecovery = 0.02 × (1−B) × ((mSusc + dSusc) × 0.5)`
- `dB = couplingIn − 0.03 × B + decayB + restingRecovery`

**S Dynamics**:
- `organisation = min(M/(1+M), D/(1+D))`
- `impulseExcess = max(0, external − 0.060)`, `impulseLoss = 12.0 × impulseExcess²`
- `burstExcess = max(0, external − 0.04)`, `rateLoss = 1.5 × burstExcess²`
- `stabilityGate = 1.0` (Python), `organisationBuild = 0.0015 × organisation × 1.0 × 1.0 × (1 − S)`
- `recenter = −(S − 0.5) × 1.16e-5`
- `sDecay = 0.00005 × S`
- `dS = organizationBuild + recenter − impulseLoss − rateLoss − sDecay`

**Spatial Transport (outside step())**:
- von Neumann 4-neighbour stencil
- `v3FieldDepthRadius = 0.0 → effective radius = 1`
- `v3DistanceDecay = 1.0 → weight = exp(−distance)`
- `v3DepthGradientGain = 0.12`, `v3DepthTransportGain = 0.20`
- `v3FieldDepthEffectK = 0.1`
- Transport: `conductance × (nA − A)` with appropriate modifiers

**Update Ordering**:
1. Player activity → impulses (every tick)
2. Substrate integration (every 5 ticks = 0.25s):
   a. Capture epoch boundary (freeze inputs)
   b. Compute spatial stencils from frozen neighbour states
   b. Compute all 5 derivatives simultaneously from pre-step snapshot
   c. Euler step: X_next = clamp(X + dX × dt)
   d. Update derived observables
3. Interpretation & actuators (on committed epoch)
4. Region refresh (every 20 ticks)
5. Global metric recompute (every tick)
6. Client sync (every 20 ticks)

### 1.8 Initial Conditions
- All five variables (`A, M, D, B, S`) initialized to `0.0`
- `resource` initialized to `initial_resource` (default `100.0`)
- `external_input` initialized to `0.0`
- Seed-based initialization available via `make_utd_env(seed=N)`

### 1.7 Determinism
- The system is **deterministic** given identical initial conditions and action sequences
- Identical runs produce identical results (not independent statistical samples)

### 1.8 Git and Source Inventory
- **Git commit**: `78c0776fe36ce736ce27bc8e64c326c9a2dda605`
- **Working tree**: Clean (no modifications to production files)
- **Production source files**: UNTOUCHED
- **All new scripts in**: `simulation_lab/mathSim/FOUNDATIONAL_SUBSTRATE_INVESTIGATION/`

## 2. JAVA-SPECIFIC MECHANISMS ABSENT FROM PYTHON

The following Java-specific mechanisms are absent from the Python V0_PRODUCTION implementation:

1. **Stability gate**: Java requires `A ∈ [0.08, 1.0] ∧ M ≥ 0.03 ∧ D ≥ 0.05 ∧ burstEwma < 0.04` with 120s qualification + 180s ramp. Python hardcodes `stabilityGate = 1.0`.

2. **Coherence gate**: Java computes `1/(1+disorder)` from spatial erosion. Python hardcodes `coherenceGate = 1.0`.

3. **Burst EWMA**: Java maintains a persistent EWMA state with τ = 5.0s. Python uses a per-step proxy from current external input only.

4. **Memory qualification**: Java has 10s qualification + 5s ramp gate. Python has immediate qualification if `A > 0.02`.

5. **S decay in dS**: Python includes `sDecayRate × S`. Java has this term deprecated (absent from `FieldDerivative.dS`).

6. **gS endogenous**: Java has optional `gS` (endogenous contribution), disabled by default. Python has absent.

7. **Spatial transport topology**: Java uses square neighbourhood with hypot distance filter. Python uses explicit von Neumann 4-neighbour stencil.

## 1.8 Python–Java Equivalence Classification (from Fidelity Audit)

| Category | Classification | Details |
|----------|---------------|---------|
| Core equations (A,M,D,B,S dynamics) | EXACT | Both implementations preserve the core mathematical model |
| Update ordering | EXACT | Double-buffer semantics identical |
| Stability/coherence gates | DIVERGENT | Python hardcodes 1.0; Java has active gate conditions |
| Memory qualification | DIVERGENT | Python: immediate; Java: 10s+5s ramp |
| Burst EWMA | DIVERGENT | Python: per-step proxy; Java: persistent EWMA state |
| S decay in dS | DIVERGENT | Python: included; Java: deprecated |
| gS endogenous | DIVERGENT | Python: absent; Java: present, disabled |
| Spatial transport topology | DIVERGENT | Python: VN stencil; Java: square with hypot filter |

================================================================================
