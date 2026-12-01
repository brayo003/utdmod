# AWE-2 — Environmental Process Model

**Repository:** `/home/lenovo/Git/new_world`
**Baseline commit:** `6a997755b235f5bd84590bc8d583b8cd8560973e` (uncommitted work continues on top)
**Date:** 2026-11-18
**Stage:** AWE-2, bounded environmental processes and resource turnover.
**Implementation:** `src/main/java/com/utdmod/environment/EnvironmentalProcess.java`,
`EnvironmentalScheduler.java`.
**Machine-readable evidence:** `analysis/AWE2_VALIDATION/`.

---

## 1. Purpose and boundary

AWE-1 produced a deterministic initial `E`. AWE-2 makes `E` evolve through bounded endogenous
processes while preserving every architectural constraint:

- the existing `EnvironmentalState` and `LocalEcologyState` are extended, not duplicated;
- `FieldDerivative` and the substrate equations are untouched;
- no endogenous substrate forcing, no succession, no stage timers, no block placement;
- no `java.util.Random` or uncontrolled randomness;
- no second simulation engine for experiments (the reference evidence harness calls these same
  production classes).

AWE-2 is deliberately **not** succession. It supplies the growth, mortality, litter, decomposition
and nutrient dynamics that AWE-2.5 will use to derive primary and secondary succession.

---

## 2. State variables

| Variable | Meaning | Unit / scale | Source | Processes affecting it |
|---|---|---|---|---|
| `P` | Pioneer vegetation fractional cover | `[0,1]` cover index | AWE-1 initialization | growth, mortality |
| `G` | Grass / herbaceous fractional cover | `[0,1]` cover index | AWE-1 initialization | growth, mortality |
| `Hs` | Shrub fractional cover | `[0,1]` cover index | AWE-1 initialization | growth, mortality |
| `V` | Tree / large-vegetation fractional cover | `[0,1]` cover index | AWE-1 initialization | growth, mortality |
| `N` | Nutrient availability index | `[0,1]` availability index | AWE-1 initialization | growth consumption, decomposition recycling, leaching, litter overflow |
| `L` | Litter / organic-matter pool | `[0,1]` normalized pool | AWE-1 initialization | mortality input, decomposition, overflow |
| `C` | Habitat complexity | `[0,1]` derived index | AWE-1 stored; AWE-2 recomputes every step | **derived**, not integrated |

### 2.1 Representation decisions and limitations

1. **Cover is not biomass.** `P, G, Hs, V` are fractional cover indices with the invariant
   `P + G + Hs + V <= 1`. AWE-2 treats one unit of cover as one normalized biomass unit inside a
   chunk (unit-density assumption). This keeps the AWE-1 representation and adds no new biomass
   dimensions. It is an explicit limitation: the model cannot represent a tall dense canopy and a
   short sparse sward at the same fractional cover with different biomass.
2. **`N` is not a conserved mass.** It is an availability index. Growth consumes it, decomposition
   returns a fraction, and leaching removes a fraction. Conservation is therefore accounting-based,
   not mass-based.
3. **`L` is a normalized organic-matter pool.** Mortality transfers cover to litter at 1:1 in
   normalized units. The pool is capped at 1; overflow is 50% rapidly mineralized to `N` and 50%
   lost. This prevents silent overflow.
4. **`C` is derived.** It is recomputed at the end of every step as
   `C = 0.50·V + 0.30·Hs + 0.20·G`. The field remains persisted for compatibility and inspection but
   has no independent derivative, so AWE-2 introduces no eighth state variable.

No existing variable was silently reinterpreted; the cover/biomass and index/mass distinctions are
stated here and in the source Javadoc.

---

## 3. Time model

| Concept | Value |
|---|---|
| Minecraft tick | 0.05 simulated seconds (20 TPS) |
| Existing region ecology gate | every 4 ticks, one region per gate |
| Existing selected chunks per region step | 2 (`CHUNKS_PER_REGION`) |
| Environmental step | one call to `EnvironmentalProcess.step(...)` for one chunk |
| Minimum gap per chunk | 20 ticks = **1.0 s** (`EnvironmentalScheduler.MIN_INTERVAL_TICKS`) |
| Maximum interval per call | **30 s** (`MAX_ELAPSED_SECONDS`) |
| Internal substep | at most **0.5 s**, at most 60 substeps |

