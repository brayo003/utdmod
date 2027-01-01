# UTD-MARL Minecraft Phase 9 Final Report

- Report status: final report for the uncommitted Phase 9 working tree.
- Branch / HEAD: `defect-correction-baseline` / `e49458c377b00bf5eeb89556b3357782803586a4`
- Phase 8 evidence: `simulation_lab/marl_phase8_skeleton_live/` preserved and unmodified.
- Phase 9 evidence root: `simulation_lab/marl_phase9_emergent_substrate/`
- Experiment manifest: `simulation_lab/marl_phase9_emergent_substrate/reports/phase9_experiment_manifest.json` (`utd-phase9-experiment-manifest-v1`, 34 experiment records)

## 1. Initial Audit

The mandatory pre-change audit was completed before any Phase 9 source modification and is
preserved at `simulation_lab/marl_phase9_emergent_substrate/reports/PHASE9_INITIAL_AUDIT.md`
with timestamp `reports/audit_timestamp_utc.txt` (`2027-01-01T11:44:23Z`), initial HEAD
`reports/git_head_initial.txt` (`e49458c377b00bf5eeb89556b3357782803586a4`), initial clean
status `reports/git_status_initial.txt`, and initial JAR hash
`reports/jar_hash_initial.txt`
(`7601450ab65cd73aaef0fa94a56eed661b59098e7de8ab094a1751841a37ee19`).

The audit recorded the existing Phase 2/8 architecture, frozen Phase 2 55-D observation
schema, Phase 2 MLP/softmax model, `SkeletonAction` IDs 0-6, `SubstrateEventSink.apply()`
contribution path, `ChunkTensionData` published snapshot/ledger/epoch semantics,
`MarlSkeletonService.actuateChunk()`, controller cooldown state, telemetry gaps, and the
9A-9F gaps. It identified the key constraints retained in the implementation: no core UTD
equation or variable-semantics changes, no in-place mutation of the frozen Phase 2 schema or
checkpoint, no direct agent-to-agent messaging, no deterministic ledger-to-action mapping in
Phase 9, and no claim of physical execution from command acceptance alone.

## 2. Implemented Changes And Files

Production Phase 9 Java package (`src/main/java/com/utdmod/marl/phase9/`):

- `Phase9ObservationContract.java`, `Phase9Channels.java`, `Phase9ObservationConfig.java`,
  `Phase9Observation.java`, `Phase9ObservationException.java`,
  `Phase9ObservationAdapter.java` — additive 85-D published-only observation and independent
  ordinary/substrate/ledger channel configuration.
- `Phase9PolicyModel.java`, `Phase9MlpSkeletonPolicy.java`, `Phase9MlpSkeletonPolicy`
  model/validation support (`Phase9Inference.java`, `Phase9InferenceResult.java`,
  `Phase9PolicyOutput.java`, `Phase9SkeletonPolicy.java`, `Phase9PolicyCompatibilityReport.java`,
  `Phase9ModelException.java`) — versioned Phase 9 model loading, schema gating, deterministic
  float64 tanh-MLP/softmax inference.
- `Phase9ExecutionTracker.java` — server-side linked decision/execution lifecycle, fixed
  interval physical measurement, pure physical-state classifier, separate task outcome records.
- `Phase9Telemetry.java`, `Phase9TaskConfig.java` — JSONL telemetry and execution/task config.

Integration changes to existing files:

- `src/main/java/com/utdmod/marl/MarlSkeletonService.java` — Phase 9 decision path, contribution
  emission, observation sampling, decision/command/execution/task lifecycle wiring.
- `src/main/java/com/utdmod/marl/MarlSkeletonController.java` — separate
  `forPhase9()`/`decidePhase9()` path that always ignores deterministic coordination override
  and records `PHASE9_DETERMINISTIC_OVERRIDE_DISABLED`; Phase 2 and Phase 8 paths preserved.
- `src/main/java/com/utdmod/marl/MarlSkeletonConfig.java` — `phase9` policy mode.
- `src/main/java/com/utdmod/marl/comm/SkeletonContributionConfig.java` — Phase 9 coupling of
  existing contribution config without changing its semantics.
- `src/main/java/com/utdmod/UTDMod.java` — loading/configuring Phase 9 observation, task and
  telemetry settings.
- `src/main/java/com/utdmod/command/MarlSkeletonAuditCommands.java` — Phase 9 status/audit
  visibility using existing command structure.
- `build.gradle` — `writePhase9Classpath` and `phase9Bridge` tasks for the Java-authoritative
  headless Phase 9 bridge.
- `src/main/resources/com/utdmod/marl/phase9/phase9_primary.model.json` — bundled trained model.

Tests and Phase 9 bridge/test environment:

