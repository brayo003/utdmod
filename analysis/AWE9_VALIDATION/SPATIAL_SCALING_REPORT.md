# Spatial ecology scaling report

## Method

Used the AWE-8 `Awe8PerformanceEvidence` workload unchanged in region composition, scale list, warmups, sample counts and production spatial operations. The AWE-9 copy is `harness/Awe9PerformanceEvidence.java`; its only workload adaptation publishes the region list together with the new indexed ownership map. It exercises the production spatial snapshot, neighbour-pressure calculation and conservative litter-exchange planning/commit. Raw samples and summaries are under `performance/`.

Scales are 16, 64, 256 and 1,024 regions. Spatial stage uses 20 samples per scale. Values below are medians, milliseconds per stage pass:

| Regions | AWE-8 | AWE-9 | AWE-9 / AWE-8 |
|---:|---:|---:|---:|
| 16 | 0.660 | 0.509 | 0.772 |
| 64 | 0.776 | 0.363 | 0.467 |
| 256 | 9.817 | 0.499 | 0.051 |
| 1,024 | 151.972 | 2.216 | 0.015 |

At 1,024 regions, the spatial stage p95 was 7.116 ms in the latest AWE-9 sample versus 172.713 ms in AWE-8. See `SCALE_COMPARISON.csv` for exact paired median/p95 values and `performance/raw_samples.csv` for all samples.

## Interpretation

The largest improvement follows replacing repeated linear `RegionManager.getRegionForChunk` ownership lookups with an indexed map. The benchmark's neighbor checks issue many ownership queries, so the old scan multiplied region count into the spatial pass. This does not establish all spatial operations as bounded: the test still processes all units in one pass, and production region selection still copies and shuffles the entire chosen region membership before selecting two chunks.

## Limits

This is headless component timing, not a Minecraft server tick measurement. No live MSPT, real block work, unloaded chunk lifecycle, sustained queue behavior or production tick scheduler was measured. Allocation samples include reflection/harness costs. The AWE-8 and AWE-9 runs show normal JVM timing variability; comparisons are descriptive and have no invented threshold.
