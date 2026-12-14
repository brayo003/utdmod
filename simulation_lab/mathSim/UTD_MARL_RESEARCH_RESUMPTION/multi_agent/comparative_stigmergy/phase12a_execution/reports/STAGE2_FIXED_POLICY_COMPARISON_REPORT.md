# Stage 2 — Fixed-Policy Comparative Benchmark Report

**Phase 12A execution.** Deterministic fixed policies, identical across backends. No PPO, no learning, no production change.

- Grid `(32, 32)`, horizon `800` steps, scenarios `open_uniform, center_patch, adjacent_start`, seeds `[12101, 12102]`.
- Experimental blocks (scenario × seed): **N = 6**. Repeated timesteps are not independent samples.
- Tier 1 = common (A1/A2/B/C/D). Tier 2 = UTD-native (C only). Tiers are never pooled.
- Episode-level records: `results/stage2/runs/<run_key>.json` (one file per run; actions, positions, totals, diagnostics).
- Failures/exclusions: 0.

## 1. Policies

| policy | definition |
|---|---|
| `harvest_in_place` | Independent resource acquisition: HARVEST every step. |
| `harvest_rest_cycle` | Multi-agent/self-conditioning: 40 HARVEST then 40 REST, repeated. |
| `resource_forager` | Resource-responsive: HARVEST at own cell, else move toward the highest local resource cell. |
| `substrate_ascent` | Substrate-responsive: HARVEST when own substrate signal is the local maximum and resource is present, else move up the substrate gradient. |
| `trace_follow_rest` | Deposit-following: harvest 200 steps, then move to the strongest local substrate signal and REST (exploit a trace). |

All policies see only the declared observation (no privileged substrate state). Native and capacity-controlled observations are both evaluated.

## 2. Tier 1 — headline outcomes

Mean over the 6 blocks; reward is the **common task reward** (survival + harvest) for every backend. `access` = fraction of steps with a non-zero local substrate signal; `rest-on-other` = REST steps within 1 cell of the other agent's deposit.

