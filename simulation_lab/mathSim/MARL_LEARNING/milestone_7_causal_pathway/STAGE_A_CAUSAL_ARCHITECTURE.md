# Stage A — Reconstruct the Complete Causal Architecture

## Overview

This stage traces the complete causal pathway from an agent's action to the environmental consequences experienced by another agent, using the authoritative V0_PRODUCTION implementation in `utd_substrate_sim.py`.

The investigation identifies **every equation and function** in which substrate variables (A, M, D, B, S) affect:
- Resource availability
- Resource regeneration
- Environmental degradation
- Environmental recovery
- Interaction outcomes
- Agent observations
- Action availability
- Reward calculations
- Other substrate variables

---

## A.1 Agent Interaction — Which Actions Modify Substrate

### A.1.1 HARVEST Action (action 0)

**Source**: `utd_marl_env.py:_apply_actions_resources()`, line 514

```python
if action == Action.HARVEST:
    # Harvest resources
    yield_amount = min(self.config.harvest_yield, chunk.resource)
    chunk.resource -= yield_amount
    agent.resources_harvested += yield_amount

    # Apply substrate impulse (disturbance)
    chunk.external_input += self.config.impulse_magnitude  # 0.042
```

**Immediate substrate effect** (via `utd_substrate_sim.py:step()`, line 222):

```python
eff_ext = external * (1.0 - p.sResistanceRho * S)  # S attenuates the impulse
```

The `external_input` becomes the `external` parameter in the `step()` function.

### A.1.2 REST Action (action 1)

**Source**: `utd_marl_env.py:_apply_actions_resources()`, lines 516–519

REST has no direct substrate impulse. It simply allows the autonomous substrate dynamics to operate during the subsequent substrate step.

### A.1.3 MOVE Actions (MOVE_N/S/E/W)

**Source**: `utd_marl_env.py:_resolve_movements()`, lines 449–485

MOVE actions change the agent's position but do not directly modify substrate variables. The agent relocates to a neighboring chunk.

---

## A.2 Substrate Evolution — For Each Variable

### A.2.1 A (Activation)

**Formation** (step() lines 233–235):

```python
inputDrive  = eff_ext * susceptibility
dissipation = (0.015 + 0.025 * mSusc + 0.020 * dSusc) * A + 0.04 * A * A
dA = responseGain * inputDrive - dissipation
```

where:
- `eff_ext = external * (1.0 - p.sResistanceRho * S)` — S attenuates the external impulse
- `susceptibility = 0.15 + 0.35 * mSusc + 0.20 * dSusc + 0.20 * bSusc` — depends on M, D, B
- `responseGain = 0.70 + 0.20 * mSusc + 0.15 * dSusc` — depends on M, D
- `mSusc = M / (1.0 + M)`, `dSusc = D / (1.0 + D)`, `bSusc = B / (1.0 + B)`

**Decay** (same lines):

```python
dissipation = (0.015 + 0.025 * mSusc + 0.020 * dSusc) * A + 0.04 * A * A
```

**Key dependencies**:
- `A` depends on `external` (agent action), `S` (structural resistance), `M`, `D`, `B` (through susceptibility and responseGain)
- `A` dissipates via `A + A²` terms
- **No transport in single-cell mode**; in multi-chunk mode, `incoming_transport` adds to A (via `_step_substrate()` line 640)

**Activation conditions**: A spikes on every HARVEST action (external_input=0.042 produces A≈0.0044 from fresh state). A decays when no input is present.

### A.2.2 M (Memory)

**Formation** (step() lines 240–245):

```python
activationDrive = max(0.0, A - p.memoryFormationThreshold)  # 0.02
if activationDrive > 0.0:
    depthMod  = 1.0 + p.memoryDepthRetentionGain * min(1.0, D / (1.0 + D))
    normDrive = activationDrive / (1.0 + activationDrive)
    formation = p.memoryFormationGain * normDrive * depthMod
    saturation = (1.0 - M / max(1e-9, p.memoryMaximum)) * formation
else:
    saturation = 0.0
```

**Decay** (step() lines 250–252):

```python
activityFF = 2.0 + 3.0 * (1.0 - min(1.0, max(0.0, A)))
decayShape  = 0.3 + 0.7 * (1.0 - (M / max(1e-9, p.memoryMaximum)) ** 2)
forgetting  = -0.4 * memory_decay_rate(D, p) * M * activityFF * decayShape
```

