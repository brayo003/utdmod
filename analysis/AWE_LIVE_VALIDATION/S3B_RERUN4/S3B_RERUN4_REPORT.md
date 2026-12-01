# S3-B RERUN4 — Corrected Build Live Recovery Validation

**Build:** `utdmod-1.4.0-road-ecology.jar` SHA-256
`d952a9c564593214142bae57dde4a001c46aa624ff51d2558acac714ae2aa50f`
(build id `20261126_201540`; Rule N bytecode verified in the deployed JAR).
**World:** `runtime/server/world_s3b_r4` — untouched copy of the preserved
degraded S3-B state (seed `awe_live_stage3_20261122`).
**Baseline region state:** `utd_region_state.dat` SHA-256
`b817a477e6baa17768919c14a794256332eb02a6217d5052555944e23c56c1ef`.
**Post-run region state:** `020ded07db3e2e042c7045cc411738ab644347c2ba7ba18f80dac508c6bec4f6`.
**Execution:** dedicated server, RCON `127.0.0.1:25575`, no player; 32
force-loaded chunks (`data/chunks.dat`) cover the region.
**Boot game tick:** `982,919`. **Final game tick:** `1,021,949` (39,030 ticks).
**Sessions:** causal `cmt-1795764415136`; semantic `2026-11-27T10-27-12`;
experiment `2026-11-27T10-26-55`.

> This run validates **endogenous recovery of a preserved, uniformly degraded
> region**. It does not perform a fresh forestry cut; criteria that depend on an
> in-session disturbance event are scored against the boot-onset proxy used by
> the earlier corrected reruns, and that limitation is stated explicitly.

---

## 1. What was observed

### 1.1 Broad recovery policy

| Observation | Value |
|---|---|
| `REGION_RECOVERING` events | **2,274** |
| `REGION_COOLING` events | 0 |
| `REGION_REHEALED` events | 1 (region 2 at boot, not S3-B) |
| Region 1 stress | 20 at boot → **0** and stays 0 |
| Region 1 mean tension | 0.1347 → **0.1186** (< `CHUNK_STRAINED_THRESHOLD = 0.35`) |
| Region 1 state | `STRAINED` throughout (driven by `maturity > 0.5`; does not block `RECOVERY`) |
| Region 1 maturity | 1.1970 → 1.0623 |

`REGION_RECOVERING` is emitted only when the selected policy is `RECOVERY` and
`recoveriesApplied > 0`.

### 1.2 Physical surface recovery — the decisive result

| Counter (final `/utdserver ecology`) | Value |
|---|---:|
| `visual_restored` | **1,978** |
| `visual_regrown` | **2,036** |
| `visual_exposed` | **0** |
| `visual_dead_bush` | 0 |
| `visual_scars` | 0 |
| `blocks_applied` | 7,067 |

Per-event semantic telemetry (authoritative for attribution):

| Measure | Value |
|---|---:|
| Accepted `coarse_dirt → grass_block` mutations | **2,162** |
| Distinct restored columns | **2,138** |
| Chunks with accepted ground restoration | **54** |
| Successful cover placements (`short_grass`) | **130** (129 columns, 41 chunks) |
| First accepted ground restoration | **game tick 985,087** (session tick **2,168**) |
| First successful cover placement | **game tick 986,174** (session tick 3,255) |

Every accepted ground mutation carries: session id, tick, dimension, region id,
chunk, exact block coordinates, `pre_block=minecraft:coarse_dirt`,
`resulting_block=minecraft:grass_block`, `branch=recovery_stage`,
`mutation_state=ATTEMPTED_ACCEPTED`. Sample (first mutation):

```
tick 985087  chunk (-22,-13)  (-339,66,-206)
  recovery_stage  coarse_dirt -> grass_block  ACCEPTED
```

The first restoration is in **chunk (-22,-13)**, deep inside the 79-chunk
region (centroid ≈ (-21,-10.9)), not on a healthy/degraded edge. This is the
core uniform-degradation test.

### 1.3 Surface censuses

True baseline = preserved `world_b` state (`S3B_fixcopy_census_t0_-20_-13.json`:
64 coarse, 183 grass, 1 cobble, 1 dirt, 7 unknown, **0 covers**). The in-run
"early" census was taken at gt 989,661 (≈6,700 ticks after boot), so it is not
the true baseline; the late census is at gt 1,012,727.

