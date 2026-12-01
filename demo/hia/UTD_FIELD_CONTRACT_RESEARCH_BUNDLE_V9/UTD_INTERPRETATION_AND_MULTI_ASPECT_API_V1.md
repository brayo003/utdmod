# UTD Interpretation and Multi-Aspect API Design — v1

**Status:** Proposed contract and schematic. This document defines what should be implemented; it does not claim that the current mod already exposes this complete third-party API.

## 1. Three different concepts

### Field state
The substrate's evolving physical/gameplay state: `A`, `M`, `D`, `S`, local/regional `B`, plus aspect-specific state and exposure. These values answer: **what is happening to this region, and what history has it accumulated?**

### Aspects
Aspects classify **what kind of activity/history** contributed to the field. Example channels:
- `industrial` — mining, extraction, machinery and quarry activity;
- `thermal` — heat/fire/thermal machines;
- `arcane` — spells and rituals with magical signatures;
- `entropic` — decay, necromancy or destabilizing processes;
- `biological` — farming, biomass and ecological activity;
- `hydrological` — water/ice/flow-related activity.

This taxonomy is illustrative. Each channel needs an owner, version, unit/scale, decay, transport, event mapping and documentation. Aspect values are not gameplay outcomes. “Arcane is dominant” says what kind of signature is present; it does not itself say that mobs should become hostile.

### Semantic interpretation
Semantic quantities describe **what the field means for a gameplay system**. Examples:
- `ecological_stress`: pressure on the local ecosystem;
- `environmental_stability`: how stable/recoverable conditions are;
- `migration_pressure`: propensity for organisms or mobs to leave/enter;
- `conflict_tendency`: a derived propensity for conflict-like behaviours;
- `recovery_state`: capacity or trend toward recovery;
- `prosperity_potential`: suitability for sustainable resource or settlement activity;
- `settlement_tendency`: suitability/pressure for settlement growth.

Semantics are derived from field state, spatial context and aspects. They are not synonyms for aspects. The same industrial aspect could yield high ecological stress in one region and high prosperity potential in another, depending on D, S, B, local ecology and neighboring conditions.

## 2. Recommended interpretation flow

`Event adapters -> field integrator -> persisted state -> interpretation snapshot -> actuator decisions -> bounded gameplay effect -> telemetry`

The interpretation engine should consume an immutable snapshot for a world/chunk/time slice. Actuators should not independently reimplement the field equations.

## 3. API data contract (schematic Java)

```java
public enum SubstrateAspect {
    INDUSTRIAL, THERMAL, ARCANE, ENTROPIC, BIOLOGICAL, HYDROLOGICAL
}

public record AspectSignal(
    SubstrateAspect aspect,
    double intensity,          // normalized [0, 1]
    double exposure,           // normalized filtered history [0, 1]
    double confidence          // mapping/source confidence [0, 1]
) {}

public record SubstrateSnapshot(
    int schemaVersion,
    ResourceKey<Level> dimension,
    ChunkPos chunk,
    long gameTime,
    double activationRaw,
    double memoryRaw,
    double depthRaw,
    double resistanceRaw,
    double baselineLocalRaw,
    double baselineRegional,   // normalized [0, 1]
    Map<SubstrateAspect, AspectSignal> aspects
) {}

public record SubstrateSemantics(
    int schemaVersion,
    double activation,             // normalized semantic [0, 1]
    double memory,                 // normalized semantic [0, 1]
    double deepHistory,             // normalized semantic [0, 1]
    double resistance,              // normalized [0, 1], 0.5 = neutral
    double regionalPressure,        // normalized [0, 1]
    double ecologicalStress,        // [0, 1]
    double environmentalStability,  // [0, 1]
    double migrationPressure,       // [0, 1]
    double conflictTendency,        // [0, 1]
    double recoveryState,           // [0, 1]
    double prosperityPotential,     // [0, 1]
    double settlementTendency,      // [0, 1]
    Map<SubstrateAspect, Double> aspectSignature
) {}
```

These records are a design sketch, not compile-ready code. Exact Minecraft types/imports and lifecycle rules must be aligned to the actual project version.

## 4. Event adapter contract

A third-party mod should submit a typed event, not directly mutate A/M/D/S/B.

```java
public record SubstrateEvent(
    ResourceLocation sourceId,
    int mappingVersion,
    ResourceLocation eventType,
    ResourceKey<Level> dimension,
    ChunkPos chunk,
    long gameTime,
    Map<SubstrateAspect, Double> aspectInputs,
    double disturbanceMagnitude,
    double burstMagnitude
) {}
```

Contract requirements:
- `sourceId` identifies the integration, not an arbitrary display name.
- `mappingVersion` makes balancing changes auditable.
- input magnitudes are finite, non-negative and bounded at the API boundary;
- the core validates and normalizes input;
- source-to-aspect mapping is explicit and versioned;
- duplicate/replayed events have a documented policy;
- an adapter cannot directly set field state or bypass resistance;
- event calls are safe on the documented server thread and cannot force expensive chunk loads;
- provenance is bounded and persisted only if the production storage budget allows it.

