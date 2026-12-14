# Phase 12C Stage 2 — implementation plan

Written before any Stage 2 episode was executed. This file is the plan. It does not change production code.

## What is reused, unchanged

- Frozen environment: `p12_common.make_env` → `sce_env.make_sce_env` (`BASELINE`). Same path as Phase 12 and the Stage 1 shared-recovery check.
- Movement rule: simultaneous contested-destination resolution inside `SCEnv.step`. The harness observes it and checks a replica of that rule against `env.pos`. It does not replace it.
- Reward: `env.last_records` is authoritative (`harvest`, `recovery`, `survival`, `degradation`, `total`, `M_here`, `A_here`, `recovery_eligible`).
- Phase 12A decision rules: `p12a_common.action_toward_resource` and `action_toward_signal`, called on production resource and memory in von-Neumann order.
- Phase 13A decision rules: `phase13a_policies.p2_depletion_aware` and `p4_memory_revisitation`, called on an observation built with the published layout (`WINDOW_OFFSETS`, `TRACE_SAT["C"]`, `AGE_CAP`, `HORIZON`). The substrate underneath is the production SCE grid, not the Phase 13A comparative backend. These episodes are labeled as published decision rules on production fields.
- Deposition suppression: the existing `suppress_agents` switch, used only as a matched control. Equations are not edited.
- Resource layouts `uniform`, `center_patch`, `scarce_patch`, `two_patches` match `p12a_common.set_resource_field`. `wide_patch` (7×7) and `bottleneck` (single center cell) are new initial conditions only.

## What is created

- `stage2_harness.py` — instrumented runner, geometries, policies, schedules, dwell accounting.
- `run_stage2.py` — validation, smoke, full matrix, report, manifest, summary.
- `results/` — raw `.npz` trajectories, episode JSON, the three required deliverables.

No file under Phase 12, 12A, 12B, 12C Stage 1, or 13A is written.

## What is not done

No production equation, coefficient, reward, observation-adapter, or movement-rule edit. No PPO. No forced same-cell reset. Corridor head-on approach is one labeled movement-limitation episode, not a sharing result.

## Measurement

Primary quantity is combined deposition on one cell (count, longest consecutive run, visits, gaps, M at visit end, M at the other agent's arrival, M during eligible recovery). Adjacent recovery reads M at the deposition cell and at the resting cell separately. Sender and receiver rewards stay separate. `sharing_gain` is computed only against a same-action suppress control. `net_advantage` against a same-start independent-harvest schedule is reported as a behavioral comparison.
