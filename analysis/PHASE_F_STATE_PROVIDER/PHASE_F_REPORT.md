# Phase F — Extend the State Provider

**Date:** 2026-11-21
**Repository:** `/home/lenovo/Git/new_world`
**Branch / HEAD:** `main` / `6a997755b235f5bd84590bc8d583b8cd8560973e`
**Predecessor:** Phase E (`analysis/PHASE_E_API_DEFECT_REMEDIATION/`), COMPLETE
**Intervening record:** Phase B recorded BLOCKED (`analysis/PHASE_B_DIRTY_CANDIDATE_WIRING/PHASE_B_BLOCKED.md`) on owner decision
**Governing directive:** `demo/slim/blaac` Stage 2 ("Extend state provider — Add SemanticSnapshot, ModalSnapshot, EcologySnapshot, GlobalSnapshot; Distinguish uninitialized substrate from zero substrate") and Report F "must be added" (`SemanticSnapshot`, `EcologySnapshot`, `RegionSnapshot`, `GlobalSnapshot`)
**Scope:** Phase F (Stage 2) of the approved sequence A → B → C → D → E → F → G. Publish a **read-only** state provider and its immutable snapshot DTOs, **without** changing simulation semantics.

---

## 1. Objective

Stage 2 of `demo/slim/blaac` requires the companion/middleware surface to expose the UTD substrate
and ecology state as typed, immutable snapshots, and to distinguish an *uninitialized* substrate
from a genuine zero. `demo/slim/blaac` names four snapshots that must be added:
`SemanticSnapshot`, `EcologySnapshot`, `RegionSnapshot`, `GlobalSnapshot`.

Two scope questions were resolved with the owner before implementation:

- **DTO set:** 4 — no `ModalSnapshot`.
- **API shape:** a **new** `UTDStateProvider` interface (rather than extending the existing
  `UTDEnvironmentApi`).

Phase F therefore delivers a read-only provider contract and four immutable snapshot records, plus
the capability/availability vocabulary needed to describe them.

## 2. What was added

### 2.1 Availability and capability vocabulary

- `api/SnapshotAvailability.java` — enum `AVAILABLE`, `UNINITIALIZED`, `NO_REGION`, `UNAVAILABLE`.
  Javadoc states that an *unloaded* chunk is never signalled by one of these values: it is signalled
  by `Optional.empty()`, so "not loaded" and "loaded but not initialized" are never conflated.
- `api/CapabilityDescriptor.java` — `record CapabilityDescriptor(String id, int version)`; rejects a
  null/empty `id` and a `version < 1`.

### 2.2 Snapshot DTOs (immutable records)

- `api/SemanticSnapshot.java` — the interpretation-layer view: availability, world/chunk identity,
  tick, schema version, the six contract substrate derivatives, the derived ecological/tension
  quantities, and the resolved `GameplayIntent` (`intentType`, `intentConfidence`, `intentReason`,
  `intentPersistenceTicks`). Static `uninitialized(...)` factory.
- `api/EcologySnapshot.java` — the succession + environment view: `SuccessionState` fields,
  `EnvironmentalState` fields, local disturbance bookkeeping and `environmentInitialized`. Static
  `uninitialized(...)` factory (`stage="NONE"`, `family="NONE"`, `dominantType=null`,
  `environmentInitialized=false`).
- `api/RegionSnapshot.java` — the region view: identity/state/age/maturity, tension aggregates,
  centroid/chunk count, plus the `RegionHistory` counters. Static `noRegion(...)` and
  `uninitialized(...)` factories.
- `api/GlobalSnapshot.java` — the world view: `meanTension`, `maxTension`, `variance`,
  `activeFraction`, `meanDepth`, `meanMemory`, `stormActive`, `corruptionLevel`.

### 2.3 Read-only provider

- `api/UTDStateProvider.java` — the public interface:

  | Member | Contract |
  |--------|----------|
  | `int API_VERSION` | `1` |
  | `String CAPABILITY_SEMANTICS / _ECOLOGY / _REGION / _GLOBAL` | capability ids |
  | `int getApiVersion()` | reports `API_VERSION` |
  | `Optional<SemanticSnapshot> getSemantics(ServerWorld, ChunkPos)` | empty for null args / unloaded chunk / null world |
  | `Optional<EcologySnapshot> getEcology(ServerWorld, ChunkPos)` | as above |
  | `Optional<RegionSnapshot> getRegion(ServerWorld, ChunkPos)` | as above |
  | `Optional<GlobalSnapshot> getGlobal(ServerWorld)` | empty for null world |
  | `Collection<CapabilityDescriptor> getCapabilities()` | four descriptors, version 1 |
  | `static UTDStateProvider serverThreadProvider()` | returns the singleton |

- `api/DefaultUTDStateProvider.java` — package-private singleton `INSTANCE` implementing the above.
  It reads existing services (`InterpretationService`, `RegionEcologyManager`,
  `ChunkTensionData`/`RegionManager`, `TensionManager`) and **returns `Optional.empty()`** for a null
  argument, a null world, or an unloaded chunk; it never force-loads a chunk. A loaded chunk with no
  stored substrate yields a present `SemanticSnapshot`/`RegionSnapshot` whose availability is
  `UNINITIALIZED` — never a fabricated zero. A missing region yields `NO_REGION`. Off-thread calls
  throw `IllegalStateException` when the world has an owning server; the guard is skipped when
  `world.getServer() == null` so the headless harness remains runnable.

### 2.4 Supporting read helper

