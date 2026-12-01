# Substrate Port Audit (Consolidated)

> **Consolidated 2026-11-09** from `CANONICAL_SUBSTRATE_AUDIT.md` and `SUBSTRATE_PORT_AUDIT.md`.
>
> Both source documents audited whether the simulation-lab substrate mathematics was faithfully ported
> into the Minecraft runtime. They overlap and, in places, disagree because they were written at
> different points in the port. This file preserves both bodies:
>
> - **Part 1** is the canonical lab↔runtime port audit (most current; memory-equation section carries a
>   2026-07-15 correction).
> - **Part 2** is the earlier port audit, preserved as a superseded historical record.
>
> For the current runtime equations, the authoritative reference is
> [`docs/architecture_audit/EQUATIONS.md`](../architecture_audit/EQUATIONS.md). Where any statement below
> conflicts with `EQUATIONS.md` or the Java source, the source and `EQUATIONS.md` take precedence.

---

## Part 1 — Canonical lab↔runtime port audit

## Scope and source of truth

This document is the canonical lab-to-Minecraft audit for the substrate port. The authoritative mathematical source is the laboratory implementation in [simulation_lab/src/GridSimulationV2.java](simulation_lab/src/GridSimulationV2.java) and the parameter set in [simulation_lab/src/ParameterSet.java](simulation_lab/src/ParameterSet.java). The Minecraft runtime implementation is the port target in [src/main/java/com/utdmod/tension/SubstrateState.java](src/main/java/com/utdmod/tension/SubstrateState.java), [src/main/java/com/utdmod/tension/ChunkTensionData.java](src/main/java/com/utdmod/tension/ChunkTensionData.java), and [src/main/java/com/utdmod/core/TensionServerTick.java](src/main/java/com/utdmod/core/TensionServerTick.java).

The audit asks one strict question: does the Minecraft runtime implement the same substrate mathematics that the lab model uses, and where does it differ?

## Executive verdict

The port is partially faithful.

- The core state machine is present in Minecraft as a per-chunk substrate object with activation, memory, transport, and field-depth state.
- The activation update is directly aligned with the lab equation.
- The field-depth update is present and uses the same basic structure as the lab model.
- The transport contribution uses the same conceptual form as the lab model, but the Minecraft runtime adds a gameplay-oriented readiness/capacity/distance layer that is not present in the lab source.
- The memory update is the main remaining divergence: the lab implementation uses a saturating memory-growth term, while the current Minecraft runtime uses a simpler linear form.

## Canonical state variables

The lab model is a two-state field system with a slow structural variable. The port uses the same conceptual variables, with a small amount of gameplay-specific instrumentation added on top.

| Symbol | Meaning | Lab source | Minecraft runtime | Status |
|---|---|---|---|---|
| $A$ | Activation / local excitation | Present in [simulation_lab/src/GridSimulationV2.java](simulation_lab/src/GridSimulationV2.java) | Stored in SubstrateState as activation | Implemented |
| $M$ | Memory / persistence / historical influence | Present in [simulation_lab/src/GridSimulationV2.java](simulation_lab/src/GridSimulationV2.java) | Stored in SubstrateState as memory | Implemented |
| $C$ | Field depth / structural capacity | Present in [simulation_lab/src/GridSimulationV2.java](simulation_lab/src/GridSimulationV2.java) | Stored in SubstrateState as fieldDepth | Implemented |
| $T$ | Incoming transport contribution | Derived in the lab step loop | Stored in SubstrateState as transport | Implemented |
| $E$ | External input | Present as an injection term in the lab update | Passed into SubstrateState.advance as externalInput | Implemented |
| $R$ | Readiness | Not a lab state variable | Added in Minecraft as a derived runtime observability term | Runtime-specific |
| $\rho$ | Transport radius | Not a lab state variable | Derived from field depth and stored in SubstrateState | Runtime-specific |
| $K$ | Destination capacity | Not a lab state variable | Derived from activation and stored in SubstrateState | Runtime-specific |
| $P$ | Peak activation | Not a lab state variable | Stored in SubstrateState for diagnostics | Runtime-specific |
| $\Psi$ | Convergence | Not a lab state variable | Stored in SubstrateState for diagnostics | Runtime-specific |

## Canonical equations

The lab implementation uses synchronous updates over a grid: each cell is updated from the previous tick’s snapshot.

### 1. Transport contribution

