# Environmental Causality Map (Phase 1.1 — Issue 3)

**Repository:** `/home/lenovo/Git/new_world`
**Task:** Trace every environmental channel consumed by `MobConditioningEngine` backwards to its producer;
document producer, calculation, update frequency, spatial scope, persistence, and whether the producer is
actually registered and reachable. Explicitly investigate the previously identified inactive regional
succession registrations. Do not claim ecological degradation/recovery drives mob behaviour unless the
complete execution path is verified.
**Evidence classes:** `[SRC]` verified in source · `[TEST]` automated test · `[INFER]` inference ·
`[RUNTIME-UNVERIFIED]` runtime claim not exercised.

---

## 1. Verdict

**PASS** — every channel consumed by `MobConditioningEngine` traces to a single, registered, reachable
producer (`SubstrateInterpretationEngine.computeSemantics`). The ecological-succession system is now
**registered and executing**, but it does **not** write to the substrate/semantic path, so it does **not**
drive mob conditioning. No claim of ecological-degradation/recovery → mob causality is made.

---

## 2. Channels consumed by `MobConditioningEngine`

`MobConditioningEngine.evaluate(semantics, intent, modal, species, previousMask)` reads:

- **8 `SubstrateSemantics` fields:** `ecologicalStress`, `environmentalStability`, `migrationPressure`,
  `corridorStrength`, `territorialPressure`, `conflictTendency`, `prosperityPotential`,
  `explorationTendency` (`MobConditioningEngine.java` L126-233). `[SRC]`
- **1 intent:** `IntentType` (from `inferIntent`). `[SRC]`
- **1 modal channel:** `ModalSemantics.combativeIntensity` (hostile modal band; null unless modal enabled).
  `[SRC]`

The task additionally lists "modal combative intensity" — covered below.

---

## 3. Execution path (top to bottom)

```
ChunkTensionData.integrateAllSubstrateStates(sw, candidates)      // TensionServerTick.java:260
      │  (per-chunk substrate PDE: activation/memory/transport/fieldDepth/baseline/readiness/capacity/convergence)
      ▼
InterpretationService.interpretWorld(sw, candidates)              // :263
      │  for each candidate chunk: snapshot = chunkData substrate states
      ▼
SubstrateInterpretationEngine.computeSemantics(pos, center, snapshot)   // InterpretationService.java:49
      │  → SubstrateSemantics (all 8 channels + gradient/density/transport helpers)
      │  SubstrateInterpretationEngine.inferIntent(...)                  // :50 → GameplayIntent/IntentType
      ▼
ChunkInterpretation { semantics, primaryIntent, modalSemantics }        // InterpretationService.java:60-62
      ✓ cached in LATEST; read via InterpretationService.get(world,pos) // :72-75
      ▼
FieldActuatorRegistry.actuateAll(sw, interpretation)              // TensionServerTick.java:270
      ▼
MobBehaviorActuator.actuate → MobConditioningService.conditionChunk // MobBehaviorActuator.java:37
      ▼
MobConditioningEngine.evaluate(semantics, intent, modal, species, prev)
```

Cadence: `tickSubstrate` runs **every 5 server ticks** (`TensionServerTick.java` L133). `[SRC]`

**Producer registration/reachability:** `MobBehaviorActuator` is registered as `"mob_behavior"` in
`FieldActuatorRegistry.initialize()` (`FieldActuatorRegistry.java` L63) and is invoked for every interpreted,
loaded chunk. **Registered and reachable. [SRC]** Runtime effect is gated by
`mob_conditioning_enabled` (default `false`, `MobConditioningConfig` L22) — with the switch off the channel
values are computed but never applied. `[SRC]`

---

## 4. Per-channel map

All eight `SubstrateSemantics` gameplay channels share the **same producer, frequency, scope and
persistence**; only the calculation differs.

**Common properties (all 8 substrate channels)** `[SRC]`

