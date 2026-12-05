# DEFECT REPORT — S3-B RECOVERY FAILURE: PERMANENT STRAINED LATCH

**Classification:** SOURCE-BUG — MUST STOP AND REPORT (Section 13.2)
**Campaign:** UTD autonomous live Minecraft 1.20.4 validation, Run 1
**Discovery stage:** S3-B — Forestry disturbance surface treatment
**Affected components:** `core/Region.getState()`, `ecology/RegionEcologyManager`
(`selectPolicy`, `onEndServerTick`), `ecology/RegionHistory`, substrate-derived
`RegionalSubstrateState`
**Status:** CONFIRMED — source path verified against the live `world_b` runtime.
**Action taken:** none. No source, equation, coefficient, threshold, rate or
configuration was changed. No fix applied.

---

## 1. Verdict

S3-B's recovery acceptance item fails, and the failure is caused by a
self-reinforcing state machine in production source, not by the experiment
design, not by configuration, and not by the test harness.

Three independent conditions each lock region identity 1 into the `STRAINED`
policy. Any one of them alone would prevent the `RECOVERY` policy:

1. `Region.getState()` returns `STRAINED` for **any region older than 900
   region refreshes** (`age > 900`). Region age is one-way. With a 20-tick
   refresh cadence this is **18,000 game ticks (~15 minutes)**. The live region
   crossed it at age 901 while its tension (0.118) and maturity (0.105) were
   both below every other `STRAINED` trigger, and never left `STRAINED`.
2. While the region state is `STRAINED`, `onEndServerTick()` adds
   `+1` stress **per surface column** (up to 4 per region step), but subtracts
   stress only when the selected policy is `RECOVERY` (or the state is
   `GROWING`/`DORMANT`). Once `currentStress >= 8`, `selectPolicy()` returns
   `STRAINED` before it can ever reach the `currentStress < 4` recovery branch.
   The counter is clamped at 20 and never falls again.
3. `selectPolicy()` also returns `STRAINED` whenever
   `(meanMemory > 0.05 || meanTension >= 0.42) && treesCut >= 28`.
   `treesCut` is a lifetime counter that never decays; the observed region had
   `treesCut = 47` and `meanMemory = 0.6572`.

The observed post-disturbance behaviour is exactly what this source predicts:
region 1 has remained `STRAINED stress=20` from game tick ~70,000 to at least
game tick ~934,000, produced no `REGION_COOLING` or `REGION_REHEALED` event at
all, and its censused surface retained `COARSE_DIRT` and zero cover more than
10,000 ticks after cutting stopped (acceptance requires recovery to begin
within 2,000 ticks).

This is not a claim that recovery is mathematically impossible in general. The
succession equations do permit recovery and the local units have a recovery
path. The claim is narrower and fully evidenced: **the broad `RECOVERY` policy
is unreachable for an old, history-bearing region under the observed
conditions, so the required recovery could not begin.**

Because correcting this changes ecological state transitions, stress
evolution, and/or region thresholds, it falls under
**Section 13.2 — SOURCE-BUG — MUST STOP AND REPORT**. Run 1 is stopped.

---

## 2. Observed behaviour being explained

From the existing S3-B evidence (not regenerated):

| Observation | Value / evidence |
|---|---|
| Region identity | 1 (`world_b`, seed `awe_live_stage3_20261122`, value `430983785`) |
| Disturbance stop | `utd-4-mining` intervention ended tick `62533` (`record.json`) |
| Region at the S3-B window | `chunks=29 trees=41 mined=229 state=STRAINED stress=20 maturity=0.3794` (gt ≈ 77,613) |
| Surface before | `S3B_census_pre.json` gt 34219: 236 grass, 5 dirt, 0 coarse dirt, 44 short grass, 9 fern |
| Surface at recovery window | `S3B_census_rec1_-20_-13.json` gt 72841: **64 coarse_dirt**, 183 grass, 1 cobblestone, 1 dirt, **0 covers** |
| Adjacent degraded chunks | `-20,-14`: 21 coarse_dirt; `-19,-13`: 11 coarse_dirt (gt 73722 / 74597) |
| Control at the time | `S3B_census_control_-24,-12.json` gt 75665: 252 grass, 2 dirt, 8 short grass, **no coarse dirt** |
| GRAVEL | 0 in every censused chunk |
| Severity-4 scars | `COBBLESTONE` present (1, 6, 1) — `applyFractured` ran |
| Process counters | `visual_exposed`, `visual_dead_bush`, `visual_scars` non-zero |

The direct evidence of failure is the **persistent surface census** and the
**absence of `REGION_COOLING` / `REGION_REHEALED`**, not the process-global
visual counters. `visual_restored` is a global counter; it was 0 at the S3-B
observation and is 39 much later, and it cannot be attributed to the S3-B
chunks (it is incremented by any region, including the one-chunk region 2 that
does receive `RECOVERY`). It is not used here as proof of S3-B recovery.

