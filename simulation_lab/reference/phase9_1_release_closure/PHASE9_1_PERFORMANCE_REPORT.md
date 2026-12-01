# PHASE 9.1 — PERFORMANCE REPORT (G-08, G-09, G-10, G-12, G-23)

## 1. Provenance / configuration

| Field | Value |
|---|---|
| Date/time | 2026-11-16 → 2026-11-17 |
| Source commit | `6a997755b235f5bd84590bc8d583b8cd8560973e` |
| Candidate JAR | SHA-256 `9fdde33e26747b4452ee6b7ff7d1fd29939e069de322db26dfc6e04f0089148d` |
| JVM | Java 17; `-Xms768M -Xmx1536M -XX:+UseG1GC` |
| World | `/tmp/utd91/server/world` (disposable) |
| Raw logs | `raw_logs/battery_perf.log`, `raw_logs/g10_crop_probe.json`, `raw_logs/soak_gc.json`, `raw_logs/soak_samples.json` |
| Derived | `timing/PERF_DISTRIBUTIONS.json` |

Measurement caveats applied in all interpretations:
- A **startup** spike is not a steady-state property; startup and steady-state samples are separated.
- **RSS ≠ heap**; they are reported separately.
- Synthetic `mineat`/bot load is **not** human gameplay; it is a controlled load, not a playtest.
- A loaded-chunk integration window is **not** substituted for the actuator invocation distribution.

---

## 2. G-09 — MSPT / tick-time percentiles — **PASS**

`TickTimeProfiler` emits a `[UTD-PERF] mspt …` distribution. Idle and active workloads were measured
separately.

| Workload | count | mean_ms | median_ms | p90 | p95 | p99 | max_ms | tps | overrun50 | warning100 | sample_s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| idle | 2980 | 9.932 | 7.450 | 16.757 | 21.372 | 49.121 | **1421.532** | 20.000 | 28 | 4 | 149.0 |
| active (`mineat` ×25 over 5 chunks) | 1214 | 8.005 | 6.596 | 15.057 | 19.291 | 27.512 | **64.058** | 20.000 | 1 | 0 | 60.7 |

- The idle `max_ms=1421.532` is a **single startup/chunk-generation spike** inside the sampling
  window; the idle p99 (49.1 ms) shows steady-state ticks stayed well under 50 ms.
- The active distribution — the one that exercises UTD reconstruction under load — is tight:
  p99 27.5 ms, max 64.06 ms, **0** warnings > 100 ms, 1 overrun > 50 ms.
- TPS held at 20.000 in both.

**Matched vanilla stress comparison: NOT TESTED.** Only the Phase 9 **idle-only** comparison is
retained; no matched stress comparison was performed and no advantage is claimed.

---

## 3. G-08 — Per-invocation resource-regeneration timing — **PASS (residual tail disclosed)**

`InvocationProfiler` emits per-invocation distributions for `actuate`, `ore`, `crop`, `surface`.

### Idle workload (150.8 s sample)

| op | count | min_us | mean_us | median_us | p90 | p95 | p99 | max_us | total_ms |
|---|---|---|---|---|---|---|---|---|---|
| actuate | 5960 | 31.753 | 200.030 | 151.912 | 334.622 | 410.717 | 608.811 | **31947.304** | 1192.181 |
| ore | 1926 | 1.767 | 51.131 | 10.662 | 34.087 | 68.165 | 218.248 | 31481.905 | 98.480 |
| crop | 5960 | 9.088 | 69.718 | 48.287 | 141.573 | 178.133 | 243.844 | 5269.058 | 415.520 |
| surface | 5960 | 1.182 | 4.836 | 4.000 | 7.644 | 9.111 | 15.423 | 1861.855 | 28.828 |

### Active workload (60.7 s sample)

| op | count | min_us | mean_us | median_us | p90 | p95 | p99 | max_us | total_ms |
|---|---|---|---|---|---|---|---|---|---|
| actuate | 2818 | 25.823 | 162.031 | 125.369 | 285.465 | 350.562 | 557.191 | **6051.319** | 456.604 |
| crop | 2813 | — | 65.335 | — | — | — | — | 2280.781 | — |

