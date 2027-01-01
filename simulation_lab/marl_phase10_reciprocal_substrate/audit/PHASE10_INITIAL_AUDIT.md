# Phase 10 Initial Audit

Audit timestamp: 2027-01-01 (workspace date; exact local clock not independently recorded)

## Repository state at audit

- `git branch --show-current`: empty; repository is detached at `a2955c5a672e7e4de1a8033b38b9d6a551ae00bc`.
- Working tree before this audit document: modified `src/main/java/com/utdmod/marl/MarlSkeletonConfig.java`; untracked `src/main/java/com/utdmod/marl/phase10/`.
- The requested `defect-correction-baseline` branch is not checked out. No branch switch was performed.
- The claimed Phase 10 audit did not exist at the requested path. This document is the first Phase 10 audit artifact. No source was edited before it was written.
- The config edit only adds `MODE_PHASE10`; inspection shows parsing and service/controller dispatch for this mode are absent.

## What the phase is intended to establish

The requested Minecraft Phase 10 experiment is a six-stage reciprocal relay between two distinct mobile skeletons. Each skeleton privately sees an ordinary combat target-health cue, physically selects one of two branches through learned inference, and makes a fixed-category/fixed-magnitude contribution through `SubstrateEventSink`. After processing and atomic epoch publication, the other skeleton observes published UTD features through a new 91-D learned-policy contract and physically responds. The same process then runs in the reverse direction with an independent private cue. No direct agent message is allowed. Full success requires both transfers and all measured stage outcomes.

`simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE10_STRUCTURE_COUPLED_READOUT_*` describes a separate structure-coupled ecological readout experiment. Its report records a negative result for the tested SCFR-B local-gradient readout, and says PPO and Minecraft were not run. It is not training data or evidence for this reciprocal Minecraft experiment. The existing Phase 9 MARL bridge and scripts are the closer implementation precedent.

## Current architecture and Phase 8/9 foundations

- `MarlSkeletonService.actuateChunk()` selects live entities whose type is exactly `EntityType.SKELETON`, builds ordinary/combat features, samples published observations for Phase 9, asks `MarlSkeletonController` for a decision, and submits it to `VanillaSkeletonActionExecutor`.
- `MarlSkeletonController` has recovered, Phase 2, and Phase 9 policy slots/factories. Phase 9 still routes through the Phase 8 deterministic coordination evaluation/override unless its existing configuration disables coordination. Phase 10 has no controller slot or learned-only route.
- Phase 9 preserves the 85-D schema: ordinary/combat 0–17, published substrate 18–49, presence 50–54, published UTD spatial channels 55–84. `Phase9ObservationAdapter` reads the atomically published substrate and contribution-ledger views, and rejects the pre-publication startup case.
- Phase 9 model inference is a float64 tanh hidden layer with seven-action softmax output and the existing action IDs 0–6. Its checkpoint is separate and schema-gated. Phase 10 currently has no model parser, weights, inference implementation, or checkpoint.
- `Phase2CombatFeatures` is the ordinary target/combat feature source. It includes currently targeted-entity state and target health fraction; no Phase 10 cue-specific adapter or isolation test exists.
- `VanillaSkeletonActionExecutor` dispatches navigation/look/shoot requests. Acceptance is not physical movement or task completion.
- Phase 8 coordination is implemented by `SkeletonCoordinationLayer`, `SkeletonContributionLedger`, and `MarlPhase8Telemetry`; it remains available as a baseline/control and must be bypassed in Phase 10 primary inference.

## Contribution and publication lifecycle

The established source path is `SkeletonContributionService` → immutable `SkeletonContributionPayload` / `SkeletonContributionProtocol` → registered per-UUID source identity and `SubstrateEventSink.apply()` → working `SkeletonContributionLedger` in `ChunkTensionData`. At integration boundaries the ledger ages/decays and may propagate to cardinal neighbours. `ProductionEpochScheduler` freezes inputs, stages and commits integration, and then asks `ChunkTensionData.publishEpochSnapshotFromScheduler()` to atomically replace the published substrate and ledger snapshot and epoch/tick metadata. `Phase9ObservationAdapter` is the reusable published-only observation path. Phase 10 has no physical-arrival checkpoint submission, publication barrier, or provenance verification yet.

## Phase A–C coherence check

The user-provided handoff said A–C were complete. The inspected tree does not support that claim:

1. **Phase A audit:** absent before this document; now recorded above.
2. **Phase B tracker repair:** not present in the tracked `Phase9ExecutionTracker`. `tick()` removes every pending execution at the first due tick, then calls `complete()` once; its later `tick > dueTick + grace` timeout branch cannot be reached through this path. `sawNavigationFailure` is only set true and not reset per sample. There is no Phase 10 tracker implementation beyond three string constants.
3. **Phase C architecture:** the 15-file Phase 10 package consists almost entirely of placeholders. `Phase10Inference.infer()` always returns action 0; observations return no features; compatibility always returns true; scheduler contains only stage integer constants. `MarlSkeletonConfig` adds a mode constant but does not parse it, and neither `MarlSkeletonService` nor `MarlSkeletonController` constructs or dispatches a Phase 10 policy. The package is not a runnable architecture despite compiling.

