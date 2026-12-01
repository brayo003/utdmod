# S3-B (corrected builds) — Forestry disturbance surface treatment and recovery

**Stage:** 3 (Physical world effects)
**Experiment:** S3-B recovery item, rerun on two successively corrected builds
**Worlds:** `world_s3b_fixcopy` (rerun 1) and `world_s3b_r2` (rerun 2) — both
disposable copies of the preserved `world_b` final S3-B state
(seed `awe_live_stage3_20261122`, seed value `430983785`)
**Date:** 2026-11-24 (UTC)
**Builds:** rerun 1 `utdmod-1.4.0-road-ecology.jar` SHA-256
`ac118d7eb45415dd0fcc56c8dd773d38ecbe232e5db6bacf76e03ee0ca489cf5`,
build `20261124_012929`; rerun 2 SHA-256
`545616ba86edb85f5fdb05a4e6ff60a28ded871e10009e89b253a0d1ef5791bd`,
build `20261124_101400`. Both HEAD
`6a997755b235f5bd84590bc8d583b8cd8560973e`, dirty tree (owner-approved
corrections, uncommitted).
**Verdict:** **FAIL — RESIDUAL SOURCE-BUG**

> The original S3-B verdict is unchanged and preserved in `STAGE3/S3-B.md`:
> **FAIL — SOURCE-BUG (original build)**. This file records two new experiments
> on corrected builds; it neither replaces nor rescores the original run.
>
> - **Part 1 (§1–§9):** first corrected rerun — Addendum A correction
>   (age floor, stress ratchet, history lock). Result: policy recovery engages,
>   surface recovery absent (residual defect R2 identified).
> - **Part 2 (§10–§13):** second corrected rerun — owner-authorized R2
>   transition-zone rule. Result: still no surface recovery; the rule cannot
>   break a *uniform* degradation lock. Final verdict **FAIL — RESIDUAL
>   SOURCE-BUG**.

---

# PART 1 — First corrected rerun (Addendum A correction)


## 1. What was corrected (owner-approved scope)

The owner approved one combined, substrate-gated correction of the original
`STRAINED` latch:

1. `core/Region.getState()` — removed the `|| age > 900` forced-`STRAINED` floor.
2. `ecology/RegionEcologyManager.selectPolicy()` — for a `STRAINED` region,
   escalation now requires substrate confirmation
   (`meanT >= 0.60*0.7 || (meanMemory > 0.05 && meanT >= 0.35)`), and
   `RECOVERY` is selected on sustained low substrate tension
   (`lowTensionTicks >= 40 && !substrateStressed`).
3. `RegionEcologyManager.nextStress()` — stress advances at most once per
   `REGION_STEP`, not once per surface column.
4. `treesCut >= 28` can escalate only while the substrate is actually stressed.

No other equation, coefficient, threshold, rate or visual constant was changed.
Endogenous AWE coupling was left untouched.

Engineering verification (recorded):

| Check | Result |
|---|---|
| `./gradlew test --offline` | BUILD SUCCESSFUL |
| `S3BRecoveryCorrectionTest` | 9 tests, all pass |
| AWE-7 deterministic digest | `a0163ec5cbe98a2f106b25f8ea473041982ab369d88b826e9486f76843e1810f` (unchanged) |
| AWE-7 `numerical.csv` SHA-256 | `2d06b18f4bec418dd2a0a9681cb02e111dd61c1ed457809c1e39a07aaae59aba` (identical before/after; only wall-clock `chain.csv`/`performance.csv` rows differ) |
| Production JAR | `ac118d7e…` (above), deployed to server and client |

---

## 2. Required deviation from the written S3-B procedure

The written procedure asks for a forestry cut on a fresh area and expects
`STRAINED` and recovery. On the corrected build this precondition is not
reachable from forestry alone:

- The production source states that forestry impulses yield chunk
  `T ≈ 0.02–0.04` and `GROWING`, and that "`STRAINED` still requires sustained
  combined-mechanic pressure" (`tension/ChunkTensionManager`).
- Fresh disposable world `world_s3b_fix` attempt (recorded):
  - `utd-1-mining`: 0 oak logs removed (client Baritone
    `BlockOptionalMeta` NPE during a resource reload, not a UTD defect).
  - `utd-2-mining`: 21 oak logs removed; target chunk tension peaked at
    `0.0027` and decayed to `0.0006`; `utdserver regions → total=0`.
  - No region formed, so no `STRAINED` and no recovery could be exercised.
- In the original campaign the region only reached `STRAINED` through the
  `age > 900` defect that has now been removed.

Therefore the decisive rerun used a **disposable copy of the preserved original
world's defective state** (`world_b` → `world_s3b_fixcopy`). This is the
strongest available test of the correction: the region starts in the exact
state that failed S3-B.