A chunk is stepped only when the existing region lifecycle selects it. Selection can skip a chunk, so
the interval is **elapsed simulated time since that chunk's previous environmental step**, not a
fixed one-step constant. Per-chunk cadence is stored in `LocalEcologyState.environmentLastStepTick`.

A first call after initialization records the baseline tick and does not simulate. Calls within one
second are ignored. A null/unloaded context defers the step without advancing the tick. True dormant
catch-up beyond 30 s is explicitly reserved for AWE-6; AWE-2 never simulates an unbounded absence.

---

## 4. Environmental drivers

From the persisted `EnvironmentContext` sampled by the production adapter:

```
tempSuit   = clamp01(1 - |T - 0.55| / 0.55)
moisture   = clamp01(context.moisture)
substrate  = clamp01(context.substrateQuality)
water      = clamp01(context.waterProximity)

envSuit    = clamp01(0.35·tempSuit + 0.30·moisture + 0.20·substrate + 0.15·water)
fertility  = clamp01(0.45·substrate + 0.25·moisture + 0.15·tempSuit + 0.10·water + 0.05·envSuit)
stress     = clamp01(1 - envSuit)
capacity   = clamp01(0.25 + 0.90·envSuit)
nSat       = N / (N + 0.15)
```

Example values:

| Context | tempSuit | moisture | substrate | water | envSuit | capacity |
|---|---:|---:|---:|---:|---:|---:|
| fertile | 0.818 | 0.85 | 0.95 | 0.70 | 0.836 | 1.000 |
| temperate | 0.818 | 0.55 | 0.80 | 0.40 | 0.644 | 0.830 |
| barren | 0.636 | 0.15 | 0.15 | 0.05 | 0.305 | 0.524 |
| desert | 0.273 | 0.05 | 0.25 | 0.02 | 0.163 | 0.397 |
| mountain | 0.545 | 0.45 | 0.18 | 0.10 | 0.377 | 0.589 |
| polar | 0.091 | 0.60 | 0.45 | 0.30 | 0.356 | 0.570 |

---

## 5. Process equations

All rates are **per simulated second**. `dt` is the substep in seconds.

### 5.1 Mortality

```
mFactor     = clamp(0.20 + 0.80·stress, 0.20, 1.00) · (1 + 0.75·(1 - nSat))
mortality_i = x_i · (1 - exp(-m_i · mFactor · dt))
```

| Class | `m_i` (s⁻¹) |
|---|---:|
| Pioneer | 0.008 |
| Grass | 0.006 |
| Shrub | 0.004 |
| Tree | 0.003 |

The exponential form is exact for first-order removal, so `mortality_i <= x_i` by construction. The
factor rises with environmental stress and with nutrient scarcity.

### 5.2 Litter production and overflow

```
litterInput   = Σ mortality_i
rawLitter     = L + litterInput
litterOverflow= max(0, rawLitter - 1)
L             = min(1, rawLitter)
N            += 0.50 · litterOverflow
```

### 5.3 Decomposition

```
decompSuit  = clamp01(0.5·moisture + 0.5·tempSuit)
decomposed  = L · (1 - exp(-0.006 · (0.25 + 0.75·decompSuit) · dt))
recycled    = 0.55 · decomposed
N          += recycled
loss        = 0.45 · decomposed
L          -= decomposed
```

### 5.4 Leaching

```
leached  = N · (1 - exp(-0.002 · dt))
N       -= leached
```

### 5.5 Growth

Class suitability:

```
pioneerSuit = clamp01(0.35 + 0.65·stress)
grassSuit   = clamp01(0.30 + 0.70·envSuit)
shrubSuit   = clamp01(0.15 + 0.85·fertility·(0.5 + 0.5·moisture))
treeSuit    = clamp01(0.05 + 0.95·fertility·moisture)
```

Unconstrained demand:

```
capacityFactor = max(0, 1 - (P+G+Hs+V) / capacity)
demand_i = r_i · x_i · envSuit · nSat · classSuit_i · capacityFactor · dt
```

| Class | `r_i` (s⁻¹) | nutrient cost per cover unit |
|---|---:|---:|
| Pioneer | 0.012 | 0.20 |
| Grass | 0.020 | 0.25 |
| Shrub | 0.010 | 0.35 |
| Tree | 0.005 | 0.45 |

Two projections are applied in order:

1. **Capacity projection.** If `Σ demand_i > capacity - (P+G+Hs+V)`, all demands are scaled by the
   same factor so total cover cannot exceed `capacity`.
