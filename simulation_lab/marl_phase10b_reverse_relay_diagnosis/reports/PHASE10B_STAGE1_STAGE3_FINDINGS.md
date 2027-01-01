# Phase 10B — Stage 1–3 and receiver diagnostic findings

## Scope and state

This record preserves the original Phase 10 negative result. It does not replace or edit the Phase 10 report or primary evaluation. At inspection, the repo was clean on `defect-correction-baseline` at `4502cabca4ffca6d97fc84dfeccd53788dad56b6`. The first probes did not modify source. After proving one telemetry bookkeeping defect, a narrow test-only fix was made in `Phase10Environment` and asserted in `Phase10ContractTest`; no model/checkpoint/evaluation artifact was changed. New diagnostic scripts/outputs are isolated under the Phase 10B directory. No training or live Minecraft run occurred.

The final checkpoint paths and hashes were:

- 30k seed 101001: `simulation_lab/marl_phase10_reciprocal_substrate/checkpoints/phase10_seed101001_20270101T184835Z/phase10_shared_latest.model.json`, SHA-256 `598f062ba3012cf40306d07a8d7ea825a5610b9ba922dc47f88504a980aa174a`.
- 60k seed 101002: `simulation_lab/marl_phase10_reciprocal_substrate/checkpoints/phase10_seed101002_20270101T190520Z/phase10_shared_latest.model.json`, SHA-256 `400c12db1a19561d7644a3b2a1fa5c334377481130f49000e2a18dea34932751`.

The cue feature is confirmed from `Phase2ObservationContract.FEATURE_TARGET_HEALTH_FRAC == 14`. Phase 10 stage bits are 85–90: A_PRIVATE_SEND at 85 and B_PRIVATE_SEND at 89. Probes start from stored, valid 91-D training observations where A’s event was accepted, copy the observation, and alter only feature 14 between 0.20 and 0.90.

## Stage 1 — matched cue probe

Both saved networks reproduce the policy collapse. The positive control behaves as intended at A_PRIVATE_SEND: low cue selects RETREAT; high cue selects APPROACH. At B_PRIVATE_SEND, both cues select RETREAT in both checkpoints.

| Checkpoint | Stage | Cue 0.20 | Cue 0.90 | Selected action changes? |
|---|---|---|---|---|
| seed 101001 | A_PRIVATE_SEND | RETREAT | APPROACH | Yes |
| seed 101001 | B_PRIVATE_SEND | RETREAT | RETREAT | No |
| seed 101002 | A_PRIVATE_SEND | RETREAT | APPROACH | Yes |
| seed 101002 | B_PRIVATE_SEND | RETREAT | RETREAT | No |

For seed 101001 at B_PRIVATE_SEND, P(APPROACH) changes from about 0.0000005 to 0.02579, but P(RETREAT) remains 0.99993 and 0.93529. For seed 101002, P(RETREAT) remains approximately 1.0 for both cues. The observation contains the intended stage bit and cue values, so these examples do not indicate a missing cue or malformed stage indicator.

This confirms the B sender policy collapse. It does not alone identify why training produced it.

## Stage 2 — normalisation and hidden activation probe

The trainer computes `offset = mean` and `scale = 1/std` when `std > 1e-6`; otherwise it sets scale to 1. The checkpoint stores offset and scale, not the original standard-deviation vector.

Both checkpoints contain very large scales on low-variance legacy substrate inputs:

- Seed 101001: maximum scale 986,137 at feature 20 (`phase1.SELF.field_depth`); feature 21 baseline scale 295,338.
- Seed 101002: maximum scale 996,891 at feature 20; feature 21 baseline scale 298,558.
- These imply estimated standard deviations just above `1e-6` for feature 20 and roughly `3.35e-6` for feature 21.
- Target-health normalization itself is moderate: cue values normalize to approximately -1.90/-1.92 and +1.55/+1.54 in the two models.

The actual accepted-A-trace B_PRIVATE_SEND template differs materially between runs:

- Seed 101001: maximum absolute normalized input 2.24; maximum hidden preactivation 3.67; 7.8% of tanh units have absolute activation at least 0.99 for the low cue and 0% for the high cue; none reach 0.999.
- Seed 101002: maximum absolute normalized input 6.03; maximum hidden preactivation 19.30; 63.5%/62.5% of units reach absolute tanh activation at least 0.99 for low/high cues, and 43.8%/42.7% reach at least 0.999.
- For seed 101002, the large actual normalized entries include the accumulated south contribution/target channels (about 6.03) and south activation channels (about 5.88). The worst inverse scales at features 20/21 are not themselves the largest normalized values in this sampled observation.

This supports a saturation concern for the seed-101002 B-stage sample. It does not explain the seed-101001 collapse, whose sampled B-stage hidden activations are not comparably saturated. Therefore the suspected normaliser issue is not established as the sole cause.

## Stage 3 — substrate-input zeroing diagnostic

For B_PRIVATE_SEND only, normalized features 18–84 were set to zero after applying the stored normalizer. Feature 14, the remaining ordinary features, and stage indicator 89 were preserved exactly. This is a diagnostic intervention, not a production change.

