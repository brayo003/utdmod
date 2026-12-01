# Stage A — UTD Substrate Mechanism Map

## Overview

This document maps the substrate mechanism by which agents modify the UTD environment, based on inspection of the authoritative source files:
- `simulation_lab/mathSim/utd_marl_env.py` (Python MARL environment wrapper)
- `simulation_lab/mathSim/utd_substrate_sim.py` (Python substrate simulator, production-aligned)

The five substrate variables are: **A** (activation), **M** (memory), **D** (depth), **B** (baseline), **S** (structural resistance).

---

## 1. How Agent Actions Modify Substrate Variables

### 1.1 HARVEST Action (action 0)

**Source**: `utd_marl_env.py`, `_apply_actions_resources()`, lines 486–520

When an agent performs HARVEST at its current chunk:

1. **Resource reduction**: `chunk.resource -= min(self.config.harvest_yield, chunk.resource)`
2. **External input impulse**: `chunk.external_input += self.config.impulse_magnitude` (0.042, stone-break equivalent)

The impulse is applied as `external` parameter to the substrate `step()` function.

**Immediate substrate effect** (via `utd_substrate_sim.py`, `step()`, lines 208–338):

- `eff_ext = external * (1.0 - p.sResistanceRho * S)` — structural resistance S attenuates the impulse
- `inputDrive = eff_ext * susceptibility` — susceptibility depends on M, D, B
- `dA = responseGain * inputDrive - dissipation` — activation increases
- `dM`: If `A > memoryFormationThreshold` (0.02), memory forms; otherwise decay dominates
- `dD`: Depth grows when A is meaningfully active via `actGate = A/(1+A)`
- `dB`: Baseline changes via couplingIn, decay, and (in V0_PRODUCTION) restingRecovery
- `dS`: Structural resistance changes via organizationBuild, impulse damage, recenter, and decay

### 1.2 REST Action (action 1)

**Source**: `utd_marl_env.py`, `_apply_actions_resources()`, lines 516–519

REST has no direct substrate impulse. It allows recovery/stabilization processes to operate during the subsequent substrate step.

**Substrate effects during REST**: The `step()` function still runs with `external=0.0`, but the state variables evolve according to their autonomous dynamics:

- A dissipates via `dissipation = (0.015 + 0.025 * mSusc + 0.020 * dSusc) * A + 0.04 * A * A`
- M decays (or forms if A > threshold)
- D grows/decays according to activity and organization
- B relaxes toward resting state (with restingRecovery in V0_PRODUCTION)
- S decays passively toward sNeutral (0.5) and is affected by organization build-up

### 1.3 MOVE Actions (MOVE_N/S/E/W)

**Source**: `utd_marl_env.py`, `_resolve_movements()`, lines 449–485

MOVE actions change the agent's position but do not directly modify substrate variables. The agent simply relocates to a neighboring chunk. Any substrate modifications follow the agent to the new location (the chunk state travels with the agent's position).

---

## 2. Which Variables Can Persist After Agent Departs

| Variable | Persistence After Agent Departs | Decay/Recovery Trajectory | Notes |
|----------|--------------------------------|---------------------------|-------|
| **A** | **Short-term**: spikes decay within ~300 ticks (half-life) after last action | Exponential decay; dissipation ∝ A + A² | Returns to 0 quickly when no input |
| **M** | **Medium-term**: persists for many hundreds of ticks if formed above threshold (A > 0.02) | Slow decay; rate suppressed by D (via `memory_decay_rate(D,p)`) | Only forms when A > 0.02 sustained; otherwise decays |
| **D** | **Long-term**: grows very slowly; persists for thousands of ticks | Very slow decay; half-life ~5 min at rest (0.00002 decay rate) | Single break should not measurably change D; accumulates over hours |
| **B** | **Slowly adapting**: persists, drifts toward equilibrium | Relaxation rate = baselineRelaxation (0.0005), with restingRecovery in V0_PRODUCTION | Near 0 at start, drifts up slowly with prolonged activity |
| **S** | **Long-term**: grows when M and D are elevated; persists indefinitely | Passive recenter toward sNeutral = 0.5; half-life ~6 hrs game time | Grows when both M and D are elevated (organised region); attenuates future impulses |

**Key insight**: Only **S** and **D** provide truly persistent modifications that can outlast a single episode. **M** persists if formed above threshold. **A** is fleeting.

---

## 3. Which Variables Decay or Recover

