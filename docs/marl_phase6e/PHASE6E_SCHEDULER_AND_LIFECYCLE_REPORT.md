# Scheduler and lifecycle

**Evidence level:** Fabric-server-tested — 80 trials across 10 seeds × 8 conditions.

---

## Verified behaviours

**Startup.** `TaskDLiveRuntime.registerLifecycle()` registers one `END_WORLD_TICK` callback
guarded by an `AtomicBoolean` to prevent duplicate registration. `SERVER_STARTED` triggers the
telemetry restart scan. All 80 trial boots proceeded without duplicate registration or startup
errors.

**Coordinator per-world isolation.** `TaskDServerCoordinator.ACTIVE` is a per-`ServerWorld` map.
Each trial used a fresh disposable world (unique `level-name`), so no world ever carried a prior
active episode.

**Tick ordering.** A0 contribution, integration, and publication occurred before A1's observation
epoch. A1's relay contribution and integration occurred before A2's observation epoch. This was
confirmed by the published epoch numbers in raw telemetry: A1 observed at epoch 7, A2 at epoch 13
in all standard conditions. In C_RELAY_DELAYED, A2 observed at epoch 9 (before A1's relay
contribution was integrated), which was the intended timing for that condition.

**Episode completion.** All 80 episodes reached `done=true` and were removed from `ACTIVE`. No
episode was left open at world shutdown.

**Restart abort.** The pre-cohort smoke confirmed a controlled interruption recorded one
`trial_initialized` and one startup-scan `abort_not_resume` with no outcome, and that the same
trial ID was refused on re-use. This path was not triggered during the main cohort.

**Single coordinator ownership.** The coordinator refused to start a second episode in the same
world (`ACTIVE.containsKey(world)` guard). One trial per world, confirmed across all 80 runs.

---

## Not tested in this cohort

- Callback stress (rapid repeated start/stop)
- Active entity unload during an episode (entity unload handler is registered but not triggered)
- Chunk unload during active episode
- Persistence failure during server shutdown

---

## Evidence classification

| Level | Status |
|-------|--------|
| Implemented | ✓ |
| Compiled | ✓ |
| Unit-tested | ✓ |
| Fabric-server-tested | ✓ 80 trials |
| Causally validated | ✓ |
| Not tested | Callback stress; entity/chunk unload mid-episode; shutdown write failure |

---

## Evidence locations

- `simulation_lab/marl_phase6e/results/phase6e_fabric_cohort_seed_level_20261231T013928Z.csv`
- `simulation_lab/marl_phase6e/results/server_logs/`
- `simulation_lab/marl_phase6e/results/raw_trials/`
