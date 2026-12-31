# Production-path headless integration

**Phase 6E-A: BLOCKED.** The historical `TaskDExperimentTask` simulation was not counted. A disposable dedicated-server preflight invoked the production `/utdtaskd spawn` path, but the following `/utdtaskd assign` could not discover the receiver entity in the world's entity lookup (`visible=0`). The run stopped before assignment, model inference, objective execution, or outcome. No cohort rows are causal observations.

The preflight exposed and fixed a Java short-circuit defect: `world.spawnEntity(producer) || ...` had skipped later insertions after the first success. A follow-up runtime logged three successful spawn UUIDs but still could not find the receiver on assignment. This remains an unresolved runtime lifecycle/visibility blocker.

Evidence levels: implemented harness and production fixes; compiled and unit-tested (`./gradlew build`, 10 tasks successful; prior report records 1,782 tests); headless integration attempted but blocked; Fabric-server entity construction observed; causal validation not performed. Failed preflight logs and CSVs are retained and excluded.

Evidence: `simulation_lab/marl_phase6e/results/phase6e_fabric_cohort_run_*.txt`, corresponding seed-level CSVs, `results/server_logs/`, and raw `results/` manifests.

## Evidence classification

- **Implemented:** Phase 6D production Task D path, condition hooks, telemetry/restart handling, disposable harness, and skeleton audit hooks. The spawn short-circuit fix and detailed entity lookup diagnostic are present.
- **Compiled:** yes; latest Java build completed successfully.
- **Unit-tested:** yes; latest `./gradlew build` passed (full test task; exact suite counts are in the build summary).
- **Headless-integrated:** attempted on the production path, but the fresh-world trial stopped at receiver discovery/assignment.
- **Fabric-server-tested:** yes for server boot, entity construction/spawn calls, earlier bounded Task D smoke, controlled restart abort, and skeleton compatibility HOLD; not for the full current fresh-world pathway.
- **Causally validated:** no. No complete seed-condition matrix or estimate exists.
- **Not tested:** complete fresh-world episode, 80-trial cohort, and any client-only protocol step.
