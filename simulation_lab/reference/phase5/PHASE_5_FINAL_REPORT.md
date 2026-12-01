# Phase 5 Final Report — Architectural Fidelity Audit, Independent Verification and Targeted Investigations

**Programme:** UTD reference-simulator verification
**Phase:** 5 (final)
**Repository:** `/home/lenovo/Git/new_world`
**Branch / HEAD:** `main` / `6a997755b235f5bd84590bc8d583b8cd8560973e`
**Status:** COMPLETE for the verified field-dynamics core; bounded for region/path/actuator/live-server mechanisms.
**Overall verdict:** **CONDITIONALLY_SUPPORTED.**

> This is the consolidating deliverable. It indexes and summarises the fifteen other required
> Phase 5 reports, states the final verdicts, and records the no-drift close-out. It does not
> introduce new experiments beyond those already reported and independently checked. Where a
> claim could not be verified, it is marked so rather than estimated.

---

## 1. Objective

Phase 5 had four mandates:

1. Audit the architectural fidelity of the reference simulator against production source.
2. Independently verify the simulator and its experiment artefacts.
3. Reconcile the Phase 4 evidence record against raw outputs.
4. Run seven pre-registered targeted investigations (F01, F12, F14, F11, F13, F05, F04) and
   assess cross-family coherence.

The phase answers one question:

> Can the UTD reference simulator be trusted for the claims made from it — and exactly which
> claims?

The answer is scoped: **yes for the coupled field-dynamics core and the exercised input
magnitudes; no or not-yet for region lifecycle composition, path/actuator composition, Fabric
event registration, real save-file I/O and world mutation.**

## 2. Scope and Constraints

### 2.1 In scope

- Production field dynamics: activation `A`, memory `M`, depth `D`, regional baseline `B`,
  structural resistance `S`, the stability gate, timers, clamps and the dynamic depth capacity.
- Production spatial transport and Moore-neighbourhood regional target.
- The reference runner, config application, state isolation, the measurement/CSV pipeline and
  determinism.
- The seven targeted families: 84 runs, 49 arms.
- The Phase 4 record: 153 runs, 61 arm groups.

### 2.2 Out of scope / not claimed

- Region lifecycle composition (merge/split/disappear/reform) inside the field runner.
- Path formation, path persistence in real saves, actuator decisions and world mutation.
- Fabric event registration and live dispatch in a running Minecraft server.
- Real save-file I/O, chunk loading/unloading, region ticketing.
- Any CLASS D mutation or ecology activation.

These are marked `PARTIAL` or `MISSING` in the fidelity matrix and are not used to support any
Phase 5 verdict.

### 2.3 Constraints honoured

- No production equation, default, threshold, gameplay behaviour or feedback strength was
  modified. No mechanism was added.
- No Minecraft server was launched; no CLASS D mutation; no ecology activation.
- No destructive Git operation, reset, clean, checkout, stash or `git add -A` was performed.
- All Phase 5 outputs are new files under `simulation_lab/reference/phase5/`; pre-existing Phase 5
  working artefacts were preserved, and promoted top-level reports are copies with headers/addenda
  while the sub-directory originals remain unchanged.
- No tolerance or acceptance criterion was relaxed after execution.
- Missing values were never converted to zero.

## 3. Deliverables

All sixteen required top-level reports exist and are non-empty.

