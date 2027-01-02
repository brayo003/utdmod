# Phase 10B Production Coordinator and Live-Readiness Audit

**Decision: NO-GO for a live Minecraft pilot.** The model inference branch and a published-substrate observation adapter exist in production, and the production epoch scheduler publishes committed state. The six-stage experiment is not connected to those pieces. There is no production owner that assigns stages to two entities, supplies independent private cues, waits for arrivals, submits stage-bound contributions, verifies receiver provenance, or advances/completes the episode. The production Phase 10 branch also does not call the existing skeleton contribution emitter. A successful headless bridge run therefore does not establish a runnable production reciprocal episode.

This was a strictly read-only audit. No model was loaded into a running Java process, no code/build/test was executed, and Minecraft was not launched.

## 1. Repository state at audit start

- Repository root: `/home/lenovo/Git/new_world`
- Branch: `defect-correction-baseline`
- HEAD: `e8bc5f52c00e285158137e7f87e4f536466c802e`
- `git status --short --branch` showed the branch tracking `origin/defect-correction-baseline`, with no tracked modifications and these existing untracked Phase 10B artifacts:
  - `decision_boundary_recovery/`
  - `feature_group_interference/`
  - `matched_cue_flip_audit/`
  - `stage_specific_interference/`
  - Phase 10B decision-boundary, feature-group, and stage-specific reports and their diagnostic scripts.
- Those untracked artifacts were preserved. No Git operation changed repository state.

Commands used to establish state and check the recovery bundle:

```text
pwd
git branch --show-current
git rev-parse HEAD
git status --short --branch
sha256sum simulation_lab/marl_phase10b_reverse_relay_diagnosis/decision_boundary_recovery/seed101002_disjoint_integrated_output_head_candidate.model.json simulation_lab/marl_phase10b_reverse_relay_diagnosis/decision_boundary_recovery/episode1664_disjoint_integrated_output_head_candidate.model.json
sha256sum -c simulation_lab/marl_phase10b_reverse_relay_diagnosis/decision_boundary_recovery/MANIFEST.sha256
```

The requested two checkpoint files independently hash to the expected values below. The recovery manifest checksum check reported `OK` for the listed artifacts.

## 2. Phase 10B evidence and candidate format

Read the complete decision-boundary recovery report, its experiment directory and checksum manifest, the prior matched cue, stage-specific and feature-group reports, and the preceding Phase 10B final report. The prior report’s result is retained as stated: each corrected checkpoint achieved 32/32 FULL reciprocal completions in its tested headless set, while substrate-disabled and spatial-reversal controls failed. This audit finds a production transfer gap; it does not reinterpret or downgrade that headless result.

| Candidate | SHA-256 | File-level architecture |
|---|---|---|
| Seed 101002 disjoint integrated head | `f04e794f5528f51a426b74760606214d723803797c27a3b80ad3ca9990c83758` | `mlp_tanh_linear_softmax`; 91 inputs, 96 tanh hidden units, 7 logits/actions; float64 |
| Episode-1664 disjoint integrated head | `2c60698ae3d54c504d52b345fe112f25a75d8fd591ad039383c0aaa1419c16a2` | `mlp_tanh_linear_softmax`; 91 inputs, 64 tanh hidden units, 7 logits/actions; float64 |

Both JSON files use model schema `utd-marl-phase10-reciprocal-model-v1`, observation schema `utd-minecraft-skeleton-phase10-reciprocal-obs-v1`, and action schema `utd-minecraft-skeleton-action-v1`. Each retains the source checkpoint’s `input_offset`, `input_scale`, `W1`, `b1`, `Wv`, and `bv`; `W2` and `b2` are the changed output head. Their output action order is `HOLD, APPROACH, RETREAT, REPOSITION, AIM, FIRE, EVADE`; inference is greedy argmax with lowest-index tie break. The Java inference implementation normalizes as `(obs-offset)*scale`, applies tanh, computes seven linear logits, softmax probabilities, then argmax. This matches the candidate format and semantics at source level.

`Phase10PolicyModel.fromJson` accepts the stated schema, 91-D input, float64, hidden sizes up to 4096, `W1[hidden][91]`, `W2[7][hidden]`, and the corresponding biases (`Phase10PolicyModel.java:108-154`). It reads the candidate `W2`/`b2` values when the candidate file is supplied. No conversion is indicated by the code. The Java parser only requires an `output_selection` object; it does not validate the action-ID list or recompute/enforce the recorded parameter checksum. Provenance pinning would therefore need to be performed by the experiment harness/configuration and logs.