---

## 3. Exact source mechanism

### 3.1 Region state is forced to STRAINED by age — the primary lock

`src/main/java/com/utdmod/core/Region.java`:

```java
264:    public RegionState getState() {
265:        if (maturity > 2.25 && age > 3200) {
266:            return RegionState.ANCIENT;
267:        }
268:        if (meanTension >= TensionThresholds.CHUNK_FRACTURED_THRESHOLD && chunkCount >= 6
269:                && fracturedChunks >= Math.max(1, chunkCount / 8)) {
270:            return RegionState.FRACTURED;
271:        }
272:        if (meanTension >= TensionThresholds.CHUNK_STRAINED_THRESHOLD || maturity > 0.5 || age > 900) {
273:            return RegionState.STRAINED;
274:        }
275:        if (meanTension >= 0.35 || maturity > 0.35) {
276:            return RegionState.GROWING;
277:        }
278:        return RegionState.DORMANT;
279:    }
```

`age` is not a physical age and is not bounded: it increments by one on every
region refresh (`src/main/java/com/utdmod/core/RegionManager.java`):

```java
281:                return new IdentityAssignment(
282:                    candidate.getIdentityId(),
283:                    candidate.getAge() + 1,
284:                    candidate.getMaturity(),
285:                    true);
...
291:        return new IdentityAssignment(fresh, 1, 0.0, false);
```

Region refresh runs every 20 ticks
(`src/main/java/com/utdmod/core/TensionServerTick.java`):

```java
210:        // 3. Region refresh (every 20 ticks)
211:        if (tickCounter % 20 == 0) {
212:            RegionManager.refresh(server, tickCounter);
213:        }
```

Therefore `age > 900` is reached at **18,000 ticks** and is permanent for a
region whose identity survives. Only `ANCIENT` (`maturity > 2.25 && age > 3200`)
or `FRACTURED` (higher tension) removes the `STRAINED` floor; neither is a
recovery transition. `GROWING`/`DORMANT` become unreachable for the region.

**Live confirmation of exactly this clause.** Region 1's state history in
`runtime/server/logs/S3_session.log`:

```
[15:10:26] [REGIONS]Region 1 state=DORMANT  age=891 meanT=0.1177 maturity=0.1046 meanMem=0.4293
[15:10:31] [REGIONS]Region 1 state=DORMANT  age=896 meanT=0.1179 maturity=0.1050 meanMem=0.4304
[15:10:36] [REGIONS]Region 1 state=STRAINED age=901 meanT=0.1181 maturity=0.1053 meanMem=0.4314
[15:10:41] [REGIONS]Region 1 state=STRAINED age=906 meanT=0.1184 maturity=0.1056 meanMem=0.4324
```

Tension is 0.118 (far below `CHUNK_STRAINED_THRESHOLD = 0.35`), maturity is
0.105 (far below 0.5), and the state changes on the exact refresh where
`age` crosses 900. The only possible trigger is `age > 900`. The state never
returned to `DORMANT` or `GROWING`: the parsed session history contains
`DORMANT` only for ages 1–896 and `STRAINED` for ages 901–46,846.

### 3.2 The stress ratchet — the policy lock

`src/main/java/com/utdmod/ecology/RegionEcologyManager.java`, per-column loop:

```java
1455:                RegionState state = region.getState();
...
1462:                EcologyPolicy policy = selectPolicy(state, history, substrateState, currentStress, lowTensionTicks);
...
1473:                if (policy == EcologyPolicy.RECOVERY && currentStress > 0) {
1474:                    recoveriesApplied += applied;
1475:                    currentStress = Math.max(0, currentStress - 1);
1476:                    recoveringTransition = true;
...
1481:                if (state == RegionState.STRAINED) {
1482:                    currentStress = Math.min(MAX_STRESS, currentStress + 1);
1483:                } else if (state == RegionState.FRACTURED) {
1484:                    currentStress = Math.min(MAX_STRESS, currentStress + 2);
1485:                } else if (state == RegionState.ANCIENT) {
1486:                    currentStress = Math.min(MAX_STRESS, currentStress + 1);
1487:                } else if (state == RegionState.GROWING || state == RegionState.DORMANT) {
1488:                    currentStress = Math.max(0, currentStress - 1);
1489:                }
```

and the selection rule:

```java
1685:        if (state == RegionState.STRAINED) {
1688:            boolean substrateStressed = meanTension >= TensionThresholds.CHUNK_FRACTURED_THRESHOLD * 0.7
1689:                || meanMemory > 0.05;
1690:            if (currentStress >= 8 || (substrateStressed && history.getTreesCut() >= 28)) {
1691:                return EcologyPolicy.STRAINED;
1692:            }
1693:            // Recovery requires sustained low tension, not just low stress counter.
1694:            // At least 40 region ticks (160 server ticks ≈ 8s) of low tension.
1695:            if (currentStress < 4 && lowTensionTicks >= 40) {
1696:                return EcologyPolicy.RECOVERY;
1697:            }
1698:            return EcologyPolicy.GROWING;
1699:        }
```

