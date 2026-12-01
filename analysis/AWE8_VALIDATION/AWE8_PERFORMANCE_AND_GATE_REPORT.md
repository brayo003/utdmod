# AWE-8 Performance and Pre-Gameplay Gate

## Executive verdict: FAIL

The required 16, 64, 256 and 1024 region scales were measured with production ecology, substrate, interpretation and persistence components in a headless harness. This demonstrates scaling and several bounded sub-processes. It does **not** establish live server tick performance: the integrated timing batches all regions and bypasses the production one-region-per-four-tick scheduler. More critically, production recomputes global metrics by traversing every stored substrate state on every tick; candidate collection and region refresh also scan all stored state every five and 20 ticks. The substrate state map has TTL pruning but no explicit maximum. These findings fail the roadmap's bounded-work intent at increasing retained-state counts. Actuator dispatch, disk persistence, actual world mutation, long-run memory stability and Minecraft runtime remain unexercised or inconclusive.

No numeric performance limits appear in the AWE-8 roadmap. None have been invented. No production optimization was made because this evidence does not provide a production tick baseline. No Minecraft client/server was launched.

## Roadmap criteria

The authoritative AWE-8 section in `demo/slim/uul` (lines 1064–1100) asks for increasing regional coverage, giving 16, 64, 256 and 1024 as examples; CPU, memory, work per tick, deferred work/progress, integration and interpretation frequency, actuator workload and persistence overhead. Acceptance requires scheduler-bounded per-tick work, deferred progress, no full-world scans every tick, no forced loading of unloaded regions, bounded dormant integration and preservation of UTD functionality. It defines no numeric time, memory, throughput, TPS, or allocation budgets. Minecraft testing is expressly subsequent.

## Initial state and preservation

Initial snapshot: branch `main`, HEAD `6a997755b235f5bd84590bc8d583b8cd8560973e`, two stashes. Initial porcelain status was recorded at `/tmp/awe8-initial-status.txt`; final status is `/tmp/awe8-final-status.txt`. Historical AWE-7 evidence at `analysis/AWE7_VALIDATION` was not edited. Existing live campaign documentation was inspected and left untouched. No production source, tests, build files, historical evidence or manifests were intentionally modified. AWE-8 outputs are in `analysis/AWE8_VALIDATION`.

**Preservation anomaly:** final status differs materially from the initial snapshot beyond AWE-8 additions. Initial status entries under `assets/mob-ai-tweaks-1.6.4-1.20.4/` and two mod JAR paths disappeared; `assets/` is now reported as an untracked tree and `assets/mobawareness-1.20.4-fabric-1.0.0/` appears new. Other unrelated untracked files also differ between snapshots. Cause is unknown. This audit did not intentionally alter, install or delete mod files, and no attempt was made to reconstruct or change this state. Repository preservation cannot be certified as unchanged; the asset delta is unresolved.

## Architecture and workload

The inspected production path is `TensionServerTick.onEndServerTick` → `tickSubstrate` → `ChunkTensionData.collectLoadedIntegrationCandidates` → `integrateAllSubstrateStates` → `InterpretationService.interpretWorld` → weather/presentation coordinators → `FieldActuatorRegistry.actuateAll`. `RegionManager.refresh` runs every 20 ticks; `RegionEcologyManager` uses a separate four-tick gate. Ecology selects one region per gated invocation and at most two chunks from it. Dormant catch-up uses production `DormantEvolution`.

The evidence harness `harness/Awe8PerformanceEvidence.java` reuses the AWE-7 `Scenario` driver and production classes. For each scale it constructs N `Region` records, each with two adjacent chunks: 2N ecological/environmental/substrate states. All-active profiles load all chunks; half-dormant profiles keep half the regions loaded and process the rest as catch-up inputs. Exact region counts are 16, 64, 256, 1024. `workload.csv` records the population and expected dispatch/persistence counts.

Integrated samples run all regions in one batch. They are not one Minecraft tick and omit live scheduler dispatch, `RegionManager.refresh`, real `ServerWorld` costs and block writes. Stage-isolated measurements use production methods with a headless adapter. This is production-component evidence, not end-to-end Fabric runtime evidence.

## Method and environment

Runtime: OpenJDK 17.0.17, Linux 6.17.4-76061704-generic, amd64, Intel Core i7-6500U @ 2.50 GHz, four reported processors; JVM max heap 2,051,014,656 bytes. Gradle wrapper requests 8.6; cached Gradle 8.6 ran with `/tmp/awe8-gradle` as Gradle user home. No project build configuration was changed. Full tests and validation tasks ran offline.

Eight integrated warm-up passes per scale; 40 steady-state timing/allocation samples. Component timings: 20 samples; persistence: 10; dormant and actuator diagnostic: 5; snapshot metrics: 1. CSV reports median, nearest-rank p95/p99, max and population variance. With small sample counts p99 often equals max. Thread allocation includes harness/reflection overhead. Heap deltas are process-wide post-GC proxies, not object attribution or a leak test.

## Integrated scaling

