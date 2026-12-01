# AWE-3 — Endogenous Substrate Coupling Model

**Baseline commit:** `6a997755b235f5bd84590bc8d583b8cd8560973e`  
**Stage:** AWE-3, endogenous substrate coupling  
**Status:** engineering complete; live Minecraft `NOT EXERCISED`  
**Production insertion point:** `FieldDerivative.computeUnified`  
**Evidence:** `analysis/AWE3_VALIDATION/`

This document derives the coupling from the actual substrate operator. It is not a restatement of
the design prompt, and it records the couplings that were **rejected** as carefully as the two that
were implemented.

---

## 1. Existing substrate semantics

`FieldDerivative.computeUnified` returns a **per-integration-step increment**, not a per-second
rate. `SubstrateState.applyUnifiedFieldStep` applies:

```
A_{n+1} = clamp(A_n + dA, 0, v2ClampMax)      v2ClampMax = 4.0
M_{n+1} = clamp(M_n + dM, 0, v2ClampMax)
D_{n+1} = clamp(D_n + dD, 0, v2ClampMax)
B_{n+1} = clamp(B_n + dB, 0, v2ClampMax)
S_{n+1} = clamp(S_n + dS, 0, 1)
```

There is no `×dt`. One step is five server ticks, `INTEGRATION_DT_SECONDS = 0.25 s`. Integration runs
through `ChunkTensionData.integrateAllSubstrateStates` using a tick-start snapshot and a double-buffered
gather/apply phase.

| Variable | Meaning in the implemented operator | Natural envelope | Existing positive source | Existing loss |
|---|---|---|---|---|
| `A` | transient field activation | `[0, 4]` | external impulse × susceptibility, transport | linear + quadratic dissipation |
| `M` | retained field memory | `[0, 2]` logistic (`memoryMaximum`) | gated sustained-activation formation | activity-shaped forgetting |
| `D` | slow structural depth ledger | `[0, 2 + M/(1+M)]` | activation/flow/aspect/organisation/baseline ledger | depth decay, self-damping, erosion |
| `B` | local regional-baseline estimate | `[0, 4]` | local A/M/D drive, regional pull | relaxation + self-damping |
| `S` | structural resistance | `[0, 1]`, neutral `0.5` | organisation build under stability gate; optional ecological reinforcement (disabled by default) | neutral recentring, impulse/burst damage |

The substrate model is authoritative. AWE-3 adds one additive source term to two variables and an
optional, disabled-by-default source to `S`. It does not replace, reorder or rescale any existing
term. The `S` extension is documented in
`analysis/AWE3_S_STRUCTURAL_COUPLING/IMPLEMENTATION_REPORT.md`.

---

## 2. Derivation principles

1. **A source must be a stock/flow match.** An ecological quantity can only drive a substrate
   variable with the same temporal character. A standing stock cannot inject a transient.
2. **The destination must not already own the same mechanism.** If an existing term already
   represents the proposed influence, the coupling is rejected as double counting.
3. **The source must be bounded by the destination's own envelope.** It may not require the hard
   clamp to stay stable.
4. **The source must vanish when the ecological driver vanishes.** No constant, periodic or random
   forcing; no player dependence.
5. **The source must be non-negative and relax through existing losses.** Ecology builds structure;
   it does not need a separate erosion term because the substrate already owns decay.
6. **The signal must be computable from existing persisted ecological state.** No new persistent
   state unless mathematically unavoidable.

---

## 3. Coupling table

| AWE quantity | Candidate substrate influence | Decision | Mathematical / physical justification |
|---|---|---|---|
| Litter `L` | `M` (Memory) | **COUPLE** | Litter is accumulated, decomposable organic matter: a retained stock with a slow decay, the same temporal character as Memory. It records past biological production after the producing vegetation has changed. |
| Litter `L` | `D` (Depth) | Reject as a separate term | Litter contributes to soil formation, which is already represented by `soilMaturity`; using both would count the same organic input twice. |
| Soil maturity `soil` | `M` | **COUPLE** (with `L`) | Soil organic matter is the durable residue of past organic input. It is the ecological analogue of retained field history. |
| Soil maturity `soil` | `D` | **COUPLE** | Soil is the persistent structural medium. Depth is the substrate's slow structural ledger. |
| Tree `V` | `D` | **COUPLE** (inside `σ_D`) | Standing woody structure is persistent physical structure; it is not a transient perturbation. |
| Shrub `Hs` | `D` | **COUPLE** at half weight | A shrub contributes persistent structure but less vertical/structural capital than a tree. |
| Grass `G`, pioneer `P` | `A`, `M`, `D`, `B` | Reject | Herbaceous cover is transient. Its organic residue already reaches `M`/`D` through litter and soil. Direct coupling would double count and would make stable vegetation generate perpetual substrate change. Grass enters the optional `S` signal only through the derived habitat-complexity index, as an understory structural layer; it is not given an independent direct term. |
| Nutrients `N` | any substrate variable | Reject | Nutrients are an availability index for ecological growth, not a substrate stock. The substrate has no nutrient variable, and mapping `N` to `A` or `D` would be arbitrary. |
| Habitat complexity `C` | `M`, `D`, `A`, `B` | Reject | `C` is derived from `V`/`Hs`/`G`. Using it alongside those variables for `M`/`D` would duplicate their contribution. It is used only in the separate optional `S` integrity signal, where it supplies the understory layer that the woody Depth term omits. |
| Disturbance / disequilibrium | `A` | Reject | Physical disturbance already enters through `U_ext` (impulses, mining, combat, gameplay bias). Adding ecological disturbance to `A` would count the same event twice and would make activation depend on player-caused events. |
| Any ecological variable | `B` | Reject | `B` is an estimator-like regional aggregate of persistent substrate signals. Adding an ecological drive would duplicate its local-drive term and create an unjustified feedback from ecology into its own regional target. |
| Soil `soil`, woody `V`/`Hs`, habitat complexity `C`, litter `L` | `S` | **OPTIONAL** (disabled by default) | `S` already has a complete balance law, so the ecological term is strictly additive, independently switched and saturating. It represents ecological structural integrity (load-bearing soil, standing woody structure, understory complexity, protective litter) and is zero when disabled or when ecology is absent. Impulse/burst damage and neutral recentring are unchanged. |

