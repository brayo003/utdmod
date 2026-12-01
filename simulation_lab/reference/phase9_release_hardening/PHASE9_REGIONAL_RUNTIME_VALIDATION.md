# Phase 9 — Regional Runtime Validation

**Status:** PASS for identity/age/history persistence across restart; live split/merge and
simultaneous two-region persistence NOT TESTED
**Artifact:** `utdmod-1.3.jar`, SHA-256 `afb539853c60a34df1ce1b0bdca074d9540f779d07749ee41993ac4edf31d57a`
**World:** disposable Fabric server, `world/data/utd_region_state.dat`

All values below are **[measured]** on the real server unless marked **[interpretation]**.

---

## 1. Scenario

1. Create substrate activity in a loaded region.
2. Read identity, membership, age, maturity, state and counters.
3. Cleanly stop the server.
4. Restart the same world.
5. Re-enter the area and read the same values.
6. Continue activity, then observe contraction/ageing.

## 2. Restart result

| Measurement | Before stop | After restart |
|---|---:|---:|
| Identity | 2 | **2** |
| World | `minecraft:overworld` | `minecraft:overworld` |
| Chunks | 5 | **5** |
| Age | 30 | **46** |
| Maturity | 0.0136 | **0.0202** |
| State | DORMANT | DORMANT |
| Trees | 0 | 0 |
| Mined | 87 | **87** |
| Fires | 0 | 0 |
| Structures | 0 | 0 |

The identity survived, age continued (did not reset to 1/5), membership was restored as five
chunks, and the mined counter was preserved. The persisted file was present at
`world/data/utd_region_state.dat` after the stop.

**Interpretation:** the age increase from 30 to 46 across the restart is consistent with the
region continuing to exist and age while its chunks were loaded after restart; the exact
wall-clock attribution of every age unit was not independently instrumented.

## 3. Later contraction

After further activity and forestry/counter tests, the same identity was observed with:

| Measurement | Value |
|---|---:|
| Identity | 2 |
| Chunks | 1 (contracted from 5) |
| Age | 91 |
| Maturity | 0.0283 |
| Trees | 1 |
| Mined | 90 |
| Fires | 0 (before fire test) |

The identity remained stable through contraction; history continued to accumulate.

## 4. Chunk and world-mutation persistence

- Walked chunks retained traversal exposure after restart (`chunk 15,12 = 66.679`,
  `chunk 16,12 = 44.127` in a later session).
- Dirt-path blocks created before restart were still present after re-entry.
- The place-fire test later reported `fires=1, structures=1` on the same durable identity.
- Untouched chunks remained at zero, so restoration was not a blanket fill.

## 5. What was not demonstrated live

| Requirement | Status | Evidence |
|---|---|---|
| Two simultaneous regions persisted | NOT TESTED | `utdserver regions` reported `total=1` in the captured persistence checks; an earlier identity 1 existed in a different session but two live identities were not held simultaneously |
| Live split into two surviving children | NOT TESTED | Contraction 5→1 was observed; true split inheritance is unit-tested only |
| Live merge | NOT TESTED | Production mechanics did not present a merge scenario in the disposable world |
| Region disappearance/reappearance | NOT TESTED live | Unit-tested |

These are explicit gaps, not converted into passes. The restart criterion that failed in Phase 8
(identity/age/history) is the criterion that was re-tested and passed here.

## 6. Gate assessment

- **Regional identity survives restart:** PASS.
- **Age does not reset:** PASS.
- **History does not disappear:** PASS.
- **Membership restored:** PASS for the five-chunk record.
- **Chunk persistence remains intact:** PASS.
- **Split/merge deterministic semantics:** unit-tested; live NOT TESTED.
- **Two-region live persistence:** NOT TESTED.

## 7. Evidence

- `evidence/logs/regions_chamber2_before_restart.log`
- `evidence/logs/regions_after_persistence_restart.log`
- `evidence/logs/regions_after_forestry2.log`
- `evidence/logs/regions_after_placefire.log`
- `evidence/logs/chunkinfo_after_restart.log`
- `evidence/reports_meta/final_porcelain.txt` (no report deletion/rewrite)

## 8. Measured evidence vs interpretation

**Measured:** the table values, file presence, block persistence and zero values in untouched
chunks.

**Interpretation:** the longevity meaning of the age increase and the claim that the record is
complete enough for other lifecycle shapes. The latter is supported by tests, not by a live
split/merge.
