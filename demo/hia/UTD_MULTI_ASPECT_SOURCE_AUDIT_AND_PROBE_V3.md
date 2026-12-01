# UTD Multi-Aspect Substrate: Source Audit and Spatial Probe v3

**Status:** research/design probe; not production implementation or balance validation  
**Inputs inspected:** `utdmod.zip`, `UTD_Multi_Aspect_Substrate_Extension.md`, and the v3 standalone probe  
**Purpose:** distinguish what is already present from what the proposed extension requires, then test a spatial multi-aspect design without changing production Java.

## 1. Direct answer: is a multi-aspect vector already in `utdmod.zip`?

**A small, real precursor exists. The full multi-aspect extension described by the Markdown does not.**

The uploaded archive contains these concrete elements:

- `utdmod/tension/AspectType.java`: only two aspects, `EXTRACTIVE` and `COMBATIVE`; `COUNT = 2`.
- `utdmod/tension/ModalState.java`: fixed arrays for per-aspect `intensity[]` and `inputAccum[]`, with values bounded to `[0,1]` for intensity and NBT serialization.
- `utdmod/research/AspectContributionTable.java`: maps existing perturbation types to the two aspect slots. Mining, deep mining and forestry feed `EXTRACTIVE`; combat and portal feed `COMBATIVE`; several other types contribute zero.
- `utdmod/tension/ChunkTensionData.java`: stores modal state per chunk and persists it.
- `utdmod/interpretation/InterpretationService.java` and `ModalInterpretationEngine.java`: when modal support is enabled, the interpretation path reads the modal state. The current engine compares only extractive versus combative and derives a dominant aspect/dominance magnitude.

So it would be incorrect to say there is *no* modal vector. There is a two-channel modal subsystem with persistence and a narrow interpretation path.

It would also be incorrect to say the supplied archive already implements the proposed architecture. The existing subsystem is a limited two-axis signature, not a general, extensible semantic vector with provenance-aware adapters and hybrid interpretation.

### Gap between archive and design document

| Capability | `utdmod.zip` evidence | Proposed extension requirement |
|---|---|---|
| General substrate | Existing shared field state | Preserve it; do not replace it casually |
| Modal vector | Two fixed enum slots | Configurable/registered, stable-ID channels; multiple meaningful aspects |
| Event mapping | Static table for existing perturbation types | Adapter-facing source/event mappings; events may contribute to multiple channels |
| Modal dynamics | Separate modal integration pass | Defined per-channel decay/propagation and tested coupling; integration contract must be explicit |
| Hybrid state | Current interpretation chooses dominant aspect from two values | Keep the full vector and allow selected multi-channel interpretations |
| Provenance | Perturbation records and research/experiment logging exist | Bounded, queryable source/event summaries tied to regional state; not an unbounded log |
| Actuators | Existing general intents/actuators are present, but this is not proof of multi-aspect effects | Explicit consumers that use modal semantics, with tests |
| Seven-mod compatibility | Not established by the two-slot enum/table | Stable IDs, optional adapters, unknown-source fallback, versioning and compatibility tests |

The attached Markdown is therefore best treated as an **architecture/specification document for extending the existing foundation**, exactly as you clarified—not as the current runtime implementation.

## 2. What should be retained from the existing design

Retain the following as useful foundations:

1. The shared general substrate; the modal system should complement rather than replace it.
2. Per-chunk modal state and persistence.
3. Event-type contribution mapping as a starting point.
4. The interpretation pipeline as a place to derive semantic results.
5. Existing perturbation and experiment records for diagnostics and research.
6. The idea that an event can have a general effect and a separate modal signature.

Do not retain the following as hard architectural limits:

- `AspectType.COUNT = 2` as a permanent closed universe.
- A fixed two-element return array as the long-term integration API.
- Dominant-only interpretation as the only consumer view.
- Treating event type as sufficient when source identity and source-specific mapping matter.
- Treating a modal signature as a substitute for the general A/M/D/S/B field.
- Treating a provenance log as the modal field itself.

## 3. Recommended model separation

The candidate now distinguishes four related but non-interchangeable things:

1. **General substrate:** `A`, `M`, `D`, `S`, and regional `B`.
2. **Modal state:** a bounded vector such as industrial, thermal, arcane, entropic, biological, and hydrological.
3. **Provenance summary:** a bounded summary of which source IDs contributed and when, separate from the evolving numeric field.
4. **Interpretation/actuation:** dominant aspect, significant secondary aspects, selected hybrid conditions, and the effects consumers choose to implement.

The six channels in v3 are a prototype vocabulary, not a claim that these are the final correct channels. The actual channel set should be chosen based on concrete supported integrations. The seven source adapters in the probe are illustrative source IDs, not integrations with seven real Minecraft mods.

## 4. Depth remains a whole-field ledger

Depth in v3 has four explicit contributions:

\[
\dot D \sim
k_A E_A + k_M M + k_F E_F + k_U E_U
-\frac{D}{\tau_D}
\]

where:

- \(E_A\) is filtered activation history;
- \(M\) is the sustained-activity Memory state;
- \(E_F\) is filtered absolute transport throughput;
- \(E_U\) is filtered modal activity across channels.

The actual discrete update includes saturation and resistance attenuation. The expression above summarizes the sources; it is not a production equation.

This means:
- a single event leaves negligible Depth;
- repeated sub-threshold activity can accumulate Depth without forming Memory;
- a center chunk can acquire Depth from flow through connected corridor edges without local events;
- modal history can also contribute without being identical to Memory.

