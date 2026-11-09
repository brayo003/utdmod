# Controlled Experiment Design
**Date:** 2026-10-25 (revised)
**Scope:** Instrumentation patch specification and protocol for validating the mining and combat input pathways against the implemented substrate dynamics.
**Constraint:** No integration equation changes. No implementation changes during investigation. Patch specified here; not yet applied.

---

## 1. What this experiment establishes

The goal is a defensible causal chain:

> A known action fires → the correct impulse is queued → that impulse is consumed by the integration step → the substrate state changes by an amount consistent with the implemented equations.

A successful run of the protocol below establishes that specific production input pathway is measurable and reconciled with the implemented dynamics. It does not prove the broader UTD design, bistability, hysteresis, or modal gameplay effects.

---

## 2. Known instrumentation problems (source-verified)

These findings are drawn from reading the production source. They are not assumptions.

**P1. MINING, COMBAT, and FORESTRY log `magnitude=0.0`.**
`applyMiningPerturbation` calls `ExperimentLogger.logPerturbationEvent` at line 98, before `ChunkTensionManager.addMiningTension` at line 107. The actual impulse is computed inside `addMiningTension` and is never written to the perturbation record. The same ordering defect exists for combat (`applyCombatPerturbation`) and forestry (`applyForestryPerturbation`).

**P2. The forced snapshot is pre-injection.**
`logPerturbationEvent` calls `logSubstrateSnapshot(force=true)` inside itself, before returning. `addMiningTension` has not been called yet at that point. The forced snapshot therefore shows `external_input=0.0` even when a stone impulse (0.042) was about to be queued. Confirmed from the last session JSONL: every forced MINING snapshot shows `external_input=0.0`.

**P3. Periodic snapshots miss 3 out of 4 integration steps.**
`logSubstrateSnapshot` inside `integrateAllSubstrateStates` guards on `tick % SUBSTRATE_SNAPSHOT_PERIOD != 0` (period = 20). Integration runs every 5 ticks. Only the integration tick that coincides with a 20-tick boundary produces a durable snapshot. The post-integration `external_input` (which shows the consumed value) is visible only at those ticks.

**P4. The exact integration tick cannot be assumed.**
Block break and mob death events fire during game logic, before `END_SERVER_TICK`. `TensionServerTick.onEndServerTick` then increments `tickCounter` and checks `tickCounter % 5 == 0`. If the resulting `tickCounter` is already divisible by 5, integration runs on the same `END_SERVER_TICK` call as the break (k=0). Otherwise integration runs 1–4 ticks later. The range is k ∈ {0, 1, 2, 3, 4}, not a fixed N+5.

**P5. Movement cannot be cleanly disabled via config alone.**
When `ResearchConfig.isEnabled(MOVEMENT) == false`, `applyLocalPerturbation` returns false, but `TensionServerTick.trackPlayerMovement` falls through to `chunkData.addInstantaneousImpulse(chunkPos, amount)` directly. The substrate is still perturbed; only the log entry is suppressed. Standing still (displacement ≤ 0.01 per tick) is the only reliable way to prevent movement impulses.

**P6. `modalEnabled = false` in production.**
Confirmed from `run_start` in the last session. Modal processing is disabled. `addModalContribution` is a no-op, `modal.integrateStep` is never called, and `interpretation_snapshot` never contains `extractive_intensity` or `combative_intensity` fields. Mining and combat are assigned different modal contributions in the code, but those contributions are never integrated into active state.

**P7. Mining rate multiplier accumulates and affects the applied impulse.**
`recentMiningRate` starts at 0.0 for a fresh chunk (absent from map → `getOrDefault` returns 0.0). After each break: `rate += 1.0`. The multiplier read at the next break is `1.0 + rate × 0.12`. So the first break has multiplier 1.0, the second has 1.12, the third 1.24, and so on. Decay: every integration step, `rate *= 0.980`. Removed when `rate < 0.01`.

---

## 3. Source-verification summary

The following five points were verified directly from production source code before this document was finalized.

**V1. Rate multiplier order of operations.**
In `ChunkTensionManager.addMiningTension` (lines 57–62): `currentRate` is read first, `multiplier = 1.0 + currentRate × 0.12` is computed second, `applied = baseAmount × multiplier` is computed third, `setRecentMiningRate(pos, currentRate + 1.0)` increments fourth, `addInstantaneousImpulse(pos, applied)` queues fifth. The multiplier is always applied to the rate *before* the break increments it. The five burst multipliers (1.00, 1.12, 1.24, 1.36, 1.48) and the total impulse of 0.26040 follow directly from this ordering and the initial rate of 0.0.