where `memory_decay_rate(D, p) = p.memoryDecayRate * 1.0 / (1.0 + p.memoryDepthRetentionGain * max(0.0, D))` — D slows memory decay.

**dM = saturation + forgetting**

**Key dependencies**:
- Formation requires `A > memoryFormationThreshold` (0.02) — single harvest produces A≈0.0044, **below threshold**
- Memory decay is faster when A is low (activity-forgetting factor)
- D **suppresses** memory decay (via `memory_decay_rate` denominator)
- M maximum is 2.0; saturation limits growth as M approaches maximum

**Key thresholds**: A must exceed 0.02 (sustained) for memory to form. Single harvest A≈0.0044 is insufficient.

### A.2.3 D (Depth)

**Formation** (step() lines 257–277):

```python
actGate  = A / (1.0 + A)  # A-dependent growth gate
memGate  = M / (1.0 + M)  # M-dependent gate
dynDmax  = p.depthMaximum + p.depthCapacityFromMemory * memGate  # 2.0 + 1.0 * memGate
growthF  = max(0.0, 1.0 - D / max(1e-9, dynDmax))  # growth limit

organization = 0.75  # single-cell simplification

depthGrowth  = organization * actGate * (p.v3FieldDepthGain + p.depthGrowthGain) * growthF

basePersistence = 0.2 * actGate + 0.8 * memGate
couplingD = (  0.04 * actGate * growthF
              + 0.02 * memGate * actGate * growthF
              - p.depthSelfDamping * D
              + 0.01 * bSusc * basePersistence * growthF )

depthDecay  = p.depthDecay * D  # 0.00002 * D
dD = couplingD + depthGrowth - depthDecay
```

**Key dependencies**:
- `actGate = A/(1+A)` — A must be > 0 for D growth; A≈0.0044 gives actGate≈0.0044
- `memGate = M/(1+M)` — M enhances D growth; single harvest M=0 so memGate=0
- `growthF = max(0, 1 - D/dynDmax)` — limits D growth as D approaches dynDmax
- `organization = 0.75` (single-cell) — constant; in multi-cell would depend on neighbors
- `depthGrowth = 0.75 * actGate * (v3FieldDepthGain + depthGrowthGain) * growthF`
  - v3FieldDepthGain = 0.005, depthGrowthGain = 0.04 → sum = 0.045
- `couplingD` includes depth self-damping (`-p.depthSelfDamping * D` = -0.0001*D) and baseline coupling terms

**Key thresholds**:
- D grows from any A > 0 (actGate > 0), but growth is very small when A is small
- M enhances D growth via memGate and basePersistence; single harvest M=0 eliminates this pathway

### A.2.4 B (Baseline)

**Formation** (step() lines 279–291):

```python
couplingIn = 0.05 * (A / (1.0 + A)) + 0.02 * mSusc + 0.01 * dSusc  # constant input
decayB     = -p.baselineRelaxation * B  # -0.0005 * B

# restingRecovery: present in V0_PRODUCTION only
if p.variant == "V0_PRODUCTION":
    restingOrgGate  = min(1.0, (mSusc + dSusc) * 0.5)  # requires M or D
    restingRecovery = p.baselineResting * (1.0 - B) * restingOrgGate  # 0.02 * (1-B) * restingOrgGate
else:
    restingRecovery = 0.0

dB = couplingIn - 0.03 * B + decayB + restingRecovery
```

**Key dependencies**:
- `couplingIn` depends on A (via actGate), M (via mSusc), D (via dSusc)
- `decayB = -baselineRelaxation * B` — slow decay toward 0
- `restingRecovery` (V0_PRODUCTION only) — requires M or D to be elevated; `(1-B)` pulls B toward 1; `restingOrgGate = min(1, (mSusc+dSusc)*0.5)`
- Without M+D elevation, restingRecovery = 0

**Key thresholds**: restingRecovery requires mSusc + dSusc > 0, i.e., M > 0 or D > 0. Single harvest: A≈0.0044 gives mSusc≈0.0044, D=0 → restingOrgGate = min(1, 0.0044*0.5) ≈ 0.0022, but B starts at 0 so restingRecovery = 0.02 * 1 * 0.0022 ≈ 4.4×10⁻⁵ per tick (very small).

### A.2.5 S (Structural Resistance)

**Formation** (step() lines 293–325):

