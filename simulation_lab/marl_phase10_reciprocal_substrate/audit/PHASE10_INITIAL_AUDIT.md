# Phase 10 Initial Audit — Reciprocal Substrate Relay (Pre-Change Baseline)

Audit date: 2027-01-01  
Repository: `/home/lenovo/Git/new_world`  
Branch: `defect-correction-baseline`  
HEAD: `a2955c5a672e7e4de1a8033b38b9d6a551ae00bc` (`Add Phase 9 emergent substrate implementation, tests, and simulation lab files`)  
Working tree at audit time: clean (`git status --short` produced no entries).

This audit was completed **before any Phase 10 source-code modification**. It records the actual inspected implementation, not documentation claims alone. The only artifact written so far is this audit and its parent evidence directory.

## 1. Current architecture

- The mod is a Fabric 1.20.4 Minecraft mod. MARL skeleton control is opt-in and disabled by default.
- `MarlSkeletonConfig` supports only three policy modes:
  - `recovered` (historical fail-closed mode),
  - `phase2` (ordinary combat policy),
  - `phase9` (published-substrate learned policy).
- `MarlSkeletonService` selects and constructs the controller from `MarlSkeletonConfig.policyMode`. `MarlSkeletonService.actuateChunk()` is invoked for interpreted loaded chunks, gathers living `minecraft:skeleton` entities in the chunk, sorts by UUID, and iterates up to `maxEntitiesPerChunk`.
- For Phase 9 entities, `actuateChunk()`:
  1. reads `mob.getTarget()`, line of sight, bow state, navigation state and item-use state;
  2. constructs a `SkeletonActionContext`;
  3. emits periodic `SkeletonContributionService.maybeContribute(...)` state-derived contributions;
  4. evaluates `SkeletonCoordinationLayer` on published data (recording only; Phase 9 explicitly ignores deterministic override);
  5. samples `Phase2CombatFeatures` (18-D ordinary features);
  6. samples `Phase9ObservationAdapter` to build the 85-D published observation;
  7. records a decision ID and calls `MarlSkeletonController.decidePhase9(...)`;
  8. when `DecisionStatus.APPLIED`, calls `VanillaSkeletonActionExecutor.apply(...)`;
  9. records `COMMAND_ACCEPTED` plus pending fixed-interval physical execution tracking through `Phase9ExecutionTracker`.
- Global substrate state lives in `ChunkTensionData`. Production integration/publication is epoch-sliced through `ProductionEpochScheduler`; the scheduler calls `advanceSkeletonContributions` at each 5-tick boundary, integrates candidate chunks, and atomically publishes only after a successful commit via `publishEpochSnapshotFromScheduler`.
- Published reads use `getPublishedSubstrateView()`, `getPublishedEpochId()`, `getPublishedTick()`, and `getPublishedSkeletonContributions(pos)`. `PublishedEpoch` is currently epoch `0` until the first publish.
- Contribution events flow through `SubstrateEventSink.apply()` using `SkeletonContributionProtocol` per-UUID source IDs and immutable `SkeletonContributionPayload` objects.

There is currently **no Phase 10 mode, observation contract, model, controller, stage scheduler, contribution-at-arrival checkpoint, publication barrier, reciprocal headless environment, or Phase 10 world/evidence**.

## 2. Existing reusable classes and interfaces

Reusable without changing Phase 8/9 semantics:

- `SubstrateEventSink` and `SubstrateEventSink.ApplyResult`: authoritative validation/application, source rate limiting, impulse injection, ledger acceptance and ledger ID return.
- `SkeletonContributionProtocol`: per-UUID source registration and event identifiers.
- `SkeletonContributionPayload` / `SkeletonContribution`: immutable provenance fields (`contributorId`, `contributorType`, `kind`, origin chunk, chunk, created/expiry ticks, magnitude, publication epoch, propagated tick, hop, status).
- `SkeletonContributionLedger`: working vs atomically published map, expiry/decay/cardinal propagation, published-only queries.
- `ChunkTensionData`: substrate integration, published snapshot access, ledger publication, `advanceSkeletonContributions`.
- `ProductionEpochScheduler`: actual epoch cadence and atomic publication.
- `Phase9ObservationAdapter`: published-only 85-D assembly; first 18 ordinary + 32 published substrate + 5 presence + 30 UTD/ledger channels. It excludes the receiver's own contribution ID and rejects pre-publication sampling.
- `Phase9ObservationContract`: frozen 85-D offsets, 5 spatial block order (`SELF,N,S,W,E`), 6 UTD features per block, action schema linkage.
- `Phase9PolicyModel` / `Phase9MlpSkeletonPolicy` / `Phase9Inference`: float64 tanh hidden layer and softmax 7-action policy, separate model schema/checkpoint namespace, JSON serialization and bundled resource loading.
- `MarlSkeletonController`: per-UUID controller state, Phase 9 learned decision path that explicitly never applies deterministic coordination overrides.
- `SkeletonCoordinationLayer` / `CoordinationEvaluation`: Phase 8 deterministic coordination, independently switchable, using published ledger/substrate only.
- `Phase2CombatFeatures` / `Phase2Observation`: ordinary 18-D features including target presence, distance, relative position, LOS, navigation, target health fraction, aim/forward orientation.
- `VanillaSkeletonActionExecutor`: existing action mapping for IDs 0–6. APPROACH navigates to current target; RETREAT navigates 8 blocks horizontally away from target. No changes planned to action IDs/semantics.
- `Phase9Environment` and `Phase9BridgeCli`: Java-authoritative headless JSON-lines bridge pattern using production substrate/contribution/ledger/observation classes; Python only trains/evaluates.
- `Phase9ExecutionTracker`: telemetry/lifecycle skeleton to repair/extend under Phase 10, not to silently rely on for final Stage/destination outcomes.
- `MarlSkeletonService` / `MarlSkeletonConfig` / `MarlSkeletonController`: integration points for adding a separate `phase10` path while preserving existing modes.

## 3. Actual contribution and publication lifecycle

1. In the live Phase 9 path, `MarlSkeletonService.emitContribution` calls `SkeletonContributionService.maybeContribute` on every interpreted-chunk actuation when contribution is enabled.
2. `maybeContribute` derives one of the existing `ContributionKind` values from skeleton state (target presence/LOS/health/prior target and action engagement), computes category-dependent magnitude, cooldown, TTL, and **current entity chunk**.
3. `SkeletonContributionService.submit`:
   - registers the per-UUID source ID if absent;
   - computes bounded disturbance through `SkeletonContributionConfig.disturbanceMagnitude`;
   - builds a `SubstrateEvent` targeting the skeleton's current chunk and containing the `SkeletonContributionPayload`;
   - calls `SubstrateEventSink.apply()`.
4. `SubstrateEventSink.apply` validates event schema/source/rate limit/thread/dimension, adds modal aspect inputs if modal enabled, adds instantaneous disturbance impulse when positive, and calls `ChunkTensionData.getSkeletonContributionLedger().accept(...)`, returning the assigned ledger ID.
5. `ProductionEpochScheduler.onBoundary` calls `ChunkTensionData.advanceSkeletonContributions(...)` at the integration boundary. `SkeletonContributionLedger.advance` expires stale/decayed entries and optionally creates cardinal neighbor propagation entries (hop-limited, decayed, loaded-only).
6. The scheduler stages integration candidates, commits the epoch, then `publishEpochSnapshotFromScheduler` atomically replaces the published substrate snapshot and calls `SkeletonContributionLedger.publish(epochId, tick)`.
7. Published ledger entries carry the publication epoch and status `PUBLISHED`. `Phase9ObservationAdapter` only reads published snapshots/entries.

Consequence for Phase 10: the existing periodic emission is not sufficient. Phase 10 needs a dedicated checkpoint contribution submission triggered only after measured physical destination arrival, with fixed category/magnitude for all sender outcomes and the actual destination chunk as origin.

## 4. How published observations are assembled

