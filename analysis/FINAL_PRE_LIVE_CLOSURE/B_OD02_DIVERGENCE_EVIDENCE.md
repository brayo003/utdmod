# B — OD-02 divergence evidence (dirty-candidate integration vs full-scan)

Programme: POST_G_COMPLETION_PROGRAMME — Final Engineering Closure
Workstream: B (check.txt §8, B2/B3)
Evidence directory: `analysis/FINAL_PRE_LIVE_CLOSURE/`
Tag discipline: `[SRC]` · `[TEST]` · `[MEASURED]` · `[INFER]` · `[BLOCKED]` · `[RUNTIME-UNVERIFIED]`.

This document fulfils check.txt §8 B3 (`B_OD02_DIVERGENCE_EVIDENCE.md`). It **does not approve
anything** and **does not invent a tolerance**.

---

## 1. Exact experimental setup

`[SRC]` Deterministic headless harness
`simulation_lab/reference/java/com/utdmod/reference/dirty/DirtyQueueDivergenceHarness.java`,
run via `./gradlew runDirtyQueueDivergence`. It invokes the **production**
`ChunkTensionData.integrateAllSubstrateStates(...)` gather/apply epoch and the **production**
`ChunkTensionData.collectLoadedIntegrationCandidates(...)`. The only adapter is a
constructor-bypassed `ServerWorld` supplying chunk-loaded membership; no server, client or world
is started.

| Parameter | Value |
| --- | --- |
| Grid | 24×24 = 576 chunks, all loaded |
| Seed field (uniform) | A=0.030, M=0.080, D=0.030, B=0.030, S=0.550 |
| Steps | 60 integration steps (tick 5·step) |
| Perturbations | injected through production `addInstantaneousImpulse(...)` |
| Scenarios | `sparse`, `dense`, `coupled`, `boundary`, `multi_region`, `dormant`, `repeated` |
| Compared variables | activation, memory, depth, baseline, structuralResistance, transport, localTension |

Candidate-set variants (all receive identical inputs/timing):

| Variant | Candidate definition |
| --- | --- |
| `FULL` | every loaded substrate position (current production reference) |
| `DIRTY_EXT` | positions that received an **external** mutation since the previous step |
| `DIRTY_R1` | `DIRTY_EXT` ∪ one-ring Moore neighbourhood |
| `DIRTY_R2` | `DIRTY_EXT` ∪ two-ring neighbourhood |

The integrator's own apply-writes are deliberately excluded from the dirty feed; otherwise, since
`applyIntegratedSubstrateState` re-enters the boundary via `SubstrateMutationBoundary.replace`, the
set would re-dirty itself every step and could never bound work. `[SRC]`

Machine-readable output:
- `analysis/POST_G_COMPLETION_PROGRAMME/data/dirty_divergence_summary.csv`
- `analysis/POST_G_COMPLETION_PROGRAMME/data/dirty_divergence_timeseries.csv`
- `analysis/POST_G_COMPLETION_PROGRAMME/data/dirty_divergence_performance.csv`

The prior programme's analysis of this same data is preserved at
`analysis/POST_G_COMPLETION_PROGRAMME/C2_DIRTY_QUEUE_DIVERGENCE.md`; this document re-states the
findings under the FINAL_PRE_LIVE_CLOSURE evidence directory and draws the OD-02 disposition.

---

## 2. Baseline and candidate outputs

`[TEST]` Reference (`FULL`) and each bounded variant share identical initial conditions,
perturbation schedules, tick clock and step count. The raw per-step differences are in
`dirty_divergence_timeseries.csv`; final-step and accumulated differences are in
`dirty_divergence_summary.csv`.

---

## 3. Numerical differences

### 3.1 Divergence is pervasive

`[TEST]` Every scenario and every bounded variant diverges on **all 576 comparable chunks** by the
final step (`chunksDivergedFinal = 576` in `dirty_divergence_summary.csv`; three `transport` rows
show 525–551 because transport is exactly zero on untouched chunks in both runs).

### 3.2 Final-step maximum absolute error (Activation)

| Scenario | DIRTY_EXT | DIRTY_R1 | DIRTY_R2 |
| --- | --- | --- | --- |
| sparse | 3.683e-2 | 3.683e-2 | 3.683e-2 |
| dense | 2.950e-2 | 2.950e-2 | 2.950e-2 |
| coupled | 3.881e-2 | 3.881e-2 | 3.881e-2 |
| boundary | 4.522e-2 | 4.522e-2 | 4.522e-2 |
| multi_region | 3.647e-2 | 3.647e-2 | 3.647e-2 |
| dormant | 4.114e-2 | 4.114e-2 | 4.114e-2 |
| repeated | 5.645e-2 | 5.576e-2 | 5.564e-2 |

### 3.3 Per-variable final-step error (representative: `coupled`, DIRTY_EXT)

| Variable | final max abs | final mean abs | final RMS | accumulated trajectory deviation |
| --- | --- | --- | --- | --- |
| activation | 3.881e-2 | 2.066e-2 | 2.097e-2 | 1.222e-2 |
| memory | 1.830e-3 | 1.828e-3 | 1.828e-3 | 9.152e-4 |
| depth | 2.668e-3 | 1.635e-3 | 1.641e-3 | 9.449e-4 |
| baseline | 3.905e-2 | 2.677e-2 | 2.685e-2 | 1.550e-2 |
| structuralResistance | 2.616e-4 | 4.456e-5 | 6.421e-5 | 2.219e-5 |
| transport | 3.055e-7 | 2.594e-8 | 7.067e-8 | 2.079e-7 |
| localTension | 1.724e-2 | 9.425e-3 | 9.545e-3 | 5.507e-3 |

