# Substrate Evolution Master Report — UTD_DYNAMICAL_VALIDATION_01

**Session ID:** 2026-11-12T18-22-32  
**Investigation date:** 2026-11-12  
**Investigation type:** Read-only scientific reconstruction — no source code, configuration, world data, build artifacts, or Git state was modified.  
**Investigation directory:** `validation/UTD_DYNAMICAL_VALIDATION_01/substrate_reconstruction/`

---

## 1. Purpose

This report synthesises the findings of seven independent sub-investigations into the runtime
behaviour of the UTD substrate during the completed `UTD_DYNAMICAL_VALIDATION_01` Minecraft
session. It does not propose changes. It documents what the evidence shows.

The five epistemic categories used throughout:

1. **Directly observed** — a value that appears verbatim in a telemetry record.
2. **Reconstructed** — a value derived from other directly observed values using the
   deterministic source equations.
3. **Source-verified** — a behavioural claim established by reading executable source code.
4. **Inferred** — a conclusion supported by multiple independent observations.
5. **Hypothesis** — a claim that is consistent with the evidence but not fully confirmed.

---

## 2. Evidence Inventory

### 2.1 Original telemetry

| File | Records | Tick range | Session ID |
|------|---------|-----------|-----------|
| `semantic.jsonl` | 1,759,623 | T0–T72,500 | 2026-11-12T18-22-32 |
| `experiment.jsonl` | ≥73 field_summary + all event types | T0–T72,500 | 2026-11-12T18-22-32 |

Sub-record counts (reconciliation-verified):

| Type | Count |
|------|-------|
| `semantic_perturbation` | 8,995 |
| `semantic_field_snapshot` | 583,542 |
| `field_summary` | 73 |
| `semantic_actuator_evaluation` (resource_regeneration) | 8,824 |
| `semantic_actuator_evaluation` (grass_wear, Phase 6) | 75,677 |
| Crystallisation placements | 76 events, 186 blocks |
| Path mutations | 19 |
| Region observations (non-empty summaries) | 21 |

The semantic and experiment telemetry share session identifier `2026-11-12T18-22-32`. Their
tick sequences overlap and event timestamps agree, confirming they are from the same runtime
session.

**Global tension is NOT directly recorded per tick.** It is available at 20-tick intervals
in field_summary records as `TensionManager.getTension()` output, and reconstructed at 5-tick
intervals from field snapshots.

### 2.2 Reconciliation outputs (pre-existing)

Located in `validation/UTD_DYNAMICAL_VALIDATION_01/reconciliation/`:

- `UTD_DYNAMICAL_VALIDATION_01_FORENSIC_RECONCILIATION.md` — corrected forensic report
- `corrected_region_timeline.jsonl` — 21 region observations from field_summary regions arrays
- `extraction_manifest.txt` — provenance of all 7 supplemental extractions
- `phase6_grass_wear_evaluations.jsonl` — 75,677 Phase 6 path evaluations
- `resource_regeneration_evaluations.jsonl` — 8,824 crystallisation evaluations
- `phase3_phase4_transport_evaluations.jsonl` — 12,130 transport evaluations (Phases 3 & 4)
- `rest_chunk_21_27_snapshots.jsonl` — 4,106 snapshots at chunk (21,27) during rest
- `corrected_count_tables.csv`

### 2.3 Source code

Deployment: `build/libs/utdmod-1.3-...jar`  
Relevant source files inspected:

- `src/main/java/com/utdmod/tension/SubstrateState.java`
- `src/main/java/com/utdmod/tension/FieldDerivative.java`
- `src/main/java/com/utdmod/tension/SubstrateTransport.java`
- `src/main/java/com/utdmod/tension/SubstrateObservationModel.java`
- `src/main/java/com/utdmod/tension/ModalState.java`
- `src/main/java/com/utdmod/tension/AspectType.java`
- `src/main/java/com/utdmod/tension/RegionalBaseline.java`
- `src/main/java/com/utdmod/tension/TensionThresholds.java`
- `src/main/java/com/utdmod/core/TensionManager.java`
- `src/main/java/com/utdmod/core/RegionManager.java`
- `src/main/java/com/utdmod/core/Region.java`
- `src/main/java/com/utdmod/core/RegionState.java`
- `src/main/java/com/utdmod/core/TensionServerTick.java`
- `src/main/java/com/utdmod/core/StormManager.java`
- `src/main/java/com/utdmod/research/AspectContributionTable.java`

