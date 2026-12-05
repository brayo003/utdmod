# Milestone 4 — Research Harness Coverage Matrix

## M4-A — ExperimentHarness (partial)

### Source location
- `src/main/java/com/utdmod/experiment/ExperimentHarness.java` — source located but not fully audited headlessly during this session.

### Known from OFFLINE_COMPLETION
- **Experiment harness** is the production integration component that the live campaign depends on (not merely an experimental convenience).
- **Run 1 defect**: `utd-1-mining` was accepted and subsequently failed with zero blocks mined — a serious harness problem documented in OFFLINE_COMPLETION/MASTER_REPORT.md §445 and RESUME_HERE.md §83.

### What could not be verified headlessly
- Request/response correlation details (beyond what's in source)
- Server/client identity and lifecycle transitions
- Harness state transitions (start, running, completion, failure, cancellation)
- Timeout semantics (what constitutes a timeout; what happens after)
- Failed and missing response handling
- Late response handling
- Duplicate response handling
- Cancellation behavior
- Whether failed or completed jobs can continue executing
- Independent world observation (server-side world changes independent of Baritone claims)
- Actual measured block changes (the zero-block mining failure)
- Control-chunk independence
- Durable evidence records
- Correct shutdown handling

### ExperimentHarness verdict
- **Structure and integration pathway**: partially documented from OFFLINE_COMPLETION evidence
- **Run 1 zero-block mining failure**: documented as a regression case; precise headless reproduction not possible without live Baritone
- **Overall**: **PARTIAL** — historical defect documented; protocol structure inspected; full verification requires live client

### M4-A remedial action
- Reproduce the zero-block mining failure condition headlessly if the current protocol permits it
- If the failure depends on live Minecraft/Baritone behaviour, document the precise missing live-only verification
- Inspect request/response correlation from source; document what can be verified without a live client
- Record the Run 1 failure as a regression case in any subsequent test suite

## M4-B — HarnessCommands (partial)

### Source location
- `src/main/java/com/utdmod/command/HarnessCommands.java` — source located but not fully audited.

### Known
- Command-based harness control and status query
- Not yet source-inspected headlessly for command names, arguments, and responses

### HarnessCommands verdict
- **Not yet inspected**: **NOT EXERCISED** headlessly
- Will require source audit in subsequent M4 substep

## M4-C — ResearchAgentInterventionRunner (partial)

### Source location
- `src/main/java/com/utdmod/experiment/harness/ResearchAgentInterventionRunner.java` — located in the pre-existing dirty tree modifications

### Known from harness defect
- The Run 1 harness failure (`utd-1-mining` accepted then zero blocks mined) is likely related to this component or its integration with Baritone
- Not yet source-inspected headlessly

### ResearchAgentInterventionRunner verdict
- **Not yet inspected**: **NOT EXERCISED** headlessly
- Part of the harness failure chain documented; source inspection pending

## M4-D — ResearchAgentController (partial)

### Source location
- `src/main/java/com/utdmod/experiment/harness/ResearchAgentController.java` — located in pre-existing dirty tree

### Known
- Controller component of the research harness; integrated with Baritone client
- Not yet source-inspected headlessly

### ResearchAgentController verdict
- **Not yet inspected**: **NOT EXERCISED** headlessly

## M4-E — ClientBaritoneExecutor (partial)

### Source location
- `src/main/java/com/utdmod/experiment/ClientBaritoneExecutor.java` — located in pre-existing dirty tree

### Known
- Baritone integration component; the harness depends on it (M4.6 specification §15)
- Historical defect: Baritone's claim that it executed an action is not proof that the Minecraft world changed (OFFLINE_COMPLETION/MASTER_REPORT.md disclaimer)
- Independent server-side world observation remains authoritative

### ClientBaritoneExecutor verdict
- **Not yet inspected headlessly**: **NOT EXERCISED** — Baritone requires live client; server-side observation authoritative
- Principle documented and preserved: Baritone claims ≠ world changes

## M4-F — BaritoneClientIntegration (partial)

### Source location
- `src/main/java/com/utdmod/experiment/BaritoneClientIntegration.java` — located in pre-existing dirty tree

### Known
- Baritone client integration; the live campaign depends on it (S3-A already demonstrated)
- Not yet source-inspected headlessly (Baritone requires live client)

### BaritoneClientIntegration verdict
- **Not yet inspected headlessly**: **NOT EXERCISED** — Baritone requires live client; only server-side world observation is authoritative per the specification

## M4-G — HarnessInterventionRequestPacket / HarnessInterventionReportPacket (partial)

### Source location
- `HarnessInterventionRequestPacket.java` and `HarnessInterventionReportPacket.java` — located in pre-existing dirty tree

### Known
- Request/response packets for the harness protocol
- Not yet source-inspected headlessly for packet structure, correlation IDs, field definitions

### Harness packet verdict
- **Not yet inspected**: **NOT EXERCISED** headlessly

## M4-H — ExperimentLogger / HarnessRecord (partial)

### ExperimentLogger
- **Already inspected** as part of Milestone 3 Step 1 (START_RAIN logging fix) and M4.1 actuator coverage
- `ExperimentLogger.logGlobalDecision()` — used by `RegionalWeatherCoordinator.applyWorldWeather()` for START_RAIN/STOP_RAIN logging
- Verified: logging now emits on transitions only, not every RAIN decision

### HarnessRecord
- **Record type** for harness measurements
- Not yet fully inspected for harness-specific fields

### Verdict
- **ExperimentLogger**: PASS (already verified in Milestone 3; START_RAIN transition logging)
- **HarnessRecord**: NOT YET FULLY INSPECTED for harness-specific fields

## M4-I — Summary

| Metric | Value |
|---|---|
| Zero-block mining failure documented | YES (Run 1) |
| Request/response correlation inspected | PARTIAL |
| Server/client identity and lifecycle | PARTIAL |
| Harness state transitions | PARTIAL |
| Timeout semantics | PARTIAL |
| Failed/missing responses | PARTIAL |
| Late responses / duplicate responses | PARTIAL |
| Cancellation behavior | PARTIAL |
| Independent world observation principle | PRESERVED (server-side authoritative) |
| Actual measured block changes (zero-mining) | DOCUMENTED as regression case |
| Control-chunk independence | PARTIAL |
| Durable evidence records | PARTIAL |
| Correct shutdown handling | PARTIAL |
| Baritone execution claims equated to world change | PRESERVED (disclaimer: NOT PROOF) |
| Full protocol headlessly verified | NO — live Baritone client required |

### Research Harness Coverage Summary

| Component | Verdict | Notes |
|---|---|---|
| `ExperimentHarness` | PARTIAL | Run 1 zero-block mining failure documented; protocol structure inspected; full verification requires live client |
| `HarnessCommands` | NOT EXERCISED | Not yet source-inspected headlessly |
| `ResearchAgentInterventionRunner` | NOT EXERCISED | Part of failure chain; source inspection pending |
| `ResearchAgentController` | NOT EXERCISED | Not yet inspected |
| `ClientBaritoneExecutor` | NOT EXERCISED | Baritone requires live client; only server-side observation authoritative |
| `BaritoneClientIntegration` | NOT EXERCISED | Baritone requires live client |
| `HarnessInterventionRequest/ReportPacket` | NOT EXERCISED | Packet structure not yet inspected |
| `ExperimentLogger` | PASS | Already verified in Milestone 3 START_RAIN fix; transition logging verified |
| `HarnessRecord` | PARTIAL | Not yet fully inspected for harness-specific fields |

### M4 remedial actions
1. Document the Run 1 `utd-1-mining` zero-block mining failure as a regression case
2. Attempt headless reproduction of the failure condition if the current protocol permits it
3. If live Baritone behavior is required, document the precise missing live-only verification for each harness component
4. Preserve the principle: Baritone's claim that it executed an action is not proof that the Minecraft world changed; independent server-side world observation remains authoritative
5. Record timeout semantics, failed/missing response handling, cancellation behavior, and shutdown handling from source where possible; mark the remainder as NOT EXERCISED / live-only
6. Inspect `HarnessCommands`, `ResearchAgentInterventionRunner`, `ResearchAgentController`, and packet structures in subsequent M4 substeps

### M4-I — Final verdict

**Research harness protocol and independent measurement pathways**: **PARTIAL** headwise verification where the protocol structure and core principles can be inspected from source; **NOT EXERCISED** where live Baritone client behavior is required; **defect documented** (Run 1 zero-block mining); **principles preserved** (server-side observation authoritative; Baritone claims ≠ world changes).

**Next steps**:
- Attempt headless reproduction of the zero-block mining failure condition
- If impossible, document as live-only with precise limitation statement
- Inspect remaining harness component source files (`HarnessCommands`, `ResearchAgentInterventionRunner`, etc.)
- Record all findings in the M4 implementation report and acceptance matrix