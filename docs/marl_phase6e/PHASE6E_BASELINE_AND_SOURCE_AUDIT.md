# Baseline audit

Checkout `/home/lenovo/Git/new_world`, branch `defect-correction-baseline`, HEAD `a1c387582b1a9b2442cc5a59bad9e0d5a9ce6494`. This differs from the prompt's reported starting commit `2e08466de5ba13d0ba1d7113398df327c09846dd`; that commit is an ancestor in local history. The actual origin is `git@github.com:brayo003/utdmod.git`, not the HTTPS spelling in the prompt. Initial worktree contained uncommitted Phase 6E edits from the prior session. No fetch, branch switch, reset, commit, merge, push or overwrite occurred. Source paths inspected include `TaskDAgentEntity`, `TaskDProducerEntity`, `TaskDRelayEntity`, `TaskDReceiverEntity`, `TaskDServerCoordinator`, `TaskDLiveRuntime`, `TaskDCommands`, `TaskDMinecraftObjective`, `TaskDSubstrateContributionService`, `TaskDObservationAdapter`, `TaskDObservation`, `TaskDReceiverController`, `TaskDPolicyModel`, `TaskDOutcome`, `TaskDTelemetry`, `ModEntities`, `UTDMod` and `UTDModClient`. The production call chain is server command → entity role assignment → END_WORLD_TICK coordinator → authoritative ChunkTensionData contribution/integration → 10-D observation → frozen inference → objective execution → JSONL telemetry. Initial and final Git evidence is under `simulation_lab/marl_phase6e/results/`.

## Evidence levels

Implemented: audit recorded. Compiled: yes. Unit-tested: yes. Headless-integrated: no Phase 6E-A. Fabric-server-tested: bounded smoke only. Causally validated: no. Not tested: remote GitHub comparison and complete source review of every unrelated substrate implementation.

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
