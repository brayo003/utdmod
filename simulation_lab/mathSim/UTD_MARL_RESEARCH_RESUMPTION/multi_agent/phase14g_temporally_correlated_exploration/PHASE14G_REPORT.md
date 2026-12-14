# Phase 14G — Temporally Correlated Exploration and Autonomous UTD Discovery

Generated: 2026-12-14T17:12:56Z

The production substrate, reward, observation, movement and collision logic are unchanged. Only the exploration/action-selection layer and the PPO entropy coefficient differ between arms. No dwell duration, harvest-then-rest schedule or deposit instruction is encoded in any learned policy.

Action selection uses one persistence clock. A configured horizon k is k environment steps in both training and forced evaluation: one policy or sticky draw, then that action is held, and the PPO transition is the whole segment. Sticky behaviour log-probability is the mixture b(a|s) = p 1[a = a_prev] + (1-p) pi(a|s), and the PPO ratio is pi_new(a|s) / b(a|s). When p=0 and k=1 the ratio is the Phase 14 ratio. An earlier execution applied k a second time inside the trainer and stored log pi for sticky repeats; that run is archived under invalidated_double_persistence/ and is not used for any claim.

## Headline

**Outcome class(es): E.**

A: profitable autonomous self-conditioning; B: recovery without economic advantage; C: forced-only; D: substrate-aware but no recovery; E: no meaningful improvement; F: partner-dependent exploitation (separate multi-agent finding).

Primary seed 0: autonomous deterministic recovery 0.00, forced-exploration recovery 0.00, substrate information used: False.

## Production integrity

- Git HEAD: `83766d17e10d08e3a78b69059d26be710ec1c279`
- Production files unchanged: True
- Phase 14 artefacts unchanged: True
- Phase 14F artefacts unchanged: True
- Protected-path working-tree state unchanged: True
- New Phase 14G directory was empty before the run: True

## 14G-A — Baseline reproduction

- Arm: original Phase 14 configuration, 40 updates, seed 0.
- Phase 14 recorded returns matched: True
- Max absolute update-level return difference: 0.000000
- Training recovery events: 0; final autonomous recovery: 0.00.
- Final policy entropy 1.372, mean p(REST) 0.041.

## 14G-B/C — Exploration screening

| arm | updates | recovery events | >=76 runs | max run | entropy | p(REST) | auto recovery | forced recovery |
|---|---|---|---|---|---|---|---|---|
| b1_sticky_085 | 16 | 0 | 0 | 25 | 0.228 | 0.007 | 0.00 | 0.00 |
| b1_sticky_095 | 16 | 293 | 7 | 248 | 0.170 | 0.229 | 24.50 | 11.49 |
| b2_persist_16 | 16 | 53 | 0 | 64 | 1.614 | 0.137 | 0.00 | 0.23 |
| b2_persist_64 | 16 | 523 | 2 | 128 | 1.634 | 0.134 | 0.00 | 4.06 |
| c_entropy_005 | 16 | 0 | 0 | 6 | 1.639 | 0.086 | 0.00 | 0.00 |
| c_entropy_annealed | 16 | 0 | 0 | 6 | 1.581 | 0.087 | 0.00 | 0.00 |

- Pre-registered rule: Screening arms (B1, B2, C) are trained for 16 updates, seed 0, and scored before any combined arm is trained. An arm is eligible for combination only if its training diagnostics contain at least one recovery reward event, or (if none does) if it increases the number of >=76-step REST sequences relative to baseline. Among eligible arms, prefer the one with the highest autonomous (no forced persistence, k=1) evaluation recovery in 3 episodes; break ties by lower mean total reward variance, then by fewer simultaneous mechanisms. The combined arm adds persistence or entropy only when the corresponding screening arm was eligible and did not collapse policy entropy. The final configuration is then trained for 40 updates with seeds 0,1,2. Held-out layouts are never used for selection.
- Best temporal arm: b1_sticky_095
- Best entropy arm: None
- Combined configuration: sticky=0.95, k=16, entropy=0.01 (annealed to None)
- added_persistence: b2_persist_16 (eligible: qualified runs)

