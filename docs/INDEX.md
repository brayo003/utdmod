# UTD Mod Documentation Index

**Minecraft 1.20.4 Fabric · Substrate Tension System · Research Prototype (v1.3)**

This index lists the documents under `docs/` with a trust status.

- ✅ — describes the current implementation (verified against source)
- ⚠ — accurate information mixed with outdated sections (read the inline banners)
- 🗄 — archived / historical; must not be used as a reference for the current system
- — — present but not individually re-audited

> **Refreshed 2026-11-12.** The previous revision (2026-07-15) predated the Field Contract stages,
> actuator telemetry, the Baritone intervention harness, and the forensic / runtime-integration
> audits; those are now indexed below. The canonical equation/parameter documents were not changed.

Canonical implementation reference:

`architecture_audit/EQUATIONS.md` and `architecture_audit/PARAMETER_CATALOG.md` define the current
runtime substrate. When historical analysis or older reports disagree with these documents, the
current Java implementation and these two documents take precedence.

---

## Start here

| File | Status | Description |
|---|---|---|
| `README.md` (repo root) | ✅ | High-level mod overview and current status |
| `release/README.md` | ✅ | **Phase 9.1 release documentation index (start here for install/commands/API)** |
| `release/INSTALLATION.md` | ✅ | Requirements, build, server/client installation |
| `release/CONFIGURATION.md` | ✅ | Active properties, system properties, HUD keys |
| `release/COMMANDS.md` | ✅ | Registered commands and arguments |
| `release/API_AND_INTEGRATION.md` | ✅ | Public API and companion integration example |
| `release/GAMEPLAY_AND_REGIONS.md` | ✅ | Player-facing behaviour and region lifecycle |
| `release/KNOWN_LIMITATIONS.md` | ✅ | Untested paths and design limits |
| `release/PERFORMANCE.md` | ✅ | Instrumentation and measurement method |
| `docs/AUDIT_REPORT.md` | 🗄 | Full documentation audit (2026-07-15); meta-record of the doc cleanup |
| `docs/PROPOSED_STRUCTURE.md` | 🗄 | Proposed documentation reorg (2026-07-15); partially applied |
| `analysis/UTD_TELEMETRY_REPORT.md` | ✅ | Empirical substrate telemetry from 4 Minecraft runs |

---

## Architecture (current system)

| File | Status | Description |
|---|---|---|
| `architecture_audit/00_EXECUTION_PIPELINE.md` | ✅ | Server tick sequence, substrate integration pipeline |
| `architecture_audit/EQUATIONS.md` | ✅ | All verified current equations |
| `architecture_audit/PARAMETER_CATALOG.md` | ✅ | All ParameterSet defaults and threshold values |
| `architecture_audit/STATE_MACHINE.md` | ✅ | Chunk states, region states, storm flags, corruption tiers |
| `architecture_audit/SUMMARY.md` | ✅ | System overview and framing |
| `architecture_audit/01_EVENT_INJECTION.md` | ✅ | Player event → substrate impulse injection |
| `architecture_audit/02_LOCAL_FIELD.md` | ✅ | Per-chunk substrate state and FieldDerivative update |
| `architecture_audit/03_REGION_SYSTEM.md` | ✅ | Region building from active substrate chunks |
| `architecture_audit/04_GLOBAL_SYSTEM.md` | ✅ | TensionManager as derived metric aggregator |
| `architecture_audit/05_STORM_SYSTEM.md` | ✅ | StormManager, region-based storm selection |
| `architecture_audit/06_ECOLOGY.md` | ✅ | RegionEcologyManager, block mutation |
| `architecture_audit/07_NETWORKING.md` | ✅ | TensionSyncPacket → TensionSyncState |
| `architecture_audit/08_PRESENTATION.md` | ✅ | Client audio/visual presentation layer |
| `architecture_audit/09_INVARIANTS.md` | — | Not re-audited; may contain outdated invariants |
| `architecture_audit/10_FAILURE_MODES.md` | — | Not re-audited; may reference old system |
| `architecture_audit/11_PERFORMANCE.md` | — | Not re-audited; tick cadences may be outdated |
| `architecture_audit/PERCEPTUAL_SYNTHESIS_SUMMARY.md` | ✅ | Perceptual synthesis layer summary |
| `architecture_audit/PERCEPTUAL_CALIBRATION_GUIDE.md` | ✅ | Client presentation calibration guide |
| `architecture_audit/README_PERCEPTUAL_SYNTHESIS.md` | ✅ | Perceptual synthesis overview |