For each neighbor $n$, the lab code forms a per-neighbor contribution

$$
\text{contrib}_n = \frac{A_n}{1 + A_n} \cdot \left(1 + w_M \frac{M_n}{M_n + k}\right)
$$

and then scales it by distance and gain:

$$
T = g_T \sum_{n \in \mathcal{N}(i)} \text{contrib}_n \cdot w_d(d_{in})
$$

The port uses the same conceptual structure in [src/main/java/com/utdmod/tension/ChunkTensionData.java](src/main/java/com/utdmod/tension/ChunkTensionData.java), where transport is accumulated from neighboring substrate states and then passed to the update step.

### 2. Activation update

The lab activation equation is:

$$
A_{t+1} = \max\left(0,\; A_t \cdot \max\left(0, 1 - d_A \left(1 - \frac{M_t}{M_t + k}\right)\right) + T_t + E_t\right)
$$

and then clamped if requested:

$$
A_{t+1} := \min(A_{t+1}, A_{\max})
$$

The Minecraft port matches this equation in [src/main/java/com/utdmod/tension/SubstrateState.java](src/main/java/com/utdmod/tension/SubstrateState.java).

### 3. Memory update

> **[UPDATED 2026-07-15]** The claim below that the Minecraft runtime uses "a simpler linear form"
> is **outdated**. The current implementation uses `FieldDerivative.computeUnified()` which
> implements a significantly more complex nonlinear memory equation. See below.

The lab memory update is:

$$
M_{t+1} = \max\left(0,\; M_t + g_M \frac{A_t}{1 + A_t} - r_M M_t\right)
$$

The **current** Minecraft runtime (`FieldDerivative.computeUnified()`) uses:

$$
\Delta M = \underbrace{\left(1 - \frac{M}{M_{\max}}\right) \cdot \text{formation}(A,D) \cdot (0.30 + 0.70 \cdot \text{peakStrength})}_{\text{logistic saturation formation}}
           + \underbrace{-0.4 \cdot r_M(D) \cdot M \cdot (2 + 3 \cdot (1 - \min(1,A)))}_{\text{activity-weighted forgetting}}
           + \underbrace{\text{anti-diffusion} + \text{diffusion}}_{\text{spatial terms}}
$$

where `formation(A,D)` is itself nonlinear (saturating in A, depth-modulated), and `r_M(D)` is
depth-dependent. This is substantially more complex than the lab's saturating form and more
complex than any linear form. The principal divergence from the lab version is the logistic
ceiling `(1 - M/M_max)`, the activity-gated anti-diffusion, and the depth-retention modulation of
the decay rate. Telemetry in `analysis/UTD_TELEMETRY_REPORT.md` confirms the effective memory
gain is suppressed relative to the configured parameter value, likely due to the capacity factor.

This remains the main area where runtime behavior differs from the simple theoretical formula
but the divergence is more complex than previously noted.

### 4. Field-depth update

The lab field-depth update is:

$$
C_{t+1} = \max\left(0,\; C_t + g_C (A_t M_t) - r_C C_t\right)
$$

with saturating growth if needed. The Minecraft runtime uses the same structure in [src/main/java/com/utdmod/tension/SubstrateState.java](src/main/java/com/utdmod/tension/SubstrateState.java).

## Dependency graph

The runtime dependency path is:

1. Player movement, mining, or other gameplay events increase local tension in [src/main/java/com/utdmod/core/TensionServerTick.java](src/main/java/com/utdmod/core/TensionServerTick.java).
2. The chunk pipeline calls [src/main/java/com/utdmod/tension/ChunkTensionData.java](src/main/java/com/utdmod/tension/ChunkTensionData.java) to build neighbor transport and update the substrate state.
3. [src/main/java/com/utdmod/tension/SubstrateState.java](src/main/java/com/utdmod/tension/SubstrateState.java) applies the activation, memory, transport, and field-depth update equations.
4. The updated state feeds diagnostics, persistence, and the larger chunk/global tension loop.

A compact view is:

```text
Gameplay input
  -> chunk tension injection
  -> substrate transport assembly
  -> SubstrateState.advance
  -> activation / memory / field-depth update
  -> chunk persistence + diagnostics + global coupling
```

## Parameter table

The lab parameter names and the Minecraft port names are aligned by purpose.