2. **Nutrient projection.** `cost = Σ demand_i · cost_i`. If `cost > N`, all demands are scaled by
   `N/cost`, and the actual cost becomes exactly `N`.

Then `x_i += demand_i` and `N -= cost`. Demand is zero when existing cover is zero: **AWE-2 does not
perform primary establishment.** That is AWE-2.5.

### 5.6 Derived complexity

```
C = clamp01(0.50·V + 0.30·Hs + 0.20·G)
```

---

## 6. Update order per substep

1. Read state and context; compute `envSuit`, `fertility`, `stress`, `capacity`, `nSat`.
2. Apply mortality to `P, G, Hs, V`; add exactly that amount to litter; handle pool overflow.
3. Decompose the litter pool; add `recycled` to `N`; remove `decomposed` from `L`.
4. Leach `N`.
5. Compute growth demand from the **post-mortality** state, project to capacity headroom, project to
   the available nutrient budget, apply growth and subtract the nutrient cost.
6. Recompute `C`.
7. Write through `EnvironmentalState.setValues(...)`, which re-applies bounds and the cover partition.

The order matters: growth is last so it cannot consume nutrients that mortality/decomposition have not
yet released, and so the same nutrient unit is not consumed twice.

---

## 7. Numerical integration

| Property | Rule |
|---|---|
| Integrator | Bounded explicit map with closed-form exponential transfer terms |
| Outer step | `min(30 s, elapsed)`; `n = ceil(total / 0.5 s)`, `n ∈ [1,60]`; `dt = total/n` |
| Mortality | Exact first-order fraction, `x·(1-e^{-k·dt})`, never exceeds `x` |
| Decomposition | Exact first-order fraction, never exceeds `L` |
| Leaching | Exact first-order fraction, never exceeds `N` |
| Growth | Explicit bounded demand with capacity and nutrient projection |
| Clamping | Central `setValues` clamp and cover partition; no hidden rescue of an unstable equation |
| Drift | No accumulated hidden state beyond the persisted seven variables and the step tick |

Stability conditions: `r_i·dt`, `m_i·dt`, `0.006·dt`, and `0.002·dt` are all `<< 1` at the 0.5 s
maximum substep. Exponential terms are unconditionally bounded. Growth projections make overshoot
impossible even for the largest tested interval (30 s, 60 substeps).

---

## 8. Equilibrium behaviour

The model has no imposed equilibrium. It emerges from the balance of:

- logistic-like capacity limitation (`capacityFactor`),
- nutrient limitation (`nSat` and the nutrient projection),
- mortality increasing with stress and nutrient scarcity,
- litter production feeding decomposition and recycling,
- leaching removing nutrients.

A suitable environment converges to a bounded interior state; a hostile environment declines toward
low cover and low nutrients. Neither is hardcoded as a stage sequence. No `bare → grass → shrub →
tree` transition exists in AWE-2.

Observed fertile equilibrium (15 500 s, production implementation): cover `0.740`, `N = 0.278`,
`L = 0.353`, with late-window spans below `7e-6`. See `AWE2_VALIDATION_REPORT.md` E8.

---

## 9. Spatial interface prepared for AWE-4

AWE-2 does not transport anything between chunks. It is deliberately local:

- the step signature is `(state, context, elapsedSeconds)`; a future `Q` neighbour argument can be
  added without changing state ownership;
- there is no global mutable state and no dependence on chunk processing order;
- AWE-1 already supplies deterministic spatial variation.

No spatial coupling was introduced just to manufacture diversity.

---

## 10. Separation from AWE-2.5 and AWE-3

| Concern | AWE-2 | Later stage |
|---|---|---|
| Growth from existing cover | Implemented | — |
| Growth from zero cover (primary establishment) | **Not implemented** | AWE-2.5 |
| Competition / replacement between classes | **Not implemented** | AWE-2.5 |
| Disturbance-dependent recovery | **Not implemented** | AWE-2.5 |
| Substrate forcing `G_endo` | **Not implemented** | AWE-3 |
| Neighbour transport | **Not implemented** | AWE-4 |
| Block placement | **Not implemented** | AWE-5 |
| Dormant catch-up | **Not implemented** | AWE-6 |

The AWE-1 initial vegetation remains distinguishable from later establishment because AWE-2 never
creates a class from zero. AWE-2.5 can therefore identify a genuinely unvegetated environment.
