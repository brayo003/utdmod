# A6 / OD-01 — MSPT Threshold Proposal

**Status: PROPOSAL ONLY — OD-01 IS NOT ACCEPTED. The owner must approve the threshold.**

Tag legend: `[SRC]` `[TEST]` `[MEASURED]` `[INFER]` `[BLOCKED]` `[RUNTIME-UNVERIFIED]`.

## 1. Why a proposal and not a decision

The spec (§6, §13) forbids adopting the historical suggested threshold of **2 ms/tick at 256 loaded
regions** without owner approval, and forbids lowering a threshold after seeing results. This document
supplies the measured basis for that decision and recommends a value, but marks OD-01 **BLOCKED**.

## 2. Crucial limitation — no live MSPT was measured

`[RUNTIME-UNVERIFIED]` **No live Minecraft server tick timing exists.** The Absolute restrictions bar
launching Minecraft, and the only executable measurement available is the headless AWE-8/AWE-9 scale
harness (`Awe9PerformanceEvidence`, Workstream P). That harness measures the *integrated production
component batch* — environment + succession + endogenous coupling + spatial exchange + substrate
integration + interpretation + actuator dispatch — executed for **all N regions in a single batch**.
It **excludes** Fabric `ServerTickEvents` dispatch, real `ServerWorld` sampling, `RegionManager.refresh`,
the one-region-per-four-ticks production scheduler, disk I/O and real block mutation.

Therefore the values below are an **upper-bound headless proxy**, not MSPT. A live campaign is the only
instrument that can establish true MSPT at a loaded-region count, so OD-01 cannot be closed from these
numbers alone. This is stated explicitly as required.

## 3. Measured headless proxy (`[MEASURED]`)

Source: `analysis/FINAL_PRE_LIVE_CLOSURE/scale/scaling.csv` (Workstream P), metric
`integrated_production_components_tick`, 40 steady-state samples per scale.

| Loaded regions | median | P95 | P99 | max |
|---------------:|-------:|----:|----:|----:|
| 16 | 16.11 ms | 58.07 ms | 79.66 ms | 79.66 ms |
| 64 | 20.99 ms | 44.20 ms | 58.92 ms | 58.92 ms |
| 256 | 66.46 ms | 215.85 ms | 260.92 ms | 260.92 ms |
| 1,024 | 165.91 ms | 229.89 ms | 305.19 ms | 305.19 ms |

Per-region cost (`integrated_cost_per_region`, ns/region-step): 16 → 1,007,164; 64 → 327,954;
256 → 259,608; 1,024 → 162,019 — sub-linear (batch amortisation), i.e. *not* proportional to N.

## 4. Supporting measurements (`[MEASURED]`)

| Metric | 16 | 64 | 256 | 1,024 | Source |
|--------|----|----|-----|-------|--------|
| `substrate_integration_all_regions` median | 3.32 ms | 7.38 ms | 17.01 ms | 51.30 ms | scaling.csv |
| `production_interpretation_service` median | 0.051 ms | 0.103 ms | 0.323 ms | 0.663 ms | scaling.csv |
| `registered_actuator_dispatch_all_regions` median | 40.74 ms | 61.73 ms | 187.89 ms | 605.95 ms | scaling.csv |
| `persistence_serialize_plus_nbt_encode` median | 2.03 ms | 2.28 ms | 7.04 ms | 15.74 ms | scaling.csv |
| `post_gc_used_heap` | 21.13 MB | 21.44 MB | 22.33 MB | 23.16 MB | scaling.csv |
| `dormant_catchup_half_population` median | 6.24 ms | 24.42 ms | 60.49 ms | 203.42 ms | scaling.csv |

Retained substrate-state cardinality at each scale = 2×regions (32 / 128 / 512 / 2,048), all active
(no dormant/expired/archived in the harness workload).

**Note on actuator dispatch:** the harness reports `fake-world actuator exceptions occurred`, so the
actuator timing is diagnostic only, not a live actuator cost. `[INFER]`

## 5. Hardware and JVM conditions

- CPU: 4 available processors (`nproc = 4`); no pinning.
- JVM: OpenJDK 17.0.17+10-Ubuntu-122.04; max heap 2,051,014,656 B (~1.91 GiB);
  args `-Dfile.encoding=UTF-8 -Duser.country=US -Duser.language=en -Duser.variant`.
- OS: Linux 6.17.4 (x86_64).
- Host memory pressure at run time: `free -b` → available ≈ 0.53 GB, swap used ≈ 7.64 GB — a **loaded
  host**, so absolute timings are pessimistic/noisy (variance column is large). Relative scaling is
  more informative than absolute values.

## 6. Measurement methodology

- Warm-up: 8 integrated batch calls per scale. Steady state: 40 samples per scale.
- `System.nanoTime` deltas; per-scale `median/p95/p99/max/variance` computed by the harness.
- Single process, single JVM, no repetitions across processes in this run.
- `analysis/FINAL_PRE_LIVE_CLOSURE/AWE8_RAW_MEASUREMENTS.csv` is the canonical raw table.

## 7. Candidate thresholds (recommendation — not adopted)

Because the headless proxy is an upper bound on per-batch work and the production scheduler executes
only one region per four ticks, a plausible headless *gate* would be: the integrated batch median at
256 regions must stay below one 50 ms tick, i.e. **< 50 ms median at 256 regions** (measured 66.5 ms →
currently **FAILS** this candidate as an unoptimised proxy), and **< 25 ms median at 64 regions**
(measured 21.0 ms → near the gate). A live threshold cannot be recommended from these numbers alone.

**Recommendation:** do not adopt any MSPT number yet. The owner should specify, for a stated
loaded-region count, (a) the target mean MSPT, (b) the P99 tick budget, and (c) the sustained-memory
ceiling; these can only be verified in the separate live campaign. Suggested starting point for owner
consideration (explicitly *not* the historical 2 ms@256): mean ≤ 45 ms and P99 ≤ 60 ms at 256 loaded
regions on comparable hardware, subject to live measurement.

## 8. Cardinality proposal (links to A5)

The retained-state cardinality at scale was 2×regions with all states active. A production cardinality
cap cannot be justified without a measured dormant/expired population, which only exists under live
play; accordingly A5 leaves enforcement unbounded. This is part of the same OD-01 decision.

## 9. Effect on AWE-9 closure

Per spec §12: "If OD-01 remains unapproved, the AWE-9 gate cannot receive an unconditional PASS."
OD-01 is unapproved ⇒ the AWE-9 gate verdict is at best **INCOMPLETE / CONDITIONALLY READY**
(see `AWE8_GATE_VERDICT.md`).
