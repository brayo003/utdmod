# SubstrateEvent API Audit

## Executive Summary

**Status:** SOURCE_VERIFIED (API exists), NOT_INTEGRATED (no external callers)

The SubstrateEvent API provides a public interface for external adapters to submit events to the substrate. The API contract is well-defined with validation rules and caps. However, there are **no external callers** identified in the codebase, and the API is not registered or advertised. It appears to be an internal abstraction intended for future external integration.

## Source Files

**API core:**
- `src/main/java/com/utdmod/api/SubstrateEvent.java` (54 lines)
- `src/main/java/com/utdmod/api/SubstrateEventSink.java` (68 lines)
- `src/main/java/com/utdmod/api/SubstrateEventValidator.java` (88 lines)

**Tests:**
- `src/test/java/com/utdmod/tension/MultiAspectApiTest.java` (130+ lines)

## 6.1 Event Contract

### Schema Version

**Current version:** 1
**Recorded in:** SubstrateEvent.SCHEMA_VERSION
**Not embedded in events:** Events do not carry their own schema version

### Required Fields

**All required:**
- sourceId (Identifier) - caller identity
- mappingVersion (int) - mapping contract version (must be >= 1)
- eventType (Identifier) - event type classification
- dimension (Identifier) - world dimension
- chunk (ChunkPos) - target chunk coordinates
- gameTime (long) - Minecraft game time
- aspectInputs (Map<AspectType, Double>) - modal aspect contributions
- disturbanceMagnitude (double) - substrate impulse magnitude
- burstMagnitude (double) - burst impulse magnitude

**Optional:** None (all fields required, but can be zero/empty)

**Source:** SubstrateEvent.java:31-53

### Event Type Classification

**Semantic classification:** eventType Identifier
**Examples from tests:**
- "utdmod:mine" (mining)
- "utdmod:ritual" (ritual)
- Custom types allowed (any Identifier)

**Registry:** No centralized event type registry
**Validation:** Only checks non-null, not registered types

**Source:** MultiAspectApiTest.java:104-130

## 6.2 Validation Rules

### Acceptance Criteria

**SubstrateEventValidator.validate() checks:**

1. **NULL_EVENT** - event is null
2. **MISSING_SOURCE** - sourceId is null
3. **MISSING_EVENT_TYPE** - eventType is null
4. **MISSING_CHUNK** - chunk is null
5. **BAD_MAPPING_VERSION** - mappingVersion < 1
6. **NON_FINITE_MAGNITUDE** - disturbanceMagnitude or burstMagnitude is NaN/Infinity
7. **NEGATIVE_MAGNITUDE** - disturbanceMagnitude or burstMagnitude < 0
8. **MAGNITUDE_OVER_CAP** - disturbanceMagnitude > 2.0 or burstMagnitude > 2.0
9. **UNKNOWN_ASPECT_KEY** - aspect key is null
10. **BAD_ASPECT_VALUE** - aspect value is null, non-finite, < 0, or > 1.0

**Source:** SubstrateEventValidator.java:45-82

### Accepted and Rejected Event Types

**Accepted:** Any event type that passes validation
**Rejected:** Malformed events (null fields, out-of-range values)
**Event type registry:** NOT enforced (any Identifier accepted if non-null)

**Limitation:** No whitelisting of event types - any eventType Identifier is accepted if non-null.

### Magnitude Caps

**SubstrateEvent caps:**
- MAX_ASPECT_INPUT = 1.0 (per aspect)
- MAX_DISTURBANCE = 2.0
- MAX_BURST = 2.0

**Validation:** Enforced by SubstrateEventValidator
**Rationale:** Prevent external callers from injecting unbounded impulses

**Source:** SubstrateEvent.java:17-19, SubstrateEventValidator.java:67-70, 76-78

## 6.3 Thread-Safety Guarantees

### API Contract

**SubstrateEvent:** Immutable (all fields final, aspectInputs unmodifiable)
**SubstrateEventSink.apply():** Static method, no instance state
**SubstrateEventValidator.validate():** Static method, pure function

**Thread-safety:** YES - no shared mutable state in API layer

### Backend Thread-Safety

**ChunkTensionData:** Shared state accessed via PersistentStateManager
**Persistence:** Minecraft's PersistentStateManager handles synchronization
**Integration:** TensionServerTick runs on server thread

**Assumption:** API must be called from server thread (enforced by ServerWorld parameter)

**Limitation:** No explicit thread check - caller must ensure server-thread execution.

## 6.4 Event Ordering Guarantees

**API contract:** NO explicit ordering guarantees
**Implementation:** Events applied immediately on call
**Persistence:** Instantaneous impulses consumed during next integration step
**Modal inputs:** Accumulated until next modal integration step

**Limitation:** Out-of-order events from external callers could cause ordering issues if they depend on each other.

## 6.5 How Events Reach the Substrate

### Application Path

```
External caller
  ↓
SubstrateEventSink.apply(world, event)
  ↓
SubstrateEventValidator.validate(event)
  ↓
ChunkTensionData.getServerState(world)
  ↓
If modalEnabled:
  data.addModalContribution(chunk, aspect, value)
  ↓
If disturbanceMagnitude > 0:
  data.addInstantaneousImpulse(chunk, disturbanceMagnitude)
  ↓
Substrate integration (next TensionServerTick)
```

**Source:** SubstrateEventSink.java:43-67

### Integration Timing

**Impulses:** Consumed during ChunkTensionData.integrateChunkStates()
**Modal inputs:** Consumed during ModalState.integrateStep()
**Cadence:** Every 5 ticks (substrate integration cadence)

