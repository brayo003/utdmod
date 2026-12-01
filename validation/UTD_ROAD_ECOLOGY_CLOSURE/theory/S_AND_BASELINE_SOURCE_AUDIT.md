# UTD 1.4.0 — `S` and Baseline Source Audit

**Campaign:** `UTD_ROAD_ECOLOGY_CLOSURE`
**Phase:** Pre-repair theory/source audit
**Rule:** No definition below is invented. Every definition is traced to a source file and line-
level construct. Where the source does not define something, that is recorded explicitly.

`S` and the baseline are **substrate field variables**, not ecology-subsystem variables. They are
already runtime-active in the candidate; the ecology subsystem only sees their consequences through
derived tension and substrate summaries. This distinction is essential: the previous campaign did
not establish their role, and a reader could otherwise mistake them for succession parameters.

---

## 1. `S` — Structural Resistance

### 1.1 Exact definition

| Property | Source-established value |
|---|---|
| Symbol / name | `S`, `SubstrateState.structuralResistance` |
| Type | scalar, per chunk, part of the five-variable substrate field |
| Range | `[0, 1]`, clamped on write (`SubstrateState.applyUnifiedFieldStep`) |
| Neutral value | `sNeutral = 0.5` (`ParameterSet`) |
| Initial condition | `0.5` for a new `SubstrateState`; missing persisted value loads as `0.5`; an explicitly persisted `0.0` is preserved |
| Units | dimensionless |
| Spatial scope | one value per `ChunkPos` |
| Temporal scope | persistent field state, integrated every 5 server ticks (`INTEGRATION_DT_SECONDS = 0.25` game-seconds per step) |
| Persistence | `ChunkTensionData` NBT key `sResistance` per chunk; round-tripped with the chunk record |

Source: `src/main/java/com/utdmod/tension/SubstrateState.java`,
`src/main/java/com/utdmod/tension/FieldDerivative.java`,
`src/main/java/com/utdmod/tension/ChunkTensionData.java`,
`src/main/java/com/utdmod/tension/ParameterSet.java`.

### 1.2 Formal update rule

From `FieldDerivative.computeUnified(...)`:

```
organisation      = min( M/(1+M), D/(1+D) )
impulseExcess     = max(0, discreteImpulse − sImpulseThreshold)
impulseLoss       = sImpulseGain · impulseExcess²
burstExcess       = max(0, burstEwma − sBurstRateThreshold)
rateLoss          = sBurstGain · burstExcess²
organizationBuild = sBuildGain · organisation · stabilityFormationGate · coherenceGate · (1 − S)
recenter          = −(S − sNeutral) · sRecenterRate

dS = organizationBuild + recenter − impulseLoss − rateLoss
S(t+1) = clamp( S(t) + dS · dt , 0, 1 )        // Euler, dt = 0.25 s
```

Default parameters:

| Parameter | Value | Meaning |
|---|---|---|
| `sNeutral` | `0.5` | passive recentering target |
| `sBuildGain` | `0.0015` | organisation build rate |
| `sRecenterRate` | `1 / (6·3600/0.25)` ≈ `1.157e-5` per step | ~6 game-hours to recenter |
| `sImpulseGain` | `12.0` | quadratic impulse damage |
| `sImpulseThreshold` | `0.060` | impulse magnitude below which no damage |
| `sBurstGain` | `1.5` | quadratic burst-rate damage |
| `sBurstRateThreshold` | `0.04` | burst EWMA threshold |
| `sBurstEwmaTauSeconds` | `5.0` | burst smoothing |
| `sResistanceRho` | `0.60` | attenuation of external input |

### 1.3 Inputs

* `M` (memory) and `D` (field depth) — organisation term.
* `ctx.stabilityFormationGate` and `ctx.coherenceGate` — gates; organisation alone cannot build `S`.
* `ctx.discreteImpulse` (the external input for the step) and `ctx.burstEwma` — damage terms.
* `S` itself — headroom `(1−S)` and passive recentering.

`S` is **not** a function of the six ecology disturbance counters. It does not know whether a
disturbance was forestry, fire or mining; it sees the aggregate substrate impulse magnitude and
burst rate. This is a source fact, not an interpretation.

### 1.4 What `S` changes downstream

1. **Activation response (direct):**
   ```
   effectiveExternal = external · (1 − sResistanceRho · S)
   ```
   Higher `S` attenuates the external impulse received by `A`. A high-`S` chunk is structurally
   resistant to new disturbance.
2. **Indirect ecological effect:** because `S` changes `dA`, and `T(x)` is a function of `A/M/D`,
   `S` changes derived tension, therefore chunk state, region state and finally ecology policy.
   There is no direct `S` term in `SuccessionModel` or `RegionEcologyManager`.
