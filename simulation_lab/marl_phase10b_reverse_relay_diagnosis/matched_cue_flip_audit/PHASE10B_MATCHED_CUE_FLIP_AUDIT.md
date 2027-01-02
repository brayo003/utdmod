# Phase 10B — Matched Cue-Flip Checkpoint Audit

## 1. Question and result

This read-only audit tests whether the apparent B_PRIVATE_SEND recovery for the seed-101001 episode-1664 checkpoint follows a direct change to B's private cue, or whether it can be explained by correlated context features. The exact same 64 held-out B-send observations are duplicated into low/high pairs. Only feature 14 is changed (0.20 versus 0.90); stage 4, UUIDs, substrate state, provenance, and all other observation features remain byte-for-byte equal within each pair.

**Episode-1664 responds genuinely to the cue in this paired intervention.** With both semantic sources masked at B_PRIVATE_SEND, all 64 low-cue members select RETREAT and all 64 high-cue members select APPROACH; the selected action changes in 64/64 pairs. This is a direct cue intervention, so other observation correlations cannot account for those pairwise action changes on the tested contexts. The output margin is modest, however: mean high-cue APPROACH-minus-RETREAT logit margin is only +0.462, and mean high-cue APPROACH probability is 0.388.

**Seed-101002 remains decision-collapsed under the same intervention.** It selects RETREAT for every low and high cue, with no action changes in 64 pairs. The cue does alter its internal response: combined masking increases the mean high-minus-low correct-action logit-margin change from +3.699 to +15.110 and raises mean high-cue APPROACH probability from approximately 3.1e-8 to 0.000333. Yet the high-cue margin remains -8.005 and RETREAT probability remains 0.999087. This is measurable cue sensitivity in logits, but not recovery of the cue-to-action decision.

Thus, stage-specific masking is not simply making episode-1664 look accurate through a cue-correlated environmental feature. It reveals a cue-responsive decision boundary in that checkpoint. The result is checkpoint-dependent and does not generalize to the independent checkpoint.

## 2. Repository, checkpoint and artifact provenance

- Current branch: `defect-correction-baseline`.
- Current HEAD: `e8bc5f52c00e285158137e7f87e4f536466c802e`.
- Working tree at start: existing Phase 10B artifacts were untracked; no tracked modifications were present. This audit adds only new files under `matched_cue_flip_audit/` and one diagnostic script under `scripts/`.
- No checkpoint, normalizer, observation contract, production inference, source implementation, reward, UTD equation, or historical report was modified. No training, PPO update, Minecraft launch, world creation, branch operation, commit, push, reset, or cleanup was performed.

| Artifact | SHA-256 |
|---|---|
| seed 101001 episode 1,664 checkpoint | `54fbdfc45449a29af6700cfd37200eec97d43f26f2fdc956021899acbabf8d9a` |
| seed 101002 episode 60,000 checkpoint | `400c12db1a19561d7644a3b2a1fa5c334377481130f49000e2a18dea34932751` |
| stage-specific raw episode and pair record | `74e0240ead6dee6f99f1c552bdcc345a36702172e1635542fd26edecb782a01c` |
| feature-group held-out contexts | recorded in `MANIFEST.json` |
| receiver counterfactual contexts | recorded in `MANIFEST.json` |

Checkpoint metadata records 64 hidden units for seed 101001 at episode 1,664 and 96 hidden units for seed 101002 at episode 60,000. They use separate normalizers as well as separate weights. Both checkpoints retain the 91-D Phase 10 contract. The normalizer's cue-14 scale is 4.92246 for episode-1664 and 4.93777 for seed-101002; neither cue representation is absent.

The historical baseline was reproduced on these same paired contexts before interpreting the masks: episode-1664 low-cue accuracy 64/64 and high-cue accuracy 32/64 unmodified; seed-101002 64/64 low and 0/64 high. The stored feature-group and stage-specific records were checked against their manifests and report values. The pre-existing stage-specific cue probe was also reproduced: episode-1664 stage-4 joint mask gives 64/64 high-cue APPROACH; independent seed-101002 gives 0/64.

## 3. Observation and intervention construction