**V2. Tick clock and the one-tick offset.**
`TensionTraceClock.setServerTick(tickCounter)` is called inside `END_SERVER_TICK` after `tickCounter++`. Block break events fire during game logic before `END_SERVER_TICK`, so they call `TensionTraceClock.getServerTick()` and read the value from the *previous* END_SERVER_TICK. Both the perturbation event and the forced snapshot carry this older value (call it C_prev). The integration snapshot carries C_prev+1 (for k=0) or C_prev+k+1 (for k>0). Both values come from the same clock source. The offset is structural, not a mismatch. To link a perturbation to its integration: find the diagnostic `substrate_snapshot` for the target chunk where `tick > perturbation.tick` and `external_input > 0`.

**V3. Activation prediction for clean state.**
`applyUnifiedFieldStep` applies `activation = clamp(prevA + deriv.dActivation, 0, v2ClampMax)` — no dt multiplier. For A=M=D=B=S=0, no neighbors, transport=0, external=0.042: susceptibility=0.15, inputDrive=0.0063, responseGain=0.70, dissipation=0, dA=0.004410. This is a step size, not a rate. The value 0.004410 is traced to the actual equations.

**V4. Memory formation ordering.**
`FieldDerivative.computeUnified` receives `prevA` (activation before the step). `computeMemoryFormation` checks `max(0, prevA - 0.02)`. For a clean chunk (prevA=0), this is zero — no memory forms in step 1. After step 1, prevA=0.004410 for step 2, which is still below 0.02. Memory cannot form from any single break with any block type achievable in normal play (maximum single-step activation ~0.0147 for ancient_debris, still below 0.02). Record M in every snapshot regardless; an unexpected non-zero value would be informative.

**V5. Diagnostic chunk filter scope and initialization.**
The Patch B filter operates inside the `nextStates` loop, which only processes chunks in `loadedSubstrateChunks`. A chunk appears in that list only if it already has an entry in `substrateStates` and `world.isChunkLoaded` returns true. A fresh chunk touched by nothing will not appear. The `/utdexp diag add` command must call `getOrCreateSubstrateState` for the target and its four cardinal neighbors to guarantee entries exist. The filter itself cannot accidentally log non-existent chunks or miss the target — it is an additive check on an already-computed result.

| Process | Schedule | Details |
|---|---|---|
| Block break / mob kill impulse queued | Tick T (during game logic, before END_SERVER_TICK) | `PlayerBlockBreakEvents.AFTER`, `ServerLivingEntityEvents.AFTER_DEATH` |
| Movement impulse injection | Every server tick where player displaces > 0.01 units | Inside `END_SERVER_TICK`, after `tickCounter++`, before substrate integration |
| DEEP_MINING background impulse (0.0015) | Every 200 world-ticks when player Y < 20 | `TensionEvents` END_SERVER_TICK handler: `currentTime % 200 == 0` |
| First substrate integration after break | Tick T+k, k ∈ {0,1,2,3,4} | k=0 if `tickCounter % 5 == 0` after increment on tick T; otherwise k = 5 − (tickCounter mod 5) |
| Subsequent substrate integration steps | Every 5 ticks thereafter | `tickCounter % 5 == 0` |
| Periodic substrate_snapshot | Only at integration ticks where tick % 20 == 0 | 1 in 4 integration steps |
| Forced substrate_snapshot (post-perturbation) | Same clock value as perturbation event, before impulse queued | Pre-injection; `external_input=0.0` for MINING/COMBAT |
| interpretation_snapshot | Same 20-tick guard as periodic substrate_snapshot | Only when integration coincides with 20-tick boundary |
| field_summary | Every 1000 ticks | Aggregated across all loaded chunks |

**Tick clock and the one-tick offset.** All events use `TensionTraceClock.getServerTick()`, which is a single shared `long` updated by `TensionServerTick.onEndServerTick` at `TensionTraceClock.setServerTick(tickCounter)` — after `tickCounter++`. Block break events fire during game logic before `END_SERVER_TICK`, so they read the value set by the *previous* END_SERVER_TICK call. Call that value C_prev. The integration that runs on the same END_SERVER_TICK increments to C_prev+1 and records that in the integration snapshot. **The perturbation event and forced snapshot record tick C_prev; the first integration snapshot records tick C_prev+1 (if k=0), or C_prev+k+1 for k>0.** Both values come from the same clock source; the difference is exactly 1+k ticks, not a clock mismatch.

