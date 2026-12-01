# AWE-3 — Numerical Stability

**Baseline commit:** `6a997755b235f5bd84590bc8d583b8cd8560973e`
**Stage:** AWE-3, endogenous substrate coupling
**Status:** engineering complete; live Minecraft `NOT EXERCISED`
**Evidence:** `analysis/AWE3_VALIDATION/experiments.csv`, `trajectories.csv`, `performance.csv`
**Implementation:** `FieldDerivative.computeUnified`, `SubstrateState.applyUnifiedFieldStep`

---

## 1. What "stability" has to mean here

The substrate is a fixed-step explicit Euler system. One step is five server ticks
(`INTEGRATION_DT_SECONDS = 0.25 s`) and `FieldDerivative` returns an **increment per step**. The
question is therefore not "is a continuous ODE stable?" but:

1. Does the additive source keep every state finite and inside its existing envelope for arbitrarily
   long runs?
2. Does it introduce oscillation, overshoot, or dependence on the hard clamp?
3. Is the step-size partition invariant (same trajectory for `400 × 1` and `8 × 50` steps)?
4. Is the result deterministic and independent of chunk processing order?
5. Does the source vanish cleanly so the original operator is recovered exactly?

All five are answered with evidence below.

---

## 2. Boundedness of the source itself

```
0 ≤ G_M ≤ κ_M = 4.0e-4  per step
0 ≤ G_D ≤ κ_D = 4.0e-5  per step
G_A = G_B = G_S = 0
```

Because both gains are multiplied by `max(0, 1 − X/X_max)`, the source also vanishes as the
destination approaches its own ceiling. The source therefore cannot be the term that drives a state
past its envelope. Per second, the maximum additional rates are:

```
G_M ≤ κ_M / 0.25 = 1.6e-3  Memory/s
G_D ≤ κ_D / 0.25 = 1.6e-4  Depth/s
```

These are small compared with the intrinsic time constants (Memory decay half-life ≈ 12 min,
Depth decay half-life ≈ 5 min). The source is a slow bias, not a fast forcing term.

### Local contraction contribution

Differentiating the source with respect to its own destination:

```
∂G_M/∂M = −κ_M·σ_M / M_max ≥ −2.0e-4  per step per unit M
∂G_D/∂D = −κ_D·σ_D / D_max ≥ −2.0e-5  per step per unit D
```

Both partials are **negative or zero**. The endogenous term is therefore a weak *stabilising*
feedback on its own destination: the closer the state is to the ceiling, the weaker the push. There
is no positive self-feedback term and no cross-variable amplification, because `G_M` does not depend
on `D`, `G_D` does not depend on `M` except through the existing `D_max(M)` capacity, and neither
depends on `A`, `B` or `S`.

---

## 3. Envelope preservation over extremes (C5)

C5 runs two simulations for **30,000 integration steps** (≈ 7,500 s of simulated time):

- **low:** poor ecology (`P=0.05, G=0.10, Hs=0.05, V=0.10, N=0.2, L=0.1, C=0.05`), substrate at rest.
- **high:** maximal ecology (`P=0.2, G=0.4, Hs=0.4, V=0.9, N=1.0, L=1.0, C=1.0`), substrate seeded
  at `M = D = B = 1.999`, `S = 1.0` (just below the ceilings).

Recorded maxima over both runs:

| State | Max observed | Envelope | Headroom |
|---|---:|---:|---:|
| `A` | `0.000000000` | `4.0` | full |
| `M` | `1.998907681` | `2.0` (`memoryMaximum`) | `1.09e-3` |
| `D` | `1.998777944` | `4.0` / `2 + M/(1+M)` | large |
| `B` | `1.984917348` | `4.0` | `2.02` |
| `S` | `0.999994213` | `1.0` | `5.8e-6` |

All states are finite, and all are below their envelopes. Critically, **`M` stays below
`memoryMaximum = 2.0` without the hard clamp firing** (`v2ClampMax = 4.0` was never approached). The
Memory logistic ceiling, reused by `G_M`, is what contains it. The check
`C5_boundedness.memory_logistic_ceiling` is `PASS`.

There is no sign of limit-cycle behaviour: the high run sits at a monotone approach to a fixed point
near the ceiling, not an oscillation.

---

## 4. Long-horizon behaviour (C10)

C10 runs a single chunk for **20,000 steps** (5,000 s) with live ecological stepping every 20
substrate steps:

```
M: 0.050073 → 0.535828   range [0.050073, 0.535828]
D: 0.050072 → 0.372281   range [0.050072, 0.372281]
B: 0.020767 → 0.415027
S: 0.500000 (neutral, unchanged)
A: → 3.36e-238 (decays to the lower bound)
```

Key numbers:

- **Bounded:** final `M = 0.53583 ≤ memoryMaximum = 2.0`; final `D = 0.37228 ≤ v2ClampMax`. The check
  `C10_long_term.bounded_20000_steps` is `PASS`.
- **Settling:** the sum of absolute change over the **last 1,000 steps** is `max(ΔM, ΔD) = 0.00394`,
  i.e. an average step change of `≈3.9e-6`. The trajectory is converging, not drifting or ringing.
  The check `C10_long_term.late_window_change` is `PASS`.
