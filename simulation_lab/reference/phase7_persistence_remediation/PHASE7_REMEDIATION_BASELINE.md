# PHASE 7 REMEDIATION BASELINE

**Project:** UTD — Substrate X Theory of Information Gravity (Minecraft 1.20.4 / Fabric)
**Phase:** 7 — persistence and regional-identity remediation
**Repository:** `/home/lenovo/Git/new_world`
**Branch / HEAD:** `main` / `6a997755b235f5bd84590bc8d583b8cd8560973e`
**Date:** 2026-11-15

---

## 1. Purpose

This report records the repository state from which Phase 7 resumed, the pre-Phase 7 audit
baseline, and the state observed when the interrupted contract-refresh operation was recovered.
It does not restate the implementation; see `PHASE7_REMEDIATION_CHANGELOG.md`.

---

## 2. Baseline values

| Item | Baseline value | Current value at resume |
|---|---|---|
| Git HEAD | `6a997755b235f5bd84590bc8d583b8cd8560973e` | `6a997755b235f5bd84590bc8d583b8cd8560973e` (unchanged) |
| Porcelain entries | 256 | **265** |
| Phase 6 contract manifest SHA-256 | `60e71da50148e3ed6faf26e2716890551d7d0d1d542c03deac5f355829a32d99` | **`818ad3180df148f99c99e85672c7cf5c435a6acf675deaa5304347935fac16e3`** |
| Contract entries | 30 | 30 |
| Reference contract source | Phase 6 pinned manifest | Refreshed via `refreshReferenceContract` at `2026-11-15T14:54:40` |
| Full test suite | Phase 6: 622 tests | Phase 7: **664 tests, 0 failures, 0 errors, 0 skipped** |

The working tree was already dirty before Phase 7 (256 porcelain entries). Phase 7 therefore
operated in-place on an uncommitted tree. No commit, staging, reset, clean, checkout, restore,
stash, history rewrite or `git add -A` was performed.

---

## 3. Pre-Phase 7 audit evidence

The read-only pre-investigation reports are preserved at:

`/tmp/opencode/phase7_preinvestigation/`

| Report | Focus |
|---|---|
| `EXECUTIVE_FINDINGS.md` | Finding register FND-01…FND-25 and classifications |
| `CHUNK_AND_SERVER_LIFECYCLE.md` | Chunk/server lifecycle and freeze semantics |
| `PERSISTENCE_CAPABILITY_MATRIX.md` | What is durable versus transient |
| `REGIONAL_IDENTITY_LIFECYCLE.md` | Identity split/merge/disappearance behaviour |
| `REGIONAL_MEMORY_AUDIT.md` | Regional history and ecology state |
| `ECOLOGY_PERSISTENCE_AUDIT.md` | Ecology persistence gaps |
| `FIELD_DECAY_AND_TIMESCALES.md` | Field timescales and unloaded behaviour |
| `PERSISTENCE_PERFORMANCE_AUDIT.md` | Structural cost model and missing measurements |
| `WORLD_CONSEQUENCE_PERSISTENCE.md` | Actuator block consequences |
| `PRE_PHASE7_RECOMMENDATION.md` | Scope recommendation |

The Phase 7 scope was taken from the P0/P1 implementation defects in that register
(FND-11…FND-15) plus the modal-durability and ecology-cache defects found during implementation.
Capability gaps (FND-16…FND-22) were left as documented gaps, not silently implemented.

---

## 4. Current working-tree inventory at resume

### 4.1 Production sources modified by Phase 7

Paths and final SHA-256 values:

| Path | SHA-256 |
|---|---|
| `src/main/java/com/utdmod/core/RegionManager.java` | `de0aade72b7741b4a17ee7f410d001674ace863bfd6a6bd27bdfee58db1cec75` |
| `src/main/java/com/utdmod/tension/ChunkTensionData.java` | `ad6494368b6827b3231435788deca296e98382190c40ca93b8c2094c0c26cad2` |
| `src/main/java/com/utdmod/event/TensionEvents.java` | `e25abdf0093839a2b573041fc6f5b46c98e3202ce329912542031ed0d4b0f964` |
| `src/main/java/com/utdmod/ecology/RegionEcologyManager.java` | `bd81ac1476e2622456513bd79865f58779ead95081f39b9837ff974b197d8fc7` |
| `src/main/java/com/utdmod/diag/DiagnosticLogs.java` | `63976dc00837812ae5c39b4544ebb09bf24b7b00f786505e0c2de892f43887be` |

`RegionManager.java`, `ChunkTensionData.java` and `TensionEvents.java` are contract sources, which
is why the contract manifest changed. `RegionEcologyManager.java` and `DiagnosticLogs.java` are not
contract sources.

### 4.2 Tests and reference verification updated by Phase 7