**Linkage rule:** to find the integration event that consumed a perturbation at tick P, search for `integration_step` or `substrate_snapshot` (for the target chunk, Patch B) at tick P+1 (k=0) through P+5 (k=4). The integration step that consumed the impulse is the one whose `substrate_snapshot` shows `external_input > 0` for the target chunk.

**Consequence for the experiment without Patch B:** the first durable post-break snapshot is at the earliest tick T' where T' ≥ C_prev+1+k and T' % 20 == 0. Worst case: T' = C_prev + 1 + k + 19, up to C_prev+24 (which is approximately T+24 ticks after the break). Best case: T' = C_prev+1 if that value is divisible by 20.

---

## 4. Derived activation prediction (first-step, clean chunk)

These numbers are derived directly from `FieldDerivative.computeUnified` and `SubstrateState.applyUnifiedFieldStep` with production `ParameterSet` defaults (`substrateGameplayTuningEnabled=false`).

**Starting state:** A=M=D=B=S=0, isolated chunk (no neighbors in snapshot → all Laplacians=0), incomingTransport=0.

**No time-step multiplier.** `applyUnifiedFieldStep` computes `activation = clamp(prevA + deriv.dActivation, 0, v2ClampMax)`. The derivative is the full step size, not a rate to be multiplied by dt.

### Stone break (external = 0.042, rate=0, multiplier=1.0)

```
effectiveExternal = 0.042 × (1 − 0.60 × 0)   = 0.042
susceptibility    = 0.15 + 0 + 0 + 0           = 0.15
inputDrive        = 0.042 × 0.15               = 0.00630
transportDrive    = 0 + 0.35 × 0               = 0
responseGain      = 0.70 + 0 + 0               = 0.70
dissipation       = 0.015 × 0 + 0.04 × 0²     = 0
dA                = 0.70 × 0.00630 + 0.75 × 0 − 0 = 0.004410
A after step 1    = 0.004410
```

dM = 0: `computeMemoryFormation` requires `A > memoryFormationThreshold = 0.02`. A=0 at computation time; formation = 0.

dD ≈ 0: `activityGate = A/(1+A) = 0` at computation time; all depth growth terms are gated by activityGate.

dB ≈ 0: coupling terms `0.05×(A/(1+A)) = 0`; `restingOrgGate = min(1, (0+0)×0.5) = 0`.

**Subsequent steps (no external input, isolated chunk):**
```
Step 2: dissipation = 0.015 × 0.00441 = 0.0000661 → dA = −0.0000661 → A = 0.004343
Step 3: dissipation ≈ 0.0000651 → A = 0.004278
...
```
Decay is ~0.000066 per integration step (every 5 ticks).

**This decay is monotonic only for an isolated chunk with transport=0 and diffusion=0.** If loaded neighbors have nonzero activation, `activationLaplacian ≠ 0` and the diffusion term `0.35 × v3DepthTransportGain × activationLaplacian` can drive dA positive or negative. The recovery trajectory must be compared to the implemented equations, not assumed to be monotonically decreasing.

### Memory formation — ordering and threshold (source-verified)

`FieldDerivative.computeUnified` receives `prevA` — the activation value at the **start** of the step, before any update. `computeMemoryFormation` checks `activationDrive = max(0, prevA - memoryFormationThreshold)`. Memory formation is gated on the old activation, not the new one.

For the clean starting state (A=0): `prevA=0.0 < 0.02` → `activationDrive=0` → `formation=0` → `dM=0`. After step 1, activation becomes 0.00441. But the dM computed in step 1 was already committed using prevA=0.0. In step 2, prevA=0.00441, which is still below threshold (0.02). Memory remains zero.

A single stone break from a clean chunk will not produce memory formation. Neither will a single diamond ore break (A_first = 0.01155) or ancient debris (A_first = 0.01470). Crossing the threshold in one step requires external > 0.02 / (0.70 × 0.15) ≈ 0.190 — no single block achieves this. Memory formation requires sustained mining that builds activation above 0.02 before the next integration step, or transport from already-activated neighbors.