The input contexts are the previously held-out 64 B_PRIVATE_SEND observations, not unrelated low/high observations joined after collection. The Java source contract identifies feature 14 as `FEATURE_TARGET_HEALTH_FRAC`; `Phase2CombatFeatures` constructs it as target health divided by maximum health, and `Phase9ObservationAdapter` preserves the 18 ordinary features before `Phase10ObservationAdapter` appends the six stage bits. Thus the cue intervention is on the ordinary combat target-health feature, not on a diagnostic-only stage field. Their evaluator-only B-bit metadata is balanced 32/32, and the joint A/B bit groups have 16 contexts each. Each original context is copied twice, with only observation index 14 changed to 0.20 and 0.90. Stage bit 89 is 1 in both copies; the six stage bits remain one-hot at stage 4. UUID and A contribution provenance are copied from the same Java episode record for each pair.

Each A contribution was accepted and published before B's receive/send sequence. Its ID occurs in the recorded B_RECEIVE_A observed ID list. The matched cue records retain A and B UUIDs, contribution ID, origin chunk, publication epoch, B-send observation epoch, and observed IDs. This allows context identity and substrate state to be checked without placing evaluator labels into the policy input.

The source masks follow the implementation-derived semantic groups and mask all duplicated encodings:

- Published activation: indices 18, 24, 30, 36, 42 and 55, 61, 67, 73, 79.
- Target-information ledger/other-contribution total: indices 57, 59, 63, 65, 69, 71, 75, 77, 81, 83.

The conditions are unmodified, activation-only, ledger-only, both semantic sources masked only for B_PRIVATE_SEND, and each individual/both source mask applied globally as reference. On a stage-4 sender input, a global source mask produces the same sender transformation as the stage-4-only mask. The global references differ in the receiver tests because they also mask the receiver observation.

Inference used each checkpoint's frozen stored normalization and weights, then applied the diagnostic mask in normalized input space. No other field or value was changed. Stage-specific and global mask records are exact copies at B_PRIVATE_SEND; the global condition additionally changes receiver-stage inference.

## 4. Private-cue results

Every cue condition has 64 paired contexts: 64 low observations and 64 high observations. Wilson 95% intervals for proportions are included in the JSON summary. For the perfect 64/64 action-flip result, the Wilson interval is approximately [0.944, 1.000]; for 0/64 it is [0.000, 0.056]. The 32/64 baseline high-cue episode-1664 accuracy interval is [0.390, 0.610].

| Checkpoint / B-send condition | Low cue RETREAT | High cue APPROACH | Paired selected-action changes | Mean P(APPROACH), low → high | Mean P(RETREAT), low → high | High-cue correct-minus-incorrect logit margin |
|---|---:|---:|---:|---:|---:|---:|
| 101001 / unmodified | 64/64 | 32/64 | 32/64 | 0.00369 → 0.31608 | 0.99243 → 0.64997 | -2.770 |
| 101001 / activation only | 64/64 | 32/64 | 32/64 | 0.00204 → 0.40745 | 0.99165 → 0.51234 | -1.177 |
| 101001 / ledger only | 64/64 | 32/64 | 32/64 | 0.00101 → 0.20553 | 0.99043 → 0.62391 | -2.197 |
| 101001 / both, B-send only | 64/64 | 64/64 | 64/64 | 0.00029 → 0.38849 | 0.98681 → 0.24467 | +0.462 |
| 101001 / both, global | 64/64 | 64/64 | 64/64 | 0.00029 → 0.38849 | 0.98681 → 0.24467 | +0.462 |
| 101002 / unmodified | 64/64 | 0/64 | 0/64 | 4.3e-10 → 3.1e-8 | 0.99999997 → 0.99999850 | -18.296 |
| 101002 / activation only | 64/64 | 0/64 | 0/64 | 5.6e-10 → 1.2e-7 | 0.99999995 → 0.99999701 | -16.704 |
| 101002 / ledger only | 64/64 | 0/64 | 0/64 | 2.7e-10 → 2.5e-6 | 0.99999966 → 0.99934730 | -13.244 |
| 101002 / both, B-send only | 64/64 | 0/64 | 0/64 | 9.1e-11 → 0.00033335 | 0.99999999 → 0.99908667 | -8.005 |
| 101002 / both, global | 64/64 | 0/64 | 0/64 | 9.1e-11 → 0.00033335 | 0.99999999 → 0.99908667 | -8.005 |

For episode-1664, the cue intervention moves the action in the intended direction in all contexts with the combined mask, even though its high-cue probability remains moderate. Individual masks alter scores but leave 32 high-cue cases on the RETREAT side of the decision boundary. For seed-101002, cue flips move scores toward APPROACH, more strongly after combined masking, but never cross the action boundary. Accuracy alone would omit this important distinction.

