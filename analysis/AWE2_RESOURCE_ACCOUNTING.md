# AWE-2 — Resource Accounting

**Repository:** `/home/lenovo/Git/new_world`
**Baseline commit:** `6a997755b235f5bd84590bc8d583b8cd8560973e`
**Date:** 2026-11-18
**Stage:** AWE-2, bounded environmental processes and resource turnover.
**Implementation under audit:** `src/main/java/com/utdmod/environment/EnvironmentalProcess.java`
**Evidence:** `analysis/AWE2_VALIDATION/experiments.csv`, `trajectories.csv`, `SUMMARY.txt`
**Companion documents:** `AWE2_ENVIRONMENTAL_PROCESS_MODEL.md`, `AWE2_VALIDATION_REPORT.md`,
`AWE2_PERFORMANCE_REPORT.md`

---

## 1. Purpose

This document states exactly what is created, moved, stored and lost by the AWE-2 process model. It
exists to answer one question: **does the model conserve or explicitly account for every quantity it
touches, or does it silently create or destroy value?**

The short answer is: every *within-step* transfer is accounted for by construction, and every loss is
an explicit, named term. Nutrient conservation is **not** closed as a physical mass budget, because
`N` is an availability index and biomass does not carry an explicit nutrient stock. That limitation
is stated in §8 rather than hidden.

---

## 2. Unit conventions

| Quantity | Unit in the model | Physical interpretation |
|---|---|---|
| `P, G, Hs, V` | cover index `[0,1]` | fractional areal cover, treated as unit-density biomass proxy |
| Cover growth / mortality | cover units per step | same unit as the class it changes |
| `N` | availability index `[0,1]` | plant-available nutrient, not a mass |
| `L` | normalized pool `[0,1]` | organic matter available for decomposition |
| Nutrient cost | `N`-index units per cover unit | see per-class coefficients in §6 |
| `C` | derived index `[0,1]` | habitat complexity, no independent budget |

All rates are per **simulated second**. A step of `Δt` seconds applies the rate over `Δt`, split into
substeps of at most 0.5 s.

---

## 3. Cover / biomass transfers

### 3.1 Growth (source: `N`, sink: cover classes)

For each class `i ∈ {P, G, Hs, V}`:

```
raw_i = r_i · x_i · envSuit · nSat · classSuit_i · capacityFactor · Δt
```

Growth is applied only after two projections (see `AWE2_ENVIRONMENTAL_PROCESS_MODEL.md` §5.5):

1. capacity projection — total growth may not exceed `capacity − Σx_i`;
2. nutrient projection — total nutrient cost may not exceed `N`.

Growth can never be negative, can never reduce a class, and is zero when the class is zero. AWE-2
therefore performs **no primary establishment**: a class cannot be created from nothing.

### 3.2 Mortality (source: cover classes, sink: litter)

```
mortality_i = x_i · (1 − exp(−m_i · mFactor · Δt))
```

The exponential fraction is in `[0,1)`, so `mortality_i < x_i` for all finite inputs. A class can
approach zero but is never driven negative.

### 3.3 Derived complexity (no budget)

`C = clamp01(0.50·V + 0.30·Hs + 0.20·G)`. `C` is recomputed, never accumulated, and therefore has no
conservation obligation. It is a read-only summary of vegetation structure.

---

## 4. Mortality → organic matter production

The production model requires that organic matter never appears without an identified source. AWE-2
enforces this as a strict 1:1 transfer in normalized units:

```
litterInput = Σ mortality_i
```

There is no separate "litter creation" term. Litter can only come from cover that existed.

### E5 evidence (controlled mortality input)

Input: `P=0.20, G=0.20, Hs=0.10, V=0.05, N=0.40, L=0.0`, barren context, `Δt = 1 s`.

| Quantity | Measured value |
|---|---:|
| cover removed (`before − after`) | `0.00304096582344` |
| `mortality` flux | `0.00304096582344` |
| `litterInput` flux | `0.00304096582344` |
| `litter + decomposed + overflow` | `0.00304096582344` |

The cover removed equals the mortality flux equals the litter input equals the post-step litter
balance, to the printed precision. **Verdict: PASS** for 1:1 mortality → litter accounting.

---

## 5. Litter pool and overflow

The litter pool is capped at `1.0`. Because mortality continues to add to `L` even near the cap, the
model must define what happens to the excess:

```
rawLitter      = L + litterInput
litterOverflow = max(0, rawLitter − 1)
L              = min(1, rawLitter)
N             += 0.50 · litterOverflow      // rapid mineralization
loss           = 0.50 · litterOverflow      // documented loss
```

Overflow is not silently discarded. Half returns to the nutrient availability index and half is an
explicit loss. In the tested state space (`E12`, 3 750 states × 100 steps) no state reached the
litter cap, so overflow was exercised only by construction, not by a saturated trajectory. This is
recorded as a coverage limitation in §8.

---

## 6. Nutrient consumption

Growth consumes the availability index at a class-specific cost per cover unit:

| Class | `r_i` (s⁻¹) | Cost (N-index per cover unit) |
|---|---:|---:|
| Pioneer | 0.012 | 0.20 |
| Grass | 0.020 | 0.25 |
| Shrub | 0.010 | 0.35 |
| Tree | 0.005 | 0.45 |

```
cost = Σ demand_i · cost_i
```

The nutrient projection guarantees `cost ≤ N` by scaling all class demands by `N / cost` when
necessary. After the step, `N` is reduced by exactly the cost actually applied. A class cannot
consume nutrient that is not available, and the same nutrient unit cannot be spent twice because all
growth demands are computed against a single nutrient budget.

