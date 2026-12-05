# Equations

> All equations in this file are derived from direct code inspection of the current source.
> Every value and formula has a verified line-of-code counterpart.
> The old scalar ODE system (D·T̄_nbr + α·T² − β·T³ + γ·G − λ·T for chunks; G += −λG + αG² + I for global)
> was removed during the substrate refactor. See `docs/archive/` for historical equations.

---

## 1. Primary State Variables

The only evolving dynamical field is the per-chunk `SubstrateState` object.
Tension is not stored; it is computed on demand.

| Variable | Symbol | Class field | Range |
|---|---|---|---|
| Activation | A | `SubstrateState.activation` | [0, v2ClampMax=4.0] |
| Memory | M | `SubstrateState.memory` | [0, v2ClampMax=4.0] |
| Field Depth | D | `SubstrateState.fieldDepth` | [0, v2ClampMax=4.0] |
| Baseline | B | `SubstrateState.baseline` | [0, v2ClampMax=4.0] |
| Structural Resistance | S | `SubstrateState.structuralResistance` | [0, 1.0] |

**Transport** is an inter-chunk flux moved by the spatial stencil; it is computed from
neighbour states during integration, not a persistently evolving state variable.  It is
stored in `SubstrateState.transport` for inspection but does not have its own ODE.

Source: `com.utdmod.tension.SubstrateState`, `com.utdmod.tension.ParameterSet`

---

## 2. Local Tension Metric T(x)

`TensionManager` and all threshold comparisons use this derived metric, not a stored value.

$$
T(x) = \frac{w_A \cdot \frac{A}{1+A} + w_M \cdot \frac{M}{1+M} + w_D \cdot \frac{D}{1+D}}{w_A + w_M + w_D}
$$

**Default weights** (from `ParameterSet`):

| Weight | Symbol | Default value |
|---|---|---|
| Activation weight | w_A | 0.40 |
| Memory weight | w_M | 0.25 |
| Depth weight | w_D | 0.20 |

Range of T(x): [0, 1) by construction (each term is bounded in [0,1)).

Source: `com.utdmod.tension.SubstrateObservationModel.computeLocalTension()`

---

## 3. Canonical Substrate Update — FieldDerivative.computeUnified()

Applied every 5 server ticks via `ChunkTensionData.integrateAllSubstrateStates()`.
Double-buffer semantics: all derivatives read the same tick-start snapshot.

Source: `com.utdmod.tension.FieldDerivative.computeUnified()`

### 3.1 Activation (A)

$$
\Delta A = R_g \cdot E_{\text{eff}} + 0.75 \cdot (T_{\text{in}} + 0.35 \cdot \nabla^2 A) - \text{diss}(A,M,D)
$$

where:

$$
\text{susceptibility} = 0.15 + 0.35 \cdot \frac{M}{1+M} + 0.20 \cdot \frac{D}{1+D} + 0.20 \cdot \frac{B}{1+B}
$$

$$
E_{\text{eff}} = E_{\text{ext}} \cdot \text{susceptibility}
$$

$$
R_g = 0.70 + 0.20 \cdot \frac{M}{1+M} + 0.15 \cdot \frac{D}{1+D}
$$

$$
\text{diss}(A,M,D) = \left(0.015 + 0.025 \cdot \frac{M}{1+M} + 0.020 \cdot \frac{D}{1+D}\right) A + 0.04 A^2
$$

### 3.2 Memory (M)

$$
\Delta M = \text{sat} + \text{forgetting} + \text{anti-diffusion} + \text{diffusion}
$$

$$
\text{formation}(A,B,D) = g_M \cdot \frac{\max(0, A - \theta_M)}{1 + \max(0, A - \theta_M)} \cdot \left(1 + \gamma_{DM} \cdot \min\!\left(1, \frac{D}{1+D}\right)\right)
$$

$$
\text{sat} = \left(1 - \frac{M}{M_{\max}}\right) \cdot \text{formation} \cdot (0.30 + 0.70 \cdot \text{peak\_strength})
$$

$$
\text{forgetting} = -0.4 \cdot r_M(D) \cdot M \cdot \left(2 + 3 \cdot (1 - \min(1, A))\right)
$$

$$
r_M(D) = \frac{r_{M0}}{1 + \gamma_{DM} \cdot D}
$$

Key defaults: g_M = `memoryFormationGain` = 0.02, θ_M = `memoryFormationThreshold` = 0.012 (2026-12-03 correction, see PARAMETER_CATALOG.md), M_max = 2.0, r_M0 = `memoryDecayRate` = 0.0002

### 3.3 Field Depth (D)

$$
\Delta D = \text{coupling}_D + \text{growth}_D \cdot a_D \cdot g_D \cdot f_{\text{cap}} - \text{decay}_D + \text{diffusion}_D
$$

$$
a_D = \frac{A}{1+A}, \quad m_D = \frac{M}{1+M}
$$