The flow exposure uses absolute edge throughput, not just net flow. Thus two opposing flows do not cancel into zero historical exposure. The pairwise transport update itself remains equal-and-opposite in this graph probe.

## 5. v3 test results

The standalone probe ran to completion and its declared acceptance checks passed.

| Scenario | Center peak Memory | Center final Depth | Center modal signature at end |
|---|---:|---:|---|
| One mining event, 1 hour total | 0 | 0.00001244 | Industrial ≈ 0.000021 |
| Small mining, isolated, 3 hours | 0 | 0.011766 | Industrial ≈ 0.313 |
| Small mining, connected, 3 hours | 0 | 0.033426 | Industrial ≈ 0.105 |
| Activity enters at both corridor ends; no center events | 0 | 0.029733 | Industrial ≈ 0.251 |
| Mixed industrial + fire-spell source events, 3 hours | 0 | 0.067866 | Industrial ≈ 0.251, Arcane ≈ 0.211 |
| High-rate industrial site, then quiet, 1 hour total | peak ≈ 0.356 | 0.012684 | Industrial ≈ 0.128 |

These values are outputs of the current probe parameters, not balanced gameplay targets.

### What the results establish

- **Single-event isolation:** one event does not create a large Depth scar under these parameters.
- **Sub-threshold history:** repeated low-intensity mining leaves Depth even though Memory remains zero.
- **Spatial contribution:** connected transport changes the Depth trajectory. The connected local-activity center ends at about 2.84 times the isolated center's Depth in this setup.
- **Corridor-only effect:** the center develops Depth from transport without local center events.
- **Mixed signatures:** a region can preserve both industrial and arcane influence, and the interpretation layer can classify `industrial_arcane` rather than collapsing the vector to one dominant label.
- **Separate time constants:** general Memory can decay while modal history and Depth remain.

### Equal aggregate test

The probe also checks two explicitly initialized vectors:

- Region A: industrial `0.40`, thermal `0.25`, other channels `0.00`.
- Region B: arcane `0.50`, entropic `0.15`, other channels `0.00`.

Both have a simple illustrative sum of `0.65`, but their vectors and classifications differ. This is a representation test, not yet a full dynamic experiment in which both regions are evolved under identical subsequent inputs.

## 6. Limits that remain real

The probe is useful, but it is not yet strong enough to justify production balance or an implementation patch.

1. **Parameters are provisional.** The event magnitudes and decay constants are hypotheses selected to exercise behaviors.
2. **The graph is tiny.** Three nodes do not establish behavior on 5×5 grids, irregular networks, chunk borders, or large server worlds.
3. **Modal transport is a candidate rule.** Its coefficients and stability need parameter sweeps and larger-grid tests.
4. **Provenance is only a bounded in-memory summary in this probe.** It is not yet serialized, expired by age, or integrated with the archive's existing recorder.
5. **The equal-aggregate test is static.** The next test should initialize two dynamic regions with equal aggregate intensity, apply identical later inputs, and compare their modal evolution and interpretation.
6. **No Minecraft runtime has been exercised.** No Fabric event hook, real mod adapter, save/reload cycle, client synchronization, or actuator is validated by this script.
7. **Gameplay effects are not implemented.** The probe tests state and classification, not crops, mobs, machines, weather, spells, or quests.
8. **The general field is simplified.** Its behavior here must not be treated as parity with the Java `FieldDerivative` implementation.

## 7. What the multi-aspect extension should mean for seven mods

Seven mods should not require seven new bespoke core fields or seven copies of the substrate.

Instead, each participating mod supplies an adapter that maps stable source/event IDs to a vector of contributions. For example, a machinery event might contribute to industrial and thermal channels; a fire spell might contribute to thermal and arcane; a necromantic ritual might contribute to arcane and entropic.

The core should receive data in a stable schema and remain unaware of the optional mod's internal classes. The adapter should not mutate internal arrays directly. Unknown source IDs should be handled safely, and duplicate delivery must be prevented where the source integration can guarantee event identity.

The core must retain the **whole modal vector**. A dominant label is a convenience for presentation, not a replacement for secondary influences. Only selected, justified cross-channel combinations should become hybrid rules; do not author a unique effect for every possible combination.

## 8. Next test gate

Before production integration, extend the probe in this order:

1. **Dynamic equal-aggregate test:** same aggregate, different modal histories, same later input, compare trajectories and interpretation.
2. **Parameter sweeps:** vary event rates, channel decay, diffusion, Depth source coefficients, and graph connectivity; record saturation and bounds.
3. **Grid tests:** 1×1, 1×N, 3×3, 5×5 and a multi-corridor graph; verify pairwise transport conservation and nonnegative bounded state.
4. **Provenance tests:** multiple source IDs per chunk, unknown sources, source cap overflow, retention expiry, duplicate-event handling, and save/reload.
5. **Adapter contract tests:** map seven synthetic mod sources into stable event envelopes without core dependencies on those mods.
6. **Actuator contract tests:** at least two consumers use distinct modal interpretations and remain server-authoritative.
7. **Java parity plan:** only after the candidate behavior is specified and stable, map each candidate state/update to the production classes and write tests against the Java implementation.

### Gate decision

**Proceed with the candidate research model; do not yet port it directly into production.** The archive has enough of a modal foundation that this is an extension, not a restart. The next valuable milestone is a dynamic equal-aggregate test plus parameter and spatial sweeps, while keeping the source-audit gap list explicit.