Cadence (`RegionEcologyManager`):

```java
45:    private static final int REGION_STEP = 4;
46:    private static final int CHUNKS_PER_REGION = 2;
47:    private static final int BLOCKS_PER_CHUNK = 2;
48:    private static final int MAX_STRESS = 20;
```

The stress increment is **per column**, not per region step: up to 2 chunks ×
2 columns = **4 increments per region step** (every 4 ticks). Once state is
`STRAINED` and `currentStress` reaches 8, `selectPolicy` returns `STRAINED`
on every column, so the decrement branch at line 1475 can never run, while
line 1482 keeps adding. The counter saturates at `MAX_STRESS = 20` and stays
there. The only decrement paths require `GROWING`/`DORMANT` (unreachable by
§3.1) or `RECOVERY` (unreachable because it requires `currentStress < 4`).

### 3.3 The history/memory lock — independent of stress

`RegionHistory` counters are lifetime counters with no decay
(`src/main/java/com/utdmod/ecology/RegionHistory.java`):

```java
34:    public void recordTreeCut() {
35:        treesCut++;
38:    public void recordBlocksMined() {
39:        blocksMined++;
```

`selectPolicy` line 1690 uses `history.getTreesCut() >= 28` together with
`meanMemory > 0.05`. The live region had `trees=47` and `meanMem=0.6572`. Thus
even if `currentStress` were reset to zero (for example by a server restart,
because `stressByRegion` is transient), region 1 would still select `STRAINED`
as long as the lifetime tree counter is ≥ 28 and substrate memory remains
above 0.05. This is a second, independent absorber.

### 3.4 Actual execution order for one column

For every processed surface column:

1. `state = region.getState()` → `STRAINED` (age > 900).
2. `policy = selectPolicy(state, history, substrate, currentStress, lowTensionTicks)`.
   With `currentStress = 20` (or with `treesCut ≥ 28 && meanMemory > 0.05`)
   this is `STRAINED`.
3. `applySuccessionAction(..., policy = STRAINED, effectiveStage, ...)`
   applies degradation severity ≥ 2 (unless the *local* effective stage is a
   recovery stage or ANCIENT).
4. `policy != RECOVERY`, so no stress decrement.
5. `state == STRAINED`, so `currentStress + 1` (clamped at 20).
6. Store `currentStress = 20` (`stressByRegion.put`, line 1514).

No step can lower the stress, and no step can change the state while `age > 900`.

### 3.5 Live stress trajectory

`identity=1 ... stress=20` first appears at gt ≈ 70,000 (age 3481) and is
still `stress=20` at gt ≈ 934,000 (age 46,707). The session contains
**0** `REGION_RECOVERING region=1` events after the stress reached 20, and
**0** `REGION_COOLING` and **0** `REGION_REHEALED` events in the entire
session. Region 2 (`age=15,292`, `meanT=0.1051`, `maturity=0.1051`, `stress=1`)
does emit `REGION_RECOVERING`, which confirms the recovery path itself is
functional when stress stays below 4; it is the stress/age lock on region 1
that removes it.

---

## 4. Endogenous AWE coupling — separate analysis

Data flow from AWE substrate into succession:

| Coupling | Where | Direction | Effect on recovery |
|---|---|---|---|
| `meanTension` | `RegionalSubstrateState.from(region)` → `selectPolicy` and `recoverySupport` | continuous | **Enables** recovery when low: `recoverySupport = clamp(1 - meanT/0.35)` once `lowTensionTicks >= 40`. Region 1 meanT = 0.1346 → support ≈ 0.62, so coupling is not blocking local recovery. |
| `meanMemory` | `selectPolicy` line 1688-1690 | threshold (> 0.05) | **Blocks** policy recovery when combined with lifetime `treesCut >= 28`. Observed 0.6572; did not fall below 0.05 during the session. |
| `lowTensionTicks` | `onEndServerTick` 1366-1372 → `recoverySupport` | counter | Required for positive recovery support; satisfied (meanT < 0.35). |
| disturbance breakdown | counters delta → `SuccessionModel.update` | continuous | Drives degradation; zero after cutting stops. |
| `currentStress` | internal to `RegionEcologyManager` | feedback | **Not** an AWE variable; it is the region-state feedback ratchet in §3.2. |

Conclusion: endogenous coupling is **not** the primary cause. Low substrate
tension actually *favours* recovery and produces positive recovery support;
substrate memory participates in the secondary (history/memory) lock, but the
primary lock (`age > 900`) and the stress ratchet are independent of AWE.
No coupling equation was altered or disabled.

---

## 5. Recoverability — three separate claims

