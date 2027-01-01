# Phase 10B — B sender source diagnosis and bounded probe plan

## Provenance and preservation

- Branch: `defect-correction-baseline`
- HEAD: `4502cabca4ffca6d97fc84dfeccd53788dad56b6`
- Working tree already contained the Phase 10B diagnostic directory and two uncommitted test changes: `Phase10ContractTest.java` and `Phase10Environment.java`.
- Original Phase 10 checkpoints, reports, training records, and evaluation outputs remain untouched.
- Receiver diagnostic model SHA-256 verified as `4ff3006eef09c8c57a36791376abe1b819f594578e40cb11726348ce1bde4ee1`; its heldout result records the same hash and frozen source checkpoint `598f062ba3012cf40306d07a8d7ea825a5610b9ba922dc47f88504a980aa174a`.
- Receiver head dimensions are 2 × 64 plus two biases, with output order RETREAT, APPROACH. It applies the same stored Phase 10 normalization and frozen W1/b1 tanh layer as the source model, then uses a two-class softmax and cross-entropy objective.

## A1 — matched B sender reproduction

Source: `probes/existing_checkpoint_numeric_probe.json`. Observations were copied from valid stored 91-D stage records; only feature 14 changed from 0.20 to 0.90. The active stage indicator remained A_PRIVATE_SEND (85) or B_PRIVATE_SEND (89). All listed logits use the existing seven-action order HOLD, APPROACH, RETREAT, REPOSITION, AIM, FIRE, EVADE.

| Checkpoint | Stage | Cue 0.20 selected / P(APPROACH), P(RETREAT) | Cue 0.90 selected / P(APPROACH), P(RETREAT) | Selected action changes? |
|---|---|---:|---:|---|
| seed 101001 | A_PRIVATE_SEND | RETREAT / 0.000018, 0.999943 | APPROACH / 0.999332, 0.000478 | Yes |
| seed 101001 | B_PRIVATE_SEND | RETREAT / 0.0000005, 0.999932 | RETREAT / 0.025793, 0.935293 | No |
| seed 101002 | A_PRIVATE_SEND | RETREAT / 0.000060, 0.999940 | APPROACH / 0.999989, 0.000008 | Yes |
| seed 101002 | B_PRIVATE_SEND | RETREAT / 0.00000000075, 0.999999949 | RETREAT / 0.000000060, 0.999997087 | No |

The cue changes B’s output distribution slightly in seed 101001 but does not overcome its RETREAT logit. The positive control shows feature 14 and the trained model can support the intended cue mapping at A_PRIVATE_SEND. The normalizer and trunk are not changed for the next diagnostic.

## A2 — source-level sender learning path

1. **Cue construction:** `Phase10Environment` chooses independent evaluator-only bits. Stage 4 builds target health 0.20 or 0.90 from B’s bit. The target health value is passed to the normal Phase 9 observation path; evaluator bits are retained separately for scoring.
2. **Observation construction:** feature 14 is `target_health_frac`; the stage one-hot is feature 89 at B_PRIVATE_SEND. The prior matched-observation probe confirms both values are present.
3. **Normalization and inference:** `train_phase10.py` uses a single normalizer for the 91-D shared policy. Inference runs the same normalized tanh trunk and seven-action linear softmax at each stage.
4. **Action and branch mapping:** action 1 APPROACH encodes bit 1; action 2 RETREAT encodes bit 0. Other actions remain valid policy outputs but do not make the intended branch contribution. The environment derives the branch from the selected action.
5. **Reward:** at stages 0 and 4, a correct cue branch receives 1.0 for the correct arrival, plus movement, accepted contribution, and publication bonuses (up to 1.6 total). Wrong APPROACH/RETREAT receives the movement and contribution/publication bonuses but no correct-arrival point. Non-branch actions do not submit the intended event. The stage-4 data shows the reward distinction by B bit (e.g. run 1 mean 1.557 for bit 0 vs 0.625 for bit 1; run 2 mean 1.584 vs 0.751). This is a meaningful local reward signal, not a missing label.
6. **Transition and advantage:** the trainer samples actions from the seven-action distribution, records the sampled action/log probability/value and Java reward, then computes discounted return-to-go over six stage rewards. Concatenation is stage-major and return targets are transposed to the same stage-major order. PPO advantages are normalized globally for each update, across all six roles/stages.
7. **Loss and gradients:** the Phase 9 PPO updater forms one clipped policy loss and one value loss for all stage samples; one shared W2/b2 receives gradients from every stage, while W1/b1 receive combined actor and value gradients. There is no per-stage policy loss, gradient norm, or attribution log, so the existing records cannot establish whether B’s gradient was overwhelmed or conflicted with another stage.
8. **Checkpoint lifecycle:** each run saves the same shared seven-action model and normalizer. There is no separate B sender head or stage-specific output component in the existing checkpoint architecture.