| model | policy | obs | reward (both) | reward agent1 | harvest | rest frac | access | rest-on-other | co-location |
|---|---|---|---|---|---|---|---|---|---|
| A1 | harvest_in_place | cc | 133.3 | 66.66 | 117.3 | 0 | 1 | 0 | 0 |
| A1 | harvest_in_place | native | 133.3 | 66.66 | 117.3 | 0 | 1 | 0 | 0 |
| A1 | harvest_rest_cycle | cc | 79.45 | 39.73 | 63.45 | 0.5 | 1 | 0 | 0 |
| A1 | harvest_rest_cycle | native | 79.45 | 39.73 | 63.45 | 0.5 | 1 | 0 | 0 |
| A1 | resource_forager | cc | 95.89 | 47.93 | 79.89 | 0 | 1 | 0 | 0 |
| A1 | resource_forager | native | 95.89 | 47.93 | 79.89 | 0 | 1 | 0 | 0 |
| A1 | substrate_ascent | cc | 16 | 8 | 0 | 1 | 0 | 0 | 0 |
| A1 | substrate_ascent | native | 16 | 8 | 0 | 1 | 0 | 0 | 0 |
| A1 | trace_follow_rest | cc | 45.32 | 22.66 | 29.32 | 0.546 | 0.517 | 96.7 | 0.478 |
| A1 | trace_follow_rest | native | 45.32 | 22.66 | 29.32 | 0.546 | 0.517 | 96.7 | 0.478 |
| A2 | harvest_in_place | cc | 133.3 | 66.66 | 117.3 | 0 | 1 | 0 | 0 |
| A2 | harvest_in_place | native | 133.3 | 66.66 | 117.3 | 0 | 1 | 0 | 0 |
| A2 | harvest_rest_cycle | cc | 79.45 | 39.73 | 63.45 | 0.5 | 1 | 0 | 0 |
| A2 | harvest_rest_cycle | native | 79.45 | 39.73 | 63.45 | 0.5 | 1 | 0 | 0 |
| A2 | resource_forager | cc | 95.89 | 47.93 | 79.89 | 0 | 1 | 0 | 0 |
| A2 | resource_forager | native | 95.89 | 47.93 | 79.89 | 0 | 1 | 0 | 0 |
| A2 | substrate_ascent | cc | 16 | 8 | 0 | 1 | 0 | 0 | 0 |
| A2 | substrate_ascent | native | 16 | 8 | 0 | 1 | 0 | 0 | 0 |
| A2 | trace_follow_rest | cc | 45.32 | 22.66 | 29.32 | 0.552 | 0.504 | 96.7 | 0.478 |
| A2 | trace_follow_rest | native | 45.32 | 22.66 | 29.32 | 0.552 | 0.504 | 96.7 | 0.478 |
| B | harvest_in_place | cc | 133.3 | 66.66 | 117.3 | 0 | 0 | 0 | 0 |
| B | harvest_in_place | native | 133.3 | 66.66 | 117.3 | 0 | 0 | 0 | 0 |
| B | harvest_rest_cycle | cc | 79.45 | 39.73 | 63.45 | 0.5 | 0 | 0 | 0 |
| B | harvest_rest_cycle | native | 79.45 | 39.73 | 63.45 | 0.5 | 0 | 0 | 0 |
| B | resource_forager | cc | 95.89 | 47.93 | 79.89 | 0 | 0 | 0 | 0 |
| B | resource_forager | native | 95.89 | 47.93 | 79.89 | 0 | 0 | 0 | 0 |
| B | substrate_ascent | cc | 16 | 8 | 0 | 0.00125 | 0 | 0 | 0 |
| B | substrate_ascent | native | 16 | 8 | 0 | 0.00125 | 0 | 0 | 0 |
| B | trace_follow_rest | cc | 45.32 | 22.66 | 29.32 | 0.00125 | 0 | 0 | 0 |
| B | trace_follow_rest | native | 45.32 | 22.66 | 29.32 | 0.00125 | 0 | 0 | 0 |
| C | harvest_in_place | cc | 133.3 | 66.66 | 117.3 | 0 | 0.947 | 0 | 0 |
| C | harvest_in_place | native | 133.3 | 66.66 | 117.3 | 0 | 0.947 | 0 | 0 |
| C | harvest_rest_cycle | cc | 79.45 | 39.73 | 63.45 | 0.5 | 0.947 | 0 | 0 |
| C | harvest_rest_cycle | native | 79.45 | 39.73 | 63.45 | 0.5 | 0.947 | 0 | 0 |
| C | resource_forager | cc | 95.89 | 47.93 | 79.89 | 0 | 0.0673 | 0 | 0 |
| C | resource_forager | native | 95.89 | 47.93 | 79.89 | 0 | 0.0673 | 0 | 0 |
| C | substrate_ascent | cc | 16 | 8 | 0 | 1 | 0 | 0 | 0 |
| C | substrate_ascent | native | 16 | 8 | 0 | 1 | 0 | 0 | 0 |
| C | trace_follow_rest | cc | 45.32 | 22.66 | 29.32 | 0.75 | 0.947 | 0 | 0 |
| C | trace_follow_rest | native | 45.32 | 22.66 | 29.32 | 0.75 | 0.947 | 0 | 0 |
| D | harvest_in_place | cc | 133.3 | 66.66 | 117.3 | 0 | 0 | 0 | 0 |
| D | harvest_in_place | native | 133.3 | 66.66 | 117.3 | 0 | 0 | 0 | 0 |
| D | harvest_rest_cycle | cc | 79.45 | 39.73 | 63.45 | 0.5 | 0 | 0 | 0 |
| D | harvest_rest_cycle | native | 79.45 | 39.73 | 63.45 | 0.5 | 0 | 0 | 0 |
| D | resource_forager | cc | 95.89 | 47.93 | 79.89 | 0 | 0 | 0 | 0 |
| D | resource_forager | native | 95.89 | 47.93 | 79.89 | 0 | 0 | 0 | 0 |
| D | substrate_ascent | cc | 133.3 | 66.66 | 117.3 | 0 | 0 | 0 | 0 |
| D | substrate_ascent | native | 133.3 | 66.66 | 117.3 | 0 | 0 | 0 | 0 |
| D | trace_follow_rest | cc | 45.32 | 22.66 | 29.32 | 0.75 | 0 | 0 | 0 |
| D | trace_follow_rest | native | 45.32 | 22.66 | 29.32 | 0.75 | 0 | 0 | 0 |

## 3. Tier 1 — paired differences vs no-substrate (D)

Differences are paired within (scenario, seed) blocks. The sign-flip p-value is descriptive only (N = 6, deterministic configurations; no population inference). It is one-sided for a positive delta: a consistently negative delta therefore produces p near 1.0, so read the min/max and the block-level direction, not the p-value alone.

