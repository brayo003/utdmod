# A5 — Companion API Reference and Test Coverage

**Workstream:** A (Public API completion), A5
**Specification:** `check.txt` §A5 ("API documentation" + tests)
**Date:** 2026-11-21
**Execution mode:** Headless. No Minecraft launch. Git read-only.
**Baseline:** 170 suites / 1344 tests / 0 failures.

Evidence tags: `[SRC]` source; `[TEST]` automated run; `[INFER]` reasoned; `[RUNTIME-UNVERIFIED]`.

---

## 1. Package layout — `[SRC]`

`com.utdmod.api` (state/actuation/event boundary) — 22 files:

- **State (read):** `UTDStateProvider`, `DefaultUTDStateProvider`, and the seven snapshot records
  `SubstrateSnapshot`, `SemanticSnapshot`, `ModalSnapshot`, `EcologySnapshot`,
  `EndogenousCouplingSnapshot`, `RegionSnapshot`, `GlobalSnapshot`, plus `SnapshotAvailability`,
  `CapabilityDescriptor`.
- **Actuation (write):** `UTDActuationProvider`, `DefaultUTDActuationProvider`, `ActuationRequest`,
  `ActuationValidation`, `ActuationOutcome`, `ActuationRejectReason`.
- **Events:** `UTDEventProvider`, `DefaultUTDEventProvider`, `UTDEventType`, `UTDEvent`,
  `SubstrateEvent`, `SubstrateEventSink`, `SubstrateEventValidator`, `SubstrateSourceRegistry`.
- **Legacy:** `UTDEnvironmentApi` (read-only middleware, kept for compatibility).
- **Example:** `example/CompanionCropGrowthAdapter` (illustrative, not registered).

## 2. Entry points — `[SRC]`

| API | Factory | Kind |
|-----|---------|------|
| `UTDStateProvider` | `UTDStateProvider.serverThreadProvider()` | read-only snapshots |
| `UTDActuationProvider` | `UTDActuationProvider.serverThreadProvider()` | bounded writes |
| `UTDEventProvider` | `UTDEventProvider.instance()` | subscription callbacks |
| `UTDEnvironmentApi` | static methods | legacy read-only |

All are static singletons. No companion installs its own provider.

## 3. Availability semantics — `[SRC]`

`SnapshotAvailability` has four values: `AVAILABLE`, `UNINITIALIZED`, `NO_REGION`, `UNAVAILABLE`.

| Situation | Result | Note |
|-----------|--------|------|
| Null world / null pos | `Optional.empty()` | never throws |
| Unloaded chunk | `Optional.empty()` | chunk is never force-loaded |
| Loaded chunk, no stored state | present + `UNINITIALIZED` | not an empty Optional |
| Loaded chunk, modal disabled | present + `UNAVAILABLE` | `[SRC]` used by `getModal` |
| Loaded chunk + substrate, no region | present + `NO_REGION` | `getRegion` only |
| World present, global always valid | present + `AVAILABLE` | `getGlobal` never `UNINITIALIZED` |

> Correction to the interface Javadoc (finding F1 in `A1_STATE_API_AUDIT.md`): `UNAVAILABLE`
> denotes *both* "no world was supplied" and "the family is disabled in this configuration"
> (modal). The code is authoritative and correct; only the class-level description was incomplete.

## 4. Versioning — `[SRC]`

- `UTDStateProvider.API_VERSION = 1`, `UTDActuationProvider.API_VERSION = 1`,
  `UTDEnvironmentApi.API_VERSION = 1`, `SubstrateEvent.SCHEMA_VERSION = 1`.
- Rule: additive fields/methods do **not** bump the version; a breaking change to an existing
  method's contract does. A companion compares `getApiVersion()` against the constant and refuses
  an incompatible build.

## 5. Event catalogue — `[SRC]`

| Type | Wired from | Status |
|------|-----------|--------|
| `SUCCESSION_CHANGED` | `RegionEcologyManager.stepLocalEcology` | wired |
| `SUBSTRATE_DISTURBED` | `SubstrateEventSink.apply` | wired (D1) |
| `ACTUATOR_EXECUTED` | `FieldActuatorRegistry.actuateAll` | wired (D2) |
| `REGION_CREATED` | `RegionManager.applyCommittedRegions` | wired (A3) |
| `REGION_DESTROYED` | `RegionManager.applyCommittedRegions` | wired (A3) |
| `REGION_MERGED` | `RegionManager.applyCommittedRegions` | wired (A3) |
| `REGION_STATE_CHANGED` | `RegionManager.applyCommittedRegions` | wired (A3) |

`[SRC]` A throwing listener is caught and silenced; all subscriptions are dropped on
SERVER_STOPPING.

## 6. Test coverage matrix — `[TEST]`

| Area | Test class | Result |
|------|-----------|--------|
| State provider contract (thread, force-load, immutability, singleton, capabilities) | `UTDStateProviderTest` | pass |
| Snapshot DTO factories + availability + capability distinctness | `NewSnapshotDtosTest` | pass |
| Legacy API boundary (availability, listener lifecycle, write guards, publish-before-notify) | `ApiBoundaryRegressionTest` | pass |
| Actuation provider (reject reasons, dry-run, sink acceptance, outcome history) | `UTDActuationProviderTest` | pass |
| Source registry + rate limiting | `SubstrateSourceRegistryTest` | pass |
| Substrate event contract / input bounds | `SubstrateEventContractTest` | pass |
| Event provider (subscription, filtering, throw isolation) | `UTDEventProviderTest` | pass |
| Region lifecycle events (payload, filtering, dual-API wiring, publish ordering) | `RegionLifecycleEventTest` | pass |
| Legacy region-change listener | `UTDEnvironmentApiTest` | pass |

`[INFER]` Coverage is behavioural for pure logic and structural (source-contract assertions) for the
paths that need a live server or a live world. `[RUNTIME-UNVERIFIED]` server-thread throw, live sink
application and live region churn.

## 7. Companion usage pattern — `[SRC]`

```
// read
UTDStateProvider p = UTDStateProvider.serverThreadProvider();
p.getEcology(world, pos).ifPresent(s -> { if (s.availability() == AVAILABLE) { ... } });

// write (bounded)
UTDActuationProvider a = UTDActuationProvider.serverThreadProvider();
ActuationOutcome out = a.submit(request);   // ACCEPTED only if the sink applied it

// observe
UTDEventProvider.instance().subscribe(EnumSet.of(UTDEventType.REGION_CREATED), ev -> { ... });
```

## 8. Evidence tags

- `[SRC]` all files in §1–§5.
- `[TEST]` the nine classes in §6; baseline suite green.
- `[RUNTIME-UNVERIFIED]` live-server paths.
