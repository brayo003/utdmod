# Phase 10C Observation and Inference Diagnostic

## Finding

The live-server actions are produced by the frozen candidates from the captured 91-dimensional live observations. Replaying each captured input through its candidate reproduces the server telemetry probabilities to at most `1.7e-16`; the greedy argmax matches the logged selected action. This rules out an executor changing the policy’s chosen action before selection.

The stored headless and live snapshots are not equal. Even the closest headless snapshot with the same stage, cue, and prior A sender branch differs in substrate/presence features. The live observation therefore does not reproduce the frozen reference input. The replay shows an input distribution discrepancy associated with both wrong A→B selection (seed-101002) and `HOLD` at B return (episode-1664). It does not isolate a single causal feature; that would need controlled live observation ablations.

## Sources and replay method

- Live raw features and logged probabilities: `server_integration_acceptance/raw/*_runtime_telemetry.jsonl`, event `DECISION_SELECTED`.
- Headless references: `decision_boundary_recovery/{seed101002,episode1664}_disjoint_candidate_heldout_java_raw.json`, section `episode_records.FULL[].stages[]`.
- Candidate parameters and normalizer: the corresponding frozen `*_disjoint_integrated_output_head_candidate.model.json` files.
- The replay applies `(x - input_offset) * input_scale`, then row-major `tanh(W1*x+b1)`, then `W2*h+b2`, and the model’s stable softmax. Model files were read only.
- The JSON companion contains the exact captured live 91-vectors, normalized 91-vectors, seven logits, seven probabilities, and closest eligible headless reference vectors/logits for each reached stage. “Closest” is explicitly not an exact matched observation: no identical headless/live vector exists in the archived records.

## Replayed decisions

Action/logit order is `HOLD, APPROACH, RETREAT, REPOSITION, AIM, FIRE, EVADE`.

| Candidate | Stage | Server action | Live logits (7) | Nearest eligible headless action | Headless logits (7) |
|---|---:|---|---|---|---|
| seed-101002 | 0 | RETREAT | `[-9.01622634, 0.459081651, 12.5085481, -8.9521292, -9.00399741, -8.89728656, -8.99779366]` | RETREAT | `[-9.01556029, -0.0752695929, 13.1853653, -8.95143334, -9.00332558, -8.89656215, -8.99711866]` |
| seed-101002 | 1 | APPROACH | `[-8.91078703, 6.98844595, -1.32533305, -8.84090182, -8.89748071, -8.78090041, -8.89071711]` | APPROACH | `[-8.91178183, 6.91551113, -1.14711047, -8.84196237, -8.89848742, -8.78201867, -8.8917298]` |
| seed-101002 | 2 | APPROACH | `[-9.01152783, 4.6736897, -1.5862369, -8.94733079, -8.99926805, -8.89238354, -8.99304711]` | RETREAT | `[-9.09750083, 1.14486724, 9.48180529, -9.03804411, -9.08611713, -8.98735007, -9.08036918]` |
| episode-1664 | 0 | RETREAT | `[-4.42539556, -5.35870858, 10.270012, -4.20703445, -4.20672471, -4.27869478, -4.25207138]` | RETREAT | `[-4.52641725, -5.17944577, 10.3605732, -4.30478773, -4.30496577, -4.38943078, -4.34818156]` |
| episode-1664 | 1 | APPROACH | `[-0.909836848, 7.53858078, -2.81279001, -1.01705112, -1.05350668, -1.01951338, -1.11590805]` | APPROACH | `[-1.10936693, 8.11415061, -3.24050553, -1.18566921, -1.21265652, -1.1912635, -1.2725999]` |
| episode-1664 | 2 | RETREAT | `[-3.10943783, -4.44657313, 3.66042408, -3.23285973, -3.23737563, -3.18954222, -3.28769208]` | RETREAT | `[-7.92725826, -1.87602536, 6.21576004, -7.79625004, -7.777194, -7.80678756, -7.78228219]` |
| episode-1664 | 3 | HOLD | `[2.49853183, -4.27542834, -1.06610836, 2.10143325, 2.07865336, 2.15294803, 1.97294112]` | APPROACH | `[-1.64283912, 5.9824175, -0.594391783, -1.6915617, -1.70430912, -1.6635768, -1.81766958]` |

The same input’s server probabilities and replay probabilities agree within floating-point rounding. For the two discrepant decisions, the live policy strongly prefers `APPROACH` at stage 2 for seed-101002, and prefers `HOLD` by a smaller logit margin (`0.3456`) at stage 3 for episode-1664. The corresponding nearest headless inputs prefer the expected `RETREAT` at stage 2 and `APPROACH` at stage 3.

## Observation discrepancy