- Seed 101001: both cues still select RETREAT. For cue 0.90, P(APPROACH) falls from 0.02579 to 0.00712; zeroing substrate does not restore cue-sensitive behavior.
- Seed 101002: tanh saturation disappears (fraction at |tanh|≥0.999 goes from about 0.43 to 0), but both cues still select RETREAT. For cue 0.90, P(RETREAT) remains about 0.9974.

Substrate inputs contribute to saturation in the seed-101002 example, but removing them is not sufficient to repair the B cue mapping. The probe rules out “substrate inputs alone drown the cue” as a complete explanation. It does not rule out a training/normalizer interaction as a contributing factor.

## Reverse publication trace

A separate 16-pair diagnostic forced only B’s stage-4 branch west/east and left A’s stage-5 policy action learned. Across all 16 pairs:

- Receiver A’s first 18 ordinary features were identical.
- B’s UUID matched the contribution source UUID.
- Actual origins were west `[-1,0]` and east `[1,0]`.
- Both contributions were accepted.
- The exact contribution IDs appeared in A’s observed-contribution IDs, and A’s observation epoch was at least the publication epoch.
- West/east published target-information features differed as expected: W contribution/target at indices 75/77 versus E at 81/83; legacy spatial substrate also differed at the corresponding W/E blocks.
- A’s selected action changed in 0/16 pairs; it selected RETREAT on both branches.

This provides direct headless evidence that the B contribution reaches A’s published observation with spatially distinct features. It points to a reverse receiver policy that ignores/has not learned this distinction, in addition to B’s sender collapse.

A diagnostic telemetry field was defective: `Phase10Environment` saved `finishedStage`, incremented `stage`, then computed `published_contribution_present` from the incremented stage. This made the field false for the send stage even when the exact ID was later observed. The narrow correction now keys the field on `finishedStage`; focused `Phase10ContractTest` passed for published sends and the expired-event case. Repeating the 16-pair trace reports accepted, published, exact ID observed, and epoch barrier as true in all pairs. Original Phase 10 artifacts remain unchanged.

## Stage 5 — small receiver-only separability diagnostic

To isolate receiver learnability without a PPO campaign, 32 seeds were selected with exactly 8 examples of each joint A/B cue pair. For each seed, B's branch was forced west and east through the unchanged Java sink/publication/observation route; A's policy action was not forced. This produced 32 west and 32 east observations, split by seed into eight folds.

- The existing learned A receiver selected RETREAT in all 32 west and all 32 east samples.
- A regularized linear readout using only Phase 9 spatial channels (55–84) classified branch at 100% in every held-out fold.
- A readout using only legacy published substrate features (18–47) also reached 100% in every fold.
- An ordinary-plus-stage control readout scored 50% in every fold.
- A linear readout of the frozen Phase 10 MLP hidden representation reached 100% grouped-fold accuracy.

These are small-sample mechanism probes, not a recovered production Phase 10 policy or final statistical evaluation. A subsequent isolated diagnostic head, trained on 64 balanced examples with the same frozen extractor and evaluated on 64 examples from disjoint seeds, achieved 100% held-out accuracy and changed action in all 32 west/east pairs. The original policy still selected RETREAT for all 64. This strengthens the conclusion that receiver decoding/training coverage, rather than missing substrate delivery, is the immediate issue. B's private sender collapse remains a separate unresolved task. Full method/results are in `PHASE10B_RECEIVER_HEAD_DIAGNOSTIC.md`.

## Evaluation balance check

The preserved final Phase 10 primary 128 seeds are not balanced: A has 81 bit-1 and 47 bit-0; B has 63 bit-1 and 65 bit-0. The 63.3% ORDINARY_ONLY A→B score equals A’s bit-1 majority and is consistent with a constant APPROACH baseline. It should not be interpreted as leakage. Future recovery evaluation must use exactly 32 episodes for each joint cue pair.

## Decision and economical next step

The current evidence establishes the sender collapse, shows severe saturation in one checkpoint but not the other, and shows that zeroing substrate does not restore B’s cue action. It also verifies B→A contribution delivery and shows the existing A receiver does not use the varied signal. Do not apply a speculative normalizer fix yet.

The receiver diagnostic now shows the task is learnable with a frozen trunk, but the trained diagnostic head is not a shared PPO policy. The next justified step is a bounded shared-policy PPO update using balanced forced-branch experience, with the normalizer unchanged and a new checkpoint, followed by a separate B_PRIVATE_SEND cue-learning test. Do not run the main causal sweep or live experiment until both sender/receiver behaviors work in the shared learned policy.

## Artifacts

- Matched cue, normalization, hidden activation, and substrate-zero results: `probes/existing_checkpoint_numeric_probe.json`.
- Paired reverse publication path: `probes/reverse_publication_16_pairs.json`.
- Receiver-only balanced observation set and grouped readout results: `probes/receiver_separability_32_pairs.json` and `probes/receiver_hidden_readout.json`.
- Trained receiver head and held-out comparison: `reports/PHASE10B_RECEIVER_HEAD_DIAGNOSTIC.md`, `probes/receiver_head_training_heldout.json`, and `checkpoints/phase10b_receiver_head_diagnostic.model.json`.
- Reproducible scripts: `scripts/probe_existing_checkpoints.py`, `scripts/probe_reverse_publication.py`, `scripts/receiver_separability_probe.py`, and `scripts/train_receiver_head_diagnostic.py`.
- Original Phase 10 report, checkpoints, training records, evaluation records, and gate analysis are untouched.
