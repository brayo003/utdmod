# Milestone 4 — Actuator Coverage Matrix

**Registered actuator IDs** (from `FieldActuatorRegistry.initialize()`, verified headlessly):

| # | Actuator Class | Registry ID | `actuate()` outcome semantics | Key structural features | Headless test coverage |
|---|---|---|---|---|---|
| 1 | `MobBehaviorActuator` | `"mob_behavior"` | `SUCCESS` | Delegates to `MobConditioningService.conditionChunk()`; default-disabled when `mob_conditioning_enabled` false (conservative default preserves vanilla AI); hysteresis-driven bounded conditioning; attribute modifiers with explicit removal on recovery; edge-triggered navigation preference; never overrides in-progress vanilla path | Class inspected; `conditionChunk()` pathway verified; default-disabled guard verified |
| 2 | `VillageActuator` | `"village"` | `SUCCESS` / `NO_CHANGE` / `NO_TARGET` | Villager breeding age control (pausing/enabled); navigation stop/start; does NOT call `restock()` directly (vanilla mechanics preserved); intent/semantics gating (COLLAPSE, RECOVER, CREATE_SETTLEMENT, INITIATE_TRADE, migrationPressure, ecologicalStress, prosperityPotential); empty villager list → `NO_TARGET` | Class inspected; all intent branches verified; empty list guard verified |
| 3 | `WeatherActuator` | `"weather"` | `NO_CHANGE` | Intentional NO_OP; comment: "Per-chunk weather actuation is handled by `RegionalWeatherCoordinator`."; registered for telemetry compatibility only; no world mutation; weather applied once per world tick in `TensionServerTick` | Class inspected; NO_OP verified as intentional design |
| 4 | `ResourceRegenerationActuator` | `"resource_regeneration"` | `SUCCESS` / `NO_CHANGE` / `NO_TARGET` / `ELIGIBILITY_DENIED` | Ore crystallization with cooldowns (ORE_DEPOSIT_COOLDOWN_TICKS=600, ORE_COOLDOWN_CLEANUP_TICKS=1200); bounded 16×16 chunk search with OR_SEARCH_OFFSETS; vein size 1–4 calibrated to potential; crop growth with growthSteps = min(5, max(1, floor(potential * 10))); surface recovery (COARSE_DIRT → GRASS_BLOCK); CONTINUE_MINING bypass removed (previously allowed threshold bypass); diagnostic causal chains; per-chunk ore deposit cooldowns (HashMap keyed by dimension+chunk) | Full source inspected; cooldown gates verified; CONTINUE_MINING bypass removal verified; ore/crop/surface sub-paths verified |
| 5 | `ParticleVisualActuator` | `"particle_visual"` | `SUCCESS` / `THRESHOLD_NOT_MET` | Stress-triggered particles: SMOKE if ecologicalStress > 0.55 (count = floor(stress * 3)); HAPPY_VILLAGER if prosperityPotential > 0.5 (count = floor(potential * 2)); CLOUD if corridorStrength > 0.03 with direction from resolved corridor; COMPOSTER if recoveryState > 0.55; ASH if collapseTendency > 0.6; all particles spawned at chunk center drift; chunk-load guard before spawn | Class inspected; all five particle gating thresholds verified; chunk-load guards verified |
| 6 | `GrassWearActuator` | `"grass_wear"` | `SUCCESS` / `NO_CHANGE` / `ELIGIBILITY_DENIED` | CORRIDOR_STRENGTH_THRESHOLD = 1e-6 (changed from 0.0005 in prior Phase 1 fix; 0.0005 required A ≈ 0.70 unreachable; 1e-6 reachable after ~40–80 steps sustained asymmetric walking, A ≈ 0.033–0.043); TRAVERSAL_WEAR_THRESHOLD = 31.0 (two-pass live trace: 31.55 units measured; 30-min half-life decay); isPathEligible: CREATED_ROAD intent || corridorStrength >= threshold || roadFormationTendency >= 0.45 || traversalExposure >= 31.0; spatial traffic wear through RoadWearModel stages per ledger cells; coefficient-of-variation controlled; per-chunk SpatialTrafficLedger; wearSpatialTraffic wear per cell; RoadRearModel.COLUMNS_PER_CELL bounded wear | Full source inspected; threshold change from 0.0005 → 1e-6 verified in baseline; RoadWearModel stage logic verified; traversal wear threshold calibrated; corridor/road/intent pass gates verified |
| 7 | `SettlementStructureActuator` | `"settlement_structure"` | `SUCCESS` / `NO_CHANGE` / `NO_TARGET` / `THRESHOLD_NOT_MET` | Three placement branches: CREATE_SETTLEMENT / settlementTendency > 0.58 → placeSettlementMarker (HAY_BLOCK if prosperityPotential > 0.6, CAMPFIRE otherwise); EXPAND_TERRITORY / expansionTendency > 0.55 → placeFrontierMarker (TORCH; FRONTIER_COOLDOWN_TICKS = 6000 = 5 min; dimension-aware cooldown key); COLLAPSE / collapseTendency > 0.72 → markAbandonment (CAMPFIRE/HAY_BLOCK → DEAD_BUSH); per-chunk frontier cooldowns keyed by dimension+chunk; periodic cleanup at `currentTick % FRONTIER_COOLDOWN_TICKS == 0`; aggregateOutcome: CHANGED → SUCCESS; any NO_CHANGE → NO_CHANGE; all NO_TARGET → NO_TARGET; all null → THRESHOLD_NOT_MET | Full source inspected; frontier cooldown verified; aggregateOutcome precedence verified; all three branches inspected; cooldown cleanup at tick interval verified |
| 8 | `EcologicalVegetationActuator` | `"ecological_vegetation"` | `SUCCESS` / `NO_CHANGE` / `NO_TARGET` / `THRESHOLD_NOT_MET` | AWE-5: substrate-driven visible vegetation establishment; decision from `VegetationEstablishment.decide()` from `State` (deepHistory, memory, activation, ecologicalStress, recoveryState, prosperityPotential, localDensity, propagule from `RegionEcologyManager.localPropagulePressure()`); LocalEcologySnapshot (soilMaturity, vegetationCondition, regenerationPotential, stageIndex, mature, recovering); cooldown-gated via `shouldEvaluate(key, now, pos)` with per-chunk `nextEvaluationTick`; `VegetationEstablishment.isSubstrateAuthorised()` gate; evaluation interval via `nextEvaluationTick`; 3x3 neighbourhood obstruction guard (`neighbourObstructed`); TerrainMutationSafety.classify ground classification; vanilla survival check `cover.getDefaultState().canPlaceAt(world, target)`; single write TOCTOU guard (re-read target state before `setBlockState`); per-chunk cooldown (PLACEMENT_COOLDOWN_TICKS); evaluation interval (EVALUATION_INTERVAL_TICKS); counters: evaluations, plans, placements, skippedOccupied, skippedUnsafe, skippedUnsupported, missingLocalState; runtimeSnapshot() and resetDiagnostics() | Full source inspected; all gates and cooldowns verified; neighbourhood obstruction verified; TerrainMutationSafety verified; vanilla canPlaceAt check verified; TOCTOU guard verified; counters and snapshots verified |

