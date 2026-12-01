# PHASE 7 FREEZE-ON-UNLOAD SEMANTICS VERIFICATION

**Semantics under test:** UTD deliberately freezes field state while a chunk is unloaded and across
server restart. Loading restores the stored values exactly. There is no wall-clock decay, no
missed-tick replay and no offline catch-up. `lastAccessMs` is retention metadata only and is never a
field clock.

---

## 1. Production behaviour inspected

| Claim | Source evidence |
|---|---|
| Only loaded substrate chunks are integration candidates | `TensionServerTick.java:237-246` calls `collectLoadedIntegrationCandidates((x,z) -> sw.isChunkLoaded(x,z))` |
| Unloaded chunks are filtered out before integration | `ChunkTensionData.collectLoadedIntegrationCandidates` tests the predicate |
| Persisted `A/M/D/B/S` are restored verbatim | `ChunkTensionData.fromNbt` restores `SubstrateState.restoreFromPersistence(...)` |
| Loading does not reset TTL age | `lastAccessMs` is read from NBT; `touch()` is not called on restore |
| No elapsed-time term exists in the field step | `FieldDerivative`/`SubstrateState` integrate on the fixed step; no wall-clock input |
| No offline catch-up loop exists | No code path replays missed ticks after load; `tickSubstrate` starts from the current server tick |
| TTL metadata does not feed `A/M/D/B/S` | `lastAccessMs` is only read by `getLastAccessMs`, `pruneInactive`, and serialization |

`pruneInactive` can delete a record after a wall-clock timeout, but deletion is not field evolution:
it does not decay or integrate the remaining record. The high-tension and contamination guards are
unchanged.

---

## 2. Regression tests

`src/test/java/com/utdmod/tension/ChunkTensionFreezeSemanticsTest.java` — 4 tests:

| Test | Assertion |
|---|---|
| `restartRestoresStoredFieldValuesWithoutElapsedTimeDecay` | A record dated ten days in the past restores `A=0.44, M=0.33, T=0.021, D=0.58, B=0.13` exactly after a real sleep |
| `repeatedRestartCyclesDoNotDrift` | 25 save/load cycles preserve all five fields bit-exactly |
| `unloadedChunkIsNotAnIntegrationCandidate` | With `isChunkLoaded == false`, the candidate list is empty |
| `loadingIncompleteRecordDoesNotInventOrZeroOtherFields` | Missing legacy fields use documented defaults; nothing is fabricated |

`src/test/java/com/utdmod/tension/ChunkTensionTtlPersistenceTest.java` adds 6 TTL tests, including:

- `persistedTimestampSurvivesSaveAndReload`
- `loadingDoesNotResetPersistedAge`
- `missingLegacyTimestampMigratesToLoadTime`
- `savingDoesNotMutateAccessTimestamp`
- `ttlMetadataUpdatesDoNotAlterFieldValues`

Together these establish, at the NBT codec boundary:

- loading preserves the stored timestamp;
- a missing timestamp migrates to load time;
- save does not refresh retention metadata;
- updating/reading retention metadata leaves `A/M/D/B/S` unchanged;
- a ten-day-old timestamp produces no field decay.

---

## 3. What is verified versus not verified

| Statement | Evidence class | Status |
|---|---|---|
| Unloaded chunks are not scheduled for integration | Unit test + source | **Verified headlessly** |
| Stored field values restore exactly across NBT round trips | Unit test | **Verified headlessly** |
| Repeated save/load cycles do not drift | Unit test | **Verified headlessly** |
| A stale wall-clock timestamp does not decay fields | Unit test | **Verified headlessly** |
| TTL metadata is separate from field dynamics | Unit test | **Verified headlessly** |
| A real Minecraft chunk unload pauses evolution | Source only | **Structurally inspected; Not verified live** |
| A real `/save`, `/stop`, process restart and reload restores fields | Source only | **Not verified — blocked on authorized runtime session** |
| Vanilla autosave timing does not interact with the freeze | No measurement | **Not verified** |
| Actuator block consequences persist across restart | No live test | **Not verified** |

