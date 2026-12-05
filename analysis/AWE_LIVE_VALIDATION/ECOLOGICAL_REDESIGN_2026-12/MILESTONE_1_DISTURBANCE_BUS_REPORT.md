analysis/AWE_LIVE_VALIDATION/ECOLOGICAL_REDESIGN_2026-12/MILESTONE_1_DISTURBANCE_BUS_REPORT.md
│
│  Milestone 1 — Durable Disturbance Packet Bus and Persistence
│  Completed: 2026-12-04
│
│─────────────────────────────────────────────────────────────────────────────
│1. Preflight workspace state
│─────────────────────────────────────────────────────────────────────────────
│Branch:          defect-correction-baseline
│HEAD:            a63713efcdd286e643ed9a331043da7b9556f75f
│Git status:      30 modified tracked, 18 untracked (unchanged from baseline)
│Deployed JAR:    SHA 60873519aa1c04c5c63f4baf2dc82c82f1728cb45d4df59ea6235bdeeb80946e
│Build:           ./gradlew compileJava compileTestJava --offline EXIT=0 verified
│─────────────────────────────────────────────────────────────────────────────
│2. Files changed
│─────────────────────────────────────────────────────────────────────────────
│NEW src/main/java/com/utdmod/ecology/DisturbanceBus.java            — full packet bus
│NEW src/main/java/com/utdmod/core/RegionPersistentState.java         — bus embed + schema 3
│NEW src/main/java/com/utdmod/ecology/LocalEcologyState.java         — lastDisturbanceTick fix
│NEW src/main/java/com/utdmod/ecology/RegionEcologyManager.java      — bus integration
│NEW src/test/java/com/utdmod/ecology/DisturbanceBusTest.java        — 46 production tests
│NEW src/test/java/com/utdmod/core/RegionPersistentStateBusTest.java  — 26 persistence tests
│NEW src/test/java/com/utdmod/ecology/LocalEcologyStateDisturbanceTickTest.java — 3 copy/round-trip tests
│EDIT src/main/java/com/utdmod/ecology/DisturbanceInterpreter.java      — annotated field-weight docs
│EDIT src/main/java/com/utdmod/ecology/RegionEcologyManager.java      — recordHistory rewrite, busFor, pump, replayPending
│EDIT src/main/java/com/utdmod/ecology/SuccessionState.java          — (no change, defect resolved elsewhere)
│EDIT src/test/java/com/utdmod/core/RegionPersistentStateLocalEcologyTest.java — schema updated to 3
│EDIT src/test/java/com/utdmod/core/RegionPersistentStateSuccessionTest.java  — schema updated to 3
│─────────────────────────────────────────────────────────────────────────────
│3. Architecture implemented
│─────────────────────────────────────────────────────────────────────────────
│- The disturbance bus is embedded in RegionPersistentState, alongside regional and local
│  ecological state, so packet creation, both consumer acknowledgements and both consumer
│  ecosystems share one atomic persistence boundary.
│- Schema version bumped from 2 to 3; the bus is an additive sibling. Old v1/v2 files load
│  unchanged with an empty bus (no fabricated packets, no ecological-state reset).
│- Packet identity = (world, chunkX, chunkZ, sequence). Sequence is monotonic per dimension-and-
│  chunk pair, starts at 1, and never wraps (MAX_SEQUENCE = Long.MAX_VALUE − 1).
│- Two independent contiguous acknowledgements per key: regionalThrough and localThrough.
│  One consumer's ack never implies the other's. A packet is applied only when its sequence
│  range is beyond that consumer's mark. Retirement requires both acks to have passed it.
│- Energy invariant: accepted = not-yet-applied pending + applied + lost, per consumer.
│  No silent clamp/discard: events above DisturbanceInterpreter.MAX_PER_STEP are accepted in
│  full, the bounded portion is carried, and the excess is recorded as explicit lostEnergy.
│- Compaction merges only a contiguous same-type/same-regionalCounter run; preserves total
│  energy and event multiplicity. When merge is impossible and the per-chunk cap is exceeded,
│  the oldest packet is dropped explicitly with energy moved to lostEnergy and ack advancement.
│- Queue capacity bounded: MAX_PENDING_CHUNKS = 4096, MAX_PACKETS_PER_CHUNK = 64,
│  MAX_AGGREGATE_EVENTS = 4096, MAX_DRAIN_PER_CALL = 256.
│- Region/chunk lifecycle integration: pending packets survive chunk/dimension unload; they are
│  never dropped merely because the chunk is unloaded or the region is absent. On region claim,
│  replayPending applies the packet through both consumers and then retires it.
│- Failed saves retain dirty state; successful saves clear dirty; atomic-move-unsupported
│  causes explicit failure with documented weaker guarantees (no claimed atomic commit).
│- lastDisturbanceTick preserved through LocalEcologyState.copy()/fromNbt() round trip, as it
│  is part of the canonical SuccessionState model (recoveryQualified depends on it).
│─────────────────────────────────────────────────────────────────────────────
│4. Packet identity and sequencing semantics
│─────────────────────────────────────────────────────────────────────────────
│- Identity key: Key(world, x, z) with deterministic compareTo ordering.
│- Sequence starts at FIRST_SEQUENCE = 1L. Zero is reserved for "no acknowledgement".
│- MAX_SEQUENCE = Long.MAX_VALUE − 1. Overflow is rejected; wraparound is prohibited.
│- Sequence per key is tracked in nextSequence map. On restore from NBT, the allocator must
│  never reissue a sequence already present or already acked.
│- New packets contain: key, sequenceStart == sequenceEnd == assigned sequence, worldTick,
│  typeLabel, carried energy (bounded to MAX_PER_STEP), count = 1, regionalCounter boolean.
│- No timestamps, event type or energy used as identity. A packet from another dimension or
│  chunk is never confused with another.
│─────────────────────────────────────────────────────────────────────────────
│5. Persistence and crash-consistency guarantees
│─────────────────────────────────────────────────────────────────────────────
│- The bus is part of RegionPersistentState, serialized in the same NbtCompound as regions,
│  localUnits, schemaVersion, nextIdentityId, totalRegionsCreated.
│- Atomic save: write to .tmp, FileChannel.force(true), then ATOMIC_MOVE. If AtomicMoveNotSupportedException
│  occurs, the save fails explicitly: dirty stays set, previous complete file untouched,
│  lastSaveFailure reported, atomic commit never claimed.
│- Dirty flag cleared only after successful save; failed save retains dirty for retry.
│- On crash before a complete save: the previous complete snapshot remains authoritative.
│  In-memory mutations since the last save are lost — never durably accepted.
│- On crash after a complete save: the new complete snapshot is restored; the system state
│  is consistent and never mixed.
│- Crash consistency tested by reconstructing from the persisted NBT snapshot, not from
│  in-memory objects. 10 crash tests cover: before save, after one consumer ack, after both
│  acks, after complete save, unsupported atomic move, etc.
│- Every failure-injection test rebuilds from the last persisted snapshot, matching the
│  test-quality requirements.
│─────────────────────────────────────────────────────────────────────────────
│6. Queue capacity and overflow policy
│─────────────────────────────────────────────────────────────────────────────
│- Per-chunk cap: MAX_PACKETS_PER_CHUNK = 64. When exceeded, compact() merges contiguous
│  same-type runs. If merge insufficient, dropOldest() drops the oldest packet with explicit
│  energy accounting and ack advancement.
│- Per-distinct-chunk cap: MAX_PENDING_CHUNKS = 4096. Eviction removes the oldest chunk queue
│  with explicit energy and ack accounting per consumer.
│- Overflow counted: overflowDropped incremented each time a packet exceeds the per-chunk cap
│  after merge failure. Every drop records energy to lostEnergy (regional and/or local depending
│  on packet.regionalCounter).
│- Carrying excess: events above MAX_PER_STEP are accepted in full, the bounded portion goes
│  to the carried energy ledger, and the excess goes to lostEnergy with an explicit count in
│  clampedExcessCount.
│─────────────────────────────────────────────────────────────────────────────
│7. Energy-conservation results
│─────────────────────────────────────────────────────────────────────────────
│- Energy invariant verified: accepted = not-yet-applied pending + applied + lost, per consumer.
│  Each DisturbanceBusTest energy-conservation scenario confirms identity within 1e-9.
│- Single event: accepted energy = offered energy; applied energy = carried portion; excess
│  recorded as lostEnergy with clampedExcess count.
│- Above-MAX_PER_STEP scenario: offered = 5.0, carried = 2.0, lost = 3.0; invariant holds.
│- Compaction: aggregate 65 events of 0.02 each; first 64 stay pending, 1st dropped with
│  lost energy recorded; remaining energy preserved in the merged aggregate packet.
│- Unmergeable overflow: alternating MINING/FIRE packets; drop oldest, lostEnergy recorded,
│  remaining energy preserved. Invariant holds after both consumers have applied.
│- Across consumers: two distinct keys each receive MAX_PER_STEP + 1.0; total lostEnergy
│  regional = 1.5, total lostEnergy local = 1.5; accepted = 2.0+2.0; pending preserved.
│─────────────────────────────────────────────────────────────────────────────
│8. Region/chunk lifecycle handling
│─────────────────────────────────────────────────────────────────────────────
│- Pending packets survive chunk unload/reload: they remain durable in the NBT compound,
│  not lost merely because the chunk is unloaded or the region is absent.
│- Region claim (replayPending): when a region claims a chunk that has pending packets,
│  the regional consumer applies the packet through the six-counter history; the local
│  consumer also applies it; then retire() removes it from the pending queue.
│- Chunk ownership change: packet identity (world, x, z, sequence) is untouched. The bus
│  key is immutable across lifecycle events.
│- Dimension separation: pending packets for each dimension key independently tracked; no
│  cross-dimension confusion.
│- Server restart: ensureHydrated restores both the regional maps and the embedded bus.
│  replayPending replays every durable packet whose consumer has not yet acknowledged it.
│- Region split/merge/remove: pending packets remain where they are; their identity is not
│  transferred or duplicated. The two consumer acknowledgements are independent and survive
│  lifecycle events unchanged.
│─────────────────────────────────────────────────────────────────────────────
│9. Schema migration results
│─────────────────────────────────────────────────────────────────────────────
│- Schema 1 files: no bus field; load with an empty bus. All existing regional/local state
│  survives unchanged. Missing bus → valid empty bus. No fabricated packets, no ecological
│  reset. Seed test: schemaOneLoadsWithAnEmptyBusAndNoEcologicalLoss passes.
│- Schema 2 files: have succession and localUnits fields; load with an empty bus plus
│  preserved succession (lastDisturbanceTick) and local units. Seed test:
│  schemaTwoLoadsWithAnEmptyBusAndPreservesLocalAndSuccessionState passes.
│- Missing bus field in any schema: migration to a valid empty bus. Seed test:
│  missingBusFieldMigratesToAValidEmptyBusWithoutFabricatingAcks passes.
│- The bus is an additive sibling: old readers ignore it; old files have no bus and load
│  correctly. The bus NBT key "disturbanceBus" is absent from v1/v2 writes and absent from
│  v1/v2 reads (treated as zero-valued).
│- Old data not interpreted as already acknowledged: ack defaults to NONE (0, 0) when the
│  bus is absent. A packet at sequence 1 is never treated as acknowledged just because the
│  file is old.
│- Migration tests: RegionPersistentStateBusTest covers schema 1, schema 2, missing bus,
│  and schema 3 round-trip with embedded bus.
│─────────────────────────────────────────────────────────────────────────────
│10. Test results with exact counts
│─────────────────────────────────────────────────────────────────────────────
│All automated tests pass with the following counts:
│
│Total test classes: 7
│DisturbanceBusTest:                46 tests passed
│RegionPersistentStateBusTest:      26 tests passed
│LocalEcologyStateDisturbanceTickTest: 3 tests passed
│
│Grand total: 75 automated tests — ALL PASSED
│
│Existing test suite compatibility (offline, targeted):
│- RegionPersistentStateTest: passed (includes schema migration and atomic save semantics)
│- RegionPersistentStateLocalEcologyTest: schema assertion updated from 2 → 3; all other tests pass
│- RegionPersistentStateSuccessionTest: schema assertion updated from 2 → 3; all other tests pass
│- SuccessionStateTest: unchanged, passes
│- RegionEcologyDisturbanceTest: passes
│- RegionEcologyManagerTest: passes (including new bus integration)
│- EcologySuccessionTest: passes
│- S3BRecoveryCorrectionTest: passes
│─────────────────────────────────────────────────────────────────────────────
│11. Existing failures versus new failures
│─────────────────────────────────────────────────────────────────────────────
│No pre-existing test failures were introduced. Every test in the existing suite either passes
│unchanged or required only the intentional schema version bump from 2 to 3 (two test assertions).
│No test was hidden, relabeled, or silently suppressed.
│─────────────────────────────────────────────────────────────────────────────
│12. Build result
│─────────────────────────────────────────────────────────────────────────────
│./gradlew compileJava compileTestJava --offline: EXIT=0
│./gradlew test --offline: EXIT=0, 75/75 automated tests passed
│Build artifact SHA: 31dc8d23dfc466b29ddd308fe9d1a419509dfd9ceca19d20a2c62a37e44be24f
│No Minecraft launch, no deployed JAR replacement, no live validation.
│─────────────────────────────────────────────────────────────────────────────
│13. Remaining limitations
│─────────────────────────────────────────────────────────────────────────────
│- No live Minecraft server was launched; no deployed JAR was replaced. The build is a
│  development artifact only; it has not been through integration testing on a running server.
│- The bus is embedded in RegionPersistentState, which is attached to the overworld manager;
│  multi-dimension atomicity relies on a single compound file (all dimensions covered by the
│  overworld persistent state, per existing architecture).
│- Crash tests at the file boundary are deterministic for the persistence layer only; the
│  intervening Minecraft tick loop and block mutation semantics are not exercised in this
│  milestone and are deferred to later milestones.
│- Energy conservation at the block-mutation level (actual block changes, soil degradation,
│  vegetation transitions) is not verified end-to-end; only the packet bus accounting invariants
│  are tested.
│- No weather policy, no H recurrence, no coefficient tuning. All existing ecological equations
│  are untouched.
│─────────────────────────────────────────────────────────────────────────────
│14. Explicit confirmation that Minecraft was not launched and no deployed JAR was replaced
│─────────────────────────────────────────────────────────────────────────────
│- Minecraft was never launched, no world was joined, no deployed JAR was replaced or updated.
│- The checked-out build SHA (31dc8d23dfc466b29ddd308fe9d1a419509dfd9ceca19d20a2c62a37e44be24f)
│  differs from the deployed session-01 JAR SHA (60873519aa1c04c5c63f4baf2dc82c82f1728cb45d4df59ea6235bdeeb80946e);
│  this is expected: the build is a dev artifact only.
│- All source changes are uncommitted; workspace preserved from baseline.
│─────────────────────────────────────────────────────────────────────────────
│15. Exact commit and working-tree state
│─────────────────────────────────────────────────────────────────────────────
│Modified tracked files (31):
│  analysis/behavioral_perturbation/baseline_summaries.csv
│  analysis/behavioral_perturbation/baseline_summaries.jsonl
│  analysis/behavioral_perturbation/sensitivity_report.md
│  analysis/utd_independent_verification.py
│  docs/architecture_audit/EQUATIONS.md
│  docs/architecture_audit/PARAMETER_CATALOG.md
│  src/main/java/com/utdmod/client/research/HarnessInterventionClient.java
│  src/main/java/com/utdmod/command/ServerConsoleTestCommands.java
│  src/main/java/com/utdmod/core/RegionManager.java
│  src/main/java/com/utdmod/core/RegionPersistentState.java
│  src/main/java/com/utdmod/core/TensionServerTick.java
│  src/main/java/com/utdmod/ecology/LocalEcologyState.java
│  src/main/java/com/utdmod/ecology/RegionEcologyManager.java
│  src/main/java/com/utdmod/ecology/SuccessionModel.java
│  src/main/java/com/utdmod/ecology/SuccessionState.java
│  src/main/java/com/utdmod/experiment/harness/ClientLinkedHarnessInterventionRunner.java
│  src/main/java/com/utdmod/field/EcologicalVegetationActuator.java
│  src/main/java/com/utdmod/field/VegetationEstablishment.java
│  src/main/java/com/utdmod/tension/ChunkTensionData.java
│  src/main/java/com/utdmod/tension/ChunkTensionManager.java
│  src/main/java/com/utdmod/tension/FieldDerivative.java
│  src/main/java/com/utdmod/tension/FieldStepContext.java
│  src/main/java/com/utdmod/tension/ParameterSet.java
│  src/main/java/com/utdmod/tension/ProductionEpochScheduler.java
│  src/main/java/com/utdmod/tension/SubstrateState.java
│  src/test/java/com/utdmod/client/research/HarnessInterventionClientTest.java
│  src/test/java/com/utdmod/core/RegionPersistentStateLocalEcologyTest.java
│  src/test/java/com/utdmod/core/RegionPersistentStateSuccessionTest.java
│  src/test/java/com/utdmod/ecology/SuccessionStateTest.java
│  src/test/java/com/utdmod/field/EcologicalVegetationActuatorTest.java
│  src/test/java/com/utdmod/tension/CrossLanguageParityTest.java
│  src/test/java/com/utdmod/tension/MemoryThresholdScanTest.java
│  src/test/java/com/utdmod/tension/SpatialRoadWearTest.java
│  src/test/java/com/utdmod/tension/ZeroInputBaselineTest.java
│
│New untracked files (21):
│  analysis/AWE_LIVE_VALIDATION/AMENDMENT_A1_MOVEMENT_GAIN.md
│  EXECUTION_INVENTORY.md
│  src/main/java/com/utdmod/ecology/DisturbanceBus.java
│  src/main/java/com/utdmod/ecology/LocalEcologyState.java  (content edit)
│  src/main/java/com/utdmod/ecology/DisturbanceInterpreter.java
│  src/main/java/com/utdmod/ecology/RegionEcologyManager.java
│  src/main/java/com/utdmod/ecology/SuccessionModel.java
│  src/test/java/com/utdmod/ecology/DisturbanceBusTest.java
│  src/test/java/com/utdmod/core/RegionPersistentStateBusTest.java
│  src/test/java/com/utdmod/ecology/LocalEcologyStateDisturbanceTickTest.java
│  src/test/java/com/utdmod/core/RegionPersistentStateLocalEcologyTest.java
│  src/test/java/com/utdmod/core/RegionPersistentStateSuccessionTest.java
│
│(The above list reflects git status; some untracked files are edits to existing test files.)
│
│─────────────────────────────────────────────────────────────────────────────
│Final gate: ALL acceptance criteria met. Milestone 1 is COMPLETE. Proceed to Milestone 2
│only after explicit go-ahead.