## 14G-D — Combined exploration

| update | return | recovery | rest steps | max run | >=76 runs | recovery events | p(REST) | entropy | KL |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 8.00 | 0.00 | 16 | 16 | 0 | 0 | 0.146 | 1.703 | 1.3224 |
| 2 | 8.00 | 0.00 | 0 | 0 | 0 | 0 | 0.187 | 1.768 | 1.4554 |
| 4 | 29.58 | 5.57 | 0 | 0 | 0 | 22 | 0.160 | 1.700 | 1.4364 |
| 8 | 8.00 | 0.00 | 800 | 800 | 1 | 0 | 0.385 | 1.565 | 0.9290 |
| 12 | 25.18 | 0.00 | 128 | 128 | 1 | 0 | 0.253 | 1.704 | 1.2501 |
| 16 | 88.00 | 0.00 | 0 | 0 | 0 | 0 | 0.522 | 1.350 | 1.8079 |
| 20 | 8.00 | 0.00 | 352 | 352 | 1 | 0 | 0.320 | 1.565 | 1.0539 |
| 24 | 14.40 | 0.00 | 32 | 32 | 0 | 0 | 0.276 | 1.667 | 1.2853 |
| 28 | 88.00 | 0.00 | 0 | 0 | 0 | 0 | 0.785 | 0.793 | 2.0609 |
| 32 | 78.40 | 0.00 | 96 | 96 | 1 | 0 | 0.833 | 0.650 | 1.9592 |
| 36 | 8.00 | 0.00 | 800 | 800 | 1 | 0 | 0.816 | 0.670 | 0.1915 |
| 40 | 8.00 | 0.00 | 800 | 800 | 1 | 0 | 0.836 | 0.604 | 0.1684 |

## 14G-E — Frozen-policy scientific evaluation

| seed | intact total | intact rec | zeroed total | zeroed rec | local total | gain vs local | claim 1 | claim 2 | claim 3 |
|---|---|---|---|---|---|---|---|---|---|
| 0 | 8.00 | 0.00 | 8.00 | 0.00 | 88.00 | -80.00 | False | False | False |
| 1 | 8.00 | 0.00 | 8.00 | 0.00 | 88.00 | -80.00 | False | False | False |
| 2 | 88.00 | 0.00 | 88.00 | 0.00 | 88.00 | 0.00 | False | False | False |

- Primary-seed maximum REST run: intact 800, zeroed 800, permuted 800, M-ablation 800.
- Primary-seed recovery: intact 0.00, zeroed 0.00, permuted 0.00, M-ablation 0.00.
- Forced-exploration recovery (same checkpoint): 0.00; autonomous recovery 0.00.
- Matched action comparison intact vs zeroed: mean action agreement 1.000, recovery delta 0.00.

- Across 3 seeds: total mean 34.67 (sd 37.71), recovery mean 0.00 (sd 0.00), local harvest 88.00.
- Seeds with recovery: 0/3; seeds beating local harvest: 0/3.

### Held-out layouts (primary seed)

| geometry | intact total | intact recovery | zeroed total |
|---|---|---|---|
| wide_patch | 8.00 | 0.00 | 8.00 |
| two_patches | 8.00 | 0.00 | 8.00 |
| scarce_patch | 8.00 | 0.00 | 8.00 |

- Low-resource intact total: 8.00; shifted-start intact total: 8.00.

- First-checkpoint to final intact total change: 0.00; recovery change 0.00.

## Two-agent experiment

Skipped: Single-agent recovery discovery was not demonstrated, so the pre-registered rule forbids starting the two-agent campaign.

## Comparison with Phase 14 and Phase 12D

