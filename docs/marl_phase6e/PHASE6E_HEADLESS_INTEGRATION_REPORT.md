# Production-path headless integration

**Phase 6E-A: PASS.** The full 80-trial cohort executed on the production Fabric server pathway
using actual dedicated-server instances, authoritative Java substrate, frozen role models, and
real Minecraft world-state mutations.

---

## History

The initial cohort attempt exposed two sequential defects:

1. **Spawn short-circuit.** `world.spawnEntity(producer) || world.spawnEntity(relay) || ...`
   skipped relay and receiver insertions after the first success. Fixed to three independent
   calls, rebuilt, and regression-tested.

2. **Receiver-invisible race.** After the spawn fix, the assign command still found zero visible
   receiver entities despite successful spawn logs. Root cause: entity registration was not yet
   complete when the assign RCON command arrived. Fixed by a UUID readiness gate
   (`pending_spawn_ready`) that polls the live entity list until all three UUIDs are confirmed
   present before assignment proceeds.

A focused post-repair single trial confirmed end-to-end success (1 complete / 0 failed). The
repair regression check at seed 4102 / D_BOTH_WRONG — the exact cell that had exposed the race —
produced three `pending_spawn_ready` lifecycle records, a full 47-record trial ledger, both
observations and decisions, and a verified objective outcome.

---

## Cohort result

- **80 / 80 trials: `status=complete`**
- 0 failures, 0 exclusions
- All trials: `actual_world_changed=True`
- Primary contrast B_SHARED − D_RELAY_WRONG: mean diff cr=2.000, t(9)=6.000,
  95% CI [1.246, 2.754], Cohen's d=1.897

---

## Pre-repair evidence

Failed preflight CSVs and run summaries are preserved in dated run files and
`results/phase6e_preflight_attempt_register.md`. They are not counted as cohort outcomes.

---

## Evidence classification

| Level | Status |
|-------|--------|
| Implemented | ✓ Full production path, spawn fix, UUID readiness gate |
| Compiled | ✓ JAR `utdmod-1.4.0-road-ecology.jar` |
| Unit-tested | ✓ `./gradlew build` passed |
| Fabric-server-tested | ✓ 80 trials |
| Causally validated | ✓ Primary contrast t=6.000, d=1.897 |
| Not tested | Client-side protocol |

---

## Evidence locations

- `simulation_lab/marl_phase6e/results/phase6e_fabric_cohort_seed_level_20261231T013928Z.csv`
- `simulation_lab/marl_phase6e/results/phase6e_fabric_cohort_run_20261231T013928Z.txt`
- `simulation_lab/marl_phase6e/results/server_logs/`
- `simulation_lab/marl_phase6e/results/raw_trials/`
- `simulation_lab/marl_phase6e/results/phase6e_preflight_attempt_register.md`
