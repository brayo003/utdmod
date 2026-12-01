# Integration candidate scheduler report

## Result: NOT IMPLEMENTED

The AWE-8 candidate path remains a full traversal: `ChunkTensionData.collectLoadedIntegrationCandidates` iterates `substrateStates.keySet()`, filters by loaded status, and allocates a new list. `TensionServerTick.tickSubstrate` invokes it every five server ticks.

The current integration call also deep-copies all retained substrate states before gather/apply. That snapshot is the source for spatial transport, stencil values and regional baseline coupling. Processing a subset against live state or committing batches across ticks would mix field epochs and can change transport, baseline and endogenous-coupling results. A queue alone is not a semantics-preserving replacement.

No work budget, queue, deduplication policy, backlog metric, oldest-item age, starvation proof, or unloaded-candidate deferral was added. No candidate progress claim is made.

## Required follow-up

Design an epoch-based integration job with a fixed snapshot boundary, bounded snapshot/gather/apply cursors, explicit handling of impulses and environmental inputs arriving mid-epoch, and differential equivalence tests. The queue must retain loaded-state eligibility without force-loading chunks and must demonstrate stable backlog at the declared 1,024-region workload. This is a mandatory unresolved AWE-9 item.
