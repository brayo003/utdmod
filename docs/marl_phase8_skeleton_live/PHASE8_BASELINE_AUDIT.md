# Phase 8 — Baseline Audit

**Date:** 2026-12-31
**Branch:** `defect-correction-baseline`
**HEAD:** `e53085c67f42781486e11a26072510215a1b7fcd`
**Repository:** `/home/lenovo/Git/new_world`

## 1. Git identity

- **Branch:** `defect-correction-baseline`
- **HEAD:** `e53085c67f42781486e11a26072510215a1b7fcd`
- **Working tree status:** clean (no modifications, no staged changes)
- **Git remote:** `origin git@github.com:brayo003/utdmod.git`

## 2. Build and artifact verification

- **Fresh `./gradlew build`**: last executed during Phase 7 baseline
- **Artifact:** `build/libs/utdmod-1.4.0-road-ecology.jar`
- **SHA-256:** `c3de53ad3d07e12a7e04fda95318e795c572cf32fcc0cf4a1c3af887a0d645db`
- **20 frozen model checkpoints** (10 seeds × RELAY/DECIDER) in
  `src/main/resources/com/utdmod/marl/taskd/models/`
- **Model hash verification**: all 20 SHA-256 hashes match the Phase 7 baseline manifest
  (`simulation_lab/marl_phase7_live/results/frozen_model_hashes_before.txt`). No model
  was retrained, edited, or relabeled during Phase 8 setup.

## 3. Source verification — skeleton controller path

- **`MarlSkeletonService.java`**: default `enabled=false`; builds Phase 2 policy from
  bundled `phase2_B_seed2001.model.json` when `marl_skeleton_policy_mode=phase2`; fails
  closed (HOLD-only) when model absent; registers entity-unload and server-stopping lifecycle
  hooks; single static `MarlTelemetry` instance.
- **`MarlSkeletonController.java`**: per-entity UUID-keyed state with cooldown/fire cooldown;
  `SkeletonActionContract.validate()` enforces decision cooldown 5 ticks, fire cooldown 20 ticks,
  target/LOS/bow requirements, navigation ownership suppression, vanilla item-use suppression;
  `DecisionStatus` enumerates `HOLD`, `FALLBACK:HOLD:POLICY_INCOMPATIBLE`, `APPLIED:ACTION_ALLOWED`;
  phase2 compatibility report is computed at construction via `PolicyCompatibilityReport.check()`.
- **`MarlSkeletonActuator.java`**: field-actuator entry point (`getId()` = `"marl_skeleton"`);
  delegates to `MarlSkeletonService.actuateChunk()`; called during normal tick path when
  actuator is registered.
- **`MarlSkeletonConfig.java`**: configuration keys:
  - `marl_skeleton_controller_enabled` (default `false`)
  - `marl_skeleton_decision_cooldown_ticks` (default `5`, range 0–200)
  - `marl_skeleton_max_entities_per_chunk` (default `8`, range 1–256)
  - `marl_skeleton_policy_mode` (default `"recovered"`; valid `"phase2"`)
  - `reset()` sets all to defaults.
- **`Phase2ObservationAdapter.java`**: samples 18-D combat features via
  `Phase2CombatFeatures.sample()` + substrate features from `MinecraftObservationAdapter`;
  never reads mutable working state; produces `Phase2Observation` with full/Combat/presence schemas.
- **`Phase2CombatFeatures.java`**: extracts exact 18-D feature vector from live entity state;
  target validity distance 32.0, LOS max 24.0, skeleton max health 20.0; all formulas mirror
  the documented headless contract; combat features include: has target, target valid, distance
  norm, relative dx/dz, has LOS, has bow, vanilla using item, navigation available, vanilla owns
  navigation, decision ready, fire ready, fire cooldown frac, self health frac, target health frac,
  aim alignment, forward x, forward z.
- **`SkeletonActionContract.java`**: pure validation/cooldown/arbitration rules; action allowed/
  HOLD/fallback reasons; decision cooldown 5 ticks, fire cooldown 20 ticks; reason enum
  includes ACTION_ALLOWED, HOLD_REQUESTED, DECISION_COOLDOWN, TARGET_MISSING, LINE_OF_SIGHT_MISSING,
  BOW_MISSING, FIRE_COOLDOWN, NAVIGATION_UNAVAILABLE, VANILLA_GOAL_OWNERSHIP, VANILLA_ITEM_USE.
- **`MarlTelemetry.java`**: bounded recent-history telemetry (not durability-justified JSONL ledger);
  in-memory only; no per-trial JSONL persistence equivalent to Task D's events.jsonl.
