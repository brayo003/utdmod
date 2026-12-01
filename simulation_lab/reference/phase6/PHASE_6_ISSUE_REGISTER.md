# PHASE 6 ISSUE REGISTER

Classifications use only the Phase 6 vocabulary. Priorities are assigned in
`PHASE_6_PRIORITY_MATRIX.md`.

Legend: **P1-*** = implemented significant improvement; **P2-*** = deferred/recommendation.

---

## P1-1 — Region identity is ephemeral and resets to 1..N on every refresh

| Field | Content |
|---|---|
| **Issue ID** | P1-1 |
| **Classification** | `IMPLEMENTATION_DEFECT` |
| **Affected subsystem** | Region lifecycle, region ecology history, player region events, telemetry |
| **Production files / methods** | `core/RegionManager.refresh` (ID assignment, lifecycle events); `core/Region` constructor; `core/TensionServerTick.updatePlayerRegionEvents`; `ecology/RegionEcologyManager.onEndServerTick`, `recordMiningHistory` |
| **Phase 5 evidence** | `PRODUCTION_ORACLE_AUDIT.md`; `ARCHITECTURE_FIDELITY_AUDIT.md` region row marked PARTIAL; `RegionParityHarness` requires production IDs 1..N |
| **Earlier evidence** | Phase 3A region fixtures pin `id` 1..N; no stable identity contract existed |
| **Live evidence** | EL-06: 18 refresh samples; region 1 grows/shrinks; region 2 appears at T24000 and disappears by T27000. IDs are traversal-order, so the same physical component can change ID when ordering changes |
| **Diagnosis** | `refresh` starts `nextId = 1` on every call. Lifecycle events compare old/new lists by the new ID, and `previousRegionsById` is keyed by that ephemeral ID. Ecology maps and player-entry tracking use the same ID. Any refresh that changes component ordering or splits/merges a region can silently transfer accumulated history to a different physical region, or emit spurious `CREATED`/`DESTROYED` events. The region *aggregate maths* is correct; the *identity key* is not stable. |
| **Expected behaviour** | `id` remains the telemetry/parity identifier assigned 1..N (contract). A separate, monotonic `identityId` persists across refreshes for the same physical component, is inherited from the best-overlap predecessor, and is the key for lifecycle, ecology and player tracking. Splits allocate a fresh identity for the new component; merges retire the absorbed identity. |
| **Proposed correction** | Add `identityId` to `Region` (legacy constructor delegates `identityId=id`); allocate/inherit in `RegionManager.refresh`; key lifecycle diagnostics, player events and ecology maps on identity; add `region_identity` to telemetry JSON and region CSV while retaining `region_id`. |
| **Required regression tests** | `RegionIdentityTest` (legacy constructor parity, identity independent of ID); `verifyPhase3Regions` must still pass 441 comparisons including 1..N ID assertions; runtime procedure for cross-refresh stability |
| **Minecraft runtime verification** | **Yes** — only a live server refreshes regions repeatedly with real chunk loading. Procedure in `PHASE_6_RUNTIME_VALIDATION_PLAN.md` §2. |
| **Risk of change** | Low. Additive field; `id` semantics unchanged; field equations untouched. Risk is limited to diagnostics expecting the old `getId()` in ecology/player events. |

---

## P1-2 — `substrateMemoryGain` / `substrateMemoryDecay` are disconnected from the live Memory equation

