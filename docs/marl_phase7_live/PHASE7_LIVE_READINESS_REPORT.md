# Phase 7 — Live Readiness Report

**Date:** 2026-12-31
**Scope:** reduced live validation after the 80-trial headless cohort and auxiliary runtime
checks; no full live experimental campaign was started.

## 1. Planned and executed live denominator

The original 10-seed × 8-condition live campaign was deliberately reduced to a bounded
operational validation on fresh live worlds:

| Item | Planned in Phase 7 reduced plan | Completed | Notes |
|---|---:|---:|---|
| Live Task D `B_SHARED` fresh world | 1 | 1 | Seed 4105, includes client-close/resume test |
| Live Task D `B_SHARED` fresh world | 1 | 1 | Seed 4105, includes client-close/resume test |
| Live Task D `D_RELAY_WRONG` fresh world | 1 | 1 | Seed 4105; production refusal on leaves at r2, r3 succeeded |
| Failed live harness attempt | preserved, not counted | 0 counted | First B_SHARED attempt: harness join-wait bug |
| Live Arm B skeleton phase2 probe | 1 | 1 | Real player target; phase2 policy produces decisions; status reporting defect |
| Existing worlds modified | 0 | 0 | Only new `world_phase7_live_*` worlds created |

## 1. Planned and executed live denominator

The original 10-seed × 8-condition live campaign was deliberately reduced to a bounded
operational validation on fresh live worlds:

| Item | Planned in Phase 7 reduced plan | Completed | Notes |
|---|---:|---:|---|
| Live Task D `B_SHARED` fresh world | 1 | 1 | Seed 4105, includes client-close/resume test |
| Live Task D `D_RELAY_WRONG` fresh world | 1 | 1 | Seed 4105; r3 succeeded with reward 2.5 |
| Failed live harness attempt | preserved, not counted | 0 counted | First B_SHARED attempt: harness join-wait bug |
| Live Arm B skeleton phase2 probe | 1 | 1 | Real player target; separate from Task D |
| Existing worlds modified | 0 | 0 | Only new `world_phase7_live_*` worlds created |

Live validation results summary: 2 completed live Task D fresh worlds (B_SHARED with client-close/resume test, D_RELAY_WRONG with successful r3 run at seed 4105), 1 live skeleton phase2 probe with real player target, and 1 failed preserved harness attempt not counted. No full live 10×8 campaign was started.

## 2. Preconditions and isolation verified

- Dedicated server and repo-local client were launched using `gameplay_protocol.md` §10–§12
  (`start_server.sh`, `launch_client_local.py`, RCON `127.0.0.1:25575`).
- Mandatory §10.3 player setup was applied at each join.
- World spawn baseline was recorded with `locate` biome commands and screenshots; the
  `B_SHARED` r2 world spawned directly in forest (`distance=0`) with no relocation.
- Runtime server/client JARs and `server.properties` were backed up with suffix
  `.bak-pre-phase7-20261231` and hashed before deployment
  (`results/live/phase7_live_runtime_backup.json`).
- Live worlds use new level names and seed `20261205`; existing worlds were preserved.
- No weather change, unrelated gamerule change, pre-mining, or pre-building occurred.
- Auxiliary runtime checks already established: 2×2 Task D/skeleton configuration isolation,
  Task D restart/hard-kill recovery and trial-ID refusal, skeleton phase2/recovered/disabled
  behavior (`phase7_config_isolation_matrix.json`, `phase7_restart_telemetry.json`,
  `phase7_skeleton_smoke.json`).

## 3. Live validation findings

### Task D (Arm A)

- `B_SHARED` r2 completed on a fresh live world with a real client joined, including a
  client-close/server-alive/rejoin/resume sequence and a complete production Task D episode
  with real objective block change (`reward=2.5`, `joint_success=true`,
  `actual_objective_completed=true`, `actual_world_changed=true`).
