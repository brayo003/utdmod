# Phase 14H — Recurrent Autonomous Self-Conditioning

## Experimental report

Generated: 2026-12-15T00:48:43Z

This report is generated from the saved per-seed training histories and evaluation records. The production substrate, recovery gate, payout, harvest reward, regeneration, movement, geometry, observation and horizon were not modified. The policy acts by deterministic argmax with a zero initial recurrent state. No persistence wrapper was used in training or evaluation.

## Headline

- Outcome class: **E**
- Full success (all three claims): **no**
- Earliest verified failure: `substrate_construction_or_rest_sequence_generation`
- Claim 1 recovery discovery: **no**
- Claim 2 substrate dependence: **no**
- Claim 3 economic advantage: **no**

## Per-seed results

| Seed | Intact total | Intact recovery | Recovery events | Max REST run | REST runs >=76 | Runs reaching eligibility | p(REST) | Local harvest | Outcome |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 0 | 87.995 | 0.000 | 0 | 0 | 0 | 0 | 0.164 | 87.995 | E |
| 1 | 87.995 | 0.000 | 0 | 0 | 0 | 0 | 0.107 | 87.995 | E |
| 2 | 87.995 | 0.000 | 0 | 0 | 0 | 0 | 0.161 | 87.995 | E |

## Ablations

| Seed | Intact recovery | Zeroed recovery | Permuted recovery | M-ablation recovery |
|---|---:|---:|---:|---:|
| 0 | 0.000 | 0.000 | 0.000 | 0.000 |
| 1 | 0.000 | 0.000 | 0.000 | 0.000 |
| 2 | 0.000 | 0.000 | 0.000 | 0.000 |

## Training trajectories

| Seed | Training recovery events | Best training max REST run | Training runs >=76 | Best training recovery | Mean REST advantage (last) | Entropy first -> last | Critic explained variance |
|---|---:|---:|---:|---:|---:|---|---:|
| 0 | 0 | 8 | 0 | 0.000 | 0.3411139284753893 | 1.787 -> 1.696 | -0.0191589440387013 |
| 1 | 0 | 5 | 0 | 0.000 | 0.08827885341056914 | 1.790 -> 1.710 | -0.010887889820786183 |
| 2 | 0 | 6 | 0 | 0.000 | 1.360708383429279 | 1.788 -> 1.442 | -0.03632170479567811 |

## Required questions