- `src/test/java/com/utdmod/marl/phase9/Phase9ObservationCausalTest.java` (6 tests)
- `src/test/java/com/utdmod/marl/phase9/Phase9ModelInferenceTest.java` (5 tests)
- `src/test/java/com/utdmod/marl/phase9/Phase9ControllerAndExecutionTest.java` (5 tests)
- `src/test/java/com/utdmod/marl/phase9/Phase9Environment.java`
- `src/test/java/com/utdmod/marl/phase9/Phase9BridgeCli.java`

Phase 9 experiment/config/analysis scripts and artifacts are entirely under
`simulation_lab/marl_phase9_emergent_substrate/`:

- `scripts/phase9_core.py`, `scripts/train_phase9.py`, `scripts/evaluate_phase9.py`,
  `scripts/export_phase9_model.py`, `scripts/check_phase9_parity.py`,
  `scripts/analyze_phase9.py`, `scripts/analyze_phase9_live.py`,
  `scripts/build_phase9_manifest.py`
- `live/scripts/run_live_9f.py`
- `configs/phase9_training_config.json`
- `reports/PHASE9_INITIAL_AUDIT.md`, `reports/phase9_experiment_manifest.json`, this report.
- Separate subdirectories for `checkpoints/`, `training/`, `eval/`, `analysis/`,
  `raw_telemetry/`, `logs/`, `screenshots/`, `live/sessions/`, `artifacts/`, `configs/`,
  `scripts/`, and `reports/`.

No core UTD equation or variable-semantics source file was changed.

## 3. Learned Architecture

- Observation schema: `utd-minecraft-skeleton-phase9-full-obs-v1`, 85-D:
  - 0-17: existing Phase 2 ordinary/combat features (unchanged semantics);
  - 18-49: existing 32-D published substrate slice (unchanged semantics);
  - 50-54: existing 5 chunk-presence bits;
  - 55-84: 30 new Phase 9 published-UTD channels = 5 spatial blocks (SELF, N, S, W, E) ×
    6 features (`published_activation`, `published_memory`, `other_contribution_total`,
    `other_threat_magnitude`, `other_target_magnitude`, `other_engagement_magnitude`).
- The new channels are configured independently by
  `marl_phase9_ordinary_channels_enabled`, `marl_phase9_substrate_channels_enabled`, and
  `marl_phase9_ledger_channels_enabled`. The adapter refuses to fall back to working state at
  startup and requires a genuinely published epoch; every observation carries published epoch,
  tick, channel mode, and observed contribution IDs.
- Model schema: `utd-marl-phase9-model-v1` version 1, model ID
  `phase9_shared_mlp_tanh_softmax:phase9-v1`, 85 inputs, 32 tanh hidden units, 7 softmax
  actions, float64. It is separate from and additive to the frozen Phase 2 55-D schema/checkpoint.
- Action IDs remain `HOLD=0, APPROACH=1, RETREAT=2, REPOSITION=3, AIM=4, FIRE=5, EVADE=6`.
  Existing validation/cooldown remains in place; learned output is the requested action.
- Phase 9 mode uses the learned policy output as the sole action candidate. It never replaces
  it with deterministic Phase 8 `THREAT_DETECTED→RETREAT`, `TARGET_INFORMATION→APPROACH`, or
  salience-threshold logic. Deterministic coordination is evaluated at most as telemetry
  metadata, `coordination_applied` is always false, and the recorded reason is
  `PHASE9_DETERMINISTIC_OVERRIDE_DISABLED`.
- Headless training uses a parameter-shared two-agent PPO actor-critic MLP (Python/NumPy training,
  Java-authoritative environment). Agent A (sender) sees the hidden target side through its
  ordinary observation and acts; its action causes a bounded contribution through the real
  `SubstrateEventSink`/`SkeletonContributionService` path. The real `ChunkTensionData` integrates
  and atomically publishes substrate/ledger state. Agent B (receiver) observes only the published
  Phase 9 85-D observation through `Phase9ObservationAdapter` and acts. Both use the same learned
  parameter set with preserved separate identities; rewards combine collective B correctness with
  A's individual target-side movement signal. Python never evolves substrate state or reimplements
  UTD equations; Java is authoritative for substrate, contribution, ledger, publication, and
  observation generation.

## 4. Prevention Of Direct Agent-To-Agent Messaging

- No agent-to-agent message API, socket, shared object, or direct sender→receiver action channel
  was added. The only inter-agent carrier is the existing UTD substrate/contribution pathway:
  sender action → skeleton contribution → `SubstrateEventSink.apply()` → ledger/working state →
  integration/publish epoch → published observation read by receiver.
- In the live Minecraft path, each skeleton calls the same existing contribution emission code;
  there is no direct skeleton-to-skeleton communication branch.
