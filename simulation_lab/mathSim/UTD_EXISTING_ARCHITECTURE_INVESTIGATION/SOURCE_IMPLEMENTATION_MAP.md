# SOURCE IMPLEMENTATION MAP — Existing UTD Architecture

**Commit**: `78c0776`  
**Scope**: Frozen Python V0_PRODUCTION (executable) + Java Fabric (source inspection)  
**Policy**: Production files are read-only for this investigation.

---

## 1. Implementation layers (do not conflate)

| Layer | Path | Role in this investigation |
|-------|------|----------------------------|
| Mathematical formulation | Documented in `PRODUCTION_EQUATIONS_EXTRACTED.md` / Java `FieldDerivative` | Theory + production contract |
| Python V0 reference / MARL | `simulation_lab/utd_substrate_sim.py` + `simulation_lab/mathSim/utd_marl_env.py` | **Authoritative executable** for experiments |
| Java / Fabric production | `src/main/java/com/utdmod/tension/` | Parity inspection; runtime not assumed available |

Freeze declaration: `simulation_lab/mathSim/MARL_SIMULATOR_FREEZE.md`.

---

## 2. Five variables and auxiliary state

| Symbol | Python field | Java field | Notes |
|--------|--------------|------------|-------|
| A | `ChunkState.A` | `activation` | Short-term excitation |
| M | `ChunkState.M` | `memory` | Sustained above-threshold record |
| D | `ChunkState.D` | `fieldDepth` | Slow structural consolidation |
| B | `ChunkState.B` | `baseline` | Slow equilibrium |
| S | `ChunkState.S` | `structuralResistance` | Attenuates external input |
| resource | `ChunkState.resource` | *(MARL-only envelope)* | Not a UTD field variable |
| external_input | `ChunkState.external_input` | impulse / mining events | Consumed each substrate step |

Java-only timers (absent from Python `step()`): `memoryTimerSeconds`, `stabilityTimerSeconds`, `burstEwma`, `activationExposure`, `flowExposure`.

---

## 3. Python V0 transition (`utd_substrate_sim.step`)

**File**: `simulation_lab/utd_substrate_sim.py` L208–338  
**Semantics**: Single Euler step; double-buffer (all RHS from tick-start snapshot).  
**No spatial transport inside `step()`** — transport is applied by the env wrapper after `step()`.

### 3.1 Ordering inside `step()`

1. `eff_ext = external × (1 − sResistanceRho × S)` with `sResistanceRho = 0.60`
2. Susceptibilities: `M/(1+M)`, `D/(1+D)`, `B/(1+B)`
3. `dA` from attenuated external drive − dissipation (**no** transport term here)
4. `dM` formation if **pre-step** `A > memoryFormationThreshold (0.02)`, else forgetting only
5. `dD` from organization×activity coupling (single-cell org fixed at 0.75)
6. `dB` including V0-only `restingRecovery`
7. `dS` organization build + recenter − impulse/burst loss − passive decay
8. Clamp A/M/D/B to `[0, clampMax=4]`, S to `[0, 1]`

### 3.2 Critical coefficient snapshot (Python Params defaults)

| Parameter | Value | Role |
|-----------|------:|------|
| `memoryFormationThreshold` | 0.02 | M forms when pre-step A exceeds this |
| `memoryFormationGain` | 0.02 | Formation scale |
| `memoryDecayRate` | 0.0002 | Base M decay |
| `sResistanceRho` | 0.60 | S attenuates external only |
| `sImpulseThreshold` | 0.060 | Impulse damage to S |
| `sBuildGain` | 0.0015 | S organization build |
| `transportGain` | 0.08 | Used by env transport wrapper |
| `v3FieldDepthRadius` | 0.0 | Immediate neighbors only |

### 3.3 Documented Python simplifications vs Java

| Feature | Java production | Python V0 `step()` |
|---------|-----------------|--------------------|
| M formation gate | `memoryQualificationSeconds=10` + `rampSeconds=5` | **None** — immediate if A>0.02 |
| S stability timer | Continuous A∈[0.08,1], M≥0.03, D≥0.05, burst low; 120s+180s ramp | **`stabilityGate = 1.0` always** (L312) |
| S coherence gate | `1/(1+erosion)` from spatial stencils | **`coherenceGate = 1.0`** (L313) |
| Burst EWMA | Persistent `burstEwma` with τ=5s | Per-step proxy from current `external` only |
| Depth ledger exposures | `activationExposure`, `flowExposure` LP filters | Simplified single-cell coupling |
| Transport in derivative | `transportDrive` inside `computeUnified` | Applied **after** `step()` in env |

These are **not** coefficient tweaks for experiments; they are frozen implementation differences. Workstream D must treat them as parity-critical.

---

## 4. MARL environment pipeline (`UTDParallelEnv.step`)

**File**: `simulation_lab/mathSim/utd_marl_env.py` L344–426

### 4.1 Per-step execution order

