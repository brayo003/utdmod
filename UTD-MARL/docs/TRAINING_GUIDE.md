# Training Guide

## Scope of this release

Release 0.1.0 ships the validated substrate/environment stack, not the
historical PPO/linear two-head training pipelines or their checkpoints. The
`training` config profile describes a Stage 5D-style envelope (4 agents, 8000
steps, 32×32, `coupling=false`) with all model invariants unchanged. It does not
by itself reproduce historical training results.

## Before training

1. Fix a protocol: seeds, layouts, split, conditions, action space, episode
   length, reward, metric, statistical unit, margin, alpha, and exclusions.
2. Preserve the canonical observation/action/reward contract. Do not hide
   masks or rewards changes inside an agent.
3. Record source/config hashes and backend mode. Use `stagec_backend` activation
   through `UTDEnvironment`; accelerated backend digest is verified.
4. Keep raw episodes/checkpoints outside the release evidence tree, or in a new
   clearly named experiment directory.

## Building a simple trainer

The environment exposes per-agent 32-D observations and per-agent rewards:

```python
import numpy as np
from utd_marl import UTDEnvironment

env = UTDEnvironment("training", arm="A", seed=0, grid_size=(32, 32),
                     n_agents=4, max_steps=8000, coupling=False)
obs = env.reset()
for t in range(env.max_steps):
    # Replace with your policy/action selection.
    actions = [1] * env.n_agents  # REST placeholder
    obs, rewards, dones, info = env.step(actions)
    # Update learner from (obs_prev, actions, rewards, obs, dones)
    if all(dones):
        break
```

For small smoke training use overrides such as `grid_size=(8,8)`,
`max_steps=200`, and fewer agents. Never report smoke settings as confirmatory
endpoints.

## Historical receiver pattern (Stage 5C/5D/5E)

Historical task-specific receivers were linear two-head policies: first choose
one of four directions (or a side), then choose exploit (`HARVEST`) vs `REST`
repeated for a fixed number of steps (e.g. 8). Conditions included:
A ordinary observations, B full UTD fields, C zeroed substrate, D spatially
scrambled blocks, E/F scalar pheromone baselines, and causal transforms such as
destroy/read-only/compete/distant/removal/decay.

Important lessons from those runs:

- The Stage 5D learned depositor failed because the task rewarded any harvest
  equally; a constant direction was sufficient. A meaningful depositor task must
  reward creating an asymmetric, non-constant trace.
- One training seed per condition (Stage 5C) is not replication; translations
  of the same two cells are not independent configurations.
- Stage 5E D3 used new training seeds `(2000, 2100, ..., 2700)` and frozen
  protocols; its directory is historically incomplete (no final report;
  `D3_removal` lacks summary JSON).
- Never select thresholds or conditioning after inspecting evaluation returns.

## If you add a new training experiment

Follow `docs/EXTENSION_GUIDE.md`: new profile/module, pre-registered endpoints,
paired seed-level statistical unit, controls for ordinary observations and
pheromone/sham channels, and explicit separation of substrate information from
consequential recoverability. Report negative results and failed margins.
