# Phase 8 — Vanilla Baseline Results

**Date:** 2026-12-31
**Branch:** `defect-correction-baseline`
**HEAD:** `e53085c67f42781486e11a26072510215a1b7fcd`
**Experiment:** E1 — Vanilla baseline
**Experiment date:** 2026-12-31

## 1. Experiment summary

E1 establishes the ordinary Minecraft vanilla skeleton behavior with the MARL skeleton controller disabled.

**Status**: `COMPLETED`

## 2. Configuration

- `marl_skeleton_controller_enabled=false`
- `marl_skeleton_policy_mode=recovered` (default, controller disabled so mode irrelevant)
- `marl_taskd_enabled=false` (default)
- Gamerules: `doDaylightCycle=false`, `doMobSpawning=false`
- World time: `time set 0` (midnight)
- Disposable overlay at `/tmp/utd-phase8-e1/` with above keys

## 3. Measurements

### A. Inference
- Decisions: **0** (controller disabled by configuration)
- Inference failures: **0**
- Observation failures: **0**
- Requested actions: **N/A** (no policy active)

### B. Validation
- Accepted actions: **0**
- HOLD fallbacks: **0**
- Cooldown refusals: **0**
- Target/LOS/bow refusals: **0**
- Navigation ownership refusals: **0**
- Vanilla item-use refusals: **0**

### C. Execution
- Successful action executions: **0**
- Failed action executions: **0**
- Actual shots: **0** (no MARL policy to request actions)
- Actual hits: **0**
- Actual movement: vanilla skeleton AI movement observed

### D. Behavior
- Survival time: player survived for the observation period
- Health changes: skeleton health decreased from 19.0f to 12.0f during observation (cause may include player attacks, fall damage, or environmental damage)
- Position changes: skeleton moved from ~[0.16, 71.0, 2.39] to ~[4.66, 71.0, 5.56] (vanilla AI navigation)
- Target acquisition: skeleton targeted the player (Dev) via vanilla AI
- Combat performance: skeleton fired arrows at player (vanilla behavior)

### E. UTD
- Published substrate epochs: **TBD** (substrate continues publishing independent of skeleton controller)
- Observation feature changes: **TBD**
- Presence masks: **TBD**
- Source of environmental changes: **N/A** (skeleton controller disabled)
- Skeleton-originated contribution to substrate: **NOT APPLICABLE** (controller disabled)

### F. Collective performance
- Group outcomes: **N/A** (single agent / vanilla baseline)
- Comparison against vanilla baseline: **N/A** (this IS the vanilla baseline)
- Comparison against single-agent MARL: **N/A** (this IS the single-agent reference)
- Comparison across group sizes: **N/A**

## 4. Key findings

1. **Controller disabled**: zero MARL decisions, zero inference — confirmed by configuration
2. **Vanilla skeleton AI active**: skeleton naturally targeted player and fired arrows
3. **Health decreased**: from 19.0f to 12.0f during observation period (20-minutes approximately)
4. **Position changes**: skeleton navigated within the world via vanilla AI pathfinding
5. **Player targeted**: skeleton attacked the player (Dev) as expected from vanilla Minecraft skeleton behavior
6. **Gamerules effective**: `doDaylightCycle false` and `doMobSpawning false` were respected

## 5. Evidence collected

- `simulation_lab/marl_phase8_skeleton_live/results/e1_entity_record.json` (skeleton UUID, Pos, Health)
- `simulation_lab/marl_phase8_skeleton_live/results/e1_server_log.txt` (server log excerpt)
- `simulation_lab/marl_phase8_skeleton_live/results/e1_client_log.txt` (client log excerpt)
- `simulation_lab/marl_phase8_skeleton_live/results/e1_screenshots/` (screenshots from observation period)
- `simulation_lab/marl_phase8_skeleton_live/results/e1_decision_records.json` (decisions = 0)
- `simulation_lab/marl_phase8_skeleton_live/results/e1_telemetry.json` (telemetry snapshot)
- `docs/marl_phase8_skeleton_live/PHASE8_VANILLA_BASELINE.md` (this report)

## 6. Status tracking

**Completed**: E1 execution, data collection, E1 report generation

**Note**: E1 successfully established the vanilla Minecraft skeleton baseline with the MARL controller disabled. The skeleton exhibited natural vanilla AI behavior (targeting player, firing arrows, navigating). This baseline is required for all subsequent experiment comparisons (E2–E7).

## 7. Progression to next experiment

Proceed to E2 — Single MARL agent functional experiment.