- The receiver's observation includes only published substrate and published ledger views with
  per-UUID source attribution; it excludes the receiver's own contribution entries and uses no
  direct hidden sender state.
- Ablation evidence confirms the receiver's learned response disappears when the substrate/ledger
  channels or contribution path are disabled, and reverses under spatial reversal.

## 5. How Substrate Information Reaches The Policy

1. An agent observes its ordinary state and, during actuation, its past action can generate a
   `SkeletonContributionPayload` submitted immutably through `SubstrateEventSink.apply()` with a
   per-UUID source ID.
2. Contributions are recorded in the skeleton contribution ledger attached to `ChunkTensionData`.
   Existing lifecycle processing (TTL, decay, expiry, cardinal propagation) and UTD integration
   happen at substrate boundaries; publication atomically snapshots substrate state and ledger
   with epoch ID and tick.
3. On the next decision, `Phase9ObservationAdapter.sample()` reads **only** the published snapshot,
   published ledger, published epoch/tick, and ordinary/combat features. It never reads working
   state. It computes per-block `other_*` aggregates excluding the observing agent's own UUID and
   fills the 30 published-UTD features, plus the ordinary and legacy substrate channels as
   configured.
4. `Phase9MlpSkeletonPolicy` runs the learned tanh-MLP/softmax over the resulting 85-D vector and
   returns the requested action, probabilities, and inference metadata. The controller validates
   the action through the unchanged action contract and executes via the existing vanilla
   executor. The decision telemetry records the observation channel configuration, published
   epoch/tick, observed contribution IDs, and policy scores/probabilities.

## 6. Training And Evaluation Methodology

- Training config: `configs/phase9_training_config.json`; effective config preserved at
  `training/effective_training_config.json`.
- Primary run: seed `9001`, train seed start `9100000`, 120 PPO updates × 64 episodes/update =
  7,680 episodes, layout cycle `default`, `translated`, `rotated`, 4 PPO epochs, minibatch 128,
  LR 0.003, entropy coefficient 0.02, value coefficient 0.5, gradient norm clip 1.0, hidden size
  32. Training ran `2027-01-01T12:00:58Z` to `2027-01-01T12:01:19Z`. Metrics are in
  `training/train_metrics.jsonl`, `training/train_episodes.jsonl`, `training/training_summary.json`.
- Failed run preserved first: the initial run used a constant hidden bit across episodes, which
  made all conditions, including ablations, appear perfect. It is archived under
  `training/failed_run_1_constant_hidden_bit/` and its evaluation in
  `eval/failed_run_1_constant_hidden_bit_eval_summary.json` (model SHA
  `a6bd83ac291cff243da98ed548eb142fd18d64ff34bbfb4f3b02c6b3ec839107`). The hidden bit was fixed
  to a SplitMix64 hash of each episode seed and the model was retrained. The failed run and its
  misleading evaluation are retained as negative evidence.
- Primary training progression: first update batch B accuracy 0.046875, A 0.140625, both 0.0;
  final update batch B/A/both accuracy 1.0, policy loss ~3.39e-6, value loss ~2.39e-4, entropy
  ~0.00730.
- Export: `scripts/export_phase9_model.py` wrote `checkpoints/phase9_primary.model.json` and
  `src/main/resources/com/utdmod/marl/phase9/phase9_primary.model.json`; manifest in
  `checkpoints/export_manifest.json`.
- Evaluation: `scripts/evaluate_phase9.py` uses independent eval seeds starting at `9400000`
  (no train seeds/layouts leaked), 200 episodes per condition, deterministic greedy evaluation
  over Java-authoritative episode reset/step/results. Conditions cover FULL, ORDINARY_ONLY,
  LEDGER_ONLY, SUBSTRATE_ONLY, SUBSTRATE_DISABLED, SPATIALLY_SCRAMBLED, SPATIAL_REVERSAL,
  FROZEN_SUBSTRATE, EXPIRY_DECAY; plus layout generalization (`default`, `translated`, `rotated`),
  latency/decay delay sweep (`0, 1, 2, 4, 8, 16, 24` blank-observation steps = 0-120 ticks), and
  forced-sender counterfactual modes. Raw per-condition/per-episode telemetry is under
  `raw_telemetry/primary_eval_*.jsonl`; summaries are in `eval/primary_eval_summary.json` and
  `analysis/phase9_analysis.json`.
- Inference parity: `scripts/check_phase9_parity.py` compared Python and Java inference on 200
  synthetic 85-D observations; 0 action mismatches, max probability absolute difference
  `6.4948e-15`, max value absolute difference `1.6376e-14`, tolerance `1e-12`, passed. Evidence:
  `eval/inference_parity.json`.