- `Phase2CombatFeatures.sample` supplies the 18-D ordinary feature vector. It includes target health fraction (`feature 14` in the Phase 9 bridge and ordinary contract), relative target position, LOS, navigation and orientation. The private anchor cue can therefore be represented solely through ordinary target-health fraction for the active agent.
- `Phase9ObservationAdapter.sample`:
  - requires `data.getPublishedEpochId() > 0`;
  - uses `getPublishedSubstrateView()` (never working substrate);
  - reuses `MinecraftObservationAdapter` for the published 32-D base slice and presence mask;
  - for each spatial block `SELF,N,S,W,E`, reads published substrate `activation`/`memory`;
  - if the ledger channel is enabled, reads only `getPublishedSkeletonContributions(cpos)`, filters `published`, valid `epochId <= publishedEpoch`, non-stale, and excludes entries contributed by the receiver UUID;
  - sums published magnitudes by category into 4 ledger channels;
  - rejects non-finite values;
  - stores `publishedEpochId`, `publishedTick`, sampled tick, chunk/entity pose, channels, receiver ID, and observed contribution IDs.
- Feature layout is exactly 85-D:
  - `0..17`: ordinary 18-D,
  - `18..49`: 32-D published substrate slice,
  - `50..54`: presence,
  - `55..84`: 5 blocks × 6 Phase 9 UTD/ledger features.
- Phase 9 channel flags are `FULL`, `ORDINARY_ONLY`, `LEDGER_ONLY`, `SUBSTRATE_ONLY`; they gate ordinary and substrate/ledger feature population. There is no Phase 10 stage-indicator extension yet.
- Current Phase 9 headless `SPATIALLY_SCRAMBLED` and `SPATIAL_REVERSAL` are implemented as transforms over the published spatial block layout inside `Phase9Environment`, preserving ordinary features. Phase 10 needs equivalent fixed controls on the 91-D observation without altering first-85 semantics.

## 5. How learned decisions become Minecraft commands

- `MarlSkeletonController.decidePhase9` validates policy compatibility, observation presence/schema/published epoch/finiteness, and action context.
- It calls the injected learned `Phase9SkeletonPolicy.decide(observation, tick)`.
- It records the learned action, raw probabilities, policy ID, observation epoch, coordination evaluation metadata, and observed contribution IDs.
- Phase 9 **never lets deterministic coordination override the learned action**; `coordinationApplied` stays false and the reason records `PHASE9_DETERMINISTIC_OVERRIDE_DISABLED`.
- If applied, `VanillaSkeletonActionExecutor.apply` issues the actual vanilla navigation/look/shoot command:
  - APPROACH → `mob.getNavigation().startMovingTo(target, 1.0)`;
  - RETREAT → move to point 8 blocks horizontally away from target;
  - REPOSITION/EVADE → lateral/angular displacement;
  - AIM → look control; FIRE → shoot if holding bow;
  - HOLD → accepted no-op.
- Command acceptance is recorded by `Phase9ExecutionTracker.recordCommand`, separately from measured physical response. `MarlSkeletonService` does **not** claim physical execution from command acceptance; it schedules later physical measurement.

## 6. Existing execution measurement limitations

`Phase9ExecutionTracker`:

- Defines `DECISION_SELECTED`, `COMMAND_ACCEPTED`, `PHYSICAL_RESPONSE_OBSERVED`, `PHYSICAL_RESPONSE_BLOCKED`, `NO_PHYSICAL_RESPONSE`, `ACTION_TIMEOUT`, `TASK_OUTCOME_RECORDED`.
- Measures initial pose at command time and samples pending commands inside `tick(server, tick)` using `Phase9TaskConfig.executionIntervalTicks` and `executionGraceTicks`.
- Classifies movement from displacement ≥0.25 blocks, collision/immobilization as blocked, zero displacement without evidence as no response, AIM from orientation delta, FIRE from target damage/projectile/alignment.
- Records target health before/after and attack/projectile evidence for FIRE.
- Writes task zone outcome only at one-shot task event, not a multi-stage reciprocal destination lifecycle.
- Existing live harness in Phase 9 used `NoAI:1b` skeletons in its main sessions (probe `noai=false` existed separately). Phase 10 primary explicitly requires mobile normal-ticking skeletons and must not reuse `NoAI:1b` for primary evidence.

Limitations:

- A single scheduled due tick classifies the whole command, not repeated physical samples with post-10-tick and every-5-tick cadence.
- There is no destination-pad detection, 1.5-block arrival check, 100-tick movement-stage timeout, per-stage unique ID linkage (`episode_id`, `round_id`, `stage_id`), arrival-triggered contribution result, or stage/episode outcome lifecycle.
- The Phase 9 telemetry was designed for one sender action and one receiver action (two-turn episode), not six reciprocal stages with returns.
- Task zone success only measures one radius around a fixed point, not whose turn/stage/destination pad is correct.

## 7. Known defects requiring correction

1. **Execution grace-period bug (confirmed):** in `Phase9ExecutionTracker.tick`, a `Pending` entry is moved to `due` and removed from the pending list as soon as `tick >= p.dueTick`. `complete(p, tick)` then checks `if (tick > p.dueTick + executionGraceTicks)`. Because the entry is always passed at the first tick `>= dueTick`, the grace-deadline branch is effectively unreachable under normal ticking. Correct behavior must retain the pending entry through its due tick and grace window or explicitly sample until deadline, while still allowing delayed response and entity-unavailable handling.
2. **Sticky navigation failure:** `sawNavigationFailure` becomes true whenever navigation is idle during a pending sample and never clears. Idle navigation at an early sample can spuriously classify a later successfully moving command as navigation failure/blocked. Need time-bounded/delayed evidence or explicit state handling.
3. **Navigation ownership/blocking interaction:** `SkeletonActionContext` sets `vanillaOwnsNav` when navigation is not idle. The executor never clears vanilla goals; in live play vanilla skeleton AI may own navigation, potentially suppressing learned movement. Phase 10 needs a Phase 10-specific anchor/combat configuration that disables competing combat goals while preserving mobile ticking and navigation, not `NoAI:1b`.
4. **Contribution timing/category:** current contributions are periodic and category/magnitude depend on skeleton state and engagement. Phase 10 requires fixed-category/magnitude contributions at verified arrival only, with actual destination origin and no hidden data.
5. **Ledger propagation locality:** default propagation adds neighbor copies, which may blur the physical origin chunk needed for the primary reciprocal relay. Phase 10 primary should explicitly disable cardinal ledger propagation if required while keeping substrate processing/transport operational; secondary experiment re-enables normal propagation and records hops/decay/provenance without changing UTD equations.
6. **Phase 9 bridge is one-way/two-turn:** `Phase9Environment` maps A's approach/retreat to chunk ±X, submits a single contribution only if moved, then computes B's response and rewards. It lacks independent A/B cues, return stages, fixed destination pads, publication barrier, repeated execution lifecycle, and B→A second transfer.
7. **Spatial transformations in Phase 9 bridge:** scrambling/reversal are implemented as in-memory transforms over observation features, not as a reusable Phase 10 published-channel/control mechanism with explicit epoch/provenance verification. A Phase 10 implementation must preserve ordinary equality during counterfactuals and document control transforms.
8. **Initial published epoch:** `Phase9ObservationAdapter` rejects epoch 0. Any Phase 10 live/headless receiver gating must explicitly await a published epoch after sender acceptance/processing and record actual epoch/tick; it must never fall back to working state.
9. **No Phase 10 action/stage eligibility scheduler:** scheduler must control only public stage context/eligibility, not action selection or receiver inference from sender state.

## 8. Existing test coverage

- 242 test files exist under `src/test/java`.
- Prior verified baseline at HEAD `a2955c5`: 1806 tests passed, 0 failures/errors/skips, including 16 Phase 9 tests (per committed Phase 9 evidence/report).
- Phase 9 test files:
  - `Phase9ObservationCausalTest.java`: 85-D contract/offsets, channel labels, unpublished-state refusal, published-only causal changes, scrambling/reversal/controls, contribution filtering/provenance, etc.
  - `Phase9ModelInferenceTest.java`: model schema/parity, finite checks, bundled model loading, compatibility checks, inference behavior.
  - `Phase9ControllerAndExecutionTest.java`: learned-only Phase 9 decision (deterministic coordination override disabled), fail-closed errors, physical-state classification, telemetry linkage, unique decision/execution IDs, task config parsing.
  - `Phase9BridgeCli.java` / `Phase9Environment.java`: headless Java bridge implementation tested through evaluation/parity scripts.