`[INFER]` Relative error is large: against the seeded field (A₀=0.030, B₀=0.030) the mean absolute
Activation error (≈2.07e-2) is ≈**69%** of the initial value; the mean absolute Baseline error
(≈2.68e-2) is ≈**89%** of the initial value.

---

## 4. Worst-case differences

`[TEST]` Worst final-step absolute error across all scenarios/variants:
- activation: `repeated` DIRTY_EXT = **5.645e-2**
- baseline: `dormant` DIRTY_EXT = **4.268e-2**
- structuralResistance: `boundary`/`dormant` DIRTY_EXT = **3.413e-4**
- localTension: `repeated` DIRTY_EXT = **2.330e-2**

`[TEST]` `maxAbsAllSteps` equals the final-step max in every row: the worst error is reached at the
end, not transiently.

---

## 5. Spatially localized differences

`[TEST]` Divergence is not localized. Widening the dependency closure does **not** reduce it
materially:
- `coupled`, activation: EXT/R1/R2 all 3.881e-2.
- `repeated`, activation: EXT 5.645e-2 → R2 5.564e-2 (≈1.4% reduction for a 2-ring cost).
- `boundary`, baseline: 3.021e-2 with impulses only on 4 edge chunks.

`[INFER]` Root cause is **temporal, not spatial**: the dirty scheduler freezes every chunk that
did not receive an external event, while the full-scan reference keeps advancing those chunks
through their own decay/relaxation and re-estimation terms. Adding neighbours answers *who is
coupled*, not the missing *when* (the obligation to keep advancing every loaded chunk each step).

---

## 6. Does divergence accumulate over time?

`[TEST]` `accumulatedTrajectoryDeviation` (mean over steps of per-step mean absolute error) is of
the same order as the final-step mean error (e.g. activation accumulated 1.22e-2 vs final 2.07e-2),
and `maxAbsAllSteps` equals the final-step max. Divergence **grows initially then stabilises** at
an O(initial-field-magnitude) plateau; it does **not** decay toward zero. `[TEST]`

---

## 7. Do differences affect region or ecology transitions?

`[INFER]` The measured envelope (mean absolute Activation error ≈2e-2, Baseline ≈2.7e-2, i.e.
≈70–90% of the seeded field) is far outside anything that would preserve the qualitative regimes
OD-02 cares about (bistability, hysteresis, regional differentiation, ecological succession): a
uniform field would be held near its seed while the reference relaxes it, so region mean/baseline
statistics and downstream succession/actuator decisions would be computed from a materially
different field.

`[RUNTIME-UNVERIFIED]` No live in-game run measured region/ecology transition counts under the
dirty scheduler; the region/ecology impact is inferred from the field-level divergence, not
measured. This is a genuine evidence gap and is recorded as such.

---

## 8. Proposed tolerance and justification

`[INFER]` **No tolerance is proposed here.** From this measurement alone a defensible tolerance
cannot be recommended: the divergence is pervasive, does not close with neighbourhood radius, and
does not decay. Two dispositions, both requiring owner judgement:

- **Option 1 (default): keep the full-scan path.** Exact equivalence is not achievable by
  dirty-only scheduling; OD-02's "if exact equivalence is achievable, it must be preserved" clause
  points at retaining the reference until a materially different bounded design is proposed.
- **Option 2: define a materially different bounded design.** A design that keeps every loaded
  chunk advancing each step while still bounding work (e.g. a fixed-size rotating **slice** of the
  full candidate set, each chunk integrated on a bounded schedule) is **not** evaluated here and
  would need its own measurement. That is a new engineering proposal, not a tolerance.

**If the results are not equivalent, explain precisely why:** they are not equivalent. The dirty
candidate set omits the per-step self-evolution of chunks that received no external mutation; the
production integrator's update is a function of the chunk's own previous state and its
neighbourhood's previous state and is applied **unconditionally** to every loaded chunk each step.
Deferring that update changes the effective integration interval for those chunks, so a retained
state is not a neutral optimisation. `[SRC]`/`[INFER]`

---

## 9. Performance context (why the question is asked)

`[TEST]` Candidate integrations per step (mean over 60 steps, 576-chunk fully-loaded grid) and wall
time per scenario:

| Scenario | FULL mean | DIRTY_EXT mean | FULL wall (ms) | DIRTY_EXT wall (ms) |
| --- | --- | --- | --- | --- |
| sparse | 576.0 | 0.05 | 1834 | 52 |
| dense | 576.0 | 2.40 | 622 | 36 |
| coupled | 576.0 | 0.42 | 816 | 25 |
| boundary | 576.0 | 0.07 | 614 | 36 |
| multi_region | 576.0 | 0.83 | 733 | 25 |
| dormant | 576.0 | 0.42 | 398 | 25 |
| repeated | 576.0 | 0.25 | 383 | 15 |

`[TEST]` The bounded candidate set is a genuine 100×–5000× reduction in per-step integration work.
The performance motivation is real; the cost is the divergence in §3–§6.

---

## 10. Disposition

`[BLOCKED]` OD-02 (divergence tolerance) remains **unresolved**. Production integration stays on
the full-scan reference. See `B_OD02_APPROVAL_RECORD.md` for the approval state and
`B_DIRTY_INTEGRATION_IMPLEMENTATION.md` for the (unapplied) wiring.
