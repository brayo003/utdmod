# Phase 6C architecture design

The source tree still has disconnected policy, contribution, observation, outcome, and telemetry components. This phase repaired telemetry error visibility only. No final entity-to-outcome architecture is implemented, so no operational execution diagram is asserted. Intended unimplemented chain:

```mermaid
flowchart LR
  F[Fabric entrypoint] --> C[TaskDConfig]
  C --> L[Task D server scheduler: absent]
  L --> P[Producer entity: absent]
  P --> S[Authoritative ChunkTensionData]
  S --> R[Receiver entity: absent]
  R --> O[10-D observation adapter]
  O --> M[Frozen policy/controller]
  M --> A[Actual Minecraft action: absent]
  A --> B[Block collection objective: absent]
  B --> T[Durable telemetry]
```

This diagram distinguishes existing callable components from missing runtime edges; it is not evidence of execution.
