# Stage 5 Audit Corrections and Gate C Specification Closure

**Date:** 2026-12-23  
**Branch:** `defect-correction-baseline`  
**HEAD at audit start:** `7042bcdf4c9e490ac86000a6863cc9737349d78e`  
**Workstream:** `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/comprehensive_resolution/`  
**Audit type:** Read-only technical correction audit of `STAGE5_PREIMPLEMENTATION_AUDIT.md`  
**Permitted output:** One new file — this document

**Evidence classification:**
- `EXACT RECONSTRUCTION` — computed directly from source code + raw data, no missing variables
- `VERIFIED FROM SOURCE` — confirmed from source code
- `PARTIAL RECONSTRUCTION` — computed with stated approximations
- `INDIRECT EVIDENCE` — inferred from available arrays with stated limitations
- `NOT IDENTIFIABLE` — cannot be determined from existing records; stated reason given

---

## 1. Executive Determination

**NOT READY — SPECIFICATION ISSUES REMAIN**

The previous audit (`STAGE5_PREIMPLEMENTATION_AUDIT.md`) contained four material errors that
must be corrected before any Stage 5 implementation is authorized:

**Error 1 — Stage 4 characterization is incorrect.**  
Stage 4 OD-LGS receivers that discovered the target (RAW, M_ONLY, B_ONLY, SCALAR_RAW,
SCALAR_LOG, PRIVILEGED_TARGET_ORACLE) earned substantial recovery reward after discovery —
mean 148.22 per episode at distance 6. The previous audit correctly notes harvest reward is
zero but then states recovery reward "occurred" without quantifying it or recognizing its
magnitude. Stage 4 already demonstrated discovery **plus substrate-dependent recovery
exploitation** via the REST action. HARVEST action exploitation was absent, but recovery
exploitation was not.

**Error 2 — The oracle denominator was labelled UNRESOLVED when it is fully defined.**  
The PRIVILEGED_TARGET_ORACLE controller, already executed in Stage 4, earns a mean total
reward of 156.22 per episode (recovery 148.22, survival 8.00, harvest 0.00). This is the
scripted-oracle return. The Gate C denominator is 156.22. 50% of oracle = 78.11.
RAW/M_ONLY/B_ONLY/SCALAR_RAW already achieve 156.22 — identical to the oracle. Stage 4
already matches 100% of the oracle return.

**Error 3 — The statistical specification for Gate C is inconsistent.**  
A one-sided exact binomial test at α=0.05 against H₀: p=0.5 cannot be satisfied with N=4
seeds (4/4 gives p=0.0625). The registered "≥4 seeds" criterion is an operational minimum
count rule, not a significance test. The previous audit proposed applying a binomial test
without resolving this inconsistency. This requires a formal amendment or clarification
before implementation.

**Error 4 — The primary Stage 5 endpoint needs redefinition.**  
Given that the OD-LGS receiver already achieves 100% of oracle return (via recovery
reward), Gate C as written — "50% of scripted-oracle return" — is already met by the
existing frozen scripted controller. If the scripted controller already satisfies the
threshold, Stage 5 cannot use the same threshold to establish that **learning** produced
something new. The endpoint must be amended to target a capability the scripted controller
does not possess. The leading candidate is **harvest-action exploitation**, which requires
deliberate action selection that the scripted controller never performs.

These four corrections are documented in full below.

---

## 2. Audit Scope and Integrity Record

### 2.1 Starting git state

`VERIFIED FROM SOURCE`

```
branch:      defect-correction-baseline
HEAD:        7042bcdf4c9e490ac86000a6863cc9737349d78e
git status:  ?? simulation_lab/.../STAGE5_PREIMPLEMENTATION_AUDIT.md  (untracked only)
git diff:    (empty — no tracked modifications)
```

### 2.2 Protected-file inventory

The Stage 4 integrity manifest (`results/stage4_reproducibility_integrity_manifest.json`)
records 754 protected files with SHA-256 hashes. All were intact at the start of this audit
(verified in the previous session and not disturbed). No production source, Stage 3/4
result, raw data file, or manifest was read-write opened during this audit.

### 2.3 Permitted actions taken

- Read `multi_agent/ma_env.py` (full)
- Read `UTD_STAGE_C_CALIBRATION/scripts/faithful_marl_env.py` (full)
- Read `preflight/stage4_runner.py` (OD-LGS section)
- Read `GATE_DEFINITIONS_AND_STATISTICAL_PLAN.md` (full)
- Loaded 768 `.npz` files read-only via `numpy.load(allow_pickle=False)` to extract arrays
- Performed in-memory calculations only

---

## 3. Source-Code Reconstruction of Reward and State Transitions

`VERIFIED FROM SOURCE` — `multi_agent/ma_env.py` (MATwoAgentEnv.step, lines ~190–380) and
`UTD_STAGE_C_CALIBRATION/scripts/faithful_marl_env.py` (FaithfulMARLEnv.step).

### 3.1 Exact step execution order

Both `MATwoAgentEnv.step` and `FaithfulMARLEnv.step` follow this exact sequence:

1. **Movement resolution** — proposed positions computed from actions; collision rule applied
   (if two agents propose the same destination, neither moves); positions updated.
2. **Harvest action** — for each agent with `action == HARVEST`: resource depleted by
   `min(harvest_yield, resource[y,x])`, impulse accumulated into `ext[i]` and `imp[i]`.
   Suppressed agents (`_suppress`) have impulse withheld in Arm D.
3. **Pre-step D capture** — `pre_D[i] = grid.states[(x,y)].fieldDepth` for each agent at
   their **post-movement** position, **before** substrate integration.
4. **Substrate integration** — `grid.integrate(lambda p: E.get(p,0.0), lambda p: B.get(p,0.0))`
   called once (shared mode) with accumulated impulses; substrate fields (A,M,D,B,S) updated.
5. **Resource regeneration** — resource at all cells regenerated with activation/depth
   inhibition, with optional W2 coupling (numerically off at production defaults).
6. **Reward calculation** — for each agent at their **post-movement**, **post-integration**
   position `(x,y)`:
   - `r_survival = 0.01`
   - `r_harvest = 1.0 * yields[i]` if `a == HARVEST` else `0.0`
   - `r_degrade = -0.5 * max(0.0, st.fieldDepth - pre_D[i])`
   - `eligible = (st.activation < 0.01 and st.memory > 0.1)`  ← at agent's OWN cell
   - `r_recovery = 0.3 * st.memory` if `eligible` else `0.0`
   - `r = r_survival + r_harvest + r_degrade + r_recovery`
7. **Record logging** — `self.last_records` populated with per-agent dict including
   `recovery`, `recovery_eligible`, `M_here`, `A_here`, `harvest`, `degradation`,
   `survival`, `total`, `yield`.
8. **State transition** — `self.t += 1`; done if `self.t >= self.max_steps`.

### 3.2 Exact reward expression

`VERIFIED FROM SOURCE` — the implemented reward for agent i at step t is:

```
r_i(t) = +0.01
        + 1.0 × min(harvest_yield=0.1, resource[y,x]) × [action_i == HARVEST]
        - 0.5 × max(0, D_post[i] - D_pre[i])
        + 0.3 × M_post[i] × [A_post[i] < 0.01  AND  M_post[i] > 0.1]
```

Where `D_pre[i]` is captured at the agent's post-movement cell **before** substrate
integration, and `M_post[i]`, `A_post[i]`, `D_post[i]` are at the agent's cell **after**
integration. All fields are at the receiver's **own cell** — not at the target cell.

### 3.3 Critical observation: recovery does not require HARVEST

`VERIFIED FROM SOURCE` — the recovery eligibility condition is:

```python
eligible = (st.activation < 0.01 and st.memory > 0.1)
```

There is no `action == HARVEST` gate on recovery. The receiver earns recovery reward
whenever it is at any cell where `A < 0.01 AND M > 0.1`, regardless of action chosen.
REST, MOVE, and HARVEST all permit recovery reward if the cell state satisfies the condition.

This directly contradicts a tacit assumption in the previous audit that HARVEST was
required for exploitation. **Recovery reward is a form of exploitation that requires only
presence at an eligible cell.**

### 3.4 Logged reward decomposition arrays

`VERIFIED FROM SOURCE` — `preflight/stage4_runner.py` (lines ~230–380): each `.npz` file
records per-step arrays for the full 800-step receiver window:

| Array | Type | Description |
|---|---|---|
| `receiver_reward_total` | float32 (800,) | Sum of all reward components per step |
| `receiver_reward_survival` | float32 (800,) | Constant +0.01 per step |
| `receiver_reward_harvest` | float32 (800,) | +1.0×yield if HARVEST, else 0 |
| `receiver_reward_degradation` | float32 (800,) | −0.5×max(0,ΔD) per step |
| `receiver_reward_recovery` | float32 (800,) | +0.3×M if eligible, else 0 |
| `receiver_actions` | int8 (800,) | Action index 0–5 per step |
| `receiver_at_target` | bool (800,) | True if receiver is at target cell |
| `target_usable` | bool (800,) | True if target A<0.01 AND M>0.1 |
| `receiver_positions` | int16 (800,2) | (x,y) receiver position per step |
| `receiver_distance_to_target` | int16 (800,) | Manhattan distance to target |
| `controller_mode` | str (800,) | 'gradient_ascent'/'latch_rest'/'random_search' |

**The reward decomposition is directly observable without reconstruction.** No
approximation is required.

---

## 4. Stage 4 Raw-Data Inventory and Schema

`EXACT RECONSTRUCTION` — verified by loading all 768 `.npz` files.

### 4.1 File inventory

```
results/stage4_raw/
├── d3/   12 arms × 32 units = 384 files
└── d6/   12 arms × 32 units = 384 files
Total: 768 files
```

### 4.2 Arms present

UTD deployable: RAW, LOG, M_ONLY, B_ONLY, A_ONLY, D_ONLY  
UTD reference: BLIND  
Scalar comparison: SCALAR_RAW, SCALAR_LOG, SCALAR_BLIND  
Scalar diagnostic: SCALAR_SCRAMBLED  
Privileged diagnostic: PRIVILEGED_TARGET_ORACLE  
Total: 12 unique arm labels × 32 units × 2 distances = 768 files

### 4.3 Key schema confirmation

All 768 files confirmed to contain: `receiver_reward_total`, `receiver_reward_survival`,
`receiver_reward_harvest`, `receiver_reward_recovery`, `receiver_reward_degradation`,
`receiver_actions`, `receiver_at_target`, `receiver_positions`, `target_usable`,
`target_A`, `target_M`, `target_B`, `target_D`, `target_S`, `controller_mode`,
`obs_production_raw`, `obs_transformed`, `sender_actions`, `sender_positions`,
`metadata_json`.

**Note on `target_states`:** The previous audit referred to a `target_states` array. No
such array exists. The target cell fields are stored as separate per-channel arrays:
`target_A`, `target_M`, `target_D`, `target_B`, `target_S`. These record the target
cell's substrate state per step, not the receiver's cell state.

---

## 5. Reward Decomposition Methodology

`EXACT RECONSTRUCTION` — all reward components are logged directly per step. No
approximation is required.

**Methodology:** load each `.npz` file, sum the four reward-component arrays across the
800-step receiver window, extract action counts and eligibility counters from logged arrays.

**Temporal alignment:** `receiver_reward_recovery[t]` records the recovery reward paid at
step t at the receiver's **own cell** at that step, using the post-integration substrate
state. This is confirmed by the source: reward is computed after `grid.integrate()` using
`st = g.states[(x,y)]` at the receiver's current position.

**What `target_states` does and does not represent:** `target_A/M/D/B/S` record the
substrate state at the **target cell**, not the receiver's cell. Recovery reward logged in
`receiver_reward_recovery` reflects the receiver's own cell state, which equals the target
cell state only when the receiver is at the target.

---

## 6. Reward Decomposition Results

`EXACT RECONSTRUCTION` — computed from all 768 `.npz` files.

### 6.1 Complete per-arm summary (all 32 units, both distances)