**Compatibility conclusion:** both files are structurally compatible with the Phase 10 Java parser and numerical inference contract. They are **not currently the production model**. The loader’s bundled resource is hard-coded as `/com/utdmod/marl/phase10/phase10_primary.model.json` (`Phase10PolicyModel.java:18-20`), but that file does not exist under `src/main/resources`, and no tracked Phase 10 bundled model resource was found. The normal config sets `marl_skeleton_policy_mode=recovered`; it contains no `marl_phase10_model_path` entry (`utd-mod-config.properties:127-136`). A manually supplied non-empty `marl_phase10_model_path` would select `Phase10PolicyModel.load(Path)` (`MarlSkeletonService.java:63-75`), but no such configuration currently selects either candidate. If Phase 10 is selected with the path empty, bundled-load failure is caught and a null-policy Phase 10 controller is built; `decidePhase10` then returns HOLD through its incompatible-policy fallback (`MarlSkeletonService.java:63-75`; `MarlSkeletonController.java:444-448`). This audit did not start Java to load either candidate.

Even after explicitly configuring a candidate, format compatibility is not input-distribution compatibility. Production feature 14 is the health fraction of the mob’s current live target (`Phase2CombatFeatures.java:21-45, 76`); no production task assigns low/high private cue values to separate anchors. The headless bridge writes the cue value into that field as evaluator-controlled input (`Phase10Environment.java:99`, `303-308`). Production stages and task-specific private cues are not yet constructed, so the intended cue semantics are not supplied.

## 3. Production architecture and actual call path

The connected policy path is a per-chunk actuator invocation, not a six-stage episode runner:

```mermaid
flowchart TD
  T[TensionServerTick END_SERVER_TICK] --> E[ProductionEpochScheduler boundary / slices]
  E --> P[ChunkTensionData commits and publishes snapshot]
  P --> I[Interpretation scheduler]
  I --> A[FieldActuatorRegistry: MarlSkeletonActuator]
  A --> S[MarlSkeletonService.actuateChunk]
  S --> R{Phase 10 assignment exists for entity UUID?}
  R -- no --> X[skip entity]
  R -- yes --> O[Phase2CombatFeatures + Phase10ObservationAdapter]
  O --> C[MarlSkeletonController.decidePhase10]
  C --> M[Phase10MlpSkeletonPolicy / Phase10Inference]
  M --> V[SkeletonActionContract validation]
  V --> Q[VanillaSkeletonActionExecutor]
  Q --> K[Phase10ExecutionTracker command sampling]
```

The path has no connected edge from physical arrival/contribution acceptance to a production `Phase10StageScheduler`, and no edge that sets the next `Phase10StageRegistry` assignment. There is no production coordinator that owns the six steps or episode reset.

The headless path is different. `Phase10BridgeCli` is under `src/test/java`, owns a list of `Phase10Environment` instances, accepts six policy actions through `step_batch`, and reports discrete branch transitions, not Minecraft motion (`Phase10BridgeCli.java:19-20, 57-75`; `Phase10Environment.java:246-309`). Its environment generates two role-specific UUIDs and evaluator-only private bits, assigns branch coordinates from action IDs, calls `SkeletonContributionService.submit`, explicitly advances the epoch, and creates the next staged observation. It calls `ChunkTensionData.integrateAllSubstrateStates` directly (`Phase10Environment.java:61-100, 109-115, 161-186, 229-235, 246-309`). It does not run the production `TensionServerTick`/`ProductionEpochScheduler`, live interpretation/actuator path, or actual skeleton navigation. The bridge’s own `hello` response documents its discrete headless motion scope (`Phase10BridgeCli.java:43-55`).

## 4. Six-stage production audit

`Phase10ObservationContract` names all six stages and stage-bit indices (85–90) (`Phase10ObservationContract.java:11-19, 34-39`). `Phase10StageScheduler` encodes the intended role ordering and validates command, physical response, destination, contribution, publication, and receiver-provenance evidence (`Phase10StageScheduler.java:7-23, 33-76`). However, a repository-wide search found no production instantiation or call to `completeStage`; the only scheduler usage is the unit test (`Phase10ContractTest.java:75-92`). `Phase10StageRegistry.set` has no production caller. Its only production use is a lookup; the other references are registry cleanup and tests (`Phase10StageRegistry.java:13-26`; `MarlSkeletonService.java:274`).