- **Mathematical model permits recovery:** yes. `SuccessionModel.update()`
  with `energy == 0` and `support > 0` calls `recover()`, which lowers
  `degradationProgress`, advances the recovery ladder and can settle at
  `HEALTHY` (`SuccessionModel.java` 246-298).
- **Implementation permits recovery:** yes, conditionally. The local unit path
  is gated by `recoverySupport` (`RegionEcologyManager.java` 1284-1290, 1427-1431)
  and the surface path by `applyRecoveryStage` / `applyRecovery` /
  `applyGrowing` (1950-2095). Region 2 demonstrates the policy path live.
  But the **broad policy** recovery path is unreachable for region 1 under the
  observed age/stress/history conditions by the source transitions quoted above.
- **Live integrated system demonstrated recovery in the S3-B area:** no.
  The censused S3-B chunks retained coarse dirt and no cover > 10,000 ticks
  after disturbance stopped. This is the acceptance failure.

Limitation: the per-chunk local `SuccessionState` is not exposed by any command
(`[UTD-CHUNK-ECO]` prints the **regional** succession for the identity, not the
local unit), so local recovery cannot be measured directly; only the surface
census is authoritative. No isolated mathematical run was performed, so this
report does not claim a formal impossibility for all initial conditions.

---

## 6. Observed behaviour vs. cause

| Finding | Establishes | Not proof of |
|---|---|---|
| `coarse_dirt` 64 at gt 72841, 0 covers; pre-census 0 coarse dirt | persistent surface degradation (observation) | why it persists |
| `REGION_COOLING = 0`, `REGION_REHEALED = 0`; `REGION_RECOVERING region=1 = 0` after stress 20 | recovery policy never engaged for region 1 | block-level mechanism on its own |
| `state=STRAINED` from age 901 at meanT 0.118 / maturity 0.105 | the age clause forces `STRAINED` | whether that was intended |
| `stress=20` from gt ≈ 70k to ≈ 934k | the stress counter is absorbing under `STRAINED` | exact per-column timing beyond §3.2 |
| `trees=47`, `meanMem=0.6572` | the independent history/memory lock is active | memory's future decay rate |
| `visual_restored = 39` (global, later) | some recovery code ran somewhere | persistent restoration of the S3-B chunks |
| `visual_dead_bush = 1805 → 10719` (global) | `setBlockState(DEAD_BUSH)` executed | persistent dead bushes (none remained in the censused chunks) |
| GRAVEL = 0, COARSE_DIRT > 0 | forestry `EXPOSE_DIRT` path; mining treatment not dominant in those chunks | absence of mining elsewhere |
| COBBLESTONE scars | `applyFractured` (severity 4) ran | which exact columns were severity 4 |

---

## 7. Why this needs a simulation-semantics decision

A correction necessarily touches one or more of:

- region state classification (`age > 900`, `maturity > 0.5`),
- ecological stress evolution (per-column increment, `MAX_STRESS`, thresholds),
- recovery eligibility (`currentStress < 4`, `lowTensionTicks >= 40`),
- lifetime history semantics (`treesCut >= 28` with no decay),

and therefore can change succession rates/outcomes and headless results. It is
excluded from the structural-fix category of Section 13.2. The owner must
decide the intended semantics.

### Candidate minimal fixes (NOT applied — for owner decision only)

1. If old regions are expected to recover: remove/replace `|| age > 900` in
   `Region.getState()` so age alone cannot force `STRAINED`, and let the
   existing substrate-mediated recovery decide.
2. If only low-stress regions should recover: allow `STRAINED` stress to
   decrease when substrate tension is low and sustained (`lowTensionTicks`),
   and/or make the per-column increment per-region-step.
3. If lifetime history should not be permanent: age out or window
   `treesCut`/`blocksMined`, or use recent-window counters in `selectPolicy`.
4. If the intended design is "old regions are permanently strained": document
   that recovery from `STRAINED` is not supported, and amend the acceptance
   criterion accordingly — an owner decision, not an agent change.

Each option changes simulation semantics and requires owner approval. None was
applied.

---

## 8. Section 13.2 classification and campaign disposition

**Classification:** SOURCE-BUG — MUST STOP AND REPORT (simulation semantics).

- S3-B: **FAIL — SOURCE-BUG** (recovery acceptance item).
- Run 1: **STOPPED**.
- S3-C through S3-G: **SUSPENDED**.
- Stages 4–6: **NOT EXECUTED**.
- Run 2: **NOT STARTED**.
- Final report: **must not declare the campaign complete**.
- No source modification, no coefficient/threshold/rate/equation change, no
  acceptance-criterion change.
- `analysis/AWE_LIVE_VALIDATION/STAGE3/S3-B.md` records the full S3-B result
  and the per-item acceptance table.
- Owner approval is required before any correction or continuation.

---

## 9. Evidence preserved

