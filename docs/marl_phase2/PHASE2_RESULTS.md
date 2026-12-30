# Phase 2 Scientific Results

All numbers below are from `simulation_lab/marl_phase2/results/phase2_results_summary.json`
(computed by `scripts/analyze_results.py` from frozen evaluation outputs), with config
`simulation_lab/marl_phase2/configs/training_config.json`. Held-out evaluation uses
`substrate_traces/heldout_traces.json` (40 traces x 96 steps, generator seed 20262003), 80
scenarios (seeds 610000..610079, offset 0), separate from training traces/seeds. Training uses
`train_traces.json` (64 x 96, seed 20262001). `eval_traces.json` was development only.

Training: 5 pre-registered seeds per condition (2001..2005), conditions A/B/C, 3000 episodes
each, 15 runs all succeeded (`training_summary.json`, `results/train/*`, `train_logs/*`,
`checkpoints/*`). Selection predeclared before held-out evaluation: condition B, first seed
2001, final checkpoint at fixed 3000-episode budget (selected by protocol position, not
held-out return).

## 1. Training vs held-out summary (mean across 5 seeds, 95% CI)
| Condition | Train last-100 reward | Train kill | Held-out reward | Held-out kill | Held-out death | Held-out timeout |
|---|---:|---:|---:|---:|---:|---:|
| A combat-only 18-D | 20.784 [20.286, 21.282] | 0.980 | 21.194 [20.480, 21.907] | 0.995 | 0.005 | 0.000 |
| B full 55-D UTD | 20.090 [19.325, 20.855] | 0.978 | 18.060 [14.769, 21.352] | 0.938 | 0.055 | 0.0075 |
| C same arch, masked | 20.499 [19.828, 21.171] | 0.980 | 19.521 [18.176, 20.867] | 0.968 | 0.033 | 0.000 |

Held-out secondary metrics:
- A: mean steps 28.38, hit rate/shot 0.660, damage dealt 17.998, damage taken 5.374.
- B: mean steps 29.17, hit rate/shot 0.692, damage dealt 17.717, damage taken 7.457.
- C: mean steps 28.69, hit rate/shot 0.639, damage dealt 17.932, damage taken 6.499.

## 2. Seed-level held-out results (80 scenarios per seed)
| Seed | A reward / kill / death | B reward / kill / death | C reward / kill / death |
|---:|---|---|---|
| 2001 | 20.877 / 0.988 / 0.013 | 20.225 / 0.988 / 0.013 | 19.991 / 0.988 / 0.013 |
| 2002 | 21.842 / 1.000 / 0.000 | 13.782 / 0.875 / 0.100 | 18.823 / 0.963 / 0.037 |
| 2003 | 21.587 / 1.000 / 0.000 | 19.982 / 0.963 / 0.037 | 20.833 / 0.975 / 0.025 |
| 2004 | 21.269 / 0.988 / 0.013 | 18.993 / 0.950 / 0.050 | 19.896 / 0.988 / 0.013 |
| 2005 | 20.393 / 1.000 / 0.000 | 17.320 / 0.912 / 0.075 | 18.063 / 0.925 / 0.075 |

Selected model `B_seed2001`: reward 20.225 CI [18.795, 21.654], kill 0.988, death 0.013,
timeout 0, mean steps 28.91, hit rate/shot 0.696, damage dealt 17.986, damage taken 5.576.

Pairwise effects (seed-level, n=5 paired; scenario-level n=80 paired):
- B − A reward: seed mean −3.133, 95% CI [−6.727, 0.460], Cohen's dz = −1.083; scenario mean
  −3.133, CI [−4.797, −1.469], dz = −0.585. Kill: seed −0.058 CI [−0.118, 0.003], dz −1.176.
- B − C reward: seed mean −1.461, 95% CI [−4.013, 1.090], dz = −0.711; scenario mean −1.461,
  CI [−3.321, 0.399], dz = −0.244. Kill: seed −0.030 CI [−0.073, 0.013], dz −0.859.
- Interpretation: all conditions learn competent headless combat (high kill rates), but
  **B shows no held-out performance benefit over A or C**; point estimates are lower, with
  substantial seed variance and B seed 2002 notably weaker.

## 3. Condition D substrate interventions on all 5 B seeds (80 scenarios each)
| Intervention | Mean reward (5 seeds) | 95% CI | Paired diff vs baseline | 95% CI |
|---|---:|---|---:|---|
| Baseline B | 18.060 | [14.769, 21.352] | — | — |
| D_remove_obs (zero substrate+presence at inference; env dynamics tied to trace) | 4.000 | [−21.425, 29.426] | −14.060 | [−37.437, 9.316] |
| D_shuffle_obs (other trace substrate at inference; env tied) | 18.200 | [15.890, 20.510] | +0.140 | [−2.316, 2.595] |
| D_env_decoupled_remove_obs (zero substrate inference + exposure=0 dynamics) | −30.037 | [−57.071, −3.002] | −48.097 | [−72.353, −23.842] |

