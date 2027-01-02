# Phase 10B — Substrate Feature-Group Interference Diagnostic

## 1. Repository and checkpoint provenance

- Branch at start: `defect-correction-baseline`
- HEAD at start: `e8bc5f52c00e285158137e7f87e4f536466c802e`
- Working tree at start: clean.
- Episode-1664 checkpoint: `simulation_lab/marl_phase10_reciprocal_substrate/checkpoints/phase10_seed101001_20270101T184835Z/phase10_shared_seed101001_episode001664.model.json`
- Checkpoint SHA-256: `54fbdfc45449a29af6700cfd37200eec97d43f26f2fdc956021899acbabf8d9a`
- Existing 64-context raw PPO probe SHA-256: `077e6ddfbb4f86fe5365d690fb92cf8efe65c3fea5b80ed9036a90a498a65192`
- The final Phase 10 report, Phase 10B sender/receiver reports, PPO follow-up, checkpoint timeline, and the existing 64-context interference result were read before experiments. The episode-1664 checkpoint and normalizer were read only. No production source, model, normalizer, reward, UTD equation, or original Phase 10 evidence was modified.
- No Minecraft launch/world creation, live skeleton run, training, commit, push, or branch operation occurred.

## 2. Actual feature construction for 18–84

The source of the contract is `src/main/java/com/utdmod/marl/phase9/Phase9ObservationContract.java`; construction is in `Phase9ObservationAdapter.java`, which calls the preserved `MinecraftObservationAdapter.java`. Phase 10 copies this 85-D vector without reordering, then appends stage bits 85–90.

The contract calls 18–49 the preserved 32-D substrate slice. Tracing the actual adapter shows that indices 18–47 are published substrate state fields, while 48–49 are local entity position. Indices 50–54 are chunk-presence flags. Indices 55–84 are five spatial published-UTD/ledger blocks. Thus, not every value in the old broad “substrate slice” is a substrate state value.

| Semantic group | Indices | Construction and source | Observed held-out B-send distribution |
|---|---|---|---|
| Legacy published activation | 18, 24, 30, 36, 42 | `SubstrateState.getActivation()` for SELF, N, S, W, E from `MinecraftObservationAdapter` | Raw 0–0.00331; normalized max absolute 4.216; scale about 990–2172 |
| Legacy published memory | 19, 25, 31, 37, 43 | `SubstrateState.getMemory()` for the same five blocks | Raw 0 throughout these contexts; normalized 0 |
| Legacy field depth | 20, 26, 32, 38, 44 | `SubstrateState.getFieldDepth()` | Near zero; normalized values remain small (max absolute about 0.215) despite one learned scale near 986k |
| Legacy baseline | 21, 27, 33, 39, 45 | `SubstrateState.getBaseline()` | Near zero; normalized max absolute about 0.215 despite one learned scale near 295k |
| Legacy structural resistance | 22, 28, 34, 40, 46 | `SubstrateState.getStructuralResistance()` | Constant 0.5; normalized 0 |
| Unsupported resource sentinel | 23, 29, 35, 41, 47 | Explicit constant `0.0`; the Java substrate has no resource field | Constant 0; no variance |
| Local in-chunk X/Z | 48, 49 | `(entityX/Z - chunkStartX/Z) / 16.0` | Both 0.5 in the central B-send contexts; no variance |
| Chunk presence | 50–54 | Published-view map membership for SELF, N, S, W, E | All 1 in the tested connected layout; no variance |
| Published UTD activation | 55, 61, 67, 73, 79 | Same published `SubstrateState.getActivation()` fields, copied by `Phase9ObservationAdapter` | Same values and scales as legacy activation; exact duplicate of 18/24/30/36/42 in both context sets |
| Published UTD memory | 56, 62, 68, 74, 80 | Same published `SubstrateState.getMemory()` fields | Constant 0 in these contexts |
| Other contribution total | 57, 63, 69, 75, 81 | Sum of published, non-stale other-agent ledger magnitudes, excluding receiver UUID | Raw 0–0.765; normalized max absolute 4.31 |
| Threat magnitude | 58, 64, 70, 76, 82 | Published `THREAT_DETECTED` plus `LOCAL_DANGER` magnitudes | Constant 0 in this relay task |
| Target-information magnitude | 59, 65, 71, 77, 83 | Published `TARGET_INFORMATION` magnitudes | Raw 0–0.765; exact duplicate of total-contribution values in these runs, which contain only target-information contributions |
| Engagement magnitude | 60, 66, 72, 78, 84 | Published `ENGAGEMENT_ACTIVE` plus `ENGAGEMENT_RELEASED` magnitudes | Constant 0 in this relay task |

The full per-feature raw and normalized minima, maxima, means, standard deviations, normalizer offsets, and scales are preserved in the machine-readable summary. Two exact duplicate pairs matter for interpretation: the same activation is present in two feature blocks, and the task's target-only events make total and target magnitude equal. Zeroing one encoded copy alone does not remove the semantic signal.

## 3. Method and context splits

