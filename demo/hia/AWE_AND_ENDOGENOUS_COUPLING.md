# AWE and Endogenous Coupling — Analysis

This document explains the AWE ecological pipeline, how it evolves internally, how it
connects to the substrate through the endogenous coupling, and why that coupling exists.

---

## 1. Why AWE exists at all

The substrate field (A, M, D, B, S) records what agents do to a cell — mining, combat,
movement, ritual. Without anything else, that field would describe a purely cultural history:
the land remembers human activity but nothing about the land itself.

That creates a problem. A dense forest and a bare stone plateau should feel different to the
substrate even before any player touches them. After a player clears a forest, the land should
carry an ecological scar that affects its substrate differently from a site that was always
bare. When a player stops visiting, the ecology should recover on its own timescale — and that
recovery should slowly feed back into the field, pulling Memory and Depth back up even without
new disturbances.

AWE (Adaptive World Ecology) is the system that gives the substrate a natural baseline to work
against. It is the land's own history, independent of player activity.

---

## 2. The AWE pipeline — stages

AWE is not one system. It is a stack of layers built on each other, each adding a capability
the previous layer could not handle.

### AWE-1: Environmental state initialisation

Each cell is seeded once from its biome context. The seven environmental variables are set to
biome-appropriate starting values:

```
pioneer, grass, shrub, tree      (cover partition, sum ≤ 1)
nutrients                        (soil fertility)
litter                           (decomposable organic matter)
habitatComplexity                (structural diversity index)
```

This runs once. After seeding, `isInitialized = true` and the cell enters AWE-2.

### AWE-2: Continuous ecological process

`EnvironmentalProcess.step()` runs every environmental tick on each initialized cell.
It owns the continuous dynamics:

- **Growth** — each cover class grows proportional to its existing cover, modified by
  nutrients, moisture, temperature, and substrate quality. Rate is first-order: no cover
  means no growth (cannot start from zero).
- **Mortality** — each class dies at a background rate modulated by stress.
- **Litter production** — dying biomass enters the litter pool.
- **Decomposition** — litter decays into nutrients.
- **Nutrient turnover** — nutrients are consumed by growth and replenished by decomposition.

AWE-2 handles everything that is proportional to existing cover. It cannot handle colonisation
of empty ground, competition between classes, disturbance pulses, or the durable soil record.

### AWE-2.5: Succession

`SuccessionProcess.step()` runs after AWE-2 each tick. It adds four capabilities:

**1. Establishment** — a class with zero cover can appear when conditions permit. The gate
is a compound of environmental suitability, soil maturity, and nutrient availability.
Each class requires progressively more soil to establish:

```
pioneer:  no soil requirement (colonises bare ground)
grass:    soil ≥ 0.06   (grass soil threshold)
shrub:    soil ≥ 0.18
tree:     soil ≥ 0.40
```

This means succession cannot skip stages unless soil has already developed — a barren
disturbed site must grow pioneer first, accumulate organic matter, build soil, then grass
can establish, and so on. The order emerges from thresholds, not from a fixed timer.

**2. Competition / replacement** — cover transfers between classes based on competitive
advantage. The advantage is context-dependent:

```
pioneer advantage  = 0.35 + 0.65 · stress        (favoured in hostile conditions)
grass advantage    = (0.30 + 0.70 · envSuit)
                   · (1 − 0.30 · canopy)          (suppressed under tall canopy)
shrub advantage    = (0.15 + 0.85 · fertility · moisture) · (0.45 + 0.55 · soil)
tree advantage     = (0.05 + 0.95 · fertility · moisture) · (0.15 + 0.85 · soil)
                   + 0.20 · soil
```

No universal ordering exists. In a dry barren context, pioneer and grass stay dominant
indefinitely. In a moist, fertile, well-developed soil, trees eventually win.

**3. Disturbance** — a pulse of energy removes cover proportional to class vulnerability:

