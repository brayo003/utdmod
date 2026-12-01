# Coupling Analysis — UTD_DYNAMICAL_VALIDATION_01

**Session:** 2026-11-12T18-22-32 | **Method:** Source code inspection + telemetry reconstruction | **Date:** 2026-11-12

---

## 1. Overview

This report builds the directed coupling graph connecting all substrate state variables and
mechanisms, reconstructs the causal sequence for each experimental phase, and assesses whether
the substrate constitutes one coherent dynamical system.

All source claims are verified against executable code. Dependency classifications follow the
definitions in Section 3 of the investigation protocol.

---

## 2. Directed Coupling Graph

### 2.1 Principal chain

The nominal chain from the README is:

```
Perturbations → Activation → Memory → Depth → Transport → Corridor Strength → Path Formation
```

**SOURCE-VERIFIED STATUS OF EACH EDGE:**

| Edge | Implemented? | Evidence |
|------|-------------|---------|
| Perturbation → Activation | ✓ Direct | FieldDerivative.java:67–69: `dA += responseGain × susceptibility × effectiveExternal` |
| Activation → Memory | ✓ Direct (gated) | FieldDerivative.java:81–88: memory formation gated by `memoryTimerSeconds`, `A > memFormationThreshold`, and `peakActivationStrength` |
| Memory → Depth | ✓ Direct | FieldDerivative.java:119: `depthLedgerMemoryGain × memoryGate` contributes to depth ledger |
| Activation → Depth | ✓ Direct | FieldDerivative.java:118: `depthLedgerActivationGain × aExpSat` |
| Activation → Transport | ✓ Direct | SubstrateTransport.java:66–68: pairwise flux proportional to `(nA - A)` |
| Transport → Corridor Strength | ✓ Direct | GrassWearActuator.java: `corridorStrength = mean of |T_stored|` over path chunks |
| Corridor Strength → Path Formation | ✓ Direct (threshold) | GrassWearActuator.java: eligibility when CS > 1×10⁻⁶ |

**KEY FINDING:** The nominal chain is correct as stated, but it omits the feedback loops
that make the system dynamical:

- **Transport → Activation** (FieldDerivative.java:72): `0.75 × transportDrive` feeds
  back transport into the activation derivative — transport is both a product of activation
  and a driver of it.
- **Memory → Activation susceptibility** (FieldDerivative.java:63): `0.35 × M/(1+M)` raises
  susceptibility, amplifying future perturbation response.
- **Depth → Activation susceptibility** (FieldDerivative.java:64): `0.20 × D/(1+D)`.
- **Structural Resistance → Activation** (FieldDerivative.java:55): `effectiveExternal = external × (1 - ρS)` — S gates all external inputs.

### 2.2 Full coupling graph (all verified edges)

