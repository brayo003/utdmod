# Phase 8 — Environment Setup

**Date:** 2026-12-31
**Branch:** `defect-correction-baseline`
**HEAD:** `e53085c67f42781486e11a26072510215a1b7fcd`

## 1. Verified Minecraft launch procedure

### Preferred: Dedicated server + repo-local client

Use the existing verified scripts from Phase 7 and `gameplay_protocol.md` §10:

**Server start:**
```bash
# From the repo-local runtime directory
cd analysis/AWE_LIVE_VALIDATION/runtime/server
./start_server.sh <log>
```
- Starts Fabric dedicated server at RCON `127.0.0.1:25575`, password `awelive`
- Log file passed as argument for session recording

**Client launch:**
```bash
# From the repo-local runtime directory
cd analysis/AWE_LIVE_VALIDATION/runtime
DISPLAY=:0 python3 launch_client_local.py
```
- `DISPLAY=:0` X11 display
- `UTD_SERVER=localhost:25565` server address
- `UTD_USERNAME=Dev` player username
- Window size: `854x480`
- Launches repo-local Minecraft client

### Fallback: Standalone server launch

If the repo-local runtime is unavailable, use:
```bash
cd /home/lenovo/Git/new_world
./gradlew run --args="--server" --offline --no-daemon  # deprecated; use dedicated server instead
```
Do not substitute a headless server run for client evidence. The client must actually launch and join.

## 2. Per-experiment environment setup

### Step-by-step per experiment

#### A. Backup installed configuration

```bash
# Server configuration backup
cp analysis/AWE_LIVE_VALIDATION/runtime/server/server.properties      analysis/AWE_LIVE_VALIDATION/runtime/server/server.properties.bak-pre-phase8-$(date +%Y%m%d)

# utd-mod-config.properties backup (if exists)
cp analysis/AWE_LIVE_VALIDATION/runtime/server/utd-mod-config.properties      analysis/AWE_LIVE_VALIDATION/runtime/server/utd-mod-config.properties.bak-pre-phase8-$(date +%Y%m%d)
```

Record pre-backup SHA-256 hashes for restoration verification.

#### B. Apply disposable configuration overlay

Create experiment-specific overlay at `/tmp/utd-phase8-<EXP>/`:

```bash
mkdir -p /tmp/utd-phase8-<EXP>
cat > /tmp/utd-phase8-<EXP>/utd-mod-config.properties << 'EOF'
# Phase 8 experiment overlay
marl_skeleton_controller_enabled=true
marl_skeleton_policy_mode=recovered
marl_skeleton_decision_cooldown_ticks=5
marl_skeleton_max_entities_per_chunk=8
marl_taskd_enabled=false
marl_taskd_task_activation_enabled=false
marl_taskd_telemetry_enabled=false
EOF
```

**Never modify repository files or installed runtime JARs.** Overlays are temporary and disposable.

#### C. Server start and client join

```bash
# Start dedicated server (if not already running)
cd analysis/AWE_LIVE_VALIDATION/runtime/server
./start_server.sh phase8_<exp>_log.txt

# Wait for server readiness (RCON list shows online players or timeout)
# Launch client
cd analysis/AWE_LIVE_VALIDATION/runtime
DISPLAY=:0 python3 launch_client_local.py

# Verify join: client log shows connection evidence
# RCON list should show Dev online
```

#### D. Spawn skeletons

```bash
# In-game, as Dev (or via RCON):
# Summon skeleton with identifying tags
/execute at Dev run summon minecraft:skeleton ~ ~ ~ {Tags:["phase8-exp"], PersistenceRequired:1b}

# Verify entity existence
/data get entity @e[tags=phase8-exp,limit=1] UUID
/data get entity @e[tags=phase8-exp,limit=1] Pos

# If using spawn egg: right-click egg; verify skeleton spawns with tags
```

#### E. Apply experiment-specific configuration

Based on the experiment (see Experiment Protocol):
- `marl_skeleton_controller_enabled true/false`
- `marl_skeleton_policy_mode recovered/phase2`
- Any experiment-specific overlay keys

#### F. Execute experiment

Follow the specific experiment's measurement protocol (Section 5 of Experiment Protocol).

#### G. Cleanup

```bash
# Remove experiment-created entities (not existing world structures)
/kill @e[tags=phase8-exp]

# Restore original installed configuration from backups
cp analysis/AWE_LIVE_VALIDATION/runtime/server/server.properties.bak-pre-phase8-*      analysis/AWE_LIVE_VALIDATION/runtime/server/server.properties
cp analysis/AWE_LIVE_VALIDATION/runtime/server/utd-mod-config.properties.bak-pre-phase8-*      analysis/AWE_LIVE_VALIDATION/runtime/server/utd-mod-config.properties

# Verify restoration
sha256sum analysis/AWE_LIVE_VALIDATION/runtime/server/server.properties
# Should match pre-campaign backup hash
```

## 3. Configuration key reference

| Key | Default | Valid values | Experiment usage |
|---|---|---|---|
| `marl_skeleton_controller_enabled` | `false` | `true`, `false` | E2–E7: enable/disable |
| `marl_skeleton_policy_mode` | `recovered` | `recovered`, `phase2` | E2–E4: policy mode |
| `marl_skeleton_decision_cooldown_ticks` | `5` | 0–200 | All experiments |
| `marl_skeleton_max_entities_per_chunk` | `8` | 1–256 | All experiments |
| `marl_taskd_enabled` | (varies) | `true`, `false` | Default `false` for skeleton-only; E5 may require `true` for substrate but will report finding honestly |

## 4. Preservation and restoration pledge

- **Before first experiment**: record SHA-256 of
  - `analysis/AWE_LIVE_VALIDATION/runtime/server/server.properties`
  - `analysis/AWE_LIVE_VALIDATION/runtime/server/utd-mod-config.properties` (if present)
  - Both installed JARs
- **After each experiment**: restore original files from backups; verify SHA-256 matches pre-experiment values
- **After all experiments**: verify all original files unchanged
- **No existing world data deleted, reset, or terraformed** — only experiment-created skeleton entities removed via `/kill @e[tags=phase8-exp]`
- **No UTD source files modified** at any point
- **No mathematical substrate files modified** at any point
- **No frozen model checkpoints modified** at any point

## 5. Evidence locations

- `simulation_lab/marl_phase8_skeleton_live/results/environment_setup.txt` (this document)
- `simulation_lab/marl_phase8_skeleton_live/results/config_backup_*.json` (per-experiment backup hashes)
- `simulation_lab/marl_phase8_skeleton_live/results/disposable_overlays/` (overlay files)
- `docs/marl_phase8_skeleton_live/PHASE8_ENVIRONMENT_SETUP.md`