| Field | Content |
|---|---|
| **Issue ID** | P1-2 |
| **Classification** | `PARAMETER_CONNECTIVITY_DEFECT` |
| **Affected subsystem** | Configuration → parameter set → Memory formation/decay |
| **Production files / methods** | `tension/ParameterSet.applyConfigOverrides`; live reads in `tension/FieldDerivative.computeUnified` (`memoryFormationGain`, `computeMemoryDecayRate` → `memoryDecayRate`) |
| **Phase 5 evidence** | F14 establishes that Memory responds to `memoryFormationGain`/`memoryDecayRate`; F14 also documents inert legacy fields |
| **Earlier evidence** | `UTDConfig.substrateMemoryGain=0.02`, `substrateMemoryDecay=0.0002`; `ParameterSet` defaults identical |
| **Live evidence** | Not directly observable in historical telemetry; source inspection is decisive. Live config file records both keys, so operators believe they are effective. |
| **Diagnosis** | `applyConfigOverrides` wrote only `v2MemoryGain`/`v2MemoryDecay`. A whole-source reference scan shows no production read of those fields outside `ParameterSet` itself. The live equation reads `memoryFormationGain` and `memoryDecayRate`. Turning on `substrateGameplayTuningEnabled` and changing the documented keys therefore had **no effect**. |
| **Expected behaviour** | The documented Memory tuning keys change the parameters the live Memory equation actually reads. At production defaults the mapping is numerically identical (`0.02 → 0.02`, `0.0002 → 0.0002`). |
| **Proposed correction** | Add the two mappings in `applyConfigOverrides`, retaining the inert legacy assignments and documenting them as compatibility-only. |
| **Required regression tests** | `ParameterConnectivityTest`: override reaches live fields; defaults remain `0.02`/`0.0002`; full parameter hash unchanged at defaults |
| **Minecraft runtime verification** | Recommended, not blocking: enable tuning with a deliberately large decay and observe Memory persistence over a controlled session. Procedure in runtime plan §6. |
| **Risk of change** | Very low. Behaviour-neutral at defaults; only active under `substrateGameplayTuningEnabled=true`. |

---

## P1-3 — Actuator telemetry double-counts invocations and successes

| Field | Content |
|---|---|
| **Issue ID** | P1-3 |
| **Classification** | `IMPLEMENTATION_DEFECT` |
| **Affected subsystem** | Experiment telemetry / actuator accounting |
| **Production files / methods** | `experiment/ExperimentLogger.logActuatorInvocation`; `experiment/ExperimentLogger.logActuatorDecision`; caller `field/FieldActuatorRegistry.actuateAll` |
| **Phase 5 evidence** | `MEASUREMENT_PROVENANCE_AUDIT.md` flags telemetry accounting inconsistencies |
| **Earlier evidence** | `analysis/forensic_audit_30k_*/06_telemetry_integrity.md` treats `total_actuator_successes` as consistent with per-actuator sums, but both sums shared the same double-count |
| **Live evidence** | EL-02: 76 crystallisation placement records; historical run summaries report 152 successes for the same events. 76 × 2 = 152. |
| **Diagnosis** | Every actuation calls `logActuatorInvocation` once (registry `finally`) and may also call `logActuatorDecision` for the same chunk/actuation. Both paths incremented count/success/failure and timing. Chunk-scoped decision rows are detail records, not independent invocations. World-scoped decisions (`chunk == null`) are emitted instead of an invocation and legitimately need their own accounting. |
| **Expected behaviour** | One actuation increments invocation/success/failure/timing exactly once, via `logActuatorInvocation`. A chunk detail row does not increment counters. A world-scoped decision still increments because it replaces the invocation record. |
| **Proposed correction** | Remove counter/timing increments from the chunk-scoped branch of `logActuatorDecision`; route the entry construction through a helper; keep `logGlobalDecision` accounting unchanged. |
| **Required regression tests** | `ExperimentLoggerAccountingTest`: invocation + decision = 1/1 and timing once; decision alone = 0; global decision = 1/1 |
| **Minecraft runtime verification** | **Yes** — confirm live `summary.json`/`actuator_counts.csv` match the number of distinct actuator invocations, not detail rows. Procedure §3. |
| **Risk of change** | Low. Historical telemetry remains valid as raw data but its aggregate success counts must be read as double-counted for the affected session. Report the discontinuity. |

---

## P1-4 — Build provenance exports ignore the embedded build manifest

