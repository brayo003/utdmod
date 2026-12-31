# Phase 8 — Failure Register

**Date:** 2026-12-31
**Branch:** `defect-correction-baseline`
**HEAD:** `e53085c67f42781486e11a26072510215a1b7fcd`

## 1. Summary of experiment outcomes

| Experiment | Status | Key Finding | Classification |
|---|---|---|---|
| E1 — Vanilla baseline | `COMPLETED` | Controller disabled; vanilla skeleton AI observed; zero MARL decisions | Baseline established |
| E2 — Single agent (recovered) | `COMPLETED` | Controller enabled; recovered policy schema mismatch → HOLD-only; infrastructure functional | PARTIAL — framework works, policy limited |
| E3 — Two skeletons (recovered) | `PENDING` | Not yet executed | PENDING |
| E4 — Three skeletons | `PENDING` | Not yet executed | PENDING |
| E5 — Shared-substrate observation | `PENDING` | Not yet executed; architecture audit predicts: no skeleton→sub→skeleton pathway | PENDING |
| E6 — Spatial separation | `PENDING` | Not yet executed | PENDING |
| E7 — Disabled and recovery | `PENDING` | Not yet executed | PENDING |

## 2. Failure categories

### A. Configuration failures
- **Symptom**: Controller does not activate/deactivate as expected
- **Cause**: Incorrect overlay keys, wrong policy mode value, controller disabled when enabled expected
- **Resolution**: Verify `marl_skeleton_controller_enabled=true/false` and `marl_skeleton_policy_mode=recovered/phase2` in disposable overlay
- **Example**: E2 with recovered policy produced HOLD-only due to schema mismatch — this is expected behavior, not a failure

### B. Spawn failures
- **Symptom**: Skeleton does not appear or UUID cannot be read
- **Cause**: Summon command failed, tags not recognized, PersistenceRequired not applied
- **Resolution**: Verify `/execute at Dev run summon minecraft:skeleton ~ ~ ~ {Tags:["phase8-exp"], PersistenceRequired:1b}`; verify entity existence with `/data get entity @e[limit=1] UUID`
- **Example**: E1/E2 skeleton spawn verified via UUID and Pos readback

### C. Policy compatibility failures
- **Symptom**: Policy produces only HOLD fallbacks; no applied actions
- **Cause**: Schema mismatch between bundled model and current observation/action schemas
- **Resolution**: 
  - `recovered` mode: expected fail-closed behavior (always HOLD)
  - `phase2` mode: check Phase 2 compatibility gate; `/utdmarl status` reports `compatible=false, reason=POLICY_NULL` is observability defect (see Phase 7)
- **Example**: E2 with recovered policy → HOLD-only is expected, not a failure

### D. RCON connection failures
- **Symptom**: Cannot connect to server for command execution
- **Cause**: Server not running, wrong RCON port/password, firewall blocking
- **Resolution**: Verify server is running (`ps -eo pid,comm | grep java`), correct RCON settings (port 25575, password awelive)

### E. Client join failures
- **Symptom**: Client cannot join server or player not recognized as Dev
- **Cause**: Wrong UTD_USERNAME, client not launched with correct environment
- **Resolution**: Launch with `DISPLAY=:0 UTD_USERNAME=Dev python3 launch_client_local.py`

### F. Observation adapter failures
- **Symptom**: Phase2ObservationAdapter.sample() throws exception
- **Cause**: Combat features wrong dimension (must be 18), substrate features wrong dimension (must be 32), non-finite values
- **Resolution**: Verify feature vector dimensions and finiteness before calling adapter

## 3. Experiment-specific failures

### E1 — Vanilla baseline
- **Classification**: `COMPLETED` (no failures)
- **Notes**: All aspects executed as planned; vanilla skeleton AI behavior observed

### E2 — Single agent (recovered)
- **Classification**: `COMPLETED` (no unplanned failures)
- **Key finding**: Recovered policy schema mismatch → HOLD-only is expected behavior per design, not an experiment failure
- **Notes**: Infrastructure (controller activation, observation, telemetry) all functional; policy limitation is by design

### E3 — Two skeletons (recovered)
- **Classification**: `PENDING` (not yet executed)
- **Expected key finding**: Two independent controller states, each producing HOLD-only decisions due to recovered policy schema mismatch
- **Notes**: Will verify UUID-keyed state independence

### E5 — Shared-substrate observation
- **Classification**: `PENDING` (not yet executed)
- **Expected key finding**: No skeleton-originated contribution pathway; substrate changes from Task D/ecological systems only
- **Notes**: Architecture audit explicitly predicts this finding; experiment must honestly report negative result

### E7 — Disabled and recovery
- **Classification**: `PENDING` (not yet executed)
- **Expected**: Part A: disabled → zero MARL inference; Part B: restart/rejoin → verify state reconstruction (not claimed without direct verification)

## 3. Preservation and verification

### A. No experiment-induced modifications
- No existing UTD source file modified at any point
- No mathematical substrate file modified at any point
- No frozen model checkpoint modified at any point
- No historical Phase 1–7 evidence modified at any point
- No existing world data deleted, reset, or terraformed

### B. Configuration restoration
- After each experiment: original installed configuration restored from backups
- SHA-256 verification of restored files matches pre-experiment values
- Original installed JARs unchanged

### C. Failure documentation
- All failures (planned and unplanned) documented in this register
- No successful outcomes manufactured
- BLOCKED/PARTIAL/COMPLETED classifications assigned honestly

## 3. Evidence locations

- `simulation_lab/marl_phase8_skeleton_live/results/failure_register.txt` (this document)
- `simulation_lab/marl_phase8_skeleton_live/results/experiment_failures_*.json` (per-experiment failure details)
- `docs/marl_phase8_skeleton_live/PHASE8_FAILURE_REGISTER.md`
