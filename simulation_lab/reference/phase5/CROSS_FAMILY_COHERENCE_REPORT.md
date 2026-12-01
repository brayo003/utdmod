# Cross-Family Coherence Report — Phase 5

## 1. Objective

Reconcile the seven targeted Phase 5 families (F01, F12, F14, F11, F13, F05, F04), the Phase 4
evidence record and the architecture audits into a single coherent account. The report asks:

> Do the families agree on the mechanisms, time constants, thresholds and equilibria they share?
> Where they disagree, is the disagreement a real result, a design deviation, a horizon artefact,
> or an analysis mislabel?

The report does not re-run experiments. It compares the recorded results and the independent
verification.

## 2. Scope

- Seven targeted families; 84 runs, 49 arms.
- Phase 4 record (153 runs) as reconciled in `PHASE_4_EVIDENCE_RECONCILIATION.md`.
- The field-dynamics core classified `EXACT` in `FIDELITY_MATRIX.md`.
- Region lifecycle, paths, actuators, live events, save-file I/O and world mutation are explicitly
  excluded; no cross-family claim depends on them.

## 3. Source and Configuration Provenance

| Item | Value |
|---|---|
| Repository / branch / HEAD | `/home/lenovo/Git/new_world` / `main` / `6a997755b235f5bd84590bc8d583b8cd8560973e` |
| Contract | `2f1ce0ed639a0d921ca08792f447d4d7e5c3bc83ac5ce9d611c096ada5e58725` (30/30 files verified) |
| Default parameter hash | `19c3e762c6807329891f37787b27dba0ca225f9fa139fe23f0073c575036ec97` (110 parameters) |
| Phase 5 run index | 84/84 trajectories re-hashed; 49 arm groups; 0 non-deterministic |
| Independent verification | 11/11 fixtures PASS; max abs `2.776e-17` |
| Drift | `NO DRIFT` at close; 251 porcelain entries |

All families use the same runner, cadence (5 ticks), `dt = 0.25 s`, modal-disabled configuration
and the frozen contract. F14 is the only family with parameter overrides, all declared `CLASS_B`.

## 4. Method

1. Extract every shared quantity (time constants, thresholds, fixed points, capacity, spatial
   effects) from the family reports and the analysis JSON.
2. Compare quantities that are measured independently by more than one family.
3. Check that the direction and magnitude of each shared mechanism is consistent with the
   production source (`SubstrateState`, `FieldDerivative`, `RegionalBaseline`).
4. Attribute every disagreement to one of: real result, design deviation, horizon artefact,
   analysis mislabel, or provenance defect.
5. Re-check the Phase 4 reconciliation corrections against the Phase 5 results.

## 5. Actual Execution Evidence

Family verdicts and the evidence label used in this report:

| Family | Phase 4 verdict | Phase 5 verdict | Evidence label | Key result |
|---|---|---|---|---|
| F01 | CONDITIONAL_RESULT | 10/10 criteria PASS | **SUPPORTED** | Gate reachable under `0.039`; `S` builds monotonically |
| F12 | INCONCLUSIVE | F12-4 literal FAIL | **SUPPORTED for slow transient / NOT_SUPPORTED for bistability** | Single forced attractor; loop residual `5.29 %` |
| F14 | INCONCLUSIVE | 7/7 criteria PASS | **SUPPORTED** (three active factors) | Correct signs; non-additive interaction |
| F11 | CONDITIONAL_RESULT | 6/6 criteria PASS | **SUPPORTED** | Zero-input fixed point; slow drift under forcing |
| F13 | CONDITIONAL_RESULT | 7/7 criteria PASS | **SUPPORTED** | Early transient explained; full recovery |
| F05 | CONDITIONAL_RESULT | F4 NOT_SUPPORTED, F5 FAIL | **CONDITIONALLY_SUPPORTED** | Local coupling exact; boundary hypothesis reversed |
| F04 | CONDITIONAL_RESULT | G1 FAIL, G4 PASS (mislabel) | **CONDITIONALLY_SUPPORTED** | Erosion exact; saturation not demonstrated |