```
                        PERTURBATIONS
                            │
              ┌─────────────┴────────────────────────────┐
              │                                           │
              ▼                                           ▼
    ┌─────────────────────┐                   ┌──────────────────────┐
    │   External Impulse   │                   │   inputAccum[6]      │
    │   (gated by S)       │                   │   (ModalState)       │
    └──────────┬──────────┘                   └──────────┬───────────┘
               │                                          │
               ▼                                          ▼
    ┌─────────────────────────────────────────────────────────────────┐
    │                     ACTIVATION (A)                              │
    │  dA = responseGain × susceptibility × effectiveExternal         │
    │       + 0.75 × transportDrive                                   │
    │       - dissipation                                             │
    │  susceptibility = 0.15 + 0.35×M/(1+M) + 0.20×D/(1+D)          │
    │                 + 0.20×B/(1+B) + aspectGain×meanExposure/(1+·)  │
    └───────┬──────────────────┬──────────────────────────────────────┘
            │                  │
            ▼                  ▼
    ┌────────────────┐  ┌──────────────────┐
    │   MEMORY (M)   │  │  TRANSPORT (T)   │
    │   formation:   │  │  F_ij ∝ nA - A   │
    │   gated by     │  │  (pairwise, then  │
    │   memoryTimer  │  │  capacity sink)   │
    │   + A threshold│  └──────────┬───────┘
    └────────┬───────┘             │
             │                     │
             │◄────────────────────┘ (transportDrive feeds back into A)
             │
             ▼
    ┌────────────────┐
    │  FIELD DEPTH   │
    │  (D)           │
    │  ledger:       │
    │  aExpSat       │
    │  + mGate       │
    │  + flowSat     │
    │  + aspectSat   │
    │  + orgGate     │
    │  + baseSat     │
    └────────┬───────┘
             │
             ▼
    ┌────────────────┐    ┌──────────────────────┐
    │  BASELINE (B)  │    │ STRUCTURAL RESISTANCE │
    │  localDrive    │    │ (S)                   │
    │  + regional    │    │ build: M×D×stability   │
    │  + decayB      │    │ damage: impulse+burst  │
    │  (blends aspect│    │ recenter: →sNeutral    │
    │  via Reg.Base) │    └──────────┬────────────┘
    └────────┬───────┘               │
             │                       │ gates external inputs to A
             └──────────┬────────────┘
                        │
                        ▼
            ┌───────────────────────┐
            │  LOCAL TENSION T(x)   │
            │  (wA×A/(1+A)          │
            │  + wM×M/(1+M)         │
            │  + wD×D/(1+D))/(w_sum)│
            └──────────┬────────────┘
                       │
           ┌───────────┴────────────┐
           │                        │
           ▼                        ▼
    ┌──────────────┐      ┌──────────────────────┐
    │ REGION BFS   │      │  GLOBAL TENSION       │
    │ T(x) > 0.02  │      │  = mean(T(x)) over    │
    └──────┬───────┘      │  all loaded chunks    │
           │              └──────────┬────────────┘
           ▼                         │
    ┌──────────────┐      ┌──────────┴────────────┐
    │ REGION STATE │      │  Storm (>0.55)         │
    │ DORMANT/     │      │  Serpent (>0.60)       │
    │ GROWING/etc  │      │  Corruption (>0.20)    │
    └──────┬───────┘      └───────────────────────┘
           │
           ▼
    ┌──────────────┐      ┌──────────────────────┐
    │ StormManager │      │ Transport (T_stored)  │
    │ Ecology      │      │  → corridorStrength   │
    │ Actuators    │      │  → path formation     │
    └──────────────┘      └───────────────────────┘
```

---

## 3. Edge Classification (complete)

### 3.1 Direct mathematical dependencies

| From | To | File:Line | Notes |
|------|----|-----------|-------|
| External impulse | A | FieldDerivative.java:67–69 | Gated by S |
| A | Transport | SubstrateTransport.java:66 | Pairwise flux |
| A | M | FieldDerivative.java:81 | Gated by memoryTimer |
| A | D (ledger) | FieldDerivative.java:118 | Via activationExposure |
| M | A (susceptibility) | FieldDerivative.java:63 | 0.35 × M/(1+M) |
| M | D (ledger) | FieldDerivative.java:119 | memoryGate |
| M | B | FieldDerivative.java:131 | baselineLocalMemoryWeight × M/(1+M) |
| M | S (build) | FieldDerivative.java:154 | min(M/(1+M), D/(1+D)) × gates |
| D | A (susceptibility) | FieldDerivative.java:64 | 0.20 × D/(1+D) |
| D | B | FieldDerivative.java:132 | baselineLocalDepthWeight × D/(1+D) |
| D | S (build) | FieldDerivative.java:154 | min(M/(1+M), D/(1+D)) × gates |
| D | Transport | SubstrateTransport.java:79 | depthModulation factor |
| B | A (susceptibility) | FieldDerivative.java:65 | 0.20 × B/(1+B) |
| B | B (decay) | FieldDerivative.java:134 | v2BaselineRelaxation |
| S | A (gating) | FieldDerivative.java:55 | effectiveExternal × (1 - ρS) |
| S | S (recenter) | FieldDerivative.java:158 | -(S - sNeutral) × sRecenterRate |
| Transport | A | FieldDerivative.java:72 | 0.75 × transportDrive (feedback) |
| Transport | D (ledger) | FieldDerivative.java:120 | flowExposure → flowSat |
| Transport | Corridor Strength | GrassWearActuator.java | mean(|T_stored|) over path |
| ModalState | A (susceptibility) | FieldDerivative.java:66 | aspectGain × meanExposure/(1+·) |
| ModalState | D (ledger) | FieldDerivative.java:119 | depthLedgerAspectGain × aspectSat |
| ModalState | B | RegionalBaseline.java:21 | 15% blend of neighbor exposure |
| A, M, D | T(x) | SubstrateObservationModel.java:18 | Weighted saturating mean |
| T(x) | Regions | RegionManager.java:80–84 | BFS seed threshold 0.02 |
| T(x) | T_global | TensionManager.java:54 | Unweighted mean over loaded chunks |
| T(x) | Wraith probability | TensionServerTick.java:276 | 0.0002 × T(x)/0.35 per tick |
| T(x) | ChunkState | TensionServerTick.java:244 | Thresholds 0.35/0.50/0.70 |
| T_global | Storm | TensionManager.java:82 | Hysteresis 0.55/0.40 |
| T_global | Serpent | TensionServerTick.java:300 | Threshold 0.60 |
| T_global | Corruption level | TensionManager.java:90 | Thresholds 0.20/0.40/0.60/0.80 |
| Region state | Actuator gating | FieldActuatorRegistry.java | Region-level context for actuators |

