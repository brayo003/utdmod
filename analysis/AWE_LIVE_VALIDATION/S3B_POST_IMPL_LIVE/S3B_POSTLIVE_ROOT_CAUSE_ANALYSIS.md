# S3-B — Post-Implementation Live Recovery: Root-Cause Analysis

**Stage:** 3 (Physical world effects)
**Subject:** Why local succession recovery (Rules N/M/R build) did not produce the
required persisted surface restoration in the S3-B post-implementation live run.
**Verdict carried forward (unchanged, not reinterpreted):**

> **S3-B FAIL — Local succession recovery observed; required surface restoration not demonstrated.**

**Build under analysis:** `utdmod-1.4.0-road-ecology.jar`, SHA-256
`61a47d9836dbbc95fe207164903ba78e9b125e83722f35385c97554acd85f52d`,
build `20261124_124410`, commit baseline `6a997755b235f5bd84590bc8d583b8cd8560973e` (dirty tree).
**Source inspected:** `ecology/SuccessionModel.java`, `ecology/SpatialEcology.java`,
`ecology/LocalEcologyState.java`, `ecology/RegionEcologyManager.java`,
`ecology/VisualPattern.java`, `ecology/SuccessionState.java`, `core/Region.java`,
`core/TerrainMutationSafety.java`, `ecology/S3BRecoveryCorrectionTest.java`.
**Evidence inspected:** the 14 files under `S3B_POST_IMPL_LIVE/`, the run server log
(`S3Bpostlive1_server.log`), the S3-B post-implementation decision telemetry
(`utd_experiments/2026-11-24T16-33-50/experiment.jsonl.gz`, 2,441,797 events),
`STAGE3/S3B_POST_IMPLEMENTATION_LIVE_VALIDATION.md`, `STAGE3/S3-B.md`,
`STAGE3/S3-B_corrected.md`, `DEFECT_REPORT.md` (Addenda A/B/C), `PROVENANCE.md`,
`EVIDENCE_MANIFEST.md`. A compact read-only derived extract of the telemetry is preserved
(with its full-source hash and exclusion note) in the review package at
`evidence/post_implementation_live/derived/TELEMETRY_SUMMARY.txt`.

**Classification convention used throughout** (per the audit scope):
`Demonstrated cause` · `Contributing factor` · `Plausible but unverified hypothesis` ·
`Not supported by evidence`.

> This report is analysis and evidence reconstruction only. It prescribes **no** source
> change, coefficient, threshold, rate, scheduler cadence, ecological rule or acceptance
> criterion. It lists the additional telemetry a future diagnostic would need, and does
> not run that diagnostic.

---

## 0. Summary of findings

1. **The scheduler cadence is a demonstrated hard constraint on the number of local
   update opportunities.** With `REGION_STEP = 4`, two loaded regions, and
   `CHUNKS_PER_REGION = 2` of 79 chunks, the target chunk is selected at most ≈6 times
   inside the 2,000-tick acceptance window, and ≈56 times over the full ≈16,717-tick
   run. This is verified arithmetically and reconciled exactly against the run's own
   counters (§2).
2. **The cadence is not the sole explanation for the near-zero surface change after
   ≈16,717 ticks.** Of the ≈56 opportunities in the whole run, the target's *net*
   accumulated recovery is only `0.2984` — consistent with roughly **two** effective
   full-support recovery increments out of ≈56 opportunities (§3). The 54 remaining
   opportunities produced no net advance.
3. **A demonstrated suppression mechanism explains the missing net advance:** the
   recovery branch is a mutually-exclusive `else if` with the degradation branch
   (`SuccessionModel.update`), and `degrade()` **resets `recoveryProgress` to `0`**
   (line 306). Under Rule N's spread-only gate, a unit that becomes *strictly healthier*
   than its neighbourhood mean re-acquires neighbour pressure and is pushed back. The
   per-unit evidence shows this directly: 27 units persisted at
   `FRACTURED deg=4.000 rec=0.000 regen≈0.9` — a combination that can only arise if
   `recover()` ran (raising `regen` *and* `rec`) and then `degrade()` ran (resetting
   `rec` to `0`). Because `regenerationPotential` is raised **only** in `recover()` (§4),
   this is direct per-unit proof of recovery-progress interruption.
4. **Terrain restoration eligibility is reached in principle but is only realised
   probabilistically on ≤2 surface columns per selection**, so a whole-chunk surface
   census barely moves. Exactly one coarse-dirt→grass column converted in the target
   chunk across the entire run.
5. **New (added during evidence packaging): the decision telemetry shows the
   cover-restoration actuator (`ecological_vegetation`) was invoked 4,130 times on the
   target chunk and returned `THRESHOLD_NOT_MET` on every single invocation** — no cover
   (grass/fern/sapling) was ever established there. The ecology-local `vegetationCondition`
   reached only `0.0895`, far below the actuator's own `MIN_VEGETATION_CONDITION = 0.35`
   gate, so the cover-restoration decision path was closed at the target for the whole run
   (§4.1). This is direct, per-invocation evidence for the *cover* path, complementing the
   (partly demonstrated) succession *ground* path.