High construction cost for trees (0.45) is the mechanism by which nutrient-poor environments stay
dominated by cheap pioneer/grass cover rather than instantly growing trees. It is a modelled
allocation cost, not a scripted succession rule.

---

## 7. Decomposition and nutrient recycling

```
decompSuit = clamp01(0.5·moisture + 0.5·tempSuit)
decomposed = L · (1 − exp(−0.006 · (0.25 + 0.75·decompSuit) · Δt))
recycled   = 0.55 · decomposed
loss       = 0.45 · decomposed
L         -= decomposed
N         += recycled
```

Decomposition removes exactly `decomposed` from `L` (never more than exists) and splits that amount
into a recycled fraction (55%) and an explicit loss fraction (45%). The 45% loss is the primary
reason repeated cycling cannot manufacture unlimited nutrients.

### E6 evidence (decomposition responds to environment)

Input: `L=0.80, N=0.20`, zero vegetation, `Δt = 20 s`.

| Context | `decomposed` | litter after | recycled (`0.55·decomposed`) |
|---|---:|---:|---:|
| fertile | `0.0797894888672` | `0.720210511133` | `0.043884` (derived) |
| barren | `0.0506356123864` | `0.749364387614` | `0.027850` (derived) |

Fertile decomposition exceeds barren decomposition by ~57.6%, and each `L_after = 0.80 − decomposed`
exactly. **Verdict: PASS.**

### E7 evidence (recycling replenishes but does not run away)

Input: `L=0.90, N=0.05`, zero vegetation, fertile context, stepped for 200 s then a further 4 000 s.

| Quantity | Measured value |
|---|---:|
| `recycled` over first 200 s | `0.321898877927` |
| `N` start | `0.0500` |
| `N` maximum | `0.301391249044` |
| `N` final (after 4 400 s) | `0.000190888939847` |
| `L` final | `2.35413235414e-10` |

Recycling raised `N` from 0.05 to a peak of 0.301 as litter decomposed. With no new litter input, the
pool emptied and continued leaching drove `N` back toward zero. The system never exceeded the
nutrient cap and never regenerated resources without a source. **Verdict: PASS** for bounded
recycling.

---

## 8. Explicit losses

AWE-2 has three named loss channels. None is a silent disposal.

| Loss channel | Magnitude | Trigger |
|---|---|---|
| Decomposition loss | `0.45 · decomposed` | every decomposition event |
| Litter overflow loss | `0.50 · litterOverflow` | litter pool at cap |
| Nutrient leaching | `N · (1 − exp(−0.002·Δt))` | every step, fertile or not |

Leaching is the only continuous loss. It guarantees that a closed loop of
growth → mortality → decomposition → recycling cannot be a perpetual-motion nutrient source: some
nutrient always leaves the availability pool.

### Accounting limitations (stated, not concealed)

1. **`N` is an availability index, not a conserved mass.** Nutrient consumed by growth leaves the
   availability pool and is not stored as an explicit nutrient stock inside biomass. It returns only
   indirectly when that biomass dies and its litter decomposes, at a fixed 55% efficiency. The model
   therefore does **not** close a physical nutrient mass budget. It closes a *process* budget: every
   change to `N` in a step is attributable to a named term (growth cost, recycle, overflow
   mineralization, leach).
2. **Litter has no variable nutrient content.** All litter decomposes at the same fractional rate
   regardless of which class produced it. This is a deliberate simplification for AWE-2; class-
   specific litter quality is a candidate for AWE-2.5/3.
3. **Cover is a biomass proxy.** Because one unit of cover is one normalized biomass unit, the model
   cannot distinguish biomass from areal cover. A dense low sward and a sparse tall canopy at equal
   fractional cover have equal modelled biomass.
4. **Litter overflow was not reached by a saturated trajectory.** It is implemented and bounded but
   was only exercised structurally, not by a run that actually hit `L = 1`. Flagged as a coverage gap.
5. **No spatial transport.** Resources do not move between chunks in AWE-2. Each chunk's budget is
   closed locally (except for the named losses). Neighbour transport is AWE-4.

---

## 9. Per-step accounting summary

For one substep, the complete set of state changes is:

```
ΔP, ΔG, ΔHs, ΔV  = +growth_i − mortality_i
ΔL               = +Σmortality_i − decomposed − litterOverflow
ΔN               = +0.50·litterOverflow + 0.55·decomposed − cost − leached
ΔC               = recomputed (no budget)
```

Every term on the right is either a measured flux in `FluxReport` or a documented constant times a
measured flux. `FluxReport` exposes `growth, mortality, litterInput, litterOverflow, decomposed,
recycled, leached, consumed, capacity, elapsedSeconds, substeps`, so an external checker can
reconstruct the budget without re-deriving the equations. E5 and E12 use exactly this to verify
balance.

---

## 10. Verdict

| Accounting requirement | Verdict | Basis |
|---|---|---|
| Mortality → litter is 1:1 | **PASS** | E5 exact equality |
| Cover is never created by mortality | **PASS** | E5, E12 |
| Decomposition removes only existing litter | **PASS** | E6 (`L_after = L − decomposed`) |
| Nutrient consumption is bounded by availability | **PASS** | E4, E12, nutrient projection |
| Recycling replenishes but cannot run away | **PASS** | E7 (peak then decline) |
| All losses are named and quantified | **PASS** | §8 table, implemented terms |
| Physical nutrient mass conservation | **NOT CLAIMED** | `N` is an availability index; see §8.1 |
| Litter overflow reached by a run | **NOT EXERCISED** | structural only; see §8.4 |

Engineering verdict: **PASS** for process-level accounting. Mass-level nutrient conservation is
explicitly out of scope and is documented as a limitation, not presented as a result.
