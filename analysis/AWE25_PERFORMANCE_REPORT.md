# AWE-2.5 Performance Report

**Evidence:** `analysis/AWE25_VALIDATION/performance.csv` (`performance.sha256`)
**Recorded digest:** `e9f06193961d28e6a56f81cc8181ef02e8b17f096f505b22df50112019cffc7d`
**Baseline comparison:** `analysis/AWE2_VALIDATION/performance.csv` (unmodified)
**Verdict:** headless engineering **PASS**; Minecraft tick performance **NOT EXERCISED**

---

## 1. Method

The measurements are headless JVM benchmarks of the production classes, not Minecraft server ticks.
No server was launched, no world was loaded, and no chunk is force-loaded. The harness is
`Awe25Evidence.performance(...)` in the reference source set; it calls
`EnvironmentalProcess.step` followed by `SuccessionProcess.step` exactly as production does.

Environment:

| Item | Value |
|---|---|
| JVM | OpenJDK 17.0.17 |
| CPU | Intel Core i7-6500U @ 2.50 GHz |
| Logical processors | 4 |
| Workload | 100 steps per chunk count, warm-up 1000 updates |
| State mix | 6 fixed contexts, deterministic varied states |
| Allocation source | `com.sun.management.ThreadMXBean.getCurrentThreadAllocatedBytes` |

Each reported update is one `(EnvironmentalProcess.step + SuccessionProcess.step)` pair on one
chunk-local state at `dt=0.5 s`.

## 2. Results

### 2.1 Combined AWE-2 + AWE-2.5

| Chunks | Updates | Total (ns) | ns/update | Updates/s | Allocated B/update |
|---:|---:|---:|---:|---:|---:|
| 1,000 | 100,000 | 95,215,727 | 952.16 | 1,050,247 | 576.00 |
| 10,000 | 1,000,000 | 731,710,018 | 731.71 | 1,366,662 | 576.00 |
| 100,000 | 10,000,000 | 6,842,854,872 | 684.29 | 1,461,378 | 576.00 |

The per-update cost is bounded and essentially independent of the number of chunk states. The
higher small-workload figure includes remaining warm-up/JIT effects; the 100k figure is the stable
one.

### 2.2 Succession-only marginal cost

| Chunks | Updates | ns/update | Updates/s | Allocated B/update |
|---:|---:|---:|---:|---:|
| 100,000 | 10,000,000 | 390.87 | 2,558,386 | 320.00 |

AWE-2.5 alone is about `391 ns/update`. The combined cost is about `684 ns/update`, so the marginal
succession cost is roughly comparable to the AWE-2 process itself rather than an order of magnitude
larger.

### 2.3 Region lifecycle

One region step selects two chunks (`CHUNKS_PER_REGION = 2`):

| Workload | Chunks/step | ns/region step | Regions/s |
|---|---:|---:|---:|
| region_combined | 2 | 1,368.57 | 730,689 |

This is a derived figure from the 100k per-update cost, not a separate scheduler measurement. It
shows that the region path adds no world-size-proportional term.

### 2.4 Serialization

| Workload | States | ns/state | States/s | Bytes/state |
|---|---:|---:|---:|---:|
| environment only (`EnvironmentalState`) | 5,000 | 8,499.11 | 117,659 | 110 |
| local unit (`LocalEcologyState`: environment + succession) | 5,000 | 11,927.25 | 83,842 | 332 |

The combined local unit costs about `1.51×` the environment-only write and adds `222` uncompressed
bytes per state. This is bounded: it is a fixed compound of scalars, not history.

### 2.5 Retained heap

| Object graph | Count | Bytes/state |
|---|---:|---:|
| `LocalEcologyState` (environment + succession + local fields) | 200,000 | 203.55 |
| AWE-2 `EnvironmentalState` (recorded baseline) | 200,000 | 74.97 |

The combined local unit adds about `129` bytes per state over the AWE-2 environment object. At
100,000 chunk-local units this is on the order of `13 MB` of retained state for the added graph,
before normal JVM object overhead variation.

## 3. Comparison with AWE-2

AWE-2 recorded `289.17 ns/update` at 100k chunks (environment only). The combined AWE-2 + AWE-2.5
figure is `684.29 ns/update`, a ratio of `2.37×`. The succession-only marginal is `390.87 ns/update`.

The comparison is indicative, not a controlled A/B benchmark: the AWE-2 run and the AWE-2.5 run are
separate JVM invocations on the same machine. The useful conclusion is that the combined process is
within a small constant factor of AWE-2 and remains linear in chunk count.

## 4. Interpretation and limits

- **No Minecraft tick claim.** These numbers do not include server tick scheduling, chunk loading,
  world access, block mutation, entity ticking, garbage-collector pauses under a live heap, or the
  rest of the mod. They must not be presented as measured gameplay TPS or MSPT.
- **Bounded work per call.** Each call clamps elapsed time to 30 s and uses at most 60 substeps of
  0.5 s, so the worst-case work per chunk step is fixed.
- **No world-size-proportional allocation.** The process allocates a fixed small report/record set
  per call; there are no lists or maps proportional to world size in the hot path.
- **Allocation is non-zero.** The combined path allocates about `576 B/update` in this harness,
  largely from small records and a four-element competitive-advantage array per substep. It is
  bounded per update, not cumulative.
- **GC and JIT sensitivity.** Absolute timings vary between runs. The digests in this report cover
  the recorded run; re-running the harness will change `performance.csv` and its digest, which is why
  AWE-2's performance evidence was not regenerated.

## 5. Verdict

| Criterion | Verdict |
|---|---|
| Succession update cost per chunk measured | **PASS** (headless) |
| Allocation per update measured | **PASS** (headless) |
| Memory overhead per state measured | **PASS** (headless) |
| Serialization overhead measured | **PASS** (headless) |
| Region lifecycle overhead measured | **PASS** (derived) |
| 1,000 / 10,000 / 100,000 chunk workloads | **PASS** (headless) |
| Combined AWE-2 + AWE-2.5 cost measured | **PASS** (headless) |
| Comparison with AWE-2 recorded measurements | **PASS** (indicative) |
| Actual Minecraft tick performance | **NOT EXERCISED** |