| # | Report | Role | Verdict / status |
|---|---|---|---|
| 1 | `ARCHITECTURE_FIDELITY_AUDIT.md` | Source-level architecture audit | PARTIAL — core EXACT |
| 2 | `PRODUCTION_ORACLE_AUDIT.md` | Production-call oracle validity | PARTIAL — field core EXACT |
| 3 | `EXECUTION_ORCHESTRATION_AUDIT.md` | Runner order, state, isolation | PARTIAL — field orchestration EXACT |
| 4 | `MEASUREMENT_PROVENANCE_AUDIT.md` | Column-to-source and aggregates | EXACT for field variables; PARTIAL for aggregates/region |
| 5 | `FIDELITY_MATRIX.md` | Per-mechanism classification | Core EXACT; auxiliary PARTIAL; live MISSING |
| 6 | `INDEPENDENT_VERIFICATION_REPORT.md` | Fixtures + independent artefact checks | PASS |
| 7 | `PHASE_4_EVIDENCE_RECONCILIATION.md` | Phase 4 totals and corrections | CONDITIONAL_RESULT — totals confirmed |
| 8 | `F01_TARGETED_INVESTIGATION.md` | Gate reachability / `S` build | 10/10 PASS — SUPPORTED |
| 9 | `F04_TARGETED_INVESTIGATION.md` | Growth, saturation, erosion | CONDITIONALLY_SUPPORTED — G1 FAIL |
| 10 | `F05_TARGETED_INVESTIGATION.md` | Local coupling and boundaries | CONDITIONALLY_SUPPORTED — F4/F5 NOT_SUPPORTED |
| 11 | `F11_TARGETED_INVESTIGATION.md` | Zero-input fixed point | SUPPORTED |
| 12 | `F12_TARGETED_INVESTIGATION.md` | Bistability / loop | NOT_SUPPORTED for bistability |
| 13 | `F13_TARGETED_INVESTIGATION.md` | Transients and recovery | SUPPORTED |
| 14 | `F14_TARGETED_INVESTIGATION.md` | Parameter factor liveness | SUPPORTED for three factors |
| 15 | `CROSS_FAMILY_COHERENCE_REPORT.md` | Joint coherence | COHERENT within field core |
| 16 | `PHASE_5_FINAL_REPORT.md` | This consolidation | CONDITIONALLY_SUPPORTED |

Supporting artefacts (not counted among the sixteen):

- `analysis/TARGETED_EXPERIMENT_DESIGNS.md` — binding pre-registered criteria.
- `analysis/DEPENDENCY_ASSESSMENT.md` — per-family dependency on the fidelity matrix.
- `manifests/phase5_run_index.csv`, `execution_ledger.csv`, `run_matrix.csv`,
  `config_hashes.sha256`, `verification_artifacts.sha256`, `DRIFT_CHECK.txt`.
- `verification/independent_checks.py`, `.csv`, `.json`, `phase5_verification_rerun.log`.
- `runs/` (84 trajectories), `logs/`, `configs/`, `java/`, `build/`.
- `phase4_reconciliation/` (working copy, script and raw checks).

## 4. Provenance and Baseline

| Item | Value |
|---|---|
| Git branch / HEAD | `main` / `6a997755b235f5bd84590bc8d583b8cd8560973e` |
| Working tree at close | 251 porcelain entries (unchanged from baseline) |
| Root `build.gradle` SHA-256 | `f7529a013e337a14337186e584864496562aa9621041e668bf258d1e8cdb9e50` |
| Contract manifest SHA-256 | `2f1ce0ed639a0d921ca08792f447d4d7e5c3bc83ac5ce9d611c096ada5e58725` |
| Contract entries | 30 / 30 verified `OK` |
| Default parameter hash | `19c3e762c6807329891f37787b27dba0ca225f9fa139fe23f0073c575036ec97` |
| Phase 4 baseline manifest | `4b3e5be4085d8c827df968517787416d08e38a6ddd2c37f603b271690ac2b2a8` |
| Phase 5 runner | `phase5-runner-v1` |
| Cadence / `dt` | every 5 ticks / `0.25 s` |
| Run index | 84 rows + header; 84 executions, exit code 0 |
| Drift check | `NO DRIFT`; 0 non-deterministic replicate groups |

Every one of the 84 runs re-verifies the frozen contract before execution. Sixteen runs are
`CLASS_B` with declared parameter overrides; all other runs use production defaults and share the
single default parameter hash. No run is CLASS D.

## 5. Architecture and Fidelity Verdicts

### 5.1 What is EXACT

The following mechanisms are executed by production code inside the reference runner and matched
numerically by independent fixtures:

- Coupled `A/M/D/B/S` update (`SubstrateState`, `FieldDerivative`).
- Activation, memory, depth and structural-resistance equations.
- Depth dynamic capacity and hard clamp (`v2ClampMax = 4.0`).
- Transport (`SubstrateTransport`) and Moore-neighbourhood regional target (`RegionalBaseline`).
- Aspect contributions and modal integration (modal-disabled in the targeted families).
- Global tension aggregation at the sampled cadence.
- Parameter-override isolation and trajectory determinism.
- Contract enforcement (static SHA-256).