```python
organisation = min(mSusc, dSusc)  # requires BOTH M and D to be elevated

# Impulse damage: loss ∝ max(0, external - sImpulseThreshold)²
impulseExcess = max(0.0, external - p.sImpulseThreshold)  # 0.042 - 0.06 = 0 (below threshold)
impulseLoss = p.sImpulseGain * impulseExcess * impulseExcess  # = 0 for single break

# Burst EWMA damage
burstExcess = max(0.0, external - p.sBurstRateThreshold)  # 0.042 - 0.04 = 0.002
rateLoss = p.sBurstGain * burstExcess * burstExcess  # 1.5 * 0.002² = 6×10⁻⁶

# Organization build requires stability and coherence gates
stabilityGate = 1.0  # assumed stable
coherenceGate = 1.0  # assumed no disorder

organizationBuild = (p.sBuildGain * organisation * stabilityGate * coherenceGate * (1.0 - S))  # 0.0015 * organisation * 1 * 1 * (1-S)

# Passive recenter toward sNeutral (0.5)
recenter = -(S - p.sNeutral) * p.sRecenterRate  # -(S - 0.5) * 1.1574×10⁻⁵

sDecay = p.sDecayRate * S  # 5×10⁻⁵ * S

dS = organizationBuild + recenter - impulseLoss - rateLoss - sDecay
```

**Key dependencies**:
- `organisation = min(mSusc, dSusc)` — **requires both M and D to be elevated**. Single harvest: M=0, D≈0 → organisation = 0.
- `impulseLoss` — single break external=0.042 < sImpulseThreshold=0.06, so impulseExcess=0 → impulseLoss=0
- `rateLoss` — very small for single break (0.002 excess → 6×10⁻⁶)
- `organizationBuild` — organisation=0 from single harvest → organizationBuild=0
- `recenter` — pulls S toward sNeutral=0.5; from S=0, recenter = -(-0.5) * 1.1574×10⁻⁵ = 5.787×10⁻⁶ per tick (very slow)
- `sDecay` — passive decay; from S=0, sDecay=0

**Key thresholds**: 
- organisation requires mSusc > 0 AND dSusc > 0, i.e., M > 0 AND D > 0. Single harvest doesn't trigger this.
- impulseLoss only activates when external > sImpulseThreshold (0.06); single break 0.042 is below this.

---

## A.3 Downstream Coupling — How Substrate Variables Affect Agent Outcomes

This is the critical section identifying every pathway from substrate variables to agent-observable outcomes.

### A.3.1 Resource Availability

**Source**: `utd_marl_env.py:_regenerate_resources()`, lines 746–755

```python
def _regenerate_resources(self):
    w, h = self.config.grid_size
    for y in range(h):
        for x in range(w):
            chunk = self.chunks[y, x]
            # Resource regeneration inhibited by high activation/depth
            inhibition = 1.0 / (1.0 + chunk.A + chunk.D)
            regen = self.config.resource_regen_rate * inhibition  # 0.02 * inhibition
            chunk.resource = min(self.config.initial_resource, chunk.resource + regen)
```

**Downstream coupling**: A and D **inhibit** resource regeneration.
- `inhibition = 1.0 / (1.0 + A + D)` — higher A or D reduces regen rate
- `resource_regen_rate = 0.02` per tick
- This is the **primary pathway** by which substrate state affects future resource availability

**Effect**: After a harvest, A and D are elevated → resource regeneration is suppressed. This is a **functional downstream coupling**.

### A.3.2 Resource Regeneration (per-tick)

Same as A.3.1 — each tick, chunk.resource increases by `0.02 / (1.0 + A + D)`, capped at initial_resource=100.0.

### A.3.3 Environmental Degradation

**Source**: `utd_marl_env.py:_compute_rewards_after_substrate()`, lines 523–592

```python
delta_D = chunk.D - pre_D.get(agent_id, 0.0)
degradation = max(0.0, delta_D)
degradation_penalty = reward_degradation * degradation  # -0.5 * degradation
```

**Downstream coupling**: D directly affects the **degradation penalty** in the reward function.

- `degradation = max(0.0, D_post - D_pre)` — only positive D changes count
- `reward_degradation = -0.5` — penalty for degradation
- Recorded in `info['degradation']` and `info['degradation_delta_D']`

**Effect**: If Agent A's prior actions increased D, and Agent B's subsequent action further increases D, Agent B incurs a degradation penalty. This is a **functional downstream coupling**.

### A.3.4 Environmental Recovery

**Source**: `utd_marl_env.py:_compute_rewards_after_substrate()`, lines 582–584

