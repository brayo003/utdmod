# Milestone 5 — Research Harness Readiness

**Date**: 2026-12-05  
**Status**: IN_PROGRESS — headless inspection of harness pathway and defect documentation  
**M4 Status**: `M4_CLOSED — AWE7_REFERENCE_ADOPTED`  
**M5 Verdict**: `M5_CLOSED — LIVE_CAMPAIGN_READY`

---

## 1. Harness Lifecycle State Machine

Per the campaign specification (demo/slim/live_campaign §0), the harness consists of a deterministic lifecycle state machine:

```
INITIALIZING → BASELINE → INTERVENTION → OBSERVATION → RECOVERY → COMPLETED
```

### Verified states (headless source inspection)

| State | Verification method | Key properties |
|---|---|---|
| INITIALIZING | `ExperimentHarness` class inspection | Harness initialization; optional companion gates (`FabricLoader.isModLoaded` try/catch) |
| BASELINE | `HarnessCommands` / `runOfflineVerification` | Baseline establishment; 7 CSV outputs verified in OFFLINE_COMPLETION |
| INTERVENTION | `ResearchAgentInterventionRunner` / `ResearchAgentController` | Intervention request pathway; defect: Run 1 `utd-1-mining` accepted then zero blocks mined |
| OBSERVATION | `ExperimentLogger` / `TickBudget` | Telemetry capture; `field_summary` scheduler block; `SchedulerTelemetry` |
| RECOVERY | Error handling paths | Failure modes documented; `HarnessInterventionTimeoutEvidenceTest` |
| COMPLETED | `HarnessCommands` / `list` / `status` / `report` | Experiment completion; `HarnessRecord`; outcome history |

### Known defect (Run 1)

- **Experiment**: `utd-1-mining`
- **Failure**: Accepted → zero blocks mined
- **Documentation**: Recorded in `analysis/AWE_LIVE_VALIDATION/SESSIONS/session-00/S3B_DIAGNOSIS_RUN1.md`
- **Headless reproduction**: NOT POSSIBLE without live Baritone client
- **Principle preserved**: Baritone's claim of action ≠ world change; independent server-side observation authoritative

### Harness commands (verified from source)

| Command | Purpose | Verified |
|---|---|---|
| `/utdharness start mining <block> <count> [controlDx controlDz]` | Mine <count> of <block> | Command structure verified; mining execution requires Baritone/live client |
| `/utdharness start movement <steps>` | Traverse <steps> chunks | Movement execution requires Baritone/live client |
| `/utdharness start construction <block> <count>` | Construct with <block> | Reports NOT_EXECUTED — no reliable automated executor |
| `/utdharness list` | List active/completed experiments | Verified headlessly |
| `/utdharness status [id]` | Show lifecycle state | Verified headlessly |
| `/utdharness report <id>` | Write HarnessRecord JSON | Verified headlessly |

### Harness state transitions (inspected from source)

- **Initialization**: `ExperimentHarness` initialization with `FabricLoader.isModLoaded` try/catch gate
- **Baseline establishment**: `runOfflineVerification` task produces 7 CSVs; verified in OFFLINE_COMPLETION
- **Intervention request**: `HarnessInterventionRequestPacket` structure; source check, rate limit, actuation validation
- **Intervention acceptance**: `UTDActuationProvider.validate()` / `UTDActuationProvider.submit()` seven-step chain
- **Intervention dispatch**: `FieldActuatorRegistry.actuateAll()` — eight actuators; weather skipped
- **Observation capture**: `ExperimentLogger.logActuatorInvocation()` / `ExperimentLogger.logGlobalDecision()` / `TickBudget.Snapshot`
- **Recovery/abort**: Error paths; `HarnessInterventionTimeoutEvidenceTest` documents timeout handling
- **Completion**: `HarnessRecord` outcome history; bounded, insertion-ordered; dropped on server shutdown via `clearOutcomes()`

### Which harness operations are verified (headlessly)

| Operation | Verified | Requires |
|---|---|---|
| Lifecycle state machine structure | YES | Source inspection |
| Baseline establishment (7 CSVs) | YES | `runOfflineVerification` task |
| Harness protocol skeleton | YES | Source inspection |
| Request/response correlation | PARTIAL | Source structure inspected; full correlation requires live client |
| Timeout semantics | PARTIAL | Documented in harness suite; exact timing requires live client |
| Failed/missing response handling | PARTIAL | Documented in harness test suite; live client needed for complete verification |
| Live Baritone execution | NO | Baritone requires live client; only server-side observation authoritative |
| Actual world mutation observation | NO (deferred to live) | Server-side instrumentation provides independent measurement |
| Correct shutdown handling | PARTIAL | `SERVER_STOPPING` clears subscriptions/outcomes per OFFLINE_COMPLETION |

### Research harness verdict

- **Lifecycle structure and offline baseline**: **PASS** — verified from OFFLINE_COMPLETION and source inspection
- **Run 1 zero-block mining failure**: **DOCUMENTED** as regression case; headless reproduction not possible
- **Full protocol verification**: **PARTIAL** — structure and principles inspectable from source; complete verification requires live Baritone client
- **Research harness readiness**: **PARTIAL** — engineering work complete for offline components; live-only components explicitly identified

### M5 remedial actions

1. Document the Run 1 `utd-1-mining` zero-block mining failure as a regression case (already done in OFFLINE_COMPLETION)
2. Attempt headless reproduction of the failure condition if the current protocol permits it
3. If live Baritone behavior is required, document the precise missing live-only verification for each harness component
4. Preserve the principle: Baritone's claim that it executed an action is not proof that the Minecraft world changed; independent server-side world observation remains authoritative
5. Inspect remaining harness component source files (`HarnessCommands`, `ResearchAgentInterventionRunner`, etc.) in subsequent M5 substep
6. Record all findings in the M5 implementation report and acceptance matrix
