# TEMPORAL DYNAMICS REPORT
## S3-B Forensic Audit — UTD Substrate Temporal Persistence
**Audit date:** 2026-12-03 | **Campaign build:** `6a997755` v1.4.0-road-ecology | **Source HEAD:** `a63713ef`

---

## 1. Source and evidence provenance

The historical campaign ran commit `6a997755` (utdmod-1.4.0-road-ecology, built 2026-11-26).
Current source HEAD is `a63713ef`. On the uncoupled integration path (which was the production
path: `substrateGameplayTuningEnabled = false`, no ecological provider active) the core five-variable
equations and all default coefficients are **byte-identical between the two commits**.
One parameter changed post-campaign: forestry impulse (0.0085/0.0055 → 0.025/0.015); this does
not affect mining or the equation structure. See `TEMPORAL_PARAMETER_PROVENANCE.csv` for every
parameter with separate columns for constructor default, runtime config, and campaign value.

---

## 2. Time units and integration architecture

| Quantity | Value |
|---|---|
| Nominal Minecraft TPS | 20 game ticks / s |
| Integration cadence | Every 5 game ticks |
| Integration dt (game seconds) | **0.25 s / step** (`ParameterSet.INTEGRATION_DT_SECONDS = 0.25`) |
| Euler step frequency | 4 steps / s (game time) |
| 1 in-game hour | 1,000 game ticks = 50 s wall (nominal) → **50 game seconds / 200 Euler steps** |
| 1 in-game day | 24,000 ticks = 20 min wall → **1,200 game seconds / 4,800 Euler steps** |
| 7 in-game days | 168,000 ticks → **8,400 game seconds** |
| 30 in-game days | 720,000 ticks → **36,000 game seconds** |
| 90 in-game days | 2,160,000 ticks → **108,000 game seconds** |

**Critical semantics:** `dt = 0.25` only scales the auxiliary timers (memoryTimer, stabilityTimer,
burstEwma tau, activationExposure tau, flowExposure tau). The five state-variable increments
(`dA`, `dM`, `dD`, `dB`, `dS`) are computed and applied **without further dt multiplication**.
Every gain, decay, and formation coefficient is a per-step coefficient, not a per-second
rate. This is confirmed by the class and line:

```
// SubstrateState.applyUnifiedFieldStep (line ~213):
double dt = ParameterSet.INTEGRATION_DT_SECONDS;  // used ONLY for filter alphas
...
activation = clamp(prevA + deriv.dActivation, ...);  // no dt factor on the increment
```

This means decay and formation coefficients must be interpreted as per-0.25-game-second rates.

**Campaign coverage:** 4,505 → 2,110,491 ticks ≈ 88 in-game days (29.5 h wall). The last
~5 days of chunk-level trajectories are missing from semantic telemetry; full run statistics
are in experiment.jsonl.

---

## 3. Complete equation inventory

### 3.1 Activation — dA per step

```
effectiveExternal = external × (1 - sResistanceRho × S)

susceptibility   = 0.15 + 0.35×M̂ + 0.20×D̂ + 0.20×B̂    (Mhat = M/(1+M), etc.)
inputDrive       = effectiveExternal × susceptibility
responseGain     = 0.70 + 0.20×M̂ + 0.15×D̂
dissipation      = (0.015 + 0.025×M̂ + 0.020×D̂)×A + 0.04×A²

dA = responseGain×inputDrive + 0.75×(transport + 0.35×∇²A) − dissipation
```

Bounds: `clamp(A + dA, 0, 4.0)`
**Source:** `FieldDerivative.java:134–151`

### 3.2 Memory — dM per step

```
memoryFormation(A, D) = memoryFormationGain × (max(0, A−0.02)/(1+max(0,A−0.02)))
                       × (1 + 0.8×min(1, D/(1+D)))     [depth retention modulation]

activationPeakStrength = max(0, −∇²A) / (0.1 + |∇²A|)  [isolated chunk → 0.0]

formation = memoryFormation × (0.30 + 0.70×peakStrength) × memoryFormationGate
saturation = (1 − M/2.0) × formation

activityForgetting = 2.0 + 3.0×(1 − clamp01(A))
decayShape = 0.3 + 0.7×(1 − (M/2.0)²)
effectiveDecay = memoryDecayRate × 1/(1 + 0.8×D)       [depth retention on decay]
forgetting = −0.4 × effectiveDecay × M × activityForgetting × decayShape

dM = saturation + forgetting  (+ spatial terms when neighbours present)
```

Bounds: `clamp(M + dM, 0, 4.0)`. Effective maximum ≈ 2.0 (memoryMaximum).
**Source:** `FieldDerivative.java:106–130`

**Gate:** `memoryFormationGate` = 0 until A has been continuously ≥ 0.02 for 10 game seconds
(40 Euler steps), then ramps to 1 over the next 5 seconds.
**Source:** `SubstrateState.applyUnifiedFieldStep`, `rampGate()`

### 3.3 Field Depth — dD per step

```
ledger = depthLedgerActivationGain × (E_A/(1+E_A))
       + depthLedgerMemoryGain     × M̂
       + depthLedgerFlowGain       × (E_flow/(E_flow+0.002))/(1+…)
       + depthLedgerOrganizationGain × organization × (A/(1+A))
       + depthLedgerBaselineGain   × (B_region/(1+B_region)) × baselinePersistence

dynamicDmax  = 2.0 + 1.0×M̂
growthFactor = max(0, 1 − D/dynamicDmax)
depthDecay   = (v3FieldDepthDecay + depthSelfDamping) × D   [= 0.00021×D per step]

dD = ledger × growthFactor − depthDecay  (+ ∇²D diffusion term)
```