Per-seed reward (baseline / remove / shuffle / decoupled):
- 2001: 20.225 / 18.031 / 18.609 / −22.997
- 2002: 13.782 / −27.007 / 15.143 / −68.825
- 2003: 19.982 / −7.127 / 18.107 / −21.262
- 2004: 18.993 / 17.698 / 19.034 / −19.343
- 2005: 17.320 / 18.404 / 20.105 / −17.757

D is mixed across seeds: removing substrate hurts reward strongly on 3 seeds (2002, 2003,
2004 slightly) and improves slightly on 2005; decoupling dynamics from the trace while removing
observation collapses reward on all seeds (no kills: decoupled kill rate 0, deaths 0.735,
timeouts 0.265). Shuffle is near baseline on average.

## 4. Fixed-state sensitivity (same observations, counterfactual substrate input)
Across all B seeds (deterministic held-out rollouts, ~2.3k decisions/seed):
- Zeroing substrate+presence changes action on mean 45.95% of decisions (CI [18.4%, 73.5%],
  per-seed 0.176, 0.648, 0.444, 0.323, 0.708; total variation distance mean 0.387).
- Shuffling substrate changes action on mean 28.22% of decisions (CI [18.1%, 38.4%],
  per-seed 0.200, 0.381, 0.289, 0.201, 0.340; TV mean 0.069).
- Base fire rate mean 0.256 vs zero-obs fire rate mean 0.281 (per-seed varies widely; seed
  2003 drops to 0.019 while others rise).

Condition C control (`remove_obs` observation transform on C models): delta reward exactly
0.0 and kill delta 0.0 for all 5 seeds, confirming the masked condition is invariant to the
substrate intervention and the transform itself is not changing behavior.

## 5. Behavioral competence and distinctions
Action shares (fraction of effective decisions) and outcomes by B seed:
| Seed | HOLD | APPROACH | RETREAT | REPOSITION | AIM | FIRE | EVADE |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 2001 | 0.048 | 0.000 | 0.566 | 0.000 | 0.112 | 0.234 | 0.039 |
| 2002 | 0.588 | 0.000 | 0.000 | 0.089 | 0.094 | 0.195 | 0.034 |
| 2003 | 0.035 | 0.000 | 0.513 | 0.000 | 0.207 | 0.221 | 0.024 |
| 2004 | 0.029 | 0.000 | 0.031 | 0.000 | 0.462 | 0.253 | 0.224 |
| 2005 | 0.074 | 0.000 | 0.079 | 0.000 | 0.287 | 0.236 | 0.325 |

All B seeds still engage/fire (mean ~6–7 shots, hit rate 0.67–0.73), withhold via HOLD/AIM,
retreat/evade when pressured, and show different strategies per seed (2001/2003
retreat-heavy; 2002 hold/reposition-heavy; 2004 aim/evade; 2005 evade-heavy). Requested vs
effective differences reflect real controller validation: B condition total blocked reasons
include VANILLA_GOAL_OWNERSHIP 230, VANILLA_ITEM_USE 156, FIRE_COOLDOWN 17,
LINE_OF_SIGHT_MISSING 254. APPROACH was never selected by any trained policy on held-out
scenarios (0 across A/B/C), a behavioral limitation in this curriculum.

## 6. Distinguishing the scientific claims
- **Input use / sensitivity**: strong evidence that B's policy function actually reads the
  substrate input: fixed-state zero/shuffle interventions change actions substantially
  (45.95% / 28.22%), and Java causal integration finds real states where real published
  substrate changes requested action. This is input dependence, not automatically useful
  behavior.
- **Behavior dependence**: D rollouts show substrate removal can change performance, but
  results are heterogeneous across seeds (mean reward drop not CI-separated from zero at
  seed level; decoupled dynamics collapse is a dynamics effect, not purely policy benefit).
  B models do not consistently exploit substrate coupling better than chance.
- **Performance benefit**: none demonstrated. B held-out reward is lower than A and C at
  seed level and significantly lower than A at scenario-paired level; no claim of performance
  improvement from UTD conditioning.
- **Causal dependence / integration**: headless Java test proves a causal path from zombie
  contribution -> real Java UTD integration/publish -> adapter -> new bundled Phase 2 policy
  -> controller validation/execution/telemetry -> subsequent observation, with disabled and
  masked controls and Stage 5E incompatibility. This is subsystem causal integration, not
  evidence of live-game benefit.

## 7. Limitations and no over-claiming
- Single 2-D synthetic curriculum, 80 held-out scenarios, 5 seeds; wide CIs and multiple
  comparisons; no significance claims beyond reported CIs/effect sizes.
- Headless environment omits Minecraft physics/AI/terrain and samples vanilla arbitration;
  target max health differs (18 vs Java `getMaxHealth()`); substrate-to-combat exposure
  mapping is a documented synthetic approximation.
- Training curves last-100 are training-period metrics, not independent test evidence.
- No live Minecraft testing, no AGI/generalization/live-transfer claim. The decision gate is
  `PARTIAL` because the policy/substrate science shows no held-out benefit over controls,
  despite successful headless implementation, parity, artifact, and causal integration.