**Source:** ChunkTensionData.java:270-338

## 6.6 External Callers

### Current Callers

**Identified in source code:** NONE
**Grepped entire codebase:** No references to SubstrateEventSink.apply() outside of tests

**Test callers:**
- MultiAspectApiTest.java (unit tests only)

**Verdict:** NO external callers currently using the API.

### External Accessibility

**Package visibility:** public (com.utdmod.api)
**Registration:** NOT registered as a service or event bus
**Documentation:** Only Javadoc, no external-facing documentation
**Discovery:** External callers would need to know about the API via code inspection

**Limitation:** API is not discoverable or advertised to external mods.

## 6.7 Bypassing Existing Validation

### ResearchPerturbationBridge Path

**Internal path:**
```
Player event
  ↓
ResearchPerturbationBridge.applyMiningPerturbation()
  ↓
ChunkTensionData.addInstantaneousImpulse()
  ↓
ChunkTensionData.addModalContribution()
```

**API path:**
```
External caller
  ↓
SubstrateEventSink.apply()
  ↓
SubstrateEventValidator.validate()
  ↓
ChunkTensionData.addInstantaneousImpulse()
  ↓
ChunkTensionData.addModalContribution()
```

**Comparison:**
- API path has **additional validation** (SubstrateEventValidator)
- API path has **magnitude caps** (internal path has no caps)
- API path requires **explicit sourceId** (internal path has source inference)

**Verdict:** API path is **more restrictive** than internal path, does not bypass validation.

**Source:** SubstrateEventValidator.java:45-82 vs ResearchPerturbationBridge.java

## 6.8 Malformed or Excessive Events

### Malformed Events

**Handling:** Rejected by SubstrateEventValidator
**Result:** ApplyResult.rejected() with RejectReason and detail
**Impact:** No substrate mutation, no state change

**Source:** SubstrateEventSink.java:44-47

### Excessive Events

**Protection:**
- Magnitude caps (MAX_DISTURBANCE = 2.0, MAX_BURST = 2.0)
- Aspect input caps (MAX_ASPECT_INPUT = 1.0)
- Validation rejects over-cap events

**Rate limiting:** NOT implemented
**Throttling:** NOT implemented

**Limitation:** No rate limiting - a rapid flood of valid events could still cause problems.

### Destabilization Risk

**Potential issues:**
- Rapid valid events could overload impulse buffer
- No per-source rate limiting
- No global event rate limiting

**Mitigations:**
- Magnitude caps prevent single-event overload
- Integration cadence (5 ticks) provides natural throttling
- Impulses consumed per integration step

**Verdict:** SOME protection (magnitude caps), but NO rate limiting.

## 6.9 Provenance and Telemetry

### API Events in Telemetry

**Recording:** NOT automatically recorded
**SemanticTelemetry:** Only records SemanticReplayEvent (from ResearchPerturbationBridge)
**API events:** Not linked to SemanticTelemetry

**Evidence:** No references to SubstrateEvent in SemanticTelemetry.java

### Provenance Association

**Provenance tracking:** NOT automatic
**SourceId:** Captured in SubstrateEvent but not in SessionProvenance
**Traceability:** Limited to event sourceId, not session-level provenance

**Limitation:** API events are not automatically associated with session provenance.

## 6.10 Usability as External API

### API Characteristics

**Well-defined contract:** YES (schema, validation rules, caps)
**Documentation:** MINIMAL (Javadoc only)
**Registration:** NO (not registered as service)
**Discovery:** POOR (requires code inspection)
**Thread-safety:** YES (immutable events, static methods)
**Error handling:** GOOD (explicit rejection reasons)
**Rate limiting:** NO

### External Usability Verdict

**Current state:** INTERNAL ABSTRACTION
**Reasons:**
1. No external callers identified
2. Not registered or advertised
3. No external documentation
4. No service discovery mechanism
5. Appears to be designed for future external integration

**Intended use:** Third-party adapters (per Javadoc)
**Actual use:** Internal abstraction only

**Evidence:** Comment in SubstrateEvent.java:12-13 "Third-party / adapter event"

## 6.11 Evidence Labels

- **API contract:** SOURCE_VERIFIED
- **Validation rules:** SOURCE_VERIFIED
- **Magnitude caps:** SOURCE_VERIFIED
- **Thread-safety:** SOURCE_VERIFIED
- **Event ordering:** NOT_GUARANTEED
- **External callers:** NOT_INTEGRATED
- **API registration:** NOT_INTEGRATED
- **Service discovery:** NOT_INTEGRATED
- **Rate limiting:** NOT_IMPLEMENTED
- **Provenance association:** NOT_INTEGRATED
- **Telemetry recording:** NOT_INTEGRATED
- **External usability:** PARTIALLY_VERIFIED (well-defined but not advertised)

## 6.12 Recommendations

### For Production Use

1. **Register API as service** - Make it discoverable via Fabric Loader service registration
2. **Add rate limiting** - Implement per-source and global rate limits
3. **Document externally** - Add external-facing documentation beyond Javadoc
4. **Telemetry integration** - Record API events in SemanticTelemetry
5. **Provenance linking** - Associate API events with SessionProvenance
6. **Event type registry** - Implement whitelist for known event types
7. **Thread enforcement** - Explicitly check server-thread execution

### Current Status

The API is a **well-designed internal abstraction** with a clear contract and validation. However, it is **not currently usable as an external API** due to lack of registration, documentation, and discovery mechanisms. It appears to be prepared for future external integration but is not actively used by external callers.

---
*END OF SECTION 6*