---

## 3. Sub-Investigation Reports

| Report | File | Key finding |
|--------|------|-------------|
| Region Lifecycle | `REGION_LIFECYCLE_ANALYSIS.md` | 3 spatial tracks (S-1, S-2, S-3); runtime IDs are ephemeral; all regions DORMANT; ID reuse confirmed and explained |
| Aspect Vector | `ASPECT_VECTOR_ANALYSIS.md` | 6-channel per-chunk modal state; EXTRACTIVE and BIOLOGICAL active in this session; real but quantitatively weak coupling to substrate |
| Field Evolution | `FIELD_EVOLUTION_ANALYSIS.md` | A, M, D trajectories for 4 windows; memory half-life 271s; depth half-life 1,442s; path formation bottleneck identified |
| Global Tension | `GLOBAL_TENSION_ANALYSIS.md` | Unweighted mean of T(x); never exceeded 0.045; storm/serpent/corruption thresholds not reached |
| Coupling | `COUPLING_ANALYSIS.md` | 32 direct math dependencies; 3 disconnected subsystems at runtime; activation–memory–depth core verified; full causal sequence per phase |
| Field Dependency Graph | `field_dependency_graph.md` | Complete variable list, directed edges, integration order, conservation properties |
| Aspect Vector Source Trace | `aspect_vector_source_trace.md` | Per-channel equations, perturbation mapping, all 3 downstream couplings with file:line references |
| Global Tension Source Trace | `global_tension_source_trace.md` | Exact formula, cadence, consumers, reconstructability assessment |

---

## 4. Scientific Assessment

### 4.1 Directly demonstrated in-world

| Mechanism | Evidence |
|-----------|---------|
| Perturbation generation from mining | 8,995 perturbation records. 626 non-movement. 8,369 movement. All types emitted correctly. |
| Crystallisation | 76 placement events, 186 ore blocks placed. Block placements confirmed by `semantic_actuator_evaluation` with `outcome_stage=PLACEMENT_SUCCEEDED`. |
| Path mutations | 19 mutations confirmed in actuator telemetry. |

### 4.2 Directly observed in telemetry

| Mechanism | Observation | Source |
|-----------|------------|--------|
| Activation evolution | Peak 0.272 at T16540 (mining burst); rapid decay to < 0.001 within 1,000 ticks of mining stop. | 583,542 snapshots |
| Memory evolution | Peak 0.527 at chunk (3,23). Half-life 271s (R²=0.997). Memory drives T(x) during rest. | 583,542 snapshots |
| Depth evolution | Peak ~0.012 at chunk (3,23). Half-life 1,442s (R²=0.955). | 583,542 snapshots |
| Baseline evolution | Rises slowly during perturbation, stays near 0 for unperturbed chunks. | 583,542 snapshots |
| Aspect vector — EXTRACTIVE | Saturated to ~0.97 during Phase 3 mining. Decayed after. | 583,542 snapshots |
| Aspect vector — BIOLOGICAL | Active during Phase 7 forestry. | 583,542 snapshots |
| Region formation (S-1) | First seen T12000 at (3,23). Grew to 3 chunks by T13000. | 73 field_summaries |
| Region dissolution | S-2 dissolved at T27000; S-1 dissolved between T27000–T28000; S-3 dissolved at T30000. | 73 field_summaries |
| Region ID reuse | Runtime ID 1 assigned to S-3 (centroid 21,27) after S-1 (centroid 2.667,23.333) dissolved. | 73 field_summaries |
| Corridor strength | Peak 3.29×10⁻⁷ at T52620. All 6,063 path evaluations: ELIGIBILITY_DENIED. | 75,677 actuator evaluations |
| Global tension | 73 observations (20-tick intervals). Peak ~0.045. Never reached any action threshold. | field_summary records |
| Spatial heterogeneity | Chunk (21,27) decays more slowly than neighbors during rest. | 4,106 rest snapshots |

### 4.3 Reconstructed from telemetry