No Phase 10 tests exist. Phase 9 tests and headless bridge are under `src/test/java/com/utdmod/marl/phase9/`; Phase 9 training/evaluation scripts are under `simulation_lab/marl_phase9_emergent_substrate/scripts/`. Phase 8 evidence is present under `simulation_lab/marl_phase8_skeleton_live/results/` and was not modified. Phase 9 checkpoints, model, telemetry and reports are present under `simulation_lab/marl_phase9_emergent_substrate/` and were not modified.

## Current execution measurement and known gaps

Phase 9 records decision and command telemetry, samples pose/navigation/attack state, and distinguishes command acceptance from physical response. Its fixed due/grace lifecycle defect described above prevents the grace timeout from working as intended. The current tracker samples at a single due time rather than the requested repeated 10-tick then 5-tick cadence. There are no Phase 10 decision/execution/stage/episode IDs, repeated arrival samples, pad verification, contribution publication epoch linkage, or complete reciprocal outcome.

## Existing reusable interfaces and proposed integration points

- Reuse the exact 85 Phase 9 features and append six stage bits only in a new 91-D adapter/model contract.
- Extend config parsing, service construction, and controller dispatch with separate Phase 10 model identity; primary mode must call learned inference without the Phase 8 override.
- Reuse ordinary target features, existing action IDs/executor, contribution sink/protocol/ledger, published observation accessors, and production epoch scheduler.
- Add a Phase 10 stage/episode coordinator around eligibility and publication readiness. It can expose public stage bits and eligibility but cannot inspect cues/actions to pick receiver actions.
- Add a physical-arrival checkpoint method that creates the normal immutable payload from the actual mob UUID/actual chunk and calls the established sink. The payload stays fixed across branch outcomes.
- Add a Java-authoritative Phase 10 bridge modeled after `Phase9BridgeCli` and `Phase9Environment`; Python should perform optimization only.

## Leakage and training/evaluation risks

- Private cue is target health and must appear only in the active entity's ordinary 18-D observation. Stage data, ledger/payload, receiver features, scheduler output and other-agent state must omit it.
- The receiver must be held behind an explicit accepted → processed → published → sampled barrier, with observation and contribution epochs checked. Working ledger/substrate reads are disallowed.
- Sender requested action or destination label must not be included in payload or receiver input; only actual contribution origin and normal published channels may differ.
- Shared model parameters are allowed, shared recurrent/hidden state is not. Evaluation must freeze the checkpoint and pair counterfactual seeds/ordinary features.
- Training and evaluation must use separate seeds/layouts; no checkpoint selection on evaluation results. Headless bridge evidence must be labelled separately from live Minecraft evidence.

## Skeleton-specific live constraints

The target agents and task anchors must be skeletons or valid `LivingEntity` targets as required by the experiment; the run must not depend on other mobs. Skeletons burn in sunlight. The arena therefore needs a roof or equivalent full shade on every route and pad, with light/health verified during the pilot. `NoAI:1b` is forbidden because entity ticking/navigation must remain active. The existing gameplay protocol is oriented around player ecology interventions, not this skeleton task; its dedicated-server launch, RCON logging, resume, and screenshot procedures are reusable, but its grass/tree spawn acceptance criteria and weather restrictions are not the Phase 10 arena protocol. Use a new disposable world named `world_phase10_reciprocal_20270101`, freeze day if helpful, disable natural mob spawning, and spawn only the experiment's skeletons/anchors. Do not alter any existing world.

## Validation and blockers

- The Phase 9 test sources cover controller/execution, observation causality, model inference, and a Java bridge. The Phase 8 contribution suite is present. No Phase 10 contract, cue isolation, reciprocal bridge, causal ablation, tracker grace, or live pilot tests exist.
- The `defect-correction-baseline` branch requirement cannot be met from this detached checkout without a prohibited branch switch. Work can continue on the current detached tree, but it cannot truthfully be described as work on that branch.
- No Phase 10 training/evaluation/live evidence is present. No Minecraft launch or world change was made during this audit.
- The source changes required before experiments are: repair and test the tracker lifecycle; replace Phase 10 placeholders with real schema/model/scheduler/controller wiring; implement the Java-authoritative six-stage headless environment and per-episode telemetry; add frozen-policy causal evaluations; then build/pilot the new shaded skeleton-only world. Full evaluation must stop if headless causal gates fail.

## Post-audit engineering update

After this audit was written, the Phase 9 tracker was changed to retain a pending measurement until `dueTick + executionGraceTicks`, sample the entity before finalizing (including when grace is zero), and update navigation-failure state from the current sample. A deadline-boundary test was added. `./gradlew test --no-daemon` completed successfully after allowing Gradle's local daemon socket: 1,807 tests, 0 failures, 0 errors, 0 skipped. This regression result verifies the present repository suite, but it does not establish the unimplemented Phase 10 behavior or dedicated delayed-response/entity-loss integration coverage.
