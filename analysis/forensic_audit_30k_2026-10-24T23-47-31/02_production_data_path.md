# Phase 2 — Production Data Path
## Run 2026-10-24T23-47-31

---

## Event Registration

**Entry points:** `TensionEvents.java`, `TensionServerTick.java`

| Event | Hook | Handler | Magnitude logged? |
|---|---|---|---|
| Block break (non-log) | `PlayerBlockBreakEvents.AFTER` | `ResearchPerturbationBridge.applyMiningPerturbation()` | **NO — always 0.0** |
| Log break | same, if `BlockTags.LOGS` | `ResearchPerturbationBridge.applyForestryPerturbation()` | YES (0.0085 / 0.0055) |
| Mob/player kill | `ServerLivingEntityEvents.AFTER_DEATH` | `ResearchPerturbationBridge.applyCombatPerturbation()` | NO — 0.0 |
| Player movement | `ServerTickEvents.END_SERVER_TICK` → `trackPlayerMovement()` | `applyLocalPerturbation(walk=0.0015, sprint=0.0022, swim=0.002, elytra=0.0035)` | YES |
| Sleep relief | `ServerTickEvents.END_SERVER_TICK` (secondary) | `applyLocalPerturbation(-0.02)` per tick while sleeping | YES |
| Nether portal ignite | `UseBlockCallback.EVENT` | `applyLocalPerturbation(0.05)` | YES |
| Bulk build | `UseBlockCallback.EVENT` | `applyLocalPerturbation(0.01)` after ≥30 placements / 5s | YES |
| Enchanting table | `UseBlockCallback.EVENT` | `applyLocalPerturbation(0.01)` | YES |
| Deep mining (y<20) | `ServerTickEvents.END_SERVER_TICK`, every 200 ticks | `applyLocalPerturbation(0.0015)` | YES |

---

## CRITICAL FINDING: Mining Magnitude is Always Zero in Telemetry

```
PlayerBlockBreakEvents.AFTER
  → TensionEvents.java (~line 87)
  → ResearchPerturbationBridge.applyMiningPerturbation(world, cp, pos, sp, blockId)
      → new SubstratePerturbation(..., magnitude=0.0)   ← hardcoded
      → ExperimentLogger.logPerturbationEvent(...)      ← logs magnitude=0.0
      → ChunkTensionManager.addMiningTension(world, cp, blockId)
           ← actual block-specific impulse injected here
           ← this amount is NEVER written to the perturbation log
```

All 874 MINING records in telemetry have `magnitude=0.0`. The actual impulse cannot be recovered from telemetry alone. You would need to read `ChunkTensionManager.addMiningTension()` and the block weight table to know what was injected.

---

## Substrate Integration Pipeline (every 5 ticks)

```
TensionServerTick.tickSubstrate(server)
  for each ServerWorld:
    chunkData = ChunkTensionData.getServerState(world)
    loadedChunks = [pos for pos in substrateStates if world.isChunkLoaded(pos)]

    chunkData.integrateAllSubstrateStates(world, loadedChunks)
      ① snapshot = deep copy of all SubstrateStates   ← read phase
      ② decay recentMiningRate × 0.980 for all chunks
      ③ for each loaded chunk pos:
            stencil    ← SpatialStencil.fromChunkNeighbors(pos, snapshot)
            transport  ← SubstrateTransport.computeIncoming(pos, snapshot)
            externalInput ← consumeInstantaneousImpulse(pos)   ← consumed exactly once
            if tuningEnabled: externalInput += bias * T(x)     ← DISABLED this run
            next ← current.integrateCopy(externalInput, transport, stencil, params)
      ④ write all next states                          ← apply phase (correct double-buffer)
      ⑤ ExperimentLogger.logSubstrateSnapshot() per chunk

    interpretations ← InterpretationService.interpretWorld(world, chunks)
    RegionalWeatherCoordinator.applyWorldWeather(world, interpretations)
    for each chunk:
        FieldActuatorRegistry.actuateAll(world, interpretation)
        updateChunkClassification(chunkData, pos, T(x), world)
        tickContaminationMemory(...)
```

**Double-buffer semantics are correctly implemented.** All derivatives are computed from the pre-step snapshot before any state is written.

---

## Perturbation → Impulse Path

`addInstantaneousImpulse(pos, amount)` stores the value in a transient `Map<ChunkPos, Double>`. Multiple impulses in the same step are summed (`Double::sum`). At integration time, `consumeInstantaneousImpulse(pos)` removes and returns the accumulated value. This ensures each impulse is applied exactly once per integration step.

**Potential double-injection:** `TensionServerTick.trackPlayerMovement()` calls `ResearchPerturbationBridge.applyLocalPerturbation()`. If the bridge returns `false` (type disabled), a fallback `else` branch in `TensionServerTick` also calls `addInstantaneousImpulse()` directly. For the research bot, if MOVEMENT is enabled (it was — 2940 records logged), the bridge returns `true` and the fallback does not fire. No confirmed double-injection in this run.

---

## Integration Equation (FieldDerivative.computeUnified)

**Actual dissipation for Activation (not what the config name implies):**
```
dissipation = (0.015 + 0.025·M/(1+M) + 0.020·D/(1+D)) · A  +  0.04·A²
```
`ParameterSet.v2ActivationDecay = 0.45` is **not referenced** in this expression. The config parameter is a dead value.

---

## Telemetry Coverage Map

| Path segment | Telemetry event | Fields | Complete? |
|---|---|---|---|
| Perturbation received | `perturbation` | type, chunk, player, magnitude | Partial (mining magnitude=0) |
| Impulse added | (none) | — | Not logged |
| Integration result | `substrate_snapshot` | A,M,D,B,transport,readiness,capacity,SR,convergence | YES (per chunk per step) |
| Interpretation | `interpretation_snapshot` | all 10 scores | YES (per chunk per step) |
| Actuator invoked | `actuator_invocation` | actuator, intent, outcome, timing | YES (every call) |
| Actuator decision (success path) | `actuator_decision` | actuator, intent, reason, effect, outcome | SUCCESS only |
| Global field | `field_summary` | means, region counts, intent counts | Every 1000 ticks |
| Chunk state transition | (DiagnosticLogs, not JSONL) | — | Not in experiment JSONL |
| Client sync | (network packet) | — | Not logged |

---

## Client Synchronization

Every 20 ticks: `TensionSyncPacket.sendToAllPlayers()` + `SubstrateOverlayPacket.sendToPlayer()` per player. No human client was connected in this run. Packets were sent to the bot (which ignores them). Visual effects (particles, HUD, audio) require a human-operated Minecraft client and were not observable.
