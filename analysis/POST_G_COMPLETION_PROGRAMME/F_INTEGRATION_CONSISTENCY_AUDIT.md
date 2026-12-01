# F — Integration-wide Consistency & Optional-Dependency Isolation Audit

Programme: `POST_G_COMPLETION_PROGRAMME`
Workstream: F — *Integration-wide consistency & optional dependency isolation checks*
Scope: read-only static audit of the companion/integration layer. No production code was changed.
Tag legend: `[SRC]` verified from source, `[TEST]` verified by an automated test, `[INFER]` architectural
inference, `[RUNTIME-UNVERIFIED]` not exercised in a live Minecraft client (out of scope; B-27 blocked).

---

## 0. Surfaces under audit

The integration layer is the only place where a companion mod may influence UTD state. Four
boundary surfaces are audited here:

| # | Surface | Files |
|---|---------|-------|
| S1 | Public write API adapter | `api/UTDActuationProvider`, `api/DefaultUTDActuationProvider`, `api/ActuationRequest`, `api/ActuationOutcome`, `api/ActuationRejectReason`, `api/ActuationValidation` `[SRC]` |
| S2 | Integration gate + sink | `integration/UTDIntegrationActuation`, `api/SubstrateEventSink`, `api/SubstrateEventValidator`, `api/SubstrateEvent` `[SRC]` |
| S3 | Dual source registry | `integration/IntegrationSourceRegistry`, `api/SubstrateSourceRegistry` `[SRC]` |
| S4 | Optional-dependency bootstrap | `integration/IntegrationManager`, `integration/jade/UTDJadePlugin`, `resources/fabric.mod.json`, `build.gradle` `[SRC]` |

---

## 1. S1 ↔ S2 — the write path is a single, non-divergent chain

`[SRC]` `DefaultUTDActuationProvider` is a *thin* adapter, not a second implementation:

- `submit(ActuationRequest)` → `UTDIntegrationActuation.submit(world, sourceId, eventType, target,
  aspectInputs, magnitude, tick)` then maps the gate `Result` into `ActuationOutcome`
  (`DefaultUTDActuationProvider.java:57-77`).
- `validate(ActuationRequest)` → `UTDIntegrationActuation.validate(...)` (read-only dry-run)
  (`DefaultUTDActuationProvider.java:46-55`).
- `mapReason(...)` is a total `switch` over the gate's `RejectReason` — all 7 constants map
  one-to-one to `ActuationRejectReason`, and `null` falls back to `SINK_REJECTED`
  (`DefaultUTDActuationProvider.java:108-121`). No reason can be silently lost. `[SRC]`

`[SRC]` The gate is the sole authority: `UTDIntegrationActuation` performs the ordered pre-check
chain (world → server thread → valid+loaded chunk without force-load → registered source → rate
limit) and then delegates to `SubstrateEventSink.apply`, whose own validator enforces dimension
match, magnitude cap and aspect bounds (`UTDIntegrationActuation.java:24-32`). Both the public
provider and the internal gate share **one** `ActuationRateLimiter` instance
(`UTDIntegrationActuation.java:69-70`), so a dry-run `validate()` cannot be used to bypass a later
`submit()` limit (validate is documented non-consuming; `[INFER]` this holds because both share
`preCheck`). `[SRC]`

**Consistency conclusion:** there is exactly one authorisation path
(`UTDActuationProvider → DefaultUTDActuationProvider → UTDIntegrationActuation → SubstrateEventSink`).
The public API cannot diverge from the gate because it owns no validation logic of its own.
`[SRC]`

`[TEST]` `IntegrationActuationCoreTest` covers: register idempotency, malformed-id rejection,
unregistered-source rejection before world access, null-world rejection, per-chunk/per-source
limiter independence, limiter boundedness under many chunks, loaded-chunk check without force-load
(frequency-stable), server-thread guard delegating to the sink, and "rejected result never reports
success" (10 tests).

---

## 2. S3 — dual-registry consistency is explicitly reconciled

`[SRC]` Two source tables exist and must agree:

- **Private (integration):** `IntegrationSourceRegistry.REGISTERED` — gates the integration layer.
- **Public (core):** `SubstrateSourceRegistry.registeredSources` — enforced by `SubstrateEventSink`
  when `isEnforcementEnabled()`.

`[SRC]` `IntegrationSourceRegistry.register(id)` validates the id with
`Identifier.tryParse`, adds it to the private set, and on first insertion **mirrors** it into the
public registry via `mirrorIntoPublicRegistry` (guarded, idempotent) — so a companion source is
known to *both* tables, and the sink can never reject it as `UNREGISTERED_SOURCE` after the
integration layer accepted it (`IntegrationSourceRegistry.java:43-80`).

`[SRC]` Divergence risk on same-JVM world reload is handled: `SERVER_STOPPING` calls
`SubstrateSourceRegistry.clearAll()` (`UTDMod.java:136`), which clears the *public* table but not the
integration table. To prevent the two from diverging, `SERVER_STARTED` calls
`IntegrationSourceRegistry.resyncPublicRegistry()` (`UTDMod.java:114-118`), which re-asserts every
integration source into the public table (idempotent, guarded). `[SRC]`

**Lifecycle invariant:** after any `SERVER_STARTED`, `IntegrationSourceRegistry.registered() ⊆
SubstrateSourceRegistry.isRegistered(·)`. The reverse is not required (a third-party mod may register
only in the public table). `[INFER]`