$$
D_{\max}^{\text{eff}} = D_{\max} + \delta_D \cdot m_D, \quad f_{\text{cap}} = \max\!\left(0, 1 - \frac{D}{D_{\max}^{\text{eff}}}\right)
$$

$$
\text{coupling}_D = 0.04 \cdot a_D \cdot f_{\text{cap}} + 0.02 \cdot m_D \cdot f_{\text{cap}} - 0.008 D + 0.01 \cdot \frac{B}{1+B} \cdot \text{persistence} \cdot f_{\text{cap}}
$$

Key defaults: D_max = 2.0, depthGrowthGain = 0.04, v3FieldDepthDecay = 0.0005

#### 3.3.1 Depth formation ledger and the extent state E (2026-12-03 correction)

Production D formation is an explicit **ledger** (see `FieldDerivative.computeUnified`),
and since the 2026-12-03 correction it includes a term driven by the extent
ledger E:

$$
L = g_{DA}\,\hat{a}_{\exp} + g_{DM}\,\hat{m} + g_{DF}\,\hat{f} + g_{DX}\,\hat{e} + g_{DO}\,\text{org}\cdot a + g_{DB}\,\hat{b}\cdot p
$$

$$
\Delta D_{\text{form}} = L \cdot f_{\text{cap}}, \qquad \hat{e} = E \in [0,1]
$$

**E (extent)** is a sixth chunk-level state, added because none of A/M/D/B/S
encodes *cumulative physical disturbance volume* (the rate-saturating fields
conflate 20 % and 90 % excavation):

$$
E \leftarrow \min\!\left(1,\ E + \frac{b_{\text{step}}}{E_{\text{sat}}}\right), \qquad E_{\text{sat}} = 500 \text{ block-equivalents}
$$

E is monotone (no decay — physical removal does not heal), event-driven (1 per
mined block, 25 per mature felled tree, 10 per young tree), local (no
transport), and has no derivative coupling into A/M/B/S. At rest
$D_{\text{eq}} \approx g_{DX} E / (r_D + \delta_{\text{self}}) \approx 1.25\,E$:
a 50-block dig reaches the deepHistory authorization gate (D ≥ 0.10); a
400-block excavation consolidates toward D ≈ 1.0. Full design:
`analysis/SUBSTRATE_ARCHITECTURE_CORRECTION_2026-12/PHASES_3_5_DESIGN_DECISIONS.md`.

### 3.4 Baseline (B)

$$
\Delta B = \underbrace{0.05 \cdot \frac{A}{1+A} + 0.02 \cdot \frac{M}{1+M} + 0.01 \cdot \frac{D}{1+D}}_{\text{coupling inflow}} - 0.03 B - \lambda_B B + r_B (1 - B)
$$

Key defaults: v2BaselineRelaxation = 0.0005, v2BaselineResting = 0.02

### 3.5 Structural Resistance (S)

S is an organisation-dependent consolidation variable. It is **not** a calmness measure. An
undisturbed chunk holds the neutral value `sNeutral`; only a chunk with both elevated Memory and
elevated Depth can build S above neutral.

$$
\text{organisation} = \min\!\left(\frac{M}{1+M},\, \frac{D}{1+D}\right)
$$

$$
\Delta S = \underbrace{g_S \cdot \text{organisation} \cdot \sigma \cdot \kappa \cdot (1-S)}_{\text{formation}}
         \underbrace{- (S - S_{\text{neutral}}) \cdot r_S}_{\text{passive recentering}}
         \underbrace{- g_I \cdot \max(0,\, E - E_{\text{thresh}})^2}_{\text{impulse loss}}
         \underbrace{- g_B \cdot \max(0,\, \dot{E}_{\text{ewma}} - B_{\text{thresh}})^2}_{\text{burst-rate loss}}
$$

where:

| Symbol | Parameter | Meaning |
|--------|-----------|---------|
| $g_S$ | `sBuildGain` | Organisation build rate |
| $\sigma$ | `ctx.stabilityFormationGate` | Gate: 0 when field is unstable, 1 when stable |
| $\kappa$ | `ctx.coherenceGate` | Gate: 0 when spatial coherence is low, 1 when high |
| $(1-S)$ | — | Remaining headroom; prevents S from exceeding 1 |
| $S_{\text{neutral}}$ | `sNeutral` | Neutral set-point (passive recentering target) |
| $r_S$ | `sRecenterRate` | Passive recentering rate toward neutral |
| $g_I$ | `sImpulseGain` | Quadratic impulse-damage coefficient |
| $E_{\text{thresh}}$ | `sImpulseThreshold` | Impulse magnitude above which damage begins |
| $g_B$ | `sBurstGain` | Quadratic burst-damage coefficient |
| $B_{\text{thresh}}$ | `sBurstRateThreshold` | EWMA burst rate above which damage begins |

**Key properties:**
- S can only *rise* above neutral when organisation (min(M/(1+M), D/(1+D))) is nonzero AND the
  stability gate AND coherence gate are both open.  Calm + empty → organisation = 0 → no formation.