```python
recovery_bonus = 0.0
if chunk.A < 0.01 and chunk.M > 0.1:
    recovery_bonus = reward_recovery * chunk.M  # 0.3 * chunk.M
```

**Downstream coupling**: Recovery bonus requires A < 0.01 AND M > 0.1.

- `recovery_bonus = reward_recovery * M = 0.3 * M`
- This pathway is **inactive** unless both conditions are met
- Single harvest: A≈0.0044 (above 0.01? No, 0.0044 < 0.01) but M=0 (below 0.1) → no recovery bonus
- Multi-harvest scenario: if A stays above 0.01 and M forms above 0.1, recovery bonus activates

**Effect**: This is a **conditional functional coupling** — it exists in the code but requires specific substrate states that are not reached under typical single-agent, short-episode conditions.

### A.3.5 Reward Calculation

**Full reward** (step() lines 587–592):

```python
self.rewards[agent_id] = (
    resource_reward
    + degradation_penalty
    + survival_bonus
    + recovery_bonus
)
```

where:
- `resource_reward = reward_resource * harvest_amount` = 1.0 * min(10.0, chunk.resource)
- `degradation_penalty = reward_degradation * max(0, delta_D)` = -0.5 * max(0, D_post - D_pre)
- `survival_bonus = reward_survival` = 0.01
- `recovery_bonus` = 0.3 * M (if A < 0.01 and M > 0.1), else 0

**Downstream coupling summary**: The reward function couples A, M, D to the agent's total reward through three pathways:
1. Resource amount (direct, via harvest)
2. Degradation penalty (via D change)
3. Recovery bonus (via M, conditional on A < 0.01)

### A.3.6 Agent Observations

**Source**: `utd_marl_env.py:_get_obs()`, lines 772–796

Each agent observes:

```
Local chunk: [A, M, D, B, S, resource] (6 values)
4 von Neumann neighbors: each [A, M, D, B, S, resource] (24 values)
Normalized position: [x_norm, y_norm] (2 values)
```

**Total**: 32 dimensions (with neighbors) or 8 (without)

**Downstream coupling**: All five substrate variables are **observably available** to agents. However:

**Important distinction**: Observability ≠ functional influence. An agent can observe A, M, D, B, S but the **transition dynamics** may not depend on them in ways that change the agent's action outcomes. The observation space provides information, but whether that information *functionally* affects the next agent's behavior depends on the policy and the transition function.

**Key observation**: The local chunk state (A, M, D, B, S, resource) is always included in the observation. Neighbor states are included if `include_neighbors=True` (default).

### A.3.6 Action Availability

**Source**: `utd_marl_env.py:step()`, action resolution

Actions available per agent: HARVEST (0), REST (1), MOVE_N (2), MOVE_S (3), MOVE_E (4), MOVE_W (5). No actions are disabled based on substrate state. All 6 actions are always available in the discrete action space.

**Downstream coupling**: **None**. Substrate state does not affect which actions are available to an agent.

### A.3.7 Other Substrate Variables

- A → affects M (formation threshold), D (via actGate), B (via couplingIn), S (via organisation, but requires M+D)
- M → affects A (susceptibility, responseGain), D (via memGate, basePersistence), S (via organisation, requires D), resource regen (indirect via inhibition 1/(1+A+D))
- D → affects A (susceptibility, responseGain), M (decay rate), B (via dSusc, restingOrgGate), S (via organisation, requires M), resource regen (via inhibition 1/(1+A+D)), degradation penalty (direct)
- B → affects A (susceptibility, responseGain), M (activityFF), D (via basePersistence in couplingD), S (via restingOrgGate in dB), resource regen (indirect)
- S → affects A (via eff_ext = external * (1 - sResistanceRho * S)), impulse damage (S appears in organizationBuild but multiplies (1-S)), resource regen (indirect)

---

## A.4 Agent Observation and Action — Tracing State to Outcomes

### A.4.1 From Environmental State to Observation

1. Environment resets → all chunks start at A=M=D=B=S=0, resource=100
2. Agent performs HARVEST → external_input += 0.042 → step() updates A, M, D, B, S, resource
3. Agent's `_get_obs()` returns local chunk [A, M, D, B, S, resource] + neighbors + position
4. Policy receives observation and selects action

**Key observation**: The observation includes all five substrate variables **plus resource**. The policy can in principle use this information to select different actions.

### A.4.2 From Observation to Action

