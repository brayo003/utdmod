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
acceptable and that the event is not emitted so frequently it floods subscribers. The correct
approach is to gate emission on a minimum magnitude threshold and measure the overhead before
wiring production.

**What is needed to unblock:** A short profiling pass confirming per-emission cost at scale,
plus a chosen minimum-magnitude threshold for emission.

---

## D2 — ACTUATOR_EXECUTED event not yet wired

**What:** `UTDEventType.ACTUATOR_EXECUTED` is defined and documented. It is not yet emitted.

**Why deferred:** `FieldActuatorRegistry.actuateAll()` already calls
`ExperimentLogger.logActuatorInvocation()` for telemetry. Adding a public event requires
deciding the event payload schema (which actuator fields to expose), ensuring emission does
not add significant overhead to the actuator loop, and confirming that actuator outcome
information is reliably available at the emission point.

**What is needed to unblock:** Payload schema decision (actuatorId + outcome string is the
current placeholder; a richer structured payload may be needed), plus overhead measurement.

---

## D3 — Spatial dynamics not exposed

**What:** `SpatialStencil` neighbourhood geometry and raw per-neighbour transport values are
not exposed.

**Why deferred:** `SemanticSnapshot` already exposes the derived spatial signals
(`transportBiasX`, `transportBiasZ`, `avgNeighborTransport`, `localGradient`, `localDensity`),
which are the interpretable form of spatial dynamics. Raw stencil values require understanding
UTD's internal stencil geometry to use meaningfully. If a concrete companion use case emerges
that cannot be satisfied by the derived signals, a targeted `SpatialSnapshot` can be added then.

**What is needed to unblock:** A concrete companion use case that cannot be satisfied by the
existing derived signals in SemanticSnapshot.

---

## D4 — Mob conditioning state not exposed

**What:** `MobConditioningEngine` conditioning state, species-specific modifiers, and behaviour
adjustments are not exposed through the public API.

**Why deferred:** OD-06 (mob conditioning default decision) is unresolved. Exposing a
conditioning state API before the system is confirmed active and stable would document
something that is effectively off in default configuration.

**What is needed to unblock:** OD-06 owner decision, followed by confirming the system is
operational.

---

## D5 — Full disturbance history not exposed

**What:** Per-chunk disturbance history, substrate state transitions, and telemetry provenance
records are not accessible through the public API. The six `RegionHistory` counters in
`RegionSnapshot` are the current historical surface.

**Why deferred:** The telemetry pipeline is designed for the replay system and research
analysis, not real-time companion consumption. Full disturbance history would require either a
persistent per-chunk log (expensive at scale) or a telemetry replay query (a different
abstraction entirely). The existing history counters cover the companion use cases identified
so far.

**What is needed to unblock:** A concrete companion requirement that cannot be served by the
existing RegionHistory counters.

---

## D6 — GlobalSnapshot is thin on operational state

**What:** `GlobalSnapshot` exposes 9 fields. Active region count, scheduler status, epoch
identifier, and queue depth are absent.

**Why deferred:** These are operational diagnostics, not gameplay state. A monitoring companion
could use them, but no such companion is in the current scope. GlobalSnapshot fields are
additive — they can be added without a contract version bump when a concrete need arises.

**What is needed to unblock:** A monitoring companion requirement or a decision to expose epoch
identifiers for telemetry correlation.

---

## D7 — Source registration and rate limiting remain in the integration layer only

**What:** The public `SubstrateEventSink` does not enforce source registration or per-source
rate limiting. These are implemented inside the Phase G integration layer for Scriptor and
JustQuests but are not part of the public API contract.

**Why deferred:** This was an explicit owner decision (D-G4 resolution, 2026-11-21). Promoting
source registration and rate limiting into the public API is a contract change requiring its
own phase, differential tests, and evidence package.

**What is needed to unblock:** An explicit owner decision to promote this into the public API,
followed by a dedicated implementation phase.

---

## Summary

| ID | Gap | Status | Notes |
|----|-----|--------|-------|
| D1 | SUBSTRATE_DISTURBED not wired | **DONE** | Wired from SubstrateEventSink.apply |
| D2 | ACTUATOR_EXECUTED not wired | **DONE** | Wired from FieldActuatorRegistry.actuateAll |
| D3 | Spatial dynamics not exposed | Deferred | No concrete use case; derived signals in SemanticSnapshot cover known needs |
| D4 | Mob conditioning not exposed | Deferred | OD-06 owner decision required |
| D5 | Full disturbance history | Deferred | No concrete companion requirement |
| D6 | GlobalSnapshot thin | **DONE** | activeRegionCount added |
| D7 | Source registry / rate limiting in integration layer only | **DONE** | SubstrateSourceRegistry added to public API |