| model | policy | obs | n | mean Δ reward | min | max | sign-flip p |
|---|---|---|---|---|---|---|---|
| A1 | harvest_in_place | cc | 6 | 0 | 0 | 0 | 1 |
| A1 | harvest_in_place | native | 6 | 0 | 0 | 0 | 1 |
| A1 | harvest_rest_cycle | cc | 6 | 0 | 0 | 0 | 1 |
| A1 | harvest_rest_cycle | native | 6 | 0 | 0 | 0 | 1 |
| A1 | resource_forager | cc | 6 | 0 | 0 | 0 | 1 |
| A1 | resource_forager | native | 6 | 0 | 0 | 0 | 1 |
| A1 | substrate_ascent | cc | 6 | -117.3 | -160 | -31.96 | 1 |
| A1 | substrate_ascent | native | 6 | -117.3 | -160 | -31.96 | 1 |
| A1 | trace_follow_rest | cc | 6 | 0 | 0 | 0 | 1 |
| A1 | trace_follow_rest | native | 6 | 0 | 0 | 0 | 1 |
| A2 | harvest_in_place | cc | 6 | 0 | 0 | 0 | 1 |
| A2 | harvest_in_place | native | 6 | 0 | 0 | 0 | 1 |
| A2 | harvest_rest_cycle | cc | 6 | 0 | 0 | 0 | 1 |
| A2 | harvest_rest_cycle | native | 6 | 0 | 0 | 0 | 1 |
| A2 | resource_forager | cc | 6 | 0 | 0 | 0 | 1 |
| A2 | resource_forager | native | 6 | 0 | 0 | 0 | 1 |
| A2 | substrate_ascent | cc | 6 | -117.3 | -160 | -31.96 | 1 |
| A2 | substrate_ascent | native | 6 | -117.3 | -160 | -31.96 | 1 |
| A2 | trace_follow_rest | cc | 6 | 0 | 0 | 0 | 1 |
| A2 | trace_follow_rest | native | 6 | 0 | 0 | 0 | 1 |
| B | harvest_in_place | cc | 6 | 0 | 0 | 0 | 1 |
| B | harvest_in_place | native | 6 | 0 | 0 | 0 | 1 |
| B | harvest_rest_cycle | cc | 6 | 0 | 0 | 0 | 1 |
| B | harvest_rest_cycle | native | 6 | 0 | 0 | 0 | 1 |
| B | resource_forager | cc | 6 | 0 | 0 | 0 | 1 |
| B | resource_forager | native | 6 | 0 | 0 | 0 | 1 |
| B | substrate_ascent | cc | 6 | -117.3 | -160 | -31.96 | 1 |
| B | substrate_ascent | native | 6 | -117.3 | -160 | -31.96 | 1 |
| B | trace_follow_rest | cc | 6 | 0 | 0 | 0 | 1 |
| B | trace_follow_rest | native | 6 | 0 | 0 | 0 | 1 |
| C | harvest_in_place | cc | 6 | 0 | 0 | 0 | 1 |
| C | harvest_in_place | native | 6 | 0 | 0 | 0 | 1 |
| C | harvest_rest_cycle | cc | 6 | 0 | 0 | 0 | 1 |
| C | harvest_rest_cycle | native | 6 | 0 | 0 | 0 | 1 |
| C | resource_forager | cc | 6 | 0 | 0 | 0 | 1 |
| C | resource_forager | native | 6 | 0 | 0 | 0 | 1 |
| C | substrate_ascent | cc | 6 | -117.3 | -160 | -31.96 | 1 |
| C | substrate_ascent | native | 6 | -117.3 | -160 | -31.96 | 1 |
| C | trace_follow_rest | cc | 6 | 0 | 0 | 0 | 1 |
| C | trace_follow_rest | native | 6 | 0 | 0 | 0 | 1 |

## 3.1 Direct pairwise Tier-1 comparisons

All model pairs, paired within the same six blocks. A cell is counted as a **consistent advantage** only if the first-named model beats the second in every one of the six blocks for that policy × observation mode; **consistent disadvantage** is the reverse; otherwise it is **mixed**. These counts are descriptive, not a ranking or a significance test.

| pair (A vs B) | policy×mode cells | A advantage | A disadvantage | mixed |
|---|---|---|---|---|
| A1 vs A2 | 10 | 0 | 0 | 10 |
| A1 vs B | 10 | 0 | 0 | 10 |
| A1 vs C | 10 | 0 | 0 | 10 |
| A1 vs D | 10 | 0 | 2 | 8 |
| A2 vs B | 10 | 0 | 0 | 10 |
| A2 vs C | 10 | 0 | 0 | 10 |
| A2 vs D | 10 | 0 | 2 | 8 |
| B vs C | 10 | 0 | 0 | 10 |
| B vs D | 10 | 0 | 2 | 8 |
| C vs D | 10 | 0 | 2 | 8 |

