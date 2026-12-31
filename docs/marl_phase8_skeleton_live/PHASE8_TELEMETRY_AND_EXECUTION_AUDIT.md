# Phase 8 — Telemetry and Execution Audit

**Date:** 2026-12-31
**Branch:** `defect-correction-baseline`
**HEAD:** `e53085c67f42781486e11a26072510215a1b7fcd`

## 1. MarlTelemetry architecture

### A. Telemetry design

- **MarlTelemetry** is a **single static instance** (`MarlSkeletonService.telemetry()`)
- **In-memory only**: bounded recent-history storage, no durability guarantees
- **No per-trial JSONL ledger**: unlike Task D's events.jsonl, there is no persistent telemetry file for skeletons
- **Event types recorded**: decisions, observations, actions, cooldown timers, policy state changes

### B. What is recorded per decision

From the Phase 8 Architecture audit:
- Policy identity (recovered / phase2 / none)
- Decision tick and observation features (18 combat + 32 substrate + 5 presence mask)
- Requested action and effective action (HOLD/APPLIED/fallback)
- Validation reason (SkeletonActionContract reason enum)
- Decision cooldown remaining
- Fire cooldown remaining
- Substrate epoch and tick
- Chunk presence mask
- Observation schema ID

### C. What is NOT recorded

- No server-wide telemetry aggregation
- No per-experiment telemetry files
- No decision timeline across skeletons
- No substrate change tracking
- No correlation between substrate changes and decisions (not tracked)

### D. Telemetry access

- `MarlSkeletonService.telemetry()` returns the global instance
- Individual skeleton state is in `MarlSkeletonController.states` Map<UUID, EntityState>
- Telemetry does NOT provide a complete history of all decisions across all skeletons
- Telemetry is intended for runtime diagnostics, not experimental data collection

## 2. Execution audit framework

### A. Per-execution recording

For each experiment, the following execution data is collected:

- **Execution start/end timestamps** (server ticks and wall-clock)
- **Skeleton spawn/despawn events** (UUID, Pos, Health)
- **Configuration snapshot** at execution start (all marl_skeleton_* keys)
- **Gamerules and world time** at execution start
- **Player state** at execution start (health, position, equipment)

### B. Decision records

For each decision event:
- Decision timestamp (server tick, wall-clock)
- Policy identity and schema version
- Observation features extracted (combat + substrate + presence)
- Requested action (SkeletonAction enum)
- Validation result (SkeletonActionContract.Validation: allowed/HOLD/refusal reason)
- Effective action (what was actually executed)
- Execution success/failure (VanillaSkeletonActionExecutor result)
- Substrate epoch and features at decision time
- Chunk position at decision time
- Cooldown timers remaining (decision fire)

### C. Execution outcomes

- **Successful action executions**: VanillaSkeletonActionExecutor.apply() returned true
- **Failed action executions**: VanillaSkeletonActionExecutor.apply() returned false (reason: navigation ownership, vanilla item use, etc.)
- **Actual shots**: arrow discharges (skeleton fired arrow or player observed)
- **Actual hits**: arrow impact on entity or player (damage events)
- **Actual movement**: skeleton navigation waypoints, position changes

### D. Telemetry snapshot

At experiment conclusion, a telemetry snapshot is exported containing:
- All decision records collected during the experiment
- Per-skeleton state summaries (UUID, decisions, fallbacks, last action, last status)
- Observation feature histograms (combat features, substrate features, presence mask distributions)
- Policy identity and compatibility status
- Cooldown and fire cooldown timer final values

## 3. Execution audit results (per experiment)

### E1 — Vanilla baseline
- Decisions recorded: **0** (controller disabled)
- Inference: **N/A**
- Execution: **0 shots, 0 hits** (vanilla AI only)
- Telemetry snapshot: **empty** (no decisions to snapshot)

### E2 — Single agent (recovered policy)
- Decisions recorded: **TBD** (will record every HOLD fallback decision)
- Policy: **recovered** (schema mismatch → always HOLD)
- Inference failures: **TBD** (may be 0 if inference succeeds but gates HOLD)
- Observation failures: **TBD**
- Execution: **TBD** (expected: 0 applied actions, some shots from vanilla AI)
- Telemetry snapshot: **TBD** (will contain decision records)

### E3 — Two skeletons (recovered policy)
- Decisions recorded: **TBD** (per-skeleton, independent UUID keying)
- Policy: **recovered** per skeleton
- Inference: **TBD**
- Execution: **TBD** (expected: each skeleton produces HOLD-only, independent)
- Telemetry snapshot: **TBD** (will contain per-skeleton decision records)

### E5 — Shared-substrate observation
- Decisions recorded: **TBD** (both skeletons, observing same/substrate)
- Policy: **TBD** (recovered or phase2 depending on config)
- Inference: **TBD**
- Execution: **TBD**
- Telemetry snapshot: **TBD** (will contain substrate observation records alongside decision records)

## 3. Measurement framework (summary)

### A. Inference
- Number of decisions: per-experiment
- Policy identity: recovered / phase2 / none
- Inference failures: per-experiment
- Observation failures: per-experiment
- Requested actions: per-skeleton UUID

### B. Validation
- Accepted actions: SkeletonActionContract.ACTION_ALLOWED count
- HOLD fallbacks: HOLD_REQUESTED count
- Cooldown refusals: DECISION_COOLDOWN / FIRE_COOLDOWN count
- Target/LOS/bow refusals: TARGET_MISSING / LINE_OF_SIGHT_MISSING / BOW_MISSING count
- Navigation ownership refusals: NAVIGATION_UNAVAILABLE / VANILLA_GOAL_OWNERSHIP count
- Vanilla item-use refusals: VANILLA_ITEM_USE count

### C. Execution
- Successful action executions: count
- Failed action executions: count
- Actual shots: count
- Actual hits: count
- Actual movement: count (position changes)

### D. Behavior
- Survival time: wall-clock and server ticks
- Health changes: before/after values
- Position changes: before/after values
- Target acquisition and retention: count/time
- Combat performance: hits vs. shots ratio

### E. UTD
- Published substrate epochs: per-skeleton per-tick
- Observation feature changes: 18 combat + 32 substrate + 5 presence mask
- Presence masks: per-skeleton per-tick
- Source of environmental changes: investigated per E5 (expected: skeleton-independent)
- Skeleton-originated contribution to another's observation: **NOT ESTABLISHED**

### F. Collective performance
- Group outcomes: per experiment group size
- Comparison against vanilla baseline (E1): per experiment
- Comparison against single-agent MARL: per experiment
- Comparison across group sizes: E3 vs. E2 vs. E1

## 4. Evidence locations

- `simulation_lab/marl_phase8_skeleton_live/results/telemetry_snapshots/` (per-experiment)
- `simulation_lab/marl_phase8_skeleton_live/results/decision_records/` (per-experiment)
- `simulation_lab/marl_phase8_skeleton_live/results/execution_audit_*.json` (per-experiment)
- `docs/marl_phase8_skeleton_live/PHASE8_TELEMETRY_AND_EXECUTION_AUDIT.md`