Maximum observed absolute difference across 11 fixtures: **`2.776e-17`** over 3,382 compared
values (1,042 cell values, 2,288 metrics, 52 final states). Determinism: repeated runs are
byte-identical in trajectory; only metadata timestamps differ.

### 5.2 What is PARTIAL

- Region formation/lifecycle: verified only in a separate Phase 3 harness (441 comparisons, 0
  failures), not composed with the field runner.
- Path decisions and persistence: Phase 3 harness evidence, not composed; real save files not
  used.
- Actuator decisions: Phase 3 decision fixtures; no world mutation.
- Event inputs: magnitudes for mining/forestry/combat/movement/aspects are production-executed,
  but not every pathway and not live dispatch.
- Orchestration and measurement: exact for the field subset; region/path columns are explicitly
  absent.
- Initialization/restoration: exact for state fields; no real save load.

### 5.3 What is MISSING

- Fabric event registration and live callback dispatch.
- Real `PersistentStateManager` save-file I/O.
- World mutation (blocks/entities).
- Production telemetry files in the oracle.
- Live chunk-boundary transport and region lifecycle in the runner.

**Consequence:** no Phase 5 verdict depends on a MISSING mechanism. Claims that would require one
are expressly excluded.

## 6. Phase 4 Evidence Reconciliation

The Phase 4 record was re-derived from raw manifests and analysis CSVs without reading its summary
verdicts first.

| Quantity | Reported | Recomputed | Agreement |
|---|---:|---:|---|
| Runs (149 standard + 4 fixture-suite) | 153 | 153 | exact |
| Arm groups | 61 | 61 | exact |
| CLASS A / A-baseline / B | 147 / 3 / 3 | 147 / 3 / 3 | exact |
| Acceptance rows | 56 | 56 | exact |
| PASS / FAIL / INCONCLUSIVE / NOT_TESTED | 40 / 2 / 10 / 4 | 40 / 2 / 10 / 4 | exact |
| Family verdicts PASS / CONDITIONAL / INCONCLUSIVE | 7 / 5 / 2 | 7 / 5 / 2 | exact |
| Determinism BYTE_IDENTICAL / SINGLE_RUN | 50 / 11 | 50 / 11 | exact |
| Baseline manifest | 19 files | 19/19 verify | exact |

Six interpretative inconsistencies were identified and corrected in the reconciliation report
without modifying any Phase 4 artefact:

1. **F04 canonical depth range** — reported range included the initial `0.20000`; the actual final
   range is `0.188987–0.193474`, mean `0.192103`.
2. **F09/F10 rows** — they are fixture-suite rows with a different schema, not standard trajectory
   runs.
3. **F09/F10 PASS scope** — the PASS is world-level aggregation/decision scope, not full
   composition.
4. **Provenance flag name** — an ambiguous flag label was clarified.
5. **F13 D half-life `2064.5 s`** — horizon-dependent; Phase 5's longer fit gives `1 448.44 s`.
6. **F01 gate timer `2.5 s`** — the dedicated gate arm reached `23.75 s`; Phase 5 pristine reached
   `2 330.5 s`.

No numerical, implementation or provenance failure was found in Phase 4. The totals are reliable;
several interpreted claims required the qualifications above.

## 7. Independent Verification

Independent verification was performed twice, from different directions.

### 7.1 Fixture re-execution

`Phase5Verification` was rebuilt from source and re-run on a freshly reconstructed classpath after
the artefacts were frozen:

```
CONTRACT OK entries=30 manifestSha256=2f1ce0ed…e58725
PASS V01 … V10
PHASE5 VERIFY SUMMARY: fixtures=11 status=PASS
```

Every per-fixture value is identical to the frozen log. The re-run wrote to a separate directory
and did not overwrite the frozen results.

### 7.2 Independent artefact checks

`verification/independent_checks.py` re-derived the following directly from disk:

| Check | Result |
|---|---|
| Trajectory SHA-256 for all 84 runs | 0 missing, 0 mismatched |
| Record count vs trajectory rows | 0 mismatched |
| CSV column width | 0 malformed |
| Missing region/path and pre-step derivative cells | correctly empty, never `0` |
| Determinism groups | 49 arms, 0 with multiple hashes |
| Contract hash uniformity | one value |
| Non-CLASS_B parameter hash | one value |
| CLASS separation | 16 CLASS_B with overrides, 68 without |
| Execution return codes | 84/84 zero |

