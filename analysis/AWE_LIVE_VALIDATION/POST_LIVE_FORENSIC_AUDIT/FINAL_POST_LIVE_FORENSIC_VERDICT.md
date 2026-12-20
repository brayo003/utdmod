# FINAL_POST_LIVE_FORENSIC_VERDICT.md
## Post-Live Forensic Audit — Master Verdict

**Audit baseline**: `defect-correction-baseline` @ `316fbff`, JAR `f2ac66c2...`  
**Working tree**: 3 tracked files modified (Decision A/B, uncommitted), no other changes  
**Production modifications during audit**: none

---

## 1. Why S3-B Failed

**Primary cause: CONFIRMED EXPERIMENTAL DEFECT — insufficient disturbance delivery**

The harness runs (utd-2: 5/100 blocks; utd-3: 0/100) did not deliver enough forestry to push the region past EARLY_DISTURBANCE reliably. Causal telemetry recorded 102 oak log break events, but these were spread over ~1,800 ticks with high H values, limiting accumulation.

**Secondary cause: CONFIRMED DESIGN BEHAVIOR — VisualPattern sparse exposure at severity=1**

`EXPOSURE_TARGET[1] = 0.06`: only 6% of visited columns are eligible for bare-ground exposure at EARLY_DISTURBANCE severity. With 2 columns per chunk per step, this means roughly 1 column in 8 region steps triggers `exposeGround=true`. The region spent most of its time at severity=1, never advancing to severity≥2 where `EXPOSURE_TARGET` reaches 0.22 or 0.40.

**Positive evidence from S3-B**:
- Staged recovery ladder confirmed live (HEALTHY→DEGRADED→all 4 recovery stages→HEALTHY)
- 2 actual `dirt→grass_block` world mutations confirmed
- 823+ cover placements confirmed
- Succession model runs correctly

**What must change for S3-B to pass**: reliable disturbance delivery (use direct mining commands, not Baritone in a dense forest) and sustained mining until SEVERELY_DEGRADED (severity=3) where bare-ground exposure fires reliably.

---

## 2. Why S3-C Failed

**Forestry arm: CONFIRMED TOOLING FAILURE**

utd-4 (Baritone, oak_log×100 at chunk (4,-2)): 0 blocks removed, `transport_state=RUNNING` at timeout. The player never moved from spawn to the forestry site. Baritone pathfinding failure — not a production defect.

**Mining arm: CONFIRMED EXPERIMENTAL DEVIATION**

No exposed stone existed at the forest site. The deviation to `oak_leaves` delivered MINING disturbance (the region reached FRACTURED — disturbance was real), but:
1. `dominant=null` at the region step boundary produced `EXPOSE_DIRT` treatment instead of `EXPOSE_GRAVEL`
2. The `VisualPattern` gate prevented `exposeGround=true` even at FRACTURED during the step time

**What must change**: accessible stone target for the mining arm; reliable forestry delivery for the forestry arm; both arms must sustain disturbance to SEVERELY_DEGRADED.

---

## 3. Why S3-G Failed

**Safety criterion: CONFIRMED PASS** — 18/18 wool structures intact, 0 structure mutations, 0 exceptions.

**No-toggling criterion: CONFIRMED FAIL** — 8 positions toggled GROUND_RESTORATION↔ROAD_WEAR in the full run; observed in S3-C window alongside S3-G run. The S3-G 5000-tick window happened to show zero toggles in its specific window, but the underlying defect remained active.

**Actuator coverage: CONFIRMED FAIL** — 4/8 families fired; `mob_behavior` disabled by config; `weather` per-chunk path hard-skipped; `village` and `particle_visual` thresholds not met in this run.

**Root cause**: No shared arbitration rule for `DIRT`/`COARSE_DIRT` between road wear and ecological restoration. The existing `TerrainMutationSafety` class comment explicitly acknowledges both systems may reclaim these blocks. This is a **confirmed production implementation gap**, not a design error in the ecological equations.

---

## 4. Which Failures Are Production-Code Defects