`[TEST]` `IntegrationActuationCoreTest.registerAcceptsValidIdsAndIsIdempotent` exercises the mirror;
`SubstrateSourceRegistry` clear/re-register behaviour is covered by its own suite. `[TEST]`

---

## 3. S4 — optional-dependency isolation

`[SRC]` UTD's `main` entrypoint (`UTDMod:75`) never references a companion-typed class. It calls
`IntegrationManager.registerOptionalIntegrations()`, which for each companion:

1. checks `FabricLoader.getInstance().isModLoaded(modId)` under a `Throwable` guard
   (`integration/IntegrationManager.java:63-70`), then
2. only if present, loads the isolated class by name (`Class.forName`) and invokes its `register()`
   reflectively, catching `Throwable` and degrading to "integration off"
   (`IntegrationManager.java:45-60`). `[SRC]`

This guarantees an absent or partially-present companion can never cause a `NoClassDefFoundError`
in UTD startup. `[SRC]`

`[SRC]` Jade uses a **separate entrypoint key** (`"jade": ["com.utdmod.integration.jade.UTDJadePlugin"]`
in `fabric.mod.json:12`) so the plugin class is only resolved by Jade's own loader when Jade is
present — it is never on the `main` path. `[SRC]`

`[SRC]` All three companions are declared `modCompileOnly` in `build.gradle` and listed under
`suggests` (not `depends`) in `fabric.mod.json:19-23`, so none is a runtime hard requirement. `[SRC]`

`[TEST]` `IntegrationManagerTest.fullBootstrapIsASafeNoOpWhenNoCompanionIsPresent` asserts
`registerOptionalIntegrations()` completes without throwing and that `jade` is not present in the
test runtime — i.e. the companion-free path is proven to be a no-op in a Fabric-Loader-absent
runtime. `[TEST]`

---

## 4. S1/S2 — lifecycle teardown hygiene (no cross-restart leakage)

`[SRC]` `SERVER_STOPPING` (`UTDMod.java:119-137`) drops every static store the integration layer and
public API own:

| Store | Reset call | Line |
|-------|-----------|------|
| Region-change listeners | `UTDEnvironmentApi.clearListeners()` | 130 |
| Event subscriptions | `UTDEventProvider.clearSubscriptions()` | 132 |
| Recorded actuation outcomes | `UTDActuationProvider.clearOutcomes()` | 134 |
| Public source registry + rate-limit state | `SubstrateSourceRegistry.clearAll()` | 136 |

`[SRC]` `DefaultUTDActuationProvider` bounds its outcome history to `MAX_RECORDED_OUTCOMES = 256`
(insertion-ordered, eldest evicted) so an ill-behaved caller cannot grow the store without bound
(`DefaultUTDActuationProvider.java:29-37,88-95`). `[SRC]`

`[SRC]` The integration source table itself deliberately persists across a same-JVM reload and is
re-mirrored at `SERVER_STARTED` (§2) — a deliberate asymmetry: the *public* table is cleared on stop
(it is also a rate-limit store), the *integration* table is not. This is the intended reconciliation,
not a leak. `[INFER]`

---

## 5. Consistency gaps & observations

| ID | Observation | Severity | Tag |
|----|-------------|----------|-----|
| F-O1 | The private integration source table is never cleared (`clear()` is a test seam only). Across a same-JVM reload this is intentional and reconciled at `SERVER_STARTED`; no production leak. | None | `[SRC]` |
| F-O2 | `SubstrateSourceRegistry.register(id)` (public, 2-arg default) throws on duplicate, whereas the integration mirror is guarded by `isRegistered` first — so the mirror never throws. Consistent. | None | `[SRC]` |
| F-O3 | `DefaultUTDActuationProvider.validate(null)` returns `NO_WORLD` ("request is null"), reusing a world-centric reason for a null request. Cosmetic only; the reason enum has no dedicated `NULL_REQUEST`. | Cosmetic | `[SRC]` |
| F-O4 | Live behaviour of the reflective bootstrap against *actually installed* companion JARs is not exercised here (no live client). The static + unit evidence is complete; runtime confirmation remains B-27-blocked. | Out of scope | `[RUNTIME-UNVERIFIED]` |

No consistency **defect** was found in S1–S4.

---

## 6. Verdict

| Check | Result | Basis |
|-------|--------|-------|
| Single write authorisation path (no duplicate validation) | PASS | `[SRC]` `[TEST]` |
| Public API reason mapping total & lossless | PASS | `[SRC]` |
| Dual-registry mirror + server-start resync (no divergence) | PASS | `[SRC]` |
| Optional companions compile-only + isolated entrypoints | PASS | `[SRC]` `[TEST]` |
| Companion-free bootstrap is a safe no-op | PASS | `[TEST]` |
| Lifecycle teardown leaves no cross-restart store | PASS | `[SRC]` |
| Live runtime confirmation on installed JARs | BLOCKED (B-27) | `[RUNTIME-UNVERIFIED]` |

**Overall: PASS (static + unit).** The integration layer enforces a single actuation path, keeps the
private/public source tables reconciled across a same-JVM reload, and isolates every optional
dependency behind a reflective, throwable-guarded bootstrap. The only open item is live confirmation
against installed companion JARs, which is deferred to the owner-authorised B-27 live phase and is
outside this headless programme.
