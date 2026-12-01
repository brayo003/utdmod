# Phase E — API Defect Remediation (D1–D7)

**Date:** 2026-11-21
**Repository:** `/home/lenovo/Git/new_world`
**Branch / HEAD:** `main` / `6a997755b235f5bd84590bc8d583b8cd8560973e`
**Predecessor:** Phase A4 (`analysis/PHASE_A4_BOUNDED_SPATIAL_SELECTION/`), COMPLETE
**Intervening record:** Phase B recorded BLOCKED (`analysis/PHASE_B_DIRTY_CANDIDATE_WIRING/PHASE_B_BLOCKED.md`) on owner decision
**Governing directive:** `demo/slim/blaac` §A.4 (verified API defects) and Stage 1, plus `demo/slim/pre_live` remediation sequence
**Scope:** Phase E (Stage 1) of the approved sequence A → B → C → D → E → F → G. Fix the seven
verified API/companion-boundary defects **without** changing simulation semantics.

---

## 1. Objective

`demo/slim/blaac` §A.4 lists defects in the companion/middleware API surface. Phase E resolves the
seven code defects that require no owner decision:

- **D1** `burstMagnitude` was validated by the API but never applied by the sink.
- **D2** region lifecycle notifications fired before the new region collection was published.
- **D3** a missing substrate record was reported identically to a genuine zero (synthetic fabrication).
- **D4** `historyFor()` copied the entire ecology history map on every call.
- **D5** the sink accepted events for a different dimension than the target world.
- **D6** the API and sink did not assert server-thread-only access.
- **D7** the static `LISTENERS` list leaked registrations across server restarts in one JVM.

## 2. What changed

### D1 — remove `burstMagnitude` from the external contract

Owner decision (recorded): *remove* `burstMagnitude` rather than invent behaviour for it.

- `api/SubstrateEvent.java` — dropped the `MAX_BURST` constant and the `burstMagnitude` field; the
  constructor is now 8-argument `(sourceId, mappingVersion, eventType, dimension, chunk, gameTime,
  aspectInputs, disturbanceMagnitude)`.
- `api/SubstrateEventValidator.java` — magnitude validation now covers `disturbanceMagnitude` only
  (`NON_FINITE_MAGNITUDE`, `NEGATIVE_MAGNITUDE`, `MAGNITUDE_OVER_CAP`).
- `simulation_lab/reference/.../event/EventPathwayVerifier.java` — reference harness updated to the
  8-argument form (not part of the pinned contract).
- `src/test/.../tension/MultiAspectApiTest.java` — existing event constructions updated.

### D2 — publish the region collection before lifecycle notification

- `core/RegionManager.java` — in `applyCommittedRegions(...)`, `publishRegions(nextRegions,
  nextRegionByChunk)` and the `previousRegionByChunk` update now run **before** the
  `notifyRegionChange(...)` loops. A listener that queries the API inside its callback now observes
  the new state. The duplicate publish block that previously sat just before the persistence capture
  was removed.

### D3 — distinguish uninitialized from zero

- `api/UTDEnvironmentApi.java` — added `Availability.UNINITIALIZED`. A loaded chunk with no stored
  substrate record now returns `UNINITIALIZED` instead of fabricating a synthetic `SubstrateState`
  and reporting `NO_REGION`. Contract Javadoc updated.

### D4 — targeted region-history lookup

- `api/UTDEnvironmentApi.java` — `historyFor(int)` now calls
  `RegionEcologyManager.historyState(identityId)` (already a defensive copy, `null` when absent)
  instead of snapshotting the whole ecology map.

### D5 — dimension validation at the sink

- `api/SubstrateEventSink.java` — rejects an event whose `dimension` is `null` or does not equal the
  target world's registry key, with `RejectReason.DIMENSION_MISMATCH`.

### D6 — server-thread enforcement

- `api/SubstrateEventSink.java` — rejects a call that is not on the owning server thread
  (`RejectReason.WRONG_THREAD`).
- `api/UTDEnvironmentApi.java` — `snapshot(...)` throws `IllegalStateException` when called off the
  owning server thread.

Both new guards are skipped when the world's `getServer()` is `null` (constructor-bypassed headless
worlds), so the reference harness remains runnable.

### D7 — listener list lifecycle

- `api/UTDEnvironmentApi.java` — added `clearListeners()`.
- `UTDMod.java` — wired `UTDEnvironmentApi.clearListeners()` into the `SERVER_STOPPING` handler
  after `TensionManager.resetMetrics()`.

### Documentation

- `docs/release/API_AND_INTEGRATION.md` — Availability table now includes `UNINITIALIZED`;
  snapshot documented as server-thread only; `SubstrateEvent` example and validation text updated
  (no `MAX_BURST`; `DIMENSION_MISMATCH`/`WRONG_THREAD`).

The full per-defect before/after contract is in `API_CONTRACT_CHANGES.md`.