| Property | Value |
|---|---|
| Producer | `SubstrateInterpretationEngine.computeSemantics` (`SubstrateInterpretationEngine.java` L17-77) |
| Consumer | `MobBehaviorActuator` → `MobConditioningService` → `MobConditioningEngine` |
| Update frequency | Every substrate tick = every **5 server ticks** (`TensionServerTick.java` L133) |
| Spatial scope | **Per chunk** (16×16); gradient/density/corridor use a **3×3 (Moore) neighbourhood** snapshot |
| Persistence | **Not persisted** — recomputed each pass from `ChunkTensionData` substrate state (which *is* persisted; `ChunkTensionData` NBT) |
| Registered & reachable | **Yes** — via `FieldActuatorRegistry` → `TickingServerTick`; gated by `mob_conditioning_enabled` |

**Calculation per channel** (`SubstrateInterpretationEngine.computeSemantics`, L43-60): `[SRC]`

| Channel | Formula (as coded) | Primary inputs |
|---|---|---|
| `ecologicalStress` | `clamp01(evidence*readiness*0.55 + localGradient*8.0 + (1-capacity)*0.25)` | readiness, gradient, capacity, evidence |
| `environmentalStability` | `clamp01((1-readiness)*0.45 + evidence*(capacity*0.35 + convergence*0.20))` | readiness, capacity, convergence |
| `migrationPressure` | `clamp01((1-capacity)*0.50 + localGradient*4.0 + readiness*0.20)` | capacity, gradient, readiness |
| `territorialPressure` | `clamp01(localGradient*10.0 + activation*0.25)` | gradient, activation |
| `explorationTendency` | `clamp01(localGradient*12.0 + transport*0.30 + activation*0.15)` | gradient, transport, activation |
| `conflictTendency` | `clamp01(localGradient*14.0 + readiness*0.30 + max(0, avgNeighborTransport-transport)*0.20)` | gradient, readiness, neighbour transport |
| `prosperityPotential` | `clamp01(memory*0.35 + capacity*0.30 + fieldDepth*0.20 + baseline*0.15)` | memory, capacity, depth, baseline |
| `corridorStrength` | `(incoming+outgoing)/4` over 4 axial neighbours, from transport deltas (L187-204) | neighbour transport deltas |

where `activation/memory/transport/fieldDepth/baseline/readiness/capacity/convergence` are the per-chunk
`SubstrateState` variables integrated by `ChunkTensionData.integrateAllSubstrateStates` (`TensionServerTick.java`
L260), and `evidence = SubstrateState.computeEvidence(activation, memory, fieldDepth, transport, baseline)`
(`SubstrateInterpretationEngine.java` L27-28). `localGradient`/`localDensity`/`avgNeighborTransport` are
computed from the 3×3 snapshot (L30-34, L155-185). `[SRC]`

**Intent channel** — `SubstrateInterpretationEngine.inferIntent` (L79-148) maps substrate variables +
persistence ticks to an `IntentType` (ENGAGE_COMBAT, EXPLORE, WANDER, INITIATE_TRADE, …). Same producer,
frequency, scope, persistence as above. `[SRC]`

**Modal combative channel** — producer: `ModalInterpretationEngine.compute(data.getModalState(pos))` in
`InterpretationService` **L55-57**, executed **only when `UTDConfig.modalEnabled`** (otherwise
`modalSemantics = null`). Frequency/scope match the interpretation pass; not persisted (derived).
Reachable only when `modalEnabled == true`; **inactive by default** (the shipped default is now `false` —
see `MODAL_CONFIGURATION_RECONCILIATION.md`). When null, the hostile modal band cannot engage
(`MobConditioningEngine.evaluateHostile`, L191-195). `[SRC]`

---

## 5. Ecological succession — the previously identified inactive registrations

### 5.1 Historical finding

Prior campaigns recorded that regional/local succession was **never registered** (commented out), so
`SuccessionModel` never stepped:
- `validation/UTD_140_POSTCAMPAIGN_DEEP_VALIDATION/IMPLEMENTATION_DIAGNOSIS.md` D1: *"`RegionEcologyManager`
  and `TensionSpawnEcology` are not registered; succession/recovery never runs"*.
- `validation/UTD_ROAD_ECOLOGY_CLOSURE/source/BASELINE_SOURCE_DIAGNOSIS.md` L123/166: *"`succession.updated = 0`
  … the succession/recovery tick never executes"*.

### 5.2 Current source state — **now registered** `[SRC]`

- `UTDMod.onInitialize()` calls `TensionSpawnEcology.register();` (L100) and
  `RegionEcologyManager.register();` (L101) — both **active** (no surrounding comment).
