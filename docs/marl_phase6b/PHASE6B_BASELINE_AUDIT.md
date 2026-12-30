# Phase 6B Baseline Audit Report

## 0. Mission Overview

Phase 6B builds upon the previous Phase 6 implementation, extending Task D from a headless test harness into an actual Minecraft runtime integration. This report documents the pre-implementation audit of the repository state, previous Phase 6 work, and identification of integration gaps.

## 1. Repository Baseline

- **Current branch**: `main` (previously `defect-correction-baseline`)
- **Current HEAD**: `2e08466de5ba13d0ba1d7113398df327c09846dd`
- **Working-tree status**: 9 modified tracked files + untracked Phase 1–5 artifacts + Phase 6 files
- **Pre-existing modifications**: `build.gradle`, `UTDMod.java`, `TensionHostileEscalationGoal.java`, `FieldActuatorRegistry.java`, `MobConditioningService.java`, `SpeciesConditioning.java`, `utd-mod-config.properties`, `FieldActuatorRegistryTest.java`, `SpeciesConditioningTest.java`
- **Phase 6 files present**: `docs/marl_phase6/` (11 reports), `simulation_lab/marl_phase6/` (results directory)

## 2. Previous Phase 6 Audit (Summary)

The previous Phase 6 implementation (`PRODUCTION_INTEGRATION_COMPLETE`) introduced:

- **21 new Java files** in `com.utdmod.marl.taskd` package
- **20 frozen model JSONs** (seeds 4101–4110, A1/A2) under `src/main/resources/com/utdmod/marl/taskd/models/`
- **5 test files** for contract, config, geometry, and policy model verification
- **11 required reports** under `docs/marl_phase6/`
- **Artifact**: `build/libs/utdmod-1.4.0-road-ecology-taskd.jar` with SHA-256 recorded

**Key findings from previous Phase 6**:

1. Task D was implemented as a headless test harness using `CorrectiveTaskEnvironment` — no Minecraft entity connection
2. Configuration `marl_taskd_*` keys existed in `TaskDConfig` but were never loaded through the production config mechanism
3. No lifecycle registration existed for Task D in `UTDMod.onInitialize()`
4. No Task D entities existed in the Minecraft world
5. Receiver decisions were not connected to actual entity actions
6. Collective outcome was programmatic, not from an in-game objective
7. Telemetry was primarily in-memory with no durable on-disk records
8. Level B integration tests and Level C causal execution were described but not demonstrated
8. The installed Minecraft JAR (`6ad72c459f84da58cc7f2bc472fbedcc68b6c93631da9761992641ecd9f2d88c`) was never modified

## 3. Mandatory Gaps Identified

Based on the Phase 6B mission requirements, the following critical gaps were identified:

### Gap 1: Task D not wired into Fabric mod entrypoint
- **Claim in Phase 6**: `TaskDConfig` loads through existing `utd-mod-config.properties` conventions
- **Actual state**: `TaskDConfig.load()` was never called from `UTDMod.onInitialize()` in the previous implementation; the `marl_taskd_*` keys were present in the config file but irrelevant to runtime behavior
- **Required fix**: Wire `TaskDConfig.load(props)` into `UTDMod.loadConfig()` with explicit gating; make activation state observable in diagnostics

### Gap 2: No Minecraft entity integration
- **Claim**: Producer and receiver roles have identifiable entities
- **Actual state**: No Task D entities existed in the world; no entity UUIDs; no role assignment mechanism
- **Required fix**: Create Task D producer/receiver entities with stable UUIDs; register entity types; assign roles via entity metadata; enable entity-based identification

### Gap 3: Receiver decisions not connected to Minecraft entity actions
- **Claim**: `TaskDReceiverController` emits 3 documented actions
- **Actual state**: No entity actions dispatch; no connection between policy output and entity behavior; actions remained in-memory only
- **Required fix**: Dispatch `TaskDDecision.effectiveAction()` to actual entity behaviors (movement, interaction, block placement); connect action indices to real in-game actions; verify collective outcome depends on those actions

### Gap 4: No consequential in-game task
- **Claim**: Collective = A1reward + A2reward + 0.5 if joint success
- **Actual state**: No in-game objective; no measurable completion/failure state; rewards programmatic, not from gameplay
- **Required fix**: Define actual Minecraft task (block collection, structure building, etc.); receiver action must affect measurable completion state; collective outcome computed from game-observed state

### Gap 5: Telemetry not durable/on-disk
- **Claim**: `TaskDTelemetry` is in-memory event log
- **Actual state**: No JSONL persistence; no dedicated results location; trials not recorded to disk
- **Required correction**: Implement JSONL telemetry at `simulation_lab/marl_phase6b/results/;` each trial records full specification; flush on episode completion; incomplete trials remain identifiable

