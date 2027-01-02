# Phase 10B — Stage-Specific Interference and Reception Diagnostic

## 1. Result

On the episode-1664 checkpoint, masking both semantic sources only during `B_PRIVATE_SEND` produced correct private-cue actions on **64/64** new held-out B-send observations (32 low and 32 high). In paired Java-headless episodes with the same mask, A→B reception remained correct on **64/64**, and paired A-branch interventions changed B's selected action in **32/32** receiver pairs.

That arrangement did not recover the reciprocal task. B→A had **32/64** correct receiver arrivals in those six-stage episodes, and the paired B-branch test changed A's selected action in **0/32** pairs. A's output remained RETREAT across east/west interventions. Complete reciprocal success was **32/64**.

The stage-specific B-send mask also failed to recover high-cue decisions with the independent seed-101002 episode-60,000 checkpoint: high-cue accuracy remained **0/32**. So it is a checkpoint-specific diagnostic effect, not a general solution.

## 2. Provenance and preservation

- Branch: `defect-correction-baseline`
- HEAD: `e8bc5f52c00e285158137e7f87e4f536466c802e`
- Existing working-tree state at task start: untracked prior Phase 10B feature-group diagnostic artifacts; no tracked modifications.
- Primary checkpoint (seed 101001, episode 1664): SHA-256 `54fbdfc45449a29af6700cfd37200eec97d43f26f2fdc956021899acbabf8d9a`.
- Independent checkpoint (seed 101002, episode 60,000): SHA-256 `400c12db1a19561d7644a3b2a1fa5c334377481130f49000e2a18dea34932751`.
- Preceding feature-group report SHA-256: `2e867913ea6aaa0f36f6928473e39ba748b2cc23c420dd6d89c74afd5389bb16`.
- Preceding raw feature-group dataset SHA-256: `25f77c54fb15098a0478e447540f20f8a173618ad318ddae611228cc2548132d`.
- All prior reports, checkpoints, and raw diagnostic records were read and their referenced hashes checked. New files are isolated under `simulation_lab/marl_phase10b_reverse_relay_diagnosis/stage_specific_interference/`.
- No production inference, Java observation code, checkpoint, normalizer, reward, UTD equation, test source, or historical artifact was changed. No training, Minecraft launch, world creation, Git operation, or full test suite was run.

## 3. Feature sources and publication dependencies

The source mapping is unchanged from the preceding report and was reverified against `Phase9ObservationContract`, `Phase9ObservationAdapter`, `MinecraftObservationContract`, and `MinecraftObservationAdapter`.

| Semantic source | Indices masked together | Java construction and publication dependency |
|---|---|---|
| Published activation | 18, 24, 30, 36, 42 and 55, 61, 67, 73, 79 | The five published `SubstrateState.getActivation()` values, first copied by `MinecraftObservationAdapter`, then copied again into Phase 9's SELF/N/S/W/E activation channels. Both encodings are exact duplicates in the observed contexts. |
| Target-information ledger magnitude | 57, 63, 69, 75, 81 and 59, 65, 71, 77, 83 | Phase 9 sums published, non-stale, other-agent ledger magnitudes for the first set and target-category magnitudes for the second. In these episodes, every event is `TARGET_INFORMATION`, so total and target magnitude are exact duplicates. |

These values are derived only from the published snapshot/ledger through the existing Java path. The B-send mask touches only the policy input after the 91-D observation has been built. It neither removes nor alters a contribution, its publication, nor the observation seen by another stage.

## 4. Conditions and evaluation design

The primary checkpoint was evaluated on the same 64 held-out seeds from the prior feature-group study, with **16 examples of each joint A/B private-bit pair** and **32 examples per bit for each agent**. All 13 conditions used identical seed lists. Each complete condition ran the production Java-authoritative Phase 10 headless sequence: cue, branch transition, contribution submission, event sink, substrate processing, epoch publication, receiver observation, and six stage decisions. Python only transformed the already constructed policy input and ran frozen checkpoint inference.

Conditions were:

| Label | Mask rule |
|---|---|
| A | Baseline |
| B | Activation source at all stages |
| C | Target-information source at all stages |
| D | Both sources at all stages |
| E | Both sources only at `B_PRIVATE_SEND` (stage 4) |
| F | Both sources only at `B_RECEIVE_A` (stage 2) |
| G | Both sources at stages 2 and 4 |
| H1 | At stage 4, mask ledger source and retain activation |
| H2 | At stage 4, mask activation and retain ledger source |
| H3 | At stage 2, mask ledger source and retain activation |
| H4 | At stage 2, mask activation and retain ledger source |
| I | Full normalized slice 18–84 zeroed globally (reference) |
| J | Full normalized slice 18–84 clipped to ±3 globally (reference) |

Each condition was a read-only inference intervention. No weights or normalizer statistics changed.

