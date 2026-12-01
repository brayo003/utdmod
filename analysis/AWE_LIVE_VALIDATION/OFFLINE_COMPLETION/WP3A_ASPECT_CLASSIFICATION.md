# WP3-A — Multi-Aspect Identity Classification and Counterfactuals

**Question:** is each aspect channel operative, interpretive-only, unused, or unresolved?
**Method:** trace every consumer, then run equal-total-exposure / different-distribution
counterfactuals through the production `ModalInterpretationEngine`, `MobConditioningEngine` and the
regeneration-bias threshold. No coefficient was changed.

## 1. Classification

| Aspect | Class | Production sources | Consumer(s) | Exact effect |
|---|---|---|---|---|
| `EXTRACTIVE` | **OPERATIVE** | MINING 0.08, DEEP_MINING 0.06, FORESTRY 0.05, BULK_BUILD 0.04 | `ResourceRegenerationActuator` line 553; sync/telemetry | `extractiveIntensity > 0.3` adds `0.1` regeneration bias |
| `COMBATIVE` | **OPERATIVE** | COMBAT 0.10 (villager kill 0.20), PORTAL 0.03 | `MobConditioningEngine` / `MobConditioningService`; sync/telemetry | drives `BAND_MODAL` and modal speed/follow attributes |
| `ARCANE` | **INTERPRETIVE_ONLY** | ENCHANT 0.08, RITUAL 0.08, PORTAL 0.02 | signature/dominant/secondary label surfaces, replay, sync, telemetry | no actuator reads the value |
| `BIOLOGICAL` | **INTERPRETIVE_ONLY** | FORESTRY 0.03, SLEEP 0.02 | same label/replay/telemetry surfaces | no actuator reads the value |
| `THERMAL` | **UNUSED** | none (`AspectContributionTable` always 0) | none | contribution is always zero |
| `HYDROLOGICAL` | **UNUSED** | none (always 0) | none | contribution is always zero |

`UNRESOLVED` is not used: the source is sufficient to place every channel.

Important distinction: **INTERPRETIVE_ONLY is not the same as unused.** ARCANE and BIOLOGICAL
events really accumulate, persist, decay and change the dominant/secondary label and replay
signature. They simply do not feed a gameplay actuator today.

## 2. Equal-total-exposure counterfactuals

Total intensity is held at exactly **0.600** in every row; only the distribution changes. Source
data: `evidence/wp3a_equal_exposure_counterfactuals.csv`.

| Distribution | E | C | T | A | B | H | Dominant | Modal scale | Regen bias |
|---|---:|---:|---:|---:|---:|---:|---|---:|---|
| extractive only | 0.600 | 0 | 0 | 0 | 0 | 0 | EXTRACTIVE | 0.000 | **true** |
| combative only | 0 | 0.600 | 0 | 0 | 0 | 0 | COMBATIVE | **0.333** | false |
| thermal only | 0 | 0 | 0.600 | 0 | 0 | 0 | THERMAL | 0.000 | false |
| arcane only | 0 | 0 | 0 | 0.600 | 0 | 0 | ARCANE | 0.000 | false |
| biological only | 0 | 0 | 0 | 0 | 0.600 | 0 | BIOLOGICAL | 0.000 | false |
| hydrological only | 0 | 0 | 0 | 0 | 0 | 0.600 | HYDROLOGICAL | 0.000 | false |
| extractive/combative split | 0.300 | 0.300 | 0 | 0 | 0 | 0 | EXTRACTIVE | 0.000 | false |
| all six equal | 0.100 | 0.100 | 0.100 | 0.100 | 0.100 | 0.100 | EXTRACTIVE | 0.000 | false |

### What the counterfactuals prove

1. **Distribution matters at constant total.** `extractive_only` activates the regeneration bias;
   `combative_only` activates the mob modal scale; the equal split does **neither** (0.300 is not
   `> 0.3`, 0.300 is below the 0.40 modal floor). Same total energy, different gameplay outcome.
2. **THERMAL and HYDROLOGICAL are inert at every total.** Their dominance is only a label; no
   consumer changes.
3. **ARCANE and BIOLOGICAL are label-only.** They can become dominant but move no actuator.
4. **Tie-breaking is deterministic.** With all six equal, EXTRACTIVE wins by enum order; this is a
   presentation rule, not a physical claim.

## 3. Per-channel single-aspect result

Source: `evidence/wp3a_aspect_classification.csv`. Setting only one channel to 0.6 gives:

- EXTRACTIVE → regen bias `true`, modal scale `0.000`
- COMBATIVE → regen bias `false`, modal scale `0.333`
- THERMAL / ARCANE / BIOLOGICAL / HYDROLOGICAL → both `false`/`0.000`

This is the minimal proof that the two `OPERATIVE` channels are independently addressable and the
other four are not wired to an actuator.

## 4. Consumer trace (exact locations)

- `src/main/java/com/utdmod/field/ResourceRegenerationActuator.java:553` — EXTRACTIVE threshold.
- `src/main/java/com/utdmod/mob/MobConditioningEngine.java:261` — `modalScale(combative)`.
- `src/main/java/com/utdmod/mob/MobConditioningEngine.java:192` — `BAND_MODAL` engagement.
- `src/main/java/com/utdmod/experiment/ExperimentLogger.java:520-529` — both legacy fields, dominant
  and full signature.
- `src/main/java/com/utdmod/network/TensionSyncPacket.java:37-92` — client-visible E/C + dominant.
- `src/main/java/com/utdmod/api/DefaultUTDStateProvider.java:117-122` — modal snapshot.
- No consumer exists for THERMAL or HYDROLOGICAL; no actuator consumes ARCANE or BIOLOGICAL.

## 5. Conclusion

`EXTRACTIVE` and `COMBATIVE` are **OPERATIVE**. `ARCANE` and `BIOLOGICAL` are
**INTERPRETIVE_ONLY**. `THERMAL` and `HYDROLOGICAL` are **UNUSED**. Nothing is `UNRESOLVED`.
No code or coefficient was changed; the classifications are descriptive.
