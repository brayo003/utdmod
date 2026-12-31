# Phase 7 — Configuration Isolation Report

**Date:** 2026-12-31
**Evidence:** `simulation_lab/marl_phase7_live/results/phase7_config_isolation_matrix.json`,
`results/config_isolation_stdout.log`, `results/aux_server_logs/`
**Runner:** `simulation_lab/marl_phase7_live/run_config_isolation.py` on the auxiliary
disposable Fabric server `/tmp/utd-marl-phase7-aux` (ports 25586/25596).

## 1. Method

Four fresh disposable worlds were prepared with a full 2×2 matrix of Task D enablement and
skeleton-controller enablement. All four used the same Phase 7 built artifact with only the
explicit `utd-mod-config.properties` MARL keys overlaid; all other server properties were
identical. Each profile:

1. force-loaded chunks `-1..1` (for the skeleton probe observation box) and Task D candidate
   chunks `10,11,12` at `z=0`;
2. queried `utdtaskd status`, `utdmarl status`, and `utdserver chunkinfo 0 0`;
3. summoned one real vanilla skeleton at `(8,100,8)` in chunk `(0,0)` and called the production
   skeleton actuator through `/utdmarl probe 0 0`;
4. for Task D-enabled profiles, ran one complete real Task D trial (seed 4105, `B_SHARED`) after
   the skeleton check; for Task D-disabled profiles, attempted `spawn`/`assign`/`start` and
   recorded the response;
5. queried ordinary UTD `chunkinfo` and copied the taskd ledger and server log.

## 2. Results

| Combination | Task D enabled/activation | Skeleton enabled | Task D start behavior | Skeleton probe behavior | Ordinary UTD path |
|---|---|---|---|---|---|
| `none` | false / false | false | `start refused: marl_taskd_enabled and marl_taskd_task_activation_enabled must both be true` | `enabled=false`; `actuator_outcome=NO_CHANGE`, `new_decisions=0`, all counters zero | `utdserver chunkinfo 0 0` succeeded; field values available |
| `skeleton_only` | false / false | true (phase2) | same start refusal | `enabled=true`, `new_decisions=1`, decision `APPLIED:RETREAT:ACTION_ALLOWED`; later status showed decisions=6, applied=5, execution_failed=5 | `utdserver chunkinfo 0 0` succeeded |
| `taskd_only` | true / true | false | `spawn`→`ready=true entities=3/3 uuid_lookup=true`→`assign`→`start`; one durable `outcome`: `a1_action=2`, `a2_action=2`, `collective_reward=2.5`, `joint_success=true`, `actual_objective_completed=true`, `actual_world_changed=true` | `enabled=false`; `actuator_outcome=NO_CHANGE`, `new_decisions=0`; all skeleton counters zero | `utdserver chunkinfo 0 0` reflected Task D substrate change (`T=0.001097`) |
| `both` | true / true | true (phase2) | complete Task D trial with same outcome (`2.5`, joint success, objective executed/world changed) | `enabled=true`, `new_decisions=1`, `APPLIED:RETREAT`; status later decisions=25, applied=25, execution_failed=25 (no target in isolated probe) | `utdserver chunkinfo 0 0` reflected Task D substrate change |

### Key observations

- **No cross-enablement:** enabling Task D did not enable the skeleton controller; in
  `taskd_only`, `/utdmarl status` reported `enabled=false` and probe produced zero decisions.
  Enabling the skeleton controller did not enable Task D; in `skeleton_only` and `both` the
  Task D status reflected only its own config keys, and disabling Task D blocked `start`.
- **Disabled skeleton path is inert:** in `none` and `taskd_only`, probe returned
  `NO_CHANGE` with no decisions, no applied actions and no execution.
- **Task D config gate is at `start`, not at `spawn`/`assign`:** in `none` and
  `skeleton_only`, `/utdtaskd spawn`, `/utdtaskd ready` and `/utdtaskd assign` executed (the
  entities were created and assignment telemetry was recorded), while `/utdtaskd start` was
  refused with the explicit dual-gate message. This is an observed command-surface caveat, not
  a hidden activation bypass: the episode scheduler never starts while disabled.
- **Phase 2 skeleton path executes inference and validation on real skeleton entities:** the
  probe invoked the registered `MarlSkeletonActuator` and observed real phase2 model inference
  (`totalInferenceNanos > 0`), an `APPLIED` validated decision, and `execution_failed`
  increments when the isolated skeleton had no live target. This same status-reporting caveat
  applies: `/utdmarl status` prints `compatible=false, reason=POLICY_NULL` in phase2 mode even
  though the probe shows phase2 decisions applied; the controller implements a separate
  `phase2Compatibility()` that the status command does not print.
- **Ordinary UTD substrate path remains available in every profile:** `/utdserver chunkinfo`
  worked in all four combinations, with Task D substrate changes visible only in the enabled
  Task D runs.

## 3. Caveats and limitations

- The auxiliary ledger is cumulative across the four profiles (event counts 15, 30, 80, 130)
  because the auxiliary server path keeps one append-only `events.jsonl` unless cleared by
  the restart test. The matrix JSON records event type sets per profile; cross-profile counts
  must not be interpreted as single-trial counts.
- The skeleton probe in this isolation test did not place a target mob/player in LOS; phase2
  decisions were `RETREAT` and execution failed at the Java executor because no target was
  present. Live skeleton execution with a player target is reported separately in
  `PHASE7_SKELETON_INTEGRATION_REPORT.md`.
- No UTD config keys beyond the explicit MARL keys were changed; no weather or unrelated
  gamerule was changed.

## 4. Configuration keys isolated

Task D: `marl_taskd_enabled`, `marl_taskd_task_activation_enabled`,
`marl_taskd_telemetry_enabled`, `marl_taskd_experiment_id`, `marl_taskd_producer_role`,
`marl_taskd_receiver_role`, `marl_taskd_relay_placement`, `marl_taskd_policy_seed`.
Skeleton: `marl_skeleton_controller_enabled`, `marl_skeleton_policy_mode`,
`marl_skeleton_decision_cooldown_ticks`, `marl_skeleton_max_entities_per_chunk`.

## 5. Evidence locations

- `simulation_lab/marl_phase7_live/results/phase7_config_isolation_matrix.json`
- `simulation_lab/marl_phase7_live/results/config_isolation_stdout.log`
- `simulation_lab/marl_phase7_live/results/aux_server_logs/`
