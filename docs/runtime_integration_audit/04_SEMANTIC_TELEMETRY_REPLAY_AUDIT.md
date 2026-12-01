# Semantic Telemetry and Replay Audit

## Executive Summary

**Status:** RUNTIME_PATH_VERIFIED (telemetry), PARTIALLY_VERIFIED (replay)

Semantic telemetry is integrated into the runtime path and writes field snapshots and perturbation events to JSONL. Offline replay reuses production field-implementation code (not duplicated equations) to reconstruct field state from events. However, replay fidelity is **NOT verified** against actual runtime trajectories due to lack of comparative test fixtures.

## Source Files

**Telemetry:**
- `src/main/java/com/utdmod/replay/SemanticTelemetry.java` (200+ lines)
- `src/main/java/com/utdmod/replay/SemanticFieldSnapshot.java`
- `src/main/java/com/utdmod/replay/SemanticReplayEvent.java`
- `src/main/java/com/utdmod/replay/SemanticTelemetrySchema.java`

**Replay:**
- `src/main/java/com/utdmod/replay/OfflineFieldReplay.java` (350+ lines)
- `src/main/java/com/utdmod/replay/ScenarioCatalog.java`
- `src/main/java/com/utdmod/replay/SemanticReplayFixtureLoader.java`

**Supporting:**
- `src/main/java/com/utdmod/replay/BehavioralMetrics.java`
- `src/main/java/com/utdmod/replay/BehavioralPerturbationTransforms.java`
- `src/main/java/com/utdmod/replay/EventProvenance.java`

## 5.1 Telemetry

### Runtime Events Recorded

**Configuration:**
- `UTDConfig.semanticTelemetryEnabled` (default: true)
- `UTDConfig.semanticTelemetryPersist` (default: true)

**Event types:**
1. **Field snapshots** (SemanticFieldSnapshot)
   - A, M, D, B values
   - Modal intensities (if enabled)
   - Tick, chunk coordinates
   - Integration phase (post_substrate_post_modal)

2. **Perturbations** (SemanticReplayEvent)
   - Event ID, tick, chunk coordinates
   - Event type (MINING, COMBAT, etc.)
   - Disturbance magnitude
   - Aspect inputs (map of AspectType → contribution)
   - Provenance ID
   - Certainty flag
   - Calibration coefficients flag

3. **Run metadata**
   - Scenario ID
   - Note
   - Privacy flags (player identity, chat, raw input)

4. **Provenance integrity warnings**
   - Config drift detection
   - Session ID

**Source:** SemanticTelemetry.java:97-145, ChunkTensionData.java:343-349

### Substrate Variables Recorded

**SubstrateState (all 11 fields):**
- Activation A
- Memory M
- Transport T
- Field Depth D
- Baseline B
- External input
- Readiness R
- Radius
- Capacity C
- Peak activation
- Convergence
- Structural resistance S
- Memory timer
- Stability timer
- Burst EWMA
- Activation exposure
- Flow exposure

**ModalState (if enabled):**
- intensity[6] (per aspect)
- exposure[6] (per aspect)
- Mean exposure

**Source:** SemanticFieldSnapshot.java

### Snapshot Cadence

**Runtime path:** ChunkTensionData.integrateChunkStates() (line 343-349)
**Timing:** After substrate integration AND modal integration
**Condition:** `semanticTelemetryOn && !nextStates.isEmpty()`
**Scope:** All chunks with updated substrate state

**Source:** ChunkTensionData.java:343-349

### Event Ordering

**In-memory buffer:** ArrayDeque (FIFO)
**Overflow:** Oldest records dropped when buffer exceeds 50,000 entries
**Persist ordering:** Sequential append to JSONL file
**No reordering:** Events recorded in tick order as they occur

**Source:** SemanticTelemetry.java:34, 37, 83-95

### Coordinate and Region Identity

**Chunk coordinates:** chunk_x, chunk_z
**Region identity:** NOT recorded in snapshots
**Tick:** Logical tick number
**World/dimension:** NOT recorded (assumes single-world session)

**Limitation:** No dimension or world ID tracking, which could cause ambiguity in multi-world servers.

### Schema Versioning

**Current version:** SemanticTelemetrySchema.VERSION
**Recorded per event:** schema_version field
**Migration:** No automatic migration logic
**Backward compatibility:** Consumers must handle schema changes

**Source:** SemanticTelemetrySchema.java

### Configuration and Parameter Capture

**Effective configuration:** Captured by SessionProvenance
**Parameters:** NOT individually recorded per snapshot
**Rationale:** Parameters assumed constant per session; provenance captures them

**Source:** SessionProvenance.effectiveConfigSection()