**Record memory in the experiment regardless.** Even if the equations predict dM=0, the snapshot captures M directly. An unexpected non-zero M after a single break would indicate either a different code path, a non-zero starting state, or a defect. It costs nothing to log and may expose unexpected coupling.

### Combat comparison (zombie kill, external = 0.015)

```
effectiveExternal = 0.015
inputDrive        = 0.015 × 0.15 = 0.00225
dA                = 0.70 × 0.00225 = 0.001575
A after step 1    = 0.001575
```

**These predictions are valid only for A=M=D=B=S=0, no neighbors, transport=0, and rate multiplier=1.0.** Any departure from those conditions changes the outcome. The effect of a non-zero starting activation is not simply to reduce dA by a fixed offset: dissipation grows with A, but susceptibility and responseGain also depend on M, D, and B. If the actual starting state differs, recompute the full derivative from the actual values rather than adjusting 0.004410 by a correction. Measure the actual response first; compare against the prediction derived from the actual starting state recorded in the baseline snapshot.

---

## 5. Rate multiplier (source-verified, order of operations confirmed)

`recentMiningRate` is a per-chunk `double`. `getOrDefault` returns 0.0 for a chunk with no recent mining history.

The exact order of operations in `addMiningTension` (lines 57–62 of `ChunkTensionManager.java`):
```java
double currentRate = data.getRecentMiningRate(pos);   // 1. READ current rate
double multiplier  = 1.0 + (currentRate * 0.12);      // 2. COMPUTE multiplier from current rate
double applied     = baseAmount * multiplier;          // 3. COMPUTE effective impulse
data.setRecentMiningRate(pos, currentRate + 1.0);     // 4. INCREMENT rate (after multiplier used)
data.addInstantaneousImpulse(pos, applied);           // 5. QUEUE impulse
```

The multiplier is computed from the rate *before* incrementing. So five consecutive breaks (within one integration interval, before any decay step) produce:

| Break in burst | Rate at read | Multiplier | Applied (stone, base=0.042) |
|---|---|---|---|
| 1st | 0.00 | 1.00 | 0.04200 |
| 2nd | 1.00 | 1.12 | 0.04704 |
| 3rd | 2.00 | 1.24 | 0.05208 |
| 4th | 3.00 | 1.36 | 0.05712 |
| 5th | 4.00 | 1.48 | 0.06216 |

5 burst breaks total: 0.26040. 5 isolated equal breaks (rate reset between each): 0.21000. A burst is not equivalent to N isolated events.

Decay per integration step: `rate *= 0.980`. Removed when `rate < 0.01`.

| Wait after 1 break | Integration steps | Remaining rate | Multiplier at next break |
|---|---|---|---|
| 0 ticks | 0 | 1.000 | 1.120 |
| 100 ticks | 20 | 0.668 | 1.080 |
| 500 ticks | 100 | 0.133 | 1.016 |
| 1000 ticks | 200 | 0.018 → removed | 1.000 (entry absent, getOrDefault=0.0) |

For a clean isolated first break: wait ≥ 1000 ticks since last mining event in the target chunk. Rate will have been removed from the map; `getOrDefault` returns 0.0; multiplier = 1.000; effective impulse = base amount exactly.

---

## 6. Minimum instrumentation patch

Three targeted changes. No new framework. No changes to integration equations.

### Patch A — Log the actual applied impulse

**Problem:** MINING, COMBAT, FORESTRY perturbation records show `magnitude=0.0`. The actual effective impulse is never written to the log.

**Fix:** Have `addMiningTension`, `addSlaughterTension`, and `addForestryTension` return `double` (the value passed to `addInstantaneousImpulse`). In `ResearchPerturbationBridge`, after calling those methods, write a new `perturbation_applied` event.

Fields of `perturbation_applied`:
```json
{
  "event": "perturbation_applied",
  "tick": N,
  "run_id": "...",
  "dimension": "minecraft:overworld",
  "chunk": {"x": CX, "z": CZ},
  "perturbation_type": "MINING",
  "detail": "minecraft:stone",
  "base_magnitude": 0.042,
  "rate_multiplier": 1.0,
  "effective_magnitude": 0.042
}
```

`base_magnitude` is the block-type-derived amount before multiplier. `rate_multiplier` is the value of `1.0 + currentRate × 0.12` at time of injection (read from the same local variable already computed in `addMiningTension`). `effective_magnitude` is what was actually passed to `addInstantaneousImpulse`. `magnitude=0.0` in the original perturbation record is preserved for backward compatibility and should not be interpreted as the physical input.

