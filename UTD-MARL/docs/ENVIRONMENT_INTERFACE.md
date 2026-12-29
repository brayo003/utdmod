# Environment Interface

The package exposes `utd_marl.UTDEnvironment` (and `make_environment`) around
the canonical `ma_env.make_ma_env`. The protocol is intentionally small:
`reset`, `step`, `observe`, `get_state` (plus snapshot/restore for shared arms).

## Construction

```python
from utd_marl import UTDEnvironment, make_environment

env = UTDEnvironment(
    config="reference",   # bundled profile name or JSON path/dict
    arm="A",              # "A" shared, "B" private, "C" shuffled coupling, "D" sender suppressed
    backend=None,         # override "accelerated" | "reference"; default from config
    seed=0,               # explicit RNG seed passed to canonical factory
    grid_size=(8, 8),     # optional overrides validated against allowed keys
    n_agents=2,
    max_steps=100,
)
```

Allowed override keys: `grid_size`, `n_agents`, `max_steps`,
`impulse_magnitude`, `resource_regen_rate`, `harvest_yield`, `coupling`,
`kappa_cap`, `kappa_regen`, `M_ref`, `shadow_sender`, `obs_mode`,
`suppress_agents`. Unknown keys raise `ValueError`. Config profiles validate
model invariants before use; `experimental` is a disabled, inspectable template
(loading it is only for template inspection and all future controls remain off).

## Methods and properties

| Member | Description |
| --- | --- |
| `reset() -> list[np.ndarray]` | Reinitialize canonical env and return one 32-D float32 observation per agent. |
| `step(actions) -> (obs, rewards, dones, info)` | Validate action count/range, call canonical step, return obs, per-agent float rewards, per-agent bool done, info dict. |
| `observe() -> list[np.ndarray]` | Current observations without stepping. |
| `get_state(include_substrate=False) -> dict` | JSON-friendly state: profile, arm, backend, seed, t, max_steps, grid_size, n_agents, positions, resource field, last_records; optionally full substrate snapshot. |
| `snapshot() -> dict` | Shared arms only: full environment snapshot (config, overrides, time, positions, resource, substrate, last_records). |
| `restore(snapshot) -> None` | Restore matching arm/backend/grid snapshot; exact next-step replay verified in tests. |
| `save_snapshot(path)` / `load_snapshot(path)` | JSON persistence helpers. |
| `unwrapped` | Underlying canonical `MATwoAgentEnv` (advanced/research use). |
| `n_agents`, `n_actions`, `obs_dim`, `max_steps`, `grid_size` | Intrinsic environment dimensions (defaults 2, 6, 32, 800, `(32,32)` under reference). |

## Arms

| Arm | Canonical behavior |
| --- | --- |
| `"A"` | Shared substrate; coupling input real (coupling itself off by default in reference profile). |
| `"B"` | One private `AccelGrid` per agent; resource coupling uses mean/agent-specific routing. |
| `"C"` | Shared substrate, coupling input spatially shuffled. |
| `"D"` | Shared substrate with default suppression of agent 0's impulse; `suppress_agents` can override. |

Arms B/C/D semantics are part of the canonical research implementation and are
provided unchanged. Snapshot/restore is deliberately restricted to shared,
non-shadow arms to avoid pretending private/shadow state was captured.

## Action and observation contract

- Actions: integers `0=HARVEST, 1=REST, 2=MOVE_N, 3=MOVE_S, 4=MOVE_E, 5=MOVE_W`.
- Simultaneous movements into one cell cancel for both agents (stay put).
- Observation: 32-D float32 per agent, order documented in
  `docs/SUBSTRATE_VARIABLES.md`.
- Reward: canonical production decomposition, unchanged:
  `1.0*yield - 0.5*max(0,ΔD) + 0.01 + 0.3*M*[A<0.01 & M>0.1]`.
- Done: true for all agents when `t >= max_steps`.

## Custom environments

Implement `utd_marl.interfaces.EnvironmentProtocol` (`reset`, `step`, `observe`,
`get_state`) and delegate substrate dynamics to `Substrate` if UTD physics is
needed. See `examples/04_custom_environment.py`. A custom environment must not
be presented as the validated UTD-MARL task unless it preserves the canonical
semantics and is separately validated.