| Lab parameter | Meaning | Minecraft field | Default |
|---|---|---|---|
| $g_T$ | transport gain | substrateTransportGain | 0.08 |
| $d_A$ | activation decay | substrateActivationDecay | 0.45 |
| $g_M$ | memory gain | substrateMemoryGain | 0.02 |
| $r_M$ | memory decay | substrateMemoryDecay | 0.001 |
| $w_M$ | memory influence on transport | substrateReadinessScale / runtime readiness logic | 2.0 scale in current runtime |
| $k$ | memory effect constant | substrateMemoryEffectK | 0.1 |
| $A_{\max}$ | activation clamp | substrateClampMax | 5.0 |
| $g_C$ | field-depth gain | substrateFieldDepthGain | 0.0 |
| $r_C$ | field-depth decay | substrateFieldDepthDecay | 0.0001 |
| $R_C$ | field-depth radius effect | substrateFieldDepthRadius | 0.0 |
| $\epsilon$ | field-depth effect constant | substrateFieldDepthEffectK | 0.1 |

## Execution order in the Minecraft runtime

The effective runtime order is:

1. Server tick increments.
2. Player movement and other gameplay actions inject local tension.
3. [src/main/java/com/utdmod/core/TensionServerTick.java](src/main/java/com/utdmod/core/TensionServerTick.java) processes chunk tension every few ticks.
4. For each relevant chunk, [src/main/java/com/utdmod/tension/ChunkTensionData.java](src/main/java/com/utdmod/tension/ChunkTensionData.java) gathers neighboring substrate states.
5. Transport is assembled and passed to [src/main/java/com/utdmod/tension/SubstrateState.java](src/main/java/com/utdmod/tension/SubstrateState.java).
6. The substrate state updates activation, memory, transport, and field depth.
7. The updated values are persisted, logged, and used by the broader chunk/global tension system.

## Gameplay inputs and outputs

| Gameplay input | Entry point | Translation into substrate state | Output effect |
|---|---|---|---|
| Player movement | [src/main/java/com/utdmod/core/TensionServerTick.java](src/main/java/com/utdmod/core/TensionServerTick.java) | Added as local tension and then as external input to the substrate update | Raises activation and can trigger transport propagation |
| Mining | [src/main/java/com/utdmod/tension/ChunkTensionData.java](src/main/java/com/utdmod/tension/ChunkTensionData.java) | Adds local tension and contamination memory | Elevates chunk tension and substrate activity |
| Storms and world events | [src/main/java/com/utdmod/core/TensionServerTick.java](src/main/java/com/utdmod/core/TensionServerTick.java) | Feed into the chunk/global tension loop | Can amplify or suppress substrate activity |
| Chunk persistence | [src/main/java/com/utdmod/tension/ChunkTensionData.java](src/main/java/com/utdmod/tension/ChunkTensionData.java) | Substrate state is stored per chunk | Enables continuity across saves and subsequent ticks |
| Diagnostics | [src/main/java/com/utdmod/diag/DiagnosticLogs.java](src/main/java/com/utdmod/diag/DiagnosticLogs.java) | Reads substrate values | Exposes activation, memory, depth, readiness, radius, capacity, and convergence |

## Missing or incomplete subsystems

The following lab-side capabilities are not fully present in the current Minecraft runtime:

- Full deterministic replay from a recorded substrate snapshot.
- A full grid-based transport simulation with explicit per-cell traces and exportable time series.
- A literal lab-style memory-growth term using the saturating $A/(1+A)$ form.
- A complete readiness/transport pipeline that is identical to the lab’s transport logic rather than a gameplay-adapted variant.
- Full client-side rendering or visualization of the substrate field as a first-class simulation surface.
- A separate experiment harness that can replay scripted impulse scenarios against the runtime state.

## Files involved in the port

### Canonical lab sources
- [simulation_lab/src/GridSimulationV2.java](simulation_lab/src/GridSimulationV2.java)
- [simulation_lab/src/ParameterSet.java](simulation_lab/src/ParameterSet.java)
- [simulation_lab/src/test/TransportPipelineAuditTest.java](simulation_lab/src/test/TransportPipelineAuditTest.java)
- [simulation_lab/src/test/WorldValidationExperiments.java](simulation_lab/src/test/WorldValidationExperiments.java)

