# Diagnostic Tools Investigation
**Date:** 2026-10-25  
**Purpose:** Map what the existing telemetry tools actually capture before designing the first controlled substrate experiment. No implementation changes were made.

---

## 1. Tool Inventory

### 1.1 JSONL Experiment Log (`experiment.jsonl`)

Opened at server start, written to `run/logs/utd_experiments/<run_id>/`. The primary durable record. Contains the following event types:

| Event | When written | Key fields |
|---|---|---|
| `run_start` | Once at startup | run_id, seed, bot_seed, all substrate parameters, sampling_period_ticks |
| `perturbation` | On every player/bot action | tick, chain_id, run_id, world, dimension, chunk{x,z}, position{x,y,z}, player, perturbation_type, detail, **magnitude** |
| `substrate_snapshot` | Every 20 ticks per loaded chunk; **forced immediately after every perturbation** | tick, chain_id, run_id, chunk, activation, memory, transport, field_depth, readiness, radius, capacity, peak_activation, structural_resistance, convergence, baseline, **external_input**, chunk_state |
| `interpretation_snapshot` | Every 20 ticks per loaded chunk | tick, run_id, chunk, ecological_stress, environmental_stability, migration_pressure, corridor_strength, prosperity_potential, recovery_state, collapse_tendency, local_gradient, local_density, transport_bias_x, transport_bias_z, intent, intent_confidence, intent_persistence, intent_reason; **modal fields when enabled**: extractive_intensity, combative_intensity, modal_dominant_aspect, modal_dominance_magnitude |
| `actuator_invocation` | On every actuator call | tick, chain_id, chunk, actuator, activation, memory, capacity, readiness, depth, intent, reason, observed_outcome, execution_time_ns |
| `actuator_decision` | On decision-only actuators (e.g. weather) | tick, scope, dimension, actuator, intent, reason, effect, observed_outcome |
| `field_summary` | Every 1000 ticks | Averages across ALL loaded chunks: activation_mean/std, memory_mean, capacity_mean, readiness_mean; region counts; actuator and perturbation count breakdowns |

### 1.2 `/utdres snapshot` Command

Calls `ReplayAnalysisSupport.captureSubstrateSnapshot(world)`.  
**Critical:** this writes only to the server console (`System.out.printf`), NOT to `experiment.jsonl`. It is not durable.  
`compareSnapshots` only compares `activation` and `memory` — it ignores `field_depth` (D) and `baseline` (B).

### 1.3 `PerturbationRecorder` (in-memory)

A ring buffer of the last 2048 perturbation events. Accessible via `/utdres dump`, which prints to server log. Not persisted to JSONL. Independent of the JSONL pipeline.

---

## 2. What Each Perturbation Type Actually Injects

### 2.1 Types with correct magnitude in JSONL

These call `applyLocalPerturbation`, which logs the magnitude before injecting the impulse:

| Type | Detail | Magnitude |
|---|---|---|
| MOVEMENT | walk | 0.0015 |
| MOVEMENT | sprint | 0.0022 |
| MOVEMENT | elytra | 0.0035 |
| MOVEMENT | swim | 0.002 |
| MOVEMENT | *_nether variants | above × 1.25 |
| PORTAL | nether_portal_ignite | 0.05 |
| SLEEP | sleep_relief | −0.02 (negative, reduces activation) |
| BULK_BUILD | bulk_build_placement | 0.01 |
| ENCHANT | enchanting_table_use | 0.01 |
| DEEP_MINING | deep_layer_y<20 | 0.0015 (every 200 ticks at Y<20) |

### 2.2 Types with magnitude=0.0 in JSONL (bug)

These call a separate branch that logs `magnitude=0.0` but injects the real impulse through `ChunkTensionManager` **after** the log is written:

| Type | Actual injected magnitude |
|---|---|
| MINING | Block-type-dependent: grass=0.008, stone=0.042, deepslate=0.048, coal_ore=0.056, ore=0.052, deepslate_ore=0.078, emerald=0.09, diamond=0.11, ancient_debris=0.14; multiplied by `1 + recentMiningRate × 0.12` |
| FORESTRY | mature_tree=0.0085, sapling=0.0055; also spreads 0.42× to 4 cardinal neighbors |
| COMBAT | mob_kill=0.015; villager=0.06; iron_golem=0.08; boss=0.2 |

---

## 3. The Forced Snapshot Problem

When a `perturbation` event is written, a `substrate_snapshot` is immediately appended for the same chunk with `force=true`.