- `RegionEcologyManager.register()` (L334-342) is idempotent and subscribes
  `ServerTickEvents.END_SERVER_TICK.register(...)`.
- `onEndServerTick` (L740-744) returns unless `tick % REGION_STEP(4) == 0`, then steps **one** region per
  cadence; `SuccessionModel.update(...)` runs for the regional and local layers.

So the **previously inactive registrations are now active** — the succession tick executes. `[SRC]`

### 5.3 Does succession drive mob conditioning? **No.** `[SRC]` (+ `[INFER]`)

- Succession **reads** region substrate (`RegionalSubstrateState.from(region)`, `RegionEcologyManager.java`
  L72-75, used at L775) and writes terrain/vegetation/visual state only.
- `Grep` over the entire `com/utdmod/ecology` package for
  `ChunkTensionData | SubstrateState | SubstrateSemantics | setBaseline` returns **no** writes back to the
  substrate or to the semantic layer — only reads (`RegionalSubstrateState`) and an unrelated
  `DisturbanceInterpreter.interpret` (disturbance over aspect-history counters). `[SRC]`
- Therefore succession's only possible influence on mobs is **INDIRECT/HABITAT** (it may change blocks a
  mob's *vanilla* AI reacts to) — never a channel in `MobConditioningEngine`.

This matches the Mob Architecture Audit's own classification
(`validation/UTD_MOB_ARCHITECTURE_AUDIT/CROSS_SYSTEM_MOB_COUPLING.md` §"Ecological succession": *"No mob
API … INDIRECT … REGISTERED"*; §"Critical distinction": weather, regeneration, settlement and succession
"have **no mob-facing API**").

**No claim is made that ecological degradation or recovery drives mob behaviour.** The complete path
(degradation/recovery → `MobConditioningEngine`) does **not** exist in source. `[SRC]`

---

## 6. Summary table

| Channel | Producer | Frequency | Spatial scope | Persistence | Registered & reachable |
|---|---|---|---|---|---|
| `ecologicalStress` | `computeSemantics` L43-44 | 5 ticks | per chunk (+3×3) | not persisted | Yes (gated by switch) |
| `environmentalStability` | `computeSemantics` L45-46 | 5 ticks | per chunk | not persisted | Yes |
| `migrationPressure` | `computeSemantics` L47 | 5 ticks | per chunk (+3×3) | not persisted | Yes |
| `corridorStrength` | `computeSemantics` L35,187-204 | 5 ticks | per chunk (+4 axial) | not persisted | Yes |
| `territorialPressure` | `computeSemantics` L48 | 5 ticks | per chunk (+3×3) | not persisted | Yes |
| `conflictTendency` | `computeSemantics` L54-55 | 5 ticks | per chunk (+3×3) | not persisted | Yes |
| `prosperityPotential` | `computeSemantics` L52 | 5 ticks | per chunk | not persisted | Yes |
| `explorationTendency` | `computeSemantics` L53 | 5 ticks | per chunk (+3×3) | not persisted | Yes |
| `modal combativeIntensity` | `ModalInterpretationEngine.compute` via `InterpretationService` L55-57 | 5 ticks | per chunk | not persisted | Only if `modalEnabled` (default now false) |
| intent (`IntentType`) | `inferIntent` L79-148 | 5 ticks | per chunk | not persisted | Yes |
| — ecological succession — | `RegionEcologyManager` / `SuccessionModel` | every 4 ticks | per region (+ local) | persisted (schema-2) | **Registered — but NO path to the mob channels** |

---

## 7. Conclusion

| Question | Answer |
|---|---|
| All mob channels trace to a producer? | Yes — one producer: `SubstrateInterpretationEngine.computeSemantics`. |
| Producer registered & reachable? | Yes (registered actuator; gated by `mob_conditioning_enabled`). |
| Succession registrations active? | **Yes** (now: `UTDMod` L100-101) — previously they were commented out. |
| Does succession drive mob conditioning? | **No** — no write-back to substrate/semantics; habitat-only (INDIRECT). |
| Ecological degradation/recovery → mob claim? | **Not made** — the complete path does not exist in source. |

**Verdict: PASS.**