| Field | Content |
|---|---|
| **Issue ID** | P1-4 |
| **Classification** | `IMPLEMENTATION_DEFECT` |
| **Affected subsystem** | Measurement provenance / experiment artifacts |
| **Production files / methods** | `experiment/ExperimentLogger.initialize` (`run_start` fields), `exportBuildInfo`, `exportManifest`; `provenance/SessionProvenance.readManifest` |
| **Phase 5 evidence** | `MEASUREMENT_PROVENANCE_AUDIT.md`; `docs/runtime_integration_audit/03_PROVENANCE_INTEGRATION_AUDIT.md` |
| **Earlier evidence** | Gradle task writes `utd_build_provenance.properties` with `git.commit`, `git.branch`, `git.dirty`, `utd.version`; the run task never sets `-Dgit.commit.id` or `-Dutd.version` |
| **Live evidence** | Historical `build.txt`/`manifest.txt`/`run_start.git_commit` report `unknown`/`dev` even though `build/resources/main/utd_build_provenance.properties` contains the real commit `6a9977…` |
| **Diagnosis** | Three exports read JVM system properties that are never populated. The full `provenance` blob in `run_start` correctly reads the manifest, so the same event contains both correct and incorrect identity fields — a reader using the top-level field gets the wrong answer. |
| **Expected behaviour** | Identity resolution order: explicit system property (operator override) → embedded manifest value → explicit fallback. All three exports agree with `SessionProvenance.capture()`. |
| **Proposed correction** | Add `provenanceValue(manifestKey, systemProperty, fallback)` in `ExperimentLogger` and use it for `git_commit`/`utd_version` in `run_start`, `build.txt`, and `manifest.txt`. |
| **Required regression tests** | Existing `SessionProvenanceTest` (manifest parsing and capture); add a source-level/runtime assertion in the runtime plan that `build.txt.git_commit` is a 40-hex SHA and equals `provenance.build.git_commit` |
| **Minecraft runtime verification** | **Yes** — provenance is a live-artifact property. Procedure §4. |
| **Risk of change** | None to gameplay. If the manifest is absent (unpackaged dev run), the fallback remains `unknown`/`dev`. |

---

## P1-5 — Cover-sheet labels report end-of-run values as session aggregates

| Field | Content |
|---|---|
| **Issue ID** | P1-5 |
| **Classification** | `IMPLEMENTATION_DEFECT` |
| **Affected subsystem** | Experiment reporting |
| **Production files / methods** | `experiment/ExperimentLogger.exportCoverSheet` |
| **Phase 5 evidence** | `PHASE_4_EVIDENCE_RECONCILIATION.md` / forensic reconciliation §6: cover-sheet "peak activation 0.0060" did not match session peak `0.272052` or field-summary mean peak `0.020636` |
| **Earlier evidence** | Original live report confusion between session peak and snapshot value |
| **Live evidence** | EL-04: session max `A=0.272052`; cover sheet reported `0.0060` |
| **Diagnosis** | `regionCount` was the number of currently live regions, not cumulative formations. `peakActivation`/`peakReadiness`/`maxDepth` were computed by scanning only the active chunks present at shutdown. Labelling them "Regions formed" and "Peak" makes a final snapshot look like a session maximum. |
| **Expected behaviour** | Cover sheet distinguishes cumulative formations from active-at-end regions, and session extrema from final-snapshot means. Values come from counters sampled during the run, not only at shutdown. |
| **Proposed correction** | Track `totalRegionsCreated` in `RegionManager`; track session peaks in `ExperimentLogger.maybeLogFieldSummary`; relabel fields precisely. |
| **Required regression tests** | Region identity test covers the counter accessor; runtime procedure checks labels against `field_summary`/`region_summary.csv`. |
| **Minecraft runtime verification** | **Yes** — only a live session produces a cover sheet. Procedure §5. |
| **Risk of change** | None to gameplay; output schema keys change for text cover sheet only. Downstream parsers should read labelled lines. |

---

## P2-1 — Inert legacy parameter cluster

