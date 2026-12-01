# DEFERRED_API_WORK.md — Intentionally deferred UTD API work

**Date recorded:** 2026-11-21
**Context:** After Phase F (four core snapshots) and the five-gap remediation pass that added
SubstrateSnapshot, ModalSnapshot, EndogenousCouplingSnapshot, UTDEventProvider, and wired
SUCCESSION_CHANGED. This document records what was deliberately left for a later phase and why.

---

## D1 — SUBSTRATE_DISTURBED event not yet wired

**What:** `UTDEventType.SUBSTRATE_DISTURBED` is defined and documented. It is not yet emitted.

**Why deferred:** The natural emission point is `SubstrateEventSink.apply()` and
`ChunkTensionData.addInstantaneousImpulse()`. Both are in hot paths that execute every few ticks
per loaded chunk. Adding an event emission there requires confirming the allocation cost is
acceptable and that the event is not emitted so frequently it floods subscribers with noise.
The correct approach is to gate emission on a minimum magnitude threshold and measure the
overhead before wiring production.

**What is needed to unblock:** A short profiling pass confirming per-emission cost at scale,
plus a chosen minimum-magnitude threshold for emission.

---

## D2 — ACTUATOR_EXECUTED event not yet wired

**What:** `UTDEventType.ACTUATOR_EXECUTED` is defined and documented. It is not yet emitted.

**Why deferred:** `FieldActuatorRegistry.actuateAll()` already calls
`ExperimentLogger.logActuatorInvocation()` for telemetry. Adding a public event requires
deciding the event payload schema (which actuator fields to expose), ensuring the emission does
not add significant overhead to the actuator loop, and confirming that actuator outcome
information is reliably available at the emission point.

**What is needed to unblock:** Payload schema decision (actuatorId + outcome string is the
current placeholder; a richer structured payload may be needed), plus overhead measurement.

---

## D3 — Spatial dynamics not exposed

**What:** `SpatialStencil` neighbourhood geometry and raw per-neighbour transport values are
not exposed. `SemanticSnapshot` already exposes the derived spatial signals (`transportBiasX`,
`transportBiasZ`, `avgNeighborTransport`, `localGradient`, `localDensity`) which are the
interpretable form of spatial dynamics.

**Why deferred:** Raw stencil values require understanding UTD's internal stencil geometry to
interpret. The derived form in `SemanticSnapshot` is the correct abstraction level for
companions. If a specific use case emerges that requires raw neighbour-level data, a targeted
`SpatialSnapshot` can be added then.

**What is needed to unblock:** A concrete companion use case that cannot be satisfied by the
existing derived signals.

---

## D4 — Mob conditioning state not exposed

**What:** `MobConditioningEngine` conditioning state, species-specific modifiers, and
behaviour adjustments are not exposed.

**Why deferred:** OD-06 (mob conditioning default decision) is unresolved. Exposing a
conditioning state API before the system is confirmed active and stable would document
something that is effectively off. The right time to add this is after OD-06 lands and the
system is validated.

**What is needed to unblock:** OD-06 owner decision.

---

## D5 — Historical records beyond RegionHistory counters

**What:** Disturbance history, substrate state transitions, and telemetry provenance are not
exposed through the API.

**Why deferred:** The telemetry pipeline is designed for the replay system and research
analysis, not real-time companion consumption. The six `RegionHistory` counters already
exposed in `RegionSnapshot` cover the companion use cases identified so far. Full disturbance
history would require either a persistent per-chunk log (expensive) or a telemetry replay
query (a different abstraction entirely).

**What is needed to unblock:** A concrete companion requirement that cannot be served by the
existing history counters.

---

## D6 — GlobalSnapshot is thin

**What:** `GlobalSnapshot` has 9 fields: mean/max tension, variance, activeFraction,
meanDepth, meanMemory, stormActive, corruptionLevel. Active region count, scheduler status,
epoch identifier, and queue depth are not exposed.

**Why deferred:** Active region count and epoch identifier are operational diagnostics. They
are useful for monitoring tools but not for gameplay companions. If a monitoring/diagnostics
companion is built, `GlobalSnapshot` can be extended additively (no contract bump needed for
additive fields).

**What is needed to unblock:** A monitoring companion requirement or a decision to expose
epoch identifiers for telemetry correlation.

---

## D7 — Source registration and rate limiting remain in the integration layer

**What:** The public `SubstrateEventSink` does not enforce source registration or per-source
rate limiting. These are implemented inside the Phase G integration layer for Scriptor and
JustQuests but are not part of the public API contract.

**Why deferred:** This was an explicit owner decision (D-G4 resolution). Promoting source
registration and rate limiting into the public API is a contract change requiring its own
phase, differential tests, and evidence package.

**What is needed to unblock:** An explicit owner decision to promote this into the public API,
followed by a dedicated implementation phase.

---

## Summary table

| ID | Gap | Blocker | Effort |
|----|-----|---------|--------|
| D1 | SUBSTRATE_DISTURBED not wired | Profiling + magnitude threshold decision | Small |
| D2 | ACTUATOR_EXECUTED not wired | Payload schema + overhead measurement | Small |
| D3 | Spatial dynamics not exposed | No concrete companion use case yet | Small when needed |
| D4 | Mob conditioning not exposed | OD-06 owner decision | Medium |
| D5 | Full disturbance history not exposed | No concrete companion requirement | Medium–Large |
| D6 | GlobalSnapshot thin | No monitoring companion requirement | Small |
| D7 | Source registry / rate limiting in integration layer only | Owner decision to promote to public API | Medium |