Headless NBT tests do **not** establish actual Minecraft save/reload behaviour. They prove the
codec and the absence of an elapsed-time term in the field path.

---

## 4. Required live validation procedures

These procedures are documented for a future authorized Minecraft session. They were **not**
executed in this task; Minecraft was not launched.

### 4.1 Save, stop and restart

1. Use a disposable test world with a recorded seed and a known coordinate.
2. Apply a controlled impulse (e.g. mine a known block) and let the field evolve for a fixed number
   of ticks.
3. Record `A/M/D/B/S`, chunk state, tick, and `lastAccessMs` for the target chunk from telemetry.
4. Run vanilla save, then stop the server cleanly.
5. Restart the same world and process.
6. Reload the chunk and read the persisted values before any new impulse.
7. **Pass:** all five fields equal the pre-stop values exactly (or within the serialization
   precision), with no elapsed-time decay and no catch-up burst.
8. **Fail:** any field moved toward equilibrium solely because wall-clock time passed, or any
   missed-tick replay.

### 4.2 Chunk unload and reload

1. In the same session, stand near the target chunk and record values.
2. Move beyond the server simulation/view distance so the chunk unloads; confirm via logs/commands
   that it is unloaded.
3. Wait a controlled interval (e.g. 10 minutes) with the server running.
4. Return and force the chunk to load.
5. Read values before applying any new impulse.
6. **Pass:** values match the pre-unload values; the chunk resumes from frozen state.
7. Also verify that a region disappearing due to unload is not treated as permanently destroyed in
   a way that corrupts other live region identities.

### 4.3 Legacy world migration

1. Take a backup copy of a pre-Phase-7 world.
2. Load it with the Phase 7 build.
3. Check logs for `[PERSISTENCE_QUARANTINE]` lines. Expected: none for ordinary v1/v2 records.
4. Verify legacy chunk-only records retain chunk state, mining rate, contamination and storm flags.
5. Save, stop, restart, reload.
6. Verify the same records still exist and were not dropped or reinterpreted.
7. For a deliberately malformed copy, verify quarantine logging and raw re-emission; do not use a
   production world for this negative test.

### 4.4 Actuator-written block persistence

1. Trigger a deterministic actuator mutation (path wear, ore regeneration, settlement marker).
2. Record exact block coordinates and block states.
3. Save, stop, restart, and reload the chunk.
4. Verify the blocks are present and unchanged.
5. Verify no duplicate mutation is applied solely because in-memory cooldowns reset.
6. This validates vanilla chunk persistence plus Phase 7's non-interference; it does not create a
   consequence ledger.

### 4.5 Region identity across a real chunk lifecycle

1. Enable diagnostic region logging in a disposable world.
2. Form a region, record its `identityId` and chunk set.
3. Unload and reload the region's chunks; record identity before/after.
4. Save, stop, restart; record identity after restart.
5. Expected current behaviour: identity is stable across an in-memory refresh while overlap
   continues; it is **not** durable across process restart. A post-restart identity change is a
   known capability gap, not a Phase 7 regression.
6. Verify split/merge events never show two live regions with the same `identityId`.

---

## 5. Status summary

| Aspect | Status |
|---|---|
| Freeze-on-unload code path preserved | **Implemented / Structurally inspected** |
| Restart restores frozen values | **Unit-tested (NBT codec)** |
| No wall-clock decay | **Unit-tested** |
| No offline catch-up | **Structurally inspected; no code path exists** |
| TTL metadata does not advance fields | **Unit-tested** |
| Real Minecraft save/reload/restart | **Not verified — Blocked** |
| Real chunk unload/reload | **Not verified — Blocked** |
| Legacy live-world migration | **Not verified — Blocked** |
| Actuator block persistence | **Not verified — Blocked** |

No change to field equations, cadence, coefficients, thresholds or freeze semantics was made by
Phase 7.
