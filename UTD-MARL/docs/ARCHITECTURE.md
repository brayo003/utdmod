# Architecture

## Design principle: one canonical implementation

The package is an adapter and provenance layer around the validated research
implementation. It does not fork or reimplement UTD physics. The only executable
model code is the six byte-identical canonical files in
`src/utd_marl/_canonical/`.

```text
Application / example / test
        │
        ├── Substrate (substrate.py)
        │      ├── validate backend digest
        │      ├── route per-cell impulse/extent
        │      └── snapshot / restore JSON
        │
        └── UTDEnvironment (environment.py)
               ├── config validation (config.py)
               ├── stagec_backend.activate(mode)
               ├── ma_env.make_ma_env(arm, ...)
               │      ├── MATwoAgentEnv (ma_env.py)
               │      │      └── Stage3Env (phase8_stage3_env.py)
               │      │             └── FaithfulMARLEnv (faithful_marl_env.py)
               │      └── Grid = AccelGrid (accelerated_substrate.py)
               │                    or Grid (java_faithful_substrate.py)
               └── reset / step / observe / snapshot
```

### Import bootstrap

The canonical modules use absolute imports such as
`from java_faithful_substrate import Grid, JParams`. They are copied without
edits. `utd_marl.bootstrap.install_canonical_path()` inserts the
`_canonical/` directory at the front of `sys.path` at package import time.
Consequently, `import faithful_marl_env` resolves to the byte-identical
packaged copy, and `stagec_backend.activate()` rebinds the module-global `Grid`
exactly as in the original experiments.

### Backend switch

- `backend="reference"` uses `java_faithful_substrate.Grid`.
- `backend="accelerated"` uses `accelerated_substrate.AccelGrid`, a float64
  Numba re-expression with `fastmath=False`. The wrapper verifies
  `stagec_backend.accelerated_sha256() == ADOPTED_ACCEL_SHA256` before use.
  `AccelGrid` mirrors the frozen `State` objects in `grid.states` so the frozen
  environment code requires no edit.

### Environment layers

1. `FaithfulMARLEnv` implements actions (HARVEST, REST, four moves), movement
   collision rule, resource depletion/regeneration, substrate integration,
   reward decomposition, 32-D observations, and done handling.
2. `Stage3Env` adds optional successional-fertility coupling to resource
   regeneration/capacity (default off; with kappa=0 or coupling off it is
   bit-identical to the base env).
3. `MATwoAgentEnv` implements arms A–D: shared substrate, private per-agent
   substrates, shuffled coupling input, and sender suppression, plus optional
   shadow-sender instrumentation. `ma_env.make_ma_env` is the factory.
4. `UTDEnvironment` is a stable public wrapper: profile validation, explicit
   defaults, action bounds checks, get_state/observe, and shared-arm
   snapshot/restore. `unwrapped` remains available for advanced research use.

### Data flow in a step

`UTDEnvironment.step(actions)` → canonical `MATwoAgentEnv.step`:

1. Resolve simultaneous movement (collision means both stay).
2. Harvest: deplete resource, add per-agent production impulse (`0.12`) and
   extent (`1.0`) at harvested cell.
3. Capture pre-step fieldDepth per agent.
4. Integrate substrate once (shared) or per private grid via canonical
   `Grid.integrate` / `AccelGrid.integrate` (synchronous snapshot).
5. Regenerate resource with inhibition `1/(1+A+D)`; optional W2 coupling if
   enabled by an experimental caller (off in reference profile).
6. Compute reward and records; increment time; return observations, rewards,
   done list, info.

### Snapshot boundaries

- `Substrate.snapshot()` captures grid size, params, and all 13 state fields per
  cell. Restoring rebuilds an `AccelGrid` from states when accelerated.
- `UTDEnvironment.snapshot()` captures shared arm positions, resource field,
  time, last records, and substrate snapshot. Private/shadow arms reject
  snapshots rather than risk incomplete restoration.

### Evidence separation

Historical reports/protocols/summaries are copied into `evidence/` and indexed;
they are not executable package defaults. The only derived evidence file is
`evidence/summaries/stage5e_derived_identification_rates.json`, clearly labeled
as a read-only recomputation from existing episode files.
