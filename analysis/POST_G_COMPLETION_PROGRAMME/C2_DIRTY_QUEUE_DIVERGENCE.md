# C2 — Numerical Divergence Measurement (Dirty-Candidate Integration vs Full-Scan)

**Workstream:** C (Bounded-work remediation), C2
**Specification:** `check.txt` §6 C2 and §2 OD-02 ("Staged Option C")
**Date:** 2026-11-21
**Execution mode:** Headless engineering measurement only. No Minecraft launch. Production
behaviour is **unchanged** — the full-scan path remains authoritative.

---

## 1. Purpose

OD-02 ("Staged Option C") states that no production replacement of the full-scan substrate
candidate set is permitted until the numerical divergence of the proposed dirty-candidate
integration is *quantified and explained*, and the owner has approved a tolerance. This report is
that quantification. It does **not** approve anything and does **not** invent a tolerance.

Two structural facts are established here (per OD-02 §2, investigation item 1):

- `[SRC]` `DirtyIntegrationQueue` already exists and is subscribed to `SubstrateMutationBoundary`.
- `[SRC]` production `ChunkTensionData.collectLoadedIntegrationCandidates(...)` still returns the
  full loaded substrate key set; the dirty queue is observability only
  (`DirtyIntegrationQueue` Javadoc, `ChunkTensionData` line 113–116).

## 2. Method

`[TEST]` Deterministic harness:
`simulation_lab/reference/java/com/utdmod/reference/dirty/DirtyQueueDivergenceHarness.java`,
run headlessly via `./gradlew runDirtyQueueDivergence`. It invokes the **production**
`ChunkTensionData.integrateAllSubstrateStates(...)` gather/apply epoch and the **production**
`collectLoadedIntegrationCandidates(...)`. The only adapter is a constructor-bypassed
`ServerWorld` supplying chunk-loaded membership. No server, client or world is started.

A 24×24 grid (576 chunks, all loaded) is seeded with an identical uniform field
(A=0.030, M=0.080, D=0.030, B=0.030, S=0.550) on every run. Both the reference and each candidate
variant receive the **same** perturbation schedule, the same tick clock and the same step count
(60 integration steps). Perturbations are injected through the production
`addInstantaneousImpulse(...)` entry point, which is also one of the real gameplay impulse paths.

Candidate-set definitions compared against the full-scan reference:

| Variant | Meaning |
|---------|---------|
| `FULL` | reference — every loaded substrate position (current production) |
| `DIRTY_EXT` | only positions that received an **external** mutation since the previous step |
| `DIRTY_R1` | `DIRTY_EXT` ∪ one-ring Moore neighbourhood (the OD-02 "dependency closure") |
| `DIRTY_R2` | `DIRTY_EXT` ∪ two-ring neighbourhood |

External mutations are modelled explicitly as the impuse-bearing positions, because a headless
adapter has no gameplay event source (the same PARTIAL labelling used by `ProductionOracle`). The
integration's own apply-writes are deliberately **excluded** from the dirty feed — otherwise, since
`applyIntegratedSubstrateState` re-enters the same boundary via `SubstrateMutationBoundary.replace`,
the set would re-dirty itself every step and could never bound work. This exclusion is the defining
property of any workable bounded scheduler and is stated here explicitly.

Scenarios: `sparse`, `dense`, `coupled`, `boundary`, `multi_region`, `dormant`, `repeated`.

Machine-readable output:

| File | Contents |
|------|----------|
| `analysis/POST_G_COMPLETION_PROGRAMME/data/dirty_divergence_timeseries.csv` | per scenario/variant/step/variable max/mean/RMS absolute error |
| `analysis/POST_G_COMPLETION_PROGRAMME/data/dirty_divergence_summary.csv` | final-step and accumulated per-variable error, diverged-chunk counts |
| `analysis/POST_G_COMPLETION_PROGRAMME/data/dirty_divergence_performance.csv` | candidate counts and wall time per scenario/variant |

## 3. Results

### 3.1 Divergence is pervasive and does not close with neighbourhood radius

`[TEST]` In every scenario and for every bounded variant, **all 576 comparable chunks diverge**
by the final step (`chunksDivergedFinal = 576` of 576 in the summary CSV; three `transport` rows
show 525–551 because transport is exactly zero on untouched chunks in both runs).