| Stage | Production status and evidence |
|---|---|
| `A_PRIVATE_SEND` | **Not implemented as an episode stage.** No coordinator assigns stage 0 or supplies a private cue. If an assignment were externally inserted, the general Phase 10 policy branch could infer and request an action for that UUID, but no production code creates the task context (`MarlSkeletonService.java:273-311`). |
| `A_RETURN` | **Not implemented as an episode stage.** No return destination/transition or completion evidence is supplied. The actuator’s normal action executor moves relative to a current combat target, not to the experiment’s return anchor (`VanillaSkeletonActionExecutor.java:18-49`). |
| `B_RECEIVE_A` | **Observation building exists, stage coordination does not.** The adapter can mark stage 2 and reads published state; there is no runtime assignment or wait for A’s stage-0 publication/ID (`Phase10ObservationAdapter.java:12-25`; `Phase9ObservationAdapter.java:50-60, 84-145`). |
| `B_RETURN` | **Not implemented as an episode stage.** No paired-agent handoff or return verification is wired. |
| `B_PRIVATE_SEND` | **Not implemented as an episode stage.** No stage-4 assignment or independent B cue is supplied. Live feature 14 comes from target health, not a private cue source (`Phase2CombatFeatures.java:40-45, 76`). |
| `A_RECEIVE_B` | **Observation building exists, stage coordination does not.** Stage 5 is a valid observation bit, but no production scheduler waits for B’s contribution or verifies its exact ID before evaluating A (`Phase10ObservationAdapter.java:12-25`; no production `Phase10StageScheduler` caller). |

`MarlSkeletonService.actuateChunk` selects every live skeleton in a chunk, UUID-sorts them, and caps the number by `maxEntitiesPerChunk`; it does not select a designated A/B pair (`MarlSkeletonService.java:247-269`). In Phase 10 mode, an entity without a registry assignment is skipped. When assigned, the action executor applies APPROACH/RETREAT relative to `mob.getTarget()`; `Assignment.destinationX/Z` is passed to telemetry but not to the executor (`MarlSkeletonService.java:273-309`; `VanillaSkeletonActionExecutor.java:18-49`). Physical target-arrival events are sampled in the tracker, but are not returned to the stage scheduler; the tracker emits telemetry and expires a pending record after reaching the destination or 100 ticks (`Phase10ExecutionTracker.java:70-88, 91-131`).

Thus no stage currently has the complete production chain “begin → eligible agent/cue → action → physical branch arrival → send contribution → publish → receiver observes exact message → receiver action → validated stage transition.” Parts of inference, actuator dispatch, physical telemetry, and observation sampling are real; the episode choreography is headless/test-only or absent.

## 5. Substrate contribution and publication lifecycle

The production substrate/publication foundation is connected and uses committed snapshots:

1. `SkeletonContributionService.submit` registers a source from the contributor UUID, constructs a versioned `SubstrateEvent` with payload origin/tick, and calls `SubstrateEventSink.apply` (`src/main/java/com/utdmod/marl/comm/SkeletonContributionService.java:57-97`).
2. `SubstrateEventSink.apply` validates event, server thread, dimension, and source; it adds the skeleton contribution to the working ledger and returns the ledger ID when accepted (`src/main/java/com/utdmod/api/SubstrateEventSink.java:56-113`). It does not write a published snapshot directly.
3. Production `TensionServerTick` initializes a per-world `ProductionEpochScheduler` and drives boundaries/slices at END_SERVER_TICK; on commit it starts interpretation from the published snapshot (`src/main/java/com/utdmod/core/TensionServerTick.java:155-187, 339-411`). `ProductionEpochScheduler.onBoundary` advances skeleton contributions and captures inputs (`ProductionEpochScheduler.java:116-133`); `commitActive` atomically publishes completed epoch state (`ProductionEpochScheduler.java:214-230`).
4. `Phase9ObservationAdapter` rejects an absent published epoch, reads `getPublishedSubstrateView()` and published ledger entries only, filters entries above the committed epoch, stale entries, and the receiver’s own UUID, and returns the published epoch and observed IDs (`Phase9ObservationAdapter.java:50-60, 84-145`). `Phase10ObservationAdapter` preserves those fields and adds the stage bit (`Phase10ObservationAdapter.java:12-25`).