- S *recenters* passively toward `sNeutral` when formation and damage are both zero — it does not
  stay elevated forever.
- Large discrete impulses (above `sImpulseThreshold`) apply quadratic damage regardless of formation.
- Sustained burst-rate excess (burst EWMA above `sBurstRateThreshold`) applies independent
  quadratic damage.
- S attenuates the effective external impulse received by A (via `FieldDerivative`), so a chunk
  with elevated S absorbs disturbances with less activation response.

Source: `com.utdmod.tension.FieldDerivative.computeUnified()` (structural resistance block),
`com.utdmod.tension.ParameterSet` (all S parameters)

---

## 4. Transport

Incoming transport at chunk position `pos` is computed by `SubstrateTransport.computeIncoming()`:

$$
T_{\text{in}} = g_T \cdot \left(1 - \frac{A}{1+A}\right) \cdot (1 + g_{DT} \cdot \phi_D) \cdot \sum_{n \in \mathcal{N}(pos)} w_n \cdot \frac{A_n}{1+A_n} \cdot f_n \cdot \kappa_n
$$

where for each neighbor n at distance d:

$$
w_n = e^{-d / \ell}, \quad f_n = \text{memory modulation}, \quad \kappa_n = \text{state compatibility modifier}
$$

Key defaults: `v2TransportGain` = 0.08, `v3DistanceDecay` = 1.0

Source: `com.utdmod.tension.SubstrateTransport`

---

## 5. Global Tension (derived metric)

`TensionManager.recompute()` runs every server tick and aggregates chunk-level T(x).
There is no ODE. This is a spatial mean.

$$
G_{\text{mean}} = \frac{1}{|C|} \sum_{x \in C} T(x)
$$

$$
G_{\text{max}} = \max_{x \in C} T(x)
$$

$$
\sigma^2_G = \frac{1}{|C|} \sum_{x \in C} T(x)^2 - G_{\text{mean}}^2
$$

where C = set of all loaded chunks with substrate state.

Source: `com.utdmod.core.TensionManager.recompute()`

---

## 6. Storm Thresholds

### 6.1 Global storm flag

```
stormActive := true   when globalMeanTension > 0.55  (STORM_THRESHOLD)
stormActive := false  when globalMeanTension < 0.40  (STORM_HYSTERESIS)
```

Source: `com.utdmod.core.TensionManager`

### 6.2 Chunk-local storm flag

```
stormActive[chunk] := true   when T(x) > 0.95
stormActive[chunk] := false  when T(x) < 0.25
```

Source: `com.utdmod.core.TensionServerTick.updateChunkStateFromMetric()`

---

## 7. Chunk State Transitions

Driven by T(x), not by a stored tension value.

| Transition | T(x) threshold | Hysteresis (downgrade) |
|---|---|---|
| STABLE → STRAINED | > 0.35 | < 0.13 (0.35 - 0.22) |
| STRAINED → FRACTURED | > 0.60 | < 0.38 (0.60 - 0.22) |
| FRACTURED → DECOUPLED | > 0.72 | < 0.50 (0.72 - 0.22) |

`STATE_HYSTERESIS = 0.22` — all three upgrade thresholds use the same offset.

Source: `com.utdmod.tension.TensionThresholds`, `com.utdmod.tension.ChunkTensionData.calculateState()`

---

## 8. Corruption Tiers

| Tier | globalMeanTension >= | Name |
|---|---|---|
| 0 | — | None |
| 1 | 0.20 | Subtle |
| 2 | 0.40 | Moderate |
| 3 | 0.60 | Severe |
| 4 | 0.80 | Catastrophic |

Source: `com.utdmod.core.TensionManager` (`CORRUPTION_THRESHOLDS = {0.20, 0.40, 0.60, 0.80}`)

---

## 9. Region State

`Region.getState()` computed from derived metrics:

| RegionState | Condition |
|---|---|
| `ANCIENT` | maturity > 2.25 AND age > 3200 |
| `FRACTURED` | meanTension >= 1.05 AND chunkCount >= 6 AND fracturedChunks >= max(1, chunkCount/8) |
| `STRAINED` | meanTension >= 0.78 OR maturity > 1.15 OR fracturedDensity > 0.16 OR stormDensity > 0.12 |
| `GROWING` | meanTension >= 0.35 OR maturity > 0.5 OR age > 900 |
| `DORMANT` | (none of the above) |

Region maturity exponential smoothing:

$$
M_{r,t+1} = M_{r,t} + 0.005 \cdot (P_r - M_{r,t})
$$

where P_r = region potential = meanTension × sqrt(chunkCount) × densityBonus.

Source: `com.utdmod.core.Region`, `com.utdmod.core.RegionState`

---

## 10. Active Chunk Threshold

A chunk is counted as "active" (eligible for region formation, active fraction metric) when:

$$
T(x) > \text{ACTIVE\_TENSION\_THRESHOLD} = 0.15
$$

Source: `com.utdmod.tension.SubstrateState.ACTIVE_TENSION_THRESHOLD`
