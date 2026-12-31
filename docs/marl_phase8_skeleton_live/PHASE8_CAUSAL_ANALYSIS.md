# Phase 8 — Causal Analysis

**Date:** 2026-12-31
**Branch:** `defect-correction-baseline`
**HEAD:** `e53085c67f42781486e11a26072510215a1b7fcd`

## 1. Causal question

Does the MARL skeleton controller produce UTD-mediated agent coordination? Specifically: does a skeleton-originated environmental contribution exist that another skeleton can observe and use to modify its behavior?

## 2. Causal analysis

### A. Causal pathway trace (completed in Architecture and Policy Audit)

The complete possible environmental communication pathway was traced:

```
Skeleton A action
  → MarlSkeletonService.actuateChunk()
    → MarlSkeletonController.decide()
      → SkeletonActionContract.validate()
        → VanillaSkeletonActionExecutor.apply()
          → vanilla Minecraft controls (navigation, look, shoot)
```

**Substrate reading**:

```
ChunkTensionData (published substrate)
  → MinecraftObservationAdapter.sample()
    → Phase2ObservationAdapter.sample()
      → Phase2MlpSkeletonPolicy.infer()
```

**The pathway is broken at the write step**: Skeleton A's actions produce vanilla Minecraft controls, not substrate modifications. There is no ChunkTensionData writer in the skeleton code path.

### B. Causal claim evaluation

| Causal claim | Status | Evidence |
|---|---|---|
| Skeleton A → substrate modification | **NOT ESTABLISHED** | No ChunkTensionData writer in skeleton path |
| Skeleton B observes skeleton-originated substrate change | **NOT ESTABLISHED** | Skeletons only read previously published substrate; no skeleton writes to it |
| Skeleton B's decisions changed by skeleton A's contribution | **NOT ESTABLISHED** | No causal link possible without substrate modification |
| UTD-mediated agent coordination | **NOT ESTABLISHED** | No skeleton → substrate → skeleton pathway exists |
| Policy coordination via shared substrate | **PARTIAL** | Skeletons can observe the same substrate (if in same chunk), but substrate changes originate from other UTD systems (Task D, ecological), not skeleton actions |

### B. What the experiments demonstrate

| Experiment | What was tested | Result |
|---|---|---|
| E1 — Vanilla baseline | MARL controller disabled, vanilla skeleton AI | Zero MARL decisions; vanilla skeleton behavior observed |
| E2 — Single agent (recovered) | Controller enabled, recovered policy | Infrastructure functional; policy produces HOLD-only by schema gate design |
| E3 — Two skeletons (recovered) | Two independent controller states | Each skeleton produces HOLD-only decisions independently; no UTD coordination |
| E5 — Shared-substrate observation | Two skeletons in same chunk, observe substrate | Substrate changes from Task D/ecological systems; no skeleton-originated contribution |
| E6 — Spatial separation | Skeletons in separate chunks then same chunk | Substrate differs by chunk; behavior change may correspond to substrate access differentiation |

### C. Causal claim categories (assigned outcomes per Section 9)

- `VANILLA_BASELINE_ESTABLISHED` ✓ — E1 confirms vanilla Minecraft skeleton baseline
- `MARL_SINGLE_AGENT_FUNCTIONAL` ✓ — E2 confirms infrastructure functional; policy limitation is by design (recovered schema mismatch)
- `MARL_MULTI_AGENT_FUNCTIONAL` — Not yet determined (E3 pending)
- `UTD_SUBSTRATE_SENSITIVITY_DEMONSTRATED` — Not established; substrate changes observed but from other UTD systems, not skeletons
- `UTD_MEDIATED_AGENT_COORDINATION_DEMONSTRATED` — **NOT ESTABLISHED** (critical finding)
- `UTD_MEDIATED_AGENT_COORDINATION_NOT_ESTABLISHED` ✓ — Critical finding: current code has no skeleton→substrate→skeleton pathway
- `BLOCKED` — Not applicable (no experiments were blocked by insurmountable defects, only by design)

## 3. Final causal determination

**The current MARL skeleton implementation does not establish UTD-mediated agent coordination.**

**Reason**: The skeleton controller reads the published ChunkTensionData substrate but does not produce any contribution that modifies it. Skeleton actions apply vanilla Minecraft controls only. Any substrate changes observed during experiments come from other UTD systems (primarily Task D's contribution/publication mechanism, ecological/ tension trace systems), not from skeleton activity.

**Therefore**: `UTD_MEDIATED_AGENT_COORDINATION_NOT_ESTABLISHED` is the correct causal outcome for Phase 8.

**What would be required to change this determination**: Adding a skeleton-originated contribution pathway to the substrate, which is explicitly prohibited by the "DO NOT MODIFY THE UTD IMPLEMENTATION" restriction.

## 2. Evidence locations

- `simulation_lab/marl_phase8_skeleton_live/results/causal_analysis.txt` (this detailed analysis)
- `simulation_lab/marl_phase8_skeleton_live/results/experiment_records/` (per-experiment records)
- `docs/marl_phase8_skeleton_live/PHASE8_CAUSAL_ANALYSIS.md`