This supports the intended *available substrate mechanism*: separate UUID provenance, working versus published ledger state, and receiver observations tied to published snapshots. It does not prove the Phase 10 production experiment uses that mechanism end-to-end. In the Phase 10 branch, `MarlSkeletonService` continues after policy execution and never invokes `emitContribution`; the calls to `emitContribution` occur in the Phase 9 and Phase 2 branches and the legacy branch (`MarlSkeletonService.java:273-311, 328-329, 393-395, 449`). `SkeletonContributionService.submit` can be called directly, but it has no stage-result caller in production. The current contribution helper also derives generic contributions from a live target/action state and cooldown, not the headless task’s fixed direction-coded `TARGET_INFORMATION` message (`SkeletonContributionService.java:105-137`; contrast `Phase10Environment.java:229-235`).

Production epochs are not the bridge’s immediate explicit advancement. The bridge directly calls `integrateAllSubstrateStates` after its synthetic send and uses an in-memory headless world (`Phase10Environment.java:117-136, 176-186`). Production uses a five-tick boundary, queued/sliced integration, and snapshot publication from the scheduler (`TensionServerTick.java:339-411`; `ProductionEpochScheduler.java:109-159, 214-230`). With the current production divisor of 1, the source comment says a normal epoch completes on its boundary tick and is numerically equivalent to synchronous integration; that does not supply a stage-bound send barrier or bind a particular receiver to a particular ledger ID. Any live coordinator must wait for the actual production publication and then verify the receiver’s returned observation epoch and ID list.

No direct skeleton-to-skeleton message path was found in the Phase 10 production branch. No unpublished snapshot is exposed by the Phase 9/10 observation adapter. These are positive properties of the existing substrate API, not evidence that a Phase 10 send/receive episode currently runs.

## 6. Runtime activation, identity, lifecycle, and logging

- The actuator is registered (`FieldActuatorRegistry.java:69-83`) and lifecycle hooks are registered from `UTDMod` (`UTDMod.java:120-134`). Registration alone does not make it active.
- `marl_skeleton_controller_enabled=false` and `marl_skeleton_policy_mode=recovered` are defaults (`utd-mod-config.properties:127-136`). `MarlSkeletonConfig.load` defaults enabled to false and policy mode to recovered (`MarlSkeletonConfig.java:23-43`). Phase 10 config channels default on, but there is no bundled Phase 10 model resource or default model path (`Phase10ObservationConfig.java:7-35`; `Phase10PolicyModel.java:18-20`).
- Live entity UUIDs are used as controller keys and contribution source IDs. There is no production pairing/role assignment that creates distinct A and B task roles or persists the role across unload/restart. `Phase10StageRegistry` is a static in-memory map; entity unload removes its assignment, and server stop clears it (`MarlSkeletonService.java:117-137`).
- No production cue-anchor/spawn/assignment system was found for the private cue, fixed branch coordinates, or a two-entity experiment. `Phase10StageRegistry.Assignment` stores stage and destination only; its `set` API has no production caller.
- Model-load failures are caught broadly and converted to a null-policy Phase 10 controller (`MarlSkeletonService.java:63-75`); inference then returns HOLD (`MarlSkeletonController.java:444-448`). A live pilot needs a fail-fast preflight that proves the exact candidate hash and model ID loaded rather than silently proceeding with HOLD.
- The generic `Phase10ExecutionTracker` logs decisions, command acceptance, physical displacement, and timeout information (`Phase10ExecutionTracker.java:48-88, 91-151`), and is ticked by `UTDMod` (`UTDMod.java:129-134`). It does not consume contribution acceptance/publication evidence or advance stages. `recordTaskStage` and `recordTaskEpisode` only emit telemetry; no production caller wires them to a Phase 10 episode (`Phase10ExecutionTracker.java:145-151`).
- Entity unload cleanup exists, but assignment/episode recovery after chunk unload or server restart does not. There is no Phase 10 duplicate stage-transition guard or episode-level duplicate-send prevention because no coordinator owns those operations. Generic contribution cooldown is per entity and is not a stage idempotency key.

Two actual skeletons could be present in a world and the generic actuator can see them, but the audited runtime cannot assign them to a controlled reciprocal episode with separate private cues and verified physical branch completion.

## 7. Headless and production comparison

