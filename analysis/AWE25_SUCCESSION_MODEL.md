# AWE-2.5 Succession Model

**Stage:** AWE-2.5 — Primary and Secondary Ecological Succession
**Baseline commit:** `6a997755b235f5bd84590bc8d583b8cd8560973e`
**Implementation:** `src/main/java/com/utdmod/ecology/SuccessionProcess.java`
**Production call site:** `RegionEcologyManager.stepLocalEcology(...)`
**Verdict:** engineering **PASS**; live gameplay **NOT EXERCISED**

---

## 1. Position in the existing architecture

AWE-2 owns the bounded environmental process `E = (P, G, Hs, V, N, L, C)` and its growth,
mortality, litter, decomposition, nutrient recycling/leaching and suitability terms
(`EnvironmentalProcess`). AWE-2.5 does **not** duplicate or replace any of that. It is a second pure
process that runs immediately after, on exactly the same sampled `EnvironmentContext` and the same
elapsed interval:

```text
EnvironmentContext (sampled once per chunk step)
        |
        v
EnvironmentalState  ------------------------------------------------+
        |                                                            |
        v                                                            |
EnvironmentalProcess.step(state, context, elapsed)   [AWE-2]         |
        |                                                            |
        v                                                            |
SuccessionProcess.step(state, context, succession, D, elapsed)  [AWE-2.5]
        |                                                            |
        +--> updated EnvironmentalState ----------------------------+
        |
        v
existing interpretation / actuator pipeline (unchanged)
```

`SuccessionProcess` adds four things AWE-2 deliberately omitted:

1. **Establishment** — a class with zero cover can colonise when conditions permit. AWE-2 growth is
   proportional to existing cover, so it can never start from zero.
2. **Competition / replacement** — cover transfers between classes according to a local
   condition-dependent competitive advantage.
3. **Disturbance** — an explicit pulse removes cover (1:1 into litter) and reduces soil maturity
   without erasing the rest of ecological memory.
4. **Soil development** — one bounded scalar that integrates real organic accumulation and carries a
   durable recovery advantage.

Everything is world-free, stateless and deterministic. No scheduler, no chunk loading, no global
scan, no player-presence dependency.

---

## 2. State model

### 2.1 Existing AWE-2 variables (unchanged meanings)

| Symbol | Meaning | Range |
|---|---|---|
| `P` | pioneer fractional cover | `[0,1]` |
| `G` | grass / herbaceous fractional cover | `[0,1]` |
| `Hs` | shrub fractional cover | `[0,1]` |
| `V` | tree / large vegetation fractional cover | `[0,1]` |
| `N` | nutrient availability index | `[0,1]` |
| `L` | normalized litter / organic matter pool | `[0,1]` |
| `C` | derived habitat complexity | `[0,1]` |

Invariants retained from AWE-1/AWE-2:

\[
P+G+H_s+V \le 1
\]

\[
C = \operatorname{clamp01}(0.50V + 0.30H_s + 0.20G)
\]

All are normalized indices, not physical masses.

### 2.2 The one new persistent variable

**Name:** `soilMaturity` (`S`), field of `SuccessionState`.
**Range:** `[0,1]`, dimensionless index.
**Persistence:** NBT key `soil` inside the existing succession compound (`LocalEcologyState` key `s`).
**Default for legacy saves:** `0.0` when absent. Loading never fails.

**Why it is necessary.** The AWE-2 variables cannot carry a durable legacy signal:

- `L` is an instantaneous pool. Decomposition consumes it, so a disturbed site that has re-grown
  looks like a never-developed site once litter is gone.
- `C` is derived from current cover and collapses when cover is removed.
- `N` is consumed and recycled, and is environmental rather than structural history.
- `SuccessionState` already records degradation/recovery/stage, but those describe disturbance
  condition, not accumulated soil development.

A single slow integrator, driven only by actual organic matter and reduced only by actual disturbance,
distinguishes **a site that has never developed soil** from **a site that developed soil, was
disturbed, and retains a recovery advantage**. It is not a timer: it does not advance when there is no
organic input, and a hostile site can remain at `S ≈ 0` indefinitely.

