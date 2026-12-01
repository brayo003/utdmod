# PHASE 7 REMEDIATION CHANGELOG

**Scope:** persistence and regional-identity remediation only. No gameplay system, equation,
coefficient, threshold, cadence, default magnitude, ecology activation, offline catch-up,
consequence ledger or world reversion was added.

---

## 1. Defect dispositions

| Phase 7 ID | Pre-audit finding | Severity | Disposition | Verification |
|---|---|---|---|---|
| P7-01 | FND-11 — split duplicated one predecessor identity across two live regions | P0 correctness | **Fixed** — deterministic claimed-once inheritance | Unit + headless region harness |
| P7-02 | FND-12 — legacy chunk-only records were dropped by `writeNbt` | P0 data loss | **Fixed** — union serialization | Unit + headless persistence harness |
| P7-03 | FND-13 — `lastAccessMs` was not serialized and load reset every age | P0 retention correctness | **Fixed** — persist/migrate timestamp | Unit |
| P7-04 | FND-14 — `fieldContractVersion` was write-only | P0 forward/backward safety | **Fixed** — explicit read/quarantine path | Unit + headless persistence harness |
| P7-05 | Modal state was skipped on save when `modalEnabled=false` | P0 config-dependent data loss | **Fixed** — durability independent of simulation flag | Unit + reference verifier |
| P7-06 | FND-15 — `animalsKilled` / `cropsHarvested` counters were dead | P1 semantics | **Partially fixed** — both wired exactly once; `firesStarted` / `structuresBuilt` remain deliberately unsupported | Unit |
| P7-07 | FND-19 — ecology identity caches had no eviction | P1 latent leak | **Partially fixed** — transient caches evicted after grace; durable history still absent | Unit |
| P7-08 | Phase 3 split fixture encoded the aliasing defect (`ages=2,2`) | P1 verification defect | **Fixed** — reference model + fixture corrected to `ages=1,2` | Headless region harness |
| P7-09 | No explicit freeze-on-unload regression coverage | P1 verification gap | **Fixed** — explicit restart/no-decay/no-catch-up tests | Unit |

P7-06 is intentionally not reported as fully complete. `firesStarted` and `structuresBuilt` have no
established production event source; connecting them to unrelated events would fabricate semantics.
P7-07 evicts transient caches only; it does not make regional history durable.

---

## 2. Production changes

### 2.1 `src/main/java/com/utdmod/core/RegionManager.java`

SHA-256: `de0aade72b7741b4a17ee7f410d001674ace863bfd6a6bd27bdfee58db1cec75`

- Added package-private pure `assignIdentity(...)`.
- Candidate predecessors are ranked by overlap descending, then lower `identityId`, then lower
  ephemeral `id`.
- A `claimedIdentities` set guarantees one predecessor identity is inherited at most once per
  refresh. If the strongest predecessor is claimed, the next strongest unclaimed one is used;
  otherwise a fresh monotonic identity is allocated.
- World iteration is sorted by registry-key string; component seeds are sorted by `x`, then `z`;
  neighbour traversal order is fixed.
- Lifecycle diagnostics and create/destroy detection now key on `identityId`, not the ephemeral id.
- Existing ephemeral `id` 1..N behaviour is unchanged.

### 2.2 `src/main/java/com/utdmod/tension/ChunkTensionData.java`

SHA-256: `ad6494368b6827b3231435788deca296e98382190c40ca93b8c2094c0c26cad2`

- `writeNbt` serializes the **union** of `substrateStates`, `chunkStates`, `recentMiningRate`,
  `stormActive`, `contaminationPeak`, `contaminationLevel`, `modalStates` and `lastAccessMs`.
- Positions are written in deterministic `(x,z)` order.
- Missing substrate fields are not fabricated for chunk-only records.
- `lastAccessMs` is written as a `long`; loading preserves it, and a missing legacy value migrates
  to load time rather than zero.