Per-policy, per-mode detail for pairs involving UTD (C) and for A1 vs A2:

| A vs B | policy | obs | n | mean Δ (A−B) | min | max | sign-flip p |
|---|---|---|---|---|---|---|---|
| A1 vs A2 | harvest_in_place | cc | 6 | 0 | 0 | 0 | 1 |
| A1 vs A2 | harvest_in_place | native | 6 | 0 | 0 | 0 | 1 |
| A1 vs A2 | harvest_rest_cycle | cc | 6 | 0 | 0 | 0 | 1 |
| A1 vs A2 | harvest_rest_cycle | native | 6 | 0 | 0 | 0 | 1 |
| A1 vs A2 | resource_forager | cc | 6 | 0 | 0 | 0 | 1 |
| A1 vs A2 | resource_forager | native | 6 | 0 | 0 | 0 | 1 |
| A1 vs A2 | substrate_ascent | cc | 6 | 0 | 0 | 0 | 1 |
| A1 vs A2 | substrate_ascent | native | 6 | 0 | 0 | 0 | 1 |
| A1 vs A2 | trace_follow_rest | cc | 6 | 0 | 0 | 0 | 1 |
| A1 vs A2 | trace_follow_rest | native | 6 | 0 | 0 | 0 | 1 |
| A1 vs C | harvest_in_place | cc | 6 | 0 | 0 | 0 | 1 |
| A1 vs C | harvest_in_place | native | 6 | 0 | 0 | 0 | 1 |
| A1 vs C | harvest_rest_cycle | cc | 6 | 0 | 0 | 0 | 1 |
| A1 vs C | harvest_rest_cycle | native | 6 | 0 | 0 | 0 | 1 |
| A1 vs C | resource_forager | cc | 6 | 0 | 0 | 0 | 1 |
| A1 vs C | resource_forager | native | 6 | 0 | 0 | 0 | 1 |
| A1 vs C | substrate_ascent | cc | 6 | 0 | 0 | 0 | 1 |
| A1 vs C | substrate_ascent | native | 6 | 0 | 0 | 0 | 1 |
| A1 vs C | trace_follow_rest | cc | 6 | 0 | 0 | 0 | 1 |
| A1 vs C | trace_follow_rest | native | 6 | 0 | 0 | 0 | 1 |
| A2 vs C | harvest_in_place | cc | 6 | 0 | 0 | 0 | 1 |
| A2 vs C | harvest_in_place | native | 6 | 0 | 0 | 0 | 1 |
| A2 vs C | harvest_rest_cycle | cc | 6 | 0 | 0 | 0 | 1 |
| A2 vs C | harvest_rest_cycle | native | 6 | 0 | 0 | 0 | 1 |
| A2 vs C | resource_forager | cc | 6 | 0 | 0 | 0 | 1 |
| A2 vs C | resource_forager | native | 6 | 0 | 0 | 0 | 1 |
| A2 vs C | substrate_ascent | cc | 6 | 0 | 0 | 0 | 1 |
| A2 vs C | substrate_ascent | native | 6 | 0 | 0 | 0 | 1 |
| A2 vs C | trace_follow_rest | cc | 6 | 0 | 0 | 0 | 1 |
| A2 vs C | trace_follow_rest | native | 6 | 0 | 0 | 0 | 1 |
| B vs C | harvest_in_place | cc | 6 | 0 | 0 | 0 | 1 |
| B vs C | harvest_in_place | native | 6 | 0 | 0 | 0 | 1 |
| B vs C | harvest_rest_cycle | cc | 6 | 0 | 0 | 0 | 1 |
| B vs C | harvest_rest_cycle | native | 6 | 0 | 0 | 0 | 1 |
| B vs C | resource_forager | cc | 6 | 0 | 0 | 0 | 1 |
| B vs C | resource_forager | native | 6 | 0 | 0 | 0 | 1 |
| B vs C | substrate_ascent | cc | 6 | 0 | 0 | 0 | 1 |
| B vs C | substrate_ascent | native | 6 | 0 | 0 | 0 | 1 |
| B vs C | trace_follow_rest | cc | 6 | 0 | 0 | 0 | 1 |
| B vs C | trace_follow_rest | native | 6 | 0 | 0 | 0 | 1 |
| C vs D | harvest_in_place | cc | 6 | 0 | 0 | 0 | 1 |
| C vs D | harvest_in_place | native | 6 | 0 | 0 | 0 | 1 |
| C vs D | harvest_rest_cycle | cc | 6 | 0 | 0 | 0 | 1 |
| C vs D | harvest_rest_cycle | native | 6 | 0 | 0 | 0 | 1 |
| C vs D | resource_forager | cc | 6 | 0 | 0 | 0 | 1 |
| C vs D | resource_forager | native | 6 | 0 | 0 | 0 | 1 |
| C vs D | substrate_ascent | cc | 6 | -117.3 | -160 | -31.96 | 1 |
| C vs D | substrate_ascent | native | 6 | -117.3 | -160 | -31.96 | 1 |
| C vs D | trace_follow_rest | cc | 6 | 0 | 0 | 0 | 1 |
| C vs D | trace_follow_rest | native | 6 | 0 | 0 | 0 | 1 |