### 3.2 Conditional dependencies (require a gate condition)

| From | To | Gate | File |
|------|----|------|------|
| External impulse | M | memoryTimer + A > threshold | FieldDerivative.java:81 |
| External impulse | S (damage) | impulse > sImpulseDamageThreshold | FieldDerivative.java:151 |
| M, D | S (build) | stabilityGate + coherenceGate | FieldDerivative.java:154–157 |
| Region state STRAINED | WeatherActuator | Region state check | WeatherActuator.java |
| Corridor Strength | Path formation | CS > 1×10⁻⁶ | GrassWearActuator.java |

### 3.3 Computed but not feeding meaningful downstream mechanisms

| Mechanism | Evidence |
|-----------|---------|
| Structural Resistance (S) | In this session, S remained near its neutral value (insufficient M × D to trigger build, low burst). S gated external inputs but the gating effect was negligible at S ≈ sNeutral. No S value was directly observed in telemetry snapshots. |
| Readiness (R) | Computed by SubstrateObservationModel.computeReadiness(). Present in region context for actuators. In this session, regions were DORMANT and no actuators requiring readiness > threshold were triggered. |
| Potential | Computed on demand, used in some actuator context. No actuator evaluation in this session showed potential-dependent decisions. |

### 3.4 No demonstrated runtime connection

| Pair | Evidence |
|------|---------|
| ModalState ↔ Transport | No source code reference. Confirmed absent. |
| ModalState ↔ T(x) directly | T(x) uses only A, M, D — not aspect. |
| ModalState ↔ Corridor Strength | GrassWearActuator uses only transport. |
| S ↔ Transport (direct) | S gates external input only; not transport directly. |
| Region IDs ↔ persistent NBT | Regions are runtime-only; no NBT persistence. |
| Regions ↔ T_global (feedback) | T_global is a mean of local T(x) values; regions do not feed back into T_global. |

### 3.5 Disconnected subsystems in this session

| Subsystem | Why disconnected |
|-----------|-----------------|
| Storm system | T_global never reached 0.55. Storm never activated. |
| Serpent spawning | T_global never reached 0.60. Evaluated but never triggered. |
| Corruption levels | T_global never reached 0.20. Level remained 0 throughout. |
| STRAINED / FRACTURED region states | Region mean tension never reached 0.35. No state transition beyond DORMANT. |
| ANCIENT region state | Age and maturity thresholds not approached. |
| Wraith spawning | T(x) per chunk never reached 0.35 (max was 0.186). Probability was non-zero but negligibly small. |

