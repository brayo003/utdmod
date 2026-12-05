# S3-B Architectural Reachability and Ecological Dynamics Audit

**Date:** 2026-12-04
**Mode:** READ-ONLY source/bytecode/evidence audit. No source, coefficient, threshold or equation was edited. No patch applied. No Minecraft launched. No campaign run. No git state changed.
**Empirical baseline:** `analysis/AWE_LIVE_VALIDATION/SESSIONS/session-01/` (Run 1, 2026-12-04)
**Deployed artefact:** `utdmod-1.4.0-road-ecology.jar`, SHA-256 `60873519aa1c04c5c63f4baf2dc82c82f1728cb45d4df59ea6235bdeeb80946e`
**Status:** S3-B reachability failure explained. It is **not** a build failure and **not** a broken event pathway. It is a compound of (1) a recovery/disturbance timescale race, (2) a succession-ladder that is architecturally disconnected from the substrate A/M/D memory hierarchy, and (3) a stability variable that armours a quiet region against further degradation. The uncommitted "recovery-latency patch" is, as written, **inert** and would not fix anything even if deployed.

Classification legend: **VERIFIED** = directly confirmed in source/bytecode/observed data; **PARTIALLY VERIFIED** = supported but not uniquely proven or only true under stated assumptions; **UNVERIFIED** = asserted but not demonstrated; **CONTRADICTED** = source/evidence says otherwise.

---

## 0. Executive verdict (blunt)

1. **The disturbance pathway is intact.** Player block breaks are captured, classified, attributed to the correct chunk and region, and delivered to the succession ladder with the intended per-event energy. This reproduces the earlier finding. **VERIFIED.**
2. **The ladder cannot accumulate the delivered energy.** Under the deployed `SuccessionModel`, a single quiet local step drains more degradation than an average tree adds (`recover()` removes up to `0.25 × support × regeneration × 0.7 ≈ 0.16`; an average tree adds `≈ 0.15`, and a first log adds `0.1167`). Because `DEGRADE` and `RECOVER` are mutually exclusive per step, one quiet step fully resets any sub-`0.16` scar. **VERIFIED.**
3. **The prior "break-even ≈ 1.354 trees/s" is not exactly correct.** Its own numbers imply a mean-field break-even of `≈ 0.65 trees/s`; the 1.354 figure both mis-derives the interval and then multiplies where it should divide. The qualitative conclusion (unreachable at `0.10–0.15 trees/s`) survives, but the margin is `≈ 4–6×`, not `≈ 9.7×`. **PARTIALLY VERIFIED / arithmetic contradicted.**
4. **The substrate A/M/D temporal hierarchy does not feed the degradation ladder at all.** `SuccessionModel.update` receives only `(disturbance, recoverySupport, tick)`. The only substrate→succession coupling is `recoverySupport = clamp(1 − meanTension/0.35, 0, 1)` and the policy gates. A/M/D memory cannot hold or deepen ecological degradation. This is a **model-design mismatch**, not a coding bug. **VERIFIED.**
5. **`ecologicalStability` is a one-way armour.** `recover()` adds `increment × 0.08` to stability on every recovery step and nothing caps it below 1.0. A quiet region climbs to `≈ 1.0`, which cuts per-tree damage from `0.1167` (S=0.5) to `0.0667` (S=1.0). The live maximum regional degradation `0.0667` matches `0.1667 × (1 − 0.6 × 0.9989)` to four figures. **VERIFIED (arithmetic) / PARTIALLY VERIFIED (uniqueness).**
6. **The uncommitted recovery-latency patch is dead code.** `SuccessionModel.recoveryQualified()` and `recoveryLatencyTicks()` have **zero call sites** in `src/main`. `update()` was not changed to consult them. The patch records `lastDisturbanceTick` and persists it for region state, but recovery still runs on the very next quiet step. It does **not** resolve reachability. **VERIFIED.**
7. **The patch also has two latent defects if it were wired:** `LocalEcologyState.copy()` and `LocalEcologyState.fromNbt()` drop `lastDisturbanceTick`, so chunk-local latency would reset on snapshot/restore; and region-level latency uses the session-scoped `TensionServerTick` counter while local latency uses persistent `world.getTime()`, so the clock bases disagree. **VERIFIED.**
8. **The 26-tree run was never going to reach `SEVERELY_DEGRADED`.** Even with *zero* recovery it needs `≈ 20` average trees *delivered to the same local unit without an intervening quiet step*; with the deployed recovery it needs a sustained `≥ ~0.65–1.35 trees/s` in one chunk. Baritone delivered `0.10–0.15 trees/s` across the region. **VERIFIED.**

**Answer to the authorisation question:** Do **not** authorise the latency patch as-is. It is incomplete and untested. The deeper defect is that the ecological ladder is not coupled to the substrate memory it is supposed to express. Fixing only the recovery race will make S3-B *pass* but will not make the ecology *correct*.

---

## 1. Exact deployed baseline and source provenance

### 1.1 Artefact identity

| Item | Value | Evidence |
|---|---|---|
| Server jar | `analysis/AWE_LIVE_VALIDATION/runtime/server/mods/utdmod-1.4.0-road-ecology.jar` | `FINAL_REPORT.md` §provenance |
| Client jar | identical SHA-256 | `S3B_SESSION01.md` §1 |
| SHA-256 | `60873519aa1c04c5c63f4baf2dc82c82f1728cb45d4df59ea6235bdeeb80946e` | `FINAL_REPORT.md`; `SHA256SUMS` |
| Build id | `20261130_173305` | `S3B_SESSION01.md` §1 |
| Recorded commit | `6a997755b235f5bd84590bc8d583b8cd8560973e` | `S3B_SESSION01.md` §1 |
| Dirty | `true` | `S3B_SESSION01.md` §1; `run_start` in `experiment.jsonl` |
| Repo HEAD at audit | `a63713efcdd286e643ed9a331043da7b9556f75f` (`defect-correction-baseline`) | `git rev-parse HEAD` |

### 1.2 What can and cannot be proven