Worlds (untouched): `world_b` (region 1 / S3-B), `world_s2`, `world_s2a_1/2`,
`world_a`. Censuses: `runtime/S3B_census_pre.json`,
`S3B_census_mid*.json`, `S3B_census_rec1_*.json`,
`S3B_census_control_-24_-12.json`, `S3B_baseline.json`,
`S3B_monitor.jsonl`. Harness: `runtime/server/logs/utd_harness/utd-{1..4}-mining/`
(`utd-4`: requested 10, removed 10, verified true, `FAILED` intervention
timeout, end tick 62533, `recovery_start_tick=None`). Experiment telemetry:
`runtime/server/logs/utd_experiments/2026-11-23T14-48-21/experiment.jsonl`.
Session log: `runtime/server/logs/S3_session.log`. Screenshots:
`screenshots/S3B_00_joined.png` … `S3B_03_chattest2.png`. Historical stages:
`STAGE1/`, `STAGE2/`, `STAGE3/S3-A.md`. Source excerpts quoted above with line
numbers. Git state and dirty working tree left intact.

## 10. Confirmation

No source, simulation equation, coefficient, threshold, rate, world,
configuration or acceptance criterion was modified. Only this report,
`STAGE3/S3-B.md`, and the disposition rows of `ACCEPTANCE_MATRIX.csv` were
written.

---

# ADDENDUM A — correction applied (owner-approved)

After the report above was delivered, the owner approved one combined,
substrate-gated correction of the three locks. The correction is uncommitted in
the working tree:

| File | Change |
|---|---|
| `core/Region.getState()` | removed `|| age > 900`; age no longer forces `STRAINED` |
| `ecology/RegionEcologyManager.selectPolicy()` | `STRAINED` escalation requires substrate confirmation (`meanT >= 0.42`, or `meanMemory > 0.05 && meanT >= 0.35`); `RECOVERY` on `lowTensionTicks >= 40 && !substrateStressed` |
| `RegionEcologyManager.nextStress()` | stress advances at most once per `REGION_STEP`, not per column |
| `treesCut >= 28` | escalates only while the substrate is actually stressed |
| `S3BRecoveryCorrectionTest` | 9 focused tests |

Verification: full `./gradlew test --offline` BUILD SUCCESSFUL; focused class
re-run BUILD SUCCESSFUL; AWE-7 deterministic digest unchanged
`a0163ec5cbe98a2f106b25f8ea473041982ab369d88b826e9486f76843e1810f`;
`numerical.csv` SHA-256 unchanged
`2d06b18f4bec418dd2a0a9681cb02e111dd61c1ed457809c1e39a07aaae59aba`.
Build `20261124_012929`, JAR
`ac118d7eb45415dd0fcc56c8dd773d38ecbe232e5db6bacf76e03ee0ca489cf5`,
HEAD `6a997755…`, dirty tree.

The correction was then tested against the exact preserved defective state
(`world_b` → disposable `world_s3b_fixcopy`). Full report:
`STAGE3/S3-B_corrected.md`.

---

# ADDENDUM B — corrected-build result: residual defect R2 (spatial degradation lock)

**Corrected S3-B verdict:** **FAIL — SOURCE-BUG (residual R2)**.
**Original S3-B verdict:** unchanged — **FAIL — SOURCE-BUG (original build)**.
**Campaign:** remains **STOPPED** under Section 13.2.

## B.1 What the correction fixed

The broad policy lock is gone. On the preserved defective state the corrected
build restored region 1 as `STRAINED` (90 chunks, maturity 1.1990, meanT
0.1345, trees 47, mined 505, stress 18) and then:

- selected `RECOVERY` immediately (persisted `lowTensionTicks >= 40`, substrate
  not stressed);
- emitted **1,223** `[REGION_RECOVERING] region=1` diagnostics;
- drained stress **18 → 0**, where the original run was pinned at 20 for
  ~880,000 ticks;
- recorded no `REGION_COOLING` because the region state remains `STRAINED` via
  `maturity > 0.5` (this does not block the `RECOVERY` policy).

## B.2 What still fails

Over ≈20,331 game ticks after onset (gt 982,919 → 1,003,250; 5,085 region
steps; 14,696 sampled surface columns):

| Counter | Final |
|---|---:|
| `visual_restored` | **0** |
| `visual_regrown` | **0** |
| `visual_thinned` | 0 |
| `visual_exposed` | **1,774** (rising throughout) |
| `visual_scars` | 0 |
| `visual_dead_bush` | 38 |

- `(-20,-13)` is byte-for-byte unchanged from the original failure:
  64 coarse dirt, 183 grass, 1 cobblestone, 7 unknown, 1 dirt, **0 cover** — at
  the copy's t0 (gt 987,391) and at gt 996,922.
- `(-19,-13)` is unchanged from its original census (11 coarse / 233 grass).
- No ground-before-cover staging occurred because no ground was restored.

