# UTD Substrate — Pure Mathematical Specification

This document describes the mathematics of the Unified Tension Dynamics substrate engine
extracted from its Minecraft implementation. Nothing here is game-engine specific. The
substrate is a continuously integrated dynamical field defined over a spatial grid of cells.
Each cell is an independent integrator coupled to its neighbours through a transport kernel.

---

## 1. State Variables

Each cell carries five independently evolved state variables and five history auxiliaries.

### 1.1 Primary State

| Symbol | Name                  | Range        | Role |
|--------|-----------------------|--------------|------|
| A      | Activation            | [0, A_max]   | Short-term excitation. Driven by external input, dissipated nonlinearly. |
| M      | Memory                | [0, M_max]   | Retained disturbance history. Forms only after sustained activation. |
| D      | Field Depth           | [0, D_max(M)]| Structural legacy ledger. Accumulates slowly, erodes via disorder. |
| B      | Baseline              | [0, A_max]   | Local equilibrium estimator. Tracks the persistent activity level. |
| S      | Structural Resistance | [0, 1]       | Organisation-dependent field consolidation. Neutral at S₀ ≈ 0.5. |

Transport T is not an independently evolved ODE. At each step it is assigned to the
incoming spatial flux computed by the transport kernel (see §4).

### 1.2 History Auxiliaries (persisted)

| Symbol       | Name                    | Role |
|--------------|-------------------------|------|
| τ_M          | Memory qualification timer (s) | Continuous time A has been ≥ θ_M. Resets on dropout. Gates memory formation. |
| τ_S          | Stability timer (s)     | Continuous time the stability condition holds. Gates S build. |
| ε_burst      | Burst EWMA              | Exponentially weighted moving average of discrete impulse magnitude. Damages S. |
| E_A          | Activation exposure     | Low-pass filtered A history. Feeds the depth ledger. |
| E_flow       | Flow exposure           | Low-pass filtered absolute transport throughput. Feeds the depth ledger. |

---

## 2. Integration

The field is advanced by explicit Euler steps of fixed size Δt (seconds).

For each cell at each step:

```
X(t + Δt) = clamp( X(t) + dX · Δt, X_min, X_max )
```

The five derivatives (dA, dM, dD, dB, dS) are computed simultaneously from the
state at time t before any update is written back (gather-then-apply pattern).

---

## 3. Field Derivative Equations

### 3.1 Shared susceptibility terms

```
σ_M = M / (1 + M)
σ_D = D / (1 + D)
σ_B = B / (1 + B)
```

### 3.2 Activation (A)

External input is attenuated by structural resistance before entering the field:

```
U_eff = U · (1 − ρ_S · S)
```

where U is the raw external input and ρ_S is the resistance coupling coefficient.

The susceptibility of the cell to stimulation:

```
χ = 0.15 + 0.35·σ_M + 0.20·σ_D + 0.20·σ_B + k_asp · (E_asp / (1 + E_asp))
```

where E_asp is the aspect exposure (see §6).

The response gain:

```
g_R = 0.70 + 0.20·σ_M + 0.15·σ_D
```

Nonlinear dissipation:

```
Δ = (0.015 + 0.025·σ_M + 0.020·σ_D)·A + 0.04·A²
```

Transport and diffusion drive:

```
F_T = T + 0.35 · ∇²_A
```

where ∇²_A is the activation Laplacian from the spatial stencil (§5).

**Activation derivative:**

```
dA = g_R · U_eff · χ + 0.75 · F_T − Δ
```

### 3.3 Memory (M)

Memory forms only after the activation qualification timer τ_M has exceeded the
qualification threshold θ_M_qual. Formation is gated by a smooth ramp:

```
gate_M = ramp(τ_M, θ_M_qual, τ_M_ramp)

ramp(t, q, r) = 0              if t < q
              = min(1, (t−q)/r) otherwise
```

Formation rate (before gate and saturation):