- Policy maps observation → action from {0,1,2,3,4,5}
- No actions are disabled by substrate state
- HARVEST extracts resources and adds external_input=0.042
- REST allows autonomous dynamics
- MOVE changes position

**Key finding**: No action is forbidden or automatically selected based on substrate state. The policy has complete freedom to choose any of the 6 actions regardless of the observed substrate state.

### A.4.3 From Action to Environmental Transition

- HARVEST: `external_input=0.042` → step() updates all 5 variables → resource decremented
- REST: `external=0.0` → step() updates all 5 variables via autonomous dynamics
- MOVE: position changes, no substrate direct effect

**Key finding**: The transition function `step()` always runs with the same structure regardless of observed state. The specific parameter updates differ based on current A, M, D, B, S, external, but the functional form is always the same.

---

## A.5 Complete Causal Dependency Diagram

```mermaid
graph TD
    H[Agent HARVEST Action] -->|external_input += 0.042| A1[Chunk: external_input]
    A1 -->|step() executes| A2[A: Activation]
    A1 -->|step() executes| M2[M: Memory]
    A1 -->|step() executes| D2[D: Depth]
    A1 -->|step() executes| B2[B: Baseline]
    A1 -->|step() executes| S2[S: Structural Resistance]
    
    %% A pathway
    A2 -->|inhibition = 1/(1+A+D)| R1[Resource Regeneration]
    A2 -->|delta_D in reward| R2[Degradation Penalty]
    A2 -->|A<0.01 ∧ M>0.1| R3[Recovery Bonus]
    A2 -->|observation| O1[Agent Observation]
    
    M2 -->|memory_decay_rate denominator| M2[M: Memory (decay)]
    M2 -->|mSusc in susceptibility| A2[A: Susceptibility]
    M2 -->|memGate in D growth| D2[D: Depth Growth]
    M2 -->|basePersistence in couplingD| D2[D: CouplingD]
    M2 -->|restingOrgGate in dB| B2[B: dB]
    M2 -->|observation| O1
    
    D2 -->|growthF = max(0,1-D/dynDmax)| D2[D: Growth Limit]
    D2 -->|susceptibility + responseGain| A2[A: Susceptibility & Gain]
    D2 -->|mSusc in susceptibility| A2[A: Susceptibility]
    D2 -->|dSusc in susceptibility| A2[A: Susceptibility]
    D2 -->|bSusc in couplingD| D2[D: CouplingD]
    D2 -->|inhibition = 1/(1+A+D)| R1[Resource Regeneration]
    D2 -->|delta_D in reward| R2[Degradation Penalty]
    D2 -->|observation| O1
    
    B2 -->|couplingIn| B2[B: Baseline drift]
    B2 -->|mSusc in susceptibility| A2[A: Susceptibility]
    B2 -->|dSusc in susceptibility| A2[A: Susceptibility]
    B2 -->|restingOrgGate| B2[B: restingRecovery]
    B2 -->|observation| O1
    
    S2 -->|eff_ext = external*(1-sResistanceRho*S)| A2[A: Attenuated Input]
    S2 -->|impulseLoss| S2[S: Impulse Damage]
    S2 -->|organizationBuild| S2[S: Structural Growth]
    S2 -->|recenter| S2[S: Recentering toward 0.5]
    S2 -->|observation| O1
    
    R1 -->|regen = 0.02/(1+A+D)| R2[Resource Availability Next Tick]
    R3 -->|reward_bonus = 0.3*M| R4[Total Reward]
    
    O1 -->|policy selects| A3[Agent Next Action]
    A3 -->|HARVEST/REST/MOVE| H
    
    %% Cross-agent pathway (the key question)
    T1[Treatment: Agent A modifies substrate] -->|persistent substrate state| T2[Substate Persists]
    T2 -->|downstream couplings| T3[Agent B Observations/Outcomes]
    C1[Control: Agent A does not modify] -->|identical initial conditions| C2[Substate Unmodified]
    C2 -->|downstream couplings| C3[Agent B Observations/Outcomes]
    T3 -->|treatment-control difference| TD[Treatment-Difference]
    C3 -->|treatment-control difference| CD[Control-Difference]
    TD -.->|difference=0?| CD
```

**Key pathways identified**:

1. **A → Resource Regeneration (R1)**: A and D inhibit resource regen via `inhibition = 1/(1+A+D)`. **Functional** — actively modulates resource availability.