## 6. Quantitative Coherence

### 6.1 Slow-mode time constants

| Quantity | Source | Value | Agreement |
|---|---|---:|---|
| Depth erosion half-life | F04 `erosion_long` (D 1.9 → 0) | 1 443.97 s | — |
| Depth recovery half-life | F13 `long_recovery` (D 0.4 → 0) | 1 448.44 s | **0.31 %** vs F04 |
| Depth return residual | F12 loop hold 3 | implied 1 403 s | **3.1 %** vs F13 |
| Baseline half-life | F13 `long_recovery` | 1 435.19 s | **0.9 %** vs D |
| Memory half-life | F13 `long_recovery` | 450.34 s | 0.15 % vs Phase 4 F03 (451.02 s) |
| Activation half-life | F13 `long_recovery` | 5.52 s | **46.8 % lower** than Phase 4 F02 (10.37 s) |

The depth/baseline slow mode is coherent across three independent families at
`1 403–1 448 s`. The memory mode is coherent with Phase 4 at `450 s`. The activation mode is the
one genuine time-scale tension (see §7.4).

### 6.2 Structural resistance across input regimes

| Regime | Input | `S` outcome | Consistent with |
|---|---|---|---|
| F01 pristine | `0.039` every 5 ticks | builds from 0.5 to **0.99126** | `0.039 < 0.040` burst and `< 0.060` impulse |
| F01 burst-blocked | `0.080` every 5 ticks | driven to **0.0** | `0.080 > 0.060` impulse and `> 0.040` burst |
| F12 high level | `0.10` every 10 ticks | **0.0** | damage regime |
| F13 zero input | none | **0.5** (neutral) | passive recenter |
| F13 with `WALK` | every tick | **0.5** | below damage threshold |
| F12 low level | `0.02` every 10 ticks | **0.5** | sub-threshold |

All six outcomes are the production thresholds doing exactly what the source says: sub-threshold
activity plus the stability gate builds `S`; above-threshold impulses/bursts drive it to the lower
clamp; no input recenters to `sNeutral = 0.5`. There is no cross-family contradiction.

### 6.3 Equilibrium and forced attractors

| Arm | A | M | D | B | S |
|---|---:|---:|---:|---:|---:|
| F11 zero-input fixed point | 0 | 0 | 0 | 0 | 0.5 |
| F13 long recovery end | ≈0 | ≈0 | ≈0 | ≈0 | 0.5 |
| F12 low attractor | 0.0751 | 1.1017 | 0.8456 | 0.6793 | 0.5 |
| F12 high attractor | 0.4374 | 1.9401 | 1.7086 | 0.9998 | 0.0 |

The zero-input fixed point is the same in F11 and F13. The forced attractors are forcing-dependent
and converge from widely separated starts (F12), so there is no evidence of multiple attractors at
a fixed forcing. The high attractor's `S = 0` is the damage regime, not a second branch.

### 6.4 Depth capacity

| Arm | Peak D | Dynamic capacity | `D / capacity` |
|---|---:|---:|---:|
| F04 growth_long (1×1, `MINING_STONE`) | 2.042594 | 2.665176 | 0.766 |
| F04 saturation_strong (1×1, `CUSTOM 0.039`) | 1.128524 | 2.628312 | 0.429 |
| F12 high attractor (1×1, `0.10`) | 1.7086 | — | — |
| F04 growth_grid (3×3) | 0.016396 | 2.138945 | 0.0077 |
| F04 erosion_long (1×1, D 1.9 → 0) | 1.900 | — | — |

No arm approaches the hard clamp `v2ClampMax = 4.0`. The 1×1 growth arm crosses the *base*
`depthMaximum = 2.0` but remains below the *dynamic* capacity; the 3×3 arm is two orders of
magnitude lower because transport spreads the depth. The F04 G1 `FAIL` is a criterion-wording
artefact, and "saturation" is not reached in any designated arm.