```
severity   = 1 − exp(−0.90 · energy)
removed_V  = tree · severity · 0.95    (trees most vulnerable)
removed_H  = shrub · severity · 0.85
removed_G  = grass · severity · 0.70
removed_P  = pioneer · severity · 0.55
```

Removed cover goes into litter (capped at 1.0, overflow partly mineralised). Soil maturity
takes an exponential hit:

```
soil_loss = 1 − exp(−0.80 · energy)
soil_new  = soil · (1 − soil_loss)
```

**4. Soil maturity** — the single durable persistence variable that distinguishes primary
from secondary succession:

```
formation = 0.030 · organic · (1 − soil) · dt
erosion   = 0.003 · (1 − cover) · stress · soil · dt
soil_new  = soil + formation − erosion
```

where `organic = 0.60 · litter + 0.40 · cover`. Soil forms when organic matter is present
and space exists. It erodes only on bare, stressed ground. This means a site that was once
forested retains elevated soil maturity even after disturbance, enabling faster recovery
than a site that was always bare.

### AWE-4: Spatial ecology transport

`SpatialEcologyTransport` computes neighbour propagule pressure. A cell adjacent to an
established population receives a propagule bonus that is composed with its local gate as
complementary probabilities:

```
gate_combined = 1 − (1 − local_gate) · (1 − neighbour_pressure)
```

This cannot exceed 1 and is an exact no-op when neighbour pressure is zero. It makes
succession propagate spatially — a forest edge advances into adjacent clearings faster than
those clearings could self-colonise.

---

## 3. How endogenous coupling connects AWE to the substrate

### The two signals

After each AWE tick, `EcologicalEndogenousCoupling.signal()` reads the environmental and
succession state and produces two scalar signals in [0, 1]:

```
organic   = 0.60 · litter + 0.40 · soilMaturity
structure = 0.65 · soilMaturity + 0.35 · min(1, tree + 0.5 · shrub)
```

**organic** — combines current decomposable organic input (litter) with the durable soil
record. It represents how much retained organic legacy the cell has. The 0.60/0.40 split
mirrors the succession legacy formula: current organic matter weighted more than stored,
because Memory responds to the present state of organic flux, not purely to history.

**structure** — combines the durable soil stock with standing woody biomass (trees and
shrubs). It represents physical structural legacy: deep roots, standing wood, stable soil
chemistry. Herbaceous cover is excluded because it is transient and already represented
through the organic pathway.

### How they enter the substrate

`EndogenousCoupling.memorySource()` and `EndogenousCoupling.depthSource()` convert these
signals into additive increments applied inside the derivative at each integration step:

```
G_M = MEMORY_GAIN_PER_STEP · organic   · (1 − M / M_max)
G_D = DEPTH_GAIN_PER_STEP  · structure · (1 − D / D_dyn_max)
```

Both are bounded by the same logistic/capacity ceilings used by the intrinsic derivatives.
They cannot push M or D past their existing ceilings.

The gain constants are deliberately small:
- `MEMORY_GAIN_PER_STEP = 0.0004` — about 1.1% of the maximum intrinsic Memory formation
  per step (~0.036/step).
- `DEPTH_GAIN_PER_STEP = 0.00004` — about 1.6% of the maximum intrinsic Depth ledger
  per step (~0.00248/step).

These are not tuned for visual effect. They are sized so that sustained ecological development
over hundreds of hours contributes a meaningful but non-dominant addition to the substrate,
consistent with the timescale hierarchy: activation evolves over ticks, memory over hundreds
of ticks, depth over thousands.

### Why only M and D, not A, B, or S

The code comments state the design reasoning explicitly and it is worth quoting directly:

**A is excluded** because it is a transient perturbation-response variable. Standing ecology
must not generate perpetual activation. Physical disturbance already enters A through the
external input path. A forest that has been standing undisturbed for years should not be
producing activation — it should have elevated Memory and Depth from its own history, but
not excitement.