The production result remains deliberately sparse: **two always-on destination variables with two
composite drivers, plus one optional, independently switched `S` reinforcement that defaults off**.

---

## 4. Implemented equations

### 4.1 Ecological signal

`EcologicalEndogenousCoupling.signal(environment, succession)` produces three bounded indices:

```
σ_M = clamp01( 0.60·L + 0.40·soil )                              organic memory forcing
σ_D = clamp01( 0.65·soil + 0.35·min(1, V + 0.50·Hs) )            structural depth forcing
σ_S = clamp01( 0.35·soil + 0.30·min(1, V + 0.50·Hs)
             + 0.20·C + 0.15·L )                                 structural resistance forcing (optional)
```

Weights:

- `0.60 L + 0.40 soil` separates current decomposable input from accumulated organic stock. The
  0.60/0.40 split mirrors the existing `SuccessionProcess.legacy` weighting of current organic matter
  versus retained legacy, but substitutes the durable soil stock for standing cover because Memory
  records retained history, not present biomass.
- `0.65 soil + 0.35 woody` treats soil as the dominant persistent structural medium and standing
  woody structure as the secondary physical structure. `0.50` for shrubs reflects their smaller
  structural capital relative to trees.
- `σ_S` is a distinct structural-integrity index: load-bearing soil, standing woody structure, the
  derived habitat-complexity understory layer and protective surface litter. Its weights sum to one.
  Because it includes habitat complexity (which carries the grass understory omitted from `σ_D`), it
  is not a function of `σ_M` and `σ_D` alone.

All indices are clamped to `[0,1]`; non-finite values become zero.

### 4.2 Substrate source

```
G_M = κ_M · σ_M · max(0, 1 − M / M_max)          κ_M = 0.000400 per step
G_D = κ_D · σ_D · max(0, 1 − D / D_max(M))       κ_D = 0.000040 per step
G_S = κ_S · σ_S · (1 − S)                        κ_S = 0.000200 per step, disabled by default
G_A = G_B = 0
D_max(M) = depthMaximum + depthCapacityFromMemory · M/(1+M)
```

The source is added inside the canonical derivative:

```
dM = [saturation + forgetting + antiDiffusion + diffusionM] + G_M
dD = [ledger·growthFactor − depthDecay + depthDiffusion] + G_D
dS = [organisationBuild + recenter − impulseLoss − rateLoss] + G_S
```

The brackets are the **unchanged** original operators. When the sources are zero, the code does not
execute the addition at all (`if (gM != 0.0)`, etc.), so the zero-coupling path is bit-identical,
not merely numerically close. This is verified by C1, by `FieldAttributionTest`, and by the
`S`-extension tests.

### 4.3 Units and coefficient selection

Both gains are increments per 0.25 s substrate step, the same unit as `FieldDerivative`.

| Gain | Value | Intrinsic maximum per step | Fraction | Rationale |
|---|---:|---:|---:|---|
| `κ_M` | `0.0004` | `≈0.036` (`memoryFormationGain × depthModulation`) | `≈1.1%` | Small enough not to compete with activation-driven formation; large enough to be measurable over ecological timescales. |
| `κ_D` | `0.00004` | `≈0.00248` (sum of depth-ledger gains at full organisation) | `≈1.6%` | A slow structural contribution, consistent with Depth's role as the slowest substrate ledger. |

The coefficients were **not** tuned to produce a visual effect. They are fixed fractions of the
existing intrinsic maxima and are documented in `AWE3_PERFORMANCE_REPORT.md` and `configuration.csv`.

---

## 5. State dependence, boundedness and reversibility