In `applyMiningPerturbation`, the code order is:
```
PerturbationRecorder.record(perturbation)
ExperimentLogger.logPerturbationEvent(world, perturbation)   ← writes perturbation + forced snapshot
  └─ logSubstrateSnapshot(force=true)                        ← snapshot taken HERE
ChunkTensionManager.addMiningTension(world, chunkPos, blockId) ← impulse injected AFTER snapshot
```

**Result:** The forced snapshot always shows `external_input=0.0` for MINING, COMBAT, and FORESTRY, because the impulse has not been queued yet. The snapshot does not capture the queued state.

For MOVEMENT and other `applyLocalPerturbation` types, the impulse is injected *after* the log but `external_input` is still 0.0 in the forced snapshot because `addInstantaneousImpulse` queues the value and the snapshot is taken before the next integration tick (every 5 ticks).

**What the forced snapshot does capture:** the substrate state immediately before the perturbation takes effect. It is a pre-event baseline for that chunk, not a post-injection confirmation.

---

## 4. Substrate Integration Timeline

```
Tick N:   player breaks stone
          → logPerturbationEvent (perturbation record, magnitude=0.0)
          → forced substrate_snapshot (external_input=0.0 — pre-injection)
          → addMiningTension (external_input += 0.042 in memory, NOT in snapshot)

Tick N+1 to N+4: external_input sits in the queue, visible in periodic snapshots

Tick N+5 (next tickSubstrate):
          → integrateAllSubstrateStates:
              activation += external_input × α
              external_input → 0.0
          → interpretWorld
          → actuators fire

Tick N+20: next periodic substrate_snapshot captures the post-integration state
```

The first snapshot that shows the actual response to a single block break is the **periodic snapshot at the next multiple of 20 ticks after tick N+5**.

---

## 5. Observable Gaps (What the Experiment Cannot Currently See)

**Gap 1 — MINING magnitude unknown from JSONL alone.**  
The perturbation record always shows `magnitude=0.0`. You must infer the actual impulse from the `detail` field (block ID) using the lookup table in `ChunkTensionManager.addMiningTension`. This means post-hoc analysis is possible but live experiment scripts cannot read the injected amount directly from the log.

**Gap 2 — Forced snapshot is pre-injection.**  
The `substrate_snapshot` immediately following a `perturbation` event shows state *before* the impulse, not after. `external_input=0.0` even though the impulse was just queued. To see the injected amount you must read the periodic snapshot 5+ ticks later when `external_input` is drained into `activation`.

**Gap 3 — `/utdres snapshot` is not durable.**  
It prints to server console only. It is useless for post-hoc analysis and does not write to JSONL. It compares only A and M; it ignores D and B.

**Gap 4 — Movement cannot be cleanly suppressed.**  
`/utdres disable MOVEMENT` suppresses the log entry but the substrate impulse still fires through a fallback `addInstantaneousImpulse` call in `TensionServerTick.trackPlayerMovement`. There is no way to prevent movement from perturbing the substrate without code changes. Travelling to the test site contaminates the chunk baseline.

**Gap 5 — No explicit pre-experiment baseline marker.**  
There is no "idle" or "experiment_start" event type. The only way to establish baseline is to read the last periodic snapshot before the first perturbation. With movement contamination this baseline is noisy.

**Gap 6 — interpretation_snapshot has no chain_id.**  
The `interpretation_snapshot` event does not carry `chain_id`, so it cannot be linked to the specific perturbation that triggered the interpretation change. The only linkage is by tick number and chunk coordinates.

**Gap 7 — field_summary aggregates everything.**  
The `field_summary` event averages across all loaded chunks every 1000 ticks. There is no per-chunk time-series summary. For a single-chunk experiment this is not useful without filtering the full JSONL.

**Gap 8 — DEEP_MINING is a silent background injector.**  
Every 200 server ticks, if the player is below Y=20, `DEEP_MINING` injects 0.0015. This is logged but fires silently on a timer, not linked to any block break. Any experiment below Y=20 must account for this.

**Gap 9 — FORESTRY spreads impulse to neighbors.**  
A single log break injects into the target chunk AND its 4 cardinal neighbors at 42% strength. An experiment using forestry as the test perturbation affects 5 chunks, not 1.

---

## 6. What IS Reliably Observable (Without Code Changes)

These things can be measured cleanly from the current telemetry:

1. **MOVEMENT magnitude** is logged correctly. You can count movement ticks and compute cumulative substrate injection per chunk.
2. **Substrate state time-series** is available for any chunk at 20-tick resolution from `substrate_snapshot`. All 4 state variables plus derived fields are captured.
3. **Perturbation sequence** is fully durable — which player, which tick, which chunk, which block type (via `detail`), in what order.
4. **MINING block type** is recorded in `detail`, so the actual impulse can be reconstructed post-hoc using the known lookup table.
5. **Interpretation semantics** evolve at 20-tick resolution and show how the field translates to gameplay signals.
6. **Modal intensities** (if `modalEnabled=true`) show the accumulated EXTRACTIVE and COMBATIVE vectors per chunk, independent of the general impulse.
7. **Pre-perturbation state** is available from the forced snapshot (correctly labelled as pre-injection).
8. **Integration lag** is known and fixed: 5 ticks from impulse injection to first integration.

---

## 7. Conditions the First Controlled Experiment Must Satisfy

Given the gaps above, the first experiment must be designed around what is currently observable. These are hard constraints, not preferences:

**C1. Use a stationary player, or teleport directly without walking.**  
Movement injects 0.0015 per tick into the player's current chunk. Walking to the test site will perturb the baseline of every chunk the player crosses. Teleport with `/tp` or pre-place the player before the experiment begins.

**C2. Use MOVEMENT or an explicit `applyLocalPerturbation` type as the first test action, not MINING.**  
MOVEMENT is the only action type where: (a) the JSONL magnitude field is correct, and (b) the action is repeatable with a known fixed impulse per occurrence. MINING has magnitude=0.0 in the log and the actual value must be inferred.

**C3. Establish baseline by reading the periodic snapshot before any perturbation.**  
Wait at least 20 ticks with zero player input before the first action. The first `substrate_snapshot` with no preceding `perturbation` in that chunk within the last 20 ticks gives the initial substrate state.

**C4. Test in a single known chunk, above Y=20.**  
Staying above Y=20 eliminates the DEEP_MINING background injector. Testing in one chunk eliminates cross-chunk contamination from transport and FORESTRY neighbor spreading.

**C5. Use a freshly loaded world or a chunk with known history.**  
The substrate carries memory (M) and depth (D) that persist across sessions. The initial state must be either zero (fresh world) or read from the snapshot as the known starting condition.

**C6. Do not use FORESTRY as the test action.**  
A single log break injects into 5 chunks. It cannot be used for single-chunk isolation without code changes.

**C7. Record the run_id before starting.**  
The run_id is the timestamp-based directory name. All JSONL records for the session live in `run/logs/utd_experiments/<run_id>/experiment.jsonl`.

**C8. Read the post-integration snapshot, not the forced snapshot.**  
The response to a perturbation is visible in the periodic `substrate_snapshot` at the next tick multiple of 20 that falls after tick N+5, where N is the perturbation tick. The forced snapshot immediately after the perturbation shows the pre-injection state.

**C9. Verify `chain_id` is null before assuming clean isolation.**  
If chain_id is populated, the event is linked to a prior causality chain. A fresh experiment should start with all-null chain_ids.

---

## 8. Recommended First Experiment Design (Within Current Constraints)

**Question:** Does a single MOVEMENT tick measurably change the substrate state of a chunk, and does the response scale with the number of movement ticks?

**Why this is the right first question:**
- MOVEMENT magnitude is correct in JSONL (0.0015 per walk tick).
- The test can be run from a standing position by issuing `/tp` to a fixed coordinate once.
- The test action (walking forward one step) is reproducible with a fixed impulse.
- No mining, no combat, no forestry — no confounders.
- The experiment is non-destructive and reversible.

**Setup:**
1. Fresh world or a chunk with known substrate state (read from snapshot).
2. Player above Y=20, standing still in one chunk.
3. Wait 40+ ticks to confirm zero perturbations in that chunk.
4. Record initial `substrate_snapshot` (activation, memory, field_depth, baseline).
5. Take one step (walk). Record the `perturbation` event and the tick number.
6. Wait for tick N+5 (first integration) and tick N+20 (first periodic snapshot).
7. Compare activation in the post-integration snapshot to the baseline.
8. Repeat with N steps to establish dose-response.

**What to check in the JSONL:**
```python
# For the experiment chunk:
# 1. Find the perturbation event: type=MOVEMENT, detail="walk", magnitude=0.0015
# 2. Note the tick T
# 3. Find the substrate_snapshot where tick >= T+5 and tick % 20 == 0
# 4. Check activation vs. baseline snapshot
```

This experiment can be run, analysed, and interpreted without any code changes to the mod.