For the closest eligible paired snapshots, maximum absolute feature difference is `1.0` in every listed stage. The largest deltas are presence features 51–54 (each is binary), with additional differences across substrate features 18–47 and UTD features 55–84. At receiving stages, the source-area activation/ledger magnitudes also differ. These are not cosmetic metadata differences: they are part of the frozen model input.

Ordinary task features and the stage one-hot are otherwise aligned in these nearest comparisons. Feature 14 is the same low cue for stage 0 and neutral cue for return/receive stages. The exact live and headless values are in the companion JSON, so comparison is reproducible without relying on rounded prose.

## Destination and action encoding

The headless Phase 10 environment maps `APPROACH` to the positive branch sign and `RETREAT` to the negative sign for both the A north/south send/receive axis and the B east/west send/receive axis. Production `Phase10ReciprocalRuntime.destinationForStage` uses the same action-to-direction mapping:

- stages 0 and 2: `APPROACH` → north (`z - 16`), `RETREAT` → south (`z + 16`);
- stages 4 and 5: `APPROACH` → east (`x + 16`), `RETREAT` → west (`x - 16`).

The seed-101002 sender’s `RETREAT` destination was `[8,64,24]`. Its receiver’s live `APPROACH` destination was `[8,64,-8]`, the opposite branch. The tracker measured arrival at the commanded receiver destination, then the coordinator correctly rejected the task action. For episode-1664, B selected `RETREAT`; the accepted destination was `[8,64,24]`, matching A’s send branch. The movement executor accepted and followed the intended destination. No evidence shows the executor remapped either movement.

`HOLD` is a policy output, not a movement command. `MarlSkeletonController.finalizeDecision` assigns `DecisionStatus.HOLD`; the experiment dispatch in `MarlSkeletonService.actuateChunk` only enters the destination/executor path for `DecisionStatus.APPLIED`. Consequently there is no `COMMAND_ACCEPTED` record for B’s stage-3 HOLD and no execution callback. The coordinator remains on stage 3 and times out. The hold is not caused by an executor replacing an APPROACH command; the recorded 91-vector replays to HOLD before execution.

## Entity/navigation/stage effects

The experiment observation adapter deliberately derives ordinary features from the agent’s current chunk, configured origin, cue, and stage. Thus actual entity position affects relative-distance/direction and local-position features. The published substrate snapshot can change the substrate/UTD feature slices between decisions. Stage transitions change the stage one-hot.

At episode-1664 stage 2, the tracker declared arrival at distance tolerance while Minecraft navigation still reported `MOVING` (path node 15 of 16). The tracker did not stop the navigation controller. Stage 3 observations then continued to be sampled while the entity/navigation and published world state could evolve; telemetry local-position features drifted during the repeated HOLD decisions. This means the first stage-3 snapshot already followed a stage transition while the physical navigator had not yet reported idle. It is a separate state-stability issue, but it does not explain away the first HOLD: the first stage-3 snapshot itself deterministically produces HOLD under the candidate.

The experiment task observation builder does not read the live combat target’s health for feature 14; it uses the assigned task cue. The experiment action context also supplies task capabilities rather than ordinary live target acquisition. Position and published-state changes still affect the observation as described above.

## Conclusion and limits

- **Inference implementation:** consistent. Replayed live vectors reproduce runtime probabilities and actions.
- **Action executor mapping:** consistent with requested action and configured destination for observed movement commands.
- **Stage/branch geometry:** action-to-branch encoding matches the headless convention; the seed-101002 receiver selected the opposite action from its sender.
- **Input parity:** not established. Captured live vectors differ materially from nearest same-stage/cue headless vectors, especially in substrate presence and spatial values.
- **HOLD diagnosis:** candidate B’s live vector produces HOLD; HOLD is not dispatched as movement and the coordinator times out. The current evidence points to input distribution/decision selection, with ongoing navigation after tolerance as a potential subsequent-observation confound. It does not identify a single causal feature.

The existing runtime telemetry stores raw features and probabilities but not normalized values, logits, or decision status. The attached exact normalized inputs and logits are deterministic replays from each frozen model and captured raw input, not fields that were logged at the server at decision time. Logged probabilities validate that reconstruction. The closest headless comparison is not an exact matched pair; a truly matched comparison would require a controlled server snapshot or an observation-level experimental fixture that aligns all 91 features without fabricating physical arrival or publication.

## Artifact

[Exact live and closest headless snapshots, normalized arrays, logits, probabilities, IDs, and deltas](</home/lenovo/Git/new_world/simulation_lab/marl_phase10b_reverse_relay_diagnosis/server_integration_acceptance/observation_inference_comparison.json>)

SHA-256: `3e579eaa700b4d04f365ec32fb35cc5135b9db034fdda7d95004697bc37e5ab4`.