### 6.5 Spatial coupling

| Comparison | Result | Interpretation |
|---|---|---|
| F01 1×1 pristine vs 3×3 symmetric | timer 2 330.5 s vs 1 200 s; same centre state to `5.1e-15` | no gradient → spatial operator is a no-op |
| F01 3×3 symmetric vs 3×3 centre-only | gate 1.0 vs 0.0; timer 1 200 s vs 70.5 s | centre-only drive loses `D` to the spatial operator |
| F04 1×1 growth vs 3×3 growth | peak 2.0426 vs 0.0164 | spatial spreading suppresses local depth |
| F05 full 5×5 vs central 3×3 | boundary response **38 % stronger** in the truncated ring | omission semantics give the centre more weight |

The four spatial results are consistent with one mechanism: the production spatial operator
(transport/Laplacian) redistributes state and can either suppress a local build (F04/F01
centre-only) or amplify a local target when neighbours are omitted (F05). They are not
contradictory; they exercise different boundary conditions.

### 6.6 Parameter factors

F14's three active factors are exactly the parameters used by the other families:
`memoryFormationGain`/`memoryDecayRate` shape F13's memory recovery; `v3FieldDepthDecay` shapes
F04/F13's depth decay; `sBuildGain`/`sRecenterRate` shape F01's `S` build; `baselineRegionalPullRate`
shapes F05. F14 confirms they are dynamically read and sign-consistent. `v2ActivationDecay` is the
only declared-in-Phase-4 parameter that is inert.

## 7. Cross-Family Disagreements and Corrections

### 7.1 F04: design deviation and analysis mislabels (provenance defect)

Four F04 arms (`growth_long`, `growth_continuous`, `saturation_strong`, `erosion_long`) were
pre-registered as 3×3 but executed as 1×1. Consequences:

- the growth/saturation comparison is not spatial;
- the `growth_continuous` arm is dynamically identical to `saturation_strong` because
  `0.0078 × 5 = 0.039` per integration step (they differ only at the terminal step);
- G2's "steady" is the last-10 % mean of a still-rising series;
- G3's 1×1 post-peak window is one step;
- G4's "strongest arm" crosses `depthMaximum` (the G1 failure) rather than saturating below it,
  while the designated saturation arm reaches only `0.5643`.

These are analysis/provenance defects, not production failures. The erosion result (`1 443.97 s`,
`r² = 1.0`) is unaffected and coherent with F13.

### 7.2 F05: two pre-registered directions did not hold (real results)

F4 (boundary attenuation) reversed: the ring responds `38 %` more strongly. F5 (persisted-unloaded
equivalence) failed by `4.76e-05`. Both are production-correct consequences of omission semantics
and frozen unloaded state; they are reported as `NOT_SUPPORTED`, not as simulator defects.

### 7.3 F12: literal loop-collapse failure (horizon artefact)

F12-4 fails at `5.29 %` against a `1 %` threshold. A 6 000 s hold covers ~4.1 depth half-lives, so
a single-attractor residual of `2^-4.1 = 5.6 %` is expected. The observed `5.29 %` matches that
expectation, and the residual decays with a `1 403 s` half-life. The literal criterion is reported
`FAIL`; the interpretation is a slow transient, not bistability.

### 7.4 F13: activation half-life differs from Phase 4 (regime effect)

Phase 4 F02 reported `10.37 s`; F13 reports `5.52 s` over the first 636 points of a long recovery.
The two are not the same experiment (different initial state and fit window), so the difference is
a regime/definition effect rather than a contradiction. It does mean "the activation half-life" is
not a single universal number and must be quoted with its regime.

### 7.5 Phase 4 reconciliation corrections