| Chunk | Baseline coarse | Early coarse (gt 989,661) | Late coarse (gt 1,012,727) | Late grass | Late covers |
|---|---:|---:|---:|---:|---:|
| **-20,-13 (target)** | **64** | 62 | **39** | 202 | **16** (13 short_grass + 3 fern) |
| -22,-13 | ~176* | 146 | **75** | 150 | 17 |
| -19,-13 | 11 | 11 | **7** | 233 | 13 |
| -19,-12 | 15 | 15 | **9** | 232 | 22 |
| -20,-12 | 0 | 0 | 0 | 232 | 40 |
| -21,-12 | 0 | 0 | 0 | 232 | 15 |
| -24,-12 (control) | 0 | 0 | 0 | 231 | 18 |

\* `-22,-13` baseline inferred from the early census plus 101 accepted
restorations; the preserved world's exact baseline for that chunk is not
separately archived. Gravel in `-22,-13` is pre-existing (10 → 9); the target
chunk `-20,-13` has **0 gravel** at baseline and late.

### 1.4 Staging (ground before cover)

- Globally: first accepted ground restoration at gt **985,087**; first cover at
  gt **986,174** — ground precedes cover by **1,087 ticks**.
- 2,138 ground-restored columns vs 129 covered columns.
- Per-column join (same x,y,z): 17 columns have both events; **2 ground-first,
  15 cover-first**. The 15 cover-first columns are columns where the vegetation
  actuator placed short grass on substrate it already accepts as plantable
  (`coarse_dirt` is in the actuator's plantable set) and the coarse→grass
  restoration followed later. This is pre-existing actuator eligibility, not a
  new bypass. Aggregate staging is unambiguous; strict per-column staging has a
  small documented exception set.

### 1.5 Control

`(-24,-12)` is a **region-1 member** (confirmed by `/utdserver regioninfo` in
earlier runs), so it is not an independent control. It gained no coarse dirt
(0 → 0) and no scars; covers rose 6 → 18. Item 7 remains **NOT VERIFIED** as an
independent control, exactly as in the prior corrected reruns.

---

## 2. Interpretation

The correction works through the production path:

1. Recovery policy engages immediately (`REGION_RECOVERING` from the first
   processed region step; first recovery eligibility evaluated at session tick
   64; stress 20 → 0).
2. Local succession reaches `HEALTHY` / recovery branches.
3. `applyRecoveryStage` **actually mutates the world**: 2,162 verified
   `coarse_dirt → grass_block` placements across 2,138 columns and 54 chunks,
   including the deep interior.
4. Covers are placed only after the recovery process has begun and only on
   authorised substrate; ground restoration dominates and begins first.
5. No new degradation is introduced: `visual_exposed = 0`, `visual_scars = 0`.

This directly contradicts the RERUN3 residual defect (uniform field locked,
zero `visual_restored`/`visual_regrown` after ≈20,000 ticks). RERUN4 produces
1,978 / 2,036 respectively and reduces the target chunk from 64 to 39 coarse.

## 3. Timing caveat (acceptance item 5)

The first verified ground restoration is at session tick **2,168**, i.e. **168
ticks (≈8.4 s) outside the literal 2,000-tick window** measured from server
boot. Recovery eligibility was evaluated from tick 64; the gap is the
probabilistic `GROUND_RESTORE_RATE` gate, not a lock. There is no in-session
disturbance-stop event in this preserved-state rerun, so the literal
"within 2,000 ticks after disturbance stops" clock cannot be measured from a
true disturbance stop here. This item is therefore scored **FAIL (marginal)**
under the boot-onset proxy, and requires a fresh forestry-cut rerun with
per-tick polling from the disturbance stop to be closed cleanly.

## 4. Artifacts

- `census/census_t0.json` — early in-run census (gt 989,661), raw columns in
  `census/raw_t0/`.
- `census/census_final.json` — late census (gt 1,012,727), raw columns in
  `census/raw_final/`.
- `logs/server.log` — full server log; `logs/final_*.txt` — final RCON
  snapshots.
- `baseline/` — baseline hash and Rule N bytecode.
- `BUILD_PROVENANCE.txt`, `JAR_SHA256.txt` — build identity.
- Live telemetry (under `runtime/server/utd_logs/`):
  `semantic_telemetry/2026-11-27T10-27-12/semantic.jsonl` (2,688,711 lines),
  `causal_mutations/cmt-1795764415136/mutations.jsonl` (40,240 lines).
- Shutdown: `save-all flush` then RCON `stop`;
  `ThreadedAnvilChunkStorage: All dimensions are saved`; server process exited.