Deviation record:

| Item | Value |
|---|---|
| Source world | `runtime/server/world_b` (preserved, untouched) |
| Copy | `runtime/server/world_s3b_fixcopy` |
| Region-state file at copy time | `utd_region_state.dat` SHA-256 `b817a477e6baa17768919c14a794256332eb02a6217d5052555944e23c56c1ef` (identical in `world_b`) |
| Restored region at boot | identity 1, 90 chunks, age 48,779, maturity 1.1990, `STRAINED`, trees 47, mined 505, meanT ≈ 0.1345, memory ≈ 0.66, persisted stress 18 |
| Loaded regions | 2 (identity 1: 90 chunks; identity 2: 1 chunk) — well within the 64-region cap |
| Force-loaded area | 81 chunks (9×9) around the region; within the cap (cap is regions, not chunks) |

Limitation: the preserved region contains **mixed disturbance** (trees 47,
mined 505), because the original S3-B already used mining-protocol harness runs.
The copy is therefore suitable for the recovery item, not for a clean
"forestry-only surface" re-verification.

---

## 3. Method

1. Stopped the fresh-world server cleanly; preserved `world_b` and its region
   state.
2. Copied `world_b` to `world_s3b_fixcopy`; started the corrected JAR with
   `level-name=world_s3b_fixcopy`.
3. Force-loaded the region and confirmed hydration:
   `[UTD-REGION] ephemeralId=1 identity=1 chunks=90 age=48779 maturity=1.1990
   state=STRAINED trees=47 mined=505 … stress=0` (persisted stress then
   reported as 18 by the recovery diagnostics).
4. Sampled `/utdserver regions`, `/utdserver ecology`,
   `/utdserver regioninfo`, `/utdserver chunkinfo`, `time query gametime`, and
   the session log. Censused surfaces with the existing
   `s3_surface_census.py`.
5. Ran until the region had been processed for ≈20,300 game ticks after boot
   (≈5,085 region steps; 14,696 sampled surface columns).

No player disturbance or harness cut was issued during the decisive run. This
isolates recovery of the preserved degraded state.

---

## 4. Observations

### 4.1 Recovery policy did engage (the correction works at the broad level)

| Observation | Value |
|---|---|
| `[REGION_RECOVERING] region=1` events | **1,223** |
| `[REGION_COOLING]` events | 0 |
| `[REGION_REHEALED]` events | 1 (region 2, at boot; not S3-B) |
| Stress trajectory (region 1) | 18 → 14 → 13 → 12 → 11 → … → **0**, then stays 0 |
| Region 1 mean tension | 0.1345 → 0.1292 (below `CHUNK_STRAINED_THRESHOLD = 0.35`) |
| `substrateStressed` during run | false (0.129–0.135 < 0.35 and < 0.42) |
| `lowTensionTicks` | persisted ≥ 40 and incremented every region-1 step |
| Region state | `STRAINED` throughout (driven by `maturity > 0.5`; does not block the `RECOVERY` policy) |

`REGION_RECOVERING` is emitted only when `recoveriesApplied > 0` and the
selected policy is `RECOVERY`, so the broad recovery policy was genuinely
selected and executed.

### 4.2 No surface recovery occurred

Counters from `/utdserver ecology` (process-session counters):

| Game tick | `visual_columns` | `visual_exposed` | `visual_restored` | `visual_regrown` | `visual_thinned` | `visual_dead_bush` |
|---|---:|---:|---:|---:|---:|---:|
| 983,673 | — | 65 | **0** | **0** | 0 | 2 |
| 984,771 | — | 169 | **0** | **0** | 0 | 4 |
| 987,629 | — | 429 | **0** | **0** | 0 | — |
| 995,457 | 9,056 | 1,106 | **0** | **0** | 0 | 15 |
| 1,003,250 | 14,696 | 1,774 | **0** | **0** | 0 | 38 |

- `visual_exposed` rises monotonically: **new bare-ground conversions kept
  occurring during recovery**, at roughly the same rate as before.
- `visual_restored` and `visual_regrown` remain **exactly 0**: no ground was
  restored to grass and no cover was established anywhere.
- `visual_scars = 0`: no new cobblestone scars were placed in this run.

### 4.3 Surface censuses

