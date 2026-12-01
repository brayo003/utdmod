# FINAL REPORT — UTD autonomous live Minecraft validation, Run 1

**Date:** 2026-11-24 (UTC)
**Specification:** `demo/slim/live_campaign` v2 + amendments A–L
**Authorization:** `OWNER_AUTHORIZATION.md`
**Builds under test:** `utdmod-1.4.0-road-ecology.jar` —
rerun 1 SHA-256 `ac118d7eb45415dd0fcc56c8dd773d38ecbe232e5db6bacf76e03ee0ca489cf5`
(build `20261124_012929`); rerun 2 SHA-256
`545616ba86edb85f5fdb05a4e6ff60a28ded871e10009e89b253a0d1ef5791bd`
(build `20261124_101400`). Both HEAD `6a997755…`, dirty tree (owner-approved
S3-B corrections, uncommitted).
**Campaign status:** **STOPPED at S3-B (Section 13.2)** — not complete.

---

## 1. Result in one paragraph

Stages S1, S2 and S3-A passed. The original S3-B failed with a permanent
`STRAINED` latch caused by an age floor, a per-column stress ratchet and a
lifetime-history escalation. The owner approved a first combined substrate-gated
correction. On the first corrected build the broad recovery policy now engages
(`RECOVERY` selected, 1,223 `REGION_RECOVERING` events, stress drained 18 → 0),
but **no surface recovery occurs**: after ≈20,331 game ticks
`visual_restored = 0`, `visual_regrown = 0`, and the coarse-dirt scar is
unchanged. The cause is a second, independent defect (**R2, spatial degradation
lock**): degraded local units keep each other's neighbour-disturbance energy
above zero, and `SuccessionModel.update` only recovers when energy is exactly
zero, so a contiguous degraded region is an absorbing state. The owner then
authorized exactly one further change — the transition-zone (edge-inward)
recovery rule with condition `S_own > S̄_neighbours + 1e-6`, reusing the
documented `TRANSITION_DELTA` — and required the agent to stop and report if it
did not work. A second corrected rerun on a **fresh disposable world**
(`world_s3b_r2`, build `20261124_101400`) again produced 3,124
`REGION_RECOVERING` events but **zero surface recovery**: all seven censuses are
byte-identical between t0 and late (>34,000 ticks). The rule is a *contrast*
test, but the preserved lock is *uniform* (`ownSeverity == neighbourMeanSeverity`),
so the gate never fires; not tuned. Run 1 is therefore stopped under Section
13.2; S3-C…S6-C were not exercised.

---

## 2. Status by stage

| Stage | Result | Notes |
|---|---|---|
| S1-A … S1-D | **PASS** | startup, dependency isolation, state provider, baseline MSPT |
| S2-A … S2-E | **PASS** | deterministic init, autonomous development, coupling, spatial differentiation, perturbation/recovery |
| S3-A | **PASS** | vegetation actuator placement and cooldown |
| **S3-B (original build)** | **FAIL — SOURCE-BUG** | surface treatment passed; recovery failed; preserved |
| **S3-B (corrected build, rerun 1)** | **FAIL — SOURCE-BUG (residual R2)** | policy recovery passes; surface recovery absent |
| **S3-B (corrected build, rerun 2 — R2 rule)** | **FAIL — RESIDUAL SOURCE-BUG** | policy recovery passes; surface recovery still absent; uniform lock, contrast rule cannot fire |
| S3-C … S3-G | **NOT EXERCISED — SUSPENDED** | stopped at S3-B |
| S4-A … S4-G | **NOT EXERCISED — SUSPENDED** | stopped at S3-B |
| S5-A … S5-H | **NOT EXERCISED — SUSPENDED** | stopped at S3-B |
| S6-A … S6-C | **NOT EXERCISED — SUSPENDED** | stopped at S3-B |
| Run 2 | **NOT STARTED** | out of scope |

Matrices: `ACCEPTANCE_MATRIX.csv`, `FEATURE_MATRIX.csv`.

---

## 3. The original S3-B defect (preserved, unchanged)

`STAGE3/S3-B.md` and `DEFECT_REPORT.md` (original sections) record:

- `Region.getState()` forced `STRAINED` when `age > 900`.
- Stress advanced per surface column, pinning `currentStress = 20`.
- `selectPolicy()` escalated on lifetime `treesCut >= 28` and memory alone.
- Region 1 stayed `STRAINED stress=20` for ~880,000 ticks; no
  `REGION_COOLING`/`REGION_REHEALED`; 64 coarse dirt and 0 cover remained at
  +10,308 ticks.

**Original verdict remains: FAIL — SOURCE-BUG (original build).**

---

## 4. Owner-approved corrections and their verification

Two corrections, both uncommitted in the working tree.

**Correction 1 (Addendum A) — broad `STRAINED` latch:**

1. Removed the `|| age > 900` floor.
2. `STRAINED` escalation requires substrate stress
   (`meanT >= 0.42`, or `meanMemory > 0.05 && meanT >= 0.35`).
3. `RECOVERY` on sustained low tension (`lowTensionTicks >= 40` and not
   substrate-stressed).
4. Stress advances once per `REGION_STEP`.
5. `treesCut` escalation only while substrate-stressed.
6. Added `S3BRecoveryCorrectionTest` (9 tests).

**Correction 2 (Addendum C) — R2 transition-zone (edge-inward) recovery rule**
(condition `S_own > S̄_neighbours + 1e-6`, reusing `SpatialEcology.TRANSITION_DELTA`):

7. `SuccessionModel.transitionZoneNeighbourPressure(...)` — returns `0.0` when
   `ownSeverity > neighbourMeanSeverity + TRANSITION_DELTA`, else the neighbour
   pressure unchanged.
8. `RegionEcologyManager` gates `SpatialEcology.neighbourDisturbance(...)`
   through the helper at the single local-unit production call site.
9. 7 further focused tests (16 total).

Verification:

| Check | Result |
|---|---|
| `./gradlew test --offline` (both builds) | BUILD SUCCESSFUL |
| Focused test class (9 then 16 tests) | PASS |
| AWE-7 digest | `a0163ec5…e1810f` unchanged (both builds) |
| AWE-7 `numerical.csv` | SHA-256 unchanged |
| JAR rerun 1 | `ac118d7e…`; build `20261124_012929` |
| JAR rerun 2 | `545616ba…`; build `20261124_101400` |

Because forestry alone cannot reach `STRAINED` on the corrected builds (source:
forestry `T ≈ 0.02–0.04 → GROWING`; fresh-world attempt peaked at `T = 0.0027`
and formed no region), each decisive rerun used a disposable copy of the exact
preserved defective state (`world_b` → `world_s3b_fixcopy`, then
`world_b` → `world_s3b_r2`). This is recorded as a deviation, not as a change to
the acceptance criteria.

---

## 5. Corrected S3-B result — rerun 1 (Addendum A correction)

Full report: `STAGE3/S3-B_corrected.md` Part 1.

**What passed:** the policy-level correction works. Region 1 restored as
`STRAINED` (90 chunks, maturity 1.1990, meanT 0.1345, trees 47, mined 505,
stress 18), then selected `RECOVERY`, emitted 1,223 `REGION_RECOVERING`
diagnostics, and drained stress to 0.

**What failed:** surface recovery never started.

| Observation (gt 1,003,250; ≈20,331 ticks after onset) | Value |
|---|---:|
| Sampled surface columns | 14,696 |
| `visual_restored` | **0** |
| `visual_regrown` | **0** |
| `visual_thinned` | 0 |
| `visual_exposed` | **1,774** (from 65; rising throughout) |
| `REGION_COOLING` | 0 |

Censuses: `(-20,-13)` unchanged (64 coarse / 183 grass / 0 cover) from the
original failure through the corrected run; `(-19,-13)` unchanged from its
original census. The `(-24,-12)` "control" is a region-1 member and is not an
independent control (NOT VERIFIED).

Acceptance: items 1–4 (surface treatment) remain PASS from the original run;
item 5 (recovery begins within 2,000 ticks) **FAIL**; item 6 (ground before
cover) **FAIL/BLOCKED**; item 7 (control unchanged) **NOT VERIFIED**.