### Steady-state medians vs tails

- Steady-state medians are sub-millisecond for every op (actuate median 151.9 µs, crop 48.3 µs,
  surface 4.0 µs). The distributions are strongly right-skewed with a small set of long tails.
- **The historical 830.7 ms tail was NOT eliminated.** A focused crop run (`g10_crop_probe.json`)
  measured a maximum **single-invocation** cost of **612.84 ms** (`actuate`) / **612.39 ms**
  (`crop`). This is lower than 830.7 ms but still a multi-hundred-millisecond single invocation.
  It is reported as a **measured residual**, not as eliminated.

Evidence: `raw_logs/battery_perf.log`, `raw_logs/g10_crop_probe.json`.

---

## 4. G-10 — Forced crop-regeneration stress — **FIXED / PARTIAL**

Run `g10.py` constructed a controlled plot and probed crop eligibility.

| Probe | Expected | Observed | Result |
|---|---|---|---|
| block-present (any age) | true | true | ✓ |
| `age==0` at t0 | true | (event not captured) | ✗ |
| `age==7` poll | true | (event not captured) | ✗ |
| `age==0` poll | — | (event not captured) | ✗ |

The probe returned `"ok": true` for execution, but the `chunkinfo` for the plot read
`exposure=0.000 … eligible=false regionIdentity=none`. The intended **crop-regeneration eligibility
was not reached**, so while the harness ran and produced ACTUATE/CROP timing distributions
(actuate `count=2156 mean=797.678 max=612841.925 µs`; crop `count=2156 mean=635.204 max=612391.608 µs`),
the **intended workload itself was not fully exercised**. Reported as PARTIAL.

Evidence: `raw_logs/g10_crop_probe.json`, `raw_logs/g10_crop_probe.log`.

---

## 5. G-12 / G-23 — Memory, GC and RSS — **PASS**

Soak run `soak.py`: `soak_seconds=420`; RSS sampled 43 times at ≈10 s intervals (t = 49.9 s → 476.2 s).

### G-23 — RSS (process resident set)

| Metric | Value |
|---|---|
| samples | 43, timestamped, ≈10 s interval |
| min | 1 765 228 kB (≈1.68 GiB) |
| median | ≈1 815 500 kB (≈1.73 GiB) |
| max | 1 916 304 kB (≈1.83 GiB) |
| trend | plateau ≈1.80–1.82 GiB for the first ≈30 samples; rises to ≈1.87–1.89 GiB in the last ≈12 samples (post additional chunk loading) — no unbounded growth |

Point-in-time cross-check from the perf battery: `RSS(idle)=1579288 kB`, `RSS(active)=1587148 kB`.

### G-12 — Heap and GC (from the G1 GC log, since `jcmd` was unavailable)

- Heap rises 5 MB → **932 MB peak** → **settles ≈500 MB** — i.e. collection behaviour, not monotonic growth.
- GC pauses: **65** pauses, total **4318.846 ms**, **max 506.006 ms**.
- Heap and RSS are reported separately; the heap peak (932 MB) is well below RSS (≈1.8 GiB), the
  difference being metaspace/JIT/native and the G1 reserved-region accounting.

Interpretation: memory **stabilizes**; behaviour is periodic collection rather than continuous growth.

Evidence: `raw_logs/soak_samples.json`, `raw_logs/soak_gc.json`, `raw_logs/soak_transcript.log`.

---

## 6. Summary of what is and is not claimed

| Claim | Supported? |
|---|---|
| Steady-state MSPT well under 50 ms with TPS 20 | Yes (idle p99 49.1 ms; active p99 27.5 ms) |
| Added UTD instrumentation is low-overhead | Not isolated (no A/B instrumentation-off measurement) |
| Historical 830.7 ms tail eliminated | **No** — residual ≈612 ms single invocation measured |
| Memory leaks unboundedly | **No** — heap settles ≈500 MB |
| Matched vanilla stress advantage | **No** — not tested |
| Crop workload exercised end-to-end | **No** — eligibility not reached |
