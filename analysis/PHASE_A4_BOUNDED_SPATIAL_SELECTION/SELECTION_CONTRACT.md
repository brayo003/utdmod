# Phase A4 — Bounded Spatial Selection Contract

**Component:** `RegionEcologyManager.selectChunks` + `RegionSelectionCursor`
**Scope:** `com.utdmod.ecology`
**Owner decision:** "Bounded cursor, cycle-equivalent (Recommended)"

---

## 1. Problem

The old `selectChunks(region, limit, seed)` copied every member chunk into a list and ran a full
reverse Fisher–Yates shuffle on **every** invocation, then returned the first `limit` entries:

```
List<ChunkPos> all = new ArrayList<>(region.getChunks());
if (all.size() <= limit) return all;
int[] order = identityOrder(all.size());
shuffle(order, seed);                 // O(N) per call, N = region size
return [all.get(order[0]) .. all.get(order[limit-1])];
```

This is O(N) work and one region-sized allocation per region step, which AWE-9 lists as an
unbounded spatial operation (`SPATIAL_SCALING_REPORT.md`, `PRODUCTION_ARCHITECTURE_AUDIT.md`).

## 2. Chosen contract

A persistent per-identity **cycle cursor** replaces the per-call shuffle. The contract below is the
owner-approved governing contract. It is deliberately **cycle-equivalent**, not per-call exact:
per-call exactness is mathematically incompatible with sublinear time (each call needs an
independent O(N) permutation).

### C1 — Normal invocation is O(limit)

A call that does not cross a cycle boundary returns `limit` members and does no region-sized work
and no region-sized allocation.

### C2 — O(N) only on membership change or cycle rollover

The permutation is built (O(N)) **only** when a cursor is first created, when membership changes,
or when the offset reaches the end of the cycle. Every other call is O(limit).

### C3 — Cycle permutation equals the old Fisher–Yates permutation for the cycle seed

The cycle is produced by the **exact** old loop from the same canonical member order
(`new ArrayList<>(region.getChunks())`) and the cycle seed:

```
long state = seed;
for (int i = n - 1; i > 0; i--) {
    state = state * 1103515245L + 12345L;
    int j = (int) ((state >>> 16) % (i + 1));
    swap(order[i], order[j]);
}
```

So the first `limit` entries after a cycle (re)start are identical to the old selection for that
seed.

### C4 — Coverage / conservation

A full cycle selects every member **exactly once**. Over one region step cadence this preserves the
old spatial coverage and work-conservation properties.

### C5 — Determinism

For an identical sequence of `(limit, seed)` calls and identical membership, the output sequence is
identical.

### C6 — Deliberate semantic change (approved)

The old code used a fresh seed every invocation. The cursor uses the seed of the invocation that
**starts** a cycle, then advances offsets within that cycle. On rollover it starts the next cycle
from the rollover call's seed. This is the approved A4 semantic change; it is the only behavioural
difference from the legacy path.

### C7 — Rollover fill order

When a call spans a cycle boundary it returns the tail of the finished cycle followed by the head of
the next cycle, filling exactly `limit`.

### C8 — Small-region and zero-limit behaviour unchanged

- A region with `count <= limit` still returns `new ArrayList<>(region.getChunks())` and allocates
  **no** cursor.
- `limit <= 0` still returns an empty list.

### C9 — O(1) invalidation

A cursor is valid while the region cardinality and the order-independent membership fingerprint
match. The fingerprint is computed once by `Region` at construction; validation never rescans
members.

### C10 — Lifecycle

- Cursors are cleared by `RegionEcologyManager.resetTransientCaches()`.
- Cursors are evicted by `pruneRetiredIdentityCaches(...)` with the other identity caches.
- Cursors are process-local, transient observability state and are **never** read by a simulation
  equation.

### C11 — Unloaded-neighbour exclusion and conservation preserved

The unloaded-chunk filter and the litter-exchange neighbour exclusion in `RegionEcologyManager`
were **not** changed by A4. They operate on the `selectChunks` output exactly as before.

## 3. Reference oracle

`RegionSelectionCursorTest` embeds a literal copy of the old implementation (`legacySelect`,
`legacyPermutation`, `shuffle`) and compares against it with **zero tolerance**:

- first selection of a cycle equals `legacySelect` for the seed (8 seeds incl. extreme values);
- one full cycle equals `legacyPermutation` and covers every member once;
- rollover = old-cycle tail + next-cycle head;
- membership change rebuilds; unchanged membership continues.

## 4. Cost model

| Event | Cost |
|-------|------|
| small region (`count <= limit`) | O(1) + copy of members (unchanged legacy behaviour) |
| `limit <= 0` | O(1) |
| normal cursor call | O(limit) |
| membership change | O(N) rebuild, once |
| cycle rollover | O(N) rebuild, once per full pass |

## 5. Deliberately not changed

- thresholds, coefficients and ecological equations;
- spatial snapshotting, neighbour sampling and litter-exchange semantics;
- the region-step cadence (`REGION_STEP`) and one-region-per-gate scheduling;
- persistence schema and cadence;
- A1/A2/A3 code.
