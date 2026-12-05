#
# SOURCE AUTHORITY AND METHOD
# UTD Foundational Dynamical Memory Experiment
#

================================================================================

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

The authoritative specification is derived from `PRODUCTION_EQUATIONS_EXTRACTED.md` with cross-reference to Milestone 9 documents. Key specifications documented in the Phase A report (FOUNDATIONAL_SUBSTRATE_INVESTIGATION/PHASE_A_SOURCE_AND_MATHEMATICAL_AUTHORITY.md).

### 1.5 Five State Variables (from Phase A)

| Symbol | Python Field | Description | Typical Range |
|--------|--------------|-------------|---------------|
| **A** | `ChunkState.A` | Short-term excitation from player actions. Spikes on input, decays within seconds. | [0, ~0.05] |
| **M** | `ChunkState.M` | Persistent record of SUSTAINED activation above threshold. Only forms when A > theta_M. | [0, ~0.03] |
| **D** | `ChunkState.D` | Long-term structural consolidation. Only grows when A is meaningfully active. | [0, ~0.05] |
| **B** | `ChunkState.B` | Slowly adapting equilibrium that D, M, A are drawn toward. | [0, ~0.05] |
| **S** | `ChunkState.S` | Resistance to new perturbation. Grows when both M and D are elevated. | [0, ~1.0] |

### 1.6 Parameter Table (Frozen V0_PRODUCTION defaults)

All parameters are frozen at V0_PRODUCTION values from the Phase A investigation. No parameters are modified in this experiment.

### 1.7 Complete Transition Function (step)

File: `simulation_lab/utd_substrate_sim.py` L208–338

Semantics: Single Euler step; double-buffer (all RHS from tick-start snapshot).

#### 1.7.1 Ordering inside `step()`

1. `eff_ext = external * (1 − sResistanceRho * S)` with `sResistanceRho = 0.60`
2. Susceptibilities: `mSusc = M / (1 + M)`, `dSusc = D / (1 + D)`, `bSusc = B / (1 + B)`
3. `susceptibility = 0.15 + 0.35 × mSusc + 0.20 × dSusc + 0.20 × bSusc + 0.05 × (aspectExposure / (1 + aspectExposure))`
4. `responseGain = 0.70 + 0.20 × mSusc + 0.15 × dSusc`
5. `inputDrive = eff_ext × susceptibility`
6. `dissipation = (0.015 + 0.025 × mSusc + 0.020 × dSusc) × A + 0.04 × A²`
7. `dA = responseGain × inputDrive − dissipation`
8. **dM formation**: 
   - `activationDrive = max(0.0, A − p.memoryFormationThreshold)`
   - If `activationDrive > 0.0`:
     - `depthMod = 1.0 + p.memoryDepthRetentionGain × min(1.0, D / (1 + D))`
     - `normDrive = activationDrive / (1.0 + activationDrive)`
     - `formation = p.memoryFormationGain × normDrive × depthMod`
     - `saturation = (1.0 − M / max(1e−9, p.memoryMaximum)) × formation`
   - Else: `saturation = 0.0`
9. **dM decay**:
   - `activityFF = 2.0 + 3.0 × (1.0 − min(1.0, max(0.0, A)))`
   - `decayShape = 0.3 + 0.7 × (1.0 − (M / max(1e−9, p.memoryMaximum))²)`
   - `forgetting = −0.4 × memory_decay_rate(D, p) × M × activityFF × decayShape`
   - `dM = saturation + forgetting`
10. **dD**:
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
11. **dB**:
    - `couplingIn = 0.05 × (A/(1.0+A)) + 0.02 × mSusc + 0.01 × dSusc`
    - `decayB = −p.baselineRelaxation × B`
    - if p.variant == "V0_PRODUCTION":
      - `restingOrgGate = min(1.0, (mSusc + dSusc) × 0.5)`
      - `restingRecovery = p.baselineResting × (1.0 − B) × restingOrgGate`
    - else: restingRecovery = 0.0
    - `dB = couplingIn − 0.03 × B + decayB + restingRecovery`
12. **dS**:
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
13. **Euler integration with clamp**:
    - `def clamp(v, lo=0.0, hi=None): hi = hi or p.clampMax; return max(lo, min(hi, v))`
    - Return `(clamp(A + dA), clamp(M + dM), clamp(D + dD), clamp(B + dB), clamp(S + dS, hi=1.0))`