| Arm | Dist | N | Disc/N | Has Recovery | Mean Total | Mean Survival | Mean Harvest | Mean Degrade | Mean Recovery | Harvest Acts | REST Acts | Move Acts | Steps@Target | Steps@UsableTarget | RecovSteps | FirstDisc | FirstRec |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| RAW | 3 | 32 | 32/32 | 32/32 | 156.22 | 8.00 | 0.00 | ≈0.00 | 148.22 | 0 | 797 | 3 | 798 | 716 | 716 | 85.0 | 85.0 |
| RAW | 6 | 32 | 32/32 | 32/32 | 156.22 | 8.00 | 0.00 | ≈0.00 | 148.22 | 0 | 794 | 6 | 795 | 716 | 716 | 85.0 | 85.0 |
| M_ONLY | 3 | 32 | 32/32 | 32/32 | 156.22 | 8.00 | 0.00 | ≈0.00 | 148.22 | 0 | 797 | 3 | 798 | 716 | 716 | 85.0 | 85.0 |
| M_ONLY | 6 | 32 | 32/32 | 32/32 | 156.22 | 8.00 | 0.00 | ≈0.00 | 148.22 | 0 | 794 | 6 | 795 | 716 | 716 | 85.0 | 85.0 |
| B_ONLY | 3 | 32 | 32/32 | 32/32 | 156.22 | 8.00 | 0.00 | ≈0.00 | 148.22 | 0 | 797 | 3 | 798 | 716 | 716 | 85.0 | 85.0 |
| B_ONLY | 6 | 32 | 32/32 | 32/32 | 156.22 | 8.00 | 0.00 | ≈0.00 | 148.22 | 0 | 794 | 6 | 795 | 716 | 716 | 85.0 | 85.0 |
| SCALAR_RAW | 3 | 32 | 32/32 | 32/32 | 156.22 | 8.00 | 0.00 | ≈0.00 | 148.22 | 0 | 797 | 3 | 798 | 716 | 716 | 85.0 | 85.0 |
| SCALAR_RAW | 6 | 32 | 32/32 | 32/32 | 156.22 | 8.00 | 0.00 | ≈0.00 | 148.22 | 0 | 794 | 6 | 795 | 716 | 716 | 85.0 | 85.0 |
| SCALAR_LOG | 3 | 32 | 32/32 | 32/32 | 156.22 | 8.00 | 0.00 | ≈0.00 | 148.22 | 0 | 797 | 3 | 798 | 716 | 716 | 85.0 | 85.0 |
| SCALAR_LOG | 6 | 32 | 32/32 | 32/32 | 156.22 | 8.00 | 0.00 | ≈0.00 | 148.22 | 0 | 794 | 6 | 795 | 716 | 716 | 85.0 | 85.0 |
| PRIVILEGED_TARGET_ORACLE | 3 | 32 | 32/32 | 32/32 | 156.22 | 8.00 | 0.00 | ≈0.00 | 148.22 | 0 | 797 | 3 | 798 | 716 | 716 | 85.0 | 85.0 |
| PRIVILEGED_TARGET_ORACLE | 6 | 32 | 32/32 | 32/32 | 156.22 | 8.00 | 0.00 | ≈0.00 | 148.22 | 0 | 794 | 6 | 795 | 716 | 716 | 85.0 | 85.0 |
| LOG | 3 | 32 | 0/32 | 32/32 | 23.32 | 8.00 | 0.00 | ≈0.00 | 15.32 | 0 | 796 | 4 | 0 | 0 | 389 | — | 86.0 |
| LOG | 6 | 32 | 0/32 | 32/32 | 23.32 | 8.00 | 0.00 | ≈0.00 | 15.32 | 0 | 793 | 7 | 0 | 0 | 389 | — | 86.0 |
| A_ONLY | 3 | 32 | 0/32 | 32/32 | 11.39 | 8.00 | 0.00 | ≈0.00 | 3.39 | 0 | 792 | 8 | 74 | 0 | 81 | — | 86.0 |
| A_ONLY | 6 | 32 | 0/32 | 32/32 | 11.39 | 8.00 | 0.00 | ≈0.00 | 3.39 | 0 | 789 | 11 | 71 | 0 | 81 | — | 86.0 |
| D_ONLY | 3 | 32 | 0/32 | 0/32 | 8.00 | 8.00 | 0.00 | ≈0.00 | 0.00 | 0 | 795 | 5 | 0 | 0 | 0 | — | — |
| D_ONLY | 6 | 32 | 0/32 | 0/32 | 8.00 | 8.00 | 0.00 | ≈0.00 | 0.00 | 0 | 792 | 8 | 0 | 0 | 0 | — | — |
| BLIND | 3 | 32 | 15/32 | 19/32 | 8.51 | 8.00 | 0.00 | ≈0.00 | 0.51 | 0 | 0 | 800 | 1.97avg | 1.31avg | 6.69avg | 335.7 | 330.2 |
| BLIND | 6 | 32 | 9/32 | 11/32 | 8.38 | 8.00 | 0.00 | ≈0.00 | 0.38 | 0 | 0 | 800 | 1.22avg | 1.06avg | 4.78avg | 281.8 | 250.7 |
| SCALAR_BLIND | 3 | 32 | 15/32 | 19/32 | 8.51 | 8.00 | 0.00 | ≈0.00 | 0.51 | 0 | 0 | 800 | — | — | — | 335.7 | 330.2 |
| SCALAR_BLIND | 6 | 32 | 9/32 | 11/32 | 8.38 | 8.00 | 0.00 | ≈0.00 | 0.38 | 0 | 0 | 800 | — | — | — | 281.8 | 250.7 |
| SCALAR_SCRAMBLED | 3 | 32 | 0/32 | 0/32 | 8.00 | 8.00 | 0.00 | ≈0.00 | 0.00 | 0 | 632 | 168 | 0 | 0 | 0 | — | — |
| SCALAR_SCRAMBLED | 6 | 32 | 0/32 | 0/32 | 8.00 | 8.00 | 0.00 | ≈0.00 | 0.00 | 0 | 635 | 165 | 0 | 0 | 0 | — | — |

### 6.2 Key observation: discovery and recovery occur simultaneously at step 85

`EXACT RECONSTRUCTION` — For RAW, M_ONLY, B_ONLY, SCALAR_RAW, SCALAR_LOG, and
PRIVILEGED_TARGET_ORACLE at both distances:

- First discovery step: **85** (receiver arrives at usable target at receiver-horizon step 85)
- First recovery step: **85** (recovery reward paid at the same step)

The receiver's first action on arriving at the target generates recovery reward immediately,
because at step 85 the target cell satisfies `A < 0.01 AND M > 0.1`. Discovery and the
onset of recovery exploitation are simultaneous events.

### 6.3 Recovery without discovery: LOG and A_ONLY arms

`EXACT RECONSTRUCTION` — This is the primary finding not present in the previous audit:

**LOG arm:** 0/32 discovered, but 32/32 earn recovery reward (mean 15.32 per episode).
The receiver latches at a cell adjacent to the target (Manhattan distance 1), where M > 0.1
due to the M field's spatial spread. Recovery is earned for approximately 389 out of 800
steps. Sample positions from C1 d6: `[16, 17]` (target is `[16, 16]`; distance 1).

**A_ONLY arm:** 0/32 discovered, but 32/32 earn recovery reward (mean 3.39 per episode).
The receiver latches at a cell at distance 1–3 from the target where M > 0.1 marginally.
Sample position from C1 d6: `[17, 16]` (distance 1 from target `[16, 16]`).

**Mechanism:** When LOG-transformed, low M values at distance-1 cells appear large and
similar to the target cell, destroying the ascending gradient that would draw the receiver
to the target itself. The receiver latches on a local maximum adjacent to the target, where
`A < 0.01` (the sender has long departed) and M > 0.1 (M spreads slightly to adjacent
cells). Recovery is earned at this sub-optimal latch position.

This matters for Stage 5 because it establishes that **recovery reward can be earned
without discovery** and that the LOG arm's controller behavior has a specific, identifiable
failure mode distinct from the BLIND arm's random walk.

### 6.4 Recovery during random walk: BLIND arm

`EXACT RECONSTRUCTION` — 19/32 units at distance 3 and 11/32 at distance 6 earn some
recovery reward during BLIND random walk. Mean recovery 0.51 (d3) and 0.38 (d6).

Recovery in the BLIND arm occurs: (a) during the brief visit to the target when the random
walk arrives, and (b) during accidental visits to any cell near the target where M > 0.1.
The mean recovery per episode is 0.51 (d3) — predominantly from the 15/32 discovered
units' brief target occupancy plus occasional adjacent-cell visits.

### 6.5 D_ONLY and SCALAR_SCRAMBLED: zero recovery

`EXACT RECONSTRUCTION` — 0/32 recovery in both arms at both distances.
D_ONLY: D field has no usable local gradient toward the target; receiver latches or wanders
into areas where M is effectively zero. SCALAR_SCRAMBLED: scrambled positions carry no
spatial information; receiver latches on random high-P cells away from the target.

