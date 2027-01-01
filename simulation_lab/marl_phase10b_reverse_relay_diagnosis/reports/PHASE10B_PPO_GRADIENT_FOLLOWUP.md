# Phase 10B PPO Gradient and Substrate-Context Follow-up

## 1. Scope and provenance

This follow-up investigates why the original Phase 10 shared PPO policy lost B's private-cue mapping and why the reverse relay failed. It does not replace or revise the original Phase 10 report or earlier Phase 10B findings.

- Branch: `defect-correction-baseline`
- HEAD: `4502cabca4ffca6d97fc84dfeccd53788dad56b6`
- Working tree at inspection: two pre-existing modified Phase 10 test files and untracked Phase 10B diagnostic work. No production Phase 10 source was changed for this follow-up.
- No branch change, commit, push, reset, cleanup, Minecraft world creation, or live run was performed.
- The original Phase 10 seed101001 final checkpoint remains at its original path. The episode-1664 source checkpoint SHA-256 is `54fbdfc45449a29af6700cfd37200eec97d43f26f2fdc956021899acbabf8d9a`.
- The separate corrected-output-head candidate used for the positive PPO control has SHA-256 `39df80e3601d9d70aa2b23d363dd34c0da381c7669f4f699f5cdbed4db1520a2`.

## 2. Questions and bounded method

The probes distinguish three explanations: a permanently unlearnable B cue, context-dependent substrate input interference, and policy-gradient interference/collapse. The test held the Phase 10 observation contract, normalizer statistics, reward/task implementation, PPO implementation and configuration fixed. It did not change substrate equations or production behavior.

Three separate 4-update probes started from (1) the original collapsed final checkpoint, (2) the saved episode-1664 checkpoint that had appeared to perform well on a small stored-observation probe, and (3) the independent Phase 10B corrected-output-head candidate as a positive control. Each update used 64 Java-authoritative headless episodes with exactly 16 occurrences of each joint private-bit pair, and the original PPO function performed 8 gradient steps per update. The total was 768 headless episodes, 12 PPO updates, and 96 gradient steps. Each run took about 4.2–4.4 seconds in this environment.

For each update, per-stage actor gradients were decomposed on the actual first PPO minibatch, using the same globally normalized advantages and PPO clipping calculation. These gradients are diagnostic decompositions of the observed update, not a complete reconstruction of all 30,000 original training episodes.

## 3. Timeline evidence

The corrected read-only checkpoint timeline probe evaluated B on 32 fixed stored training observations with balanced private bits and checked A as a positive control. The episode-1664 checkpoint scored 31/32 for B on those stored observations. By episode 3264, its fixed-observation B score had fallen to 16/32, with no paired action change; later saved checkpoints remained at the constant-RETREAT behavior. A remained a positive control. The original training records also show B's high-cue approach probability falling sharply across the 1,600–4,800 episode range.

The episode-1664 result was not robust to new contexts: on the fresh 64-episode PPO rollout it initially selected the intended approach action for only 17/32 high-cue observations. This separates fitting the stored examples from generalizing to the B-send observation distribution.

## 4. Instrumented PPO results

| Start checkpoint | Initial matched B cue probe | B high-cue accuracy after PPO updates 1–4 | Mean policy entropy by update |
|---|---|---|---|
| Original collapsed final checkpoint | RETREAT for both cues | 3.1%, 0%, 0%, 0% | 0.0021, 0.0020, 0.0025, 0.0034 nats |
| Episode-1664 checkpoint | RETREAT for both cues in the fixed-context probe | 53.1%, 0%, 0%, 0% on collected observations | 0.1518, 0.1375, 0.1287, 0.0991 nats |
| Corrected output-head candidate | RETREAT for low cue, APPROACH for high cue | 100%, 100%, 100%, 100% | 0.0123, 0.0062, 0.0058, 0.0072 nats |

In all three runs, low-cue accuracy was 100% on the collected B sender examples. The collapsed and episode-1664 starts did not recover high-cue behavior during this short on-policy test. The corrected candidate retained it. Therefore, the production PPO update can preserve a cue-sensitive mapping when initialized in a suitable policy state; low entropy or gradient interference alone does not explain the entire failure.

The stage-4 (B private send) actor-gradient norm was small after starting from the collapsed checkpoint (about 0.00013–0.00089 across updates), while the receiver and other stages could have much larger gradients. Stage-4 versus stage-2 gradient cosine changed sign across updates and starts. It was often negative, but it was also negative while the corrected policy retained 100% high-cue accuracy. The evidence supports intermittent competition between stage objectives, but does not establish it as the root cause.