- Phase 14 (same production substrate, original exploration): UTD learned total 59.31, production recovery 0.00, local-harvest 88.00, zeroed-substrate total 8.00; self-conditioning demonstrated: False.
- Phase 14G final configuration: mean intact total 34.67, mean recovery 0.00, matched local harvest 88.00, substrate information used: False.
- Phase 12D (controlled schedules, not learned): reciprocal swap was both-positive in 21/21 primary rows with mean combined gain 91.16; natural policies produced partner-cell recovery in 0 episodes and action-matched partner causality in 0 geometries. Those schedules are prescribed and are not evidence of learned cooperation.
- Attribution: screening differences isolate the exploration wrapper; frozen k=1/sticky=0 evaluation isolates the learned policy; forced evaluation isolates externally repeated actions; substrate ablations isolate substrate-mediated reward; the local comparison isolates economic advantage.

## Required questions

**1. Did temporally correlated exploration increase sustained REST sequences?** Screening arms produced up to 7 REST runs of >=76 steps versus 0 in the reproduced baseline; 869 training recovery events and 7 sequences reaching eligibility were recorded across B/C arms. The full distributions are in the per-arm diagnostics.

**2. Did PPO reach recovery eligibility?** Yes in at least one arm.

**3. Did actual recovery payouts occur?** Production recovery was paid during screening under the exploration process in 3 arms, but no autonomous payout was observed for the final frozen policies.

**4. Did the policy learn profitable self-conditioning?** No profitable autonomous self-conditioning was demonstrated.

**5. Did substrate ablations eliminate or materially reduce the behaviour?** No material substrate-dependent recovery loss was detected at the tested budget.

**6. Did the learned policy retain the behaviour without external action forcing?** No. Recovery that appeared while the exploration wrapper held actions was not reproduced by the frozen policy at sticky_p=0 and k=1. That is forced exploration, not autonomous discovery.

**7. Did it generalise to held-out conditions?** No held-out layout produced recovery at the tested budget; any positive result is confined to the training layout.

**8. Did two independent agents discover partner-dependent benefits?** Two-agent campaign skipped: Single-agent recovery discovery was not demonstrated, so the pre-registered rule forbids starting the two-agent campaign.

**9. Which exploration method performed best, and why?** The pre-registered rule selected temporal arm b1_sticky_095 and entropy arm None; the resolved configuration used sticky=0.95, k=16, entropy=0.01. Selection followed the pre-registered diagnostics, not the highest training return.

**10. What limitations remain?** The screening budget is 16 updates and the final replication uses three seeds. Sticky updates use the mixture behaviour probability, so wrapper repeats receive only the importance ratio pi/b. K-step arms optimise a decision-epoch MDP and autonomy is tested at k=1. The production observation radius limits leave-and-return strategies.

## Scientific classification

- Phase 14G classes: E
- Claim 1 (recovery discovery): False
- Forced-only check: forced recovery 0.00, autonomous 0.00.
- A policy that rests without paid recovery is not counted as having discovered self-conditioning.

## Limitations

- The screening budget is 16 updates; the combined arm uses 40. Screening can miss late-emerging behaviour.
- Sticky-action PPO uses the mixture behaviour probability as the ratio denominator. Repeated actions therefore receive credit only in proportion to pi(a|s)/b(a|s), which is small when the wrapper, not the policy, produced the action.
- K-step arms optimise a decision-epoch MDP. The frozen policy is evaluated at k=1. Recovery that exists only while an external hold is applied is classified as forced exploration.
- Only three seeds were run for the final configuration. This is enough to show variance, not enough for tight confidence intervals.
- The production observation is one-cell radius; leave-and-return strategies beyond local dwell remain weakly observable.

## Prohibitions honoured

- no change to production UTD activation/M/decay equations
- no change to production recovery eligibility conditions
- no change to production resource regeneration
- no change to production reward coefficients
- no special reward for depositing substrate
- no resting bonus
- no cooperation bonus
- no artificial activation-progress reward
- no modified recovery thresholds
- no manually prescribed dwell duration
- no oracle action schedule
- no hardcoded harvest-then-rest strategy in any learned policy
- no claim of recovery discovery from a policy that only rests
- no claim of cooperation from independent self-exploitation

No claim of global UTD superiority is made. No recovery produced by forced action repetition is described as autonomous discovery.