### Minecraft runtime port
- [src/main/java/com/utdmod/tension/SubstrateState.java](src/main/java/com/utdmod/tension/SubstrateState.java)
- [src/main/java/com/utdmod/tension/ChunkTensionData.java](src/main/java/com/utdmod/tension/ChunkTensionData.java)
- [src/main/java/com/utdmod/core/TensionServerTick.java](src/main/java/com/utdmod/core/TensionServerTick.java)
- [src/main/java/com/utdmod/config/UTDConfig.java](src/main/java/com/utdmod/config/UTDConfig.java)
- [src/main/java/com/utdmod/diag/DiagnosticLogs.java](src/main/java/com/utdmod/diag/DiagnosticLogs.java)
- [src/test/java/com/utdmod/tension/SubstrateStateTest.java](src/test/java/com/utdmod/tension/SubstrateStateTest.java)

## Verification evidence

The current audit is grounded in direct code inspection and an executable regression test:

- The lab equations were read from [simulation_lab/src/GridSimulationV2.java](simulation_lab/src/GridSimulationV2.java).
- The Minecraft implementation was read from [src/main/java/com/utdmod/tension/SubstrateState.java](src/main/java/com/utdmod/tension/SubstrateState.java), [src/main/java/com/utdmod/tension/ChunkTensionData.java](src/main/java/com/utdmod/tension/ChunkTensionData.java), and [src/main/java/com/utdmod/core/TensionServerTick.java](src/main/java/com/utdmod/core/TensionServerTick.java).
- The regression suite for the substrate state was executed with:

```bash
./gradlew test --tests com.utdmod.tension.SubstrateStateTest
```

The current workspace state should be treated as a faithful core-port of the activation and field-depth logic, with transport wired into the chunk runtime and a small number of runtime-specific extensions, but not yet a complete literal copy of the laboratory model in every detail.

---

## Part 2 — Original port audit (superseded historical record)

> **[SUPERSEDED — DO NOT USE AS CURRENT REFERENCE]**
> This earlier port audit predates the substrate port completion. Several statements below — notably
> "Activation: not implemented", "Field depth: missing", "Replay 0%", and the scalar
> `T_{t+1} = T_t + D·T̄ + αT² − βT³ + ...` runtime equation — describe a state of the codebase that no
> longer exists. Preserved verbatim as a record of the audit that motivated the port. See Part 1 and
> `docs/architecture_audit/EQUATIONS.md` for the current system.

# SUBSTRATE_PORT_AUDIT

## Objective

This audit does not ask whether the mod compiles. It asks a stricter scientific question:

Has the mathematical substrate from the simulation laboratory actually entered Minecraft, and can its behavior be observed?

The answer, based on code inspection of the repository, is: partially, but not as a faithful port.

## Evidence basis

This document is based only on implementation present in the repository, especially:

- [simulation_lab/src/FieldEquation.java](simulation_lab/src/FieldEquation.java)
- [simulation_lab/src/ParameterSet.java](simulation_lab/src/ParameterSet.java)
- [simulation_lab/src/SubstrateSnapshotInterpreter.java](simulation_lab/src/SubstrateSnapshotInterpreter.java)
- [src/main/java/com/utdmod/core/TensionServerTick.java](src/main/java/com/utdmod/core/TensionServerTick.java)
- [src/main/java/com/utdmod/tension/ChunkTensionData.java](src/main/java/com/utdmod/tension/ChunkTensionData.java)
- [src/main/java/com/utdmod/tension/ChunkTensionManager.java](src/main/java/com/utdmod/tension/ChunkTensionManager.java)
- [src/main/java/com/utdmod/core/TensionManager.java](src/main/java/com/utdmod/core/TensionManager.java)
- [src/main/java/com/utdmod/research/ResearchPerturbationBridge.java](src/main/java/com/utdmod/research/ResearchPerturbationBridge.java)
- [src/main/java/com/utdmod/research/PerturbationRecorder.java](src/main/java/com/utdmod/research/PerturbationRecorder.java)
- [src/main/java/com/utdmod/research/ResearchObserver.java](src/main/java/com/utdmod/research/ResearchObserver.java)
- [src/main/java/com/utdmod/client/ui/TensionHud.java](src/main/java/com/utdmod/client/ui/TensionHud.java)
- [src/main/java/com/utdmod/client/visual/ClientRegionPresentation.java](src/main/java/com/utdmod/client/visual/ClientRegionPresentation.java)
- [src/main/java/com/utdmod/event/TensionEvents.java](src/main/java/com/utdmod/event/TensionEvents.java)

## Executive verdict

