# Phase 14H pre-implementation audit

**Git HEAD before implementation:** `02ff40d80219067bfb628231492b307c33d8d39c`  
**Date:** 2026-12-15  
**Controlling specification:** `multi_agent/phase14g_postmortem/PHASE14H_DESIGN_SPEC.md`  
**No Phase 14H directory existed before this audit.** Nothing under Phase 14, Phase 14G, Phase 14F, or the production environment is modified.

This note records what will be reused, what must be written new, and every material discrepancy found before code was added. Discrepancies are resolved in the direction stated here. They are not left to whatever the first implementation happens to do.

## Components reused unchanged

Imported, not edited:

- `multi_agent/phase14_autonomous_discovery/phase14_env.py` — `ProductionSession`, observation modes (`full`, `resource_only`, `m_ablation`), M-observation scramble, geometry, horizon, `GAIN_EPS = 0.01`, `behaviour_metrics`.
- `multi_agent/self_conditioning_experiment/sce_env.py` and `sce_common.py` — production step, reward components, recovery eligibility flag on the step record.
- `multi_agent/phase12_substrate_economics/p12_common.py` and `multi_agent/phase12d_mutual_viability/harness.py` — layout application and production constants, via the Phase 14 adapter.
- `multi_agent/comparative_stigmergy/phase12b_forensic_audit/ppo_repair/ppo_architecture_repaired.py` — reference for the validated PPO clip, entropy sign, unweighted value MSE, advantage normalisation, and GAE recursion. The recurrent trainer calls the same mathematics on episode sequences. It does not edit this file.
- Phase 14G diagnostic definitions for REST-run bins, qualifying length 76, and the three evaluation views. The sticky-action class in `exploration.py` is not imported.

## Components that require a recurrent implementation

All of these are new files in this directory:

- One-layer LSTM actor, input 32, hidden 64, six logits, separate from the critic.
- One-layer LSTM critic, input 32, hidden 64, scalar value.
- Sequential rollout buffer that keeps temporal order, episode ids, episode-start markers, termination, truncation, and the actor and critic hidden and cell states from before each step.
- Sequence-aware PPO update: shuffle episode indices, replay each episode from its stored initial state, ratio `exp(new_log_prob - old_log_prob)` where `old_log_prob` is the distribution that sampled the action.
- Recurrent collection, deterministic evaluation, ablations, three-part judge, diagnostics, checkpoints, tests, and the campaign runner.

## Production and historical files that stay untouched

- `multi_agent/self_conditioning_experiment/sce_env.py`
- `multi_agent/self_conditioning_experiment/sce_common.py`
- `multi_agent/phase14_autonomous_discovery/` (all of it, including `phase14_env.py`)
- `multi_agent/phase14g_temporally_correlated_exploration/`
- `multi_agent/phase14g_postmortem/`
- `multi_agent/phase14f_forensic_audit/`
- `multi_agent/comparative_stigmergy/phase12b_forensic_audit/ppo_repair/ppo_architecture_repaired.py`
- Phase 12D reports, manifests, and result files

The campaign runner hashes these paths before and after and fails the manifest if a hash changes.

## Existing checks that the new tests must preserve

- Observation width is 32. The session already asserts this.
- Reward components sum to the recorded total. The session already asserts this.
- An episode on the production horizon returns done. Collection asserts a full horizon.
- GAE matches `RolloutBuffer.compute_advantages_and_returns` on a single episode, including the gate `1 - done - truncated + done * truncated` and `next_value = 0` when the step is terminal or truncated.
- Advantages do not cross an episode boundary. The repaired buffer only does this when the boundary step is flagged. The new buffer computes GAE inside each episode.
- PPO ratio, losses, and gradients are finite.
- `GAIN_EPS` stays 0.01.
- Ablation views stay the Phase 14 / 14G views. No new observation transform.
- Local harvest is HARVEST on every step, same geometry and start, no policy.

## Discrepancies and the resolution used

1. **LSTM cell state.** The design spec's rollout section names `actor_hiddens` and `critic_hiddens` only. An LSTM replay is not determined by the hidden vector alone. The implementation stores hidden and cell state for the actor and for the critic, before each step. The initial state of an episode is the zero vector for all four.

2. **Sticky wrapper at probability 0.** Design spec section 5.2 says to call `Explorer(sticky_p=0.0, k=1)` for uniformity. The Phase 14H tasking says the training and evaluation paths must not instantiate that wrapper. Phase 14H samples the categorical distribution of the actor directly. `exploration.py` is not imported. A source test rejects an `Explorer(` call in the Phase 14H trainer, architecture, and evaluation modules.

3. **Horizon flags.** The production environment returns one done flag when `t >= max_steps`. It has no truncation flag. Phase 14 stored that final step as `done=True, truncated=False`, which makes the validated GAE treat the horizon as terminal and not bootstrap. Phase 14H does the same for the learning update, and also records `time_limit=True` on that step so the report can say the episode ended because the horizon was reached. `truncated` stays false on the production horizon. A genuinely truncated flag is supported by the buffer and covered by the GAE test. The production campaign does not invent early cutoffs.

4. **Value coefficient.** `PPOAgent` stores `value_coeff=0.5`, but the repaired `update` applies unweighted mean squared error and never multiplies by that coefficient. Phase 14H uses the loss that was actually trained in Phase 14: unweighted MSE. The config records `value_loss_weight = 1.0` and this audit entry. The coefficient is not silently "fixed" to 0.5.