3. **No direct effect on:** transport, road wear, region identity, baseline (except through A/M/D).

### 1.5 Intended gameplay interpretation

`S` is an **organisation-dependent consolidation / structural resistance** variable, not a
"calmness" or "health" score. An undisturbed, empty chunk sits at neutral `0.5`; only a chunk with
both elevated memory and depth can build above neutral; large impulses and bursty input damage it.
Gameplay: a mature, organised landscape absorbs repeated disturbance better; a repeatedly shocked
landscape loses resistance and responds more strongly to the same input.

### 1.6 Calibration / validation status

* The equations and neutral value are source-defined and unit-tested
  (`StructuralResistanceTest`, `StructuralResistancePositiveFormationTest`,
  `FieldDerivativeParityTest`, `StageEAcceptanceGateTest`).
* The **parameter values** are implementation defaults, not empirically calibrated against
  Minecraft gameplay. The source does not claim they are.
* Runtime activation: `ChunkTensionData.integrateAllSubstrateStates` calls
  `SubstrateState.integrateCopy(...)`, which calls `FieldDerivative.computeUnified(...)`, every 5
  ticks. `S` is therefore **runtime-active in the candidate**, independently of D1.
* Gameplay consequence of `S` has not been demonstrated in a controlled experiment. This campaign
  tests it in isolation (section 3) and reports it separately from the ecology acceptance.

---

## 2. Baseline `B`

### 2.1 Two distinct things are called "baseline"

The source contains **two** related but distinct concepts. Conflating them is the main risk in this
part of the audit.

| Concept | Symbol / field | What it is | Where |
|---|---|---|---|
| Local baseline state variable | `B`, `SubstrateState.baseline` | persistent per-chunk field variable with its own ODE | `SubstrateState`, `FieldDerivative` |
| Regional baseline target | `B_region`, `ctx.regionalBaselineTarget` | a slow regional attractor computed from persistent neighbour signals | `RegionalBaseline`, passed by `ChunkTensionData` |

`B_region` is **not** an undisturbed reference snapshot. It is an estimator of the neighbourhood's
persistent pressure/fragility, used as an attractor for local `B`.

### 2.2 Local baseline `B` — exact definition

| Property | Source-established value |
|---|---|
| Name | `SubstrateState.baseline`, NBT key `sBaseline` |
| Type | scalar per chunk |
| Range | `[0, v2ClampMax]`, `v2ClampMax = 4.0` (safety clamp; normal values are small) |
| Initial condition | `0.0` for a new chunk; missing persisted key loads as `0.0` |
| Units | dimensionless |
| Spatial scope | one value per chunk |
| Temporal scope | persistent, integrated every 5 ticks |
| Persistence | per-chunk NBT; survives restart |
| Nature | local variable with a regional attractor; it is **not** an untouched reference state |

Source: `SubstrateState` (field, constructor, `applyUnifiedFieldStep`, `restoreFromPersistence`),
`ChunkTensionData` (NBT `sBaseline`), `RegionalBaseline`, `FieldDerivative`.

### 2.3 Formal update rule

From `FieldDerivative.computeUnified(...)`:

```
localDrive = baselineLocalDriveGain ·
             ( baselineLocalActivationWeight · A/(1+A)
             + baselineLocalMemoryWeight     · M/(1+M)
             + baselineLocalDepthWeight      · D/(1+D) )

regionalPull = (regionalBaselineTarget − B) · baselineRegionalPullRate

decayB = −v2BaselineRelaxation · B − baselineSelfDamping · B

dB = localDrive + regionalPull + decayB
B(t+1) = clamp(B(t) + dB·dt, 0, v2ClampMax)
```

Defaults:

| Parameter | Value |
|---|---|
| `baselineLocalDriveGain` | `0.02` |
| `baselineLocalActivationWeight` | `0.25` |
| `baselineLocalMemoryWeight` | `0.45` |
| `baselineLocalDepthWeight` | `0.30` |
| `baselineRegionalPullRate` | `0.002` |
| `baselineSelfDamping` | `0.01` |
| `v2BaselineRelaxation` | `0.0005` |
| `baselineRegionRadius` | `1` (3×3 Moore neighbourhood) |
| `baselineAspectHistoryWeight` | `0.15` |

### 2.4 Regional baseline target `B_region`

`RegionalBaseline.persistentContribution(state, aspectMean, aspectWeight)`:

```
normM    = M/(1+M)
normD    = D/(1+D)
fragility= max(0, 0.5 − S)·2
base     = 0.40·normM + 0.40·normD + 0.20·fragility
target   = (1−w)·base + w·aspectMean        // w = baselineAspectHistoryWeight
```

