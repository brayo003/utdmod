# Phase 10B — balanced reverse-receiver head diagnostic

## Question

Can A_RECEIVE_B learn the reverse branch signal when B's west/east contribution is varied evenly, using actual Java-published observations, without changing the Phase 10 normalizer or hidden feature extractor?

## Method

- Frozen checkpoint: Phase 10 seed 101001, SHA-256 `598f062ba3012cf40306d07a8d7ea825a5610b9ba922dc47f88504a980aa174a`.
- Java remained authoritative for stage transitions, contribution submission, `SubstrateEventSink`, ledger processing, epoch publication, and A's published receiver observation.
- Only B's stage-4 branch was forced. A's stage-5 action was not forced.
- Split by episode seed: 32 training seeds and 32 held-out seeds, disjoint.
- Each split contains exactly 8 seeds per joint private-bit combination (00, 01, 10, 11). Both west and east branches were generated for every seed: 64 training observations and 64 held-out observations, 32 per branch in each split.
- Reused the checkpoint's normalizer, W1/b1, and tanh hidden representation unchanged. Trained only a separate 2-action linear softmax receiver head for 2,500 full-batch gradient steps.
- The diagnostic head is saved outside the production Phase 10 checkpoint namespace and is not installed in the Java controller.

## Results

| Measurement | Frozen A policy | Diagnostic receiver head |
|---|---:|---:|
| Held-out west examples correctly classified | 0/32 | 32/32 |
| Held-out east examples correctly classified | 0/32 | 32/32 |
| Held-out total | 0/64 | 64/64 |
| West/east paired action changed | 0/32 | 32/32 |

The original A policy selected RETREAT on all 64 held-out examples. The diagnostic head selected RETREAT on all 32 west examples and APPROACH on all 32 east examples. Mean absolute change in the diagnostic head's east probability across paired interventions was `0.9996085`. Held-out confusion matrix, with actual rows west/east and predicted columns west/east, was `[[32, 0], [0, 32]]`.

Every sample passed provenance checks: B's exact UUID contributed at the expected east/west origin, the event was accepted and published, the exact contribution ID appeared in A's observation, and A's observation epoch was at least the contribution publication epoch.

## Interpretation and limits

This is strong mechanism evidence that the reverse receiver input is learnable with a frozen Phase 10 feature extractor when branch examples are balanced. It also confirms the original policy's output component ignored the available distinction. It does **not** recover the shared Phase 10 policy, establish B's private-cue sender behavior, meet the full reciprocal acceptance gates, or justify live Minecraft testing. The sample is a small controlled diagnostic, not a final performance evaluation.

The normalizer was held constant. No normalizer floor, UTD equation, substrate pathway, observation schema, or production inference code changed. The original Phase 10 checkpoint and negative evaluation artifacts remain untouched.

## Artifacts

- Full per-sample observations, contribution provenance, original policy outputs, paired sensitivity, confusion matrix, and training metadata: `probes/receiver_head_training_heldout.json`.
- Diagnostic head only: `checkpoints/phase10b_receiver_head_diagnostic.model.json` (SHA-256 is recorded in the JSON result).
- Reproducible generator/trainer: `scripts/train_receiver_head_diagnostic.py`.