### Patch B — Force substrate snapshots for designated diagnostic chunks only

**Problem:** Post-integration state is only visible at 20-tick snapshot boundaries. For a controlled experiment, we need the integration result at every step for the target chunk.

**Fix:** Add a `Set<ChunkPos> diagnosticChunks` to `ExperimentLogger`, populated via a new `/utdexp diag add <chunkX> <chunkZ>` command (and cleared by `/utdexp reset`). In `integrateAllSubstrateStates`, after writing each `nextStates` entry, check if the chunk is in `diagnosticChunks`; if so, call `logSubstrateSnapshot(tick, world, pos, state, true)`.

**Scope:** Only the designated chunks, not all loaded chunks. In the last session, 339 distinct chunks had substrate state; applying force-snapshot to all of them would generate ~1356 forced snapshots per second at 4 integration steps/second — a 4× increase in snapshot volume that could affect server performance. Targeting one chunk and its four cardinal neighbors (5 total) generates ≤ 20 forced snapshots per second, which is negligible.

**Chunk initialization precondition.** A chunk must have an entry in `substrateStates` to appear in `loadedSubstrateChunks` and therefore in `nextStates`. A silent teleport followed by standing still generates no impulse and therefore does not create the substrate entry for a fresh chunk. Without an entry, the target chunk will not appear in `nextStates` and the diagnostic filter will never fire.

Two ways to ensure entries exist before the experiment:

1. The `/utdexp diag add` command itself calls `ChunkTensionData.getOrCreateSubstrateState(pos)` for the target and each of its four cardinal neighbors. This creates entries with zero initial state, which is the desired baseline.

2. Alternatively: take one step after teleporting (generating one MOVEMENT impulse of 0.0015 in the target chunk), then stand still for the quiet control period. Note the movement event in the experiment record.

Option 1 is cleaner — it avoids any substrate perturbation before the baseline is established.

The forced snapshot's `external_input` field shows the value consumed by that integration step, providing direct confirmation that the queued impulse was applied.

### Patch C — Write an integration_step marker event

**Problem:** The perturbation and integration events are not explicitly demarcated in the JSONL. Causal reconstruction requires tick arithmetic.

**Fix:** Write one event per world per `tickSubstrate` call, before the per-chunk loop:
```json
{
  "event": "integration_step",
  "tick": N,
  "run_id": "...",
  "dimension": "minecraft:overworld",
  "chunks_scheduled": K
}
```

`chunks_scheduled` is `loadedSubstrateChunks.size()`. This marker provides an explicit separator between the perturbation phase and the integration phase. It does not claim to report total impulse consumed — that is visible per chunk via the forced snapshot.

### Complete causal chain with all patches applied

Block break at tick T. `TensionTraceClock` holds value C_prev (set by previous END_SERVER_TICK).  
Same END_SERVER_TICK increments to C_integration = C_prev + 1.  
Assume C_integration % 5 == 0 (k=0 case):

```
tick T, game logic:
  [block break fires → impulse queued = 0.042]

tick T, END_SERVER_TICK (TensionTraceClock now C_prev, then updated to C_integration):
  perturbation         {tick: C_prev,         type:MINING, detail:"minecraft:stone", magnitude:0.0}
  substrate_snapshot   {tick: C_prev,         external_input:0.0}   ← forced, pre-injection
  perturbation_applied {tick: C_prev,         base:0.042, rate_multiplier:1.0, effective:0.042}
  [tickCounter++ → C_integration; TensionTraceClock updated to C_integration]
  integration_step     {tick: C_integration,  chunks_scheduled:K}
  substrate_snapshot   {tick: C_integration,  external_input:0.042, activation:0.004410}  ← diagnostic, forced
```

For k > 0 (integration deferred):
```
tick T, END_SERVER_TICK:
  perturbation         {tick: C_prev}
  substrate_snapshot   {tick: C_prev, external_input:0.0}   ← pre-injection
  perturbation_applied {tick: C_prev, effective:0.042}

tick T+k, END_SERVER_TICK:
  [tickCounter → C_prev+k+1]
  integration_step     {tick: C_prev+k+1}
  substrate_snapshot   {tick: C_prev+k+1, external_input:0.042, activation:0.004410}  ← diagnostic
```

