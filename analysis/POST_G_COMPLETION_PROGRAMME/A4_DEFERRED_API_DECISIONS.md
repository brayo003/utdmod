# A4 — Deferred-API Decisions (D1–D7)

**Workstream:** A (Public API completion), A4
**Specification:** `check.txt` §A4 ("D3/D4/D5/D6 decisions")
**Date:** 2026-11-21
**Execution mode:** Headless read-only review. No Minecraft launch. Git read-only.

Evidence tags: `[SRC]` source; `[TEST]` automated run; `[INFER]` reasoned; `[DECISION]` recorded call.

---

## 1. Purpose

`DEFERRED_API_WORK.md` records seven intentionally deferred API gaps (D1–D7). A4 closes the
decision for the four still-open items named by the spec (D3/D4/D5/D6) and re-confirms the status of
D1/D2/D7. This document *records decisions*; it does not change the API contract.

## 2. Status re-audit — `[SRC]`

| ID | Item | Status in this tree | Evidence |
|----|------|---------------------|----------|
| D1 | `SUBSTRATE_DISTURBED` wiring | **Completed** | `[SRC]` `SubstrateEventSink.apply` emits `UTDEvent.substratDisturbed(...)` (`SubstrateEventSink.java:93`); `UTDEventType` Javadoc marks "D1, completed". |
| D2 | `ACTUATOR_EXECUTED` wiring | **Completed** | `[SRC]` `FieldActuatorRegistry.actuateAll` emits `UTDEvent.actuatorExecuted(...)` (`FieldActuatorRegistry.java:58`); Javadoc marks "D2, completed". |
| D3 | Spatial stencil not exposed | Open | `[SRC]` derived signals only (`SemanticSnapshot.transportBiasX/Z`, `avgNeighborTransport`, `localGradient`, `localDensity`). |
| D4 | Mob conditioning not exposed | Open | `[SRC]` no conditioning state on any snapshot. |
| D5 | Full disturbance history not exposed | Open | `[SRC]` `RegionSnapshot` exposes the six `RegionHistory` counters only. |
| D6 | `GlobalSnapshot` thin | **Partially resolved** | `[SRC]` `GlobalSnapshot.activeRegionCount` added and populated from `RegionManager.getRegions().size()` (`DefaultUTDStateProvider.java:273`). Epoch id / scheduler status / queue depth still absent. |
| D7 | Source registry / rate limiting in integration layer | Open (by owner decision D-G4) | `[SRC]` enforced in `UTDIntegrationActuation` + `ActuationRateLimiter`, not in the public `SubstrateEventSink`. |

`[INFER]` `DEFERRED_API_WORK.md` is stale for D1/D2/D6 — it was written before those were wired.
This is a documentation drift, not a code defect.

## 3. Decisions

### D3 — Do not expose raw spatial stencil — `[DECISION]`
Keep deferred. `[INFER]` The derived signals already in `SemanticSnapshot` are the correct
abstraction for companions; raw neighbour-level values require intimate knowledge of UTD's stencil
geometry and would couple companions to internal layout. Rejected: adding a `SpatialSnapshot` with
no concrete consumer. Revisit only if a companion use case cannot be met by the derived signals.

### D4 — Do not expose mob conditioning — `[DECISION]`
Keep deferred, **blocked on OD-06**. `[SRC]` `MobConditioningEngine`/`MobConditioningService` exist
under `com.utdmod.mob`, but exposing a state API before OD-06 resolves whether conditioning is
active/stable would document a possibly-off subsystem. No snapshot field added.

### D5 — Do not expose full disturbance history — `[DECISION]`
Keep deferred. `[SRC]` `RegionSnapshot` already exposes the six `RegionHistory` counters; the
telemetry pipeline is the correct home for full history (it is built for replay/research, not
real-time companion reads). Rejected: a persistent per-chunk disturbance log (cost) or a telemetry
replay query (different abstraction). Revisit on a concrete companion requirement.

### D6 — `GlobalSnapshot` extension — `[DECISION]`
Close the "thin" part as **partially resolved**, keep the remainder deferred. `[SRC]` the
additive `activeRegionCount` field is already exposed and populated. `[DECISION]` do **not** add
epoch identifier / scheduler status / queue depth now — these are operational diagnostics with no
gameplay-companion consumer, and adding them would document internal scheduler structure the owner
has not approved. Additive-only, so no contract bump is required if a monitoring companion later
needs them.

### D7 — Keep source registration / rate limiting in the integration layer — `[DECISION]`
Keep deferred. This is the explicit owner decision D-G4: promoting source registration and rate
limiting into the public API is a contract change requiring its own phase, differential tests and
evidence package. A4 does not reopen it.

## 4. Contract impact

`[INFER]` No A4 decision changes the public contract, so `UTDStateProvider.API_VERSION` /
`UTDActuationProvider.API_VERSION` remain `1`. D1/D2/D6 changes were additive (new event factories /
new record field) and therefore did not require a bump, consistent with the documented versioning
rule.

## 5. Evidence tags

- `[SRC]` `SubstrateEventSink`, `FieldActuatorRegistry`, `UTDEvent`, `UTDEventType`, `GlobalSnapshot`,
  `DefaultUTDStateProvider`, `UTDIntegrationActuation`, `ActuationRateLimiter`, `DEFERRED_API_WORK.md`.
- `[DECISION]` D3/D4/D5/D6 dispositions recorded in §3.
- `[TEST]` baseline suite green (170 suites / 1344 tests / 0 failures).
