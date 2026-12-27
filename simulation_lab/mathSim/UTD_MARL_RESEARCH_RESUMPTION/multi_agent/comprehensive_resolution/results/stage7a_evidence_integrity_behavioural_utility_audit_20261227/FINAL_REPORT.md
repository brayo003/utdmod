# Stage 7A — Evidence Integrity and Behavioral Utility Correction Audit (2026-12-27)

## 1. Audit Purpose

This audit conducts a rigorous, evidence-based examination of the completed Stage 7 experiment:

`results/stage7_independent_receiver_information_utility_20261227/`

The purpose is to determine exactly what Stage 7 established, whether its held-out evaluation is valid, whether the receiver demonstrated genuine behavioral utility or merely information classification, and whether its final verdicts are scientifically justified.

This is a corrective audit of existing work.

Do not immediately launch another research stage.

Do not automatically accept the existing Stage 7 verdicts.

Do not automatically reject the experiment either.

Inspect the actual source code, execution records, raw episode data, model checkpoints, manifests, and statistical analysis.

The final report must distinguish:

1. Verified information extraction.
2. Verified held-out generalization.
3. Verified causal dependence on substrate information.
4. Actual behavioral utility.
5. Unsupported claims and unresolved limitations.

## 2. Historical evidence preservation

Stage 6:

`results/stage6_substrate_information_content_20261227/`

Stage 7:

`results/stage7_independent_receiver_information_utility_20261227/`

Both directories must remain unchanged.

Do not:

- Modify or regenerate historical outputs.
- Change substrate equations.
- Change substrate coefficients.
- Modify Stage 5 receiver artifacts.
- Modify Stage 6 source files.
- Change the existing Git branch or HEAD.
- Commit changes.
- Reset or clean the working tree.
- Delete unrelated files.
- Overwrite existing integrity manifests.

Record the initial Git branch, HEAD, tracked modifications, and untracked files.

All new audit outputs must go into a new isolated directory:

`results/stage7a_evidence_integrity_behavioural_utility_audit_20261227/`

## 3. Investigation A — Train/test seed overlap

The existing Stage 7 experiment manifest appears to contain inconsistencies.

The explicit `train_seeds` and `test_seeds` arrays overlap.

Examples of reported overlapping seeds include:

- 61013
- 61018
- 61024
- 61025
- 61032
- 61033
- 61037
- 61038
- 61042
- 61043

The manifest also contains a separate `seed_configs` field whose split appears inconsistent with the explicit seed arrays.

This is a potential evaluation-integrity problem.

Investigate the actual execution rather than relying exclusively on the manifest.

### Required checks

1. Inspect the dataset-generation script.
2. Inspect the actual training script.
3. Inspect the actual evaluation script.
4. Inspect checkpoint metadata.
5. Inspect the raw episode JSON and NPZ records.
6. Reconstruct the actual training and evaluation episode membership.
7. Identify which seeds generated training examples.
8. Identify which seeds generated validation examples.
9. Identify which seeds generated held-out test examples.
10. Determine whether any episode, interaction history, substrate trace, or derived observation appears across multiple partitions.
10. Determine whether model selection or hyperparameter tuning used nominal test data.
11. Determine whether the listed seed arrays were merely inaccurate metadata or reflect actual execution.

Produce an explicit membership table.

For each partition, report:

- Seed.
- Interaction configuration.
- Episode identifier.
- Interaction history identifier.
- Substrate trace identifier.
- Number of records.
- Whether it appears in another partition.

### Leakage classification

Use one of:

- `NO_LEAKAGE_VERIFIED`
- `METADATA_ONLY_OVERLAP`
- `EPISODE_LEAKAGE`
- `SEED_LEAKAGE`
- `INTERACTION_HISTORY_LEAKAGE`
- `SUBSTRATE_TRACE_LEAKAGE`
- `MODEL_SELECTION_TEST_CONTAMINATION`
- `LEAKAGE_INCONCLUSIVE`

Multiple classifications may apply.