6. **Per-local-update succession telemetry was not recorded.** The exact per-update split
   between the mechanisms in (1)–(4) therefore **cannot be reconstructed** from the
   available evidence, and this report does not invent a per-update timeline. The decision
   telemetry in (5) is keyed by chunk, not by the succession unit.

Net: the failure is an **interaction of mechanisms**, with the sparse cadence acting as a
multiplier on a recovery branch that is repeatedly reset rather than monotonic.

---

## 1. Reconstructing the live result (verified against original records)

All values below were read from the original evidence files, not from prior summaries.
Where a value comes from a previous report rather than a primary record, that is stated.

| Fact | Value | Primary record |
|---|---|---|
| Target chunk | `(-20,-13)` | `postlive1_census_*.json`; run report §7 |
| t0 (recovery clock start) | gt **985,583** | `postlive1_control_setup.txt` |
| Initial target census | gt **986,691**: 64 coarse_dirt, 183 grass_block, 1 cobblestone, 1 dirt, 7 unknown; covers `{}` | `postlive1_census_t0_m20_m13.json` |
| Mid target census | gt **989,649**: identical to t0 | `postlive1_census_mid_m20_m13.json` |
| Final target census | gt **1,002,300**: 63 coarse_dirt, 184 grass_block, 1 cobblestone, 1 dirt, 7 unknown; covers `{}` | `postlive1_census_final_m20_m13.json` |
| Elapsed (t0 → final) | **16,717 ticks** | 1,002,300 − 985,583 |
| Local succession transitions | 126 FRACTURED → 79 FRACTURED + 47 EARLY_RECOVERY (127 units incl. 1 HEALTHY) | `postlive1_precondition_localunits.txt`, `postlive1_live_localunits_final.txt` |
| Target-unit recovery | `rec` 0.0000 → 0.2984; `deg` 4.0000 → 3.7911 | `postlive1_live_localunits_mid.txt` / `_final.txt` |
| Control region `(-12,-11)` | t0 gt 987,872 and final gt 1,003,488 byte-identical (241 grass, 6 dirt, 9 unknown; covers fern 7, short_grass 1) | `postlive1_census_t0_control_m12_m11.json`, `postlive1_census_final_control_m12_m11.json` |
| Preserved `world_b` state digest | `b817a477…c56c1ef` (unchanged) | §12 of the run report; re-hashed this audit |
| Disposable world `world_s3b_postlive1` state digest | `90b7a821…3b9df96a` | §12 of the run report; re-hashed this audit |
| Build / JAR | build `20261124_124410`, JAR `61a47d98…` (build and deployed copy identical) | embedded `utd_build_provenance.properties`; re-hashed this audit |
| Server termination | abnormal (host reset ≈17:06), not a clean stop | run report §5/§14; run server log |

**Verified vs. copied.** The tick values, census counts, local-unit fields, control result,
and world/region-state digests are **verified** against the primary records above. The
"≈17:06 host reset" wall-clock, and the statement that the abnormal termination did not
affect the result, are **copied from the run report** (§5, §14); the primary evidence for
them is the run server log, which was inspected but whose wall-clock entries were not
independently re-derived here.

**Supporting per-unit histograms (verified):**

- Boot (`postlive1_precondition_localunits.txt`): `{FRACTURED: 126, HEALTHY: 1}`; all 126
  degraded units at `deg=4.0000 rec=0.0000 ground=1.0000 veg=0.0000 regen=0.0000 stab=0.0000`.
- Mid (`postlive1_live_localunits_mid.txt`): `{FRACTURED: 83, EARLY_RECOVERY: 43, HEALTHY: 1}`.
  Signatures include `count=47 FRACTURED deg=4.000 rec=0.000 regen=0.000`,
  `count=8 FRACTURED deg=4.000 rec=0.000 regen=0.898`, and
  `count=11/9 EARLY_RECOVERY deg≈3.90 rec≈0.14 regen=1.000`.
- Final (`postlive1_live_localunits_final.txt`): `{FRACTURED: 79, EARLY_RECOVERY: 47, HEALTHY: 1}`;
  target `(-20,-13)` `EARLY_RECOVERY deg=3.7911 rec=0.2984 ground=0.9403 veg=0.0895 regen=1.0000 stab=0.0239`.

---

## 2. Scheduler cadence reconstruction (from source, reconciled with counters)

### 2.1 Source constants and dispatch

`RegionEcologyManager` (`src/main/java/com/utdmod/ecology/RegionEcologyManager.java`):

```java
private static final int REGION_STEP = 4;        // line 45
private static final int CHUNKS_PER_REGION = 2;  // line 46
private static final int BLOCKS_PER_CHUNK = 2;   // line 47
private static final int MAX_STRESS = 20;        // line 48
```

`onEndServerTick` dispatch: `if (tick % REGION_STEP != 0) return;` then
`index = tick / REGION_STEP % regions.size();` — exactly one region is stepped per
`REGION_STEP`, round-robin over the loaded regions.

### 2.2 The four distinct counters (not to be conflated)

| Term | Meaning | Source |
|---|---|---|
| Region step | A tick where `tick % 4 == 0` and one region is advanced | `onEndServerTick` |
| Region turn | That region's position in the round-robin | `index = tick/REGION_STEP % regions.size()` |
| Chunk selection | A member chunk chosen by `selectChunks(region, 2, seed)` for that step | `selectChunks` |
| Local succession update | `SuccessionModel.update(...)` for one selected chunk | per-chunk loop, line 1476 |

