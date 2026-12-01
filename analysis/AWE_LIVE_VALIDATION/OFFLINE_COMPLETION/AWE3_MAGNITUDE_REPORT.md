# WP4 — AWE-3 Coupled vs Uncoupled Magnitude

**Question:** when the AWE-3 endogenous M/D forcing is enabled, how large is its effect at low,
developing and high ecological maturity, and does it change any threshold decision?
**Method:** paired deterministic substrate runs. The coupled and uncoupled runs are identical in
parameters, initial state, external pulse, disturbance and step count. The **only** difference is
the `EndogenousSource` passed to `SubstrateState.integrateCopy`. The optional S-gain channel is
disabled so this experiment isolates M/D coupling. No equation or coefficient was changed.

## 1. Setup

| Item | Value |
|---|---|
| Integration step | `INTEGRATION_DT_SECONDS = 0.25 s` |
| Initial state | A=0.10, M=0.25, D=0.05, B=0.20, S=0.30 |
| Phase 1 | 4,000 steps (1,000 s); external input 0.03 for the first 200 steps, then 0 |
| Phase 2 (disturbance) | 400 steps with external input 0.50 |
| Phase 3 (recovery) | 2,000 steps with external input 0 |
| S gain | `substrateEcologicalStructuralResistanceEnabled = false` |
| Ecological scenarios | low / developing / high (`EcologicalEndogenousCoupling.signalFromInputs`) |

Ecological inputs and resulting forcing:

| Scenario | Litter | Soil | Tree | Shrub | Habitat | GM | GD | GS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| low | 0.02 | 0.05 | 0.02 | 0.01 | 0.05 | 0.0320 | 0.04125 | 0.03800 |
| developing | 0.35 | 0.45 | 0.30 | 0.20 | 0.40 | 0.3900 | 0.43250 | 0.41000 |
| high | 0.85 | 0.90 | 0.80 | 0.60 | 0.85 | 0.8700 | 0.93500 | 0.91250 |

## 2. Final and trajectory differences (Phase 1)

Source: `evidence/wp4_awe3_magnitude.csv`.

| Scenario | ΔM final | ΔD final | ΔTension | max &#124;ΔM&#124; | max &#124;ΔD&#124; | ∫&#124;ΔM&#124;dt (M·s) | ∫&#124;ΔD&#124;dt (D·s) | relative ΔM | relative ΔD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| low | 0.025573 | 0.006688 | 0.007193 | 0.025573 | 0.006688 | 15.153 | 3.232 | 25.56 % | 3.66 % |
| developing | 0.287458 | 0.067851 | 0.066189 | 0.287458 | 0.067851 | 173.852 | 33.452 | 287.35 % | 37.16 % |
| high | 0.581113 | 0.137158 | 0.113098 | 0.581113 | 0.137158 | 359.889 | 69.431 | 580.89 % | 75.12 % |

The absolute trajectory difference is monotonic in these runs, so the maximum equals the final
difference. The integrated values are the area between the coupled and uncoupled trajectories
(`Σ|Δ|·dt`), not the final difference; they show that the separation is sustained for the whole
1,000 s, not a late transient.

**Magnitude ordering:** effect grows strongly with ecological maturity. High is ≈ 22.7× the low ΔM
and ≈ 20.5× the low ΔD. This is expected because the forcing signal itself grows and because the
higher mature state has more headroom in the logistic terms.

## 3. Direct vs secondary separation

Two decompositions are recorded:

- **Open-loop direct:** replay the same source increments against the **uncoupled** M/D trajectory.
  This is the additive contribution the source would make without changing the field's own path.
- **Closed-loop direct:** cumulative source increments actually evaluated on the coupled path.

| Scenario | open-loop GM (Σ) | open-loop GD (Σ) | closed-loop GM (Σ) | closed-loop GD (Σ) | residual M | residual D |
|---|---:|---:|---:|---:|---:|---:|
| low | 0.045852 | 0.005947 | 0.045464 | 0.005940 | -0.020278 | +0.000742 |
| developing | 0.558817 | 0.062350 | 0.504597 | 0.061647 | -0.271358 | +0.005501 |
| high | 1.246591 | 0.134791 | 0.996209 | 0.131589 | -0.665478 | +0.002367 |