A real API should also provide capability/version discovery, config hooks, lifecycle callbacks, and clear behavior when a provider mod is absent.

## 5. Aspect-aware interpretation

Do not expose only `sum(aspects)`. Preserve the vector, dominant aspect, significant secondary aspects and confidence.

A recommended interpretation sequence:
1. Normalize each raw state using versioned reference values.
2. Calculate spatial context: local gradients, neighborhood coherence, transport exposure and regional persistence.
3. Calculate aspect signature and filtered aspect exposures.
4. Derive semantic values using documented formulas or named policy functions.
5. Return immutable `SubstrateSemantics`.
6. Let each actuator subscribe to the semantics/aspects it actually needs.

Example policy, illustrative only:
- ecological stress rises with normalized disturbance history, low resistance, entropic/thermal exposure and local disorder;
- environmental stability rises with resistance above neutral, coherent neighborhood organization and recovery trend, and falls with sustained disturbance;
- prosperity potential may rise with moderate industrial history and recovery, but fall under excessive disturbance and ecological stress;
- migration pressure depends on stress gradients and the difference between local and neighboring stability, not simply absolute A;
- arcane-dominant signatures can inform a magic consumer without automatically causing conflict or hostility.

These should be tuned and tested as gameplay policies, not presented as universal laws.

## 6. Actuator contract

An actuator consumes semantics, declares its required inputs and returns a bounded intent/effect request. It should not alter substrate state directly.

```java
public interface SubstrateActuator {
    ResourceLocation id();
    Set<String> requiredSemantics();
    ActuatorResult evaluate(SubstrateSnapshot snapshot,
                            SubstrateSemantics semantics,
                            ActuatorContext context);
}
```

`ActuatorResult` is schematic and should include:
- proposed effect and target;
- normalized strength;
- cooldown/retry recommendation;
- reason/diagnostic tags;
- explicit cap/configuration key;
- whether the effect was eligible, applied, suppressed or failed.

The actuator registry remains responsible for dispatch, priority, cooldown enforcement, duplicate suppression and diagnostics.

### Required safeguards
- all strengths are clamped to documented ranges;
- cooldowns and per-region budgets prevent repeated triggers;
- effects must not force-load chunks;
- the actuator checks target validity immediately before application;
- failed actions are recorded distinctly from successful actions;
- config disables or caps effects without changing field equations;
- absence of a consumer does not change the field's evolution.

## 7. Backward compatibility with existing actuators

The existing archive includes formulas that read raw D directly. Example resource regeneration potential:

`P_mine = 0.35 * D + 0.40 * M + 0.25 * A`.

With raw `D=3`, the Depth term alone contributes `1.05`; if D were silently changed to `[0,1]`, its maximum contribution would be `0.35`. That is a breaking semantic change.

Migration strategy:
1. Keep `depthRaw` and existing actuator semantics during an explicit compatibility version.
2. Introduce `deepHistory` as a normalized interpretation value.
3. Migrate one actuator at a time to the new semantic contract, with tests demonstrating equivalent or intentionally changed outcomes.
4. Deprecate raw D consumption only after consumers have migrated.
5. Do not assume a normalized `[0,1]` signal is numerically interchangeable with historical raw D.

## 8. Interpretation semantics versus aspect signatures

| Output | Answers | Example |
|---|---|---|
| `industrial` aspect | What kind of activity left a signature? | Mining and machinery are dominant |
| `arcane` aspect | What kind of activity left a signature? | Ritual/magic activity is dominant |
| `ecologicalStress` | What does the current field mean for ecological pressure? | A stressed, poorly recovering region |
| `environmentalStability` | How stable/recoverable are conditions? | A coherent region with high resistance |
| `migrationPressure` | Is there pressure to move relative to surrounding regions? | A disturbed patch next to calmer chunks |
| `prosperityPotential` | Is the region suitable for sustainable growth? | Moderate productive history plus recovery |
| `settlementTendency` | How favorable is the region for settlement? | Persistent stability and resource prospects |

An aspect is a causal/history classification. A semantic is a derived interpretation of state and context. An actuator is an effect executor. Keep all three separate.

## 9. API tests required

- aspect vector survives save/reload and preserves independent channels;
- equal total intensity with different vectors produces different signatures;
- unknown aspects/events are rejected or safely namespaced;
- old provider missing: no crash and no unwanted field mutation;
- malformed, negative, NaN and infinite inputs are rejected;
- schema/mapping version is surfaced in diagnostics;
- API queries do not force-load chunks;
- actuator outputs obey bounds/cooldowns and report failures;
- raw-D compatibility tests cover existing thresholds;
- one external demo integration can be implemented without core edits;
- server-side determinism and multiplayer behavior are tested.
