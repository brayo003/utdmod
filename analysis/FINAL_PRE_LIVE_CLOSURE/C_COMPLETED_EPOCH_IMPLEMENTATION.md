# C — Completed-epoch interpretation: implementation status

Programme: POST_G_COMPLETION_PROGRAMME — Final Engineering Closure
Workstream: C (check.txt §9)
Evidence directory: `analysis/FINAL_PRE_LIVE_CLOSURE/`
Tag discipline: `[SRC]` · `[TEST]` · `[BLOCKED]` · `[RUNTIME-UNVERIFIED]`.

This document fulfils check.txt §9 (`C_COMPLETED_EPOCH_IMPLEMENTATION.md`). It records the required
contract, the existing infrastructure, and the reason C is **blocked**.

---

## 1. Objective (check.txt §9)

> Interpretation must consume the last fully committed integration epoch rather than repeatedly
> reading an unconstrained working state.
>
> **This depends on Workstream B establishing the two-layer model.**

Required distinction:
- **Working state** — updates currently being accumulated.
- **Published state** — the last completed, committed epoch.

Contract: interpretation must never observe a partially committed epoch; it must consume one
consistent published snapshot; if an epoch is incomplete, interpretation continues to use the
previous completed epoch.

---

## 2. Current state (verified in source)

`[SRC]` `InterpretationService.interpretWorld(ServerWorld, Iterable<ChunkPos>)`
(`InterpretationService.java#L24-L36`) reads the **working state** directly:

```java
for (Map.Entry<ChunkPos, SubstrateState> entry : data.getSubstrateStatesView().entrySet()) {
    snapshot.put(entry.getKey(), entry.getValue().snapshotCopy());
}
```

- `getSubstrateStatesView()` (`ChunkTensionData.java#L206`) is the live substrate map — the
  unconstrained working state, not a published epoch snapshot.
- This loop is also the A7.2 unbounded full-state traversal (every retained state, every 5 ticks);
  see `A7_FULL_TRAVERSAL_AUDIT.md` row #1.
- Interpretation builds its own per-chunk snapshot each call and computes semantics from it; it
  does not consume `getLastIntegrationEpoch()`.

`[SRC]` Infrastructure that exists (from Phase A2 / A7.3 work):
- `IntegrationEpoch` (`IntegrationEpoch.java`): frozen tick-start snapshot, resumable
  `stage(...)`, atomic `commit(...)`, `ABORTED` terminal state, epoch identity.
- `ChunkTensionData` epoch lifecycle: `beginIntegrationEpoch(...)`,
  `getActiveIntegrationEpoch()`, `getLastIntegrationEpoch()`, `finishIntegrationEpoch(...)`
  (`ChunkTensionData.java#L286-L322`).

`[SRC]` **Missing:** a distinct **published state** buffer that ordinary readers consume, and the
re-wiring of `InterpretationService` to read it. `commit()` applies staged states directly to the
live substrate map; there is no separate published-snapshot layer, so readers still see the live
map.

---

## 3. Why C is blocked

`[SRC]` check.txt §9: C *"depends on Workstream B establishing the two-layer model."*

`[BLOCKED]` B's production wiring (B4) is gated on OD-02 owner approval, which is not obtained
(§8 B3/B4; `B_OD02_APPROVAL_RECORD.md`). Because B does not establish the two-layer
working/published model in production, C's required behaviour ("interpretation consumes the last
fully committed epoch") cannot be implemented without either:

1. completing B first (owner approval + production wiring), or
2. introducing a second, conflicting published-state mechanism that the spec explicitly forbids
   (§7 A7.2: *"Do not independently introduce a second dirty queue that conflicts with the
   integration queue."*).

The spec deliberately prevents (2). Therefore C is **BLOCKED**.

---

## 4. Required implementation (design record — not applied)

For the record, the contract C would implement once B unblocks:

| Item | Definition to be fixed by C |
| --- | --- |
| Epoch identity | monotonic `epochId` from `IntegrationEpoch` (already exists) |
| Publication / atomic commit | publish the committed epoch's field as one immutable published snapshot |
| Pending-chunk semantics | chunks in an uncommitted epoch are not visible to readers |
| Stale-snapshot semantics | readers use the last committed epoch until the next commit |
| Epoch spanning multiple ticks | readers keep the previous committed epoch while the next is open |
| Newly dirty chunks | enter the next epoch; not visible until that epoch commits |
| Failed/interrupted epoch | cannot corrupt the published snapshot (`ABORTED` is terminal and discarded) |
| Restart behaviour | explicit: published state is re-derived from persisted substrate on load |
| Interpretation isolation | interpretation cannot read working state (reads published snapshot only) |

No production source was modified for Workstream C.

---

## 5. Status summary

| C requirement | Status |
| --- | --- |
| Epoch identity / lifecycle | infrastructure exists `[SRC]` |
| Two-layer working/published model in production | **BLOCKED** (depends on B / OD-02) |
| Interpretation consumes published epoch | **BLOCKED** |
| Required tests | **NOT RUN** (see `C_EPOCH_TEST_EVIDENCE.md`) |

`[RUNTIME-UNVERIFIED]` No live-server measurement; B-27 unauthorized.
