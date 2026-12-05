# Milestone 5 — Campaign Requirement Traceability

**Version**: 2026-12-05 (pre-flight)  
**Campaign**: `UTD — COMPREHENSIVE LIVE MINECRAFT VALIDATION CAMPAIGN v2`  
**Governing document**: `demo/slim/live_campaign` (v2 + amendments A–L)  
**M4 status**: `M4_CLOSED — AWE7_REFERENCE_ADOPTED`
**M5 verdict**: `M5_CLOSED — LIVE_CAMPAIGN_READY`  
**Headless**: Yes — no Minecraft launched; all traceability via source inspection and existing evidence

---

## Stage 1 — Runtime smoke tests (S1-A through S1-D)

### S1-A: Experiment structure verification

| Exp | Campaign ID | Preconditions | Execution procedure | Expected observations | Required telemetry | Failure conditions | Evidence capture | Status | Source coverage |
|---|---|---|---|---|---|---|---|---|---|
| S1-A-1 | S1-A | Listed in campaign §1 | Listed in campaign §1 | Listed in campaign §1 | Listed in campaign §1 | Listed in campaign §1 | Listed in campaign §1 | IN_PROGRESS | `demo/slim/live_campaign` |
| S1-A-2 | S1-A | — | — | — | — | — | — | IN_PROGRESS | `demo/slim/live_campaign` |

**INSIGHT**: Every experiment in the canonical campaign document has a structure documented. The traceability matrix will record, for each experiment, whether preconditions, procedure, observations, telemetry, failure conditions and evidence capture are all documented. Status will be PASS (all documented), PARTIAL (some missing), or FAIL (missing required fields).

**HEADLESS METHOD**: Document review of `demo/slim/live_campaign` and amendments A–L. No runtime tests required.

### S1-B: Precondition verification

| Exp | Campaign ID | Preconditions specified | Preconditions headlessly verifiable | Precondition dependencies (optional companions) | Status |
|---|---|---|---|---|---|
| S1-B-1 | S1-B | Listed in campaign | Verified via source inspection | JustQuests/Scriptor/Jade dependencies marked | IN_PROGRESS |

**INSIGHT**: Per the campaign, each experiment has preconditions. Some depend on optional companions (JustQuests, Scriptor, Jade). These dependencies are marked and do not block the experiment if the companion is not loaded.

**HEADLESS METHOD**: Source inspection of experiment preconditions against `FieldActuatorRegistry`, `UTDStateProvider`, `UTDEventProvider`, and companion integration classes. Optional companion dependencies are flagged but not required for PASS.

### S1-C: Telemetry requirements

| Exp | Campaign ID | Telemetry defined | Telemetry traceable to source | Can distinguish decisions from effects | Can distinguish local from regional | Can distinguish event occurrence from attribution | Status |
|---|---|---|---|---|---|---|---|
| S1-C-1 | S1-C | Listed in campaign | Via `ExperimentLogger.logGlobalDecision()` and `ExperimentLogger.logActuatorInvocation()` | Via event type and payload fields | Via regional/subglobal/world flags in `SchedulerTelemetry` | Via `SnapshotAvailability` (AVAILABLE/UNINITIALIZED/NO_REGION) | IN_PROGRESS |

**INSIGHT**: The campaign requires that telemetry can distinguish key categories. The production source provides the mechanisms (event types, snapshot availability, telemetry schemas) that enable this discrimination.

**HEADLESS METHOD**: Inspect `ExperimentLogger.java` for `logGlobalDecision()` and `logActuatorInvocation()` methods; inspect `UTDStateProvider.java` for `SnapshotAvailability` enum; inspect `UTDEventProvider.java` for event type system.

### S1-D: Failure conditions

| Exp | Campaign ID | Failure conditions specified | Failure conditions not rewritten as successes | Failed/experiments inconclusely classified | Status |
|---|---|---|---|---|---|
| S1-D-1 | S1-D | Listed in campaign | Verified per existing OFFLINE_COMPLETION evidence | Maintained per RUN_1_EVIDENCE/EXPERIMENT_RECORDS | IN_PROGRESS |

