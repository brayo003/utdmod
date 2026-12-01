# A2 / A3 — Actuation Provider and Region Lifecycle Events

**Workstream:** A (Public API completion), A2 + A3
**Specification:** `check.txt` §A2 (UTDActuationProvider), §A3 (region lifecycle events)
**Date:** 2026-11-21
**Execution mode:** Headless engineering only. No Minecraft launch. Git read-only.
**Baseline:** 170 suites / 1344 tests / 0 failures.

Evidence tags: `[SRC]` source; `[TEST]` automated run; `[INFER]` reasoned; `[RUNTIME-UNVERIFIED]`.

---

## A2 — `UTDActuationProvider`

### 1. What was added

`[SRC]` `public interface UTDActuationProvider` (`src/main/java/com/utdmod/api/UTDActuationProvider.java`),
`API_VERSION = 1`, plus its DTOs and the default implementation:

| File | Role |
|------|------|
| `UTDActuationProvider.java` | Public write interface: `validate`, `submit`, `getOutcome`, `serverThreadProvider()`, `clearOutcomes()` |
| `ActuationRequest.java` | Immutable request record (world, sourceId, eventType, chunk, aspect inputs, disturbance magnitude) |
| `ActuationValidation.java` | Dry-run result (accepted flag, reject reason, detail) |
| `ActuationOutcome.java` | Submission result (status, requestId, reject reason, detail) |
| `ActuationRejectReason.java` | Reject enum |
| `DefaultUTDActuationProvider.java` | Implementation; bounded insertion-ordered outcome history |

`[SRC]` The provider is the *write* half of the companion architecture and delegates to the frozen
internal gate `UTDIntegrationActuation`, whose chain is: world → server thread → registered source →
loaded (never force-loaded) target chunk → per-source/chunk rate limit → input validation → core
`SubstrateEventSink.apply()`. An unregistered source never reaches the sink. `[SRC]`
`validate(...)` is a read-only dry-run that consumes no rate-limit slot; `submit(...)` is
synchronous and returns `ACCEPTED` only when the sink actually applied the event.

### 2. Verification — `[TEST]`

`[TEST]` `UTDActuationProviderTest` — 17 tests (green): null-world / off-thread / unregistered-source
rejection, dry-run non-consumption, synchronous accept, bounded outcome history, `getOutcome`
correlation, `clearOutcomes` lifecycle, and capability/version contract. `[TEST]`
`SubstrateSourceRegistryTest` and `SubstrateEventContractTest` cover source registration and input
bounds.

`[RUNTIME-UNVERIFIED]` no live server submission was performed (live validation prohibited).

---

## A3 — Region lifecycle events

### 3. What was added

`[SRC]` Four event types were added to `UTDEventType`:
`REGION_CREATED`, `REGION_DESTROYED`, `REGION_MERGED`, `REGION_STATE_CHANGED`, each with a
documented payload mapping to `UTDEvent` fields (identity, previous/new state, age, chunk count, and
`mergedIntoIdentity` for merges). `[SRC]` `UTDEvent.regionEvent(...)` is the factory.

`[SRC]` `RegionManager.applyCommittedRegions` routes all four through one shared
`dispatchRegionLifecycle(...)` helper that (a) preserves the legacy
`UTDEnvironmentApi.notifyRegionChange(...)` listener API and (b) additionally calls
`UTDEventProvider.emit(...)`. `[SRC]` Dispatch happens **after** the atomic
`publishRegions(nextRegions, nextRegionByChunk)` call, so a subscriber that queries
`UTDStateProvider` inside its callback observes the committed state.

### 4. Verification — `[TEST]`

`[TEST]` `RegionLifecycleEventTest` — 8 tests (green):

| Case | Test |
|------|------|
| All four types advertised as supported | `allRegionLifecycleTypesAreSupported` |
| Payload mapping (identity + state transition) | `regionEventCarriesIdentityAndStateTransition` |
| Merge carries the target identity | `mergedEventCarriesMergeTarget` |
| Delivery + type filtering | `regionLifecycleEventDeliveredToSubscriber`, `regionLifecycleEventNotDeliveredToUnrelatedSubscriber` |
| Both APIs receive events; single dispatch helper | `regionManagerDeliversToBothApis` |
| Every lifecycle type mapped | `regionManagerMapsEveryLifecycleType` |
| Notify only after atomic publish | `notificationHappensAfterCommittedPublication` |

The wiring tests are structural (source-contract assertions) because the connectivity walk needs a
live world; the delivery/filtering/payload tests are behavioural through the provider. `[INFER]` The
legacy `RegionChangeListener` behaviour is unchanged (same order, same four triggers).

---

## 5. Evidence tags

- `[SRC]` `UTDActuationProvider` + DTOs, `DefaultUTDActuationProvider`, `UTDIntegrationActuation`,
  `UTDEventType`, `UTDEvent.regionEvent`, `RegionManager.dispatchRegionLifecycle`.
- `[TEST]` `UTDActuationProviderTest` (17), `RegionLifecycleEventTest` (8), `SubstrateSourceRegistryTest`,
  `SubstrateEventContractTest`; baseline suite green.
- `[RUNTIME-UNVERIFIED]` live submission + live region churn.
