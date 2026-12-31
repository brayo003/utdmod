# Phase 7 — Skeleton Integration Report

**Date:** 2026-12-31
**Evidence:** `simulation_lab/marl_phase7_live/results/phase7_skeleton_smoke.json`,
`results/phase7_config_isolation_matrix.json`,
`results/aux_server_logs/`, `results/live/`, and the source files listed below.

**Scope:** The vanilla-skeleton MARL controller (Arm B) is a separate system from Task D
(Arm A). This report records its operational, configuration-isolation, policy-compatibility,
and live server/client behavior. It is not a learned-combat performance evaluation.

## 1. Source-verified controller path

- `MarlSkeletonActuator` is registered as a `FieldActuator` and calls
  `MarlSkeletonService.actuateChunk` from the normal tension-field tick path.
- `MarlSkeletonService.actuateChunk` immediately returns `NO_CHANGE` when
  `marl_skeleton_controller_enabled=false`; it neither constructs observations nor runs
  inference in that case.
- With the controller enabled, the service finds living vanilla `minecraft:skeleton`
  entities in the chunk (up to `marl_skeleton_max_entities_per_chunk`, default 8),
  sorted by UUID, and drives each entity independently through
  `MarlSkeletonController`.
- In `phase2` mode it builds `Phase2MlpSkeletonPolicy` from bundled
  `phase2_B_seed2001.model.json` (schema
  `utd-minecraft-skeleton-phase2-full-obs-v1`, 55-D observation:
  18 combat + 32 substrate + 5 presence-mask features; 7 actions:
  HOLD/APPROACH/RETREAT/REPOSITION/AIM/FIRE/EVADE).
- In `recovered` mode it loads the historical Stage 5E policy, which fails the explicit
  observation/action schema compatibility gate and emits HOLD/fallback only. This is
  correct fail-closed behavior.
- `Phase2ObservationAdapter` preserves the published-substrate adapter and layers live
  combat features sampled by `Phase2CombatFeatures` (target validity, distance, relative
  direction, line of sight, bow, item use, navigation state, cooldown readiness, health,
  aim alignment, forward vector). No mutable substrate working state is read.
- Per-entity cooldown and outcome state is keyed by entity UUID in
  `MarlSkeletonController`; `SkeletonActionContract` validates actions and enforces
  decision cooldown 5 ticks, fire cooldown 20 ticks, target/LOS/bow requirements,
  navigation ownership and vanilla item-use suppression.
- `VanillaSkeletonActionExecutor` applies validated actions to real Vanilla skeleton
  navigation/look/shoot controls. It does not inject or clear targets or remove vanilla
  goals, and returns false if the action cannot actually be applied.
- **Observability caveat:** `/utdmarl status` prints `controller.compatibility()` (the
  Phase 1 compatibility report) rather than `controller.phase2Compatibility()`. In
  phase2 mode it therefore reports `compatible=false, reason=POLICY_NULL` even while the
  phase2 policy is compatible and produces real decisions/inference. This is a
  status-reporting defect, not a runtime failure; Phase 7 records the misleading status
  verbatim alongside probe and telemetry evidence and does not modify the frozen code.

## 2. Auxiliary smoke results

From `results/phase7_skeleton_smoke.json` (run `20261231T120008Z`, auxiliary disposable
server `/tmp/utd-marl-phase7-aux`, Task D disabled):

| Profile | Observed behavior |
|---|---|
| `phase2` (`enabled=true`, policy=`phase2`) | Real vanilla skeleton + iron-golem target summoned in loaded chunk `(0,0)`. Probe returned `actuator_outcome=NO_CHANGE, new_decisions=1` with `APPLIED:RETREAT:ACTION_ALLOWED`; status counters reached decisions=6, applied=4, fallback=2 (`FALLBACK:HOLD:DECISION_COOLDOWN`), executed=0, executionFailed=4; `totalInferenceNanos=843310`, `maxInferenceNanos=167641`, `inferenceFailures=0`. Both skeleton and golem entities were present. Execution failed because the isolated probe had no live target/navigation condition, not because inference failed. |
| `recovered` (`enabled=true`, policy=`recovered`) | Schema mismatch was preserved: decisions=5, applied=0, fallback=5, `fallbackPolicyIncompatible=5`; every decision was `FALLBACK:HOLD:POLICY_INCOMPATIBLE` citing both observation and action schema mismatches (`utd-marl-historical-obs-v1` vs `utd-minecraft-skeleton-obs-v1`, and `utd-marl-historical-action-v1` vs `utd-minecraft-skeleton-action-v1`). Zero inference, zero execution. Correct fail-closed result. |
| `disabled` (`enabled=false`, policy=`phase2`) | Probe returned `NO_CHANGE`, `new_decisions=0`; all counters zero; recent=[]; no inference and no execution. Inert as required. |

