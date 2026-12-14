# Phase 14 — Autonomous Discovery of UTD Substrate Usefulness

Generated: 2026-12-14T12:20:46Z

All learned behaviour below comes from the unchanged production environment. No dwell, deposit or return strategy was scripted.

## Headline finding

**UTD autonomous self-conditioning was not demonstrated** within this budget. The learned policy produced recovery 0.00 and total 59.31, against a matched local-harvest total of 88.00.
- Zeroing the substrate observation changed the total to 8.00, so the policy does use substrate information; it does not use it to recover profitably.
- Under the same update budget, the simpler pheromone arm did learn recovery (54.02) and scored 142.02, versus 59.31 for UTD. Its substrate lacks UTD's activation gate and degradation term, so this is a discoverability contrast, not a pure efficiency ranking.

## 14A — Infrastructure and PPO readiness

- Observation dimension 32: True
- Border movement clamped: True
- Collision denied: True
- Reward identity holds: True
- M-ablation zeroes M only: True
- Resource-only zeroes all substrate: True
- Scramble changes observation but not memory: True / True
- Weights moved on update: True
- Checkpoint loaded: True
- Resume incremented update count: True
- GAE delayed-spike match: True
- GAE concatenated-episode match: True

## Credit assignment (gamma, lambda from real traces)

- gamma = 0.995, lambda = 1.0
- Discounted preference for self-return holds: True
- GAE zero-value preference holds: True
- gamma^500 = 8.157e-02, (gamma*lambda)^500 = 8.157e-02
- Critic capacity on scripted trace: MSE 695.379 -> 41.890, corr 0.504
- The fitted critic did not beat a constant-return baseline. With lambda=1.0 the advantage is Monte Carlo, so the credit horizon does not depend on the critic; the critic only supplies a baseline.
- Scripted dwell diagnostic (production substrate, not a policy):
  - harvest 100: total 30.14, recovery 12.15, first recovery after 76 rest steps
  - harvest 200: total 77.40, recovery 49.40, first recovery after 82 rest steps
  - harvest 300: total 107.40, recovery 69.40, first recovery after 84 rest steps
  - harvest 500: total 124.86, recovery 66.87, first recovery after 83 rest steps

## 14B — Single-agent PPO

- UTD policy final training return: 46.192; evaluation total 59.306, recovery 0.000
- Resource-only policy final training return: 62.282; evaluation total 87.995
- Maximum recovery seen in any UTD training rollout: 0.000 over 40 stochastic updates
- Scripted local harvest total: 87.995

## 14C — Substrate dependence

- Intact total 59.306, zeroed 8.000, local 87.995
- Beats local: False; has recovery: False; depends on substrate: True
- Self-conditioning demonstrated: False
- Permuted-substrate total: 32.613

## 14D — Two independent agents

- Action-matched partner gain (agent 1 recovery): 0.000
- Free-running partner gain: 0.000
- Partner dependence demonstrated: False

## 14E — Held-out and simpler-memory comparison

- scarce_patch: intact 59.698, zeroed 8.000
- two_patches: intact 49.137, zeroed 8.000
- wide_patch: intact 59.080, zeroed 8.000
- Low-resource intact: 8.274
- Shifted-start intact: 51.406
- The policy did not generalise to the low-resource condition (8.274); it received survival reward only.
- Deterministic repeat: True
- Wide-patch improvement first -> final: 51.080
- UTD total 59.306 vs pheromone 142.025 (difference -82.719)

## Scientific conclusion

Self-conditioning was **not demonstrated** within this budget. The learned policy did not satisfy all three pre-registered criteria. This is a bounded training result, not evidence that the substrate is useless.

The comparative arm is informative: the simpler pheromone memory, which has no activation gate before recovery, was learned to exploit recovery under the same budget, while UTD was not. The scripted diagnostic shows why: UTD recovery first appears only after a long consecutive rest, so a feed-forward policy must stumble onto a sustained behaviour before any reward gradient exists. That is an exploration obstacle created by the activation gate, not a failure of the PPO implementation or the discount.

- Criteria: beats local = False, has recovery = False, depends on substrate = True.
- Partner dependence demonstrated = False. Two agents exploiting their own deposits would not establish cooperation.
- On the matched centre-patch evaluation, UTD total was 59.31 and the simpler pheromone arm 142.02. This single budget does not establish a general comparative advantage in either direction.
- Exploration context: scripted recovery first appeared after 76-84 consecutive rest steps. The profitable dwells needed 83 rest steps before their first recovery reward. A feed-forward policy exploring actions nearly uniformly is unlikely to produce such a run by chance, which is the central obstacle to autonomous discovery in this configuration.

## Prohibitions honoured

- no special reward for depositing substrate
- no scripted 500-step dwell in any learned policy
- no instruction to return to a deposited cell
- no direct communication channel between agents
- no change to production substrate equations
- no change to harvest or recovery reward coefficients
- no seed selection presented as representative
- no claim of cooperation from two agents exploiting their own deposits

Cooperation is not claimed unless the partner causal test shows a matched loss when the partner's deposition is suppressed.
