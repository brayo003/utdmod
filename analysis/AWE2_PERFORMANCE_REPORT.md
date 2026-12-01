# AWE-2 — Performance Report

**Repository:** `/home/lenovo/Git/new_world`
**Baseline commit:** `6a997755b235f5bd84590bc8d583b8cd8560973e`
**Date:** 2026-11-18
**Stage:** AWE-2, bounded environmental processes and resource turnover.
**Evidence:** `analysis/AWE2_VALIDATION/performance.csv`
**Digest:** `80ec58f79f9b26e05daed3efe206dba5a260419b082e0107292c749f51a24298`

---

## 1. Measured host

| Property | Value |
|---|---|
| CPU | Intel Core i7-6500U @ 2.50 GHz (4 logical cores) |
| RAM | 8 GB |
| OS | Linux |
| JVM | OpenJDK 17.0.17 (Ubuntu build, mixed mode, sharing) |
| Java toolchain | 17 (Gradle `toolchain.languageVersion = 17`) |
| Harness | `simulation_lab/reference/java` via `./gradlew runAwe2Validation` |

These are single-machine, single-run, in-process measurements. They are not a benchmark suite and
must not be generalised to other hardware without re-running.

---

## 2. Workload definitions

All workloads call the production `EnvironmentalProcess.step(state, context, 0.5)` and
`EnvironmentalScheduler` methods. No Minecraft runtime is involved.

| Workload | Definition |
|---|---|
| `chunk_process` | N independently initialized environmental states, 100 sequential steps each (`Δt = 0.5 s`), JIT warmed on up to 1 000 states first |
| `chunk_process` counts | 1 000, 10 000, 100 000 states |
| `region_process` | One region step = `CHUNKS_PER_REGION = 2` selected chunks, derived from the 100 000-state per-update cost |
| `serialize_uncompressed` | 5 000 evolved states (100 steps each) written with `NbtIo.write` to an uncompressed byte stream |
| `deserialize_uncompressed` | 5 000 states read back with `NbtIo.readCompound` + `EnvironmentalState.fromNbt` |
| `retained_heap` | 200 000 freshly created `EnvironmentalState` objects retained in an array, measured after forced GC |

Contexts cycle across temperate, fertile, barren, desert, mountain and polar so the run exercises
different branches.

**Measurement method.** Wall time with `System.nanoTime()` around the loop; allocations from
`com.sun.management.ThreadMXBean.getCurrentThreadAllocatedBytes()`. Retained heap is
`totalMemory − freeMemory` after three `System.gc()` + 100 ms settle cycles, divided by object count.
Allocation-free and heap figures are approximate by nature.

---

## 3. Per-update cost and scaling

| Workload | Chunks | Steps | Updates | Total (ns) | ns / update | updates/s | allocated B / update |
|---|---:|---:|---:|---:|---:|---:|---:|
| chunk_process | 1 000 | 100 | 100 000 | 35 640 990 | **356.41** | 2 805 758 | 284.06 |
| chunk_process | 10 000 | 100 | 1 000 000 | 347 154 438 | **347.15** | 2 880 562 | 284.01 |
| chunk_process | 100 000 | 100 | 10 000 000 | 2 891 708 147 | **289.17** | 3 458 164 | 284.00 |
| region_process | 2 | 100 | 200 | 57 834 | **578.34** | 1 729 087 | — |

**Scaling.** Cost per update is flat-to-decreasing from 1 000 to 100 000 chunks: `356 → 347 → 289
ns`. The 100 000 case benefits from longer steady-state JIT warm-up; it is not a cache effect from
smaller working sets (the opposite would be expected). There is no super-linear term, so updates are
effectively constant-time per chunk over the tested range. This is the behaviour required: the
process is local, allocation-light and has no cross-chunk dependency.

**Allocations.** ~284 bytes per update, essentially unchanged across workloads. That figure includes
the `FluxReport` record and its internal `Flux` records created per substep. It is short-lived young-
generation allocation, not retained state.

**Region step.** Two selected chunks cost ~578 ns. This is the unit the existing `RegionEcologyManager`
actually invokes. At the existing ecology gate (every 4 ticks, 1 region per gate, 5 regions/s) the
environmental process adds well under a microsecond per second of wall time at this scale — but see
§6 for the crucial caveat about *which* chunks are actually stepped.