Additional `architecture_audit/` reference files present but **not individually re-audited** (may
describe an earlier state; cross-check against source before relying on them):
`SYSTEM_OVERVIEW.md`, `CALL_GRAPH.md`, `STATE_MUTATIONS.md`, `CRITICAL_FILES.md`,
`DEPENDENCY_GRAPH.md`, `CONTROL_AND_INTERVENTION.md`, `TUNING_SURFACE.md`, `LOGGER_AUDIT.md`,
`SESSION_EXPORT_SYSTEM.md`, `TEST_HARNESS.md`, `EXTENSION_POINTS.md`, `INTEGRATION_GUIDE.md`,
`IMPLEMENTATION_MAP.md`, `DATAFLOW_DIAGRAM.txt`, `all.txt`.

---

## Implementation notes

| File | Status | Description |
|---|---|---|
| `implementation/SUBSTRATE_IMPLEMENTATION_LEDGER.md` | ✅ | Substrate port milestone record |
| `implementation/ECOLOGICAL_STABILITY_IMPLEMENTATION.md` | ⚠ | Ecology changes (accurate); math section is historical (pre-refactor equations) |
| `implementation/FIELD_CONTRACT_GAP_REPORT_STAGE_A.md` | ✅ | Field-contract baseline gap report (2026-10-28) |
| `implementation/FIELD_CONTRACT_STAGE_B1_REPORT.md` | ✅ | Memory qualification + Structural Resistance (S) |
| `implementation/FIELD_CONTRACT_STAGE_B2_REPORT.md` | ✅ | Depth ledger (filtered activation, absolute flow) |
| `implementation/FIELD_CONTRACT_STAGE_B3_REPORT.md` | ✅ | Transport conservation + local/regional baseline |
| `implementation/FIELD_CONTRACT_STAGE_C_REPORT.md` | ✅ | Multi-aspect API + persistence (six-channel AspectType) |
| `implementation/FIELD_CONTRACT_STAGE_D_REPORT.md` | ✅ | Semantic telemetry + offline replay |
| `implementation/FIELD_CONTRACT_STAGE_E_REPORT.md` | ✅ | Validation + gameplay checklist + machine-readable gates |
| `implementation/field_contract_stage_e_gates.json` | ✅ | Machine-readable Stage E gate results |
| `implementation/CURSOR_IMPLEMENTATION_AUDIT_VS_DEMO_HIA.md` | ✅ | Production vs demo/HIA implementation audit (2026-10-28) |
| `implementation/CURSOR_POST_AUDIT_IMPLEMENTATION_REPORT.md` | ✅ | Post-audit gap closures + go/no-go verdict (2026-10-28) |
| `implementation/UTD_FORENSIC_AUDIT_EVENT_TELEMETRY_REPLAY.md` | ✅ | Event delivery / live telemetry / replay forensic audit (2026-10-28) |
| `implementation/UTD_FORENSIC_AUDIT_TEST_RESULTS.md` | ✅ | Test-run results across packages (2026-10-28) |
| `implementation/UTD_FINALIZATION_REPORT.md` | ✅ | Correctness-gap resolutions; 378 tests passed (2026-10-28) |
| `implementation/UTD_BEHAVIORAL_PERTURBATION_PROTOCOL.md` | ✅ | Offline provenance-aware perturbation protocol (2026-10-28) |
| `implementation/UTD_BEHAVIORAL_PERTURBATION_RESULTS.md` | ✅ | Perturbation-pipeline results under production ParameterSet |
| `implementation/UTD_LIVE_TELEMETRY_VALIDATION_CHECKLIST.md` | ✅ | Post-forensic live telemetry validation checklist |
| `implementation/IMPLEMENTATION_COMPLETE.md` | 🗄 | Historical debug build (25× mining, T1=0.08) — NOT production |
| `implementation/GAMEPLAY_INTERPRETER_IMPLEMENTATION_REPORT.md` | 🗄 | simulation_lab/ interpreter work — NOT Minecraft runtime |

> The Field Contract (Stage A–E) reports are the current implementation record for the substrate and
> telemetry. They are implemented and unit-tested; several live (in-game) validations remain outstanding.