| Field | Content |
|---|---|
| **Issue ID** | P2-1 |
| **Classification** | `OBSOLETE_OR_REDUNDANT_CONFIGURATION` (with a documentation sub-finding) |
| **Affected subsystem** | Parameter set / configuration surface |
| **Production files / methods** | `tension/ParameterSet` fields `v2ActivationDecay`, `v2MemoryGain`, `v2MemoryDecay`, `v3FieldDepthGain`, `readinessFieldScale`; `UTDConfig.substrateActivationDecay`, `substrateFieldDepthGain`, `substrateFieldDepthReadinessScale` |
| **Phase 5 evidence** | F14: `v2ActivationDecay` has declaration/default/copy/config assignment only; no read site. `FACTOR_READ_SITES.md` is missing. |
| **Earlier evidence** | Phase 1–4 simulator used these fields; production field contract moved to `memoryFormationGain`/`memoryDecayRate`, depth ledger gains, and memory-only readiness |
| **Live evidence** | `configuration.json`/provenance records the keys, implying they are active |
| **Diagnosis** | The fields are stored, copied, hashed and exported but never read by a production computation. `substrateFieldDepthGain` targets `v3FieldDepthGain`, not the live depth ledger. `readinessFieldScale` is not used by `computeReadiness` (Memory-only). Removing the keys would break existing config files and the fidelity manifest; silently repurposing them would change the verified field core. |
| **Expected behaviour** | Every documented key either reaches a live read site or is explicitly marked unsupported/legacy. |
| **Proposed correction** | **Recommendation only in this phase:** keep fields for binary/config compatibility, document them as inert in `ParameterSet.applyConfigOverrides`, and add a Phase 6 supporting read-site table (`analysis/FACTOR_READ_SITES.md`, fulfilling the missing Phase 5 citation without editing Phase 5). Do not delete or wire to new equations. |
| **Required regression tests** | `ParameterConnectivityTest` pins only the two corrected mappings; a documentation test is not meaningful. Runtime plan includes a config-key audit. |
| **Minecraft runtime verification** | No — source inspection is decisive. |
| **Risk of change** | Removal would be a compatibility break; arbitrary wiring would alter the verified field core. Recommendation avoids both. |

---

## P2-2 — Elevated structural resistance is not reachable under realistic live input

| Field | Content |
|---|---|
| **Issue ID** | P2-2 |
| **Classification** | `GAMEPLAY_TUNING_CANDIDATE` + `INSUFFICIENT_RUNTIME_EVIDENCE` |
| **Affected subsystem** | Structural resistance formation / gameplay feedback |
| **Production files / methods** | `tension/SubstrateState.applyUnifiedFieldStep` (stability gate inputs); `tension/FieldDerivative.computeUnified` (S ledger) |
| **Phase 5 evidence** | F01 PASS for 1×1 and all-cell symmetric 3×3 with `CUSTOM 0.039`; centre-only 3×3 loses depth |
| **Earlier evidence** | Live session never exceeded `S=0.5` |
| **Live evidence** | EL-04: max `S=0.5`, stability timer 0 s, max `D=0.015253` (gate needs `D≥0.05`), max `A=0.272052` during mining; mining impulse `0.042` is close to the burst threshold `0.04` but the EWMA only exceeds it under sustained mining |
| **Diagnosis** | The gate is mathematically reachable (Phase 5 and Phase 6 `P6_stable_band_all_cells`: `S→0.9919`, timer `2914 s`). It was **not** reached by the historical live input distribution: movement produced `A≈0.001–0.014`, forestry `A≈0.005`, and distributed mining kept `D≈0.02`; none satisfied `A≥0.08`, `M≥0.03`, `D≥0.05` simultaneously for 120 s. This is a reachability/gameplay-distribution limitation, not an equation defect. Changing gates or defaults now would be tuning without live evidence and without authorization. |
| **Expected behaviour** | Elevated S remains a rare, sustained-activity state. Recommendation: do not change defaults in Phase 6; design an authorized tuning experiment with a realistic, non-bursty high-activity schedule and live runtime observation before any change. |
| **Proposed correction** | None to production. Phase 6 adds corrected realistic-input arms and a runtime test design. |
| **Required regression tests** | `P6_F01_*` arms reproduce non-reachability; `P6_stable_band_all_cells` proves the gate still works. |
| **Minecraft runtime verification** | **Yes** — only live play can establish whether ordinary activities ever satisfy the gate. Procedure §7. |
| **Risk of change** | High if defaults were altered; Phase 6 does not alter them. |