`mooreNeighborhoodTarget(...)` averages this contribution over the 3×3 neighbourhood including the
centre. Missing/unloaded neighbours are **skipped**, never treated as zero. Activation `A` is
deliberately excluded so a single activation spike cannot move the regional target.

Note the circular but bounded relationship: `S` contributes to `B_region` through fragility, and
`B` contributes to `S` only via `A/M/D` organisation. This is a designed feedback, not an error.

### 2.5 Inputs and outputs

Inputs to `B`: local `A/M/D`, neighbouring persistent `M/D/S`, aspect history, time.
Outputs of `B`:
1. **Activation susceptibility (direct):** `susceptibility += 0.20 · B/(1+B)`; higher `B` makes the
   same external input produce more `dA`.
2. **Depth ledger (direct, via `B_region`):** `depthLedgerBaselineGain · (B_region/(1+B_region)) ·
   baselinePersistence`; higher regional baseline contributes weakly to depth growth.
3. **Indirect ecological effect:** via `A/M/D` → `T(x)` → chunk/region state → policy.
4. **No direct effect on** ecology succession, road wear or region identity.

### 2.6 Intended gameplay interpretation

`B` is a **slowly adapting baseline pressure / susceptibility** of a place, not a pristine
"original ecosystem" snapshot. It rises where memory and depth persist, is pulled toward the
regional persistent condition, and decays slowly. Gameplay: a place with a high baseline is more
responsive to the same disturbance; a low-baseline place absorbs it more quietly. It also allows a
region to carry a slowly changing historical context rather than resetting after each event.

### 2.7 Baseline drift

Drift is possible and intended:
* `localDrive` grows `B` while `A/M/D` are elevated.
* `regionalPull` moves `B` toward the neighbourhood target.
* `decayB` pulls it down when activity stops.
Because the regional target itself changes with neighbours' `M/D/S`, the baseline is historical and
path-dependent. It is not fixed at world creation.

### 2.8 Calibration / validation status

* Equations and persistence are source-defined and tested (`RegionalBaselineTest`,
  `ZeroInputBaselineTest`, `FieldContractDynamicsTest`, `FieldDerivativeParityTest`).
* Parameter values are defaults, not empirically calibrated.
* Runtime activation: yes, every 5-tick substrate integration, independently of D1.
* Gameplay consequence: not previously demonstrated. This campaign tests the causal dependency in
  isolation (section 3) and reports it separately.

---

## 3. Dependency diagram (source-supported only)

```
                       ┌───────────────────────────────┐
                       │  Six ecology vectors          │
                       │  (forestry, mining, fire,     │
                       │   construction, hunting,      │
                       │   farming)                    │
                       └───────────────┬───────────────┘
                                       │ weighted increments
                                       ▼
                       ┌───────────────────────────────┐
                       │ DisturbanceInterpreter        │
                       │  E(t) scalar + dominant type  │
                       └───────────────┬───────────────┘
                                       │ (only when D1 registered)
                                       ▼
                       ┌───────────────────────────────┐
                       │ SuccessionModel /             │
                       │ SuccessionState (region+local)│
                       └───────────────┬───────────────┘
                                       │ stage, severity, treatment
                                       ▼
                       ┌───────────────────────────────┐
                       │ Minecraft surface mutations   │
                       │ (dirt/coarse/gravel/dead bush)│
                       └───────────────────────────────┘


  Disturbance events (mining, forestry, combat, bulk build, …)
        │ substrate impulse (NOT all vectors; fire/farming absent)
        ▼
  ┌──────────────────────────────────────────────────────────────┐
  │ Substrate field per chunk: A, M, D, B, S                     │
  │                                                              │
  │  S ← organisation(M,D)·gates·(1−S) − impulse² − burst²      │
  │       − recenter(S−0.5)                                      │
  │  B ← localDrive(A,M,D) + (B_region−B)·pull − decay·B         │
  │  B_region ← mean over 3×3 of 0.4·M̂ + 0.4·D̂ + 0.2·fragility(S)│
  │  A ← susceptibility(B,M,D)·external·(1−ρ·S) + transport − …  │
  └───────────────────────────┬──────────────────────────────────┘
                              │
                              ▼
                    T(x) = (0.40·Â + 0.25·M̂ + 0.20·D̂)/0.85
                              │
                              ▼
              chunk state → region state → ecology policy
                              │
                              ▼
                 ecological mutations / spawn ecology
```

Only the arrows above are source-supported. In particular:
* `S` has **no** direct arrow to `SuccessionModel`.
* `B` has **no** direct arrow to `SuccessionModel`.
* Fire and farming have **no** arrow to the substrate field.
* The ecology vectors have **no** arrow to `S` except through whatever substrate impulse their
  event type separately produces (mining/forestry/combat/bulk build).

