# WP3-B — AWE-3 / Modal Decay Verification

**Question:** how does the actual decay implementation compare with the analytical
`I(t) = I(0)·e^(−λt)` and the half-life `ln2/λ`?
**Method:** drive the production `ModalState.integrateStep(ModalParams)` from `I(0)=1.0` with no
input, measure the step at which the intensity first crosses 50 %, 25 %, 10 % and 1 %, and convert
steps to seconds with `INTEGRATION_DT_SECONDS = 0.25`. Then repeat with a realistic four-pulse
event sequence and measure post-peak half-life. **No rate was changed.**

## 1. The implementation as written

`ModalState.integrateStep`:

```java
double dt = ParameterSet.INTEGRATION_DT_SECONDS;            // 0.25 s
...
double dI = sigma * (1.0 - I) - params.decayRate(aspect) * I;
intensity[aspect.index] = clamp01(I + dI);
```

There is **no `dt` factor on the decay term**. With zero input (`sigma = 0`), each call multiplies
the remaining intensity by `(1 − λ)`. One call advances the clock by one integration step (0.25 s,
five server ticks). Therefore the implementation is exactly a **per-step** decay, not a
per-second rate.

Two internally consistent readings follow:

- **Per-step reading:** `I_n = I_0(1−λ)^n`, `n = elapsed / 0.25`. The implementation should match
  this to Euler error.
- **Per-second reading (the one used by `ln2/λ`):** `I(t) = I_0 e^{−λt}`. The implementation should
  reach a target in `ln(1/target)/λ` seconds. It does not, unless λ is divided by the step.

The request explicitly asks for the `ln2/λ` comparison, so both are reported and neither is
silently substituted for the other.

## 2. 50 / 25 / 10 / 1 % times

Source: `evidence/wp3b_decay.csv`. Representative values (all six aspects shown in the CSV; the
pattern is identical because all use the same integrator):

| Aspect | λ (nominal) | Target | Steps | Measured s | `ln(1/t)/λ` s | Per-step prediction `0.25·ln(1/t)/λ` s | Error vs analytical | Error vs per-step |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| EXTRACTIVE | 0.0010 | 50 % | 693 | 173.250 | 693.147 | 173.287 | **75.005 %** | 0.029 % |
| EXTRACTIVE | 0.0010 | 25 % | 1386 | 346.500 | 1386.294 | 346.574 | **75.005 %** | 0.029 % |
| EXTRACTIVE | 0.0010 | 10 % | 2302 | 575.500 | 2302.585 | 575.646 | **75.006 %** | 0.025 % |
| EXTRACTIVE | 0.0010 | 1 % | 4603 | 1150.750 | 4605.170 | 1151.293 | **75.012 %** | 0.003 % |
| COMBATIVE | 0.0020 | 50 % | 347 | 86.750 | 346.574 | 86.643 | **74.969 %** | 0.223 % |
| COMBATIVE | 0.0020 | 25 % | 693 | 173.250 | 693.147 | 173.287 | **75.005 %** | 0.079 % |
| COMBATIVE | 0.0020 | 10 % | 1151 | 287.750 | 1151.293 | 287.823 | **75.006 %** | 0.075 % |
| COMBATIVE | 0.0020 | 1 % | 2301 | 575.250 | 2302.585 | 575.646 | **75.017 %** | 0.031 % |
| THERMAL | 0.0015 | 50 % | 462 | 115.500 | 462.098 | 115.525 | **75.005 %** | 0.054 % |
| THERMAL | 0.0015 | 1 % | 3068 | 767.000 | 3070.113 | 767.528 | **75.017 %** | 0.006 % |
| ARCANE | 0.0010 | 50 % | 693 | 173.250 | 693.147 | 173.287 | **75.005 %** | 0.029 % |
| BIOLOGICAL | 0.0010 | 50 % | 693 | 173.250 | 693.147 | 173.287 | **75.005 %** | 0.029 % |
| HYDROLOGICAL | 0.0012 | 50 % | 578 | 144.500 | 577.623 | 144.406 | **74.984 %** | 0.125 % |
| HYDROLOGICAL | 0.0012 | 1 % | 3836 | 959.000 | 3837.642 | 959.410 | **75.011 %** | 0.017 % |

### Half-life

For EXTRACTIVE (λ = 0.001):

- analytical `ln2/λ` = **693.147 s = 11.552 min**
- measured 50 % crossing = **173.250 s = 2.888 min**
- implementation-consistent per-step half-life = **173.287 s**

All aspects show the same 4× relationship:

| Aspect | λ | `ln2/λ` (s) | Measured half (s) | Ratio |
|---|---:|---:|---:|---:|
| EXTRACTIVE | 0.0010 | 693.147 | 173.250 | 4.000 |
| COMBATIVE | 0.0020 | 346.574 | 86.750 | 3.995 |
| THERMAL | 0.0015 | 462.098 | 115.500 | 4.001 |
| ARCANE | 0.0010 | 693.147 | 173.250 | 4.000 |
| BIOLOGICAL | 0.0010 | 693.147 | 173.250 | 4.000 |
| HYDROLOGICAL | 0.0012 | 577.623 | 144.500 | 3.997 |

The small deviations from exactly 4.000 are the 0.25 s sampling grid (the crossing is detected at
the first step past the target).

## 3. Numerical error decomposition

Two different errors must not be conflated:

1. **Model/units error vs continuous analytical decay:** ≈ **75 %** of the analytical time, i.e. the
   measured time is `DT ×` the `ln2/λ` time. With `DT = 0.25`, the effective per-second rate is
   `−ln(1−λ)/0.25 ≈ 4λ`:

   | Aspect | Nominal λ | Effective λ / s | Ratio |
   |---|---:|---:|---:|
   | EXTRACTIVE / ARCANE / BIOLOGICAL | 0.0010 | 0.004002 | 4.002 |
   | COMBATIVE | 0.0020 | 0.008008 | 4.004 |
   | THERMAL | 0.0015 | 0.006005 | 4.003 |
   | HYDROLOGICAL | 0.0012 | 0.004803 | 4.002 |

2. **Euler discretisation error vs the per-step recurrence:** at most **0.223 %**
   (`COMBATIVE`, 50 % target), and ≤ 0.125 % for every other aspect/target. This is the expected
   first-order error of `(1−λ)^n` versus `e^{−nλ}` at step size `λ ≈ 0.001–0.002`.

So the implementation is numerically faithful to *its own* per-step recurrence; the large 75 %
figure is a **units/definition mismatch**, not floating-point drift.

## 4. Realistic event sequence

Four 0.5-magnitude pulses at steps 0, 100, 200, 300, then zero input. Peak is recorded at step 400
and the time to fall to half of that peak is measured. Source:
`evidence/wp3b_decay_event_sequence.csv`.

| Aspect | Peak intensity | Peak step | Recovery steps | Measured half (s) | `ln2/λ` (s) | Error |
|---|---:|---:|---:|---:|---:|---:|
| EXTRACTIVE | 0.659805 | 400 | 693 | 173.250 | 693.147 | 75.005 % |
| COMBATIVE | 0.548006 | 400 | 347 | 86.750 | 346.574 | 74.969 % |
| THERMAL | 0.600584 | 400 | 462 | 115.500 | 462.098 | 75.005 % |
| ARCANE | 0.659805 | 400 | 693 | 173.250 | 693.147 | 75.005 % |
| BIOLOGICAL | 0.659805 | 400 | 693 | 173.250 | 693.147 | 75.005 % |
| HYDROLOGICAL | 0.635257 | 400 | 578 | 144.500 | 577.623 | 74.984 % |

The event sequence reproduces the same 4× relationship. Pulses change the peak height but not the
post-peak time constant, which is the expected behaviour of a linear decay term.

## 5. Interpretation and disposition

- **Observed:** the decay equation is applied per integration step (0.25 s) with no `dt` factor.
  The half-life actually experienced is `0.25 × ln2/λ`.
- **If λ is intended as per-second** (the reading implied by `ln2/λ`, and by neighbouring
  first-order systems such as `SpatialTrafficLedger`, which explicitly uses
  `Math.pow(0.5, dt / halfLife)`), then the implemented modal decay is **4× faster** than the
  nominal rate.
- **If λ is intended as per-step**, the implementation is correct to within 0.22 % Euler error, but
  the docstring `dI = σ(x)(1−I) − λ·I` and the absence of a units note are ambiguous.

**Disposition: report only.** The task forbids changing rates, coefficients or the equation. This
finding is carried to WP7 as a documentation/definition inconsistency and to
`REMAINING_LIVE_CAMPAIGN_WORK.md` as an owner decision: either document λ as per-step or, in a
future sanctioned change, multiply the decay term by `dt`. No change was made in this phase.

## 6. Reproduction

```bash
./gradlew runOfflineVerification
# writes evidence/wp3b_decay.csv and evidence/wp3b_decay_event_sequence.csv
```

Harness: `simulation_lab/reference/java/com/utdmod/reference/offline/OfflineVerificationHarness.java`.
