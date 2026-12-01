# Substrate state retention report

## Result: NOT REMEDIATED

No substrate-state cardinality limit, admission control, archive, lazy restore system, or retention-class accounting was introduced. Existing time-to-live pruning remains unchanged. It retains high-tension and contaminated histories for extended periods, and the persistent-state format stores substrate records with other chunk-local state.

Applying an arbitrary maximum to `substrateStates` would lose state that is currently intended to evolve or be restored. The repository has no lossless substrate archive capable of supporting a strict resident-memory cap. The ecological `RegionPersistentState` limits are not a limit on `ChunkTensionData` substrate states.

No long-duration memory run, overflow test, archive/reload test, or loss-of-history test was performed. AWE-9 criterion for explicit retention policy and governed cardinality remains unmet.