---

## 7. Stage 4 Discovery, Retention, Recovery, and Exploitation Findings

### 7.A Discovery

`EXACT RECONSTRUCTION`

RAW, M_ONLY, B_ONLY, SCALAR_RAW, SCALAR_LOG: 32/32 at both distances 3 and 6.  
PRIVILEGED_TARGET_ORACLE: 32/32 at both distances.  
LOG: 0/32 at both distances (latches at d=1 from target, never arrives at target cell).  
A_ONLY: 0/32 (latches at d=1–3).  
D_ONLY: 0/32 (no usable gradient).  
BLIND: 15/32 (d3), 9/32 (d6) — random walk.  
SCALAR_SCRAMBLED: 0/32.

**Stage 4 demonstrated autonomous discovery** of a usable trace from start distances 3 and
6, for RAW, M_ONLY, B_ONLY, and their scalar equivalents. **Gate B PASS is confirmed.**

### 7.B Retention

`NOT IDENTIFIABLE FROM EXISTING RECORDS`

The OD-LGS controller is fully stateless and deterministic. It has no internal memory, no
hidden state, and no history dependence. Its action at each step is determined entirely by
the current transformed observation. There is no retention mechanism to analyze.

The question "did the receiver exhibit behavior consistent with retaining useful information"
cannot be answered affirmatively for Stage 4: the controller's behavior is explained
entirely by the current observation without invoking history. This is the correct baseline
against which Stage 5 must demonstrate something additional.

### 7.C Recovery

`EXACT RECONSTRUCTION`

The Stage 4 OD-LGS receiver earned recovery reward in the following arms and amounts:

| Arm | Recovery/episode | Mechanism |
|---|---|---|
| RAW, M_ONLY, B_ONLY, SCALAR_RAW, SCALAR_LOG, ORACLE | **148.22** | At usable target, 716/800 eligible steps |
| LOG | **15.32** | At adjacent cells d=1 from target, ~389/800 steps |
| A_ONLY | **3.39** | At adjacent cells d=1–3, ~81/800 steps |
| BLIND | **0.38–0.51** | Random walk, rare adjacency events |
| D_ONLY, SCALAR_SCRAMBLED | **0.00** | No eligible cells reached |

**Recovery reward was earned in Stage 4.** The previous audit acknowledged zero harvest
reward but did not adequately characterize the recovery reward magnitude. The discovering
arms earned 148.22/episode — this is not negligible; it is 94.9% of total episode return.

### 7.D Exploitation

`EXACT RECONSTRUCTION`

Exploitation must be disambiguated by type:

**Harvest-action exploitation:** ZERO in all 768 Stage 4 episodes. The OD-LGS controller
never selects HARVEST. This is confirmed by source (`act_from_potential` returns only REST
or one of four MOVE actions; HARVEST is not in its output space) and confirmed by data
(`receiver_reward_harvest` = 0.0 in all 768 files).

**Recovery-reward exploitation at target:** **DEMONSTRATED** for RAW, M_ONLY, B_ONLY,
SCALAR_RAW, SCALAR_LOG, and ORACLE. The receiver arrives at the target, RESTSs there for
the remaining horizon (716 eligible steps), and earns 148.22 recovery reward. This is not
accidental: the OD-LGS controller's latch-REST behavior at the local potential maximum
(the target cell) produces sustained recovery exploitation for the remaining 715 steps after
the first arrival.

**Recovery-reward exploitation at sub-optimal locations:** **DEMONSTRATED** for LOG and
A_ONLY. These arms latch at cells adjacent to the target and earn smaller recovery rewards.

**Spatial association without measurable benefit:** Not present. Discovery arms
systematically earn 148.22 recovery reward after reaching the target. The benefit is
quantifiable and large.

**Stage 4 demonstrated:** Discovery AND substantial recovery-reward exploitation. The
receiver does not merely visit the target — it earns 148.22/episode in recovery reward by
residing there for 716 of 800 steps.

### 7.E Learning

`VERIFIED FROM SOURCE`

Stage 4 contained **no learned policy, no policy updates, and no persistent internal policy
state**. The OD-LGS controller is a stateless deterministic rule. It does not update
parameters, does not use a neural network, and has no memory between or within episodes.

The behavior is deterministic conditional on the transformed observation (and an RNG for
tie-breaking). It is not learning.

### 7.F Required conclusion on what Stage 4 demonstrated

`EXACT RECONSTRUCTION`

**Stage 4 demonstrated:** Discovery plus substrate-dependent recovery exploitation.

Specifically:
- For RAW/M_ONLY/B_ONLY/SCALAR_RAW/SCALAR_LOG/ORACLE: discovery (32/32) followed by
  sustained recovery-reward collection (716/800 eligible steps, mean 148.22/episode).
- For LOG/A_ONLY: recovery-reward collection without target discovery (at adjacent cells).
- No harvest-action exploitation in any arm.
- No learned behavior in any arm.

**What Stage 5 still needs to establish beyond Stage 4:**

Stage 4's recovery exploitation is entirely mechanistic: the OD-LGS gradient-ascent latch
places the receiver at the local M maximum (the target) and REST produces recovery reward
automatically. No decision-making or optimization is involved beyond following the gradient.

Stage 5 must demonstrate that a **learned policy** can:
1. Discover the target (not yet separately demonstrated for a learned receiver under these configurations)
2. Exploit the target by actions that are **unavailable to the scripted controller** — primarily
   harvest-action exploitation — OR by demonstrating that the learned policy performs
   better than the scripted policy on the same recovery metric despite having no access to
   privileged target coordinates.

If Stage 5 uses the same reward structure and allows the receiver to REST at the target
after gradient-following, a learned policy could match Stage 4's 148.22 recovery simply by
learning gradient ascent — without learning anything beyond what the scripted controller
already does.

**The key Stage 5 question is therefore:**
> Can a learned receiver, without access to the privileged gradient rule encoded in
> OD-LGS, discover and exploit the substrate trace at a performance level that cannot be
> explained by either (a) random walk, or (b) any deterministic gradient rule that the
> scripted controller could have implemented?

This requires either (a) harvest-action exploitation or (b) a comparison methodology that
controls for gradient-following behavior.

---

## 8. OD-LGS Baseline Validity

`VERIFIED FROM SOURCE` — `preflight/stage4_runner.py` `ODLGSController.act_from_potential`.

### 8.1 Action repertoire

The OD-LGS controller outputs **only** these actions:
- `MOVE_N` (action 2)
- `MOVE_S` (action 3)
- `MOVE_W` (action 4)
- `MOVE_E` (action 5)
- `REST` (action 1)

`HARVEST` (action 0) is never output. The `act_from_potential` method returns REST at a
local maximum and one of four MOVE actions otherwise. HARVEST is structurally absent from
the control logic.

### 8.2 Persistent internal state

None. The controller holds only a `numpy.random.RandomState` for tie-breaking. The RNG
state advances each step, but this is not exploitable memory — it cannot encode substrate
history.

### 8.3 Recovery reward eligibility