- Relevant existing tests include `SkeletonContributionTest`, `SubstrateEventContractTest`, `SubstrateSourceRegistryTest`, tension/substrate tests and other MARL Phase 8 tests.
- Missing Phase 10 tests: 91-D contract/first-85 preservation, stage indicators, private-cue isolation, no receiver sender-action access, no direct messaging, Phase 10 learned-only controller/mode, Phase 8 override disabled/selectable baseline, arrival contribution provenance/fixed category/magnitude, publication barrier, epoch consistency, expiry/decay/scramble/reversal, counterfactual ordinary-feature equality and both-direction causality, execution grace/repeated sampling/timeout/blocked/destination, unique linkage across six stages, complete reciprocal outcome and failure retention, Phase 8/9 regression under new code.

## 9. Existing Phase 8/9 preservation state

Preserved and inspected without modification:

- Phase 8 evidence directory: `simulation_lab/marl_phase8_skeleton_live/` — 134 files, 26 MB. Tree digest (SHA-256 of sorted per-file SHA-256 lines): `f7bb964f0ba150436e56ead29b406ae177c5c26ff9f006fa4d9a7a987d32255c`.
- Phase 9 evidence directory: `simulation_lab/marl_phase9_emergent_substrate/` — 214 files, 55 MB. Tree digest: `435b9c4b39d993c645935b4a1fa85d2ec1794da656e00e716db83d472739d920`.
- Phase 8 implementation includes `SkeletonCoordinationLayer`, coordination config/threshold, telemetry and live harness/results; remains selectable as a separately labelled baseline only.
- Phase 9 implementation includes `src/main/java/com/utdmod/marl/phase9/`, bundled model resource `src/main/resources/com/utdmod/marl/phase9/phase9_primary.model.json`, tests and evidence. Its model/checkpoint hashes:
  - `phase9_primary.model.json`: `62af7fb78f90ef8460d1401ed40cdd8178d1e719424ca1e70d8044a21b3ef646`
  - `phase9_shared_latest.model.json`: same digest.
- Current built artifact: `build/libs/utdmod-1.4.0-road-ecology.jar`, SHA-256 `02a8238eed7793e7fd63f2342d3465036d57738db99d85dd67ef0efad4150b3c`.
- Existing Minecraft worlds under `analysis/AWE_LIVE_VALIDATION/runtime/server/` include Phase 8 and multiple Phase 9 worlds; all remain present. Current runtime `server.properties` points at `world_phase9_final2_disabled_20270101` with seed `20270110`. Phase 10 must use a new `world_phase10_reciprocal_20270101` and must not reset/delete any existing world.
- No Fabric/Minecraft processes were running at audit time.
- Phase 10 evidence will live exclusively under `simulation_lab/marl_phase10_reciprocal_substrate/` with separate model/checkpoint namespace; Phase 8/9 code semantics must not be altered merely for Phase 10.

## 10. Proposed Phase 10 integration points

