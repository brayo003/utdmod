# Phase 10B — Sender diagnosis and reciprocal output recovery

## 1. Repository and artifact state

- Branch: `defect-correction-baseline`
- HEAD: `4502cabca4ffca6d97fc84dfeccd53788dad56b6`
- The tree was already dirty at the start of this continuation: two uncommitted Phase 10 headless telemetry test changes and the Phase 10B diagnostic directory. No branch, commit, push, merge, reset, clean, or switch operation was performed.
- Original Phase 10 checkpoints, reports, and evaluation evidence were not overwritten. The original negative result remains in `simulation_lab/marl_phase10_reciprocal_substrate/reports/PHASE10_FINAL_REPORT.md`.
- Phase 10B evidence is isolated under `simulation_lab/marl_phase10b_reverse_relay_diagnosis/`. No Minecraft world was created and no live experiment was run.

The previously trained receiver diagnostic head SHA-256 was verified as `4ff3006eef09c8c57a36791376abe1b819f594578e40cb11726348ce1bde4ee1`. Its 2×64 weight matrix and two biases use action order RETREAT, APPROACH; it shares the frozen 64-unit tanh representation and stored normalizer from Phase 10 seed 101001.

## 2. B sender failure reproduced

Matched, contract-valid observations copied from stored Phase 10 training records changed only target-health feature 14 from 0.20 to 0.90. A_PRIVATE_SEND’s one-hot was feature 85; B_PRIVATE_SEND’s was feature 89. Both original checkpoints correctly switch A’s action, and both select RETREAT at B_PRIVATE_SEND for either cue.

| Checkpoint | A cue 0.20 → 0.90 | B cue 0.20 → 0.90 | B selected action change |
|---|---|---|---|
| 30k seed 101001 | RETREAT → APPROACH | RETREAT → RETREAT | No |
| 60k seed 101002 | RETREAT → APPROACH | RETREAT → RETREAT | No |

At B’s stage, seed 101001 changes P(APPROACH) from about 0.0000005 to 0.02579, but P(RETREAT) remains 0.99993 and 0.93529. Seed 101002 keeps P(RETREAT) above 0.999997. Full logits/probabilities and normalized inputs are in `probes/existing_checkpoint_numeric_probe.json`.

## 3. Source-level diagnosis of sender training

The existing Phase 10 trainer correctly generated independently balanced private bits, passed B’s target-health cue through ordinary feature 14, and supplied the B stage bit at 89. The Java environment mapped APPROACH to bit 1 and RETREAT to bit 0. Correct branch arrival earned a direct 1.0 reward, with movement, accepted contribution, and publication bonuses adding up to 1.6. Wrong approach/retreat still earned the movement and contribution/publish components. The stored run records contain extensive samples of both cues and both sampled branch actions.

Training uses one shared seven-action softmax head and a shared tanh trunk over all six stages. The PPO updater computes one globally normalized advantage stream and one combined policy/value gradient per update. The same output weights receive gradients from all stages. There is no per-stage loss or gradient attribution telemetry. Therefore, a stage interference or gradient conflict is plausible, but no specific PPO gradient defect is demonstrated by the source or existing traces.

The two-action sender diagnostic below shows that B’s cue and the frozen representation are sufficient to learn the cue/action map. It narrows the failure to shared output learning/optimization or training distribution, without establishing which PPO mechanism caused it.

## 4. Minimal B sender diagnostic

The diagnostic used 32 training and 32 held-out episode seeds, with 8 examples of each joint private-bit pair in each split. It generated actual B_PRIVATE_SEND observations through the Java bridge; B’s branch was not forced. The normalizer, W1/b1 tanh feature extractor, and source checkpoint were frozen. A separate two-action output head was trained for 2,500 full-batch steps using the visible cue value as the label; evaluator bits were not model inputs.

| Measurement | Result |
|---|---:|
| Training accuracy | 32/32 |
| Held-out accuracy | 32/32 |
| Cue 0.20 held-out | 16/16 RETREAT |
| Cue 0.90 held-out | 16/16 APPROACH |
| Frozen original policy action distribution | 32 RETREAT, 0 APPROACH |
| Frozen policy paired cue sensitivity | 0/32 |
| Diagnostic head paired cue sensitivity | 32/32 |

This is a representation and output-learnability result, not a PPO correction or production sender. See `scripts/train_sender_head_diagnostic.py`, `probes/sender_head_training_heldout.json`, and `checkpoints/phase10b_sender_head_diagnostic.model.json` (SHA-256 `f71149af1f9566f5674bc11d00b81e2b84cf8261424ca83543188b7cf2029325`).

## 5. Receiver output comparison and narrow integration

The earlier two-action receiver head is a linear softmax over the frozen 64-unit tanh output. Its held-out accuracy was 64/64, with 32/32 west and 32/32 east, and 32/32 paired actions changing. The original seven-action model selected RETREAT on all 64 held-out published observations.

