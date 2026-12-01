# SOURCE AND EXECUTION MAP — SUBSTRATE EVOLUTION INVESTIGATION

**Commit**: `78c0776`
**Mode**: Read-only w.r.t. production UTD / MARL code
**Question**: What does the existing V0_PRODUCTION substrate autonomously do when
left undisturbed, given controlled disturbances, or disturbed along a spatial path?

## 1. IMPLEMENTATION LAYER

- **Python V0_PRODUCTION reference**: `simulation_lab/utd_substrate_sim.py`
- **MARL environment**: `simulation_lab/mathSim/utd_marl_env.py`
- **Production equations**: `PRODUCTION_EQUATIONS_EXTRACTED.md`
- **Milestone 9 deliverables**: `MILESTONE_9/`

## 2. FIVE VARIABLES AND THEIR FIELDS

| Symbol | Python field | Java field | Description |
|--------|--------------|------------|-------------|
| **A** | `ChunkState.A` | `activation` | Short-term excitation from player actions. Spikes on input, decays within seconds. Amplified by M and D when non-zero. |
| **M** | `ChunkState.M` | `memory` | Persistent record of SUSTAINED activation above threshold. Only forms when A > theta_M. Decays slowly; rate suppressed by D (retention). Represents medium-term history (minutes-hours). |
| **D** | `ChunkState.D` | `fieldDepth` | Long-term structural consolidation. Only grows when A is meaningfully active. Very slow to form, very slow to decay. Represents long-term history (hours-days of play). |
| **B** | `ChunkState.B` | `baseline` | Slowly adapting equilibrium that D, M, A are drawn toward. Rises with activity, decays at rest. |
| **S** | `ChunkState.S` | `structuralResistance` | Resistance to new perturbation. Grows when both M and D are elevated (organised region). Attenuates external input. Represents a region that has consolidated against disturbance. |

## 2. PARAMETER TABLE (Frozen V0_PRODUCTION defaults)

| Parameter | Value | Description |
|---------|-------|-------------|
| `memoryFormationThreshold` | 0.02 | PRODUCTION VALUE (lowered from 0.05: 0.5 bps stone forms memory) |
| `memoryFormationGain` | 0.02 | Formation scale |
| `memoryMaximum` | 2.0 | Maximum memory value |
| `memoryDecayRate` | 0.0002 | PRODUCTION VALUE (5x slower than documented: half-life ~12 min at rest) |
| `sResistanceRho` | 0.60 | Attenuation factor on external input |
| `sBuildGain` | 0.0015 | S organization build gain |
| `sImpulseThreshold` | 0.060 | Impulse damage threshold |
| `sImpulseGain` | 12.0 | Impulse damage gain: loss ∝ max(0, impulse − threshold)² |
| `sBurstRateThreshold` | 0.04 | EWMA threshold for burst damage |
| `sDecayRate` | 0.00005 | Passive S decay per tick |
| `sGrowthTimescale` | 2000.0 | Deprecated: ticks to grow S from 0→1 when organised |
| `sDamageTimescale* | 50.0 | Deprecated: ticks to damage S per unit excess input |
| `v3FieldDepthRadius* | 0.0 | PRODUCTION: effectively no spatial spread |
| `v3DistanceDecay* | 1.0 | Exponential distance decay parameter |
| `v3DepthGradientGain* | 0.12 | Depth gradient boost |
| `v3DepthTransportGain* | 0.20 | Depth scaling on incoming transport |
| `v3FieldDepthEffectK* | 0.1 | Depth modulation constant |
| `clampMax* | 4.0 | Maximum clamping value for A,M,D,B |
| `aspectSusceptibilityGain* | 0.05 | Aspect susceptibility gain |

\* Deprecated parameters (present in source but may not affect core dynamics)

## 3. TRANSITION FUNCTION (step())

**File**: `simulation_lab/utd_substrate_sim.py` L208–338

**Semantics**: Single Euler step; double-buffer (all RHS from tick-start snapshot).

### 3.1 Ordering inside `step()`

1. `eff_ext = external * (1 − sResistanceRho * S)` with `sResistanceRho = 0.60`
2. Susceptibilities: `M/(1+M)`, `D/(1+D)`, `B/(1+B)`
3. `susceptibility = 0.15 + 0.35 × mSusc + 0.20 × dSusc + 0.20 × bSusc`
4. `responseGain = 0.70 + 0.20 × mSusc + 0.15 × dSusc`
5. `dA = responseGain × inputDrive − dissipation`
   - `inputDrive = eff_ext × susceptibility`
   - `dissipation = (0.015 + 0.025 × mSusc + 0.020 × dSusc) × A + 0.04 × A²`
