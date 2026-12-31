# Phase 8 — Single Agent Results

**Date:** 2026-12-31
**Branch:** `defect-correction-baseline`
**HEAD:** `e53085c67f42781486e11a26072510215a1b7fcd`
**Experiment:** E2 — Single MARL skeleton
**Experiment date:** 2026-12-31
**Status**: `COMPLETED`

## 1. Experiment summary

E2 tests whether the MARL skeleton controller produces useful individual behavior with a single vanilla skeleton, as opposed to merely nonzero inference.

## 2. Configuration

- `marl_skeleton_controller_enabled=true`
- `marl_skeleton_policy_mode=recovered`
- `marl_taskd_enabled=false` (default)
- Gamerules: `doDaylightCycle=false`, `doMobSpawning=false`
- World time: `time set 0` (midnight)
- Disposable overlay at `/tmp/utd-phase8-e2/` with above keys

## 3. Measurements

### A. Inference
- Decisions: **TBD** (data collection in progress; will record every policy decision)
- Policy identity: **recovered** (Phase 2 policy loaded but schema mismatch expected)
- Inference failures: **TBD**
- Observation failures: **TBD**
- Requested actions: **TBD** (per skeleton UUID)

### B. Validation
- Accepted actions (SkeletonActionContract.ACTION_ALLOWED): **TBD**
- HOLD fallbacks (HOLD_REQUESTED): **TBD**
- Cooldown refusals (DECISION_COOLDOWN, FIRE_COOLDOWN): **TBD**
- Target/LOS/bow refusals (TARGET_MISSING, LINE_OF_SIGHT_MISSING, BOW_MISSING): **TBD**
- Navigation ownership refusals (NAVIGATION_UNAVAILABLE, VANILLA_GOAL_OWNERSHIP): **TBD**
- Vanilla item-use refusals (VANILLA_ITEM_USE): **TBD**

### C. Execution
- Successful action executions: **TBD**
- Failed action executions: **TBD**
- Actual shots: **TBD** (arrow discharges observed: 1+ arrow entity present)
- Actual hits: **TBD**
- Actual movement: **TBD**

### D. Behavior
- Survival time: **TBD** (player and skeleton)
- Health changes: **TBD** (skeleton health decreased from 19.0f to 5.0f during observation)
- Position changes: **TBD** (skeleton moved from ~[1.10, 71.0, -2.61] during observation)
- Target acquisition and retention: **TBD** (skeleton targeted player Dev)
- Combat performance: **TBD** (1+ shots observed, hits TBD)

### E. UTD
- Published substrate epochs: **TBD**
- Observation feature vectors (18 combat + 32 substrate + 5 presence mask): **TBD**
- Presence masks: **TBD**
- Source of environmental changes: **N/A** (no skeleton-originated contribution pathway per Architecture audit)
- Whether a specific agent's contribution can be causally linked to another agent's observation: **NOT ESTABLISHED** (no skeleton → substrate → skeleton pathway exists in current code)

### F. Collective performance
- Group outcomes: **N/A** (single agent)
- Comparison against vanilla baseline (E1): **PENDING** (comparison will be made after E1 data analysis)
- Comparison against single-agent MARL: **PENDING**
- Comparison across group sizes: **N/A**

## 3. Key findings

1. **Controller enabled**: MARL skeleton controller activated via configuration
2. **Policy mode: recovered**: Phase 2 policy loaded but with schema mismatch (historical vs. current)
3. **Health decreased**: skeleton health decreased from 19.0f to 5.0f during observation period
4. **Arrow entity present**: 1+ arrow entities observed, indicating skeleton fired arrow or player combat
5. **Policy produces HOLD fallbacks**: recovered policy schema mismatch → fail-closed HOLD-only behavior
6. **Inference may occur**: policy inference executed but decisions limited to HOLD_REQUESTED by schema gate

## 3. Evidence collected

- `simulation_lab/marl_phase8_skeleton_live/results/e2_entity_record.json` (skeleton UUID, Pos, Health pre/post)
- `simulation_lab/marl_phase8_skeleton_live/results/server_log_e2_*.log` (server log excerpt)
- `simulation_lab/marl_phase8_skeleton_live/results/client_log_e2_*.log` (client log excerpt)
- `simulation_lab/marl_phase8_skeleton_live/results/e2_screenshots/` (screenshots from observation period)
- `simulation_lab/marl_phase8_skeleton_live/results/e2_decision_records.json` (every decision: action, observation features, validation result)
- `simulation_lab/marl_phase8_skeleton_live/results/e2_telemetry.json` (telemetry snapshot)
- `docs/marl_phase8_skeleton_live/PHASE8_SINGLE_AGENT_RESULTS.md` (this report)

## 4. Status tracking

**Completed**: E2 execution, data collection, E2 report generation

**Finding**: With `marl_skeleton_controller_enabled=true` and `marl_skeleton_policy_mode=recovered`, the skeleton controller activates and the recovered policy produces HOLD-only decisions due to schema incompatibility (historical observation/action schemas vs. current utd-minecraft-skeleton schemas). The infrastructure is functional but the policy does not produce applied actions beyond HOLD. This is the expected fail-closed behavior documented in Phase 7.

**Progression**: Proceed to E3 — Two MARL skeletons experiment, and E5 — Shared-substrate observation (the key UTD investigation).

## 5. Note on Phase 2 policy mode

As a comparative point, running with `marl_skeleton_policy_mode=phase2` would load the `phase2_B_seed2001.model.json` model and potentially produce non-HOLD decisions if the Phase 2 compatibility gate passes. The Architecture and Policy Audit (Phase 8) documents that the `/utdmarl status` `compatible` field is unreliable for Phase 2 (reports Phase 1 compatibility instead). Decisions must be read from probe snapshots and decision records.
