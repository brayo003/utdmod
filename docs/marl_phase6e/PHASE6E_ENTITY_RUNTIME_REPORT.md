# Entity runtime

Disposable-server evidence confirms successful construction and `spawnEntity` return for producer, relay, and receiver, with three UUID/role telemetry records. The first production command implementation used short-circuit OR and skipped relay/receiver insertion; it was fixed to invoke all three calls independently and rebuilt. A later fresh-world assignment still found no receiver (`visible=0`) despite the spawn records, so reliable entity discoverability and role assignment are **not established**.

Not tested: successful complete cohort entity assignment on a fresh level, renderer registration (no client), NBT unload/reload, chunk unload/reload, duplicate role prevention across those lifecycle transitions. The retirement command remains guarded by durable outcome and inactive-trial checks.

Evidence level: compiled/unit-tested; dedicated server construction/spawn observed; production assignment fails on the current fresh-world path; no causal validation. See dated preflight logs and telemetry in `simulation_lab/marl_phase6e/results/`.

## Evidence classification

- **Implemented:** Phase 6D production Task D path, condition hooks, telemetry/restart handling, disposable harness, and skeleton audit hooks. The spawn short-circuit fix and detailed entity lookup diagnostic are present.
- **Compiled:** yes; latest Java build completed successfully.
- **Unit-tested:** yes; latest `./gradlew build` passed (full test task; exact suite counts are in the build summary).
- **Headless-integrated:** attempted on the production path, but the fresh-world trial stopped at receiver discovery/assignment.
- **Fabric-server-tested:** yes for server boot, entity construction/spawn calls, earlier bounded Task D smoke, controlled restart abort, and skeleton compatibility HOLD; not for the full current fresh-world pathway.
- **Causally validated:** no. No complete seed-condition matrix or estimate exists.
- **Not tested:** complete fresh-world episode, 80-trial cohort, and any client-only protocol step.
