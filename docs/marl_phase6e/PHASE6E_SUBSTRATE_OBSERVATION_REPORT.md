# Substrate and observation

The real substrate path published A0 then A1 before observations in the seed 4105 smoke. Reusing the world carried prior state into a later trial. The prepared cohort runner uses a unique new level per trial at the same disposable seed.

## Evidence levels

Implemented: yes. Compiled: yes. Unit-tested: yes. Headless-integrated: no separate run. Fabric-server-tested: one real publication flow. Causally validated: no. Not tested: fresh-world cohort execution and all condition-specific epoch rules.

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
