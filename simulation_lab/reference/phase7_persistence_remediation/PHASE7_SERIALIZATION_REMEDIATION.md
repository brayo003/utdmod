# PHASE 7 SERIALIZATION REMEDIATION

**Defects addressed:**

- FND-12 — legacy chunk-only records were dropped on save;
- FND-13 — TTL age was not durable and was reset on load;
- FND-14 — the per-record contract version was written but never read;
- modal state was skipped on save whenever `UTDConfig.modalEnabled == false`.

**Primary source:** `src/main/java/com/utdmod/tension/ChunkTensionData.java`
**SHA-256:** `ad6494368b6827b3231435788deca296e98382190c40ca93b8c2094c0c26cad2`

---

## 1. Union serialization

Before Phase 7, `writeNbt` iterated only `substrateStates`. A record with chunk state, mining rate,
contamination or modal data but no substrate state was loaded successfully and then silently lost on
the next save.

`writeNbt` (`ChunkTensionData.java:507-582`) now builds a `LinkedHashSet` union of:

| Map | Persisted fields |
|---|---|
| `substrateStates` | `sActivation`, `sMemory`, `sTransport`, `sFieldDepth`, `sBaseline`, derived observables, timers, exposures |
| `chunkStates` | `state` |
| `recentMiningRate` | `miningRate` |
| `stormActive` | `stormActive` |
| `contaminationPeak` | `cPeak` |
| `contaminationLevel` | `cLv` |
| `modalStates` | `modal` sub-tag |
| `lastAccessMs` | `lastAccessMs` |

The union is sorted by `(x, z)` before writing, so repeated saves of the same live state are
deterministic. Missing substrate fields are **not** fabricated for a chunk-only record.

`writeNbt` reads `chunkStates` directly rather than through `getChunkState()` because the latter
calls `touch()` and would mutate retention state during a save. This was verified by
`savingDoesNotMutateAccessTimestamp`.

---

## 2. Contract-version handling

`FIELD_CONTRACT_VERSION = 2` (`ChunkTensionData.java:52`).

`readContractVersion(...)` (`ChunkTensionData.java:721-736`) implements:

| On-disk value | Interpretation |
|---|---|
| Key absent | Legacy v1; supported |
| Integer `1` | v1; supported; migrated to current on next write |
| Integer `2` | Current; supported |
| Integer `<= 0` | Unsupported older/malformed; quarantined |
| Integer `> 2` | Unsupported future schema; quarantined |
| Non-integer type | Malformed; quarantined |
| Missing/non-integer `x` or `z` | Malformed; quarantined |

Quarantine (`ChunkTensionData.java:738-746`) does three things:

1. copies the raw `NbtCompound` into `quarantinedChunks`;
2. emits `[PERSISTENCE_QUARANTINE] reason=... chunk=... version=...` through
   `DiagnosticLogs.persistenceQuarantine`;
3. re-emits every quarantined record verbatim on the next `writeNbt`.

A quarantined record is never reinterpreted as current-schema field state and is never silently
discarded. `getQuarantinedChunkCount()` exposes the diagnostic count.

### 2.1 Compatibility defaults

For a supported v1 record missing newer fields:

- `sBaseline` defaults to `0.0`;
- `sResistance` defaults to the neutral field-contract value `0.5`;
- derived observables default to constructor-derived values;
- non-finite values are sanitized as before.

These defaults are covered by `v1MissingNewerFieldsUsesDocumentedDefaults` and are unchanged from
the existing field contract.

---

## 3. TTL persistence

`lastAccessMs` is real-world retention metadata, not a field clock.

- `writeNbt` writes `lastAccessMs` as a `long` when present (`ChunkTensionData.java:539-542`).
- `fromNbt` restores the persisted value (`ChunkTensionData.java:638-647`).
- A missing legacy timestamp migrates to **load time**, not zero. Load time is the earliest moment
  this process could know about the chunk.
- Loading does not call `touch()` merely because a substrate state was restored. Persisted ages are
  preserved.
- `writeNbt` does not refresh the timestamp.
- `pruneInactive` still uses wall-clock age with the existing high-tension/contamination guards.
- TTL metadata never feeds `A/M/D/B/S`, the derivative, or the integration step.

The last point is also protected by `ChunkTensionFreezeSemanticsTest`: a record dated ten days in the
past restores bit-exact field values with no decay.

---

## 4. Modal durability

`UTDConfig.modalEnabled` gates:

- `addModalContribution` (modal input);
- the modal integration pass in `integrateAllSubstrateStates`.

It no longer gates serialization or deserialization:

- `writeNbt` writes the `modal` sub-tag whenever `modalStates.get(pos) != null`;
- `fromNbt` loads the `modal` sub-tag independently of substrate presence and config;
- a chunk-only record with modal data keeps it across save/load.

This prevents a configuration change from destroying already-recorded state. The corrected policy is
reflected in:

- `src/test/java/com/utdmod/tension/ModalPersistenceTest.java` (F3);
- `simulation_lab/reference/java/com/utdmod/reference/persistence/PersistenceVerifier.java`
  (`runModalDisabledPreserved`).

The old expectation that modal data is “silently ignored” when disabled is no longer retained.

---

## 5. Tests

| Class | Tests | Coverage |
|---|---:|---|
| `ChunkTensionSerializationRemediationTest` | 12 | Legacy chunk-only, mixed cycles, v1/v2, quarantine, modal durability |
| `ChunkTensionTtlPersistenceTest` | 6 | Timestamp round-trip, load migration, save non-mutation, pruning, field separation |
| `ModalPersistenceTest` | 7 | Round-trip, input accum, integrated state, pruning, old worlds, disabled save |
| `ChunkTensionPersistenceTest` | existing | D4 corrected to union preservation |

Named assertions of interest:

```text
currentVersionRoundTrips
missingVersionIsTreatedAsLegacyV1AndMigratedToCurrent
explicitV1IsSupported
unsupportedOlderVersionIsQuarantined
unsupportedFutureVersionIsQuarantinedAndNotOverwritten
malformedVersionTypeIsQuarantined
malformedLegacyRecordIsQuarantinedNotDiscarded
legacyChunkOnlyRecordSurvivesLoadSaveReload
mixedLegacyAndCurrentRecordsSurviveRepeatedCycles
modalStateSurvivesSaveWhileDisabledAndConfigChange
modalStateOnChunkOnlyRecordIsPreserved
persistedTimestampSurvivesSaveAndReload
loadingDoesNotResetPersistedAge
missingLegacyTimestampMigratesToLoadTime
savingDoesNotMutateAccessTimestamp
ttlMetadataUpdatesDoNotAlterFieldValues
```

Targeted execution: **25 tests across the three serialization/TTL/modal classes, 0 failures**.
The full suite result is in `PHASE7_REGRESSION_REPORT.md`.

---

## 6. Headless persistence verification

`./gradlew --offline verifyPhase3Persistence`

```text
CONTRACT OK entries=30 manifestSha256=818ad3180df148f99c99e85672c7cf5c435a6acf675deaa5304347935fac16e3
PERSISTENCE SUMMARY: cases=12 checks=98 failures=0
```

`./gradlew --offline verifyPhase3` includes the persistence harness and reports
`PERSISTENCE units=12 checks=98 failures=0`.

---

## 7. Status

| Aspect | Status |
|---|---|
| Union serialization of all per-chunk maps | **Implemented / Unit-tested** |
| Legacy chunk-only records survive save/load | **Implemented / Unit-tested / Headlessly verified** |
| Mixed records survive repeated round trips | **Implemented / Unit-tested** |
| Missing version = v1; v1 and v2 supported | **Implemented / Unit-tested** |
| Negative/zero/future/malformed versions quarantined | **Implemented / Unit-tested** |
| Quarantined raw records re-emitted and diagnosable | **Implemented / Unit-tested / Headlessly verified** |
| `lastAccessMs` persisted and migrated | **Implemented / Unit-tested** |
| Loading does not reset persisted age | **Implemented / Unit-tested** |
| TTL never advances field dynamics | **Implemented / Unit-tested** |
| Modal state durable regardless of config | **Implemented / Unit-tested / Headlessly verified** |
| Real Minecraft save/reload/restart | **Not verified — blocked on authorized runtime session** |
| Quarantine cleanup/compaction policy | **Not implemented — capability gap** |

---

## 8. Caveats

1. Quarantined records are preserved but are not exposed through a user-facing repair tool. A world
   repeatedly loaded with an unsupported future schema will keep re-emitting those raw records.
2. `lastAccessMs` remains real-world time while pruning is scheduled on game ticks. This mixed-clock
   property is pre-existing and unchanged. A paused server can still age records by wall clock.
3. Unit tests exercise the real NBT codec but not vanilla region-file I/O, autosave timing, or a
   process restart. Those remain live-runtime obligations.