1. Resolve movements (simultaneous; collision = stay)
2. Capture `pre_A`, `pre_D` at agent positions (for reward)
3. Apply HARVEST/REST → resource decrement + `external_input += impulse_magnitude` (0.042)
4. `_step_substrate()` × `substrate_ticks_per_step` (default 1)
5. `_regenerate_resources()`
6. `_compute_rewards_after_substrate()`
7. Termination checks; build observations

### 4.2 Substrate + transport wrapper (`_step_substrate`, L594–648)

For each chunk (simultaneous double-buffer):

1. Consume `external_input` → `ext`
2. `(A,M,D,B,S) = step(A,M,D,B,S, ext, params)`
3. Compute `incoming_transport` from von Neumann pairwise flux (`_compute_incoming_transport`)
4. Apply modifiers: A-sink × depth scaling
5. `A = max(0, A + transport_drive)`
6. Swap buffer (resource preserved)

**Spatial scope**: von Neumann radius 1 (`v3FieldDepthRadius=0` → max_radius=1). Flux uses A (and M/D/B in conductance), not a transported M/D copy.

### 4.3 Resource regeneration (`_regenerate_resources`, L746–755)

```
inhibition = 1 / (1 + A + D)
regen = resource_regen_rate × inhibition   # rate default 0.02
resource = min(initial_resource, resource + regen)
```

**Agent consequence**: High A and/or D slows refill of harvestable resource for a later visitor.

### 4.4 Reward components (`_compute_rewards_after_substrate`, L523–592)

```
R = resource_reward + degradation_penalty + survival_bonus + recovery_bonus
```

| Component | Formula (defaults) | Substrate coupling |
|-----------|--------------------|--------------------|
| resource | `1.0 × harvest_yield` if HARVEST | Indirect via resource stock / regen |
| degradation | `-0.5 × max(0, ΔD)` | Direct on D change |
| survival | `+0.01` | None |
| recovery | `0.3 × M` if `A < 0.01` and `M > 0.1` | Requires large M (historically hard to reach) |

### 4.5 Observations (`_get_obs`)

Local `[A,M,D,B,S,resource]` (float32) + 4 neighbors × same 6 + `[x_norm, y_norm]` → 32 dims.  
No clipping beyond float32 dtype and non-negative substrate clamps upstream.

### 4.6 Actions

`HARVEST, REST, MOVE_N/S/E/W`. Movement does not add impulse. REST adds none.

---

## 5. Candidate cross-agent pathways (pre-experiment wiring)

Directed edges that **exist in code** (verification of magnitude/utility is workstream work):

```
AgentA HARVEST
  → external_input (+0.042)
  → step(): ↑A, conditional ↑M, ↑D, ↑B, S dynamics
  → transport_drive → neighbor A
  → resource ↓; regen inhibited by A+D
  → persistent chunk state
  → AgentB observation (local/neighbor float32)
  → AgentB HARVEST/REST/MOVE
  → resource yield / ΔD penalty / recovery bonus
  → reward
```

| Pathway | Structural presence | Known prior status (to re-verify) |
|---------|---------------------|-----------------------------------|
| A/D → regen inhibition → B resource | Implemented L746–755 | Workstream A primary |
| A/D → ΔD degradation reward | Implemented L563–570 | Often tiny vs harvest reward |
| M → recovery bonus | Requires M>0.1 and A<0.01 | MILESTONE_9: M≪0.1 |
| M → susceptibility / formation feedback | In `step()` | Ablation: not causal for B reward (Outcome D) |
| S → external attenuation | In `step()` L222 | S historically ~0 under natural actions |
| Spatial A flux | Env transport | Workstream C |

---

## 6. Historical evidence anchors (not assumed true)

| Document | Claim to re-check |
|----------|-------------------|
| `MILESTONE_9/DECISIVE_M_...REPORT.md` | Outcome D; 5 vs 6 harvest; M≈2.82e-5; ablation |
| `MARL_LEARNING/MILESTONE_3..7` reports | A/D small effects; PPO no coordination |
| `MILESTONE_9/V0_MECHANISM_DIAGNOSIS.md` | Mechanism failure taxonomy |
| `PRODUCTION_EQUATIONS_EXTRACTED.md` | Java equation authority |

---

## 7. Workstream ownership of remaining map cells

| Cell | Owner |
|------|-------|
| Measured A/D→B effect sizes & dominance vs 0.042 | Workstream A |
| S gates reachability & attenuation consequence | Workstream B |
| Spatial utility at d=0,1,≥2 + delay | Workstream C |
| M reproduction, ablation semantics, Python/Java parity | Workstream D |
| Obs precision, exploitability, PPO justification | Workstream E |
| Integrated causal graph + RESULT 1–4 | Integration |

---

## 8. Source revision

See `manifests/SOURCE_REVISION.json` (commit `78c0776`, recorded 2026-12-01T14:17:55Z).