| Phase 4 statement | Correction | Source |
|---|---|---|
| F04 canonical final range includes `0.20000` | final range `0.188987–0.193474`, mean `0.192103`; `0.20000` is initial | reconciliation §8.2; F04 G6 |
| F09/F10 rows are standard trajectory runs | they are fixture-suite rows with a different schema | reconciliation §8.3 |
| F09/F10 PASS is world-level | PASS is scoped to headless aggregation/decision layers | reconciliation §8.4 |
| F13 accepted D half-life `2064.5 s` | horizon-dependent; Phase 5 long fit `1 448.44 s`; Phase 4 long arm was only 1 200 s | reconciliation §8.6; F13 E5 |
| F01 canonical timer peaks at `2.5 s` | dedicated gate arm reached `23.75 s`; Phase 5 pristine reached `2 330.5 s` | reconciliation §8.7; F01 |

The corrections are consistent with the Phase 5 results and do not alter any Phase 4 artifact.

## 8. Acceptance Criteria

For this coherence report:

- Every shared quantity measured by more than one family must be compared.
- Every disagreement must be attributed to a named cause.
- No family result may be upgraded beyond its evidence label.
- Phase 4 corrections must be cited, not silently applied.
- No production or Phase 4 artifact may be modified.

All criteria are met.

## 9. Findings

1. **The field-dynamics core is coherent.** Seven families, 84 runs and 49 arms agree on the
   coupled A/M/D/B/S mechanisms, the `S` thresholds, the fixed point and the depth capacity.
2. **The depth slow mode is robustly `1.40–1.45 ks`.** F04, F13 and F12 agree within `3.1 %`; the
   memory mode is `450 s`; the activation mode is `5.5–10.4 s` depending on regime.
3. **The `S` behaviour is threshold-driven and consistent.** Sub-threshold drive builds, damage
   clamps to zero, no input recenters to `0.5`.
4. **The forced attractors are unique at fixed forcing.** F12's two-start convergence and F11's
   zero-input fixed point are mutually consistent.
5. **The spatial operator explains the apparent contradictions.** F01 and F04 show suppression of
   a local build; F05 shows amplification of a local target when neighbours are omitted. These are
   different boundary conditions of the same production operator.
6. **F04 has the largest provenance defect.** The 1×1-vs-3×3 deviation and the G2/G3/G4 wording
   issues weaken the saturation claim; the erosion and canonical-range results remain sound.
7. **F05's two negative results are real.** The boundary hypothesis reverses and persisted-unloaded
   is not dynamically equivalent to loaded.
8. **F12's literal failure is explained by the horizon.** It is a slow transient of one attractor.
9. **F14 documents the active parameter set, but its evidence file is missing.** The source read
   paths are reproducible; `FACTOR_READ_SITES.md` is not present.
10. **No cross-family contradiction requires a production change.** Every disagreement is a
    design, horizon, regime or documentation issue.

## 10. Limitations

- The comparison is across recorded results, not a single joint re-run.
- The families use different horizons and geometries; only the shared 1×1/5×5 mechanisms are
  directly comparable.
- The activation time-scale tension is not resolved, only characterised.
- No family composes region lifecycle, paths, actuators or live events, so cross-family coherence
  cannot extend to those layers.
- F04's 1×1 arms cannot support spatial claims.

## 11. Verdict

**COHERENT within the verified field core; CONDITIONALLY_SUPPORTED overall.**

The seven families form a consistent picture of the production field dynamics: a stable zero-input
fixed point, unique forced attractors, a `~1.44 ks` depth/baseline slow mode, a `450 s` memory
mode, a `5–10 s` activation mode, threshold-driven `S`, and a dynamic depth capacity that is not
saturated in any designated arm. The disagreements are attributable to a design deviation (F04),
a reversed hypothesis (F05), a horizon artefact (F12), a regime difference (F13 activation), and a
missing evidence file (F14), not to an internal contradiction in the production simulator.

## 12. Outstanding Dependencies

- A true 3×3 F04 saturation sweep would close the largest design gap.
- A multi-replicate F14 factorial and a response-curve sweep would strengthen the parameter claim.
- A resolved activation time-scale experiment would remove the last quantitative tension.
- Region/path/actuator composition remains outside the verified core and is not claimed here.
