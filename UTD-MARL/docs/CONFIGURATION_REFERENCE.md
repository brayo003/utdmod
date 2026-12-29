# Configuration Reference

Profiles are JSON files in `src/utd_marl/configs/` and are also accessible by
name through `utd_marl.load_config` / `utd_marl.config_summary`.

## Common schema

| Key | Meaning |
| --- | --- |
| `schema_version` | Must be `1`. |
| `profile` | `reference`, `training`, `evaluation`, or `experimental`. |
| `status` | Validated status string; experimental must be `unvalidated_template_disabled`. |
| `backend` | `"accelerated"` (default; digest-pinned) or `"reference"` (Python Grid). |
| `environment` | Objects passed to `make_ma_env` after validation. |
| `model_invariants` | Declares equations/parameters/actions/observation/reward preserved. Validator enforces key invariants. |
| `provenance` | Source paths and notes (informational). |

### `environment` keys

| Key | Validated reference value | Notes |
| --- | --- | --- |
| `grid_size` | `[32, 32]` | Width, height of complete grid. |
| `n_agents` | `2` | Training profile uses `4`. |
| `max_steps` | `800` | Training uses `8000`. |
| `impulse_magnitude` | `0.12` | Production impulse per harvest. |
| `resource_regen_rate` | `0.02` | Resource regeneration rate. |
| `harvest_yield` | `0.1` | Max resource removed per harvest. |
| `coupling` | `false` | Explicitly off for reference (factory default is `true`). |
| `kappa_cap`, `kappa_regen` | `0.0` | Coupling gains off. |
| `M_ref` | `0.05` | Coupling saturation scale if ever enabled experimentally. |
| `shadow_sender` | `false` | Instrumentation off. |
| `obs_mode` | `"full"` | Other canonical modes: `m_ablation`, `resource_only`. |
| `suppress_agents` | `null` | Arm default; override in factory for arm D. |

### `model_invariants` enforced

- `utd_equations_modified` must be `false`.
- `validated_parameters_preserved` must be `true`.
- `actions` must equal `["HARVEST","REST","MOVE_N","MOVE_S","MOVE_E","MOVE_W"]`.
- `observation_dim` must be `32`.
- Reward coefficients must equal resource `1.0`, degradation `-0.5`, recovery
  `0.3`, survival `0.01`, initial_resource `100.0`.

## Bundled profiles

### reference

Canonical validated task envelope for two agents on 32×32 with 800 steps,
explicit `coupling=false`, accelerated backend. Use this for any claim of
reference behavior.

### training

Same substrate/observation/reward invariants with the Stage 5D-style envelope:
4 agents, 8000 steps, 32×32, `coupling=false`. Contains a non-binding
`training.seed_list` example. This release does not include a trainer and does
not claim a new training campaign.

### evaluation

Two agents, 800 steps, 32×32, plus example seed list 0–7. Envelope only; not a
reconstruction of historical evaluation endpoints.

### experimental

Disabled template. `future_experimental_controls.enabled=false` and
`implemented=false` are enforced by `validate_config(..., allow_experimental=True)`.
It documents future controls only:

- memory decay parameter changes,
- depth decay parameter changes,
- recovery eligibility threshold changes,
- deposition dwell duration changes,
- longer environment episodes.

None are active or validated. Do not copy them into reference behavior without a
new pre-registered protocol and separate validation.

## Loading examples

```python
from utd_marl import load_config, validate_config
cfg = load_config("reference")
validate_config(cfg)
exp = load_config("experimental")
validate_config(exp, allow_experimental=True)  # inspection only
```

`environment_kwargs(cfg)` returns validated kwargs for `UTDEnvironment`.
`UTDEnvironment` also accepts explicit overrides (e.g. `grid_size=(8,8)`,
`n_agents=1`, `max_steps=30`) for examples/tests; overrides are not silently
written back into profiles.
