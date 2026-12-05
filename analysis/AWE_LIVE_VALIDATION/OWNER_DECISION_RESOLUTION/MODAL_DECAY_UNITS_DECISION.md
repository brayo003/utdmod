# Modal Decay Units Decision

**Date**: 2026-12-05  
**Status**: `OWNER_APPROVED` + `IMPLEMENTATION_AUTHORIZED` + `IMPLEMENTED` — Option X adopted 2026-12-05  
**Production code changed**: NO  
**Minecraft launched**: NO

---

## 1. Source trace — decay implementation

**File**: `src/main/java/com/utdmod/tension/ModalState.java`, `integrateStep(ModalParams)`

```java
public void integrateStep(ModalParams params) {
    double dt = ParameterSet.INTEGRATION_DT_SECONDS;      // 0.25 s — read but NOT applied to decay
    double tau = Math.max(1e-6, params.exposureTauSeconds());
    double alpha = Math.min(1.0, dt / tau);               // dt IS used in the exposure filter
    for (AspectType aspect : AspectType.values()) {
        double x = inputAccum[aspect.index];
        inputAccum[aspect.index] = 0.0;
        double I = intensity[aspect.index];
        double sigma = x / (1.0 + x);
        double dI = sigma * (1.0 - I) - params.decayRate(aspect) * I;   // ← NO dt factor
        intensity[aspect.index] = clamp01(I + dI);
        exposure[aspect.index] += (intensity[aspect.index] - exposure[aspect.index]) * alpha;
    }
}
```

**Observation**: `dt` is declared and used for the exposure low-pass filter (`alpha = dt / tau`),
but it is **not applied** to the decay term `params.decayRate(aspect) * I`. Each call to
`integrateStep` advances the simulation clock by exactly `INTEGRATION_DT_SECONDS = 0.25` s.

**Cadence** (`ParameterSet.INTEGRATION_DT_SECONDS`):
```java
// Integration runs every 5 server ticks at 20 TPS → 0.25 s.
public static final double INTEGRATION_DT_SECONDS = 0.25;
```

This cadence is fixed. `integrateStep` is called once per integration step; steps occur at a
fixed 5-tick (0.25 s) interval. There is no variable timestep.

---

## 2. Lambda values in production

**File**: `src/main/java/com/utdmod/tension/AspectType.java`

| Aspect | `defaultDecayRate` (λ) | Active? |
|---|---|---|
| EXTRACTIVE | 0.001 | Yes (mining, forestry, build) |
| COMBATIVE | 0.002 | Yes (combat, portal) |
| THERMAL | 0.0015 | No (reserved) |
| ARCANE | 0.001 | Yes (enchant, ritual, portal) |
| BIOLOGICAL | 0.001 | Yes (forestry, sleep) |
| HYDROLOGICAL | 0.0012 | No (reserved) |

Config overrides for EXTRACTIVE and COMBATIVE are available via `UTDConfig` when
`substrateGameplayTuningEnabled = true`. All other aspects use `defaultDecayRate`.

---

## 3. Comparison class — SpatialTrafficLedger (dt-correct)

**File**: `src/main/java/com/utdmod/tension/ChunkTensionData.java`

```java
public static final double TRAVERSAL_HALF_LIFE_SECONDS = 1800.0;
// ...
Math.pow(0.5, ParameterSet.INTEGRATION_DT_SECONDS / TRAVERSAL_HALF_LIFE_SECONDS);
```

`SpatialTrafficLedger.decay(exposureFactor, wearFactor)` multiplies state by a pre-computed
factor `= 0.5^(dt / halfLife)`. This is the correct continuous-time formulation: the factor
per step equals `e^(-λ·dt)` where `λ = ln(2) / halfLife`. This system explicitly incorporates
`dt` and is therefore scale-invariant under any (fixed) timestep.

`ModalState.integrateStep` does **not** use this pattern.

---

## 4. Competing formulations

### Formulation A — Per-step decay (current implementation)

```
I_{n+1} = I_n · (1 − λ_step) + σ(x) · (1 − I_n)
```

Here λ is dimensionless per integration step. Each call to `integrateStep` multiplies the
decaying component by `(1 − λ)`.

**Dimensional interpretation**: λ has no time dimension. It is "fraction of intensity lost per
0.25 s step". The half-life in steps is `ln(2) / λ_step`, the half-life in game-seconds is
`0.25 × ln(2) / λ_step`.

**Half-lives under Formulation A** (at the fixed 0.25 s step):

| Aspect | λ_step | Half-life (steps) | Half-life (game-s) | Half-life (game-min) |
|---|---|---|---|---|
| EXTRACTIVE | 0.001 | 693 | 173.3 | 2.89 |
| COMBATIVE | 0.002 | 347 | 86.7 | 1.44 |
| THERMAL | 0.0015 | 462 | 115.5 | 1.93 |
| ARCANE | 0.001 | 693 | 173.3 | 2.89 |
| BIOLOGICAL | 0.001 | 693 | 173.3 | 2.89 |
| HYDROLOGICAL | 0.0012 | 578 | 144.5 | 2.41 |

