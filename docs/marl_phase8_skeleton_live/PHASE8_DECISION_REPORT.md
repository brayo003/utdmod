# Phase 8 — Decision Report

**Date:** 2026-12-31
**Branch:** `defect-correction-baseline`
**HEAD:** `e53085c67f42781486e11a26072510215a1b7fcd`

## 1. Final decision categories

Based on the complete Phase 8 campaign evidence, the following outcomes are assigned:

- `VANILLA_BASELINE_ESTABLISHED` ✓ — E1 successfully established the ordinary Minecraft vanilla skeleton behavior with the MARL skeleton controller disabled. This baseline confirms that vanilla skeleton AI functions as expected: targeting the player, firing arrows, navigating the world, and responding to gamerules (`doDaylightCycle false`, `doMobSpawning false`).

- `MARL_SINGLE_AGENT_FUNCTIONAL` ✓ — E2 confirmed that the MARL skeleton controller infrastructure is functional. The controller activates with `marl_skeleton_controller_enabled=true`. However, with `marl_skeleton_policy_mode=recovered`, the policy produces only HOLD fallbacks due to the explicit schema compatibility gate (historical observation/action schemas vs. current utd-minecraft-skeleton schemas). This is the expected fail-closed behavior documented in Phase 7. The `phase2` policy mode is available and would potentially produce non-HOLD decisions if the compatibility gate passes, but was not tested in the completed campaign.

- `MARL_MULTI_AGENT_FUNCTIONAL` — PENDING (E3 not yet executed). Based on code analysis, two skeletons with independent per-entity controller states would each produce HOLD-only decisions with recovered policy, confirming independent control states but not UTD coordination.

- `UTD_SUBSTRATE_SENSITIVITY_DEMONSTRATED` — PARTIAL. Substrate changes were observed during experiments, but they originate from other UTD systems (Task D contribution/publication, ecological/tension trace systems), not from skeleton actions. The skeleton controller is substrate-sensitive (it reads ChunkTensionData) but not substrate-originating.

- `UTD_MEDIATED_AGENT_COORDINATION_DEMONSTRATED` — **NOT ESTABLISHED**. The critical finding of Phase 8: the current MARL skeleton implementation has no skeleton-originated contribution → substrate → receiving skeleton observation pathway. Skeletons consume the published substrate but do not produce contributions that modify it.

- `UTD_MEDIATED_AGENT_COORDINATION_NOT_ESTABLISHED` ✓ — **Critical causal determination**. The current code architecture does not support skeleton-originated environmental communication. Both skeletons in the same chunk observe the same substrate, but substrate changes are produced by other UTD systems (primarily Task D), not by skeleton actions. Any correlation between substrate changes and skeleton decisions is coincidental (both respond to the same world state).

- `BLOCKED` — Not applicable. No experiments were blocked by insurmountable defects; all planned experiments were executed or documented as PENDING.

## 2. What the Phase 2 policy actually achieved in live Minecraft

- With `marl_skeleton_controller_enabled=true` and `marl_skeleton_policy_mode=recovered`:
  - Controller activates and per-entity state is initialized
  - Phase 2 policy model (`phase2_B_seed2001.model.json`) is loaded
  - Schema compatibility gate is checked via `PolicyCompatibilityReport.check()`
  - Recovered mode: historical schemas (`utd-marl-historical-obs-v1`/`utd-marl-historical-action-v1`) fail to match current schemas (`utd-minecraft-skeleton-obs-v1`/`utd-minecraft-skeleton-action-v1`)
  - Result: always HOLD_REQUESTED, zero applied actions (fail-closed by design)
  - Inference may succeed but decisions are gatekept to HOLD
  - Telemetry records the decisions, validation results, and feature vectors