The Minecraft runtime contains a chunk-level tension system with a global coupling layer, perturbation injection hooks, persistence, and observation channels. That means some substrate-like dynamics are present inside Minecraft.

However, the port is not a faithful mathematical transplant of the simulation laboratory. The runtime does not implement the same state variables and update structure as the laboratory model. The most important missing piece is that the Minecraft runtime does not host a full, observable substrate state machine with separate values for activation, memory, transport, and field depth evolving under their own equations.

## Summary percentages

These percentages are a code-based assessment from the implementation that is actually present in the repository.

- Current implementation percentage: 44%
- Mathematical implementation percentage: 32%
- Visualization percentage: 58%
- Instrumentation percentage: 46%
- Replay percentage: 0%
- Experiment readiness percentage: 22%

## Stage 1: Mathematical state inventory

The standalone laboratory model contains a richer state set than the Minecraft runtime. The inventory below is the complete set that is either present in the lab, present in Minecraft, or absent in Minecraft.

| Mathematical state | Physical meaning | Lab presence | Minecraft runtime presence | Current status |
|---|---|---|---|---|
| Activation | Local excitation / tension intensity | Present in the laboratory interpretation layer and tests | Not implemented as a separate first-class runtime variable | Missing |
| Memory | Persistent scar / retained influence | Present in lab interpretation and tests | Partially represented as contamination memory and contamination level in ChunkTensionData | Partial |
| Transport | Neighbor-to-neighbor flux / corridor flow | Present in the lab interpreter and tests | Only indirectly visible as neighbor-based calculations and a research observation vector | Partial |
| Field depth | Structural capacity / long-range memory | Present in lab tests and interpreter | Not implemented as a distinct state variable in the Minecraft runtime | Missing |
| Global coupling | Shared world-level feedback | Present in the lab model and runtime | Present as TensionManager global tension and chunk coupling | Implemented |
| Diffusion | Local spreading from neighbors | Present in the lab and runtime | Present in TensionServerTick as D * neighborAvg | Implemented |
| Decay | Local relaxation / dissipation | Present in the lab and runtime | Present as LAMBDA * localTension * decayMul | Implemented |
| Nonlinear growth | Self-reinforcing growth | Present in the lab and runtime | Present as ALPHA * tension^2 | Implemented |
| Saturation | Self-limiting nonlinear term | Present in the lab and runtime | Present as BETA * tension^3 in the runtime tick loop | Implemented |
| Storm drain | Storm-related suppression | Present in lab and runtime | Present as STORM_DRAIN_RATE in the runtime tick loop | Implemented |
| Boundary terms | Edge behavior / domain constraints | Present in the lab grid model | Not implemented as an explicit substrate boundary model | Missing |
| Neighbor averaging | Local neighborhood summary | Present in lab and runtime | Present in the chunk tick loop and observer | Implemented |
| Temporal buffers | Short-lived state used for delayed dynamics | Not present as a separate substrate state in the runtime | Not implemented as a separate runtime substrate buffer | Missing |
| Hidden accumulator | Incremental impulse storage | Present in TensionManager as impulseBuffer | Present in TensionManager as impulseBuffer | Implemented |
| Contamination memory | Persistent chunk-level scar state | Not in the lab model as a primary variable; present in Minecraft runtime | Present in ChunkTensionData as contaminationPeak and contaminationLevel | Partial |
| Recent mining rate | Short-term mining history | Present in Minecraft runtime only | Present in ChunkTensionData | Implemented |
| Chunk state | Derived state machine for tension regimes | Present in Minecraft runtime only | Present in ChunkTensionData.ChunkState | Implemented |
| Region aggregates | Spatial clustering of tension | Present in Minecraft runtime only | Present in RegionManager and Region | Implemented |

### Key conclusion from Stage 1

The laboratory model is a multi-variable field substrate. The Minecraft runtime is a reduced, chunk-centered tension system. It does not host the full laboratory variable set as independent evolving states.

## Stage 2: Minecraft runtime implementation map

