# WP3-C — Actual Purpose and Responsibility per Aspect

**Rule:** document only what the source does. No gameplay role is invented for a channel that has
no consumer.

## 1. Shared machinery

All six aspects share one per-chunk `ModalState`:

- arrays `intensity[]`, `inputAccum[]`, `exposure[]` of length `AspectType.COUNT = 6`;
- `addInput(aspect, contribution)` accumulates non-negative bounded input;
- `integrateStep(ModalParams)` applies `dI = σ(x)(1−I) − λ·I` then a first-order exposure filter
  (`tau = 25 s`);
- NBT version 2 persists every channel and exposure; version 1 (E/C only) migrates cleanly;
- `meanExposure()` feeds the field Depth ledger as `aspectExposure`;
- the full vector is exposed through `ModalSnapshot`/`TensionSyncPacket`/telemetry/replay.

Thus every channel has the **same storage, integration, decay and persistence responsibility**.
They differ only in *sources* and *downstream consumers*.

The contribution table (`AspectContributionTable`) is the single authoritative mapping:

| Perturbation | EXTRACTIVE | COMBATIVE | THERMAL | ARCANE | BIOLOGICAL | HYDROLOGICAL |
|---|---:|---:|---:|---:|---:|---:|
| MINING | 0.08 | 0 | 0 | 0 | 0 | 0 |
| DEEP_MINING | 0.06 | 0 | 0 | 0 | 0 | 0 |
| FORESTRY | 0.05 | 0 | 0 | 0 | 0.03 | 0 |
| BULK_BUILD | 0.04 | 0 | 0 | 0 | 0 | 0 |
| COMBAT | 0 | 0.10 (0.20 villager) | 0 | 0 | 0 | 0 |
| PORTAL | 0 | 0.03 | 0 | 0.02 | 0 | 0 |
| ENCHANT / RITUAL | 0 | 0 | 0 | 0.08 | 0 | 0 |
| SLEEP | 0 | 0 | 0 | 0 | 0.02 | 0 |
| FATIGUE / MOVEMENT / EXPLORATION / BOT / SYNTHETIC | 0 | 0 | 0 | 0 | 0 | 0 |

## 2. Per-aspect responsibility

### EXTRACTIVE

- **Purpose in code:** represent industrial/extraction pressure.
- **Sources:** MINING, DEEP_MINING, FORESTRY, BULK_BUILD (research bridge and event paths).
- **State:** accumulates in `intensity[EXTRACTIVE]`, decays at 0.001/step, persists in NBT,
  contributes to `meanExposure()` and therefore to the Depth ledger.
- **Operative consumer:** `ResourceRegenerationActuator` line 553 — when
  `extractiveIntensity > 0.3`, adds a `0.1` regeneration bias.
- **Observability:** `extractive_intensity` in telemetry, `TensionSyncPacket.extractive`,
  modal snapshot.
- **Not responsible for:** mob behaviour, region state, ancientness.

### COMBATIVE

- **Purpose in code:** represent entropic/destabilising violence.
- **Sources:** COMBAT (0.10; 0.20 for villager kills), PORTAL (0.03).
- **State:** accumulates, decays at 0.002/step, persists, contributes to exposure.
- **Operative consumer:** `MobConditioningEngine`/`MobConditioningService`.
  `modalScale(combative)` is `clamp((combative − 0.40)/0.60, 0, 1)`; `BAND_MODAL` engages from 0.40
  and drives the `UTD_MODAL_SPEED`/`UTD_MODAL_FOLLOW` attribute modifiers.
- **Observability:** `combative_intensity`, `TensionSyncPacket.combative`, modal snapshot.
- **Not responsible for:** extraction bias, region state, ancientness.

### THERMAL

- **Purpose in code:** reserved channel. `AspectType` marks it “inactive / reserved — no event
  sources wired”; `AspectContributionTable` returns 0 for every perturbation type.
