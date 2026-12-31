# Gameplay protocol

Read the full root `gameplay_protocol.md`. Dedicated server launch details from §10.1 were preserved. Sections for client launch, focus, screenshot, player setup, fresh-world biome baseline and client-close recovery were not exercised. No client was launched.

## Evidence levels

Implemented: protocol review and disposable server setup. Compiled: yes. Unit-tested: yes. Headless-integrated: no. Fabric-server-tested: server launch/RCON only. Causally validated: no. Not tested: GUI/client protocol and live experimental controls.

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
