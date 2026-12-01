# F04 — Depth growth, overshoot, saturation and erosion

**Phase 5 targeted family report.** Resolves the Phase 4 F04 concerns: the growth non-monotonicity
(`FAIL`), the saturation `INCONCLUSIVE`, and the canonical depth range that conflated initial and
final values. Production defaults, equations and the frozen contract were not modified.

## 1. Objective

Phase 4 observed a reproducible depth overshoot under sustained exposure, but the reported
"steady state" was a short-horizon mean, the nominal depth maximum was never shown to be reachable,
and the canonical spatial range quoted `0.20000` (the uniform initial value) as a final value.
The Phase 5 questions are:

> Is the overshoot a finite transient that settles? Is the production depth ceiling reachable at
> all, and under which mechanism? Is the erosion time constant reproducible?

A separate provenance question is whether the Phase 4 canonical range can be recomputed from the
raw final-step values.

## 2. Scope

- Family `F04_field_depth_dynamics`; six arms, eleven runs, all `CLASS_A`.
- **Pre-registered geometry:** `F04_growth_long`, `F04_growth_continuous`, `F04_saturation_strong`
  and `F04_erosion_long` were specified as **3×3 all-loaded** grids in
  `analysis/TARGETED_EXPERIMENT_DESIGNS.md` §7.
- **Executed geometry:** those four arms were executed as **1×1** grids; only `F04_growth_grid`
  and `F04_zero_input` are 3×3. This is an undeclared design deviation and is reported as a
  finding, not silently corrected.
- **Out of scope:** region lifecycle, paths, actuators, live events, save-file I/O, world
  mutation. No parameter override was used.

## 3. Source and Configuration Provenance

| Item | Value |
|---|---|
| Repository / branch / HEAD | `/home/lenovo/Git/new_world` / `main` / `6a997755b235f5bd84590bc8d583b8cd8560973e` |
| Contract | `2f1ce0ed639a0d921ca08792f447d4d7e5c3bc83ac5ce9d611c096ada5e58725` (30 entries) |
| Default parameter hash | `19c3e762c6807329891f37787b27dba0ca225f9fa139fe23f0073c575036ec97` (110 parameters) |
| Runner / class | `phase5-runner-v1` / `CLASS_A` |
| Configs | `phase5/configs/F04/` |
| Runs | `phase5/runs/F04/<arm>/rep<n>/` |
| Analysis | `phase5/analysis/F04/` |
| Run index / drift | `phase5/manifests/phase5_run_index.csv` / `DRIFT_CHECK.txt` (`NO DRIFT`) |

Production read paths exercised: `SubstrateState.applyUnifiedFieldStep` (exposure low-pass, clamps),
`FieldDerivative.computeUnified` (depth ledger, dynamic capacity, erosion, diffusion). The hard
state clamp is `clamp(prevD + dD, 0.0, v2ClampMax = 4.0)`; `depthMaximum = 2.0` is a **growth
capacity parameter**, not a state clamp.

## 4. Method

- `F04_growth_long`: 1×1 (pre-registered 3×3), `MINING_STONE` every 5 ticks from tick 10 to 47 990,
  48 000 ticks (2 400 s), 3 reps.
- `F04_growth_continuous`: 1×1 (pre-registered 3×3), `CUSTOM 0.0078` every tick, 48 000 ticks, 1 rep.
- `F04_saturation_strong`: 1×1 (pre-registered 3×3), `CUSTOM 0.039` every 5 ticks, 48 000 ticks, 2 reps.
- `F04_erosion_long`: 1×1 (pre-registered 3×3), initial `D = 1.9`, zero input, 240 000 ticks
  (12 000 s), 1 rep.
- `F04_growth_grid`: 3×3 all loaded, `MINING_STONE` every 5 ticks, 24 000 ticks (1 200 s), 2 reps.
- `F04_zero_input`: 3×3 all loaded, initial `D = 0.2`, zero input, 24 000 ticks, 2 reps.

"Steady" is the mean over the last 10 % of the horizon. Overshoot is `(peak − steady) / steady`.
Settling is the first time `|D − steady| ≤ 0.02 × steady`. Post-peak monotonicity counts increases
greater than `1e-12` after the global peak. Saturation ratio is `maxD / depthMaximum`. Erosion
half-life is a log-linear fit over records with `D > 1e-9`.

## 5. Actual Execution Evidence

All eleven runs returned code 0 and passed the internal contract check. The multi-replicate arms
are byte-identical.