- **Config/mode:** add a separate `MarlSkeletonConfig.MODE_PHASE10 = "phase10"` and Phase 10 config class/properties; leave `phase2`, `phase9`, `recovered` behavior unchanged. Primary Phase 10 disables deterministic coordination override; Phase 8 remains selectable only as an explicit baseline outside primary results.
- **Observation contract/adapter:** create Phase 10 classes (e.g. `com.utdmod.marl.phase10`) with schema `utd-minecraft-skeleton-phase10-reciprocal-obs-v1` and 91-D layout = exact 85 Phase 9 features in indices `0..84` + six public stage one-hot indicators in `85..90` for the six stages. Reuse/refactor published-only sampling so first-85 semantics are testable byte-for-byte/`double`-for-`double`; stage indicators must contain no cue values or sender actions.
- **Model/policy:** separate Phase 10 model schema (`utd-marl-phase10-model-v1` proposed), bundled/loadable checkpoint path, float64 tanh MLP and softmax 7 actions, shared parameters, separate A/B UUID identities. New controller path `decidePhase10` preserving fail-closed checks and disabling deterministic override; no rule maps ledger value/salience/spatial block/cue to action.
- **Execution tracker:** first repair `Phase9ExecutionTracker` pending/grace and sticky navigation behavior in a backward-compatible way, add regression tests for delayed response, blocked response, timeout, entity unavailability. Then implement a Phase 10 execution tracker (or extended tracker with separate IDs/lifecycle) for `episode_id`, `round_id`, `stage_id`, `decision_id`, `execution_id`, `contribution_id`; sampling at decision pose, +10 ticks, then every 5 ticks, max 100 ticks per movement stage, 1.5-block arrival radius; distinct lifecycle states including `STAGE_TARGET_REACHED`, `TASK_STAGE_OUTCOME_RECORDED`, `TASK_EPISODE_OUTCOME_RECORDED`.
- **Stage scheduler:** dedicated Phase 10 scheduler controlling only public stage context and active-agent eligibility across `A_PRIVATE_SEND → A_RETURN → B_RECEIVE_A → B_RETURN → B_PRIVATE_SEND → A_RECEIVE_B`. It must not read sender action/cue for reader behavior or recommend actions. Explicit publication barrier gates receiver eligibility on sender contribution accepted, processed, published, observation built from published epoch, and epoch/provenance verified.
- **Contribution-at-arrival:** add Phase 10 fixed-category/magnitude checkpoint submission through existing `SkeletonContributionService.submit`/`SubstrateEventSink.apply` path using actual entity UUID and destination chunk. Payload contains no hidden bit/destination label/requested action/receiver action/expected response. Record acceptance, publication epoch, hop, provenance; never write directly to published data/ledger.
- **Controls/propagation:** Phase 10 primary explicitly configures cardinal ledger propagation off if needed to preserve origin locality (still using normal substrate processing/transport); secondary enables normal propagation unchanged. Ablation/reversal/scramble transforms apply to published substrate/ledger observation channels only while preserving ordinary features and fixed model/layout/cues/seeds.
- **Anchors/world:** create stationary, invulnerable living task anchors observed through ordinary `Phase2CombatFeatures` target-health fraction (0.20/0.90 private, 0.60 neutral), with A anchor north and B anchor east; disable competing vanilla combat behaviour only in Phase 10-specific configuration while retaining ordinary ticking/navigation (never `NoAI:1b`). Build `world_phase10_reciprocal_20270101` cross arena at specified coordinates, 3-high stone walls, offset chokepoints, flat continuous floor, four pads/chunks.
- **Headless Java bridge:** extend with a separate Phase 10 environment/CLI using production Java substrate/integration/sink/ledger/publication/observation/eligibility/provenance/reward code, full six-stage episodes, balanced A/B bits, layouts/rotations/translations/mirrors/obstacles/corridor/distance/delays/persistence variations. Discrete branch/return transitions are clearly labelled headless simulation and not physical Minecraft evidence. Python performs PPO/training/eval orchestration only.
- **Live integration:** new Phase 10 orchestration/world script using new disposable world, same JAR hash on server/client, mobile skeletons, stage telemetry and evaluator-only bits, pilot ≥5 complete episodes then principal conditions FULL/SUBSTRATE_DISABLED/SPATIALLY_SCRAMBLED with 20–40 episodes each, all failures retained.
- **Evidence/analysis/tests:** create full required tree under `simulation_lab/marl_phase10_reciprocal_substrate/`; add unit/integration/regression tests for all Phase 10 requirements; build manifest with commit/worktree/JAR/config/model/seeds/layout/UUIDs/times/modes/schema/epochs/raw paths/checksums; produce independent analysis and 15-section final report. Leave changes uncommitted on current branch.

## 11. Risks of direct-information leakage