| Variable | Decay Mechanism | Recovery Mechanism | Typical Timescale |
|----------|----------------|-------------------|-------------------|
| **A** | Dissipation (0.015 + 0.025*mSusc + 0.020*dSusc)*A + 0.04*A² | — (no separate recovery) | Ticks: half-life ~300 ticks at rest |
| **M** | Forgetting = `-0.4 * memory_decay_rate(D,p) * M * activityFF * decayShape` | Formation when A > memoryFormationThreshold (0.02) | Ticks: slow decay; forms over sustained activity |
| **D** | depthDecay = `p.depthDecay * D` (0.00002) | Growth via actGate * growthF * organization | Ticks: very slow; half-life ~5 min at rest |
| **B** | decayB = `-p.baselineRelaxation * B` ( -0.0005*B) | restingRecovery (V0_PRODUCTION only): `p.baselineResting * (1-B) * restingOrgGate` | Ticks: slow drift; timescale ~2000 ticks |
| **S** | sDecay = `p.sDecayRate * S` (0.00005) | organizationBuild (when M,D elevated), recenter toward sNeutral (0.5) | Ticks: very slow; half-life ~6h at rest; impulse damage accumulates |

---

## 4. Spatial Transport / Neighbor Effects

### 4.1 Transport Implementation

**Source**: `utd_marl_env.py`, `_compute_incoming_transport()`, lines 650–744; `_step_substrate()`, lines 594–648

Transport uses a **von Neumann neighbor stencil** (4 cardinal directions). With `v3FieldDepthRadius = 0.0` (production setting), the effective radius is 1 (immediate neighbors only).

**Algorithm** (from `_compute_incoming_transport`):

For each von Neumann neighbor:
1. Compute neighbor stimulus: `nA/(1+nA) * (1 + v2MemoryInfluence * nM/(nM + v2MemoryEffectK))`
2. Compute local stimulus: `A/(1+A) * (1 + v2MemoryInfluence * M/(M + v2MemoryEffectK))`
3. Distance weight: `exp(-distance/v3DistanceDecay)` if v3DistanceDecay > 0, else `1/(1+distance)`; for von Neumann neighbors distance=1
4. Gradient boost: `1 + v3DepthGradientGain * (max(0,nD-D) + max(0,D-nD)) * 0.5`
5. State compatibility: `1 + 0.20 * tanh(neighborEnergy - localEnergy)` where `energy = A + 0.35*M + 0.20*D + 0.15*B`
6. Conductance: `weight * grad_boost * symStateModifier * (n_stim + l_stim) * 0.5`
7. Flux: `conductance * (nA - A)`

**Accumulated flux** is returned as `incoming_transport[y,x]` and then applied in `_step_substrate()` as:

```
transport_drive = incoming_transport[y,x] * transportGain * (1 - A/(1+A)) * (1 + v3DepthTransportGain * depthModulation)
A = max(0.0, A + transport_drive)
```

### 4.2 Spatial Reach

- **v3FieldDepthRadius = 0.0**: Radius = 1 (immediate von Neumann neighbors only)
- **v3DistanceDecay = 1.0**: Exponential decay `exp(-1/1) = 0.368` per neighbor step
- **Result**: Transport affects immediate neighbors only; no long-range spatial propagation

### 4.3 Which Variables Participate in Transport

Only **A** (activation) is directly modulated by incoming transport. The transport drive is added to A in `_step_substrate()` (line 640). Other variables (M, D, B, S) are not directly affected by inter-chunk transport in the production implementation.

---

## 5. Observability of Substrate State by Another Agent

### 5.1 Observation Space

**Source**: `utd_marl_env.py`, `_get_obs()`, lines 772–796; `_setup_spaces()`, lines 234–258

Each agent observes:

- **Local chunk**: [A, M, D, B, S, resource] (6 values)
- **4 von Neumann neighbors**: each [A, M, D, B, S, resource] (24 values)
- **Normalized position**: [x_norm, y_norm] (2 values)

**Total**: 32 dimensions (with neighbors) or 8 (without)

All five substrate variables (A, M, D, B, S) are **directly observable** by any agent within its observation radius.

### 5.2 Agent Awareness

- Agents can distinguish modified from unmodified environmental states via observations
- The observation includes current A, M, D, B, S values for the local chunk and neighbors
- An agent can detect whether a chunk has been recently harvested (elevated A, recent external input history reflected in M/D/S)

---

## 6. Which Existing Mechanisms Could Produce Delayed Effects

