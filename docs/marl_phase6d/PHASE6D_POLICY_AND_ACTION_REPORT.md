# Phase 6D policy and action report

A1 and A2 load their distinct frozen model for the selected seed through `TaskDPolicyModel.loadBundled(seed, role)`. Their controller identity is the entity UUID; the observation role and receiver UUID are checked before inference. `TaskDReceiverController` records logits, probabilities, requested/effective action, model identity, observation, decision tick, trial ID, and entity position.

The unit test loads and infers from all 20 frozen resources (seeds 4101–4110, A1/A2); all passed. The files were not modified. A1 action 1/2 selects a relay site and leads to an actual authoritative substrate contribution. A2 action 1/2 selects an objective block and leads to `ServerWorld.breakBlock`; action 0 produces a measured no-op. No actual Fabric entity inference or dispatched action was runtime-tested. The live coordinator currently supports the two primary conditions only.