- `writeNbt` no longer calls `touch()` indirectly via `getChunkState()`.
- `FIELD_CONTRACT_VERSION = 2`; missing version = legacy v1; v1 supported; v2 current; negative,
  zero, future, non-integer or missing-coordinate records are quarantined.
- Quarantined records are copied verbatim, re-emitted on save, and logged through
  `DiagnosticLogs.persistenceQuarantine(...)`.
- Modal state is written whenever a modal entry exists, regardless of `UTDConfig.modalEnabled`.

### 2.3 `src/main/java/com/utdmod/event/TensionEvents.java`

SHA-256: `e25abdf0093839a2b573041fc6f5b46c98e3202ce329912542031ed0d4b0f964`

- `ServerLivingEntityEvents.AFTER_DEATH` records one passive `AnimalEntity` kill when the damage
  source attacker is a `ServerPlayerEntity`.
- A mature vanilla `CropBlock` broken through the player block-break event records one harvest.
- Existing perturbation and logging paths are unchanged.

### 2.4 `src/main/java/com/utdmod/ecology/RegionEcologyManager.java`

SHA-256: `bd81ac1476e2622456513bd79865f58779ead95081f39b9837ff974b197d8fc7`

- History creation/lookup is keyed by `identityId`.
- Added `recordAnimalKilled`, `recordCropHarvested`, `getOrCreateHistory`, `peekHistory`.
- Added `IDENTITY_CACHE_RETENTION_TICKS = 6000` and `pruneRetiredIdentityCaches`.
- Live identities are never evicted. Identities absent for more than the grace window have only
  transient caches removed. Eviction does not delete durable history because none exists yet.
- Existing pre-Phase 7 ecology-policy and terrain-safety work was preserved.

### 2.5 `src/main/java/com/utdmod/diag/DiagnosticLogs.java`

SHA-256: `63976dc00837812ae5c39b4544ebb09bf24b7b00f786505e0c2de892f43887be`

- Added grep-friendly `[PERSISTENCE_QUARANTINE]` diagnostics with reason, chunk and version.

---

## 3. Test changes

| Class | Tests | Change |
|---|---:|---|
| `RegionIdentityTest` | 10 | New: split, multi-split, merge, disappearance, repeated cycles, tie determinism, 10,000-transition randomized reproducibility |
| `ChunkTensionSerializationRemediationTest` | 12 | New: legacy/mixed records, v1/v2, future/older/malformed quarantine, modal durability |
| `ChunkTensionTtlPersistenceTest` | 6 | New: persisted timestamp, load migration, save non-mutation, pruning, field/TTL separation |
| `ChunkTensionFreezeSemanticsTest` | 4 | New: restart exact restore, repeated cycles, unloaded exclusion, incomplete-record defaults |
| `RegionHistoryCounterTest` | 7 | New: animal/crop exactly once, independence, copy, unsupported counters |
| `RegionEcologyCacheLifecycleTest` | 5 | New: grace retention, permanent eviction, live retention, no reassignment |
| `ModalPersistenceTest` | 7 | Corrected F3 expectation: modal survives save while disabled |
| `ChunkTensionPersistenceTest` | — | Corrected D4 expectation: chunk-only legacy record survives (was “lost”) |

Total targeted Phase 7 execution: **51 tests, 0 failures**.

---

## 4. Reference/verification changes

| Path | Change |
|---|---|
| `simulation_lab/reference/java/com/utdmod/reference/persistence/PersistenceVerifier.java` | Added/updated `runModalDisabledPreserved` to expect durability, not omission |
| `simulation_lab/reference/java/com/utdmod/reference/region/ReferenceRegionModel.java` | Added `identityId`, sorted seeds, claimed-once inheritance, deterministic candidate order |
| `simulation_lab/reference/java/com/utdmod/reference/region/RegionProductionOracle.java` | Passes production `region.getIdentityId()` into the reference view |
| `simulation_lab/reference/fixtures/phase3/regions/split.properties` | Corrected expectation from `ages=2,2` (alias bug) to `ages=1,2` (one inheritor, one fresh sibling) |