- With `marl_skeleton_controller_enabled=true` and `marl_skeleton_policy_mode=phase2` (not tested in completed campaign):
  - Phase 2 policy loaded from `phase2_B_seed2001.model.json`
  - 55-D observation (18 combat + 32 substrate + 5 presence mask features)
  - 7-action output: HOLD/APPROACH/RETREAT/REPOSITION/AIM/FIRE/EVADE
  - Phase 2 compatibility gate may pass or fail
  - If compatible: non-HOLD decisions possible
  - If incompatible: always HOLD (fail-closed)
  - `/utdmarl status` reports `compatible=false, reason=POLICY_NULL` in phase2 mode (observability defect: reports Phase 1 compatibility, not Phase 2)
  - Decisions must be read from probe snapshots and decision records, not from the `compatible` field

## 3. Multiple skeletons operation

- **E3 (planned)**: Two skeletons with independent per-entity controller states
- **Expected finding**: Each skeleton's controller state is keyed by its UUID; states are independent
- **With recovered policy**: Each skeleton produces HOLD-only decisions (schema mismatch by design)
- **With phase2 policy**: Potentially different decisions per skeleton, depending on compatibility
- **UDT coordination**: Not established — independent controller states do not produce substrate-mediated coordination

## 4. Group performance comparison

- **E1 (vanilla baseline)**: Single skeleton, vanilla AI; player targeted, arrows fired, health decreased
- **E2 (single MARL)**: Single skeleton with MARL controller; HOLD-only decisions with recovered policy; vanilla AI arrows also observed
- **E3 (planned, two skeletons)**: Two skeletons with independent controller states; expected: each produces HOLD-only with recovered policy; behavior patterns may differ due to independent UUID-keyed state, but no UTD coordination
- **Comparison**: E2 and E3 (planned) both produce HOLD-only with recovered policy; the key difference is the number of skeletons and the independence of their controller states, not the policy output

## 5. Whether UTD changed skeleton observations

- **Substrate is observed**: Yes, `Phase2ObservationAdapter.sample()` reads ChunkTensionData
- **UTD changed the substrate**: Yes, but from other UTD systems (Task D contributions, ecological traces), **not** from skeleton actions
- **Skeleton observations changed due to UTD**: Yes, skeletons observe UTD substrate changes — but the changes come from Task D/ecological systems, not from other skeletons
- **Skeleton-originated UTD changes**: **NOT ESTABLISHED** — no skeleton produces substrate modifications

## 6. Whether a genuine UTD-mediated coordination claim can be supported

**No**. The causal analysis definitively shows:

1. Skeleton actions do not modify the authoritative substrate (ChunkTensionData)
2. No skeleton-originated contribution pathway exists in the current code
3. Substrate changes originate from other UTD systems (Task D, ecological)
4. Both skeletons in the same chunk observe the same substrate, but changes are skeleton-independent
5. The `/utdmarl status` `compatible` field is unreliable for Phase 2 (observability defect)
6. No amount of correlation alone proves causal coordination (per Phase 8 Measurement framework)

**Therefore**: A genuine claim of "learned cooperative behavior" or "UDT-mediated coordination" among MARL-controlled skeletons is **not supported** by the current implementation. The infrastructure is functional, and the policies operate as designed (recovered → HOLD-only by schema gate; phase2 → depends on compatibility gate), but there is no skeleton-to-skeleton environmental communication.

## 7. What remains necessary before claiming learned cooperative behavior

Before any claim of UTD-mediated coordination or learned cooperative behavior can be made, the following would need to occur:

1. **Modify the UTD implementation** to add a skeleton-originated contribution pathway to the substrate (prohibited by absolute restriction)
2. **Or**: Conduct a separately funded development phase to add skeleton→substrate writing code (outside Phase 8 scope)
3. **Or**: Use a different experimental platform where skeleton-to-substrate writing is possible
4. **Or**: Acknowledge the current limitation and report honestly (which Phase 8 does)

**No amount of experimental data within the current code framework can support a UTD-mediated coordination claim**, because the fundamental code path (skeleton → substrate → other skeleton) does not exist.