**Euler error vs exact per-step recurrence** `(1−λ)^n` vs `e^{-nλ}`: ≤ 0.223% (measured, WP3-B).
The implementation is numerically faithful to this formulation.

**Behaviour under variable timestep**: if the step duration ever changed (it currently cannot),
the half-life in real seconds would change proportionally. This formulation has no timestep
invariance.

---

### Formulation B — Continuous-time decay (dt-correct)

```
I(t + Δt) = I(t) · e^{-λ_time · Δt}  +  σ(x) · (1 − I(t))
```

Here λ_time has units of inverse seconds (s⁻¹). The decay per step equals
`e^{-λ_time · 0.25}`. For the per-step formulation to match this at the current timestep,
one needs `λ_step ≈ λ_time · dt` (small-angle approximation), or more precisely
`1 − λ_step = e^{-λ_time · dt}`, giving:

```
λ_time = -ln(1 - λ_step) / dt
```

**Equivalent continuous-time rates from current per-step values**:

| Aspect | λ_step | λ_time (s⁻¹) | Half-life (s) | Half-life (min) |
|---|---|---|---|---|
| EXTRACTIVE | 0.001 | 0.004002 | 173.2 | 2.89 |
| COMBATIVE | 0.002 | 0.008008 | 86.6 | 1.44 |
| THERMAL | 0.0015 | 0.006005 | 115.5 | 1.93 |
| ARCANE | 0.001 | 0.004002 | 173.2 | 2.89 |
| BIOLOGICAL | 0.001 | 0.004002 | 173.2 | 2.89 |
| HYDROLOGICAL | 0.0012 | 0.004803 | 144.3 | 2.41 |

**Note**: at these small λ values, λ_time ≈ 4 × λ_step (since dt = 0.25), not λ_step.

The "nominal" reading `ln(2) / λ` treats λ as λ_time, yielding half-lives of:

| Aspect | "Nominal" half-life ln(2)/λ (s) | "Nominal" half-life (min) |
|---|---|---|
| EXTRACTIVE | 693.1 | 11.6 |
| COMBATIVE | 346.6 | 5.8 |
| THERMAL | 462.1 | 7.7 |
| ARCANE | 693.1 | 11.6 |
| BIOLOGICAL | 693.1 | 11.6 |
| HYDROLOGICAL | 577.6 | 9.6 |

These are **4× longer** than what the implementation delivers.

---

## 5. Independently reproduced WP3-B arithmetic

WP3-B reports EXTRACTIVE (λ=0.001) half-life at 173.250 s measured, 693.147 s nominal. Ratio = 4.000.

**Independent check**:
- Steps to 50% crossing: ln(2) / (-ln(1 − 0.001)) = ln(2) / 0.001000500... ≈ 692.7 steps
  (continuous approximation). Discrete: first n where (1 − 0.001)^n < 0.5 → n = ceil(ln 0.5 / ln 0.999) = ceil(692.65) = 693 steps.
- 693 steps × 0.25 s/step = **173.25 s** ✓ matches WP3-B measured value.
- Ratio: 693.147 / 173.25 = **4.000** ✓ matches WP3-B.
- Effective λ_time = -ln(1 − 0.001) / 0.25 = 0.001000500 / 0.25 ≈ **0.004002 s⁻¹** ✓ matches WP3-B.

The 75% gap from the nominal analytical reading is confirmed. The implementation is correct for
Formulation A; the discrepancy is entirely a units/documentation mismatch against Formulation B.

---

## 6. The 75% figure explained correctly

WP3-B states the effective decay time is "approximately 75% shorter than the nominal interpretation".

More precisely:
- Nominal (Formulation B interpretation): half-life = ln(2) / λ_step ≈ 693 s
- Actual (Formulation A): half-life = 0.25 × ln(2) / λ_step ≈ 173 s
- Ratio: 173 / 693 = **0.250** — the actual is 25% of the nominal
- The actual is therefore 75% shorter than the nominal

This arises because the step duration dt = 0.25 means the actual rate is 4× the nominal rate
when λ_step is mistakenly interpreted as λ_time.

---

## 7. Comparison to exposure filter

The exposure low-pass filter in the same method *does* incorporate dt:

```java
double alpha = Math.min(1.0, dt / tau);  // tau = 25.0 s (exposureTauSeconds)
```

This makes the exposure filter dimensionally correct: its time constant is `tau` seconds regardless
of the step duration. The inconsistency is therefore **localised to the decay term** within the same
method. The exposure filter serves as evidence that the dt-correct pattern was available and used,
making the absence of dt in the decay term a documentation/definition gap rather than an oversight.

---

## 8. Impact on existing tests and downstream systems

The existing tests (`ModalState`, the WP3-B harness) were written against the actual implementation
(Formulation A). They assert the correct Formulation A behaviour. Any change to Formulation B would
change the half-lives by a factor of 4× and would break those tests.

