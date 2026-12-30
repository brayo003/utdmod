# Reward and Objective

Phase 2 trains a new skeleton policy with reinforcement learning in the headless combat
environment. Rewards are terminal/consequential combat outcomes with small shaping costs and
explicit penalties for invalid/blocked requests and passivity. They are not part of the Java
UTD equations and do not modify any UTD coefficient, state, or integration order.

## Reward specification
Implemented in `simulation_lab/marl_phase2/scripts/combat_env.py`:

| Event | Reward | Rationale |
|---|---:|---|
| Damage dealt to target | `+1.0 * damage_dealt` | Primary consequential objective (hit/kill target) |
| Target killed | `+8.0` | One-time terminal bonus for completing combat objective |
| Damage taken | `-0.5 * damage_taken` | Discourages trading health unnecessarily |
| Skeleton death | `-8.0` | Strong terminal failure penalty |
| Each decision step | `-0.02` | Mild time cost, discourages stalling |
| Blocked/fallback action | `-1.0` | Penalizes invalid requests/exploiting controller rejection |
| Missed shot | `-0.20` | Penalizes wasted shots |
| Movement action (APPROACH/RETREAT/REPOSITION/EVADE) | `-0.02` | Small motion cost, prevents free action spam |
| AIM action | `-0.01` | Small aiming cost |
| Timeout with target alive (90 steps) | `-8.0` | Strong penalty for non-engagement/passivity |

Per-step reward is summed over the terms triggered; blocked actions incur step cost + blocked
penalty and no movement/attack effect. Applied FIRE that hits gets damage reward and kill
bonus; applied FIRE that misses gets miss penalty. Timeout/death/kill terminate the episode.

Objective: maximize expected discounted return with `gamma = 0.97`, using PPO-style clipped
surrogate actor-critic (GAE `lambda = 0.95`, entropy `0.01`, value coef `0.5`, lr `0.0015`,
clip `0.2`, 4 epochs, minibatch 64, batch 16 episodes, 3000 episodes, grad clip 5.0, hidden
32 tanh shared actor/value, Adam, float64). The policy is stochastic during training and greedy
at evaluation/deployment. Fixed final checkpoint at the pre-registered 3000-episode budget; no
held-out checkpoint selection.

## Anti-exploit design and tests
`tests/test_environment.py::test_anti_exploitation_baselines_are_not_reward_positive`
checks that degenerate behaviors do not obtain positive reward:
- **HOLD only / retreat only / spam repeated invalid actions**: incur step/motion/blocked
  penalties and fail to kill the target, staying strongly negative.
- **Fire spam**: blocked by cooldown/validation; invalid requests get `-1.0` blocked penalty;
  misses get `-0.20`; no free reward.
- **No-target / invalid action**: validated fail-closed to HOLD with blocked penalty.
- **State farming / reset abuse**: episode terminates on kill/death/timeout; reward accumulated
  once per transition; per-episode RNG is deterministic from scenario seed; evaluation resets
  per scenario and reports independent episode returns, so repeatedly resetting cannot harvest
  positive return. `timeout` and stalling incur `-0.02/step` plus timeout penalty.
- **Reset determinism / condition boundaries** are separately tested in
  `test_environment_determinism_conditions_and_boundaries`.

## Comparison with behavioral competence
The policy is evaluated on observable behavioral distinctions rather than only scalar reward:
- engage/disengage: APPROACH vs RETREAT/HOLD movement shares and target-health/kill outcomes;
- advance/reposition: APPROACH and REPOSITION counts under cooldown/vanilla constraints;
- fire/withhold: shots per episode, fire rate, hit rate per shot, FIRE share vs AIM/HOLD;
- retreat/hold: RETREAT/HOLD/EVADE shares under target proximity and health;
- substrate response: fixed-state sensitivity to zeroed/shuffled substrate (see results).

## Important limitation
All A/B/C policies achieve high held-out kill rates (~0.94–1.00) and similar reward in this
2-D curriculum. Reward is a headless proxy, not a claim of Minecraft combat quality or live
transfer. The objective does not include a separate explicit "use substrate" bonus; any
substrate use must emerge from dynamics/observation conditioning. Held-out results show B did
not outperform A or C on reward, so no performance-benefit claim is made.
