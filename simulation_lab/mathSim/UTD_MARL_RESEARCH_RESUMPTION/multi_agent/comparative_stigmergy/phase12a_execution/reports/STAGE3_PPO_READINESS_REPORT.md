# Stage 3 — PPO Readiness Report (no training)

**Phase 12A, Stage 3.** This stage checks whether the validated comparative environment can feed the existing PPO interface. It does **not** train PPO, does **not** run a learning campaign, and does **not** modify production code.

- PPO import: ok
- Training updates performed: `0`.
- Checks: `170`; failed/blocking checks: `12`.

## 1. Compatibility matrix

`obs` = observation shape/dtype/finite; `mask` = capacity-controlled structural zeros; `episode` = fixed-action 12-step episode + termination; `repeat` = identical seed/actions reproduce obs, rewards, resource and fields; `fwd` = actor/critic forward; `act` = deterministic action selection; `save` = production `PPOAgent.save_checkpoint`; `round` = direct module state-dict round-trip; `load` = production `PPOAgent.load_checkpoint`; `buf` = rollout buffer.

| model | tier | mode | obs dim | obs | mask | episode | repeat | fwd | act | save | round | load | buf |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A1 | common | native | 12 | yes | — | yes | yes | NO | — | — | — | — | — |
| A1 | common | cc | 32 | yes | yes | yes | yes | yes | yes | NO | yes | yes | yes |
| A2 | common | native | 12 | yes | — | yes | yes | NO | — | — | — | — | — |
| A2 | common | cc | 32 | yes | yes | yes | yes | yes | yes | NO | yes | yes | yes |
| B | common | native | 17 | yes | — | yes | yes | NO | — | — | — | — | — |
| B | common | cc | 32 | yes | yes | yes | yes | yes | yes | NO | yes | yes | yes |
| C | common | native | 32 | yes | — | yes | yes | yes | yes | NO | yes | yes | yes |
| C | common | cc | 32 | yes | yes | yes | yes | yes | yes | NO | yes | yes | yes |
| C | utd_native | native | 32 | yes | — | yes | yes | yes | yes | NO | yes | yes | yes |
| C | utd_native | cc | 32 | yes | yes | yes | yes | yes | yes | NO | yes | yes | yes |
| D | common | native | 7 | yes | — | yes | yes | NO | — | — | — | — | — |
| D | common | cc | 32 | yes | yes | yes | yes | yes | yes | NO | yes | yes | yes |

## 2. Blockers (must be resolved before any learning campaign)

| # | check | model | tier | mode | detail |
|---|---|---|---|---|---|
| 1 | `ppo_forward` | A1 | common | native | `obs_dim=12: RuntimeError('mat1 and mat2 shapes cannot be multiplied (2x12 and 32x12)')` |
| 2 | `ppo_checkpoint_save_api` | A1 | common | cc | `obs_dim=32: NameError("name 'buffer' is not defined")` |
| 3 | `ppo_forward` | A2 | common | native | `obs_dim=12: RuntimeError('mat1 and mat2 shapes cannot be multiplied (2x12 and 32x12)')` |
| 4 | `ppo_checkpoint_save_api` | A2 | common | cc | `obs_dim=32: NameError("name 'buffer' is not defined")` |
| 5 | `ppo_forward` | B | common | native | `obs_dim=17: RuntimeError('mat1 and mat2 shapes cannot be multiplied (2x17 and 32x17)')` |
| 6 | `ppo_checkpoint_save_api` | B | common | cc | `obs_dim=32: NameError("name 'buffer' is not defined")` |
| 7 | `ppo_checkpoint_save_api` | C | common | native | `obs_dim=32: NameError("name 'buffer' is not defined")` |
| 8 | `ppo_checkpoint_save_api` | C | common | cc | `obs_dim=32: NameError("name 'buffer' is not defined")` |
| 9 | `ppo_forward` | D | common | native | `obs_dim=7: RuntimeError('mat1 and mat2 shapes cannot be multiplied (2x7 and 32x7)')` |
| 10 | `ppo_checkpoint_save_api` | D | common | cc | `obs_dim=32: NameError("name 'buffer' is not defined")` |
| 11 | `ppo_checkpoint_save_api` | C | utd_native | native | `obs_dim=32: NameError("name 'buffer' is not defined")` |
| 12 | `ppo_checkpoint_save_api` | C | utd_native | cc | `obs_dim=32: NameError("name 'buffer' is not defined")` |

These are readiness failures, not experimental results. They are reported as-is; no production file was edited to make them disappear.

## 3. What passed

- Both observation modes are produced with the documented dimensions, `float32`, no NaN/Inf, and the CC structural-zero mask is respected.
- Fixed-action episodes run for every Tier-1 backend in both modes, return finite two-agent rewards, terminate at `max_steps`, and keep resources bounded.
- Reset/seed/action replay is exactly reproducible within a fresh process, and live environment instances do not share mutable state.
- Tier-2 correctly rejects non-UTD backends; only `C/UTD` is accepted.
- Where the PPO input dimension is 32, actor/critic forward, deterministic action selection, weight round-trip, checkpoint loading and the rollout buffer all work.

## 4. Specific incompatibilities found

- `PPODiscreteActor`/`PPOCritic` use `nn.Linear(32, observation_dim)` when `observation_dim < 32`. That layer expects 32 input features, but the native observation for A1/A2/B/D has 12/12/17/7 dimensions. The native low-dimensional path therefore fails at the first forward pass unless the caller pads/adapts the observation to 32 dimensions or uses a corrected projection. This is a property of the existing PPO module, not of the comparative environment.
- `PPOAgent.save_checkpoint` references an undefined name `buffer` while assembling its config. The call raises `NameError` before writing the file. The load path and direct module state-dict round-trip work; only the convenience save API is blocked.

## 5. Interpretation

The environment is ready to supply 32-D capacity-controlled observations and the PPO actor/critic math is usable at that width. Native observations are not drop-in compatible with the existing PPO input projection below 32-D, and the checkpoint convenience method needs a one-line production fix before a campaign. No PPO training was attempted, so this stage says nothing about learnability, sample efficiency, or comparative performance.

## 6. Evidence

- `results/stage3/STAGE3_PPO_READINESS.json`
- `reports/STAGE3_PPO_READINESS_REPORT.md`
- Checkpoint probes: `results/stage3/checkpoint_probes`