| Chunk | Baseline | Corrected run (game tick) | Result |
|---|---|---|---|
| `(-20,-13)` | original gt 72,841: 64 coarse, 183 grass, 1 cobble, 7 unknown, 1 dirt, 0 cover | gt 987,391 (t0 copy): identical; gt 996,922 (late): identical | **no recovery, no further change** |
| `(-19,-13)` | original gt 74,597: 11 coarse, 233 grass, 1 cobble, 8 unknown, 3 dirt, 0 cover | gt 1,001,580: identical | no change |
| `(-20,-12)` | original gt 42,933: 239 grass, 2 dirt, 15 unknown, 20 short grass, 4 fern | gt 997,811: 239 grass, 1 dirt, 16 unknown, 17 short grass, 4 fern | essentially unchanged (no coarse dirt) |
| `(-24,-12)` "control" | original gt 75,665: 252 grass, 2 dirt, 2 unknown, 8 short grass, 0 cobble | gt 1,002,588: 243 grass, 2 dirt, 6 unknown, 5 cobble, 3 short grass | **not attributable**: see below |

`(-24,-12)` is listed as a member of region 1 by `/utdserver regioninfo`, so it
is **not an independent control** (this was already true late in the original
run). The difference from the original control census cannot be attributed to
this run because this run recorded `visual_scars = 0` (no cobblestone placed by
the FRACTURED branch) and no coarse-dirt increase; the five cobblestone blocks
therefore predate the copy. Item 7 is **NOT VERIFIED**, not a new failure.

### 4.4 Recovery window

Boot: game tick 982,919. Recovery policy engaged from the first processed
region step (persisted `lowTensionTicks` was already ≥ 40). The final
observation is at game tick 1,003,250, i.e. **≈20,331 ticks after disturbance
stopping / policy onset**. The acceptance window is 2,000 ticks. Even using the
most generous onset definition, the run exceeds it by an order of magnitude
with zero ground restoration.

---

## 5. Acceptance table (S3-B, corrected rerun)