The original episode-1664 checkpoint and its stored normalization statistics were used for every inference. All interventions were applied after normalizing, exactly as in the prior broad-slice probe. A changed observation was always paired with the same underlying observation under the baseline condition.

- **Discovery:** the same 64 actual B-send observations used in the earlier checkpoint-1664 intervention, from the first balanced 64 episode records of the saved four-update PPO probe. There were 32 examples of each B cue and 16 of each joint A/B bit pair.
- **Held-out:** 64 new Java-authoritative Phase 10 bridge episodes on disjoint seeds starting at the 72,000,000 range, balanced 16 per joint A/B bit pair and 32 per B cue. A's cue-correct physical branch, contribution submission, event processing, publication, B return, and stage-4 observation were generated by the Java bridge.
- **Message counterfactuals:** 32 paired A-branch interventions (8 per joint bit combination) and 32 paired B-branch interventions. Branches were changed at the sender transition. Receiver ordinary features 0–17 and stage features 85–90 were programmatically equal across each pair. The receiver action was never forced. Contributions were accepted and published; in B→A pairs, the exact B contribution ID was present in A's stage-5 observed IDs.
- The same-seed context-swap data use an additional Java episode per held-out seed with A's physical branch reversed. B's bit, ordinary features, and stage indicator remain equal; group values are copied from the actually observed alternate-branch context.
- Zeroing, clipping, and empirical context swaps are diagnostic interventions only. No policy parameters or production observations were altered.

## 4. Baseline and references

| Set/condition | Low cue (0.20) | High cue (0.90) | High-cue mean correct/incorrect probability | High-cue correct-minus-incorrect logit margin | Hidden saturation (|tanh| ≥ .99) |
|---|---:|---:|---:|---:|---:|
| Discovery baseline | 32/32 (100%) | 17/32 (53.1%) | 0.345 / 0.621 | -2.487 | 20.5% |
| Held-out baseline | 32/32 (100%) | 16/32 (50.0%) | 0.316 / 0.650 | -2.770 | 20.3% |
| Discovery full 18–84 zero | 32/32 | 31/32 (96.9%) | 0.300 / 0.227 | +0.273 | 0% |
| Held-out full 18–84 zero | 32/32 | 32/32 (100%) | 0.304 / 0.226 | +0.294 | 0% |
| Discovery clip 18–84 to ±3 | 32/32 | 17/32 | 0.370 / 0.567 | -1.966 | 13.4% |
| Held-out clip 18–84 to ±3 | 32/32 | 16/32 | 0.341 / 0.597 | -2.258 | 13.7% |

Clipping again reduced saturation without restoring the high-cue action. Saturation is a correlated activation measure here, not established as the root cause.

## 5. Individual semantic feature-group interventions

Each group was zeroed separately in normalized input space. No individual group restored the action decision on either split. In discovery and held-out, high-cue accuracy stayed at 17/32 and 16/32, respectively, for every individual group. Individual groups did change logit margin and saturation:

| Group zeroed | Discovery high-cue margin | Discovery saturation | Held-out high-cue margin | Held-out saturation |
|---|---:|---:|---:|---:|
| Legacy published activation copy | -1.397 | 15.8% | -1.603 | 15.6% |
| UTD published activation copy | -2.151 | 16.2% | -2.357 | 16.0% |
| Other contribution total | -2.583 | 13.6% | -2.845 | 13.7% |
| Target-information magnitude | -1.827 | 12.7% | -2.103 | 12.9% |
| Other individual groups | about -2.49 | generally unchanged | about -2.77 | generally unchanged |

These changes are partial evidence that activation and ledger features affect the network, but none crosses the action boundary on its own. Groups that are constant in the standard layout cannot explain this tested response shift through between-example variance.

## 6. Source-semantic interaction test

Because the adapters duplicate two actual semantic sources, a small 2×2 interaction test was run: mask both encodings of published activation, both encodings of target information, or both sources. Selection was based on discovery observations; the exact combination was then checked on held-out seeds.

| Normalized semantic source mask | Discovery high cue | Held-out high cue | Held-out low cue |
|---|---:|---:|---:|
| Published activation encodings only | 16/32 (50.0%) | 16/32 (50.0%) | 32/32 |
| Target-information encodings only | 17/32 (53.1%) | 16/32 (50.0%) | 32/32 |
| Both semantic sources | 31/32 (96.9%) | 32/32 (100%) | 32/32 |

The full-slice zero reference had similar accuracy. This identifies a **joint interaction** in the tested B-send inputs: removing both published activation and target-ledger signals restores the cue decision on held-out contexts, while removing either source alone does not. It does not show that all substrate features are harmful, nor that one of the two sources alone is responsible.

The matched same-seed swap that replaced one semantic feature group with values from the opposite A-branch context did not restore B's high-cue mapping. Individual activation-copy swaps and ledger-copy swaps often made it worse. The raw per-observation record preserves both actual and opposite-branch observations so this can be rechecked. A same-cue nearest-observation donor replacement of the two-source combo also failed (1/32 high-cue correct), so an empirical donor swap is not a promising corrective transform for this checkpoint.