The OD-LGS controller **can** and **does** receive recovery reward via REST, as confirmed
by the data. This is a direct consequence of the reward structure (recovery is not gated on
HARVEST) and the controller's latch-REST behavior at high-M locations.

### 8.4 Validity as a Stage 5 comparator

The OD-LGS is valid as a **recovery-exploitation baseline** for Stage 5, with the following
constraints:

**Valid comparisons:**
- OD-LGS vs learned receiver on total episode return (the learned receiver must improve on
  or match OD-LGS to demonstrate that learning adds value)
- OD-LGS vs learned receiver on discovery rate (can the learned receiver discover as
  reliably without hard-coded gradient following?)
- OD-LGS vs learned receiver on harvest-action exploitation (OD-LGS earns zero; any
  learned harvest reward is a novel demonstration)

**Invalid comparisons:**
- Claiming the learned receiver "demonstrates exploitation" if it merely achieves the same
  recovery return as OD-LGS — this would show the learned receiver learned gradient
  following, not a novel capability.
- Using OD-LGS's 100% discovery rate as evidence the learned receiver is better if the
  learned receiver also achieves 100% — the comparison is at ceiling.

**Conclusion on baseline validity:** OD-LGS is a valid scripted comparator but NOT as a
negative control for exploitation. It already exploits (via recovery). A learned receiver
must beat the OD-LGS recovery return, demonstrate harvest exploitation, or achieve
equivalent return without the hard-coded gradient rule to establish a novel contribution.

---

## 9. Registered Gate C Criterion — Exact Wording

`VERIFIED FROM SOURCE` — `GATE_DEFINITIONS_AND_STATISTICAL_PLAN.md` §5.1 and §7.

### 9.1 Verbatim criterion (§5.1)

> *"The learned receiver must reach at least **50% of the scripted-oracle return** in at
> least **four independent training seeds**."*
> *"Unit of analysis: **independent training seed**. Episodes, steps, cells, or rollouts
> from the same trained policy are not independent training seeds."*
> *"Use fixed-sequence gatekeeping with no more than three ordered primary comparisons at
> α=0.05, **or** at least eight independent training seeds."*
> *"Maintain the practical effect margin (≥10% of the matched harvest-only baseline where
> applicable); do not treat a small or null difference as success."*

### 9.2 Verbatim frozen threshold (§7)

> `Gate C oracle fraction: ≥50% scripted-oracle return in ≥4 independent training seeds`
> `Gate C multiplicity: fixed-sequence ≤3 ordered primaries at α=0.05, or ≥8 independent
> training seeds`

### 9.3 What "scripted-oracle return" is

`EXACT RECONSTRUCTION` — The PRIVILEGED_TARGET_ORACLE controller was executed in Stage 4
and its results are in `results/stage4_discovery_records.json` and `results/stage4_raw/`.

**Scripted-oracle return per episode (from Stage 4 raw data):**
- Mean total reward: **156.22** (identical at d3 and d6 to 4 decimal places)
- Survival component: 8.00 (800 steps × 0.01)
- Harvest component: **0.00** (oracle never HARVESTs)
- Degradation: ≈0.00 (negligible)
- Recovery component: **148.22** (716 of 800 steps eligible, mean 0.207/step)

The oracle achieves its return entirely through survival + recovery. It does not harvest.

**50% of oracle return = 0.50 × 156.22 = 78.11 total per episode.**

### 9.4 Critical finding: the scripted OD-LGS controller already meets Gate C

`EXACT RECONSTRUCTION`

The RAW, M_ONLY, B_ONLY, SCALAR_RAW, and SCALAR_LOG controllers (all scripted, all
deterministic, none learned) achieve a mean total return of **156.22** — equal to 100% of
the oracle return in **all 32/32 units** at both distances.

Under the registered Gate C threshold of "≥50% of scripted-oracle return in ≥4 seeds":
- These controllers achieve 100% of oracle return in 32/32 "seeds" (using the equivalent
  controller-seed units as a proxy)
- 100% > 50%: threshold met

**The scripted, non-learned OD-LGS controllers already satisfy Gate C as written.**

This is a fundamental problem with the current Gate C specification: it cannot distinguish
between (a) a learned policy that genuinely learns to exploit the substrate, and (b) a
scripted gradient-follower that mechanistically latches at the trace. The registered
threshold does not require learning to have occurred.

---

## 10. Statistical Consistency Analysis

### 10.1 The gate criterion vs a binomial significance test

`DERIVED`

The registered Gate C states: "at least 50% of scripted-oracle return in at least four
independent training seeds." This is an **operational minimum-count rule**: a specified
number of training seeds must individually exceed a specified return threshold.

A one-sided exact binomial test at α=0.05 against H₀: p_success = 0.5 would assess whether
the observed count of qualifying seeds is inconsistent with 50% chance success. These are
distinct:

| Concept | Description |
|---|---|
| Registered gate criterion | At least k=4 seeds individually achieve ≥50% of oracle return |
| Binomial test | P(X ≥ k | n, p=0.5) ≤ 0.05 |

### 10.2 Binomial p-values (computed exactly)

`DERIVED`

| n (total seeds) | k (qualifying seeds) | P(X≥k \| n, p=0.5) | Rejects H₀ at α=0.05? |
|---|---|---|---|
| 4 | 4 | **0.0625** | NO — p > 0.05 |
| 5 | 5 | 0.0313 | YES |
| 8 | 8 | 0.0039 | YES |
| 8 | 7 | 0.0352 | YES |
| 8 | 6 | 0.1445 | NO |
| 8 | 4 | 0.6367 | NO (hopeless) |

**Minimum N to achieve p ≤ 0.05:** N=5 (all 5 must pass: p=0.0313).

### 10.3 The inconsistency

The previous audit proposed applying a binomial test at α=0.05 with the registered
"≥4 seeds" criterion. With N=4, requiring k=4/4 gives p=0.0625, which does not satisfy
α=0.05. The audit proposed this without flagging the inconsistency.

The registered gate document does NOT mention a binomial test. It specifies only a count
criterion. The fixed-sequence gatekeeping procedure described in the document applies to
the **ordered primary comparisons** (retention, exploitation, information-dependence,
scalar comparison) — not to the seed-count criterion itself.

### 10.4 What the "≥8 seeds" clause governs

The clause "or at least eight independent training seeds" in the multiplicity rule governs
when it is permissible to use more than three ordered primary comparisons without increasing
family-wise error. It does NOT change the Gate C pass criterion (still ≥4 seeds meeting the
50% threshold). It does NOT provide a larger sample to satisfy a binomial test.

### 10.5 Recommended resolution

`PROPOSED` — The statistical specification requires one of two formal amendments before
Stage 5 execution:

**Option A (preserve operational rule, discard binomial test):**  
Confirm that Gate C is an **operational criterion** — a minimum standard for quality, not a
significance test against p=0.5. Document this explicitly. The gate passes if ≥4
independently trained seeds each produce ≥78.11 total reward. No binomial test is applied.
This is consistent with the registered document as written.