### 7.3 Measurement nuance

`dS` is the production derivative evaluated **before** the state clamp, not the realised step
change. In `F01_gate_burst_blocked`, `S` is held at the lower clamp with `dS = −0.0071942` while
the realised `ΔS = 0.0`. The ledger identity therefore closes by construction on the derivative and
must not be read as evidence that clamped state change equals the derivative. This does not affect
F01's monotonicity claim, which uses realised `S`.

## 8. Targeted Family Verdicts

### 8.1 Summary

| Family | Question | Verdict | Evidence label |
|---|---|---|---|
| F01 | Is the stability gate reachable and does `S` build monotonically? | 10/10 PASS | **SUPPORTED** |
| F12 | Is there bistability / loop collapse? | F12-4 FAIL; single attractor | **NOT_SUPPORTED for bistability** |
| F14 | Are the parameter factors dynamically read and sign-consistent? | 7/7 PASS | **SUPPORTED** (3 factors) |
| F11 | Does a zero-input fixed point exist and is it stable? | 6/6 PASS | **SUPPORTED** |
| F13 | Are the early transients and long recovery explained? | 7/7 PASS | **SUPPORTED** |
| F05 | Does local Moore coupling behave as hypothesised at boundaries? | F1–F3, F6, F7 PASS; F4/F5 NOT_SUPPORTED | **CONDITIONALLY_SUPPORTED** |
| F04 | Growth, saturation and erosion over long horizons? | G1 FAIL; G2/G3 weak; G4 mislabeled; G5–G7 PASS | **CONDITIONALLY_SUPPORTED** |

No verdict was upgraded beyond its criteria. All failures are reported as failures.

### 8.2 F01 — gate reachability and monotone `S`

Pristine sub-threshold activity (`0.039` every 5 ticks) reached a gate timer of `2 330.5 s`, gate
`1.0`, cumulative build `0.529` and final `S = 0.99126`, with zero impulse/burst loss and zero
decreases. Burst-blocked (`0.080`) and zero-input controls never gated; centre-only 3×3 peaked at
`70.5 s`; symmetric 3×3 reached `1 200 s`. All four gate conditions held on all 480 qualifying
steps; the derivative ledger closes exactly. Five of five multi-replicate arms are byte-identical.

### 8.3 F12 — single attractor, slow loop transient

Both low and high forcing converge to a unique attractor from separated starts, and all holds are
quasi-stationary. The literal loop-collapse criterion F12-4 fails at **`5.29 %`** against a `1 %`
threshold. The hold covers ~4.1 depth half-lives, so a `2^-4.1 ≈ 5.6 %` residual is expected; the
observed residual decays with an implied `~1 403 s` half-life. This is a **horizon artefact of a
single attractor**, not bistability. The literal `FAIL` stands; the interpretation is `NOT_SUPPORTED
for bistability`.

### 8.4 F14 — three active factors, one inert parameter

`memoryFormationGain` / `memoryDecayRate`, `v3FieldDepthDecay` and `sBuildGain` / `sRecenterRate`
are read by executed derivatives, respond with the correct sign, place the baseline between the
low/high arms, and interact non-additively (`I = −7.35e-02`). CLASS separation is correct. The
declared Phase 4 parameter `v2ActivationDecay` is **never read** — it is declared, defaulted,
copied and assigned only. The criterion F14-1 cites a `FACTOR_READ_SITES.md` that does not exist;
the read paths were reproduced from source, so the criterion is marked PASS with a documentation
defect.

### 8.5 F11 — zero-input fixed point and slow drift

All state changes over the last 1,000 zero-input ticks are below `4.217e-10`; the per-1,000-tick
change norm falls monotonically from `4.617e-02` to `4.792e-10`; every perturbation decays below
`3.164e-07` with a non-increasing envelope. Sustained forcing is finite and classified as a
**quasi-fixed-point slow drift**, not a limit cycle or exact convergence. Three replicates are
byte-identical. This resolves Phase 4's `CONDITIONAL_RESULT`.

### 8.6 F13 — transient cause and full recovery

The early depth rise is organisation-led exposure; the pre-warm contrast is `1.420e-02` at
`25.75 s` versus `2.042e-02` at `45 s`. All M/D non-monotonicity is confined to the first 103
steps. The long arm recovers A/M/D/B to ≈1.0 with `r² = 0.9993–1.0`. Half-lives are:

| Mode | Half-life |
|---|---:|
| Activation `A` | `5.52 s` |
| Memory `M` | `450.34 s` |
| Depth `D` | `1 448.44 s` |
| Baseline `B` | `1 435.19 s` |

`S` is neutral in this family. The depth ledger check `E2 = 0.0` is a formula-consistency check,
not an independent parameter estimate. The activation half-life differs from Phase 4's `10.37 s`
because the fitted regime/window differs; it is not a single universal constant.

### 8.7 F05 — local coupling exact, two hypotheses reversed

The local Moore mechanism is confirmed: `B` alone does not move the target; centre and cardinal
neighbours rise; ordering is corner < cardinal < centre; the single-cell target equals its own
contribution to `2.776e-17`. But:

- **F4 NOT_SUPPORTED:** the truncated ring responds **38 % more strongly** (ratios `1.3810`
  target, `1.3673` `B`), the opposite of the pre-registered attenuation hypothesis.
- **F5 FAIL:** persisted-unloaded ring differs from the full grid by `4.764e-05` at step 400, cell
  `(3,3)`. This is a real frozen-ring stale-state effect, not a simulator defect.

### 8.8 F04 — erosion exact, saturation not demonstrated

The long-horizon family is the weakest evidence set in Phase 5.

- **Design deviation:** four arms pre-registered as 3×3 (`growth_long`, `growth_continuous`,
  `saturation_strong`, `erosion_long`) executed as **1×1**.
- **G1 FAIL:** `D` reaches `2.042594`, above the literal `depthMaximum = 2.0`, while remaining
  below the dynamic capacity `2.665176` and far below the hard clamp `4.0`.
- **G2/G3 weak:** G2's "steady" is a still-rising tail; the 1×1 post-peak window is one step, so
  monotonicity is near-vacuous.
- **G4 mislabeled:** the "strongest arm" is the arm that crossed `depthMaximum` (ratio `1.0213`),
  not the designated saturation arm, which reaches only `0.5643` of capacity.
- **G5 PASS:** erosion half-life `1 443.97 s`, `r² = 1.00000`, coherent with F13's `1 448.44 s`.
- **G6/G7 PASS:** corrected canonical range and byte-identical replicates.

Additionally, `growth_continuous` is dynamically identical to `saturation_strong` because
`0.0078 × 5 = 0.039` per integration step; they differ only at the terminal step. Saturation at
`≥ 0.90` of `depthMaximum` is therefore **NOT_SUPPORTED**.

## 9. Cross-Family Coherence

The seven families agree on the shared mechanisms:

1. **Slow depth/baseline mode `~1.40–1.45 ks`.** F04 erosion `1 443.97 s`, F13 recovery
   `1 448.44 s` (0.31 % apart), F12 implied `~1 403 s`.
2. **Memory mode `450 s`.** F13 `450.34 s` vs Phase 4 `451.02 s` (0.15 %).
3. **Activation mode regime-dependent `5.5–10.4 s`.** The only unresolved quantitative tension.
4. **Threshold-driven `S`.** Sub-threshold builds, above-threshold impulses/bursts clamp to zero,
   zero input recenters to `0.5`.
5. **Unique forced attractors.** F12's two-start convergence and F11's zero-input fixed point are
   mutually consistent; the high attractor's `S = 0` is the damage regime, not a second branch.
6. **One spatial operator explains apparent contradictions.** Suppression of a local build
   (F01/F04) and amplification of a local target when neighbours are omitted (F05) are different
   boundary conditions of the same production operator.
7. **No arm approaches the hard clamp `v2ClampMax = 4.0`.** The only bound crossing is the `1×1`
   growth arm over the base `depthMaximum`.

Every disagreement is attributed: F04 design/provenance defect, F05 reversed hypothesis, F12
horizon artefact, F13 regime difference, F14 missing evidence file. None requires a production
change.

**Cross-family verdict: COHERENT within the verified field core; CONDITIONALLY_SUPPORTED overall.**

## 10. Consolidated Findings

1. **The field-dynamics core is exact.** Production and reference agree to `2.776e-17`; the runner
   executes production code rather than a reimplementation of the core equations.
2. **The experiment pipeline is trustworthy.** All 84 trajectories, record counts, hashes,
   missing-value semantics, class separation and exit codes re-verify independently.