| # | Acceptance item | Verdict | Evidence |
|---|---|---|---|
| 1 | `COARSE_DIRT` appears where `GRASS_BLOCK` was exposed (not `GRAVEL`) | PASS (inherited, preserved) | Original censuses; corrected run did not alter the coarse scars |
| 2 | `GRAVEL` does not appear in the forestry area | NOT RE-VERIFIED | Copy contains mixed mining/forestry history (mined 505); some adjacent chunks contain pre-existing gravel |
| 3 | `DEAD_BUSH` appears at `STRAINED+`, not at `HEALTHY` | PASS (inherited) | Original censuses; this run added 38 dead bushes only through degradation branches |
| 4 | Pattern is irregular | PASS (inherited) | Original 64/21/11 coarse pattern; no rectangular pattern in new exposures |
| 5 | **Recovery begins within 2,000 ticks of disturbance stopping** | **FAIL** | Policy onset immediate, but **actual surface restoration never began**: `visual_restored = 0` after ≈20,331 ticks |
| 6 | **Recovery visibly staged: ground before cover** | **FAIL (BLOCKED on #5)** | No ground restored and no cover regrown (`visual_regrown = 0`); staging cannot begin |
| 7 | Control area unchanged | **NOT VERIFIED** | `(-24,-12)` is a region-1 member; not an independent control |

**Overall: FAIL — SOURCE-BUG (residual).**

The correction fixed the broad policy lock (items of the original defect report:
age floor, stress ratchet, history escalation). It did **not** produce surface
recovery, because a second, independent mechanism keeps the local ecological
units degraded.

---

## 6. Residual defect R2 — spatial degradation lock

### 6.1 Evidence that the column path kept degrading

`visual_exposed` is incremented **only** by the degradation branches
(`applyEarlyDisturbance`, `applyStrained`, `applySevereDegradation`,
`applyFractured`) in `RegionEcologyManager`. It rose from 65 to 1,774 while the
selected broad policy was `RECOVERY`. The column router therefore received a
**degradation-family local effective stage** (index ≥ 1) for those columns, not
`HEALTHY`:

```java
// RegionEcologyManager.applySuccessionAction (current source)
int severity = Math.max(policySeverity(policy), effectiveStage.index());
if (severity <= 0) { … policy == RECOVERY ? applyRecovery(…) : applyGrowing(…) }
return switch (severity) { case 1 -> applyEarlyDisturbance(…); case 2 -> applyStrained(…); … };
```

A `RECOVERY` policy alone cannot reach `applyRecovery` when
`effectiveStage.index() >= 1`.

### 6.2 Why local units never leave the degraded family

For each chunk step (`RegionEcologyManager`, region step):

```java
double localDisturbance = local.localDisturbance()
    + SpatialEcology.neighbourDisturbance(neighbours[0], NEIGHBOUR_WEIGHT); // 0.35
double localRecovery = clamp(recoverySupport + neighbourRecoverySupport(...), 0, 1);
SuccessionModel.update(local.succession(), localDisturbance, localRecovery, tick);
```

`SpatialEcology.neighbourDisturbance`:

```java
double normalised = mean / SuccessionModel.MAX_PROGRESS;   // mean severity / 4
return clamp(weight * normalised, 0.0, NEIGHBOUR_INFLUENCE_MAX); // 0.35 * mean/4
```

`SuccessionModel.update`:

```java
if (energy > 0.0) {
    degrade(state, energy);              // also state.setRecoveryProgress(0.0)
} else if (support > 0.0 && state.degradationProgress() > 0.0) {
    recover(state, support);
}
```

Consequences:

- Any owned neighbour with severity > 0 contributes positive `energy` to the
  unit (0.35 × mean/4), even if the unit's own local disturbance is zero.
- Positive energy calls `degrade()` and **resets recovery progress to 0**.
- Recovery is only reachable when energy is exactly `0.0`, i.e. when the mean
  severity of every owned cardinal neighbour is zero.
- Region 1 is 90 contiguous chunks whose persisted local units were left
  degraded by the original run. Every interior unit has degraded owned
  neighbours, so every unit keeps its neighbours' energy positive. The result
  is an **absorbing degraded state**: the region cannot recover from the inside,
  and the edge cannot recover first because each edge unit still has degraded
  owned neighbours.

This is independent of the corrected broad policy. It explains why the first
defect report's three locks were necessary but **not sufficient**: removing them
enables `RECOVERY`, but the local spatial feedback still vetoes it at column
level.

### 6.3 Minimal fix candidates (NOT applied — owner decision required)

All of these change ecological succession or spatial-coupling semantics and are
therefore Section 13.2 "MUST STOP AND REPORT" items:

1. **Net drive at the unit level.** When `support > 0`, let recovery offset
   neighbourhood pressure, e.g. recover when
   `support > k * disturbance` instead of requiring `energy == 0`.
2. **Gate neighbour disturbance on own condition.** Apply the neighbour
   degradation term only to units that are themselves degraded
   (`ownSeverity > 0`), so a healthy unit is not pushed into degradation by a
   degraded neighbour.
3. **Edge-inward recovery rule.** Allow a unit whose own severity is below the
   neighbour mean by a margin to enter recovery (the documented transition-zone
   intent), breaking the symmetry.
4. **Policy-aware routing.** When the broad policy is `RECOVERY` and the local
   unit is `HEALTHY`, route to `applyRecovery` before the effective-stage
   degradation branch. This fixes visible recovery only; it does not fix the
   underlying local severity lock and is therefore not sufficient alone.

No fix was applied. No parameter was tuned.

---

## 7. Classification and campaign disposition

**Classification:** SOURCE-BUG — MUST STOP AND REPORT (Section 13.2:
ecological succession / spatial coupling semantics).

- Corrected S3-B: **FAIL — SOURCE-BUG (residual R2)**.
- Original S3-B: **FAIL — SOURCE-BUG (original build)** (unchanged).
- Run 1: **STOPPED** at the corrected S3-B.
- S3-C … S3-G, S4-A … S4-G, S5-A … S5-H, S6-A … S6-C: **NOT EXERCISED —
  SUSPENDED**.
- Run 2: not started. No shared/production deployment. No commits or pushes.
- Owner approval is required before changing the succession/spatial-coupling
  semantics and before continuing the campaign.

---

## 8. Deviations and preservation notes

1. **Deviation:** decisive run uses a disposable copy of the original defective
   state, not a fresh forestry cut. Reason and fresh-world evidence in §2.
2. **Preservation gap:** the fresh-world attempt reused harness IDs `utd-1` and
   `utd-2`, overwriting the original S3-B `utd-1-mining`/`utd-2-mining`
   records. The original counts remain recorded in `STAGE3/S3-B.md` and
   `runtime/server/logs/S3_session.log`; `utd-3-mining` and `utd-4-mining` are
   intact. No attempt was made to fabricate replacement records.
3. `world_b` is untouched: `utd_region_state.dat` still hashes
   `b817a477e6baa17768919c14a794256332eb02a6217d5052555944e23c56c1ef`.
   The disposable copy's final state is `f6563047…` (expected: it persisted the
   run).
4. All original S3-B evidence and verdicts remain in place. This file is
   additive.

---

## 9. Evidence

