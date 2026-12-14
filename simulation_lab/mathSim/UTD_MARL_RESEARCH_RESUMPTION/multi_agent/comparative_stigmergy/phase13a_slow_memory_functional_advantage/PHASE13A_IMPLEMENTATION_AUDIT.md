# Phase 13A — Implementation Audit

**Scope:** establish exactly what was under test before running Phase 13A, and show that
Phase 13A reuses the frozen production substrate implementations without changing them.

Date: 2026-12-13. All paths are under
`multi_agent/comparative_stigmergy/` unless noted otherwise.

---

## 1. Frozen production sources

Verified byte-for-byte against `phase12a_execution/PHASE12A_EVIDENCE_MANIFEST.json`:

| Source | SHA-256 |
|---|---|
| `../../scripts/faithful_marl_env.py` | `e06d3878b7e03d0b5233545b6737306eeeaf28163b52da76d3e9be1e70377377` |
| `../../scripts/java_faithful_substrate.py` | `52bacdac6565ed5cb7e790915d20de50c4b8188365f56d109cd4505f87c3a9a5` |
| `../../scripts/phase8_stage3_env.py` | `6bb4f5f1a2dcb733d789cd4f4e31e8f86f163b9747859a87d597a99fd6dbaca7` |
| `../ma_env.py` | `334dfd09f45f052600d1b54790a72ea192971dada57af8c75346dc090098ead5` |
| `../../accelerated_backend/accelerated_substrate.py` | `3a6033ecc2ab4813dc9ffccaef22011a7e351f2dd6fc0c6e16e96a1c6e4aad13` |

`run_validation.py` rechecks these hashes at run time. All passed.

## 2. Existing comparative implementation (read-only)

### 2.1 Environment

`environment/comparative_environment.py` implements the validated Phase 12A Tier-1
common task:

- simultaneous movement, contested destinations stay;
- harvest from a per-cell resource field;
- substrate deposit on every resolved action;
- one substrate `evolve()` per step;
- neutral resource regeneration independent of substrate;
- `common_task_reward = survival + harvest-yield reward`;
- UTD-native reward and regen inhibition exist only in the separate Tier-2 and are **not**
  used in Phase 13A.

Phase 13A copies the step order into `phase13a_env.py` but replaces the task-level resource
field with per-cell capacity so depletion and regeneration can matter. The substrate
calls, movement, collision, action set, and common reward are unchanged in order and
meaning.

### 2.2 Substrate backends

| Backend | Implementation | Dynamics preserved |
|---|---|---|
| A1 | `models/virtual_pheromone.py`, `variant="A1_constant"` | deposition at harvest, diffusion + evaporation |
| A2 | same class, `variant="A2_quality"` | deposition scaled by yield / reference |
| B | `models/environmental_stigmergy.py` | T+ at harvest, T− at every occupied cell, diffusion + evaporation |
| C | `models/utd_adapter.py` over the frozen `integrate_step` kernel via `phase13a_env.FastUTDSubstrate` | all production UTD fields and update order |
| D | `models/no_substrate.py` | no state, no deposit, no evolve |

No backend source was edited. Phase 13A imports them directly.

For C, `phase13a_env.FastUTDSubstrate` subclasses the validated adapter. `AccelGrid.integrate`
spends most of its time mirroring all 13 fields into 1,024 Python `State` objects every step;
Phase 13A reads fields through `value`/`field_array`, so the subclass calls the same exported
`integrate_step` kernel on the same arrays and skips only that mirror. `run_validation.py`
drives this class and the stock `UTDSubstrate(backend="accelerated")` through 120 identical
random deposition/evolution steps and compares every field after every step. The parity check
passes with maximum absolute difference 0.0 (`fast_utd_kernel_parity` in
`results/validation.json`). No equation, coefficient, update order, or buffer swap changed.

### 2.3 Observation

Phase 12A's `environment/observation_adapter.py` provides a 32-dimensional CC observation
over five von-Neumann cells and a native mode whose dimension varies by backend. Phase 12B
established that the 32-dimensional CC layout is correctly masked and delivered, but that
several Phase 12A policies were substrate-blind by construction.

Phase 13A does not reuse those policies. It defines a new, larger common observation
(`phase13a_env.observe`) over a 5×5 window with:

- task resource fraction;
- exactly one scalar substrate trace per cell;
- per-agent last-visit age;
- mask, position, time.

The one-scalar-per-cell trace is a deliberate capacity control. UTD's A/M/D/B/S are all
preserved and measured, but only M is exposed to the policy, exactly as A exposes only P
and B exposes only T+. This prevents UTD from gaining a policy-visible dimensional
advantage.

### 2.4 Reward

The Phase 13A reward is the validated common task reward, with no substrate term:

```
reward_i(t) = 0.01 + 1.0 * yield_i(t)   if action_i(t) == HARVEST
              0.01                      otherwise
```

`run_validation.common_reward_identity` checks this per agent and per step for every
backend. No recovery, degradation, or field-derived term is present.

## 3. Phase 12A/12B evidence preserved

`run_validation.py` verifies:

- all 434 Phase 12A manifest entries (code, reports, results, logs, plots);
- all 27 Phase 12B manifest entries;
- the Phase 12A comparative test suite (`tests/run_tests.py`, full 300-step parity gate).

All passed. No Phase 12A or 12B file was written by Phase 13A.

## 4. Phase 12B findings carried into the design

1. Fixed heuristics without substrate use cannot test substrate function. Phase 13A's
   policies were checked for action sensitivity to intact vs zeroed substrate observations.
2. `substrate_ascent`'s all-zero bootstrap deadlock is not repeated: P1–P4 include a
   resource bootstrap and an explicit exploration fallback.
3. B's `T+ − T−` scalar collapse is not repeated: B exposes T+ directly as its trace.
4. UTD memory forms after a latency of roughly 60 steps of repeated deposition. The
   experiment measures formation latency rather than assuming memory exists from t=0.
5. UTD's Tier-2 recovery reward is ~99.8% self-generated, so it is excluded. Functional
   advantage must come through common-task decisions, not recovery reward.
6. The Phase 12B diagnostic demonstrated that the apparatus can detect substrate-dependent
   trajectory and reward differences. Phase 13A therefore uses a common task with genuine
   resource scarcity rather than a uniform, effectively unlimited field.

## 5. Known limitations of the implementation

- The policy-visible trace is a scalar. This is fair across backends but does not expose
  the full five-field UTD state to the policy. UTD's other fields are analysed only in
  attribution. A positive result therefore supports the **memory channel**, not every UTD
  field.
- Resource capacity and regeneration are task-level constructions of Phase 13A. They are
  common to all backends and pre-registered, but they are not production UTD economics.
- The map set is deterministic given seed and environment; there is no stochastic
  within-episode resource disturbance beyond E3's pre-registered capacity schedule.
- Fixed policies are diagnostics, not learned optima. They can understate what a trained
  policy could exploit; they can also overstate a mechanism if a hand-coded rule happens
  to align with one backend. The ablation and kill tests are the guard against the latter.
- D+P4 uses the same observation interface and policy code as every substrate arm. It is a
  per-agent timestamp hash map, not a substrate.

## 6. Integrity statement

No production code, coefficient, reward equation, or historical result was modified.
Phase 13A is isolated under
`multi_agent/comparative_stigmergy/phase13a_slow_memory_functional_advantage/`.
