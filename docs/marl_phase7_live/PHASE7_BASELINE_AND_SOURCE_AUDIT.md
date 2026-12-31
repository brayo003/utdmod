# Phase 7 — Baseline and Source Audit

**Date:** 2026-12-31
**Repository:** `/home/lenovo/Git/new_world`
**Branch:** `defect-correction-baseline`
**HEAD:** `e53085c67f42781486e11a26072510215a1b7fcd` (matches authoritative GitHub HEAD)
**Remote:** `origin git@github.com:brayo003/utdmod.git`

## 1. Baseline

- The checkout was clean before Phase 7 evidence and scripts were created. The only new working-tree
  content associated with Phase 7 is the untracked `simulation_lab/marl_phase7_live/` directory and
  this `docs/marl_phase7_live/` report set. No commit, push, reset, clean, branch switch or historical
  evidence modification was performed.
- Environment inventory is recorded in
  `simulation_lab/marl_phase7_live/results/baseline_environment.txt`.
- Java 17.0.17 (`/usr/lib/jvm/java-17-openjdk-amd64`) was used for Gradle and dedicated servers;
  Java 25.0.1 is installed and is documented for the local Minecraft client launcher.
- Gradle 8.6, Minecraft 1.20.4, Fabric Loader 0.18.1, Fabric API 0.97.3+1.20.4.
- X11 display `:0`, `xdotool`, `xclip` and ImageMagick `import` are present. No Minecraft client
  window was open at the Phase 7 baseline check.

## 2. Build and frozen artifacts

- Fresh `./gradlew build` succeeded: **1782 tests, 0 failures, 0 errors, 0 skipped**
  (`results/unit_test_summary.txt`, log `results/build_phase7.log`).
- Newly built artifact: `build/libs/utdmod-1.4.0-road-ecology.jar`
  SHA-256 `c3de53ad3d07e12a7e04fda95318e795c572cf32fcc0cf4a1c3af887a0d645db`.
- The disposable Phase 7 server overlay JAR SHA-256 is
  `ae6080433fadb650d545e1cd6f7c0a8e7254bfc071fb958bd98f2da9025b6189`
  (`results/prepare_disposable_server.txt`).
- All **20** frozen Task D model checkpoints (10 seeds × RELAY/DECIDER) match the Phase 6E
  manifest before the Phase 7 cohort (`results/frozen_model_hashes_before.txt`). No model was
  retrained, edited or relabeled.
- Build artifacts are not byte-deterministic across clean Gradle rebuilds. Phase 7 therefore
  identifies code by Git HEAD + source hashes + recorded artifact hashes rather than claiming
  byte-identical JARs with Phase 6E.
- Existing installed/runtime JARs were hashed and left untouched at baseline:
  - `/home/lenovo/.minecraft/instances/utd/mods/utdmod-1.4.0-road-ecology.jar`
    `9677fb9de0483cb000351949f9f9ec66ce91a20e1ed2b7fc671ea2e364d37b2f`
  - `analysis/AWE_LIVE_VALIDATION/runtime/server/mods/utdmod-1.4.0-road-ecology.jar`
    `6ad72c459f84da58cc7f2bc472fbedcc68b6c93631da9761992641ecd9f2d88c`
  - `analysis/AWE_LIVE_VALIDATION/runtime/client_utd/mods/utdmod-1.4.0-road-ecology.jar`
    `6ad72c459f84da58cc7f2bc472fbedcc68b6c93631da9761992641ecd9f2d88c`
- Source hashes for every Task D, skeleton controller, Phase 2 policy, entity and command file
  audited for Phase 7 are in `results/phase7_source_hashes.txt`.

## 3. Task D (Arm A) source audit

**Runtime chain verified in source:**

- `UTDMod.onInitialize()` registers `TaskDCommands` and calls
  `TaskDLiveRuntime.registerLifecycle()`.
- `TaskDLiveRuntime` registers `END_WORLD_TICK` for `TaskDServerCoordinator.tick`, entity unload,
  world unload, `SERVER_STARTED` restart scan, and `SERVER_STOPPING` shutdown handling.
- `TaskDServerCoordinator.start` enforces configuration gates, experiment/condition identity,
  role validity, assigned positions, loaded candidate chunks, frozen model availability, and empty
  objective target blocks before arming the two real stone target blocks and recording
  `trial_initialized`.
- The production episode sequence is A0 producer pulses → `substrate_published` → A1 relay
  observation → frozen RELAY inference → relay contribution/publication → A2 receiver observation →
  frozen DECIDER inference → real Minecraft objective execution → outcome/cleanup.
- `TaskDObservationAdapter` reads the authoritative published `ChunkTensionData` and fails
  explicitly when a candidate chunk is unloaded; no hidden bit is included in the 10-D policy
  observation.
- `TaskDMinecraftObjective.execute` operates on real blocks with range/loaded/block-state checks,
  calls `ServerWorld.breakBlock`, reads back the resulting state and records before/after block
  identity. Reward combines actual decision correctness with `worldAction.executed()`.
