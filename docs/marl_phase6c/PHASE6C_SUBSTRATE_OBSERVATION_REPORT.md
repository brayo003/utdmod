# Phase 6C substrate and observation report

Existing `TaskDSubstrateContributionService.contributeCounts()` calls authoritative `ChunkTensionData.addInstantaneousImpulse()` after role target validation and config gating. `TaskDObservationAdapter.sample()` reads `getPublishedSubstrateView()`, rejects missing/unloaded/non-finite inputs, and constructs the 10-D contract. These are production source components, but no entity/lifecycle invokes them in an experiment. No runtime substrate delta or observation was collected.