- `ecology/RegionEcologyManager.java` — added `public static LocalEcologyState localEcologyStateFor(ServerWorld, ChunkPos)`
  (delegates to the existing package-private `peekLocal(...)` and returns a defensive `copy()`), so
  the ecology snapshot can be produced without exposing mutable state.

## 3. Explicitly unchanged

- No coefficient, threshold, equation or simulation-semantics change.
- No change to the A1 boundary, A2 epoch/queue, A3 discovery job or A4 selection cursor behaviour.
- No change to persistence schema or cadence, region-step settings or scheduling.
- No change to the existing `UTDEnvironmentApi` public surface (Phase E's D1–D7 fixes stand as-is).
- No Minecraft launch, client, server, world or instance modification.
- No reference-contract refresh (separately authorized; see `REFERENCE_CONTRACT_STATUS.md`).

## 4. Verification

### 4.1 Full Gradle suite

- Command: `./gradlew test --offline --rerun-tasks --console=plain`
- Result: **BUILD SUCCESSFUL in 36s**
- Tests: **1,217**, failures **0**, errors **0**, skipped **0** (158 suites)
- Phase E baseline: 1,206 tests. Phase F adds **11** tests.
- Log: `FULL_TEST_RUN.log`

### 4.2 New regression tests (11) — `UTDStateProviderTest`

Behavioural: `snapshotDtosAreImmutableRecords`, `snapshotsExposeTheirValuesWithoutCopies`,
`availabilityStatesAreDistinct`, `uninitializedFactoriesNeverReportAvailable`,
`providerReportsVersionAndCapabilities`, `serverThreadProviderIsASingleton`,
`nullWorldYieldsEmptyForEveryFamily`, `nullChunkPositionYieldsEmpty`,
`capabilityDescriptorValidatesItsInput`.
Structural: `providerNeverForceLoadsChunks`, `providerEnforcesServerThread`.

The world-bound / server-thread-bound read paths require a live `ServerWorld`/server thread that
this test source set does not have, so the "never force-loads / empty for unloaded / server-thread
only" contract is anchored to the implementation source — the same convention used by
`ApiBoundaryRegressionTest` and `RegionEcologyVisualWiringTest`. Their runtime acceptance belongs to
the Fabric server stage.

### 4.3 AWE-7 deterministic digest

Isolated rerun in `/tmp/opencode/awe7-verify-f` (symlinked `src` and `simulation_lab`; the
historical evidence directory was never written), against the final post-Phase-F source state:

- 38 checks, **37 PASS / 0 FAIL / 1 NOT EXERCISED**, `integrated_chain=PASS`
- State digest `a0163ec5cbe98a2f106b25f8ea473041982ab369d88b826e9486f76843e1810f` — **unchanged**
- `numerical.csv` (`2d06b18f…`) and `SUMMARY.txt` (`f4ee705c…`) — **byte-identical** to the frozen
  AWE-7 baseline

See `AWE7_DIGEST_VERIFICATION.txt`.

### 4.4 Historical evidence preserved

Manifests verify with zero failures: AWE-7 (25), AWE-8 (22), AWE-9 (29), A1 (12), A2 (14), A3 (11),
A4 (10), E (11). The A2 post-source pin verifies 10/10; the A4 post-source pin verifies 3/4 and the
A3 pin 3/4. The A4 pin's `RegionEcologyManager.java` entry is advanced by Phase F's additive read
helper, and the A3 pin's `RegionManager.java` entry differs from the Phase E D2 change. Neither
underlying evidence file was modified. AWE-8 remains **FAIL** and AWE-9 remains **INCOMPLETE**;
Phase F does not reinterpret either verdict. See `REPOSITORY_PRESERVATION.md`.

### 4.5 Reference contract status

The pinned reference contract (`simulation_lab/reference/contract/source_hashes.txt`, 35 entries)
remains stale relative to the working tree with the **same five** drifted files as before Phase F
(`Region.java`, `RegionManager.java`, `TensionManager.java`, `ChunkTensionData.java`,
`SubstrateState.java`). **No Phase F file is contract-pinned**: the eight new provider/DTO files are
untracked additions and `RegionEcologyManager.java` is not a pinned file. Phase F therefore
introduces neither a new drift file nor a change to any already-drifted file. No refresh was
performed; refresh is a separately authorized action. See `REFERENCE_CONTRACT_STATUS.md`.

## 5. Delta accounting summary

Phase F adds eight production files (the provider vocabulary, four DTOs, the interface and its
default implementation), modifies one production file (`RegionEcologyManager.java`), adds one test
class, and adds this evidence directory. No contract-pinned file is touched. Full detail in
`DELTA_ACCOUNTING.md`.

## 6. Limits and follow-ups

- The per-chunk read paths (`getSemantics`/`getEcology`/`getRegion`) are proven structurally
  headlessly; runtime acceptance against a live `ServerWorld` on the server thread belongs to the
  Fabric server stage, which remains unauthorized (B-27).
- The reference contract remains stale; regenerating it is a separately authorized action.
- The provider is read-only: it exposes no mutation or actuation surface (those are later stages).
- Phases C and D remain deferred pending OD-03 and OD-02/OD-04. Phase B remains BLOCKED.

## 7. Exit status

**Phase F: COMPLETE** at the defined (headless) scope.

The read-only `UTDStateProvider` and its four immutable snapshots are published; the full suite is
green (1,217 / 0 / 0 / 0); the AWE-7 deterministic digest and numerical evidence are unchanged; and
all historical evidence is preserved. Runtime acceptance of the world/server-bound read paths
belongs to the Fabric server stage, which remains unauthorized (B-27).

Next: **Phase G** (companion integrations) per the approved sequence A → B → C → D → E → F → G.