- Contract geometry: `HUB=(0,0)`, `SITE_0=(-1,0)`, `SITE_1=(1,0)`,
  `RELAY_SITE_0=(10,0)`, `RELAY_DECIDER=(11,0)`, `RELAY_SITE_1=(12,0)`.
  Eight conditions are implemented, including the primary contrast `B_SHARED` vs
  `D_RELAY_WRONG`.
- `C_ABLATION` still emits contribution records with `applied=false`; `C_RELAY_CLEARED` uses an
  explicitly labelled `controlled_override` observation slice only for A2. Validation in the
  runner checks those contracts.

**Configuration audit note:** the bundled base `utd-mod-config.properties` does not explicitly
list the eight `marl_taskd_*` keys; `TaskDConfig.load` supplies safe fallback defaults (all
activation/telemetry flags `false`). The Phase 7 disposable/auxiliary overlays add all eight keys
explicitly. The `utdtaskd spawn` operator command is not itself gated by Task D config; the
`start`/scheduler path is gated by both `marl_taskd_enabled` and
`marl_taskd_task_activation_enabled`. This was observed in the configuration-isolation tests.

**Persistence/datafixer audit note:** Task D agent identity is persisted through custom NBT fields
on registered entity types (`TaskDRole`, `TaskDExperimentId`, `TaskDTrialId`,
`TaskDConditionId`, `TaskDModelIdentity`, assigned coordinates and completed operations). No
Task D datafixer registration was found in source. This does not affect same-version persistence
or restart recovery, which was exercised on real servers; cross-version save migration for Task D
fields is not implemented/tested and is recorded as a limitation rather than suppressed.

## 4. Skeleton controller (Arm B) source audit

- `MarlSkeletonActuator` is registered as a field actuator and calls
  `MarlSkeletonService.actuateChunk`; the service immediately returns `NO_CHANGE` when
  `marl_skeleton_controller_enabled=false`.
- In `phase2` mode, the service builds `Phase2MlpSkeletonPolicy` from bundled
  `phase2_B_seed2001.model.json`: schema `utd-minecraft-skeleton-phase2-full-obs-v1`,
  action schema `utd-minecraft-skeleton-action-v1`, 55-D observation (18 combat + substrate
  features + presence mask), hidden size 32, 7 actions.
- The historical Stage 5E `recovered` policy fails the compatibility/schema gate and can only
  emit HOLD/fallback; this is preserved as correct fail-closed behavior.
- Per-entity state is isolated by UUID in `MarlSkeletonController`; cooldown/fire cooldown and
  action validation are enforced by `SkeletonActionContract`.
- `VanillaSkeletonActionExecutor` implements actual Minecraft effects for
  APPROACH/RETREAT/REPOSITION/AIM/FIRE/EVADE on a real vanilla skeleton, subject to target,
  line-of-sight, bow, cooldown, navigation and vanilla-item-use suppression. It does not inject
  or clear targets or remove vanilla goals.
- **Observability caveat found in source:** `/utdmarl status` prints
  `controller.compatibility()` (the Phase 1 compatibility report) rather than
  `controller.phase2Compatibility()`. In `phase2` mode the status line can therefore show
  `compatible=false` from the unused Phase 1 branch while the Phase 2 policy is in fact
  compatible and infers decisions. This is a status-reporting defect, not a runtime blocking
  defect; Phase 7 reports the observed status alongside actual probe/decision telemetry and does
  not modify the frozen code.

## 5. Phase 6E reproducibility pre-audit

- Final Phase 6E run `20261231T013928Z`: exactly 80 raw trial JSONL files for 10 seeds × 8
  conditions; all 80 complete; no missing or duplicated seed-condition pairs; all CSV rows match
  raw outcomes; required event chains and causal ordering present; each trial had exactly one
  `action_executed` with `objective_completed=true` and `world_changed=true`.
- Independent statistics recomputed with `recalculate_stats.py` are stored in
  `results/phase6e_independent_statistics.json/.txt`.
- Raw Phase 6E files include pre-assignment `entity_spawned`/lifecycle events without `trial_id`;
  these are not mixed-trial contamination and were handled explicitly by filtering on trial ID.

## 6. Evidence classification

| Level | Status |
|-------|--------|
| Baseline/Git identity | ✓ Recorded |
| Build and unit tests | ✓ 1782 tests, 0 failures |
| Frozen model identity | ✓ 20/20 hashes matched |
| Task D source path audit | ✓ |
| Skeleton source path audit | ✓ (with status-observability caveat) |
| Phase 6E reproducibility audit | ✓ 80/80 raw trials independently checked |
| Implementation changes | None required at audit stage |

## 7. Evidence locations

- `simulation_lab/marl_phase7_live/results/baseline_environment.txt`
- `simulation_lab/marl_phase7_live/results/artifact_sha256.txt`
- `simulation_lab/marl_phase7_live/results/prepare_disposable_server.txt`
- `simulation_lab/marl_phase7_live/results/frozen_model_hashes_before.txt`
- `simulation_lab/marl_phase7_live/results/phase7_source_hashes.txt`
- `simulation_lab/marl_phase7_live/results/unit_test_summary.txt`
- `simulation_lab/marl_phase7_live/results/phase6e_independent_statistics.json`
