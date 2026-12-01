# AWE-8 Final Scale Campaign (re-run on fixed production code)

Programme: `POST_G_COMPLETION_PROGRAMME — Final Engineering Closure`, Workstream P
Evidence directory: `analysis/FINAL_PRE_LIVE_CLOSURE/`
Baseline HEAD: `6a997755b235f5bd84590bc8d583b8cd8560973e` (branch `main`)
Gate: AWE-9 (see `AWE8_GATE_VERDICT.md`)

Tag legend: `[SRC]` `[TEST]` `[MEASURED]` `[INFER]` `[BLOCKED]` `[RUNTIME-UNVERIFIED]`.

This is the **required re-run of the AWE-8 scale workload against the current, remediated production
code** after A5/A6/A7/D. Per check.txt §12, an old PASS is not reused as evidence for new code; all
numbers below are from the fresh campaign.

---

## 1. Command and artifacts

`[MEASURED]` Run via the reference task `runAwe9ScaleCampaign` (`build.gradle:296-303`), main class
`com.utdmod.ecology.Awe9PerformanceEvidence`, output directory
`analysis/FINAL_PRE_LIVE_CLOSURE/scale/`:

```
./gradlew --offline runAwe9ScaleCampaign
```

Outputs: `scale/raw_samples.csv` (1,264 per-sample rows), `scale/scaling.csv` (per-scale aggregates,
85 rows), `scale/workload.csv` (expected population/dispatch/persistence counts), `scale/harness_notes.txt`.
`AWE8_RAW_MEASUREMENTS.csv` (deliverable) is a byte-identical copy of `scale/raw_samples.csv`
(sha256 `2943d99b75015031f2b68dfea38575f04a252145f226640c5acafd74a207c6c7`). `[MEASURED]`

## 2. Scale points and workload

`[MEASURED]` Exact region counts: **16, 64, 256, 1,024**. Each region owns two loaded chunks with a
spatial edge (2N ecological/environmental/substrate states). Two profiles per scale:

| Regions | active chunks | substrate states | actuator dispatches/pass | persistence units | scheduler region-steps/4 ticks |
|---:|---:|---:|---:|---:|---:|
| 16 | 32 | 32 | 224 | 32 | 1 |
| 64 | 128 | 128 | 896 | 128 | 1 |
| 256 | 512 | 512 | 3,584 | 512 | 1 |
| 1,024 | 2,048 | 2,048 | 14,336 | 2,048 | 1 |

`workload.csv` records both `all_active` and `half_dormant` profiles (the latter loads half the
regions and drives the rest as dormant catch-up inputs).

## 3. Method and environment

`[MEASURED]` (from `scale/harness_notes.txt`):
- Runtime: **OpenJDK 17.0.17**, JVM flags `-Dfile.encoding=UTF-8 -Duser.country=US -Duser.language=en -Duser.variant`.
- OS: **Linux 6.17.4-76061704-generic / amd64**; available processors: **4**; JVM max heap **2,051,014,656 bytes**.
- Warm-up: **8** integrated batch calls per scale; steady-state: **40** samples per scale.
- Component timings: 20 samples; persistence: 10; dormant/actuator: 5; snapshot metrics: 1.
- Aggregates in `scaling.csv`: median, nearest-rank p95/p99, max, population variance. With small
  sample counts p99 often equals max.

## 4. Integrated scaling (all production components in one batch)

`[MEASURED]` ns → ms. **This is a headless batch of all N region-local units, not a Minecraft tick**;
it bypasses the production one-region-per-four-tick scheduler, `RegionManager.refresh`, real
`ServerWorld` sampling, disk I/O and block mutation.

| Regions | Batch median | p95 | p99 | max | per-region step (µs) | regions/s (median) | alloc/batch (B) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 | 16.11 ms | 58.07 | 79.66 | 79.66 | 1007.16 | 988.9 | 859,016 |
| 64 | 20.99 ms | 44.20 | 58.92 | 58.92 | 327.95 | 2,940.9 | 3,422,048 |
| 256 | 66.46 ms | 215.85 | 260.92 | 260.92 | 259.61 | 3,792.0 | 13,187,104 |
| 1,024 | 165.91 ms | 229.89 | 305.19 | 305.19 | 162.02 | 6,079.3 | 52,227,400 |

Throughput is a headless batch ratio, **not** server TPS. Allocation includes harness/reflection
overhead (thread-allocated bytes).

