# Cross-Subsystem Integration Matrix

## Integration Status Legend

- **DIRECTLY_INTEGRATED**: Explicit, intentional coupling with code references
- **INDIRECTLY_INTEGRATED**: Coupled through shared data structures or events
- **PARTIALLY_INTEGRATED**: Some integration exists but incomplete
- **NOT_INTEGRATED**: No coupling identified
- **UNKNOWN**: Cannot determine from audit

## Subsystem Interactions

### Modal Substrate × Other Subsystems

| Subsystem | Integration Type | Evidence | Notes |
|-----------|------------------|----------|-------|
| Semantic Telemetry | DIRECTLY_INTEGRATED | ChunkTensionData.java:343-349 | Modal intensities recorded in SemanticFieldSnapshot |
| Replay | DIRECTLY_INTEGRATED | OfflineFieldReplay.java:220-228, 305-314 | Modal state replayed in both single-cell and spatial modes |
| SubstrateEvent API | DIRECTLY_INTEGRATED | SubstrateEventSink.java:53-60 | API events feed modal state via addModalContribution |
| Harness | NOT_INTEGRATED | - | Harness does not use modal state |
| Provenance | NOT_INTEGRATED | - | Provenance does not track modal parameters |
| Research Automation | NOT_INTEGRATED | - | Research automation does not use modal state |
| Visualization | NOT_INTEGRATED | - | Overlay does not display modal state |

### Semantic Telemetry × Other Subsystems

| Subsystem | Integration Type | Evidence | Notes |
|-----------|------------------|----------|-------|
| Modal Substrate | DIRECTLY_INTEGRATED | ChunkTensionData.java:343-349 | Records modal intensities |
| Replay | DIRECTLY_INTEGRATED | OfflineFieldReplay.java:219, 304 | Calls SemanticTelemetry.recordPerturbation and recordFieldSnapshot |
| SubstrateEvent API | NOT_INTEGRATED | - | API events not recorded in telemetry |
| Harness | NOT_INTEGRATED | - | Harness outcomes not recorded in telemetry |
| Provenance | DIRECTLY_INTEGRATED | SemanticTelemetry.java:185, 263-264 | Telemetry calls SessionProvenance for integrity checks |
| Research Automation | NOT_INTEGRATED | - | Research actions not recorded in telemetry |
| Visualization | NOT_INTEGRATED | - | Overlay uses separate packet sync |

### Replay × Other Subsystems

| Subsystem | Integration Type | Evidence | Notes |
|-----------|------------------|----------|-------|
| Modal Substrate | DIRECTLY_INTEGRATED | OfflineFieldReplay.java:220-228, 305-314 | Replays modal state evolution |
| Semantic Telemetry | DIRECTLY_INTEGRATED | OfflineFieldReplay.java:219, 304 | Writes telemetry during replay |
| SubstrateEvent API | INDIRECTLY_INTEGRATED | SemanticReplayEvent has aspectInputs | Can replay events with aspect inputs |
| Harness | NOT_INTEGRATED | - | Harness interventions not replayed |
| Provenance | NOT_INTEGRATED | - | Replay does not use provenance |
| Research Automation | NOT_INTEGRATED | - | Research actions not replayed |
| Visualization | NOT_INTEGRATED | - | Replay does not drive visualization |

### SubstrateEvent API × Other Subsystems

| Subsystem | Integration Type | Evidence | Notes |
|-----------|------------------|----------|-------|
| Modal Substrate | DIRECTLY_INTEGRATED | SubstrateEventSink.java:53-60 | API feeds modal state |
| Semantic Telemetry | NOT_INTEGRATED | - | API events not recorded in telemetry |
| Replay | INDIRECTLY_INTEGRATED | SemanticReplayEvent matches API schema | Can replay API events |
| Harness | NOT_INTEGRATED | - | Harness does not use API |
| Provenance | NOT_INTEGRATED | - | API events not linked to provenance |
| Research Automation | NOT_INTEGRATED | - | Research automation does not use API |
| Visualization | NOT_INTEGRATED | - | API events not visualized |

### Harness × Other Subsystems

| Subsystem | Integration Type | Evidence | Notes |
|-----------|------------------|----------|-------|
| Modal Substrate | NOT_INTEGRATED | - | Harness does not use modal state |
| Semantic Telemetry | NOT_INTEGRATED | - | Harness outcomes not recorded in telemetry |
| Replay | NOT_INTEGRATED | - | Harness interventions not replayed |
| SubstrateEvent API | NOT_INTEGRATED | - | Harness does not use API |
| Provenance | INDIRECTLY_INTEGRATED | HarnessProvenance.java:25 | Harness reads SessionProvenance for correlation |
| Research Automation | PARTIALLY_INTEGRATED | HarnessInterventionClient.java | Harness client uses Baritone integration |
| Visualization | NOT_INTEGRATED | - | Harness not visualized |

### Provenance × Other Subsystems

| Subsystem | Integration Type | Evidence | Notes |
|-----------|------------------|----------|-------|
| Modal Substrate | NOT_INTEGRATED | - | Provenance does not track modal parameters |
| Semantic Telemetry | DIRECTLY_INTEGRATED | SemanticTelemetry.java:185, 263-264 | Telemetry calls SessionProvenance |
| Replay | NOT_INTEGRATED | - | Replay does not use provenance |
| SubstrateEvent API | NOT_INTEGRATED | - | API events not linked to provenance |
| Harness | INDIRECTLY_INTEGRATED | HarnessProvenance.java:25 | Harness reads SessionProvenance |
| Research Automation | NOT_INTEGRATED | - | Research actions not linked to provenance |
| Visualization | NOT_INTEGRATED | - | Visualization not linked to provenance |