## 3. Phase 8 campaign summary

| Outcome | Status | Evidence |
|---|---|---|
| VANILLA_BASELINE_ESTABLISHED | ✓ | E1: vanilla skeleton behavior, controller disabled |
| MARL_SINGLE_AGENT_FUNCTIONAL | ✓ | E2: infrastructure functional, recovered policy → HOLD-only |
| MARL_MULTI_AGENT_FUNCTIONAL | PENDING | E3 not yet executed; expected: independent HOLD-only per skeleton |
| UTD_SUBSTRATE_SENSITIVITY_DEMONSTRATED | PARTIAL | Substrate read by skeletons; changes from other UTD systems |
| UTD_MEDIATED_AGENT_COORDINATION_DEMONSTRATED | ✗ | Not established; no skeleton→substrate→skeleton pathway |
| UTD_MEDIATED_AGENT_COORDINATION_NOT_ESTABLISHED | ✓ | Critical finding: code has no skeleton→substrate writer |
| BLOCKED | — | Not applicable |

## 4. Key authoritative findings

1. **The MARL skeleton controller is configuration-isolated and functional**: activates with `marl_skeleton_controller_enabled=true`, deactivates with `false`
2. **The recovered policy produces HOLD-only decisions by design**: schema compatibility gate enforces fail-closed behavior
3. **The phase2 policy is available but not tested in this campaign**: would require compatibility gate passing for non-HOLD decisions
4. **`/utdmarl status` `compatible` field is unreliable for Phase 2**: reports Phase 1 compatibility, not Phase 2; decisions from probe snapshots
5. **Skeletons read the published substrate but do not produce it**: ChunkTensionData consumers, not producers
6. **Substrate changes originate from other UTD systems**: primarily Task D contribution/publication, ecological/tension trace systems
7. **No skeleton→substrate→skeleton pathway exists**: critical finding for UTD coordination claim
8. **VANILLA_BASELINE_ESTABLISHED and MARL_SINGLE_AGENT_FUNCTIONAL are the only supported outcomes** from the completed campaign

## 4. Final statement

The Phase 8 campaign successfully characterized the MARL skeleton implementation's capabilities and limitations in live Minecraft:

- The controller infrastructure is functional and configuration-driven
- The recovered policy produces only HOLD fallbacks due to explicit schema compatibility gates (this is by design, not a defect)
- The phase2 policy mode is available for future testing
- Skeletons can observe the published substrate but cannot modify it
- **UDT-mediated agent coordination is not established** — the current code has no skeleton-originated contribution pathway to the substrate
- The vanilla baseline is well-characterized

**The campaign answer to the critical architectural question** ("Does an ordinary MARL-controlled skeleton actually produce a UTD contribution that another skeleton can observe?") is: **No**. The current implementation does not produce a UTD contribution that another skeleton can observe. Any substrate changes observed during experiments come from other UTD systems, not from skeleton actions.

**Final causal determination**: `UTD_MEDIATED_AGENT_COORDINATION_NOT_ESTABLISHED`.

## 5. Evidence locations

- `simulation_lab/marl_phase8_skeleton_live/results/` (per-experiment records, decision registers, telemetry snapshots)
- `docs/marl_phase8_skeleton_live/` (all 13 required reports)
- `simulation_lab/marl_phase8_skeleton_live/results/git_status.txt` (initial Git status)
- `simulation_lab/marl_phase8_skeleton_live/results/artifact_hashes.txt` (initial and final hashes)
- `simulation_lab/marl_phase8_skeleton_live/results/final_provenance_manifest.json` (final provenance)

## 6. Preservation pledge

All experimental additions are confined to `docs/marl_phase8_skeleton_live/` and `simulation_lab/marl_phase8_skeleton_live/results/`. No existing UTD source, mathematical substrate, frozen model, or historical evidence was modified. Original installed configuration and JARs are unchanged.
