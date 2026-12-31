# Phase 7 — Substrate Observation Report

**Date:** 2026-12-31
**Evidence:** source files listed below;
`simulation_lab/marl_phase7_live/results/phase7_config_isolation_matrix.json`,
`results/phase7_restart_telemetry.json`, `results/raw_trials/`,
`results/phase7_cohort_audit.json/.txt`, and `results/live/`.

## 1. Authoritative substrate path

Task D does not maintain a parallel substrate or hidden channel. It uses the production
`ChunkTensionData` state attached to the Minecraft `ServerWorld`
(`TaskDLiveRuntime` obtains it through `ChunkTensionData.getServerState(world)`).

- Contributions go only through `TaskDSubstrateContributionService`, which calls
  `ChunkTensionData.addInstantaneousImpulse(targetChunk, impulse)`.
- The impulse formula is bounded and fixed:
  `min(count, 16) * 0.02`, capped at `0.32` per call
  (`TaskDContract.PER_UNIT_IMPULSE`, `MAX_UNITS`, `MAX_IMPULSE_PER_CALL`).
- Contributions target only chunks permitted for the contributing role via
  `TaskDGeometry.validateTargetForRole`. Producer targets are source chunks
  `(-1,0)` or `(1,0)`; relay targets are relay chunks `(10,0)` or `(12,0)`.
- Observations read the last completed published snapshot through
  `ChunkTensionData.getPublishedSubstrateView()`, `publishedEpochId` and `publishedTick`.
  They never read mutable working state or the hidden answer.

The Task D contract geometry is fixed: HUB `(0,0)`, SITE_0 `(-1,0)`, SITE_1 `(1,0)`,
RELAY_SITE_0 `(10,0)`, RELAY_DECIDER `(11,0)`, RELAY_SITE_1 `(12,0)`, with candidate chunks
`(-1,0)`, `(0,0)`, `(1,0)`, `(10,0)`, `(11,0)`, `(12,0)`.

## 2. Observation construction

`TaskDObservationAdapter.sample` in
`src/main/java/com/utdmod/marl/taskd/TaskDObservationAdapter.java` constructs the exact
10-D schema `utd-phase4-agent-obs-v1`:

| Index | Feature | Source |
|---|---|---|
| 0 | `role_is_receiver` | contract constant `1.0` for RELAY/DECIDER |
| 1 | `phase_norm` | public phase cue: A1 relay = `0.0`, A2 decider = `1.0` |
| 2 | `public_cue_a` | public task cue (`0.0` in these trials) |
| 3 | `public_noise` | seed-derived public noise `(seed & 0xffff) / 65535.0` |
| 4–5 | `self_activation`, `self_memory` | published substrate at receiver chunk |
| 6–7 | `west_activation`, `west_memory` | published substrate at `chunkX - 1` |
| 8–9 | `east_activation`, `east_memory` | published substrate at `chunkX + 1` |

The adapter requires all three chunks `(chunkX, chunkZ)`, `(chunkX-1, chunkZ)` and
`(chunkX+1, chunkZ)` to be both Minecraft-loaded and present in the published snapshot.
A missing/unloaded chunk throws `TaskDObservationUnavailableException` with an explicit
reason (`UNLOADED_CHUNK`, `MISSING_PUBLISHED_CHUNK`, `NON_FINITE_SUBSTRATE`, etc.) instead
of substituting zeros. The hidden bit is not a feature and is not accepted by the adapter.
The observation schema has no `hidden_bit` field; the cohort runner and independent audit
reject any observation payload containing one.

The A2 observation also carries a chunk-presence mask for the 5-block observation window
and published epoch/tick identity. The effective A2 observation is stored separately from
the raw A2 observation so the `C_RELAY_CLEARED` controlled override can be inspected
without confusing it with the raw published substrate.

## 3. Condition-specific substrate controls

`TaskDExperimentTask` (headless contract) and `TaskDServerCoordinator` (production
coordinator) implement the same corrected condition contracts:

- **B_SHARED:** five A0 producer contributions of count 4 to the hidden-source chunk; A1
  relay contributes four count-4 impulses to the action-selected relay site; A2 observes
  after publication.
- **D_SOURCE_WRONG:** producer targets the opposite source chunk; relay follows its own
  action. Source count, timing and magnitude are matched to `B_SHARED`.
- **D_RELAY_WRONG:** producer source is correct; relay targets the opposite of the
  action-selected relay site. All counts/timing/magnitude are matched.
- **D_BOTH_WRONG:** both source and relay contributions are at their opposite sites,
  with matched controls.
- **C_ABLATION:** contribution calls are emitted with `applied=false`
  (`CONTROL_ABLATION_DISABLED`); no substrate impulse enters `ChunkTensionData`.