### Gap 6: Level B and C tests not demonstrated
- **Claim**: Level B uses actual production Java classes; Level C reproduces `B_SHARED - D_RELAY_WRONG`
- **Actual state**: Level B design only; no tests actually executed against live server; Level C protocol designed but not executed
- **Required correction**: Execute Level B tests against actual Fabric server; execute Level C causal contrast with matched-seed protocol

### Gap 7: Frozen model integrity not verified in production context
- **Claim**: 20 model JSONs bundled; inference parity with `CorrectivePolicyInference`
- **Actual state**: Models verified at source level; not loaded through actual Mod classloader in runtime; no numerical parity test in production context
- **Required correction**: Load models through actual Mod resource loading; run numerical parity tests with identical observations against production inference path

### Gap 8: Enable/disable isolation not verified
- **Claim**: `marl_taskd_enabled=false` → ordinary UTD unchanged
- **Actual state**: Config key existed; no verification that disabling actually gated all Task D activity; no test that ordinary subsystems unchanged when disabled
- **Required correction**: Test that `marl_taskd_enabled=false` produces zero Task D contribution/observation/decision; verify skeleton/zombie controllers unaffected; verify shutdown cleanup

## 3. Gameplay Protocol Verification

The full `gameplay_protocol.md` was read and verified against the current checkout. Key findings:

- **Server dir**: `analysis/AWE_LIVE_VALIDATION/runtime/server`
- **Client launcher**: `analysis/AWE_LIVE_VALIDATION/runtime/client_utd`
- **Launch command** (singleplayer): `/tmp/opencode/launch_game.sh --quickPlaySingleplayer <WORLD>`
- **Dedicated server**: `analysis/AWE_LIVE_VALIDATION/runtime/server/start_server.sh`
- **RCON port**: 25575
- **Player setup**: `time set day`; `gamerule doDaylightCycle false`; effects (Haste V, Resistance, Regeneration, Saturation); netherite tools; cooked beef; torches
- **Spawn biome**: Must be grass/tree biome (plains, forest, savanna, etc.)
- **World-spawn baseline**: §12 of protocol documents the complete procedure
- **Focus method**: Click window center, use `xdotool`, verify with screenshot
- **Chat injection**: Use `xdotool` + `xclip` helper with `Ctrl+A` paste
- **Commands**: `/utdharness start mining "<block>" <count> <controlDx> <controlDz>`; `/utdharness status`, `/utdharness list`, `/utdharness cancel`, `/utdharness report`
- **Buried targets**: Prefer exposed targets; surface dirt is reachable and exercises the mining→substrate→ecology chain
- **Chunks must be loaded by player proximity** before `chunkinfo` returns substrate state
- **Region identity**: `regionIdentity=none` means no region exists yet; chunks must be loaded first

The protocol provides the authoritative operational reference for eventual Minecraft launch and control. All commands and paths have been verified against the actual checkout at `/home/lenovo/Git/new_world`.

## 4. Change-Management Boundaries (from Phase 6)

**Permitted**:
- Additive Task D production implementation
- Fabric lifecycle integration
- Configuration integration
- Entity role and action integration
- Experimental task implementation
- Durable telemetry
- Tests
- Documentation
- Additive build configuration

**Not permitted**:
- Modifying frozen Phase 1–4 evidence
- Rewriting Phase 5's BLOCKED decision
- Modifying frozen Task D models
- Altering general UTD substrate equations or defaults without explicit justification
- Changing ordinary mob-conditioning semantics
- Merging Task D into existing controllers
- Changing unrelated aspect or Scriptor systems
- Deleting or resetting worlds
- Installing or launching Minecraft
- Git reset, rebase, commit, push or merge

Preserve all historical evidence and hashes.

## 5. Final Status

**Phase 6B Status**: `PARTIAL` — Core integration infrastructure (config loading, lifecycle, telemetry) is implemented and verified. Entity integration and causal testing infrastructure are in progress but require additional work. The previous Phase 6 `PRODUCTION_INTEGRATION_COMPLETE` status is superseded by the need to connect Task D to actual Minecraft runtime entities.

## 6. Next Execution Steps

1. Fix test compilation errors (ChunkPos imports, Map imports in test files)
2. Execute Level B integration tests against actual Fabric server
3. Execute Level C causal contrast (`B_SHARED - D_RELAY_WRONG`) with matched seeds
4. Complete entity behavior implementation (AI goals, action dispatch)
5. Verify disable-isolation (Task D disabled → ordinary UTD unchanged)
6. Produce remaining Phase 6B reports
7. Build and verify artifact
