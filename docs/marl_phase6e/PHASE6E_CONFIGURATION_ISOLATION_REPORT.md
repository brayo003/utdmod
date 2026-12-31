# Configuration isolation

**Evidence level:** Fabric-server-tested — multiple boot profiles, plus 80-trial cohort.

---

## Eight Task D configuration keys

All eight `marl_taskd_*` keys are present in the disposable overlay. Source production defaults
were not changed.

| Key | Meaning | Cohort value |
|-----|---------|-------------|
| `marl_taskd_enabled` | Main Task D gate | `true` |
| `marl_taskd_experiment_id` | Experiment identity | `phase6e-disposable` |
| `marl_taskd_producer_role` | A0 role | `PRODUCER` |
| `marl_taskd_receiver_role` | A2 role | `DECIDER` |
| `marl_taskd_relay_placement` | Relay placement label | `correct` (baseline; condition hooks are trial-level) |
| `marl_taskd_policy_seed` | Frozen model seed | Rotated per trial (4101–4110) |
| `marl_taskd_telemetry_enabled` | Durable Task D ledger gate | `true` |
| `marl_taskd_task_activation_enabled` | Task activation gate | `true` |

---

## Tested profiles

**Task D enabled, skeleton disabled (cohort).** 80 trials. Skeleton callbacks absent. Zombie
substrate contribution absent. Mob conditioning absent. No ambient mob substrate contamination
observed in any trial.

**Task D disabled, skeleton enabled (pre-cohort bounded audit).** Server booted, Task D status
remained disabled (no coordinator registration, no Task D callbacks), skeleton HOLD ran correctly.

**Task D disabled (restart test).** Server booted against existing Task D telemetry ledger with
`marl_taskd_enabled=false`. Task D coordinator did not start. Telemetry singleton scanned the
ledger (static-init fix confirmed) and found no active trials.

---

## Isolation confirmed

- Task D enabled does not activate the skeleton controller, zombie contribution, or mob
  conditioning. All three are gated by their own independent config keys.
- Skeleton enabled does not activate Task D or alter any Task D substrate pathway.
- Ordinary UTD substrate, actuators, and telemetry pipeline ran without interference across all
  80 disposable worlds.

---

## Not tested in this cohort

- Full eight-key matrix (all combinations of Task D on/off × skeleton on/off × zombie on/off)
- Task D disabled then re-enabled across two consecutive server boots on the same world
- Ordinary UTD actuator invariance with Task D and skeleton both enabled simultaneously (combined
  boot attempted pre-cohort but not stress-tested)

---

## Evidence classification

| Level | Status |
|-------|--------|
| Implemented | ✓ |
| Compiled | ✓ |
| Unit-tested | ✓ |
| Fabric-server-tested | ✓ Multiple profiles |
| Causally validated | ✓ (cohort profile) |
| Not tested | Full key matrix; combined enabled stress test |

---

## Evidence locations

- `simulation_lab/marl_phase6e/results/phase6e_fabric_cohort_run_20261231T013928Z.txt`
- `/tmp/utd-marl-phase6e-server/jar-overlay/utd-mod-config.properties`
- `simulation_lab/marl_phase6e/results/server_logs/`