**To link a perturbation to its integration:** locate the `substrate_snapshot` for the target chunk where `external_input > 0` and `tick > perturbation.tick`. That is the integration step that consumed the impulse. The integration marker at the same tick confirms the integration batch ran.

---

## 7. Five failure modes and how to distinguish them

| Failure | Signature |
|---|---|
| **Event never fired** | No `perturbation` event for the target chunk near the expected tick. Confirm: did the player land the killing blow / break the block in survival mode? Is the block in the overworld? |
| **Fired but not logged correctly** | `perturbation` present but wrong `detail` (block ID or entity ID), wrong chunk, wrong player, or wrong `perturbation_type`. Also: `perturbation_applied` absent (Patch A not applied, or bridge branch not reached). |
| **Input logged but never consumed** | `perturbation_applied` has non-zero `effective_magnitude` for the target chunk, but no subsequent `substrate_snapshot` for that chunk (with Patch B, the next integration step snapshot) shows `external_input > 0`. Possible causes: chunk unloaded before integration ran; integration tick skipped; diagnostic chunk not registered. |
| **Consumed but unexpected state** | `substrate_snapshot` at integration tick shows `external_input ≈ effective_magnitude` (confirming consumption), but `activation` change does not match the first-step prediction. Investigate: starting activation was not zero (check the baseline snapshot), neighbors had non-zero state (check neighbor snapshots), or structural resistance S > 0. |
| **Response occurred but invisible** | Without Patch B: activation may have spiked and partially decayed between 20-tick snapshot boundaries. Symptom: no activation change visible in periodic snapshots despite confirmed `perturbation_applied`. With Patch B targeting the test chunk, this is eliminated. |

---

## 8. Experiment protocol

### Pre-experiment setup (both trials)

**S1. Confirm baseline state.**
Read the most recent `substrate_snapshot` for the target chunk from the previous session JSONL. Record A₀, M₀, D₀, B₀. For a clean first experiment, A₀ < 0.005. If A₀ is higher, the prediction derivation must use the actual starting values, not the clean-chunk equations in Section 4.

**S2. Read `run_start` configuration.**
Confirm `substrate_gameplay_tuning_enabled: false`. If true, an additional `substrateLocalTensionBias × localTension` is injected each integration step and the prediction changes.

**S3. Confirm `modalEnabled`.**
Currently `false`. Modal state is not exercised. Note this in the experiment record.

**S4. Disable the research bot.**
`/utdres bot off`, then `/utdres status` → verify `Bot enabled=false`.

**S5. Solo session or controlled participants.**
Any other player injects movement into any chunk they occupy.

**S6. Test site above Y=20.**
Eliminates the DEEP_MINING background injector (every 200 world-ticks, Y<20).

**S7. Register the diagnostic chunk and initialize substrate entries (Patch B required).**
`/utdexp diag add CX CZ` for the target chunk and its four cardinal neighbors. This both enables per-step snapshots and calls `getOrCreateSubstrateState` for each, ensuring all five chunks have entries in `substrateStates` before the quiet control period. Without this, a completely fresh chunk will not appear in the integration loop and no diagnostic snapshot will fire.

**S8. Teleport to test site.**
`/tp X Y Z`. Do not walk there. Once at the test site, stand still. Standing still means displacement ≤ 0.01 per tick — no movement impulse fires.

**S9. Wait 1000 ticks before the first mining action.**
This ensures `recentMiningRate` has been removed from the map for the target chunk (rate < 0.01 after 200 integration steps). First break will have multiplier = 1.0.

**S10. Record baseline snapshot.**
After the wait, read the `substrate_snapshot` at the last 20-tick boundary before any action. This is A₀, M₀, D₀, B₀ for the prediction.

---

### Stage 1 — Quiet control

**Objective:** Confirm that no unexpected input is reaching the target chunk before any deliberate action.

Stand still for 100 ticks. Read all `perturbation` and `substrate_snapshot` events for the target chunk during that window.

**Pass condition:** Zero `perturbation` events for the target chunk. Substrate state stable (activation not rising). If activation is drifting upward or perturbations appear for the target chunk with no player action, identify the source before proceeding. Do not run Stage 2 until this is clean.

---

### Stage 2 — One stone break (isolated action)

**Objective:** Confirm the causal chain for a single known action.

**2.1** Break exactly one stone block in the target chunk. Return to stationary immediately.