| Failure | Classification |
|---------|---------------|
| S3-B: no visible degradation | EXPERIMENTAL DEFECT (harness) + DESIGN BEHAVIOR (sparse visual threshold) |
| S3-B: no DEAD_BUSH | EXPERIMENTAL DEFECT — severity never reached threshold (DEAD_BUSH_CHANCE[1]=0.00; needs severity≥2) |
| S3-C: forestry arm 0 removals | TOOLING FAILURE (Baritone pathfinding) |
| S3-C: no GRAVEL in mining arm | EXPERIMENTAL DEVIATION (wrong target) + DESIGN BEHAVIOR (dominant=null at step time) |
| S3-G: DIRT/COARSE_DIRT toggling | **CONFIRMED PRODUCTION DEFECT** — no arbitration rule |
| S3-G: 4/8 actuators missing | CONFIGURATION (mob disabled) + DESIGN THRESHOLD (others not triggered) |
| `findSurfacePos()` log obstruction | **NO DEFECT** — correct behavior; logs are not soil |

---

## 5. What the Live Evidence Positively Establishes

The live campaign demonstrated the following working correctly, which the failed scenarios should not obscure:

- Full substrate integration running continuously (activation, memory, depth, transport observable via `utdserver chunkinfo`)
- Disturbance-to-substrate causal chain working (102 log breaks → measurable activation increase)
- Region formation (22-chunk region, identity-stable)
- Succession model: complete HEALTHY→DEGRADED→HEALTHY cycle with all 4 recovery stages live
- Ground restoration: `TerrainMutationSafety.restoreGroundToGrass()` reaches the world correctly (2 confirmed mutations)
- Cover placement: 886 events across the session (ecological vegetation actuator live)
- Resource regeneration: 1,682 ORE_PLACEMENT events (ore crystallisation live and functional)
- Settlement actuator: frontier markers and habitation markers placed
- Road wear: 131 ROAD_WEAR events, spatially coherent
- Structure safety: 18/18 wool blocks survived 5000 ticks with 4 actuators running simultaneously

---

## 6. What Remains Unproven

- COARSE_DIRT bare-ground treatment from forestry  
- GRAVEL surface treatment from stone mining  
- DEAD_BUSH at severity≥2  
- Recovery of COARSE_DIRT at scale (only 2 events observed)  
- Weather state transition caused by UTD  
- Mob conditioning attribute change (config disabled)  
- Ancient ecological treatment  
- Region split/merge lifecycle  
- Second-dimension isolation  

---

## 7. Is Decision D1 Technically Justified?

**Yes.** The D1 policy (ecology restoration skips a column while `SpatialTrafficLedger.durableWear > threshold`) is technically sound:
- Uses existing persisted state (`durableWear` already in `ChunkTensionData` NBT)
- Deterministic across reload
- No race condition (server-thread single executor)
- Self-expiring (durable wear decays)
- No new persistence fields
- Minimal code change (1 predicate, 1 guard)

Owner must decide the threshold value. The recommendation is `> 0.0`.

---

## 8. Exact Corrections Required

| ID | Correction | Type | Owner decision needed |
|----|-----------|------|----------------------|
| C1 | Implement D1 durable-wear arbitration in `TerrainMutationSafety.restoreGroundToGrass()` | Production code | Threshold value |
| C2 | Use `utdserver mineat` instead of Baritone for S3-B/S3-C | Protocol | None — experimental design |
| C3 | Mine to SEVERELY_DEGRADED before measuring surface for S3-B | Protocol | None — experimental design |

No succession model changes. No VisualPattern coefficient changes. No disturbance weight changes.

---

## 9. Tests Required After Corrections

After C1 (Decision D):
- 8 new headless arbitration tests
- Full suite (1,664 tests must pass)
- Live S3-G 5000-tick replay with no-toggling acceptance

After C2+C3 (protocol):
- S3-B re-run to SEVERELY_DEGRADED → verify `visual_exposed > 0` and COARSE_DIRT in census
- S3-C re-run with stone mining + direct forestry → verify GRAVEL vs COARSE_DIRT

---

## 10. Protocol Changes for Next Live Run

| Change | Reason |
|--------|--------|
| Use `utdserver mineat` for log and stone mining instead of Baritone in dense forest | Baritone pathfinding unreliable for elevated logs and buried stone within 3600-tick timeout |
| Choose mining chunk with accessible stone OR clear stone exposure before run | S3-C requires stone at reachable surface level |
| Monitor `degradationProgress` live; continue until ≥ 3.0 before measuring | Severity=3 required for reliable `exposeGround=true` |
| Maintain matched control chunk for S3-B | Required for causality claim |
| Deploy C1-patched JAR before S3-G rerun | Verify no-toggling with the fixed arbitration |
| Use separate world for each scenario | Prevents substrate cross-contamination between S3-B, S3-C, S3-G |