- **State-dependent:** both sources are multiplied by the destination's own headroom. As `M → M_max`
  or `D → D_max(M)`, the source goes to zero. This reuses the existing logistic/capacity logic instead
  of introducing a second saturation law.
- **Bounded:** `0 ≤ G_M ≤ κ_M` and `0 ≤ G_D ≤ κ_D` for every finite state. The source cannot exceed the
  destination envelope, so the hard clamp is never needed to contain it.
- **Reversible:** the source is non-negative. When ecological forcing falls (litter decomposes, soil
  erodes, woody structure is removed), the source falls to zero and the **unmodified** forgetting and
  depth-decay terms relax the accumulated substrate. No separate ecological erosion term is needed.
- **Order-independent:** the source depends only on the current ecological state and the current
  substrate state, never on chunk processing order.
- **Deterministic:** no randomness, no wall-clock, no player state.

---

## 6. Time integration and sampling

```
RegionEcologyManager.onEndServerTick  (every 4 ticks)
  EnvironmentalProcess.step           AWE-2
  SuccessionProcess.step              AWE-2.5
        |
        v  existing LocalEcologyState (persisted)
        |
ChunkTensionData.integrateAllSubstrateStates  (every 5 ticks)
  EndogenousCoupling.sample(world, pos)   <-- one sample per chunk per step
  SubstrateState.integrateCopy(..., source)
  FieldDerivative.computeUnified(..., source)
        |
        v  one additive increment per step
```

- Ecological state is **sampled once per chunk per substrate integration step**. No second sample
  occurs inside the derivative, the integrator, or any other subsystem.
- The ecological state is piecewise-constant between ecology updates. Because the substrate advances
  by a per-step increment, applying the latest sampled signal once per 0.25 s step is the correct
  discrete-time behaviour. The source is **not** multiplied by `dt` and is **not** re-applied for the
  same elapsed interval.
- Sampling is observational: `RegionEcologyManager` uses `peekLocal`, never `getOrCreateLocal`, so a
  chunk without ecological state yields exactly `NONE`. No chunk is loaded and no state is created.
- If both handlers run on the same tick, the order does not change the sampled value used by the
  substrate step because ecology is only read, not mutated, by the provider.

---

## 7. Duplication and double-counting audit

| Potential duplication | Analysis | Result |
|---|---|---|
| `L` → `M` vs intrinsic activation-driven Memory formation | Intrinsic formation requires `A` above threshold and a sustained-exposure gate; the endogenous term requires organic legacy and is independent of `A`. They can coexist, but neither contains the other. | No duplication |
| `soil` → `M` and `L` → `M` | `soil` is the integral of past organic input; `L` is the current input. The 0.60/0.40 weighting is a stock/flow blend, not two copies of the same instantaneous signal. | Justified blend |
| `soil` → `D` and `V/Hs` → `D` | Soil is the medium; woody structure is the standing physical structure. The weights separate them. | No duplication |
| `L` → `D` | Rejected because soil formation already consumes litter; a direct litter→Depth term would count the same input twice. | Rejected |
| Disturbance → `A` | `U_ext` already carries the physical perturbation. | Rejected |
| Ecology → `B` | `B` already aggregates persistent local substrate signals; an ecological drive would duplicate that aggregation. | Rejected |
| Ecology → `S` | `S` already has a complete balance law, so any ecological term is optional, additive, independently switched, and disabled by default. `σ_S` is a distinct integrity index, not a copy of `σ_M`/`σ_D`. | Optional extension; not active at defaults |

The attribution evidence (C6) confirms that the endogenous contribution is a separate term, not a
relabelling of an existing one: the partition `F_intrinsic + F_transport + G_endo + U_ext` sums to the
computed derivative with a maximum residual of `4.34e-19` over 600 recorded variable-steps.

---

## 8. Experimental isolation

Each coupling can be isolated without changing the production path:

- **Zero source:** `EndogenousSource.NONE` or no provider → exact baseline.
- **Memory only:** `σ_M > 0`, `σ_D = 0` → only `dM` changes.
- **Depth only:** `σ_D > 0`, `σ_M = 0` → only `dD` changes.
- **Ecological differentiation:** barren / grass / forest initial states produce ordered `M` and `D`
  trajectories (C3).
- **Attribution:** `FieldAttribution` records `G_endo` separately from intrinsic, transport and
  external terms (C2, C6).

---

## 9. Explicit limitations

- The coupling is **forward only**. Substrate state already feeds ecology through
  `RegionalSubstrateState`; AWE-3 does not add a new reverse path. The existing feedback is unchanged.
- The model is **not** a claim that soil carbon equals field Memory or that vegetation equals field
  Depth. It is a bounded information/structural analogy justified by temporal character and by the
  directive's explicit examples. The mapping is documented and reversible.
- No live Minecraft, world-save reload, TPS/MSPT or gameplay effect is claimed. Live verdicts remain
  `NOT EXERCISED`.
- No AWE-4 spatial transport, AWE-5 block placement, or AWE-6 dormant catch-up is implemented.
