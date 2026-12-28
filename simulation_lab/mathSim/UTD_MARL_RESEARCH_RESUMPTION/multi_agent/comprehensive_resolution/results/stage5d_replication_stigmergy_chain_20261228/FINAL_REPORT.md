# Stage 5D report — scheduled trace, stigmergy, chain, and concurrent agents

Date of this recomputation: 2026-12-28. Branch `defect-correction-baseline`, HEAD `1b7dfb01e6a210f2dc26fa28ba3450c5a86bff93`, as frozen in `PROTOCOL_FROZEN.json`. All six experiment processes exited 0. Numbers below were recomputed from `raw_results/*/seed_*.json` and checked against episode files (`raw_results/independent_recompute.json`). Experiment 1: 576 episode `.npz` files matched the JSON returns, recovery totals, and side labels with zero mismatches.

The statistical unit is the training seed (n = 8). Layouts are nested inside seeds. The frozen practical margin is 0.5 return. Primary channel tests use Bonferroni alpha 0.0125. Later-agent tests use alpha 0.025. The single causal contrast uses alpha 0.05.

This run does not replace Gate C and does not revise Stage 5, Stage 6, or Stage 7 verdicts.

## What the task was

A scheduled depositor harvested one neighbour with a UTD impulse and a second neighbour with the impulse suppressed. Resources were then equalized, so the depleted cell was not an ordinary cue. A later agent entered with its own weights, chose a direction, and then harvested or rested for 8 steps. Recovery is paid from UTD activation and memory. Conditions A and C zero the five substrate fields. D permutes the five spatial blocks. E is a scalar trail deposited on every harvest. F uses the same diffusion and decay and deposits only when harvest yield is at least 0.05. E and F are not reward inputs.

## Demonstrated

On the scheduled worlds, the impulse cell was recovery-eligible in all 24 layouts and the suppressed cell in none. Mean memory was 0.799 on the impulse cell and 0.039 on the suppressed cell. Mean pheromone was 0.705 on the impulse cell and 0.781 on the suppressed cell for both E and F, so those trails mark harvest order rather than the impulse.

Held-out mean return and correct-side rate, 96 rows per condition:

| Condition | Correct side | Mean return |
| --- | ---: | ---: |
| A ordinary | 24/96 | 0.955 |
| B UTD observation | 54/96 | 1.497 |
| C ablation | 24/96 | 0.951 |
| D scramble | 24/96 | 0.994 |
| E harvest pheromone | 30/96 | 0.972 |
| F yield-gated pheromone | 25/96 | 0.956 |

Seed-level B−A is 0.542 (sign-flip p = 0.0039). B−E is 0.525 (p = 0.0078). B−F is 0.541 (p = 0.0078). All three clear the frozen margin and alpha on this task. The advantage is uneven: seed 1600 was correct on 12/12 layouts, seed 1300 on 9/12, and seed 1200 on 3/12 with a B−A gap of about 0.005.

Experiment 4 depth 1 reuses those same weights on the same snapshots. Its B−A contrast matches experiment 1 exactly, which is a replay check rather than a new sample.

Experiment 5 evaluated those same B policies after scripted changes to the eligible cell. A short rest there returned 1.461. A long harvest returned 0.565. The paired difference is 0.897 (sign-flip p = 0.0039) and meets the margin. Letting the harvested cell become eligible again returned 1.436. Harvesting a third neighbour, leaving the eligible cell alone, returned 0.713. Three seeds moved by only 0.06, 0.13, and 0.12. Those are the seeds whose experiment 1 policies barely tracked the true side.

## Supported but incomplete

Experiment 4 trained new A and B weights on the substrate left by the previous receiver. They do not load the previous weights.

- Depth 2: B−A mean 0.353, sign-flip p = 0.0078, B side rate still 54/96, mean B return 1.305. The sign test is under the chain alpha. The difference is below the frozen margin of 0.5.
- Depth 3: B−A mean 0.087, sign-flip p = 0.18, B side rate 33/96, mean B return 1.034. The third receiver does not retain a detectable advantage.

A second newly trained receiver still shows a positive gap. That gap does not meet the margin the protocol required, and it is gone at the third receiver.

## Failed or not established

**Learned depositor (experiment 3).** Every greedy depositor harvested for the full dwell and left its chosen cell eligible (192/192 snapshots, 85 wait steps). Within each seed the chosen direction was constant across all 12 held-out layouts. The chosen cell was the scheduled impulse cell in 48/192 snapshots and the suppressed cell in 48/192. Receivers in A, B, E, and F matched that constant direction on 96/96 test rows and returned 2.500 in every condition. Layout-level B−A is 0. The zero-shot experiment 1 B policy matched the learned depositor’s direction on 60/96 rows and returned 1.728. The depositor task pays the same harvest reward for any neighbour and never uses the suppress flag, so a constant direction is enough. Ordinary observations can represent that constant. This run does not show substrate-mediated transfer from a learned depositor.

**Concurrent coordination (experiment 6).** Learned B pairs had collision rate 0 and mean joint return 2.591. Forcing both agents onto the impulse cell and then resting returned 0.924. That contrast is 1.667 (p = 0.0039), which is why `coordination_established` is true in `exp6/summary.json` under the frozen rule written there. The ordinary-observation pair returned 2.426. Joint B minus A is 0.165 (p = 0.031), below the margin, and four of eight seeds have difference 0. Beating a forced same-cell baseline shows that the learned pair did not collide. It does not show a UTD-specific coordination gain over ordinary observation.

**Stigmergy superiority outside this task.** E and F carry harvest order, not the impulse bit, because both cells are harvested for 400 steps above the 0.05 yield gate. The B−E and B−F gaps are gaps on that scheduled impulse-versus-harvest task. They are not a general claim that UTD outperforms pheromone systems.

## Unresolved

Whether a depositor rewarded only for creating an asymmetric, non-constant trace would learn to place one, and whether a later agent could then read it. Whether the depth-2 gap would clear 0.5 with a larger seed set. Whether concurrent agents with opposing goals, or a pheromone that is allowed to encode the impulse bit, would change the B-versus-E result. Minecraft integration was not started. The accelerated backend has not yet shown a complete cycle whose depositor is itself a learned policy.

## Implementation limits

Receiver policies are linear two-head policies, not the original Gate C navigator. The first action is one of four directions and the second action is repeated for 8 steps. Resource equalization is applied before the receiver acts and is logged as a control, not as a change to the UTD update. Experiment 2 adds no new simulation. Experiment 4 depth 1 is the experiment 1 policy on the same worlds. No historical dataset was overwritten.
