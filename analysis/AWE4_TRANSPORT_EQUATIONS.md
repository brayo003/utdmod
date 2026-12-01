# AWE-4 Transport Equations

This document derives and specifies the two AWE-4 operators. It states the continuous model, the
exact discrete update used in production, the invariants each update satisfies, and the numerical
evidence that pins them. The implementation is
`src/main/java/com/utdmod/ecology/SpatialEcologyTransport.java`.

## 1. Notation

| Symbol | Meaning | Domain |
| --- | --- | --- |
| `L_i` | litter at unit `i` | `[0, 1]` |
| `Hs_i`, `V_i` | shrub and tree cover at unit `i` | `[0, 1]` |
| `D` | pair difference `L_j - L_i` | `[-1, 1]` |
| `k` | `LITTER_EXCHANGE_RATE_PER_SECOND` | `0.005 s⁻¹` |
| `Δt` | shared elapsed interval | `(0, 30] s` |
| `J_ij` | flux into `i` from `j` | `[-1, 1]` |
| `f` | pair mixing fraction | `[0, ½)` |
| `s_j` | propagule source of `j` | `[0, 1]` |
| `p_i` | neighbour propagule pressure on `i` | `[0, 0.25]` |
| `w` | `PROPAGULE_WEIGHT` | `0.25` |

All ecological quantities are normalized indices, not physical masses. "Conservative" therefore
means conservation of the normalized index sum across a pair, not conservation of kilograms.

## 2. Pair litter exchange

### 2.1 Continuous model

For an unordered adjacent pair `(i, j)`:

```text
dL_i/dt =  k (L_j - L_i)
dL_j/dt = -k (L_j - L_i)
```

Define `D = L_j - L_i`. Subtracting:

```text
dD/dt = -2k D
D(t)  = D(0) exp(-2k t)
```

The pair total is invariant:

```text
d(L_i + L_j)/dt = kD - kD = 0
```

### 2.2 Exact discrete update

Integrate the flux into `i` over `Δt`:

```text
J_ij = ∫₀^Δt k D(s) ds
     = k D(0) (1 - exp(-2kΔt)) / (2k)
     = ½ (1 - exp(-2kΔt)) D(0)
     = f D(0)
```

with

```text
f = ½ (1 - exp(-2 k Δt))
```

and the update

```text
L_i' = L_i + J_ij
L_j' = L_j - J_ij
```

The post-update difference is exactly the continuous solution sampled at `Δt`:

```text
D' = D - 2J = D [1 - (1 - exp(-2kΔt))] = D exp(-2kΔt)
```

The factor ½ is not a tuning constant. It follows from `dD/dt = -2kD`. A coefficient
`f = 1 - exp(-kΔt)` would make `D' = D(1 - 2f) = D(2exp(-kΔt) - 1)`, which is wrong for every
finite `Δt` and is not partition-invariant. An earlier draft used that form; SP15 detected the
error, and the correction is pinned by unit tests and by SP15.

### 2.3 Partition invariance

Split `Δt` into `n` equal sub-intervals. One sub-step multiplies `D` by

```text
1 - 2f(Δt/n) = exp(-2kΔt/n)
```

so `n` sub-steps multiply it by

```text
[exp(-2kΔt/n)]ⁿ = exp(-2kΔt)
```

Therefore one step of `Δt` and `n` steps of `Δt/n` produce the same pair state in exact
arithmetic. SP15 measures the maximum difference for `1×30 s` versus `30×1 s` and `6×5 s` as
`2.22e-16`, i.e. one unit of double rounding.

### 2.4 Interval selection

```text
Δt = min(elapsed_i, elapsed_j)
elapsed = min(30, EnvironmentalScheduler.elapsedSeconds(lastStepTick, tick))
```

The minimum is used because an exchange cannot claim more time than either endpoint has actually
advanced. The 30 s cap is the existing AWE-2 catch-up horizon; AWE-4 adds no new clock and does not
simulate dormant catch-up (that remains AWE-6 scope). An endpoint that has never stepped has no
defensible baseline and is excluded.

### 2.5 Antisymmetry

```text
fluxIntoI(L_i, L_j) = f (L_j - L_i)
fluxIntoI(L_j, L_i) = f (L_i - L_j) = -fluxIntoI(L_i, L_j)
```

The implementation evaluates the same expression with swapped operands, so antisymmetry holds
exactly, including the sign of zero. SP3 verifies the sign and magnitude against an independent
hand calculation.

### 2.6 Bounds and projection

For `Δt > 0`, `f ∈ (0, ½)`. The update can be written as a convex combination:

```text
L_i' = (1 - f) L_i + f L_j
L_j' = f L_i + (1 - f) L_j
```

Since `f ∈ [0, 1]` and both inputs are in `[0, 1]`, both outputs stay in `[0, 1]`. The transfer
magnitude is at most `½ |D| ≤ ½`.

The production path computes the flux from a pre-step snapshot, then commits to live state after
the local steps have run. If a live state has meanwhile reached a bound, the desired transfer may
not be physically applicable. `applyLitterExchange` projects it symmetrically:

```text
nextA   = clamp01(L_a + desired)
applied = nextA - L_a
nextB   = clamp01(L_b - applied)
actual  = L_b - nextB
if actual ≠ applied:
    nextA = clamp01(nextA - (applied - actual))
```