`[TEST]` Widening the dependency closure does **not** reduce the divergence materially. Final-step
maximum absolute error for Activation:

| Scenario | DIRTY_EXT | DIRTY_R1 | DIRTY_R2 |
|----------|-----------|----------|----------|
| sparse | 3.683e-2 | 3.683e-2 | 3.683e-2 |
| coupled | 3.881e-2 | 3.881e-2 | 3.881e-2 |
| boundary | 4.522e-2 | 4.522e-2 | 4.522e-2 |
| repeated | 5.645e-2 | 5.576e-2 | 5.564e-2 |

`[INFER]` The reason is that the dominant error source is **not** spatial neighbour coupling at
all. It is that the dirty scheduler *freezes every chunk that did not receive an external event*,
while the full-scan reference continues to advance those chunks through their own decay/relaxation
terms (Activation relaxation, Memory/Depth ledgers, Baseline re-estimation). Adding neighbours to
the candidate set cannot recover a missing temporal evolution for the untouched majority.

### 3.2 Per-variable final-step and accumulated error (representative: `coupled`, DIRTY_EXT)

| Variable | final max abs | final mean abs | final RMS | accumulated trajectory deviation |
|----------|---------------|----------------|-----------|----------------------------------|
| activation | 3.881e-2 | 2.066e-2 | 2.097e-2 | 1.222e-2 |
| memory | 1.830e-3 | 1.828e-3 | 1.828e-3 | 9.152e-4 |
| depth | 2.668e-3 | 1.635e-3 | 1.641e-3 | 9.449e-4 |
| baseline | 3.905e-2 | 2.677e-2 | 2.685e-2 | 1.550e-2 |
| structuralResistance | 2.616e-4 | 4.456e-5 | 6.421e-5 | 2.219e-5 |
| transport | 3.055e-7 | 2.594e-8 | 7.067e-8 | 2.079e-7 |
| localTension | 1.724e-2 | 9.425e-3 | 9.545e-3 | 5.507e-3 |
| *(all variables)* | *(see CSV)* | | | |

`[INFER]` Relative error is large. Against the seeded field (A₀=0.030, B₀=0.030), the mean
absolute Activation error (≈2.07e-2) is ≈**69%** of the initial value, and the mean absolute
Baseline error (≈2.68e-2) is ≈**89%** of the initial value. Baseline is the worst because it is a
slow re-estimating aggregate: freezing it leaves it at its seeded value while the reference
re-estimates it from the evolving neighbourhood.

### 3.3 Material divergence cases and their causes

| Case | Observed | Cause |
|------|----------|-------|
| `dormant` — cluster perturbed at step 1, then left alone | Baseline final max abs 4.268e-2; Structural resistance final max abs 3.413e-4 | Post-perturbation relaxation of A/M/D/B is missing for every non-dirty chunk; the error persists instead of decaying (see §3.4). |
| `repeated` — same chunk hammered | Activation final max abs 5.645e-2 | Concentration effect: the dirty chunk is over-updated relative to its frozen neighbours, over-accumulating a stencil/transport difference. |
| `boundary` — impulses on grid edge | Baseline final max abs 3.021e-2 | Boundary chunks have fewer neighbours, so truncation of the stencil for the frozen interior is larger. |
| `dense` — most chunks perturbed | Activation final max abs 2.950e-2 | Even with most chunks in the dirty set, single-step dirty sets still miss the chunks that were perturbed in *earlier* steps and must keep decaying. |

`[INFER]` All cases share one root cause: **the substrate integrator's per-step update is a
function of the chunk's own previous state and its neighbourhood's previous state; the reference
advances it unconditionally, while the dirty scheduler advances it only on external events.** A
"dependency closure" answers *who is coupled*, but the missing evolution is a *when*, not a *who*.

### 3.4 Trajectory behaviour — does divergence grow, stabilise or decay?

`[TEST]` `accumulatedTrajectoryDeviation` (mean over steps of per-step mean absolute error) is of
the same order as the final-step mean error in every scenario (e.g. Activation: accumulated
1.22e-2 vs final 2.07e-2), and the max-over-all-steps equals the final-step max. The divergence
therefore **grows initially and then stabilises** at an O(initial-field-magnitude) plateau rather
than decaying to zero. It never approaches zero.

### 3.5 Performance comparison

`[TEST]` Candidate integrations per step (mean over 60 steps, 576-chunk fully-loaded grid):