6. `dM`: formation if `A > memoryFormationThreshold`, else forgetting only
7. `dD`: from organization×activity coupling (single-cell org fixed at 0.75)
8. `dB`: including V0-only `restingRecovery`
9. `dS`: organization build + recenter − impulse/burst loss − passive decay
10. Clamp A/M/D/B to `[0, clampMax=4]`, S to `[0, 1]`

### 3.2 Key Properties

- **Double-buffer**: all five state variables evolve simultaneously from pre-step snapshot
- **No spatial transport inside `step()`** — transport is applied by the env wrapper after `step()`
- **Clamping**: A/M/D/B to `[0, clampMax=4]`, S to `[0, 1]`
- **V0-only `restingRecovery`**: included to faithfully reproduce production behaviour

## 5. EXTERNAL INPUT PATHWAY

**How disturbances enter the system:**

- `HARVEST` action: `external_input += 0.042` (one stone break equivalent)
- `REST` action: no external input
- `MOVE_*` actions: no external input (position change only)
- `external_input` is consumed each substrate step (reset to `0.0` after the step)

## 6. SPATIAL TRANSPORT

**How substrate state spreads between chunks:**

- **Python `step()`**: No spatial transport inside the function
- **MARL env wrapper** (`_step_substrate`): applies transport after `step()`
- **Neighbour loop**: explicit von Neumann 4-neighbours: N, S, W, E
- **Production radius**: `1 + floor(v3FieldDepthRadius × D / (D + v3FieldDepthEffectK))`
- **With `v3FieldDepthRadius = 0.0`**: effective mutual radius = 1 (immediate neighbours only)
- **No D-flux, no M-flux** — only A is transported
- **Transport formula**: `conductance × (nA − A)` where conductance includes neighbour stimulus, weight, gradient boost, and symStateModifier
- **After local step**: `A = max(0, A + transport_drive)`

## 7. GATES AND THRESHOLDS

| Gate/Condition | Value | Notes |
|----------------|-------|-------|
| Memory formation threshold | `A > 0.02` (strict) | Double-buffer: pre-step A check |
| S stability gate (Java) | `A ∈ [0.08, 1]`, `M ≥ 0.03`, `D ≥ 0.05`, `burstEwma < 0.04` | Python single-cell: hardcoded `1.0` |
| S coherence gate | Java: `1/(1+disorder)` | Python single-cell: hardcoded `1.0` |
| S impulse threshold | `0.060` | `impulseLoss = sImpulseGain × max(0, impulse − threshold)²` |
| S burst rate threshold | `0.04` | `rateLoss = sBurstGain × burstExcess²` |
| Burst EWMA time constant | `τ = 5.0s` | `α = min(1, dt/τ) = 0.05` per step |

## 7. UPDATE ORDERING (Critical for Fidelity)

**Python V0_PRODUCTION Integration Order:**

1. **Player activity** → substrate impulses (every tick)
2. **Substrate integration** (every 5 ticks = 0.25s):
   a. Capture epoch boundary (freeze inputs)
   b. Compute spatial stencils from frozen neighbor states
   c. Compute all 5 derivatives simultaneously from pre-step snapshot
   c. Euler step: `X_next = clamp(X + dX × dt)`
   d. Update derived observables
3. **Interpretation & actuators** (on committed epoch)
4. **Region refresh** (every 20 ticks)
5. **Global metric recompute** (every tick)
6. **Client sync** (every 20 ticks)

**Key Property**: Double-buffer semantics — all derivatives computed from pre-step snapshot, no variable updated before all derivatives are computed.

## 7. INITIAL CONDITIONS

- All five variables (`A, M, D, B, S`) initialized to `0.0`
- `resource` initialized to `initial_resource` (default `100.0`)
- `external_input` initialized to `0.0`
- Seed-based initialization available via `make_utd_env(seed=N)`

## 8. DETERMINISM

- The system is **deterministic** given identical initial conditions and action sequences
- Identical runs produce identical results (not independent samples)

## 8. GIT AND SOURCE INVENTORY

- **Git commit**: `78c0776fe36ce736ce27bc8e64c326c9a2dda605`
- **Working tree**: Clean (no modifications to production files)
- **Production source files**: UNTOUCHED
- **All new scripts in**: `simulation_lab/mathSim/SUBSTRATE_EVOLUTION_INVESTIGATION/`

