# Phase 7 — Scheduler and Lifecycle Report

**Date:** 2026-12-31
**Evidence:** `simulation_lab/marl_phase7_live/results/phase7_restart_telemetry.json`,
`results/phase7_restart_telemetry.jsonl`, `results/aux_server_logs/`, and the 80-trial
fresh-world cohort CSV/raw JSONL under `results/`.

## 1. Source-verified Task D scheduler

- The Task D scheduler is server-thread-only and single-episode-per-`ServerWorld`
  (`TaskDServerCoordinator.ACTIVE` keyed by world identity). An active episode cannot be
  started twice; `status` reports `episode=idle` only after outcome/interruption removal.
- `TaskDCommands.start` validates assigned triple identity, role/condition identity, assigned
  positions, candidate-chunk loading, frozen model availability for both roles, and that both
  objective target blocks are loaded air blocks. It then arms two real stone target blocks,
  records `trial_initialized` and initial `objective_state`, and registers the active episode.
- `TaskDLiveRuntime.registerLifecycle()` connects:
  - `END_WORLD_TICK` → `TaskDServerCoordinator.tick`
  - `ENTITY_UNLOAD` → cancel episode with `taskd_entity_unloaded:<uuid>`
  - `UNLOAD` world → `stop(world, "world_unload")`
  - `SERVER_STARTED` → durable-telemetry startup scan marking unterminated trials interrupted
  - `SERVER_STOPPING` → stop active episodes with `server_stopping` and flush telemetry.
- Each trial executes a bounded sequence of phases separated by `TICK_STEP` ticks:
  five A0 producer contributions/publications, A1 relay observation + frozen inference +
  relay contribution/publication (or NOOP/delayed path), A2 receiver observation + frozen
  inference + real Minecraft objective execution, durable outcome, objective cleanup.
- `TaskDMinecraftObjective` enforces loaded chunk and reach (`<=36.0` squared distance),
  verifies the pre-state, calls `ServerWorld.breakBlock`, reads the resulting state, and
  records objective completion and world-change independently. Cleanup only removes Task D's
  own stone markers if they remain stone.

## 2. Restart / lifecycle runtime exercise

The auxiliary disposable server ran the sequence in `run_restart_telemetry.py`:

| Check | Observed result |
|---|---|
| Completed trial written before restart (boot 1) | Trial A initialized and completed with one durable outcome (`a1_action=2`, `a2_action=2`, reward `2.5`, joint success true, objective completed/world changed true); graceful stop preserved 50 ledger events |
| Restart preserves outcome and entity state (boot 2) | Trial A outcome count still 1; `inspect A` recovered all three typed entities with persisted uuid/model/operations; `start A` refused: `trial id already appears in durable telemetry and cannot be reused` |
| Retire after restart | `retire A` succeeded only after durable outcome |
| New trial after restart | Trial B (`seed 4106`) spawned, assigned, ran and completed with one outcome (`2.5`) |
| Hard JVM kill mid-episode | Trial C initialized, then server JVM was hard-killed; pre-kill outcome count = 0 |
| Startup recovery after hard kill (boot 3) | Startup recorded exactly one `trial_interrupted` for C with `recovery_policy=abort_not_resume`, `reason=server_restart_detected_abort_not_resume`, and **zero** outcomes for C |
| Interrupted trial ID reuse | `start C` after assigning fresh entities was refused: `trial id already appears in durable telemetry and cannot be reused` |
| New trial after recovery | Trial D (`seed 4109`) ran and completed with one outcome (`2.5`) |
| Sequence integrity | Final ledger: 191 events, 191 unique event_sequence values, max 191; outcomes A=1, B=1, C=0, D=1 |

All seven script checks passed (`checks[*].pass == true` in
`results/phase7_restart_telemetry.json`). The first disposable execution of the script failed
at `spawn` because trial B's entities had not yet been retired; the script was corrected to
retire B before spawning C, the leftover auxiliary JVM was stopped, and the clean run above
was recorded. This was a test-harness sequencing correction, not a product-code change.

## 3. Cohort lifecycle evidence

The 80-trial fresh-world cohort runs each trial in a separate JVM and separate world name
(`level-name` unique per trial), with no reuse of `ChunkTensionData`. Every scheduled trial
must pass `ready=true entities=3/3 uuid_lookup=true` before assignment/start. The cohort
summary and independent audit are recorded in
`results/phase7_fabric_cohort_run_*.txt`, `results/phase7_fabric_cohort_seed_level_*.csv`,
`results/raw_trials/`, and `results/phase7_cohort_audit.json/.txt` (see
`PHASE7_HEADLESS_INTEGRATION_REPORT.md` for final counts).

## 4. Limitations

- Restart recovery is abort-only by design: an interrupted episode is never resumed or
  reconstructed; a fresh trial ID and fresh entities are required.
- Task D custom entity NBT has no datafixer registration; same-version restart persistence
  is tested, cross-version save migration is not implemented or tested.
- The lifecycle test used the auxiliary server with Task D enabled and skeleton disabled;
  live client resume is covered separately in `PHASE7_GAMEPLAY_PROTOCOL_REPORT.md`.