- `SuccessionModel` and `SuccessionState` **did not exist at commit `6a997755`** (`git cat-file -e 6a997755:.../SuccessionModel.java` → absent). They are present at HEAD. The deployed jar was therefore built from a **dirty** tree that carried these files ahead of the recorded commit.
- I decompiled the deployed classes and compared them to HEAD source:
  - `SuccessionModel` constants in the jar: `MAX_PROGRESS=4.0`, `DEGRADATION_RATE=1.0`, `STABILITY_RESISTANCE=0.6`, `GROUND_DISTURBANCE_RATE=0.35`, `VEGETATION_LOSS_RATE=0.45`, `RECOVERY_RATE=0.25`, `RECOVERY_DEGRADATION_RELIEF=0.7`, `GROUND_RESTORE_RATE=0.2`, `VEGETATION_RESTORE_RATE=0.3`, `REGENERATION_RESTORE_RATE=0.25`, `STABILITY_RESTORE_RATE=0.08`, `DEFAULT_STABILITY=0.5`.
  - Deployed `SuccessionModel.update` bytecode is exactly the HEAD/base branch structure: `energy > 0 → degrade`, else `support > 0 && degradation > 0 → recover`, else `HOLD`. Deployed `degrade(SuccessionState, double)` has **no tick argument** and no latency symbols.
  - Deployed `SuccessionState` has **nine** fields; no `lastDisturbanceTick`.
  - Deployed `RegionEcologyManager` contains `recoverySupport`, `transitionZoneNeighbourPressure`, `effectiveStage`, `consumeFreshDisturbance`, `applySuccessionAction`.
- **Conclusion:** the deployed ecological equations are the HEAD equations *minus* the uncommitted latency patch and *minus* the uncommitted pending-disturbance queue. Full source equivalence remains **UNVERIFIED** because the build was dirty and the commit predates these files. All conclusions below are anchored to the decompiled jar where the equation is observable, and to HEAD source otherwise.

### 1.3 Working-tree delta relevant to this audit

Uncommitted changes (from `git diff`) that matter:

| File | Uncommitted change | Effect on deployed behaviour |
|---|---|---|
| `SuccessionModel.java` | adds `RECOVERY_LATENCY_*`, `recoveryLatencyTicks`, `disturbanceFreeTicks`, `recoveryQualified`; `degrade` records `lastDisturbanceTick` | **None** — no call site; `update()` unchanged |
| `SuccessionState.java` | adds `lastDisturbanceTick`, NBT key `lastDisturbance` | **None** — write-only |
| `RegionEcologyManager.java` | adds `pendingDisturbances` map and drain methods | **None** in deployed jar; deployed drops no-region events |
| `SubstrateState.java` / `ParameterSet.java` / `FieldDerivative.java` | adds extent ledger `E` and `depthLedgerExtentGain` | **None** in deployed jar; deployed has no `E` |

---

## 2. Full disturbance pathway (source execution)

### 2.1 Stage table

| # | Stage | Source / method | Input → output | Units / normalisation | Cadence | Local/regional | Finding |
|---|---|---|---|---|---|---|---|
| 1 | Player action | `TensionEvents.registerEvents`, `PlayerBlockBreakEvents.AFTER` (`TensionEvents.java:113-184`) | block break → event | one event | per break | chunk (`new ChunkPos(pos)`) | **VERIFIED** |
| 2 | Classification | `TensionEvents.java:123,130-157` | log vs non-log | `state.isIn(BlockTags.LOGS)` | per break | chunk | **VERIFIED** |
| 3 | Tree dedup | `TensionEvents.java:131-153`, `isAdjacentToRecentLog` (`:377-388`) | adjacent log within 200 ticks → `matureTree=false` | first log = `FORESTRY`, extras = `MINING` | per break | chunk | **VERIFIED** |
| 4 | Substrate impulse | `ResearchPerturbationBridge.applyForestryPerturbation` / `applyMiningPerturbation` → `ChunkTensionData.addInstantaneousImpulse` | event → substrate external input | perturbation magnitude | event | chunk | **VERIFIED** (separate path) |
| 5 | Region history | `RegionEcologyManager.recordMiningHistory` (`:586`) → `recordHistory` (`:621-641`) | `treeCut`/`mining` → `RegionHistory.recordTreeCut/recordBlocksMined` | integer counters | per event | region identity | **VERIFIED** |
| 6 | Region gate | `recordHistory` (`:625-629`) | if `RegionManager.getRegionForChunk == null` → `return` | — | per event | — | **VERIFIED defect** (no-region events dropped) |
| 7 | Local energy | `recordHistory` (`:637`) | `type.weight()/REFERENCE` → `local.addDisturbance` | FORESTRY `1.0/6=0.1667`; MINING `0.12/6=0.02`; cap `MAX_PER_STEP=2.0` | per event | chunk-local | **VERIFIED** |
| 8 | Local accumulator | `LocalEcologyState.addDisturbance` (`:160-172`) | adds to `localDisturbance` and `freshDisturbance` | clamp `[0,2.0]` | per event | chunk-local | **VERIFIED** |
| 9 | Local consume | `RegionEcologyManager` local step (`:1731`) | `consumeFreshDisturbance()` → `freshDisturbance` | resets accumulator | once per selected chunk per region step | chunk-local | **VERIFIED** |
| 10 | Neighbour pressure | `SpatialEcology.neighbourDisturbance` (`:192-200`), gated by `SuccessionModel.transitionZoneNeighbourPressure` (`:376-389`) | neighbour severities → pressure ≤ `NEIGHBOUR_INFLUENCE_MAX=0.5` | normalised by `MAX_PROGRESS=4` | per local step | chunk-local | **VERIFIED** |
| 11 | Local succession | `SuccessionModel.update` (`SuccessionModel.java:314-340`), called at `RegionEcologyManager.java:1737` | `(state, fresh+gated, recoverySupport+neighbourRecovery, worldTime)` | energy ≥0, support `[0,1]` | per selected chunk per region step | chunk-local | **VERIFIED** |
| 12 | Region succession | `SuccessionModel.update` at `RegionEcologyManager.java:1622` | counter-delta energy + tension support | same | once per region step (`REGION_STEP=4`) | region aggregate | **VERIFIED** |
| 13 | Stage mapping | `degradationStageFor` (`:251-265`), hysteresis (`:271-280`) | `degradationProgress` → stage | 1.0/2.0/3.0/4.0 bands | on write | both | **VERIFIED** |
| 14 | Surface eligibility | `findSurfacePos` (`:1950`), `applySuccessionAction` (`:2136-2203`) | stage + policy → severity | `severity = max(policySeverity(policy), effectiveStage.index())` (`:2172`) | per selected block | chunk-local | **VERIFIED** |
| 15 | Actuator | `applyEarlyDisturbance` (`:2357`), `applyStrained` (`:2519`), `applySevereDegradation` (`:2394`), `applyFractured` (`:2548`) | severity 1/2/3/4 → block mutations | — | per selected block | chunk-local | **VERIFIED** |