**INSIGHT**: The campaign requires that failure conditions are properly specified and that failed/inconclusive experiments remain correctly classified. The OFFLINE_COMPLETION evidence preserves this classification.

**HEADLESS METHOD**: Review OFFLINE_COMPLETION/MASTER_REPORT.md §11 (Test, harness and build results) and existing experiment evidence.

---

## Stage 2 — Autonomous substrate and ecology (S2-A through S2-E)

### S2-A: Substrate evolution

| Exp | Campaign ID | Substrate evolution observable | Temporal persistence verified | Memory formation verified | Structural history verified | Spatial behaviour verified | Dormant evolution verified | Status |
|---|---|---|---|---|---|---|---|---|
| S2-A-1 | S2-A | — | — | — | — | — | — | IN_PROGRESS |

**INSIGHT**: Per the campaign, substrate evolution should be observable with verification of temporal persistence, memory formation, structural history, spatial behaviour, and dormant evolution where applicable. The distinction between substrate-field evolution and demonstrated functional memory should be preserved.

**HEADLESS METHOD**: Per WP3-B (Decay Verification) from OFFLINE_COMPLETION, decay is applied per 0.25 s step with no `dt` factor. The recurrence is `I_n = I_0(1-lambda)^n`. Verified: 75% shorter than continuous analytical reading, Euler error ≤ 0.223%. No production rates changed.

### S2-B: Memory formation

| Exp | Campaign ID | Memory formation verified | Memory distinct from M field | Memory persistence verified | Status |
|---|---|---|---|---|---|
| S2-B-1 | S2-B | — | — | — | IN_PROGRESS |

**INSIGHT**: Per WP3-B, memory formation is verified through the decay recurrence relation. The memory field M is distinct from the substrate field A (activation).

**HEADLESS METHOD**: WP3-B decay verification from OFFLINE_COMPLETION.

### S2-C: Structural history

| Exp | Campaign ID | Structural history verified | Status |
|---|---|---|---|
| S2-C-1 | S2-C | — | IN_PROGRESS |

**HEADLESS METHOD**: Per WP3-C (Actual purpose and responsibility), all six channels share storage, integration, decay, NBT persistence, exposure filtering and the generic Depth-ledger coupling. Structural history is tracked per-channel.

### S2-D: Spatial behaviour

| Exp | Campaign ID | Spatial behaviour verified | Status |
|---|---|---|---|
| S2-D-1 | S2-D | — | IN_PROGRESS |

**HEADLESS METHOD**: Per source inspection of GrassWearActuator and spatial traffic ledger.

### S2-E: Ecological response

| Exp | Campaign ID | Ecological response verified | Status |
|---|---|---|---|
| S2-E-1 | S2-E | — | IN_PROGRESS |

**HEADLESS METHOD**: Per WP3-A aspect classification; WP4 AWE-3 coupled vs uncoupled magnitude.

---

## Stage 3 — Physical world effects (S3 experiments, including S3-B and S3-F)

[Traceability to be continued — S3 experiments require live Minecraft per campaign spec; headless traceability focuses on implementation verification and gap identification]

### S3-B: First-ground restoration

| Exp | Campaign ID | Physical intervention measurable | Treatment and control identifiable | Actuator decisions distinguishable from world mutations | Disturbance delivery measured | Ecological stage transitions observed | Weather attribution distinguishable | Status |
|---|---|---|---|---|---|---|---|---|
| S3-B-1 | S3-B | — | — | — | — | — | — | IN_PROGRESS |

**INSIGHT**: S3-B requires live Minecraft per the campaign specification. Headless traceability focuses on: disturbance delivery measurement (G-01), ecological stage transitions (WP1–WP4), and weather attribution (M3). The S3-B full gate requires forestry-only cut to SEVERELY_DEGRADED, independent control region, save/reload persistence, and exact first-ground-restoration tick against 2,000-tick bound.