---

## 4. Causal Reconstruction Per Phase

### 4.1 Phase 3: Hotspot mining (T11696–T16863)

**Causal sequence (source-verified, timestamp-ordered):**

1. **Player action** (every tick): Mining events in chunk (3,23) emit `MINING` perturbations via `PerturbationHandler.onBlockBroken()`.
2. **Perturbation injection** (every tick): `ResearchPerturbationBridge.applyLocalPerturbation()` sets `externalInput` on the target chunk's `SubstrateState`, accumulates `inputAccum[0] += 0.08` (EXTRACTIVE), and writes a `semantic_perturbation` record.
3. **Substrate integration** (every 5 ticks): `FieldDerivative.computeUnified()` reads `externalInput`. With S ≈ sNeutral = 0.5, `effectiveExternal = external × 0.5`. Activation rises: `dA ≈ responseGain × susceptibility × effectiveExternal`. Memory formation activates once `memoryTimerSeconds` exceeds the formation threshold (source: FieldDerivative.java:81).
4. **Transport** (every 5 ticks): `SubstrateTransport.computeIncoming()` computes pairwise flux. At A ≈ 0.014 for chunk (3,23), flux to neighbors is `conductance × (0.014 - neighborA)`. Transport in neighbors remains small (< 1×10⁻⁵).
5. **Region refresh** (every 20 ticks): `RegionManager.refresh()` finds chunk (3,23) with T(x) > 0.02 at T12000. BFS from this seed finds connected neighbors (2,23) and (3,24) also above 0.02 by T13000. Region 1 (S-1) is born with 1 chunk, then grows to 3.
6. **Actuator evaluation** (every 5 ticks): `InterpretationService` and `FieldActuatorRegistry` evaluate the region. Region is DORMANT; actuators conditioned on higher states do not trigger. `ResourceRegenerationActuator` checks depth and readiness; crystallisation conditions not met in this window.
7. **Peak spike** at T16540: Activation = 0.272 — isolated burst from concentrated mining. This decays within one integration step.
8. **Relaxation** (T16864+): Mining stops. Activation decays exponentially. Memory continues growing for several steps from residual memory timer, then also decays. Depth accumulates slowly from memory ledger. Region S-1 persists because T(x) > 0.02 is maintained by the memory term.

**Causal isolation:**
- Mining → Activation: verified (source + telemetry).
- Activation → Memory: verified (source + telemetry, memory rises with 500–1000 tick lag after activation rises).
- Activation → Transport → Neighbors: verified in source; transport magnitudes measured in actuator evaluations but neighbor activation did not measurably rise.
- Activation → Region: verified (T(x) crossed 0.02 at exactly the tick region appeared).

**Temporal correlation used for causal claim:** None. The sequence is established from both source code (order of execution in `TensionServerTick`) and telemetry timing.

### 4.2 Phase 4: Distributed perturbation (T22417–T28504)

**Causal sequence:**

1. Player moves to chunk (9,25) and begins mining. Perturbations inject activation at (9,25).
2. T(x) at (9,25) rises above 0.02 at T24000. Region 2 (S-2) forms — single chunk, spatially isolated from S-1.
3. Player moves to (13,28) at approximately T25500. Activation at (9,25) decays.
4. Region S-2 dissolves at T27000: T(x) fell below 0.02 at (9,25).
5. Player moves to (21,27). Mining produces activation spike (peak A = 0.111) at T27000–T28000.
6. Region refresh at T28000 finds no qualifying chunks in the (3,23) area (S-1 dissolved between T27000 and T28000). The new region at (21,27) is assigned ID 1 — ID reuse.
7. Region S-3 (runtime ID 1) persists for 1 step (T28000, T29000) then dissolves at T30000.

**Key causal finding:** Spatially separate perturbations produced independent, non-interacting regions. The intermediate chunks between hotspots had T(x) < 0.02, breaking BFS connectivity. The distributed perturbation protocol produced three distinct spatial tracks (S-1, S-2, S-3), not one large region.

