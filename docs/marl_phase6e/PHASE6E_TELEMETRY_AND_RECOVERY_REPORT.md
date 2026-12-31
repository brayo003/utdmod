# Telemetry and recovery

JSONL sequence numbers were unique in captured data. A forced interruption yielded one initialization, no outcome, and one startup interruption record. Trial-ID reuse was rejected. The old Gson initialization crash is preserved as pre-fix evidence; the reordered static initialization now boots against an existing ledger.

## Evidence levels

Implemented: yes. Compiled: yes. Unit-tested: yes. Headless-integrated: unit-level only. Fabric-server-tested: durable telemetry and restart abort. Causally validated: no. Not tested: disk-full, concurrent writers and shutdown write failure.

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