### 5b. Rerun 2 (owner-authorized R2 transition-zone rule)

Full report: `STAGE3/S3-B_corrected.md` Part 2. Fresh disposable world
`world_s3b_r2`, build `20261124_101400`.

| Observation | Value |
|---|---|
| `[REGION_RECOVERING] region=1` events | **3,124** |
| `visual_restored` / `visual_regrown` | **0 / 0** |
| `[REGION_COOLING]` | 0 |
| Censuses, t0 vs late (>34,000 ticks), 7 chunks | **all byte-identical** (`blocks_equal` and `covers_equal` true) |

Same acceptance outcome as rerun 1: item 5 **FAIL**, item 6 **FAIL/BLOCKED**,
item 7 **NOT VERIFIED**. The authorized rule did not restore any terrain; §6
explains why.

---

## 6. Residual defect R2 — spatial degradation lock

`visual_exposed` is incremented only by degradation branches. It rose under a
`RECOVERY` policy because the column router was still receiving a
degradation-family local effective stage
(`severity = max(policySeverity(policy), effectiveStage.index())`).

Why the local units never recover:

```java
// per chunk, per region step
double localDisturbance = local.localDisturbance()
    + SpatialEcology.neighbourDisturbance(neighbours[0], 0.35);
// SpatialEcology
return clamp(0.35 * (meanSeverity / 4.0), 0.0, 0.5);
// SuccessionModel.update
if (energy > 0.0) degrade(state, energy);           // recoveryProgress = 0
else if (support > 0.0 && degradation > 0.0) recover(state, support);
```

Any degraded owned neighbour contributes positive energy; positive energy
degrades the unit and resets recovery progress. Recovery requires *all* owned
cardinal neighbours to have severity exactly 0. In a contiguous degraded
region that is never true, so the state is absorbing. This is independent of
the broad policy and explains why the approved correction was necessary but
not sufficient.

Candidate minimal fixes (all are simulation-semantics changes):

1. Let recovery support offset neighbourhood pressure (net-drive rule).
2. Apply neighbour degradation only to units that are themselves degraded.
3. Add an edge-inward recovery rule (own severity below neighbour mean by a
   margin) — **authorized and tested; still failed (§6b)**.
4. Policy-aware routing to `applyRecovery` for healthy locals when the broad
   policy is `RECOVERY` (visual-only; does not cure the lock).

None of the remaining candidates was applied; no parameter was tuned.

### 6b. Why the authorized rule did not work — uniform, not contrast

The authorized rule suppresses the neighbour term only when a severity
**contrast** exists:

```
severity(own) > boundedMean(severity(neighbours)) + TRANSITION_DELTA    (1e-6)
```

In the preserved region every contiguous local unit was left at (approximately)
the **same** severity — uniform maximum — by the original run. So for
essentially every unit `severity(own) == neighbourMeanSeverity`, the contrast is
`0`, and the strict `> 1e-6` condition is **false everywhere**. The gate never
fires, the neighbour pressure is unchanged, `degrade()` keeps resetting
recovery progress, and the lock persists. A **uniform** lock cannot be broken by
a **difference** test; the rule needs a seed of lower-severity cells that the
preserved defective state does not contain. This is why rerun 2 again produced
`REGION_RECOVERING` events (broad policy) yet `visual_restored = 0` (local
units). No tuning was performed to force the gate.

### 6c. Region-level state is not evidence of terrain recovery

The regional aggregate reported by `/utdserver chunkinfo` and the monitor (e.g.
`succession=stage=HEALTHY degradation=0.0000 ground=0.0000 vegetation=1.0000`)
is derived from region summary statistics. It **must not** be read as restored
terrain: alongside it, every sampled column in the censuses was byte-identical
to the degraded t0 state. Region-level `HEALTHY` succession and local-unit
recovery are distinct quantities; only the surface census is authoritative for
restoration (directive action 5).

---

## 7. Section 13 disposition

- Classification: **SOURCE-BUG — MUST STOP AND REPORT** (ecological
  succession / spatial coupling semantics).