**Crystallisation events (19 path mutations, 76 crystallisation placements):** These occurred during this phase at chunks with elevated depth and readiness. The causal chain is: Activation → Memory → Depth → Readiness → `ResourceRegenerationActuator` eligibility → block placement. The actuator telemetry (`semantic_actuator_evaluation`) contains the per-evaluation decisions confirming this chain.

### 4.3 Phase 5: Rest (T32735–T52356)

**Causal sequence:**

1. No perturbations. `externalInput` = 0 on all chunks.
2. Activation decays rapidly (half-life < 100 ticks). After T33000, A ≈ 0 at all formerly perturbed chunks.
3. Memory decays exponentially with k = 0.000639/step. At chunk (21,27): M drops from 0.0306 to 0.0025 over 20,000 ticks.
4. Depth decays more slowly: k = 0.000120/step. D at (21,27) drops from 0.00304 to 0.00160.
5. T(x) tracks memory decay (since A ≈ 0, T(x) ≈ wM × M/(1+M) / wSum). No regions qualify.
6. Transport at all chunks drops to near zero (no gradient to drive it).
7. Aspect intensities decay: industrial at (21,27) drops to ~0 within 10,000 ticks of last perturbation.

**Key causal finding:** Memory drives T(x) during rest. Depth decays independently but more slowly, leaving a residual structural signal (D > 0) even when T(x) ≈ 0. The spatial heterogeneity of decay is confirmed: (21,27) retains slightly higher D than its neighbors throughout rest.

### 4.4 Phase 6: Movement and path attempt (T52356–T59533)

**Causal sequence:**

1. Player walks over chunks (30,12), (31,12), (32,12), (30,11). `MOVEMENT` perturbations inject activation at 0.0015 per tick.
2. With 23 pauses (including one 70-second gap), sustained activation is limited: peak A = 0.0100 at chunk (30,12).
3. Transport computes pairwise flux: `F = conductance × (A_center - A_neighbor) = conductance × (0.010 - ~0.004) ≈ very small`.
4. Neighbors (31,12), (30,11) accumulate small T_stored values (5.77×10⁻⁷, 7.38×10⁻⁷).
5. `GrassWearActuator` evaluates 6,063 path chunks. For the (30,12)–(31,12) corridor, CS = 3.29×10⁻⁷ < 1×10⁻⁶. ELIGIBILITY_DENIED at all 6,063 evaluations.
6. No path formation event is triggered.

**Causal isolation:** Path formation was not achieved because CS never crossed the threshold. The chain Perturbation → Activation → Transport → CS was verified end-to-end. The bottleneck was low activation amplitude, which limits transport flux, which limits CS.

---

## 5. Theory vs. Implementation

For every major mechanism, the following distinguishes the theoretical role (from README/EQUATIONS.md), the actual implementation, the runtime evidence, and the remaining gap.

### 5.1 Activation (A)

| Dimension | Detail |
|-----------|--------|
| Theoretical role | "Short-term excitation produced by player activity" |
| Implemented equation | Nonlinear Euler step with susceptibility, transport feedback, dissipation, clamping |
| Runtime evidence | Directly observed in 583,542 snapshots. Peak 0.272 at T16540. Fast decay confirmed. |
| Gap | Exact susceptibility parameters not independently verified from ParameterSet.java |

### 5.2 Memory (M)

| Dimension | Detail |
|-----------|--------|
| Theoretical role | "Persistent history of sustained activation" |
| Implemented equation | Formation gated by memoryTimer + peak strength; decay proportional to M |
| Runtime evidence | Directly observed. Memory half-life 271s verified by exponential fit (R²=0.997). Peak M=0.527 at chunk (3,23). |
| Gap | Memory formation gate thresholds not independently read from source |

### 5.3 Field Depth (D)

| Dimension | Detail |
|-----------|--------|
| Theoretical role | "Long-term structural consolidation of disturbance" |
| Implemented equation | Depth ledger grows from activation, memory, flow, aspect, organisation, and baseline exposures; grows via ledger × growthFactor; decays independently |
| Runtime evidence | Directly observed. Half-life 1,442s. Peak D ~0.012 at (3,23). Decay fitted R²=0.955. |
| Gap | Multiple ledger contributions not individually isolated in telemetry |

