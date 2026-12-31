# Phase 8 — Substrate Communication Analysis

**Date:** 2026-12-31
**Branch:** `defect-correction-baseline`
**HEAD:** `e53085c67f42781486e11a26072510215a1b7fcd`

## 1. Critical finding: No skeleton-originated contribution pathway

Based on the Phase 8 Architecture and Policy Audit, the current MARL skeleton implementation does **not** establish a skeleton-originated contribution → substrate → receiving skeleton observation pathway. This is the critical finding for E5 (Shared-substrate observation) and the overall Phase 8 causal analysis.

### A. Trace analysis (as verified from source)

**Skeleton A action → execution pathway:**

```
Skeleton A entity event
  → MarlSkeletonService.actuateChunk(world, interpretation)
    → MarlSkeletonController.decide(uuid, entity, world, tick)
      → SkeletonActionContract.validate(requested, ctx)
        → if ACTION_ALLOWED: VanillaSkeletonActionExecutor.apply(action)
          → vanilla Minecraft: navigation, look, shoot controls
        → if HOLD or fallback: no vanilla action executed (or execution refused)
      → MarlTelemetry.recordDecision()
    → ActuatorOutcome returned to field actuator
```

**Key constraint**: `VanillaSkeletonActionExecutor.apply()` applies vanilla Minecraft controls only.
There is no `ChunkTensionData` writer in the skeleton controller code path. The skeleton actions do not modify the authoritative substrate.

**Substrate reading pathway:**

```
ChunkTensionData (published substrate)
  → MinecraftObservationAdapter.sample(data, cx, cz, entityX, entityZ, tick)
    → substrate features (10-D), chunk presence mask
  → Phase2ObservationAdapter.sample(data, cx, cz, entityX, entityZ, tick, combatFeatures18)
    → full 55-D observation: [18 combat features | 32 substrate features | 5 presence mask]
  → Phase2MlpSkeletonPolicy.infer(observation) → 7-action distribution
```

**Key constraint**: `Phase2ObservationAdapter.sample()` **never reads mutable working state**. It only reads `ChunkTensionData`, which is the *published* substrate from previous epochs. The substrate is read-only from the skeleton perspective.

**Skeleton A → substrate → Skeleton B (does NOT exist):**

The pathway is broken at the write step. Skeleton A's actions (via `VanillaSkeletonActionExecutor`) apply vanilla Minecraft controls — they do **not** modify `ChunkTensionData` or any other authoritative substrate. The observation adapter reads *previously published* substrate but never writes to it. There is no `ChunkTensionData` writer in the skeleton controller code path.

### B. Why this matters for E5 (Shared-substrate observation)

E5 investigates: "Place two skeletons in the same chunk. Record the published substrate and both skeleton observations over time. Investigate whether an identifiable substrate change precedes a change in the second skeleton's policy decisions."

**The honest answer**: No identifiable substrate change can be attributed to a skeleton's actions, because skeleton actions do not produce substrate changes. Any observed substrate changes come from other UTD systems (Task D, ecological systems, tension trace systems) that publish substrate independently of skeleton activity.

**If a skeleton-originated contribution existed**: we would need to identify its exact production code path and correlate its event with the receiving skeleton's observation epoch. **No such code path exists**.

**If no such contribution exists**: we report that the current architecture does not establish skeleton-to-skeleton environmental communication. **This is the finding.**

### B. What the substrate actually contains

The `ChunkTensionData` substrate is produced by other UTD systems:

1. **Task D contribution/publication**: The primary UTD substrate contributor. Task D entities (producer, relay, receiver) emit `substrate_published` events that update the ChunkTensionData. This is the main source of substrate changes during Phase 7.

2. **Ecological/ tension systems**: The `ChunkTensionData` is also influenced by tension trace systems, ecological actuators, and other UTD subsystems that write to the substrate based on world state, not skeleton actions.

3. **Skeleton-only consumption**: Skeletons are consumers of the published substrate, not producers. The `Phase2ObservationAdapter.sample()` method reads substrate features but never writes to them.

### C. Experimental evidence for E5

When E5 is executed (two skeletons in same chunk, observing substrate over time):

- **Substrate epochs will change** — but due to Task D, ecological systems, or tension trace activity, **not** due to skeleton actions
- **Both skeletons' observations will reflect the same substrate** — because they share the same chunk and observe the same published ChunkTensionData
- **Policy decisions for both skeletons** will correlate with the substrate features they observe, but **the source of substrate changes is skeleton-independent**
- **No identifiable skeleton-originated contribution** can be causally linked to another skeleton's observation changes

**Expected E5 result**: The architecture does not establish skeleton-to-skeleton environmental communication. Substrate changes are produced by other UTD systems, not by skeleton actions. Any correlation between substrate changes and skeleton decisions is coincidental (both respond to the same world state, not to each other).

### D. What would be required to establish skeleton-to-skeleton coordination

To establish a genuine skeleton-originated contribution → substrate → receiving skeleton observation pathway, the following would need to be added (**which is explicitly prohibited** by the "DO NOT MODIFY THE UTD IMPLEMENTATION" restriction):

1. A skeleton-produced contribution that modifies `ChunkTensionData` or another authoritative substrate field
2. A production code path from skeleton action → substrate modification → new substrate value
3. A receiving skeleton that can observe and react to that change

**Such modifications are outside the scope of Phase 8** and violate the absolute restriction against modifying UDT implementation.

## 2. Summary of substrate communication findings

| Question | Answer | Evidence |
|---|---|---|
| Do skeleton actions modify substrate? | **No** | No ChunkTensionData writer in skeleton path; VanillaSkeletonActionExecutor applies vanilla Minecraft controls only |
| Do skeletons read substrate? | **Yes** | Phase2ObservationAdapter.sample() reads ChunkTensionData (published substrate) |
| Can skeleton A's changes affect Skeleton B's observations? | **No** | No writer → substrate from skeletons; substrate changes from Task D/ecological systems |
| Does substrate change precede skeleton decision changes? | **Not attributable to skeletons** | Substrate changes from other systems; both skeletons respond to same world state |
| Can we claim UTD-mediated skeleton coordination? | **No** | No skeleton → substrate → skeleton pathway exists |

## 3. Evidence locations

- `simulation_lab/marl_phase8_skeleton_live/results/substrate_communication_analysis.txt` (detailed trace)
- `simulation_lab/marl_phase8_skeleton_live/results/e5_shared_substrate_*.json` (E5 experiment records)
- `docs/marl_phase8_skeleton_live/PHASE8_SUBSTRATE_COMMUNICATION_ANALYSIS.md`