#### 1.7.2 Key Properties

- **Double-buffer**: all five state variables evolve simultaneously from pre-step snapshot
- **No spatial transport inside `step()`** — transport is applied by the env wrapper after `step()`
- **Clamping**: A/M/D/B to `[0, clampMax=4]`, S to `[0, 1]`
- **V0-only `restingRecovery`**: included to faithfully reproduce production behaviour
- **Deterministic**: identical initial conditions and inputs produce identical results

### 1.8 Java-Specific Mechanisms Absent from Python (from Phase A Fidelity Audit)

The following Java-specific mechanisms are absent from the Python V0_PRODUCTION implementation:

1. **Stability gate**: Java requires `A ∈ [0.08, 1.0] ∧ M ≥ 0.03 ∧ D ≥ 0.05 ∧ burstEwma < 0.04` with 120s qualification + 180s ramp. Python hardcodes `stabilityGate = 1.0`.

2. **Coherence gate**: Java computes `1/(1+disorder)` from spatial erosion. Python hardcodes `coherenceGate = 1.0`.

3. **Burst EWMA**: Java maintains a persistent EWMA state with τ = 5.0s. Python uses a per-step proxy from current external input only.

4. **Memory qualification**: Java has 10s qualification + 5s ramp gate. Python has immediate qualification if `A > 0.02`.

5. **S decay in dS**: Python includes `sDecayRate × S`. Java has this term deprecated (absent from `FieldDerivative.dS`).

6. **gS endogenous**: Java has optional `gS` (endogenous contribution), disabled by default. Python has absent.

7. **Spatial transport topology**: Java uses square neighbourhood with hypot distance filter. Python uses explicit von Neumann 4-neighbour stencil.

### 1.9 Python–Java Equivalence Classification (from Phase A fidelity audit)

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

## 2. EXPERIMENTAL METHOD

### 2.1 Core Design Principle

The experiment must distinguish between:

- **Inherited state**: Different starting values from different histories
- **Functional memory**: The same subsequent input produces a different trajectory because the historical state altered the system's dynamics

The critical comparison is:

```
Response_increment = post_input_trajectory − matched_no_input_trajectory
```

This comparison isolates the additional effect of the identical test input beyond any inherited state.

### 2.2 Experiment Structure

All experiments use the V0_PRODUCTION variant with identical parameters.

All experiments use zero `aspectExposure` (not applicable in single-cell context).

All experiments use the `step()` function from `simulation_lab.utd_substrate_sim.py` with double-buffer semantics.

All experiments clamp values: A/M/D/B to `[0, 4]`, S to `[0, 1]`.

All experiments are deterministic given identical initial conditions and inputs.

### 2.3 Numerical Precision