`selectChunks` increments `selectionCalls` **only when `memberCount > limit`**. Region 1
has 79 members (> 2 → counted); region 2 has 1 member (≤ 2 → returns all, **not**
counted).

### 2.3 Arithmetic

With **2** loaded regions, region 1 is stepped once every `2 × REGION_STEP = 8` ticks.

- Region-1 steps over 16,717 ticks ≈ `16,717 / 8` ≈ **2,090**.
- Selections of one specific chunk per region-1 step = `CHUNKS_PER_REGION / members`
  = `2 / 79`.
- **Expected selections of the target chunk over the run** ≈ `2,090 × 2/79` ≈ **52.9**
  (the figure the audit brief quotes as "≈52").
- **Expected selections of the target chunk inside the 2,000-tick window** ≈
  `(2,000 / 8) × 2/79` ≈ **6.3**.
- Per selection, only `BLOCKS_PER_CHUNK = 2` surface columns are treated.

### 2.4 Reconciliation against the run's own counters (exact)

From `S3Bpostlive1_t0_diag.txt` (gt 983,644) and `postlive1_final_diag.txt` (gt 1,001,312):

| Counter | t0 | final | Δ | Predicted | Match |
|---|---:|---:|---:|---:|---|
| `region_steps` | 189 | 4,601 | 4,412 | `(1,001,312−983,644)/4 = 4,417` | ✔ (small snapshot jitter) |
| `selection_calls` | 92 | 2,298 | 2,206 | region-1 steps ≈ 2,208 | ✔ |
| `local_succession_updates` | 277 | 6,895 | 6,618 | region-1 `2,206×2 = 4,412` **+** region-2 `2,206×1 = 2,206` = 6,618 | ✔ **exact** |
| `blocks_applied` | 7 | 279 | 272 | — (process-global, all columns) | — |

The `local_succession_updates` reconciliation is exact, which **confirms** that
region-1 contributes **2** local updates per region step and region-2 **1**, i.e. the
claimed cadence relationship between chunk selections and local updates is supported by
the telemetry.

**Conclusion (§2).** Scheduler cadence is a **Demonstrated cause** of the *constrained
number of local update opportunities* — ≈6 inside the acceptance window and ≈56 over the
whole run.

---

## 3. Recovery arithmetic, independently rechecked

### 3.1 Recovery support (region 1)

`recoverySupport(substrate, lowTensionTicks)` returns `0.0` if `lowTensionTicks < 40`,
else `clamp(1 − meanTension / CHUNK_STRAINED_THRESHOLD, 0, 1)`. Region 1 at t0
(`S3Bpostlive1_t0_diag.txt`): `meanT = 0.1347`; threshold `CHUNK_STRAINED_THRESHOLD = 0.35`.

```
support = 1 − 0.1347 / 0.35 = 1 − 0.38486 = 0.61514
```

Range across the run's snapshots (`meanT ≈ 0.1347 … 0.1358`): **support ≈ 0.6118 – 0.6151**
(the audit brief's "≈0.63" is slightly high but the same order; the low-tension gate — 40
region steps ≈ 320 ticks — is satisfied throughout, so recovery support is **positive**).

### 3.2 The step increment and its theoretical maximum

`SuccessionModel.recover()` (lines 309–337):

```java
double increment = RECOVERY_RATE * support * state.regenerationPotential();   // 0.25 × support × regen
```

- `RECOVERY_RATE = 0.25`; at full regeneration (`regen = 1.0`):
  - max increment = `0.25 × 0.61514` = **0.15379** (using the brief's `support = 0.63`:
    `0.25 × 0.63` = **0.1575** — same quantity, small support difference).
- **Theoretical-maximum recovery increment per opportunity ≈ 0.154 – 0.158.**

### 3.3 The observed cumulative increment, back-solved

The target's final block of five lambdas are all consistent with a **single** cumulative
ladder increment `C`, using the model's exact rates (`RECOVERY_DEGRADATION_RELIEF = 0.7`,
`GROUND_RESTORE_RATE = 0.20`, `VEGETATION_RESTORE_RATE = 0.30`, `STABILITY_RESTORE_RATE = 0.08`):

| Field | Final value | Model identity | `C` back-solved |
|---|---|---|---|
| `recoveryProgress` | 0.2984 | `= C` | 0.2984 |
| `degradationProgress` | 3.7911 | `= 4.0 − C×0.7` | `(4.0−3.7911)/0.7 = 0.2984` |
| `groundDisturbance` | 0.9403 | `= 1.0 − C×0.20` | `(1.0−0.9403)/0.20 = 0.2985` |
| `vegetationCondition` | 0.0895 | `= 0 + C×0.30` | `0.0895/0.30 = 0.2983` |
| `ecologicalStability` | 0.0239 | `= 0 + C×0.08` | `0.0239/0.08 = 0.2988` |

**C ≈ 0.2984**, reproduced independently from five fields. The mid snapshot gives the
same structure at `C ≈ 0.1267`.

### 3.4 Resolving the "1.9 vs 5–6 steps" discrepancy (the audit brief is correct)