The reference change is evidence-backed: the old fixture comment explicitly stated that both
daughters inherit, which is exactly FND-11. The corrected fixture asserts the intended policy.

---

## 5. Pinned contract refresh

Command (supported mechanism only):

```text
./gradlew --offline refreshReferenceContract -PconfirmContractRefresh=true
```

Result at `2026-11-15T14:54:40`:

```text
Contract refreshed: 30 entries
Manifest: /home/lenovo/Git/new_world/simulation_lab/reference/contract/source_hashes.txt
Manifest sha256: 818ad3180df148f99c99e85672c7cf5c435a6acf675deaa5304347935fac16e3
Changes:
  CHANGED  src/main/java/com/utdmod/tension/ChunkTensionData.java
  c657541ea1a831f7bf71906f4681a19eb504ca5d40d132673c0c90e51f8737aa -> ad6494368b6827b3231435788deca296e98382190c40ca93b8c2094c0c26cad2
  CHANGED  src/main/java/com/utdmod/core/RegionManager.java
  eff977257ffc3ff574cb0818696a2114cda01763b2770ebee4cadf76f45a68c3 -> de0aade72b7741b4a17ee7f410d001674ace863bfd6a6bd27bdfee58db1cec75
  CHANGED  src/main/java/com/utdmod/event/TensionEvents.java
  0dbed4a98e646d43b14291fd28aa379c07f14befb1eafe889bc31fb655664298 -> e25abdf0093839a2b573041fc6f5b46c98e3202ce329912542031ed0d4b0f964
BUILD SUCCESSFUL in 4s
```

Recovery re-run in this continuation:

```text
Contract refreshed: 30 entries
Manifest sha256: 818ad3180df148f99c99e85672c7cf5c435a6acf675deaa5304347935fac16e3
No source hash changes.
BUILD SUCCESSFUL in 1s
```

Old manifest: `60e71da50148e3ed6faf26e2716890551d7d0d1d542c03deac5f355829a32d99`
New manifest: `818ad3180df148f99c99e85672c7cf5c435a6acf675deaa5304347935fac16e3`

No pinned hash was edited manually. The manifest remains untracked and unstaged.

---

## 6. Explicit non-changes

- No field equation, coefficient, threshold, cadence, gameplay magnitude or config default changed.
- `UTDConfig.modalEnabled` still gates modal simulation and input; it no longer gates durability.
- Ecology registration remains disabled.
- No CLASS D mutation was activated.
- No offline catch-up, unloaded-region simulation, consequence ledger or automatic reversion added.
- Freeze-on-unload semantics preserved.
- No Minecraft client or server was launched.
- No Git staging, commit, reset, clean, checkout, restore, stash or history rewrite.
- No historical Phase 1–6 report, fixture, run or telemetry artifact was deleted or rewritten.

---

## 7. Commands executed in this continuation

All Gradle commands were sequential and used `--offline`:

```text
./gradlew --offline test --rerun-tasks
./gradlew --offline verifyReference
./gradlew --offline verifyPhase2Arithmetic
./gradlew --offline verifyProductionParity
./gradlew --offline test --tests ... --rerun-tasks        # 7 Phase 7 classes
./gradlew --offline verifyPhase3Persistence
./gradlew --offline verifyPhase3Regions                   # first run exposed outdated split fixture
./gradlew --offline verifyPhase3Regions                   # after evidence-backed correction: 0 failures
./gradlew --offline verifyPhase3Events
./gradlew --offline verifyPhase3
./gradlew --offline refreshReferenceContract -PconfirmContractRefresh=true
```

Outputs are preserved in `/tmp/opencode/phase7_*.log`.