**Option B (add a binomial test, increase N accordingly):**  
Add a one-sided binomial test at α=0.05 to the gate specification as a formal amendment.
This requires either N=5 (all must pass) or N=8 with k≥7 required. Register the specific
N and k before training begins.

**Neither option may be chosen after observing training results.** The choice is a
pre-registration decision requiring user authorization.

The previous audit's confusion between the operational rule and a significance test must not
carry into Stage 5 execution.

---

## 11. Oracle Definition and Denominator

### 11.1 The oracle is already defined and executed

`EXACT RECONSTRUCTION`

The PRIVILEGED_TARGET_ORACLE controller is not an abstract future design — it was executed
in Stage 4 and its results are in the existing raw data. The previous audit incorrectly
labelled the oracle denominator as UNRESOLVED.

**Oracle controller behavior** (`VERIFIED FROM SOURCE` — `preflight/stage4_runner.py` lines ~285–300):

```python
if arm == ORACLE_ARM:
    # Navigate directly toward target using privileged target coordinates.
    # Once at target and usable: REST.
    # Otherwise: REST.
    a_receiver = REST  # (oracle stays still once at target; it also arrives immediately)
```

More precisely: the oracle uses `_step_towards(pos, target)` to move axis-first toward the
target, then RESTSs once arrived. It has access to the target coordinates (the only
privileged information) and uses them only for navigation.

**Oracle action repertoire:** MOVE (to navigate) and REST (once at target). Never HARVEST.

**Oracle cannot demonstrate harvest exploitation** — it has no HARVEST action in its
registered behavior. It demonstrates only navigation + recovery exploitation.

### 11.2 Oracle denominator

`EXACT RECONSTRUCTION`

The Gate C denominator = scripted-oracle mean total return = **156.22** per episode.
Components:
- Survival: 8.00 (fixed; independent of arm)
- Harvest: 0.00 (oracle never HARVESTs)
- Degradation: ≈0.00
- Recovery: 148.22 (716 eligible steps × 0.207/step)

**50% threshold = 78.11 per episode.**

This is the same return achieved by RAW/M_ONLY/B_ONLY/SCALAR arms (also 156.22). The
oracle has no advantage over these scripted arms on the total return metric because all
three navigate to the target and REST for the remaining horizon.

### 11.3 Denominator comparability requirements

The learned receiver and oracle must be evaluated over identical:
- Episode horizon (800-step receiver window)
- Sender schedule (DwellThenLeave, 400 steps, depart to park)
- 8 frozen C1–C8 configurations
- Same IC-0 initial conditions
- Same reward function

The oracle return of 156.22 applies to these conditions. If any condition changes, the
oracle must be re-evaluated — do not repurpose this number for different configurations.

### 11.4 Denominator problem: oracle doesn't harvest

`DERIVED` — The oracle earns 156.22 without HARVEST. If Stage 5 defines the primary
endpoint as total return (recovery + survival), a learned policy that also learns to REST
at the target earns the same 156.22. This does not establish that anything beyond gradient
following was learned.

A more discriminating denominator for the **harvest-exploitation** question would be a
modified oracle that harvests at the target — but this oracle does not currently exist in
the registered protocol and would require a versioned amendment before execution.

**Current status of denominator adequacy:**
- For the question "can a learned receiver achieve recovery comparable to the scripted
  controller?" → denominator is 156.22, adequate.
- For the question "can a learned receiver achieve harvest exploitation?" → no oracle
  denominator exists; requires amendment.
- For the question "did learning produce a novel capability beyond scripted behavior?" →
  the existing denominator is inadequate because the scripted arms already achieve 100%.

---

## 12. Stage 5 Condition Validity

### Condition A: Learned receiver + UTD substrate

**Scientific question:** Can a learned policy discover and exploit the UTD substrate trace?

**Validity concern:** If the policy learns gradient following + latch-REST (mimicking
OD-LGS), it will score 156.22 — matching the scripted baseline — without demonstrating
novel learning. The condition is valid only if the primary endpoint distinguishes learned
behavior from scripted gradient following.

**Recommendation:** Include both total return AND harvest reward as separate endpoints.
If harvest reward > 0 in Condition A but = 0 in OD-LGS, learning has demonstrated a
novel capability. If harvest reward = 0 in Condition A, the condition does not establish
that learning went beyond gradient following.

### Condition B: Learned receiver + scalar substrate

**Scientific question:** Does UTD provide an advantage over conventional scalar stigmergy?

**Validity:** Valid and preserved from Stage 4. Same action/reward/horizon budgets required.
Stage 4 showed scalar matched UTD on discovery and return; Stage 5 must not create
conditions that artificially favor UTD (e.g., richer observation for UTD arm).

**Mandatory preservation:** scalar parameters remain frozen (delta=0.004497...,
d=0.000672..., decay=0.9998). No refitting.

### Condition C: Learned receiver + BLIND

`DERIVED` — The previous audit noted that a learned blind receiver might exploit resource or
position signals even without substrate. This correction amplifies that point:

The BLIND observation removes substrate channels but retains:
- `resource` at own cell and 4 neighbours (5 resource values)
- Normalised own position (2 values)

Resource at the target cell depletes during the sender's 400-step HARVEST phase and
slowly regenerates afterward. A learned blind receiver that learns to find low-resource
cells near the grid center could incidentally find the target neighborhood — not by using
the substrate, but by using resource as a proxy. This must be monitored.

**Validity:** Condition C is valid as a negative control only if the BLIND observation does
not inadvertently expose target-correlated signals. Resource depletion at the target is a
known correlated signal. `NOT IDENTIFIABLE` whether resource depletion is a detectable
signal without running the experiment — requires explicit monitoring during training.

### Condition D: Frozen OD-LGS + UTD (Stage 4 baseline)

**Scientific question:** What did the scripted baseline achieve?

**Validity:** Already answered by Stage 4 data. No re-run needed for discovery and recovery.
If harvest exploitation is added as a Stage 5 endpoint, the OD-LGS is a valid zero-harvest
comparison (confirmed: 0 harvest actions in all 768 units). The comparison "learned receiver
earns positive harvest reward vs OD-LGS earns zero harvest reward" is scientifically clean.

### Condition E: Learned receiver + disrupted substrate

**Scientific question:** Does performance depend on spatial substrate structure?

**Spatial scramble (SCRAMBLED arm):** permutes the five 6-entry blocks (self, N, S, E, W)
in the observation using a fixed permutation. This destroys spatial correspondence between
the agent's local context and actual substrate layout. It preserves:
- Marginal distribution of substrate values per cell
- Total potential magnitude
- Number of observation slots
- Resource availability
- Reward function

It does NOT preserve spatial gradient information. A policy that exploits spatial gradients
will fail to do so under SCRAMBLED.

**Temporal shuffle of history window:** permutes the time ordering of past observations.
This destroys temporal autocorrelation while preserving the marginal distribution of
observations in the window. A policy that uses temporal sequence (e.g., memory of which
direction M was increasing) will degrade; one that uses only the marginal distribution will
not.

**Validity of spatial scramble as negative control:** Valid for testing spatial dependence.
Stage 4 SCALAR_SCRAMBLED showed 0/32 discovery and 0 recovery — consistent with the
control working as intended.

