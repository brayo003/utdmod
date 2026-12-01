# AWE-7 — Performance Report

**Code revision:** `6a997755b235f5bd84590bc8d583b8cd8560973e`
**Date:** 2026-11-19
**Evidence:** `analysis/AWE7_VALIDATION/performance.csv`

## 1. Scope and method

AWE-7 adds no production cost. The production systems already run in the AWE-2..AWE-6 paths; AWE-7
measures the cost of driving them together so the integrated stage has an explicit operational
record.

Method: one deterministic 1-second integrated step, warmed up for 10 iterations, then 200 measured
iterations, for 1 chunk and 9 chunks. ThreadMXBean allocation counters were not required for a pass
condition; the reported numbers are elapsed wall-clock nanoseconds on the same host and JVM used for
the harness.

**These are headless microbenchmarks. They are not TPS, MSPT, server-tick budget or live-world
measurements.**

## 2. Measured results

| Workload | Iterations | Elapsed (ns) | ns/step | ns/chunk-step |
|---|---:|---:|---:|---:|
| Integrated step, 1 chunk | 200 | `4.846e+07` | `2.423e+05` | `2.423e+05` |
| Integrated step, 9 chunks | 200 | `4.389e+08` | `2.195e+06` | `2.438e+05` |
| Persistence NBT construction, 9 units | 500 | `8.991e+07` | `1.798e+05` ns/write | — |

The 9-chunk cost is approximately 9.06x the 1-chunk cost; per-chunk cost is effectively constant
(`2.42e5` vs `2.44e5` ns), so the integrated step is linear in participating chunk count over this
range.

## 3. What the measurement includes

Per step, per chunk:

- pre-step spatial snapshot;
- bounded neighbour propagule pressure;
- `DormantEvolution.plan` + `step` (AWE-2 + AWE-2.5 operators);
- `SuccessionModel.update`;
- AWE-4 litter plan/commit;
- `ChunkTensionData.integrateAllSubstrateStates` (AWE-3 provider sampling, substrate mathematics,
  telemetry hooks).

It excludes real block reads, real context sampling, visual block writes, client rendering, network
and disk I/O.

## 4. Bounds and allocation

- Work per step is bounded by the number of participating chunks (9 in this experiment).
- Each unit advances at most one active-horizon slice per simulated second.
- Dormant catch-up remains bounded by the existing AWE-6 constants: `120 s`, `0.5 s` per slice,
  `240` slices.
- Persistence work is bounded by `MAX_LOCAL_UNITS`; this experiment serializes 9 units.
- No new allocation loop, unbounded collection or retained global buffer was introduced by AWE-7.

## 5. Persistence cost

| Measure | Value |
|---|---:|
| Local units persisted | 9 |
| Local-unit list bytes (NBT) | `3,559` |
| Full stage root bytes (NBT) | `3,641` |
| NBT construction time | `1.798e+05` ns/write |

This is construction and encoding cost, not disk I/O. The production save path remains AWE-6's atomic
write; AWE-7 does not change it.

## 6. Interpretation

The integrated chain is numerically light at 9 chunks on this host, but the result must not be read as
a server-tick guarantee. The live region path also performs block scans, visual work, telemetry and
Fabric dispatch that this harness does not include. AWE-8 is the proper place for the pre-gameplay
performance gate and increasing regional coverage.

## 7. Reproduce

```bash
cd /home/lenovo/Git/new_world
./gradlew runAwe7Validation
cat analysis/AWE7_VALIDATION/performance.csv
```

## 8. Non-claims

No TPS, MSPT, GC pause, heap-retention, client-frame or multiplayer measurement is claimed. No
operational limit was weakened to improve this benchmark.