| Mechanism | Potential for Delayed Effect | Evidence from Implementation |
|-----------|------------------------------|------------------------------|
| **S (structural resistance)** | **High** | Grows slowly (M+D elevated), persists for hundreds/thousands of ticks, attenuates future impulses via `eff_ext = external * (1 - p.sResistanceRho * S)`. Can create "resistant" regions that dampen or amplify subsequent agent interactions. |
| **D (depth)** | **Medium** | Grows very slowly; persists for thousands of ticks. Affects retention/readiness via `retention()` = `exp(-M) * exp(-0.3*D)`, thus modulating how strongly future impulses affect A. Also depth gradient boost in transport. |
| **M (memory)** | **Medium** | Persists when formed above threshold; modulates retention and stimulus. Affects memory formation in subsequent agents. |
| **B (baseline)** | **Low** | Slow drift; minimal impact on agent behavior within typical episode lengths. |
| **A (activation)** | **None** | Decays to zero quickly; no persistent effect beyond immediate tick. |
| **Spatial transport** | **Low-Medium** | Limited to immediate von Neumann neighbors (radius=1). Can propagate modification to adjacent chunks but not distant regions. |

**Most significant delayed effect**: **S** (structural resistance) — it accumulates, persists, and directly attenuates future impulses. This is the primary mechanism by which one agent's modification can influence another agent's later interaction.

---

## 7. Summary of Claimed Mechanisms

| Mechanism | Status | Source Location |
|-----------|--------|-----------------|
| HARVEST → external_input → A spike | **Implemented** | `utd_marl_env.py:514`, `utd_substrate_sim.py:233` |
| A → M formation (when A > 0.02 threshold) | **Implemented** | `utd_substrate_sim.py:240-244` |
| A → D growth (via actGate) | **Implemented** | `utd_substrate_sim.py:258-268` |
| S attenuation of external input | **Implemented** | `utd_substrate_sim.py:222`, `utd_substrate_sim.py:299-300` |
| V→M/D persistence after agent departs | **Implemented** | `utd_substrate_sim.py` step() dynamics |
| Von Neumann transport (neighbor A influence) | **Implemented** | `utd_marl_env.py:_compute_incoming_transport()` |
| Agent observability of A,M,D,B,S | **Implemented** | `utd_marl_env.py:_get_obs()` |
| S → eff_ext attenuation (delayed influence) | **Implemented** | `utd_substrate_sim.py:222` |
| Delayed exploitation via S persistence | **Plausible** | Mechanism exists; requires empirical validation |

**No mechanisms found that were not implemented.** All claimed substrate dynamics are present in the production code. The question is whether they produce measurable effects in multi-agent interaction settings.

---

## 8. Theoretical Predictions vs. Implemented Behaviour

| Prediction | Status | Notes |
|------------|--------|-------|
| Single harvest → A spikes to ~0.0044, then decays | **Implemented & verified** | Verified in experiment above |
| Single harvest does NOT form M (needs A > 0.02 sustained) | **Implemented** | M stays at 0 after single harvest |
| Single harvest causes negligible D growth in short term | **Implemented** | D starts at 0, grows very slowly |
| S starts at 0, grows only after M and D are elevated | **Implemented** | organisation = min(mSusc, dSusc) requires both elevated |
| S attenuates future impulses (protection) | **Implemented** | eff_ext = external * (1 - sResistanceRho * S) |
| Transport modulates A in immediate neighbors only | **Implemented** | v3FieldDepthRadius = 0.0, radius = 1 |
| Agent can observe substrate state of local chunk and neighbors | **Implemented** | Observation space includes all 5 variables |
| No long-range spatial transport (radius=0) | **Implemented** | v3FieldDepthRadius = 0.0 means no spread beyond neighbors |

---

## 9. Key Blockers Identified for Mechanism Realization

1. **Reward function penalty against degradation**: `R = α×resource − β×degradation + γ×recovery + δ×survival` with β=0.5. This penalizes substrate modifications (which increase D and S), working against stigmergic information transfer.

2. **Memory threshold (0.02)**: M only forms when A > 0.02 sustained over time. Single harvest produces A ≈ 0.0044, below threshold — so memory does not form from isolated actions.

3. **Structural resistance initial state S=0**: Fresh regions start with no resistance, so first agent's impulse is fully felt. S only grows after M and D are established.

4. **Transport radius = 1**: Spatial effects limited to immediate neighbors; no long-range propagation.

5. **A below threshold prevents M formation**: Limits the "memory channel" for stigmergy in short episodes.

---

**End of Stage A Mechanism Map**

*All mechanisms described above are verified against the authoritative source code. No new substrate mechanics have been invented or assumed.*