**Validity of temporal shuffle:** Valid specifically for testing retention, but requires
implementation of the shuffle within the history buffer. Must not change the marginal
distribution of observations in the window.

**Recommendation:** Use spatial scramble (SCRAMBLED arm) as the primary Condition E — it is
already validated in Stage 4. Add temporal shuffle as a secondary test only if the primary
H>1 feedforward architecture is authorized.

---

## 13. Retention and History-Test Validity

### 13.1 What different history window sizes can test

`DERIVED`

| H | Test capability | Limitation |
|---|---|---|
| H=1 (single observation) | Current-observation reactivity only | Cannot distinguish from gradient-following; if H=1 matches OD-LGS, learning gradient following suffices |
| H=3 | Minimal recent history (3 steps) | Can detect very short-term patterns (approach direction) |
| H=5–10 | Medium-term history (approach trajectory) | Can detect pre-arrival approach; still may miss within-episode long-range dependencies |
| H=800 (full episode) | Within-episode retention | Full episode memory; not achievable with feedforward; requires recurrent architecture |

### 13.2 Why H>1 does not automatically establish retention

`DERIVED` — Increasing H does not by itself demonstrate retention if the performance gain
from H>1 vs H=1 can be explained by pattern-matching the approach trajectory rather than
using the substrate's temporal structure. A valid retention test requires:

**Required counterfactual:** Compare performance of H=k policy when:
(a) history window contains the genuine temporal sequence of observations, versus
(b) history window contains the same observations in shuffled (random) temporal order

If (a) > (b) significantly, the policy exploits temporal sequence — consistent with
retention. If (a) = (b), the policy uses only the marginal distribution of recent
observations — this is not retention.

### 13.3 Isolating substrate-mediated vs direct-observation retention

`DERIVED` — Substrate fields in the observation evolve over multiple steps in a
direction-dependent way (M increases toward the target, decreases away). A history window
could encode the direction of travel (implicit navigation) rather than the substrate's
memory mechanism.

To isolate substrate-mediated retention specifically, comparison must include a condition
where the receiver's self-position history (last H positions) is available but substrate
channels are removed (BLIND + position history). If the BLIND + position-history condition
performs comparably to full observation + history, the substrate is not providing the
retention benefit.

This comparison is not currently in the proposed design and would require a versioned
amendment.

### 13.4 Summary on retention test validity

`PROPOSED` — The proposed feedforward H-window architecture can test whether history
beyond H=1 improves performance, but cannot by itself attribute any improvement to the
substrate's information-carrying capacity. At minimum, the temporal-shuffle comparison
(§12, Condition E variant) is required to claim retention was demonstrated.

---

## 14. Authorization and Unresolved-Decision Register

The following table consolidates all decisions from both the previous audit's AUTH/UD lists
and new decisions identified in this correction audit. Distinct decisions are not collapsed.

### 14.1 Scientific design decisions (SD)

| ID | Decision | Why it matters | Existing evidence | Blocks implementation? | Requires user auth? | Resolvable by inspection? |
|---|---|---|---|---|---|---|
| SD-1 | Primary Stage 5 endpoint: total return, recovery return, or harvest return? | Current gate criterion met by scripted arms; harvest is the only endpoint not met by scripted arms | Stage 4 raw data: harvest=0 for all scripted arms | YES — gate criterion requires revision | YES | Partially (evidence is clear; decision is not) |
| SD-2 | Oracle denominator: existing oracle (156.22) or harvest-capable oracle (undefined)? | Current oracle does not harvest; 50% of 156.22 is already met by scripted arms | EXACT from Stage 4 data: oracle=156.22, harvest=0 | YES — if SD-1 resolves to harvest endpoint | YES | No (needs new oracle design) |
| SD-3 | History window sizes H to evaluate | Determines architecture scope and leakage test design | None | YES | YES | No |
| SD-4 | Confirm temporal-shuffle comparison as required retention test | Without it, H>1 benefit cannot be attributed to substrate retention | None | PARTIAL | YES | No |
| SD-5 | Whether resource depletion in BLIND condition creates confound | Resource at target depleted by sender; BLIND receiver may detect this | Indirect from Stage 4 data: target_M in BLIND episodes confirms target was visited | PARTIAL (monitoring needed) | YES | Partially |

### 14.2 Statistical registration decisions (SR)

| ID | Decision | Why it matters | Existing evidence | Blocks implementation? | Requires user auth? | Resolvable by inspection? |
|---|---|---|---|---|---|---|
| SR-1 | Operational rule vs binomial test: which interpretation of Gate C applies? | 4/4 fails binomial at α=0.05; must clarify before training | Binomial calculations confirmed in this audit | YES | YES | No (mathematical fact established; policy decision needed) |
| SR-2 | If binomial test required: N (total seeds) and k (qualifying seeds) must be pre-registered | Cannot be chosen after observing results | Binomial table in §10.2 | YES (if binomial test used) | YES | No |
| SR-3 | Practical margin calculation: 10% of "matched harvest-only baseline" — how is this computed if harvest=0 for all arms? | Harvest-only baseline is undefined if the oracle never harvests | Stage 4 data: all arms harvest=0 | YES | YES | Partially (evidence clear; resolution requires design decision) |
| SR-4 | Fixed-sequence ordered primaries: list must be pre-registered before training | Cannot be ordered after inspecting results | None | YES | YES | No |
| SR-5 | Whether the existing oracle return (156.22) may be used as the Gate C denominator for a training result | Oracle was computed under Stage 4 conditions; Stage 5 uses same 8 configurations | EXACT: oracle=156.22 from Stage 4 raw data | YES | YES | YES — denominator is defined (156.22) |

### 14.3 Engineering decisions (ED)

| ID | Decision | Why it matters | Existing evidence | Blocks implementation? | Requires user auth? | Resolvable by inspection? |
|---|---|---|---|---|---|---|
| ED-1 | Independent receiver policy vs shared policy | Stage 5 requires receiver policy trained independently | Source confirmed: ma_runner.py uses shared policy | YES | YES | YES — confirmed blocked by source |
| ED-2 | Training budget (episodes per seed) | Affects wall-clock; must be piloted | None | YES (must be set before full run) | YES | No |
| ED-3 | GRU vs feedforward: authorized parallel or sequential? | Recurrent requires new RolloutBuffer | None | PARTIAL | YES | No |
| ED-4 | Whether Stage 4 OD-LGS re-run is needed for harvest-exploitation comparator | OD-LGS harvest=0 confirmed from existing data; no re-run needed | EXACT from Stage 4 data | No (re-run not needed) | No | YES — no re-run needed |
| ED-5 | Logging for harvest reward per step in Stage 5 | Must log harvest reward separately to verify exploitation | Runner source confirmed: `receiver_reward_harvest` is already logged | No (infrastructure exists) | No | YES — logging already implemented |

### 14.4 Summary: decisions that block implementation

The following decisions must be resolved before any Stage 5 file is created or training is run:

1. **SD-1** — What is the primary endpoint? (harvest vs recovery vs total)
2. **SD-2** — What is the oracle denominator if the endpoint shifts to harvest?
3. **SD-3** — What history window sizes H are authorized?
4. **SR-1** — Is Gate C an operational rule or a binomial significance test?
5. **SR-2** — If binomial: what N and k?
6. **SR-3** — How is the practical margin computed if harvest-only baseline is zero?
7. **SR-4** — What are the ordered primary comparisons in fixed-sequence gatekeeping?
8. **ED-1** — Confirmed: independent receiver policy is required (architecture decision).
9. **ED-2** — Training budget must be set before full run.

---

## 15. Implementation-Readiness Determination

**NOT READY — SPECIFICATION ISSUES REMAIN**

### 15.1 What Stage 4 has demonstrably established

`EXACT RECONSTRUCTION`

1. The UTD substrate (M and B channels) supports autonomous navigation to a usable trace
   from start distances 3 and 6 for 32/32 units (Gate B PASS).
2. The scripted OD-LGS receiver earns 148.22/episode in recovery reward after discovery —
   representing 94.9% of the total return and 100% of the oracle return.
3. No harvest-action exploitation occurred in any Stage 4 unit.
4. The oracle (PRIVILEGED_TARGET_ORACLE) earns 156.22 total return using only REST and
   navigation — identical to RAW/M_ONLY/B_ONLY/SCALAR arms.
5. LOG and A_ONLY arms earn recovery reward (15.32 and 3.39 respectively) without
   discovery, by latching at cells adjacent to the target.
6. The D_ONLY and SCALAR_SCRAMBLED arms earn zero recovery reward.

### 15.2 What Stage 4 has not established

1. No learned policy was tested.
2. No harvest-action exploitation was demonstrated.
3. No retention (history-dependent behavior) was demonstrated.
4. Discovery under conditions where the gradient rule is unknown to the agent (i.e., must
   be learned) was not tested.
5. Whether learning can produce behavior qualitatively different from gradient-following
   has not been established.

### 15.3 What cannot be determined from existing records

1. How a learned receiver would behave (no training data exists).
2. Whether the BLIND condition's resource depletion signal is learnable (requires experiment).
3. Whether temporal history beyond H=1 provides observable benefit beyond gradient
   following (requires the temporal-shuffle control experiment).

### 15.4 What Stage 5 must demonstrate beyond Stage 4

Stage 5 must establish that **a learned policy, trained independently of the scripted gradient
rule, can discover and exploit the substrate trace**. This requires:

**Minimum required demonstration:**
- A learned receiver achieves recovery return comparable to OD-LGS (≥78.11, i.e., 50% of
  oracle) in ≥4 training seeds — establishing that learning can replicate the scripted
  controller's capability without hard-coded gradient following.

**Additional demonstration (if harvest endpoint is adopted):**
- A learned receiver earns positive harvest reward at the target — a capability the scripted
  controller was structurally incapable of.

**Retention demonstration (if H>1 architecture is used):**
- Performance of H>1 significantly exceeds H=1, AND temporal-shuffle comparison confirms
  the temporal sequence (not just marginal distribution) drives the benefit.

### 15.5 Which unresolved decisions block implementation

Decisions SD-1, SD-2, SD-3, SR-1, SR-2, SR-3, SR-4, ED-1 (confirmed), ED-2 must be
resolved before Stage 5 begins. See §14.4.

### 15.6 Whether the registered Gate C criterion can be applied without amendment

**No — amendment is required** for one of the following reasons:

**If the endpoint remains total return (recovery + survival):** The registered criterion
(≥50% of oracle in ≥4 seeds) can be applied without amendment, but the statistical
procedure must clarify whether a binomial test is applied (SR-1). The more serious issue
is that the scripted arms already achieve 100% of oracle return, so Gate C passing for a
learned receiver would not distinguish learning from gradient-following unless the
experiment explicitly controls for this.

**If the endpoint shifts to harvest return:** The oracle denominator must change (the
oracle earns zero harvest), requiring a versioned amendment to register the new oracle
design before training.

The minimum safe path is **Option A from §10.5**: confirm Gate C as an operational rule
(≥4 seeds individually meeting the 50% threshold), use the existing oracle denominator
(156.22), and add harvest-action return as a **secondary endpoint** that documents whether
learning achieved something beyond the scripted baseline. This requires no threshold change
and no oracle redesign, but it means Gate C pass by itself does not establish that learning
was necessary.

### 15.7 Whether the oracle and primary endpoint are sufficiently defined

**Oracle:** Sufficiently defined for the total-return endpoint. Denominator = 156.22.
Not defined for a harvest-action endpoint.

**Primary endpoint:** Insufficiently specified. Must choose between total return
(≥78.11/episode) and harvest return (requires new oracle) before training.

---

## 16. Exact Next Permissible Action

**No implementation is authorized.** The next permissible actions, in order, are:

1. **User resolves SD-1** (primary endpoint: total return or harvest return?).
   This is the master decision; all others depend on it.

2. **If total return endpoint confirmed:**
   - Resolve SR-1 (operational rule vs binomial test)
   - Resolve SR-2 (if binomial: N and k)
   - Resolve SR-3 (practical margin with zero harvest-only baseline)
   - Resolve SR-4 (ordered primary list)
   - Resolve SD-3 (authorized H values)
   - Then: create `manifests/stage5_execution_manifest.json`

3. **If harvest return endpoint adopted:**
   - Design a harvest-capable oracle (new controller: navigate to target, then HARVEST)
   - Register oracle design as a versioned amendment
   - Confirm oracle evaluation under Stage 4 conditions (same 8 configs)
   - Then resolve SR-1 through SD-3 as above
   - Then: create `manifests/stage5_execution_manifest.json`

4. **After manifest is frozen and authorized:**
   Proceed with Steps 3–11 of the execution sequence defined in `STAGE5_PREIMPLEMENTATION_AUDIT.md`.

**The only substantive new finding requiring immediate attention before any other decision:**

> The scripted OD-LGS receiver already achieves 100% of the oracle return (156.22) via
> recovery reward. Gate C, as written, is already satisfied by the existing frozen
> controller. Stage 5 must either (a) demonstrate that a learned receiver achieves this
> without hard-coded gradient following, with explicit controls, or (b) adopt a harvest-
> action endpoint that the scripted controller structurally cannot achieve. Without one of
> these, Stage 5 cannot distinguish learned capability from scripted gradient following.

---

## Final Verification

```
branch:            defect-correction-baseline
HEAD:              7042bcdf4c9e490ac86000a6863cc9737349d78e
git diff:          (empty — no tracked modifications)
git status:        ?? STAGE5_PREIMPLEMENTATION_AUDIT.md
                   ?? STAGE5_AUDIT_CORRECTIONS_AND_GATE_C_CLOSURE.md
                   (two untracked files only)
Training run:      None
Experiment run:    None
Minecraft:         Not launched
Protected files:   Unmodified (no write operations on existing files)
```

**New file created:** `STAGE5_AUDIT_CORRECTIONS_AND_GATE_C_CLOSURE.md` (this document)  
**Existing files modified:** None