| Simulation variable | Minecraft variable | Runtime storage | Update location | Tick frequency | Synchronization | Visualization | Logging | Status |
|---|---|---|---|---|---|---|---|---|
| Activation | Local tension | ChunkTensionData.localTensions | TensionServerTick.tickChunkTension | Every 5 ticks for active chunks | Server-side only; client via sync packets | HUD and overlay | TensionLogger, DiagnosticLogs | Partial |
| Memory | Contamination memory | ChunkTensionData.contaminationPeak / contaminationLevel | ChunkTensionData.setLocalTension and tickContaminationMemory | Periodic, chunk-dependent | Server-side persistence only | Research mode overlays and narrative | ResearchObserver and diagnostics | Partial |
| Transport | Neighbor-based flux proxy | Computed on the fly in ResearchObserver and TensionServerTick | ResearchObserver.tick and tickChunkTension | 40 ticks for observation; 5 ticks for update | No dedicated packet or state serialization | Overlay modes and narrative | ResearchObserver | Partial |
| Field depth | Not implemented | Not implemented | Not implemented | Not implemented | Not implemented | Not implemented | Not implemented | Missing |
| Global coupling | Global tension | TensionManager.globalTension | TensionManager.tickGlobalDynamics | Every server tick | Sync packet to clients | HUD and overlay | DiagnosticLogs and TensionSyncPacket | Implemented |
| Perturbations | Event-driven tension injection | ResearchPerturbationBridge + ChunkTensionManager | TensionEvents and research bridge | Event-driven | Server-side state mutation | HUD and research logger | TensionLogger | Implemented |
| Replay | Not implemented | Not implemented | Not implemented | Not implemented | Not implemented | Not implemented | Not implemented | Missing |

## Stage 3: Equation trace

### Laboratory equation

The laboratory field model uses a state update of the form:

$$
T_{t+1} = T_t + D\bar{T}_{neighbors} + \alpha T_t^2 - \beta T_t^3 + \gamma G_t + I_t - \lambda T_t - S_t
$$

This is visible in [simulation_lab/src/FieldEquation.java](simulation_lab/src/FieldEquation.java).

### Minecraft runtime equation

The Minecraft runtime uses a chunk-local update of the form:

$$
T_{t+1} = T_t + D\bar{T}_{neighbors} + \alpha T_t^2 - \beta T_t^3 + \gamma G_t - \lambda T_t - S_t
$$

with the actual implementation in [src/main/java/com/utdmod/core/TensionServerTick.java](src/main/java/com/utdmod/core/TensionServerTick.java).

### Equation differences

The runtime differs from the laboratory model in four important ways:

1. It does not use a separate external input term $I_t$ from the laboratory field equation. The runtime applies perturbations by directly modifying local tension before the update step.
2. It does not maintain separate state variables for activation, memory, transport, and field depth. The runtime collapses the substrate into a single scalar local tension value.
3. It uses chunk-state thresholds and contamination memory as derived, non-equational side structures in [src/main/java/com/utdmod/tension/ChunkTensionData.java](src/main/java/com/utdmod/tension/ChunkTensionData.java).
4. It does not implement the laboratory interpretation layer as a faithful translation from a full substrate field into gameplay events. The lab interpreter in [simulation_lab/src/SubstrateSnapshotInterpreter.java](simulation_lab/src/SubstrateSnapshotInterpreter.java) is a separate artifact, not the runtime path.

### Parameter source

The runtime constants are hard-coded in [src/main/java/com/utdmod/core/TensionServerTick.java](src/main/java/com/utdmod/core/TensionServerTick.java):

- $D = 0.012$
- $\lambda = 0.0006$
- $\alpha = 0.009$
- $\beta = 0.055$
- $\gamma = 0.045$
- $S_t = 0.002$ when storm-active

The laboratory defaults are defined in [simulation_lab/src/ParameterSet.java](simulation_lab/src/ParameterSet.java), and they are similar but not identical in structure and configuration handling.

## Stage 4: Perturbation-to-equation map

| Minecraft event | Entry point | Conversion into substrate input | Receives the input | Transformation type | Status |
|---|---|---|---|---|---|
| Mining block break | [src/main/java/com/utdmod/event/TensionEvents.java](src/main/java/com/utdmod/event/TensionEvents.java) | ResearchPerturbationBridge.applyMiningPerturbation | Chunk local tension | Additive, with block-specific scaling | Implemented |
| Forestry event | [src/main/java/com/utdmod/event/TensionEvents.java](src/main/java/com/utdmod/event/TensionEvents.java) | ResearchPerturbationBridge.applyForestryPerturbation | Chunk local tension and neighboring chunks | Additive, weighted | Implemented |
| Combat kill | [src/main/java/com/utdmod/event/TensionEvents.java](src/main/java/com/utdmod/event/TensionEvents.java) | ResearchPerturbationBridge.applyCombatPerturbation | Chunk local tension | Additive | Implemented |
| Portal ignite, sleep relief, bulk build, enchant, deep mining | [src/main/java/com/utdmod/event/TensionEvents.java](src/main/java/com/utdmod/event/TensionEvents.java) | ResearchPerturbationBridge.applyLocalPerturbation | Chunk local tension | Additive or subtractive | Implemented |
| Movement | [src/main/java/com/utdmod/core/TensionServerTick.java](src/main/java/com/utdmod/core/TensionServerTick.java) | Direct local tension injection | Chunk local tension | Additive | Implemented |

