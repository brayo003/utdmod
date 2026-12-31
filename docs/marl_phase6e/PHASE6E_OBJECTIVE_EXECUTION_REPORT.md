# Objective execution

**Evidence level:** Fabric-server-tested and causally validated — 80 trials, all with verified
world-state change.

---

## Verified pathway

**Objective arming.** At episode start, `TaskDServerCoordinator.start` placed two stone blocks
at `receiver_pos + (0,0,-1)` and `receiver_pos + (0,0,+1)` and read them back to confirm the
world change took effect before creating the episode. All 80 arming operations succeeded.

**Action dispatch.** A2's frozen model selected action 1 or 2 (or 0 in degenerate seed 4105
cases). The receiver controller passed the chosen action index and the two public target positions
to `TaskDMinecraftObjective.execute`. The objective had no access to the hidden bit; it evaluated
only the executed action against the actual resulting block state.

**World-state change.** `TaskDMinecraftObjective.execute` called `ServerWorld.breakBlock` on the
selected target. The resulting block state was read back from the world. `actual_world_changed=True`
in all 80 trials — every objective action changed real world state.

**Objective completion.** `actual_objective_completed` reflects whether A2's executed action
matched the correct target (the one indicated by the substrate relay signal in treatment conditions,
or the randomly chosen correct target in control conditions). It was not set by policy output
alone; it required the broken block to be the correct one.

**Cleanup.** On trial end, both objective blocks were returned to air regardless of outcome.
No stone blocks persisted between trials.

---

## Condition-level objective results

| Condition | actual_world_changed | actual_objective_completed |
|-----------|:--------------------:|:--------------------------:|
| B_SHARED | 10 / 10 | 10 / 10 |
| D_SOURCE_WRONG | 10 / 10 | 0 / 10 |
| D_RELAY_WRONG | 10 / 10 | 2 / 10 (seeds 4105, 4108 by chance) |
| D_BOTH_WRONG | 10 / 10 | 0 / 10 |
| C_ABLATION | 10 / 10 | 3 / 10 |
| C_RELAY_CLEARED | 10 / 10 | 3 / 10 |
| C_RELAY_DELAYED | 10 / 10 | 3 / 10 |
| C_RELAY_IRRELEVANT | 10 / 10 | 6 / 10 |

`actual_world_changed` was not used as a success criterion; it confirms the objective action
executed. `actual_objective_completed` is the independent correctness measure.

---

## Evidence classification

| Level | Status |
|-------|--------|
| Implemented | ✓ |
| Compiled | ✓ |
| Unit-tested | ✓ |
| Fabric-server-tested | ✓ 80 trials, all world changes confirmed |
| Causally validated | ✓ |
| Not tested | Failure modes: unloaded chunk at objective site; inaccessible block; concurrent block change |

---

## Evidence locations

- `simulation_lab/marl_phase6e/results/phase6e_fabric_cohort_seed_level_20261231T013928Z.csv`
  — columns `actual_objective_completed`, `actual_world_changed`
- `simulation_lab/marl_phase6e/results/raw_trials/` — per-trial `objective_state` JSONL records