| Path | Status | Purpose |
|---|---|---|
| `src/test/java/com/utdmod/tension/ChunkTensionPersistenceTest.java` | modified | D4 expectation corrected to legacy-record preservation |
| `src/test/java/com/utdmod/tension/ModalPersistenceTest.java` | modified | F3 expectation corrected to modal durability while disabled |
| `src/test/java/com/utdmod/core/RegionIdentityTest.java` | new | Split/merge/disappearance/repeated-cycle/randomized identity |
| `src/test/java/com/utdmod/tension/ChunkTensionSerializationRemediationTest.java` | new | Legacy records, contract versions, quarantine, modal durability |
| `src/test/java/com/utdmod/tension/ChunkTensionTtlPersistenceTest.java` | new | Durable `lastAccessMs`, load-time migration, TTL/field separation |
| `src/test/java/com/utdmod/tension/ChunkTensionFreezeSemanticsTest.java` | new | Restart/freeze/no-offline-catch-up regression |
| `src/test/java/com/utdmod/ecology/RegionHistoryCounterTest.java` | new | Exactly-once counter semantics and unsupported counters |
| `src/test/java/com/utdmod/ecology/RegionEcologyCacheLifecycleTest.java` | new | Retired-identity cache grace and eviction |
| `simulation_lab/reference/java/com/utdmod/reference/persistence/PersistenceVerifier.java` | new (untracked) | Reference persistence harness updated to corrected modal policy |
| `simulation_lab/reference/java/com/utdmod/reference/region/ReferenceRegionModel.java` | modified (untracked) | Reproduces claimed-once identity inheritance |
| `simulation_lab/reference/java/com/utdmod/reference/region/RegionProductionOracle.java` | modified (untracked) | Passes production `identityId` into the reference model |
| `simulation_lab/reference/fixtures/phase3/regions/split.properties` | modified (untracked) | Fixture corrected from split-alias expectation to unique sibling |

### 4.3 Pre-existing work observed but not authored by Phase 7

Phase 7 file mtimes cluster between `14:44` and `14:54` on 2026-11-15. Two files whose diffs are
visible against HEAD were last modified at `05:24`/`05:26`, before Phase 7 began:

- `src/main/java/com/utdmod/core/Region.java` (additive `identityId`, mtime `05:24:59`)
- `src/main/java/com/utdmod/core/TensionServerTick.java` (identity-keyed player-entry tracking,
  mtime `05:26:10`)

Those changes were **preserved**, not re-authored or reverted. Likewise, `RegionEcologyManager.java`
and `TensionEvents.java` already contained uncommitted pre-Phase 7 work (substrate-mediated policy,
terrain safety, tree-cut deduplication); Phase 7 added identity-keyed history, counter wiring and
cache eviction without removing that work.

Because the baseline tree was uncommitted, line-level attribution beyond mtime and diff inspection
is not possible. No evidence of an overwritten user change was found.

### 4.4 Untracked contract manifest

`simulation_lab/reference/contract/source_hashes.txt` is untracked (the whole
`simulation_lab/reference/` tree is untracked). It was **not staged**. It is the supported
refresh output, not a hand-edited file.

---

## 5. Interrupted-refresh recovery state

The reported failure was:

`ECONNRESET: The socket connection was closed unexpectedly during fetch()`

Observed state after the incident:

- the manifest existed and was complete: 30 entries;
- its mtime was `2026-11-15T14:54:40`;
- its SHA-256 was `818ad3180df148f99c99e85672c7cf5c435a6acf675deaa5304347935fac16e3`;
- all 30 recorded hashes matched the current source files;
- no `.tmp`, `.part`, `.lock` or backup artifact existed in the contract directory;
- the Gradle daemon log showed `Contract refreshed: 30 entries`, the same manifest hash, the three
  expected changed entries, and `BUILD SUCCESSFUL in 4s`;
- a supported refresh re-run in this continuation reported `No source hash changes` and the same
  manifest hash.

Conclusion: the pinned contract refresh **did complete successfully**. The `ECONNRESET` did not
leave a partial manifest. Its precise transport-level cause is recorded in
`PHASE7_REGRESSION_REPORT.md` §2 and remains undetermined; it was not a contract-writer or Gradle
dependency failure in the refresh window.

---

## 6. Verification status at baseline closure

The following were re-run from the current state, sequentially, with `--offline`:

| Command | Result |
|---|---|
| `./gradlew --offline test --rerun-tasks` | **664 tests / 0 failures / 0 errors / 0 skipped** |
| `./gradlew --offline verifyReference` | **16/16 passed** |
| `./gradlew --offline verifyPhase2Arithmetic` | **14/14 passed** |
| `./gradlew --offline verifyProductionParity` | **28/28 fixtures PASS** |
| `./gradlew --offline verifyPhase3` | **failures=0** (regions, paths, persistence, actuators, events, framework) |
| `./gradlew --offline refreshReferenceContract -PconfirmContractRefresh=true` | **30 entries, no changes** |

No Minecraft process was launched. Ecology remained disabled. No CLASS D mutation was activated.

---

## 7. Classification legend used in the Phase 7 reports

| Label | Meaning |
|---|---|
| **Implemented** | Code exists in the current working tree and is the intended production path. |
| **Unit-tested** | Covered by JUnit tests executed in this task. |
| **Headlessly verified** | Covered by a non-Minecraft reference/oracle harness executed in this task. |
| **Structurally inspected** | Verified by reading source/diff only; no execution and no measurement. |
| **Not verified** | No evidence exists; not claimed. |
| **Blocked** | Requires authorization, external connectivity, or a runtime session not available here. |
