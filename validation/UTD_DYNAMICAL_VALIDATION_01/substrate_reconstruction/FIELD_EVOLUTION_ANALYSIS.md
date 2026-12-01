# Field Evolution Analysis — UTD_DYNAMICAL_VALIDATION_01

**Session:** 2026-11-12T18-22-32 | **Source:** Original full telemetry + production source code

---

## 1. State Variables

[SOURCE-VERIFIED]

| Variable | File | Definition | Telemetry field |
|----------|------|------------|-----------------|
| Activation (A) | SubstrateState.java | Short-term excitation from perturbations | `activation` |
| Memory (M) | SubstrateState.java | Persistent history of sustained activation | `memory` |
| Field Depth (D) | SubstrateState.java | Long-term structural consolidation | `field_depth` |
| Baseline (B) | SubstrateState.java | Slowly adapting equilibrium | `baseline` |
| Structural Resistance (S) | SubstrateState.java | Organisation-dependent consolidation | `structural_resistance` |
| Transport (T) | SubstrateState.java | Inter-chunk flux (stored value) | Not in snapshots; in actuator evals |
| Aspect intensity/exposure | ModalState.java | 6-channel qualitative activity vector | `aspect_intensities`, `aspect_exposures` |
| Local tension T(x) | SubstrateObservationModel.java:18 | Derived: weighted saturating mean of A, M, D | Not in snapshots; reconstructable |
| Global tension | TensionManager.java:82 | Derived: mean of T(x) over loaded chunks | Not in telemetry; reconstructable |

### Integration cadence

[SOURCE-VERIFIED] Every 5 server ticks (TensionServerTick.java:118). Substrate Euler step runs via `FieldDerivative.computeUnified()` in `ChunkTensionData.integrateAllSubstrateStates()`. Modal integration runs immediately after substrate, on the same 5-tick cadence.

### Decay rates (from reconciliation)

| Variable | Decay constant (per step) | Half-life |
|----------|--------------------------|-----------|
| Activation | Fast (not fitted — decays before rest starts) | < 100 ticks |
| Memory | 0.000639 | 1,085 steps = 5,424 ticks = **271 seconds** |
| Field depth | 0.000120 | 5,769 steps = 28,844 ticks = **1,442 seconds** |

## 2. Window A: Phase 3 Hotspot (T11696–T16863)

[DIRECTLY OBSERVED from field_evolution_phase3.jsonl]

### Chunk (3,23) — mining center

| Tick | Activation | Memory | Depth | Transport* | Industrial aspect |
|------|-----------|--------|-------|------------|------------------|
| 11700 | 0.0046 | 0.0000 | 0.0025 | 0 | 0.074 |
| 13000 | 0.0138 | 0.0121 | 0.0117 | 0 | 0.966 |
| 14000 | 0.0206 | 0.0303 | 0.0074 | 0 | 0.967 |
| 15000 | 0.0084 | 0.0460 | 0.0040 | 0 | 0.937 |
| 16000 | 0.0086 | 0.0499 | 0.0024 | 0 | 0.928 |
| 16540 | **0.2721** | — | — | — | — |
| 17000 | 0.0051 | 0.0585 | 0.0032 | 0 | 0.929 |

*Transport is not in snapshots; values shown from actuator evaluations.

**Peak activation 0.272052 at T16540** — this is a spike from a mining burst, not sustained. The typical activation during sustained mining was 0.008–0.021.

### Spatial propagation to neighbors

[DIRECTLY OBSERVED] Neighbor chunks (3,24), (2,23), (3,22), (4,23) had snapshots during Phase 3. Their activation remained low (< 0.005) — the perturbation did not propagate spatially through snapshots. Transport propagated to neighbors (confirmed in actuator evaluations) but the magnitude was insufficient to produce observable activation increases in neighboring chunks.

### Region 1 formation

Region 1 formed at T12000 with 1 chunk, grew to 3 chunks at T13000 via BFS flood-fill. The growth occurred because T(x) exceeded 0.02 in (3,23), (2,23), and (3,24) simultaneously — not because transport spread activation to them.

## 3. Window B: Phase 4 Distributed (T22417–T28504)

[DIRECTLY OBSERVED from field_evolution_phase4.jsonl]

Six mining hotspots in distinct chunks:

| Chunk | Blocks mined | Peak A | Peak M | Peak D |
|-------|-------------|--------|--------|--------|
| (9,25) | 66 | 0.1149 | 0.0838 | — |
| (13,28) | 74 | 0.0887 | 0.0278 | — |
| (21,27) | 70 | 0.1112 | 0.0576 | — |