Separate paired counterfactual inputs were replayed under every condition: 32 A north/south branch pairs at `B_RECEIVE_A`, and 32 B east/west branch pairs at `A_RECEIVE_B`. Receiver ordinary features 0–17 and stage indicators 85–90 were asserted equal within each pair. The receiver action was not forced. In B→A pairs, the B event was accepted and published and its exact contribution ID appeared in A's observation.

## 5. Private-cue results

### Full six-stage held-out episodes, episode-1664 checkpoint

Each accuracy is a count out of 32 for that cue. `A→B`, `B→A`, and complete success are counts out of 64 episodes.

| Condition | B cue 0 correct | B cue 1 correct | A→B receiver | B→A receiver | Complete reciprocal success |
|---|---:|---:|---:|---:|---:|
| A baseline | 32/32 | 16/32 | 64/64 | 48/64 | 32/64 |
| B activation global | 32/32 | 16/32 | 64/64 | 48/64 | 32/64 |
| C ledger global | 32/32 | 16/32 | 64/64 | 48/64 | 32/64 |
| D both global | 32/32 | 32/32 | 0/64 | 0/64 | 0/64 |
| E both at B private send | 32/32 | 32/32 | 64/64 | 32/64 | 32/64 |
| F both at B receive A | 32/32 | 16/32 | 0/64 | 48/64 | 0/64 |
| G both at B receive A and private send | 32/32 | 32/32 | 0/64 | 32/64 | 0/64 |
| H1 activation retained at B private send | 32/32 | 16/32 | 64/64 | 48/64 | 32/64 |
| H2 ledger retained at B private send | 32/32 | 16/32 | 64/64 | 48/64 | 32/64 |
| H3 activation retained at B receive A | 32/32 | 16/32 | 64/64 | 48/64 | 32/64 |
| H4 ledger retained at B receive A | 32/32 | 16/32 | 64/64 | 48/64 | 32/64 |
| I full slice zero | 32/32 | 32/32 | 0/64 | 0/64 | 0/64 |
| J full slice clip ±3 | 32/32 | 16/32 | 64/64 | 48/64 | 32/64 |

The baseline's 48/64 B→A arrival score is misleading if read as learned transfer: B sends RETREAT for every low cue and half of the high cues, while A selects RETREAT. Paired B east/west interventions change A's selected action in 0/32 trials. With stage-4 masking, B sends both branches correctly and the same fixed A action is correct only for 32/64. Complete success stays 32/64.

### Same-context cue flips

On the same 64 B-send observations, only feature 14 was toggled from 0.20 to 0.90. Stage 4 and all substrate features remained otherwise paired. Baseline changed its selected action in 32/64 contexts; stage-4 joint masking changed it in 64/64. Low-cue RETREAT rate was 64/64 and high-cue APPROACH rate was 32/64 at baseline, versus 64/64 for both under stage-4 joint masking. Mean high-minus-low approach logit shift rose from 4.59 to 8.59. This supports a cue-by-substrate-context interaction for this checkpoint. It does not prove the private cue was absent at baseline; the cue moved probabilities but often failed to cross the action boundary.

## 6. Reception sensitivity

### A→B at `B_RECEIVE_A`

Across 32 paired A branch interventions, baseline and conditions B, C, E, H1–H4, and J selected the correct north/south branch for **32/32 pairs** and changed B's action in **32/32**. Masking one semantic source leaves the other source available; either remaining source was sufficient for this checkpoint's A→B response.

Conditions D, F, G, and I removed both semantic sources at B's receive stage. They produced **0/32** north-correct and **0/32** south-correct receiver choices, **0/32** selected-action changes, and zero paired probability delta for the fully masked receive inputs. This confirms those sources are necessary to the tested receiver behavior.

### B→A at `A_RECEIVE_B`

The original episode-1664 checkpoint selected the same action for east and west in **32/32** pairs under every tested condition. Baseline chose RETREAT: 0/32 east correct, 32/32 west correct. Paired probability changes were nonzero in several conditions (for example, baseline mean max-probability delta 0.102), but they did not change the selected action. Under global both-source masking/full-slice zero, probability delta was 0. This is a receiver-policy failure independent of B's cue restoration.

## 7. Complete reciprocal outcomes and physical-model limits

Condition E preserves a complete A→B send/publication/receive and B's own cue-driven send/publication. Its full reciprocal success is still **32/64**, limited by A's fixed RETREAT response in B→A. Condition D/G/I can make B choose both private-cue actions, but the paired receive test proves the A→B decoder has lost the substrate distinction. These are headless discrete branch transitions; none are Minecraft movement or physical skeleton evidence.

Every E episode had 64/64 accepted and published A contributions and 64/64 accepted and published B contributions. The stage-5 observations carried B's exact contribution IDs. Under D/I, receiver sensitivity was absent even though the Java contribution/publication pathway still ran. This separates policy input masking from event-path changes.

## 8. Independent checkpoint replication

The same 64 held-out observations and 32/32 paired receiver datasets were evaluated with the separate seed-101002, episode-60,000 checkpoint (96 hidden units). The original checkpoint remains immutable.