### 3.2 Policy-invariance control

`harvest_in_place`, `harvest_rest_cycle` and `resource_forager` do not read the substrate. In Tier 1 the task state is substrate-independent, so their total reward must match the D control exactly in every block. Any mismatch would be harness leakage rather than a substrate effect.

| model | policy | obs | n | max abs Δ vs D | all equal |
|---|---|---|---|---|---|
| A1 | harvest_in_place | cc | 6 | 0 | yes |
| A1 | harvest_in_place | native | 6 | 0 | yes |
| A1 | harvest_rest_cycle | cc | 6 | 0 | yes |
| A1 | harvest_rest_cycle | native | 6 | 0 | yes |
| A1 | resource_forager | cc | 6 | 0 | yes |
| A1 | resource_forager | native | 6 | 0 | yes |
| A2 | harvest_in_place | cc | 6 | 0 | yes |
| A2 | harvest_in_place | native | 6 | 0 | yes |
| A2 | harvest_rest_cycle | cc | 6 | 0 | yes |
| A2 | harvest_rest_cycle | native | 6 | 0 | yes |
| A2 | resource_forager | cc | 6 | 0 | yes |
| A2 | resource_forager | native | 6 | 0 | yes |
| B | harvest_in_place | cc | 6 | 0 | yes |
| B | harvest_in_place | native | 6 | 0 | yes |
| B | harvest_rest_cycle | cc | 6 | 0 | yes |
| B | harvest_rest_cycle | native | 6 | 0 | yes |
| B | resource_forager | cc | 6 | 0 | yes |
| B | resource_forager | native | 6 | 0 | yes |
| C | harvest_in_place | cc | 6 | 0 | yes |
| C | harvest_in_place | native | 6 | 0 | yes |
| C | harvest_rest_cycle | cc | 6 | 0 | yes |
| C | harvest_rest_cycle | native | 6 | 0 | yes |
| C | resource_forager | cc | 6 | 0 | yes |
| C | resource_forager | native | 6 | 0 | yes |

### 3.3 Descriptive pattern

- Across every policy and both observation modes, C's Tier-1 common reward was **exactly equal** to A1, A2 and B. The fixed policies therefore do not distinguish UTD from the conventional backends on this reward.
- C vs D was tied everywhere except `substrate_ascent`, where C earned less than D because the policy rested instead of harvesting. A1, A2 and B show the same deficit, so it is a policy/bootstrap effect shared by all substrates, not a UTD-specific disadvantage.
- Native and capacity-controlled observations produced identical Tier-1 rewards for every model and policy, and identical Tier-2 rewards for C. No observation-mode effect was detected under these deterministic policies.

## 4. Native vs capacity-controlled observations

Paired difference (native − capacity-controlled) for the same policy and block. A non-zero value means the observation representation changed behaviour; zero means the policy is representation-insensitive.

