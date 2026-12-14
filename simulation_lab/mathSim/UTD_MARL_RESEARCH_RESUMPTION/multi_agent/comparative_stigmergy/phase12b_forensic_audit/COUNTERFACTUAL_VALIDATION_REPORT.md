# Counterfactual Validation Report — Phase 12B

**Purpose.** Determine whether the apparatus is *capable* of detecting a substrate-dependent behavioural and economic difference when a policy actually uses substrate information — separate from the question of whether the Phase 12A fixed policies did so.

**Evidence.** `results/stage_b_sensitivity.json`; script `scripts/stage_b_sensitivity.py`. No production source modified. No PPO training.

---

## 1. Observation and action sensitivity (controlled states)

Task state (positions, resource) held fixed; three valid substrate states constructed with the substrate deposit API only (no task variables touched): `none`, deposit at the agent's own cell, deposit at the north neighbour.

| Model | primary signal none/own/north | Existing policy action change | Diagnostic action change |
|---|---|---|---|
| A1 | 0 / 1.8842 / 1.8842 | substrate_ascent & trace_follow: yes | yes |
| A2 | 0 / 1.8842 / 1.8842 | yes | yes |
| B | 0 / 1.8842 / 1.8842 | **no** (net T+−T− collapses) | **yes** |
| C | 0 / 0.1600 / 0.1600 | yes | yes |

This establishes, in order: the framework *can* present differing substrate observations; the existing policies *receive* them; some existing policies *can* respond; and a diagnostic policy can respond to all four backends. It does **not** by itself establish economic utility.

## 2. Counterfactual substrate ablation

Matched initial conditions and identical policy (`diagnostic_substrate_forager_v1`), comparing:
- **intact** substrate,
- **deposition-suppressed** (`DepositFilter` withholds all deposits; movement/actions/timing preserved),
- **frozen** substrate (deposits accepted, `evolve()` is a no-op so the field never updates),
- **no-substrate** baseline D.

Reward = both agents summed; trajectory-diff = fraction of steps where agent positions differ from intact.

| Model | Scenario | intact | suppressed | frozen | traj diff (supp) | Δ reward (supp) |
|---|---|---|---|---|---|---|
| A1/A2/B | open_uniform | 176.00 | 96.00 | 96.00 | 0.999 | +80.00 |
| A1/A2/B | center_patch | 47.96 | 95.66 | 95.66 | 0.998 | −47.70 |
| C | open_uniform | 96.00 | 96.00 | 96.00 | 0.000 | 0.00 |
| C | center_patch | 112.86 | 95.66 | 95.66 | 0.390 | +17.20 |
| D (baseline) | open_uniform | 96.00 | — | — | — | — |
| D (baseline) | center_patch | 95.66 | — | — | — | — |

Observations:
- For A1/A2/B the intact substrate causally changes behaviour almost every step (traj diff ≈ 1.0) and changes reward (+80 in uniform, −47.7 in the patch). Suppressed and frozen ablations coincide because in both cases the field never becomes informative — this is the expected control.
- For C the effect is scenario-dependent: none in uniform (the diagnostic harvests in place either way), a clear effect in the patch (traj diff 0.39, +17.2).
- The ablation changes only deposits/evolution; it does not alter resource, regen, movement, or reward code. So the measured differences are attributable to substrate information.

## 3. End-to-end diagnostic policy (new identifier)

`diagnostic_substrate_forager_v1` — explicitly labelled **diagnostic probe only**, not evidence of intelligence, learning, coordination, or superiority. Rule (scale-free, applied identically to every backend):

1. read the substrate's documented **primary** channel (A pheromone, B T+, C memory, D none) and the common resource;
2. if no substrate signal exists anywhere → bootstrap from the resource field (`action_toward_resource`);
3. else if the agent's own cell is the local signal maximum and resource is present → HARVEST;
4. else ascend the local signal gradient.

Step 2 is what the Phase‑12A `substrate_ascent` lacked; it lets A/C/B start depositing. It is a capability probe, not tuned to make UTD win.

Results (both agents summed, single seed 12101, fall horizon 800):

| Scenario | A1 | A2 | B | C | D |
|---|---|---|---|---|---|
| open_uniform | 176.00 | 176.00 | 176.00 | 96.00 | 96.00 |
| center_patch | 47.96 | 47.96 | 47.96 | **112.86** | 95.66 |

Harvest totals (per agent, open_uniform): A/B = 80.0, C/D = 40.0. In center_patch C harvests more (39.9/57.0) than A/B (16.0 each).

**Interpretation.** The apparatus detects substrate-dependent differences: the same diagnostic policy earns different reward on different substrates, and ablating the substrate returns the result to the no-substrate baseline. The direction is **scenario-dependent and mixed** (A/B higher in open_uniform, C higher in center_patch). There is **no universal winner**, and none is claimed.

## 4. Separation of experimental claims

| Claim | Established? |
|---|---|
| Framework can detect substrate differences | **yes** (controlled observation + ablation) |
| Policies can perceive substrate differences | **yes** for A1/A2/C and B's T+ channel; the Phase‑12A B net-valence parser does not surface B's attraction |
| Policies can respond to substrate differences | **yes** (substrate_ascent, trace_follow, diagnostic) |
| Responses change trajectories | **yes** (traj diff up to 0.999) |
| Trajectory changes affect common task reward | **yes**, when they change harvesting (diagnostic; C in the patch) |

A positive observation test is not economic utility; a positive action test is not coordination; a positive reward test is not general superiority. Only the narrow claims above are made.

## 5. Conclusion

The experimental apparatus is **capable** of measuring substrate-dependent behavioural and reward differences. The Phase‑12A null result therefore reflects **the fixed policies and the Tier‑1 task/policy design**, not an inability of the apparatus to detect substrate effects.