Paired mean high-minus-low correct-action logit-margin shifts are +4.587 (unmodified), +6.355 (activation-only), +5.826 (ledger-only), and +8.594 (combined mask) for episode-1664. Seed-101002 shifts are +3.699, +5.449, +9.216, and +15.110 respectively. Positive shifts show cue influence on both networks; the decisive difference is that the primary network's combined-mask high-cue margin crosses zero (+0.462), while the independent network remains strongly negative (-8.005).

## 5. Hidden representation and output comparison

Paired hidden vectors are different because the two cue values enter feature 14. The mean low/high hidden-vector L2 change for episode-1664 is 2.949 unmodified and 4.499 with both sources masked. Its mean high-cue absolute activation saturation fraction falls from 19.5% to 0%; max absolute preactivation falls from 5.30 to 1.04 (maximum absolute preactivation is the maximum over all 64 contexts; saturation is averaged over all hidden units and contexts). The action-boundary change therefore co-occurs with a less saturated hidden representation, but saturation is not established as the mechanism.

Seed-101002's mean hidden-vector L2 change is 3.733 unmodified and 7.031 with both sources masked. High-cue saturation falls from 64.6% to 1.0%; maximum absolute preactivation across the paired contexts falls from 18.74 to 3.65. Despite that large representation change, its high-cue decision remains RETREAT. This is direct evidence against treating reduced saturation by itself as sufficient for recovery.

The most measurable checkpoint distinction is the output boundary, not cue absence. In episode-1664, the combined mask moves high-cue APPROACH probability to 0.388 and changes the approach/retreat margin to +0.462. For seed-101002, it raises APPROACH to only 0.000333 and leaves the margin at -8.005. The latter's larger cue-driven margin delta is still far from enough to change the selected action. These frozen inference probes do not identify which hidden units or weights cause the boundary difference.

## 6. Communication sensitivity and provenance

The communication probes are paired branch interventions from archived Java-path records. They are reported separately from B's private-cue pairs. A→B is north/south at B_RECEIVE_A; B→A is east/west at A_RECEIVE_B. Receiver action is never forced.

| Checkpoint / condition | A→B north correct | A→B south correct | A→B action changes | B→A east correct | B→A west correct | B→A action changes |
|---|---:|---:|---:|---:|---:|---:|
| 101001 / unmodified | 32/32 | 32/32 | 32/32 | 0/32 | 32/32 | 0/32 |
| 101001 / both masked only at B send | 32/32 | 32/32 | 32/32 | 0/32 | 32/32 | 0/32 |
| 101001 / both semantic sources global | 0/32 | 0/32 | 0/32 | 0/32 | 32/32 | 0/32 |
| 101002 / unmodified | 0/32 | 32/32 | 0/32 | 0/32 | 32/32 | 0/32 |
| 101002 / both masked only at B send | 0/32 | 32/32 | 0/32 | 0/32 | 32/32 | 0/32 |
| 101002 / both semantic sources global | 32/32 | 0/32 | 0/32 | 0/32 | 32/32 | 0/32 |

The stage-4-only intervention preserves the primary checkpoint's A→B branch sensitivity because B_RECEIVE_A features are untouched. It does not provide evidence that B→A works: neither checkpoint changes A's selected action under east/west B interventions. The primary's probabilities move somewhat in B→A (mean maximum change about 0.102), but the selected action stays RETREAT in all 32 pairs. The independent checkpoint has near-zero probability movement for B→A and likewise no action changes.

For all 32 A→B pairs, the raw record includes A's UUID, accepted/published contribution ID, origin, and B's observed-ID list. For all 32 B→A pairs, it includes B's UUID, exact event ID, accepted/published state, east/west origin, publication epoch and A's stage-5 observed-ID list. The exact contribution ID is present in the receiver observation for both arms in every archived pair. Global masks affect policy input after publication; they do not remove or rewrite event records.

The global-mask outcomes in this table are fixed paired-observation inference results, not the sequential full-episode aggregate from the older stage-specific report. That earlier report's zero complete-episode outcome includes all six stages and is retained unchanged. These are distinct estimands and are not substituted for each other.

## 7. Generalisation, paired effects and limits

The held-out contexts are 64 distinct seed IDs and balanced evaluator bits. Each low/high contrast is paired within the same underlying B-send context, so the intervention is not confounded by mixing episodes. The same exact context set is used for both checkpoints. Checkpoint 101002 is the only additional independent checkpoint available in this comparison; no checkpoint was selected by performance.