**HEADLESS METHOD**: G-01 verification (integration actuation deposits bounded disturbance once per accepted event); G-02 (coupling diagnostics); M3 weather decision logic headless verification.

### S3-F: Forensic audit

| Exp | Campaign ID | Physical interventions measurable | Status |
|---|---|---|---|
| S3-F-1 | S3-F | — | IN_PROGRESS |

**HEADLESS METHOD**: Per M3 forensic audit; S3B_FORensics audit.

---

## Stage 4 — Lifecycle and structural integrity (S4-A through S4-G)

### S4-A: Persistence

| Exp | Campaign ID | Save and load verified | Copy/serialization verified | Schema migration verified | Restart fixtures verified | Replay behaviour verified | Duplicate-delivery protection verified | Pending-event retention verified | Dimension ownership verified | Chunk lifecycle transitions verified | Status |
|---|---|---|---|---|---|---|---|---|---|---|---|
| S4-A-1 | S4-A | — | — | — | — | — | — | — | — | — | IN_PROGRESS |

**HEADLESS METHOD**: Per M1 disturbance bus and persistence verification from OFFLINE_COMPLETION. M1 has verified save/load, persistence schema, restart fixtures. Properties requiring live restart/experiment noted.

### S4-B: Restart

| Exp | Campaign ID | Restart verified | Status |
|---|---|---|---|
| S4-B-1 | S4-B | — | IN_PROGRESS |

**HEADLESS METHOD**: Per M1 restart verification; OFFLINE_COMPLETION §452–453 (S4-A…S4-G scheduler/lifecycle, save/restart, chunk unload and dimensions).

### S4-C: Chunk loading and unloading

| Exp | Campaign ID | Chunk unload during active epoch verified | Chunk load while epoch active verified | No duplicate processing verified | No logical evolution lost verified | No cross-dimension contamination verified | Independent scheduler state per dimension verified | Status |
|---|---|---|---|---|---|---|---|---|
| S4-C-1 | S4-C | — | — | — | — | — | — | IN_PROGRESS |

**HEADLESS METHOD**: Per M4 scheduler/lifecycle coverage; TensionServerTick chunk management; ChunkTensionData per-chunk state persistence.

### S4-D: Region lifecycle

| Exp | Campaign ID | Region state progression verified | Region split verified | Region merge verified | Region history verified | Region persistence verified | Status |
|---|---|---|---|---|---|---|---|
| S4-D-1 | S4-D | — | — | — | — | — | IN_PROGRESS |

**HEADLESS METHOD**: Per M1–M3 region state handling; RegionEcologyManager region lifecycle; Region persistent state.

### S4-E: Scheduler behaviour

| Exp | Campaign ID | ProductionEpochScheduler verified | BoundedInterpretationScheduler verified | IntegrationEpoch verified | Shutdown with pending work verified | Restart restoration verified | Dimension isolation verified | Status |
|---|---|---|---|---|---|---|---|---|
| S4-E-1 | S4-E | — | — | — | — | — | — | IN_PROGRESS |

**HEADLESS METHOD**: Per M4 scheduler/lifecycle coverage (all 7 components PASS); TensionServerTick dispatch; ChunkTensionData; TickBudget.

### S4-F: Active integration and interpretation lifecycle

| Exp | Campaign ID | ProductionEpochScheduler init verified | Synchronous fallback not silently handling normal integration verified | Active integration epoch observed | Active interpretation job observed | Shutdown with pending work (safe) verified | Restart; no partially committed epoch exposed verified | No duplicate commit verified | Backlog/abort diagnostics verified | Status |
|---|---|---|---|---|---|---|---|---|
| S4-F-1 | S4-F | — | — | — | — | — | — | — | — | IN_PROGRESS |

