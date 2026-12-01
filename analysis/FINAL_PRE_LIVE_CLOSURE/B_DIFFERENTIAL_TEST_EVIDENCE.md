# B — Dirty-candidate integration: differential test evidence

Programme: POST_G_COMPLETION_PROGRAMME — Final Engineering Closure
Workstream: B (check.txt §8 B2, B5)
Companion documents: `B_OD02_DIVERGENCE_EVIDENCE.md`, `B_OD02_APPROVAL_RECORD.md`,
`B_DIRTY_INTEGRATION_IMPLEMENTATION.md`
Tag discipline: `[SRC]` · `[TEST]` · `[MEASURED]` · `[BLOCKED]` · `[RUNTIME-UNVERIFIED]`.

---

## 1. Differential harness (B2)

`[SRC]` `simulation_lab/reference/java/com/utdmod/reference/dirty/DirtyQueueDivergenceHarness.java`,
run via `./gradlew runDirtyQueueDivergence`. It compares the production `FULL` full-scan candidate
set against three bounded variants (`DIRTY_EXT`, `DIRTY_R1`, `DIRTY_R2`) on identical initial
conditions, perturbations and timing (24×24 loaded grid, 60 steps; §1 of
`B_OD02_DIVERGENCE_EVIDENCE.md`).

### 1.1 B2 required measurements → evidence

| B2 measurement (check.txt §8 B2) | Where measured | Result |
| --- | --- | --- |
| Candidate-set divergence | `dirty_divergence_performance.csv` (mean candidates/step) | FULL 576.0/step vs DIRTY_EXT 0.05–2.40/step `[MEASURED]` |
| Missed updates | `chunksDivergedFinal` in `dirty_divergence_summary.csv` | 576/576 chunks diverge `[MEASURED]` |
| Extra updates | `repeated` variant over-accumulation (final max abs 5.645e-2) | present `[MEASURED]` |
| Tension differences | `localTension` rows | mean abs ≈9.5e-3 (coupled) `[MEASURED]` |
| Memory differences | `memory` rows | mean abs ≈1.83e-3 `[MEASURED]` |
| Depth differences | `depth` rows | mean abs ≈1.64e-3 `[MEASURED]` |
| Transport differences | `transport` rows | mean abs ≈2.6e-8 (small; zero on untouched chunks) `[MEASURED]` |
| Neighbour-diffusion differences | `dirty_divergence_timeseries.csv` per-step; R1/R2 closure table | no material reduction with larger ring `[MEASURED]` |
| Region and ecological consequences | — | `[RUNTIME-UNVERIFIED]` — not measured live; inferred from field-level divergence |
| Deterministic replay differences | identical inputs re-run | deterministic trajectory driven by fixed seeds/schedules `[SRC]` |

`[SRC]` "Missing inputs must not be treated as zero": the harness never substitutes zero for an
absent candidate. `FULL` collects every loaded position; bounded variants collect only their
defined candidate set; a position absent from a bounded set simply is not integrated that step (its
state is retained), which is precisely the divergence source measured.

---

## 2. Harness result

`[MEASURED]` The harness prints one `DIVERGENCE:` line per scenario/variant and terminates with:

```
DIRTY-DIVERGENCE: PASS
wrote analysis/POST_G_COMPLETION_PROGRAMME/data/dirty_divergence_timeseries.csv
wrote analysis/POST_G_COMPLETION_PROGRAMME/data/dirty_divergence_summary.csv
wrote analysis/POST_G_COMPLETION_PROGRAMME/data/dirty_divergence_performance.csv
```

The harness exit is a **measurement completed** signal, not an equivalence signal. The bounded
variants are intentionally divergent; the harness's job is to quantify that divergence.

---

## 3. Queue unit tests (observability infrastructure)

`[TEST]` `com.utdmod.tension.DirtyIntegrationQueueTest` — **10 tests, 0 failures**:

| Test | Covers |
| --- | --- |
| `createAndUpdateCoalesceIntoOneEntry` | coalescing / one entry per position |
| `everyMutationTypeIsRecorded` | mutation-type capture |
| `drainReturnsFirstDirtyOrderAndClears` | deterministic drain order + clear |
| `removeDropsOnePositionOnly` | selective removal |
| `detachStopsReceivingEvents` | lifecycle cleanup (detach) |
| `chunkTensionDataWiresTheQueueToItsBoundary` | production wiring of the queue to its boundary |
| `drainPresentFiltersRemovedPositions` | present-only drain filter |
| `faultyExternalObserverDoesNotStarveTheQueue` | observer isolation |
| `chunkTensionDataExposesEpochLifecycle` | epoch begin/finish lifecycle |
| `epochIdsIncreaseAcrossEpochs` | monotonic epoch identity |

These prove the queue and epoch machinery are correct and deterministic; they do **not** license
the production switch (that is an OD-02 matter).

---

## 4. B5 post-wiring regression

`[BLOCKED]` check.txt §8 B5 (*"Run the same differential harness after production wiring.
Demonstrate that the approved tolerance is respected."*) cannot be executed because B4 (production
wiring) is gated on OD-02 approval (§8 B4), which is not obtained. Status: **NOT RUN**.

---

## 5. Program-level regression (unchanged by B)

`[MEASURED]` `./gradlew runAwe7Validation`:
`checks=38 pass=37 fail=0 not_exercised=1 verdict=PASS integrated_chain=PASS live_minecraft=NOT EXERCISED`.
The full-scan reference is unchanged, so the global deterministic digest is unaffected.

---

## 6. Conclusion

`[BLOCKED]` B2/B3 differential evidence is complete and shows non-equivalence; the production
switch (B4) and its regression (B5) remain blocked on OD-02 owner approval. Production integration
stays on the full-scan reference.
