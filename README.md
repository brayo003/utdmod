# UTD Mod — Unified Tension Dynamics

**Minecraft 1.20.4** • **Fabric** • **Java 17** • **Research Prototype (v1.3)**

A server-authoritative substrate simulation for Minecraft that enables the world to accumulate memory, organize into persistent spatial regions, and evolve in response to player activity.

Unlike conventional sandbox mechanics that respond only to the current game state, UTD introduces a persistent dynamical field distributed across chunks. Every meaningful player action perturbs this field, producing long-lived spatial structure that can influence gameplay through ecology, weather, entities, resources, and presentation.

The project combines a nonlinear substrate simulation, a gameplay interpretation layer, a set of field-driven actuators, and a complete telemetry/replay pipeline for analysing field behaviour inside a live Minecraft world.

The theoretical foundation is described in **Substrate X — Theory of Information Gravity**:

https://github.com/brayo003/Substrate-X-Theory-of-Information-Gravity

<p align="center">
  <img src="docs/world_tension_map.png" alt="UTD world tension map" width="860">
</p>

---

# Motivation

Most sandbox worlds respond only to current player actions. Once an event ends, the world rapidly returns to its previous state.

UTD explores an alternative architecture in which the world itself possesses persistent state. Rather than scripting behaviours directly, gameplay systems observe an evolving substrate that accumulates memory, develops spatial organisation, and continuously influences the simulation.

Minecraft serves as the initial implementation and experimental environment for this architecture.

---

# Substrate Model

Each active chunk stores a coupled, continuously integrated dynamical field.

| Variable | Purpose |
|----------|---------|
| **Activation (A)** | Short-term excitation produced by player activity. |
| **Memory (M)** | Persistent history of sustained activation. |
| **Transport** | Inter-chunk flux moved by the spatial stencil. |
| **Field Depth (D)** | Long-term structural consolidation of disturbance. |
| **Baseline (B)** | Slowly adapting equilibrium state. |
| **Structural Resistance (S)** | Organisation-dependent field consolidation. Grows when both Memory and Depth are elevated, gated by stability and coherence conditions; damaged by large discrete impulses and burst-rate excess; recenters toward a neutral value. Not a calmness variable — an undisturbed chunk holds the neutral value, not an elevated one. |

State is integrated every five server ticks using nonlinear activation dynamics, thresholded memory formation, logistic saturation, depth/saturation ledgers, spatial transport, diffusion/anti-diffusion sharpening, structural-resistance formation, and adaptive baseline evolution. History auxiliaries (memory-qualification timer, stability timer, activation/flow exposure) are persisted with the chunk.

From the field the system derives, on demand:

- Local tension **T(x)**
- Readiness **R**
- Region maturity and state
- Global field statistics
- Storm and corruption metrics

Complete equations and parameter documentation are available in:

- `docs/architecture_audit/EQUATIONS.md`
- `docs/architecture_audit/PARAMETER_CATALOG.md`

The chunk-state thresholds and shared constants are centralised in `com.utdmod.tension.TensionThresholds`.

---

# Architecture

The runtime executes on the server thread through a single server-tick handler.

```text
Player Actions
(mining / movement / combat / ritual)
        │
        ▼
Perturbation Injection
        │
        ▼
Substrate Integration
A, M, D, B, S (5 evolving variables)
+ transport (inter-chunk flux)
        │
        ▼
Interpretation Layer
(substrate semantics + primary intent)
        │
        ▼
Gameplay Actuators
Weather · Ecology · Resources
Entities · Villages · Particles
        │
        ▼
Chunk Classification
        │
        ▼
Region Reconstruction
        │
        ▼
Global Metrics
        │
        ▼
Client Synchronisation
        │
        ▼
Semantic Telemetry / Replay
```

The server is authoritative. Clients never simulate the substrate; they render synchronized state received from the server for HUD, audio, and visual presentation.