Do not call overlapping seed names harmless without establishing that the actual training and evaluation data were independent.

## 4. Investigation B — Recompute Stage 7 metrics

Independently recompute all reported metrics from raw episode-level records.

Verify:

- Arm A balanced accuracy.
- Arm B balanced accuracy.
- B−A difference.
- Per-seed performance.
- Permutation p-value.
- Frozen-policy substrate-ablation performance.
- Correspondence-shuffling performance.
- Generalization performance across held-out configurations.

Compare independently recomputed results with the existing report.

For each metric, record:

- Reported value.
- Independently recomputed value.
- Difference.
- Source records used.
- Verification status.

Do not copy existing aggregates into the audit as if they were independently verified.

If raw records are insufficient to reconstruct a metric, mark it unverified.

## 5. Investigation C — Determine what the receiver actually learned

Inspect the receiver architecture and training process.

Determine whether the receiver is:

1. A classifier that predicts whether P or S occurred.
2. A decision policy that selects between actions.
3. A model that predicts an experimental label and then converts that prediction into a nominal action.
4. A genuine decision-making system whose action changes an independently measured environmental outcome.

Inspect:

- Model architecture.
- Observation input.
- Output layer.
- Loss function.
- Training labels.
- Reward function, if any.
- Action-selection mechanism.
- Environment transition mechanism.
- Evaluation loop.
- Reported performance metrics.

Determine whether the receiver's output directly affects an environment or merely predicts the experimental condition.

### Critical distinction

Predicting the correct interaction label is evidence of information extraction.

Selecting an action based on that information is evidence of information-guided decision-making.

Demonstrating that the selected action improves an independently measured outcome is evidence of behavioral utility.

These are three separate evidential levels.

Do not collapse them.

## 6. Investigation D — Reassess the decision-task validity

Inspect the original Stage 7 task specification and its implementation.

Answer:

1. What exactly is the receiver asked to predict or decide?
2. What are its available actions?
3. What happens when it selects each action?
4. Does the selected action change the environment?
5. Is there an independently measurable success criterion?
6. Can the receiver obtain a perfect score by predicting P/S without performing a meaningful action?
7. Does the evaluation measure decision quality or classification accuracy?
8. Does the task establish any consequence beyond correctly identifying the experimental condition?

Determine whether the task satisfies the original Stage 7 requirement for an independently measurable behavioral consequence.

If it does not, explain precisely which requirement was not met.

## 7. Investigation E — Causal substrate dependence

Inspect the frozen-policy interventions.

Determine whether:

- The same frozen model was used for original, ablated, and shuffled evaluations.
- Ordinary observations remained identical during intervention.
- Only the substrate channel was changed.
- The intervention preserved valid observation shapes and distributions.
- Ablation was applied at the actual receiver input rather than only during post-processing.
- Shuffling disrupted the interaction-to-information correspondence without inadvertently exposing another cue.
- All comparisons used matched episodes.

Recompute the intervention effects from raw records.

Distinguish:

- Model reliance on substrate features.
- Genuine dependence on interaction-specific substrate information.
- Improved decision performance caused by substrate information.

A model can rely on a feature without demonstrating behavioural utility.

## 8. Investigation F — Verdict correction

Reassess every existing Stage 7 verdict.

### Task validity

- `DECISION_TASK_VALIDATED`
- `DECISION_TASK_INVALID`
- `TASK_VALIDATION_INCONCLUSIVE`

### Information extraction

- `SUBSTRATE_INFORMATION_EXTRACTION_ESTABLISHED`
- `SUBSTRATE_INFORMATION_EXTRACTION_NOT_ESTABLISHED`
- `INFORMATION_EXTRACTION_INCONCLUSIVE`

### Held-out generalization

- `INFORMATION_EXTRACTION_GENERALIZES`
- `INFORMATION_EXTRACTION_GENERALIZATION_NOT_ESTABLISHED`
- `GENERALIZATION_INCONCLUSIVE`

### Causal information use

