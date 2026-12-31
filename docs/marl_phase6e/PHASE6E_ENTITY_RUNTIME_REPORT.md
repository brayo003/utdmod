# Entity runtime

**Evidence level:** Fabric-server-tested — all three entity types constructed, spawned, and
assigned across 80 trials.

---

## Verified runtime behaviours

**Construction and spawn.** `TaskDProducerEntity`, `TaskDRelayEntity`, and `TaskDReceiverEntity`
were each constructed and spawned via `world.spawnEntity` for every trial. Three UUID/role
telemetry records were produced per trial. The spawn short-circuit defect (`||` instead of
three independent calls) was fixed before the production cohort.

**UUID readiness gate.** A `pending_spawn_ready` diagnostic confirmed the UUID of each spawned
entity was visible in the live world entity list before assignment proceeded. This gate was added
after the pre-repair run exposed a receiver-invisible race condition. The repair regression check
at seed 4102 / D_BOTH_WRONG passed with three `pending_spawn_ready` lifecycle records and a full
47-record trial ledger.

**Role assignment.** `/utdtaskd assign` persisted experiment ID, trial ID, condition, role
identity, and assigned block position in NBT for all three entities across all 80 trials. All
assignment validations passed: role match, experiment ID match, condition match, and assigned
position match.

**Episode lifecycle.** All three entities remained at their assigned positions throughout each
episode. The coordinator rejected any episode where an entity moved from its assigned position or
where candidate chunks were not loaded.

**Entity unload handling.** `ServerEntityEvents.ENTITY_UNLOAD` is registered; if an entity
unloads during an active episode the coordinator interrupts the episode. This path was not
triggered during the cohort (all entities stayed loaded in the fresh worlds), but the registration
was confirmed in source inspection.

---

## Not tested in this cohort

- Renderer registration (no client was started)
- NBT unload/reload across server restart mid-episode (the TaskDTelemetry restart abort test from
  the pre-cohort smoke confirmed the abort path; full NBT round-trip is unit-tested)
- Duplicate role prevention across chunk unload/reload cycles
- Retirement command (guarded by durable outcome and inactive-trial checks)

---

## Evidence classification

| Level | Status |
|-------|--------|
| Implemented | ✓ |
| Compiled | ✓ |
| Unit-tested | ✓ |
| Headless-integrated (Fabric server) | ✓ 80 trials |
| Causally validated | ✓ |
| Not tested | Renderer; NBT reload mid-episode; chunk-unload/reload; retirement |

---

## Evidence locations

- `simulation_lab/marl_phase6e/results/phase6e_fabric_cohort_seed_level_20261231T013928Z.csv`
- `simulation_lab/marl_phase6e/results/phase6e_fabric_cohort_run_20261231T013928Z.txt`
- `simulation_lab/marl_phase6e/results/server_logs/`
- `simulation_lab/marl_phase6e/results/raw_trials/`