- **C_RELAY_CLEARED:** relay executes normally, but A2's effective substrate slice is
  replaced by an explicitly labelled `controlled_override=true` zero slice with
  `control_id=C_RELAY_CLEARED`. Non-cleared conditions must have
  `controlled_override=false`.
- **C_RELAY_DELAYED:** the relay contribution/publication executes only after A2's
  observation and decision, with matched count/magnitude; the audit checks event ordering.
- **C_RELAY_IRRELEVANT:** relay emits symmetric 2+2 contributions (counts 2 each) across
  both relay sites, with 8 records total and balanced 4/4 applied counts.

## 4. Observed evidence

### Auxiliary configuration-isolation checks

From `results/phase7_config_isolation_matrix.json`:

- In `taskd_only` and `both`, a complete `B_SHARED` seed 4105 trial produced a durable
  outcome with `actual_objective_completed=true`, `actual_world_changed=true`,
  `joint_success=true`, `collective_reward=2.5`.
- `/utdserver chunkinfo 0 0` in those profiles reflected the substrate change compared
  with the fresh baseline (`T` changed from `0.000000` to `0.001097` in the recorded
  chunkinfo output), while the `none` and `skeleton_only` profiles kept the ordinary UTD
  path available and did not run a Task D episode.
- In the `both` profile, enabling the skeleton controller at the same time did not alter
  the Task D outcome or prevent ordinary chunkinfo access.

### Restart and recovery checks

From `results/phase7_restart_telemetry.json`:

- A completed `B_SHARED` trial's outcome recorded the A2 raw and effective observation
  slices, published epoch/tick and feature values from the authoritative published
  snapshot. After a same-version restart the durable outcome persisted exactly once and
  the trial ID could not be reused.
- A hard-killed mid-episode trial produced no outcome and was marked
  `trial_interrupted` with `recovery_policy=abort_not_resume` on restart.

### Headless cohort

The 80-trial fresh-world cohort ran each trial in a separate world whose published
substrate began at epoch zero; the cohort runner rejected any trial whose A1 observation
did not follow all five A0 publications, whose A2 observation did not follow A1 relay
publication where required, whose observation dimension was not 10, whose decision input
differed from the independently logged observation, whose probabilities were not a valid
3-action distribution, or whose condition contract was violated. The independent audit
in `results/phase7_cohort_audit.json` re-checks the logged observation/decision equality
and absence of hidden-bit leakage across the raw trial files; its exact counts are
reported in `PHASE7_HEADLESS_INTEGRATION_REPORT.md` and `PHASE7_SEED_LEVEL_RESULTS.md`.

### Live Task D

Live runs copy the full server `utd_logs/taskd/events.jsonl` and per-trial event slice
into `results/live/`, including `observation`, `decision`, `substrate_published`,
`action_executed` and `outcome` records from a real dedicated server world. The live
outcome and any substrate observations are summarized in
`PHASE7_GAMEPLAY_PROTOCOL_REPORT.md`.

## 5. Limitations

- **No hidden-state access:** the adapter's explicit chunk-present checks prevent
  unloaded chunks from silently becoming zeros. In normal fresh-world trials all six
  candidate chunks are force-loaded before assignment; a missing publishable chunk fails
  the episode instead of fabricating an observation.
- **Controlled override is condition-scoped:** only `C_RELAY_CLEARED` sets
  `controlled_override=true`; the audit rejects that flag in all other conditions.
- **No new substrate mechanism:** Phase 7 changed no mathematical substrate code or
  historical parameters. Task D impulses enter through the existing production
  `addInstantaneousImpulse` path and are observed through the existing published snapshot.

## 6. Evidence locations

- `src/main/java/com/utdmod/marl/taskd/TaskDObservationAdapter.java`
- `src/main/java/com/utdmod/marl/taskd/TaskDSubstrateContributionService.java`
- `src/main/java/com/utdmod/marl/taskd/TaskDExperimentTask.java`
- `src/main/java/com/utdmod/marl/taskd/TaskDServerCoordinator.java`
- `src/main/java/com/utdmod/marl/taskd/TaskDContract.java`
- `src/main/java/com/utdmod/tension/ChunkTensionData.java`
- `simulation_lab/marl_phase7_live/results/phase7_config_isolation_matrix.json`
- `simulation_lab/marl_phase7_live/results/phase7_restart_telemetry.json`
- `simulation_lab/marl_phase7_live/results/raw_trials/`
- `simulation_lab/marl_phase7_live/results/phase7_cohort_audit.json`
- `simulation_lab/marl_phase7_live/results/live/`