Stored training records contain balanced B cues (approximately 50/50) and repeated examples of both branches. For run 101001, B stage actions by bit were: bit 0, 14,621 RETREAT and 83 APPROACH; bit 1, 14,025 RETREAT and 575 APPROACH. For run 101002: bit 0, 29,655 RETREAT and 74 APPROACH; bit 1, 24,828 RETREAT and 4,771 APPROACH. These are sampled training actions, not label counts. They show both action outcomes occurred, but the second run had much more one-sided B output by its later training trajectory. The stored per-stage rewards also show the environment rewarded correct and incorrect branches differently. A concrete reward-construction defect is not established.

### Current interpretation

The failure is reproduced, and missing cue examples or a missing reward consequence are not supported by source or traces. A possible contributor is the shared PPO objective: B’s sender action is optimized jointly with five other stages and a shared output layer, with one globally normalized advantage batch. Current telemetry does not prove gradient conflict or identify a faulty PPO equation. Normalization saturation is present in one checkpoint but substrate-zeroing did not restore the B cue mapping, so it remains a secondary concern rather than the demonstrated cause.

## Smallest justified sender diagnostic (proposed before execution)

- **Question:** can a separate output head learn B’s cue-to-action mapping from the frozen representation and actual B-stage observations?
- **Changed variable:** only a new two-class linear output head trained with cross-entropy labels RETREAT for feature-14 cue 0.20 and APPROACH for cue 0.90.
- **Held fixed:** checkpoint 101001, its normalizer, W1/b1 tanh extractor, Java observation/contribution/publication pathway, stage construction, and all non-head parameters.
- **Data:** 32 training episode seeds and 32 disjoint held-out episode seeds, balanced across all four private-bit pairs (8 per pair per split). This yields 32 actual B_PRIVATE_SEND observations in each split. Extract the observation from Java bridge episodes; do not force B’s branch. Use target health as the visible label source. This is a diagnostic supervised label, not runtime input.
- **Measurements:** train/heldout accuracy, per-cue accuracy, confusion matrix, RETREAT/APPROACH probabilities and selected-action counts, and paired cue counterfactual sensitivity per held-out seed.
- **Interpretation:** success shows that B’s cue and frozen representation are sufficient and narrows the failure to shared output/PPO optimization. Failure redirects investigation to the actual stage-4 observation distribution or action/label path. Neither outcome alone recovers the production policy.
- **Scale rationale:** 32 training and 32 held-out observations are sufficient for this binary separability probe and use disjoint balanced episode seeds. No large PPO run, UTD change, normalizer change, or Minecraft world is part of this probe.

## Next decision boundary

This report documents findings before running the B sender head. The new diagnostic output will be saved under Phase 10B only. Receiver output-layer integration and any small combined policy test remain subsequent steps and depend on this sender result.

## Sender probe outcome

The proposed probe completed. Training and held-out accuracy were both 32/32. Held-out bit-0/cue-0.20 and bit-1/cue-0.90 accuracy were each 16/16. The frozen policy selected RETREAT for all 32 held-out samples and changed action in 0/32 matched cue flips. The new diagnostic head changed action in 32/32 flips, with mean absolute APPROACH-probability change 0.996895. It used the exact 91-D B_PRIVATE_SEND observation and actual Java bridge stage construction. Results: `probes/sender_head_training_heldout.json`; model: `checkpoints/phase10b_sender_head_diagnostic.model.json`.
