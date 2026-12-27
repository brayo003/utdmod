# Stage 5C final report

Sequential substrate transfer on the accelerated UTD backend. Written after the full run, from `raw_results/summary_full.json`, `raw_results/mechanism_full.json`, and the episode files. Historical Stage 5, 5B, 6, and 7 directories were not modified.

Git state at recovery: branch `defect-correction-baseline`, HEAD `20450d0e134ae5d7192d9a6795cc04c95e52eb7b`. This experiment is an untracked directory. It was not committed.

## Status of earlier stages

Stage 5B did not execute an environment-facing receiver. Its 144 episode files are byte-identical to the Stage 6 P/S/N episodes, and `evaluation_results.json` stores null per-seed returns. Those files stay Stage 6 copies. Gate C is unchanged and unpassed. Stage 6 remains evidence about substrate content and persistence. Stage 7 remains a P-versus-S classifier. This report does not upgrade those verdicts.

The endpoints below are the new prospective criteria in `PROTOCOL.md`. They are not a replacement for Gate C.

## What ran

`scripts/stage5c_experiment.py --mode full` exited 0 in 377 seconds (40 epochs). The world is `make_ma_env("A", coupling=False)`: factory arm `"A"` is the shared substrate, not experimental condition A. Reward coefficients, impulse 0.12, harvest yield 0.1, and regeneration 0.02 are the factory defaults.

A scheduled depositor harvests both candidate cells, one step west and one step east of `(16, y)`, for 400 steps each. The true cell receives the production impulse. The false cell is harvested with agent 0 suppressed, so the impulse count on that cell is 0. Deposit order is crossed with side. Resources are then set back to 100 on the shared world; substrate arrays are not edited. A scalar pheromone (`preflight/scalar_field.py` coefficients) gains its deposit on every harvest, including the suppressed one.

The learned receiver takes one real step west or east, then repeats HARVEST or REST for 8 steps. Each condition has its own linear policy. Training rows are `y ∈ {12,14,16,18}`. Held-out rows are `y ∈ {13,15,17,19}`. Training never steps a held-out row. There is one training seed per condition. Zero worlds were excluded.

## Mechanism, all 32 worlds

| Check | Result |
| --- | --- |
| True cell recovery-eligible (`activation < 0.01`, `memory > 0.1`) | 32/32 |
| False cell eligible | 0/32 |
| Max absolute resource gap after equalization | 0 |
| Mean signed memory contrast, `(west − east)` times `+1` if true side is west | 0.778327 |
| Mean signed pheromone contrast, same sign | −0.075045 |

On a recorded world (`y12_W_true_first`), impulse steps are 400 at the true cell and 0 at the false cell. Decision memory is 0.703 on the true side and 0.021 on the false side. Both decision resources are 1.0. The pheromone is higher on the cell harvested later (1.137 east versus 0.457 west on that world), so the trail marks recency, not the impulse.

## Held-out returns

Recomputed from the 80 condition episode files. In-memory means match. Reward sums inside each file match the stored return (0 mismatches). All 148 hashes in `integrity_full.json` were recomputed (0 mismatches).

| Condition | Mean return | SD | Correct side | Exploit |
| --- | --- | --- | --- | --- |
| A ordinary | 1.165028 | 1.126336 | 8/16 | REST on every row |
| B UTD observation | 2.240056 | 0.267965 | 16/16 | REST on every row |
| C ablation | 1.165028 | 1.126336 | 8/16 | REST on every row |
| D scramble | 1.313488 | 0.559435 | 8/16 | REST on 5/16, HARVEST on 11/16 |
| E pheromone | 1.165028 | 1.126336 | 8/16 | REST on every row |

A, C, and E produced the same action list on every held-out row: step west, then REST. They are correct on every west-true row and wrong on every east-true row. That 8/16 rate is a constant west policy on a balanced set, not a policy that chose differently per world.

B stepped to the true cell on all 16 rows and rested. Its return equals the scripted rest-on-true ceiling on every row (mean 2.240056, range 1.980600 to 2.499512). The two values are the two deposit orders: the earlier true cell has decayed further. Scripted harvest on the false cell returns 0.889905.

D also stepped west on all 16 rows. Its exploit choice varied, including harvests on the true cell, so its return sits between the ordinary policy and B.

## Pre-registered tests

Frozen before evaluation: mean paired held-out return above 0.5, one-sided sign-flip. Primary alpha 0.05 for B−A and B−E. Secondary alpha 0.025 for B−C and B−D. The runner sets `information_claim` and `superiority_claim` from those tests in full mode. Both flags are true.

| Contrast | Mean difference | 95% bootstrap CI | Cohen dz | Sign-flip p | Meets frozen rule |
| --- | --- | --- | --- | --- | --- |
| B−A | 1.075028 | [0.537514, 1.612542] | 0.954 | 0.00390625 | yes |
| B−E | 1.075028 | [0.537514, 1.612542] | 0.954 | 0.00390625 | yes |
| B−C | 1.075028 | [0.537514, 1.612542] | 0.954 | 0.00390625 | yes |
| B−D | 0.926568 | [0.590138, 1.260789] | 1.378 | 0.00048828125 | yes |