The original output rows were poorly aligned with the separately learned receiver boundary: cosine similarity was about 0.041 for the RETREAT row and 0.101 for the APPROACH row. This is consistent with an output-layer learning failure. The smallest architecture-preserving integration was to train the existing seven-action W2/b2 output layer with a seven-way softmax loss while freezing the normalizer, trunk, and value head. On the existing balanced receiver split it reached 64/64 held-out accuracy and 32/32 paired branch action changes. The resulting candidate is at `checkpoints/phase10b_receiver_output_layer_candidate.model.json` (SHA-256 `9dd7bfd73b06fd1cab043ca6b3ff445adf4ff423bf44a30520e05cfef64fb465`).

## 6. First integrated test and demonstrated remaining gap

The integrated candidate trained its existing W2/b2 layer on the 32-seed B sender set plus 32-seed A receiver set. Every parameter other than W2/b2 remained unchanged. On 32 new episodes with exactly 8 per joint cue pair, no sender or receiver action was forced. A and B sender accuracy, both transfer directions, and complete episode success were all 32/32. Both contributions were accepted and published with the expected source UUID, actual origin, exact receiver-visible contribution ID, and epoch barrier.

The paired integrated counterfactual probe changed the corresponding receiver action in 32/32 A→B and 32/32 B→A trials. Ordinary receiver features 0–17 were bit-for-bit equal in all 64 pairs per direction.

The first 128-seed causal matrix passed FULL (128/128 both directions and complete episodes), but A→B SUBSTRATE_ONLY was only 64/128. B→A SUBSTRATE_ONLY remained 128/128. Inspection showed that the substrate-only observation did contain sender-dependent published UTD activation; in a paired sample the raw field difference was about 0.0033. FULL also supplied a much larger ledger target feature. Under the first head, substrate-only probabilities moved but did not reliably cross the action boundary. This supports missing receiver training coverage for the substrate-only distribution, not missing event processing or a missing cue.

## 7. Targeted correction and independent head runs

The correction changed only the existing seven-action W2/b2 output layer. For each run, balanced receiver observations were collected through Java in both FULL and SUBSTRATE_ONLY conditions, for both A→B and B→A. Each sender branch was forced only while generating supervised receiver examples; actual events still went through the Java contribution, processing, publication, and observation path. Receiver decisions were never forced. Separate held-out seed groups were used. The normalizer, feature extractor, value head, observation schema, substrate equations, and runtime pathway stayed fixed.

Three fits used disjoint training/held-out episode groups and different output-head random seeds. Each fit used 288 training and 288 held-out examples (32 B sender, 128 FULL receiver, 128 SUBSTRATE_ONLY receiver per split), with balanced RETREAT/APPROACH labels. Each trained for 2,500 optimizer steps.

| Head fit | FULL A→B | SUBSTRATE_ONLY A→B | FULL B→A | SUBSTRATE_ONLY B→A | Sender held-out |
|---|---:|---:|---:|---:|---:|
| Head seed 20270101 (group 61999xxx) | 64/64 | 64/64 | 64/64 | 64/64 | 32/32 |
| Head seed 20270102 (group 62999xxx) | 64/64 | 64/64 | 64/64 | 64/64 | 32/32 |
| Head seed 20270103 (group 63999xxx) | 64/64 | 64/64 | 64/64 | 64/64 | 32/32 |

These are three independent supervised output-head fits on one shared frozen Phase 10 trunk. They are not three independent PPO policies or three independently trained feature extractors. This distinction matters for claims of robustness.

## 8. Balanced 128-episode causal gate results

Each candidate was evaluated on 128 balanced joint private-bit combinations (32 per pair) with the same evaluation seed set. Each row below is one full six-stage Java headless run per seed. The full matrix and paired interventions were run separately per candidate.

| Condition | Fit 1 A→B / B→A / complete | Fit 2 A→B / B→A / complete | Fit 3 A→B / B→A / complete |
|---|---:|---:|---:|
| FULL | 100 / 100 / 100% | 100 / 100 / 100% | 100 / 100 / 100% |
| ORDINARY_ONLY | 50 / 50 / 25% | 50 / 50 / 25% | 50 / 50 / 25% |
| SUBSTRATE_ONLY | 100 / 100 / 100% | 100 / 100 / 100% | 100 / 100 / 100% |
| LEDGER_ONLY | 100 / 100 / 100% | 100 / 100 / 100% | 100 / 100 / 100% |
| SUBSTRATE_DISABLED | 0 / 0 / 0% | 0 / 0 / 0% | 0 / 0 / 0% |
| SPATIALLY_SCRAMBLED | 50.8 / 27.3 / 12.5% | 50.8 / 27.3 / 12.5% | 50.8 / 27.3 / 12.5% |
| SPATIAL_REVERSAL | 0 / 0 / 0% | 0 / 0 / 0% | 0 / 0 / 0% |
| FROZEN_SUBSTRATE | 0 / 0 / 0% | 0 / 0 / 0% | 0 / 0 / 0% |
| EXPIRY_DECAY | 0 / 0 / 0% | 0 / 0 / 0% | 0 / 0 / 0% |
| PROPAGATION_ON | 100 / 75 / 75% | 100 / 75 / 75% | 100 / 75 / 75% |