## 5. Per-subsystem cost (median, ms)

`[MEASURED]` All values call **production** classes:

| Regions | Env + succession | Spatial exchange | Substrate integration | `InterpretationService.interpretWorld` | Semantic engine (all chunks) | Actuator dispatch (diagnostic) | Dormant catch-up (half pop., 1 bounded call) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 | 0.314 | 1.110 | 3.324 | 0.0507 | 0.476 | 40.74 | 6.244 |
| 64 | 0.650 | 0.732 | 7.384 | 0.1026 | 0.517 | 61.73 | 24.424 |
| 256 | 1.693 | 1.699 | 17.008 | 0.3226 | 1.990 | 187.89 | 60.495 |
| 1,024 | 4.888 | 4.149 | 51.296 | 0.6628 | 2.480 | 605.95 | 203.424 |

The actuator figure is **diagnostic only**: the fake-world adapter produced actuator exceptions, so it
is not a live actuator cost.

## 6. Persistence, retention and backlog

`[MEASURED]` (median, ns → ms / bytes):

| Regions | Ecology serialize | Ecology bytes | Substrate serialize | Substrate bytes | Substrate deserialize | Heap delta (post-GC) |
|---:|---:|---:|---:|---:|---:|---:|
| 16 | 2.030 ms | 12,598 | 1.491 ms | 16,667 | 0.637 ms | 7,477,152 B |
| 64 | 2.276 ms | 50,326 | 2.305 ms | 66,587 | 1.293 ms | 282,960 B |
| 256 | 7.039 ms | 201,238 | 7.059 ms | 266,267 | 4.504 ms | 947,472 B |
| 1,024 | 15.743 ms | 804,886 | 19.169 ms | 1,064,987 | 11.002 ms | 1,058,888 B |

- Persistence is **NBT encode/decode in memory**; no filesystem flush. `[MEASURED]`
- Dormant catch-up (one bounded invocation, one-hour gap): units making progress = **80 / 320 / 1,280 / 5,120** (×5 passes); deferred ticks retained by timestamp plan = **5.568M / 22.272M / 89.088M / 356.352M** (×5 passes). Deferral is retained, not dropped. `[MEASURED]`
- Heap deltas are **noisy process-wide post-GC proxies**, not object attribution or a leak test. `[MEASURED]`

### Backlog / queue observability

`[BLOCKED]` Queue depth, oldest backlog age and backlog growth/recovery are supplied by the A6
scheduler-budget observability layer (`TickBudget`). In this headless harness the dirty-integration
queue is **not** consumed by the production path (Workstream B is `[BLOCKED]` on OD-02), so the
reported backlog metrics reflect the A6 accounting units, not a live dirty-queue backlog. `[SRC]`

## 7. Production-faithful adapter — what is real vs mocked

`[SRC]` `scale/harness_notes.txt`:
- **Production logic exercised:** AWE-7 `Scenario` driver (environment + succession + endogenous
  coupling + spatial exchange + substrate integration) via `ChunkTensionData.integrateAllSubstrateStates`;
  `SubstrateInterpretationEngine`; `FieldActuatorRegistry.actuateAll`; `ChunkTensionData`/`LocalEcologyState`
  NBT codecs; `RegionEcologyManager` snapshot/neighbour/plan/commit; `DormantEvolution`.
- **Minecraft API behaviour mocked:** `ServerWorld` sampling and loaded-chunk checks are served by the
  AWE-7 constructor-bypassed world adapter. `RegionManager.refresh`, the production region scheduler and
  `ServerTickEvents` dispatch are **not** exercised here.
- **Persistence exercised:** NBT encode/decode in memory.
- **Persistence mocked:** filesystem flush and world hydration.
- **Runtime behaviour not established:** live MSPT/TPS, real block mutation, live actuator effects,
  long-duration memory stability, restart of a real server.

## 8. Limitations

`[RUNTIME-UNVERIFIED]` No Minecraft client/server was launched; no world was modified. Absolute
millisecond values are headless and machine-specific (Intel Core i7-6500U, 4 reported processors).
`InterpretationService.interpretWorld` and integration candidate collection still traverse all
retained state (PRE-07, `[BLOCKED]`), so the re-run measures the partially-remediated code, not a
fully bounded architecture. No numeric threshold was present in the authoritative roadmap and none
was invented. `[BLOCKED]` OD-01.