### 2.2 Does the observed disturbance reach the equations with intended magnitude?

**Yes.** The prior session measured per-event gains that match the source exactly (`S3B_DIAGNOSIS_RUN1.md` §1.3):

- first log: `0.1667 × (1 − 0.6×0.5) = 0.1167`, observed `0.0000 → 0.1167`;
- same-tree extra log: `0.02 × 0.7 = 0.014`, observed `+0.0142…0.0144`;
- six-log tree: `0.2667 × 0.7 = 0.1867`, observed `+0.1283` for an accumulated `0.1867` pulse.

The local step consumes `freshDisturbance` once (`LocalEcologyState.consumeFreshDisturbance`, `:112-116`); decaying `localDisturbance` memory is explicitly excluded from the ladder (`RegionEcologyManager.java:1713-1731`). So the energy is neither duplicated nor silently dropped.

**Pathway verdict: VERIFIED — no implementation defect in capture→ladder delivery.**

### 2.3 Two real pathway defects (not the cause of S3-B)

1. **No-region events are dropped in the deployed build.** `recordHistory` returns when `region == null` (`:625-629`). The prior run confirmed 49 block breaks in an unclaimed chunk produced zero `disturbance_recorded` events (`S3B_DIAGNOSIS_RUN1.md` §3.2). The uncommitted `pendingDisturbances` map (`RegionEcologyManager.java:186-200`, `:714-750`) would fix this, but it is not in the deployed jar. **VERIFIED.**
2. **Identity change loses one interval of disturbance.** `lastCountersByRegion` is keyed by identity; a split/merge creates a fresh identity whose first observation is `previous == null` → `DisturbanceInterpreter.interpret` returns `NONE` (`DisturbanceInterpreter.java:136-139`). The live run changed identity `1 → 2` while forming (`S3B_SESSION01.md:73-74`). **PARTIALLY VERIFIED** (one step's counter delta is lost, not the whole run).

---

## 3. A/M/D temporal architecture findings

### 3.1 What the substrate actually implements

The canonical substrate derivative is `FieldDerivative.computeUnified` (`FieldDerivative.java:117-309`), integrated every 5 ticks with `INTEGRATION_DT_SECONDS = 0.25` (`ParameterSet.java:117`; `docs/architecture_audit/EQUATIONS.md:53-55`).

| Field | Role (documented) | Deployed equation (summary) | Deployed timescale |
|---|---|---|---|
| **A** (activation) | fast current activity | `dA = R_g·E_eff + 0.75·(T_in + 0.35∇²A) − diss(A,M,D)`; `diss ≈ (0.015…0.04)A + 0.04A²` (`:139-155`) | half-life ≈ tens of seconds (`FINAL_ANSWERS.md` Q3) |
| **M** (memory) | intermediate consolidation | formation gated by `A > θ_M=0.012` and `memoryFormationGate`; logistic ceiling `M_max=2.0`; `forgetting = −0.4·r_M(D)·M·(2+3(1−A))·shape` (`:157-185`) | half-life ≈ 8–17 min at rest (`memoryDecayRate=2e-4`, `ParameterSet.java:272`) |
| **D** (depth) | slow structural history | ledger `L` from filtered A, M, flow, aspect, organisation, baseline, extent `E`; decay `v3FieldDepthDecay·D + depthSelfDamping·D + erosion` (`:187-227`) | effective `≈1.2e-4`/step; 90% in ≈5,375 s (`FINAL_ANSWERS.md` Q4) |
| **B** | fast regional tracker | local drive + regional pull + decay (`:229-239`) | e-fold ≈ 16 s |
| **S** (structural resistance) | organisation-built resistance | build `g_S·min(M/(1+M),D/(1+D))·gates·(1−S)`; recenter to 0.5; impulse/burst damage (`:241-269`) | recenter ≈ 6 game-hours |

### 3.2 The hierarchy is implemented — but not where S3-B needs it

**VERIFIED:** the succession ladder never reads A, M, D, B or S. `SuccessionModel.update(SuccessionState state, double disturbance, double recoverySupport, long tick)` (`:314`) has no substrate argument. The two production call sites pass:

- region: `disturbance = breakdown.total()` from **counter deltas** (`RegionEcologyManager.java:1615-1623`);
- local: `disturbance = freshDisturbance + gatedPressure` (`:1731-1738`).

The only substrate→succession couplings are:

- `recoverySupport = clamp(1 − meanTension/0.35, 0, 1)` (`:1481-1487`), which requires `lowTensionTicks ≥ 40` (160 ticks);
- `selectPolicyInternal` gates (`:2041-2106`) using `meanTension`, `meanMemory`, `meanDepth`;
- neighbour recovery support from neighbour vegetation (`SpatialEcology.java:178-185`).

**Consequence (VERIFIED):** a disturbance's substrate memory (M) and structural depth (D) can persist for minutes-to-days, but the ecological `degradationProgress` has **no consolidation term from M or D**. It is a direct event-energy integrator with an immediate recovery drain. The documented "A fast / M intermediate / D slow" hierarchy exists in the substrate but does not govern the ecological succession it is supposed to inform. This is a **model-design mismatch (Category C)**, not a code defect.

### 3.3 Does recovery erase disturbance before memory/consolidation?

**VERIFIED — yes, at the ecological ladder.** A single local quiet step with `support>0` and `degradationProgress>0` calls `recover()` (`SuccessionModel.java:333-335`). With `support≈1.0` and `regenerationPotential≈1.0`:

```
increment      = RECOVERY_RATE · support · regeneration = 0.25 · 1 · 1 = 0.25
degradation −= increment · RECOVERY_DEGRADATION_RELIEF = 0.25 · 0.7 = 0.175   (observed 0.1598)
```

`setDegradationProgress` clamps at 0 (`SuccessionState.java:159-161`), so any scar smaller than the drain is erased in one step. The substrate M/D continue independently, but they do not hold the ecological scar.

### 3.4 The `ecologicalStability` armouring feedback

**VERIFIED (source) + PARTIALLY VERIFIED (uniqueness of the live match).**

`recover()` (`SuccessionModel.java:407-435`) restores stability:

```
state.setEcologicalStability(state.ecologicalStability() + increment * STABILITY_RESTORE_RATE)
STABILITY_RESTORE_RATE = 0.08
```

`degrade()` (`:391-405`) removes only `energy · STABILITY_LOSS_RATE` (`0.1`). In a quiet region, recovery steps vastly outnumber disturbance steps, so stability climbs monotonically toward `1.0` and is never reset when degradation returns to zero. Because resistance is `1 − 0.6·S` (`:392`), per-event damage falls from `0.7·energy` at `S=0.5` to `0.4·energy` at `S=1.0`.

The live end state (`S3B_SESSION01.md:67-70`) is `stability=0.9989`. A single tree energy of `0.1667` then gives:

```
0.1667 × (1 − 0.6 × 0.9989) = 0.1667 × 0.40066 = 0.06679
```

which matches the reported maximum regional degradation `0.0667` to four significant figures. This is strong evidence that the observed maximum was a single tree hitting a fully-armoured region, not a near-miss at `EARLY_DISTURBANCE`.

**Interpretation:** the region became *more* resistant the longer it was left alone, and each disturbance episode that fully recovers ratchets stability higher. This is a design-level positive feedback against degradation. It is not the primary cause of the run's failure (the run failed even at `S=0.5`), but it makes repeated attempts progressively less likely to succeed.

---

## 4. Ecological succession equation analysis

Source: `SuccessionModel.java` (deployed bytecode matches HEAD base; §1.2).

### 4.1 Degradation branch (`degrade`, `:391-405`)

```
resistance  = 1 − STABILITY_RESISTANCE · ecologicalStability        = 1 − 0.6·S
increment   = energy · DEGRADATION_RATE · resistance               = energy · 1.0 · resistance
degradation += increment                                            (clamped [0,4])
ground      += energy · 0.35                                        (clamped [0,1])
vegetation  −= energy · 0.45                                        (clamped [0,1])
regeneration−= energy · 0.30                                        (clamped [0,1])
stability   −= energy · 0.10                                        (clamped [0,1])
recoveryProgress = 0
stage = degradationStageFor(degradation, previous)
```

### 4.2 Recovery branch (`recover`, `:407-435`)

```
increment        = RECOVERY_RATE · support · regenerationPotential   = 0.25 · support · regen
recoveryProgress+= increment
degradation     −= increment · 0.7
ground          −= increment · 0.20
vegetation      += increment · 0.30
regeneration    += support·0.25 + increment·0.25
stability       += increment · 0.08
if recoveryProgress ≥ 4 or degradation ≤ 0: settle HEALTHY, clear both progresses
else: stage = recoveryStageFor(recoveryProgress, previous)
```

### 4.3 Transition priority and reset

`update` (`:314-340`) is a strict priority:

1. `stage.isMature()` → `MATURE` (no degradation; `ANCIENT` is never degraded by the model).
2. `energy > 0` → `DEGRADE` (recovery cannot run in the same step).
3. `support > 0 && degradation > 0` → `RECOVER`.
4. else `HOLD`.

`degrade()` resets `recoveryProgress = 0` (`:403`); it does **not** reset `degradationProgress`. `recover()` resets `degradationProgress = 0` when it completes (`:427-431`). So there is no cross-event memory in the ladder beyond the current scar.

### 4.4 Stage thresholds (`:251-265`)

| Progress | Stage |
|---|---|
| `[0,1)` | `HEALTHY` |
| `[1,2)` | `EARLY_DISTURBANCE` |
| `[2,3)` | `DEGRADED` |
| `[3,4)` | `SEVERELY_DEGRADED` |
| `≥4` | `FRACTURED` |

Hysteresis only prevents downgrade flicker: a lower stage is adopted only once progress falls `0.25` below the current stage floor (`:271-280`). It does not slow degradation.

### 4.5 Vegetation transformation conditions

Surface treatment is driven by `severity = max(policySeverity(policy), effectiveStage.index())` (`RegionEcologyManager.java:2172`):

| Severity source | Condition | Actuator |
|---|---|---|
| `policySeverity` | `STRAINED=2`, `FRACTURED=4`, else 0 (`:2343-2349`) | — |
| `effectiveStage.index()` | local blended stage (`SpatialEcology.effectiveStage`, `:148-172`) | — |
| severity 1 | local `EARLY_DISTURBANCE` | `applyEarlyDisturbance` (`:2357`) → ground→`COARSE_DIRT` for `EXPOSE_DIRT`, thin cover |
| severity 2 | `STRAINED` policy or `DEGRADED` local | `applyStrained` (`:2519`) → coarse dirt / dead bush |
| severity 3 | local `SEVERELY_DEGRADED` | `applySevereDegradation` (`:2394`) → bare ground + dead bush |
| severity 4 | `FRACTURED` policy or local | `applyFractured` (`:2548`) → coarse dirt + dead bush + cobble |
| `ANCIENT` | `policy == ANCIENT || succession.isMature()` (`:2140`) | `applyAncient` |

The `DORMANT`/`GROWING` policy severity is `0`; because the live region's `meanT≈0.075` and `treesCut=26`, `selectPolicyInternal` stayed `GROWING`/`DORMANT` (`:2077-2104`). Therefore the surface treatment could only have come from the **local** `effectiveStage.index()`, which requires `degradationProgress ≥ 1.0`. It never got there.

---

## 5. Reproduced break-even calculation

### 5.1 The prior calculation, reproduced verbatim

From `S3B_DIAGNOSIS_RUN1.md` §2.2-2.3 and `S3B_SESSION01.md` §9:

```
per average tree gain           g = +0.1489 progress
full recovery step drain        d = −0.1598 progress
local step cadence              c = 1.262 steps/s   (mean 15.85 ticks)
trees must arrive every         d / g = 0.1598 / 0.1489 = 1.073 local steps
break-even                     1.073 × 1.262 = 1.354 trees/s
observed delivery              0.140 trees/s (session-00); 0.10–0.15 (session-01)
shortfall                      ≈ 9.7×
```

### 5.2 The exact recurrence (and why 1.354 is wrong)

`DEGRADE` and `RECOVER` are mutually exclusive (`SuccessionModel.java:330-339`). Let `p` be the fraction of local steps carrying at least one tree. The expected per-step change is:

```
E[ΔD] = p·g − (1−p)·d
break-even:  p* = d / (g + d) = 0.1598 / 0.3087 = 0.5177
rate*      = p* · c = 0.5177 × 1.262 = 0.653 trees/s
```

The prior figure `1.354` treats the interval as `d/g` and then multiplies by cadence; the correct interval is `1 + d/g` steps per tree, and the rate is the reciprocal. The prior number is therefore **≈2.1× too high**. It is directionally conservative (it overstates the difficulty), so the qualitative conclusion is unchanged, but the stated margin is wrong.

### 5.3 The full-reset nonlinearity (the real mechanism)

The mean-field `p*` assumes recovery only partially drains the scar. In the deployed model, `recover()` clamps degradation at zero, and the per-tree gain (`0.1489`) is **smaller** than a full recovery step (`0.1598`). Therefore:

- one isolated tree followed by one quiet step → scar fully erased;
- a first log (`0.1167`) is erased by the very next quiet step;
- a six-log tree (`0.1867`) survives one quiet step with only `0.027` left, and is erased by the second.

To accumulate at all, a burst must either:

- deliver **≥2 average trees in one local step** (`2 × 0.1489 = 0.2978 > 0.1598`), or
- keep `degradationProgress` above the drain by **consecutive disturbance steps** (no quiet step).

With `MAX_PER_STEP = 2.0` energy (`DisturbanceInterpreter.java:80`), the maximum single-step gain at `S=0.5` is `2.0 × 0.7 = 1.4`, enough to cross `EARLY_DISTURBANCE` in one step if ≥12 trees land together. A single six-log tree is not enough to cross `1.0` in one step (`0.1867`), but a few overlapping trees can.

**Practical break-even** is therefore between the mean-field `0.65 trees/s` and the prior `1.35 trees/s`, depending on burst structure. Under ordinary, spatially distributed play the effective requirement is closer to **sustained ≥1 tree per local step in one chunk**, because any quiet step with a sub-`0.16` scar resets it.

### 5.4 Classification

- Qualitative unreachability at `0.10–0.15 trees/s`: **VERIFIED**.
- Specific `1.354 trees/s` figure: **PARTIALLY VERIFIED / arithmetic contradicted**; correct mean-field value `≈0.65 trees/s`, with a burst-dependent effective requirement up to `≈1.35 trees/s`.
- The observed `0.0667` maximum is **not** a near-miss: it is `≈6.7%` of the `EARLY_DISTURBANCE` threshold and `≈2.2%` of `SEVERELY_DEGRADED`. **VERIFIED.**

---

## 6. Mathematical vs practical reachability

Assumptions: deployed equations; `S=0.5` (fresh) and `S≈1.0` (armoured); `support≈1.0`, `regen≈1.0`; local cadence `c=1.262 steps/s` (session-00 measured; session-01 did not re-measure but delivered a similar rate). `MAX_PER_STEP=2.0` energy.

### 6.1 Mathematical reachability (no recovery)

| Target | Progress | Avg trees (`g=0.1489`) | Best 6-log trees (`0.1867`) | Single-step cap (`1.4`) |
|---|---:|---:|---:|---:|
| `EARLY_DISTURBANCE` | 1.0 | 6.7 | 5.4 | 1 step if ≥12 trees |
| `DEGRADED` | 2.0 | 13.4 | 10.7 | 2 steps at cap |
| `SEVERELY_DEGRADED` | 3.0 | 20.2 | 16.1 | 3 steps at cap |
| `FRACTURED` | 4.0 | 26.9 | 21.4 | 3 steps at cap |

At `S≈1.0`, per-tree gain drops to `0.0667`; the tree counts **double** (≈15 / 30 / 45 / 60).

### 6.2 Reachability under the four required scenarios

| Scenario | Result | Classification |
|---|---|---|
| **1. Current recovery** | Isolated trees are erased by the next quiet step. `degradationProgress` stays `<0.2`; live max `0.0667`. `SEVERELY_DEGRADED` requires sustained `≥~0.65–1.35 trees/s` in one chunk. | **VERIFIED unreachable** at delivered rate |
| **2. No additional disturbance** | Any scar `<0.16` is erased in one step; `3.0` takes `3.0/0.1598 ≈ 18.8` steps `≈15 s`. The 2,000-tick recovery criterion is trivially met *because there is nothing to recover*. | **VERIFIED** |
| **3. Sustained ordinary player disturbance** | `0.10–0.15 trees/s` ≈ `0.08–0.12 trees/step`; quiet steps dominate; full reset each time. Peak `<0.2`. | **VERIFIED unreachable** |
| **4. Repeated disturbances separated by quiet periods** | Each quiet period erases the scar (if `<0.16`); the ladder has no cross-event memory. Substrate M/D persist but are not read by the ladder. | **VERIFIED no accumulation** |

### 6.3 Vegetation transformation reachability

| Condition | Requirement | Reachable? | Classification |
|---|---|---|---|
| `EARLY_DISTURBANCE` → `COARSE_DIRT` (EXPOSE_DIRT) | local `degradationProgress ≥ 1.0` | No (max 0.0667) | **VERIFIED unreachable** |
| `DEGRADED` | `≥2.0` | No | **VERIFIED unreachable** |
| `SEVERELY_DEGRADED` → severe ground + dead bush | `≥3.0` | No | **VERIFIED unreachable** |
| `FRACTURED` | `≥4.0` or `FRACTURED` policy | No | **VERIFIED unreachable** |
| `STRAINED` policy → dead bush | `meanTension ≥ 0.45` (or `trees≥30 && meanT≥0.78`) | No (`meanT≈0.075`, trees 26) | **VERIFIED unreachable** |
| `ANCIENT` | `maturity > 2.25 && age > 3200` (`Region.java:265`) | No (live maturity 0.30, age 1916) | **VERIFIED not exercised** |

**Distinction:** `EARLY_DISTURBANCE` is *mathematically* reachable by a dense burst (≥12 trees in one local step, or ~7 average trees with no quiet step) and is *practically* reachable only by deliberate concentration. `SEVERELY_DEGRADED` is mathematically reachable but practically requires either `~20–45` concentrated trees or a sustained `≥0.65–1.35 trees/s` in one chunk — beyond the delivered `0.10–0.15 trees/s`. **VERIFIED.**

---

## 7. Spatial and persistence findings

### 7.1 Chunk-local vs regional state

| Property | Finding | Evidence |
|---|---|---|
| Local unit key | world + chunk, survives region identity changes | `LocalKey` (`RegionEcologyManager.java:306-310`) |
| Local state | `SuccessionState` + `localDisturbance` + `freshDisturbance` + `dominantType` | `LocalEcologyState.java:41-73` |
| Regional state | separate `SuccessionState` per identity | `successionByRegion` (`:167`) |
| Surface driver | **local** `effectiveStage`, not the region ladder | `:1771-1774`, `:1813-1815` |
| Region ladder role | telemetry / aggregate; `chunkinfo` reports it | `S3B_DIAGNOSIS_RUN1.md` §1.5 |
| Divergence | region final `degradation=0.0000` while max observed `0.0667` | `S3B_SESSION01.md:61-70,194-206` |

**VERIFIED:** two ladders exist and they consume different data at different cadences. This is an **observational** mismatch (a `chunkinfo` "0.0000" does not prove the local chunk never degraded), not by itself the cause of the failure.

### 7.2 Transport, averaging, selection

- `CHUNKS_PER_REGION = 2`, `BLOCKS_PER_CHUNK = 2`, `REGION_STEP = 4` (`RegionEcologyManager.java:48-50`).
- Each region step selects 2 chunks via `VisualPattern.stepSeed`; a 21-chunk region therefore steps a given chunk roughly every `(21/2)·4 ≈ 42` ticks, or every `(N_regions·4·ceil(chunks/2))` ticks with multiple regions. Session-00 measured `15.85` ticks for a smaller region; the live session-01 region had 21 chunks. **VERIFIED** (arithmetic; session-01 cadence not directly re-measured).
- Neighbour pressure is bounded (`NEIGHBOUR_INFLUENCE_MAX=0.5`) and gated to undisturbed ground only (`SuccessionModel.transitionZoneNeighbourPressure`, `:376-389`). It cannot amplify. **VERIFIED.**
- Region aggregation is `SpatialEcology.summarize` (`:94-131`); the region ladder is not a spatial average of local ladders — it is stepped from counter deltas. **VERIFIED.**

### 7.3 Chunk load/unload and pending disturbance

- Unloaded chunks are skipped, never force-loaded (`RegionEcologyManager.java:1651-1663`). **VERIFIED.**
- `freshDisturbance` accumulates between local steps and is consumed once; it is not lost on unload because it is part of `LocalEcologyState`. **VERIFIED.**
- The **deployed** build drops events in chunks with no region (`:625-629`). The uncommitted patch adds `pendingDisturbances` (`:186-200`, `:714-750`). **VERIFIED defect in baseline; patch not deployed.**
- Dormant catch-up (`stepLocalEcology`, `:883-954`) advances the *environment*, not the succession ladder; the ladder is stepped once per selection with the accumulated `freshDisturbance`. It does **not** apply multiple recovery steps for unloaded time. **VERIFIED** (so unloaded time neither decays nor recovers the ladder).

### 7.4 NBT persistence

| State | Persisted? | Mechanism | Finding |
|---|---|---|---|
| Region history / stress / lowTension / previousState / **region succession** | Yes | `RegionPersistentState` via `snapshotForPersistence` (`:324-344`), `restoreFromPersistence` (`:352-376`) | **VERIFIED** |
| Local ecology (succession, `freshDisturbance`, `dominantType`, env) | Yes | `snapshotLocalForPersistence` (`:976-1014`), `restoreLocalFromPersistence` (`:1017-1025`), `LocalEcologyState.toNbt/fromNbt` (`:228-296`) | **VERIFIED** |
| `lastDisturbanceTick` (patch) | Region only | `SuccessionState.toNbt` key `lastDisturbance` (`:232`) | **VERIFIED partial** |
| `lastDisturbanceTick` for **local** units | **No** | `LocalEcologyState.copy()` (`:193-212`) and `fromNbt` (`:246-296`) omit it | **VERIFIED patch defect** |
| Disturbance baseline across restart | Yes | `lastCountersByRegion` seeded from restored counters (`:372-374`) | **VERIFIED** (no lifetime-total spike) |

**Persistence verdict:** the deployed state persists correctly for the variables it has. The patch's new clock is not persisted for the local layer, which would silently disable local latency after a save/reload even if `recoveryQualified` were wired.

### 7.5 Inactive regions and retention

- `pruneRetiredIdentityCaches` removes transient identity caches after `IDENTITY_CACHE_RETENTION_TICKS = 6000` ticks (`:180`, `:1522-1546`); durable `RegionPersistentState` survives. **VERIFIED.**
- Local units with an initialized environment are retained past the grace window; transient units are evicted (`pruneLocalCaches`, `:1051-1094`). **VERIFIED.**

### 7.6 Clock-base inconsistency (matters for the patch)

- Region succession is stepped with `TensionServerTick.getTickCounter()` (`:1622-1623`) — a **session-scoped** counter that resets on restart.
- Local succession is stepped with `world.getTime()` (`:1573`, `:1738`) — **persistent** world time.
- `SuccessionState.lastDisturbanceTick` is written from whichever tick is passed. The patch's comment claims the latency is "invariant to … whether a chunk was temporarily unloaded" (`SuccessionModel.java:203-204`), but it is not invariant to the clock base. **VERIFIED inconsistency.**

---

## 8. Recovery-latency patch assessment

Uncommitted files: `SuccessionModel.java` (+71 lines), `SuccessionState.java` (+27 lines), plus a test-count change in `SuccessionStateTest.java`.

### 8.1 Intended semantics

From the patch comment (`SuccessionModel.java:178-205`): recovery may not *start* until the unit has been disturbance-free for

```
latency(severity) = 300 + 250 · severity   ticks
```

- one isolated tree (severity ≈0.12) waits ≈330 ticks (16.5 s);
- sustained forestry at 0.140 trees/s (interval ≈143 ticks) never satisfies the latency, so impulses accumulate;
- light selective logging (<≈0.07 trees/s) is absorbed;
- after cessation, recovery starts within ≤1300 ticks (65 s), inside the 2,000-tick criterion.

### 8.2 What the patch actually changes

| Claim | Reality | Classification |
|---|---|---|
| Recovery is gated by latency | **No.** `recoveryQualified()` has zero call sites in `src/main` (grep). `update()` (`:314-340`) still calls `recover()` on the first quiet step. | **VERIFIED inert** |
| `lastDisturbanceTick` records disturbance | Yes, `degrade()` writes it (`:395`). It is never read. | **VERIFIED write-only** |
| Region persistence | Yes, `SuccessionState.toNbt/fromNbt` include it (`:232`, `:270-272`). | **VERIFIED** |
| Local persistence | **No.** `LocalEcologyState.copy()` and `fromNbt()` omit it. | **VERIFIED defect** |
| Tests | **No behavioural test.** The only test change asserts NBT key count 9→10 (`SuccessionStateTest.java:193-197`). No test calls `recoveryQualified` or exercises a latency. | **VERIFIED untested** |

**Bottom line: the patch, as written, does nothing to recovery.** Deploying it would change only the persisted field set and the recorded tick; S3-B would fail identically.

### 8.3 If it were correctly wired, would it resolve reachability?

**Likely yes for S3-B, but not for the architecture.** Without recovery during logging:

- stability no longer climbs (it only falls by `0.1·energy` per tree), so per-tree gain stays near `0.1167–0.13` rather than decaying to `0.0667`;
- 26 trees × `≈0.12–0.13` ≈ `3.1–3.4` → `SEVERELY_DEGRADED` (and surface severity 3);
- recovery after cessation still starts within `300 + 250·4 = 1300` ticks, inside the 2,000-tick criterion.

But:

- it does **not** couple the ladder to A/M/D; the substrate memory hierarchy remains disconnected;
- it introduces a delay/hysteresis but **no recovery-debt accumulator**; it is a pure recency gate;
- the clock-base mismatch and the local-persistence gap must be fixed first;
- it changes the ecological timescale without a corresponding substrate timescale, so ecological and substrate recovery remain inconsistent;
- it has no behavioural tests.

**Assessment: the patch is a plausible *partial* mitigation for the S3-B symptom, not a validated correction. It must not be authorised in its current form.**

### 8.4 Semantic-consistency checklist

| Question | Answer |
|---|---|
| Does it change degradation gain? | No. |
| Does it change recovery rate? | No. |
| Does it delay recovery start? | Intended, but **not implemented**. |
| Does it add recovery debt? | No. |
| Does it add a new persisted variable? | Yes, `lastDisturbanceTick`. |
| Is it consistent with A/M/D? | No coupling either way. |
| Does it create unintended persistence? | Yes, in the sense that the timestamp is monotone and persists for region state but is lost for local state. |
| Does it resolve S3-B? | Not as written. |

---

## 9. Defect classification (per identified problem)

| # | Problem | Category | Classification | Evidence |
|---|---|---|---|---|
| 1 | Event capture → ladder delivery | — (intact) | **VERIFIED working** | §2; `TensionEvents.java:113-184`; `RegionEcologyManager.java:621-637`; measured gains match |
| 2 | Recovery drain per step (`≈0.16`) exceeds per-tree gain (`≈0.15`, first log `0.117`) and resets small scars | **D calibration + E interaction** | **VERIFIED** | `SuccessionModel.java:407-435`; `S3B_DIAGNOSIS_RUN1.md` §2.2 |
| 3 | Prior break-even `1.354 trees/s` mis-derived | **calculation error** | **PARTIALLY VERIFIED / CONTRADICTED** | §5.2; correct mean-field `≈0.65 trees/s` |
| 4 | Succession ladder not coupled to substrate A/M/D memory | **C architecture mismatch** | **VERIFIED** | `SuccessionModel.update` signature; call sites `:1622`, `:1737` |
| 5 | `ecologicalStability` ratchets to 1.0 during quiet, halving per-tree damage | **E interaction / design** | **VERIFIED (arithmetic match 0.0667)** | `SuccessionModel.java:407-435`, `:392`; live `stability=0.9989` |
| 6 | No-region events dropped in deployed build | **B implementation defect** | **VERIFIED** | `RegionEcologyManager.java:625-629`; `S3B_DIAGNOSIS_RUN1.md` §3.2 |
| 7 | Identity split/merge loses one counter interval | **B minor defect** | **PARTIALLY VERIFIED** | `DisturbanceInterpreter.java:136-139`; identity `1→2` |
| 8 | Recovery-latency patch inert (no call site) | **B implementation defect** | **VERIFIED** | grep: zero call sites; `update()` unchanged |
| 9 | Patch drops local `lastDisturbanceTick` on copy/NBT | **B implementation defect** | **VERIFIED** | `LocalEcologyState.java:193-212`, `:246-296` |
| 10 | Patch mixes session tick (region) and world time (local) | **B implementation defect** | **VERIFIED** | `:1622-1623` vs `:1573`, `:1738` |
| 11 | Patch has no behavioural tests | **B verification gap** | **VERIFIED** | only NBT key-count test |
| 12 | Region vs local ladder divergence / `chunkinfo` reports region | **observational** | **VERIFIED** | `S3B_DIAGNOSIS_RUN1.md` §1.5 |
| 13 | `ANCIENT` not exercised | **coverage** | **VERIFIED not exercised** | `Region.java:265`; live maturity 0.30, age 1916 |
| 14 | `firesStarted`/`structuresBuilt`/`animalsKilled`/`cropsHarvested` have no policy effect | **C design gap** | **VERIFIED** (carried from `docs/ECOLOGICAL_SUCCESSION_AUDIT.md` §11) | `selectPolicyInternal` uses only tension/history trees/mined |

**Primary cause of S3-B non-reachability:** #2 + #5 (recovery/stability race) at the delivered rate.
**Deepest architectural cause:** #4 (ladder disconnected from A/M/D).
**Most dangerous change in the working tree:** #8 (an inert patch that looks like a fix).

---

## 10. Evidence-backed recommendations (ordered by architectural importance)

1. **Do not deploy the latency patch as-is.** It is inert (#8), loses local timestamps (#9), mixes clock bases (#10), and is untested (#11). If a latency mechanism is wanted, wire `recoveryQualified` into `update()` (or the call site), persist `lastDisturbanceTick` through `LocalEcologyState.copy/fromNbt`, unify the clock base to `world.getTime()`, and add behavioural tests. This is a model change and needs owner approval.
2. **Decide the architecture first: should ecological degradation be coupled to A/M/D, or not?** Today the ladder is a standalone event integrator (#4). If the intent is "M consolidates, D records structural history, and the ecology expresses that history", then `SuccessionModel.update` needs a substrate-derived input (or the region/local step must feed M/D into the ladder). Without that decision, any rate tuning is cosmetic.
3. **Fix the stability ratchet (#5).** `ecologicalStability` should not climb to 1.0 merely because the unit is quiet; at minimum it should be bounded by, or derived from, substrate S/M/D, and it should not make repeated disturbance progressively less effective. This is the mechanism that produced `0.0667` instead of `0.1167`.
4. **Re-derive the reachability target honestly (#3).** Use the mutual-exclusivity recurrence (§5.2) and the full-reset behaviour (§5.3), not the `d/g` shortcut. State the target as "sustained trees/s in one local unit", not "region-wide trees/s".
5. **Fix the deployed no-region drop (#6) and identity-split loss (#7).** These are real data-loss defects independent of S3-B. The pending-disturbance queue already exists in the working tree; it needs review, tests, and deployment authorisation.
6. **Make `chunkinfo` report the local ladder, or label it clearly (#12).** The observational mismatch wasted diagnostic effort; it is not a simulation defect.
7. **Do not tune coefficients to make S3-B pass.** The current failure is structural (recovery vs gain, ladder vs substrate, stability ratchet). Lowering `RECOVERY_RATE` alone would break the 2,000-tick recovery criterion (the patch comment correctly identifies this).
8. **After the above, re-run a *concentrated* reachability probe** (one chunk, dense burst, or the wired latency) to distinguish "the model can reach `SEVERELY_DEGRADED`" from "ordinary play reaches it". Do not treat a headless test as proof of live behaviour.

---

## 11. What this audit did not do

- Did not edit any source, coefficient, threshold or equation.
- Did not apply the latency patch.
- Did not launch Minecraft or run a campaign.
- Did not modify git branches, commits, or the working tree.
- Did not overwrite any historical report. This file is new.
- Did not treat headless tests as proof of live Minecraft behaviour.
- Did not treat the S3-B failure as proof that all UTD mechanisms are defective: the event path, substrate integration, region formation, and weather onset are demonstrably live.

---

## Appendix A — Key file/line index

| Topic | File | Lines |
|---|---|---|
| Succession transition priority | `src/main/java/com/utdmod/ecology/SuccessionModel.java` | 314-340 |
| Degradation equation | same | 391-405 |
| Recovery equation | same | 407-435 |
| Stage thresholds | same | 251-265 |
| Latency (uncommitted) | same | 207-241 |
| Succession NBT | `src/main/java/com/utdmod/ecology/SuccessionState.java` | 221-290 |
| Local accumulator / copy / NBT | `src/main/java/com/utdmod/ecology/LocalEcologyState.java` | 112-116, 160-172, 193-212, 246-296 |
| Event weights / caps | `src/main/java/com/utdmod/ecology/DisturbanceInterpreter.java` | 46-52, 78-80, 136-157 |
| Region step / budgets | `src/main/java/com/utdmod/ecology/RegionEcologyManager.java` | 48-50, 72, 217, 220 |
| Event → history/local | same | 586, 621-641 |
| Region/local succession call sites | same | 1600-1633, 1689-1758 |
| Recovery support | same | 1481-1487 |
| Policy selection | same | 2041-2106 |
| Surface routing | same | 2136-2203 |
| Policy severity | same | 2343-2349 |
| Actuators | same | 2357, 2394, 2519, 2548 |
| Spatial blend / influence | `src/main/java/com/utdmod/ecology/SpatialEcology.java` | 61-69, 148-200 |
| A equation | `src/main/java/com/utdmod/tension/FieldDerivative.java` | 139-155 |
| M equation | same | 157-185 |
| D equation | same | 187-227 |
| S equation | same | 241-269 |
| Integration / clamps | `src/main/java/com/utdmod/tension/SubstrateState.java` | 262-350 |
| Parameter defaults | `src/main/java/com/utdmod/tension/ParameterSet.java` | 111, 117, 265, 272, 277 |
| Event capture | `src/main/java/com/utdmod/event/TensionEvents.java` | 113-184 |
| Region ANCIENT gate | `src/main/java/com/utdmod/core/Region.java` | 265 |

## Appendix B — Evidence anchors

| Claim | Anchor |
|---|---|
| Deployed jar hash / build / dirty | `S3B_SESSION01.md` §1; `FINAL_REPORT.md` |
| Deployed jar lacks latency symbols; has 9-field `SuccessionState` | `javap`/`strings` on deployed jar (§1.2) |
| Deployed `update`/`degrade` bytecode matches HEAD base | `javap -c` (§1.2) |
| Live 26 trees / 123 blocks / 21 chunks | `S3B_SESSION01.md:61-76` |
| Treatment ground unchanged; max degradation 0.0667 | `S3B_SESSION01.md:140-206` |
| Final region stability 0.9989 | `S3B_SESSION01.md:67-70` |
| Prior break-even 1.354 / observed 0.140 | `S3B_DIAGNOSIS_RUN1.md` §2.2-2.3 |
| Measured per-event gains | `S3B_DIAGNOSIS_RUN1.md` §1.3 |
| No-region drop | `S3B_DIAGNOSIS_RUN1.md` §3.2 |
| Substrate temporal hierarchy | `docs/architecture_audit/EQUATIONS.md:53-212`; `analysis/AWE_LIVE_VALIDATION/S3B_FORENSIC_AUDIT/TEMPORAL_PERSISTENCE_AUDIT/FINAL_ANSWERS.md` |
| Older policy/actuator inventory | `docs/ECOLOGICAL_SUCCESSION_AUDIT.md` |