Gains: activation 2.0E-4, memory 5.0E-5, flow 1.0E-4, organization 2.0E-3.
Decay: (2.0E-5 + 1.0E-4) × D = **1.2E-4 × D per step** (not 2.0E-5).
Bounds: `clamp(D + dD, 0, 4.0)`. Effective max ≈ dynamicDmax ≤ 3.0.
**Source:** `FieldDerivative.java:154–165`

### 3.4 Baseline — dB per step

```
localDrive    = 0.02 × (0.25×Â + 0.45×M̂ + 0.30×D̂)
regionalPull  = (B_region − B) × 0.002
decayB        = −0.0005×B − 0.01×B   [= −0.0105×B per step]

dB = localDrive + regionalPull + decayB
```

Bounds: `clamp(B + dB, 0, 4.0)`.
**Source:** `FieldDerivative.java:224–237`

### 3.5 Structural Resistance — dS per step

```
organisation = min(M/(1+M), D/(1+D))
impulseExcess  = max(0, impulse − 0.060)
impulseLoss    = 12.0 × impulseExcess²
burstExcess    = max(0, burstEwma − 0.04)
rateLoss       = 1.5 × burstExcess²

organizationBuild = 0.0015 × organisation × stabilityGate × coherenceGate × (1−S)
recenter          = −(S − 0.5) × (1/86400)   [per step; ~6 h game e-fold toward 0.5]

dS = organizationBuild + recenter − impulseLoss − rateLoss
```

**Contract: S neutral = 0.5. An undisturbed chunk holds S=0.5 at steady state.**
Bounds: `clamp(S + dS, 0, 1.0)`.
**Source:** `FieldDerivative.java:244–264`

### 3.6 Tension observation

```
T(x) = (0.40×A/(1+A) + 0.25×M/(1+M) + 0.20×D/(1+D)) / (0.40+0.25+0.20)
     = (0.40×Â + 0.25×M̂ + 0.20×D̂) / 0.85
```

**Source:** `SubstrateObservationModel.java:29–42`

---

## 4. Variable semantics

**A (Activation):** Short-term excitation produced by external impulses. Saturates quickly;
dissipation is state-dependent and nonlinear. Decays entirely within seconds to low-minutes of
game time after input stops. Does not persist.

**M (Memory):** Persistent history of sustained, sustained-qualification activation. Forms only
after A ≥ 0.02 for ≥ 10 continuous game seconds; formation is depth-modulated, spatially
sharpened, and gated. Decays at a rate modulated by D (higher D → slower decay). The slowest
measurable timescale in the system. Governs the ecological establishment condition.

**D (Field Depth):** Long-term structural consolidation of disturbance. Accumulates via a
multi-source ledger driven by filtered activation history, memory, flow, organization and
regional baseline. Decays at combined rate (2.0E-5 + 1.0E-4)×D = **1.2E-4×D per step**.
The D decay dominates; the ledger growth terms are small. D does not receive direct mining
impulses — it accumulates indirectly via the filtered exposures.

**B (Baseline):** Slowly adapting local equilibrium state. Driven by local A/M/D and
pulled toward the Moore-neighborhood regional mean of persistent contributions. Decays at
−0.0105×B per step. Not an independent persistence mechanism; tracks M/D with a lag.

**S (Structural Resistance):** Organisation-dependent structural state; neutral at 0.5.
Grows only under sustained, stable, coherent conditions (stability qualification gate ≥ 120 s).
Damaged immediately by any impulse > 0.060 (all mining events qualify). Never reaches
elevated values during active mining. Recenters toward 0.5 on a ~6-hour game-time timescale.
An undisturbed chunk holds 0.5; a recently mined chunk drops below 0.5; it is NOT a
"calmness" variable and elevated S does not indicate disturbance.

---

## 5. Persistence characteristics — summary

| Variable | Peak from 100-block burst | Peak from near-total (22k blocks) | 50%-decay timescale | At 1 in-game day | At 7 in-game days | At 30 in-game days | At 90 in-game days |
|---|---:|---:|---|---|---|---|---|
| A | 0.73 | 1.57 | ~5 game-s | ≈0 | ≈0 | ≈0 | ≈0 |
| M | 0.098 | 1.987 | 435–980 game-s (0.36–0.82 in-game days) | 0.76–1.29 | 0.0002 | 0 | 0 |
| D | 0.040 | 2.058 | 5,775 game-s (4.8 in-game days) | 1.13–1.22 | 0.046–0.049 | 0 | 0 |
| B | 0.129 | 1.164 | ~1,870 game-s | 0.59–0.77 | 0.047 | 0.006 | 0 |
| S | 0.0 (damaged) | 0.0 (damaged) | recenter e-fold 6 h game-clock | 0.027 | 0.161 | 0.406 | 0.497 |

**Classification:** All quantitative rows are SIMULATED MODEL TRAJECTORIES from the
source-faithful production integrator, not historical observations.
Historical observations: A never exceeded 0.0194 (campaign); M never formed (confirmed); D max 0.025.

---

## 6. Configuration anomaly

The run_start record shows `substrate_field_depth_decay: 1.0E-4` in the config file but
the **effective campaign value was 2.0E-5** (constructor default applied because
`substrate_gameplay_tuning_enabled: false`). This is a 5× discrepancy: the config file
was **not authoritative** for this run. The same applies to all config fields; constructor
defaults governed the entire campaign.