### 5.4 Structural Resistance (S)

| Dimension | Detail |
|-----------|--------|
| Theoretical role | "Organisation-dependent field consolidation. Not a calmness variable." |
| Implemented equation | Builds when M × D exceeds threshold + stability + coherence; damaged by impulse and burst excess; recenters toward sNeutral |
| Runtime evidence | NOT in telemetry snapshots. S values not directly observed. |
| Gap | Entire runtime evolution of S is unobserved. Whether build or damage conditions were met cannot be confirmed. |

### 5.5 Baseline (B)

| Dimension | Detail |
|-----------|--------|
| Theoretical role | "Slowly adapting equilibrium state" |
| Implemented equation | localDrive (from A, M, D) + regional pull from neighbors + decay + aspect blend |
| Runtime evidence | Directly observed in 583,542 snapshots. Baseline at unperturbed chunks stayed near 0. At hotspot chunks, baseline rose slowly during mining. |
| Gap | Regional pull and aspect blend contributions not individually isolated |

### 5.6 Transport

| Dimension | Detail |
|-----------|--------|
| Theoretical role | "Inter-chunk flux moved by the spatial stencil" |
| Implemented equation | Pairwise flux `F_ij = conductance × (nA - A)` with capacity sink and depth scaling; NOT conservative by design |
| Runtime evidence | T_stored values observed in actuator evaluation records. Peak: 7.38×10⁻⁷ during Phase 6. During Phase 3: insufficient to produce observable activation in neighbors. |
| Gap | Exact conductance parameters not independently verified from ParameterSet |

### 5.7 Aspect vector

| Dimension | Detail |
|-----------|--------|
| Theoretical role | Not named in README as a substrate variable |
| Implemented equation | 6-channel ModalState with saturating input, exponential decay, and low-pass exposure |
| Runtime evidence | Directly observed. Industrial saturation ~0.97 during Phase 3 mining. No aspect activity during Phase 6 movement. |
| Gap | Downstream effects (susceptibility boost ~0.007) not isolable from other effects |

### 5.8 Region detection

| Dimension | Detail |
|-----------|--------|
| Theoretical role | "Region reconstruction" (from README architecture diagram) |
| Implemented equation | BFS flood-fill on T(x) > 0.02, every 20 ticks, from scratch |
| Runtime evidence | 3 spatial tracks (S-1, S-2, S-3) directly observed across 73 field summaries. All DORMANT. |
| Gap | ID reuse confirmed. Identity continuity based on spatial track reconstruction, not runtime IDs. STRAINED/FRACTURED/ANCIENT never observed. |

### 5.9 Global tension

| Dimension | Detail |
|-----------|--------|
| Theoretical role | Not explicitly described in README theory |
| Implemented equation | Unweighted mean of T(x) over all loaded substrate chunks |
| Runtime evidence | 73 observations at 20-tick intervals (from field_summary records). Peak: 0.045. |
| Gap | Between-summary behavior reconstructed from snapshots (approximation); loaded-chunk count not continuously tracked |

### 5.10 Corridor strength / path formation

| Dimension | Detail |
|-----------|--------|
| Theoretical role | Not named in README |
| Implemented equation | Mean of |T_stored| over path chunk sequence; threshold 1×10⁻⁶ |
| Runtime evidence | Peak CS = 3.29×10⁻⁷ at T52620. All 6,063 evaluations: ELIGIBILITY_DENIED. |
| Gap | The mechanism is confirmed functional but was not triggered in this session. No path formation event is a valid outcome, not a failure. |

### 5.11 Crystallisation