| Arm | Reps | Trajectory SHA-256 (first 12) | Byte-identical |
|---|---:|---|---|
| `F04_growth_long` | 3 | `d873b49bf456` | yes |
| `F04_growth_grid` | 2 | `71ebd6f4b038` | yes |
| `F04_saturation_strong` | 2 | `1c70539c2f08` | yes |
| `F04_zero_input` | 2 | `b0c41d20926e` | yes |
| `F04_growth_continuous` | 1 | n/a | n/a |
| `F04_erosion_long` | 1 | n/a | n/a |

## 6. Quantitative Results

### 6.1 Growth, overshoot and capacity

| Quantity | `growth_long` (1×1) | `saturation_strong` (1×1) | `growth_grid` (3×3) |
|---|---:|---:|---:|
| Peak `D` | **2.042594** (step 9 599, t = 2 399.75 s) | 1.128524 | 0.016396 at 78.75 s |
| Final `D` | 2.042592 | 1.128524 | 0.007534 |
| Last-10 % mean ("steady") | 2.038130 | — | — |
| Overshoot fraction | `2.190e-03` | — | — |
| Settling time | 1 735.5 s | — | — |
| Tail drift | `2.189e-03` | — | — |
| Post-peak increases | 0 (one decreasing step remains) | — | 0 |
| `maxD / depthMaximum = 2.0` | **1.0213** | 0.5643 | 0.0082 |
| Dynamic capacity `2.0 + M/(1+M)` | 2.665176 (end) | 2.628312 (end) | 2.138945 (at peak) |
| `maxD / dynamic capacity` | 0.7664 | 0.4294 | 0.00767 |

The growth arm peaks at the **penultimate** record (step 9 599 of 9 600); the final record is one
step lower. The post-peak window therefore contains a single decreasing transition, so the
"post-peak monotonicity" criterion is effectively vacuous for the 1×1 arm. The 3×3 arm is the only
one that shows a genuine peak-and-decline over a long window (peak at 78.75 s, final `0.007534`).

### 6.2 Continuous versus impulsive forcing

`F04_growth_continuous` and `F04_saturation_strong` are dynamically near-identical because the
runner accumulates scheduled impulses between integration steps: `0.0078 × 5 = 0.039` per step,
exactly the `saturation_strong` per-step impulse. They agree to `0.0` through step 9 599; the only
difference is the terminal step (`external_input 0.0312` vs `0.0`), giving a maximum state
difference of `6.483e-03` in `A` at step 9 600. The "continuous vs impulsive" contrast therefore
does not test a distinct forcing regime.

### 6.3 Erosion and spatial range

| Quantity | Value |
|---|---:|
| Erosion half-life | **1 443.97 s** |
| Fit `r²` | 1.00000 |
| Fit points | 48 001 |
| Final `D` after 12 000 s | 0.005985 |
| Phase 4 canonical final range | **0.188987 – 0.193474** |
| Canonical final mean | 0.192103 |
| Canonical initial value | 0.20000 |

The Phase 4 `0.20000` was the uniform initial depth. The corrected final spatial range is
`0.188987–0.193474`, mean `0.192103`.

### 6.4 Acceptance criteria (literal)

| # | Pre-registered criterion | Observed | Verdict |
|---|---|---|---|
| G1 | `D ∈ [0, depthMaximum = 2.0]` at every record | max 2.042594; literal bound **false**; dynamic capacity bound true (`2.665176`) | **FAIL** |
| G2 | Overshoot and settling of sustained growth | peak 2.042594, steady 2.038130, overshoot `2.190e-03`, settle 1 735.5 s, tail drift `2.189e-03` | PASS (weak) |
| G3 | Post-peak monotonicity (zero increases > `1e-12`) | 1×1 peak at step 9 599; only one post-peak step remains; 3×3 post-peak increases 0 | PASS (near-vacuous for 1×1) |
| G4 | Saturation reachable at `≥ 0.90` of `depthMaximum` (strongest arm) | strongest ratio 1.0213; designated `CUSTOM 0.039` ratio 0.5643 | PASS (mislabeled) |
| G5 | Erosion half-life with `r² ≥ 0.99` | 1 443.97 s, `r² = 1.00000` | PASS |
| G6 | Canonical final depth range corrected | `0.188987–0.193474`, mean 0.192103, initial 0.20000 | PASS |
| G7 | Multi-replicate arms byte-identical | 4/4 multi-rep arms | PASS |

## 7. Findings

1. **The pre-registered 3×3 geometry was not executed for four arms.** `growth_long`,
   `growth_continuous`, `saturation_strong` and `erosion_long` ran as 1×1. This removes transport
   and spatial dilution from the growth/saturation comparison and makes the 1×1 and 3×3 results
   non-comparable. The deviation is undeclared in the analysis output.
