# UTD Existing-Architecture Viability Investigation

**Commit**: `78c0776`  
**Mode**: Read-only w.r.t. production UTD / MARL code  
**Question**: Does the existing V0 substrate architecture contain a functioning mechanism for indirect multi-agent coordination?

## Workstreams

| ID | Focus | Directory |
|----|-------|-----------|
| A | A/D environmental feedback & cross-agent causality | `workstream_A_AD_FEEDBACK/` |
| B | S-mediated modulation & reachability | `workstream_B_S_MODULATION/` |
| C | Spatial persistence & transport | `workstream_C_SPATIAL_TRANSPORT/` |
| D | Reproduction & Python/Java parity | `workstream_D_IMPLEMENTATION_VALIDATION/` |
| E | Agent interface & learnability | `workstream_E_AGENT_INTERFACE/` |

## Key deliverables

- `EXECUTIVE_RESEARCH_DECISION.md` — final verdict (RESULT 1–4)
- `SOURCE_IMPLEMENTATION_MAP.md` — code map
- `CAUSAL_ARCHITECTURE_MAP.md` — integrated causal graph
- `CROSS_IMPLEMENTATION_PARITY.md` — Python vs Java
- `integration/` — pathway comparison and decision artifacts
- `manifests/SOURCE_REVISION.json` — pre-experiment revision record

## Authority

Experiments execute against the **frozen Python V0_PRODUCTION** stack unless otherwise stated. Java findings are source-parity only when runtime is unavailable.