```
F_M_raw = k_Mf · max(0, A − θ_M) / (1 + max(0, A − θ_M))
        · (1 + k_MdR · min(1, D/(1+D)))
```

Peak-structure modulation from the activation Laplacian (peaks form memory faster):

```
p = max(0, −∇²_A) / (0.1 + |∇²_A|)
```

Saturation ceiling (logistic):

```
formation = F_M_raw · (0.30 + 0.70·p) · gate_M · (1 − M/M_max)
```

Depth-modulated decay:

```
retention  = 1 / (1 + k_MdR · D)
rate_decay = k_Md · retention
shape      = 0.3 + 0.7·(1 − (M/M_max)²)
activity_f = 2.0 + 3.0·(1 − clamp(A, 0, 1))
forgetting = −0.4 · rate_decay · M · activity_f · shape
```

Spatial terms (anti-diffusion sharpens peaks; diffusion smooths):

```
anti_diff =  −0.15 · k_Mf · (A/(1+A)) · ∇²_M
diff_M    =   0.25 · k_Md_diff · ∇²_M
```

Endogenous organic forcing G_M (see §7):

**Memory derivative:**

```
dM = formation + forgetting + anti_diff + diff_M + G_M
```

### 3.4 Field Depth (D)

The depth ceiling is dynamic, expanding with memory:

```
D_max(M) = D_max_0 + k_D_cap · (M / (1 + M))
```

Growth factor (approaches zero as D → D_max):

```
φ = max(0, 1 − D / D_max(M))
```

Ledger inputs (saturating normalizations):

```
aExp_sat  = E_A / (1 + E_A)
flowNorm  = E_flow / (E_flow + 0.002)
flowSat   = flowNorm / (1 + flowNorm)
aspSat    = E_asp / (1 + E_asp)
```

Organisation term (§3.6) and baseline persistence:

```
actGate   = A / (1 + A)
memGate   = M / (1 + M)
basePers  = 0.2·actGate + 0.8·memGate
B_target_sat = B_target / (1 + B_target)
```

Positive ledger:

```
L = k_DA · aExp_sat
  + k_DM · memGate
  + k_Df · flowSat
  + k_Dasp · aspSat
  + k_Dorg · Org · actGate
  + k_DB · B_target_sat · basePers
```

Depth decay and erosion:

```
decay_D = (k_Dd + k_Dsd)·D + k_De · Erosion · D/(0.25 + D)
diff_D  = k_Ddiff · ∇²_D
```

Endogenous structural forcing G_D (see §7):

**Depth derivative:**

```
dD = L · φ − decay_D + diff_D + G_D
```

### 3.5 Baseline (B)

Local drive from current field state:

```
local_drive = k_Bloc · (w_BA·σ_A + w_BM·σ_M + w_BD·σ_D)
```

where σ_A = A/(1+A) and weights sum to 1.

Regional pull toward a persistent attractor B_target (slow):

```
regional_pull = (B_target − B) · k_Bpull
```

Decay:

```
decay_B = −k_Br · B − k_Bsd · B
```

**Baseline derivative:**

```
dB = local_drive + regional_pull + decay_B
```

### 3.6 Structural Resistance (S)

S is neutral at S₀ (neither elevated nor compromised). An undisturbed cell holds S = S₀,
not S = 1. It is not a calmness variable.

Organisation (used in both S and D):

```
Org = 0.30 · 1/(1+|∇²_A|)      (spatial coherence)
    + 0.25 · T/(1+T)             (transport efficiency)
    + 0.20 · 1/(1+|∇_A − T|)    (flow alignment)
    + 0.15 · 1/(1+|∇_A|)        (neighbourhood agreement)
    + 0.10 · 1/(1+|∇_D|)        (structural smoothness)
```

Erosion (disorder metric, used in D decay):