| Artifact | SHA-256 |
|---|---|
| `runtime/S3B_fixcopy_census_t0_-20_-13.json` (gt 987,391) | `3cbc8622d98a1c17e72886d2fc84403ba1de9708c03440337abdf51e1937b7bf` |
| `runtime/S3B_fixcopy_census_late_-20_-13.json` (gt 996,922) | `c01398d5b1f73f5b0451ff9b1eb9b883d9dab8fc105d938dc2e987cafe9cd2f6` |
| `runtime/S3B_fixcopy_census_late_-19_-13.json` (gt 1,001,580) | `652e6b9c0895d1a68d6c7e4cfac4944feef9471583e3e67d6453695f233e3b04` |
| `runtime/S3B_fixcopy_census_late_-20_-12.json` (gt 997,811) | `2b9c4ff535d99d71ca20875287159ffaa7783c479a7f650c5569349b9caf8ddc` |
| `runtime/S3B_fixcopy_census_late_-19_-12.json` (gt 998,848) | `4288938104a729b0a3395d6ed708a9d137ac8f3f4a92d6de264f89be00954d05` |
| `runtime/S3B_fixcopy_census_late_-22_-13.json` (gt 999,579) | `ee9dcc902eb0a321e10f5a370e29eb30b5429814e911ff90ccf6bed93746b7cb` |
| `runtime/S3B_fixcopy_census_late_-24_-12.json` (gt 1,002,588) | `441001d51a159eaa71ea3502e86c8965fdfa5458977d762534340d561a0dadc7` |
| `runtime/S3B_fixcopy_final_state.json` | `3735796424ac3ae5797049e44f6f5912cad835da92776a03f80fa7fb9f128079` |
| `runtime/S3B_fix_phase1_monitor.jsonl` | `7ec9fe4486f7c9b57f319c20cd4c42c65520f8af519325175ec9c0a4c4d8f686` |
| `runtime/server/logs/S3B_fixcopy_session.log` | `ae7e6c337b56d45c13ebbb2d91308103a276e429250c7364b3c2063c0273d5ed` |
| `runtime/server/world_s3b_fixcopy/data/utd_region_state.dat` (final) | `f6563047e3b342e067c9cf3c658e89bc20af732b3d266f4e3c76135164d15577` |
| Fresh-world pre-censuses (`world_s3b_fix`) | `95224ad5…`, `f85a73da…`, `3800293d…` (see `EVIDENCE_MANIFEST.md`) |
| Run telemetry | `runtime/server/logs/utd_experiments/2026-11-24T05-02-20/experiment.jsonl` (≈1.1 GB) |

Census files from the original S3-B remain unchanged and are referenced by
their original names.

---

# PART 2 — Second corrected rerun (owner-authorized R2 transition-zone rule)

## 10. What was changed (owner-approved R2 scope)

After Part 1, the owner authorized exactly one further change to the succession
transition logic — the **transition-zone (edge-inward) recovery rule** — with the
exact condition:

```
S_own > S̄_neighbours + 1e-6
```

reusing the existing documented constant `SpatialEcology.TRANSITION_DELTA
= 1.0e-6` (not `SuccessionModel.STAGE_HYSTERESIS = 0.25`). The owner required
the agent to test whether the rule actually breaks R2 and produces observable
recovery, and to stop and report — not tune — if it does not.

Changes (all confined to the succession transition logic and its tests):

| File | Change |
|---|---|
| `ecology/SuccessionModel.java` | new pure helper `transitionZoneNeighbourPressure(ownSeverity, neighbourMeanSeverity, neighbourPressure)`: returns `0.0` when `ownSeverity > neighbourMeanSeverity + SpatialEcology.TRANSITION_DELTA`, otherwise returns the (sanitized) neighbour pressure unchanged |
| `ecology/RegionEcologyManager.java` | the single local-unit production call site gates `SpatialEcology.neighbourDisturbance(...)` through the helper before summing it into `localDisturbance` |
| `test/.../S3BRecoveryCorrectionTest.java` | 7 new tests (16 total) covering eligibility, the strict-delta boundary, uniform-severity behaviour, inward propagation and control isolation |

No substrate equation, coefficient, rate, unrelated threshold, actuator
behaviour, AWE coupling or acceptance criterion was changed. `TRANSITION_DELTA`
was reused as-is; no new ecological parameter was introduced.

Engineering verification (rerun 2 build):

| Check | Result |
|---|---|
| `./gradlew test --offline` | BUILD SUCCESSFUL |
| `S3BRecoveryCorrectionTest` (16 tests) | PASS |
| AWE-7 deterministic digest | `a0163ec5cbe98a2f106b25f8ea473041982ab369d88b826e9486f76843e1810f` (unchanged) |
| AWE-7 `numerical.csv` SHA-256 | `2d06b18f4bec418dd2a0a9681cb02e111dd61c1ed457809c1e39a07aaae59aba` (identical before/after) |
| Production JAR | `545616ba…` (above), build `20261124_101400`, deployed to the server |

## 11. Method (equivalent conditions, fresh disposable world)

Per the directive, rerun 2 used a **fresh disposable world**, not the original
failed world:

| Item | Value |
|---|---|
| Source world (preserved, untouched) | `runtime/server/world_b` |
| Rerun world | `runtime/server/world_s3b_r2` (copy of `world_b`) |
| Region-state at copy time | `utd_region_state.dat` SHA-256 `b817a477e6baa17768919c14a794256332eb02a6217d5052555944e23c56c1ef` (identical to `world_b`) |
| `level-name` | `world_s3b_r2` |
| Region at boot | identity 1 (79→90 chunks), age 48,781, maturity 1.1970, `STRAINED`, trees 47, mined 505, stress 0; identity 2 (1 chunk) `DORMANT` |
| Loaded regions | 2 (within the 64-region cap) |
| JAR | `545616ba…` (build `20261124_101400`) |
| MC / Fabric / Java | 1.20.4 / Fabric loader 0.18.1 / Java 17 (`-Xmx3G`) |
| Disturbance method | none issued during the run (recovery-only isolation, as in rerun 1) |

Equivalent experimental conditions were preserved (same seed/biome, mod set,
config, control-region design, 64-region cap, observation procedure). The only
unavoidable deviation is the identity of the disposable world
(`world_s3b_r2` instead of `world_s3b_fixcopy`), as required so the original
failed world is not reused as the primary corrected test.

Method: stopped the fresh-world server cleanly; copied `world_b` → `world_s3b_r2`;
started the R2 JAR; confirmed region hydration; sampled `/utdserver regions`,
`/utdserver ecology`, `/utdserver chunkinfo`, `time query gametime` and the
session log; censused seven surfaces at t0 and late with `s3_surface_census.py`;
sampled the region/eco monitor (`S3B_r2_monitor.jsonl`, 35 samples). The server
was then stopped cleanly (`save-all flush` + `stop`).

## 12. Observations — recovery did not occur

### 12.1 Recovery policy engaged, exactly as in rerun 1

| Observation | Value |
|---|---|
| `[REGION_RECOVERING]` events (rerun 2) | **3,124** |
| `[REGION_COOLING]` events | 0 |
| `[REGION_REHEALED]` events | 1 (region 2, at boot) |
| Region 1 stress | 0 throughout (drained at boot) |
| Region 1 state | `STRAINED` (via `maturity > 0.5`; does not block the `RECOVERY` policy) |

### 12.2 Surface censuses — all seven chunks byte-identical (t0 vs late)

Authoritative, persisted evidence. For every chunk the block histogram **and**
the cover histogram are identical between t0 and late:

| Chunk | t0 gametime | late gametime | t0 = late blocks | covers |
|---|---|---|---|---|
| `(-20,-13)` | 984,662 | 1,018,609 | 64 coarse_dirt, 183 grass_block, 1 cobblestone, 7 unknown, 1 dirt | `{}` |
| `(-19,-13)` | 985,706 | 1,019,422 | 11 coarse_dirt, 233 grass_block, 1 cobblestone, 8 unknown, 3 dirt | `{}` |
| `(-20,-12)` | 987,216 | 1,020,340 | 239 grass_block, 1 dirt, 16 unknown | 17 short_grass, 4 fern |
| `(-19,-12)` | 988,443 | 1,021,090 | 15 coarse_dirt, 232 grass_block, 8 unknown, 1 dirt | `{}` |
| `(-21,-12)` | 989,992 | 1,022,129 | 243 grass_block, 4 dirt, 1 cobblestone, 8 unknown | 2 short_grass |
| `(-22,-13)` | 991,057 | 1,022,907 | 152 coarse_dirt, 84 grass_block, 10 gravel, 8 unknown, 2 dirt | `{}` |
| `(-24,-12)` | 992,205 | 1,023,976 | 243 grass_block, 5 cobblestone, 2 dirt, 6 unknown | 3 short_grass |

`blocks_equal=true` and `covers_equal=true` for all seven chunks. **No column
changed block or cover.** The coarse-dirt scars (`-20,-13`, `-19,-13`,
`-22,-13`, `-19,-12`) are unchanged; no coarse dirt was restored to grass and
no cover regrew.

### 12.3 Live session counters (observed via `/utdserver ecology`)

`visual_restored = 0` and `visual_regrown = 0` throughout the run (the paths
that increment them — `applyRecovery`, `applyRecoveryStage`, `applyGrowing` —
were never reached), while `visual_exposed` kept climbing (≈25 → ≈3,018) and
`visual_scars = 0`. These are process-session counters observed live; the
persisted, reproducible evidence of "no recovery" is §12.2.

### 12.4 Region-level state is **not** evidence of terrain recovery

`/utdserver chunkinfo` and the monitor report the **regional aggregate**:
`succession=stage=HEALTHY degradation=0.0000 ground=0.0000 vegetation=1.0000`.
That aggregate is derived from the region's summary statistics and **must not**
be read as restored terrain: the same monitor rows sit alongside censuses in
which every column is byte-identical to the degraded t0 state. Region-level
`HEALTHY` and local-unit recovery are distinct quantities; only the surface
census is authoritative for restoration (directive action 5).

