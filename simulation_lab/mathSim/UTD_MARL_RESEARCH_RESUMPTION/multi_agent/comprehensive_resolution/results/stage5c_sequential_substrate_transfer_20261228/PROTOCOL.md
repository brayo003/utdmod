# Stage 5C protocol

New prospective experiment. This is not a re-scoring of Gate C and not a reinterpretation of Stage 5, 5B, 6, or 7.

## Question

After agent A has left, can a later agent, with no access to A's weights or messages, use the shared UTD substrate to choose a consequential action that a matched ordinary observation cannot justify, and does that advantage exceed a conventional pheromone channel under the same task?

## Task

Two candidate cells sit one step west and one step east of the entry cell `(16, y)`. A scheduled depositor harvests both cells for 400 steps each.

- True cell: harvest delivers the production substrate impulse and extent.
- False cell: the same harvest and resource depletion, with agent 0's substrate impulse withheld (`suppress_agents`).
- Deposit order is `true_first` or `false_first`, crossed with the true side. Order is not the label.
- The depositor then rests until the true cell is recovery-eligible (`activation < 0.01` and `memory > 0.1`), or 500 steps, and is parked away from the candidates.
- Every resource cell is then set back to `initial_resource` (100). This equalization is applied once, to the shared world, before any receiver observation. It removes the small order-linked resource gap. Substrate arrays are not edited.
- A scalar pheromone field, with the frozen coefficients in `preflight/scalar_field.py` (`delta = 0.004497752612825716`, `d = 0.0006723946508132617`, `decay = 0.9998`), diffuses every environment step and gains `delta` on every harvest, including the suppressed harvest.

The receiver starts at `(16, y)`. Its first real action is one step west or one step east. It then repeats either HARVEST or REST for 8 steps. Rewards are the production rewards returned by `MATwoAgentEnv.step`. No reward term is added.

The depositor is a scheduled environment-facing actor. Receivers are learned. That distinction is part of the result, not a claim that the depositor learned the task.

## Conditions

World dynamics and the snapshot are identical. Only the 32-dimensional observation passed to that condition's policy changes.

| Code | Channel |
| --- | --- |
| A | Ordinary: five substrate fields zeroed. Resource and position kept. |
| B | Production observation: A, M, D, B, S, resource, position. |
| C | Ablation: same zeroing as A. An independent policy is trained so that a label-only effect would show up as A ≠ C. |
| D | Scramble: the five spatial blocks' substrate fields are jointly permuted. The permutation is fixed for a configuration and drawn independently of the true side. Resource and position stay put. |
| E | Stigmergy: substrate fields zeroed, and the scalar pheromone written into the memory slot of each local block. |

A and C are the same function. They are both run because the protocol asked for an ordinary channel and an ablation channel.

## What is not shared

Each condition has its own linear policy weights. There is no shared replay buffer, hidden state, or message. Later agents are new weight arrays. They see only the restored world and their own observation channel.

## Splits

Training rows `y ∈ {12, 14, 16, 18}`. Held-out rows `y ∈ {13, 15, 17, 19}`. Each row carries both sides and both deposit orders (4 worlds per row). Training never steps a held-out row. The grid is deterministic, so these rows are held-out configurations, not 16 independent physical replicates. The sign-flip test is over configurations and is reported that way.

Smoke uses the two `y = 16` worlds of opposite side only, and it is a mechanism check, not the confirmatory test.

## Policies

Two-head linear softmax. Head 1 chooses west versus east from the entry observation. Head 2 chooses HARVEST versus REST from the arrival observation. REINFORCE uses the receiver's summed production return and an exponential-moving-average baseline. Evaluation is greedy.

## Endpoints, frozen before held-out evaluation

Primary information claim: mean paired held-out return, B minus A, greater than 0.5, one-sided sign-flip `p < 0.05`.

Primary superiority claim: mean paired held-out return, B minus E, greater than 0.5, one-sided sign-flip `p < 0.05`. Otherwise no UTD advantage over this pheromone baseline is established.

Secondary: B minus C, and B minus D, same margin, Bonferroni `p < 0.025`.

Descriptive, not primary: correct-side rate, recovery reward, later-agent return after the learned receiver rests or harvests, return after a scripted destructive harvest on the true cell, and one no-deposition world.

A positive B minus A result supports the information claim only if the mechanism log shows the true cell eligible, the false cell ineligible, and the ordinary channel without a side cue.

## Later agents

Agent C is a new policy trained on training worlds after greedy B has acted, then evaluated on held-out worlds after greedy B. A scripted HARVEST on the true cell is a separate causal intervention. Concurrent play is a two-policy probe at the entry cell's north and south neighbours. It is exploratory.

## Out of scope

Gate C's original navigation criterion is unchanged and unpassed. Minecraft is out of scope until this cycle is actually observed.