## 7. Ablation Results

Primary evaluation (200 episodes per condition, eval seeds from 9400000, default layout, no
delay):

| Condition | B accuracy | Both accuracy | B action counts (APPROACH / RETREAT) |
|---|---:|---:|---|
| FULL | 1.000 | 1.000 | 98 / 102 |
| ORDINARY_ONLY | 0.510 | 0.510 | 0 / 200 |
| LEDGER_ONLY | 1.000 | 1.000 | 98 / 102 |
| SUBSTRATE_ONLY | 1.000 | 1.000 | 98 / 102 |
| SUBSTRATE_DISABLED | 0.510 | 0.510 | 0 / 200 |
| SPATIALLY_SCRAMBLED | 0.510 | 0.510 | 0 / 200 |
| SPATIAL_REVERSAL | 0.000 | 0.000 | 102 / 98 |
| FROZEN_SUBSTRATE | 0.510 | 0.510 | 0 / 200 |
| EXPIRY_DECAY | 0.510 | 0.510 | 0 / 200 |

A accuracy remained 1.000 in every condition: sender behavior is driven by its ordinary
observation, while B's task behavior depends on the published substrate/ledger channels.

- Both `LEDGER_ONLY` and `SUBSTRATE_ONLY` support B's 1.000 accuracy, showing the signal is
  available through either ledger-derived magnitudes or published substrate activation fields
  independently of the other; `ORDINARY_ONLY`/`SUBSTRATE_DISABLED` remove it.
- Spatial scrambling destroys the spatial correspondence (0.510), spatial reversal flips the
  correspondence (0.000), frozen substrate/no publication causes chance (0.510), and shortened
  TTL/expiry/decay causes chance (0.510).
- Layout generalization: default, translated, and rotated all achieved B accuracy/both accuracy
  1.000 (200 episodes each).
- Persistence/latency sweep: delay 0, 1, 2, 4, 8 steps all achieved B accuracy/both accuracy
  1.000 (100 episodes each); delays 16 and 24 steps each dropped to 0.520.
- Counterfactual causal suite (100 episodes per forced A action per mode):
  - FULL, LEDGER_ONLY, SUBSTRATE_ONLY: receiver response range across forced A actions is
    1.000 for approach rate and 1.000 for retreat rate; forcing A APPROACH yields B APPROACH
    rate 1.000, forcing A RETREAT yields B RETREAT rate 1.000, and forcing A HOLD yields
    B RETREAT rate 1.000 with B accuracy 0.520.
  - SUBSTRATE_DISABLED and ORDINARY_ONLY: receiver response range is 0.000/0.000; B always
    selects RETREAT regardless of forced A action; receiver does not respond to sender disturbance.
- These ablations establish causal dependence on the substrate pathway and rule out a
  deterministic fixed ledger-to-action mapping for the tested policy.

## 8. Learned Behavioural Response Evidence

- In the headless shared environment, the trained shared policy's receiver B achieves 1.000
  hidden-side decoding in FULL/LEDGER_ONLY/SUBSTRATE_ONLY, versus 0.510 chance-like performance
  when ordinary-only/substrate-disabled/scrambled/frozen/expired, and 0.000 under spatial reversal.
- Forced-sender counterfactual evidence in FULL: forcing A APPROACH drives B APPROACH rate 1.000;
  forcing A RETREAT drives B RETREAT rate 1.000; response range is exactly 1.0. Under
  SUBSTRATE_DISABLED/ORDINARY_ONLY, the same intervention leaves B at constant RETREAT (response
  range 0.0), proving the learned response is transmitted through the substrate rather than a
  hidden deterministic rule or direct channel.
- The bundled Java policy test in `Phase9ObservationCausalTest.bundledLearnedPolicyUsesSubstrateCausallyInJavaEnvironment`
  also verifies in the Java environment that the bundled model succeeds in FULL and is near
  chance in ORDINARY_ONLY (thresholds: >=38/40 FULL, <=30/40 ordinary, gap >=10).
- In live Minecraft validation, all decisions came from the learned model; no deterministic
  override was active (378/378 FULL and 181/181 disabled decisions reported
  `PHASE9_DETERMINISTIC_OVERRIDE_DISABLED`). Action distributions differed (FULL effective
  APPROACH 263/378 = 0.696, RETREAT 88/378 = 0.233, HOLD 27/378 = 0.071; disabled APPROACH
  123/181 = 0.680, RETREAT 54/181 = 0.298, HOLD 4/181 = 0.022), and FULL decisions carried
  published contribution IDs (1,630 unique IDs; 378/378 decisions nonempty; 356 accepted/applied
  contributions across four contributors) while disabled sessions had 0. This is live evidence
  of substrate information reaching and accompanying learned decisions, not a claim that the
  live collective task succeeded.