---

## 4. Causal intervention tests (design, pre-registered)

The variables are derived, so interventions operate on their inputs or on isolated state, not on a
production debug switch. No new runtime configuration option is introduced.

### 4.1 `S` attenuation test (isolated, actual production classes)

Construct two `SubstrateState`-equivalent inputs with identical `A/M/D/B`, identical stencil,
identical external impulse and identical `FieldStepContext`, differing only in `S`:

* `S_low = 0.2`
* `S_high = 0.8`

Call the production `FieldDerivative.computeUnified(...)`. Pre-registered prediction:

```
dA(S_high) < dA(S_low)
```

because `effectiveExternal = external·(1−0.6·S)` differs by a factor
`(1−0.48)/(1−0.12) = 0.52/0.88 ≈ 0.591` on the input term. Verify the observed ratio matches the
source equation (within floating-point tolerance), not merely that the sign differs.

Also test that `S` does **not** alter `dM/dD/dB` except through `A` (which is a state input, not a
derivative) — i.e. the direct attenuation is confined to `dA`.

### 4.2 `S` formation/damage test

* Calm, empty (`A=M=D=0`, gates closed) → `organisation = 0` → `dS = recenter` toward `0.5`;
  verify `S` does not rise.
* Organised (`M=D=1`, gates open) → `dS > 0`; verify build.
* Large impulse (above `sImpulseThreshold`) → `dS < 0`; verify quadratic damage.
* Burst EWMA above threshold → additional negative `dS`.

These are source-equation tests, not gameplay claims.

### 4.3 Baseline susceptibility test

Construct two inputs with identical `A/M/D/S`, identical stencil, external and context, differing
only in `B`:

* `B_low = 0.1`
* `B_high = 1.0`

Pre-registered prediction:

```
dA(B_high) > dA(B_low)
```

because `susceptibility` gains `0.20·B/(1+B)` (≈0.018 vs ≈0.100, a gain of ≈0.082) while the other
terms are unchanged. Verify the observed `dA` difference matches `responseGain · external · 0.20 ·
Δ(B/(1+B))`.

Also verify `dB` moves `B` toward `B_region`:
* `B < B_region` → `dB > 0` (pull up);
* `B > B_region` → `dB < 0` (pull down);
* with `localDrive + regionalPull = decay`, `dB ≈ 0` (equilibrium).

### 4.4 Baseline regional-target test

`RegionalBaseline.mooreNeighborhoodTarget`:
* Missing neighbours are skipped: a 3×3 with only the centre must equal the centre contribution.
* Replacing a low-`M/D` neighbour with a high-`M/D` neighbour raises the target.
* Raising `S` lowers the fragility term and therefore lowers the target (holding M/D).

### 4.5 Combined `S`/`B` intervention in a live scenario

Because production has no arbitrary debug override, the live experiment uses **legitimate
conditions** that produce different `B`/`S`:
* an untouched control chunk (low `B`, `S≈0.5`);
* a chunk with a documented history of sustained, non-catastrophic activity (higher `M/D/B`);
* then apply the same measured impulse to both and compare the activation/tension response.

If the substrate history cannot be made sufficiently different within the experimental window, the
test is reported as **INCONCLUSIVE**, not as a pass. The isolated equation tests still establish the
causal dependency; the live test establishes whether it is observable in gameplay.

---

## 5. What would count as validation

| Claim | Minimum evidence |
|---|---|
| `S` exists and is runtime-active | persisted `sResistance` changes during live gameplay; field snapshots show nonzero `S` evolution |
| `S` attenuates disturbance | isolated production-equation test with the predicted ratio, plus a live correlation where higher `S` chunks show lower `dA` for comparable input |
| `B` exists and is runtime-active | persisted `sBaseline` changes; `B_region` computed from neighbours |
| `B` changes susceptibility | isolated production-equation test with predicted `dA` difference; live baseline comparison where legitimate conditions permit |
| `S`/`B` are not ecology coefficients | source trace: no direct reference in `SuccessionModel`; audit table |

A numerical change alone is **not** validation. The predicted causal role must be demonstrated.

---

## 6. Missing formalisation (recorded, not invented)

The source does **not** provide:
* an empirical calibration of any `S` or `B` parameter against Minecraft gameplay;
* a formal specification of the intended typical ranges of `B` and `S` in ordinary play;
* a direct, independently controllable production interface for setting `B` or `S` (by design —
  no debug override is permitted);
* a vector-resolved interpretation of `S` or `B` (they are aggregate substrate variables).

These gaps are recorded here so that later acceptance claims cannot silently upgrade them. The
repair campaign does not add a new definition for `S`, `B` or `B_region`; it instruments and tests
the existing one.