For FULL and SUBSTRATE_ONLY, the corrected candidate met the 85% direction and complete-episode gates. ORDINARY_ONLY and SUBSTRATE_DISABLED stayed under 60%; SPATIALLY_SCRAMBLED was under 60% in each direction. Spatial reversal drove both directions to 0%.

Paired counterfactuals used 64 seeds per condition, held receiver ordinary features identical, changed only the sender branch, and did not force receiver actions. For all three candidates, FULL and SUBSTRATE_ONLY changed the receiver action in 64/64 pairs for each direction. SUBSTRATE_DISABLED changed 0/64; scrambled changed 47/64 A→B and 36/64 B→A, with lower aggregate accuracy. The raw results retain probabilities and all paired observations.

## 9. Interpretation and limitations

The strongest established mechanism is that the frozen representation contains usable private-cue and spatial substrate information, while the original shared output layer failed to use it at B_PRIVATE_SEND and A_RECEIVE_B. A supervised output-only correction learned both tasks, and the unforced integrated candidate achieved reciprocal headless completion. The first gate failure was resolved by training on receiver observations from the substrate-only distribution.

This does not prove that the original failure was caused specifically by PPO gradient conflict. The diagnostic does not log original per-stage gradients. It does show that the cause was not an absent feature-14 cue, a broken contribution sink/publication path, or an unlearnable reverse receiver signal. Normalizer saturation remains a checkpoint-specific numerical concern; no normalizer change was made.

The correction uses supervised output-layer fitting on stage-specific examples, rather than a new PPO policy optimization run. Training labels and forced sender branches are evaluator-generated supervision. The runtime model gets only its normal observation and selects actions from the ordinary seven-way softmax. No private bit, sender action, or forced-branch flag is passed at runtime, and no direct agent messaging was introduced.

## 10. Resource expenditure

- B sender diagnostic: 64 Java headless episodes, 2,500 two-action head steps.
- Receiver diagnostic and existing output-layer probes: reused earlier Phase 10B published observations; 2,500 steps for each head fit.
- Three substrate-only recovery data sets: 512 Java headless episodes per fit, 1,536 total; each output layer trained 2,500 steps.
- Integrated unforced pilot: 32 episodes.
- Integrated paired counterfactual probe: 128 episodes.
- Full causal matrices: 2,304 episodes per fit (1,280 primary condition episodes plus 1,024 counterfactual arms), 6,912 total.
- The narrow Phase 10B diagnostic scripts and Java bridge runs completed in seconds per stage; no large PPO campaign was launched.
- No Minecraft world, live skeleton navigation, or server/client JAR run was attempted.

## 11. Decision

The B sender and A receiver output failures have an economical, evidence-backed correction in the headless Java substrate environment. Three output-head fits passed the complete single-candidate causal matrix, and the 128-episode integrated FULL and SUBSTRATE_ONLY gates pass for each.

This is sufficient to justify the next engineering stage: evaluate the recovered head within a production-ready learned-only six-stage coordinator, and then run broader layout, latency, and independent-policy checks. It is not yet sufficient to claim three independently trained PPO policies or to begin live Minecraft. The production six-stage live coordinator and physical execution harness remain incomplete, and all headless movements are discrete simulator transitions. Keep the original Phase 10 negative result intact.

## Artifact index

- Source diagnosis: `reports/PHASE10B_SENDER_SOURCE_DIAGNOSIS.md`
- Existing checkpoint probe: `probes/existing_checkpoint_numeric_probe.json`
- Sender head: `checkpoints/phase10b_sender_head_diagnostic.model.json`; result `probes/sender_head_training_heldout.json`
- Receiver 2-action head: `checkpoints/phase10b_receiver_head_diagnostic.model.json`; result `probes/receiver_head_training_heldout.json`
- First seven-action receiver candidate: `checkpoints/phase10b_receiver_output_layer_candidate.model.json`; result `probes/receiver_output_layer_candidate_heldout.json`
- Initial integrated candidate: `checkpoints/phase10b_integrated_output_candidate.model.json`; results `probes/integrated_output_head_unforced_32.json` and `probes/integrated_head_counterfactuals_32.json`
- Recovery candidate fit 1: `checkpoints/phase10b_substrate_only_recovered_candidate_seed1.model.json`; data `probes/substrate_only_receiver_samples_seed1.json`; fit result `probes/substrate_only_receiver_recovery_seed1.json`; gate run `eval/causal_gates/phase10b_integrated_causal_gates_20270101T204834Z_summary.json`
- Recovery fit 2: checkpoint suffix `_seed2`; fit result `probes/substrate_only_receiver_recovery_seed2.json`; gate run `eval/causal_gates/phase10b_integrated_causal_gates_20270101T204506Z_summary.json`
- Recovery fit 3: checkpoint suffix `_seed3`; fit result `probes/substrate_only_receiver_recovery_seed3.json`; gate run `eval/causal_gates/phase10b_integrated_causal_gates_20270101T204529Z_summary.json`
- Raw episodes, manifests, gate summaries, and hashes are stored under `eval/causal_gates/`.