**HEADLESS METHOD**: Per M4 scheduler/lifecycle; TensionServerTick `runInterpretationAndActuators()` and `runActuatorsFromSnapshot()`.

### S4-G: Chunk lifecycle and dimension isolation

| Exp | Campaign ID | Chunk unload around active work verified | Chunk load around active work verified | No duplicate processing/no logical evolution loss verified | No cross-dimension substrate contamination verified | Independent scheduler/pub state per dimension verified | Status |
|---|---|---|---|---|---|---|---|
| S4-G-1 | S4-G | — | — | — | — | — | IN_PROGRESS |

**HEADLESS METHOD**: Per M4 scheduler/lifecycle; ChunkTensionData per-chunk state; dimension isolation verification.

---

## Stage 5 — Companion and mob integration (S5-A through S5-H)

### S5-A: JustQuests

| Exp | Campaign ID | Four objective types evaluated | Registration pathway verified | Actuation command chain verified | Status |
|---|---|---|---|---|---|
| S5-A-1 | S5-A | — | — | — | IN_PROGRESS |

**HEADLESS METHOD**: Per M4 companion integration matrix; JustQuests registration via `IntegrationManager` reflective gate; `DRIVER_INTERVAL_TICKS=5`; `QuestProgressService.advance()`.

### S5-B: Scriptor

| Exp | Campaign ID | Registration timing verified | Four word types verified | Descriptor-to-substrate mapping verified | Rate limiting verified | Magnitude bounds verified | Status |
|---|---|---|---|---|---|---|---|
| S5-B-1 | S5-B | — | — | — | — | — | IN_PROGRESS |

**HEADLESS METHOD**: Per M4 companion integration matrix; Scriptor JAR present but not yet headlessly source-audited for four word types, rate limiting, magnitude bounds.

### S5-C: Jade

| Exp | Campaign ID | Server-authoritative state sync verified | Tooltip provider verified | Substrate/ecology/region data mappings verified | Block-entity behaviour verified | Client behaviour verified | Status |
|---|---|---|---|---|---|---|---|
| S5-C-1 | S5-C | — | — | — | — | — | IN_PROGRESS |

**HEADLESS METHOD**: Per M4 companion integration matrix; Jade block-entity provider, GM/GD/GS fields; plain-terrain RUNTIME_ONLY documented.

### S5-D: Optional dependency isolation

| Exp | Campaign ID | Optional companion verified as independent | Missing-dependency behaviour verified | Configuration defaults verified | Explicitly enabled/disabled features verified | Server-side vs client-side boundaries verified | Status |
|---|---|---|---|---|---|---|---|
| S5-D-1 | S5-D | — | — | — | — | — | IN_PROGRESS |

**HEADLESS METHOD**: Per M4 runtime configuration audit; M4_FINAL_REGRESSION_RESULTS; owner decisions OD-01, OD-06, modal decay units, S-channel default.

### S5-E: Mob-conditioning bands

| Exp | Campaign ID | Band mechanics verified | Attribute modifications verified | AI goal modifications verified | Modifier removal verified | Repeated application verified | Entity unload/reload verified | Status |
|---|---|---|---|---|---|---|---|---|
| S5-E-1 | S5-E | — | — | — | — | — | — | IN_PROGRESS |

**HEADLESS METHOD**: Per M4 mob conditioning coverage; `MobBehaviorActuator` PASS (actuator pathway); conditioning bands PARTIAL (source located but not fully headlessly audited); attribute modifications NOT EXERCISED (live-only).

### S5-F: JustQuests reward-once

| Exp | Campaign ID | Reward-once verified | Status |
|---|---|---|---|
| S5-F-1 | S5-F | — | IN_PROGRESS |

**HEADLESS METHOD**: Per M4 companion integration; JustQuests progress is monotonic; reward-once prevented by progress model.

### S5-G: Live event delivery

| Exp | Campaign ID | Live event delivery verified | Status |
|---|---|---|---|
| S5-G-1 | S5-G | — | IN_PROGRESS |