### 2.3 Derived effective soil / legacy

Instantaneous legacy from retained organic matter and standing cover:

\[
L_{\text{legacy}} = \operatorname{clamp01}(0.60L + 0.40\,(P+G+H_s+V))
\]

\[
S_{\text{eff}} = \max(S,\; L_{\text{legacy}})
\]

`S_eff` is what establishment and competition read. The `max` lets a legacy AWE-2 save (written before
`S` existed) behave as a developed site while the durable integrator catches up. `S` itself remains
the slow, disturbance-reduced variable.

---

## 3. Equations

All terms are evaluated per internal substep `dt`. Rates are per simulated second.

### 3.1 Context derivations

From `EnvironmentContext(T, M, E_h, Q, W)` (temperature, moisture, elevation, substrate quality,
water proximity):

\[
T_{\text{suit}} = \operatorname{clamp01}\!\left(1-\frac{|T-0.55|}{0.55}\right)
\]

\[
E_{\text{suit}} = \operatorname{clamp01}(0.35T_{\text{suit}} + 0.30M + 0.20Q + 0.15W)
\]

\[
F = \operatorname{clamp01}(0.45Q + 0.25M + 0.15T_{\text{suit}} + 0.10W + 0.05E_{\text{suit}})
\]

\[
\sigma = 1 - E_{\text{suit}}, \qquad K = \operatorname{clamp01}(0.25 + 0.90E_{\text{suit}})
\]

`K` is the local cover capacity; `F` is fertility; `σ` is stress.

### 3.2 Soil development

\[
\text{organic} = \operatorname{clamp01}(0.60L + 0.40\,(P+G+H_s+V))
\]

\[
\frac{dS}{dt} = 0.030\,\text{organic}\,(1-S) - 0.003\,(1-\text{cover})\,\sigma\,S
\]

The first term is organic-driven formation (saturating, bounded); the second is slow erosion of
exposed soil under stress. There is no time term and no stage trigger. If `organic = 0`, `S` cannot
rise.

### 3.3 Establishment

\[
n_{\text{sat}} = \frac{N}{N+0.15}
\]

\[
\Pi = \operatorname{clamp01}\!\left(E_{\text{suit}}^2\,(0.35+0.65n_{\text{sat}})\,(0.40+0.60M)\right)
\]

`Π` is the primary propagule pressure. It is the only establishment pathway that does not require
prior organic matter, and it is the reason primary succession can start from `P=G=Hs=V=0`.

\[
g_P = \Pi
\]
\[
g_G = \Pi \cdot \operatorname{ramp}(S_{\text{eff}};0.06,0.20)\cdot(0.55+0.45M)
\]
\[
g_H = \Pi \cdot \operatorname{ramp}(S_{\text{eff}};0.18,0.35)\cdot(0.30+0.70F)
\]
\[
g_V = \Pi \cdot \operatorname{ramp}(S_{\text{eff}};0.40,0.45)\cdot(0.20+0.80FM)
\]

where

\[
\operatorname{ramp}(x;t,s) = \operatorname{clamp01}\!\left(\frac{x-t}{s}\right)
\]

Cover headroom and raw establishment:

\[
h = \max(0, K - (P+G+H_s+V))
\]

\[
r_i^{\text{raw}} = h\,\bigl(1-e^{-k_i g_i dt}\bigr)
\]

with `k_P = 0.010`, `k_G = 0.006`, `k_H = 0.003`, `k_V = 0.0015` s⁻¹.

If `Σ r_i^raw > h`, all are scaled by `h / Σ r_i^raw` so the partition cannot be exceeded.

Nutrient cost uses the **same per-class costs as AWE-2** (`0.20, 0.25, 0.35, 0.45`) so the same unit
of new cover is never cheaper through succession than through growth:

\[
\text{cost} = \sum_i r_i c_i
\]