| tier | model | policy | n | mean Δ reward | min | max | sign-flip p |
|---|---|---|---|---|---|---|---|
| common | A1 | harvest_in_place | 6 | 0 | 0 | 0 | 1 |
| common | A1 | harvest_rest_cycle | 6 | 0 | 0 | 0 | 1 |
| common | A1 | resource_forager | 6 | 0 | 0 | 0 | 1 |
| common | A1 | substrate_ascent | 6 | 0 | 0 | 0 | 1 |
| common | A1 | trace_follow_rest | 6 | 0 | 0 | 0 | 1 |
| common | A2 | harvest_in_place | 6 | 0 | 0 | 0 | 1 |
| common | A2 | harvest_rest_cycle | 6 | 0 | 0 | 0 | 1 |
| common | A2 | resource_forager | 6 | 0 | 0 | 0 | 1 |
| common | A2 | substrate_ascent | 6 | 0 | 0 | 0 | 1 |
| common | A2 | trace_follow_rest | 6 | 0 | 0 | 0 | 1 |
| common | B | harvest_in_place | 6 | 0 | 0 | 0 | 1 |
| common | B | harvest_rest_cycle | 6 | 0 | 0 | 0 | 1 |
| common | B | resource_forager | 6 | 0 | 0 | 0 | 1 |
| common | B | substrate_ascent | 6 | 0 | 0 | 0 | 1 |
| common | B | trace_follow_rest | 6 | 0 | 0 | 0 | 1 |
| common | C | harvest_in_place | 6 | 0 | 0 | 0 | 1 |
| common | C | harvest_rest_cycle | 6 | 0 | 0 | 0 | 1 |
| common | C | resource_forager | 6 | 0 | 0 | 0 | 1 |
| common | C | substrate_ascent | 6 | 0 | 0 | 0 | 1 |
| common | C | trace_follow_rest | 6 | 0 | 0 | 0 | 1 |
| common | D | harvest_in_place | 6 | 0 | 0 | 0 | 1 |
| common | D | harvest_rest_cycle | 6 | 0 | 0 | 0 | 1 |
| common | D | resource_forager | 6 | 0 | 0 | 0 | 1 |
| common | D | substrate_ascent | 6 | 0 | 0 | 0 | 1 |
| common | D | trace_follow_rest | 6 | 0 | 0 | 0 | 1 |
| utd_native | C | harvest_in_place | 6 | 0 | 0 | 0 | 1 |
| utd_native | C | harvest_rest_cycle | 6 | 0 | 0 | 0 | 1 |
| utd_native | C | resource_forager | 6 | 0 | 0 | 0 | 1 |
| utd_native | C | substrate_ascent | 6 | 0 | 0 | 0 | 1 |
| utd_native | C | trace_follow_rest | 6 | 0 | 0 | 0 | 1 |

## 5. Tier 2 — UTD-native outcomes (separate)

Production regeneration inhibition and UTD-native reward. **Not comparable to, and never pooled with, Tier 1.**

| model | policy | obs | reward (both) | reward agent1 | harvest | access | rest-on-other |
|---|---|---|---|---|---|---|---|
| C | harvest_in_place | cc | 130.6 | 65.28 | 114.6 | 0.947 | 0 |
| C | harvest_in_place | native | 130.6 | 65.28 | 114.6 | 0.947 | 0 |
| C | harvest_rest_cycle | cc | 78.07 | 39.04 | 62.09 | 0.947 | 0 |
| C | harvest_rest_cycle | native | 78.07 | 39.04 | 62.09 | 0.947 | 0 |
| C | resource_forager | cc | 91.25 | 47.59 | 75.25 | 0.124 | 0 |
| C | resource_forager | native | 91.25 | 47.59 | 75.25 | 0.124 | 0 |
| C | substrate_ascent | cc | 16 | 8 | 0 | 0 | 0 |
| C | substrate_ascent | native | 16 | 8 | 0 | 0 | 0 |
| C | trace_follow_rest | cc | 143.8 | 71.92 | 28.85 | 0.947 | 0 |
| C | trace_follow_rest | native | 143.8 | 71.92 | 28.85 | 0.947 | 0 |

### 5.1 Tier-2 reward decomposition

Mean component totals over the 6 blocks, for both agents. Recovery is the UTD-native memory term and exists only in this tier.

| policy | obs | agent | harvest | recovery | degradation | survival |
|---|---|---|---|---|---|---|
| harvest_in_place | cc | agent0 | 57.29 | 0 | -0.004689 | 8 |
| harvest_in_place | cc | agent1 | 57.29 | 0 | -0.004689 | 8 |
| harvest_in_place | native | agent0 | 57.29 | 0 | -0.004689 | 8 |
| harvest_in_place | native | agent1 | 57.29 | 0 | -0.004689 | 8 |
| harvest_rest_cycle | cc | agent0 | 31.04 | 0 | -0.00778 | 8 |
| harvest_rest_cycle | cc | agent1 | 31.04 | 0 | -0.00778 | 8 |
| harvest_rest_cycle | native | agent0 | 31.04 | 0 | -0.00778 | 8 |
| harvest_rest_cycle | native | agent1 | 31.04 | 0 | -0.00778 | 8 |
| resource_forager | cc | agent0 | 35.66 | 0 | -0.0004868 | 8 |
| resource_forager | cc | agent1 | 39.59 | 0 | -0.002092 | 8 |
| resource_forager | native | agent0 | 35.66 | 0 | -0.0004868 | 8 |
| resource_forager | native | agent1 | 39.59 | 0 | -0.002092 | 8 |
| substrate_ascent | cc | agent0 | 0 | 0 | 0 | 8 |
| substrate_ascent | cc | agent1 | 0 | 0 | 0 | 8 |
| substrate_ascent | native | agent0 | 0 | 0 | 0 | 8 |
| substrate_ascent | native | agent1 | 0 | 0 | 0 | 8 |
| trace_follow_rest | cc | agent0 | 14.42 | 49.51 | -0.004475 | 8 |
| trace_follow_rest | cc | agent1 | 14.42 | 49.51 | -0.004475 | 8 |
| trace_follow_rest | native | agent0 | 14.42 | 49.51 | -0.004475 | 8 |
| trace_follow_rest | native | agent1 | 14.42 | 49.51 | -0.004475 | 8 |