## 3. Explicitly unchanged

- No coefficient, threshold, equation or simulation-semantics change.
- No change to the A1 boundary, A2 epoch/queue, A3 discovery job or A4 selection cursor behaviour.
- No change to persistence schema or cadence, region-step settings or scheduling.
- No Minecraft launch, client, server, world or instance modification.
- No reference-contract refresh (separately authorized; see `REFERENCE_CONTRACT_STATUS.md`).

## 4. Verification

### 4.1 Full Gradle suite

- Command: `./gradlew test --offline --rerun-tasks --console=plain`
- Result: **BUILD SUCCESSFUL**
- Tests: **1,206**, failures **0**, errors **0**, skipped **0** (157 suites)
- A4 baseline: 1,194 tests. Phase E adds **12** tests.
- Log: `FULL_TEST_RUN.log`

### 4.2 New regression tests (12)

- `SubstrateEventContractTest` (6) — D1: `burstMagnitude` reflection absence; disturbance
  over-cap / NaN / negative rejection; at-cap acceptance; `DIMENSION_MISMATCH` and `WRONG_THREAD`
  reject reasons exist.
- `ApiBoundaryRegressionTest` (5) — D3 `UNINITIALIZED` distinctness; D7 `clearListeners()` drops
  every registration and stops delivery; D5/D6 structural guards in the sink; D3 no synthetic
  substrate fabrication; D2 publish-before-notify ordering.
- `RegionHistoryCounterTest` (+1) — D4 targeted and defensive `historyState` lookup.

World-bound and server-thread-bound values (`ServerWorld`-dependent D3/D5/D6 paths) are anchored
structurally, matching the existing convention in `RegionEcologyVisualWiringTest` and the
`UTDEnvironmentApiTest` note that world-bound values are validated in the Fabric server stage. Their
runtime acceptance remains a server-stage item.

### 4.3 AWE-7 deterministic digest

Isolated rerun in `/tmp/opencode/awe7-verify-e` (symlinked `src` and `simulation_lab`; the historical
evidence directory was never written), against the final post-Phase-E source state:

- 38 checks, **37 PASS / 0 FAIL / 1 NOT EXERCISED**, `integrated_chain=PASS`
- State digest `a0163ec5cbe98a2f106b25f8ea473041982ab369d88b826e9486f76843e1810f` — **unchanged**
- `numerical.csv` and `SUMMARY.txt` — **byte-identical** to the frozen AWE-7 baseline
- `chain.csv` / `performance.csv` — identical except the non-deterministic timing rows
  (both PASS)

See `AWE7_DIGEST_VERIFICATION.txt`.

### 4.4 Historical evidence preserved

Manifests verify with zero failures: AWE-7 (25), AWE-8 (22), AWE-9 (29), A1 (12), A2 (14), A3 (11),
A4 (10). A2 and A4 post-source hash pins verify unchanged. AWE-8 remains **FAIL** and AWE-9 remains
**INCOMPLETE**; Phase E does not reinterpret either verdict. See `REPOSITORY_PRESERVATION.md`.

### 4.5 Reference contract status

The pinned reference contract (`simulation_lab/reference/contract/source_hashes.txt`) was already
stale relative to the working tree **before Phase E** (five drifted files; two of them —
`ChunkTensionData`, `SubstrateState` — are pinned unchanged by A2 yet differ from the contract,
which proves the drift predates Phase A2). Phase E's D2 edit additionally changes
`RegionManager.java` content, which also advances the A3 post-source pin for that file. No refresh
was performed; refresh is a separately authorized action. See `REFERENCE_CONTRACT_STATUS.md`.

## 5. Delta accounting summary

Phase E modifies six production files, one reference harness, two existing tests and one public doc,
and adds two test classes plus this evidence directory. The only pinned-contract file touched is
`RegionManager.java` (D2), which was already drifted before Phase E. Full detail in
`DELTA_ACCOUNTING.md`.

## 6. Limits and follow-ups

- D3/D5/D6 runtime enforcement (UNINITIALIZED on a live world, dimension mismatch, off-thread
  rejection) is proven structurally headlessly and requires the Fabric server stage for runtime
  acceptance.
- The reference contract remains stale; regenerating it is a separately authorized action and would
  not by itself re-establish reference-harness parity until the drift is reviewed.
- Phases C and D remain deferred pending OD-03 and OD-02/OD-04. Phase B remains BLOCKED.

## 7. Exit status

**Phase E: COMPLETE** at the defined (headless) scope.

All seven defects are fixed with no simulation-semantics change; the full suite is green
(1,206 / 0 / 0 / 0); the AWE-7 deterministic digest and numerical evidence are unchanged; and all
historical evidence is preserved. Runtime acceptance of the world/server-bound guards belongs to the
Fabric server stage, which remains unauthorized (B-27).

Next: **Phase F** (expand the state provider) per the approved sequence A → B → C → D → E → F → G.
