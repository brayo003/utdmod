# Phase 10 A–C implementation coherence audit

Date: 2027-01-01
Repository HEAD: `a2955c5a672e7e4de1a8033b38b9d6a551ae00bc` (detached; no branch switch)

## Phase A — initial audit

The required pre-source audit is present at `PHASE10_INITIAL_AUDIT.md`. It records the actual detached HEAD and dirty tree, existing Phase 8/9 pathways, substrate publication lifecycle, observation contract, model/checkpoint architecture, execution measurement defects, and mathSim distinction. The source edits in this work began after that file was created.

## Phase B — execution tracker repair

`Phase9ExecutionTracker.tick()` now retains measurements until the due-plus-grace deadline, processes a zero-grace due-tick sample before closing, and records current-sample navigation failure rather than a sticky state. A grace-boundary regression test was added. The full repository suite passed after this repair and later Phase 10 additions (1,815 tests, 0 failures).

Remaining limit: this verifies tracker lifecycle logic and test seams. It does not validate live skeleton movement or destination navigation in Minecraft.

## Phase C — Phase 10 production path

Implemented and verified:

- `phase10` configuration dispatch and a separate Phase 10 controller/policy slot.
- 91-D observation adapter preserving Phase 9 features 0–84 bit-for-bit and adding six one-hot public stage indicators 85–90.
- Separate schema-gated float64 tanh/softmax model implementation and action IDs 0–6.
- Phase 10 mode calls learned inference directly; it does not evaluate or apply Phase 8 deterministic coordination.
- Per-UUID stage registry, public stage context, telemetry and repeated physical measurement tracker.
- The controller samples via the published Phase 9 observation adapter and routes selected actions to `VanillaSkeletonActionExecutor`.

Not coherent end-to-end yet:

- `Phase10StageScheduler` and `Phase10StageRegistry` are not wired together as one authoritative live episode coordinator. The registry provides eligibility and evaluator destination coordinates, but no production system advances a complete six-stage episode from measured execution through accepted contribution, processed ledger entry, publication, verified receiver observation, then the next stage.
- `Phase10StageScheduler.StageEvidence` is tested in isolation and does not currently bind sender UUID, immutable contribution ID, or a set of observed IDs to the exact execution. The tested Java headless bridge has its own discrete stage loop and does not exercise the live stage registry/controller loop.
- There is no Phase 10 command/harness that spawns and configures the two mobile skeletons and their task-anchor skeletons, sets health cues, positions anchors, waits on publication barriers, and writes six-stage live session evidence.
- No bundled Phase 10 checkpoint is installed at the production resource path. The trained checkpoints remain separate evidence artifacts; both runs failed the B→A gate.
- No live arena or Minecraft world was created. Consequently sunlight protection, skeleton anchor stationary/invulnerable/observable behavior, navigation, corridor geometry, chunk origins, and sink acceptance at physical arrival are not physically verified.

## Headless bridge boundary

`Phase10BridgeCli` and test `Phase10Environment` are labelled headless. The environment calls the production Java `SkeletonContributionService.submit()`/`SubstrateEventSink`, integrates `ChunkTensionData`, constructs observations with the production Phase 9 published adapter, and provides an independent cue per role. Its branch movements are discrete state transitions, not measured Minecraft execution. Its complete-episode score was corrected to require each sender cue/action, physical branch, accepted and published contribution, receiver branch, and B return.

## Decision

A–C are not all complete as the requested live architecture. The contracts and learned-only production inference path exist, and the headless substrate path is useful for training and causal checks. The production reciprocal stage coordinator and physical live harness are still missing. More importantly, both independent 30k/60k PPO attempts and the held-out checkpoint checks failed the B→A criterion. Per the execution order, no live world or live episode was started. The sunlight-safe skeleton-only arena requirement remains an untested live setup constraint, not a result.