| Requirement | Headless Phase 10B bridge | Production Java/Minecraft |
|---|---|---|
| Six-stage coordinator | **PASS** — `Phase10Environment.stepStage` advances stages 0–5 and marks complete (`src/test/.../Phase10Environment.java:246-309`). | **FAIL** — stage constants/scheduler exist, but no production instantiation, registry assignment, or stage completion callback (`Phase10StageScheduler.java:7-76`; registry set only tests). |
| Two distinct agent identities | **PASS** — role-specific seed-derived UUIDs (`Phase10Environment.java:67-70`). | **PARTIAL** — entity UUID is available, but no A/B role pairing or assignment lifecycle. |
| Private cue handling | **PASS** — balanced evaluator-only bits set synthetic feature 14 for send stages (`Phase10Environment.java:67, 99, 303-308`). | **FAIL** — feature 14 is live target health; no separate private cue source, target anchor, or role-specific cue assignment. |
| Physical branch execution | **PASS, headless only** — action ID maps to discrete branch coordinates (`Phase10Environment.java:161-166, 254-269`). | **PARTIAL** — validated action requests can reach actual navigation/look/fire methods; no experiment branch destinations or cue-specific physical branch mapping (`VanillaSkeletonActionExecutor.java:18-64`). |
| Arrival verification | **PASS, simulated** — environment computes exact coordinate/action agreement (`Phase10Environment.java:254-263, 290-296`). | **PARTIAL** — tracker samples displacement/destination/timeout, but does not deliver stage evidence to a coordinator (`Phase10ExecutionTracker.java:91-131`). |
| Contribution submission | **PASS** — each sender creates a payload and calls `submit` (`Phase10Environment.java:229-235, 265-272`). | **FAIL for Phase 10 stage sends** — Phase 10 actuator branch does not invoke the contribution helper (`MarlSkeletonService.java:273-311`). Generic submit path exists. |
| Contribution acceptance | **PASS** — bridge records returned ledger IDs and acceptance. | **PARTIAL** — sink and ledger acceptance exist, but not connected to a Phase 10 stage transition. |
| Substrate integration | **PASS, direct headless lifecycle** — synthetic environment invokes `integrateAllSubstrateStates` (`Phase10Environment.java:176-186`). | **PASS as a general production service** — tick lifecycle drives `ProductionEpochScheduler`; not stage-coupled (`TensionServerTick.java:339-411`). |
| Epoch publication | **PASS, headless direct path** — verifies published epoch/state after explicit advancement. | **PASS as a general production service** — scheduler commits and publishes atomically (`ProductionEpochScheduler.java:214-230`). No Phase 10 contribution barrier. |
| Published-state observation | **PASS** — bridge uses the Phase 10 adapter and records epochs/IDs. | **PARTIAL** — adapters consume only published state/ledger correctly, but no receiver stage assignment waits for the specific sender contribution. |
| Corrected checkpoint loading | **PASS in Python/headless inference** — recovery evaluation uses the candidate JSON. | **NOT VERIFIED / not active** — files meet Java parser structure, but neither is configured or bundled; no Java candidate load occurred. |
| Receiver action execution | **PASS, simulated** — policy-selected action determines receiver branch. | **PARTIAL** — generic policy decision can dispatch to an entity; no production receiver stage or arrival-gated task result. |
| Reciprocal episode completion | **PASS, headless** — 32/32 FULL for both corrected candidates, with controls failing as reported. | **FAIL** — no production six-stage owner, end condition, or evidence aggregation. |

## 8. Minimum remaining work

### Blockers for any valid live reciprocal experiment