## 9. Physical Execution Results

The execution tracker records and links these distinct lifecycle events with unique `dec-*`
decision IDs and `exec-*` execution IDs: `DECISION_SELECTED`, `COMMAND_ACCEPTED`,
`PHYSICAL_RESPONSE_OBSERVED`, `PHYSICAL_RESPONSE_BLOCKED`, `NO_PHYSICAL_RESPONSE`,
`ACTION_TIMEOUT`, and `TASK_OUTCOME_RECORDED`. It measures before/after position, orientation,
displacement over a fixed interval (10 ticks requested; grace 20 ticks), collision,
immobilization, attack/projectile evidence, navigation sampling, and then emits a separate task
outcome from measured position/zone and physical state.

Canonical live 9F sessions were run in fresh disposable flat worlds with identical seed
`20270110`, same built JAR deployed to server and client, new worlds
`world_phase9_final2_full_20270101` and `world_phase9_final2_disabled_20270101`, normal
skeleton AI (`NoAI:false`), Phase 9 mode, deterministic coordination disabled, and task zone
center `(24,64,24)` radius 8. Setup completion markers excluded pre-setup telemetry; only the
four freshly spawned UUIDs are analyzed. Both sessions had a 440-tick post-setup decision span.

| Linked metric (post-setup, spawned UUIDs) | FULL substrate enabled | SUBSTRATE_DISABLED |
|---|---:|---:|
| Decisions (`DECISION_SELECTED`) | 378 | 181 |
| Unique entities | 4 | 4 |
| Effective actions APPROACH / RETREAT / HOLD | 263 / 88 / 27 | 123 / 54 / 4 |
| Coordination override disabled | 378 / 378 | 181 / 181 |
| `COMMAND_ACCEPTED` accepted / rejected | 342 / 9 | 174 / 3 |
| `PHYSICAL_RESPONSE_OBSERVED` | 333 | 169 |
| `PHYSICAL_RESPONSE_BLOCKED` | 12 | 3 |
| `NO_PHYSICAL_RESPONSE` | 28 | 4 |
| `ACTION_TIMEOUT` | 0 | 4 (`ENTITY_UNAVAILABLE_AT_SAMPLE`) |
| Observed mean / median horizontal displacement | 0.906 / 0.951 | 0.908 / 0.952 |
| Observed collisions / immobilized | 0 / 0 | 0 / 0 |
| Observed `navigation_failure` sampling flag | 333 / 333 | 169 / 169 |
| Attack attempted / hit / projectile observed | 0 / 0 / 0 | 0 / 0 / 0 |
| Task outcomes `TASK_OUTCOME_RECORDED` | 346 | 176 |
| Per-decision task success rate | 0.419 (145 in-zone / 201 outside) | 0.670 (118 in-zone / 54 outside / 4 no position) |
| Decisions without task outcome at cutoff (accepted-command pending) | 32 (5 had accepted commands) | 5 (1 had accepted command) |

Important distinctions and negative evidence:

- `COMMAND_ACCEPTED` is only the dispatcher/executor acceptance result, never physical
  execution. For example, the `NoAI:1b` mobility probe produced 6 rejected command attempts,
  6 `PHYSICAL_RESPONSE_BLOCKED`, 0 accepted commands, and 0 physical observed; the `NoAI:false`
  probe produced 195 accepted commands out of 197 command events, 191 physical observed,
  2 blocked, and 98 no-response. Full probe evidence is under `raw_telemetry/probes/` and
  `logs/probes/`.
- Physical response is distinct from task outcome: e.g., FULL had 140 observed/4 blocked in-zone
  task outcomes and 193 observed/8 blocked out-of-zone outcomes; disabled had 115 observed/
  3 blocked in-zone and 54 observed out-of-zone plus 4 no-position/action-timeout outcomes.
- Eligibility/acceptance and physical evidence are not conflated: rejected commands stop at
  command/no-response states; entity unavailability at sample is recorded as `ACTION_TIMEOUT`,
  not as physical movement.
- The `navigation_failure` flag is sticky per measurement sample once set in a pending entry;
  it is true for all observed movement samples rather than a rare navigation pathology, so it is
  reported as a telemetry defect rather than evidence of 333/169 distinct navigation failures.
- Observed displacement in both live conditions was about 0.9 blocks over the measurement interval,
  proving physical movement occurred. Collisions and immobilization were 0; no attack actions
  were selected/executed in these runs (the trained policy used only HOLD/APPROACH/RETREAT).

## 10. Collective Task Outcomes

Two outcome levels are reported separately:

- **Headless collective task (two-agent shared environment):** FULL B/both accuracy 1.000;
  SUBSTRATE_DISABLED/ORDINARY_ONLY/SCRAMBLED/FROZEN/EXPIRY ~0.510; SPATIAL_REVERSAL 0.000.
  This is the controlled learned collective effectiveness result, with the sender's target
  information causally transferred through the substrate.
- **Live 9F arena collective task (defined as all four freshly spawned mobile skeletons present
  and inside zone radius 8 around (24,64,24) at END):** **not achieved in either condition**
  (`all_four_present_and_in_zone_at_end = false`). FULL ended with 4 entities present and only
  2 in-zone (final distances 7.59, 17.26, 5.50, 18.38); SUBSTRATE_DISABLED ended with 1 entity
  present and 1 in-zone (the other three were unavailable at END; mid-point had 4 present/1 in
  zone). Per-decision task success rate was higher in disabled (0.670) than FULL (0.419) in the
  closed-loop live runs; a common 300-tick post-setup horizon gave FULL 247 decisions / 231
  physical observed / task success 0.479 vs disabled 156 / 150 / 0.673. The live sessions are
  closed-loop and diverged after entity loss/timeouts, so the live result is reported honestly as
  a negative/mixed live collective outcome, not as success or as evidence of live collective
  coordination. The controlled causal headless evidence and live physical-execution evidence are
  therefore kept explicitly separate.

## 11. Regression Tests

- Full test suite: `./gradlew test --offline` completed successfully; 1806 tests total, 0
  failures, 0 errors, 0 skipped.
- Phase 9 tests: 16 total — `Phase9ObservationCausalTest` 6, `Phase9ModelInferenceTest` 5,
  `Phase9ControllerAndExecutionTest` 5; all passed.
- Phase 8 evidence directory `simulation_lab/marl_phase8_skeleton_live/` has no working-tree
  modifications; Phase 8 worlds and earlier evidence were not reset or deleted.
- Existing Phase 2 observation/action schema and action IDs remained intact; Phase 2 tests are
  part of the 1806-test passing suite. Phase 9 uses a new schema/model rather than mutating the
  55-D Phase 2 checkpoint.
- Regression/parity: Python/Java inference parity passed on 200 observations with 0 mismatches.
- Live harness deployed the same built JAR to server and client; backups of pre-Phase-9 JAR and
  server.properties were recorded in `artifacts/`.

## 12. Remaining Defects And Limitations

1. Live entity disappearances/timeouts (`ENTITY_UNAVAILABLE_AT_SAMPLE`) occurred without
   death-cause telemetry in these runs; three disabled-session entities were absent at END and
   four action timeouts were recorded. The underlying cause (combat/despawn/other) is not
   instrumented in Phase 9 telemetry, so it cannot be asserted from these logs.
2. `navigation_failure` sampling is sticky within a pending measurement once set, producing
   all-true counts for observed movement; it does not currently distinguish genuine navigation
   failure from an already-set flag. A per-sample reset/clearing fix is needed.
3. Some accepted commands had no completed task outcome before session shutdown/cutoff:
   32 FULL decisions (5 with accepted commands) and 5 disabled decisions (1 with an accepted
   command) were pending at analysis cutoff. This is bounded by the session cutoff and should
   be drained or explicitly finalized on shutdown in a future harness version.
4. No live Phase 8 deterministic-coordination baseline was run in the canonical 9F sessions;
   Phase 8 coordination remains implemented/selectable and covered by existing tests, but this
   Phase 9 live comparison tested only learned Phase 9 with override disabled vs substrate
   disabled. Live spatial scrambling/reversal/freeze/expiry and live attack execution were not
   run; those causal ablations are headless Java-bridge evaluations.
5. `policy_action_scores` in live telemetry currently mirrors `policy_action_probabilities`
   rather than raw/logit scores; if logits are required for analysis, an additional field is
   needed.
6. The live collective task definition is strict (all four present and in-zone at END), and
   neither condition achieved it; per-decision in-zone success is not a substitute for that
   collective criterion.
7. All Phase 9 source/evidence changes remain uncommitted by design; no branch switch, commit,
   push, merge, reset, or clean was performed.
8. Live sessions are closed-loop and not perfectly matched in decision count/entity availability;
   common-horizon sensitivity is reported, and conclusions about collective live behavior are
   limited accordingly.

## 13. Raw Evidence Locations

All Phase 9 evidence is stored under `simulation_lab/marl_phase9_emergent_substrate/`:

- Audit: `reports/PHASE9_INITIAL_AUDIT.md`, `reports/audit_timestamp_utc.txt`,
  `reports/git_head_initial.txt`, `reports/git_status_initial.txt`,
  `reports/jar_hash_initial.txt`.