### Event Provenance

**Provenance ID:** Embedded in each perturbation event
**Source:** SemanticReplayEvent.provenance.id
**Traceability:** Links event to SessionProvenance record

**Source:** SemanticTelemetry.java:133

### Error Handling

**I/O failures:** Swallowed (never aborts simulation)
**Persist I/O counter:** persistIoFailures tracks failures
**Overflow:** droppedCount tracks FIFO overflow
**Null events:** Rejected (recorded in rejection reasons in replay)

**Source:** SemanticTelemetry.java:164-165, 91

### Incomplete Records

**Handling:** No explicit validation
**Recovery:** Not implemented
**Integrity:** No checksums or CRCs

**Limitation:** Corrupted JSONL lines would cause parse errors without recovery.

### Reconstruction vs Approximation

**Telemetry source:** ACTUAL runtime state
- SubstrateState from ChunkTensionData (snapshotCopy)
- ModalState from ChunkTensionData (snapshotCopy)
- Values are exact copies of runtime state

**Not reconstructed:** No approximation or estimation

**Verdict:** Telemetry records **actual runtime state**, not approximations.

## 5.2 Replay

### What is Replayed

**Replay scope:**
- Substrate field evolution (A, M, D, B, T)
- Modal state evolution (if enabled)
- Perturbation events
- Spatial transport (SPATIAL_MOORE mode only)
- Regional baseline (SPATIAL_MOORE mode only)

**NOT replayed:**
- Actuators (ore placement, mob behavior, etc.)
- World mutations
- Chunk lifecycle (load/unload)
- Player movement
- Minecraft event scheduling
- Mining rate decay
- Multiplayer interactions

**Source:** OfflineFieldReplay.java:20-50

### Initial Conditions Required

**Single-cell mode:**
- Zero-initialized SubstrateState
- Zero-initialized ModalState (if enabled)
- No spatial stencil
- No transport

**Spatial mode:**
- Grid of zero-initialized SubstrateState (-R..R in x and z)
- Grid of zero-initialized ModalState
- Spatial stencil computed from neighbors
- Transport computed from neighbors

**Custom initial conditions:** NOT supported (always zero start)

**Source:** OfflineFieldReplay.java:200-202, 276-282

### Parameters Required

**Required:**
- ParameterSet (all substrate coefficients)
- ModalParams (decay rates, exposure tau)
- Integration cadence (integrationEveryNTicks)
- Snapshot cadence (snapshotEvery)
- Spatial radius (SPATIAL_MOORE mode)

**Default parameters:** ParameterSet.runtime(), ModalParams()

**Source:** OfflineFieldReplay.java:58-76

### Update Ordering

**Replay ordering:**
1. Sort events by tick, chunk, event type, source ID (deterministic)
2. For each tick:
   a. Apply all events at that tick
   b. If tick % integrationEveryNTicks == 0:
      - Integrate substrate
      - Integrate modal (if enabled)
   c. If tick % snapshotEvery == 0:
      - Record snapshot

**Match to runtime:** YES (5-tick cadence, substrate then modal)

**Source:** OfflineFieldReplay.java:189-194, 214-252

### Production Field Implementation Reuse

**SubstrateState:** YES - uses production SubstrateState class
**FieldDerivative:** YES - uses applyUnifiedFieldStep() and integrateCopy()
**SpatialStencil:** YES - uses production SpatialStencil
**SubstrateTransport:** YES - uses production computeIncoming and computeAbsoluteThroughput
**RegionalBaseline:** YES - uses production RegionalBaseline methods
**ModalState:** YES - uses production ModalState class
**ModalParams:** YES - uses production ModalParams class

**Verdict:** Replay **reuses production field implementation**, not duplicated equations.

**Source:** OfflineFieldReplay.java:236-241, 326-346

### Duplicated Equations

**Substrate equations:** NOT duplicated (reuses production code)
**Modal equations:** NOT duplicated (reuses production code)
**Transport equations:** NOT duplicated (reuses production code)

**Verdict:** No equation duplication - replay calls production methods directly.

### Interventions and Perturbations

**Replayed:** YES
- Perturbation events from SemanticReplayEvent
- Aspect inputs (modal contributions)
- Disturbance magnitude

**Not replayed:**
- Interventions (harness commands)
- Direct block mutations
- Player actions

**Source:** OfflineFieldReplay.java:215-229, 294-315

### Determinism

**Event ordering:** Deterministic sort (tick, chunk, type, source)
**Spatial initialization:** Deterministic (zero start)
**Integration:** Deterministic (Euler with fixed dt)
**Snapshot timing:** Deterministic (modulo arithmetic)

