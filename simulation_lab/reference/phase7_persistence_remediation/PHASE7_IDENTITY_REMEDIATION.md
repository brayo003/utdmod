# PHASE 7 IDENTITY REMEDIATION

**Defect:** FND-11 — when one region split into two components, both children inherited the same
predecessor `identityId`. Ecology history, lifecycle diagnostics and player-entry tracking keyed on
that identity then aliased two simultaneously live regions.

---

## 1. Existing additive identity contract

`Region` already carried an additive `identityId` before Phase 7:

- `src/main/java/com/utdmod/core/Region.java:28` — private `identityId`;
- `Region.java:91-112` — constructor with explicit identity;
- `Region.java:137` — `getIdentityId()`;
- the legacy constructor defaults `identityId == id`, so one-argument callers keep their exact
  previous semantics.

Phase 7 did **not** replace or change `Region.id`. The ephemeral 1..N id remains the
telemetry/parity identifier and is still re-assigned on every refresh. `identityId` is the
cross-refresh continuity key.

---

## 2. Implemented assignment policy

`src/main/java/com/utdmod/core/RegionManager.java`

### 2.1 Pure assignment seam

`assignIdentity(...)` (`RegionManager.java:125-161`) is package-private and pure. It takes:

- the new component's chunk set;
- a predecessor lookup by chunk;
- the per-refresh claimed-identity set;
- a monotonic allocator.

It counts overlap with every predecessor and sorts candidates by:

1. overlap descending;
2. lower predecessor `identityId`;
3. lower predecessor ephemeral `id` (total tie-break).

It then selects the strongest candidate whose identity has not already been claimed. If every
candidate is claimed, it allocates a fresh monotonic identity.

### 2.2 Claimed-once guarantee

`refresh(...)` creates one `claimedIdentities` set **per refresh** (`RegionManager.java:167`) and
passes it to every component. Consequences:

- one predecessor identity can be inherited by at most one new live region;
- a split produces exactly one inheritor and one or more fresh siblings;
- no two simultaneously live regions share an identity;
- a predecessor cannot be silently reused by a later component in the same refresh.

### 2.3 Deterministic ordering

HashMap iteration order is not part of the contract. Phase 7 removes it from identity decisions:

- worlds are sorted by registry-key string (`RegionManager.java:168-174`);
- component seeds are sorted by `x`, then `z` (`RegionManager.java:201-207`);
- neighbour traversal uses the existing fixed `DX`/`DZ` order;
- predecessor ranking uses the total comparator above.

Therefore, in a split, the canonical component (lowest `x`, then `z`) inherits and the remaining
siblings receive fresh identities. Repeated runs with the same inputs produce the same assignment.

### 2.4 Fresh allocation

`nextIdentityId` is monotonic and never reused (`RegionManager.java:40-43`). A fresh component gets
`age = 1`, `maturity = 0.0`, and a new identity. Retired identities are not recycled, even after
disappearance.

### 2.5 Age and maturity

An inheriting component receives `predecessor.age + 1` and the predecessor's maturity, then applies
the existing per-refresh maturity update. A fresh sibling starts at age 1 / maturity 0. This is why
the corrected split fixture expects `ages=1,2`, not `2,2`.

### 2.6 Downstream keying

- `RegionManager` lifecycle create/destroy/merge/state-change diagnostics key on `identityId`
  (`RegionManager.java:309-338`).
- `TensionServerTick` player enter/exit tracking keys on `identityId` (pre-existing work at
  `TensionServerTick.java:298-308`, preserved).
- `RegionEcologyManager` history/stress/recovery maps key on `identityId` (Phase 7 change).

---

## 3. Merge, split, disappearance

| Transition | Behaviour |
|---|---|
| Unchanged component | Inherits predecessor identity; age advances; maturity inherited then updated |
| Merge | Strongest-overlap merged component inherits that predecessor; the other predecessor retires |
| Split | Canonical component inherits; every other sibling gets a fresh identity |
| Multi-split | One inheritor; all other siblings get distinct fresh identities |
| Disappearance | Identity retires; it is not reused when a component later reappears |
| Repeated split/merge cycles | At most one live region holds a given identity at any refresh |

