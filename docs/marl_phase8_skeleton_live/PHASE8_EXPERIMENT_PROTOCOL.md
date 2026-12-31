# Phase 8 — Experiment Protocol

**Date:** 2026-12-31
**Branch:** `defect-correction-baseline`
**HEAD:** `e53085c67f42781486e11a26072510215a1b7fcd`
**Scope:** Live vanilla skeleton MARL experiments; no UTD implementation modifications

## 1. Experimental philosophy

- **Campaign duration**: sequential experiments, one at a time
- **World preservation**: existing world data preserved; no pre-mining, pre-building, terraforming, or resetting
- **Configuration**: disposable overlays only; original installed configuration restored after each condition
- **Skeleton entities**: persistent NBT tags where supported; verify actual entity existence and UUIDs after spawning
- **Player setup**: mandatory setup from `gameplay_protocol.md` §10.3; constant equipment and effects across comparable conditions
- **No Baritone** for skeleton control; manual/scripted player control only
- **No concurrent conditions**: experiments run one at a time in the same world
- **Observation durations**: fixed where practical; record server ticks and wall-clock duration
- **Honest reporting**: BLOCKED/PARTIAL/FAILED outcomes recorded if experiments cannot execute; never manufacture successful outcomes

## 2. Controlled experimental parameters

### Common to all experiments

- **Player**: `Dev` joined to dedicated server RCON `127.0.0.1:25575`, password `awelive`
- **Mandatory gamerules**: `doDaylightCycle false`, `doMobSpawning false` (experimental controls)
- **Player time**: `time set midnight` (prevents sunlight burning)
- **Weather**: preserved at default (not changed unless specific condition requires it, explicitly recorded)
- **Difficulty**: preserved at default
- **Skeleton summon**: `summon minecraft:skeleton ~ ~ ~ {Tags:["phase8-exp"], PersistenceRequired:1b}`
- **Verification**: entity existence and UUIDs confirmed after spawning; summon command alone not counted as proof

### Experiment-specific parameters

See Section 4 below.

## 3. Configuration management

### Per-experiment flow

1. **Backup installed configuration** (server `server.properties` and `utd-mod-config.properties`)
2. **Apply disposable overlay** with experiment-specific keys
3. **Run experiment**
4. **Restore original installed configuration** from backup
5. **Verify restoration** (SHA-256 match)

### Configuration keys per experiment

- `marl_skeleton_controller_enabled` (`true`/`false`)
- `marl_skeleton_policy_mode` (`recovered`/`phase2`)
- `marl_skeleton_decision_cooldown_ticks` (5 default, 0–200 range)
- `marl_skeleton_max_entities_per_chunk` (8 default, 1–256 range)
- Task D keys: left at defaults (`marl_taskd_enabled=false`) unless E5 explicitly requires otherwise

**Overlay files**: created under `/tmp/utd-phase8-<exp>/`; never modify repository or installed runtime files.

## 4. Experiment matrix

### E1 — Vanilla baseline

- **Skeleton controller**: disabled (`marl_skeleton_controller_enabled=false`)
- **Skeleton**: one ordinary vanilla skeleton (Naturally spawned or spawn egg; verify UUID and existence)
- **Player target**: `Dev` as the target
- **Task D**: disabled
- **Measurements** (record all):
  - Target acquisition events
  - Shot frequency (skeleton firing arrows)
  - Successful hits (arrow hits player or target)
  - Health changes (player and skeleton)
  - Position changes (player and skeleton)
  - Survival time (player and skeleton)
  - Time to first shot
  - Arrow count fired vs. hit
- **Goal**: establish ordinary Minecraft baseline skeleton behavior

### E2 — Single MARL skeleton

- **Skeleton controller**: enabled (`marl_skeleton_controller_enabled=true`)
- **Policy mode**: `recovered` (default; Phase 2 optional but recommended)
- **Skeleton**: one vanilla skeleton with Phase 2 controller
- **Player target**: same setup and comparable starting distance as E1
- **Record every**:
  - Policy decision (ID, timestamp, observation features)
  - Requested action and effective action
  - Policy ID and schema version
  - Observation schema and substrate epoch
  - Action validation result (SkeletonActionContract.validate())
  - Actual execution success or failure (VanillaSkeletonActionExecutor)
  - Player and skeleton positions (per tick if possible)
  - Shots and hits (arrow discharges, entity damage)
  - Health and survival states