## 7. Substrate-information preservation

Applying both semantic masks at the **receiver** stage destroys A→B use of the substrate. With the original checkpoint and actual Java publication path, baseline paired A-branch interventions changed B's selected action in 32/32 pairs, with 100% north/south correct arrival decisions. Masking both semantic sources at `B_RECEIVE_A` changed 0/32 selected actions and reduced both branch-correct rates to 0%. Thus, the global or receiver-stage two-source mask is not an acceptable communication-preserving solution.

The same observation suggests a narrowly scoped diagnostic candidate: apply the two-source mask only at `B_PRIVATE_SEND`, where the policy must respond to B's private anchor cue, and leave both receiver stages unchanged. In the held-out B-send input probe, that stage-local mask scored 32/32 on each B cue. It leaves the tested A→B receive pathway unchanged (32/32 paired receiver action changes, both branches correct). This is not a production fix yet: it removes two substrate sources from B's stage-4 decision and has not been tested as an integrated reciprocal policy.

In B→A paired Java counterfactuals, B's two branch contributions were accepted, published, and observed by their exact IDs. The episode-1664 model selected the same A action for both branches in all 32 pairs (east correct 0/32, west correct 32/32), although its probabilities shifted somewhat. A stage-4-only input mask leaves these stage-5 observations unchanged, but it does not make the original A receiver decode B's branch. Therefore B→A communication is still not established by this diagnostic.

## 8. Hidden activation and output analysis

On the held-out B-send set, baseline high-cue mean probabilities were approximately 0.316 for APPROACH and 0.650 for RETREAT, with mean correct-action logit margin -2.770. Joint semantic masking moved the selected action to APPROACH in all 32 high-cue cases, but the mean APPROACH probability was only about 0.388 and the margin was about +0.462. This is a modest boundary crossing, not a high-confidence learned solution. The intervention reduced saturation to zero and maximum hidden preactivation to about 2.43. Since clipping also reduced saturation but did not restore accuracy, these data do not prove saturation caused the failure.

## 9. Interpretation

**Classification: partial evidence (B).** The interference is not isolated to one field. A two-source interaction involving the duplicated published activation and target-information representations repeatedly suppresses B's high-cue behavior, and a diagnostic two-source mask restores it on the held-out set. However:

1. Neither semantic source alone restores B's cue action.
2. The source-combination mask at the receiver stage eliminates the learned A→B response.
3. Same-seed empirical source swaps do not provide a preserving correction.
4. A stage-limited B-send mask preserves A→B but does not solve the original model's failed B→A receiver.
5. The corrected cue action's held-out probability margin is small, and no integrated six-stage candidate was trained or validated here.

The exact responsibility of activation versus target-ledger patterns remains unresolved. This evidence is checkpoint- and headless-context-specific. It does not justify a normalizer change, a UTD equation change, global feature deletion, or a live Minecraft run.

## 10. Recommended next experiment

Use a separate diagnostic candidate with the two-source mask restricted to `B_PRIVATE_SEND`, leaving all ordinary observations, the UTD pathway, and both receiver stages intact. First run a small integrated headless episode set with learned B branch selection and both contribution publications. Measure B's private-cue action, A→B and B→A receiver probabilities/actions, exact contribution IDs/epochs, and full reciprocal outcomes. Keep the original episode-1664 model and this negative/partial evidence immutable. If the stage-local candidate retains the B cue mapping but B→A still fails, diagnose A's receiver head separately; do not interpret the mask as a recovered reciprocal policy.

## 11. Artifacts and reproducibility

All new evidence is under `simulation_lab/marl_phase10b_reverse_relay_diagnosis/feature_group_interference/`:

- `phase10b_feature_group_interference_raw.json`: per-observation diagnostic and held-out observations, seeds, evaluator-only bits, stage/provenance fields, group map, distribution data, all individual-group outcomes, and message pairs.
- `phase10b_feature_group_interference_summary.json`: summary linked to raw data by SHA-256.
- `phase10b_feature_group_interactions.json`: 15 discovery-only interaction combinations over the four groups that changed margins/saturation; the selected combination and held-out result.
- `phase10b_feature_group_matched_validation_raw.json`: same-seed alternate-A-branch context swaps and B→A Java publication counterfactual records.
- `phase10b_feature_group_semantic_source_probe.json`: deduplicated source-semantic tests and A→B preservation check.
- Reproduction scripts: `scripts/feature_group_interference_diagnostic.py`, `scripts/feature_group_interaction_followup.py`, `scripts/feature_group_matched_context_validation.py`, and `scripts/feature_group_semantic_source_probe.py`.
- `MANIFEST.sha256`: hashes for scripts, inputs, and outputs.

The experiments used 0 training runs and 0 PPO updates. They generated 64 new held-out B-send episodes, 64 same-seed alternate-A-branch contexts, and 32 paired seeds each for A→B and B→A message tests. The Java bridge is a headless discrete transition model, not Minecraft movement. The full existing regression suite was not run because no production or test source was changed.