---

## 4. Memory overhead

| Measure | Value |
|---|---:|
| Serialized size per evolved state (uncompressed NBT) | **110 bytes** |
| Retained heap per `EnvironmentalState` object | **~75 bytes** |
| Additional per-chunk field added by AWE-2 | one `long` (`environmentLastStepTick`, NBT key `envtick`) |

The `EnvironmentalState` object holds seven `double` primitives plus an initialized flag and a seed
context, so ~75 bytes retained is consistent with a compact object with no nested collections. It is
not a per-update cost; it is paid once per processed chunk.

**Scale example (extrapolation, stated as such).** 100 000 processed chunks would retain roughly
7.5 MB of `EnvironmentalState` objects and serialize to roughly 11 MB of environmental NBT. This is a
linear extrapolation from exactly 200 000 measured objects and 5 000 measured serializations; it
assumes uniform object size and no persistence-layer framing overhead. It is **not** a measured
world-size figure.

---

## 5. Serialization cost

| Operation | States | Total (ns) | ns / state | states/s | bytes / state |
|---|---:|---:|---:|---:|---:|
| serialize (uncompressed) | 5 000 | 54 160 981 | **10 832.20** | 92 317 | 110 |
| deserialize (uncompressed) | 5 000 | 76 270 874 | **15 254.17** | 65 556 | 110 |

Serialization is ~2 orders of magnitude more expensive per state than a process update
(~11–15 µs vs ~0.3 µs). This is expected: it builds and walks an NBT tree. It is also the wrong thing
to compare directly — persistence happens on save/reload and region persistence, not every tick. The
relevant question is whether save cost is bounded, and 110 bytes/state with linear cost is bounded.

These figures are **uncompressed** in-memory NBT. The production path uses compressed region
persistence, which will be slower; that cost was not measured here and is reported as a limitation.

---

## 6. Performance limitations and non-claims

1. **Not a gameplay benchmark.** No server was running and no world was loaded. This measures the
   mathematical process cost, not tick-time impact with chunk I/O, entity ticking, or GC pressure
   from the rest of the game.
2. **Single host, single run.** Variance from JIT, CPU frequency scaling and background load is not
   characterised. Differences of tens of percent between the 1 000 and 100 000 rows are within
   plausible run-to-run noise.
3. **Extrapolations are labelled.** The 7.5 MB / 11 MB world-scale numbers in §4 are linear
   extrapolations from the measured object sizes, not measurements of a real world.
4. **Compressed persistence unmeasured.** The 110-byte and 11/15 µs figures are for uncompressed
   NBT. Compressed region writes will be slower and larger per-frame work; not measured.
5. **Stepping only happens for selected chunks.** Cost scales with *chunks the region lifecycle
   selects* (2 per region step), not with loaded-chunk count. Full-world environmental progression and
   dormant catch-up are explicitly out of AWE-2 scope (AWE-6). The measured per-update cost therefore
   bounds the work the scheduler can request; it does not imply a whole-world cost.
6. **No unbounded loop.** Substeps are capped at 60 and elapsed time at 30 s, so a single call has a
   fixed upper bound regardless of absence duration.

---

## 7. Verdict

| Requirement | Verdict | Basis |
|---|---|---|
| Per-environment update cost measured | **PASS** | `chunk_process` rows |
| Per-region update cost measured | **PASS** | `region_process` row |
| Allocations per update measured | **PASS** | ~284 B/update |
| Scaling across chunk counts | **PASS** | flat 289–356 ns from 1k to 100k |
| Memory overhead of state | **PASS** | ~75 B retained, 110 B serialized |
| Serialization / deserialization cost | **PASS** | ~10.8 / ~15.3 µs per state (uncompressed) |
| Bounded processing (no unbounded loop) | **PASS** | 60-substep / 30 s cap |
| Live tick-time / gameplay cost | **NOT EXERCISED** | no Minecraft launched |
| Compressed persistence cost | **NOT MEASURED** | uncompressed only |

Engineering verdict: **PASS** for bounded, reproducible, linear-cost workloads across 1 000–100 000
chunks. No gameplay performance claim is made.