### 12.5 Recovery window

Region 1's `RECOVERY` policy was active from boot (persisted low-tension state).
The last observation is gametime 1,023,976, i.e. ≈40,000 ticks after the copy's
boot gametime (≈984,000) and ≈34,000–39,000 ticks after the t0 censuses. The
acceptance window is 2,000 ticks. The run exceeds it by more than an order of
magnitude with **zero** surface restoration.

## 13. Why the authorized rule failed — uniform maximum local severity

R2 is a **uniform** degradation lock, and the authorized rule is a
**contrast** rule.

The helper suppresses the neighbour disturbance term only when

```
severity(own) > boundedMean(severity(neighbours)) + TRANSITION_DELTA      (1e-6)
```

In the preserved region, the persisted local units are all at (approximately)
the **same** severity — uniform maximum — because the original run left every
contiguous unit degraded together. Therefore, for essentially every unit:

```
severity(own) == boundedMean(severity(neighbours))          (contrast = 0)
```

so the strict condition `contrast > 1e-6` is **false everywhere**. The helper
therefore returns the neighbour pressure unchanged, `localDisturbance` stays
positive, `SuccessionModel.update` keeps taking the `energy > 0` branch, and
`degrade()` keeps resetting `recoveryProgress` to 0. Recovery remains
unreachable.

The rule is correct for the situation it targets — the documented transition
zone, where a severity **contrast** already exists (e.g. a lone disturbed chunk
surrounded by healthier ground) — but a contiguous, uniformly-degraded region
has no such contrast to exploit. A uniform lock cannot be broken by a
difference test: the rule needs a seed of lower-severity cells that does not
exist in the preserved defective state. This is why the corrected build again
produced `REGION_RECOVERING` events (broad policy) yet `visual_restored = 0`
(local units).

This was **not** repaired by tuning. No parameter was adjusted to force the
gate to fire, and no acceptance criterion was changed.

## 14. Acceptance table (S3-B, second corrected rerun)

