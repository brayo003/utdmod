# AWE-9 Gate Status — Initial Assessment (Superseded)

> **Revision notice:** the initial assessment below predates implementation. Its statements that no implementation or campaign was run are no longer current. The final status is recorded in `AWE9_PERFORMANCE_AND_GATE_REPORT.md`.

## Verdict: INCOMPLETE

The preservation baseline and production source audit are complete. No implementation or AWE-9 performance campaign was run because the source audit found correctness-critical architectural contracts that a bounded scheduler or state cap would break unless first redesigned explicitly. The user prompt itself requires stopping and documenting such a conflict instead of choosing a semantics-changing shortcut.

### What is established

- Every-tick scans: `TensionManager.recompute` and `TensionServerTick.tickWraithSpawns` traverse retained substrate state. Integration candidate collection, full-map deep snapshots in integration and interpretation, and periodic region reconstruction add O(N) passes.
- The worst spatial cost has a concrete source-backed amplification: `RegionManager.getRegionForChunk` linearly scans region membership despite an already maintained chunk-to-region map. This is a strong, directly fixable hotspot, but not the only AWE-9 defect.
- Current substrate integration uses an old-state snapshot and publishes all new values after calculation. Incremental per-tick commits would change neighbor and transport semantics.
- Current state containers expose mutable maps, key sets and state objects, preventing reliable incremental aggregates/queues until writes are encapsulated.
- Region split/merge identity and lifecycle are computed in a whole-graph refresh. Bounded jobs need an atomic staged-result/query policy.
- A hard substrate-state cap cannot preserve dormant state with the present one-map persistence design; arbitrary eviction or rejected state creation loses history.
- Dormant catch-up itself has per-unit limits, but fan-out across many units lacks a global invocation budget.

### Work not performed

No production changes, test changes, AWE-9 scale run, new queue/backlog experiment, retention migration, live validation, or AWE-7 post-change replay occurred. Consequently AWE-8/AWE-9 before-after comparisons do not exist. AWE-8 evidence is intact.

### Next implementation sequence

1. Define a controlled, versioned mutation API for substrate state and loaded membership.
2. Specify a staged integration epoch preserving shared old-state reads and atomic commit, including inputs arriving during an epoch.
3. Specify bounded region connectivity jobs and old-snapshot query semantics while jobs run.
4. Decide lossless archival or explicit admission behavior for a substrate resident-state limit.
5. Then implement/test incremental metrics and queues; fix indexed region lookup; profile spatial stages; implement retention and subsystem budgets.
6. Rerun all regression suites, AWE-7 digest, persistence continuation, and the unchanged four-scale AWE-8 workload.
7. Prepare/run live Minecraft validation only after headless gate closure and explicit authorization.

Without these contracts, a code patch that reports a bounded queue or hard cap would be misleading: it could bound iteration by changing the simulation or losing persisted history.

## Final status after implementation and validation

Two safe remediations were implemented: incremental global metric aggregation and indexed region ownership lookup. The unchanged AWE-8 component workload was rerun at 16, 64, 256 and 1,024 regions; the AWE-7 digest and full test suite pass. The remaining full-state scans, synchronous integration and region reconstruction, missing state cardinality policy, and absent global processing budgets mean the AWE-9 gate is **INCOMPLETE**. See `ACCEPTANCE_MATRIX.csv` for per-criterion status and `AWE9_PERFORMANCE_AND_GATE_REPORT.md` for evidence and limitations.