**B is excluded** because it is a regional equilibrium estimator. Adding ecological forcing to
B would duplicate its existing aggregation of persistent local signals and create a feedback
loop without clear physical meaning.

**S is excluded** because it has a complete, calibrated balance law. An ecological offset
would silently recalibrate structural resistance without going through the gates (stability
timer, coherence, impulse damage) that give S its meaning.

---

## 4. The resulting causal chain

```
Biome context
    │
    ▼
AWE-1: Environmental initialisation (once)
    │
    ▼
AWE-2: Continuous growth / mortality / litter / decomposition (every eco tick)
    │
    ▼
AWE-2.5: Succession — establishment, competition, disturbance, soil maturity
    │
    ▼
AWE-4: Spatial propagule transport (neighbour edge effects)
    │
    ▼
EcologicalEndogenousCoupling.signal()
  → organic   = 0.60·litter + 0.40·soilMaturity
  → structure = 0.65·soilMaturity + 0.35·min(1, tree + 0.5·shrub)
    │
    ▼
EndogenousCoupling.memorySource() → G_M added to dM
EndogenousCoupling.depthSource()  → G_D added to dD
    │
    ▼
Substrate integration
  M accumulates ecological organic legacy
  D accumulates ecological structural legacy
    │
    ▼
SubstrateSemantics (derived from A, M, D, B, S, T)
  prosperityPotential, environmentalStability, ecologicalStress, ...
```

Player disturbance feeds back into this loop:

```
Player mines → external input U → elevated A and disturbance impulse
  → SuccessionProcess.applyDisturbance() removes cover, damages soil
  → reduced organic and structure signals
  → G_M and G_D drop toward zero
  → M and D no longer receive ecological support, relax toward intrinsic decay
  → semantics shift: ecologicalStress rises, environmentalStability falls
```

When the player stops and the land is left alone:

```
Pioneer colonises bare ground
  → litter accumulates → organic signal rises → G_M increases
Soil slowly rebuilds
  → structure signal rises → G_D increases
  → M and D receive ecological forcing again, partially rebuilding
  → semantics shift: recoveryState rises, ecologicalStress falls
```

---

## 5. What this means physically

The endogenous coupling is what makes the substrate have a natural resting state that varies
by location and history.

Without it, every cell would decay to exactly the same zero state when players leave. With it,
a cell in an old-growth forest with deep soil maturity and standing tree cover holds elevated
M and D even with no player input — not because of anything a player did, but because the land
itself has structural history. That cell feels Ancient before anyone visits it.

A degraded, strip-mined site loses its ecological legacy first (soil damage), then its
substrate depth relaxes (G_D drops), then its memory decays (G_M drops). The land forgets
its own history in roughly the same order it built it.

This creates a distinction that no purely player-driven system can produce: the difference
between a cell that has never been disturbed and a cell that was disturbed and then recovered.
Both may have the same player activity history (zero), but the recovered cell has higher soil
maturity, which produces higher organic and structure signals, which keep M and D slightly
elevated — the land remembers that it was once something, even if no player was there to see it.

---

## 6. Summary of AWE stages and their role

| Stage    | What it adds | Why the previous stage needed it |
|----------|-------------|----------------------------------|
| AWE-1    | Biome-seeded initial cover, nutrients, litter | Zero state has no ecological character |
| AWE-2    | Continuous growth, mortality, litter, decomposition | Proportional dynamics for existing cover |
| AWE-2.5  | Establishment from zero, competition, disturbance pulse, soil maturity | AWE-2 cannot start from zero, cannot transfer cover between classes, has no durable disturbance record |
| AWE-4    | Spatial propagule pressure from neighbours | Succession propagates across space, not just within isolated cells |
| Coupling | Endogenous G_M and G_D into substrate | The substrate has no natural baseline without ecological legacy |
