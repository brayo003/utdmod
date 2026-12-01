# PHASE 7 REMAINING CAPABILITY GAPS

**Purpose:** state explicitly what Phase 7 did **not** implement or verify, so the remediation is not
over-claimed. Phase 7 closed the P0 codec/identity defects it was scoped to close; it did not turn
regions into durable first-class entities and did not run Minecraft.

---

## 1. Gap register

| ID | Gap | Class | Why it remains | Required next step | Acceptance criteria |
|---|---|---|---|---|---|
| G-01 | Regional identity does not survive process restart | D — architecture/design | `nextIdentityId`, `previousRegionByChunk` and the live region list are static in-memory state; no region `PersistentState` exists | Decide whether regions are durable entities; if yes, add a world-level identity registry keyed by durable chunk lineage | After save/stop/restart/reload, the same component retains its `identityId`, age and maturity |
| G-02 | Region age/maturity are not persisted | D | They exist only on live `Region` objects and are lost when identity is lost | Persist with G-01 | Age/maturity survive restart and do not reset to 1/0 |
| G-03 | Regional history is transient | D | `RegionHistory` has no NBT codec and no world owner; `historyByRegion` is a static map | Persist history keyed by durable identity (depends on G-01) | Counters survive save/stop/restart; split/merge lineage is explicit |
| G-04 | Ecology stress/recovery state is transient | D | `stressByRegion`, `previousStateByRegion`, `lowTensionTicksByRegion` are static caches | Persist only if ecology is activated and durability is required | State resumes without reset after restart |
| G-05 | `firesStarted` has no trustworthy event source | D — semantics | No production event distinguishes player ignition from natural spread | Define fire-origin semantics and event source | A player-ignited fire increments exactly once; natural spread does not |
| G-06 | `structuresBuilt` has no trustworthy event source | D — semantics | Placement events do not distinguish deliberate player structures from bulk placement, terrain decoration or actuator writes | Define structure-completion semantics | A completed player structure increments once; bulk/terrain/actuator writes do not |
| G-07 | No offline catch-up / unloaded-region simulation | F — design decision | Deliberately excluded to preserve freeze-on-unload | Product decision; must not be added implicitly | If required, a separately authorized model with explicit elapsed-time semantics |
| G-08 | No consequence ledger or automatic world reversion | F — design decision | Deliberately excluded | Separate architecture and authorization | Mutations traceable to field epoch; reversion policy explicitly specified |
| G-09 | No live Minecraft save/reload/restart verification | B — verification | Minecraft must not be launched in this task | Authorized disposable-world session | §3 procedures pass |
| G-10 | No live legacy-world migration verification | B | Only NBT codec tests exist | Authorized legacy-world copy test | Legacy records survive and quarantine logs are clean |
| G-11 | Actuator block persistence is unverified | B | No live chunk save/restart | Authorized actuator test | Recorded block coordinates/states survive restart |
| G-12 | Real region identity across chunk lifecycle is unverified | B | Headless oracle only | Authorized multi-refresh/unload/restart trace | No live identity aliasing; documented restart behaviour confirmed |
| G-13 | No persistence performance measurement | B | No benchmark/profiler run | Execute T-PF-1…T-PF-6 | p50/p95/p99 save/load/refresh numbers against a stated tick budget |
| G-14 | Quarantine has no compaction/repair tooling | D — operational | Quarantined raw records are preserved and re-emitted, but not exposed for repair | Add diagnostics/repair policy if unsupported schemas occur in practice | Operator can inspect and resolve quarantined records without data loss |
| G-15 | TTL uses wall-clock time while pruning is tick-scheduled | F — design decision | Pre-existing mixed-clock behaviour; Phase 7 made age durable but did not change the clock | Decide whether retention should be game-time or wall-clock | Documented policy and tests matching it |

---

## 2. What Phase 7 did close

For contrast, the following are no longer gaps:

- split identity aliasing (FND-11);
- legacy chunk-only record loss (FND-12);
- non-durable TTL age (FND-13);
- write-only contract version (FND-14);
- config-dependent modal data loss;
- dead animal/crop counters (FND-15 partial);
- unbounded transient ecology identity caches (FND-19 partial);
- absent explicit freeze-on-unload regression coverage.

---

## 3. Live Minecraft verification boundary

**Minecraft was not launched in this task.** Headless NBT tests and the region oracle do not
establish actual Minecraft save/reload behaviour. The following must remain **Not verified** until
an authorized runtime session is conducted.

### 3.1 Save, stop and restart

- Build a disposable world with a recorded seed.
- Apply a controlled impulse, let the field evolve, and record `A/M/D/B/S`, chunk state, tick and
  `lastAccessMs`.
- Save cleanly, stop the process, restart, reload the chunk.
- Verify exact restoration with no elapsed-time decay and no catch-up.
- Verify legacy chunk-only records and modal state survive.

### 3.2 Chunk unload and reload

- Record values near the chunk.
- Move beyond simulation/view distance and confirm unload.
- Wait a controlled interval.
- Return and verify the chunk resumes from frozen values.
- Verify no offline simulation occurred.

### 3.3 Legacy world migration

- Use a backup copy of a pre-Phase 7 world.
- Load with the Phase 7 build.
- Check `[PERSISTENCE_QUARANTINE]` logs (expected: none for normal v1/v2 records).
- Save, stop, restart, reload; verify records and counters.
- Run a separate deliberately malformed copy for quarantine testing.

### 3.4 Actuator-written block persistence

- Trigger path wear, ore regeneration and settlement placement deterministically.
- Record exact coordinates and states.
- Save, stop, restart, reload.
- Verify blocks persist and no duplicate mutation occurs after in-memory cooldowns reset.

### 3.5 Real region lifecycle and identity

- Form a region and record `identityId`/chunk set.
- Unload/reload chunks; record identity.
- Save/stop/restart; record identity.
- Verify no two live regions alias one identity at any refresh.
- Expect identity loss across process restart under current implementation; treat that as G-01, not
  as a Phase 7 regression.

---

## 4. Status summary

| Area | Status |
|---|---|
| Identity assignment while the process is live | **Implemented / Unit-tested / Headlessly verified** |
| Durable regional identity | **Not implemented / Blocked on design decision** |
| Durable regional history | **Not implemented / Blocked on design decision** |
| Animal/crop counters | **Implemented / Unit-tested** |
| Fire/structure counters | **Unsupported / Documented** |
| Retired cache eviction | **Implemented / Unit-tested** |
| Freeze-on-unload code path | **Preserved / Structurally inspected** |
| Real save/reload/restart | **Not verified / Blocked** |
| Legacy live migration | **Not verified / Blocked** |
| Actuator block persistence | **Not verified / Blocked** |
| Performance | **Not measured / Structurally inspected** |
| Offline catch-up, ledger, reversion | **Deliberately not implemented** |

Phase 7 is complete only at the headless remediation layer. It is **not** a claim that the
long-term persistence architecture is finished.