### Research Automation × Other Subsystems

| Subsystem | Integration Type | Evidence | Notes |
|-----------|------------------|----------|-------|
| Modal Substrate | NOT_INTEGRATED | - | Research automation does not use modal state |
| Semantic Telemetry | NOT_INTEGRATED | - | Research actions not recorded in telemetry |
| Replay | NOT_INTEGRATED | - | Research actions not replayed |
| SubstrateEvent API | NOT_INTEGRATED | - | Research automation does not use API |
| Harness | PARTIALLY_INTEGRATED | HarnessInterventionClient.java | Harness client uses Baritone integration |
| Provenance | NOT_INTEGRATED | - | Research actions not linked to provenance |
| Visualization | NOT_INTEGRATED | - | Research actions not visualized |

### Visualization × Other Subsystems

| Subsystem | Integration Type | Evidence | Notes |
|-----------|------------------|----------|-------|
| Modal Substrate | NOT_INTEGRATED | - | Overlay does not display modal state |
| Semantic Telemetry | NOT_INTEGRATED | - | Overlay uses separate packet sync |
| Replay | NOT_INTEGRATED | - | Replay does not drive visualization |
| SubstrateEvent API | NOT_INTEGRATED | - | API events not visualized |
| Harness | NOT_INTEGRATED | - | Harness not visualized |
| Provenance | NOT_INTEGRATED | - | Visualization not linked to provenance |
| Research Automation | NOT_INTEGRATED | - | Research actions not visualized |

## Key Integration Findings

### Well-Integrated

1. **Modal Substrate ↔ Semantic Telemetry**
   - Modal intensities recorded in snapshots
   - Direct code coupling

2. **Modal Substrate ↔ Replay**
   - Modal state replayed in both modes
   - Uses production ModalState class

3. **Modal Substrate ↔ SubstrateEvent API**
   - API feeds modal state
   - Direct code coupling

4. **Semantic Telemetry ↔ Provenance**
   - Telemetry calls SessionProvenance
   - Config drift detection

5. **Replay ↔ Semantic Telemetry**
   - Replay writes telemetry
   - Enables replay analysis

### Poorly Integrated

1. **Harness × Modal Substrate**
   - No modal state usage
   - Harness interventions not modal-aware

2. **Harness × Semantic Telemetry**
   - Harness outcomes not recorded
   - No telemetry integration

3. **Harness × Replay**
   - Harness interventions not replayed
   - Cannot replay harness runs

4. **SubstrateEvent API × Semantic Telemetry**
   - API events not recorded
   - No telemetry integration

5. **SubstrateEvent API × Provenance**
   - API events not linked to provenance
   - No traceability

6. **Research Automation × Most Subsystems**
   - Research actions not recorded in telemetry
   - Research actions not replayed
   - Research actions not linked to provenance
   - Research actions not visualized

7. **Visualization × Most Subsystems**
   - Overlay only shows substrate state (not modal)
   - Overlay not integrated with telemetry
   - Overlay not integrated with provenance

## Integration Completeness

### Modal Substrate
- **Integrated with:** Telemetry, Replay, API
- **Not integrated with:** Harness, Provenance, Research Automation, Visualization
- **Completeness:** PARTIAL (3/7)

### Semantic Telemetry
- **Integrated with:** Modal, Replay, Provenance
- **Not integrated with:** API, Harness, Research Automation, Visualization
- **Completeness:** PARTIAL (3/7)

### Replay
- **Integrated with:** Modal, Telemetry
- **Indirectly with:** API (via schema match)
- **Not integrated with:** Harness, Provenance, Research Automation, Visualization
- **Completeness:** PARTIAL (2.5/7)

### SubstrateEvent API
- **Integrated with:** Modal
- **Indirectly with:** Replay (via schema match)
- **Not integrated with:** Telemetry, Harness, Provenance, Research Automation, Visualization
- **Completeness:** POOR (1.5/7)

### Harness
- **Integrated with:** Provenance (indirect), Research Automation (partial)
- **Not integrated with:** Modal, Telemetry, Replay, API, Visualization
- **Completeness:** POOR (1.5/7)

### Provenance
- **Integrated with:** Telemetry
- **Indirectly with:** Harness
- **Not integrated with:** Modal, Replay, API, Research Automation, Visualization
- **Completeness:** POOR (1.5/7)

### Research Automation
- **Integrated with:** Harness (partial)
- **Not integrated with:** Modal, Telemetry, Replay, API, Provenance, Visualization
- **Completeness:** POOR (0.5/7)

### Visualization
- **Not integrated with:** Any subsystem
- **Completeness:** NONE (0/7)

## Summary

The six post-GitHub additions form a **loosely connected system** rather than a coherent integrated platform.

**Strong integration cluster:**
- Modal Substrate ↔ Semantic Telemetry ↔ Replay

**Isolated components:**
- SubstrateEvent API (only integrated with Modal)
- Harness (only integrated with Provenance and Research Automation)
- Research Automation (only integrated with Harness)
- Visualization (not integrated with anything)

**Missing integrations:**
- Harness does not use modal state or telemetry
- API events not recorded in telemetry or linked to provenance
- Research actions not tracked across the system
- Visualization not integrated with any subsystem

**Recommendation:** The subsystems need intentional integration design to form a coherent platform rather than independent components.

---
*END OF SECTION 8*