Region 2 formed at (9,25) at T24000 but disappeared by T27000 — the player had moved to (13,28) and (9,25)'s tension dropped below 0.02. The spatially separate hotspots did NOT merge into a single region — they were separated by chunks with T(x) < 0.02, so BFS flood-fill treated them as disconnected.

**The distributed perturbation did NOT produce a single large region.** Each hotspot independently produced local activation, but the spatial separation prevented region coalescence.

## 4. Window C: Phase 5 Rest (T32735–T52356)

[DIRECTLY OBSERVED from field_evolution_rest.jsonl + rest_chunk_21_27_snapshots.jsonl]

### Memory decay (chunk 21,27)

Fitted from 3,925 snapshots: k = 0.000639/step, half-life = 271 seconds, R² = 0.997.

The decay rate decreases over time (early: k=0.000768, late: k=0.000564), indicating a heavier-than-exponential tail. A single exponential is a good approximation but slightly overestimates decay at long times.

### Field depth decay (chunk 21,27)

Fitted: k = 0.000120/step, half-life = 1,442 seconds, R² = 0.955.

### Spatial heterogeneity

Neighboring chunks (20,27), (22,27), (21,26), (21,28) had lower activation/memory throughout rest — the perturbation was concentrated in (21,27) and did not spread uniformly. The field relaxes heterogeneously, with the perturbed chunk retaining higher values than its neighbors.

### Loaded-chunk membership changes

The number of loaded chunks changed during rest: 35 at T32000, 43 at T33000 (player moved), 43 through T52000. This affects the global tension denominator but does not affect per-chunk decay rates.

## 5. Window D: Phase 6 Movement (T52356–T59533)

[DIRECTLY OBSERVED from field_evolution_phase6.jsonl + phase6_grass_wear_evaluations.jsonl]

### Chunk (30,12) — primary movement chunk

| Tick | Activation | Memory | Depth | Transport (actuator) | CS |
|------|-----------|--------|-------|---------------------|----|
| 52620 | 0.009993 | ~0 | ~0 | 0 | 3.29×10⁻⁷ |
| 55000 | ~0.005 | ~0 | ~0 | 0 | ~1×10⁻⁷ |

### Transport asymmetry analysis

At peak CS (T52620):

| Chunk | Transport | Activation | CS contribution |
|-------|-----------|------------|----------------|
| (30,12) center | 0 | 0.009993 | — |
| (31,12) neighbor | 5.77×10⁻⁷ | 0.003832 | contributes to CS |
| (32,12) neighbor | 6.28×10⁻⁸ | 0.002492 | contributes to CS |
| (30,11) neighbor | 7.38×10⁻⁷ | 0.001043 | contributes to CS |

CS = (5.77e-7 + 6.28e-8 + 7.38e-7 + 0) / 4 = 3.29×10⁻⁷

The center chunk has T=0 because its net flux is outward (activation drives transport outward, `max(0, net) = 0`). Neighbors receive flux and accumulate T_stored > 0. But the transport values are very small because:
1. Activation is low (0.010, vs 0.272 during mining)
2. The transport gain is 0.08
3. The capacity sink (`1 - A/(1+A)`) further reduces incoming transport for the center

### Why eligibility failed

The causal chain:
1. Movement impulse = 0.0015/tick (walk), but with 23 pauses (including 70-second gap)
2. Peak activation = 0.010 — below the ~0.028 equilibrium needed for sustained walking
3. Low activation → low pairwise flux → low transport in neighbors
4. Low transport asymmetry → CS = 3.29×10⁻⁷ < threshold 1×10⁻⁶
5. CS < threshold → ELIGIBILITY_DENIED

**Root cause: insufficient sustained activation due to intermittent movement.**

## 6. Conservation and Balance

[SOURCE-VERIFIED]

Transport is **not conservative.** The `SubstrateTransport.computeIncoming()` method applies:
- A capacity sink: `net *= (1 - A/(1+A))` — this removes flux proportional to activation
- Depth scaling: `net *= (1 + depthTransportGain × depthModulation)` — this adds flux

The pairwise flux is symmetric (conservative over a closed graph), but the local modifiers break conservation by design. The Javadoc (SubstrateTransport.java:24) explicitly states: "Pairwise edge flux alone is conservative; the A-sink and depth scaling below are explicit local modifiers and will break graph-sum conservation — by design."

Clamping: `v2ClampMax = 4.0` limits activation, preventing runaway growth. Memory and depth have their own decay terms. The system has sources (perturbations) and sinks (decay, capacity, clamping) — it is a dissipative system, not a conservative one.