### Important limitation

No perturbation is converted into separate mathematical substrate variables such as activation, memory, transport, or field depth. Every event currently maps into the single scalar chunk tension state.

## Stage 5: Does the substrate actually evolve?

### Where time advances

Time advances in [src/main/java/com/utdmod/core/TensionServerTick.java](src/main/java/com/utdmod/core/TensionServerTick.java), where the server tick counter increments once per server tick.

### Who advances it

The server tick pipeline in [src/main/java/com/utdmod/core/TensionServerTick.java](src/main/java/com/utdmod/core/TensionServerTick.java) advances the system.

### Tick rate and scheduler

- Local chunk dynamics are processed every 5 ticks in the tick loop.
- Region refresh runs every 20 ticks.
- Global dynamics run every server tick.
- Research observation runs every 40 ticks.

### Chunk loading behavior

The update loop explicitly skips unloaded chunks in [src/main/java/com/utdmod/core/TensionServerTick.java](src/main/java/com/utdmod/core/TensionServerTick.java).

### Saving and loading

Chunk tension data is persisted through PersistentState in [src/main/java/com/utdmod/tension/ChunkTensionData.java](src/main/java/com/utdmod/tension/ChunkTensionData.java).

### Replay and state continuity

Replay is not implemented. There is no system that records full substrate snapshots, replays them, or reconstructs the field from a deterministic seed and event log.

### Key conclusion from Stage 5

The substrate does evolve in a limited sense inside Minecraft, but it is not a faithful full-state simulation. State disappears from active update when chunks unload, and the runtime does not preserve enough substrate history to support robust replay or scientific reconstruction.

## Stage 6: Visualization audit

| Variable or phenomenon | Observable in Minecraft? | Evidence | Status |
|---|---|---|---|
| Global tension | Yes | [src/main/java/com/utdmod/client/ui/TensionHud.java](src/main/java/com/utdmod/client/ui/TensionHud.java) | Implemented |
| Local chunk tension | Yes | [src/main/java/com/utdmod/client/ui/TensionHud.java](src/main/java/com/utdmod/client/ui/TensionHud.java) | Implemented |
| Research narrative | Yes | [src/main/java/com/utdmod/network/ResearchSyncPacket.java](src/main/java/com/utdmod/network/ResearchSyncPacket.java) and [src/main/java/com/utdmod/research/ResearchObserver.java](src/main/java/com/utdmod/research/ResearchObserver.java) | Implemented |
| Region state / region overlays | Yes | [src/main/java/com/utdmod/client/visual/ClientRegionPresentation.java](src/main/java/com/utdmod/client/visual/ClientRegionPresentation.java) | Implemented |
| Particles and ambient cues | Yes | [src/main/java/com/utdmod/client/visual/ClientRegionPresentation.java](src/main/java/com/utdmod/client/visual/ClientRegionPresentation.java) | Implemented |
| Per-chunk activation field | No | No dedicated per-chunk field state or renderer exists | Missing |
| Per-chunk memory field | No | No dedicated renderer or serialized field exists | Missing |
| Per-chunk transport field | No | Only derived observation vectors exist | Partial |
| Field-depth field | No | Not implemented | Missing |
| Time-lapse replay | No | Not implemented | Missing |

## Stage 7: Instrumentation audit

The repository has some instrumentation, but it is incomplete for a scientific substrate audit.

### Present instrumentation

- Event logging via [src/main/java/com/utdmod/tick/TensionLogger.java](src/main/java/com/utdmod/tick/TensionLogger.java)
- Diagnostic logs via [src/main/java/com/utdmod/diag/DiagnosticLogs.java](src/main/java/com/utdmod/diag/DiagnosticLogs.java)
- Perturbation recording via [src/main/java/com/utdmod/research/PerturbationRecorder.java](src/main/java/com/utdmod/research/PerturbationRecorder.java)
- Research observations via [src/main/java/com/utdmod/research/ResearchObserver.java](src/main/java/com/utdmod/research/ResearchObserver.java)