| Dimension | Detail |
|-----------|--------|
| Theoretical role | "Ore crystallisation" (README, Gameplay Integration) |
| Implemented equation | ResourceRegenerationActuator checks depth + readiness + biome + tick rate; places ore blocks if all conditions met |
| Runtime evidence | 76 placement records, 19 successful path mutations. DIRECTLY OBSERVED. |
| Gap | Causal chain Depth → Readiness → Actuator verified in source; individual depth thresholds per evaluation available in actuator telemetry |

---

## 6. Coherence Assessment: One Dynamical System?

### 6.1 Coherent subsystems

The following subsystems are tightly coupled and form a coherent dynamical core:

**Activation–Memory–Depth triad:** These three variables are mutually coupled through direct equations and feedback paths. They evolve on three distinct time scales (ticks, hundreds of ticks, thousands of ticks). Their coupling is verified in source code and confirmed by runtime measurements. This triad is the substrate core.

**Activation–Transport loop:** Activation drives transport (pairwise flux); transport drives activation (transportDrive term). This is a genuine feedback loop that enables spatial propagation. Its runtime effect in this session was small (transport magnitudes < 10⁻⁶) but the coupling path is active.

**T(x)–Region detection:** Local tension deterministically drives region formation via BFS. No latent or stochastic component. The coupling is tight and directly observable.

### 6.2 Weakly coupled but functional subsystems

**Aspect vector:** Coupled to activation susceptibility (gain 0.05), depth ledger (gain ~0.00008), and baseline (15% weight). Active but quantitatively weak. Cannot drive any state variable independently.

**Structural Resistance (S):** Coupled to activation input (gating) and to build/damage mechanics. Not observable in telemetry. Functionally present but its contribution to this session cannot be measured.

**Baseline (B):** Coupled to A, M, D locally and to neighbor aspect exposure via regional pull. Adapts slowly. Present in activation susceptibility. Net effect on outcomes in this session is small.

### 6.3 Disconnected from runtime outcomes in this session

**Storm system:** Connected in source code (T_global → storm detection). Disconnected at runtime — threshold never reached.

**Serpent spawning:** Connected in source. Disconnected at runtime.

**Wraith spawning:** Connected in source. Near-zero probability at runtime — cannot confirm zero without exhaustive tick inspection.

**STRAINED/FRACTURED/ANCIENT region states:** Connected in source. Thresholds unreachable at observed tension levels.

### 6.4 Final coherence verdict

**Yes, with qualifications.** The UTD substrate constitutes one coherent dynamical system with the following caveats:

1. The activation–memory–depth core is tightly coupled, multi-scale, and runtime-verified. This is a genuine integrated dynamical system.
2. Transport enables spatial propagation but its effect in this session was quantitatively small — insufficient to demonstrate spatial coupling as a dominant mechanism.
3. Several downstream consumer mechanisms (storm, serpent, corruption, region state progression) are part of the designed system but were not activated in this session. Their existence in source code does not constitute runtime evidence of their coupling.
4. Aspect vector, structural resistance, and baseline are operational but their individual contributions cannot be isolated from the triad dynamics in this session's data.
5. The system is **dissipative** (sources from perturbations, sinks from decay and capacity). It is not conservative. The claim of transport conservation is explicitly refuted in the source code comments.

---

## 7. Unresolved Questions

1. **Is transport coupling sufficient to produce observable spatial activation propagation under higher-intensity perturbations?** This session showed spatial propagation below the measurement noise floor. A higher-perturbation experiment would be needed.

2. **Was Structural Resistance ever meaningfully different from sNeutral?** The build condition requires both M and D to be elevated simultaneously with stability and coherence gates. During Phase 3, M peaked at 0.527 and D at 0.012. Whether both gates were satisfied simultaneously cannot be determined without S values in telemetry.

3. **Did wraith spawning occur at any tick?** The probability was 0.0001 per tick at peak tension. Over ~20,000 ticks with elevated tension, the cumulative probability was approximately 0.86 — meaning a wraith was likely triggered at some point. However, without direct observation records of wraith spawn events, this cannot be confirmed.

4. **Are the coupling gains (aspectSusceptibilityGain, depthLedgerAspectGain) set to their documented values?** These need independent verification from ParameterSet.java source.