- **Goal**: determine whether the policy produces useful behavior rather than merely nonzero inference
- **Success criterion**: more than zero applied actions with meaningful combat behavior (not just HOLD fallbacks)

### E3 — Two MARL skeletons

- **Skeleton controller**: enabled (`marl_skeleton_controller_enabled=true`)
- **Policy mode**: `recovered` (default)
- **Skeletons**: two ordinary vanilla skeletons, both controlled by independent per-entity controller states
- **Both in the same loaded chunk initially**
- **Same player target**
- **Verify UUID-keyed controller states are independent** (each skeleton has its own UUID in the controller's `Map<UUID, EntityState>`)
- **Record each skeleton separately** (all E2 measurements per skeleton)
- **Goal**: determine whether their decisions and behaviour differ from the single-agent condition
- **Do not call this UTD-mediated coordination merely because two skeletons are active simultaneously**
- **Key comparison**: do the two skeletons' actions differ from each other and from E2 single-agent?

### E3 — Three MARL skeletons *(note: same label as E3 in spec, but this is the third experiment)*

Actually, re-reading the spec: E3 is Two, and there's no separate E4 label for Three in the spec. Let me re-read...

Looking at the spec again:
- E3: Two MARL skeletons
- E4: Three MARL skeletons  
- E5: Shared-substrate observation
- E6: Spatial separation
- E7: Disabled and recovery controls

OK so E3 = two skeletons, E4 = three skeletons.

- **Skeleton controller**: enabled
- **Policy mode**: `recovered` (default)
- **Skeletons**: three ordinary vanilla skeletons, both controlled by independent per-entity controller states
- **Same player target**
- **Verify UUID-keyed controller states are independent**
- **Record each skeleton separately**
- **Goal**: measure group performance and compare against E2 and E3
- **Look for**: congestion, repeated navigation conflicts, redundant shooting, independent repositioning, changes in target acquisition, survival and combat effectiveness

### E5 — Shared-substrate observation

**This is the key UTD investigation.**

- **Skeleton controller**: enabled (`marl_skeleton_controller_enabled=true`)
- **Policy mode**: `phase2` (to maximize inference, but experiment reports regardless)
- **Skeletons**: two skeletons in the **same chunk**
- **Player target**: present as per protocol
- **Record the published substrate and both skeleton observations over time**:
  - Substrate epochs and ticks
  - Observation feature vectors for both skeletons
  - Presence masks
  - Decision records for both skeletons
- **Investigate whether an identifiable substrate change precedes a change in the second skeleton's policy decisions**:
  - Trace the source of any observed substrate change
  - If a skeleton-originated contribution exists, identify its exact production code path
  - Correlate its event with the receiving skeleton's observation epoch
- **If no such contribution exists**, report that the current architecture does not establish skeleton-to-skeleton environmental communication
- **Do not substitute ordinary shared exposure to the player or the environment for an agent-to-agent causal pathway**
- **Critical**: based on the Architecture and Policy Audit (Phase 8 report), no skeleton-originated contribution pathway exists. The experiment must honestly report this finding.

### E6 — Spatial separation

- **Skeleton controller**: enabled
- **Policy mode**: `recovered` (default)
- **Skeletons**: two skeletons in **separate chunks** while keeping them within the player-target protocol's valid range
- **Record**:
  - Chunk coordinates for both skeletons
  - Substrate observation masks for both
  - Published epochs
  - Substrate features observed by both
  - Policy decisions for both
  - Actual action execution for both
- **Then bring them into the same chunk and repeat the measurements**
- **Goal**: determine whether any observed behavior change corresponds to a demonstrable difference in substrate access
- **Do not assume that being in different chunks automatically means isolated substrate**
- **Inspect the actual observation adapter and neighboring-chunk integration** (from Phase 8 Architecture audit)

### E7 — Disabled and recovery controls

- **Part A - Disabled**:
  - Verify disabled controller produces zero MARL inference
  - Verify vanilla skeleton behavior remains operational
  - Record: decisions=0, fallbacks=0, applied=0 for the disabled condition

- **Part B - Restart and recovery**:
  - Restart the client while preserving the dedicated server
  - Rejoin using the documented recovery procedure from `gameplay_protocol.md` §10
  - Verify: world identity, entity state, configuration, and telemetry
  - Record whether controller state is reconstructed, reset, or persisted
  - **Do not claim controller-state persistence unless it is directly verified**

## 5. Measurement framework (per experiment)

### A. Inference
- Number of decisions
- Policy identity (Phase 2 / recovered / none)
- Inference failures
- Observation failures
- Requested actions per skeleton UUID

### B. Validation
- Accepted actions (SkeletonActionContract.ACTION_ALLOWED)
- HOLD fallbacks (HOLD_REQUESTED)
- Cooldown refusals (DECISION_COOLDOWN, FIRE_COOLDOWN)
- Target/LOS/bow refusals (TARGET_MISSING, LINE_OF_SIGHT_MISSING, BOW_MISSING)
- Navigation ownership refusals (NAVIGATION_UNAVAILABLE, VANILLA_GOAL_OWNERSHIP)
- Vanilla item-use refusals (VANILLA_ITEM_USE)

### C. Execution
- Successful action executions
- Failed action executions
- Actual shots (arrow discharges)
- Actual hits (entity damage)
- Actual movement (navigation waypoints)

### D. Behavior
- Survival time (wall-clock and server ticks)
- Health changes (before/after)
- Position changes (before/after)
- Target acquisition and retention
- Combat performance (hits vs. shots ratio)

### E. UTD
- Published substrate epochs (per skeleton observation)
- Observation feature changes (18 combat + 32 substrate + 5 presence)
- Presence masks
- Source of environmental changes (investigation per E5)
- Whether a specific agent's contribution can be causally linked to another agent's observation (expected: NOT ESTABLISHED per Architecture audit)

### F. Collective performance
- Group outcomes (E4 vs. E2, E3 vs. E2)
- Comparison against vanilla baseline (E1)
- Comparison against single-agent MARL (E2 vs. E1)
- Comparison across group sizes (E3 vs. E2 vs. E1)

**Do not use inference count as a proxy for successful behavior.**
**Do not use action-request count as a proxy for executed actions.**
**Do not use substrate activity as proof of useful information transfer.**
**Do not use correlation alone as proof of causal coordination.**

## 6. Observation durations

- Fixed where practical: e.g., 200 server ticks (≈10 seconds) per observation period
- Record server ticks and wall-clock duration for each period
- Repeat conditions when necessary to distinguish reproducible behavior from a single favorable encounter
- Preserve all failed attempts

## 7. Experiment execution order

1. E1 (vanilla baseline) — establishes ordinary Minecraft behavior
2. E2 (single agent) — tests MARL policy functional behavior
3. E3 (two skeletons) — tests multi-agent independence
4. E4 (three skeletons) — tests group performance
5. E5 (shared-substrate) — key UTD investigation (expected NOT ESTABLISHED)
6. E6 (spatial separation) — tests chunk isolation effects
7. E7 (disabled/recovery) — controls and recovery verification

**Do not launch concurrent experimental conditions in the same world.**

## 7. Required reports (Phase 8 output)

Create `docs/marl_phase8_skeleton_live/`:

1. `PHASE8_BASELINE_AUDIT.md` — already complete (above)
2. `PHASE8_ARCHITECTURE_AND_POLICY_AUDIT.md` — already complete (above)
3. `PHASE8_EXPERIMENT_PROTOCOL.md` — this document
4. `PHASE8_ENVIRONMENT_SETUP.md`
5. `PHASE8_VANILLA_BASELINE.md`
6. `PHASE8_SINGLE_AGENT_RESULTS.md`
7. `PHASE8_MULTI_AGENT_RESULTS.md`
8. `PHASE8_SUBSTRATE_COMMUNICATION_ANALYSIS.md`
9. `PHASE8_SPATIAL_ANALYSIS.md`
10. `PHASE8_TELEMETRY_AND_EXECUTION_AUDIT.md`
11. `PHASE8_FAILURE_REGISTER.md`
12. `PHASE8_CAUSAL_ANALYSIS.md`
13. `PHASE8_DECISION_REPORT.md`

Create `simulation_lab/marl_phase8_skeleton_live/results/`:

- Initial Git status and HEAD
- Initial and final artifact hashes
- Configuration snapshots
- Environment snapshots
- Raw per-experiment JSONL/JSON records
- Server and client logs
- Screenshots
- Entity UUID and position records
- Decision and execution records
- Substrate observation records
- Experiment timeline
- Failure and retry records
- Reproducible analysis scripts
- Final provenance manifest

**Reports must be generated from actual evidence. No placeholder results or invented metrics.**