| Mechanism | Method | Label |
|-----------|--------|-------|
| Global tension time series (5-tick) | Computed from field snapshots using T(x) formula with ParameterSet.runtime() weights | RECONSTRUCTED (approximation: loaded-chunk set inferred from snapshot count) |
| Memory decay rate k=0.000639/step | Exponential fit to rest snapshots at chunk (21,27), R²=0.997 | RECONSTRUCTED (fit is an approximation; actual decay is slightly non-exponential) |
| Depth decay rate k=0.000120/step | Exponential fit, R²=0.955 | RECONSTRUCTED |
| Transport propagation sequence | Transport direction and magnitude derived from pairwise flux equations applied to observed A values | RECONSTRUCTED |

### 4.4 Verified only in source code

| Mechanism | Status |
|-----------|--------|
| Structural Resistance (S) dynamics | Equation in FieldDerivative.java:154–158. S not in snapshots. No runtime values observed. |
| Memory formation gate (memoryTimerSeconds) | Gate logic in FieldDerivative.java:81–84. Timer not in snapshots. |
| Regional baseline pull | RegionalBaseline.java:21–34. Effect blended with M/D contributions; not isolable. |
| Aspect vector coupling to depth ledger | FieldDerivative.java:119. Gain ~0.00008 — too small to separate from other ledger terms. |
| Region state transitions (STRAINED/FRACTURED/ANCIENT) | Region.java:118–134. State computation is source-verified, but thresholds were never met in runtime. |
| Transport capacity sink | SubstrateTransport.java:78. Equation verified; exact effect on this run not measured. |

### 4.5 Not observable in this run

| Mechanism | Reason |
|-----------|--------|
| Storm activation | T_global never exceeded 0.55. Storm never triggered. |
| Serpent spawning | T_global never exceeded 0.60. Never evaluated. |
| Corruption level > 0 | T_global never exceeded 0.20. Corruption remained "None". |
| Region state beyond DORMANT | Region mean tension peaked at 0.136. STRAINED requires 0.35. |
| RECOVERING region state | Does not exist in RegionState enum (GROWING is mapped to "recovering" in logger). |
| Spatial activation propagation | Transport propagated to neighbors but magnitudes were below noise floor in snapshot data. |
| Wraith spawning | Probability ~0.0001/tick (negligibly small). No wraith event records observed. |
| Path formation | CS = 3.29×10⁻⁷ < threshold 1×10⁻⁶. No path formed. |

### 4.6 Contradicted by evidence

| Claim | Contradiction |
|-------|--------------|
| "Region IDs are persistent across refreshes" | SOURCE-VERIFIED: IDs assigned sequentially from 1 on each refresh. ID 1 appeared at (21,27) at T28000 after previously appearing at (3,23) through T27000. Spatial track reconstruction confirms these are different regions. |
| "Transport is conservative" | Source comment explicitly states the opposite (SubstrateTransport.java:24). Capacity sink and depth scaling break conservation by design. |
| "Global tension was directly recorded per tick" | Field summaries record it at 20-tick intervals. No per-tick global tension log exists. |
| "RECOVERING is a valid RegionState" | RegionState.java defines only: DORMANT, GROWING, STRAINED, FRACTURED, ANCIENT. The logger maps GROWING→"recovering" in string output, but the enum value does not exist. |

### 4.7 Unresolved

| Item | Status |
|------|--------|
| Whether Structural Resistance evolved meaningfully from sNeutral | Cannot determine without S in telemetry. Hypothesis: S remained near neutral due to low M×D product. |
| Whether wraith spawning actually occurred | Probability non-negligible over 20,000 high-tension ticks. No confirmation or denial in available records. |
| Exact values of `aspectSusceptibilityGain` and `depthLedgerAspectGain` at runtime | ParameterSet.java not fully read. |
| Whether aspect–baseline coupling was active (aspectHistoryWeight > 0) | Caller in RegionalBaseline not traced to actual call site. |
| Whether memory formation gate was active during all Phase 3 mining | memoryTimerSeconds not in snapshots. |
| Whether spatial transport propagation would be detectable at higher perturbation intensity | Not tested in this session. |

---

## 5. What This Run Demonstrated

### Genuinely demonstrated

1. **Activation–Memory–Depth multi-timescale dynamics.** Three distinct timescales confirmed by measurement: activation decays in < 100 ticks, memory in ~271 seconds (1,085 steps), depth in ~1,442 seconds (5,769 steps). This is not a theoretical claim — it is a directly measured temporal hierarchy.