2. **A → Degradation Penalty (R2)**: D change incurs -0.5 penalty. **Functional** — directly affects reward.

3. **M → Recovery Bonus (R3)**: Requires A<0.01 ∧ M>0.1. **Conditional** — pathway exists but threshold not met in typical single-agent short-episode conditions.

4. **D → Degradation Penalty (R2)**: Same pathway, D-dependent.

5. **S → A Attenuation**: S reduces effective external input via `eff_ext = external*(1-0.6*S)`. **Functional** — but S stays at 0 after single harvest (organisation requires M+D).

6. **Cross-agent pathway** (the central question): Agent A's modifications → persistent substrate state → Agent B's observations/outcomes. **This is what Stage C–D investigated and found zero treatment-control difference for.**

**Missing/ineffective pathways for cross-agent influence**:

- **S → eff_ext attenuation**: Requires S > 0, which requires M > 0 AND D > 0 (organisation = min(mSusc, dSusc)). Single harvest doesn't trigger this.
- **M → memory formation**: Requires A > 0.02 sustained. Single harvest A≈0.0044 is below threshold.
- **D → depth growth affecting subsequent agent**: D does grow (e.g., 0.0113 after 50 rests in Stage B), but this doesn't translate to Agent B's outcomes because:
  - The new harvest's external_input=0.042 dominates the step() dynamics
  - A_spike≈0.0044 is produced regardless of prior D
  - The retention law `exp(-M)*exp(-0.3*D)` with D=0.0113 gives only ~0.9966 readiness reduction — too small to affect outcomes
- **R3 (recovery bonus)**: Requires A<0.01 ∧ M>0.1, not met in typical conditions.

**Structural disconnection**: The primary reason for the Milestone 6 negative result is that the persistent substrate modifications (A, D, B, S) do not functionally influence Agent B's outcomes through any active downstream coupling under the tested conditions. The new agent's HARVEST action dominates the substrate step, and the prior state's influence is below measurement resolution.

---

## A.6 Summary of Causal Architecture

| From Variable | To Variable/Outcome | Pathway | Status |
|---|---|---|---|
| A → Resource Regeneration | inhibition = 1/(1+A+D) | Functional | Active; modulates resource availability |
| A → Degradation Penalty | degradation = max(0, delta_D) | Functional | Affects reward; D-change-dependent |
| A → Susceptibility/ResponseGain | susceptibility, responseGain | Functional | Modulates how strongly future inputs affect A |
| M → Memory Decay Rate | memory_decay_rate = decay * 1/(1+memDepthRetentionGain*D) | Functional | D suppresses memory decay |
| M → D Growth | memGate in dynDmax, basePersistence | Functional | M enhances D growth; single harvest M=0 |
| M → Recovery Bonus | A<0.01 ∧ M>0.1 → 0.3*M | Conditional | Pathway exists but threshold not met typically |
| D → Resource Regeneration | inhibition = 1/(1+A+D) | Functional | Actively modulates resource availability |
| D → Degradation Penalty | degradation = max(0, delta_D) | Functional | Affects reward |
| D → A Susceptibility/ResponseGain | in susceptibility, responseGain formulas | Functional | Modulates A dynamics |
| D → Depth Growth | growthF, depthGrowth | Functional | D growth limited by growthF |
| S → A Attenuation | eff_ext = external*(1-0.6*S) | Functional | Requires S>0; single harvest S≈0 |
| S → Organization Build | org = min(mSusc, dSusc) * sBuildGain * (1-S) | Functional | Requires M+D elevation; single harvest org=0 |
| Cross-agent (A→B) | Persistent substrate → B outcomes | Investigated | **Zero treatment-control difference** (Milestone 6) |

**Final assessment**: The V0_PRODUCTION implementation contains all the mathematical machinery for cross-agent influence through persistent substrate modifications. However, under the Milestone 6 experimental conditions (single or few harvests, moderate separation periods, deterministic scripted actions), the downstream couplings either:
1. Are structurally inactive (S organisation requires M+D; memory formation requires A>0.02)
2. Are too weak to affect measurable outcomes (S attenuation with small D; retention law reduction ~0.1-0.3%)
3. Are dominated by the new agent's own action (HARVEST's external_input=0.042 produces A≈0.0044 from any starting state)

The causal pathway from one agent's modification to another agent's observable outcomes **terminates** at the point where the new agent's action re-initializes the substrate dynamics from a state where the prior modifications' influence is below the effective threshold.