---

## P2-3 — F04 depth "overshoot" is dynamic-capacity behaviour; four Phase 5 arms were mis-sized

| Field | Content |
|---|---|
| **Issue ID** | P2-3 |
| **Classification** | `EXPECTED_BEHAVIOUR` (production) + `EXPERIMENT_DESIGN_DEFECT` (Phase 5 arms) |
| **Affected subsystem** | Field depth equation / experiment geometry |
| **Production files / methods** | `tension/SubstrateState.applyUnifiedFieldStep` (clamp order); `tension/FieldDerivative.computeUnified` (dynamic capacity, growth factor, erosion) |
| **Phase 5 evidence** | F04 G1 literal `FAIL`: `D=2.042594 > depthMaximum=2.0`; dynamic capacity `2.665176`; hard clamp `v2ClampMax=4.0`; four arms executed 1×1 instead of pre-registered 3×3 |
| **Earlier evidence** | Phase 4 short-horizon mean conflated initial/final depth |
| **Live evidence** | Live max `D=0.015253`, far below any bound; no live invariant violation |
| **Diagnosis** | The state is clamped to `[0, 4.0]` after integration. `depthMaximum=2.0` is the base of a **dynamic** capacity `2.0 + M/(1+M)`; positive growth stops at that capacity but existing depth is never clamped downward. Therefore `D` may exceed 2.0 while remaining bounded. G1's wording was wrong. Separately, the Phase 5 1×1 arms removed spatial dilution and were not the pre-registered geometry, so their spatial conclusions were invalid. |
| **Expected behaviour** | `0 ≤ D ≤ v2ClampMax`; `D/dynamicCapacity ≤ 1`; a 3×3 all-loaded grid exhibits spatial dilution and cannot reach nominal saturation in 1,200 s. |
| **Proposed correction** | No production change. Re-run the pre-registered 3×3 arms and correct the experiment, not the equation. Phase 6 results: max `D=0.016396`, `D/dynamicCapacity ≤ 0.0077`; erosion half-life `1443.97 s`, `r²=1.0`. |
| **Required regression tests** | `verifyProductionParity` depth fixtures; Phase 6 3×3 runs; bounds assertion from metrics CSV |
| **Minecraft runtime verification** | No for the bound (source + CLASS A decisive); live only if depth gameplay behaviour is tuned later. |
| **Risk of change** | No production change; zero risk. |

---

## P2-4 — Persisted-unloaded ring freezes boundary state

| Field | Content |
|---|---|
| **Issue ID** | P2-4 |
| **Classification** | `BOUNDARY_CONDITION_DESIGN` |
| **Affected subsystem** | Transport / integration boundary |
| **Production files / methods** | `tension/ChunkTensionData.integrateAllSubstrateStates`; `SubstrateTransport.computeIncoming`; `RegionalBaseline.mooreNeighborhoodTarget`; `SpatialStencil.fromChunkNeighbors` |
| **Phase 5 evidence** | F05: persisted-unloaded ring gap `4.764e-05`; ring is read-only while the loaded interior evolves |
| **Earlier evidence** | Phase 2 `p2_10_loaded_unloaded_boundary` and `p2_11_absent_neighbor` parity fixtures |
| **Live evidence** | Live chunks load/unload during movement; persisted states remain and are consulted |
| **Diagnosis** | The integration snapshot includes every persisted substrate state. Only chunks in the scheduled `positions` iterable are integrated. Persisted-unloaded neighbours therefore contribute a constant (frozen) boundary value to transport/stencil/regional means. This is deliberate: the alternative would either delete history on unload or invent zero/ghost state. It is a boundary-condition design choice, not an orchestration defect; the gap is the expected magnitude of that choice. |
| **Expected behaviour** | Unloaded persisted cells do not evolve; loaded cells see their last persisted values. Absent (never-created) neighbours are skipped, not zero-filled. |
| **Proposed correction** | None. Phase 6 adds a written diagnosis and points to the existing parity fixtures; no transport equation change. |
| **Required regression tests** | `verifyProductionParity` fixtures `p2_10`, `p2_11`; `verifyReference` `unloaded_neighbor_is_not_zero_state` |
| **Minecraft runtime verification** | Recommended for any future boundary-policy change; not required for the current design. |
| **Risk of change** | High if transport were altered to hide the effect; Phase 6 does not alter it. |

