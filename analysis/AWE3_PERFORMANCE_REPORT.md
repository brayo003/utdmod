# AWE-3 — Performance Report

**Baseline commit:** `6a997755b235f5bd84590bc8d583b8cd8560973e`
**Stage:** AWE-3, endogenous substrate coupling
**Status:** engineering complete; **live Minecraft `NOT EXERCISED`**
**Evidence:** `analysis/AWE3_VALIDATION/performance.csv`
**Harness:** `Awe3Evidence.runPerformance` (7 repetitions per mode, interleaved, median reported)

---

## 1. Method

- 100 chunks per workload, integrated through the production
  `ChunkTensionData.integrateAllSubstrateStates`.
- Three workloads: **1,000**, **10,000** and **100,000** chunk-steps.
- Two modes: **uncoupled** (provider returns `NONE`) and **coupled** (constant grass ecology).
- Each mode is run **7 times**, in an interleaved order that alternates coupled/uncoupled first, so
  JIT warm-up and GC drift cannot systematically favour one mode. The **median** elapsed time and
  the **median** allocated bytes are reported.
- Allocation is measured with `ThreadMXBean.getThreadAllocatedBytes` for the executing thread.
- The isolated source-evaluation row times 2,000,000 iterations of
  `memorySource + depthSource` with constant inputs.

All numbers are **headless JVM measurements**. They exclude the Minecraft server tick, chunk
loading, world I/O and rendering. No TPS/MSPT claim is made.

---

## 2. Measured results

| Workload (chunk-steps) | Mode | Elapsed (ns) | ns / chunk-step | Allocated bytes | Bytes / chunk-step |
|---|---|---:|---:|---:|---:|
| 1,000 | uncoupled | 6,690,158 | 6,690.158 | 1,483,520 | 1,483.520 |
| 1,000 | coupled | 7,295,254 | 7,295.254 | 1,515,520 | 1,515.520 |
| 10,000 | uncoupled | 25,926,562 | 2,592.656 | 14,820,800 | 1,482.080 |
| 10,000 | coupled | 30,422,698 | 3,042.270 | 15,146,416 | 1,514.642 |
| 100,000 | uncoupled | 253,970,683 | 2,539.707 | 148,208,000 | 1,482.080 |
| 100,000 | coupled | 237,174,519 | 2,371.745 | 151,408,000 | 1,514.080 |
| source eval (2M calls) | isolated | 20,368,565 | 5.092 / call | 0 | 0.000 |

### Timing delta (coupled − uncoupled)

| Workload | ns / chunk-step delta | Relative |
|---|---:|---:|
| 1,000 | `+605.096` | `+9.04%` |
| 10,000 | `+449.614` | `+17.34%` |
| 100,000 | `−167.962` | `−6.61%` |

### Allocation delta

| Workload | Bytes / chunk-step delta |
|---|---:|
| 1,000 | `+32.000` |
| 10,000 | `+32.562` |
| 100,000 | `+32.000` |

---

## 3. Interpretation

### Timing is noise-dominated

The coupled path is slower by ~9% and ~17% at the two smaller workloads but **faster** by ~6.6% at
the largest workload. A genuine per-chunk cost cannot change sign with workload size. The largest
workload is also the most reliable measurement (100,000 chunk-steps, 1,000 integration steps), and it
shows no measurable slowdown. The conclusion is that **wall-clock overhead is below the measurement
noise of this headless harness**; the small-workload differences are warm-up/GC noise, not a
systematic cost.

This is consistent with the implementation: the coupled path performs one pure read plus two
multiplications and two saturating divisions per chunk-step, and the attribution collector is
`null` in production.

### Allocation is the one exact, reproducible cost

Allocation is measured exactly and is stable across workloads:

```
coupled − uncoupled ≈ +32 bytes per chunk-step
```

The uncoupled path allocates `≈1,482–1,484 B/chunk-step`; coupling raises this by `≈2.2%`. The
`+32 B` is a constant per chunk-step, not a growing cost, and the source itself allocates **zero**
(`source_eval` row: `0` bytes over 2M calls). The extra allocation comes from the coupled
`integrateCopy` call path, not from the source arithmetic.

### Isolated source cost

```
5.092 ns per source-function call
```

Two gain evaluations (Memory and Depth) were timed per iteration, so this is an upper bound on the
per-chunk-step arithmetic cost of the source. At 100 chunks this is `≈0.51 µs` per integration step,
i.e. `≈0.0002%` of the 0.25 s integration interval.

### Headless per-interval estimate (clearly non-live)

At the largest workload, the coupled path costs `≈2,372 ns/chunk-step`. For 100 chunks that is
`≈0.237 ms` per integration step. Integration runs every 5 ticks (`0.25 s`), so this is
`≈0.095%` of the integration interval in a headless JVM before any Minecraft tick work is added.
This is an arithmetic estimate from headless data, **not** a live MSPT measurement.

---

## 4. Where the cost can and cannot come from

| Component | Cost |
|---|---|
| Source arithmetic (`memorySource`, `depthSource`) | `≈5.09 ns/call`, zero allocation |
| Provider sample (`peekLocal` + mapping) | one map lookup + a few multiply/adds; no allocation |
| `FieldAttribution` collector | **not allocated in production** (`null`) |
| Extra `integrateCopy` overload dispatch | constant `+32 B/chunk-step` |
| Persistent state | **none added** |

The design deliberately keeps the hot path free of allocation and attribution. The only measured
systematic cost is the constant `+32 B/chunk-step` associated with the coupled call path.

---

## 5. Scaling

- **Per chunk:** the source is O(1); it does not scale with ecological variable count because the
  ecological mapping is computed once per sample, not per substrate term.
- **Per chunk count:** cost is linear in loaded chunks, like the existing integration; there is no
  new per-region or per-world structure.
- **Per integration step:** exactly one sample per chunk; no per-tick or per-substep resampling.
- **Per elapsed time:** no growth with world age; the source owns no accumulator.

---

## 6. Verdict

| Property | Result |
|---|---|
| Wall-clock overhead | **No measurable systematic cost** above harness noise |
| Allocation | **Exact, constant `+32 B/chunk-step`** (`≈2.2%` of existing per-step allocation) |
| Source arithmetic | `≈5.09 ns/call`, zero allocation |
| Complexity | O(1) per chunk-step, linear in chunks |
| Persistent growth | **none** |
| Live server / TPS / MSPT | **NOT EXERCISED** |

The coupling is performance-neutral within measurement noise and adds only a small, constant
allocation per chunk-step. No live performance claim is made.