## B.3 Root cause of R2

`visual_exposed` is incremented only by the degradation branches
(`applyEarlyDisturbance`, `applyStrained`, `applySevereDegradation`,
`applyFractured`). It kept rising under a `RECOVERY` policy, so the column
router was receiving a **degradation-family local effective stage**:
`applySuccessionAction` uses `severity = max(policySeverity(policy),
effectiveStage.index())`, and only reaches `applyRecovery` when `severity <= 0`.

The local units cannot leave the degradation family because of the spatial
coupling:

```java
// RegionEcologyManager (per chunk, per region step)
double localDisturbance = local.localDisturbance()
    + SpatialEcology.neighbourDisturbance(neighbours[0], NEIGHBOUR_WEIGHT);
// SpatialEcology
double normalised = mean / SuccessionModel.MAX_PROGRESS;          // mean severity / 4
return clamp(weight * normalised, 0.0, NEIGHBOUR_INFLUENCE_MAX);  // 0.35 * mean/4
// SuccessionModel.update
if (energy > 0.0) {
    degrade(state, energy);          // sets recoveryProgress = 0
} else if (support > 0.0 && state.degradationProgress() > 0.0) {
    recover(state, support);
}
```

Any owned neighbour with severity > 0 contributes positive `energy`, which
degrades the unit and **resets recovery progress to zero**. Recovery is only
reachable when the mean severity of every owned cardinal neighbour is exactly
zero. In a contiguous degraded region every unit has a degraded owned
neighbour, so no unit can recover; the state is absorbing. This is independent
of the broad policy and was not addressed by Addendum A.

The first report's claim was deliberately narrower ("recovery policy is
unreachable"), and the corrected run confirms that claim: the policy is now
reachable, but surface recovery is still vetoed by the local spatial lock.

## B.4 Required owner decision — candidate minimal fixes (NOT applied)

Each candidate changes succession or spatial-coupling semantics, so none was
applied:

1. Net-drive recovery: when `support > 0`, let recovery offset neighbourhood
   pressure instead of requiring `energy == 0`.
2. Apply the neighbour degradation term only when the unit's own severity > 0,
   so a healthy unit cannot be pushed into degradation by a degraded neighbour.
3. Add an edge-inward recovery rule: a unit whose own severity is below the
   neighbour mean by a margin may recover (the documented transition-zone
   intent).
4. Policy-aware routing: when the broad policy is `RECOVERY` and the local unit
   is `HEALTHY`, route to `applyRecovery` first. This changes visible recovery
   only and does not cure the local severity lock.

## B.5 Preservation note

The fresh-world preconditioning attempt reused harness IDs `utd-1` and `utd-2`
and overwrote the original S3-B records at those paths. The original counts
remain in `STAGE3/S3-B.md` and `runtime/server/logs/S3_session.log`;
`utd-3-mining` and `utd-4-mining` are intact. `world_b` and its region-state
file are untouched (`sha256 b817a477…`). This is disclosed as a preservation gap
in `STAGE3/S3-B_corrected.md` §8 and in `EVIDENCE_MANIFEST.md`.

## B.6 Disposition

- Corrected S3-B: **FAIL — SOURCE-BUG (residual R2)**.
- Run 1: **STOPPED**; S3-C…S3-G, Stages 4–6: **NOT EXERCISED — SUSPENDED**.
- No tuning, no acceptance change, no commit/push, no deployment.
- Owner approval is required before any change to the succession/spatial
  coupling and before the campaign resumes.

---

# ADDENDUM C — second corrected rerun: residual defect R2 persists (uniform lock)

**Second corrected S3-B verdict:** **FAIL — RESIDUAL SOURCE-BUG**.
**First corrected S3-B verdict:** unchanged — **FAIL — SOURCE-BUG (residual R2)**.
**Original S3-B verdict:** unchanged — **FAIL — SOURCE-BUG (original build)**.
**Campaign:** remains **STOPPED** under Section 13.2 (owner ruling).

## C.1 Authorized second change (exact scope)

After Addendum B, the owner authorized exactly one further change — the
**transition-zone (edge-inward) recovery rule** — with the exact condition:

```
S_own > S̄_neighbours + 1e-6
```

reusing the existing documented constant `SpatialEcology.TRANSITION_DELTA
= 1.0e-6` (explicitly **not** `SuccessionModel.STAGE_HYSTERESIS = 0.25`). The
owner required the agent to test whether the rule actually breaks R2 and
produces observable recovery, and to stop and report — not tune — if it does
not.

Scope applied (uncommitted, working tree):

| File | Change |
|---|---|
| `ecology/SuccessionModel.java` | pure helper `transitionZoneNeighbourPressure(ownSeverity, neighbourMeanSeverity, neighbourPressure)` → `0.0` when `ownSeverity > neighbourMeanSeverity + TRANSITION_DELTA`, else the sanitized neighbour pressure |
| `ecology/RegionEcologyManager.java` | the single local-unit production call site gates `SpatialEcology.neighbourDisturbance(...)` through the helper |
| `test/.../S3BRecoveryCorrectionTest.java` | 7 new tests (16 total) |

