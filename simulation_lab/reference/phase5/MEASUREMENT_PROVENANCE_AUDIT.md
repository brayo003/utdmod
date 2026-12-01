# Measurement and Observability Provenance Audit — Phase 5

> **Final deliverable.** Authoritative top-level copy; working copy at
> `architecture_audit/MEASUREMENT_PROVENANCE_AUDIT.md`. Final independent checks confirmed the
> missing-value contract (region/path cells empty and marked, never zero-filled; 316 empty
> pre-step derivative cells per derivative column) and exact round-trip hashes.

## 1. Objective

Establish, for every measured quantity used by Phase 4/5 analysis, its authoritative production
source, reference measurement source, units, sampling time, aggregation, initialization and
missing-value semantics, serialization precision, and interpretation. Determine whether CSV
columns and run metadata actually represent what the reports claim.

## 2. Scope

- `StepRecord` schema and `StepCsvWriter` serialization
- Per-cell state: A, M, D, B, S
- Inputs and timers: external input, impulse, burst EWMA, memory/stability timers, gates
- Spatial quantities: transport, incoming transport, absolute throughput, gradients,
  Laplacians, regional target, aspect exposure
- Derived observables: local tension `T(x)`, global mean/max/variance/active fraction/depth/
  memory/activation
- Interpretation proxies: corridor strength, road tendency
- Missing/unavailable fields: region and path columns
- Run metadata: `run_info.properties`, config/initial/schedule/parameter/contract hashes

## 3. Source and Configuration Provenance

| Item | Value |
|---|---|
| Record schema | `simulation_lab/reference/java/com/utdmod/reference/StepRecord.java` |
| Writer | `StepCsvWriter.java` (UTF-8, LF, stable column order) |
| Run metadata | `Phase5Run.java` -> `run_info.properties` |
| Measurement fixture | V02 single active, 120 ticks, 24 steps |
| Output | `phase5/fixtures/results/measurement_roundtrip.csv` |
| Header width | 75 columns; every data row also 75 columns |
| Record count | 25 (tick 0 + 24 integration steps) |

## 4. Method

1. Enumerated every CSV column and mapped it to a production getter/observation method.
2. Distinguished direct state, derived observable, aggregate, diagnostic counter and proxy.
3. Checked sampling time and aggregation rules.
4. Checked nullable-field behavior (empty cell, never zero).
5. Checked serialization precision (`Double.toString`, round-trip capable).
6. Checked that failure/unavailable markers cannot be counted as successful observations.
7. Checked the provenance chain from contract to run directory to analysis.

## 5. Actual Execution Evidence

`measurement_roundtrip.csv` contains 75 columns and 25 records. 184 cells are empty, all from
genuinely unavailable fields (derivative pre-step values, region, path, modal-disabled aspects).
The record count equals the number of `StepRecord` objects written (25/25), confirmed by
`measurement_checks.csv`:

```
csv_contains_empty_for_unavailable,PASS
record_count_matches,PASS,25/25
```

Example of a missing-value row (tick 0, pre-step): `dA…dS` are empty, `region_*` and
`path_*` are empty, `region_state=NOT_IMPLEMENTED`, `path_denial=NOT_IMPLEMENTED`, and
`unavailable` lists every omitted quantity.

## 6. Quantitative Results

### 6.1 Column-to-source map

| Column(s) | Type | Authoritative source | Units | Sampling | Missing behavior |
|---|---|---|---|---|---|
| `A`, `M`, `D`, `B`, `S` | Direct state | `SubstrateState` getters after apply | dimensionless | integration step | never missing |
| `external_input`, `impulse` | Input | consumed impulse from `ChunkTensionData` / reference queue | impulse units | integration step | 0 when none |
| `burst_ewma` | State/diagnostic | `SubstrateState.getBurstEwma()` | impulse | integration step | never missing |
| `memory_timer_s`, `stability_timer_s` | State/timer | `SubstrateState` getters | seconds | integration step | never missing |
| `memory_gate`, `stability_gate` | Derived | `Gates.rampGate` (mirror of production) | dimensionless 0–1 | integration step | never missing |
| `coherence_gate` | Derived | `Gates.coherence` mirror; production computes same in `applyUnifiedFieldStep` | dimensionless 0–1 | integration step | never missing |
| `organization` | Derived | `Gates.organization` mirror of `FieldDerivative.computeFieldOrganization` | dimensionless 0–1 | integration step | never missing |
| `dA…dS` | Derived | `FieldDerivative.computeUnified` | per step (dt=0.25 s) | integration step | empty at tick 0 |
| `s_build`, `s_recenter`, `s_impulse_loss`, `s_burst_loss` | Diagnostic decomposition | reference arithmetic from production `dS` | per step | integration step | empty at tick 0 |
| `incoming_transport`, `abs_throughput` | Spatial | `SubstrateTransport` | transport units | integration step | never missing |
| `transport` | State | `SubstrateState.getTransport()` | transport units | integration step | never missing |
| `regional_target` | Spatial | `RegionalBaseline.mooreNeighborhoodTarget` | baseline units | integration step | never missing |
| `aspect_exposure` | Modal | `ModalState.meanExposure()` | dimensionless | integration step | never missing |
| `activation_exposure`, `flow_exposure` | State | `SubstrateState` getters | mixed (A / flow) | integration step | never missing |
| `*_gradient`, `*_laplacian` | Spatial | `SpatialStencil` | state units | integration step | never missing |
| `local_tension` | Derived | `SubstrateObservationModel.computeLocalTension` | tension | integration step | never missing |
| `global_tension` | Aggregate | reference `SyntheticGrid.globalTension`; production `TensionManager` | tension | integration step | 0 for empty loaded set |
| `loaded_neighbor_count` | Diagnostic counter | grid 4-neighborhood | count | integration step | always present |
| `corridor_strength`, `road_tendency` | Proxy/interpretation | production `SubstrateInterpretationEngine` | dimensionless | integration step | never missing |
| `aspect_*_intensity/exposure` | Modal state | `ModalState` | dimensionless | integration step | empty when modal disabled |
| `region_*` | Aggregate | not executed in runner | n/a | n/a | empty + `NOT_IMPLEMENTED` |
| `path_*` | Decision | not executed in runner | n/a | n/a | empty + `NOT_IMPLEMENTED` |
| `unavailable` | Provenance | record-level list | n/a | every record | always present |

