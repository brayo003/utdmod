# Configuration isolation

Task D enabled/skeleton disabled and Task D disabled/skeleton enabled profiles were booted. In the latter, Task D status remained disabled and skeleton HOLD ran. A combined enabled profile booted but was stopped before an actuator probe. All eight Task D keys are present in the disposable overlay; source defaults were not changed.

| Existing config key | Meaning | Test overlay |
|---|---|---|
| `marl_taskd_enabled` | Main Task D gate | Profile argument |
| `marl_taskd_experiment_id` | Experiment identity | `phase6e-disposable` |
| `marl_taskd_producer_role` | A0 role | `PRODUCER` |
| `marl_taskd_receiver_role` | A2 role | `DECIDER` |
| `marl_taskd_relay_placement` | Relay placement label | `correct` baseline; condition controls are trial-level |
| `marl_taskd_policy_seed` | Frozen model seed | `4105` smoke default; assignment updates each trial |
| `marl_taskd_telemetry_enabled` | Durable Task D ledger gate | `true` |
| `marl_taskd_task_activation_enabled` | Task activation gate | Follows profile's Task D on/off argument |

The skeleton test key is independent: `marl_skeleton_controller_enabled`. The disposable prep command injects these values into the test JAR copy only.

## Evidence levels

Implemented: profiles prepared. Compiled: yes. Unit-tested: yes. Headless-integrated: no. Fabric-server-tested: two separate profiles; combined profile boot only. Causally validated: no. Not tested: full eight-key matrix, ordinary UTD invariance, zombie isolation and paired skeleton behavior in combined profile.

## Evidence locations

- `simulation_lab/marl_phase6e/results/`
- `simulation_lab/marl_phase6e/results/server_logs/`
- `simulation_lab/marl_phase6e/results/telemetry_disposable_fabric.jsonl`
- `simulation_lab/marl_phase6e/`

## Evidence classification

- **Implemented:** Phase 6D production Task D path, condition hooks, telemetry/restart handling, disposable harness, and skeleton audit hooks. The spawn short-circuit fix and detailed entity lookup diagnostic are present.
- **Compiled:** yes; latest Java build completed successfully.
- **Unit-tested:** yes; latest `./gradlew build` passed (full test task; exact suite counts are in the build summary).
- **Headless-integrated:** attempted on the production path, but the fresh-world trial stopped at receiver discovery/assignment.
- **Fabric-server-tested:** yes for server boot, entity construction/spawn calls, earlier bounded Task D smoke, controlled restart abort, and skeleton compatibility HOLD; not for the full current fresh-world pathway.
- **Causally validated:** no. No complete seed-condition matrix or estimate exists.
- **Not tested:** complete fresh-world episode, 80-trial cohort, and any client-only protocol step.
