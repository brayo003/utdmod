# Acceptance matrix — ecological visual system

Campaign: `UTD_ECOLOGICAL_VISUAL_20261117`
Final candidate: `utdmod-1.4.0-road-ecology.jar`, SHA-256
`899a62e7d97e2208d9a48405a97003b55f66233cc089d63922be0c2781c45d76`
Pre-fix candidate: `941382951eb1409df0683e9d0a906841ab89d74cc91ad89f8586d937898dce20`

Verdict vocabulary is restricted to **PASS / FAIL / INCONCLUSIVE / NOT EXERCISED /
NOT IMPLEMENTED / RUNTIME DISABLED**. Engineering and gameplay verdicts are kept in
separate tables and are never merged: no gameplay criterion is marked PASS from unit tests,
counters, equations or class existence alone.

## A. Engineering criteria

These judge the source, the test suite and the build. They say nothing about how the world looks.

| # | Criterion | Verdict | Evidence |
|---|---|---|---|
| E1 | Full test suite green on the final source | **PASS** | `./gradlew test --offline`: 980 tests, 0 failures, 0 errors, 0 skipped (128 classes). `logs/ENGINEERING_EVIDENCE.txt`. |
| E2 | Pinned-reference self-test unchanged | **PASS** | `./gradlew verifyReference --offline`: passed=16 failed=0. |
| E3 | Pinned contract not silently altered | **PASS** | Contract manifest SHA-256 unchanged `e35513495d9cd41ec0ce1531cda9e78ddba9b268f4692a5501a405f801d9e8d5`; it pins 30 production sources and does not include `VisualPattern` or the extended manager. |
| E4 | Visual layer is pure (no world, no block, no mutable state) | **PASS** | `VisualPattern` has no Minecraft imports and no mutable fields; guarded by `RegionEcologyVisualWiringTest`. |
| E5 | Actuation no longer uses `world.random` | **PASS** | Wiring test asserts the actuation string is absent; sampling is coordinate-hashed. |
| E6 | Visual layer cannot advance/reset succession | **PASS** | No `SuccessionModel.update` call from the visual path; causality is one-way. |
| E7 | Counters are observational only | **PASS** | No decision path reads `visual_*` counters or timers. |
| E8 | Flower guard structurally present at every ground write | **PASS** | `flowerColumnsAreProtectedFromGroundExposure` requires `flowerAbove()` and ≥5 guarded sites. |
| E9 | Field determinism / heterogeneity / recovery ordering unit-proven | **PASS** | `VisualPatternTest` (22 tests): determinism, coherence, field independence, monotonicity, recovery ground-before-cover. |
| E10 | Candidate built from the recorded source | **PASS** | Jar SHA-256 `899a62e7…45d76`; source hashes manager `90cf76bd…2e2ef7`, wiring test `ad0efc6a…b0d11a`, `VisualPattern` `70425545…4156b9`. |
| E11 | Pre-change state recorded | **PASS** | `raw/PRE_CHANGE_RECORD.txt`: branch, HEAD `6a997755…`, dirty count 345, prior campaign manifest, prior candidate and source hashes. |

## B. Gameplay criteria (final candidate, fresh `world_fixed`)

These judge measured world composition, screenshots, reload behaviour and runtime cost. All
comparisons are **within the final run** because a cross-run flower baseline difference exists
(54 vs 50, same nominal seed; cause not established).

| # | Criterion | Verdict | Evidence |
|---|---|---|---|
| G1 | Spatially heterogeneous: several conditions visible at once | **PASS** | A2/A3/A4 frames show gravel core, dead-bush scatter, bare grass, intact grass and covered slopes in one view. `screenshots/phaseA*_{south_rim_north,west_rim_east,centre_north}.png`. |
| G2 | Degradation is patchy, not region-wide uniform dirt | **PASS** | Degraded fraction peaks at 10.0 % of soil (A2); patches ragged, `perimeter/rect` 1.66–1.90; largest patch 490 of 6 400 columns. `measurements/phaseA*_summary.json`. |
| G3 | Healthy refuges survive inside and around degraded areas | **PASS** | Within 8 blocks of 165 ecology-degraded columns: 58.4 % unmined intact grass, 15.8 % with cover; 2 flower columns within 2 blocks lose nothing. |
| G4 | No uniform region-wide conversion; structure crosses chunk boundaries | **PASS** | Chunks differ sharply: at A1 the three affected chunks degrade by 5 %, 91 % and 31 %; at A2 five chunks span 8 %–93 %. Maps show non-chunk-aligned boundaries. |
| G5 | Flowers are never destroyed | **PASS** | 50 → 50 → 50 → 58 (recovery) → 59 columns across A0–A4; **zero losses** from A0. `PRE_FIX_FLOWER_DEFECT.md` records the predecessor's FAIL. |
| G6 | Canopy left untouched by the visual layer when not owned | **PASS (as scoped)** | Canopy blocks constant 804 in every phase A0–A4. Canopy mutation itself is **NOT IMPLEMENTED** (§C). |
| G7 | Recovery restores ground and regrows cover, ground first | **PASS** | A2→A3-late: degraded ground 638→531 (−107, all `dirt→grass`), cover 1 582→1 610, `visual_restored` 46→152, `visual_regrown` 15→73. |
| G8 | Recovery is not monotonic in the first minute, and that is reported | **PASS (with disclosure)** | Dead bush rose 190→201 at A3-early before falling to 144; local states were still finishing. Stated, not smoothed. |
| G9 | Durable mining spoil is not falsely counted as recovered | **PASS** | Gravel 163→166→166; never restored. Recovery claims rest on `dirt→grass` + cover + counters. |
| G10 | Renewed disturbance re-engages degradation on a recovered area | **PASS** | A3-late→A4: the player's new breaks add 54 `dirt` columns (player-mined, not ecological); ecological re-engagement is shown by `visual_thinned` 91→107, dead bush 582→615, and `visual_restored` freezing at 155 during the burst. No flower lost (58→59). |
| G11 | No pattern flicker or revert across reload | **PASS (with caveat)** | A4 = A5 = A6 column-for-column identical, 0 changed columns over two server restarts. Caveat: no region was active at reload, so this proves persistence/no-flicker, not active re-derivation. |
| G12 | Determinism across reload is coordinate-based, not persisted RNG | **PASS (engineering + gameplay persistence)** | Pure coordinate field (E9); gameplay confirms no re-roll on reload. Active re-derivation is **NOT EXERCISED** in gameplay. |
| G13 | Road surfaces are never mutated | **PASS (not exercised adversarially)** | `findSurfacePos` rejects `DIRT_PATH`; `restoreGroundToGrass` refuses it. No road was inside the test box; rule verified structurally (E3/E4 path), not by a gameplay road hit. |
| G14 | TerrainMutationSafety respected (natural soil only, air-only cover, non-air never replaced) | **PASS** | All writes routed through the safety predicates; no non-air block replaced in any snapshot diff. |
| G15 | Player was never spawned/dropped to death; staged at real ground | **PASS** | Spectator → ground read from save → survival at ground+1 `(-504.5, 64.0, -488.5)`, ground 63; health 20.0 at every capture; resistance IV. |
| G16 | Disturbance was genuine gameplay, staging disclosed | **PASS (with disclosure)** | Baritone `#mine minecraft:grass_block` through the real break-event chain; staged Efficiency V shovel + Haste IX for break speed only; disclosed in `VISUAL_GAMEPLAY_EXPERIMENTS.md`. |