**Observational telemetry is orthogonal to the model.** The substrate and actuators emit semantic JSONL records (field snapshots, provenance, actuator evaluations) that record what happened; telemetry is gated so that disabling it performs no additional allocation or writes and cannot change field evolution or actuator decisions.

---

# Implemented Systems

## Simulation

- Persistent five-variable substrate (A, M, D, B, S) plus inter-chunk transport and capacity
- Coupled nonlinear field integration on a fixed 5-tick cadence
- Inter-chunk transport with a bounded spatial stencil
- Region reconstruction and chunk classification
- Full NBT save/load persistence (verified by a persistence audit)

## Gameplay Integration

- Weather coupling (hysteretic rain/thunder transitions)
- Ecology mutations and resource crystallisation
- Spawn / loot / villager modifiers via the interpretation layer
- Presentation layer (client HUD, audio, visual overlays)

## Actuator Layer

- Registry-driven actuation (`FieldActuatorRegistry`) iterating interpreted chunks
- `ResourceRegenerationActuator` — substrate-conditioned ore crystallisation (block-placement-backed)
- Settlement, village, grass-wear, mob-behaviour and weather actuators
- Authoritative mining measurement via server-observed block removals

## Research Infrastructure & Telemetry

- Semantic telemetry pipeline (durable JSONL, per-session provenance, schema versioning)
- Per-evaluation actuator instrumentation (`semantic_actuator_evaluation`)
- Automated experiment operator + experiment harness
- Optional, client-side Baritone integration for automated mining interventions
- Time-series extraction, statistics and plotting toolkit (`analysis/`)

---

# Research Harness (optional Baritone)

The experiment harness can request concrete actions (e.g. mine *N* blocks of a given type) from a **client-side** operator over a correlated server↔client protocol, while the server measures results independently through observed world changes.

Baritone is an **optional** integration:

- It is never a compile-time or bundled dependency; the executor is resolved reflectively.
- The server never loads a client-only Baritone class.
- If Baritone is absent or API-incompatible, the client reports `UNAVAILABLE` and the harness records `NOT_EXECUTED` — UTD still launches and runs normally.

See `BARITONE_INTEGRATION_REPAIR_REPORT.md`.

---

# Experimental Validation

Four controlled Minecraft server experiments were analysed using the integrated telemetry pipeline (42,071 ticks and 67,279 substrate snapshots).

The complete analysis is available in:

`analysis/UTD_TELEMETRY_REPORT.md`

Measured results include:

- **Persistent post-perturbation dynamics.** Small perturbations decay; sufficiently large perturbations drive the substrate into a non-trivial state that sustains itself over 25,786 ticks of zero further input. Whether this constitutes a second stable attractor (bistability) or a very long transient cannot be determined from the current data — memory was still slowly increasing at the end of the relaxation window.
- **Non-return to baseline.** After 25,786 ticks of zero external input following a large perturbation run, activation, memory, and depth remained well above their original values. The system did not return to baseline. Whether this is genuine hysteresis or slow relaxation through a long transient requires a controlled reverse sweep to distinguish.
- **Autonomous organisation.** Transport variability decreased from 0.73 during externally driven activity to 0.045 during relaxation, indicating self-organised internal dynamics.
- **Stable spatial topology.** Four regions persisted throughout the relaxation experiment with no births, merges, splits, or deletions.
- **Temporal scale hierarchy.** Activation evolves over ticks, memory over hundreds of ticks, and depth over thousands of ticks.

Additional, more recent investigations (each with its own report):