---

## Audits

| File | Status | Description |
|---|---|---|
| `audits/SUBSTRATE_PORT_AUDIT.md` | ⚠ | Lab↔runtime port audit; **consolidated 2026-11-09** from `CANONICAL_SUBSTRATE_AUDIT.md` + the earlier port audit (Part 2 superseded) |
| `SUBSTRATE_AUDIT.md` | ✅ | Source-truth audit of Memory evolution + determinism (2026-07-15) |
| `runtime_integration_audit/00_EXECUTIVE_INTEGRATION_VERDICT.md` | ✅ | Executive verdict on post-GitHub architectural additions |
| `runtime_integration_audit/SUMMARY.md` | ✅ | Runtime integration audit summary |
| `runtime_integration_audit/01_AUDITED_REPOSITORY_STATE.md` | ✅ | Audited repository state |
| `runtime_integration_audit/02_MODAL_SUBSTRATE_RUNTIME_AUDIT.md` | ✅ | Modal substrate runtime audit |
| `runtime_integration_audit/03_PROVENANCE_INTEGRATION_AUDIT.md` | ✅ | Provenance integration audit |
| `runtime_integration_audit/04_SEMANTIC_TELEMETRY_REPLAY_AUDIT.md` | ✅ | Semantic telemetry / replay audit |
| `runtime_integration_audit/05_SUBSTRATE_EVENT_API_AUDIT.md` | ✅ | Substrate event API audit |
| `runtime_integration_audit/06_HARNESS_AND_MINING_VALIDATION_AUDIT.md` | ✅ | Harness and mining-validation audit |
| `runtime_integration_audit/07_RESEARCH_AUTOMATION_VISUALIZATION_AUDIT.md` | ✅ | Research automation / visualization audit |
| `runtime_integration_audit/08_CROSS_SUBSYSTEM_INTEGRATION_MATRIX.md` | ✅ | Cross-subsystem integration matrix |
| `runtime_integration_audit/09_BACKWARD_COMPATIBILITY_AUDIT.md` | ✅ | Backward-compatibility audit |
| `runtime_integration_audit/10_EVIDENCE_AND_TEST_INDEX.md` | ✅ | Evidence and test index |
| `runtime_integration_audit/11_PRIORITIZED_FINDINGS.md` | ✅ | Prioritized findings and next steps |

---

## Forensic / Git-evolution audit

| File | Status | Description |
|---|---|---|
| `forensic_audit/01_REPOSITORY_AND_PROVENANCE.md` | ✅ | Repository identity, Git state, build system, versions |
| `forensic_audit/10_GIT_HISTORY_AND_ARCHITECTURAL_EVOLUTION.md` | ✅ | Git history / architectural evolution timeline |
| `forensic_audit/PROJECT_EVOLUTION_SINCE_GITHUB.md` | ✅ | What diverged from the GitHub-published baseline (2026-10-22) |

---

## Reports

| File | Status | Description |
|---|---|---|
| `reports/SUBSTRATE_PORT_REPORT.md` | ✅ | Short accurate port completion report |
| `reports/SUBSTRATE_LAB_STATUS.md` | 🗄 | simulation_lab/ status — NOT Minecraft runtime |
| `reports/WORLD_VALIDATION_FINAL_SUMMARY.md` | 🗄 | simulation_lab/ validation — NOT Minecraft runtime |
| `reports/WORLD_EVOLUTION_VERDICT.md` | 🗄 | simulation_lab/ world evolution — NOT Minecraft runtime |
| `reports/READINESS_CHARACTERIZATION_SUMMARY.md` | 🗄 | simulation_lab/ readiness sweep — NOT Minecraft runtime |
| `reports/READINESS_PARAMETER_QUICK_REFERENCE.txt` | 🗄 | simulation_lab/ lab sweep parameters |

---

## Research

| File | Status | Description |
|---|---|---|
| `research/RESEARCH_PLAYER_VALIDATION.md` | ✅ | In-Minecraft automated research player (headless/harness path) |

---

## Gameplay

| File | Status | Description |
|---|---|---|
| `gameplay/PLAYER_EXPERIENCE_SNAPSHOT.md` | 🗄 | simulation_lab/ gameplay archetypes — NOT in-game observations |

---

## Validation