No substrate equation, coefficient, rate, unrelated threshold, actuator
behaviour, AWE coupling or acceptance criterion was changed. `TRANSITION_DELTA`
was reused as-is; no new ecological parameter was introduced.

Build/deploy: build `20261124_101400`, JAR
`545616ba86edb85f5fdb05a4e6ff60a28ded871e10009e89b253a0d1ef5791bd`,
HEAD `6a997755…`, dirty tree. `./gradlew test --offline` BUILD SUCCESSFUL
(16 focused tests PASS); AWE-7 deterministic digest unchanged
`a0163ec5…e1810f`; `numerical.csv` SHA-256 unchanged `2d06b18f…9aba`.

## C.2 Result — still no surface recovery

Rerun 2 used a **fresh disposable world** (`world_s3b_r2`, a copy of the
preserved `world_b`) under equivalent conditions, not the original failed world.

| Observation | Value |
|---|---|
| `[REGION_RECOVERING] region=1` events | **3,124** |
| `[REGION_COOLING]` events | 0 |
| `[REGION_REHEALED]` events | 1 (region 2, at boot; not S3-B) |
| Region 1 stress | 0 throughout (drained at boot) |
| Region 1 state | `STRAINED` (via `maturity > 0.5`; does not block the `RECOVERY` policy) |
| `visual_restored` | **0** |
| `visual_regrown` | **0** |
| `visual_exposed` | ≈25 → ≈3,018 (climbing throughout) |
| `visual_scars` | 0 |

**Persisted surface censuses (authoritative):** all seven sampled chunks
(`-20,-13`, `-19,-13`, `-20,-12`, `-19,-12`, `-21,-12`, `-22,-13`, `-24,-12`)
are **byte-identical** between the t0 and late passes — `blocks_equal=true` and
`covers_equal=true` for every chunk. The coarse-dirt scars are unchanged; no
coarse dirt was restored to grass and no cover regrew. The last observation is
at gametime 1,023,976, more than an order of magnitude beyond the 2,000-tick
acceptance window, with zero restoration.

## C.3 Root cause — the rule is a contrast test and R2 is a uniform lock

The authorized rule suppresses the neighbour-disturbance term **only when a
severity contrast exists**:

```
severity(own) > boundedMean(severity(neighbours)) + TRANSITION_DELTA   (1e-6)
```

In the preserved region the persisted local units sit at (approximately) the
**same** severity — **uniform maximum** — because the original run left every
contiguous unit degraded together. Therefore, for essentially every unit:

```
severity(own) == neighbourMeanSeverity        ⟹        contrast = 0
```

so the strict condition `contrast > 1e-6` is **false everywhere**. The helper
returns the neighbour pressure unchanged, `localDisturbance` stays positive,
`SuccessionModel.update` keeps taking the `energy > 0` branch, and `degrade()`
keeps resetting `recoveryProgress` to 0. Recovery remains unreachable.

A **uniform** lock cannot be broken by a **difference** test. The rule is
correct for the situation it targets — the documented transition zone, where a
severity contrast already exists (e.g. a lone disturbed chunk surrounded by
healthier ground) — but a contiguous, uniformly-degraded region offers no seed
of lower-severity cells for the contrast to exploit. This is precisely why the
corrected build again produced `REGION_RECOVERING` events (broad policy) yet
`visual_restored = 0` (local units). No parameter was tuned to force the gate to
fire; no acceptance criterion was changed.

## C.4 Region-level state is not evidence of terrain recovery

`/utdserver chunkinfo` and the monitor report a **regional aggregate**, e.g.
`succession=stage=HEALTHY degradation=0.0000 ground=0.0000 vegetation=1.0000`,
derived from the region's summary statistics. That aggregate **must not** be
read as restored terrain: the same monitor rows sit alongside surface censuses
in which every sampled column is byte-identical to the degraded t0 state.
**Region-level `HEALTHY` succession and local-unit recovery are distinct
quantities; only the surface census is authoritative for restoration.** The
aggregate showing `HEALTHY` while the terrain is unchanged is itself a
misleading-reporting hazard and is recorded as such.

## C.5 Disposition

- Second corrected S3-B: **FAIL — RESIDUAL SOURCE-BUG**.
- First corrected S3-B (Addendum B): **FAIL — SOURCE-BUG (residual R2)**.
- Original S3-B: **FAIL — SOURCE-BUG (original build)** (unchanged, preserved).
- Run 1: **STOPPED** (owner ruling); S3-C…S3-G, Stages 4–6:
  **NOT EXERCISED — SUSPENDED**.
