# METHODOLOGY AND REPRODUCIBILITY
## S3-B Temporal Persistence Audit

## 1. Inputs and hashes

See `EVIDENCE_INVENTORY.md`. SHA256 of all three telemetry files computed 2026-12-03
(`scripts/EVIDENCE_HASHES.txt` retains the raw `sha256sum` output). Source snapshot:
`/home/lenovo/Git/new_world` at `a63713ef`; historical build `6a997755` retrieved via
`git show 6a997755:<path>` for every equation-bearing class, and `git diff 6a997755 HEAD`
used to prove equation/parameter parity on the uncoupled path.

## 2. Scripts (all under `scripts/`)

| Script | Purpose | Output |
|---|---|---|
| `scan_semantic.py` | Single streaming pass over the 6.1 GB `semantic.jsonl`: event counts, tick coverage, per-chunk substrate trajectory samples, perturbation table | `scan_semantic_summary.json`, `semantic_chunk_samples.csv` (1.97 M rows), `semantic_perturbations.csv` |
| `substrate_sim.py` | Line-by-line Python port of the production integrator (`FieldDerivative.computeUnified` uncoupled path + `SubstrateState.applyUnifiedFieldStep` + mining/forestry impulse generators + rate-multiplier escalation), isolated-chunk stencil | — (library) |
| `run_longterm.py` | Excavation-scale scenarios (20/50/90%, repeated) + 90-day relaxation snapshots | `LONG_TERM_STATE_TRAJECTORIES.csv` |
| `run_intervals.py` | Inter-event interval sweep (8 in-game intervals × 5 bursts) | `INTER_EVENT_INTERVAL_ANALYSIS.csv` |
| `run_timing.py` | Exact threshold-crossing times (M/D/A/B/S) + detailed 90-day trajectories (appended to `LONG_TERM_STATE_TRAJECTORIES.csv`) | `PERSISTENCE_TIMING.csv` |
| `run_scale_and_intervals.py` | Earlier combined driver (superseded by the two above; retained for provenance) | `DISTURBANCE_SCALE_SIMULATION.csv` |

Ad-hoc streaming analyses of `experiment.jsonl` (event census, perturbation extraction,
`field_summary` time series → `field_summary_timeseries.csv`) were run inline and are
reproducible with the patterns shown in `scan_semantic.py`.

Reproduce with:
```
python3 scripts/scan_semantic.py
python3 scripts/run_longterm.py
python3 scripts/run_intervals.py
python3 scripts/run_timing.py
```
(Python 3.10+, no third-party packages; total runtime ≈ 3 min for the simulators,
~5 min for the telemetry scan.)

## 3. Numerical method

- The offline reconstruction uses the **production discrete update** (per-step increments,
  no dt multiplication — matching `SubstrateState.applyUnifiedFieldStep` exactly),
  including: update ordering (filters/timers before derivative; derivative on pre-step
  state), clamps ([0,4] for A/M/D/B, [0,1] for S), and the mining-rate multiplier with
  its 0.980/step decay.
- Isolated-chunk stencil: all Laplacians/gradients zero, transport zero, coherence 1.0,
  `activationPeakStrength` 0 (formation × 0.30 factor), regional baseline = own
  persistent contribution. This is the correct limit for a single disturbed chunk with
  untouched neighbours (neighbour states are null and skipped in production too).
- No continuous approximation or alternative solver was introduced. Where the campaign
  provides observations (A decay at chunk -24,-13: half-peak 325 ticks; global zero-memory;
  D corridor maxima), the reconstruction's behaviour is consistent with them.

## 4. Validation of the reconstruction

- Provenance: run_start/semantic_provenance records confirm commit, jar hash, and
  `substrateGameplayTuningEnabled=false` → constructor defaults effective.
- Cross-checks performed:
  1. Observed max A (0.0194) vs isolated-block impulse arithmetic (single stone impulse
     dA ≈ 0.0044, diamond ≈ 0.012 — both below the 0.02 threshold): consistent with
     zero memory formation.
  2. Observed A half-peak 325 ticks vs dissipation coefficients: consistent order.
  3. Observed mining magnitude escalation (0.008 → 0.052) vs rate-multiplier model:
     matches (rate ≈ 9.7 at the busiest chunk, multiplier ≈ 2.16).
  4. Final-campaign state (A ~2E-10, M = 0, D ~2.5E-6) vs 90-day relaxation outputs: consistent.

## 5. Assumptions and limitations

1. **Excavation scale scenarios are hypothetical.** No historical 20/50/90% excavation
   exists; block counts assume a 16×16×96 minable column and a 4 blocks/s mining rate.
   The saturating conclusion is robust to the rate (any rate ≥ ~1 block/step saturates M
   by ~5,000 blocks; slower rates fail to form memory at all), but the *duration* of the
   saturating regime depends on the assumed rate.
2. Single-chunk (no transport, no forestry neighbour spread, no storm drain, no
   contamination multiplier). Multi-chunk coupling would smooth, not lengthen, the
   timescales (transport gains are ≤ 0.08).
3. The 45-min TTL prune interacts with the 90-day mathematical trajectories: any
   simulation horizon longer than the wall-clock unloading of the chunk is *only*
   reachable if the chunk stays loaded or is revisited. The 30/90-day rows describe
   the equations, not the live system's retention policy.
4. The dirty campaign build (uncommitted changes at `6a997755`) means source parity is
   proven for git content, with the runtime class-hash records as the only direct
   executable attestation.
5. Memory persistence numbers are reconstructions: the campaign never formed memory, so
   no observed memory-decay curve exists anywhere in the evidence.
6. `semantic.jsonl` ends 118k ticks before run end; the final 5 in-game days are covered
   only by run-level summaries.

## 6. Classification rules used

- **CONFIRMED**: read directly from source at the campaign commit, or observed in telemetry.
- **LIKELY**: follows from CONFIRMED facts with standard arithmetic; no counter-evidence.
- **POSSIBLE**: consistent with source and telemetry but not directly attested (e.g. the
  unload-pause signature).
- **UNRESOLVED**: cannot be determined from available evidence.
