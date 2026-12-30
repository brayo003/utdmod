# Phase 4 Observation and Action Contracts

**Schema IDs:** observation `utd-phase4-agent-obs-v1`, action `utd-phase4-action-v1`,
telemetry `utd-phase4-telemetry-v1`, model `utd-marl-phase4-model-v1` (version 1).  
**Preservation:** Phase 1/2 schemas (`utd-minecraft-skeleton-obs-v1` etc.) are untouched.

## 1. Observation contract

Every observation is finite float64, versioned by `obs_schema_id`, with dimension depending
only on the condition:

- **`A_BASELINE` (ordinary-only): 4 features.**
- **All other conditions (full): 10 features = 4 ordinary + 6 published-substrate features.**

### 1.1 Ordinary features (indices 0–3)

| Index | Name | Semantics | Hidden/future leakage? |
|---|---|---|---|
| 0 | `role_is_receiver` | 1.0 for the active learned decision/relay agent. Constant across all current Phase 4 decisions. | No |
| 1 | `phase_norm` | Task D phase 0/1 as 0.0/1.0; 0.0 in A/B/C/E. | No |
| 2 | `public_cue_a` | Task-specific public task state: Task B local receiver site index 0/1; Task C retention Δ/160; Task E distance/3; Task A/D 0.0. It never encodes the hidden bit. | No |
| 3 | `public_noise` | `(seed & 0xFFFF) / 65535`, independent of hidden task state; prevents feature-free constant input while documented as nuisance. | No |

These ordinary features are intentionally task-indexed and compact. In Task A and D feature 2
is constant zero (no information about the hidden bit), so baselines cannot exploit it.

### 1.2 Substrate features (indices 4–9), only in full-width conditions

Derived by sampling production `MinecraftObservationAdapter.sample` at the active observation
chunk and retaining blocks `SELF`, `W`, `E`, features `activation` (block base+0) and `memory`
(base+1), in production block order (production block order is SELF,N,S,W,E; compact indices
are SELF,W,E):

| Index | Name | Production source |
|---|---|---|
| 4 | `self_activation` | SELF block activation |
| 5 | `self_memory` | SELF block memory |
| 6 | `west_activation` | W block activation |
| 7 | `west_memory` | W block memory |
| 8 | `east_activation` | E block activation |
| 9 | `east_memory` | E block memory |

Active observation chunks: A/C at hub `(0,0)`; B at local hazard-site chunk (`±3,0` depending
on receiver site); D phase 0 at hub, phase 1 at relay decider `(11,0)`; E at receiver chunk
`(distance,0)` for distance 0–3.

**Features deliberately omitted to address Phase 2 defects:** all-zero North/South blocks,
unsupported resource sentinel (always 0), local in-chunk position, presence bitmask, baseline,
field depth, structural resistance, and field transport. These were either non-causal for task
decisions, redundant, or all-zero/saturated in Phase 2. No evaluation-only variable, hidden
bit, ground-truth site, future event, producer action, or private memory is in the policy
observation. Hidden bits appear only in post-hoc telemetry, not in observations.

### 1.3 Feature audit and normalization

Normalization is frozen in `results/normalization.json`: offset = 0 for all features; scale =
1.0 for ordinary features; substrate scale = `1 / max(train_std, 1e-4)` computed on
`B_SHARED` training-cohort calibration scenarios only (32 seed scenarios per task); **no upper
clamp**. `A_BASELINE` models use 4-D offset 0/scale 1. Held-out feature min/max/nonzero
fractions are audited in `results/analysis_summary.json` (`feature_audit`). Known structural
zeros (e.g., Task B W/E substrate features, Task A/D baseline `public_cue_a`, Task C memory at
early decisions) are retained with explicit scaling and reported in validation/analysis; they
are not silently clamped or dropped after freezing.

### 1.4 Schema validation

Java bridge emits `obs_schema_id`, `action_schema_id`, `action_names`, finite `obs`; Python
`validate_observation` checks schema IDs, dimension (4 vs 10 by condition), finiteness, and
action-name contract per task/phase. Invalid observations are rejected rather than zero-filled.
Java `Phase4TaskEnvironment` constructs only finite arrays and enforces dimensions in
`Phase4Contracts`.

## 2. Action contract (`utd-phase4-action-v1`)

Three discrete actions per task/phase; action index 0 is always safe `NOOP`:

| Task / phase | Action 0 | Action 1 | Action 2 |
|---|---|---|---|
| A | `NOOP` | `CHOOSE_0` | `CHOOSE_1` |
| B | `NOOP` | `STAY` | `EVACUATE` |
| C | `NOOP` | `CHOOSE_0` | `CHOOSE_1` |
| D phase 0 (A1 relay) | `NOOP` | `RELAY_0` | `RELAY_1` |
| D phase 1 (A2 decider) | `NOOP` | `CHOOSE_0` | `CHOOSE_1` |
| E | `NOOP` | `INVESTIGATE` | `RETURN` |

Validation semantics: requested action out of range (including `-1`) is recorded as
`action_valid=false`, `blocked_reason="ACTION_OUT_OF_RANGE"`, mapped to effective action 0,
and rewarded `-1.0`; stepping a done environment raises an error. No implicit action masking
is performed in the policy; invalid actions are tested and separately reported.

## 3. Reward contract

- Correct choice/decision: `+1.0`; incorrect: `-1.0`; `NOOP`: `-0.2`; invalid: `-1.0`.
- Task C: rewards at each retention checkpoint; primary episode metric is mean reward across
  the seven checkpoints, with per-Δ curves reported separately.
- Task D: A1 relay reward uses the same rule relative to hidden bit; A2 decider reward likewise;
  collective reward = `A1_reward + A2_reward + 0.5 * joint_success`; `joint_success` requires
  both A1 and A2 correct, reported separately from individual rewards.

## 4. Telemetry contract (`utd-phase4-telemetry-v1`)

Post-hoc per-decision telemetry (never fed to policies) includes: implementation/telemetry
schema ID, task, condition, scenario seed, phase, decision count, done, harness tick,
published epoch ID and tick, hidden bit, receiver site, distance, retention delta, event
presence (Task E), contribution call count/reported chunks/total impulse, contribution report
entries (call tick, target chunk, requested count, input/contributed chunks, skips, per-chunk
impulses), and optional candidate substrate probe (published activation/memory/field
depth/baseline/resistance/transport, present flag) for bounded primary-seed traces.

## 5. Condition semantics

| Condition | Contribution | Observation | Purpose |
|---|---|---|---|
| `A_BASELINE` | Enabled via seam | 4-D ordinary only | No useful UTD info baseline |
| `B_SHARED` | Enabled via seam | 10-D ordinary+substrate | Shared UTD candidate |
| `C_ABLATION` | Seam called with `enabled=false` | 10-D width (substrate baseline) | Pathway removed |
| `D_INTERVENTION` | Controlled 2× contribution count at designated site | 10-D | Oracle sufficiency intervention |
| `C_CLEARED` | Enabled | Substrate slice zeroed | Retrieval removed |
| `C_SHUFFLED` | Enabled | Substrate from independent opposite-hidden Java scenario | Content specificity |
| `C_IRRELEVANT` | Enabled | Fixed constant substrate vector | Non-specific feature control |
| `C_DELAYED` | Delayed until after all decisions | Substrate baseline at decision | Timeliness control |
| `C_WRONG` | Enabled at opposite/sham site | 10-D | Location-specificity control |

**Implemented / Tested:** schemas, dimensions, invalid-action handling, bridge validation,
normalization/parity. **Not established:** any outcome benefit (see evaluation reports).