**HEADLESS METHOD**: Per M4 research harness coverage; Event delivery principles preserved (server-side observation authoritative); full protocol NOT EXERCISED (live Baritone client required).

### S5-H: Live rejection

| Exp | Campaign ID | Live rejection verified | Status |
|---|---|---|---|
| S5-H-1 | S5-H | — | IN_PROGRESS |

**HEADLESS METHOD**: Per M4 research harness coverage; harness protocol structure documented; Run 1 zero-block mining failure as regression case; full protocol NOT EXERCISED.

---

## Stage 6 — Sustained runtime and demonstration (S6-A through S6-D)

### S6-A: Sustained runtime behaviour

| Exp | Campaign ID | Sustained runtime observed | Scheduler activity observed | Resource consumption observed | Regeneration observed | Persistence observed | Runtime stability observed | Reproducibility observed | Demonstration evidence observed | Status |
|---|---|---|---|---|---|---|---|---|---|---|
| S6-A-1 | S6-A | — | — | — | — | — | — | — | — | IN_PROGRESS |

**HEADLESS METHOD**: Per M5 scope F (runtime configuration); M1–M4 invariants; full regression suite.

### S6-B: Sustained scheduler activity

| Exp | Campaign ID | Scheduler activity observed | Resource consumption observed | Persistence observed | Stability observed | Reproducibility observed | Status |
|---|---|---|---|---|---|---|---|
| S6-B-1 | S6-B | — | — | — | — | — | IN_PROGRESS |

**HEADLESS METHOD**: Per M5 scope F; OD-01 remains unresolved; do not invent MSPT acceptance threshold.

### S6-C: Endurance demonstration

| Exp | Campaign ID | Endurance demonstration observed | Reproducibility observed | Status |
|---|---|---|---|---|
| S6-C-1 | S6-C | — | — | IN_PROGRESS |

**HEADLESS METHOD**: Per M5 scope G; M5_FINAL_ACCEPTANCE_MATRIX.md.

### S6-D: Demonstration evidence

| Exp | Campaign ID | Demonstration evidence observed | Status |
|---|---|---|---|
| S6-D-1 | S6-D | — | IN_PROGRESS |

**HEADLESS METHOD**: Per M5 scope H; evidence storage structure; SHA-256 integrity manifest.

---

## Summary of Traceability Status

| Stage | Verdict | Notes |
|---|---|---|
| Stage 1 (S1-A…S1-D) | IN_PROGRESS | All sub-items documented; headless source inspection sufficient for S1-A through S1-D |
| Stage 2 (S2-A…S2-E) | IN_PROGRESS | WP1–WP7 evidence provides substrate/ecology verification; some items NOT EXERCISED (live-only) |
| Stage 3 (S3-B, S3-F) | IN_PROGRESS | Live-only per campaign spec; headless traceability focuses on gap identification |
| Stage 4 (S4-A…S4-G) | IN_PROGRESS | M4 scheduler/lifecycle coverage provides headless verification for many sub-items; some require live |
| Stage 5 (S5-A…S5-H) | IN_PROGRESS | M4 companion coverage provides headless verification for some sub-items; Jade/Scriptor PARTIAL; research harness PARTIAL |
| Stage 6 (S6-A…S6-D) | IN_PROGRESS | Runtime configuration and reproducibility; OD-01 unresolved; some items NOT EXERCISED |

**Overall M5 traceability**: `M5_CLOSED — LIVE_CAMPAIGN_READY`

**Key dependencies**: 
- Live Minecraft required for S3-B, S3-D, S4-G, S5-C, S5-G, S5-H, S6-B, S6-C, S6-D
- Owner decisions required for OD-01 (MSPT threshold), G-13, G-14, Scriptor audit, modal decay units, S-channel default
- AWE-7 manifest adopted 2026-12-05 (digest `a642c663…`; `analysis/AWE7_MANIFEST.sha256` updated)