**Potential non-determinism:**
- HashMap iteration order (mitigated by LinkedHashMap in trajectory)
- Floating-point precision (unavoidable)

**Verdict:** Replay is **deterministic within floating-point precision**.

**Source:** OfflineFieldReplay.java:189-194

### Missing Records and Schema Changes

**Missing records handling:**
- Null events: rejected
- Negative ticks: rejected
- Non-finite magnitude: rejected
- Out-of-grid events: rejected (SPATIAL_MOORE mode)
- Beyond horizon: excluded

**Schema changes:**
- No automatic migration
- Unknown fields ignored
- Version field allows consumer-side handling

**Limitation:** No graceful handling of schema changes in replay code itself.

**Source:** OfflineFieldReplay.java:167-186

## 5.3 Replay Fidelity

### Comparison Status

**Existing fixtures:** NOT identified in audit
**Comparative tests:** NOT executed in this audit
**Numerical residuals:** NOT computed
**Tolerance analysis:** NOT performed

**Verdict:** Replay fidelity is **NOT VERIFIED** due to lack of comparative test data.

### Parsing Success

**Status:** SOURCE_VERIFIED
- Event parsing logic documented
- Rejection reasons tracked
- Result.allEventsAccountedFor() validates completeness

**Source:** OfflineFieldReplay.java:162-196, 131-133

### Replay Execution Success

**Status:** SOURCE_VERIFIED
- Integration loop implemented
- Modal integration implemented
- Spatial mode implemented
- Result object reports counts

**Source:** OfflineFieldReplay.java:198-267, 269-361

### Numerical Reconstruction

**Status:** SOURCE_VERIFIED (but not validated)
- Uses production SubstrateState methods
- Uses production transport and stencil
- Uses production modal integration
- Should match runtime within floating-point precision

**Missing:** Actual comparison with runtime snapshots

### Behavioral Reconstruction

**Status:** NOT_INTEGRATED
- Actuators not replayed
- World mutations not replayed
- Only field state reconstructed

**Limitation:** Replay reconstructs field dynamics, not gameplay behavior.

### Independent Reproducibility

**Status:** PARTIALLY_VERIFIED
- Deterministic event ordering
- Production code reuse
- Headless execution (no Minecraft required)

**Missing:**
- Cross-validation with runtime
- Fixture sharing between runtime and replay

## 5.4 Distinctions

### Parsing Success vs Replay Execution Success

**Parsing success:** Events loaded and validated
**Replay execution success:** Integration loop completed without exceptions
**Both:** SOURCE_VERIFIED

### Numerical Reconstruction vs Behavioral Reconstruction

**Numerical reconstruction:** Field state (A, M, D, B, modal) - SOURCE_VERIFIED
**Behavioral reconstruction:** Actuators, world mutations - NOT_INTEGRATED

### Independent Reproducibility

**Deterministic replay:** YES (within floating-point precision)
**Runtime parity:** NOT VERIFIED (no comparative tests)

## 5.5 Evidence Labels

- **Telemetry generation:** RUNTIME_PATH_VERIFIED
- **Substrate variables recorded:** SOURCE_VERIFIED
- **Snapshot cadence:** RUNTIME_PATH_VERIFIED
- **Event ordering:** SOURCE_VERIFIED
- **Configuration capture:** RUNTIME_PATH_VERIFIED (via SessionProvenance)
- **Event provenance:** RUNTIME_PATH_VERIFIED
- **Error handling:** SOURCE_VERIFIED
- **Perturbation replay:** SOURCE_VERIFIED
- **Production implementation reuse:** SOURCE_VERIFIED
- **Determinism:** SOURCE_VERIFIED
- **Numerical reconstruction:** SOURCE_VERIFIED (not validated)
- **Behavioral reconstruction:** NOT_INTEGRATED
- **Runtime parity:** NOT_VERIFIED
- **Schema migration:** NOT_TESTED

## 5.6 Critical Limitations

1. **No numerical fidelity verification**
   - No comparative tests between runtime and replay
   - Cannot guarantee replay matches runtime within tolerance

2. **No behavioral reconstruction**
   - Actuators not replayed
   - World mutations not replayed
   - Only field state, not gameplay

3. **No dimension/world tracking**
   - Telemetry lacks dimension ID
   - Multi-world servers would have ambiguous records

4. **No schema migration**
   - Schema changes require manual handling
   - No automatic migration logic

5. **Zero initial conditions only**
   - Cannot replay from arbitrary initial state
   - Always starts from zero

6. **No fixture sharing**
   - No identified fixtures from runtime
   - Cannot validate replay against actual runtime data

---
*END OF SECTION 5*