5. **Advantage normalisation versus the REST-advantage diagnostic.** Phase 14 normalises advantages inside the PPO update. Phase 14H does that for the clipped surrogate only. `mean_advantage_rest` and `mean_advantage_non_rest` are means of the unnormalised GAE advantages. A normalised mean would be centred on the whole rollout and would not answer the credit question. If a class has no samples, the mean is JSON `null` and the sample count is 0. It is not reported as 0.

6. **Optimizer steps.** Phase 14 took four epochs of shuffled minibatches (800 steps, largest batch at or below 64 that divides 800, which is 50, so 16 Adam steps per epoch). Shuffling those minibatches would break the LSTM. Phase 14H keeps `epochs = 4` and takes one Adam step per episode per epoch, on the masked mean over the whole episode. With one episode per update that is four actor steps and four critic steps per update. Every transition is still used four times. The number of Adam steps is smaller because the minibatch is the episode. Epoch count, learning rate `3e-4`, clip `0.2`, and gradient clip `0.5` are unchanged. This is a consequence of sequence-aware PPO, not a retune.

7. **Sequence length.** Complete episodes fit in memory (one episode, 800 steps, hidden 64). Truncated backpropagation through time is not used. There is no burn-in substitution. Episodes are stored at their real length and updated one episode at a time, so the campaign does not pad. A tested masking helper exists so a padded batch cannot contribute padded positions to the loss or change earlier logits.

8. **Episode count per update.** The design specifies 40 updates of 800-step episodes and does not change the Phase 14 budget. Phase 14 and Phase 14G used one episode per update. Phase 14H uses one episode per update.

9. **Which judge.** Phase 14's older `judge_self_conditioning` required recovery greater than 1.0 and compared total reward under ablation. The Phase 14H design, matching Phase 14G's `judge_claims`, uses `GAIN_EPS` on recovery for Claim 1, the recovery drop under zeroed substrate for Claim 2, and total reward against local harvest for Claim 3. Phase 14H uses that design. Outcome C is not produced. Letters: A if all three claims pass; B if Claim 1 passes and Claim 3 fails; D if Claim 1 fails and a REST run of at least 76 steps occurred; E otherwise. If Claim 1 and Claim 3 pass but Claim 2 fails, the letter is not A. The class is `substrate_dependence_failed`, and the three booleans are reported. Claim 1 for the campaign requires every seed to have recovery above `GAIN_EPS` and at least one recovery event. Claim 2 and Claim 3 for the campaign use the unweighted mean across the three seeds.

10. **Entropy intervention size.** The design says to increase the entropy coefficient if mean REST probability reaches 0.9 by update 10. It does not say the new value. The intervention, if it fires, sets the coefficient from 0.01 to 0.05 once. 0.05 is the pre-registered "stronger entropy" value from Phase 14G, used here only as the size of this logged intervention. The triggering update is stored with the coefficient that actually trained it. Later updates use 0.05. History rows are not rewritten.

11. **Permuted substrate.** The design's phrase is spatial permutation of substrate fields. The established implementation is `scramble_m_obs` on the M observation, which permutes the M field and leaves the real substrate in the environment unchanged. Phase 14H uses that switch. It does not add a new permutation of A or of other channels.

12. **Zeroed substrate.** The established view is `resource_only`, which zeroes the substrate observation channels. The condition is named `zeroed` in Phase 14H outputs. The view string stored beside it is `resource_only`.

13. **Architecture file location.** The task list mentions `phase14_autonomous_discovery/ppo_architecture_repaired.py`. The file that Phase 14 imports is `comparative_stigmergy/phase12b_forensic_audit/ppo_repair/ppo_architecture_repaired.py`. That is the file treated as the validated PPO reference.

14. **Phase 12D comparison row.** Phase 12D is a scripted existence result, not a learned policy. The verified record used in the report is the self-return controller on `center_patch`, initial resource 100, dwell 500, seed 0: per-agent gain over matched local harvest `35.98517872626584` (`results/full/causal.json`, id `center_patch_R100_self_return_d500_w180_s0_supnone_st14-16_18-16`). The self-return population mean per-agent gain in `PHASE12D_SUMMARY.json` is `45.581393201419274`. Absolute episode totals are not a single canonical field in that summary. The report does not invent one, and it does not call this learned behaviour.

15. **Session seed.** Phase 14G constructed `ProductionSession` with the default seed 0 and passed the training seed only to network initialisation and action sampling. Phase 14H does the same. Layout and start for the primary run are `center_patch` and `((16, 16),)`.

16. **Held-out layouts.** Reported separately, using the Phase 14G starts (`layout_starts(geometry)` first home) and the same intact and zeroed views. They do not enter the three-part judge. No two-agent run is started.

17. **Initialisation.** LSTM weights and biases stay at the PyTorch defaults. The action and value heads use Xavier uniform initialisation, which is the linear-layer scheme of the repaired feedforward actor. No forget-gate bias is added, and the action head is not scaled down to force a uniform policy.

## What the campaign is not allowed to do

No change to substrate equations, recovery eligibility, recovery payout `0.3 * M`, harvest reward, regeneration, movement, collision, geometry, reset, horizon, or observation content. No reward shaping, no forced REST, no prescribed dwell, no sticky or k-step wrapper, no oracle schedule. A negative result is reported as a negative result.