| # | Acceptance item | Verdict | Evidence |
|---|---|---|---|
| 1 | `COARSE_DIRT` appears where `GRASS_BLOCK` was exposed (not `GRAVEL`) | PASS (inherited, preserved) | Original censuses; reruns did not alter the coarse scars |
| 2 | `GRAVEL` does not appear in the forestry area | NOT RE-VERIFIED | Copy contains mixed mining/forestry history (mined 505) |
| 3 | `DEAD_BUSH` appears at `STRAINED+`, not at `HEALTHY` | PASS (inherited) | Original censuses |
| 4 | Pattern is irregular | PASS (inherited) | Original 64/21/11 coarse pattern |
| 5 | **Recovery begins within 2,000 ticks of disturbance stopping** | **FAIL** | Policy active from boot; `visual_restored = 0`; all seven censuses byte-identical after ≈34,000–39,000 ticks |
| 6 | **Recovery visibly staged: ground before cover** | **FAIL (BLOCKED on #5)** | No ground restored (`visual_regrown = 0`); staging cannot begin |
| 7 | Control area unchanged | **NOT VERIFIED** | `(-24,-12)` is a region-1 member; not an independent control |

**Overall: FAIL — RESIDUAL SOURCE-BUG.** Rerun 2 confirms R2 is not resolved by
the authorized transition-zone rule.

## 15. Classification and campaign disposition (final)

**Classification:** SOURCE-BUG — MUST STOP AND REPORT (Section 13.2:
ecological succession / spatial-coupling semantics).

- Second corrected S3-B: **FAIL — RESIDUAL SOURCE-BUG**.
- First corrected S3-B (Part 1): FAIL — SOURCE-BUG (residual R2).
- Original S3-B: **FAIL — SOURCE-BUG (original build)** (unchanged).
- Run 1: **STOPPED** at the corrected S3-B (owner ruling).
- S3-C … S3-G, S4-A … S4-G, S5-A … S5-H, S6-A … S6-C:
  **NOT EXERCISED — SUSPENDED**.
- Run 2: not started. No shared/production deployment. No commits or pushes.
- Owner decision required before any further change to the
  succession/spatial-coupling semantics and before the campaign resumes.

## 16. Evidence (rerun 2)

All fourteen census files (seven t0, seven late) plus the monitor, the session
log and the world state:

| Artifact | SHA-256 |
|---|---|
| `runtime/S3B_r2_census_t0_-19_-12.json` (gt 988,443) | `bf2268b733e87a36ba4bfcad11c58197060f8f36f15abb2b2e3fe4dba00b3af5` |
| `runtime/S3B_r2_census_t0_-19_-13.json` (gt 985,706) | `9eb1364e3d52e97072c1aacfb2704ebaf1286940450400c39c0a3d08f6255ff8` |
| `runtime/S3B_r2_census_t0_-20_-12.json` (gt 987,216) | `8b85c230da4aea4fe3c7c5a4b90d2b6335dda8c52c2d994eac90d28961bc6c93` |
| `runtime/S3B_r2_census_t0_-20_-13.json` (gt 984,662) | `b136702a2be7f73b76818ee544f980f9f4ea3e99ce4830736159bf52287fbaf9` |
| `runtime/S3B_r2_census_t0_-21_-12.json` (gt 989,992) | `fee6b56d853fd0e168df7c185cf34384eabb7b2a5ca84a331d8eb5f1cc4867cc` |
| `runtime/S3B_r2_census_t0_-22_-13.json` (gt 991,057) | `3878cc689d099b9f56b4cac57951ae13f5adf387917f01e1af3511ae60f1e409` |
| `runtime/S3B_r2_census_t0_-24_-12.json` (gt 992,205) | `8d6c76035df8ebe7a09190aa39e53e19054c0fc17593e31a1cd7eee6a7bf4e99` |
| `runtime/S3B_r2_census_late_-19_-12.json` (gt 1,021,090) | `d38254b835e667ac9aa272aed2d94645b0519c1f066283c19a7f768af6972969` |
| `runtime/S3B_r2_census_late_-19_-13.json` (gt 1,019,422) | `a9da81a6cf1652a6938acfc03569e3112ff47c6d1fa6f5eddfaac7ea64035563` |
| `runtime/S3B_r2_census_late_-20_-12.json` (gt 1,020,340) | `7c001e85165e564d415c2969d9bb38f641febf9dead676dd7b6233830abd434a` |
| `runtime/S3B_r2_census_late_-20_-13.json` (gt 1,018,609) | `d903a9ca3151af50a99e46c652ed9aa05f621121666338675a4f632677de65e4` |
| `runtime/S3B_r2_census_late_-21_-12.json` (gt 1,022,129) | `87c61160d0d9883ec1656646c81cd7e1b43394e159683aa40c1b771b55e8a1a7` |
| `runtime/S3B_r2_census_late_-22_-13.json` (gt 1,022,907) | `0f97bf911f57f951580cf5b9c5dd06ff5f703ff63d1f40d868b760416b73174e` |
| `runtime/S3B_r2_census_late_-24_-12.json` (gt 1,023,976) | `1496ef55b22e5824dea677f4ae8cac7951d8603f8479eb261bbc46ab5ee06c9c` |
| `runtime/S3B_r2_monitor.jsonl` (35 samples, gt 1,008,651 → 1,016,869) | `81a10dd39c949b201783bb52715f70f6c6416c1348f85168c3edc5efe2d44dc4` |
| `runtime/server/logs/S3B_r2_session.log` (2,386,391 bytes) | `51264288ac4e06b0381165eb98bc1954cdb218ac4011a7316093ce2b67d6a996` |
| `runtime/preserved/S3B_r2_session.log` (preserved copy) | `51264288ac4e06b0381165eb98bc1954cdb218ac4011a7316093ce2b67d6a996` |
| `runtime/preserved/S3B_r2_latest.log` | `65445a6ef6f541099ad473bba9e4eb1de08ac672423ce8b7b5f3122e04a65380` |
| `runtime/server/world_s3b_r2/data/utd_region_state.dat` (final) | `747d8f74b5c6f231d899a6ad89b4581f60981ce146b53774061d1d4fd3b01870` |
| `runtime/preserved/world_s3b_r2_final/` (cold copy) | region state `747d8f74…` (identical to the live world) |
| Rerun 2 production JAR | `545616ba86edb85f5fdb05a4e6ff60a28ded871e10009e89b253a0d1ef5791bd` |

The full SHA-256 list for all fourteen rerun-2 censuses is in
`EVIDENCE_MANIFEST.md` §3b.

## 17. Preservation notes (rerun 2)

1. `world_b` is untouched: `utd_region_state.dat` still hashes
   `b817a477e6baa17768919c14a794256332eb02a6217d5052555944e23c56c1ef`.
2. `world_s3b_r2` is preserved in place and cold-copied to
   `runtime/preserved/world_s3b_r2_final/`; its session and latest logs are
   preserved under `runtime/preserved/`.
3. All Part 1 evidence (`world_s3b_fixcopy`, its censuses, monitor, logs) and
   the original S3-B evidence remain unchanged. This part is additive.
4. No file was rewritten to imply that any corrected run passed.