1. **Production six-stage coordinator and assignment ownership.** `Phase10StageScheduler.java:33-76` is not connected; `Phase10StageRegistry.set` has no production caller. Add a server-owned episode manager that binds two entity UUIDs, roles, stage, destinations, cue schedule, publication ID/epoch, and one-time stage transition state. Persist or deliberately fail/abort cleanly on unload, death, despawn, or restart. This is production code and lifecycle/state ownership.
2. **Private cue and task geometry.** `Phase2CombatFeatures.sample` uses actual target health (`Phase2CombatFeatures.java:21-45, 76`), but no production system creates two separate private cue targets or controlled branch/return destinations. Add a task harness/anchor configuration that exposes only the active agent’s cue in its observation and supplies stable, measurable destinations. This is experiment/runtime infrastructure plus observation-source wiring; do not pass evaluator labels into policy state.
3. **Arrival-gated send path.** `VanillaSkeletonActionExecutor` executes combat-relative commands; `Phase10ExecutionTracker.tick` only emits sampled telemetry and times out, with no scheduler callback (`VanillaSkeletonActionExecutor.java:18-64`; `Phase10ExecutionTracker.java:91-151`). Connect the measured target-reached outcome to the episode manager and prevent the next stage or send from advancing until the intended physical branch is reached or the trial fails.
4. **Stage-bound contribution submission and provenance barrier.** The Phase 10 branch skips `emitContribution` (`MarlSkeletonService.java:273-311`), although the generic sink is available. Add one idempotent contribution per successful sender stage with the sender UUID, expected category/magnitude, actual origin, returned ledger ID and submission status. Wait through production `ProductionEpochScheduler` publication; then require the receiver observation’s published epoch and exact ID before allowing its decision. This is the central causal substrate test.
5. **Candidate selection and fail-fast loading.** Neither candidate is the configured/bundled runtime model. Add a controlled model path/resource selection with expected SHA-256/model ID verification and a startup failure that blocks the pilot if the expected candidate does not load. Check the actual Java parser/inference outputs against frozen candidate observations before live use. No candidate was installed in this audit.

### Required before pilot

6. **Per-episode experimental provenance and controls.** Persist experiment ID, both UUIDs, candidate hash, cue assignment, stage decisions/probabilities, action command acceptance, position samples, contribution ID/source/origin, publication epoch, receiver observed IDs/epoch, stage outcomes, and terminal reason. Provide a substrate-disabled or spatial-reversal control that preserves cue/action scheduling while changing the causal substrate condition. Ensure normal FULL receiver observations cannot expose working/unpublished state.
7. **Entity and reset safety.** Define behavior for action timeout, entity unload/death, chunk unload, server restart, duplicate actuator invocation, duplicate contribution, and partial episode. Fail/abort rather than silently reassigning an agent or continuing with stale stage state.
8. **Targeted production-path tests and preflight.** Add tests around actual coordinator→registry→service→executor→arrival→sink→production epoch→receiver adapter wiring, plus a no-launch preflight that loads the exact candidate and validates the model hash and a small controlled action/observation trace. Existing unit tests cover contracts and headless logic, not this integration.

### Non-blocking after the first tightly controlled pilot

9. Larger seed counts, repeated runs across more independent checkpoints, multi-layout and publication-latency sweeps, expanded recovery statistics, and automation for artifact packaging. These matter for robustness claims but cannot substitute for blockers 1–8.

The minimum valid next step is further production integration and no-launch integration/preflight validation. It is not yet a live Minecraft experiment.

## 9. Tests and commands

**Tests executed during this audit: none.** No test, build, Java process, or Minecraft process was run; this was a static read-only audit, and starting a Java loader test would produce runtime/build artifacts outside the one-file allowance.

Tests inspected:

- `src/test/java/com/utdmod/marl/phase10/Phase10ContractTest.java:60-72` checks the 91-D adapter prefix/stage bits; `:75-92` tests the pure `Phase10StageScheduler`; `:95-106` tests synthetic inference; `:109-141` and `:143-162` test the headless Java environment and counterfactual observations. These do not instantiate the production coordinator because there is no production coordinator call path.
- `src/test/java/com/utdmod/marl/phase10/Phase10BridgeCli.java:19-75` and `Phase10Environment.java:61-100, 176-186, 246-309` define and run the headless bridge environment.

Read-only checks run: `pwd`, `git branch --show-current`, `git rev-parse HEAD`, `git status --short --branch`, direct `sha256sum` of both candidates, and `sha256sum -c` of the decision recovery manifest. No test command was executed.

## 10. Final live-pilot decision

**NO-GO.** The actual production pathway lacks stage ownership/assignment, private cue creation, arrival-gated progression, Phase 10 contribution emission, publication-to-receiver barriers, and candidate activation. The generic production substrate publication and observation facilities are promising components, but they do not make a complete reciprocal coordinator. Candidate format compatibility does not equal current runtime loading, and the headless bridge directly supplies experimental functions that the production path does not.

Do not launch or authorize live Minecraft testing from these headless results. The next legitimate action is production coordinator/model integration and targeted no-launch verification, followed by a separate readiness review.
