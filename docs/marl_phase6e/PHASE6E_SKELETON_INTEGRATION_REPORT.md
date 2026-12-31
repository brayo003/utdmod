# Skeleton integration

With Task D disabled and skeleton enabled, an actual skeleton was summoned and the production actuator probed. Stage 5E policy `stage5e_A_seed2000_B_receiver_two_head_v1` failed observation/action schema compatibility and returned HOLD; applied/executed remained zero. This is correct compatibility behavior, not combat evidence.

## Evidence levels

Implemented: bounded audit. Compiled: yes. Unit-tested: yes. Headless-integrated: no. Fabric-server-tested: actual HOLD probe. Causally validated: not applicable. Not tested: combat, LOS, cooldown, and combined-enabled probe.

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
