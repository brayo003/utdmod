# Stage 5C recovery note

Recorded at the start of this experiment. Historical result directories were not modified.

## Git state

- Repository: `/home/lenovo/Git/new_world`
- Branch: `defect-correction-baseline`
- HEAD: `20450d0e134ae5d7192d9a6795cc04c95e52eb7b`
- HEAD subject: `Update feasibility report and add Stage 5-7 audit results and slim tests`
- Working tree already contained unrelated Stage 5B script edits (`foundation_generator.py` modified, `stage5b_run_episodes.py` deleted, `foundation_gen.py` and `scripts/stage5b_common.py` untracked) and an untracked `results/echo/` directory. Those files were left as they were.

## Stage 5B artefacts

Directory: `results/stage5b_substrate_informed_consequential_action_20261227/`.

- `raw_results/episodes/` contains 144 `seed_*_{P,S,N}.npz` files. Each file is byte-identical to the same filename under `results/stage6_substrate_information_content_20261227/raw_results/episodes/` (144/144 SHA-256 matches, 0 differences).
- Those names are Stage 6 interaction conditions (P, S, N), not consequential-action conditions.
- `experiment_manifest.json` describes decoder feature sets and states that behavioural utility was not tested.
- `evaluation_results.json` records `per_seed_ba_A`, `per_seed_ba_B`, and `per_seed_delta_ba` as null, with condition accuracies of 0.5. Those values are not recomputed receiver returns.
- Stage 5B therefore does not contain an executed environment-facing receiver experiment. This directory does not relabel those files as Stage 5C episodes.

## Prior verdicts left in place

- Stage 6 measured substrate information production, content, and persistence. It did not train an environment-facing receiver.
- Stage 7 trains a classifier on P versus S labels. That is information extraction, not consequential environmental action.
- Stage 5 did not establish reproducible substrate-informed exploitation. Gate C remains unpassed. This experiment does not replace Gate C. Its endpoints are new prospective criteria, labelled as such in `PROTOCOL.md`.

## UTD dynamics

The run uses `make_ma_env("A", coupling=False)`. In that factory, arm `"A"` means a shared substrate with no impulse suppression. It is not experimental condition A. Substrate integration goes through the existing accelerated backend. Reward coefficients, impulse magnitude (0.12), harvest yield (0.1), and regeneration rate (0.02) are the factory defaults. No coefficient was changed.

## Minecraft

Not started. The existing research-agent path (`ResearchAgentController`, `ResearchAgentInterventionRunner`) routes scripted objectives through an optional Baritone client. It does not run this substrate policy. A Minecraft demonstration stays blocked until the accelerated backend shows the information-transfer cycle.