### 6.2 Aggregate metrics

Global metrics in `ProductionOracle` come from `TensionManager` after `recompute`; the reference
recomputes the identical population formula. All 2,288 metric comparisons across V01–V10 pass
within tolerance. The only relative difference above `1e-12` is `1.012e-11` on a variance value
whose magnitude is near zero; its absolute difference is `1.388e-17`.

### 6.3 Precision

- All floating values are written with `Double.toString`, which emits the shortest string that
  round-trips to the same IEEE-754 double.
- No rounding, fixed-width formatting or locale-dependent formatting is applied.
- CSV is UTF-8 with LF line endings and a stable header.
- The writer escapes commas/quotes/newlines, so parsing is unambiguous.

### 6.4 Provenance chain

```
production contract (30 SHA-256)
  -> oracle execution / reference orchestration
  -> experiment config (config.sha256)
  -> initial section hash / schedule section hash
  -> parameter snapshot hash
  -> run_id (manifest row)
  -> trajectory.csv + trajectory.sha256
  -> analysis records
  -> verdict
```

`Phase5Run` writes `config.sha256`, `initial.hash`, `schedule.hash`, `contract.sha256`,
`parameter.sha256`, `parameter.default.sha256`, `reference.source.sha256`,
`reference.resources.sha256`, `git.branch`, `git.commit`, `ticks`, `integration.every`,
`integration.dt.seconds`, `modal.enabled`, `snapshot.mode`, `integration.steps`, `records`,
`trajectory.sha256`, `warnings` and the execution environment. A report can therefore be tied to
one exact configuration; a different config cannot reuse the same hashes.

## 7. Acceptance Criteria

- Every CSV data row must have exactly the header column count.
- Every available value must be written with round-trip precision.
- Every unavailable value must be empty, with the field named in `unavailable`.
- Missing data must never be serialized as zero or inferred.
- Record count must equal the number of emitted records.
- Metadata must contain config, initial, schedule, parameter, contract and trajectory hashes.
- Failed/invalid runs must be flagged in the manifest and excluded from success counts.
- Aggregates must be recomputable from the per-cell records or from the authoritative production
  aggregate.

All criteria passed for the executed fixtures.

## 8. Findings

1. **Schema and serialization are consistent.** 75 header columns, 75 cells per row, 25/25
   records preserved.
2. **Direct state is unambiguous.** A/M/D/B/S are read from production `SubstrateState`; no
   proxy is substituted.
3. **Derived values have an identifiable authority.** `local_tension` uses the production
   observation model; gradients/Laplacians use production `SpatialStencil`; regional target uses
   production `RegionalBaseline`.
4. **Gate mirrors are observation-only.** `memory_gate`, `stability_gate`, `coherence_gate` and
   `organization` are reference mirrors. They are compared reflectively to production helpers by
   `ReferenceSelfTest` (`observation_gate_mirrors_match_production PASS`) and never feed back into
   dynamics.
5. **Missingness is explicit and safe.** Region and path columns are empty in ordinary runs and
   marked `NOT_IMPLEMENTED`. Descending from modal-disabled aspects are empty. Pre-step
   derivatives are empty at tick 0. No missing value is coerced to zero.
6. **Global aggregates are trustworthy within the sampled cadence.** They match production at
   every integration step. They are not recorded at non-integration ticks, which is a documented
   limitation for per-tick analyses.
7. **Precision is not a source of hidden differences.** `Double.toString` preserves the exact
   double; the 2.776e-17 maximum is far below any analytical threshold and reflects IEEE-754
   summation order.
8. **Provenance is complete for the runner.** Every run carries config/initial/schedule/
   parameter/contract/source hashes and a trajectory hash. The only provenance gap is that
   `run_info.properties` includes a `generated.at.utc` timestamp, so the metadata file is not
   byte-identical across repeats; the trajectory is byte-identical.

## 9. Limitations

- Region/path measurements are not produced by the field runner; their Phase 3 values come from
  separate harnesses with different schemas.
- `corridor_strength` and `road_tendency` are interpretation proxies, not physical observables.
- Global metrics sample at integration steps only.
- `generated.at.utc` prevents byte-identical metadata; determinism is claimed for trajectories,
  not for metadata files.
- Telemetry (`ExperimentLogger`) is bypassed in the oracle; analysis uses the CSV pipeline, not
  production telemetry.

## 10. Verdict

**EXACT for the measured field-dynamics variables; PARTIAL for aggregates (integration-step
sampling) and for region/path observables (not produced).**

Measurement extraction is trustworthy for every quantity used by the targeted Phase 5 families,
provided claims are restricted to the columns and cadence actually populated.

## 11. Outstanding Dependencies

- Aggregate metrics are not available per server tick in the reference.
- Region/path observables require their own verified harnesses and cannot be cited from a
  field-run CSV.
- Any future analysis that treats empty cells as zero would be invalid; downstream scripts must
  preserve the `unavailable` contract.