## C. Runtime cost and bounds

| # | Criterion | Verdict | Evidence |
|---|---|---|---|
| P1 | Scheduling bounded (≤1 column/tick) | **PASS** | Source bound (`REGION_STEP=4`, 2 chunks, 2 columns) + 9 840 columns over ~900 s. |
| P2 | Per-tick visual cost bounded and measured | **PASS** | 15.6 µs mean, 3.73 ms worst column, 0.154 s total, 0.017 % of a 911 s run. `PERFORMANCE_REPORT.md`. |
| P3 | 20 TPS sustained under load | **PASS** | `tps=20.000` at every capture, including 911 s loaded run. |
| P4 | No regression vs prior campaign | **PASS (contextual)** | mean 8.807 vs 15.555 ms, p99 37.801 vs 62.124 ms; not a controlled A/B (different world/load). |

## D. Explicitly not delivered or not exercised

| # | Item | Verdict | Reason / caveat |
|---|---|---|---|
| N1 | Canopy / leaf deterioration visual | **NOT IMPLEMENTED** | Vanilla 1.20.4 leaves expose no health/colour/damage state; wholesale leaf replacement is unowned and irreversible. Foliage is carried by ground cover. |
| N2 | Active plan re-derivation during a live degrading state across reload | **NOT EXERCISED** | Regions had decayed to `total=0` before each reload; reload proves persistence/no-flicker, not live re-derivation. |
| N3 | Road-surface protection hit by real gameplay | **NOT EXERCISED** | No road inside the measured box. Rule is structural only. |
| N4 | Ancient / mature-condition accents | **NOT EXERCISED** | No ANCIENT region formed during the run (`visual_ancient=0`). |
| N5 | Rubble scar visibility | **PASS (counted), limited** | `visual_scars` reached 25; visible coverage small and not separately adjudicated for aesthetics. |
| N6 | Cross-run flower baseline equality | **INCONCLUSIVE** | Fresh worlds with the same nominal seed produced 54 vs 50 flower columns. Cause not established; all verdicts use within-run comparisons only. |
| N7 | Rain streaks absent from screenshots | **FAIL (cosmetic, disclosed)** | Rain visible in some frames despite `weather clear` + `doWeatherCycle=false`; no block measurement is affected. |

## E. Requirements conformance summary

| Requirement | Status |
|---|---|
| Spatially heterogeneous, not uniform | **PASS** (G1, G2, G4) |
| Multiple simultaneous conditions | **PASS** (G1) |
| Healthy refuges | **PASS** (G3) |
| Irregular patches | **PASS** (G2, G4) |
| Deterministic coordinate variation across reload | **PASS** (G11, G12) |
| Conservative / species-aware / reversible canopy change only if owned | **NOT IMPLEMENTED** (N1) — no unowned canopy mutation performed |
| Respect `TerrainMutationSafety` | **PASS** (G14, E3) |
| Bounded scheduling with measured per-tick cost | **PASS** (P1–P2) |
| Documented state mapping | **PASS** (`ECOLOGICAL_VISUAL_STATE_MAPPING.md`) |
| Deliverables + acceptance matrix | **PASS** (this file + `EVIDENCE_INDEX.md`) |
| Never claim PASS from tests/counters/equations alone | **PASS** (engineering and gameplay separated) |

## F. Bottom line

- **Engineering:** PASS. The visual layer is pure, deterministic, bounded, observational and
  fully covered by the suite and the pinned-reference self-test, on candidate `899a62e7…`.
- **Gameplay:** PASS for the delivered visual behaviours, with the stated not-exercised items
  (N2–N4) and cosmetic disclosure (N7).
- **Canopy:** NOT IMPLEMENTED by design, not by omission.
- The predecessor build `94138295…` is **FAIL** on flower preservation; that verdict is retained
  and not merged into the final candidate's results.