| Scenario | FULL | DIRTY_EXT | DIRTY_R1 | DIRTY_R2 |
|----------|------|-----------|----------|----------|
| sparse | 576.0 | 0.05 | 0.45 | 1.25 |
| dense | 576.0 | 2.40 | 9.60 | 9.60 |
| coupled | 576.0 | 0.42 | 0.82 | 1.35 |
| boundary | 576.0 | 0.07 | 0.27 | 0.60 |
| multi_region | 576.0 | 0.83 | 1.63 | 2.70 |
| dormant | 576.0 | 0.42 | 0.82 | 1.35 |
| repeated | 576.0 | 0.25 | 2.25 | 6.25 |

`[TEST]` Wall time for the 60-step scenario run drops from ≈0.34–1.02 s (FULL) to ≈0.015–0.07 s
(bounded variants). The bounded candidate set is therefore a **genuine 100×–5000× reduction in
per-step integration work** — the performance motivation is real. The cost is the divergence in
§3.1–3.4.

## 4. Answers to the OD-02 investigation questions

1. **Does every chunk's update depend on neighbouring chunks?** `[SRC]` Yes.
   `computeNextSubstrateState` reads `SpatialStencil.fromChunkNeighbors`, `SubstrateTransport`,
   and `RegionalBaseline.mooreNeighborhoodTarget` from the frozen tick-start snapshot.
2. **Can the dependency graph identify all chunks to process when one changes?** `[INFER]` Only
   *spatially*. The closure identifies coupled chunks, but not the *temporal* obligation to keep
   advancing every loaded chunk each step.
3. **Can unchanged chunks retain their previous state?** `[TEST]` No — retaining state freezes the
   chunk's own decay/re-estimation and produces the divergence documented above.
4. **Do deferred updates alter the effective integration interval?** `[INFER]` Yes. A chunk
   integrated only on external events has an effective variable Δt; the epoch snapshot semantics
   assume a uniform 5-tick step.
5. **Does divergence grow, stabilise or decay?** `[TEST]` Grows then stabilises at an
   O(initial-field-magnitude) plateau; it does not decay (§3.4).

### 4.1 Structural note on the queue as currently wired

`[SRC]` The production `DirtyIntegrationQueue` is constructed subscribed to the same
`SubstrateMutationBoundary` that the integration apply-writes also pass through
(`applyIntegratedSubstrateState` → `SubstrateMutationBoundary.replace`). A naive "drain and
integrate the drained set" wiring would therefore re-mark every integrated chunk dirty on the same
step, so the drained set would converge to the last integrated set and would **not** bound per-step
work. Any bounded scheduler must separate *external* mutations (the true change signal) from the
integrator's own apply-writes. This is recorded as a design constraint for OD-02, not as a measured
number.

## 5. Recommendation for an OD-02 tolerance

`[INFER]` A tolerance **cannot be recommended from this measurement alone, and none is invented
here.** The measured envelope (mean absolute Activation error ≈2e-2, mean absolute Baseline error
≈2.7e-2, ≈70–90% relative to the seeded field) is far outside anything that would preserve the
qualitative regimes OD-02 cares about (bistability, hysteresis, regional differentiation,
ecological succession): a uniform field would be held near its seed while the reference relaxes it.

Two defensible dispositions, both requiring owner judgement:

- **Option 1 (recommended default): keep the full-scan path.** Exact equivalence is not achievable
  by dirty-only scheduling, so OD-02's "if exact equivalence is achievable, it must be preserved"
  clause points at retaining the reference until a different bounded design is proposed.
- **Option 2: define a materially different bounded design.** A design that *does* keep every
  loaded chunk advancing each step while still bounding work (e.g. a fixed-size rotating **slice**
  of the full candidate set, each chunk integrated on a bounded schedule) is not evaluated here
  and would need its own measurement. That is a new engineering proposal, not a tolerance.

No production change is made in this session. The full-scan reference is preserved.

## 6. Evidence tags

- `[SRC]` full-scan candidate collection and epoch commit are production code, unchanged.
- `[TEST]` all divergence and performance numbers are from `runDirtyQueueDivergence` on this tree.
- `[INFER]` root-cause and dependency analyses.
- `[RUNTIME-UNVERIFIED]` none of this is live in-game validation; it is a headless reference
  measurement.