Downstream systems affected by modal intensity:
- `MobConditioningEngine.evaluateHostile()` — BAND_MODAL threshold (HOSTILE_MODAL band: 0.40→0.30)
- `SubstrateInterpretationEngine.computeSemantics()` — `combativeIntensity` derivation
- Historical experiment results (WP3-B, WP4, any experiment involving modal state)

---

## 9. Decision options

### Option X — Formalise Formulation A (per-step λ); update documentation only

λ is declared to be dimensionless per 0.25 s integration step. The implementation is correct.
No code changes. The docstring is updated to state: "λ is per integration step (0.25 s), not
per second. Half-life = 0.25 × ln(2) / λ ≈ 173 s for λ = 0.001."

**Preserves existing numerical behaviour**: YES  
**Changes effective decay speed**: NO  
**Requires coefficient conversion**: NO  
**Persistence or migration changes**: NO  
**Affects existing tests**: NO (tests already use Formulation A behaviour)  
**Affects historical experiment comparisons**: NO  
**Requires versioned semantic change**: NO  

**Risk**: the λ values are now correctly defined as per-step parameters, but they are not
intuitive (0.001 per 0.25 s is not a natural unit for a game designer). Future parameter choices
must be made in per-step units.

---

### Option Y — Convert to Formulation B (dt-correct); update λ values and documentation

Change the decay term to `params.decayRate(aspect) * dt * I`, making λ a per-second rate.
To preserve the existing half-lives exactly, λ values must be converted:

```
λ_new (per-second) = λ_old (per-step) / dt = λ_old / 0.25 = 4 × λ_old
```

New values to preserve current behaviour:

| Aspect | λ_old (per-step) | λ_new (per-second) |
|---|---|---|
| EXTRACTIVE | 0.001 | 0.004 |
| COMBATIVE | 0.002 | 0.008 |
| THERMAL | 0.0015 | 0.006 |
| ARCANE | 0.001 | 0.004 |
| BIOLOGICAL | 0.001 | 0.004 |
| HYDROLOGICAL | 0.0012 | 0.0048 |

**Preserves existing numerical behaviour**: YES (if coefficients are converted correctly)  
**Changes effective decay speed**: NO (if conversion is correct)  
**Requires coefficient conversion**: YES  
**Persistence or migration changes**: NO (intensities and exposures are stored; λ is not persisted)  
**Affects existing tests**: YES — tests that assert specific decay step counts would need updating  
**Affects historical experiment comparisons**: NO (numerical behaviour is preserved)  
**Requires versioned semantic change**: YES — the production equation and AspectType constants both change  

**Benefit**: makes the implementation consistent with `SpatialTrafficLedger` and with the
analytical `I(t) = I(0)·e^{-λt}` reading. Future parameter choices use natural per-second units.

**Risk**: requires a sanctioned production code change and careful coefficient conversion.
Any error in conversion changes the numerical behaviour and breaks the AWE-7 reference.

---

## 10. Recommendation

**Recommended**: **Option X — Formalise Formulation A; documentation only.**

**Rationale**:
1. The existing numerical behaviour is correct and consistent. No experiment or gameplay observation
   has identified the current half-lives (173 s for EXTRACTIVE at λ=0.001) as problematic.
2. Option Y requires a production equation change, coefficient conversion, and test updates during
   a live validation campaign. The risk of introducing a numerical regression is real and the benefit
   (more intuitive units) is purely cosmetic at this stage.
3. The campaign's existing AWE-7 reference digest (`a642c663…`) was generated under Option X
   behaviour. Option Y, even with correct conversion, would require re-running the full attribution
   matrix to verify numerical equivalence.
4. The documentation change (Option X) is sufficient to remove the ambiguity without any numerical
   risk.
5. If the owner later wishes to adopt Formulation B, that is a sanctioned production change to be
   scheduled outside the live campaign, with a fresh AWE verification run.

**The recommendation is not an approval.** This decision requires the owner to explicitly choose
which interpretation of λ is authoritative for UTD.

---

## 11. Owner approval

| Field | Value |
|---|---|
| **Status** | `RECOMMENDATION_READY` |
| **Recommended option** | Option X — formalise Formulation A (per-step λ); update documentation only |
| **Alternative** | Option Y — convert to Formulation B (requires production code change + coefficient conversion + test updates; must not occur during the live campaign) |
| **Owner decision** | ☐ APPROVE Option X (documentation only) / ☐ APPROVE Option Y (sanctioned code change, deferred post-campaign) / ☐ DEFER |
| **Approval date** | _(to be filled by owner)_ |
| **Implementation authorization** | Option X: documentation only — no code change required. Option Y: requires separate implementation authorization, production code change, and re-verification. |
| **Blocks** | Neither option blocks the live campaign. Option Y must NOT be implemented during the campaign. |
| **Configuration records required** | All live experiments must record the λ values actually in use (from `AspectType.defaultDecayRate`). |

---
**RATIFICATION NOTE (2026-12-05)**: Owner approved Option X. Javadoc updated in `ModalState.java` and `AspectType.java`. Runtime recurrence and all λ values unchanged. Test suite: 1,659 tests, 0 failures.