```
Erosion = 0.45 · min(1, |∇²_A| + |∇²_M|)
        + 0.35 · min(1, |∇_A| + |∇_M|)
        + 0.20 · min(1, |κ_A| + |κ_M|)
```

where κ denotes curvature terms from the stencil.

Stability gate for S build (requires sustained non-bursty activity within a window):

```
stable_condition: A ∈ [A_S_min, A_S_max]
               AND M ≥ M_S_min
               AND D ≥ D_S_min
               AND ε_burst < θ_burst

gate_S = ramp(τ_S, θ_S_qual, τ_S_ramp)
```

Organisation build:

```
build_S = k_Sbuild · min(σ_M, σ_D) · gate_S · coherence · (1 − S)
```

where coherence = 1/(1 + Erosion).

Passive recentring toward neutral:

```
recenter = −(S − S₀) · k_Src
```

Impulse and burst-rate damage (quadratic excess):

```
excess_imp  = max(0, U − θ_imp)
loss_imp    = k_Simp · excess_imp²

excess_rate = max(0, ε_burst − θ_burst)
loss_rate   = k_Sburst · excess_rate²
```

**Structural resistance derivative:**

```
dS = build_S + recenter − loss_imp − loss_rate
```

---

## 4. Transport Kernel

Transport redistributes activation between cells. It is non-conservative by design:
the destination capacity sink and depth scaling are intentional local modifiers.

### 4.1 Pairwise edge flux

For each neighbour j of cell i at distance d_ij:

```
stim_i = (A_i/(1+A_i)) · (1 + k_Mm · M_i/(M_i + k_Me))
stim_j = (A_j/(1+A_j)) · (1 + k_Mm · M_j/(M_j + k_Me))

weight_ij = exp(−d_ij / λ_decay)

depth_boost = 1 + k_Dg · (|D_j − D_i|) / 2

state_mod = clamp(0.20 + 0.20·σ(state_i) + 0.20·σ(state_j)
                       + 0.10·compat − 0.08·depth_fb, 0.10, 1.20)

conductance_ij = (stim_i + stim_j)/2 · weight_ij · depth_boost · state_mod

flux_ij = conductance_ij · (A_j − A_i)
```

Radius is depth-dependent; pairs only interact if d_ij ≤ min(r_i, r_j):

```
r_i = 1 + floor(R_max · D_i / (D_i + k_Dr))
```

Net pairwise incoming flux: F_pair = Σ_j flux_ij

### 4.2 Incoming transport (T)

Applied to cell i after pairwise accumulation:

```
T_i = F_pair · k_Tgain
    · (1 − A_i/(1+A_i))                (destination capacity sink)
    · (1 + k_DT · D_i/(D_i + k_Dr))    (depth scaling)
```

### 4.3 Absolute throughput (for depth ledger)

```
E_flow_raw = Σ_j |flux_ij| · k_Tgain · (1 + k_DT · depth_mod_i)
```

This is the non-cancelling traffic signal fed into the flow exposure low-pass filter.

---

## 5. Spatial Stencil

Each integration step computes gradient, Laplacian, and curvature for A, M, D, B
from the four cardinal neighbours using finite differences on the cell grid.

For variable X with cell spacing h = 1:

```
∇_X     = max(|X_E − X_W|, |X_N − X_S|) / 2        (gradient magnitude)
∇²_X    = X_E + X_W + X_N + X_S − 4·X_i              (discrete Laplacian)
κ_X     = ∇²_X / (1 + |∇_X|)                         (curvature)
```

Missing neighbours contribute zero (boundary condition: absent = neutral).

---

## 6. Aspect Modal System

Each cell accumulates contributions across K aspect channels (currently K = 6).
Each channel has an intensity I_k ∈ [0, 1] that evolves by:

```
dI_k/dt = σ(input_k) · (1 − I_k) − λ_k · I_k
```

where input_k is the per-step contribution and λ_k is a channel decay rate.

Exposure E_k is a low-pass filter of I_k.

