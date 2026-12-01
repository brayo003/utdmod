# A1 — Public State-Provider API Audit

**Workstream:** A (Public API completion), A1
**Specification:** `check.txt` §A1 ("state API audit")
**Date:** 2026-11-21
**Execution mode:** Headless read-only audit. No Minecraft launch. Git read-only.
**Baseline:** 170 suites / 1344 tests / 0 failures (`./gradlew test`).

Evidence tags: `[SRC]` observed in source; `[TEST]` produced by an automated run in this tree;
`[INFER]` reasoned; `[RUNTIME-UNVERIFIED]` not exercised without launching Minecraft.

---

## 1. Scope

Audit the read-only companion state API — the `com.utdmod.api` state-provider surface — against
its documented contract: immutability, server-thread-only access, never force-loading a chunk,
explicit availability signalling, and additive-only versioning. This is an *audit* item: it
records what the API guarantees, proves the guarantees against the sources, and lists any defect.
No production behaviour was changed by A1.

## 2. Surface

`[SRC]` `UTDStateProvider` (`src/main/java/com/utdmod/api/UTDStateProvider.java`) is a `public
interface` with `API_VERSION = 1`, seven capability-id constants, seven per-chunk/world query
methods, `getCapabilities()`, and the `serverThreadProvider()` static factory.

| Method | Returns | Availability states returned |
|--------|---------|------------------------------|
| `getSubstrate(world,pos)` | `Optional<SubstrateSnapshot>` | `AVAILABLE`, `UNINITIALIZED` (or empty) |
| `getSemantics(world,pos)` | `Optional<SemanticSnapshot>` | `AVAILABLE`, `UNINITIALIZED` (or empty) |
| `getModal(world,pos)` | `Optional<ModalSnapshot>` | `AVAILABLE`, `UNINITIALIZED`, `UNAVAILABLE` (or empty) |
| `getEcology(world,pos)` | `Optional<EcologySnapshot>` | `AVAILABLE`, `UNINITIALIZED` (or empty) |
| `getEndogenousCoupling(world,pos)` | `Optional<EndogenousCouplingSnapshot>` | `AVAILABLE`, `UNINITIALIZED` (or empty) |
| `getRegion(world,pos)` | `Optional<RegionSnapshot>` | `AVAILABLE`, `UNINITIALIZED`, `NO_REGION` (or empty) |
| `getGlobal(world)` | `Optional<GlobalSnapshot>` | `AVAILABLE` only (or empty) |

`[SRC]` The single implementation is `DefaultUTDStateProvider` (`final`, package-private, singleton
`INSTANCE`). It is exposed only through the interface + `serverThreadProvider()`.

## 3. Contract verification

### 3.1 Server-thread enforcement — `[SRC]` + `[TEST]`

`[SRC]` `DefaultUTDStateProvider.requireServerThread(...)` (lines 61–70) calls
`world.getServer().isOnThread()` and throws `IllegalStateException` when the call is off-thread. It
deliberately no-ops when `world.getServer() == null`, which occurs only in headless harnesses. Every
per-chunk method and `getGlobal` calls it first.
`[TEST]` `UTDStateProviderTest.providerEnforcesServerThread()` asserts the guard exists (structural,
because a live server is required to exercise it at runtime).
`[RUNTIME-UNVERIFIED]` the throw path was not exercised against a live server.

### 3.2 Never force-loads a chunk — `[SRC]` + `[TEST]`

`[SRC]` Every per-chunk method begins with
`if (!world.isChunkLoaded(pos.x, pos.z)) return Optional.empty();` and the `api` package contains no
`getChunk`, `getChunkNow`, `setChunkForced` or `getChunkAsView` call.
`[TEST]` `UTDStateProviderTest.providerNeverForceLoadsChunks()` asserts this structurally.

### 3.3 Immutability / no mutable leak — `[SRC]` + `[TEST]`

`[SRC]` All seven snapshot families are `record`s. `[SRC]` `getModal` copies the aspect signature
into a `LinkedHashMap` and wraps it with `Collections.unmodifiableMap` before constructing the
snapshot, so the internal `ModalSemantics` map is never exposed. `[SRC]` `getRegion` constructs a
fresh `RegionHistory` when none is stored, so a null internal is never leaked.
`[TEST]` `NewSnapshotDtosTest` covers DTO factories and payload round-trips; `UTDStateProviderTest`
covers availability semantics and the singleton.

### 3.4 Uninitialized vs. absent — `[SRC]` + `[TEST]`

`[SRC]` A loaded chunk with no stored state yields a *present* snapshot carrying
`SnapshotAvailability.UNINITIALIZED` (`SubstrateSnapshot.uninitialized(...)`,
`SemanticSnapshot.uninitialized(...)`, etc.), not `Optional.empty()`. `Optional.empty()` is reserved
for an unloaded chunk or a null argument. `[SRC]` `getModal` returns `UNAVAILABLE` (not empty) for a
loaded chunk while modal is disabled (`UTDConfig.modalEnabled == false`). `[SRC]` `getRegion`
returns `NO_REGION` when the chunk has substrate but no owning region.
`[TEST]` `NewSnapshotDtosTest` asserts the four-value `SnapshotAvailability` enum and distinct
capability ids; `UTDStateProviderTest` asserts availability semantics.

### 3.5 Additive versioning — `[SRC]`

`[SRC]` `API_VERSION = 1` with the Javadoc contract "additive fields do not bump; a breaking
contract change does". `[SRC]` `CapabilityDescriptor` carries a per-family version; all seven
families are `1` in `DefaultUTDStateProvider.CAPABILITIES`.

## 4. Production call sites — `[SRC]`

- `[SRC]` `getEcology` — the Jade companion (`integration/jade/*`) and JustQuests `SuccessionRule`.
- `[SRC]` all seven families — reachable by external companions through `serverThreadProvider()`.

No production UTD subsystem calls its own provider internally (it reads the managers directly),
which is the intended layering: the API is a boundary, not an internal indirection. `[INFER]` this
keeps the provider purely observational and out of hot paths.

## 5. Findings

| # | Finding | Severity | Disposition |
|---|---------|----------|-------------|
| F1 | `[SRC]` `SnapshotAvailability.UNAVAILABLE` Javadoc describes only the "no world" case, but `getModal` also uses it for modal-disabled. | Documentation only | Noted for A5 reference; enum value semantics are correct in code. |
| F2 | `[SRC]` Server-thread guard is skipped for `world.getServer() == null`. | By design | Required for headless harnesses; documented in the interface contract. |
| F3 | `[SRC]` `[TEST]` Thread-safe enforcement is proven structurally, not at runtime. | Coverage limit | `[RUNTIME-UNVERIFIED]`; live validation is prohibited in this programme. |

No correctness defect was found in the state API. `[INFER]` The seven families return defensive
copies and never mutate world or substrate state.

## 6. Evidence tags

- `[SRC]` `UTDStateProvider`, `DefaultUTDStateProvider`, the seven snapshot DTOs, `CapabilityDescriptor`.
- `[TEST]` `UTDStateProviderTest`, `NewSnapshotDtosTest`, `ApiBoundaryRegressionTest`; baseline suite green.
- `[RUNTIME-UNVERIFIED]` live server-thread throw and live MSPT.