Eight of the sixteen B−A differences are 0, because A already rests on the west-true cell and matches B there. The other eight are 1.890600 or 2.409512. The p-value `1/256` is `2^8 / 2^16`: the eight zero rows can flip without changing the sum, and the eight positive rows cannot.

## Dependence of those p-values

The four held-out y rows are translations. For A, B, C, and E, returns inside each side × order cell are identical across y. There are four distinct B−A differences: 2.409512 (east, false first), 1.890600 (east, true first), 0 (west, false first), 0 (west, true first).

A sign-flip on those four cells has p = 0.25 (`raw_results/independent_recompute_20261228.json`). That test does not meet 0.05. The frozen n=16 result counts repeated translations as separate configurations. The protocol already defined the sign-flip as a test over configurations, and the runner followed that definition. The p-value should be read as a statement about those 16 rows, not as 16 independent replications and not as multiple training seeds.

D is the exception to exact copying: on `y17_W_false_first` it rests, and on the other west false-first rows it harvests.

## Causal and sequential checks

Ablation C matched A action for action. The B−A gap is the same gap as B−C. Under this task the ordinary channel and the zeroed substrate channel carry no side cue once resources are equalized, and both trained policies locked west.

After a scripted 8-step harvest on the true cell, the already trained B policy still entered that cell on 16/16 rows. Recovery was 0 and mean return was 0.089737, against 1.980600–2.499512 when the same policy rests on an untouched eligible cell. The directional pattern survived the harvest. The recovery payoff did not.

One no-deposition world (`y16`, west, true-first order label, depositor never harvested) gave B return 0.09 and `correct_side` false. That is a single descriptive control.

Agent C is a new weight array, trained on training worlds after greedy B has already acted, then evaluated on held-out worlds after greedy B. It selected the true cell on 16/16 rows. Mean return 2.225488, which is 0.014567 below B on every comparison (range of deficits 0.013034 to 0.016101). B had rested, so this is the trace left by the depositor after one preserving visitor, not a new deposit from B and not a copy of B's weights.

The concurrent probe placed two policies at `(16, y−1)` and `(16, y+1)` and let each take one greedy step from its own observation. They never occupied the same cell (0/16) and never stayed put (0/16). One policy stepped east on every row. This does not show concurrent coordination. The views are not the entry view the policies were trained on.

## What is demonstrated

- A scheduled agent, through the production step, leaves a recovery-eligible trace on one harvested cell and not on the other.
- A later policy, with its own weights and only the local production observation, selects that cell and REST. Its held-out return matches the scripted ceiling.
- The same learner, given ordinary observations, zeroed substrate fields, or the harvest pheromone in the memory slot, locks to west and misses every east-true held-out row.
- Harvesting the eligible cell removes the recovery reward for that same policy.
- A second new policy, entering after the first receiver has rested, still selects the eligible cell.

## Supported, with the limits above

- The frozen configuration-level tests, including B against this pheromone channel, meet their written thresholds. The four-cell collapse does not.
- The pheromone baseline is a genuine scalar trail with the frozen diffusion, decay, and deposit, and it was not weakened by rescaling. It deposits on both harvests, so it does not encode which harvest carried the UTD impulse. The small negative pheromone contrast is an order artefact. E did not use it.
- That is an advantage on this impulse-versus-harvest distinction. It is not a result about persistence, noise, population scaling, or a pheromone that stays silent when the substrate impulse is withheld. Those comparisons were not run.

## Not established

- Repetition across independent training seeds.
- A sign-flip that treats side × order as the only independent cells.
- Concurrent coordination.
- A learned depositor. The depositor followed a schedule.
- Gate C's original navigation criterion.
- A Minecraft demonstration. The existing research-agent path is a scripted Baritone objective. It does not run this policy, and no port was started.

## Unresolved

- Whether a second training seed, or a layout that is not a translation of the same two cells, still produces a policy that tracks the true side.
- Whether a pheromone deposited only on unsuppressed harvests would match B. That baseline was not implemented, because it would copy the impulse gate into the trail.
- Whether a second agent that harvests, rather than rests, corrupts the trace for a third agent. The destructive check used a script, and the learned receiver rested.
- Whether the directional pattern that survived eight harvests remains usable after longer decay.

## Files

- `PROTOCOL.md`, `RECOVERY.md`, `scripts/stage5c_experiment.py`, `tests/test_stage5c_observations.py`
- `raw_results/protocol_frozen_full.json` (status `pre_evaluation`)
- `raw_results/summary_full.json`, `raw_results/mechanism_full.json`, `raw_results/full_run.log`
- `raw_results/episodes/full_*.npz`
- `raw_results/independent_recompute_20261228.json` (written with this report, after the run manifest)
- `integrity_full.json` covers the run outputs. It does not cover this report or the independent recompute file.