- **Private cue leakage into substrate/payload:** hidden bit must never be written to contribution kind/magnitude/timestamp fields beyond fixed sender settings, ledger metadata, stage indicators, telemetry visible to agents, or a shared Java object. Only physical origin chunk may differ between sender outcomes. Evaluator metadata must be separated from policy-visible observations.
- **Receiver access to sender action/state:** stage scheduler or bridge must not pass sender action/branch/requested action/cue to receiver policy or observation builder. Receiver observation must be sampled only from published substrate/ledger plus receiver's own ordinary features and public stage context.
- **Direct agent-to-agent channel:** no shared player target, shared private object, direct UUID-to-UUID message, custom packet, or side table passed into receiver policy. A and B must have separate identities/positions/decisions/contributions; only the authoritative substrate/ledger publication is shared.
- **Working-state read/bypass:** must not read working `ChunkTensionData` or working ledger for receiver decisions; must not inject artificial ledger entries or call publish directly; must not bypass `SubstrateEventSink.apply()`.
- **Stage-indicator smuggling:** six stage bits must be purely one-hot public stage labels, not values encoding cue/action/sender outcome. Validate stage context is public/identical across paired counterfactual receivers where required.
- **Counterfactual intervention scope:** evaluation may force only sender branch; never force receiver action. Programmatically assert receiver ordinary features are identical across paired sender branch trials.
- **Propagation blurring origin:** if cardinal propagation is enabled in primary, neighbor copies could make spatial origin less direct; primary should disable neighbor propagation if needed and measure it explicitly. Secondary propagation-on results must remain separately labelled.
- **Telemetry/log leakage in live harness:** evaluator-only metadata and agent-visible telemetry should be separated; logs must not be used as an input channel by controllers.

## 12. Risks of training/evaluation leakage

- **Model/observation mismatch:** Phase 10 must use a new schema/model/checkpoint; cannot reuse Phase 9 85-D checkpoint as if 91-D. First 85 features must be verified identical in semantics and ordering. Mixed schema checkpoints must be rejected.
- **Deterministic mappings:** no hand-coded rule from contribution category/ledger value/salience/spatial block/hidden cue to action. Phase 8 deterministic coordination must be disabled in primary Phase 10 and only selectable/labelled as baseline; tests must prove learned-only inference and override disablement.
- **Training task shortcut:** balanced A/B bits, all four joint combinations, random UUID/role assignments, layout rotations/translations/mirrors/obstacles/corridor/distance, variable publication delays/persistence and different seeds must prevent memorizing fixed coordinates/blocks/roles. Stage indicators must not encode hidden bits. Avoid training/eval seed overlap and document seeds.
- **Headless-vs-live conflation:** headless discrete spatial transitions are not Minecraft physical execution. Never present headless success as live evidence; report separately. Live must prove mobile skeletons under normal ticking (no `NoAI:1b` for primary), actual target acquisition, APPROACH/RETREAT movement, corridor navigation, arrival, sink acceptance, publication and both physical receiver responses.
- **Evaluation selection/denominator bias:** pre-register acceptance gates (≥85% each direction FULL/SUBSTRATE_ONLY; controls ≤60%; reversal reverses; counterfactuals alter response; live ≥80% physical each direction FULL and both pads reached, controls materially worse). Retain all failed/incomplete episodes in denominators; do not drop failures or weaken task after seeing results. Preserve failed runs/checkpoints.
- **Control interpretation:** FULL vs SUBSTRATE_ONLY distinction is essential. If SUBSTRATE_ONLY fails while FULL succeeds, do not claim the evolving substrate itself is the learned channel. Spatial reversal/scramble/frozen/expiry/propagation controls must be paired with fixed model/layout/cues/seeds and reported honestly.
- **Epoch/delay fidelity:** requested delays may not equal observed publication/receiver delays. Record actual published epoch/tick, observation epoch, contribution acceptance/publication epoch, hop count and expiry; assert no pre-publication observation. Don't manufacture delays by manipulating chemistry equations.
- **Scalar scoring shortcut:** complete reciprocal episode success requires both directions and all stages; partial A→B or B→A must be reported separately and not counted as full success. Collective live success requires measured outcomes for both agents, not command acceptance only.
- **Anchor/config side effects:** Phase 10-specific anchor invulnerability/stationarity and disabling competing vanilla combat must not silently change ordinary feature semantics or core UTD equations; validate health fractions are observed as intended and preserve entity ticking/navigation. Do not use `NoAI:1b` for primary.
- **Evidence integrity:** use unique experiment/episode/round/stage/decision/execution/contribution IDs, keep raw per-episode telemetry, record git commit/worktree/JAR/config/model seeds/layout/UUIDs/times/modes/epochs/checksums, preserve Phase 8/9 evidence untouched, and keep all Phase 10 changes uncommitted on `defect-correction-baseline`.

## Pre-change gate

The audit is complete as of this document. No Phase 10 source code has been modified. Phase B engineering work may begin after confirming this audit file exists and is complete.