`residual = Δfinal − open-loop direct`.

Interpretation:

- The **direct** source is positive and large: it supplies 0.046 / 0.559 / 1.247 units of M
  increment over the run.
- The **residual** is negative for M because the field's existing logistic ceiling and decay remove
  more than the source adds; it is **not** a hidden positive feedback term. It is the combined
  effect of natural regulation plus the secondary M↔D capacity coupling (`D_max(M)`).
- D's residual is small and positive; D is tightly capped by `depthMaximum + depthCapacityFromMemory·M/(1+M)`.
- Therefore the observable ΔM/ΔD are **not** simply the source sum; the field's own regulation
  absorbs roughly half of the M forcing at high maturity.

## 4. Thresholds and decision impact

| Scenario | Tension coupled | Tension uncoupled | Threshold class coupled | Threshold class uncoupled | Decision impact |
|---|---:|---:|---|---|---|
| low | 0.070271 | 0.063077 | BELOW_ACTIVE | BELOW_ACTIVE | SAME_THRESHOLD_CLASS |
| developing | 0.129266 | 0.063077 | BELOW_ACTIVE | BELOW_ACTIVE | SAME_THRESHOLD_CLASS |
| high | **0.176175** | 0.063077 | **ACTIVE** | BELOW_ACTIVE | **THRESHOLD_CLASS_CHANGED** |

Threshold classes use the production active threshold (`SubstrateState.ACTIVE_TENSION_THRESHOLD =
0.15`); `STRAINED`/`FRACTURED` are 0.35/0.60 and are not reached in any scenario.

**Decision impact:** at low and developing maturity the coupling changes magnitudes but not the
active/inactive decision. At high maturity it moves a chunk across the active threshold, which is a
real gating change for active-fraction metrics, region formation candidacy and downstream ecology.
It does **not** by itself create a STRAINED or FRACTURED region in this run.

## 5. Post-disturbance persistence

A strong identical disturbance (external 0.50 for 400 steps) is applied to both runs, followed by
2,000 recovery steps. Difference at the end of recovery:

| Scenario | post-disturbance ΔM | post-disturbance ΔD | final ΔM before disturbance | retained M fraction |
|---|---:|---:|---:|---:|
| low | 0.025289 | 0.008580 | 0.025573 | 98.9 % |
| developing | 0.266629 | 0.084245 | 0.287458 | 92.8 % |
| high | 0.509574 | 0.166024 | 0.581113 | 87.7 % |

The separation survives the disturbance and recovery. It shrinks modestly (most at high maturity)
but does not collapse to zero, so the coupling is not a transient that any shock erases.

## 6. Divergence

Relative divergence at the end of Phase 1 (`Δ / uncoupled value`):

| Scenario | relative ΔM | relative ΔD |
|---|---:|---:|
| low | 0.2556 (25.6 %) | 0.0366 (3.7 %) |
| developing | 2.8735 (287.3 %) | 0.3716 (37.2 %) |
| high | 5.8089 (580.9 %) | 0.7512 (75.1 %) |

The system does **not** diverge numerically: all values remain finite and inside their envelopes.
The percentages exceed 100 % only because the uncoupled M baseline is small, not because of
instability.

## 7. Conclusions

1. AWE-3 M/D coupling produces a **measurable, maturity-scaled** difference at every tested level.
2. The difference is **sustained** over 1,000 s and **survives** a strong disturbance + recovery.
3. The direct source is partly absorbed by existing regulation; the net effect is smaller than the
   raw sum, and the residual is predominantly decay/ceiling, not positive feedback.
4. The only **decision change** observed is the high-maturity active-threshold crossing
   (0.063 → 0.176). No STRAINED/FRACTURED transition occurs in these scenarios.
5. No model, coefficient, threshold or acceptance criterion was changed.

## 8. Reproduction

```bash
./gradlew runOfflineVerification
# evidence/wp4_awe3_magnitude.csv
```