- Values below 1e-8 are treated as zero (governed by the model's `1e-9` minimum denominator).
- Clamping at 4.0 for A/M/D/B and 1.0 for S is always applied.
- Euler integration with fixed step size.
- The model is deterministic; repeated identical runs produce identical results (not independent samples).

### 2.4 Experiment Directories

All new scripts, raw data, plots and reports must be stored in:

`simulation_lab/mathSim/FOUNDATIONAL_DYNAMICAL_MEMORY_EXPERIMENT/`

### 2.5 Execution Discipline

- Record git commit, working-tree status, source hashes.
- Use isolated experiment states (do not allow contamination between experiments).
- Preserve all historical evidence from the foundational investigation.
- Do not modify production code.
- All raw data must be generated from actual saved simulation data.

================================================================================

## 3. EXPERIMENT SPECIFICATIONS

### Experiment A — Identical Input, Different History

#### 3.1 Design

Two substrate states with different histories receive the identical test input.

**Control A (Naive):**
- Start from all-zero initial state: A=M=D=B=S=0.0
- Apply NO historical disturbance
- Apply test input at test time

**Treatment B (Experienced):**
- Start from all-zero initial state: A=M=D=B=S=0.0
- Apply predefined historical disturbance sequence
- Allow specified rest period
- Apply the exact same test input as Control A

#### 3.2 Hypotheses

- **H0**: Both conditions produce identical trajectories after test input (ordinary field evolution only).
- **H1**: Treatment B has residual state from history that persists (but this is not functional memory).
- **H2**: Treatment B responds differently to the identical test input because history altered dynamics (functional memory).
- **H3**: Treatment B shows autonomous feedback beyond simple relaxation/recentering after test input.

#### 3.3 Test Input

- Magnitude: 0.042 (one stone-break equivalent)
- Timing: Single impulse at tick 0 of the test phase
- Duration: 1 tick (applied only at tick 0)
- Application: External parameter to `step(A, M, D, B, S, external, p)`

#### 3.4 Measurement

Record complete state at:
- Tick -1 (immediately before test input)
- Tick 0 (immediately after test input)
- Ticks 1–100 (post-input evolution)
- Ticks 100–500 (longer-term evolution)
- Ticks 500–1000 (decay/recovery phase)

Measure for each variable: A, M, D, B, S

#### 3.5 Comparison Criterion

- **Inherited state**: Pre-input values differ between A and B, but post-input trajectories are similar when normalized by pre-input state.
- **Functional memory**: Pre-input values may be similar, but post-input trajectories diverge in characteristic ways (amplitude, latency, decay rate, peak value).
- **Criterion**: `Response_increment = post_input_trajectory − matched_no_input_trajectory` where `matched_no_input_trajectory` is the trajectory the naive substrate would have followed with the same input but from identical pre-input state.

### Experiment B — Recovery and History Dependence

#### 4.1 Design

Four substrate conditions, each receiving identical test input:

1. **Naive**: Never disturbed; all zeros
2. **Single-disturbance**: One documented disturbance, then rest
3. **Single-disturbance + rest**: One disturbance, rest period, then test input
4. **Repeated-disturbances + rest**: Multiple disturbances, rest period, then test input

#### 4.2 Rest Durations

Test several documented rest durations:
- 0 ticks (immediate test input)
- 10 ticks
- 20 ticks (from Phase F)
- 50 ticks
- 100 ticks
- 500 ticks

#### 4.3 Test Input

Same as Experiment A: 0.042 impulse at tick 0 of test phase.

#### 4.3 Analysis

For each rest duration, compare all four conditions on:

- Pre-input state values (A, M, D, B, S)
- Post-input trajectories
- Response amplitude (peak post-input value)
- Response latency (ticks to peak)
- Relaxation rates (decay from peak)
- Integrated response (area under curve)
- Final residual state after probe phase

#### 4.4 Hypotheses

- **H0**: All four conditions respond identically (no history dependence).
- **H1**: Effects persist through rest duration T, then disappear.
- **H2**: Relaxation is variable-dependent (some variables recover, others don't).
- **H3**: Hysteresis-like path dependence (response depends on rest duration in a non-monotonic way).

### Experiment C — Repeated Activation and Cumulative Modification

#### 5.1 Design

Reproduce the Phase F repeated-traversal conditions, then apply identical test input.

Traversal counts: 1, 2, 5, 10.

Each traversal: A→B→C impulses with 20-tick rest between full traversals (as in Phase F).

#### 5.2 Test Input After Traversals

After the final traversal + rest, apply 0.042 impulse at tick 0 of test phase.

#### 5.3 Analysis

Compare the 4 traversal counts on:

- Pre-test-input state values (residual A, D, S from traversals)
- Post-test-input trajectories
- Response amplitude, latency, relaxation, integrated response, final residual
- Whether D accumulation (~15.5x from 1→10) produces measurable change in subsequent response

#### 5.4 S Autonomous Recentering Separation

Explicitly separate:
- Autonomous recentering toward sNeutral=0.5 (present even with zero input)
- Any additional history-dependent S contribution

Measure S growth/decay rate in the 100 ticks post-test-input with zero external input, and compare across traversal conditions.

### Experiment D — Spatial History Dependence

#### 6.1 Design

Use the established 3-cell spatial configuration (cell0, cell1, cell2).

Conditions:
- Undisturbed spatial substrate
- One traversal (impulses at cell0, cell1, cell2)
- Repeated traversal (10 traversals as in Experiment C)
- Repeated traversal + recovery (10 traversals, then rest, then test)

#### 6.2 Test Input

Localized test input at cell0 (location A) only: 0.042 impulse.

#### 6.3 Measurement

Measure responses at:
- Directly disturbed cell (cell0)
- Immediate von Neumann neighbours (cell1)
- Cell at distance two (if grid permits; in 3-cell 1D: cell2 is distance 2 from cell0)
- All cells for A, M, D, B, S

#### 6.3 Analysis

- Whether historical modifications change subsequent spatial propagation
- Whether neighbour responses are transient or persistent
- Whether D accumulation alters spatial reach
- Whether S changes affect attenuation of subsequent inputs

### Experiment E — Autonomous Evolution and Feedback

#### 7.1 Design

Initialize substrate using naturally generated states from previous experiments.

Remove external input completely.

Track all five variables over extended period (5000 ticks minimum).

#### 7.2 Initial Conditions

From Phase F with 10 traversals, at various points in the trajectory.

#### 7.3 Analysis

- Which variables continue evolving after input stops?
- Which variables relax toward what equilibrium?
- Which variables approach fixed points?
- Whether coupled variables influence one another's evolution.
- Whether any internally generated structure persists.
- Whether recurrent or stable patterns emerge.

#### 7.4 Distinction Criteria

- **Autonomous relaxation**: Variables decay/recenter at known rates (sRecenterRate for S, baselineRelaxation for B, depthDecay for D).
- **Genuine feedback**: Variables influence each other's trajectories in ways not predicted by isolated decay rates.
- **Self-organization**: Stable or recurrent patterns emerge that are not present in initial conditions.

### 6. CRITICAL CAUSAL ANALYSIS (Mandatory)

For every apparent positive result, analyze four levels:

**A. Initial-state difference**
The historical disturbance left different values before the test input.
*Assess: Do pre-input A, M, D, B, S values differ between conditions?*

**B. Response difference**
The same subsequent input produced a different trajectory or response magnitude.
*Assess: After normalizing by pre-input state, do post-input trajectories diverge?*

**C. Dynamical difference**
The historical state changed measurable properties of the subsequent dynamics.
*Assess: Are sensitivity, relaxation, propagation, or coupling changed?*

**D. Autonomous feedback**
The substrate's internal evolution generated additional state changes after external input ceased.
*Assess: After test input ends, do variables evolve differently than predicted by isolated decay rates?*

A result at level A does not automatically establish B, C, or D.

**Incremental response quantification:**

```
Response_increment = post_input_trajectory − matched_no_input_trajectory
```

This comparison isolates the additional effect of the identical test input beyond inherited state.

### 7. NUMERICAL AND STATISTICAL REQUIREMENTS

- Report float32 machine precision separately from actual numerical resolution.
- Report measured effect sizes, not just p-values.
- For every claimed absence of effect, provide: measured difference, detection threshold, numerical resolution, tested conditions, duration.
- If model is deterministic (it is), do not present identical deterministic runs as independent statistical replications.
- Report exact measurements rather than describing small effects as zero.
- Use deterministic replay for verification.

### 8. DECISION CRITERIA

| Capability | Required evidence |
|---|---|
| Field evolution | Variables evolve under existing dynamics |
| State persistence | Historical disturbances leave residual state |
| Functional dynamical memory | Identical inputs produce history-dependent responses |
| Spatial dynamical memory | Historical state changes subsequent spatial propagation |
| Endogenous feedback | Internal state influences subsequent evolution without external input |
| Self-organization | Stable or recurrent organized structures emerge without continuous external intervention |

Do not award a capability based on evidence for a weaker capability.

Final overall classification: RESULT 1–4 as defined in the specification.

### 9. FINAL RESEARCH QUESTIONS

The final report must answer:

1. Is UTD merely a collection of evolving fields?
2. Does it retain historical substrate modifications?
3. Do those modifications change the response to identical subsequent inputs?
4. Does the substrate demonstrate functional dynamical memory?
5. Does it demonstrate spatially distributed history dependence?
6. Does it exhibit endogenous feedback beyond ordinary relaxation and autonomous recentering?
7. Does it demonstrate self-organization?
8. Which variables contribute to each established capability?
9. Which observed behaviours are consequences of the equations, and which are consequences of the experimental input sequence?
10. What is established about the Python implementation, and what remains unverified about Java/Minecraft?

### 10. FINAL INSTRUCTION

Do not attempt to rescue the theory by changing its equations.

Do not optimize the substrate to produce a positive result.

Do not use agents to compensate for weak substrate dynamics.

Do not recommend PPO training as a substitute for demonstrating functional dynamical memory.

The objective is to establish what the existing UTD substrate actually does.

If the substrate only exhibits field evolution and residual persistence, report that conclusion.

If it exhibits functional dynamical memory, demonstrate the causal mechanism quantitatively.

If it exhibits endogenous organization, identify the actual feedback mechanism and show the corresponding trajectories.

The final decision must be determined by the experimental evidence, not by the desired outcome of UTD.