## 5. Substrate-input intervention

On the fresh 64 B-send observations from the episode-1664 checkpoint, a paired inference intervention changed only the normalized substrate slice, features 18–84. The normalizer, checkpoint weights, cue (feature 14), stage indicator (feature 89), ordinary inputs, and observations were otherwise held fixed.

| B-send input | Low cue accuracy | High cue accuracy | Hidden tanh units with |activation| ≥ .99 | Maximum absolute hidden preactivation |
|---|---:|---:|---:|---:|
| Actual substrate features | 32/32 | 17/32 | 20.5% | 6.55 |
| Substrate slice zeroed (diagnostic intervention) | 32/32 | 31/32 | 0% | 2.37 |
| Substrate slice clipped to ±3 | 32/32 | 17/32 | 13.4% | 4.86 |

This demonstrates that the actual substrate-derived input pattern is a local cause of lost high-cue responses for this checkpoint and these fresh contexts: removing it restores the response, while simple clipping does not. Saturation co-occurs and is reduced by zeroing, but clipping reduces saturation without restoring performance. That rules against a simple “large values alone” or normalizer-only explanation. Zeroing was an inference diagnostic, not a production change or acceptable communication design.

## 6. Interpretation

The strongest supported proximate mechanism is a distribution/context interaction: after A has contributed, B encounters substrate feature patterns that interfere with the high-cue representation in a weakly generalizing checkpoint. The original shared policy then moves into a low-entropy RETREAT basin, where ordinary short on-policy updates provide too little successful high-cue behavior to recover. The checkpoint timeline shows the mapping emerging briefly and then disappearing. The controlled substrate intervention shows that the substrate slice can be causally involved in that failure on the tested checkpoint.

This does **not** establish the exact gradient-level cause of the original 30,000-episode collapse. The runs started from saved checkpoints, not from original initialization, and lasted only four updates each. They do not identify whether early optimization, value/advantage evolution, state distribution drift, or interaction among those factors caused the original collapse. Nor do they show the substrate itself is unsuitable: the frozen-trunk diagnostic candidates previously passed headless reciprocal causal tests, and the corrected output-head candidate preserved sender mapping during this PPO probe.

## 7. Decision and next action

Do not change the normalizer, UTD equations, observation contract, PPO architecture, or reward based on this evidence. Do not repeat a large PPO campaign yet. The economical next engineering step is a separate candidate that retains substrate information while reducing its harmful context sensitivity, followed by a held-out paired test over post-A contribution contexts. Candidate design must be justified and kept separate from production; zeroing the substrate is not a valid final fix because it would remove the intended channel. Then validate whether a constrained or staged policy update can preserve B's cue mapping without relying on forced sender branches.

No live Minecraft validation is justified yet. The PPO probes are headless simulations through the Java-authoritative task/substrate path, not physical skeleton execution. Existing corrected policy candidates are diagnostic candidates, not an installed production model, and the production six-stage live coordinator/harness remains unvalidated.

## 8. Artifacts and resource accounting

- Instrumentation: `scripts/instrument_original_ppo_stage_gradients.py`
- Checkpoint timeline probe: `scripts/probe_checkpoint_sender_timeline.py`
- Substrate interference probe: `scripts/probe_checkpoint1664_substrate_interference.py`
- PPO summaries: `probes/phase10b_original_ppo_stage_gradient_probe_4x64_20270101T210443Z_summary.json`, `probes/phase10b_ppo_stage_gradient_probe_ppo_checkpoint_1664_4x64_20270101T211049Z_summary.json`, and `probes/phase10b_ppo_stage_gradient_probe_recovered_output_head_4x64_20270101T210709Z_summary.json`.
- Raw per-episode data are in the matching `training/phase10b_ppo_stage_gradient_probe_*_episodes.jsonl` files; summary manifests contain their SHA-256 hashes.
- PPO diagnostic checkpoint copies are under `checkpoints/ppo_gradient_probe/`. They are preserved as probes, not installed.
- Substrate intervention record: `probes/checkpoint1664_substrate_interference.json` (SHA-256 `68ffb8701b95512820c5dee33c98492a8a8e9ace4571fbae3e01e85288c0c91b`).
- The corrected checkpoint timeline record is `probes/saved_checkpoint_b_sender_timeline_corrected.json`. The earlier record with the same name without `_corrected` is retained as a superseded probe with an invalid A-positive-control action mapping.
- The independent Phase 10B sender and receiver head diagnostics and original negative reports remain unchanged.

No full test suite was run because this follow-up changed no production or test source. No live run, world, or screenshot was produced.