- Run 1: **STOPPED**; dependent experiments **NOT EXERCISED — SUSPENDED**.
- No source tuning, no acceptance-criterion change, no commit/push, no
  shared/production deployment.
- The owner authorized one R2 fix (the transition-zone rule) and it was tested;
  it did not break the lock because the lock is uniform, not a contrast (§6b).
- Remaining owner decisions:
  1. whether to authorize a rule able to break a *uniform* lock (e.g. the
     net-drive rule, or conditioning the neighbour term on the unit's own
     degradation), and
  2. whether S3-B's acceptance should require surface recovery from a
     forestry-only precondition that the corrected model cannot create.

Until then the campaign cannot produce a valid S3-B PASS, and later stages
remain suspended.

---

## 8. Deliverables

| Deliverable | Path |
|---|---|
| Original S3-B report (preserved) | `STAGE3/S3-B.md` |
| Corrected S3-B report (Part 1 = rerun 1; Part 2 = rerun 2) | `STAGE3/S3-B_corrected.md` |
| Defect report (original + Addendum A/B/C) | `DEFECT_REPORT.md` |
| Acceptance matrix | `ACCEPTANCE_MATRIX.csv` |
| Feature matrix | `FEATURE_MATRIX.csv` |
| Provenance | `PROVENANCE.md` |
| Evidence manifest | `EVIDENCE_MANIFEST.md` |
| This report | `FINAL_REPORT.md` |

All changes are uncommitted. Evidence for the corrected reruns is under
`runtime/` (censuses, monitor, session logs, telemetry) and the disposable
worlds `runtime/server/world_s3b_fixcopy/` (rerun 1) and
`runtime/server/world_s3b_r2/` (rerun 2, also cold-copied to
`runtime/preserved/world_s3b_r2_final/`). The preserved world `world_b` is
untouched.

---

## 9. Explicit non-claims

- The campaign is **not complete**.
- Neither corrected build passes S3-B.
- The two corrections are **not** a resolution of the recovery defect: the first
  removed the broad policy lock and exposed the local spatial lock (R2); the
  second (transition-zone rule) did not break R2 because the lock is uniform,
  not a contrast.
- Region-level `HEALTHY` succession reported by the state provider is **not**
  evidence of restored terrain; only the surface census is.
- No later-stage feature is validated by this report.

---

## 10. Correction history — 2026-11-27 (S3-B RERUN4)

A third correction was authorized and implemented: Rule N in
`SuccessionModel.transitionZoneNeighbourPressure` now admits neighbour pressure
only into **undisturbed** ground (`own <= TRANSITION_DELTA`), so a uniformly
degraded interior cannot be re-infected by tiny neighbour-severity differences
that re-open DEGRADE and zero `recoveryProgress`. Region age no longer forces
`STRAINED`; stress advances once per region step; `treesCut >= 28` escalates
only under actual substrate stress.

Corrected build `d952a9c5…aa50f` was validated live on `world_s3b_r4`
(preserved uniformly degraded baseline) for 39,030 ticks:

- `visual_restored = 1,978`, `visual_regrown = 2,036`, `visual_exposed = 0`.
- **2,162 verified `coarse_dirt → grass_block` mutations** across 2,138 columns
  and 54 chunks, including the deep interior.
- Target chunk `(-20,-13)`: coarse **64 → 39**, covers **0 → 16**.
- First ground restoration at session tick 2,168; first cover at 3,255
  (ground before cover by 1,087 ticks).

**Result: the uniform-degradation recovery defect is CONFIRMED FIXED.** The full
S3-B gate is **NOT CLEARED** strictly: item 5 (recovery within 2,000 ticks) is a
marginal fail at 2,168 ticks under the boot-onset proxy, and item 7 (independent
control) remains unverified because `(-24,-12)` is a region-1 member. A fresh
forestry-cut rerun with an independent control is the remaining step. The
ancient-treatment extension is **NOT OBSERVED** (region maturity 1.06 < 2.25).

Full evidence: `S3B_FINAL_VERDICT.md`, `S3B_RERUN4/S3B_RERUN4_REPORT.md`,
`S3B_RECOVERY_TEST_REPORT.md`.