3. **Phase 4's totals are reliable, but six interpretative claims needed correction.** No Phase 4
   artefact was modified.
4. **F01 is fully supported.** The gate is reachable, the build is monotone and the ledger closes.
5. **F11 and F13 are fully supported.** The system has a stable zero-input fixed point and
   transient-driven early behaviour with full multi-mode recovery.
6. **F12 is not bistable.** The loop residual is the expected slow transient of one attractor.
7. **F14 confirms three active factors and exposes one inert parameter.** `v2ActivationDecay` is
   dead code on the exercised path, and the cited evidence file is missing.
8. **F05's boundary hypothesis is reversed and persisted-unloaded is not equivalent.** Both are
   real production consequences, not defects.
9. **F04 is the largest evidence weakness.** The 1×1 deviation and the G2/G3/G4 wording defects
   prevent a saturation claim; erosion and the corrected canonical range remain sound.
10. **The simulator is not a production server emulator.** Region lifecycle composition, paths,
    actuators, Fabric events, real saves and world mutation are not verified here and are not
    claimed.
11. **The activation time constant is not universal.** It must be quoted with its regime.
12. **No production change is justified by Phase 5.** Every anomaly is a design, horizon, regime,
    documentation or analysis issue.

## 11. Limitations

- The architecture is verified only for the mechanisms actually composed in the field runner.
- Phase 3 region/path/actuator evidence comes from separate harnesses and does not compose with
  the field runner. Treating "PARTIAL" mechanisms as verified in a composed system would be
  unsupported.
- Fixtures cannot certify unexercised regimes (extreme values, long-horizon drift at other
  cadences, live chunk boundaries).
- F04's 1×1 arms cannot support spatial conclusions.
- F14 is a factor-liveness screen, not a response-curve or multi-replicate factorial.
- F12's conclusion depends on a horizon long enough to separate transient from attractor; the
  literal criterion is retained rather than relaxed.
- The cross-family comparison uses recorded results, not one joint re-run.
- The activation time-scale tension is characterised, not resolved.
- No live-server, save-file or region-lifecycle claim is made.

## 12. Close-Out and No-Drift Statement

At the close of Phase 5 the repository state was re-checked:

| Item | Close-out value | Baseline | Drift |
|---|---|---|---|
| Branch | `main` | `main` | none |
| HEAD | `6a997755b235f5bd84590bc8d583b8cd8560973e` | same | none |
| Porcelain entries | 251 | 251 | none |
| Root `build.gradle` | `f7529a01…b9e50` | same | none |
| Contract manifest | `2f1ce0ed…e58725` | same | none |
| Contract files | 30/30 `OK` | 30/30 | none |
| Phase 5 run determinism | 0 differing replicate groups | — | none |

`manifests/DRIFT_CHECK.txt` records `PROBLEMS: none` and `VERDICT: NO DRIFT`.

No production source, default, threshold, equation, Phase 1–4 artefact or user file was modified.
The only new content is under `simulation_lab/reference/phase5/`.

## 13. Final Verdict

**CONDITIONALLY_SUPPORTED.**

The UTD reference simulator is an architecturally faithful and independently verified execution
oracle for the coupled field-dynamics core (`A/M/D/B/S`, transport, regional target, gate, clamps,
capacity) and for the input magnitudes exercised by F01–F14. Its experiment pipeline is
reproducible and its Phase 4 totals are confirmed.

It is **not** verified for region lifecycle composition, path/actuator composition, Fabric event
registration, real save-file I/O or world mutation, and no Phase 5 claim depends on those
mechanisms.

Within the verified core, seven targeted investigations form a coherent account of the production
dynamics. Four families are fully supported (F01, F11, F13, F14 for three factors); two are
conditionally supported with real negative results or design defects (F05, F04); one is explicitly
not supported for its bistability hypothesis (F12). None of these outcomes justifies a production
change.

## 14. Outstanding Dependencies

1. A true 3×3 F04 growth/saturation sweep to close the largest design gap and test saturation
   below `depthMaximum`.
2. A multi-replicate F14 factorial and response-curve sweep.
3. A resolved activation time-scale experiment across regimes.
4. Composition tests for region lifecycle, paths and actuators with the field runner.
5. Live-server verification of events, saves and world mutation (CLASS D; not authorised here).