- **No divergence:** every one of the 20,000 sampled states is finite.

The coupled fixed point is higher in `M` and `D` than the uncoupled one (as expected from a
non-negative source) but remains far inside the envelope and is approached monotonically.

---

## 5. Zero-coupling fixed point (C1)

A system seeded at the exact zero fixed point (`A = M = D = B = 0`, `S = 0.5`) with **no ecological
state** (so the provider returns `NONE`) remains exactly at that fixed point for 500 steps:

```
A = M = D = B = 0.0,  S = 0.5   (exact, no tolerance)
```

C1 also compares the original overload against the explicit `EndogenousSource.NONE` overload for
500 steps and finds them **bit-identical** (`equalState` compares every field with `==`). This proves
that the uncoupled path is not perturbed by the refactor: the `if (gM != 0.0)` / `if (gD != 0.0)`
guards mean the addition is not executed at all.

---

## 6. Inactive ecology produces no forcing (C4)

An ecologically inactive state (`P = G = Hs = V = N = L = C = 0`) run side by side with an uncoupled
substrate-only run for 400 steps finishes **bit-identical**. There is no seed, offset, baseline
drift, or noise injected by merely having the provider installed. This rules out the most common
source of "stable but wrong" behaviour: a small constant forcing hidden behind a saturation look-up.

---

## 7. Time-partition invariance (C9)

```
400 × (1 step)  ==  8 × 50 steps   (exact)
```

Because the source is a per-step increment sampled from a piecewise-constant ecological state, and
because the substrate integrator is fixed-step Euler, changing how the same 400 steps are grouped
into batches cannot change the result. The comparison is exact (`equalState`, `==` on every field).
This rules out any dependency on wall-clock time, tick batching, or accumulated `dt`.

C9 also performs a deliberate **double-application control**: it computes what the trajectory would
be if the source were applied twice per step. The resulting error is `2.19386e-4`, which demonstrates
that double application would be detectable. The production path does not do this: C14 confirms
exactly one sample per chunk-step.

---

## 8. Determinism and order independence (C7, C8)

- **C7:** two independent simulations with identical seeds and identical constant ecology, run for
  1,000 steps, finish **bit-identical** (`C7_determinism.bit_identical_runs`, `PASS`).
- **C8:** four chunks with spatial transport and grass ecology are integrated in forward order and in
  reverse order for 300 steps. Every chunk finishes **bit-identical** (`C8_order.forward_vs_reverse_exact`,
  max delta `0.0`). This is guaranteed by the existing tick-start snapshot and double-buffered
  gather/apply in `ChunkTensionData.integrateAllSubstrateStates`, which AWE-3 does not change.
  The provider is a pure read of the local ecological unit, so it too is order-independent.

No randomness, no wall-clock, no player state, no hash iteration order enters the source.

---

## 9. Duplicate-application resistance (C13, C14)

- **C14:** over 50 steps on 3 chunks, the provider is invoked exactly `3 × 50 = 150` times. The
  measured `150.0` matches the expected `150.0` exactly. There is no second sampling inside the
  derivative, integrator, or any other subsystem.
- **C13:** a 100-step substrate state is serialized with `ChunkTensionData.writeNbt`, restored with
  `ChunkTensionData.fromNbt`, and then advanced 100 more steps. The resumed trajectory is
  **bit-identical** to an uninterrupted 200-step run. Because the source owns no persistent state,
  a reload cannot replay, cache, or duplicate it.

---

## 10. Step-size and clamp interaction

- The derivative contains no `×dt`; `ParameterSet.INTEGRATION_DT_SECONDS` is documentation, not a
  multiplier in the equation. The source is expressed in the same per-step unit as the operator, so
  it is dimensionally consistent with every other term.
- The hard clamps (`v2ClampMax = 4.0`, `S ∈ [0,1]`) were **not** needed to contain the source: the
  C5 and C10 maxima stay below the natural ceilings. This is the intended design — the source reuses
  the logistic/capacity envelope rather than relying on the safety valve.
- No existing coefficient, stability parameter, or calibration value was changed. The reference
  contract refresh changed only the operator source files (additive overloads) and added five new
  files; `ParameterSet`, `CouplingMatrix`, `SubstrateTransport`, `SpatialStencil` and
  `RegionalBaseline` hashes are unchanged.

---

## 11. Verdict

| Stability property | Verdict | Evidence |
|---|---|---|
| Bounded source | **PASS** | `0 ≤ G_M ≤ 4e-4`, `0 ≤ G_D ≤ 4e-5` |
| State envelopes preserved | **PASS** | C5, 30,000 steps, no clamp reliance |
| Long-horizon convergence | **PASS** | C10, 20,000 steps, late change `0.00394` |
| Zero fixed point exact | **PASS** | C1, `==` equality |
| Inactive ecology neutral | **PASS** | C4, `==` equality |
| Time-partition invariant | **PASS** | C9, `400×1 == 8×50` |
| Deterministic | **PASS** | C7, bit-identical |
| Order-independent | **PASS** | C8, forward vs reverse exact |
| No duplicate application | **PASS** | C14 (150/150), C13 (reload exact) |

**Live numerical stability in a running Minecraft server is `NOT EXERCISED`.** All results above are
headless, using the production classes, with no server started.
