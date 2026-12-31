# Phase 8 — Architecture and Policy Audit

**Date:** 2026-12-31
**Branch:** `defect-correction-baseline`
**HEAD:** `e53085c67f42781486e11a26072510215a1b7fcd`

## 1. Complete environmental communication pathway

### A. Skeleton A action → execution

```
Skeleton A entity event
  → MarlSkeletonService.actuateChunk(world, interpretation)
    → MarlSkeletonController.decide(uuid, entity, world, tick)
      → SkeletonActionContract.validate(requested, ctx)
        → if ACTION_ALLOWED: VanillaSkeletonActionExecutor.apply(action)
          → vanilla Minecraft: navigation, look, shoot controls
        → if HOLD or fallback: no vanilla action executed
      → MarlTelemetry.recordDecision()
    → ActuatorOutcome returned to field actuator
  → ActuatorOutcome.THRESHOLD_NOT_MET if interpretation missing
  → ActuatorOutcome.ACTION_ALLOWED if execution succeeded
```

**Key constraints verified from source:**

- `SkeletonActionContract.validate()` checks: decision cooldown (5 ticks), fire cooldown (20 ticks),
  target requirement, line-of-sight requirement, bow requirement, navigation availability,
  vanilla goal ownership, vanilla item-use suppression.
- `VanillaSkeletonActionExecutor.apply()` returns `false` if the action cannot actually be applied
  (e.g., skeleton already has a vanilla goal owning navigation).
- `MarlSkeletonController.states` is keyed by UUID — per-entity state, no sharing.
- `MarlSkeletonService.clear()` is called on entity unload and server stopping.

### B. Substrate reading (Phase 2 observation)

```
ChunkTensionData (published substrate)
  → MinecraftObservationAdapter.sample(data, cx, cz, entityX, entityZ, tick)
    → substrate features (10-D), chunk presence mask
  → Phase2ObservationAdapter.sample(data, cx, cz, entityX, entityZ, tick, combatFeatures18)
    → full 55-D observation: [18 combat features | 32 substrate features | 5 presence mask]
  → Phase2MlpSkeletonPolicy.infer(observation) → 7-action distribution
```

**Key constraints verified from source:**

- `Phase2ObservationAdapter.sample()` **never reads mutable working state** — it only reads
  `ChunkTensionData`, which is the *published* substrate from previous epochs.
- The 32-D substrate slice is copied from `substrate.features()` at offset `SUBSTRATE_OFFSET`.
- `Phase2CombatFeatures.sample()` extracts 18 features from live entity state (target, LOS, bow,
  navigation, health, aim alignment, etc.) — these are *observations* of the current world state,
  not contributions from any skeleton.
- The policy is **stateless per-entity**; `decisionReady` feature is computed from tick vs.
  `nextDecisionTick` but there is no persistent policy state between decisions.

### C. Skeleton B observation (same path, independent UUID)

Identical path to B above, but keyed by Skeleton B's UUID in the controller's state map. No
cross-entity state sharing.

### D. Skeleton A → substrate → Skeleton B (does NOT exist in current code)

**The pathway is broken at step D.** Skeleton A's actions (via `VanillaSkeletonActionExecutor`)
apply vanilla Minecraft controls — they do **not** modify `ChunkTensionData` or any other
authoritative substrate. The observation adapter reads *previously published* substrate but
never writes to it. There is no `ChunkTensionData` writer in the skeleton controller code path.

**Therefore: No skeleton-originated contribution → substrate → receiving skeleton observation
pathway exists in the current implementation.**

## 2. Policy identification and compatibility

### A. Phase 2 policy (`marl_skeleton_policy_mode=phase2`)

- **Bundled model**: `phase2_B_seed2001.model.json` (55-D observation, hidden size 32, 7 actions)
- **Schema**: `utd-minecraft-skeleton-phase2-full-obs-v1` (observation), `utd-minecraft-skeleton-action-v1` (actions)
- **Inference**: `Phase2MlpSkeletonPolicy.infer()` takes 55-D input, outputs 7-action distribution
- **Compatibility gate**: `PolicyCompatibilityReport.check(policy)` at controller construction;
  reports `compatible=true`/`false` with detailed reasons