---

## P2-5 — Long-term dynamics: equilibrium slow drift, no demonstrated bistability, recovery timescales

| Field | Content |
|---|---|
| **Issue ID** | P2-5 |
| **Classification** | `UNRESOLVED_DESIGN_DECISION` (F11/F12) + `EXPECTED_BEHAVIOUR` (F13) |
| **Affected subsystem** | Field equilibrium / hysteresis / recovery |
| **Production files / methods** | `tension/FieldDerivative.computeUnified`; `tension/SubstrateState` |
| **Phase 5 evidence** | F11: stable equilibrium, bounded sustained response, finite-horizon slow drift; F12: single forced attractor, no bistability demonstrated, residual explained by depth half-life; F13: A/M/D/B recovery, half-lives coherent |
| **Earlier evidence** | Phase 4 `CONDITIONAL_RESULT` on F11 and implicit bistability expectation on F12 |
| **Live evidence** | EL-09: memory half-life ≈271.2 s, activation collapse, slow depth recovery; no live bistability test |
| **Diagnosis** | The field has a stable equilibrium and slow memory/depth timescales. The F12 loop residual `5.29%` is a horizon artefact of one attractor, not evidence of two. Absence of demonstrated bistability is not proof of absence, especially in multi-cell/spatial settings. F13 half-lives are expected recovery behaviour, not a defect. |
| **Expected behaviour** | No bistability is introduced. Gameplay hysteresis, if desired, must be authored explicitly, not inferred from a transient. Longer horizons and multi-cell tests would resolve the residual design question. |
| **Proposed correction** | None. Document the open decision and the evidence boundary. |
| **Required regression tests** | Existing Phase 2/5 equilibrium fixtures remain green; no new production test because no production change. |
| **Minecraft runtime verification** | No for the classification; a live multi-session hysteresis test would be a future design experiment. |
| **Risk of change** | High if bistability were forced; Phase 6 does not. |

---

## P2-6 — Live path eligibility failed at the historical movement distribution

