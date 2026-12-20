# FINAL_READINESS_ASSESSMENT.md
## UTD Consolidated Readiness Audit — Final Readiness Assessment

**Audit date:** 2026-12-17  
**Branch:** `defect-correction-baseline` @ `316fbff`, working tree  
**JAR (current working tree):** `d6050b85a130cb917034df254b5ea8bf95a2d78632ef5332057a36464ced928b`  
**Test suite:** 1,672 tests / 202 classes / 0 failures / 0 errors

---

## 1. Executive verdict

**The UTD mod is NOT yet ready to be declared a release candidate.**

The working tree contains correct implementations of all four approved decisions (A, B, C, D1). No confirmed production defects remain in the source. The headless test suite passes completely.

However, two conditions block release readiness:

1. **The working tree has not been committed.** No permanent record ties the correction set to a git commit. The D1 fix exists only as local file modifications.

2. **Live validation of D1 has not been performed.** The S3-G scenario that tests no-toggling between road-wear and ecological restoration was last executed with the pre-D1 JAR (`f2ac66c2…`). That run showed 8 toggling positions. The D1-corrected JAR has not been tested in a live server environment.

Both conditions are procedural, not technical. The source is correct. The path to release readiness is defined and straightforward.

---

## 2. What is confirmed correct

### 2.1 Substrate simulation

The five-variable substrate (A, M, D, B, S) with inter-chunk transport runs correctly and has been confirmed by:

- Phase 9 baseline relaxation experiment (25,786 ticks, 4 stable regions, persistent memory above baseline).
- AWE7 headless experiment suite (1,672 tests covering field equations, parameter sensitivity, region formation, persistence, and actuator behavior).
- Dec 17 live run: continuous substrate integration observable across all RCON `chunkinfo` queries throughout the session.

### 2.2 Disturbance-to-substrate causal chain

Confirmed live (Dec 17): 102 oak log break events produced measurable activation increases; region progressed from HEALTHY through DEGRADED and back to HEALTHY in staged order over ~18,000 ticks.

### 2.3 Ecological succession model

Decision A (physical `dt`), Decision B (latency predicate retirement), and Decision C (acceptance criteria) are all implemented and verified by 1,672 tests. The model is calibrated: at 0.14 trees/s the design reaches FRACTURED in ~214 s under corrected `dt`.

### 2.4 Terrain arbitration (D1)

Implemented in `TerrainMutationSafety.restoreGroundToGrass()`. All three callers in `RegionEcologyManager` go through this single method. 8 unit tests cover active claim rejection, claim expiry, NBT round-trip persistence, cell independence, boundary semantics, and no-oscillation under alternating road/ecology activity. Full suite (1,672 tests) passes.

### 2.5 Actuator layer

The following actuator behaviors were confirmed live in the Dec 17 session:

| System | Live confirmation |
|--------|-----------------|
| Road wear | 131 `ROAD_WEAR` events; spatially coherent corridor |
| Ground restoration | 2 `DIRT → GRASS_BLOCK` mutations at ticks 19356 and 19376 |
| Cover placement | 886 `COVER_PLACEMENT` events |
| Ore crystallisation | 1,682 `ORE_PLACEMENT` events |
| Settlement markers | Frontier and habitation markers placed |
| Structure safety (wool test) | 18/18 wool blocks intact over 5,000 ticks |

### 2.6 Persistence

NBT round-trip for all five substrate variables, succession state, local ecology units, region history, and disturbance bus is implemented and covered by passing tests. No persistence defect has been identified.

---

## 3. What remains unconfirmed

### 3.1 D1 live behavior (BLOCKER)

The durable-wear arbitration guard has not been tested in a live server environment. The only live evidence of toggling behavior was with the pre-D1 JAR.

**Status:** Blocked on commit + deploy + S3-G re-run.

### 3.2 S3-B forestry surface treatment (campaign gap)

`COARSE_DIRT` bare-ground exposure has not been confirmed live. All Dec 17 runs failed to reach SEVERELY_DEGRADED due to Baritone delivery failures. The code path exists and is correct per source inspection; the gap is experimental.

**Status:** Blocked on correct protocol execution (C-01: direct `utdserver mineat`, mine to `degradationProgress ≥ 3.0`).

### 3.3 S3-C mining vs forestry distinction (campaign gap)

`GRAVEL` from stone mining has not been confirmed live. The Dec 17 deviation targeted `oak_leaves` instead of stone. The code path (`EXPOSE_GRAVEL` for MINING dominant) is correct per source inspection.

**Status:** Blocked on correct protocol execution (C-02: accessible stone target).

### 3.4 Weather coupling (inconclusive)

No UTD-driven weather state transition has been confirmed live. The substrate stress threshold (> 0.38) was not reached in any campaign. Code is correct; the scenario is unreachable at walking-pace disturbance levels.

**Status:** Not a release blocker for the ecological simulation core. Document as a known gap.

### 3.5 Mob conditioning (config disabled)

`MobConditioningService` is fully implemented (766 tests pass) but `mob_conditioning_enabled=false` by default. No live mob conditioning behavior has been validated.

**Status:** Not a release blocker. Enabling requires a config change (B-01) and a dedicated validation scenario.

---

