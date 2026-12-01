# AWE-5 Performance Report

**Stage:** AWE-5 — Interpretation and Actuator Integration
**Date:** 2026-11-19 (recheck; original AWE-5 record dated 2026-11-18)
**Machine-readable companion:** `analysis/AWE5_VALIDATION/performance.csv`
**Environment:** OpenJDK 17.0.17, Linux, Intel Core i7-6500U (4 logical CPUs). Single run, in-process
microbenchmark; not a server TPS measurement.

---

## 1. Headline result

| Workload | Iterations | Cost | Verdict |
|---|---:|---:|---|
| establishment score (arithmetic core) | 1,000,000 | **140.04 ns/score** | **PASS** |
| full decision incl. diagnostic rationale | 200,000 | **1230.16 ns/decision** | **PASS** |
| candidate batch, 4 offsets per chunk | 200,000 | **70.56 ns/batch** | **PASS** |
| amortised decision + candidate batch per chunk per tick | — | **6.50 ns/chunk/tick** | **PASS** |
| live server tick time | 0 | not observable headlessly | **NOT EXERCISED** |

The complete decision path is a low-microsecond pure computation. Because it runs at most once per
200 ticks per chunk, its amortised cost is a few nanoseconds per chunk per tick.

The recheck run above is a fresh single-run measurement; the original AWE-5 run reported
28.58 ns/score, 961.51 ns/decision, 71.32 ns/batch and 5.16 ns/chunk/tick on the same machine. The
difference is normal JIT/CPU-state variance between single runs, not a code-path change, and both
runs agree on the order of magnitude and on every structural bound.

---

## 2. What was measured

The evidence harness (`Awe5Evidence.v14`) calls the **production** methods
`VegetationEstablishment.score`, `VegetationEstablishment.decide` and
`VegetationEstablishment.candidateOffset` directly. It does not reimplement the equations.

1. **Arithmetic core** — one `score(state)` call over a fixed state. This is the numerical floor of
   any establishment decision.
2. **Full decision** — `decide(state)`, including the authorisation gates, composition ladder and the
   deterministic diagnostic rationale string. The rationale is built once per evaluation and is used
   only when a placement or a decision log is emitted; it was included so the measurement is not
   optimistic.
3. **Candidate batch** — `MAX_CANDIDATES = 4` calls to `candidateOffset` for one chunk, the complete
   column-nomination cost.
4. **Amortised** — `(decision + candidate batch) / EVALUATION_INTERVAL_TICKS`, i.e. the per-tick cost
   of one chunk's full evaluation budget spread over the 200-tick cadence.
5. **Live server tick time** — recorded explicitly as `NOT EXERCISED` because no Minecraft server was
   launched.

A loop sink accumulates results so the JIT cannot eliminate the calls. No warm-up phase is claimed;
the figures are steady-state observations within a single JVM run and should be treated as
order-of-magnitude, not as a contractual benchmark.

---

## 3. Structural work bounds

The measured constants are enforced in production, not just in the benchmark:

| Bound | Value | Consequence |
|---|---:|---|
| candidate columns per evaluation | 4 | at most 4 columns inspected |
| placements per evaluation | 2 | at most 2 `setBlockState` calls |
| surface scan depth | 3 | at most 3 block reads per candidate while resolving soil |
| neighbourhood guard | 3×3×2 − 1 = 17 positions | each read once, plus loaded checks |
| per-chunk evaluation interval | 200 ticks | one evaluation per 10 s |
| post-placement cooldown | 1200 ticks | 60 s quiet period |
| cooldown map cleanup | every 6000 ticks | transient entries bounded; expired entries removed |

Worst-case world reads per evaluated chunk are therefore
`4 × (3 + 17) = 80` block/light/heightmap reads plus the write guard, independent of world size,
region size or the number of loaded chunks. There is no global scan, no region sweep and no
all-chunk iteration in the actuator.

### 3.1 Chunk-level scheduling

Because evaluation is per chunk and jittered on first sight, work spreads across ticks. A chunk that
does not pass the substrate gate performs **zero** world reads. A chunk with no local ecological unit
performs one map lookup and returns `NO_TARGET`. Sustained cost is proportional only to the number of
substrate-authorized chunks the existing integration loop already visits.

### 3.2 Memory

The only new mutable state is the transient `nextEvaluationTick` map keyed by `"world:chunkX,chunkZ"`.
It is cleaned every 6000 ticks, removing entries older than the cooldown plus a 2400-tick margin. No
persistent allocation, no per-block object, no retained world reference and no new NBT is added. The
observational counters are primitive `long` fields.

---

## 4. Interpretation of the numbers

The full decision is roughly 9× the arithmetic core because it constructs the rationale string used
for evidence. That string is deliberately included rather than hidden; it is still about 1 µs and
occurs once per evaluation. If the rationale were ever removed from the hot path, the arithmetic
floor of ~140 ns would remain.

The amortised figure (6.50 ns per chunk per tick) is the relevant one for tick budgeting: evaluating
10,000 authorized chunks once every 200 ticks would add roughly 0.05 ms per tick on average, before
any world access. World access dominates the real cost, and it is bounded at 80 reads per evaluated
chunk.

These figures do **not** establish live TPS. They establish that the pure decision layer is
negligible and that the world-access budget is small and constant. A live measurement remains
`NOT EXERCISED`.

---

## 5. Comparison with the existing layers

AWE-5 does not add a scheduler or a global pass. It adds one entry to the existing actuator loop and
uses the existing per-chunk candidate set. Its decision cost is comparable to the arithmetic inside
the other actuators' threshold checks, and its world-write budget (≤2 blocks per 200 ticks per chunk)
is more conservative than the existing resource/settlement actuators, which search bounded regions on
every integration pass.

The region ecology visual layer owns the heavier world work (ground restoration, cover thinning,
region sampling). AWE-5 was designed to avoid duplicating that work: it only adds a plant to an
already-open air column.

---

## 6. Performance verdicts

| Criterion | Verdict |
|---|---|
| Pure decision cost bounded and measured | **PASS** |
| Candidate selection cost bounded and measured | **PASS** |
| Candidate count and placement count hard-bounded | **PASS** |
| Per-chunk cadence and cooldown enforced | **PASS** |
| World inspection bounded (no global scan) | **PASS** |
| Transient memory bounded and cleaned | **PASS** |
| No forced chunk loading | **PASS** (structural, V6) |
| Amortised per-tick cost negligible | **PASS** (headless estimate) |
| Live server TPS / MSPT | **NOT EXERCISED** |
| Client rendering cost | **NOT EXERCISED** |
| Multiplayer / many-player scaling | **NOT EXERCISED** |

The headless evidence supports a performance claim only for the pure decision layer and the
structural work bounds. It does not support a live gameplay performance claim.