## 6. Attribution: sender-created substrate vs self-generated

Matched fixed-action replay of the `trace_follow_rest` policy. `other-suppressed` withholds **only agent 0's deposits** while preserving movement, occupancy, actions and timing; `self-suppressed` withholds agent 1's own deposits (Tier 2 only). The difference is the fixed-behaviour contribution of those deposits to the receiver's reward, not a claim that memory alone caused it.

| tier | model | scenario | seed | main r1 | other-supp Δ r1 | self-supp Δ r1 |
|---|---|---|---|---|---|---|
| common | A1 | open_uniform | 12101 | 28 | 0 | — |
| common | A1 | open_uniform | 12102 | 28 | 0 | — |
| common | A1 | center_patch | 12101 | 11.98 | 0 | — |
| common | A1 | center_patch | 12102 | 11.98 | 0 | — |
| common | A1 | adjacent_start | 12101 | 28 | 0 | — |
| common | A1 | adjacent_start | 12102 | 28 | 0 | — |
| common | A2 | open_uniform | 12101 | 28 | 0 | — |
| common | A2 | open_uniform | 12102 | 28 | 0 | — |
| common | A2 | center_patch | 12101 | 11.98 | 0 | — |
| common | A2 | center_patch | 12102 | 11.98 | 0 | — |
| common | A2 | adjacent_start | 12101 | 28 | 0 | — |
| common | A2 | adjacent_start | 12102 | 28 | 0 | — |
| common | B | open_uniform | 12101 | 28 | 0 | — |
| common | B | open_uniform | 12102 | 28 | 0 | — |
| common | B | center_patch | 12101 | 11.98 | 0 | — |
| common | B | center_patch | 12102 | 11.98 | 0 | — |
| common | B | adjacent_start | 12101 | 28 | 0 | — |
| common | B | adjacent_start | 12102 | 28 | 0 | — |
| common | C | open_uniform | 12101 | 28 | 0 | — |
| common | C | open_uniform | 12102 | 28 | 0 | — |
| common | C | center_patch | 12101 | 11.98 | 0 | — |
| common | C | center_patch | 12102 | 11.98 | 0 | — |
| common | C | adjacent_start | 12101 | 28 | 0 | — |
| common | C | adjacent_start | 12102 | 28 | 0 | — |
| common | D | open_uniform | 12101 | 28 | 0 | — |
| common | D | open_uniform | 12102 | 28 | 0 | — |
| common | D | center_patch | 12101 | 11.98 | 0 | — |
| common | D | center_patch | 12102 | 11.98 | 0 | — |
| common | D | adjacent_start | 12101 | 28 | 0 | — |
| common | D | adjacent_start | 12102 | 28 | 0 | — |
| utd_native | C | open_uniform | 12101 | 77.4 | 2.952e-08 | 49.4 |
| utd_native | C | open_uniform | 12102 | 77.4 | 2.952e-08 | 49.4 |
| utd_native | C | center_patch | 12101 | 60.67 | 2.952e-08 | 48.69 |
| utd_native | C | center_patch | 12102 | 60.67 | 2.952e-08 | 48.69 |
| utd_native | C | adjacent_start | 12101 | 77.71 | 0.3121 | 49.71 |
| utd_native | C | adjacent_start | 12102 | 77.71 | 0.3121 | 49.71 |

Summary by tier/model: mean other-suppressed Δ and self-suppressed Δ (paired over the 6 blocks).

| tier | model | mean other Δ r1 | min | max | mean self Δ r1 | n |
|---|---|---|---|---|---|---|
| common | A1 | 0 | 0 | 0 | — | 6 |
| common | A2 | 0 | 0 | 0 | — | 6 |
| common | B | 0 | 0 | 0 | — | 6 |
| common | C | 0 | 0 | 0 | — | 6 |
| common | D | 0 | 0 | 0 | — | 6 |
| utd_native | C | 0.104 | 2.952e-08 | 0.3121 | 49.26 | 6 |