- No tuning, no acceptance change, no commit/push, no deployment.
- Owner decision required before any further change to the
  succession/spatial-coupling semantics and before the campaign resumes.

Full rerun-2 report: `STAGE3/S3-B_corrected.md` Part 2 (§10–§17). Evidence
SHA-256 list: `STAGE3/S3-B_corrected.md` §16 and `EVIDENCE_MANIFEST.md` §3b.

---

## D. Correction history — Rule N (2026-11-27)

The residual R2 defect was the transition-zone rule itself. In the RERUN3 JAR,
`transitionZoneNeighbourPressure` admitted neighbour disturbance whenever
`ownSeverity < neighbourMeanSeverity − Δ`, including on heavily degraded units.
Partial recovery therefore re-opened DEGRADE and `degrade()` zeroed
`recoveryProgress`, pinning the uniform interior.

The authorized minimal correction (Rule N) gates neighbour pressure to
**undisturbed** ground only:

```
if (own > TRANSITION_DELTA) return 0;
if (own < mean - TRANSITION_DELTA) return pressure;
return 0;
```

Live validation on the preserved uniformly degraded baseline
(`world_s3b_r4`, corrected JAR `d952a9c5…aa50f`, 39,030 ticks) produced
**2,162 verified `coarse_dirt → grass_block` mutations** across 2,138 columns
and 54 chunks, `visual_restored = 1,978`, `visual_regrown = 2,036`,
`visual_exposed = 0`; target `(-20,-13)` coarse **64 → 39**, covers **0 → 16**.

**Disposition:** R2 is **CONFIRMED RESOLVED**. Full S3-B gate **NOT CLEARED**
strictly (item 5 marginal at 2,168 ticks; item 7 independent control still
unverified). Ancient treatment **NOT OBSERVED** (maturity 1.06 < 2.25).
See `S3B_FINAL_VERDICT.md` and `S3B_RERUN4/S3B_RERUN4_REPORT.md`.

---

# ADDENDUM M4 — AWE-7 digest gate failure under corrected working tree (2026-12-05)

**Classification:** OWNER DECISION REQUIRED — digest change (M4 §11 stop condition)
**Milestone:** M4 world-system integration, headless closure gate
**Command:** `./gradlew runAwe7Validation`

## Finding

The isolated AWE-7 numerical digest verification FAILS against the current working tree:

1. **Digest changed.** Deterministic digest `84204c360c9f7f109bcf3136c49d14adf79d52c436c380d326732de09067de66`, versus the baseline `a0163ec5cbe98a2f106b25f8ea473041982ab369d88b826e9486f76843e1810f` generated at clean revision `6a997755`. Substrate values shifted (e.g. chunk 100,100 memory 1.335070e-01 → 1.338599e-01). Persistence schema version advanced 2 → 3 (M2 ecology schema).
2. **Actuator decision path FAIL.** `actuator_decision_path_executed` records 0 evaluations / 0 plans (baseline: 9/9). The corrected ecological dynamics now drive `VillageActuator` (`profiler` null), `ParticleVisualActuator` (`players` null) and `ResourceRegenerationActuator` (`net.minecraft.block.Blocks` unbootstrapped) into world-touching code the harness's constructor-bypassed world cannot support. The registry's per-actuator exception containment caught every failure (no crash), but the check fails.
3. SUMMARY: 36 pass / 1 fail (baseline 37/0). `numerical.csv` sha256 `d3e4a2e8c2c60dd9ff508e108c23a3923495f2b9765b0697e4cb1a32786f56fb`.

## Attribution

The AWE-7 baseline predates the owner-approved S3-B recovery corrections (addenda A, C, D / Rule N), the M2 ecological redesign and the M3 substrate/weather work. Those changes intentionally alter substrate and ecological dynamics; a digest change is therefore expected, not an accident. The reference harness (`simulation_lab/reference/java/com/utdmod/ecology/Awe7Evidence.java`) was not modified.

## Evidence handling

- The failed rerun initially overwrote `analysis/AWE7_VALIDATION/`. Historical evidence was restored byte-identical (`numerical.csv` sha256 `2d06b18f4bec418dd2a0a9681cb02e111dd61c1ed457809c1e39a07aaae59aba`, SUMMARY `f4ee705c…`).
- The failed rerun is preserved unchanged under `analysis/AWE_LIVE_VALIDATION/MILESTONE_4/AWE7_RERUN_2026-12-05/`.

## Owner options (no agent correction applied)

1. Re-baseline AWE-7 against the corrected dynamics (new expected digest recorded in the manifest).
2. Extend the reference harness's fake world (populate `players`/`profiler`, bootstrap registries) so the actuator decision path is exercisable, then re-baseline.
3. Roll back the working-tree corrections (rejected unless the owner explicitly chooses it — they were owner-approved).

Disposition: M4 closure gate remains **open** until one of the above. No threshold, coefficient, rate, equation, or acceptance criterion was modified.