| Field | Content |
|---|---|
| **Issue ID** | P2-6 |
| **Classification** | `GAMEPLAY_TUNING_CANDIDATE` + `INSUFFICIENT_RUNTIME_EVIDENCE` |
| **Affected subsystem** | Grass-wear path formation |
| **Production files / methods** | `field/GrassWearActuator.isPathEligible`, `CORRIDOR_STRENGTH_THRESHOLD`, `ROAD_FORMATION_THRESHOLD`; `interpretation/SubstrateInterpretationEngine.computeCorridorStrength`; `interpretation/SpatialBehaviorHelper.wearCorridorSegment` |
| **Phase 5 evidence** | `ARCHITECTURE_FIDELITY_AUDIT.md` path row PARTIAL; Phase 3B path fixtures 631 comparisons |
| **Earlier evidence** | Threshold calibrated 2026-11-12 from `0.0005` to `1e-6` on walking equilibrium `A≈0.033–0.043` |
| **Live evidence** | EL-05: 75,677 Phase 6 evaluations, **0 eligible**; max CS `3.288e-07`; max road `0.001541`; intents only `WANDER`/`EXPLORE`, no `CREATE_ROAD`. EL-03: 19 successful wears occurred earlier, during higher-activation Phase 3 |
| **Diagnosis** | The threshold is reachable at the calibrated walking equilibrium, but the historical Phase 6 mixed-locomotion segment produced `max A=0.0103`, roughly 3–4× below the calibration band, so CS stayed ~3× below threshold. This is not an eligibility-code defect; it is an input-distribution/calibration gap. Lowering the threshold without new live data would risk false positives (symmetric/stationary controls). |
| **Expected behaviour** | Path eligibility requires sustained asymmetric movement at the calibrated activation band (or road intent). Historical low-activation walking correctly fails. |
| **Proposed correction** | None to production. Recommend an authorized runtime test with sustained asymmetric walking/sprinting and a threshold sensitivity study before any change. |
| **Required regression tests** | Existing `verifyPhase3Paths`; live-like CLASS A arms show no route to eligibility under historical magnitudes; runtime procedure §7. |
| **Minecraft runtime verification** | **Yes** — eligibility and world mutation must be observed live. |
| **Risk of change** | Medium: lowering threshold could create paths from noise; Phase 6 does not change it. |

---

## P2-7 — Forestry contribution cannot be uniquely attributed from the live session

| Field | Content |
|---|---|
| **Issue ID** | P2-7 |
| **Classification** | `INSUFFICIENT_RUNTIME_EVIDENCE` |
| **Affected subsystem** | Forestry perturbation → path/region effects |
| **Production files / methods** | `tension/ChunkTensionManager.addForestryTension`; `research/ResearchPerturbationBridge`; `event/TensionEvents` |
| **Phase 5 evidence** | — |
| **Earlier evidence** | — |
| **Live evidence** | EL-01: 299 forestry events; forensic reconciliation §5 states Phase 7 path mutations cannot be uniquely attributed to forestry; mining + forestry + movement all contributed |
| **Diagnosis** | The live session interleaved categories. No controlled forestry-only live segment exists. The CLASS A forestry arms are headless and cannot establish live world mutation. |
| **Expected behaviour** | No claim of forestry-only causality. |
| **Proposed correction** | None. Record as an evidence gap and include an isolated forestry runtime segment in the validation plan. |
| **Required regression tests** | Existing forestry spread parity (`p2_16`, `p2_16b`) remains green. |
| **Minecraft runtime verification** | **Yes** — controlled live segment required. |
| **Risk of change** | None. |

---

## P2-8 — Region feedback into gameplay is architecturally present but ecologically inactive

| Field | Content |
|---|---|
| **Issue ID** | P2-8 |
| **Classification** | `UNRESOLVED_DESIGN_DECISION` |
| **Affected subsystem** | Region → ecology/weather/storm feedback |
| **Production files / methods** | `UTDMod` registration (`RegionEcologyManager.register()` commented out); `ecology/RegionEcologyManager`; `storm/StormManager`; `interpretation/RegionalWeatherCoordinator` |
| **Phase 5 evidence** | `ARCHITECTURE_FIDELITY_AUDIT.md` marks regional ecology/feedback PARTIAL |
| **Earlier evidence** | Live region states were all DORMANT; no ecology actions observed |
| **Live evidence** | EL-06: all sampled regions DORMANT; no ecological transitions |
| **Diagnosis** | Region aggregation and identity exist, and storm/weather consumers read regions, but the ecological mutation manager is deliberately not registered. This is a designed activation boundary, not a defect. Phase 6 must not activate it without authorization. |
| **Expected behaviour** | Region telemetry and consumers remain available; ecological mutation stays opt-in. |
| **Proposed correction** | None. Document the activation boundary and require explicit authorization for any live ecology test. |
| **Required regression tests** | `RegionEcologyManagerTest` remains green; no registration change. |
| **Minecraft runtime verification** | Blocked on authorization; procedure only. |
| **Risk of change** | High (world mutation); Phase 6 does not activate it. |
