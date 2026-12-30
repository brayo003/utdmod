# Phase 4 Experiment Protocol

**Protocol ID:** `utd-marl-phase4-protocol-v1`  
**Frozen config:** `simulation_lab/marl_phase4/configs/phase4_protocol_frozen.json`  
**Basis:** `docs/marl_phase3/PHASE3_EXPERIMENT_PROTOCOL.md` (Phase 3 definitions take
precedence where applicable; documented adaptations below). Frozen **before** held-out
evaluation; all models frozen with SHA-256 in `results/frozen_models.json` before held-out
evaluation. No held-out data was used for training, normalization, or model selection.

## 1. Common standards

- **Independent training seeds:** `4101..4110` (10 per condition/task; new Phase 4 namespace,
  distinct from Phase 3's proposed 4001–4010 and Phase 2's 2001–2005). Paired across
  conditions.
- **Train/dev/held-out separation:** calibration/train scenario family base `700000`;
  development family base `800000` (64 scenarios, diagnostic only); held-out family base
  `900000` + task offset (`A +0`, `B +100000`, `C +200000`, `D +300000`, `E +400000`), 200
  scenarios per task, identical scenario seeds across all conditions and seeds. Probe-fit
  cohort uses `700000 + task_offset + 1000..1199`, disjoint from actual training scenarios
  (`base + task_offset + seed*1000 + episode`) and held-out.
- **Frozen training budget:** per task/condition/seed fixed episodes: A 400, B 400, C 200
  (7 checkpoints each), D 400, E 400. No early stopping or held-out selection. Final
  checkpoint at fixed budget; primary deployment seed pre-registered as `4101`; all 10 seeds
  reported. Task D trains two separate policies per seed (role A1 and role A2) on paired
  episode outcomes; Task D has 80 models per task-condition-seed-policy structure (total 240
  checkpoints across all tasks/conditions/seeds).
- **Algorithm:** deterministic NumPy PPO-style actor-critic tanh-MLP (`hidden=32`), float64,
  batch 16 episodes, Adam lr 0.0015, 4 PPO epochs, minibatch 64, clip 0.2, entropy 0.01,
  value 0.5, grad clip norm 5.0, immediate-reward targets (no bootstrapping; tasks are
  immediate-decision/bandit-style; Task C transitions are independent checkpoint decisions).
  No Stage 5E/Phase 2 parameters used. Task D A1/A2 have separate parameters/optimizers.
- **Normalization:** offset 0; ordinary scale 1; substrate scale = 1/max(train std, 1e-4)
  from `B_SHARED` train calibration scenarios only; no upper clamp. `A_BASELINE` uses 4-D
  unit scaling.
- **Modes:** primary = deterministic greedy held-out evaluation (200 scenarios × 10 seeds ×
  all conditions/controls). Stochastic diagnostic = sampled action evaluation for the
  pre-registered primary seed (all conditions/controls) for runtime feasibility; greedy is
  primary for inference.
- **Anti-pathology instrumentation:** requested vs effective actions, valid/blocked reasons,
  invalid rate, NOOP rate, action distributions, reward components, probabilities, worst
  episode, catastrophic rate (mean reward ≤ -0.9), greedy determinism/entropy via logits and
  probabilities, retrieval probes, feature min/max/nonzero audit, per-Δ and per-distance
  curves, telemetry contribution impulse/calls/published epoch.

## 2. Conditions (exact implemented semantics)

`A_BASELINE`, `B_SHARED`, `C_ABLATION`, `D_INTERVENTION` are trained separately.
Evaluation-only controls evaluate frozen `B_SHARED` policies under `C_CLEARED`,
`C_SHUFFLED`, `C_IRRELEVANT`, `C_DELAYED`, `C_WRONG`, and `C_ABLATION`. See
`PHASE4_OBSERVATION_ACTION_CONTRACTS.md` for full table.

## 3. Task-specific procedures

- **A (spatial resource info):** 5 producer substeps; 1 decision; hidden bit picks W/E source;
  receiver at hub observes substrate gradient.
- **B (environmental hazard info):** 5 producer substeps; 1 STAY/EVACUATE decision; local
  self substrate indicates hazard at receiver.
- **C (temporal persistence/decay):** 80 producer contribution substeps; receiver makes 7
  decisions at `Δ∈{0,5,10,20,40,80,160}` integration steps via real Java ticks; per-Δ reward/
  success/retrieval curves; no assumption longer retention is better.