**2.2** In the JSONL, locate:
- `perturbation` event: verify `perturbation_type=MINING`, `detail=minecraft:stone`, chunk coordinates match.
- `perturbation_applied` event (Patch A): verify `base_magnitude=0.042`, `rate_multiplier=1.0` (after 1000-tick wait), `effective_magnitude=0.042`.
- `integration_step` marker (Patch C): appears within k ∈ {0..4} ticks of the perturbation tick.
- `substrate_snapshot` for target chunk at that integration tick (Patch B forced): verify `external_input ≈ 0.042`.

**2.3** Compare the post-integration activation to the prediction.

The prediction from Section 4 is valid only when A₀=M₀=D₀=B₀=S₀=0 and all neighbors are near-zero. If the baseline activation A₀ ≠ 0, derive the expected dA using the actual A₀ values in the FieldDerivative equations. The susceptibility, responseGain, and dissipation terms all depend on A, M, D, B.

Expected result: activation increases by approximately 0.00441 from a clean baseline. The increase will be smaller if A₀ > 0 (dissipation grows with A).

**2.4** Verify all five failure mode signatures are absent.

---

### Stage 3 — Observe recovery

**Objective:** Record the activation trajectory after the input stops and compare it against the equations.

Stand still for 200 ticks after the break. Read the `substrate_snapshot` sequence for the target chunk and its four neighbors from the JSONL (Patch B: one per integration step = one per 5 ticks).

**What to compare:** For each snapshot, compute the expected dA from the actual current state (A, M, D, B) and the neighbor states (for the Laplacian terms). Verify that the implemented dynamics match the observed trajectory.

**What not to assume:** Do not require monotonic decay. If a loaded neighbor has nonzero activation, the diffusion term can drive the target chunk's activation upward even without external input. Record the neighbor states alongside the target. If the trajectory is non-monotonic, determine whether it is explained by the equations before treating it as an anomaly.

---

### Stage 4 — Repeat one identical action (reproducibility)

**Objective:** Confirm that the same action from a comparable starting state produces a reproducible response.

Wait 1000 ticks from the previous break (rate decay to zero). **Before breaking the block, record the target and neighboring chunk states from the diagnostic snapshots.** Use those actual values — not the clean-state prediction — to compute the expected dA for this run.

Break one stone block. Apply the same checks as Stage 2.

**Pass condition:** The effective impulse matches (base_magnitude=0.042, rate_multiplier=1.000). The measured activation delta is consistent with the prediction computed from the actual starting state.

**If the two runs differ materially:** compare the starting states, not just the impulse magnitudes. A difference in A₀, M₀, D₀, B₀, or neighbor activations will change the predicted response. Treat them as different starting conditions and derive separate predictions before concluding that the system is non-reproducible.

---

### Stage 5 — Equal-impulse test vs. burst test (two separate sub-stages)

These are separate experiments that must not be mixed.

**Stage 5A — Equal-impulse test**

Break N = 1, 1, 1 stone blocks, each separated by 1000 ticks.

Purpose: confirm that isolated identical actions produce consistent activation responses. Because each break starts after rate decay to zero, `effective_magnitude` should be 0.042 each time.

**Required for each repetition:** record the actual A, M, D, B of the target chunk and its four neighbors immediately before breaking the block (read from the diagnostic snapshot at the last integration step before the action). Compute the expected dA from those actual values. Equal input magnitudes do not guarantee equal responses if the substrate state has changed between trials — memory, depth, baseline, or neighbor activation may all differ. Compare each measured delta to its own prediction derived from its own starting state. Only treat two results as a reproducibility comparison when the starting states are demonstrably comparable.

**Stage 5B — Burst test**

Starting from a known state, break 5 stone blocks in rapid succession (within one integration interval, i.e., within 5 ticks of each other).

Purpose: test the rate-dependent path, which is what happens during actual mining sessions. Each break in the burst has a different multiplier (1.0, 1.12, 1.24, 1.36, 1.48). The `perturbation_applied` records must show these distinct effective magnitudes. Total impulse ≈ 0.260 vs. 5 × 0.042 = 0.210 for isolated breaks.

Log each break's `effective_magnitude` individually. Do not assume the burst produces 5× the isolated response — it produces more, because the rate multiplier grows with each consecutive break.

---

### Stage 6 — Combat trial

Run separately from the mining trial, starting from a comparable baseline state.

**6.1** Pre-spawn one mob using `/summon` (not via player action) to avoid contaminating the substrate.