- Experiment manifest: `reports/phase9_experiment_manifest.json` (34 records; includes git state,
  JAR/model hashes, configs, seed ranges, model checkpoints, layouts, substrate/coordination
  modes, agent identities, raw evidence paths, and roles).
- Training: `configs/phase9_training_config.json`, `training/effective_training_config.json`,
  `training/train_metrics.jsonl`, `training/train_episodes.jsonl`,
  `training/training_summary.json`; failed run under
  `training/failed_run_1_constant_hidden_bit/`.
- Checkpoints/export: `checkpoints/phase9_primary.model.json`,
  `checkpoints/phase9_shared_latest.model.json`, `checkpoints/phase9_shared_seed9001_update*.json`,
  `checkpoints/export_manifest.json`, `checkpoints/failed_run_1_constant_hidden_bit/`,
  bundled resource `src/main/resources/com/utdmod/marl/phase9/phase9_primary.model.json`.
- Evaluation/headless analysis: `eval/primary_eval_summary.json`,
  `eval/failed_run_1_constant_hidden_bit_eval_summary.json`, `eval/inference_parity.json`,
  `analysis/phase9_analysis.json`, `analysis/phase9_analysis_report.md`,
  `raw_telemetry/primary_eval_*.jsonl`.
- Live 9F canonical sessions:
  - `FULL_substrate_enabled_final2`: metadata/setup marker/overlay/RCON/entity positions under
    `live/sessions/FULL_substrate_enabled_final2_*`; raw telemetry
    `raw_telemetry/FULL_substrate_enabled_final2_phase9_telemetry.jsonl` and
    `raw_telemetry/FULL_substrate_enabled_final2_phase8_telemetry.jsonl`; server/client logs
    `logs/FULL_substrate_enabled_final2_*`; screenshots
    `screenshots/FULL_substrate_enabled_final2_*`.
  - `SUBSTRATE_DISABLED_final2`: analogous files under `live/sessions/SUBSTRATE_DISABLED_final2_*`,
    `raw_telemetry/SUBSTRATE_DISABLED_final2_phase{9,8}_telemetry.jsonl`,
    `logs/SUBSTRATE_DISABLED_final2_*`, `screenshots/SUBSTRATE_DISABLED_final2_*`.
  - Earlier live runs (`FULL_substrate_enabled`, `SUBSTRATE_DISABLED`, `*_clean`, `*_final`) are
    preserved as superseded diagnostics under the same raw/log/session directories; they are not
    used for primary metrics.
  - Mobility probes: `raw_telemetry/probes/phase9_probe_{noai,ai}_telemetry.jsonl`,
    `raw_telemetry/probes/phase9_probe_{noai,ai}_phase8_telemetry.jsonl`,
    `logs/probes/phase9_probe_{noai,ai}_server.log`,
    `screenshots/probe_{noai,ai}_probe.png`, plus probe overlays in `live/sessions/`.
- Live analysis: `scripts/analyze_phase9_live.py` (`phase9-live-analysis-v1`),
  `analysis/phase9_live_analysis.json`, `analysis/phase9_live_analysis_report.md`.
- Live harness and artifacts: `live/scripts/run_live_9f.py`,
  `artifacts/phase9_live_deploy_record.json`,
  `artifacts/phase9_live_runtime_inventory.json`.
- Analysis scripts: `scripts/analyze_phase9.py` (`phase9-analysis-v1`),
  `scripts/build_phase9_manifest.py` (`phase9-manifest-v1`),
  `scripts/check_phase9_parity.py` (`phase9-parity-v1`), `scripts/evaluate_phase9.py`,
  `scripts/train_phase9.py`, `scripts/phase9_core.py`.

Raw telemetry and logs were preserved per condition/episode/seed; no Phase 8 evidence was
altered. Server runtime currently points at the final2 disposable world; the pre-Phase-9
`server.properties` and JAR backups are retained in the runtime/artifacts record.

## 14. Exact Git State And Build Hashes

- Branch: `defect-correction-baseline`
- HEAD: `e49458c377b00bf5eeb89556b3357782803586a4`
- Working tree: uncommitted Phase 9 source/evidence; `git status --short` shows modified:
  `build.gradle`, `src/main/java/com/utdmod/UTDMod.java`,
  `src/main/java/com/utdmod/command/MarlSkeletonAuditCommands.java`,
  `src/main/java/com/utdmod/marl/MarlSkeletonConfig.java`,
  `src/main/java/com/utdmod/marl/MarlSkeletonController.java`,
  `src/main/java/com/utdmod/marl/MarlSkeletonService.java`,
  `src/main/java/com/utdmod/marl/comm/SkeletonContributionConfig.java`; untracked:
  `simulation_lab/marl_phase9_emergent_substrate/`,
  `src/main/java/com/utdmod/marl/phase9/`,
  `src/main/resources/com/utdmod/marl/phase9/`,
  `src/test/java/com/utdmod/marl/phase9/`.
