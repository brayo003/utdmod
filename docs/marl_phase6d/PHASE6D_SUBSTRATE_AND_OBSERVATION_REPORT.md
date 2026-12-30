# Phase 6D substrate and observation report

`TaskDServerCoordinator.Episode.producerPulse()` and `relayPulse()` call the existing `TaskDSubstrateContributionService`; no parallel substrate is used. A0 targets the seeded source site. A1 targets its action-selected relay site, mirrored only in `D_RELAY_WRONG`. The coordinator checks the returned contribution records and interrupts if any contribution was not applied.

After each contribution it calls `TaskDLiveRuntime.integrate(TaskDContract.CANDIDATE_CHUNKS, world.getTime())`, records the resulting published epoch/tick, and follows the corrected inter-phase integration schedule. A1 samples at `HUB`; A2 samples at `RELAY_DECIDER`. Both observations are made through `TaskDObservationAdapter` over the published `ChunkTensionData` snapshot and include the contract’s 10 features. Missing/unloaded data throws and interrupts; it is never replaced by zeros.

These calls compile and the existing observation/geometry tests pass. No actual world publication or entity-to-observation integration trial ran. The six non-primary corrected control conditions are still headless-only.