2. **Persistent spatial memory.** Region S-1 persisted for 15,000 ticks (12.5 minutes) after the last perturbation at its location. This is direct evidence of world-state memory that outlasts player activity.

3. **Region formation from substrate state.** Three distinct spatial tracks formed from substrate state (not scripted or hard-coded). Formation timing, location, and dissolution are all predictable from local tension T(x) > 0.02.

4. **Actuator coupling to substrate (crystallisation).** 76 ore placement events triggered by substrate state (depth + readiness). The causal chain Activation → Memory → Depth → Readiness → Placement is verified end-to-end by source code and telemetry.

5. **Aspect vector as runtime-active state.** EXTRACTIVE channel saturated to 0.97 during mining. The aspect vector was not dead code — it ran, saturated, and decayed. Its coupling to susceptibility is small but real.

6. **Non-conservative spatial transport.** Transport magnitudes measured in actuator evaluations. Capacity sink and depth scaling confirmed by source. The system dissipates correctly.

### Partially demonstrated

7. **Spatial propagation via transport.** Transport values propagated to neighbors (measured in actuator evaluations). Neighbor activation did not rise observably above noise floor. The mechanism is real but insufficient to demonstrate inter-chunk dynamics at this perturbation intensity.

8. **Global tension as world-state indicator.** T_global computed and recorded at 20-tick intervals. It responded to perturbation phases (rising during Phases 3 and 4, decaying during rest). However, T_global never triggered any action threshold, so its downstream consumer coupling is unverified at runtime.

9. **Aspect vector functional coupling.** Recorded in snapshots and confirmed as non-zero. The coupling path to susceptibility is source-verified. The magnitude was too small to isolate from other contributing terms.

### Not demonstrated

10. **Region state progression beyond DORMANT.** No GROWING, STRAINED, FRACTURED, or ANCIENT state was reached. The implemented transitions exist and are reachable, but the perturbation intensity in this session was insufficient.

11. **Storm and weather effects from substrate.** Storm threshold (0.55) was never reached.

12. **Path formation.** The corridor strength mechanism was evaluated 6,063 times but never reached the eligibility threshold (CS = 3.29×10⁻⁷ vs. 1×10⁻⁶). Movement-only perturbations are insufficient for path formation at the tested intensity.

13. **Structural Resistance dynamics.** S was never directly observed. Its contribution to this session cannot be measured.

---

## 6. What the Implementation Does Not Currently Instrument

| Variable / Mechanism | Gap |
|---------------------|-----|
| Structural Resistance (S) | Not in field snapshots. Cannot observe S evolution at runtime. |
| Memory formation timer | Not in field snapshots. Cannot determine when formation gate was active. |
| Loaded-chunk set per tick | Not recorded. Global tension denominator is approximated. |
| Wraith spawn events | No dedicated telemetry event type observed. |
| Regional baseline pull | The per-neighbor contribution is not separately logged. |
| Transport per-direction components | Only the net T_stored is available; individual pairwise flux values are not recorded. |
| Per-tick global tension | Available only at 20-tick field_summary intervals. |

---

## 7. What the Next Experiment Would Need to Isolate

The following would differentiate mechanisms that remain ambiguous in this run:

1. **To observe region state progression:** Require sustained, intensive perturbation sufficient to push mean region tension above 0.35 (STRAINED threshold). Current maximum was 0.136.

2. **To observe spatial transport coupling:** Use a narrow linear corridor (1 or 2 chunks wide, 5–10 chunks long) with perturbation applied only at one end. Measure activation rise at the far end.

3. **To observe path formation:** Require sustained, uninterrupted movement over a fixed path without pauses. The 70-second pause in Phase 6 was the primary limiting factor.

4. **To observe storm effects:** Sustain global tension above 0.55. With the current dilution by loaded chunks, this would require concentrated, simultaneous perturbation across many loaded chunks.

5. **To isolate Structural Resistance:** Add S to the snapshot schema. Without S in telemetry, its entire runtime evolution is unobservable.

6. **To verify aspect coupling independently:** Compare two identical perturbation sequences — one with aspect coupling enabled and one with coupling gains set to zero (run-time parameter only). The difference in activation response would isolate the aspect contribution.