**6.2** Switch to survival mode. Stand still. Confirm quiet period.

**6.3** Kill the mob with one attack. Verify `perturbation_type=COMBAT`, `detail` contains the entity ID, chunk matches. With Patch A: verify `base_magnitude=0.015` for a generic mob (zombie/skeleton), `rate_multiplier=1.0`.

**6.4** Record post-integration snapshot. Expected A increase from clean baseline:
```
effectiveExternal = 0.015
inputDrive        = 0.015 × 0.15 = 0.00225
dA                = 0.70 × 0.00225 = 0.001575
```

**6.5** Compare to stone break result (ΔA ≈ 0.00441). The ratio should be close to 0.015/0.042 ≈ 0.357. This ratio is a hypothesis based on the equations; measure the actual values and compare.

**6.6** Optionally: repeat with a villager kill (expected `base_magnitude=0.06`). Expected ΔA ≈ 0.00630 — similar to a stone break but through the combat code path. Verifies entity-type routing in `addSlaughterTension`.

---

### Stage 7 — Stone vs. diamond ore dose comparison

Only after Stage 2–4 are complete and understood.

**7.1** From a clean baseline (1000-tick wait), break one diamond ore block. Expected `base_magnitude=0.11`, `effective_magnitude=0.11`.

**7.2** Post-integration prediction (clean baseline):
```
effectiveExternal = 0.11
inputDrive        = 0.11 × 0.15 = 0.01650
dA                = 0.70 × 0.01650 = 0.01155
```

**7.3** Compare to stone result (ΔA ≈ 0.00441). Expected ratio ≈ 0.01155 / 0.00441 ≈ 2.62, which matches 0.11/0.042.

**7.4** This ratio is a prediction, not a guarantee. The substrate may respond nonlinearly if the starting state differs between runs, if structural resistance S > 0, or if neighbors contribute. Measure the actual values. Note: A_first_diamond = 0.01155 is still below `memoryFormationThreshold = 0.02`, so memory still does not form from a single diamond ore break.

---

## 9. What these experiments do not establish

- **Modal gameplay effects.** `modalEnabled=false`. Mining and combat are assigned different modal contributions in code, but those contributions are never integrated. The current experiment tests the general substrate input pathway only.
- **Actuator responses to mining or combat.** No actuator currently reads modal semantics. Actuators fire based on general substrate thresholds (activation, memory, tension) and `SubstrateSemantics`, which are derived from the general field, not from EXTRACTIVE or COMBATIVE vectors.
- **Bistability, hysteresis, or persistent organized state.** The single-action experiment does not produce sustained activation (A_first ≈ 0.004, memory threshold not reached). These phenomena require either sustained input or a pre-existing high-activation region.
- **Cross-chunk dynamics.** Stages 2–7 target an isolated chunk with controlled neighbors. Transport and diffusion are intentionally minimized. They must be studied separately.

---

## 10. Experiment record template

Fill this in for each trial before and after running. Pair it with the JSONL `run_id`.

```
run_id:
trial:                   MINING-STONE | MINING-DIAMOND | COMBAT-ZOMBIE | COMBAT-VILLAGER | BURST
target_chunk:            (x, z)
target_block_or_entity:
player_name:
modal_enabled:           false
substrate_tuning:        false

-- BASELINE --
baseline_tick:
baseline_activation (A₀):
baseline_memory (M₀):
baseline_field_depth (D₀):
baseline_baseline (B₀):
baseline_structural_resistance (S₀):
neighbor_activations:    (CX±1,CZ) A=?, (CX,CZ±1) A=?

-- ACTION --
action_tick (T):
perturbation_type:
detail:
perturbation_applied_present:   yes | no
base_magnitude:
rate_multiplier:
effective_magnitude:

-- INTEGRATION --
integration_tick (T+k):
k (ticks from break to integration):
integration_step_event_present:  yes | no
post_integration_activation:
post_integration_external_input:

-- COMPARISON --
activation_delta (measured):
activation_delta (predicted from equations):
ratio_measured_to_predicted:
prediction_inputs_used:  A₀=?, M₀=?, D₀=?, B₀=?, neighbor_A=?

-- FAILURE MODE CHECK --
event_fired:             yes | no
correct_attribution:     yes | no
impulse_consumed:        yes | no (external_input in post-integration snapshot)
state_response_expected: yes | no
response_visible:        yes | no (Patch B required for yes)

notes:
```