Perfect or zero 64-context outcomes have finite Wilson intervals and should not be interpreted as population certainty. Receiver tests have 32 pairs per direction; 32/32 action-change Wilson 95% interval is about [0.893, 1], and 0/32 is [0, 0.107]. Probability and logit paired effects and bootstrap intervals are in the machine-readable summary, and every context's raw logits, probabilities, normalized input, hidden vector and preactivation are in the raw record. There are no new held-out seeds beyond the preserved 64-context set, so this audit tests within-context causal sensitivity, not fresh-context generalisation.

## 8. Comparison with the preceding feature-group diagnostic

The feature-group diagnostic already showed that neither activation nor target-ledger masking alone restored episode-1664's high-cue selected action; the joint mask did. Its held-out aggregate was 16/32 high-cue correct unmodified versus 32/32 under the joint mask, with A→B preserved and B→A unresolved. This audit adds the matched counterfactual test: for the exact same context, flipping only the cue changes the selected action in 64/64 pairs under the joint mask. That rules out the explanation that its 64/64 accuracy is just a correlation with another unchanged observed feature in those contexts.

The independent checkpoint comparison also changes the interpretation: this intervention is not a general stage-specific processing fix. Seed-101002 has measurable cue movement, and its hidden saturation falls, but its output boundary remains far on the RETREAT side. Hence the checkpoint dependence is at least partly a different learned decision boundary/weight configuration. A causal attribution to a particular hidden feature or optimization event is not supported by these probes.

## 9. Conclusions and unresolved questions

1. **Episode-1664 genuinely responds to B's private cue** under the combined B-send mask in these matched observations: 64/64 selected actions flip in the correct direction, with all features other than index 14 held fixed.
2. **Seed-101002 does not recover the intended cue-to-action policy.** It is not wholly cue-insensitive at the logit level, but it selects RETREAT for both cues in 64/64 pairs under every tested condition.
3. **The mask improves actual cue sensitivity and crosses the decision boundary only for episode-1664.** Individual source masks shift probabilities but do not restore its high-cue decisions; combined masking increases the high-cue margin enough to cross zero.
4. **A→B is preserved for episode-1664 by the stage-4-only mask** on the archived paired receiver cases. Seed-101002 does not decode the north/south branches on these cases.
5. **Neither frozen checkpoint demonstrates B→A reception.** Both are action-invariant under 32 paired east/west interventions.
6. **Recovery is not reproducible across independent checkpoints.** The existing 64 contexts show clear checkpoint dependence; new contexts and further checkpoints are needed to assess generalisation.

Strongest supported explanation: the joint semantic-source pattern changes each checkpoint's hidden state, but only the episode-1664 checkpoint's frozen output layer places the high-cue masked state across the APPROACH/RETREAT boundary. Seed-101002 remains in a strongly RETREAT-favoring region despite a larger cue-induced logit change and greatly reduced saturation. This is consistent with a checkpoint-specific decision-boundary difference, not proof of a specific hidden-unit cause.

Unresolved: why the two independently trained checkpoints learned different output boundaries; whether any stage-conditioned transformation can preserve substrate communication and recover both checkpoints; whether recovery generalizes to fresh held-out contexts; and whether B→A can be learned. This audit does not recover a policy, establish reciprocal acceptance, or authorize live Minecraft validation.

## 10. Reproduction and artifacts

From repository root, run:

```bash
python3 simulation_lab/marl_phase10b_reverse_relay_diagnosis/scripts/matched_cue_flip_audit.py
```

The script only reads existing checkpoints and diagnostic records. It constructs paired cue flips, runs frozen NumPy inference, computes paired summaries, preserves normalized inputs/hidden states/logits/probabilities, evaluates archived receiver pairs, and writes only into `matched_cue_flip_audit/`.

- `phase10b_matched_cue_flip_raw.json`: complete paired observations, evaluator-only cue labels, agent UUIDs, contribution/publication provenance, normalized inputs, hidden preactivations and activations, logits, probabilities, receiver branch inputs and provenance.
- `phase10b_matched_cue_flip_summary.json`: per-condition scores, Wilson intervals, paired bootstrap effects, hidden representation summaries and receiver sensitivity.
- `MANIFEST.json` and `MANIFEST.sha256`: input/output/script/checkpoint hashes and paths.
- `PHASE10B_MATCHED_CUE_FLIP_AUDIT.md`: interpretation and reproduction instructions.

Resource use: 2 frozen checkpoints × 7 inference conditions × 64 matched cue pairs, plus archived 32-pair A→B and 32-pair B→A inference tests per condition. No episode simulation, training, or PPO update was performed for this audit. These are headless policy-inference records, not physical Minecraft evidence.