## 4. Readiness by subsystem

| Subsystem | Headless status | Live status | Release-ready? |
|-----------|----------------|-------------|----------------|
| Substrate integration (A, M, D, B, S) | PASS | CONFIRMED | YES |
| Transport / spatial stencil | PASS | CONFIRMED (via chunkinfo) | YES |
| Succession model (A/B/C) | PASS | CONFIRMED (staged cycle) | YES |
| Terrain arbitration D1 | PASS (8 unit tests) | NOT VALIDATED | NO (pending C-03) |
| Forestry surface treatment | PASS (code path) | NOT CONFIRMED | NO (pending C-01) |
| Mining surface treatment | PASS (code path) | NOT CONFIRMED | NO (pending C-02) |
| Ground restoration | PASS | CONFIRMED (2 live mutations) | PARTIAL |
| Cover placement | PASS | CONFIRMED (886 events) | YES |
| Ore crystallisation | PASS | CONFIRMED (1,682 events) | YES |
| Settlement markers | PASS | CONFIRMED | YES |
| Structure safety | PASS | CONFIRMED (18/18 wool) | YES |
| Road wear | PASS | CONFIRMED (131 events) | YES |
| Weather coupling | PASS (threshold logic) | INCONCLUSIVE | DEFERRED |
| Mob conditioning | PASS (766 tests) | NOT VALIDATED | DEFERRED (config) |
| Persistence / NBT round-trip | PASS | PARTIAL (single-region live) | PARTIAL |
| Region split/merge | PASS (source), gap (test) | NOT TESTED | PARTIAL |

---

## 5. Release-blocking items

Exactly two items block declaring a release candidate:

### RB-1: Working tree must be committed

The source corrections exist only as local file modifications. They must be committed (NBX-1.1) before a release candidate JAR can be built with correct provenance.

**Resolution:** Issue the commit described in `NEXT_IMPLEMENTATION_BATCH.md` §NBX-1.1. Confirm `git log --oneline -1` shows the commit and `./gradlew build` produces 1,672/0.

### RB-2: S3-G live validation with D1 JAR

S3-G must be run against the RC JAR and produce zero toggling positions over a 5,000-tick window, as defined in `INTEGRATED_LIVE_CAMPAIGN_PLAN.md` §3.

**Resolution:** Complete the pre-campaign checklist in `INTEGRATED_LIVE_CAMPAIGN_PLAN.md` §0, deploy the RC JAR, run S3-G. If PASS: S3-G is closed. If FAIL: investigate per risk R-01 in `DEPENDENCY_AND_RISK_ANALYSIS.md`.

---

## 6. Non-blocking open items

These items do not block the ecological simulation release candidate but should be tracked:

| Item | Tracking reference | Disposition |
|------|-------------------|-------------|
| S3-B surface treatment live confirmation | CORRECTION_BACKLOG C-01 | Required for full campaign acceptance; not a production defect |
| S3-C mining/forestry distinction | CORRECTION_BACKLOG C-02 | Required for full campaign acceptance; not a production defect |
| Weather coupling live confirmation | OUTSTANDING_ISSUES_REGISTER I-24 | Deferred; substrate stress threshold requires deliberate disturbance campaign |
| Mob conditioning live validation | OUTSTANDING_ISSUES_REGISTER I-27 | Deferred; requires B-01 config change and separate scenario |
| Multi-region persistence matrix test | NEXT_IMPLEMENTATION_BATCH NBX-2.1 | Medium-priority test coverage gap |
| Region split/merge bus delivery test | NEXT_IMPLEMENTATION_BATCH NBX-2.3 | Medium-priority; possible latent defect |
| Endurance test | CORRECTION_BACKLOG E-01 | Required before large-scale production deployment |

---

## 7. Recommended sequence to reach release candidate

1. **Commit working tree** (NBX-1.1). Confirm 1,672/0 test suite.
2. **Build RC JAR** (NBX-1.2). Record SHA-256.
3. **Write NBX-2.1, NBX-2.2, NBX-2.3 tests** (can be in parallel with steps 1-2).
4. **Run pre-campaign checklist** (`INTEGRATED_LIVE_CAMPAIGN_PLAN.md` §0).
5. **Run S3-G live validation** (5,000-tick window, zero toggling).
6. **If S3-G PASS:** run S3-B and S3-C per `INTEGRATED_LIVE_CAMPAIGN_PLAN.md`.
7. **If all three scenarios PASS:** freeze the RC JAR. Record final SHA-256 as the freeze hash. Publish CHANGELOG entry.

---

## 8. Confidence statement

The source is in the best state it has been in since the project began. The underlying substrate simulation is experimentally validated, the succession model is calibrated against design parameters, the terrain arbitration defect is corrected, and the full test suite passes. The remaining work is confined to two procedural steps — a git commit and a live test run — and several experimental protocol corrections that are well-characterized and have known solutions.

There is no unresolved theoretical or architectural uncertainty blocking release. The only uncertainty is empirical: whether the D1 guard operates correctly in the live server environment. That is a low-probability risk with a defined investigation path.

**This assessment is authoritative as of 2026-12-17. It will become stale the moment the commit is made or the live run is executed. Update with the live-run results before making any release decision.**