Median / p95 / p99 / max. Values are milliseconds except throughput and allocation. Batches contain all N region-local units, not production tick dispatch.

| Regions | Batch time (ms) | Per-region step (ms) | Throughput (regions/s) | Allocation per batch (MiB) |
|---:|---:|---:|---:|---:|
| 16 | 12.391 / 20.368 / 27.962 / 27.962 | 0.774 / 1.273 / 1.748 / 1.748 | 1287 / 2074 / 2157 / 2157 | 0.830 / 1.986 / 2.055 / 2.055 |
| 64 | 11.992 / 18.662 / 19.700 / 19.700 | 0.187 / 0.292 / 0.308 / 0.308 | 5269 / 6278 / 6519 / 6519 | 3.190 / 7.878 / 8.162 / 8.162 |
| 256 | 40.155 / 64.685 / 82.798 / 82.798 | 0.157 / 0.253 / 0.323 / 0.323 | 6044 / 11614 / 12383 / 12383 | 12.541 / 31.362 / 32.440 / 32.440 |
| 1024 | 260.057 / 407.888 / 497.193 / 497.193 | 0.254 / 0.398 / 0.486 / 0.486 | 3820 / 4836 / 5086 / 5086 | 49.369 / 124.651 / 129.128 / 129.128 |

Exact samples and variance are in `raw_samples.csv` and `scaling.csv`. Throughput is a headless batch ratio, not server TPS.

## Component cost and frequency

Median / p95 / max ms; full p99 and variance in `scaling.csv`.

| Regions | Environment + succession | Spatial exchange | Substrate integration | InterpretationService | Dormant half-population, one bounded call |
|---:|---:|---:|---:|---:|---:|
| 16 | 0.227 / 0.605 / 1.497 | 0.660 / 2.009 / 2.176 | 2.417 / 5.235 / 11.553 | 1.799 / 5.752 / 14.689 | 10.711 / 22.347 / 22.347 |
| 64 | 0.394 / 0.513 / 0.564 | 0.776 / 1.837 / 3.010 | 3.069 / 5.408 / 7.046 | 2.460 / 4.003 / 5.647 | 9.762 / 11.317 / 11.317 |
| 256 | 1.466 / 2.016 / 2.111 | 9.817 / 10.966 / 11.620 | 11.626 / 15.322 / 15.919 | 9.946 / 13.896 / 17.749 | 40.994 / 62.935 / 62.935 |
| 1024 | 4.511 / 6.941 / 7.732 | 151.972 / 172.713 / 224.722 | 34.394 / 50.410 / 56.953 | 24.841 / 46.786 / 50.032 | 194.688 / 399.126 / 399.126 |

The spatial timing rises sharply at 1024. It measures the headless snapshot/neighbour/litter workload, not a production tick. Semantic-engine-only medians are 0.098, 0.312, 0.881 and 2.835 ms.

Source cadence: global recomputation every server tick; substrate integration, interpretation and actuator dispatch every five ticks; region refresh every 20; ecology region selection every four. The ecology scheduler chooses one region per gate. Eight actuators register; weather is skipped in the per-chunk `actuateAll` loop, giving seven calls per interpretation. These are source-derived frequencies, not observed live cadence.

The actuator benchmark is diagnostic only. It invoked the registry against a constructor-bypassed AWE-7 fake world; `particle_visual`, `village`, and `resource_regeneration` hit runtime errors. The timings are not valid actuator performance estimates. Actual evaluation in Minecraft and successful block placement are NOT EXERCISED.

## Memory, persistence and dormant work

Median allocated bytes per integrated batch rise from 870,608 at 16 regions to 51,766,696 at 1024; 1024 p95 is 130,706,736 bytes. These include harness allocations. Post-GC used heap snapshots were 21.14, 21.51, 22.65 and 25.35 MB; preload deltas were 7.47, 0.34, 1.16 and 2.78 MB. The non-monotonic single-process proxy cannot isolate retained regional state. Long-run growth/leak behavior was NOT EXERCISED; memory acceptability is INCONCLUSIVE.

At 1024 regions / 2048 states, ecology NBT serialize+encode median is 12.09 ms and payload is 804,886 bytes; decode median 3.71 ms. Substrate serialize+encode median is 17.12 ms and payload is 1,064,987 bytes; decode median 7.88 ms. At 16 regions / 32 states, payloads are 12,598 and 16,667 bytes respectively. Encoding used memory buffers: no disk flush, save queue, storage latency, complete world save or manager hydration. This campaign did not perform a true save/reload continuation test.

One-hour dormant gaps processed 80, 320, 1280 and 5120 local units in half-population workloads and retained 5,568,000, 22,272,000, 89,088,000 and 356,352,000 deferred ticks as aggregate counters. `DormantEvolution` caps an invocation at 120 simulated seconds / 240 slices / 2,400 ticks and preserves the remainder timestamp. Existing AWE-6 evidence shows a 400-second backlog drains in two invocations. Sustained backlog stability with concurrent arrivals was not tested.

## Scheduler, scans and loaded-region safety