The headless Phase 3 region harness exercises the production `RegionManager` through
`RegionProductionOracle`; the independent model now mirrors the same claimed-once rule.

---

## 4. Test coverage

### 4.1 `src/test/java/com/utdmod/core/RegionIdentityTest.java` — 10 tests

| Test | Assertion |
|---|---|
| `legacyConstructorKeepsIdentityEqualToId` | Backward-compatible constructor |
| `identityIsIndependentOfEphemeralId` | Identity is not the 1..N id |
| `unchangedRegionKeepsIdentityAndAdvancesAge` | Continuity and age |
| `splitIntoTwoGivesExactlyOneInheritorAndOneFreshIdentity` | Exactly one inheritor; no alias |
| `splitIntoSeveralGivesOneInheritorAndFreshSiblings` | One inheritor; distinct fresh siblings |
| `equalOverlapTieIsDeterministicByLowerIdentity` | Insertion order cannot change tie result |
| `mergeInheritsStrongestOverlapAndRetiresTheOther` | Strongest overlap wins |
| `regionDisappearanceAndRecreationDoesNotReuseIdentity` | No identity recycling |
| `repeatedSplitMergeCyclesKeepOneIdentityPerLiveRegion` | No live alias across cycles |
| `tenThousandRandomizedTransitionsAreUniqueDeterministicAndNeverReuse` | 10,000 transitions, fixed seed `0x5EED`, repeated twice with identical digest |

The randomized test drives the real `RegionManager.assignIdentity` over deterministic random
connected-component transitions. It asserts:

- no duplicate identity among live regions at any step;
- inherited identities belonged to a previous live region;
- inherited count never exceeds the previous live-region count;
- fresh identities are monotonic and never reused;
- two runs with the same seed produce the same digest.

### 4.2 Headless parity

`./gradlew --offline verifyPhase3Regions`

```text
CONTRACT OK entries=30 manifestSha256=818ad3180df148f99c99e85672c7cf5c435a6acf675deaa5304347935fac16e3
REGION SUMMARY: fixtures=13 refreshes=21 comparisons=441 failures=0
```

The first run of this harness failed on the old `split.properties` expectation (`ages=2,2`). That
expectation encoded FND-11. The reference model and fixture were corrected to the claimed-once
policy; the rerun passed with 441 comparisons. This was an evidence-backed correction, not a
weakened assertion.

---

## 5. Status

| Aspect | Status |
|---|---|
| Strongest-overlap inheritance | **Implemented / Unit-tested / Headlessly verified** |
| Deterministic equal-overlap tie | **Implemented / Unit-tested** |
| One predecessor claimed at most once | **Implemented / Unit-tested / Headlessly verified** |
| Split siblings get distinct fresh identities | **Implemented / Unit-tested / Headlessly verified** |
| Merge inheritance preserved | **Implemented / Unit-tested / Headlessly verified** |
| No two live regions alias an identity | **Unit-tested (10,000 transitions)** |
| Randomized 10,000-transition reproducibility | **Unit-tested** |
| Identity survives real chunk unload/restart | **Not implemented / Not verified** |
| Identity across a real Minecraft session | **Blocked — no authorized runtime session** |

---

## 6. Remaining identity gaps

1. **Durable identity is still absent.** `nextIdentityId`, `previousRegionByChunk` and the live
   region list are static in-memory state. A process restart allocates fresh identities. Regional
   age/maturity are not persisted. This is FND-16/FND-17 and remains a documented capability gap.
2. **Chunk-unload lifecycle is only headless-tested.** A region disappearing because its chunks
   unloaded retires its identity; if it reappears, it receives a fresh identity. Whether that is
   the desired long-term product semantics requires an explicit design decision and live testing.
3. **No live multi-refresh transcript** exists from a build containing this Phase 7 assignment.
   The headless oracle is strong evidence for the algorithm, not for Minecraft lifecycle timing.

These gaps are intentionally not closed by Phase 7. No durable region registry was added.
