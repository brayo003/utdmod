# AWE-9 Performance and Gate Report

## Verdict: INCOMPLETE

Two production bottlenecks were materially improved and tested: global metrics no longer reduce all retained states every tick, and region ownership lookup now uses a published chunk index. AWE-8's headless spatial workload improved from a 151.972 ms median to 2.216 ms at 1,024 regions. The required whole-system bounded-work remediation was not completed. Full map traversals remain in integration candidate discovery, integration snapshots, interpretation snapshots, region refresh, and wraith/diagnostic paths; substrate retention has no hard cardinality policy; queue stability and live performance were not demonstrated.

No project-defined numeric MSPT or memory threshold exists in the AWE-8 roadmap. This report does not invent one.

## Exact required scales and workload

The preserved AWE-8 workload covers 16, 64, 256 and 1,024 regions. Each region has two chunk-local units, with spatially adjacent chunks. For each scale, it records all-active and half-dormant metadata, loaded/unloaded counts, environment/substrate/persistence unit counts, actuator dispatch counts and operation samples. Full workload composition is in `performance/workload.csv`.

The unchanged AWE-8 harness was copied to `harness/Awe9PerformanceEvidence.java`; only region snapshot publication changed to populate the new chunk index. It uses production environmental/succession/ecological/substrate/interpretation/persistence/dormant components and reuses the AWE-7 scenario. It bypasses actual Fabric server tick dispatch and the production one-region-per-four-tick scheduler, uses a constructor-bypassed world, writes NBT to memory rather than disk, and does not mutate real Minecraft blocks. Actuator dispatch remains diagnostic because the fake world causes actuator exceptions.

## Environment and sampling

- Linux 6.17.4-76061704-generic, amd64.
- Java 17.0.17; Gradle 8.6; Fabric Loom 1.4.6; offline dependency cache.
- 4 processors reported; JVM max heap 2,051,014,656 bytes.
- Eight integrated warmup batches per scale; 40 steady-state integrated samples; 20 spatial/individual-stage samples; persistence and dormant repetitions as recorded by the original harness.
- CSV summary reports median, p95, p99, maximum and variance; raw values are retained in `performance/raw_samples.csv`.
- Exact runtime arguments and exclusions are in `performance/harness_notes.txt`.

## Scaling results

Median batch times, milliseconds (AWE-8 → latest AWE-9 run):

| Regions | Integrated batch | Spatial neighbour/litter | Substrate integration |
|---:|---:|---:|---:|
| 16 | 12.391 → 6.356 | 0.660 → 0.509 | 2.417 → 1.726 |
| 64 | 11.992 → 13.208 | 0.776 → 0.363 | 3.069 → 3.540 |
| 256 | 40.155 → 38.535 | 9.817 → 0.499 | 11.626 → 7.825 |
| 1,024 | 260.057 → 103.409 | 151.972 → 2.216 | 34.394 → 33.204 |

Exact median and p95 pairs are in `SCALE_COMPARISON.csv`; full AWE-9 summary and raw records are in `performance/scaling.csv` and `performance/raw_samples.csv`. The 64-region integrated and substrate medians were slower in the AWE-9 run. The integrated batch still takes about 103 ms median for 1,024 regions, and this batch is not a Minecraft tick. There is no project threshold against which to call it acceptable.

## Memory, allocation, persistence, dormant work and actuators

- Integrated batch thread allocation medians: approximately 0.85 MB, 3.33 MB, 13.20 MB and 52.36 MB at 16/64/256/1,024 regions. Reflection and harness allocations are included.
- Post-GC process heap snapshots: 21.15, 21.54, 22.76 and 25.80 MB. These are not retained-object attribution or a long-run leak test.
- 1,024-region all-unit persistence medians: ecology NBT in-memory serialization 12.67 ms; substrate NBT in-memory serialization 16.87 ms; substrate serialization size 1,064,987 bytes. No filesystem write/flush was measured.
- One-hour dormant catch-up scenario at 1,024 regions (512 regions/1,024 local units) median 164.88 ms in a single headless invocation. It confirms the existing bounded unit operator runs, but not production queue progress or aggregate server-tick budget.
- Registered actuator dispatch at 1,024 regions median 263.25 ms, diagnostic only: fake-world exceptions invalidate this as successful actuation cost.

Exact per-scale values are in `performance/scaling.csv`; raw samples are retained.

## Bottlenecks and implemented changes

1. **Global metric reduction:** replaced full map traversal with incremental sums/counts and exact max-frequency maps, connected to state mutation and chunk lifecycle. Differential test passes.
2. **Spatial ownership lookup:** replaced linear region scan with immutable published chunk ownership index. Region identity merge matching also uses the next ownership map. Focused membership tests and AWE-7 replay pass.
3. **Remaining high-cost path:** at 1,024, integration remains about 33 ms as an isolated pass and complete batch about 103 ms. The implementation copies the full substrate map to preserve synchronous gather/apply semantics. It was not changed because a naively batched scheduler would mix epochs and alter transport/baseline coupling.

Implementation locations: `TensionManager.metricContribution/addMetricContribution/removeMetricContribution/recompute` (`src/main/java/com/utdmod/core/TensionManager.java`, lines 46–147); mutation notification in `SubstrateState.applyUnifiedFieldStep/restoreFromPersistence` and `setMutationListener` (`src/main/java/com/utdmod/tension/SubstrateState.java`, lines 292–368); owner tracking and lifecycle deltas in `ChunkTensionData.onChunkLoaded/onChunkUnloaded/trackMetricContribution`, integration replacement and pruning (`src/main/java/com/utdmod/tension/ChunkTensionData.java`, lines 145–180, 606–613, 724–728); Fabric chunk hooks and shutdown reset (`src/main/java/com/utdmod/UTDMod.java`, lines 104–115); indexed region publication and lookup (`src/main/java/com/utdmod/core/RegionManager.java`, lines 38–158 and 471–536).

## Acceptance decision

See `ACCEPTANCE_MATRIX.csv`. The gate cannot pass: incremental integration scheduling, bounded connectivity work, queue progress/stability, strict retention policy, comprehensive per-tick budgets, loaded/unloaded lifecycle verification, sustained memory, disk persistence and live MSPT remain unverified or unmet. Headless spatial improvement is real but insufficient for whole-system closure.

## Live Minecraft preparation

No Minecraft/Fabric client or server was launched. A separate instrumentation/runbook is in `LIVE_MINECRAFT_VALIDATION_PLAN.md`. Live tick timing, chunk lifecycle, persistence, world mutation and gameplay remain future validation work after headless remediation.