- `0.2984 / 0.1575` = **1.894**, i.e. **≈1.9 maximum-support, full-regeneration
  increments** — **not** 5–6. The earlier "5–6 effective recovery steps" inference is
  **not reproduced** and is **not supported** by this recheck.
  The only way to reach "5–6" would be to divide `0.2984` by a *bootstrap-diluted* average
  increment; `0.2984 / 6 ≈ 0.0497`, which corresponds to `support×regen ≈ 0.199`, i.e.
  `regen ≈ 0.32` — a plausible *early-run* regen. That is an average over the **ramp**,
  not the count of opportunities, and is not a defensible statement of "effective steps".
- Over the run: `0.2984 / 52.9` = **≈0.0056 per opportunity** (brief's ≈0.0057) — i.e.
  **≈3.6 % of the theoretical maximum per opportunity**. Materially below `0.1575`.

**Why is the per-opportunity value so far below the maximum?** Three source-grounded
effects, in order of when they act:

1. **Regeneration bootstrap (Contributing factor, demonstrated).** In `recover()`,
   `increment` is *proportional to* `regenerationPotential`. The preserved defective state
   has `regen = 0.0000` for all 126 FRACTURED units
   (`postlive1_precondition_localunits.txt`). Therefore the **first** opportunity on a
   unit yields `increment = 0.25 × support × 0 = 0` — a *wasted* opportunity. `regen` is
   rebuilt from support directly: `regen += support×0.25 + increment×0.25` (line 325–326),
   so it climbs ≈`support×0.25 ≈ 0.154` per opportunity and only reaches 1.0 after several
   opportunities. Early opportunities are therefore worth much less than 0.15379.
2. **Recovery-progress interruption (Demonstrated cause, from per-unit evidence).**
   `SuccessionModel.update` is an exclusive branch:
   ```java
   if (energy > 0.0)                    degrade(state, energy);   // sets recoveryProgress = 0.0  (line 306)
   else if (support > 0.0 && deg > 0.0) recover(state, support);
   ```
   `regenerationPotential` is raised **only** inside `recover()` (grep-verified: the only
   `+` write to `regen` is `SuccessionModel.java:325-326`; every other `setRegenerationPotential`
   is a copy/load/reset). Hence a persisted unit with `regen ≈ 0.9` **and** `rec = 0.000`
   (observed for 27 units at mid) is impossible unless `recover()` ran first (raising both)
   and a later `degrade()` **reset `rec` to 0**. Those units are live proof that recovery
   progress was being repeatedly discarded.
3. **Rule N re-acquires neighbour pressure on a recovering unit (Contributing factor).**
   `transitionZoneNeighbourPressure` (lines 285–293) returns the neighbour pressure **only**
   when `ownSeverity < neighbourMeanSeconds − TRANSITION_DELTA (1e-6)` — the "spread-only"
   rule. A unit that recovers *below* its still-degraded neighbourhood mean therefore
   **becomes strictly healthier** and re-acquires the very pressure that degrades it back to
   the neighbourhood level (energy > 0 → `degrade()` → `rec` reset). A unit can only
   *persist* recovery while it stays at/above its neighbourhood mean; the interior of a
   uniform field can hold (own ≈ mean ⇒ suppressed), but any unit that pulls ahead of its
   lagging neighbours is pushed back. This is the mechanism that makes the ≈54
   non-advancing opportunities non-advancing even though `support > 0`.

### 3.5 What cannot be reconstructed

Per-local-update values were **not** recorded (run report §8: "the harness … does not
expose per-unit raw/applied neighbour pressure, fresh-vs-historical disturbance energy, or
the selected branch/action per unit"). Therefore:

- The exact number of opportunities that took `recover()` vs. `degrade()` vs. the
  `hold` branch for the target unit **cannot be reconstructed**.
- The exact point at which the target's `regen` reached 1.0 **cannot be reconstructed**.
- Whether the target was itself ever `degrade()`-reset between the mid and final snapshots
  **cannot be reconstructed** (only the two endpoints, 0.1267 and 0.2984, are known).

This report does **not** invent a per-update timeline.

---

## 4. Four distinct events, separated

| # | Event | Exact source condition | Method / call path | First observed tick | Evidence | Status |
|---|---|---|---|---|---|---|
| 1 | **Recovery eligibility** (substrate/local permits recovery) | `recoverySupport > 0` ⇔ `lowTensionTicks ≥ RECOVERY_MIN_LOW_TENSION_TICKS (=40)` and `meanTension < CHUNK_STRAINED_THRESHOLD (0.35)` | `RegionEcologyManager.recoverySupport` → local loop line 1473–1476 | region 1 `meanT ≈ 0.135` from t0 | `S3Bpostlive1_t0_diag.txt` (`meanT=0.1347`); `postlive1_control_setup.txt` | **Demonstrated** (support ≈ 0.615) |
| 2 | **Local succession transition** (FRACTURED → EARLY_RECOVERY) | `energy == 0 && support > 0 && degradationProgress > 0` ⇒ `recover()` ⇒ `recoveryStageFor(rec, stage)` returns EARLY_RECOVERY | `SuccessionModel.update` → `recover` → `recoveryStageFor` | between boot and mid; 47 units terminal | `postlive1_live_localunits_mid/final.txt` (126→79 FRACTURED, 0→47 EARLY_RECOVERY; target `rec` 0→0.2984) | **Demonstrated** |
| 3 | **Terrain-restoration eligibility** (ground/cover permitted) | `succession.isRecovering()` (Rule R) ⇒ `applyRecoveryStage(index, …)` ⇒ `VisualPattern.recoveryPlan(seed, x, z, index, regen, stab)`; restore iff `groundField < recoveryGroundTarget(index, regen, stab)` | `applySuccessionAction` line 1818–1827 → `applyRecoveryStage` → `VisualPattern.recoveryPlan` | not recorded per column | `VisualPattern.java` (index 0 ⇒ KEEP; index ≥ 1 ⇒ some ground); target at index 1, regen 1.0, stab 0.0239 ⇒ `groundTarget ≈ 0.17 > 0` | **Eligible in principle; NOT individually demonstrated at the target chunk** (no per-column `groundField`/action record). Process-global `visual_restored = 45` proves the path executes somewhere. |
| 4 | **Persisted terrain restoration** (block change written *and* seen in a later census) | an actual `setBlockState(GRASS_BLOCK)` written by `TerrainMutationSafety.restoreGroundToGrass` (only if the column is still `DIRT`/`COARSE_DIRT`) and then observed in a census | `applyRecoveryStage` → `recoveryPlan` → `restoreGroundToGrass` | not recorded | `postlive1_census_t0/mid/final_m20_m13.json`: 64→64→63 coarse_dirt | **NOT DEMONSTRATED at the target** (net −1 coarse_dirt / +1 grass over 16,717 ticks) |

**Critical distinctions (explicitly per the audit scope):**

- Entering `EARLY_RECOVERY` (event 2) does **not** by itself imply ground restoration is
  immediately eligible (event 3) — it requires `recoveryIndex ≥ 1`, which
  EARLY_RECOVERY satisfies, **and** `regenerationPotential`/`stability` large enough that
  the column's `groundField` falls below `recoveryGroundTarget`. At the target,
  `stability` is only `0.0239`, so `recoveryGroundTarget(1, 1.0, 0.0239) = 0.28 × (0.55 +
  0.45×1.0) × (0.60 + 0.40×0.0239) ≈ 0.171` — a low bar, but still a *per-column stochastic
  comparison* that was not logged.
- A recovery counter increasing (event 2) does **not** prove a terrain block changed
  (event 4). The census is the only authoritative record of event 4, and it shows ≈nothing.

### 4.1 Supplementary event evidence — field-actuator (AWE-5) cover restoration

Added during evidence packaging after inspecting the run's decision telemetry
(`utd_experiments/2026-11-24T16-33-50/experiment.jsonl.gz`). This is a **second**,
independent surface-restoration path beside the succession ground path (events 3–4): the
AWE-5 `EcologicalVegetationActuator`, which places visible cover
(short_grass / fern / oak_sapling / moss_carpet) via the pure policy
`VegetationEstablishment`.

**Per-chunk actuator outcome for the target chunk `(-20,-13)` (verified, coordinate-keyed):**

| Actuator | Invocations on target chunk | `observed_outcome` |
|---|---:|---|
| `ecological_vegetation` | 4,130 | `THRESHOLD_NOT_MET` (4,130 / 4,130) |
| `grass_wear` | 4,130 | `NO_CHANGE` |
| `mob_behavior` | 4,130 | `NO_CHANGE` |
| `resource_regeneration` | 4,130 | `NO_TARGET` |
| `village` | 4,130 | `NO_TARGET` |
| `settlement_structure` | 4,130 | `THRESHOLD_NOT_MET` |
| `particle_visual` | 4,130 | `SUCCESS` (purely visual) |

**Source-level gate.** `EcologicalVegetationActuator.run` returns `THRESHOLD_NOT_MET` on
*two* distinct early exits (substrate not authorised at
`EcologicalVegetationActuator.java:107–110`; `decision.establishes() == false` at
`lines 148–152`). `VegetationEstablishment.decide` itself returns `Cover.NONE` when
`vegetationCondition < MIN_VEGETATION_CONDITION`
(`VegetationEstablishment.java:168–173`), with
`MIN_VEGETATION_CONDITION = 0.35` (`line 71`).

The target unit's persisted final `vegetationCondition` is **0.0895** (§3.3) — i.e. less
than a quarter of the actuator's own 0.35 gate for the entire run. The cover-restoration
decision therefore could not pass at the target.

**What is demonstrated vs. not:**

- **Demonstrated:** the cover-restoration actuator never established cover on the target
  chunk — every one of 4,130 invocations returned `THRESHOLD_NOT_MET`. `vegetationCondition`
  was far below the actuator's gate.
- **Not distinguishable from this telemetry alone:** **which** of the actuator's early-exit
  paths fired, because all of them collapse to the single outcome `THRESHOLD_NOT_MET` with
  a generic `reason` field (`"ambient"`). The telemetry does not carry a per-invocation gate
  code, nor the evaluated `vegetationCondition`/`deepHistory`/`memory`/`ecologicalStress`/
  `score`. The vegetation-condition gate is a *sufficient* explanation given the recorded
  final value, but not a uniquely proven one.

**Two provenance caveats on this telemetry (recorded, not resolved):**

1. **Tick domain.** The telemetry's `tick` field spans `5 … 1,003,564`, and target-chunk
   events appear at very low tick values (e.g. `tick = 5`), whereas the census reports key
   the run to global ticks `985,583 … 1,002,300`. The telemetry `tick` is therefore **not
   the same clock** as the census gametime and the two were **not reconciled** in this
   audit. The chunk-keyed actuator counts above are unaffected, because they are selected by
   chunk coordinate, not by tick.
2. **Interpretation-layer `recovery_state`.** Every one of the 1,032
   `interpretation_snapshot` records that cover the target chunk reports
   `recovery_state ≈ 1.0`. This is **not** the ecology succession `recoveryProgress`
   (`0.2984`). `SubstrateInterpretationEngine` computes it as
   `clamp01((1 − memory/(memory+1))·0.40 + capacity·0.35 + convergence·0.25)`
   (`SubstrateInterpretationEngine.java:49–50`); with `capacity ≈ 1.0` it saturates near
   1.0 independently of the succession ladder. It must **not** be read as evidence of
   surface recovery.

*(This subsection adds evidence only; it prescribes no change and alters no prior verdict.)*

---

## 5. Bottleneck assessment (each candidate classified independently)

| Candidate mechanism | Classification | Basis |
|---|---|---|
| **Scheduler cadence** | **Demonstrated cause** (of *opportunity count*) | §2; exact counter reconciliation |
| **Recovery-support gate** | **Not the bottleneck** | support ≈ 0.615 > 0 throughout; low-tension gate satisfied |
| **Regeneration-potential bootstrap** | **Contributing factor** | `regen = 0` at t0; first opportunity yields increment 0 (source: `recover()` lines 312, 325–326) |
| **Active (fresh) disturbance** | **Contributing factor** (Rule M itself is sound) | `degrade()` requires `energy > 0`; `freshDisturbance` is consumed/reset each step (`LocalEcologyState.consumeFreshDisturbance`); no new disturbance events occurred, so this term is ≈0 *unless* neighbour pressure supplies `energy` |
| **Neighbour-pressure contribution (Rule N)** | **Contributing factor** | source: `transitionZoneNeighbourPressure` fires when `own < mean`; a unit recovering below its neighbourhood re-acquires pressure → `degrade()` → `rec` reset (§3.4 item 3) |
| **Recovery-progress interruption** | **Demonstrated cause** | per-unit `regen≈0.9 & rec=0.000` signature (§1, §3.4 item 2); `degrade()` resets `rec` |
| **Terrain-restoration thresholds / eligibility** | **Demonstrated cause (cover path) + contributing factor (ground path)** | Cover path: the AWE-5 actuator's `MIN_VEGETATION_CONDITION = 0.35` gate was never met (ecology-local `vegetationCondition` max `0.0895`); all 4,130 target invocations returned `THRESHOLD_NOT_MET` (§4.1). Ground path: `recoveryGroundTarget ≈ 0.17` at index 1 with low stability; the per-column comparison is not logged |
| **Terrain action selection** | **Demonstrated (cover path: not selected) + plausible but unverified (ground path)** | Cover path: the decision telemetry records `ecological_vegetation → THRESHOLD_NOT_MET` for all 4,130 target invocations — no cover action was selected (§4.1). Ground path: `applySuccessionAction` routing is verified in source (Rule R) and process-global `visual_restored = 45` / `visual_regrown = 32` show it executes somewhere in region 1, but no per-column record exists for the target chunk |
| **Persistence or observation limitation** | **Present (measurement limitation)** | only 3 target censuses (t0/mid/final); per-unit succession intermediates unavailable; the decision telemetry is keyed by chunk, its `reason` field is generic (`ambient`), and its tick domain is not reconciled with the census gametime (§4.1) |

**Single dominant bottleneck or interaction?** The evidence establishes an **interaction**:
the cadence (§2) is a demonstrated multiplier on opportunity count, and the recovery-branch
interruption (§3.4 2–3) is a demonstrated suppressor of *net* advance per opportunity. The
per-opportunity division between "bootstrap", "degrade-reset" and "hold" **cannot be
resolved** with the available telemetry. This report therefore does **not** name a single
dominant bottleneck.

---

## 6. Rules N / M / R implementation audit

Reviewed against source and the focused test `S3BRecoveryCorrectionTest` (20 tests, all
passing in the full suite). Each rule is separated into: source-level implementation
verified · automated tests passed · live behaviour observed · live behaviour not
demonstrated.

### Rule N — spread-only neighbour pressure

- **Implementation verified.** `SuccessionModel.transitionZoneNeighbourPressure(ownSeverity,
  neighbourMeanSeverity, neighbourPressure)` (lines 285–293): sanitizes both severities into
  `[0, MAX_PROGRESS]`, returns the sanitized bounded pressure **iff**
  `own < mean − SpatialEcology.TRANSITION_DELTA` (`1e-6`), else `0.0`. The single production
  call site (`RegionEcologyManager` lines 1461–1466) gates `SpatialEcology.neighbourDisturbance(...)`
  through it. Sanitization is exact; the comparison is strict.
- **Tests passed.** 7 tests pin the boundary: equality (`own == mean`) ⇒ `0.0`; strictly
  healthier ⇒ pressure propagates; the boundary is strict; the uniform interior is
  suppressed; and only the neighbour term (not own disturbance) is gated.
- **Live behaviour observed.** Consistent with a 126-unit uniformly degraded interior
  (`postlive1_precondition_localunits.txt`).
- **Live behaviour NOT demonstrated.** Whether Rule N actually suppressed vs. *re-acquired*
  pressure per unit is **not observable** — no per-unit neighbour-pressure telemetry.

### Rule M — active (fresh) disturbance only drives the ladder

- **Implementation verified.** `LocalEcologyState` keeps `freshDisturbance` separate from
  the decaying `localDisturbance`; `consumeFreshDisturbance()` reads and zeroes it;
  `addDisturbance` feeds both; the ladder input is
  `activeDisturbance = local.consumeFreshDisturbance() + gatedPressure`
  (`RegionEcologyManager` line 1472) — the decaying memory is **excluded** from the ladder
  and still decayed (line 1479) for treatment/observability. NBT key `"fresh"` defaults to
  **zero** when absent from historical data (`LocalEcologyState` lines 271–275).
- **Tests passed.** `freshActiveDisturbanceStillInterruptsOngoingRecovery`,
  `decayingHistoricalMemoryCannotPermanentlyBlockRecovery`.
- **Live behaviour observed.** No new disturbance events were issued in this run, so the
  fresh term should be ≈0.
- **Live behaviour NOT demonstrated.** The per-unit `fresh` vs. `gatedPressure` split was
  not logged; the Rule M contribution cannot be quantified from evidence.

> **Interaction note (Rule N × Rule M):** although Rule M removes the *decaying memory*
> from the ladder, the *gated neighbour pressure* is added into the **same**
> `activeDisturbance` term. When Rule N *re-enables* pressure on a recovered unit
> (§3.4 item 3), that pressure enters the ladder as `energy > 0` — i.e. Rule N can
> synthesise an "active disturbance" that Rule M then treats as fresh. The two rules are
> individually correct but compose into the interruption described in §5.

### Rule R — routing by authoritative local succession state

- **Implementation verified.** `applySuccessionAction` (lines 1811–1843): the ANCIENT/mature
  guard runs first (`succession.isMature()` → `applyAncient`); then
  `if (succession.isRecovering() || effectiveStage.isRecovery())` routes to
  `applyRecoveryStage`, using `effectiveStage.isRecovery() ? effectiveStage.index() :
  succession.stage().index()` for the intensity. So a unit whose *own* state is
  recovery-family is never re-presented as degradation by a blended effective stage.
- **Tests passed.** `blendedDegradationStageDoesNotHideAGenuinelyRecoveringUnit`,
  `matureUnitIsNeverBlendedOrMisrouted`.
- **Live behaviour observed.** The 47 units in EARLY_RECOVERY are recovery-family, so Rule R
  routes them to `applyRecoveryStage` when their chunk is selected.
- **Live behaviour NOT demonstrated.** Whether that route actually produced a persisted
  block change at the target is **not demonstrated** (census event 4, §4).

**Summary (§6):** Rules N/M/R are **source-level implemented** and their **focused tests
pass**. This is **not** a claim that they are behaviourally validated; the live surface
outcome they were intended to enable (persisted recovery) was **not demonstrated**.

---

## 7. Final root-cause verdict

**Why did 47 units enter EARLY_RECOVERY?**
For those units, over their sparse selection opportunities, at least one update ran with
`energy == 0` and `support > 0`, so `update()` took the `recover()` branch and advanced
`recoveryProgress` into the EARLY_RECOVERY band (index 1). This is consistent with Rule N
suppressing neighbour pressure where `own ≥ neighbourhood mean` (the uniform interior) and
Rule R routing them as recovery.

**Why did the target terrain remain almost unchanged?**
Because (i) the target chunk was updated at most ≈56 times in 16,717 ticks (≈6 in the
2,000-tick window) — §2; (ii) each update treats only 2 surface columns — line 1498; and
(iii) the *net* ladder advance was only `0.2984` (≈2 full-support increments) because the
recovery branch was repeatedly reset/handicapped (regen bootstrap + Rule N re-acquiring
pressure, §3.4). A whole-chunk surface census therefore moved by exactly one column.

**Did recovery support actually become positive at the relevant local updates?**
**Yes, in aggregate** — region-1 `meanT ≈ 0.135 < 0.35`, so `recoverySupport ≈ 0.615`
throughout (§3.1). Per-update values were not logged, so per-update positivity is
inferred, not directly observed.

**Was recovery progress accumulating at the expected rate?**
**No.** Net `0.2984` over ≈52–56 opportunities ≈ **3.6 %** of the theoretical maximum per
opportunity (§3.3–3.4). This is the decisive quantitative finding.

**Did terrain restoration become eligible?**
**In principle, yes** at index ≥ 1 with `regen = 1.0` and a low `groundTarget ≈ 0.17`
(§4 event 3). Whether a specific column in the target chunk met
`groundField < recoveryGroundTarget` at a selection **was not recorded**.

**Was a terrain restoration action selected? Was it persisted?**
- **Cover-restoration path (AWE-5) — demonstrated NOT selected at the target.** The
  decision telemetry records `ecological_vegetation → THRESHOLD_NOT_MET` for **all 4,130**
  target-chunk invocations (§4.1); no cover was ever written there, so nothing could
  persist. The binding gate is the actuator's `MIN_VEGETATION_CONDITION = 0.35`, against an
  ecology-local `vegetationCondition` that reached only `0.0895`.
- **Ground-restoration path (succession/Rule R) — partially demonstrated.** Process-global
  `visual_restored = 45` and `visual_regrown = 32` show the ground-restoration route
  executes somewhere in region 1, but the target chunk's persisted census shows a net −1
  coarse_dirt / +1 grass across the whole run, and no per-column action/write is recorded
  for the target — so **at the target**, selection vs. non-selection cannot be separated from
  non-persistence.

**Exact missing telemetry that prevents a conclusive answer** (see §8).

**What this report does NOT claim:** that recovery is impossible; that any single mechanism
is solely responsible; that the cadence alone explains the ≈16,717-tick result (the brief is
explicit that it does not); or that the arithmetic of any prior report is wrong beyond the
"5–6 steps" inference, which this recheck does not reproduce.

---

## 8. Additional telemetry required for a future diagnostic (NOT run here)

For a future read-only diagnostic (separately authorised), the following records are
required to convert the contributing factors above into demonstrated causes:

1. **Per-local-update trace for the target chunk**, at each `SuccessionModel.update` on
   that unit: tick; `activeDisturbance`; its components (`consumeFreshDisturbance()` raw and
   `gatedPressure`); `recoverySupport`/`localRecovery`; `regenerationPotential` before/after;
   `recoveryProgress` before/after; `degradationProgress` before/after; the branch taken
   (`degrade` / `recover` / `hold`); resulting stage.
2. **Per-column terrain-action trace for the target chunk**, at each `applySuccessionAction`
   on a target column: tick; column position; `policy`; `effectiveStage`; `recoveryIndex`;
   `recoveryGroundTarget`; column `groundField` before/after; the `recoveryPlan` boolean
   (`restoreGround`/`clearDeadBush`); whether a block was actually written; block before/after.
3. **Selection log** for the target chunk: every tick at which it was selected, to measure
   the realised (not expected) opportunity count inside the 2,000-tick window.
4. **Cardinal-neighbour severities** at each target update, to quantify Rule N's
   `own < mean − δ` decision directly.
5. **Local-unit lifecycle events** for the target (creation/retention/reset/reseed), to
   exclude any unit-identity reset that could mimic interruption.
6. **AWE-5 decision telemetry with a distinguishing gate code.** The current
   `actuator_invocation` record collapses several distinct early-return paths (substrate not
   authorised / chunk unloaded / cooldown / `decide() == NONE`) into one
   `THRESHOLD_NOT_MET` outcome with the generic `reason: ambient`. A per-invocation gate code
   plus the evaluated `vegetationCondition`, `deepHistory`, `memory`, `ecologicalStress` and
   establishment `score` is required to attribute the cover-path non-selection to a specific
   gate (§4.1). A tick domain reconciled with the census gametime is also required.

*(Listing these does not authorise or execute the diagnostic.)*

---

## 9. References (primary evidence inspected)

- `STAGE3/S3B_POST_IMPLEMENTATION_LIVE_VALIDATION.md` — authoritative run report (verdict FAIL).
- `STAGE3/S3-B.md`, `STAGE3/S3-B_corrected.md` — original and corrected-rerun reports (verdicts preserved).
- `DEFECT_REPORT.md` (Addenda A/B/C) — earlier lock analyses (preserved, not rescored).
- `S3B_POST_IMPL_LIVE/` — the 14 primary evidence files (diags, local-unit records, censuses).
- `runtime/server/logs/S3Bpostlive1_server.log` — run server log.
- `runtime/server/logs/utd_experiments/2026-11-24T16-33-50/experiment.jsonl.gz` — the
  run's decision telemetry (2,441,797 events; analysed read-only; raw file excluded from the
  review ZIP and recorded in its `MISSING_AND_EXCLUDED.md`).
- `PROVENANCE.md`, `EVIDENCE_MANIFEST.md` — build/world provenance and prior manifest (with disclosed omissions).
- Source: `ecology/SuccessionModel.java`, `ecology/SpatialEcology.java`,
  `ecology/LocalEcologyState.java`, `ecology/RegionEcologyManager.java`,
  `ecology/VisualPattern.java`, `ecology/SuccessionState.java`, `core/Region.java`,
  `core/TerrainMutationSafety.java`; test `ecology/S3BRecoveryCorrectionTest.java`.
- Field/interpretation source (for §4.1): `field/EcologicalVegetationActuator.java`,
  `field/VegetationEstablishment.java`, `interpretation/SubstrateInterpretationEngine.java`.

---

*End of root-cause analysis. No source, test, equation, coefficient, threshold, rate,
cadence, rule, acceptance criterion, world or experiment evidence was modified. No
Minecraft session was launched. No experiment was performed. The S3-B verdict stands:
**FAIL — Local succession recovery observed; required surface restoration not
demonstrated.***