2. **G1 fails literally but the production state is bounded.** `D = 2.042594 > depthMaximum = 2.0`
   because `depthMaximum` is the base of the **dynamic** capacity `2.0 + M/(1+M) = 2.665176`, and
   the hard clamp is `v2ClampMax = 4.0`. The depth ledger's `growthFactor = max(0, 1 − D/dynamicDmax)`
   stops positive growth at the capacity but never clamps existing `D` downward. The criterion
   wording was wrong; the simulator did not violate a production bound. G1 is nonetheless reported
   `FAIL` as pre-registered.
3. **G2's "steady" is not a plateau.** The last-10 % mean is taken over a still-rising series; the
   peak is at the penultimate step and the tail drift is only `0.219 %` because the series changes
   slowly, not because it has settled. G2 passes the literal drift threshold but does not
   demonstrate settling.
4. **G3 is effectively vacuous for the 1×1 arm.** The global peak is one step before the end, so
   there is only one post-peak transition. The genuine peak-and-decline appears only in the 3×3
   `growth_grid` arm, where the peak at 78.75 s is followed by a monotone decline.
5. **G4 conflates crossing the nominal maximum with saturating at it.** The "strongest arm"
   (`growth_long`, `MINING_STONE`) reaches ratio 1.0213 — i.e. it crosses `depthMaximum` and is the
   same arm that fails G1. The designated saturation arm (`CUSTOM 0.039`) reaches only **0.5643**
   of `depthMaximum`. Saturation at `≥ 0.90` is therefore **not demonstrated**; the G4 `PASS` rests
   on an arm that overshoots the nominal value rather than saturating below it.
6. **The 1×1 growth arm is only at 76.6 % of its dynamic capacity at the peak.** It has not
   saturated; it has merely crossed the base capacity. A longer horizon or higher `M` would be
   needed to approach the dynamic ceiling.
7. **The 3×3 arm cannot saturate within 1 200 s.** Spatial spreading keeps the peak at
   `0.0164` (0.8 % of `depthMaximum`); its tail half-life is `4 002.7 s`, far slower than the 1×1
   erosion. The spatial operator is the dominant limiter, which is exactly the mechanism the
   pre-registered 3×3 arms were meant to expose.
8. **The erosion time constant is well determined and coherent.** `1 443.97 s` with `r² = 1.0` from
   a `D = 1.9` start. F13 independently obtains `1 448.44 s` from a `D = 0.4` start; the two agree
   to 0.3 %.
9. **The Phase 4 range correction is confirmed.** The final spatial range is
   `0.188987–0.193474`, mean `0.192103`; `0.20000` was the initial value.

## 8. Limitations

- Four arms are 1×1, not the pre-registered 3×3; no spatial claim can be attached to them.
- The growth horizon is 2 400 s and the arm is still growing at the end; the "settling" result is
  horizon-limited.
- `MINING_STONE` and `CUSTOM 0.039` are different input types, so the strongest-arm comparison is
  not single-variable.
- The 3×3 arm is only 1 200 s; its `4 002.7 s` tail fit is itself horizon-limited.
- Saturation above `0.90` of `depthMaximum` was not demonstrated under either designated arm.

## 9. Verdict

**CONDITIONALLY_SUPPORTED.**

- **Growth/overshoot transient:** SUPPORTED only in the weak sense that the 3×3 arm peaks and
  declines; the 1×1 "overshoot" is `0.219 %` and has no meaningful post-peak window.
- **Erosion half-life:** SUPPORTED (`1 443.97 s`, `r² = 1.0`), coherent with F13.
- **Saturation at `≥ 0.90` of `depthMaximum`:** NOT_SUPPORTED. The designated saturation arm
  reaches `0.5643`; the only `≥ 0.90` ratio comes from an arm that crosses the nominal maximum
  (G1 failure).
- **Bound-edness:** the state is bounded by `v2ClampMax = 4.0` and the dynamic capacity; G1's literal
  `FAIL` is a criterion-wording defect, not an unbounded production ledger.
- **Design fidelity:** the 1×1-vs-3×3 deviation is an `INVALID_EXPERIMENT` element for any spatial
  claim from those four arms.

## 10. Outstanding Dependencies

- A true 3×3 saturation sweep (as pre-registered) is still needed to test spatial saturation.
- A longer 1×1 hold is needed to decide whether `D` approaches the dynamic capacity.
- A single-variable comparison of `MINING_STONE` versus `CUSTOM` is needed to separate input type
  from input magnitude.
- Any claim about region/path/actuator coupling remains outside the verified field core.