- **Decision cooldown**: 5 ticks (configurable via `marl_skeleton_decision_cooldown_ticks`)
- **Fire cooldown**: 20 ticks (hardcoded in `SkeletonActionContract.FIRE_COOLDOWN_TICKS`)

### B. Recovered policy (`marl_skeleton_policy_mode=recovered`, default)

- **Bundled model**: historical Stage 5E policy (`stage5e_A_seed2000_B_receiver_two_head_v1`)
- **Schema**: `utd-marl-historical-obs-v1` vs `utd-minecraft-skeleton-obs-v1` (observation);
  `utd-marl-historical-action-v1` vs `utd-minecraft-skeleton-action-v1` (actions)
- **Compatibility**: explicitly fails the compatibility gate → always produces
  `FALLBACK:HOLD:POLICY_INCOMPATIBLE` (correct fail-closed behavior)
- **Inference**: zero inferences when schema mismatch detected

### C. Current installed configuration

- **`marl_skeleton_policy_mode`**: `recovered` (default; set in `MarlSkeletonConfig.reset()`)
- **`marl_skeleton_controller_enabled`**: `false` (default)
- **Implication**: Phase 2 policy is **not active** in the default runtime configuration.
  To activate Phase 2, both `marl_skeleton_controller_enabled=true` and
  `marl_skeleton_policy_mode=phase2` must be set via configuration overlay.

### D. `/utdmarl status` observability defect (documented in Phase 7)

- The status line reports `controller.compatibility()` (Phase 1 branch) rather than
  `controller.phase2Compatibility()` (Phase 2 branch).
- In `phase2` mode the status can show `compatible=false, reason=POLICY_NULL` even while
  the Phase 2 policy is compatible and produces real decisions/inference.
- **Primary evidence for Phase 8**: decisions and policy replies must be read from probe
  snapshots and decision records, **not** from the `compatible` field alone.

## 3. Architecture finding summary

| Question | Answer | Evidence |
|---|---|---|
| Does Skeleton A action modify substrate? | **No** | `VanillaSkeletonActionExecutor` applies vanilla Minecraft controls only; no `ChunkTensionData` writer in skeleton path |
| Does Skeleton B read substrate? | **Yes** | `Phase2ObservationAdapter.sample()` reads `ChunkTensionData` (published substrate from previous epochs) |
| Does Skeleton A's contribution affect Skeleton B's observations? | **No** | No writer skeleton → substrate; substrate is from Task D or other UTD sources, not skeleton actions |
| Is `/utdmarl status` `compatible` field reliable for Phase 2? | **No** | Observability defect: reports Phase 1 compatibility; decisions from probe snapshots |
| Are per-entity controller states independent? | **Yes** | `Map<UUID, EntityState>` in `MarlSkeletonController`; each UUID has its own cooldown/fire latches |
| Does the default configuration enable Phase 2? | **No** | Defaults: `enabled=false`, `policyMode=recovered` |

**Critical finding**: The current MARL skeleton implementation **does not** produce UTD substrate contributions that other skeletons can observe. Any experiment claiming "UTD-mediated skeleton coordination" would require adding a producer pathway, which is explicitly prohibited by the "DO NOT MODIFY THE UTD IMPLEMENTATION" restriction. The Phase 8 experimental result for E5 (Shared-substrate observation) must honestly report whether any skeleton-to-skeleton environmental communication exists — and based on code analysis, it does not.

## 4. Evidence locations

- `simulation_lab/marl_phase8_skeleton_live/results/architecture_trace.txt` (detailed trace diagram)
- `simulation_lab/marl_phase8_skeleton_live/results/policy_identification.txt` (policy IDs, schemas, compatibility)
- `simulation_lab/marl_phase8_skeleton_live/results/status_defect_analysis.txt` (/utdmarl status caveat)
- `docs/marl_phase8_skeleton_live/PHASE8_ARCHITECTURE_AND_POLICY_AUDIT.md`
