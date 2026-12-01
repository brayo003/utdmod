# PHASE 7 PERSISTENCE PERFORMANCE IMPACT

**Status: structural analysis only. No benchmark, profiler, heap dump, NBT size measurement or
save-latency measurement was run in Phase 7.**

This report must not be read as evidence that persistence is fast or slow. It identifies the
operations whose complexity changed and the measurements still required.

---

## 1. Scope and definitions

Let:

- `N` = number of distinct chunk positions retained in `ChunkTensionData` maps;
- `N_u` = size of the union of all per-chunk maps (may exceed the old substrate-only count);
- `L` = number of loaded substrate chunks integrated this step;
- `R` = number of live regions in a refresh;
- `C` = number of distinct predecessor regions overlapping one new component;
- `I` = number of identities tracked in the ecology cache window.

Before Phase 7, serialization iterated only `substrateStates`; legacy chunk-only records were
silently lost. After Phase 7, serialization must include the union, so `N_u >= N_substrate`.

---

## 2. Changed complexity

| Operation | Before | After | Structural impact |
|---|---|---|---|
| `writeNbt` position collection | `O(N_substrate)` | `O(8N_u)` set insertions + `O(N_u log N_u)` sort | Small relative to NBT tree allocation; grows with union size |
| `writeNbt` per-record NBT | ~20 doubles + ints | Same + `lastAccessMs` long + version int | ~8–16 extra bytes per record before key names/compression |
| `writeNbt` quarantine | None | `O(Q)` copy/re-emit | `Q` = unsupported raw records; normally 0 |
| `fromNbt` version handling | None | `O(1)` per record | Negligible |
| `fromNbt` timestamp | `touch()` (wall clock write) | read `long` or one `currentTimeMillis()` per legacy record | Negligible, and removes a mutation during load |
| `fromNbt` substrate restore | `O(N)` | `O(N)` | Unchanged |
| Region identity assignment | Best-overlap scan, no claimed set | Overlap count `O(chunks)` + candidate sort `O(C log C)` per component + set operations | Small versus region BFS/aggregation; `C` is small |
| Region lifecycle comparison | `R` stream scans on ephemeral id | `O(R)` identity map + `O(R²)` containment checks for merges | Pre-existing merge checks dominate; identity map is minor |
| Ecology cache eviction | None (unbounded maps) | Every 200 ticks, `O(I)` scan | Bounds a previously unbounded leak; adds a periodic small scan |
| TTL pruning | Same `O(N)` scan | Same | No complexity change |

### 2.1 Why `writeNbt` is the main new cost

The union and sort are cheap compared with building and writing the NBT tree, but both scale with
the retained set. The important correctness gain is that chunk-only records are no longer silently
dropped. The important risk is that a world with many chunk-only records now writes more records
than before; this is the intended trade-off, not an accidental regression.

### 2.2 Identity assignment

For each component, `assignIdentity`:

1. iterates the component's chunks once to count predecessor overlap;
2. sorts the distinct overlapping predecessors;
3. walks the sorted list until an unclaimed identity is found.

Total work is roughly `O(sum(chunks) + sum(C log C))`. Region refresh also performs a BFS and
aggregate arithmetic over the same chunks, so identity assignment is not expected to dominate.
This is an inference from structure, not a measurement.

### 2.3 Ecology eviction

`pruneRetiredIdentityCaches` runs inside the existing every-200-tick ecology summary block. It scans
`lastSeenTickByIdentity` and removes entries absent beyond 6000 ticks. This changes memory growth
from unbounded to bounded by identities seen in the recent window, at the cost of a periodic `O(I)`
scan. Live identities are always retained.

---

## 3. What was not measured

`[ABSENT]` in Phase 7:

1. `N`, `N_u` and `L` distributions in a real session;
2. `writeNbt` / `fromNbt` wall time and allocated bytes;
3. NBT payload size and compressed region-file growth;
4. autosave-induced tick latency or GC pause;
5. heap footprint of `substrateStates`, modal maps and quarantine;
6. prune duration and records removed per run;
7. region-refresh wall time with and without identity assignment;
8. ecology eviction scan time;
9. any p50/p95/p99 result;
10. any comparison against the pre-Phase 7 build.

Missing measurements are not evidence of zero cost.

---

## 4. Required benchmark plan

The pre-Phase 7 audit (`/tmp/opencode/phase7_preinvestigation/PERSISTENCE_PERFORMANCE_AUDIT.md`)
already defines the cases. They remain unexecuted:

| ID | Scenario | Purpose |
|---|---|---|
| T-PF-1 | Stationary player, no new chunks | Isolate `O(N)` snapshot/save cost |
| T-PF-2 | Continuous exploration for 45 min | Measure retention and save growth |
| T-PF-3 | 10,000 retained chunks, force save | Autosave spike |
| T-PF-4 | Restart every 10 min for 2 h | Verify durable TTL actually bounds growth |
| T-PF-5 | Ecology enabled, 1,000 region lifecycles | Cache/eviction behaviour |
| T-PF-6 | Prune with high-tension/contamination guards | Retention effectiveness |

Instrumentation to add behind the existing diagnostics facility:

- `retained_chunks`, `union_chunks`, `loaded_substrate_chunks`;
- `write_nbt_ns`, `nbt_bytes`, `chunks_written`;
- `from_nbt_ns`, `chunks_loaded`, `quarantined_chunks`;
- `prune_ns`, `pruned_chunks`;
- `region_refresh_ns`, `region_count`, `identity_claims`;
- `ecology_map_sizes`, `identity_evictions`;
- `tick_overrun_count`.

Pass criteria should come from the project's tick budget, not from this report. A reasonable
starting point is p99 autosave pause below 50 ms and no sustained >5% tick overrun, but that is a
proposal, not an established project threshold.

---

## 5. Risk assessment

| Risk | Assessment |
|---|---|
| Field integration cost changed | **No** — equations, cadence and candidate filtering unchanged |
| Save time increased slightly per record | **Structurally expected** — timestamp/version fields and union records; unmeasured |
| Save time increased with chunk-only records | **Intentional** — preserving data that was previously lost |
| Identity assignment adds material refresh cost | **Unlikely** — small candidate sets; unmeasured |
| Ecology caches still grow | **Reduced** — grace-window eviction; bounded by recent identities |
| Quarantine grows without bound | **Possible if a world repeatedly loads unsupported records**; no compaction policy |
| TTL pruning now works across restarts | **Correctness improved**; may remove more old records than before, which is intended |

---

## 6. Status

| Aspect | Status |
|---|---|
| Complexity analysis | **Structurally inspected** |
| Field-path performance | **Unchanged by source inspection; not measured** |
| Save/load performance | **Structurally inspected; Not measured** |
| Memory benefit of cache eviction | **Structurally inspected; Not measured** |
| Benchmark execution | **Not performed** |
| Performance verdict | **No claim made** |