If `cost > N`, all `r_i` are scaled by `N / cost` and `cost = N`. Establishment therefore cannot
overdraw the nutrient budget.

Nutrients are then debited once: `N ← clamp01(N − cost)`.

### 3.4 Competition and replacement

Local competitive advantage, computed from the current context and current cover:

\[
A_P = \operatorname{clamp01}(0.35 + 0.65\sigma)
\]

\[
A_G = \operatorname{clamp01}\bigl((0.30+0.70E_{\text{suit}})(1-0.30\min(1,H_s+V))\bigr)
\]

\[
A_H = \operatorname{clamp01}\bigl((0.15+0.85F(0.5+0.5M))(0.45+0.55S_{\text{eff}})\bigr)
\]

\[
A_V = \operatorname{clamp01}\bigl((0.05+0.95FM)(0.15+0.85S_{\text{eff}}) + 0.20S_{\text{eff}}\bigr)
\]

Occupancy and replacement rate:

\[
\text{occ} = \operatorname{clamp01}\!\left(\frac{P+G+H_s+V}{K}\right), \qquad
\rho = 0.080\cdot\text{occ}\cdot dt
\]

For each present class `i` in the fixed evaluation order `P, G, Hs, V`:

1. Find the present class `j ≠ i` with the largest `A_j`.
2. `advantage = A_j − A_i − 0.06`.
3. If `advantage > 0`, transfer

\[
\Delta = \text{cover}_i\,\bigl(1-e^{-\rho\cdot\text{advantage}}\bigr)
\]

from `i` to `j`.

Replacement is a **pure cover transfer**: total cover is conserved exactly, no nutrient is created
or consumed, and no class ordering is enforced. The margin `0.06` prevents churn when advantages are
nearly equal. A class that is not present cannot receive cover, so a winner must already exist.

This is where the model avoids a universal `P → G → Hs → V` sequence. In a fertile site tree
advantage eventually exceeds grass and shrubs, so cover transfers toward `V`. In a dry, high or
nutrient-poor site the structural terms stay small and `P` or `G` remains the locally best present
class. Shrubs are not forced to dominate before trees; if `S_eff` and fertility are high enough, both
establish and competition decides.

### 3.5 Disturbance

Disturbance energy `D ≥ 0` is the already-interpreted local/neighbour disturbance signal used by the
existing `SuccessionModel`. One pulse is applied at the start of a `step` call:

\[
\text{severity} = 1 - e^{-0.90D}
\]

\[
\text{removed}_i = \text{cover}_i \cdot \text{severity} \cdot v_i,
\qquad v = (0.55, 0.70, 0.85, 0.95)
\]

Dead cover enters the litter pool 1:1:

\[
L' = L + \sum_i \text{removed}_i
\]

The existing AWE-2 overflow rule is reused: if `L' > 1`, the overflow is 50 % rapidly mineralised into
`N` and 50 % lost:

\[
\text{overflow} = \max(0, L'-1),\qquad
L \leftarrow \min(1,L'),\qquad
N \leftarrow \operatorname{clamp01}(N + 0.50\,\text{overflow})
\]

Soil loses memory exponentially with severity:

\[
S \leftarrow S\,e^{-0.80D}
\]

No vegetation, litter, nutrient or soil is reset to zero by default. Disturbance removes cover and
reduces soil; it does not erase the site. Even a severe pulse leaves `S > 0`, so the site remains a
secondary-succession site rather than becoming primary.

### 3.6 Integration

`SuccessionProcess.step`:

1. Reject null / uninitialized / non-positive / non-finite inputs, returning `Report.ZERO`.
2. Clamp elapsed time to `30 s`; choose `substeps = min(60, max(1, ceil(total/0.5)))`; `dt =
   total/substeps`.
3. Apply the disturbance pulse once.
4. For each substep: soil formation/erosion → establishment → competition → write values.
5. `environment.sanitize()`.
6. Return a `Report` with establishment, establishment cost, replacement, disturbance loss, litter
   input, soil before/after, effective soil, legacy, elapsed seconds and substep count.

The bounded substep scheme is the same one used by AWE-2, so the two processes share a time
discretization and neither can be called with an unbounded interval.

---

## 4. Parameters and provenance

All values are constants in `SuccessionProcess`. They were selected by deterministic headless probes
against the required qualitative outcomes (primary establishment, arrest under hostility, nutrient
limitation, context differentiation, monotone disturbance response, time-step consistency) and are
recorded verbatim in `analysis/AWE25_VALIDATION/parameters.csv`. They are **not** fitted to live
Minecraft observations and no real-world ecological rate is claimed.

| Parameter | Value | Role |
|---|---|---|
| `ESTABLISHMENT_RATE_PIONEER` | 0.010 s⁻¹ | pioneer colonisation |
| `ESTABLISHMENT_RATE_GRASS` | 0.006 s⁻¹ | grass colonisation |
| `ESTABLISHMENT_RATE_SHRUB` | 0.003 s⁻¹ | shrub colonisation |
| `ESTABLISHMENT_RATE_TREE` | 0.0015 s⁻¹ | tree colonisation |
| `NUTRIENT_COST_*` | 0.20 / 0.25 / 0.35 / 0.45 | identical to AWE-2 |
| `NUTRIENT_HALF_SATURATION` | 0.15 | Monod nutrient gate |
| `SOIL_FORMATION_RATE` | 0.030 s⁻¹ | organic-driven soil formation |
| `SOIL_EROSION_RATE` | 0.003 s⁻¹ | exposed-soil erosion |
| `SOIL_DISTURBANCE_RATE` | 0.80 | exponential soil loss per energy |
| `GRASS_SOIL_THRESHOLD/SPAN` | 0.06 / 0.20 | soil gate |
| `SHRUB_SOIL_THRESHOLD/SPAN` | 0.18 / 0.35 | soil gate |
| `TREE_SOIL_THRESHOLD/SPAN` | 0.40 / 0.45 | soil gate |
| `COMPETITION_MARGIN` | 0.06 | advantage dead-band |
| `COMPETITION_RATE` | 0.080 s⁻¹ | replacement rate |
| `CANOPY_GRASS_SUPPRESSION` | 0.30 | structural suppression |
| `DISTURBANCE_COVER_RATE` | 0.90 | cover removal per energy |
| `VULNERABILITY_P*` | 0.55 / 0.70 / 0.85 / 0.95 | class disturbance sensitivity |

**Sensitivity observed.** Time-step partitioning (audit C) changes cover by at most `1.47e-3` and
soil by at most `2.29e-3` between a single 30 s step and sixty 0.5 s steps. Context sweep (S4)
produces a maximum pairwise composition L1 distance of `2.137`. Disturbance severity (S7) is
strictly monotone in removed cover and soil loss. No formal one-at-a-time parameter sweep was run;
the parameter table and the S/A–F evidence are the provenance record.

---

## 5. Invariants

- All state values finite and in `[0,1]` (`EnvironmentalState.isValid()` after every step).
- `P+G+Hs+V ≤ 1` at all times; establishment and competition never violate the partition.
- `S ∈ [0,1]`.
- Establishment cover is charged its AWE-2 nutrient cost against the available budget.
- Replacement conserves cover exactly.
- Disturbance converts removed cover 1:1 into litter, with the AWE-2 overflow rule.
- No upward `S` change when organic input is zero.
- Zero-input / zero-suitability states remain exact fixed points (audit A).
- Identical inputs produce bit-identical outputs, independent of chunk processing order (S9, E).
- Time-step partition differences stay below the documented tolerances (audit C).

## 6. Explicit non-claims

- No `FieldDerivative` change, no substrate `G_endo`, no AWE-3 coupling.
- No spatial transport of `E`; AWE-4 remains not implemented.
- No block placement or actuator change; AWE-5 remains not implemented.
- No dormant catch-up; AWE-6 remains not implemented.
- No live Minecraft launch, world-save reload, or gameplay effect is claimed.
- Simulated seconds are the AWE-2 process timescale, not real ecological time.