| File | Status | Description |
|---|---|---|
| `validation/LIVE_CRYSTALLIZATION_FORENSIC_AUDIT.md` | ✅ | Live crystallization forensic audit; **FAILED** (negative result: event traced to prior-session world state, not current mining) |
| `validation_integrity_corrections/REPORT.md` | ✅ | Mining-path corrections + repository state changes |

---

## Protocol / design

| File | Status | Description |
|---|---|---|
| `CONTROLLED_EXPERIMENT_DESIGN.md` | ✅ | Controlled-experiment protocol (2026-10-25); instrumentation patch "specified, not yet applied" |
| `DIAGNOSTIC_TOOLS_INVESTIGATION.md` | ✅ | Inventory of telemetry/diagnostic tools (2026-10-25) |
| `AGENT_PROTOCOL.md` | ✅ | Operational rules for the research agent role |

---

## Testing (historical)

All files under `docs/testing/` describe a temporary debug build and are labeled `[HISTORICAL]`.
They are preserved as a record of the debugging process. Do not use them as build instructions.

| File | Status |
|---|---|
| `testing/DEBUG_DOCS_INDEX.md` | 🗄 historical |
| `testing/DEBUG_BUILD_SUMMARY.md` | 🗄 historical |
| `testing/DEBUG_READY.md` | 🗄 historical |
| `testing/QUICK_DEBUG_CHECKLIST.md` | 🗄 historical |
| `testing/DEBUG_TESTING_GUIDE.md` | 🗄 historical |
| `testing/REVERT_DEBUG_CHANGES.md` | 🗄 historical |

---

## Archive (pre-refactor, do not use)

Files under `docs/archive/` describe the old scalar ODE system. They were moved here from
`architecture_audit/` and carry a `[HISTORICAL — PRE-REFACTOR]` banner.
See `docs/archive/README.md` for context on what was replaced and why.

Contents: `EXTRACTED_EQUATIONS.md`, `PHASE_1_EXTRACTED_EQUATIONS.md`, `PHASE_1_SYSTEM_DISCOVERY.md`,
`PHASE_1_SYSTEM_STATE_MAP.md`, `PROJECT_COMPLETE_REFERENCE.md`, `DYNAMICS_AND_STABILITY.md`,
`SPATIAL_FIELD_ANALYSIS.md`, `PIPELINE_TRACE.md`, `DISTRIBUTED_COUPLING_ANALYSIS.md`.

---

## Key source files (for cross-referencing docs)

| Class | Package | Role |
|---|---|---|
| `TensionManager` | `com.utdmod.core` | Global derived metrics, storm flag, corruption tier |
| `TensionServerTick` | `com.utdmod.core` | Main server tick orchestrator |
| `ChunkTensionData` | `com.utdmod.tension` | Per-chunk substrate storage and integration |
| `SubstrateState` | `com.utdmod.tension` | Per-chunk state (A, M, transport, D, B, S) + history auxiliaries |
| `FieldDerivative` | `com.utdmod.tension` | Canonical update equations |
| `SubstrateTransport` | `com.utdmod.tension` | Inter-chunk transport kernel |
| `SubstrateObservationModel` | `com.utdmod.tension` | T(x) and other derived metrics |
| `ParameterSet` | `com.utdmod.tension` | All numerical parameters |
| `TensionThresholds` | `com.utdmod.tension` | Centralised threshold constants |
| `RegionManager` | `com.utdmod.core` | Region building from active chunks |
| `Region` | `com.utdmod.core` | Region state and statistics |
| `RegionState` | `com.utdmod.core` | DORMANT / GROWING / STRAINED / FRACTURED / ANCIENT |
| `StormManager` | `com.utdmod.storm` | Region-based storm logic |
| `RegionEcologyManager` | `com.utdmod.ecology` | Block mutation from region state |
| `FieldActuatorRegistry` | `com.utdmod.actuator` | Actuator dispatch from substrate state |
| `ResourceRegenerationActuator` | `com.utdmod.actuator` | Ore crystallisation / regeneration |
| `TensionSyncPacket` | `com.utdmod.network` | Server → client sync |
| `TensionSyncState` | `com.utdmod.client` | Client mirror (never runs simulation) |
| `TensionEvents` | `com.utdmod.event` | Fabric event hooks → impulse injection |
| `UTDConfig` | `com.utdmod.config` | Runtime config overrides |