`RegionEcologyManager.onEndServerTick` returns except every fourth tick, selects one region round-robin, then samples at most two chunks. Static-list selection interval is 64 ticks at 16 regions and 4096 ticks at 1024. However `selectChunks` copies and shuffles all chunks in an oversized region, so cost is not constant for arbitrarily large region membership.

`TensionManager.recompute` lines 50–78 traverses every substrate-state entry in every world every tick. `collectLoadedIntegrationCandidates` lines 459–467 traverses all substrate keys every fifth tick. `RegionManager.refresh` lines 270–302 scans the stored states every 20 ticks, then sorts active seeds/components. `integrateAllSubstrateStates` snapshots all stored substrate states before integrating candidates (lines 511–519). The substrate map has no hard item cap; `pruneInactive` is TTL-based and runs roughly every five minutes. Thus work scales with retained states rather than a fixed scheduler budget and the bounded-work/no-global-state-scan acceptance intent FAILS. This is a scan over UTD's retained state map, not a traversal of every chunk in Minecraft's chunk manager.

Inspected processing paths check `world.isChunkLoaded` before acting and contain no force-load call. Prior reference tests include unloaded-neighbor cases. This supports a headless/source-scoped PASS; live runtime confirmation is NOT EXERCISED.

## Bottlenecks and optimization decision

1. O(N retained states) global reduction each tick (`TensionManager.recompute`).
2. Full-state candidate/snapshot and region component scans every 5/20 ticks.
3. Spatial headless stage reaches 151.97 ms median at 1024; its subcomponents need profiling.
4. Region sampling shuffles all member chunks to select two.
5. Substrate map lacks an explicit cardinality cap; TTL may retain active states for long periods.

No optimization was implemented. First characterize and budget the real tick route, then change indexed scheduling/reduction only with production-path evidence and numerical regression proof.

## Regression results

Full Gradle tests: 1,131 tests, zero failures/errors/skips across 148 XML suites. AWE-1, AWE-2, AWE-2.5, AWE-4 and AWE-5 passed. AWE-6: 48 PASS / 0 FAIL / 1 NOT EXERCISED. AWE-7: 37 PASS / 0 FAIL / 1 NOT EXERCISED. AWE-3: 37 checks, 2 historical guard failures: `C12_awe25_regression.production_sources_unchanged` (later-stage source differs from AWE-2.5 guard hash), and `C13_persistence.no_new_nbt_keys` (subsequent-stage keys `[dist, env, envtick, s, tbase, tick, type]`). Both are reported, not suppressed or rewritten.

Reference arithmetic self-test passed 16/16 after moving the AWE-8 harness out of the guarded reference source directory. Phase 2 arithmetic passed 14; production parity passed 28 fixtures; Phase 3 regions, paths, actuators, events, persistence and experiment framework passed with 441, 631, 71, 311, 98 and 179 checks respectively. Full detail is in `AWE8_REGRESSION_REPORT.md`.

AWE-7 replay: 37 PASS, 0 FAIL, 1 NOT EXERCISED; deterministic digest equals `a0163ec5cbe98a2f106b25f8ea473041982ab369d88b826e9486f76843e1810f`. Time-based `chain.csv` and `performance.csv` differ naturally. Existing AWE-7 manifest verified 8/8; it was not edited.

## Acceptance and readiness

See `ACCEPTANCE_MATRIX.csv` for each criterion. Four scale measurements, CPU samples, deferred bounded progression, loaded checks and source cadence are demonstrated. The uncapped per-tick retained-state traversal **FAILS** a mandatory criterion. Memory acceptability is INCONCLUSIVE, actuator execution is INCONCLUSIVE, persistence is only partially measured, and live runtime is NOT EXERCISED. The roadmap has no quantitative performance limits.

| Readiness layer | Verdict | Basis |
|---|---|---|
| Engineering readiness | INCONCLUSIVE | Mandatory bounded-work criterion fails; two historical AWE-3 guards fail; preservation status has unresolved asset delta. |
| Headless production-component characterization | INCONCLUSIVE | Four scales measured, but live scheduler timing and functioning actuator execution are absent. |
| Live runtime readiness | NOT EXERCISED | No Minecraft launch, real block changes, TPS/MSPT, disk save latency or runtime chunk-load observations. |
| Scientific validation | OUT OF SCOPE | AWE-8 does not establish physical theory. |

The overall AWE-8 verdict is **FAIL**. No claim is made about server TPS, block-placement success or acceptable live performance. After correcting the bounded-work path using measured production profiling and repeating regression/scaling checks, readiness for the existing live campaign can be reassessed.

## Evidence inventory

`harness/Awe8PerformanceEvidence.java`, `harness_notes.txt`, `workload.csv`, `raw_samples.csv`, `scaling.csv`, four preserved `diagnostic_*csv` files, captured `runtime_logs/`, this report, `AWE8_REGRESSION_REPORT.md`, `ACCEPTANCE_MATRIX.csv`, and `AWE8_MANIFEST.sha256`. Diagnostic early-run CSVs remain explicitly ineligible for acceptance conclusions. Manifest covers all evidence files except itself. Historical AWE-7 evidence and manifests were not rewritten.