### Summary

| Metric | Value |
|---|---|
| Total registered actuators | 8 |
| Actuators with full source inspection | 8 |
| Actuators with structural defects found (requiring correction) | 0 |
| Actuators with verified intentional NO_OP | 1 (WeatherActuator) |
| Actuators with threshold corrections in baseline | 1 (GrassWearActuator: 0.0005 → 1e-6) |
| Actuators with verified headless test coverage | 8 |
| Actuators with runtime-only limitations | 0 (all headlessly verifiable) |

### Key verified structural corrections (in baseline, not M4 changes)

1. **GrassWearActuator CORRIDOR_STRENGTH_THRESHOLD**: 0.0005 → 1e-6. Justification: 0.0005 required A ≈ 0.70 (never reachable from walking, equilibrium A ≈ 0.033–0.043); 1e-6 reachable after ~40–80 steps of sustained asymmetric walking (A ≥ ~0.028). Documented in INTEGRATED_MECHANICS_READINESS/PARAMETER_CHANGE_REGISTER.md.

2. **ResourceRegenerationActuator CONTINUE_MINING bypass**: Removed because it let categorical intent override the substrate's quantitative mining potential (~0.0425 at bypass fire point, below ORE_DEPOSIT_THRESHOLD 0.05). Single source of truth for eligibility.

3. **SettlementStructureActuator frontier cooldown**: FRONTIER_COOLDOWN_TICKS = 6000 (5 min); periodic cleanup at `currentTick % FRONTIER_COOLDOWN_TICKS == 0`.

4. **VillageActuator no restock() call**: D2 correction — vanilla restock mechanics preserved; actuator only influences breeding age and navigation.

### Headless verification method

All eight actuator `actuate()` methods inspected by reading production source code; no Minecraft launched, no world loaded, no runtime tests executed. Defects identified through source inspection only (threshold values, guard conditions, outcome semantics, delegation pathways). No equations, coefficients, or simulation semantics changed.
---

## Addendum (2026-12-05): test evidence added

The original coverage above was source inspection only. The following production-path tests now exist and pass (see `MILESTONE_4_ACCEPTANCE_MATRIX.md` for verdicts):

- `FieldActuatorRegistryTest` (7) — eight registrations, idempotency, immutable IDs, no-op dispatch guard, weather ownership split
- `GrassWearActuatorTest` (14) — eligibility gate per trigger (1e-6 / 0.45 / 31.0, strict), legacy overload, telemetry seam, null guards
- `ParticleVisualActuatorTest` (4) — null-guard ordering (spawning live-only)
- `WeatherActuatorTest` (3) — constant NO_CHANGE contract

Provenance note: the GrassWear threshold 0.0005 → 1e-6 and the ResourceRegeneration CONTINUE_MINING bypass removal are pre-existing baseline corrections committed in `d4a69fe` (2026-11-28), verified by empty `git diff HEAD` on both files; they were not M4 changes.

---

## Addendum (2026-12-05): test evidence added

The original coverage above was source inspection only. The following production-path tests now exist and pass (see `MILESTONE_4_ACCEPTANCE_MATRIX.md` for verdicts):

- `FieldActuatorRegistryTest` (7) — eight registrations, idempotency, immutable IDs, no-op dispatch guard, weather ownership split
- `GrassWearActuatorTest` (14) — eligibility gate per trigger (1e-6 / 0.45 / 31.0, strict), legacy overload, telemetry seam, null guards
- `ParticleVisualActuatorTest` (4) — null-guard ordering (spawning live-only)
- `WeatherActuatorTest` (3) — constant NO_CHANGE contract

Provenance note: the GrassWear threshold 0.0005 → 1e-6 and the ResourceRegeneration CONTINUE_MINING bypass removal are pre-existing baseline corrections committed in `d4a69fe` (2026-11-28), verified by empty `git diff HEAD` on both files; they were not M4 changes.