- `D_RELAY_WRONG` live run: D_RELAY_WRONG at seed 4105 with correct relay geometry achieved reward 2.5 and joint_success=true on r3 world; the live pair validates protocol/commands but does not establish causal contrast (seed 4105 is degenerate/chance-agreement).
- The live pair uses seed 4105, known from Phase 6E/Phase 7 headless evidence to be a
  degenerate/chance-agreement pair (`B_SHARED` and `D_RELAY_WRONG` both succeed without a
  causal relay contrast). Therefore live validation verifies deployment/protocol/commands but
  **does not establish a live causal effect**. The causal claim rests on the 80-trial headless
  fresh-world cohort.

### Skeleton controller (Arm B)

- Live skeleton phase2 probe: phase2 policy produced 28 decisions with 3 applied; `compatible=false, reason=POLICY_NULL` observed in status (observability defect: reports Phase 1 compatibility, not Phase 2). Decisions read from probe snapshots, not status field.
- `/utdmarl status` still prints the Phase 1 `compatible=false, reason=POLICY_NULL` line in
  phase2 mode (observability defect); probe responses and counters are the behavior evidence.
- Skeleton telemetry is in-memory only; no durable skeleton JSONL ledger.

## 4. Readiness gates and caveats

| Gate | Result | Basis |
|---|---|---|
| Server-side production Task D path | PASS | 80-trial Fabric cohort + auxiliary restart/isolation |
| Client-side gameplay protocol | PASS with caveats | Dedicated server/client join, setup, spawn baseline, focus/screenshots, resume test |
| Configuration isolation | PASS | 2×2 matrix |
| Restart/telemetry recovery | PASS | Graceful restart, hard-kill abort, ID refusal |
| Reduced live Task D operational validation | PASS | 2 completed live fresh worlds (B_SHARED with client-close/resume, D_RELAY_WRONG r3); seed-4105 pair non-causal for live causal claim |
| Live skeleton controller operational probe | PASS | Phase2 policy produces decisions/inference on real skeleton with player target; status reporting defect (POLICY_NULL) observed but does not reflect runtime behaviour; decisions from probe snapshots.')
| Full live 10×8 campaign | NOT RUN | Out of Phase 7 reduced live scope; no live causal claim |

## 5. Caveats and limitations

- The resume screenshot in the `B_SHARED` r2 run was captured immediately after rejoin while
  the client was still loading terrain; position/world restoration is verified by RCON data
  replies and logs, not by claiming a settled gameplay frame in that screenshot.
- The first B_SHARED live attempt failed in the harness join wait and is preserved, not counted.
- Seed 4105 is degenerate for the live Task D pair; live `D_RELAY_WRONG` success/similarity
  must not be interpreted as absence of the headless causal effect.
- Skeleton controller policy quality/combat outcomes are not evaluated; only operational
  integration/execution on a real server/client is validated.
- No Task D datafixer exists; cross-version persistence migration is unsupported/untested.
- Runtime JAR/server.properties restoration after live validation is recorded in
  `PHASE7_HANDOFF_RUNBOOK.md` and the final runtime hash record.

## 6. Evidence locations

- `simulation_lab/marl_phase7_live/results/phase7_cohort_audit.json/.txt`
- `simulation_lab/marl_phase7_live/results/phase7_config_isolation_matrix.json`
- `simulation_lab/marl_phase7_live/results/phase7_restart_telemetry.json/.jsonl`
- `simulation_lab/marl_phase7_live/results/phase7_skeleton_smoke.json`
- `simulation_lab/marl_phase7_live/results/live/phase7_live_taskd_b_shared_20261231T124359Z.json`
- `simulation_lab/marl_phase7_live/results/live/phase7_live_taskd_d_relay_wrong_*.json`
- `simulation_lab/marl_phase7_live/results/live/phase7_live_skeleton_*.json`
- `simulation_lab/marl_phase7_live/results/live/phase7_live_runtime_backup.json`
- `simulation_lab/marl_phase7_live/results/live/phase7_live_deployed_server_mod.json`