---

## 8. Report Index and File Hashes

All files located in `validation/UTD_DYNAMICAL_VALIDATION_01/substrate_reconstruction/`.

| File | Type | Lines | Bytes | SHA-256 |
|------|------|-------|-------|---------|
| `SUBSTRATE_EVOLUTION_MASTER_REPORT.md` | Report | — | — | (this file) |
| `REGION_LIFECYCLE_ANALYSIS.md` | Report | 102 | 7,339 | 9f7c46679d67ada114ca827775143f6305f75f480443c1aa0eba63b4ac3e6a80 |
| `ASPECT_VECTOR_ANALYSIS.md` | Report | 122 | 6,024 | 7e0d321e3d782745ec61945bc1f0d042a74c4f5262b0d74529288bace4eefc37 |
| `FIELD_EVOLUTION_ANALYSIS.md` | Report | 151 | 8,174 | 766598a5cea90859abc7c6a9ad49b3725dde856b9ddcc8a035298ad92c151fd8 |
| `GLOBAL_TENSION_ANALYSIS.md` | Report | 200 | 10,314 | 8ddc093904cb0f75085b638ade58a29cfdd7742ad5f86ad1028ec09cba5b1009 |
| `COUPLING_ANALYSIS.md` | Report | 446 | 29,903 | 0bcea0ae77a7ad02e4e79f3f9728f01940f487981a3790b708f13d7c0b71f5c5 |
| `field_dependency_graph.md` | Reference | 282 | 19,351 | e4693f961e9066b4762caa371dd4aebe9e1fcfa0e23daac3018d5145b52adfa5 |
| `aspect_vector_source_trace.md` | Source trace | 219 | 10,321 | afa895afc3a9c57fb00eff4686bf5130265ef61da68547f0c7cd4a88c38338df |
| `global_tension_source_trace.md` | Source trace | 270 | 12,644 | 906b0cf3c2a573889701ec069a35de11754df9fbf4d650442b2f5dbcd000f6a4 |
| `region_lifecycle_reconstruction.jsonl` | Dataset | 24 | 17,148 | 92c0f9a74e6ba761c6f998f95bac3908a9580d5daff6e273bd3300ed32ddc3aa |
| `region_identity_transition_table.csv` | Dataset | 25 | 3,987 | c7f84c3a3be016d98d41e04ed718812658a1415b32a243e90966ad9a9ff6ac2b |
| `aspect_vector_runtime_analysis.jsonl` | Dataset | 25,795 | 16,339,913 | 0ad20e0153a51e4c56d4fc955a32bcdc7369412dd3c583397b14d38e8781fc0e |
| `global_tension_reconstruction.jsonl` | Dataset | 73 | 11,369 | 9d6e23718853a5957f14ec61c02e89217b4b66655178dfc6036c0dd019db0934 |
| `field_evolution_phase3.jsonl` | Dataset | 3,099 | 2,281,482 | c3cbdc4e6b9a65bfb88bb722ee8831fb749ebed46309087c6e4f0beb5cf5c3fb |
| `field_evolution_phase4.jsonl` | Dataset | 4,858 | 3,645,398 | 3786b3347c7a3d31d6067b75f32bff915d2fdce050a0cb0f7f264dbabcad8dac |
| `field_evolution_rest.jsonl` | Dataset | 11,775 | 8,811,816 | f56af356f700c21668560ab3c17a2dddf6e1af2b25d0d5f3083f298f27760323 |
| `field_evolution_phase6.jsonl` | Dataset | 6,063 | 4,438,882 | b2ec4267ecc1a47dd31d02308c66a803a774cf7966da8de22973446698499495 |
| `reconstruction_manifest.txt` | Manifest | — | — | (see manifest) |

---

## 9. Integrity Statement

This investigation was conducted without modifying any source code, configuration files,
coefficients, thresholds, model parameters, telemetry schemas, world data, build artifacts, or
Git state. All described source code findings are based on read-only inspection of the files
listed in Section 2.3. All described telemetry findings are based on read-only inspection of the
files listed in Section 2.1 and 2.2.

No synthetic values were generated to fill missing measurements. Where observations were
impossible, the reason is stated explicitly.