The smoke script also confirmed ordinary `utdserver chunkinfo 0 0` remained available and
that no Task D episode was started with Task D disabled (`utdtaskd` reported
`enabled=false, activation=false, episode=idle`).

## 3. Configuration-isolation results

From `results/phase7_config_isolation_matrix.json`:

- **`none` and `taskd_only`:** skeleton controller disabled; probe returned `NO_CHANGE`
  with zero decisions, applied, fallback or inference. Enabling Task D alone did not
  enable the skeleton controller.
- **`skeleton_only` and `both`:** a real vanilla skeleton summoned at `(8,100,8)` was
  processed by the phase2 policy; immediate probe showed `APPLIED:RETREAT:ACTION_ALLOWED`
  and `totalInferenceNanos=182491`; later status showed decisions=6/applied=5/
  execution_failed=5 in `skeleton_only`, and decisions=25/applied=25/execution_failed=25
  in `both`. The `both` profile also completed the Task D trial with reward 2.5,
  showing both systems operate independently and do not cross-enable or block each
  other.
- In `skeleton_only` and `both`, Task D `start` was not involved in the skeleton test;
  in `both` the Task D trial succeeded alongside the skeleton controller.

## 4. Live skeleton server/client validation

A live Arm B probe is run on the dedicated live server with the repo-local Minecraft
client joined as `Dev` (the player supplies a real target for the vanilla skeleton) and
`marl_skeleton_controller_enabled=true`, `marl_skeleton_policy_mode=phase2`,
`marl_taskd_enabled=false`. The runner follows `gameplay_protocol.md` §10–§12: mandatory
setup, spawn baseline and screenshot, skeleton summon in the player's chunk, repeated
`/utdmarl probe`, `/utdmarl status` before/after, entity/health/position checks and
screenshots. The exact commands, status/probe replies, player and skeleton positions,
and screenshot paths are recorded in the live skeleton run JSON under `results/live/`.
Results and the reduced-live-denominator qualification are summarized in
`PHASE7_GAMEPLAY_PROTOCOL_REPORT.md`, `PHASE7_LIVE_READINESS_REPORT.md` and
`PHASE7_DECISION_REPORT.md`.

## 5. What is and is not established

**Established:**
- The separate skeleton controller registers through the production field-actuator
  path and is configuration-isolated from Task D.
- Disabled mode is inert (zero decisions/inference/execution).
- The historical `recovered` policy fails closed with explicit schema incompatibility.
- Phase 2 policy inference, per-entity cooldown/validation, real vanilla skeleton
  processing and executor dispatch path function on a real Fabric server; inference
  nanoseconds and decision counters are non-zero in phase2 probes.
- In isolated probes without a suitable target, execution fails explicitly and is
  counted as `execution_failed`, not as success.

**Not established / limitations:**
- Learned combat performance, win rates, or policy quality: this is an operational
  integration validation, not a trained-policy combat experiment.
- `/utdmarl status` compatibility text is misleading in phase2 mode due to the reporting
  defect described above; decisions must be read from probe snapshots and decision
  records, not the `compatible` field alone.
- Skeleton telemetry is in-memory (`MarlTelemetry`, bounded recent history) and has no
  durable JSONL persistence equivalent to Task D's ledger; evidence is captured in
  command replies and run logs.
- Live validation is one bounded live probe, not a multi-seed causal cohort.

## 6. Evidence locations

- `src/main/java/com/utdmod/marl/MarlSkeletonService.java`
- `src/main/java/com/utdmod/marl/MarlSkeletonController.java`
- `src/main/java/com/utdmod/marl/SkeletonActionContract.java`
- `src/main/java/com/utdmod/marl/VanillaSkeletonActionExecutor.java`
- `src/main/java/com/utdmod/marl/phase2/Phase2ObservationAdapter.java`
- `src/main/java/com/utdmod/marl/phase2/Phase2CombatFeatures.java`
- `src/main/java/com/utdmod/command/MarlSkeletonAuditCommands.java`
- `simulation_lab/marl_phase7_live/results/phase7_skeleton_smoke.json`
- `simulation_lab/marl_phase7_live/results/phase7_config_isolation_matrix.json`
- `simulation_lab/marl_phase7_live/results/live/`