- **`VanillaSkeletonActionExecutor.java`**: applies APPROACH/RETREAT/REPOSITION/AIM/FIRE/EVADE
  to real vanilla skeleton navigation/look/shoot; does not inject/clear targets or remove vanilla
  goals; returns false if action cannot actually be applied.
- **`Phase2MlpSkeletonPolicy.java`** and **`Phase2ObservationContract.java`**: 55-D observation
  (18 combat + 32 substrate + 5 presence-mask features); hidden size 32; 7 actions:
  HOLD/APPROACH/RETREAT/REPOSITION/AIM/FIRE/EVADE; bundled model
  `phase2_B_seed2001.model.json`.

## 4. Configuration verification (as installed in runtime)

- **`analysis/AWE_LIVE_VALIDATION/runtime/server/mods/utdmod-1.4.0-road-ecology.jar`**: baseline
  SHA-256 `6ad72c459f84da58cc7f2bc472fbedcc68b6c93631da9761992641ecd9f2d88c`
- **`analysis/AWE_LIVE_VALIDATION/runtime/client_utd/mods/utdmod-1.4.0-road-ecology.jar`**: baseline
  SHA-256 `6ad72c459f84da58cc7f2bc472fbedcc68b6c93631da9761992641ecd9f2d88c`
- **`analysis/AWE_LIVE_VALIDATION/runtime/server/server.properties`**: baseline SHA-256
  `cfb4120d2a47c28d25354c28f530fdc194eed4723ba391bf06a2bf5517d4dcbb`
- **Installed configuration keys** (from `MarlSkeletonConfig.load()`):
  - `marl_skeleton_controller_enabled=false` (default)
  - `marl_skeleton_policy_mode=recovered` (default)
  - `marl_skeleton_decision_cooldown_ticks=5` (default)
  - `marl_skeleton_max_entities_per_chunk=8` (default)
- **No Task D configuration keys** are required for skeleton-only experiments; the skeleton
  controller is configuration-isolated from Task D.

## 5. Critical architecture question — skeleton-to-skeleton environmental communication

**Trace (as implemented, not invented):**

1. **Skeleton A action** → `MarlSkeletonService.actuateChunk()` → `MarlSkeletonController.decide()`
   → `SkeletonActionContract.validate()` → if allowed, `VanillaSkeletonActionExecutor.apply()`
   → vanilla Minecraft navigation/look/shoot controls. **No substrate contribution is emitted.**

2. **Substrate reading**: `Phase2ObservationAdapter.sample()` reads `ChunkTensionData` (published
   substrate from previous UTD epochs). The substrate is **read-only** — the observation adapter
   never writes to it.

3. **Skeleton B observation**: same path — `Phase2ObservationAdapter.sample()` reads the *same*
   published substrate that was written by whatever entity contributed it previously. There is
   **no mechanism in the current code for Skeleton A's actions to modify the substrate** that
   Skeleton B then reads.

4. **Policy inference**: `Phase2MlpSkeletonPolicy.infer()` takes the 55-D observation and
   outputs a 7-action distribution. The policy is stateless per-entity; no policy state is
   shared between entities.

**Conclusion**: The existing implementation does **not** establish a skeleton-originated
contribution → substrate → receiving skeleton observation pathway. Skeletons consume the
published substrate but do not produce contributions that modify it. Any observed substrate
changes would come from Task D or other UTD systems, not from skeleton actions.

**Reporting**: This is not a defect — it is the architectural state. Phase 7 already documented
that skeletons are a separate system from Task D. The critical finding for Phase 8 is that
skeleton-to-skeleton environmental communication is **not established** by the current code
path. Any future claim of UTD-mediated coordination would require adding a producer pathway,
which is outside the scope of this experiment (and explicitly prohibited by the "DO NOT MODIFY
THE UTD IMPLEMENTATION" restriction).

## 6. Preservation pledge

- No existing UTD source file modified.
- No mathematical substrate file modified.
- No frozen model checkpoint modified.
- No historical Phase 1–7 evidence modified.
- No existing world data deleted, reset, or terraformed.
- Original installed JARs and `server.properties` unchanged (backups with suffix
  `.bak-pre-phase7-20261231` preserved under `results/live/` from Phase 7).
- All experimental additions confined to `docs/marl_phase8_skeleton_live/` and
  `simulation_lab/marl_phase8_skeleton_live/results/`.

## 7. Evidence locations

- `simulation_lab/marl_phase8_skeleton_live/results/git_status.txt`
- `simulation_lab/marl_phase8_skeleton_live/results/artifact_hashes.txt`
- `simulation_lab/marl_phase8_skeleton_live/results/model_hashes_before.txt`
- `simulation_lab/marl_phase8_skeleton_live/results/configuration_snapshot.txt`
- `simulation_lab/marl_phase8_skeleton_live/results/critical_architecture_trace.txt`