- Baseline B-send: low cue 32/32, high cue 0/32.
- Both semantic sources masked at B private send: high cue remained 0/32.
- Full-slice zero at B private send: high cue remained 0/32.
- Baseline A→B paired receiver: 0/32 east/north correct, 32/32 west/south correct, 0/32 selected-action changes.
- Stage-4 both-source mask did not change that receiver result.
- Baseline B→A paired receiver: 0/32 east correct, 32/32 west correct, 0/32 selected-action changes.

This is evidence that the stage-4 mask effect is not checkpoint invariant. It also shows the second checkpoint's receiver failures are already present before any mask. The independent-checkpoint probe is an inference-only key comparison, not a second full 13-condition Java episode matrix.

## 9. Interpretation

### Direct observations

1. In checkpoint 101001, one semantic source alone at stage 4 is insufficient to restore B's high-cue action; masking both restores it in 32/32 held-out high-cue contexts.
2. The same two semantic sources are jointly necessary at stage 2 for the established A→B learned response. Leaving either source alone retains 32/32 paired action sensitivity; masking both removes it.
3. A stage-4-only mask preserves A→B sensitivity while restoring B's private-cue action on this checkpoint and held-out seed set.
4. The original A receiver does not decode B's branch under paired interventions. Stage-4 masking does not repair it.
5. The effect does not repeat on checkpoint 101002.

### Supported interpretation

The evidence supports stage-dependent interference in checkpoint 101001: the joint published activation and target-ledger pattern pushes the shared trunk/output into the wrong B-send decision region, while the same semantic sources form a useful branch signal at B's receive stage. Their duplicate feature encodings create redundancy within each source; they are not four independent channels. The receiver can use either semantic source alone in the tested A→B contexts, while B's sender cue response recovers only when both semantic sources are masked together.

### Unresolved mechanisms

- Why the interaction is checkpoint-specific and why the second checkpoint remains collapsed even after the mask.
- Whether a stage-conditioned transform can retain both semantic sources while preserving the stage-4 cue boundary.
- Whether A's B→A failure is caused by output-head learning, hidden feature representation, or broader training distribution/optimization.
- Whether any approach generalizes beyond these one-checkpoint 64-seed stage-specific episodes and the inference-only second-checkpoint sample.
- Saturation fell under several individual masks that did not restore cue accuracy. Saturation is therefore not established as the cause.

## 10. Next viable mechanism

The next diagnostic should compare stage-conditioned normalization or a separate stage-conditioned processing path against the two-source stage-4 mask, without changing the Java feature contract or UTD pathway. It should preserve actual activation and ledger values in both stages and use a small held-out comparison over both checkpoints. Because the episode-1664 mask does not transfer to checkpoint 101002, a feature mask is not a defensible general remedy. A receiver-head or training investigation remains separately necessary for B→A.

No less-destructive transform was implemented or tested in this task. No production integration or live validation is justified.

## 11. Reproduction and artifacts

From the repository root, with the existing Phase 10 classpath available:

```bash
python3 simulation_lab/marl_phase10b_reverse_relay_diagnosis/scripts/stage_specific_interference_matrix.py
python3 simulation_lab/marl_phase10b_reverse_relay_diagnosis/scripts/stage_specific_independent_checkpoint_probe.py
python3 simulation_lab/marl_phase10b_reverse_relay_diagnosis/scripts/stage_specific_cue_flip_probe.py
```

The matrix script runs the Java bridge for every condition and writes raw six-stage records. The other scripts perform frozen-checkpoint inference on the existing paired data. All outputs are separate from the preceding feature-group directory.

- `stage_specific_interference/phase10b_stage_specific_interference_raw.json`: per-condition, per-seed, per-stage raw observations, transformed normalized inputs, logits/probabilities/actions, outcomes, contribution IDs/UUIDs/origins, publication and observation epochs, and complete-episode flags.
- `stage_specific_interference/phase10b_stage_specific_interference_summary.json`: summary and hashes.
- `stage_specific_interference/phase10b_stage_specific_independent_checkpoint.json`: seed-101002 comparison.
- `stage_specific_interference/phase10b_stage_specific_cue_flip_probe.json`: matched private-cue counterfactuals.
- Scripts: `stage_specific_interference_matrix.py`, `stage_specific_independent_checkpoint_probe.py`, and `stage_specific_cue_flip_probe.py` under `scripts/`.
- `stage_specific_interference/MANIFEST.sha256` and `MANIFEST.json` checksum all new scripts, source inputs, checkpoints, prior diagnostic dependencies, report, and raw outputs.

Resource use: 13 conditions × 64 Java headless six-stage episodes = **832 episode evaluations**; 0 training runs and 0 PPO updates. The two paired receiver sets each contain 32 counterfactual pairs, with equal ordinary and stage features. The independent checkpoint comparison is inference-only. The test suite was not rerun because no production or test source changed.
