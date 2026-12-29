# Extension Guide

Extensions must preserve the canonical model unless a new, clearly labeled and
separately validated research variant is intended.

## Rules

1. **Do not edit** `src/utd_marl/_canonical/*`. The digests are pinned.
2. Prefer adding a new module or subclass around `Substrate` / `UTDEnvironment`.
3. Keep reference config/evidence untouched. Add a new profile or experiment
   directory with its own protocol and manifest.
4. Separate **environment task** changes from **UTD substrate** changes. If you
   change equations or coefficients, label it as a new model, not UTD reference.
5. Preserve evidence distinctions and never overwrite historical files.

## Adding an environment

Implement `utd_marl.interfaces.EnvironmentProtocol`:

```python
class MyEnv:
    def reset(self): ...
    def step(self, actions): ...  # returns obs, rewards, dones, info
    def observe(self): ...
    def get_state(self): ...
```

For UTD physics, compose `Substrate`:

```python
from utd_marl import Substrate
sub = Substrate(grid_size=(16, 16), backend="accelerated")
sub.apply_interaction((x, y), impulse=0.12, extent=1.0)
state = sub.get_state((x, y))
```

You may also subclass `UTDEnvironment` and call `super().reset()`/`step()`,
using `self.unwrapped` to read positions/substrate. New reward semantics belong
in the new environment, not in canonical files.

## Adding an agent or trainer

Implement `AgentProtocol` (`reset`, `act`, `metadata`) or wrap a policy. Train
against the canonical environment's returned observations/rewards without
changing observation order or reward constants. Log seeds, code/config hashes,
episode files, and all endpoints. For historical-style two-head receiver
experiments see the Stage 5C/5D/5E protocols in `evidence/` and the original
research tree scripts under
`multi_agent/comprehensive_resolution/results/stage5{d,e}_*/scripts/`.

## Adding a future experimental control

The `experimental` profile lists candidate controls but keeps them disabled and
unimplemented. To actually study one:

1. Create a new profile (e.g. `experimental_decay_v1.json`) with explicit
   changed parameters and status `unvalidated_experimental`.
2. Make code changes in a new module, never in `_canonical`.
3. Pre-register endpoints, margins, seeds, and statistical unit.
4. Validate parity where parameters are unchanged and document divergence for
   changed parameters.
5. Store new reports/results separately; update `evidence/CLAIM_LEDGER.md`
   without modifying old entries' meaning.

## Adding a config

Use `UTDEnvironment(config="path/to/profile.json")`. `validate_config` currently
accepts only schemas/profile statuses described in `docs/CONFIGURATION_REFERENCE.md`;
new experimental profiles should either be handled outside `validate_config` or
extend validation while keeping reference invariants strict.

## Packaging a new backend

A new backend must expose the `Grid`-like interface (`.p`, `.coords`, `.states`,
`.integrate(impulse_fn, extent_fn)`) and pass bit/parity tests against the
reference for unchanged math. Add its own digest pin and explicit activation;
never alter the existing pin for `accelerated_substrate.py`.

## Testing expectations

Add tests for: deterministic reproducibility, reference parity (if unchanged
math), snapshot/serialization, invalid inputs, config invariants, and evidence
manifest/hash integrity. Run `scripts/validate.sh` and
`scripts/clean_env_validate.sh` before handoff.