## 7. Resource / spatial / temporal diagnostics

| model | policy | obs | distance to other deposit | final resource mean |
|---|---|---|---|---|
| A1 | harvest_in_place | cc | 11.3 | 72.6 |
| A1 | harvest_in_place | native | 11.3 | 72.6 |
| A1 | harvest_rest_cycle | cc | 11.3 | 72.6 |
| A1 | harvest_rest_cycle | native | 11.3 | 72.6 |
| A1 | resource_forager | cc | 8.47 | 72.7 |
| A1 | resource_forager | native | 8.47 | 72.7 |
| A1 | substrate_ascent | cc | nan | 72.7 |
| A1 | substrate_ascent | native | nan | 72.7 |
| A1 | trace_follow_rest | cc | 10.7 | 72.7 |
| A1 | trace_follow_rest | native | 10.7 | 72.7 |
| A2 | harvest_in_place | cc | 11.3 | 72.6 |
| A2 | harvest_in_place | native | 11.3 | 72.6 |
| A2 | harvest_rest_cycle | cc | 11.3 | 72.6 |
| A2 | harvest_rest_cycle | native | 11.3 | 72.6 |
| A2 | resource_forager | cc | 8.47 | 72.7 |
| A2 | resource_forager | native | 8.47 | 72.7 |
| A2 | substrate_ascent | cc | nan | 72.7 |
| A2 | substrate_ascent | native | nan | 72.7 |
| A2 | trace_follow_rest | cc | 10.7 | 72.7 |
| A2 | trace_follow_rest | native | 10.7 | 72.7 |
| B | harvest_in_place | cc | 11.3 | 72.6 |
| B | harvest_in_place | native | 11.3 | 72.6 |
| B | harvest_rest_cycle | cc | 11.3 | 72.6 |
| B | harvest_rest_cycle | native | 11.3 | 72.6 |
| B | resource_forager | cc | 8.47 | 72.7 |
| B | resource_forager | native | 8.47 | 72.7 |
| B | substrate_ascent | cc | nan | 72.7 |
| B | substrate_ascent | native | nan | 72.7 |
| B | trace_follow_rest | cc | 14.8 | 72.7 |
| B | trace_follow_rest | native | 14.8 | 72.7 |
| C | harvest_in_place | cc | 11.3 | 72.6 |
| C | harvest_in_place | native | 11.3 | 72.6 |
| C | harvest_rest_cycle | cc | 11.3 | 72.6 |
| C | harvest_rest_cycle | native | 11.3 | 72.6 |
| C | resource_forager | cc | 8.47 | 72.7 |
| C | resource_forager | native | 8.47 | 72.7 |
| C | substrate_ascent | cc | nan | 72.7 |
| C | substrate_ascent | native | nan | 72.7 |
| C | trace_follow_rest | cc | 11.3 | 72.7 |
| C | trace_follow_rest | native | 11.3 | 72.7 |
| D | harvest_in_place | cc | 11.3 | 72.6 |
| D | harvest_in_place | native | 11.3 | 72.6 |
| D | harvest_rest_cycle | cc | 11.3 | 72.6 |
| D | harvest_rest_cycle | native | 11.3 | 72.6 |
| D | resource_forager | cc | 8.47 | 72.7 |
| D | resource_forager | native | 8.47 | 72.7 |
| D | substrate_ascent | cc | 11.3 | 72.6 |
| D | substrate_ascent | native | 11.3 | 72.6 |
| D | trace_follow_rest | cc | 11.3 | 72.7 |
| D | trace_follow_rest | native | 11.3 | 72.7 |

## 8. Statistical limitations

- The six blocks are fixed deterministic configurations, not a random sample; there is no population-level inference.
- Sign-flip p-values are exact for the observed paired deviations under an assumed sign-symmetry null; they certify direction/consistency within the tested blocks only.
- Timesteps within an episode are not independent and are never used as replicates.
- Tier 1 and Tier 2 results are reported on separate tables; no ranking pools them.
- No confidence interval is presented as a population interval.

## 9. Interpretive boundary

This stage measures whether fixed policies *behave differently* and *earn different task reward* across substrates. It does **not** establish learning, does **not** crown a comparative winner, and does **not** attribute a difference to information use without the attribution controls above. Those are Stage 3 / later questions.

## 10. Figures

- `plots/stage2/s2_reward_by_model_policy.png`
- `plots/stage2/s2_paired_delta_vs_D.png`
- `plots/stage2/s2_native_vs_cc.png`
- `plots/stage2/s2_attribution_other_suppressed.png`
- `plots/stage2/s2_tier2_components.png`
