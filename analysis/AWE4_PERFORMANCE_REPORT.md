# AWE-4 Performance Report

Scope: headless engineering benchmark of the AWE-4 snapshot, litter-exchange planning and commit
path. No Minecraft server or client was launched. Live-gameplay TPS and rendering cost are
**NOT EXERCISED**.

## 1. Method

Harness: `simulation_lab/reference/java/com/utdmod/ecology/Awe4Evidence.java`, SP18 and the
`benchmark` helper.

For each workload the harness:

1. creates a square chunk lattice of `n` locations;
2. seeds a deterministic, heterogeneous litter field;
3. warms the path once;
4. times three phases separately:
   - snapshot capture (`captureSpatialSnapshot`);
   - exchange planning (`planLitterExchanges`);
   - commit (`commitLitterExchanges`);
5. repeats 10 rounds for `n ≤ 256`, 3 rounds for `n = 1024`, and 1 round for `n = 10,000`;
6. writes `analysis/AWE4_VALIDATION/performance.csv`.

Timing uses `System.nanoTime()` in a single JVM. Nothing is pinned, no JIT warmup beyond one pass is
performed, and the Gradle daemon and host CPU are shared. Results are indicative, not a
service-level guarantee.

Environment: Linux, OpenJDK 17, Gradle 8.6, Fabric Loom 1.4.6, Minecraft 1.20.4 mappings (compile
only, not launched).

## 2. Latest recorded run

From `analysis/AWE4_VALIDATION/performance.csv`:

| Workload | Locations | Rounds | Snapshot ns | Plan ns | Commit ns | Total ns | ns/location | Pairs/round | Events |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| grid_2 | 2 | 10 | 6,385 | 32,083 | 7,697 | 46,165 | 2,308.3 | 1 | 10 |
| grid_16 | 16 | 10 | 78,913 | 521,719 | 39,813 | 640,445 | 4,002.8 | 24 | 240 |
| grid_256 | 256 | 10 | 1,167,486 | 59,651,033 | 1,355,821 | 62,174,340 | 24,286.9 | 480 | 4,800 |
| grid_1024 | 1,024 | 3 | 19,154,154 | 54,419,965 | 20,261,813 | 93,835,932 | 30,545.6 | 1,984 | 5,952 |
| grid_10000 | 10,000 | 1 | 59,197,231 | 202,827,425 | 32,063,204 | 294,087,860 | 29,408.8 | 9,900 | 9,900 |

`Pairs/round` is the mean planned pair count. `Events` is the number of commits that moved a
non-zero amount across all rounds. At 1,024 and 10,000 locations every planned pair moved a
non-zero amount (`1984×3 = 5952`, `9900×1 = 9900`).

## 3. Run-to-run variance

The same harness was run seven times. `ns/location` is noisy, especially at large `n` and with a
single round:

| Locations | Run A | Run B | Run C | Run D | Run E | Run F | Run G (latest) | Median | Observed range |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | 2,072.9 | 3,807.6 | 2,208.6 | 7,110.6 | 3,381.4 | 2,535.3 | 2,308.3 | 2,535.3 | 2,072.9–7,110.6 |
| 16 | 4,039.1 | 4,174.1 | 3,534.6 | 5,750.6 | 4,672.7 | 3,168.7 | 4,002.8 | 4,039.1 | 3,168.7–5,750.6 |
| 256 | 13,402.0 | 15,029.3 | 9,070.2 | 20,021.4 | 10,420.7 | 8,735.6 | 24,286.9 | 13,402.0 | 8,735.6–24,286.9 |
| 1,024 | 26,048.6 | 26,450.7 | 15,201.4 | 20,883.2 | 22,288.8 | 16,814.1 | 30,545.6 | 22,288.8 | 15,201.4–30,545.6 |
| 10,000 | 9,821.2 | 11,207.2 | 11,184.9 | 10,233.0 | 18,288.1 | 31,248.6 | 29,408.8 | 11,207.2 | 9,821.2–31,248.6 |

The spread is dominated by JVM warmup and GC at the larger sizes. The 10,000-location case runs a
single round, so it includes almost all of the class-loading and allocation warmup. The small
workloads are dominated by fixed overhead and are not a useful per-location figure.

No regression is inferred from comparing individual runs; only the order of magnitude and the
linear work bound are claimed.

## 4. Complexity

Let `A` be the number of active (selected, loaded) units in one serviced region step and `P` the
number of planned unordered pairs.

| Phase | Work | Bound |
| --- | --- | --- |
| Snapshot | copy active units + owned loaded cardinal neighbours | `O(A + 4A) = O(A)`, at most `A + 4A` copies |
| Planning | 4 directions per stepped unit, hash-deduplicated pairs | `O(4A) = O(A)` |
| Commit | one apply per unique pair | `O(P)`, `P ≤ 2A` |

In production `A ≤ CHUNKS_PER_REGION = 2`, so one region step copies at most 10 units and commits at
most 8 pairs (the 2×1 active pair plus their boundary edges). That work is constant with respect to
world size.

The server services one region per `REGION_STEP = 4` ticks, so the aggregate cost is proportional
to the number of live regions, not to the number of loaded chunks or world volume. There is:

- no full-world scan;
- no unbounded neighbour search;
- no per-tick iteration over `localEcologyByChunk` (the map is only keyed lookups);
- no additional scheduler.

## 5. Memory

`estimated_bytes_per_location = 320` in the CSV is an analytical planning figure, not a measured
allocator result. It is intended to cover the order of magnitude of:

- one retained `LocalEcologyState` (environment + succession + bookkeeping);
- its `LocalKey` and `HashMap` entry share;
- its share of a plan record during a region step.

During a step the snapshot holds a defensive copy of each participating state, so peak live state
is roughly twice the steady-state estimate. The practical planning envelope is therefore on the
order of a few hundred bytes per retained unit, plus the snapshot's transient duplication.

Bounding values:

- `MAX_LOCAL_UNITS = 32768`;
- 32,768 × 320 B ≈ 10.5 MB steady-state order of magnitude;
- transient snapshot duplication for a production region step is at most 10 units, i.e.
  negligible, not a whole-map copy.

Observed `heap_used_bytes` in the CSV is the JVM-observed delta before/after seeding and is
dominated by allocation and GC; it is reported for transparency, not used as the estimate. Values
ranged from `0` (no observable delta) to `8,388,608` bytes for 10,000 locations.

## 6. What is not measured

- Minecraft chunk sampling (`MinecraftEnvironmentContextSource`) and block mutation
  (`applySuccessionAction`);
- AWE-3 substrate integration and its sampling overhead;
- server tick time, TPS, GC pauses in a live world;
- multi-region contention in a real server tick;
- rendering, client cost, or player-visible behaviour;
- long-session memory growth under real chunk churn.

AWE-4 adds a bounded snapshot, a bounded plan and a bounded commit to an existing per-region step.
No claim is made that live TPS is unchanged; that requires a separate live campaign, which was out
of scope.

## 7. Verdict

| Claim | Verdict |
| --- | --- |
| Work per region step is bounded and independent of world size | PASS (engineering) |
| No global scan, no unbounded neighbour search | PASS (engineering, SP18) |
| Pair planning scales linearly with participating units | PASS (engineering) |
| Memory is bounded by `MAX_LOCAL_UNITS` plus a small transient snapshot | PASS (analytical) |
| Live gameplay performance | NOT EXERCISED |
| Server TPS impact | NOT EXERCISED |