- **State:** the channel exists, integrates, decays at 0.0015/step and persists, but its input is
  always zero unless a caller writes `ModalState.setIntensity` directly.
- **Consumer:** none. It can become dominant in a synthetic vector, but no actuator reads it.
- **Responsibility today:** schema stability and forward compatibility only. It does not model fire,
  heat or weather.

### ARCANE

- **Purpose in code:** represent magical/ritual pressure.
- **Sources:** ENCHANT 0.08, RITUAL 0.08, PORTAL 0.02.
- **State:** accumulates, decays at 0.001/step, persists, contributes to exposure.
- **Consumers:** interpretation labels (`dominantAspect`, `secondaryAspect`, `aspectSignature`),
  client sync, telemetry, replay scenario catalog. **No actuator.**
- **Responsibility today:** a real, persistent, observable identity channel; it does not by itself
  change blocks, mobs, regions or actuators.

### BIOLOGICAL

- **Purpose in code:** represent biological pressure.
- **Sources:** FORESTRY 0.03, SLEEP 0.02.
- **State:** accumulates, decays at 0.001/step, persists, contributes to exposure.
- **Consumers:** the same label/sync/telemetry/replay surfaces. **No actuator.**
- **Responsibility today:** identity/observability only. It does not gate breeding, growth or
  regeneration; those are driven by succession and substrate state.

### HYDROLOGICAL

- **Purpose in code:** reserved channel, same status as THERMAL. `AspectContributionTable` returns 0
  for every type.
- **State:** exists, integrates, decays at 0.0012/step, persists.
- **Consumer:** none. It does not model water, rain or flow.

## 3. Cross-cutting consumers (apply to all six)

| Surface | What it consumes | Effect |
|---|---|---|
| `ModalState.meanExposure()` | all six exposures | scalar `aspectExposure` into the Depth ledger |
| `ModalInterpretationEngine` | full vector | dominant/secondary/signature; legacy E/C fields |
| `TensionSyncPacket` | E, C, dominant | client HUD/presentation |
| `ExperimentLogger` | E, C, dominant, full signature | telemetry/replay |
| `DefaultUTDStateProvider` / `ModalSnapshot` | full vector | public read-only API |
| `ScenarioCatalog` / `OfflineFieldReplay` | explicit aspect vectors | deterministic replay fixtures |
| NBT v1→v2 migration | E/C legacy keys → full vector | persistence compatibility |

## 4. Responsibility boundaries (explicit non-claims)

- No aspect directly sets region lifecycle (maturity/age/tension). Region state is computed from
  substrate/region fields, not from modal intensity.
- No aspect directly sets ancientness. `Region.getState()` uses only maturity, age, tension,
  chunk count and fractured count.
- ARCANE/BIOLOGICAL/THERMAL/HYDROLOGICAL do **not** have hidden gameplay effects through
  `meanExposure()` beyond the shared Depth-ledger coupling; that coupling is generic, not
  aspect-specific.
- The only two aspect-specific gameplay gates in the source are the EXTRACTIVE regeneration bias and
  the COMBATIVE mob modal scale.

## 5. Evidence

- `src/main/java/com/utdmod/tension/AspectType.java`
- `src/main/java/com/utdmod/tension/ModalState.java`
- `src/main/java/com/utdmod/tension/ModalParams.java`
- `src/main/java/com/utdmod/research/AspectContributionTable.java`
- `src/main/java/com/utdmod/interpretation/ModalInterpretationEngine.java`
- `src/main/java/com/utdmod/field/ResourceRegenerationActuator.java`
- `src/main/java/com/utdmod/mob/MobConditioningEngine.java`
- `src/main/java/com/utdmod/api/ModalSnapshot.java`, `DefaultUTDStateProvider.java`
- `src/main/java/com/utdmod/network/TensionSyncPacket.java`
- `src/main/java/com/utdmod/replay/ScenarioCatalog.java`
- `evidence/wp3a_aspect_classification.csv`, `evidence/wp3a_equal_exposure_counterfactuals.csv`