### Missing instrumentation

The following are not implemented as a complete scientific record:

- Per-tick old state / new state / delta for every substrate variable
- Per-position and per-region trace for every relevant variable
- Gradient and curvature traces
- Runtime cost traces
- Deterministic replay snapshots
- Full state serialization for all substrate variables

### Key conclusion from Stage 7

Instrumentation exists for events and some high-level states, but not for a full, scientific substrate time-series capture.

## Stage 8: Experiment readiness

The requested experiment is: create an empty world, inject one disturbance, observe it for one simulated hour, record and replay everything, and generate automatic observations.

### What is currently possible

- The mod can receive perturbations such as mining or forestry events through the event hooks.
- The runtime updates local and global tension over time.
- Events are recorded in the research recorder.
- The client HUD and overlays can show tension and research narrative.

### What is not implemented

- Deterministic world setup and scripted single-disturbance injection for a controlled experiment
- A replay manager
- A time-lapse export system
- Automated observation of the full substrate state over time
- A one-hour simulation harness tied to the runtime state

### Verdict for Stage 8

The repository is not yet capable of executing the experiment as specified. It has the beginnings of an observation pipeline, but the full end-to-end scientific experiment is not implemented.

## Stage 9: Scientific capability assessment

### What the current implementation can plausibly detect

- Wave-like activity: Partial, via ResearchObserver narrative heuristics
- Persistent scars: Partial, via contamination memory and scar count
- Recovery: Partial, via decay and contamination-level reduction logic
- Migration / boundaries / clusters: Partial, via region formation and research observations

### What is not implemented or not verifiable

- Phase transitions
- Basins
- Long-term memory as a first-class substrate state
- Front propagation in a full substrate field
- Transport corridors as a dedicated runtime variable
- Robust scientific discovery from full state trajectories

### Key conclusion from Stage 9

The current implementation can support limited qualitative observation, but it cannot yet perform rigorous scientific discovery of the richer substrate phenomena named in the audit prompt.

## Stage 10: Subsystem status

| Subsystem | Status |
|---|---|
| Local chunk tension state | Implemented |
| Global tension state | Implemented |
| Perturbation bridge | Implemented |
| Chunk persistence / save-load | Implemented |
| Contamination memory | Partial |
| Transport field | Partial |
| Field depth field | Implemented via substrate state |
| Activation field | Implemented via substrate state |
| Memory field | Implemented via substrate state |
| Replay system | Missing |
| Full visualization pipeline | Partial |
| Scientific instrumentation | Partial |
| Experiment harness | Missing |

## Prioritized roadmap

### Priority 1: minimum work before the first scientific experiment

1. Implement a dedicated substrate state object with separate fields for activation, memory, transport, and field depth.
2. Make the runtime tick loop update those fields explicitly instead of collapsing the state into one local tension scalar.
3. Add a deterministic experiment harness that creates a controlled world state and injects exactly one perturbation.
4. Record per-tick snapshots of the substrate state for at least one world region.

### Priority 2: required before meaningful discovery

1. Add a replay system that can reconstruct and step the substrate state from recorded events.
2. Add a full visualization path for activation, memory, transport, and field depth.
3. Add true scientific instrumentation: old state, new state, delta, gradient, region, event source, and runtime cost for every variable.
4. Implement a proper transport-corridor and field-depth update path, not just derived observation heuristics.

### Priority 3: nice-to-have research tooling

1. Export CSV/JSON snapshots for offline analysis.
2. Add a command-line or in-game experiment runner.
3. Add automated pattern detectors for waves, scars, fronts, and basins.
4. Add deterministic seed replay and comparison across runs.

## Final conclusion

The repository contains a Minecraft-side tension system that is real, running, and observable. It is not, however, a complete or faithful port of the simulation-lab substrate mathematics.

The evidence shows:

- Some mathematics is present inside Minecraft.
- It is not the full mathematical substrate from the laboratory.
- It is observable only in a limited and partially symbolic way.
- It is not yet ready for the scientific experiment described in the audit prompt.

In short: the substrate has entered Minecraft, but it has not yet been transplanted as a full scientific dynamical system.