The correction returns exactly the amount that `b` could not supply or absorb, so
`ΔL_a + ΔL_b = 0` even in the clamped branch. The `[0, 1]` invariant is preserved. This branch is
not expected in normal operation, because the desired flux is computed from valid snapshot values;
it is a safety projection, not part of the nominal model.

### 2.7 Zero fixed point and uniform field

- If both litters are equal, `D = 0`, so `J = 0` exactly. A uniform field is a fixed point.
- If both litters are zero, no source exists and nothing is created.
- A zero-litter unit adjacent to a rich unit gains litter; the rich unit loses the same amount.

SP1 and SP2 verify the two zero cases. SP5 verifies that a heterogeneous field actually evolves
and that the spatial range shrinks.

## 3. Neighbour propagule pressure

### 3.1 Source strength

Only established woody cover is a seed source:

```text
s_j = min(1, Hs_j + V_j)
```

An absent, uninitialized or unloaded neighbour contributes no source. The clamp prevents a
partition that momentarily exceeds 1 (before the next AWE-2.5 normalization) from producing an
unbounded source.

### 3.2 Pressure

For the set `N(i)` of owned, loaded, initialized cardinal neighbours:

```text
p_i = w · exp(-1) · (1/|N(i)|) · Σ_{j ∈ N(i)} s_j
```

with `|N(i)| ≤ 4`, `w = 0.25`. The result is clamped to `[0, w]`. A missing neighbour is omitted
from both numerator and denominator; it is not treated as a zero source, because that would make
pressure depend on how much wilderness happens to surround a unit.

The maximum per-neighbour contribution is `w·exp(-1) ≈ 0.09197`, and the maximum over four fully
wooded neighbours is the same because the mean of four ones is one. `MAX_PROPAGULE_PRESSURE = 0.25`
is a deliberately loose hard bound.

### 3.3 Composition with the local establishment gate

AWE-2.5 computes a local propagule term `p_local` inside `SuccessionProcess.stepOnce`. AWE-4
composes it as complementary probabilities:

```text
p_eff = 1 - (1 - p_local)(1 - p_i)
```

Properties:

- `p_eff ≥ p_local`; neighbour pressure can only add propagules.
- `p_eff ≤ 1` for any inputs in `[0, 1]`.
- `p_i = 0` gives `p_eff = p_local` exactly, and the production code skips the composition
  entirely, so the AWE-2.5 arithmetic path is bit-identical.
- The composition happens **before** the class-specific soil, moisture, fertility and nutrient
  gates. Neighbours supply propagules, not habitat.

SP10 verifies that pressure increases cumulative establishment and final cover under an identical
local context and nutrient budget. SP12 and Control D verify the zero-pressure identity.

### 3.4 Units and dimensions

| Quantity | Dimension |
| --- | --- |
| `L`, `Hs`, `V`, `s` | normalized index, dimensionless |
| `k` | s⁻¹ |
| `Δt` | s |
| `f` | dimensionless |
| `J` | normalized index |
| `p`, `w` | dimensionless probability-like weight |

## 4. Numerical error observed

| Experiment | Quantity | Observed |
| --- | --- | --- |
| SP3 | applied flux minus independent hand value | `-2.78e-17` |
| SP4 | max absolute total-litter error over 200 rounds, 3×3 lattice | `8.88e-16` |
| SP14 | total-litter error after 20,000 exchange rounds | `0.0` |
| SP15 | `1×30 s` versus `30×1 s` pair difference | `2.22e-16` |
| SP16 | NBT round-trip state delta | `0.0` |

Errors are at the level of double rounding. No drift or unbounded growth was observed.

## 5. Why the other variables are not transported

A transport law needs (a) a quantity with a meaningful total and (b) a mechanism that moves it.
Applying the same pairwise law to another variable would be mathematically possible but
scientifically unjustified:

- **`P, G, Hs, V`**: occupancy is a partition constrained by establishment, competition and the
  `totalCover ≤ 1` invariant. Diffusing occupancy would create cover without the AWE-2.5 gates and
  would double count colonisation. Woody spread is instead a propagule source on the existing
  establishment gate.
- **`N`**: availability index with no conserved mass and no hydrology or soil-solution model.
- **Soil maturity**: durable local integrator of accumulation and disturbance; transporting it
  would erase site legacy and the primary/secondary distinction.
- **`C`**: derived from current cover, not independent state.
- **Disturbance / recovery**: already propagated as bounded neighbour influence by
  `SpatialEcology`.

These are recorded as `NOT IMPLEMENTED` in `analysis/AWE4_VALIDATION/not_implemented.csv`.

## 6. Parameter provenance

| Parameter | Value | Provenance |
| --- | --- | --- |
| `k` | `0.005 s⁻¹` | slow physical redistribution; ~0.5% of the pair difference per second |
| `w` | `0.25` | bounded neighbour seed weight; at most ~9.2% additional propagule pressure |
| decay | `exp(-1)` | one-cardinal-chunk dispersal attenuation |
| horizon | `30 s` | existing AWE-2 scheduler horizon, not a new AWE-4 constant |
| cadence | `20 ticks` | existing AWE-2 minimum per-chunk interval |

These are model choices, not fitted parameters. AWE-4 does not claim empirical calibration; the
validation establishes that the chosen values are bounded, conservative and deterministic.
