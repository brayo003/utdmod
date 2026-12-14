# Phase 13A — Validation Report

**Result: all pre-run fairness and integrity checks passed.** Machine-readable evidence:
`results/validation.json`; console log: `validation_console.log`.

Run date: 2026-12-13, before the main fixed-policy run.

---

## 1. Checks and outcomes

| Check | Result | Evidence |
|---|---|---|
| Frozen production sources unchanged | **PASS** | five SHA-256 hashes match Phase 12A manifest |
| Phase 12A evidence manifest intact | **PASS** | 434/434 files match |
| Phase 12B evidence manifest intact | **PASS** | 27/27 files match |
| Phase 12A test suite | **PASS** | full `tests/run_tests.py` (including 300-step UTD parity) |
| Paired initial conditions | **PASS** | identical capacity maps across all backends for every E/seed; total = 120.0 |
| Fixed-action task parity | **PASS** | max resource diff 0.0; max reward diff 0.0 across A1/A2/B/C/D |
| Observation dimension and mask | **PASS** | 79 dimensions for all; D mask 0, others 1; all finite |
| Policies use substrate observations | **PASS** | see §3 |
| Common reward identity | **PASS** | 0 violations per agent-step in every backend |
| Independent substrate state | **PASS** | separate instances; non-constant A and C fields |
| Fast UTD kernel parity | **PASS** | 120 identical steps; all 13 fields bit-identical (max abs diff 0.0) |
| No production/historical modification | **PASS** | hashes above; Phase 13A files only |

## 2. Fairness details

### 2.1 The task cannot see the substrate

The fixed-action parity test drives all five backends with the same 240-step action stream.
Resource arrays, per-step yields, and per-step rewards are bit-identical. This is a strong
check that no substrate field leaks into movement, harvest, regeneration, collision, or
reward. Only the observations differ.

### 2.2 Paired maps

For every E1–E4 and every seed 13001–13012, the initial capacity array is identical across
backends and sums to 120.0. Starting positions are fixed and paired. The same seed is used
for every backend within a comparison.

### 2.3 Observation interface

All backends return exactly `OBS_DIM = 79` floats. The trace mask is 1 for A1/A2/B/C and 0
for D. Out-of-bounds cells are explicit zeros for resource/trace and 1.0 for age. There is
no silent padding or variable-width vector.

### 2.4 Reward

For every backend, every agent, every step in the check:

```
reward == 0.01 + (yield if action == HARVEST else 0.0)
```

There is no substrate term. UTD recovery/degradation rewards are not present.

### 2.5 Fast C path

`FastUTDSubstrate` calls the frozen `accelerated_substrate.integrate_step` kernel and skips
only `AccelGrid`'s per-step Python `State` mirror. The validation drives it and the stock
accelerated adapter through 120 identical random deposit/evolve steps, comparing all 13
stored fields after every step and the read paths used by the environment. The maximum
absolute difference is exactly 0.0 and there are no mismatched field-steps. This class
changes no production equation or coefficient.

## 3. Substrate-use audit

The check compares actions under intact vs zeroed substrate observations for all 4
substrate backends × 4 policies over 180 steps. Results (action differences, both agents,
180 steps) are in `results/validation.json`.

- Every policy changes actions on at least one substrate backend.
- Every substrate backend changes actions under at least one policy.
- A1/A2/B respond under every policy.
- C responds under P2 (73), P3 (79), and P4 (25).
- C + P1 shows **zero** differences in this 180-step check because UTD memory has not
  formed under that policy in this window. This is not a substrate-blind policy: the same
  P1 code responds strongly to A/B trace. It is a genuine UTD memory-formation-latency
  result, measured separately in the attribution stage. Requiring a non-zero difference in
  every matrix cell would misclassify that mechanism result as an interface defect.

The interpretation is therefore: the **policy code is substrate-sensitive**; whether a
particular backend supplies usable memory at a particular time is an empirical outcome.

## 4. Historical evidence preservation

- Phase 12A: 434 files, hashes unchanged.
- Phase 12B: 27 files, hashes unchanged.
- Full Phase 12A test suite passes after Phase 13A code was added.
- No Phase 12A/12B file is written by Phase 13A.

## 5. Residual risks

1. The policies are hand-coded diagnostics. Their parameters were fixed before the main
   run, but they are still a small, chosen set. Results are conditional on this policy
   family.
2. The policy-visible substrate is one scalar per cell. A positive result supports the
   memory channel, not every UTD field.
3. The E3 dynamic schedule is deterministic and pre-registered; it is not a stochastic
   disturbance process.
4. Twelve seeds give limited power for small effects. The practical-significance rule and
   confidence intervals are used instead of significance alone.
5. No PPO training is performed, so no claim is made about learned policies.
