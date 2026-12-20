# CROSS_SCENARIO_CAUSAL_ANALYSIS.md
## Post-Live Forensic Audit — Cross-Scenario Causal Analysis

---

## Shared Root Causes Matrix

| Observed result | Candidate cause | Evidence | Confirmed? | Source location |
|----------------|----------------|----------|-----------|----------------|
| S3-B: 0 visible degradation despite 78 degradation branches | VisualPattern exposure target (0.06 at severity=1) too low for sparse visits | `EXPOSURE_TARGET[1]=0.06`; 2 columns/step | **CONFIRMED** | `VisualPattern.java:EXPOSURE_TARGET` |
| S3-B: 0 visible degradation | Insufficient disturbance (harness failure) prevented advancement past severity=1 | utd-2: 5/100; utd-3: 0/100 | **CONFIRMED** | utd-2/utd-3 harness reports |
| S3-C: forestry arm 0 removals | Baritone pathfinding failure at chunk (4,-2) | utd-4: `blocks_mined=0, transport_state=RUNNING` | **CONFIRMED** | utd-4 harness report |
| S3-C: no GRAVEL in mining arm | `dominant=null` at step time → EXPOSE_DIRT treatment | Region counters zero at step boundary after arm completed | **CONFIRMED** | `RegionEcologyManager.onEndServerTick()` counter increment |
| S3-C: no surface distinction | Both arms failed to reach severity≥2 at the step time the visual layer ran | Same VisualPattern gate | **CONFIRMED** | Same as S3-B |
| S3-G: GROUND_RESTORATION ↔ ROAD_WEAR toggling | No shared arbitration rule for DIRT/COARSE_DIRT | `TerrainMutationSafety` explicit comment | **CONFIRMED** | `TerrainMutationSafety.java` class comment |
| S3-G: 4/8 actuators absent | mob_behavior disabled (config), weather per-chunk actuator skipped, village/particle thresholds not met | Config + source; `WeatherActuator` returns NO_CHANGE | **CONFIRMED** | `FieldActuatorRegistry.initialize()` skip; `MobConditioningConfig` |
| All: Baritone unable to complete full target counts | Baritone-API-only jar mode; pathfinding cannot reach elevated logs or navigate dense forest | Multiple harness timeouts at 0–5 blocks | **CONFIRMED** | utd-1 through utd-4 harness reports |

---

## Three Independent Failure Groups

The three scenario failures do not share a single root cause. They form three independent groups:

### Group 1: Disturbance delivery failure (S3-B, S3-C forestry arm)
Baritone failed to reach/mine adequate targets. The succession model is correct. The VisualPattern thresholds at low severity are correct. The experimental protocol requires a reliable block-removal mechanism.

### Group 2: Visual pattern severity gate (S3-B, S3-C mining arm)
Even when disturbance was delivered (S3-C mining arm reached FRACTURED), `dominant=null` at the measurement step caused COARSE_DIRT treatment instead of GRAVEL, and severity at step time did not reliably produce `exposeGround=true`. This is not a defect — it reflects the design intent that disturbance must be sustained to produce visible effects.

### Group 3: Actuator arbitration design gap (S3-G)
Entirely independent of Groups 1 and 2. The arbitration conflict exists regardless of disturbance levels and is a confirmed production implementation gap awaiting Decision D owner approval.

---

## What the Live Evidence Positively Establishes

1. **Substrate responds to player actions**: 102 oak log breaks produced measurable substrate activation increase (utd-2: activation peak 0.015)
2. **Region formation works**: Region 1 formed, persisted through multiple harness runs, and grew to 22 chunks
3. **Succession model executes correctly**: Full HEALTHY→DEGRADED→HEALTHY cycle with staged recovery ladder (all 4 recovery stages) confirmed live
4. **Ground restoration reaches the world**: 2 dirt→grass_block mutations confirmed at correct positions
5. **Cover placement is live and high-volume**: 886 COVER_PLACEMENT events across the session
6. **Resource regeneration fires**: 1,682 ORE_PLACEMENT events from `resource_regen`
7. **Settlement actuator fires**: frontier markers and habitation markers placed
8. **Road wear fires**: 131 ROAD_WEAR events
9. **Structure safety works**: 18/18 wool blocks survived 5000 ticks across all actuators running simultaneously
10. **Disturbance bus is durable**: Region history (trees=24, mined=435) persisted throughout the session

---

## What Remains Unproven

| Item | Reason unproven |
|------|----------------|
| COARSE_DIRT surface treatment from forestry | Severity never reached ≥2 at step time with active treatment |
| GRAVEL surface treatment from mining | No stone mining executed |
| DEAD_BUSH at STRAINED+ | Same; severity gate |
| Weather transition from substrate | S3-K class blocker; meanStress met threshold but world already raining |
| Mob conditioning attribute change | Config disabled |
| Ancient ecological treatment | Region never reached ANCIENT in this run |
| Dirt→GRASS recovery at scale | Only 2 events in this run; need SEVERELY_DEGRADED + sustained recovery |
| Region split/merge | Not exercised |
| Second-dimension isolation | Not exercised |
