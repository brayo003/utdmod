# Reward Pipeline Audit — Phase 12B

**Scope.** Trace the Tier‑1 reward from substrate/agent state to the recorded episode total for every backend (A1, A2, B, C, D), and establish whether the Phase 12A exact equality was a reward-accounting defect, an aggregation/rounding artifact, or a genuine consequence of the fixed policies.

**Evidence.** `results/stage_a_forensics.json` (`determinism_and_aggregation`, `per_timestep_equality`, `trace_follow_fixed_phase`, `substrate_ascent_bootstrap`). Original evidence verified first: **434/434 Phase 12A manifest hashes match, 0 missing, 0 mismatch.**

---

## 1. The reward path in code

Tier 1 (`tier == "common"`) calls one function for every backend:

- `comparative_environment.py:205‑218` loops agents, computes `yields[i]` during harvest (step 2), and calls
  `common_task_reward(action, harvest_value=yields[i], reward_survival, reward_resource)`.
- `reward_adapter.py:41‑47`:

```python
def common_task_reward(*, action, harvest_value, reward_survival, reward_resource):
    r = reward_survival
    if action == 0:            # HARVEST
        r += reward_resource * harvest_value
    return r
```

Constants: `REWARD_SURVIVAL = 0.01`, `REWARD_RESOURCE = 1.0`, `HARVEST_YIELD = 0.1`, `REGEN = 0.02`, `INITIAL_RESOURCE = 100.0` (`cstig_common.py:59‑70`).

Verified inputs:

| Input | Source | Backend-specific substitution? |
|---|---|---|
| `action` | agent's chosen action | no |
| `harvest_value` | `min(HARVEST_YIELD, resource[y,x])`, computed in `env.step` | no |
| `reward_survival` | constant 0.01 | no |
| `reward_resource` | constant 1.0 | no |
| regeneration | `resource += REGEN` (neutral, substrate-independent) | no |
| degradation / recovery | only computed in Tier 2 (`utd_native_reward`) | not used in Tier 1 |

There is no branch that selects a different reward for A1/A2/B/C/D in Tier 1. `utd_native_reward` is invoked only when `tier == "utd_native"`, which is UTD-only.

## 2. Determinism and aggregation

Each model's recorded Stage‑2 action log was replayed through the same environment and the per‑timestep rewards were re‑summed.

| Quantity | Result |
|---|---|
| max abs difference, replay total vs recorded total | **0.0** (exact, every backend/policy/mode) |
| max abs difference, replay harvest total vs recorded | **0.0** |
| max abs difference, `sum(per-step)` vs `rewards[:,i].sum()` | **8.704e‑13** worst case (A1/A2/B/C/D, `trace_follow_rest`) |

Interpretation: the simulator reproduces the recorded **reward values exactly**. The only nonzero number is the floating-point difference between Python's sequential `sum()` and numpy's pairwise summation in the aggregator — an aggregation-order effect of order 1e‑13, not a reward error. Agent and environment identifiers are correct: `rewards[t] = r` assigns the per‑agent vector, and grouping keys are `(tier, model, policy, mode)` with no cross‑agent mixing (replay reproducing totals exactly confirms this).

**Therefore: no reward-accounting defect, and no rounding/serialization artifact.** The equality is not created by the aggregator.

## 3. Where the equality actually arises — per‑timestep inspection

Per‑timestep reward vectors were compared across all backend pairs, using **each model's own recorded actions** and separately using a **fixed action stream** (Model C's actions applied to every backend).

### 3.1 Fixed action stream (isolates the reward function)

Under Tier 1, for a fixed action sequence the task state (positions + resource) is intentionally substrate-independent. Applying C's actions to A1/A2/B/C/D gave:

| Policy | All pairs equal at every timestep? | Max abs per‑step diff |
|---|---|---|
| `harvest_in_place` | yes | 0.0 |
| `harvest_rest_cycle` | yes | 0.0 |
| `resource_forager` | yes | 0.0 |
| `substrate_ascent` | yes | 0.0 |
| `trace_follow_rest` | yes | 0.0 |

This is the designed invariant: the common reward is a function of the common task state only. It also proves no backend-specific reward leaks in.

### 3.2 Own actions (what actually happened)

| Policy | Result across A1/A2/B/C/D |
|---|---|
| `harvest_in_place` | all pairs equal every step (diff 0.0) |
| `harvest_rest_cycle` | all pairs equal every step (diff 0.0) |
| `resource_forager` | all pairs equal every step (diff 0.0) |
| `trace_follow_rest` | all pairs equal every step (diff 0.0) |
| `substrate_ascent` | A1/A2/B/C identical to each other; **D differs** — per‑step diff **0.1** (open_uniform) / **0.02** (center_patch), over 800/799 steps |

So equality holds **at every timestep**, not only after aggregation. For `substrate_ascent` the difference also exists at every timestep (D harvests; A1/A2/B/C rest). There is no timestep at which the reward is identical and only the total differs, so aggregation cannot be the explanation.

## 4. Why each policy produced the rewards it did

- **`harvest_in_place`** — HARVEST every step; same task state ⇒ same harvest ⇒ same reward on all five backends (133.32 mean over blocks).
- **`harvest_rest_cycle`** — action depends only on `t`; identical ⇒ 79.4533 on all five.
- **`resource_forager`** — reads only the common resource field, which is substrate-independent in Tier 1 ⇒ identical (95.8867).
- **`trace_follow_rest`** — HARVEST for `t < 200`, **never HARVEST again**. Post‑200 trajectories do differ (A1: 1020 REST + 180 MOVE_E; B: 1198 MOVE_S + 2 REST; C/D: 1200 REST) but no harvest occurs and Tier‑1 survival is constant, so every timestep after 200 contributes exactly `0.01` on every backend. Reward = `0.01·steps + 1.0·harvest` = 28.0 per agent (open_uniform), identical (45.32 mean over blocks).
- **`substrate_ascent`** — on A1/A2/B/C the initial signals are all zero, so the policy RESTs forever and never harvests (reward = survival only, 8.0/agent ⇒ 16.0 mean). On D it HARVESTs unconditionally (1600 harvests, 88.0/agent on open_uniform ⇒ 133.32 mean). This is a policy/bootstrap effect, correctly measured.

## 5. Classification

| Category | Verdict |
|---|---|
| Reward-accounting defect | **No** |
| Aggregation/rounding artifact | **No** — equality holds per timestep; only 1e‑13 summation-order noise |
| Backend-specific reward substitution | **No** |
| Genuine consequence of fixed policies + Tier‑1 design | **Yes** |

The identical Tier‑1 rewards are a valid *measurement of these fixed policies*. They are not evidence that the substrates are equivalent, because the reward pathway is substrate-independent except through policy-mediated action differences (see `PHASE12B_FORENSIC_AUDIT_REPORT.md`, `POLICY_SENSITIVITY_REPORT.md`).