| Area | Report |
|------|--------|
| Substrate audit / failure modes | `docs/SUBSTRATE_AUDIT.md` |
| Zero-input baseline + persistence audit | `analysis/PHASE_A1_REPORT.md`, `analysis/PHASE_B1_PERSISTENCE_AUDIT.md` |
| Ore crystallisation validation path | `CRYSTALLIZATION_VALIDATION_PROTOCOL.md`, `CRYSTALLIZATION_VALIDATION_REPAIR.md` |
| Live mining ↔ tension diagnosis | `LATEST_LIVE_MINING_AND_TENSION_DIAGNOSIS.md` |
| Actuator telemetry instrumentation (Stage 5.1) | `STAGE_5_1_ACTUATOR_INSTRUMENTATION_REPORT.md` |
| Baritone intervention integration | `BARITONE_INTEGRATION_DIAGNOSIS.md`, `BARITONE_INTEGRATION_REPAIR_REPORT.md` |

These reports distinguish **directly observed evidence** from **inferred conclusions** and record known limitations explicitly; they are not all equivalent in verification status.

---

# Research Questions

This project investigates whether a persistent nonlinear substrate can:

- produce stable long-term spatial organisation
- retain memory across gameplay sessions
- generate emergent regional behaviour
- support gameplay through continuous dynamics rather than scripted events
- condition actuator behaviour in a way that is not reducible to raw action counts and recency
- remain computationally practical inside a real-time sandbox game

---

# Repository Layout

| Directory | Purpose |
|-----------|---------|
| `src/main/java` | Minecraft implementation (substrate, interpretation, actuators, telemetry, harness) |
| `src/test/java` | JUnit test suite |
| `docs/` | Verified technical documentation (`docs/INDEX.md` lists trust status per file) |
| `analysis/` | Telemetry extraction, statistics, plots and analysis reports |
| `simulation_lab/` | Standalone parameter-characterisation environment (separate from the runtime) |
| `tools/` | Development utilities, build monitors and analysis scripts |
| `.github/agents/` | Agent role definitions for lab/experiment workflows |

Documentation begins with:

`docs/INDEX.md`

---

# Building

```bash
./gradlew build
```

Requires Java 17. The build embeds a provenance manifest (git commit, dirty state and a source
fingerprint) used by the runtime session-provenance check.

The compiled mod is produced in:

`build/libs/`

To start a development server:

```bash
./gradlew runServer
```

Run the test suite:

```bash
./gradlew test
```

---

# Current Status

**v1.3.1-phase9.1 release-closure candidate.** See [`CHANGELOG.md`](CHANGELOG.md) and the
[`docs/release/`](docs/release/README.md) documentation set for installation, configuration,
commands, API, gameplay, limitations and performance measurement. The Phase 9 baseline
(`utdmod-1.3.jar`) and its evidence under
`simulation_lab/reference/phase9_release_hardening/` are preserved unchanged.

The substrate architecture is implemented and operational, with a live telemetry/replay pipeline
and a field-driven actuator layer.

Current development focuses on:

- establishing the causal link from substrate state to actuator behaviour (instrumentation first, then live validation)
- parameter balancing without disturbing the experimental controls
- persistence and provenance integrity
- the optional automated-operator harness
- presentation and visualisation
- optimisation and large-scale evaluation
- external technical review

Known issues and pending validations are tracked in the individual reports above rather than hidden
here; several live (in-game) validations remain outstanding.

---

# Collaboration

The project welcomes contributions from several disciplines.

**Minecraft / Fabric developers**

Gameplay integration, UI, networking, entities, and engine integration.

**Game systems engineers**

Designing gameplay systems that respond to substrate state and balancing field parameters.

**Simulation and dynamical systems researchers**

Reviewing equations, analysing parameter space, and evaluating emergent behaviour.

**Artificial life and complex systems researchers**

Studying potential bistability and hysteresis (not yet confirmed — open questions requiring further experiments), spatial self-organisation, and persistent memory.

**Engine programmers**

Performance optimisation, scalability, and deterministic replay.

Areas where technical review is particularly valuable:

- substrate architecture and the field→actuator causal chain
- dynamical behaviour and parameter identifiability
- gameplay implications of persistent world memory
- relationship between the standalone simulation and the Minecraft implementation

Issues, pull requests, and technical discussion are welcome.