The aspect exposure scalar fed into A and D equations is the weighted sum across
active channels. The dominant aspect is argmax_k(I_k).

---

## 7. Endogenous Ecological Coupling

An external ecological state can supply additive forcing to M and D only.
A, B, and S receive no endogenous term (explicitly excluded by design).

Given ecological variables litter L ∈ [0,1], soil maturity S_m ∈ [0,1],
tree abundance V ∈ [0,1], shrub abundance H ∈ [0,1]:

```
organic   = 0.60·L + 0.40·S_m          (organic memory forcing signal)
structure = 0.65·S_m + 0.35·min(1, V + 0.5·H)   (structural depth forcing signal)
```

Both signals are clamped to [0, 1].

The endogenous increments applied inside the derivative:

```
G_M = k_GM · organic  · (1 − M/M_max)   (bounded by logistic ceiling)
G_D = k_GD · structure · φ               (bounded by depth growth factor)
```

When no ecological state is present, G_M = G_D = 0 and the field equations are
bit-identical to the uncoupled form.

---

## 8. Derived Observables

These are computed from state on demand; they are not stored as independent variables.

### 8.1 Local tension

```
T(x) = (w_A · A/(1+A) + w_M · M/(1+M) + w_D · clamp(D/D_ref, 0, 1))
      / (w_A + w_M + w_D)
```

where D_ref is a reference depth value for normalisation.

### 8.2 Readiness

```
R = exp(−M / k_R)
```

High for untouched or recovered cells. Near zero for deeply memorised cells.

### 8.3 Destination capacity

```
C = 1 / (1 + 0.5·A)
```

### 8.4 Evidence

Smooth signal in [0,1] indicating whether any substrate history has been recorded:

```
evidence = 1 − exp(−(A + M + D + T + |B|) / ε_ref)
```

where ε_ref is a small reference magnitude. Zero for a pristine cell.

### 8.5 Convergence

Instantaneous rate-of-change stability:

```
convergence = 1 / (1 + |ΔA| + M + D)
```

---

## 9. Semantic Interpretation

After integration, each cell's state is mapped to a set of semantic signals in [0,1].
These are instantaneous (not smoothed). Signals that use neighbour state degrade
gracefully when neighbours are absent (missing neighbours contribute zero).

| Signal                  | Formula (compact) |
|-------------------------|-------------------|
| ecologicalStress        | evidence·R·0.55 + ∇·8 + (1−C)·0.25 |
| environmentalStability  | (1−R)·0.45 + evidence·(C·0.35 + conv·0.20) |
| migrationPressure       | (1−C)·0.50 + ∇·4 + R·0.20 |
| corridorStrength        | (Σ incoming + Σ outgoing transport differentials) / 4 |
| territorialPressure     | ∇·10 + A·0.25 |
| recoveryState           | (1−σ_M)·0.40 + C·0.35 + conv·0.25 |
| prosperityPotential     | M·0.35 + C·0.30 + D·0.20 + B·0.15 |
| explorationTendency     | ∇·12 + T·0.30 + A·0.15 |
| conflictTendency        | ∇·14 + R·0.30 + (T̄_nb − T)·0.20 |
| settlementTendency      | A·0.25 + M·0.25 + D·0.25 + ρ·0.25 |
| roadFormationTendency   | corr·12 + T·0.35 + A·0.15 |
| tradeTendency           | corr·10 + M·0.25 + C·0.25 |
| expansionTendency       | R·0.35 + ∇·8 + A·0.20 |
| collapseTendency        | M·0.35 + (1−C)·0.35 + R·0.30 |

Where:
- ∇ = localGradient = max(∇_A, ∇_M, ∇_D)
- conv = convergence
- T̄_nb = average transport over 3×3 neighbourhood
- ρ = localDensity = fraction of 3×3 cells with A ≥ θ_active
- corr = corridorStrength

Additional normalised output fields:

```
activation_norm  = A / (1 + A)
memory_norm      = M / (1 + M)
deepHistory      = clamp(D / D_ref, 0, 1)
resistance       = clamp(S, 0, 1)
regionalPressure = B / (1 + B)
```

---

## 10. Region Formation

Cells are grouped into spatial regions by connected-component labelling on the
active set: a cell is active when T(x) ≥ θ_active (default 0.15).

A region carries aggregate statistics derived from its member cells:
mean tension, max tension, variance, active fraction, mean depth, mean memory,
mean activation, centroid coordinates, age, and maturity.

Region identity is stable across reloads. Regions can be created, destroyed,
merged, and transition through states: DORMANT → GROWING → STRAINED → FRACTURED → ANCIENT.

Maturity is a smoothed, monotonically increasing measure of a region's age
weighted by its sustained activity level.

---

## 11. Ecological Succession State

Each cell optionally carries an ecological state that evolves independently of
the substrate but feeds back into it through the endogenous coupling (§7).

### 11.1 Stored variables

| Variable              | Range  | Meaning |
|-----------------------|--------|---------|
| stage                 | enum   | PIONEER, GRASS, SHRUB, FOREST, CLIMAX, DEGRADED, RECOVERING, HEALTHY |
| degradationProgress   | [0, 4] | Distance toward collapse |
| recoveryProgress      | [0, 4] | Distance toward recovery |
| groundDisturbance     | [0, 1] | Recent physical disturbance |
| vegetationCondition   | [0, 1] | Current vegetation health |
| regenerationPotential | [0, 1] | Capacity to recover |
| ecologicalStability   | [0, 1] | Resistance to disturbance |
| soilMaturity          | [0, 1] | Accumulated organic legacy |

### 11.2 Environmental state variables (cover partition)

| Variable         | Range  | Constraint |
|------------------|--------|------------|
| pioneer          | [0, 1] |            |
| grass            | [0, 1] |            |
| shrub            | [0, 1] |            |
| tree             | [0, 1] | pioneer + grass + shrub + tree ≤ 1 |
| nutrients        | [0, 1] |            |
| litter           | [0, 1] |            |
| habitatComplexity| [0, 1] |            |

---

## 12. What to Extract for a Pure Substrate Library

The following components can be implemented without any game engine:

1. **SubstrateState** — the five variables + history auxiliaries + derived observable methods
2. **FieldDerivative** — `computeUnified(A, M, D, B, S, stencil, U, T, params, ctx, endogenous)`
3. **SpatialStencil** — finite difference operators from a 2D grid of cells
4. **SubstrateTransport** — pairwise flux kernel + local incoming modifiers + absolute throughput
5. **ParameterSet** — all named constants, with documented units and default values
6. **FieldStepContext** — per-step computed gates and exposure values passed into the derivative
7. **EndogenousSource** — bounded (organic, structure) pair with NONE sentinel
8. **EcologicalEndogenousCoupling** — mapping from ecological state to EndogenousSource
9. **SubstrateInterpretationEngine** — semantic signal computation from state + stencil
10. **SuccessionState + EnvironmentalState** — ecological state carrier types
11. **Region aggregation logic** — connected-component labelling + statistics

Dependencies that must be removed during extraction:

- All `net.minecraft.*` imports — replace ChunkPos with a plain (int x, int z) coordinate pair
- All `ServerWorld` / `World` references — replace with an abstract grid interface
- All NBT serialization — replace with plain field accessors
- Fabric event hooks — replace with plain method calls or callbacks
- Server tick scheduling — replace with a caller-driven `step(dt)` interface

The extracted library takes as input at each step:
- A map from (x, z) → SubstrateState for all active cells
- A map from (x, z) → external input U for cells receiving perturbation this step
- A ParameterSet

And produces as output:
- An updated map of SubstrateState values
- A map of SemanticSnapshot values (optional, computed on demand)
- Region membership (optional, computed on demand)