- **D (multi-agent repeated interaction):** scripted A0 producer → independent learned A1
  relay (separate policy) → real relay contribution → independent learned A2 decider
  (separate policy); individual and collective rewards/joint success reported.
- **E (spatial separation):** event present/absent; producer at hub; receiver at distance
  `d∈{0,1,2,3}`; INVESTIGATE vs RETURN; event-absent matched controls; per-distance curves.

## 4. Metrics and inference

- **Primary unit:** independent training seed (n=10 per condition), paired across conditions
  using identical held-out scenarios; paired t 95% CI and Cohen's dz for paired seed
  differences. Scenario-level paired differences are reported descriptively only
  (evaluation-set precision, not training-seed uncertainty).
- **Primary contrasts per task** (pre-registered): A/B/E `B_SHARED` vs `A_BASELINE`,
  `C_ABLATION`, `C_DELAYED`; C adds `C_CLEARED`, `C_SHUFFLED`; D `B_SHARED` vs `A_BASELINE`,
  `C_ABLATION`, `C_WRONG`. Secondary controls (D_INTERVENTION, C_CLEARED/SHUFFLED/IRRELEVANT/
  DELAYED/WRONG/ABLATION under B policy) are Holm–Bonferroni adjusted for multiplicity and
  reported alongside all outcomes (no omissions).
- **Causal metrics:** individual performance (reward/success), information production
  (contribution calls/impulse/published epoch), retrieval (substrate-only ridge probe
  accuracy/balanced accuracy on held-out observations, fit on disjoint probe cohort),
  collective performance (Task D joint success/collective reward), persistence/spatial
  behavior (per-Δ and per-distance curves), behavior change (matched-scenario action-change
  rate and TV distance).
- **Practical MID thresholds (adapted from Phase 3):** Phase 3 combat thresholds (+1.5
  reward, >10% relative, kill/damage criteria) were specific to its combat scale. Phase 4
  rewards are bounded per decision in `[-1,+1]`; pre-registered MIDs are **+0.20 mean reward**
  and **+0.10 success/joint-success** (10 percentage points), behavior change ≥ 0.10,
  retrieval accuracy ≥ 0.75 with ≥ 0.20 margin over chance. Support requires point estimate
  ≥ MID **and** paired 95% CI lower bound > 0 **and** directional superiority over the
  pre-registered controls plus retrieval threshold where applicable. Otherwise
  `NOT ESTABLISHED`. Statistical significance alone is insufficient.
- **Falsification/null reporting:** all negative/null results, failed seeds, invalid/NOOP
  behavior and control effects are reported. A null result is not evidence that UTD can
  never help.

## 5. Procedure and provenance

1. Freeze protocol config and implementation contracts; compile Java bridge.
2. Compute training-only normalization (`results/normalization.json`).
3. Train all 10 seeds × 4 conditions × 5 tasks (Task D two roles); save checkpoints,
   training summaries, and `results/frozen_models.json` with hashes.
4. Verify checkpoint hashes; freeze before held-out evaluation.
5. Run held-out greedy evaluation (10 seeds, 200 scenarios/condition, all conditions and
   controls) and primary-seed stochastic diagnostics; save per-scenario records and
   summaries under `results/eval/`.
6. Analyze paired seed-level contrasts, Holm-adjusted secondary p-values, behavior change,
   retrieval probes, feature audits, retention/spatial curves (`results/analysis_summary.json`).
7. Run validation tests and preserve hashes; write decision report using strict evidence
   labels.

## 6. Documented deviations / limitations

- Phase 3 proposed ≥10 seeds at `4001..4010`; Phase 4 uses `4101..4110` to avoid collision.
- Separate learned Agent A (producer) is not trained; producer roles are deterministic task
  policies, while receiver/relay/decider roles are learned independently. This is required
  for controlled contribution manipulation and is not claimed as learned producer behavior.
- Task D is a two-decision relay chain with separate policies; "collective" metrics combine
  two learned outcomes plus scripted environmental production.
- Stochastic diagnostic restricted to the primary seed for runtime; greedy primary covers
  all 10 seeds and 200 scenarios. Development cohort diagnostics are not used for selection.
- Headless infrastructure only; no live Minecraft validation.