1. **Did the recurrent policy generate REST sequences of at least 76 consecutive steps?** seed 0: max 0 in intact evaluation, 0 qualifying run(s) in evaluation; best training run 8, 0 qualifying run(s) across training; seed 1: max 0 in intact evaluation, 0 qualifying run(s) in evaluation; best training run 5, 0 qualifying run(s) across training; seed 2: max 0 in intact evaluation, 0 qualifying run(s) in evaluation; best training run 6, 0 qualifying run(s) across training
2. **Did those sequences occur without an external persistence mechanism?** yes. Actions were sampled directly from the actor distribution; no sticky or k-step wrapper.
3. **Did the production recovery gate actually trigger?** seed 0: 0 run(s) reached recorded eligibility, 0 eligible step(s); seed 1: 0 run(s) reached recorded eligibility, 0 eligible step(s); seed 2: 0 run(s) reached recorded eligibility, 0 eligible step(s)
4. **How many recovery events occurred per seed?** seed 0: 0 intact evaluation event(s), 0 across training; seed 1: 0 intact evaluation event(s), 0 across training; seed 2: 0 intact evaluation event(s), 0 across training
5. **Did recovery persist during autonomous evaluation?** no
6. **Did the policy depend on substrate observations?** no. Mean intact minus zeroed recovery = 0.000000. Permuted and M-ablation recoveries are reported above.
7. **Did intact performance beat the matched local-harvest baseline?** no. Mean intact total 87.995 versus local 87.995, gain 0.000.
8. **What happened to mean REST advantage during training?** seed 0: first 4.229253423615229, last 0.3411139284753893, mean 1.4127502894857906, range [-0.792508538253813, 4.593337774606841], 5558 REST samples; seed 1: first 4.464088761630226, last 0.08827885341056914, mean 1.797385894787098, range [-0.7402775636788224, 4.646550781542761], 5219 REST samples; seed 2: first 3.8433719545785534, last 1.360708383429279, mean 1.9151527982499998, range [-1.5310763993475203, 4.340826045885245], 5781 REST samples
9. **Did the recurrent policy collapse toward pure REST or pure HARVEST?** seed 0: argmax HARVEST 1.000, REST 0.000, MOVE 0.000; mean stochastic P(REST) 0.164; seed 1: argmax HARVEST 1.000, REST 0.000, MOVE 0.000; mean stochastic P(REST) 0.107; seed 2: argmax HARVEST 1.000, REST 0.000, MOVE 0.000; mean stochastic P(REST) 0.161. The deterministic policy is modal HARVEST, but the stochastic distribution is not degenerate and entropy did not collapse.
10. **Did hidden states exhibit meaningful temporal variation?** seed 0: mean per-unit variance over time 0.000470, mean step change 0.026142; seed 1: mean per-unit variance over time 0.000587, mean step change 0.018420; seed 2: mean per-unit variance over time 0.000555, mean step change 0.012306
11. **Did entropy collapse?** seed 0: 1.787 -> 1.696; seed 1: 1.790 -> 1.710; seed 2: 1.788 -> 1.442. Entropy interventions: 0.
12. **Was the critic able to estimate returns?** seed 0: mean explained variance -0.0191589440387013; seed 1: mean explained variance -0.010887889820786183; seed 2: mean explained variance -0.03632170479567811
13. **Were all three pre-registered claims satisfied?** no. Claim 1 no, Claim 2 no, Claim 3 no.
14. **What does the evidence establish?** The experiment tests whether a recurrent actor-critic can autonomously generate and sustain the production recovery behaviour under unchanged UTD mechanics. The evidence does not satisfy all three pre-registered claims; the earliest verified failure is `substrate_construction_or_rest_sequence_generation`.
15. **What remains unresolved?** Whether any result generalises beyond the primary geometry and three seeds, whether a two-agent version would discover partner-dependent recovery, and whether the observed behaviour is economically robust across resource densities. Phase 14H does not test cooperation or general intelligence.

## Interpretation boundaries

- Direct observations are the environment records and the recorded policy actions.
- Quantitative results are the per-seed totals, recovery, REST-run lengths and eligibility counts above.
- Causal evidence for substrate dependence is the intact-versus-zeroed recovery difference; it is not proof that every substrate field is used.
- Interpretations and unresolved hypotheses are stated as such. A negative result is reported as a negative result.

## Historical comparison

| Experiment | Mean total | Recovery |
|---|---:|---:|
| Phase 14 feedforward PPO | 59.31 | 0.00 |
| Phase 14G final | 34.67 | 0.00 |
| Local harvest | ~88.00 | 0.00 |
| Phase 12D scripted self-return (not learned) | reference: per-agent gain 35.99; population mean gain 45.58 | > 0 |

Phase 12D is a controlled existence reference and is not described as learned behaviour.

## Held-out layouts

Seed 0:

| Layout | Intact total | Intact recovery | Zeroed total | Zeroed recovery |
|---|---:|---:|---:|---:|
| wide_patch | 87.995 | 0.000 | 87.995 | 0.000 |
| two_patches | 87.995 | 0.000 | 87.995 | 0.000 |
| scarce_patch | 34.676 | 0.000 | 34.676 | 0.000 |

Seed 1:

| Layout | Intact total | Intact recovery | Zeroed total | Zeroed recovery |
|---|---:|---:|---:|---:|
| wide_patch | 87.995 | 0.000 | 87.995 | 0.000 |
| two_patches | 87.995 | 0.000 | 87.995 | 0.000 |
| scarce_patch | 34.676 | 0.000 | 34.676 | 0.000 |

Seed 2:

| Layout | Intact total | Intact recovery | Zeroed total | Zeroed recovery |
|---|---:|---:|---:|---:|
| wide_patch | 87.995 | 0.000 | 87.995 | 0.000 |
| two_patches | 87.995 | 0.000 | 87.995 | 0.000 |
| scarce_patch | 34.676 | 0.000 | 34.676 | 0.000 |

Held-out results are reported separately and do not enter the primary three-part judge.

## Integrity

- Protected production/Phase 14/14G/14F files unchanged: yes
- External persistence wrapper absent from source: yes
- Failures: []