- Pre-Phase-9 built JAR SHA-256:
  `7601450ab65cd73aaef0fa94a56eed661b59098e7de8ab094a1751841a37ee19`.
- Current built JAR (`build/libs/utdmod-1.4.0-road-ecology.jar`) SHA-256:
  `02a8238eed7793e7fd63f2342d3465036d57738db99d85dd67ef0efad4150b3c`.
- Deployed live server and client JARs both equal that current SHA-256
  (`artifacts/phase9_live_deploy_record.json` records `all_equal: true`).
- Bundled model JSON (`src/main/resources/com/utdmod/marl/phase9/phase9_primary.model.json`)
  SHA-256 and exported checkpoint SHA-256:
  `62af7fb78f90ef8460d1401ed40cdd8178d1e719424ca1e70d8044a21b3ef646`
  (JAR-contained resource hash matches).
- Model parameters SHA-256: `3f4f76be0c7c54774cd6ce5609b55b4f0bb9d855ff560d76ce4c9c0ef6d2604e`.
- Model ID/version: `phase9_shared_mlp_tanh_softmax:phase9-v1`; model schema
  `utd-marl-phase9-model-v1` v1; observation schema
  `utd-minecraft-skeleton-phase9-full-obs-v1` (85-D, hidden 32).
- Failed-run model SHA-256: `a6bd83ac291cff243da98ed548eb142fd18d64ff34bbfb4f3b02c6b3ec839107`;
  failed parameters SHA-256 `6b0517c106d58694d6152d97aa2104fb87adc09bef002730af3246875afe6713`.
- Source provenance from Gradle `:generateBuildProvenance` during final test run:
  commit `e49458c377b00bf5eeb89556b3357782803586a4`, dirty true, source checksum
  `f67622afa824`, files 538.
- Manifest generated UTC `2027-01-01T12:44:01Z`; report file does not alter any recorded raw
  evidence. Analysis hashes recorded in the manifest: headless analysis SHA
  `82fda8068028c2b14a81c198c42ee636dca562138013bae31b0dd5420f5acf58`, live analysis SHA
  `e56a3364be11abda26768bda664d9c1e5a2116d23c795e03cdd832db4a0d9d15`.

## 15. Implemented / Tested / Not Yet Tested

**Implemented and tested:**

- 9A additive 85-D Phase 9 observation schema, independent ordinary/substrate/ledger channels,
  published-only adapter with no startup working-state fallback, epoch/tick/provenance, and
  observed contribution IDs; unit tests prove working-state isolation and channels/ablations.
- 9B Phase 9 policy mode with learned-only action selection, deterministic override forced off
  with explicit provenance, Phase 8 mode still selectable, and existing validation/action IDs
  preserved.
- 9C Java-authoritative shared two-agent training/eval environment, contribution through the real
  sink/ledger/publish path, parameter-shared PPO training, seed-derived hidden bit, preserved
  identity/model provenance, independent eval seeds, successful primary training and preserved
  failed training run.
- 9D headless ablation/causal suite across all required condition families, layout
  generalization, delay/persistence sweep, forced-sender counterfactual response, and analysis
  artifacts showing causal substrate dependence.
- 9E linked decision/command/physical/task lifecycle, pure state classifier, fixed-interval
  measurement fields, task-zone outcome separation, and live telemetry validation; 16 Phase 9
  tests and 1806 total regression tests pass.
- 9F live mobile-skeleton validation in fresh flat worlds, same JAR on server/client, substrate
  enabled vs disabled, setup markers, post-marker spawned-UUID analysis, command-vs-physical vs
  task distinctions, mobility probes, screenshots/logs/raw telemetry preservation, and analysis.
- Parity, manifest provenance, audit-before-change, and preservation of all Phase 8 evidence.

**Not yet tested / not performed:**

- No live Phase 8 deterministic-coordination baseline session was run for direct live comparison.
- No live spatial scramble, spatial reversal, frozen-substrate, expiry/decay, or live attack
  execution validation; these were tested headlessly.
- No separate death-cause/despawn diagnostic instrumentation was added for the live entity
  disappearances/timeouts.
- The sticky `navigation_failure` sampling flag and the pending-outcome-at-shutdown drain path
  are known telemetry/harness defects and were not fixed in this pass.
- No commit/merge/push/reset/clean/branch switch was performed; all Phase 9 changes remain
  uncommitted as required.
- The live collective all-four-in-zone task did not succeed in either canonical condition and
  remains an open outcome, not a validated success.