- `CAUSAL_SUBSTRATE_INFORMATION_USE_ESTABLISHED`
- `CAUSAL_SUBSTRATE_INFORMATION_USE_NOT_ESTABLISHED`
- `CAUSAL_INFORMATION_USE_INCONCLUSIVE`

### Behavioral utility

- `BEHAVIOURAL_UTILITY_ESTABLISHED`
- `BEHAVIOURAL_UTILITY_NOT_ESTABLISHED`
- `BEHAVIOURAL_UTILITY_INCONCLUSIVE`

Do not preserve an existing positive verdict merely because the original report declared it.

Do not downgrade a valid information-extraction result just because the behavioral-utility claim is too broad.

The audit must preserve valid scientific achievements while correcting unsupported conclusions.

## 8. Investigation G — Conditional corrective evaluation

Only if the original held-out evaluation is contaminated or cannot be verified, determine whether the existing frozen checkpoints can be evaluated on a genuinely independent dataset.

If suitable independent data already exist:

- Use them without retraining.
- Verify complete separation from training and model selection.
- Recompute the evaluation.

If genuinely independent data do not exist:

- Design a new held-out evaluation dataset.
- Use unseen seeds and interaction configurations.
- Freeze existing model checkpoints before evaluation.
- Do not tune on the new evaluation data.
- Preserve all original Stage 7 results.
- Store new outputs in the Stage 7A directory.

Do not silently replace the original evaluation.

If the receiver only performs classification, do not pretend that another classification test establishes behavioural utility.

Report it as a separate future experiment if necessary.

## 9. Required deliverables

Create:

`results/stage7a_evidence_integrity_behavioural_utility_audit_20261227/`

Include:

1. `README.md`
2. `initial_repository_state.json`
3. `source_inventory.json`
4. `train_test_membership.json`
5. `leakage_analysis.json`
6. `metric_recomputation.json`
7. `receiver_architecture_audit.json`
8. `decision_task_validity.json`
9. `causal_intervention_audit.json`
10. `generalization_audit.json`
11. `verdict_reassessment.json`
11. `corrective_evaluation_manifest.json`
12. `corrective_evaluation_results.json`, if applicable
13. `raw_results/`
14. `scripts/`
15. `tests/`
15. `integrity_manifest.json`
16. `FINAL_REPORT.md`

Every conclusion must be traceable to source files or raw records.

All recomputed aggregates must be reproducible.

## 10. Verification requirements

Before completion:

- Run all audit tests.
- Verify partition membership.
- Verify no hidden training/test leakage.
- Independently recompute all available metrics.
- Verify model checkpoint identity.
- Verify frozen-policy intervention identity.
- Hash all new deliverables.
- Verify integrity manifest.
- Confirm Stage 5 remains unchanged.
- Confirm Stage 6 remains unchanged.
- Confirm original Stage 7 remains unchanged.
- Confirm Git branch and HEAD remain unchanged.
- Confirm pre-existing modifications and untracked files remain untouched.

Do not claim independent verification of files that were not inspected.

## 10. Final report requirements

The final report must answer:

1. Did actual train/test leakage occur?
2. Were the reported Stage 7 metrics correct?
3. Does the receiver classify interaction conditions or perform consequential actions?
4. Did substrate information causally affect receiver outputs?
5. Did substrate information improve an independently measured outcome?
6. Does the held-out generalization claim survive?
7. Which Stage 7 verdicts remain valid?
8. Which verdicts require correction?
9. What has UTD genuinely established through Stages 5, 6, and 7?
10. What is the smallest scientifically justified next experiment?

## 10. Final instruction

This is an evidence-integrity and scientific-claim audit, not an exercise in defending the existing report.

Preserve the positive Stage 6 findings.

Preserve any valid Stage 7 information-extraction findings.

Correct any invalid generalization or behavioral-utility claims.

Do not manufacture a behavioral result.

The goal is an accurate account of what UTD has actually demonstrated, not the strongest possible verdict.
